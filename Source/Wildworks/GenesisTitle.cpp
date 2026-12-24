// The title screen: continue, new game (pick a map), load game, settings, quit. The world keeps turning behind it.
#include "Camera/CameraComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWText.h"
#include "WWSettings.h"
#include "GenesisCoop.h"
#include "WWVersion.h"
#include "Engine/Texture2D.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"

#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
namespace
{
	struct FGXMap { const TCHAR *Level, *Slot, *Az, *En, *Tr, *AzNote, *EnNote, *TrNote; };
	// Level is a full package path. The card layout takes two. One map for now: the plain the owner lays out in the editor.
	const FGXMap Maps[] = {
		// Keep menu order in sync with the save slots and thumbnails. The forest and the plain stay in the project, off the menu.
  { TEXT("/Game/Maps/Island"), TEXT("Genesis_FirVale"), TEXT("Ada"), TEXT("The island"), TEXT("Ada"),
   TEXT("Küknar dərəsi, çaylar, bataqlıq, quru torpaq və qarlı dağ."), TEXT("Fir Vale, rivers, a fen, dry land and a snowy mountain."), TEXT("Köknar vadisi, nehirler, bataklık, kurak topraklar ve karlı dağ.") },
	};
	enum { Continue, NewGame, LoadGame, Join, Settings, Quit };
	// Layout, in 1080-high units. Shared by drawing and clicking.
	FBox2D RowBox(int32 I) { return FBox2D(FVector2D(80, 420 + 68 * I), FVector2D(540, 474 + 68 * I)); }
	FBox2D CardBox(int32 I, float W)
	{
		const float Each = (W - 700 - 70 - 40) / 2;
		return FBox2D(FVector2D(700 + I * (Each + 40), 210), FVector2D(700 + I * (Each + 40) + Each, 850));
	}
	// On the load screen what stands beside the map shares the other card.
	FBox2D CardAt(int32 I, int32 Count, float W)
	{
		const FBox2D R = CardBox(FMath::Min(I, 1), W);
		return I == 0 || Count < 3 ? R : FBox2D(FVector2D(R.Min.X, 210 + 330 * (I - 1)), FVector2D(R.Max.X, 520 + 330 * (I - 1)));
	}
	// Beside the map, for a new game: three ways to play it, and the button that begins.
	struct FGXMode { int32 Mode; const TCHAR *Az, *En, *Tr, *AzNote, *EnNote, *TrNote; };
	const FGXMode GXModes[] = {
		{ 1, TEXT("Sakit"), TEXT("Calm"), TEXT("Sakin"), TEXT("Aclıq və soyuq yoxdur, heyvanlar hücum etmir."), TEXT("No hunger, no cold, and no animal attacks."), TEXT("Açlık ve soğuk yok, hayvanlar saldırmaz.") },
		{ 0, TEXT("Normal"), TEXT("Normal"), TEXT("Normal"), TEXT("Oyun necə düşünülübsə, elə."), TEXT("The game as it was meant."), TEXT("Oyun nasıl düşünüldüyse öyle.") },
		{ 2, TEXT("Çətin"), TEXT("Hard"), TEXT("Zor"), TEXT("Aclıq, soyuq və zərbələr bir yarım dəfə güclüdür."), TEXT("Hunger, cold and blows are half as strong again."), TEXT("Açlık, soğuk ve darbeler bir buçuk kat güçlü.") } };
	FBox2D ModeBox(int32 I, float W) { const FBox2D R = CardBox(1, W); return I < 3 ? FBox2D(FVector2D(R.Min.X, 210 + 118 * I), FVector2D(R.Max.X, 316 + 118 * I)) : FBox2D(FVector2D(R.Min.X, 738), FVector2D(R.Max.X, 850)); } // the fourth is the button
	FBox2D DialBox(int32 I, int32 N, float W) { const FBox2D R = CardBox(1, W); const float Each = 92, X = R.Max.X - Each * (3 - N); return FBox2D(FVector2D(X + 6, 576 + 74 * I), FVector2D(X + Each, 632 + 74 * I)); } // half, one, double: what building costs, what machines draw
}

// The maps, and among the saves the one from before the choice on the shore and the game that was laid aside.
TArray<int32> UGenesisSession::TitleExtras() const
{
	TArray<int32> Out;
	if (Title == 3 && !BeforeInfo.IsEmpty()) Out.Add(1);
	if (Title == 3 && !PreviousInfo.IsEmpty()) Out.Add(2);
	return Out;
}
int32 UGenesisSession::TitleCards() const { return UE_ARRAY_COUNT(Maps) + TitleExtras().Num(); }
TArray<int32> UGenesisSession::TitleRows() const
{
	TArray<int32> Rows;
	if (SaveInfo.ContainsByPredicate([](const FString& V) { return !V.IsEmpty(); })) Rows.Add(Continue);
	Rows.Append({ NewGame, LoadGame, Join, Settings, Quit });
	return Rows;
}

void UGenesisSession::Play(int32 Index, bool Fresh)
{
	C->Sound(C->UiSelect, .7f);
	// The title screen stands in the small test map (GameDefaultMap), so the menu is up in seconds and the two-minute
	// Electric Dreams load happens once, after the choice. Started straight in a play map, no second load is needed.
	const bool bHere = UWorld::RemovePIEPrefix(C->GetWorld()->GetOutermost()->GetName()) == Maps[Index].Level;
	if (bHere && (!Fresh || !SaveInfo.IsValidIndex(Index) || SaveInfo[Index].IsEmpty()))
	{
		Title = 0;
		if (Fresh) { S->Mode = TitleMode; S->CostX = GXTimes(TitleCost); S->PowerX = GXTimes(TitlePower); Price(); }
		C->ToolMesh->SetVisibility(true);
		if (S->Awakened)
		{
			C->GetCharacterMovement()->SetMovementMode(MOVE_Falling);
			if (auto* PC = C->GetController()) PC->SetControlRotation(bResumed ? S->View : FRotator(0, PC->GetControlRotation().Yaw, 0));
		}
		else { Intro = 10.f; bFilm = FilmDue(); C->Camera->bUsePawnControlRotation = false; LandHere(); }
		return;
	}
	// game=: the map's own world settings name another game mode, and a URL option outranks them.
	UGameplayStatics::OpenLevel(C, FName(Maps[Index].Level), true, Fresh ? FString::Printf(TEXT("game=/Script/Wildworks.WWGameMode?gxplay?gxfresh?gxmode=%d?gxcost=%d?gxpower=%d"), TitleMode, TitleCost, TitlePower) : FString(TEXT("game=/Script/Wildworks.WWGameMode?gxplay")));
}

void UGenesisSession::TitleTurn(int32 Way)
{
	int32 At = 0;
	while (GXModes[At].Mode != TitleMode) At++;
	TitleMode = GXModes[(At + Way + 3) % 3].Mode;
	TitleConfirm = false;
	C->Sound(C->UiMove, .5f);
}

void UGenesisSession::TitleKey(int32 Key)
{
	if (Title == 2 && UE_ARRAY_COUNT(Maps) == 1 && (Key == 3 || Key == 10 || Key == 11 || Key == 12)) { TitleTurn(Key == 3 || Key == 12 ? 1 : -1); return; }
	const int32 Count = Title == 1 ? TitleRows().Num() : TitleCards();
	if (Key == 11 || Key == 12 || (Title > 1 && (Key == 3 || Key == 10)))
	{
		TitleRow = (TitleRow + (Key == 12 || Key == 3 ? 1 : -1) + Count) % Count;
		TitleConfirm = false;
		C->Sound(C->UiMove, .5f);
	}
	else if (Key == 15 && Title == 1 && FGXCoop::Get().Guest()) FGXCoop::Get().Leave(); // no longer waits for the friend
	else if (Key == 15 && Title > 1) { Title = 1; TitleRow = 0; TitleConfirm = false; C->Sound(C->UiBack, .6f); }
	else if (Key == 9 || Key == 1) TitleChoose();
}

void UGenesisSession::TitleChoose()
{
	if (Title == 1)
	{
		C->Sound(C->UiSelect, .6f);
		switch (TitleRows()[TitleRow])
		{
		case Continue:
		{
			// The map that was saved last.
			int32 Last = -1; FDateTime When(0);
			for (int32 I = 0; I < UE_ARRAY_COUNT(Maps); I++)
			{
				const FDateTime Stamp = IFileManager::Get().GetTimeStamp(*(FPaths::ProjectSavedDir() / TEXT("SaveGames") / Maps[I].Slot + TEXT(".sav")));
				if (!SaveInfo[I].IsEmpty() && (Last < 0 || Stamp > When)) { When = Stamp; Last = I; }
			}
			if (Last >= 0) Play(Last, false);
			break;
		}
		case NewGame: Title = 2; TitleRow = 0; break;
		case LoadGame: Title = 3; TitleRow = 0; break;
		case Join: WWAskCall(); break;
		case Settings: C->bMenu = true; break;
		case Quit: FPlatformMisc::RequestExit(false); break;
		}
		return;
	}
	if (TitleConfirm && FPlatformTime::Seconds() - TitleAsked < .7) return;
	const TArray<int32> Extras = TitleExtras();
	if (const int32 I = TitleRow - UE_ARRAY_COUNT(Maps); Extras.IsValidIndex(I) && Extras[I] == 2) // the present game takes its place there, nothing is lost
	{
		C->Sound(C->UiSelect, .6f);
		SwapSave(Maps[0].Slot);
		UGameplayStatics::OpenLevel(C, FName(Maps[0].Level), true, TEXT("game=/Script/Wildworks.WWGameMode?gxplay"));
		return;
	}
	if (TitleRow >= UE_ARRAY_COUNT(Maps)) // back to before the choice: what was played since is written over, so it asks
	{
		C->Sound(TitleConfirm ? C->UiSelect : C->UiMove, .6f);
		if (!TitleConfirm) { TitleConfirm = true; TitleAsked = FPlatformTime::Seconds(); }
		else UGameplayStatics::OpenLevel(C, FName(Maps[0].Level), true, TEXT("game=/Script/Wildworks.WWGameMode?gxplay?gxbefore"));
		return;
	}
	const bool bSaved = !SaveInfo[TitleRow].IsEmpty();
	if (Title == 3 && !bSaved && SaveLost) { C->Sound(C->UiBack, .6f); return; } // nothing to load, and the card says why
	if (Title == 2 && (bSaved || SaveLost) && !TitleConfirm) { TitleConfirm = true; TitleAsked = FPlatformTime::Seconds(); C->Sound(C->UiMove, .5f); return; } // ask before leaving a game
	Play(TitleRow, Title == 2 || !bSaved); // a map with no save starts fresh from either screen
}

void UGenesisSession::TitleClick(float X, float Y, float W)
{
	const FVector2D P(X, Y);
	const int32 Count = Title == 1 ? TitleRows().Num() : TitleCards();
	for (int32 I = 0; I < Count; I++)
		if ((Title == 1 ? RowBox(I) : CardAt(I, Count, W)).IsInside(P))
		{
			if (TitleRow != I) TitleConfirm = false;
			TitleRow = I;
			TitleChoose();
			return;
		}
	for (int32 I = 0; Title == 2 && I < 4; I++)
		if (ModeBox(I, W).IsInside(P))
		{
			if (I == 3) TitleChoose();
			else if (TitleMode != GXModes[I].Mode) { TitleMode = GXModes[I].Mode; TitleConfirm = false; C->Sound(C->UiMove, .5f); }
			return;
		}
	for (int32 I = 0; Title == 2 && I < 2; I++) for (int32 N = 0; N < 3; N++)
		if (DialBox(I, N, W).IsInside(P)) { (I ? TitlePower : TitleCost) = N; TitleConfirm = false; C->Sound(C->UiMove, .5f); return; }
	if (Title > 1 && X < 620) { Title = 1; TitleRow = 0; TitleConfirm = false; C->Sound(C->UiBack, .6f); } // a click on the side panel goes back
}

void UGenesisSession::DrawTitle(AWWHUD& H, float W, float K)
{
	if (Title == 9) return; // dev: -gxtitle=9 is a bare view of the map, for the pictures on the map cards
	// dev: -gxstart chooses "new game" on the first map by itself, through the call a click makes. A packaged game takes no
	// map on its command line, so this is how the road from the menu into the map is tried there (with -wwshot: no save).
	if (static bool bAuto = FParse::Param(FCommandLine::Get(), TEXT("gxstart")); bAuto && C->GetWorld()->GetTimeSeconds() > 3.f) { bAuto = false; Play(0, true); return; }
	using namespace GXC;
	auto Box = [&](float X, float Y, float Width, float Height, FLinearColor Color) { H.DrawRect(Color, X * K, Y * K, Width * K, Height * K); };
	auto Print = [&](const FString& V, float X, float Y, FLinearColor Color, float Size = 1.f) { H.Text(V, X, Y, Color, Size); };
	if (Forest && !C->GetWorld()->GetMapName().EndsWith(TEXT("ElectricDreams_Env"))) // the small title map is nothing to look at
	{
		const float Scale = FMath::Max(W / 1672.f, 1080.f / 941.f);
		H.DrawTexture(Forest, (W - 1672 * Scale) * K / 2, (1080 - 941 * Scale) * K / 2, 1672 * Scale * K, 941 * Scale * K, 0, 0, 1, 1);
	}
	Box(620, 0, W - 620, 1080, FLinearColor(0, .008, .012, Title == 1 ? .2f : .62f));
	Box(0, 0, 620, 1080, Ink);
	Box(620, 0, 3, 1080, Copper);
	Print(TEXT("G E N E S I S"), 80, 150, Copper, 2.5f);
	Print(TEXT("W I L D W O R K S"), 84, 232, Muted, .9f);
	Box(84, 286, 56, 3, Green);
	Print(GX("Boş əllərlə başla. Planeti bərpa et.", "Start with empty hands. Restore the planet.", "Boş ellerle başla. Gezegeni onar."), 84, 312, Text, .92f);

	const FString Lost = GX("Saxlanmış oyun açılmır: faylı zədələnib", "The saved game cannot be opened: its file is damaged", "Kayıtlı oyun açılmıyor: dosyası bozulmuş");
	if (SaveLost) Print(Lost, 84, 366, Red, .82f);

	static const TCHAR* Names[][3] = {
		{ TEXT("Davam et"), TEXT("Continue"), TEXT("Devam et") }, { TEXT("Yeni oyun"), TEXT("New game"), TEXT("Yeni oyun") },
		{ TEXT("Oyunu yüklə"), TEXT("Load game"), TEXT("Oyunu yükle") }, { TEXT("Dostuna qoşul"), TEXT("Join a friend"), TEXT("Arkadaşına katıl") },
		{ TEXT("Ayarlar"), TEXT("Settings"), TEXT("Ayarlar") },
		{ TEXT("Çıxış"), TEXT("Quit"), TEXT("Çıkış") } };
	const TArray<int32> Rows = TitleRows();
	for (int32 I = 0; I < Rows.Num(); I++)
	{
		const FBox2D R = RowBox(I);
		const int32 What = Rows[I];
		const bool On = Title == 1 ? I == TitleRow : What == (Title == 2 ? NewGame : LoadGame);
		Box(R.Min.X, R.Min.Y, R.GetSize().X, R.GetSize().Y, On ? Hot : Soft);
		if (On) Box(R.Min.X, R.Min.Y, 4, R.GetSize().Y, Copper);
		Print(Tr(Names[What][0], Names[What][1], Names[What][2]), R.Min.X + 24, R.Min.Y + 12, On ? Text : Muted, 1.1f);
	}
	Print(Title == 1 ? GX("↑ ↓  seç      Enter  təsdiq", "Up / Down  select      Enter  confirm", "↑ ↓  seç      Enter  onayla")
		: Title == 2 ? GX("↑ ↓  çətinlik      Enter  başla      Esc  geri", "Up / Down  difficulty      Enter  start      Esc  back", "↑ ↓  zorluk      Enter  başla      Esc  geri")
		: GX("Enter  davam et      Esc  geri", "Enter  continue      Esc  back", "Enter  devam et      Esc  geri"), 84, 1000, Muted, .8f);
	Print(FString(TEXT("v")) + WW_VERSION, 84, 1036, Muted, .7f);
	if (const FString How = FGXCoop::Get().Says(); How.Len() > 1) Print(How, 84, 380, Copper, .84f);
	if (ToastTime > 0) { Box(700, 900, 620, 52, Ink); Print(Toast, 724, 913, Red, .95f); }
	if (Title == 1) return;

	Print(Title == 2 ? GX("YENİ OYUN", "NEW GAME", "YENİ OYUN") : GX("SAXLANMIŞ OYUN", "LOAD GAME", "OYUNU YÜKLE"), 700, 96, Green, .9f);
	Print(Title == 2 ? GX("Necə oynamaq istəyirsən", "How do you want to play", "Nasıl oynamak istiyorsun") : GX("Davam etdiyin yer", "Where you left off", "Kaldığın yer"), 700, 130, Text, 1.7f);
	for (int32 I = 0; I < UE_ARRAY_COUNT(Maps); I++)
	{
		const FBox2D R = CardBox(I, W);
		const float CW = R.GetSize().X, Picture = CW * 9 / 16;
		const bool On = I == TitleRow, bSaved = !SaveInfo[I].IsEmpty();
		Box(R.Min.X, R.Min.Y, CW, R.GetSize().Y, Ink);
		if (MapArt[I]) H.DrawTexture(MapArt[I], R.Min.X * K, R.Min.Y * K, CW * K, Picture * K, 0, 0, 1, 1, FLinearColor(1, 1, 1, On || Title == 1 ? 1.f : .55f));
		else Box(R.Min.X, R.Min.Y, CW, Picture, Soft);
		float Y = R.Min.Y + Picture + 22;
		Print(FString::Printf(TEXT("%02d"), I + 1), R.Min.X + 24, Y + 6, On ? Copper : Muted, .9f);
		Print(Tr(Maps[I].Az, Maps[I].En, Maps[I].Tr), R.Min.X + 74, Y, On ? Text : Muted, 1.5f);
		// The note wraps by hand at the last space that fits the card.
		FString Note = Tr(Maps[I].AzNote, Maps[I].EnNote, Maps[I].TrNote);
		const int32 Fit = FMath::Max(18, int32(CW / 8.5f));
		for (Y += 58; !Note.IsEmpty(); Y += 30)
		{
			int32 Cut = Note.Len() <= Fit ? Note.Len() : Note.Left(Fit).Find(TEXT(" "), ESearchCase::IgnoreCase, ESearchDir::FromEnd);
			if (Cut <= 0) Cut = FMath::Min(Fit, Note.Len());
			Print(Note.Left(Cut), R.Min.X + 24, Y, Muted, .8f);
			Note = Note.Mid(Cut).TrimStart();
		}
		Y = R.Max.Y - 62;
		Box(R.Min.X + 24, Y - 14, CW - 48, 1, Soft);
		if (On && TitleConfirm) Print(SaveLost && !bSaved ? GX("Zədəli fayl kənara qoyulur, yeni oyun başlayır. Təsdiq: Enter", "The damaged file is put aside, a new game starts. Enter to confirm", "Bozuk dosya kenara konur, yeni oyun başlar. Onay: Enter")
			: bDropsOld ? GX("Bu oyun kənara qoyulur, ondan əvvəlki silinir. Təsdiq: Enter", "This game is put aside, the one before it is erased. Enter to confirm", "Bu oyun kenara konur, ondan önceki silinir. Onay: Enter")
			: GX("Bu oyun silinmir, \"Oyunu yüklə\"də qalır. Təsdiq: Enter", "This game is kept under \"Load game\". Enter to confirm", "Bu oyun silinmez, \"Oyunu yükle\"de kalır. Onay: Enter"), R.Min.X + 24, Y, Red, .82f);
		else Print(bSaved ? GX("Yaddaş", "Saved", "Kayıt") + TEXT("     ") + SaveInfo[I] : SaveLost ? Lost : GX("Yaddaş yoxdur. Klik: yeni oyun", "No save yet. Click starts a new game", "Kayıt yok. Tıkla: yeni oyun"), R.Min.X + 24, Y, bSaved ? Green : SaveLost ? Red : Muted, .82f);
		if (On) { Box(R.Min.X, R.Min.Y, CW, 4, Copper); Box(R.Min.X, R.Max.Y - 4, CW, 4, Copper); Box(R.Min.X, R.Min.Y, 4, R.GetSize().Y, Copper); Box(R.Max.X - 4, R.Min.Y, 4, R.GetSize().Y, Copper); }
	}
	const TArray<int32> Extras = TitleExtras();
	for (int32 N = 0; N < Extras.Num(); N++)
	{
		const bool On = TitleRow == UE_ARRAY_COUNT(Maps) + N, bAside = Extras[N] == 2;
		const FBox2D R = CardAt(UE_ARRAY_COUNT(Maps) + N, TitleCards(), W);
		const float CW = R.GetSize().X, Picture = Extras.Num() == 1 ? CW * 9 / 16 : 0, Y = R.Min.Y + Picture + 22;
		Box(R.Min.X, R.Min.Y, CW, R.GetSize().Y, Ink);
		if (MapArt[0] && Picture > 0) H.DrawTexture(MapArt[0], R.Min.X * K, R.Min.Y * K, CW * K, Picture * K, 0, 0, 1, 1, FLinearColor(.5f, .56f, .66f, On ? 1.f : .5f)); // the same island, late in the evening
		Print(bAside ? GX("Əvvəlki oyun", "The previous game", "Önceki oyun") : GX("Seçimdən əvvəl", "Before the choice", "Seçimden önce"), R.Min.X + 24, Y, On ? Text : Muted, 1.5f);
		Print(bAside ? GX("Yeni oyuna başlayanda kənara qoyulub.", "Put aside when a new game began.", "Yeni oyuna başlarken kenara kondu.") : GX("Sahildə, qayığın yanında.", "On the shore, by the boat.", "Kıyıda, teknenin yanında."), R.Min.X + 24, Y + 58, Muted, .8f);
		Print(bAside ? GX("Bunu açanda indiki oyun burada qalır.", "Open it and the present game waits here.", "Bunu açınca şimdiki oyun burada kalır.") : GX("Başqa cür də seçmək olar.", "One can choose the other way.", "Başka türlü de seçebilirsin."), R.Min.X + 24, Y + 88, Muted, .8f);
		Box(R.Min.X + 24, R.Max.Y - 76, CW - 48, 1, Soft);
		Print(On && TitleConfirm ? GX("Sonrakı oyunun üstünə yazılacaq. Təsdiq: Enter", "It replaces what you played since. Enter to confirm", "Sonraki oyunun yerine geçer. Onay: Enter") : GX("Yaddaş", "Saved", "Kayıt") + TEXT("     ") + (bAside ? PreviousInfo : BeforeInfo), R.Min.X + 24, R.Max.Y - 62, On ? TitleConfirm ? Red : Text : Muted, .82f);
		if (On) { Box(R.Min.X, R.Min.Y, CW, 4, Copper); Box(R.Min.X, R.Max.Y - 4, CW, 4, Copper); Box(R.Min.X, R.Min.Y, 4, R.GetSize().Y, Copper); Box(R.Max.X - 4, R.Min.Y, 4, R.GetSize().Y, Copper); }
	}
	for (int32 I = 0; Title == 2 && I < 4; I++)
	{
		const FBox2D R = ModeBox(I, W);
		const bool On = I < 3 && GXModes[I].Mode == TitleMode;
		const float MW = R.GetSize().X;
		if (I == 3)
		{
			Box(R.Min.X, R.Min.Y, MW, 112, Copper);
			Print(TitleConfirm ? GX("Köhnəni kənara qoy və başla", "Put the old one aside and start", "Eskisini kenara koy ve başla") : GX("Başla", "Start", "Başla"), R.Min.X + 28, R.Min.Y + 38, OnEmber, 1.5f);
			break;
		}
		Box(R.Min.X, R.Min.Y, MW, 106, On ? Hot : Ink);
		if (On) Box(R.Min.X, R.Min.Y, 4, 106, Copper);
		Print(Tr(GXModes[I].Az, GXModes[I].En, GXModes[I].Tr), R.Min.X + 28, R.Min.Y + 14, On ? Text : Muted, 1.35f);
		Print(Tr(GXModes[I].AzNote, GXModes[I].EnNote, GXModes[I].TrNote), R.Min.X + 28, R.Min.Y + 64, Muted, .82f);
	}
	for (int32 I = 0; Title == 2 && I < 2; I++)
	{
		const FBox2D First = DialBox(I, 0, W), Whole = CardBox(1, W);
		Box(Whole.Min.X, First.Min.Y, Whole.GetSize().X, 56, Ink);
		Print(I ? GX("Maşınların işlətdiyi güc", "Power that machines draw", "Makinelerin çektiği güç") : GX("Tikintinin qiyməti", "What building costs", "Yapıların maliyeti"), Whole.Min.X + 28, First.Min.Y + 16, Text, .92f);
		for (int32 N = 0; N < 3; N++)
		{
			const FBox2D R = DialBox(I, N, W);
			const bool On = (I ? TitlePower : TitleCost) == N;
			Box(R.Min.X, R.Min.Y + 6, R.GetSize().X - 6, 44, On ? Copper : Hot);
			Print(N == 0 ? TEXT("x 0.5") : N == 1 ? TEXT("x 1") : TEXT("x 2"), R.Min.X + (N == 0 ? 14 : 24), R.Min.Y + 15, On ? OnEmber : Text, .92f);
		}
	}
}
#undef GX

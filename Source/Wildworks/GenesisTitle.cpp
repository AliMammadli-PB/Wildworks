// The title screen: continue, new game (pick a map), load game, settings, quit. The world keeps turning behind it.
#include "Camera/CameraComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GenesisPaint.h"
#include "WWCharacter.h"
#include "WWText.h"
#include "WWSettings.h"
#include "GenesisCoop.h"
#include "GenesisLobby.h"
#include "WWVersion.h"
#include "Kismet/GameplayStatics.h"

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
	enum { Continue, NewGame, LoadGame, JoinFriend, Settings, Report, Quit };
	// Layout, in 1080-high units. Shared by drawing and clicking.
	// The first row is a card with the picture of the last game, when there is one.
	FBox2D RowBox(int32 I, bool bCard) { return bCard && !I ? FBox2D(FVector2D(98, 350), FVector2D(658, 476)) : FBox2D(FVector2D(98, (bCard ? 440 : 360) + 64 * I), FVector2D(658, (bCard ? 504 : 424) + 64 * I)); }
	FBox2D CardBox(int32 I, float W)
	{
		const float Each = (W - 192 - 40) / 2;
		return FBox2D(FVector2D(96 + I * (Each + 40), 210), FVector2D(96 + I * (Each + 40) + Each, 850));
	}
	// Beside the map, for a new game: four ways to play it, and the button that begins.
	struct FGXMode { int32 Mode; const TCHAR *Az, *En, *Tr, *AzNote, *EnNote, *TrNote; };
	const FGXMode GXModes[] = {
		{ 1, TEXT("Sakit"), TEXT("Calm"), TEXT("Sakin"), TEXT("Aclıq və soyuq yoxdur, heyvanlar hücum etmir."), TEXT("No hunger, no cold, and no animal attacks."), TEXT("Açlık ve soğuk yok, hayvanlar saldırmaz.") },
		{ 0, TEXT("Normal"), TEXT("Normal"), TEXT("Normal"), TEXT("Oyun necə düşünülübsə, elə."), TEXT("The game as it was meant."), TEXT("Oyun nasıl düşünüldüyse öyle.") },
		{ 2, TEXT("Çətin"), TEXT("Hard"), TEXT("Zor"), TEXT("Aclıq, soyuq və zərbələr bir yarım dəfə güclüdür."), TEXT("Hunger, cold and blows are half as strong again."), TEXT("Açlık, soğuk ve darbeler bir buçuk kat güçlü.") },
		{ 3, TEXT("Yaradıcı"), TEXT("Creative"), TEXT("Yaratıcı"), TEXT("Yığmadan və düzəltmədən istədiyini qur."), TEXT("Build what you like, gather and craft nothing."), TEXT("Toplamadan, üretmeden istediğini kur.") } };
	constexpr int32 GXWays = UE_ARRAY_COUNT(GXModes);
	FBox2D ModeBox(int32 I, float W) { const FBox2D R = CardBox(1, W); return I < GXWays ? FBox2D(FVector2D(R.Min.X, 210 + 90 * I), FVector2D(R.Max.X, 292 + 90 * I)) : FBox2D(FVector2D(R.Min.X, 738), FVector2D(R.Max.X, 850)); } // the last is the button
	FBox2D DialBox(int32 I, int32 N, float W) { const FBox2D R = CardBox(1, W); const float Each = 92, X = R.Max.X - Each * (3 - N); return FBox2D(FVector2D(X + 6, 576 + 74 * I), FVector2D(X + Each, 632 + 74 * I)); } // half, one, double: what building costs, what machines draw
}

TArray<int32> UGenesisSession::TitleRows() const
{
	TArray<int32> Rows;
	if (LastSlot()) Rows.Add(Continue);
	Rows.Append({ NewGame, LoadGame, JoinFriend, Settings, Report, Quit });
	return Rows;
}

void UGenesisSession::Play(int32 Index, bool Fresh, int32 N, bool bBefore)
{
	C->Sound(C->UiSelect, .7f);
	if (Fresh && TitleMode == 3) TitleCost = TitlePower = 1; // the two dials are not shown for it
	// The title screen stands in the small test map (GameDefaultMap), so the menu is up in seconds and the two-minute
	// Electric Dreams load happens once, after the choice. Started straight in a play map, no second load is needed.
	const bool bHere = UWorld::RemovePIEPrefix(C->GetWorld()->GetOutermost()->GetName()) == Maps[Index].Level;
	if (bHere && Title && !bBefore && (Fresh ? !bFromFile && Kept.IsValidIndex(N - 1) && !Kept[N - 1].bAny : bFromFile && N == SlotNo))
	{
		SlotNo = N;
		Title = 0;
		if (Fresh) { S->Mode = TitleMode; S->CostX = GXTimes(TitleCost); S->PowerX = GXTimes(TitlePower); Price(); Provide(); S->Awakened |= S->Ample(); }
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
	const FString Asks = Fresh ? FString::Printf(TEXT("game=/Script/Wildworks.WWGameMode?gxplay?gxfresh?gxslot=%d?gxmode=%d?gxcost=%d?gxpower=%d"), N, TitleMode, TitleCost, TitlePower)
		: FString::Printf(TEXT("game=/Script/Wildworks.WWGameMode?gxplay?gxslot=%d%s"), N, bBefore ? TEXT("?gxbefore") : TEXT(""));
	UWWUserSettings::Calm([Who = TWeakObjectPtr<AWWCharacter>(C), Level = FName(Maps[Index].Level), Asks] { if (Who.IsValid()) UGameplayStatics::OpenLevel(Who.Get(), Level, true, Asks); }); // out of play the made-up frames end first
}

void UGenesisSession::TitleTurn(int32 Way)
{
	int32 At = 0;
	while (GXModes[At].Mode != TitleMode) At++;
	TitleMode = GXModes[(At + Way + GXWays) % GXWays].Mode;
	TitleConfirm = false;
	C->Sound(C->UiMove, .5f);
}

void UGenesisSession::TitleKey(int32 Key)
{
	if (Title == 3 || Title == 4) { SlotKey(Key); return; }
	if (Title == 2 && UE_ARRAY_COUNT(Maps) == 1 && (Key == 3 || Key == 10 || Key == 11 || Key == 12)) { TitleTurn(Key == 3 || Key == 12 ? 1 : -1); return; }
	const int32 Count = Title == 1 ? TitleRows().Num() : UE_ARRAY_COUNT(Maps);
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
		case Continue: Play(0, false, LastSlot()); break; // the one saved last
		case NewGame: Title = 2; TitleRow = 0; break;
		case LoadGame: Title = 3; TitleRow = FMath::Max(0, LastSlot() - 1); break;
		case JoinFriend: OpenLobby(true); break;
		case Settings: OpenSettings(true); break;
		case Report: C->OpenReport(); break;
		case Quit: FPlatformMisc::RequestExit(false); break;
		}
		return;
	}
	// A new game never takes a place that is in use: the first free one, or the player says which.
	if (const int32 Free = FreeSlot()) { Play(TitleRow, true, Free); return; }
	Title = 4; TitleRow = 0; TitleConfirm = false;
	C->Sound(C->UiMove, .6f);
}

void UGenesisSession::TitleClick(float X, float Y, float W)
{
	const FVector2D P(X, Y);
	if (Title == 3 || Title == 4) { SlotClick(X, Y, W); return; }
	const int32 Count = Title == 1 ? TitleRows().Num() : UE_ARRAY_COUNT(Maps);
	for (int32 I = 0; I < Count; I++)
		if ((Title == 1 ? RowBox(I, LastSlot() > 0) : CardBox(I, W)).IsInside(P))
		{
			if (TitleRow != I) TitleConfirm = false;
			TitleRow = I;
			TitleChoose();
			return;
		}
	for (int32 I = 0; Title == 2 && I <= GXWays; I++)
		if (ModeBox(I, W).IsInside(P))
		{
			if (I == GXWays) TitleChoose();
			else if (TitleMode != GXModes[I].Mode) { TitleMode = GXModes[I].Mode; TitleConfirm = false; C->Sound(C->UiMove, .5f); }
			return;
		}
	for (int32 I = 0; Title == 2 && TitleMode != 3 && I < 2; I++) for (int32 N = 0; N < 3; N++)
		if (DialBox(I, N, W).IsInside(P)) { (I ? TitlePower : TitleCost) = N; TitleConfirm = false; C->Sound(C->UiMove, .5f); return; }
}

void UGenesisSession::DrawTitle(AWWHUD& H, float W, float K)
{
	if (Title == 9) return; // dev: -gxtitle=9 is a bare view of the map, for the pictures on the map cards
	// dev: -gxstart chooses "new game" on the first map by itself, through the call a click makes. A packaged game takes no
	// map on its command line, so this is how the road from the menu into the map is tried there (with -wwshot: no save).
	if (static bool bAuto = FParse::Param(FCommandLine::Get(), TEXT("gxstart")); bAuto && C->GetWorld()->GetTimeSeconds() > 3.f) { bAuto = false; if (FreeSlot()) Play(0, true, FreeSlot()); return; }
	if (Title > 2) { DrawSlots(H, W, K); return; }
	using namespace GXC;
	FGXPaint P(H, W, K);
	DrawBack(H, W, K);
	const FString Version = FString(TEXT("v")) + WW_VERSION;
	FVector2D Mouse;
	const bool bMoved = MouseMoved(H, K, Mouse);
	auto Told = [&] { if (ToastTime > 0) { const float Long = P.Long(Toast, 20); P.Box(W / 2 - Long / 2 - 28, 900, Long + 56, 54, Panel); P.Write(Toast, W / 2, 927, 20, Red, nullptr, 1); } };
	if (Title == 1)
	{
		P.Across(0, W * .3, 0, 1080, Hex(0x060A10, .93f), Hex(0x060A10, .69f)); P.Across(W * .3, W * .62, 0, 1080, Hex(0x060A10, .69f), Hex(0x060A10, 0));
		P.Down(0, W, 842, 1080, Hex(0x060A10, 0), Hex(0x060A10, .8f));
		P.Write(TEXT("23:16"), 92, 160, 124, Text, TEXT("Bold"));
		P.Across(98, 652, 284, 286, Copper, Hex(0xF28A3C, 0));
        float X = 98;
		for (const TCHAR Letter : Tr(TEXT("YEDDİ DİŞ ADASI"), TEXT("ISLE OF SEVEN TEETH"), TEXT("YEDİ DİŞ ADASI"))) X += P.Write(FString::Chr(Letter), X, 240, 30, Copper, TEXT("SemiBold")) + 13;
		static const TCHAR* Names[][3] = {
			{ TEXT("Davam et"), TEXT("Continue"), TEXT("Devam et") }, { TEXT("Yeni oyun"), TEXT("New game"), TEXT("Yeni oyun") },
			{ TEXT("Oyunu yüklə"), TEXT("Load game"), TEXT("Oyunu yükle") },
			{ TEXT("Dostlar"), TEXT("Friends"), TEXT("Arkadaşlar") }, { TEXT("Ayarlar"), TEXT("Settings"), TEXT("Ayarlar") },
			{ TEXT("Problem bildir"), TEXT("Report a problem"), TEXT("Sorun bildir") },
			{ TEXT("Çıxış"), TEXT("Quit"), TEXT("Çıkış") } };
		const TArray<int32> Rows = TitleRows();
		const int32 Last = LastSlot();
		for (int32 I = 0; bMoved && I < Rows.Num(); I++) if (RowBox(I, Last > 0).IsInside(Mouse)) TitleRow = I;
		for (int32 I = 0; I < Rows.Num(); I++)
		{
			const FBox2D R = RowBox(I, Last > 0);
			const FString Says = Tr(Names[Rows[I]][0], Names[Rows[I]][1], Names[Rows[I]][2]);
			const bool On = I == TitleRow;
			if (Rows[I] != Continue)
			{
				DrawChoice(P, R, Says, On);
				if (Rows[I] == JoinFriend) P.Squeeze(Lobby->News(), R.Max.X + 20, R.GetCenter().Y, 20, 620, Copper);
				continue;
			}
			const FGXKept& G = Kept[Last - 1];
			const FBox2D Seen(R.Min, FVector2D(R.Min.X + 224, R.Max.Y));
			UTexture2D* Art = SlotArt.IsValidIndex(Last - 1) ? SlotArt[Last - 1].Get() : nullptr;
			P.Box(R, Hex(0x0B1114, .79f));
			if (On) P.Across(Seen.Max.X, R.Max.X, R.Min.Y, R.Max.Y, Hex(0xF28A3C, .3f), Hex(0xF28A3C, 0));
			P.Picture(Art ? Art : MapArt.IsValidIndex(0) ? MapArt[0].Get() : nullptr, Seen);
			if (On) P.Box(R.Min.X, R.Min.Y, 5, R.GetSize().Y, Copper);
			P.Write(Says, R.Min.X + 252, R.Min.Y + 36, 42, On ? FLinearColor::White : Hex(0xC3CECD), TEXT("SemiBold"));
			P.Write(FString::Printf(TEXT("%s %d, %s %d"), *GX("Dövr", "Era", "Çağ"), G.Era + 1, *GX("gün", "day", "gün"), FMath::FloorToInt32((G.Time / 180 + 8) / 24) + 1), R.Min.X + 252, R.Min.Y + 76, 19, Text);
			P.Squeeze(FString::Printf(TEXT("Slot %d, "), Last) + Played(G.Played), R.Min.X + 252, R.Min.Y + 102, 19, 296, Smoky);
		}
		if (SaveLost) P.Write(GX("Saxlanmış oyunlardan biri açılmır: faylı zədələnib", "One of the saved games cannot be opened: its file is damaged", "Kayıtlı oyunlardan biri açılmıyor: dosyası bozulmuş"), 98, 956, 19, Red);
		else if (Kept.ContainsByPredicate([](const FGXKept& G) { return G.bNewer; })) P.Write(GX("Saxlanmış oyunlardan biri daha yeni versiyanındır, burada açılmır", "One of the saved games is from a newer version and cannot be opened here", "Kayıtlı oyunlardan biri daha yeni bir sürümden, burada açılmıyor"), 98, 956, 19, Copper);
		P.Write(Version, W - 64, 1026, 18, Smoky, nullptr, 2);
		P.Write(TEXT("NVIDIA DLSS © NVIDIA Corporation"), W - 64, 1050, 14, Smoky, nullptr, 2); // its licence wants to be named where the game names itself
		P.Write(GX("Bəzi filmlər süni intellektlə hazırlanıb: LTX-2.5, Kling", "Some of the films were made with AI: LTX-2.5, Kling", "Bazı filmler yapay zekâ ile yapıldı: LTX-2.5, Kling"), W - 64, 1068, 13, Smoky, nullptr, 2); // so does LTX's
		Told();
		DrawTaps(P, 96, { { TEXT("Up|Down"), GX("Seç", "Select", "Seç"), 0 }, { TEXT("Enter"), GX("Təsdiq", "Confirm", "Onayla"), 9 } });
		return;
	}

	P.Box(0, 0, W, 1080, Hex(0x0A1013, .84f));
	P.Write(GX("Yeni oyun", "New game", "Yeni oyun"), 96, 76, 54, Text, TEXT("Bold"));
	P.Write(GX("Necə oynamaq istəyirsən?", "How do you want to play?", "Nasıl oynamak istiyorsun?"), 98, 132, 20, Smoky);
	for (int32 I = 0; I < UE_ARRAY_COUNT(Maps); I++)
	{
		const FBox2D R = CardBox(I, W);
		const float CW = R.GetSize().X, Picture = FMath::Min(CW * 9 / 16, 440.f);
		P.Box(R, Panel);
		P.Picture(MapArt.IsValidIndex(I) ? MapArt[I].Get() : nullptr, FBox2D(R.Min, FVector2D(R.Max.X, R.Min.Y + Picture)));
		float Y = R.Min.Y + Picture + 38;
		P.Write(Tr(Maps[I].Az, Maps[I].En, Maps[I].Tr), R.Min.X + 28, Y, 36, Text, TEXT("SemiBold"));
		Y += 38;
		for (const FString& Note : P.Lines(Tr(Maps[I].AzNote, Maps[I].EnNote, Maps[I].TrNote), 19, CW - 56)) { P.Write(Note, R.Min.X + 28, Y, 19, Smoky); Y += 27; }
		P.Box(R.Min.X + 28, R.Max.Y - 56, CW - 56, 1, Dim);
		const int32 Free = FreeSlot();
		P.Squeeze(Free ? FString::Printf(TEXT("Slot %d "), Free) + GX("boşdur, yeni oyun ora yazılacaq", "is free, the new game goes there", "boş, yeni oyun oraya yazılacak") : GX("Bütün slotlar doludur, birini seçəcəksən", "All slots are taken, you will pick one", "Bütün slotlar dolu, birini seçeceksin"), R.Min.X + 28, R.Max.Y - 28, 19, CW - 56, Free ? Green : Copper);
	}
	for (int32 I = 0; I <= GXWays; I++)
	{
		const FBox2D R = ModeBox(I, W);
		const float MW = R.GetSize().X;
		const bool bOver = R.IsInside(MouseWas);
		if (I == GXWays)
		{
			P.Box(R, bOver ? Hex(0xFFA25C) : Copper);
			P.Write(GX("Başla", "Start", "Başla"), R.Min.X + 32, R.GetCenter().Y, 48, OnEmber, TEXT("SemiBold"));
			break;
		}
		const bool On = GXModes[I].Mode == TitleMode;
		P.Box(R, Panel);
		if (On) { P.Box(R, Glow); P.Box(R.Min.X, R.Min.Y, 5, R.GetSize().Y, Copper); }
		else if (bOver) P.Box(R, Hair);
		P.Write(Tr(GXModes[I].Az, GXModes[I].En, GXModes[I].Tr), R.Min.X + 32, R.Min.Y + 27, 30, On ? FLinearColor::White : Hex(0xC3CECD), TEXT("SemiBold"));
		P.Squeeze(Tr(GXModes[I].AzNote, GXModes[I].EnNote, GXModes[I].TrNote), R.Min.X + 32, R.Min.Y + 59, 19, MW - 60, Smoky);
	}
	if (TitleMode == 3)
	{
		const FBox2D First = DialBox(0, 0, W), Whole = CardBox(1, W);
		P.Box(Whole.Min.X, First.Min.Y, Whole.GetSize().X, 130, Panel);
		float Y = First.Min.Y + 28;
		for (const FString& Note : { GX("Bütün dövrlər və maşınlar açıqdır.", "All eras and all machines are open.", "Bütün çağlar ve makineler açık."), GX("Çanta həmişə doludur, heç nə sənə zərər vermir.", "The pack is always full and nothing can hurt you.", "Çanta hep dolu, hiçbir şey sana zarar vermez."),
			GX("Maşınlara elektrik və xammal yenə lazımdır.", "Machines still need power and raw material.", "Makinelere elektrik ve ham madde yine gerekli.") }) { P.Squeeze(Note, Whole.Min.X + 32, Y, 19, Whole.GetSize().X - 60, Text); Y += 37; }
	}
	for (int32 I = 0; TitleMode != 3 && I < 2; I++)
	{
		const FBox2D First = DialBox(I, 0, W), Whole = CardBox(1, W);
		P.Box(Whole.Min.X, First.Min.Y, Whole.GetSize().X, 56, Panel);
		P.Write(I ? GX("Maşınların işlətdiyi güc", "Power that machines draw", "Makinelerin çektiği güç") : GX("Tikintinin qiyməti", "What building costs", "Yapıların maliyeti"), Whole.Min.X + 32, First.Min.Y + 28, 20, Text);
		for (int32 N = 0; N < 3; N++)
		{
			const FBox2D D = DialBox(I, N, W), B(D.Min + FVector2D(0, 8), D.Max - FVector2D(8, 8));
			const bool On = (I ? TitlePower : TitleCost) == N;
			P.Box(B, On ? Copper : Dim);
			P.Write(N == 0 ? TEXT("0.5x") : N == 1 ? TEXT("1x") : TEXT("2x"), B.GetCenter().X, B.GetCenter().Y, 22, On ? OnEmber : Text, TEXT("SemiBold"), 1);
		}
	}
	Told();
	DrawTaps(P, 96, { { TEXT("Up|Down"), GX("Çətinlik", "Difficulty", "Zorluk"), 0 }, { TEXT("Enter"), GX("Başla", "Start", "Başla"), 9 }, { TEXT("Esc"), GX("Geri", "Back", "Geri"), 15 } });
}
#undef GX

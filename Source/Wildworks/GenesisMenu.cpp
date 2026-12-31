// The menu that Escape opens: the pause page and the settings. The title screen (GenesisTitle.cpp) and the page of the sixteen
// places (GenesisSlots.cpp) are drawn with the same hand (GenesisPaint.h).
// The settings leave the right side of the screen free: what is changed is seen there at once, in the stopped game itself.
#include "GenesisPaint.h"
#include "GenesisCoop.h"
#include "GenesisLobby.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWSettings.h"
#include "WWText.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/GameViewportClient.h"
#include "HAL/FileManager.h"
#include "ImageUtils.h"
#include "Async/Async.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "Kismet/GameplayStatics.h"

#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

static TFuture<void>& GXPictured=*new TFuture<void>; // the picture that is being made small. Never taken apart: at the program's very end the engine's events are gone already, and it crashed there (777003)

UFont* GXTitleFont()
{
	// A UFont, because the canvas silently leaves out every word whose font is none (FCanvasSimpleTextItem::HasValidText). Kept for good on purpose.
	static UFont* const Font=[]()->UFont*
	{
		const FString Folder=FPaths::ProjectContentDir()/TEXT("Genesis/Fonts/BarlowCondensed-");
		UFont* Made=NewObject<UFont>(GetTransientPackage(),TEXT("GXTitleFont"));
		Made->FontCacheType=EFontCacheType::Runtime;
		for (const TCHAR* Weight:{TEXT("Medium"),TEXT("SemiBold"),TEXT("Bold")})
		{
			const FString File=Folder+Weight+TEXT(".ttf");
			if (!FPaths::FileExists(File)) {UE_LOG(LogTemp,Warning,TEXT("GENESIS MENU no font at %s"),*File);return nullptr;}
			Made->GetMutableInternalCompositeFont().DefaultTypeface.AppendFont(Weight,File,EFontHinting::Default,EFontLoadingPolicy::LazyLoad);
		}
		Made->AddToRoot();
		return Made;
	}();
	return Font;
}

// ---- where everything stands. Drawing, clicking and the arrow keys all read it here.
namespace
{
	enum {Resume,Share,SaveGame,LoadGame,Options,Report,TitleScreen,Leave,PauseRows};
	constexpr double RowsX=96,RowsY=200,RowsWide=1040,RowsEnd=972;
	struct FGXRow {int32 I;FBox2D B;bool bNarrow;}; // a row of WWSettingRows() and its place; a heading too
	FBox2D PauseBox(int32 I) {return FBox2D(FVector2D(98,300+64*I),FVector2D(658,364+64*I));}
	bool IsPage(const FWWSettingRow& R) {return !R.Change&&!R.bGroup;}
	int32 TopOf(const TArray<FWWSettingRow>& Rows,int32 Index) // the heading its page begins with
	{
		int32 Page=0;
		for (int32 I=0;I<=Index&&I<Rows.Num();I++) if (IsPage(Rows[I])) Page=I;
		return Page;
	}
	TArray<int32> Pages(const TArray<FWWSettingRow>& Rows) {TArray<int32> Out;for (int32 I=0;I<Rows.Num();I++) if (IsPage(Rows[I])) Out.Add(I);return Out;}
	TArray<FGXRow> Laid(const TArray<FWWSettingRow>& Rows,int32 Page)
	{
		TArray<FGXRow> Out;
		const bool bAll=UWWUserSettings::Get()->bAllRows;
		auto Off=[&](int32 I) {return Rows[I].bFine&&!bAll;}; // left out: the game sets it by itself
		int32 End=Page+1,Cards=0,Plain=0,Grouped=0;
		bool bGroup=false;
		for (;End<Rows.Num()&&!IsPage(Rows[End]);End++) if (!Off(End)) {bGroup|=Rows[End].bGroup;if (Rows[End].bCard) Cards++;else (bGroup?Grouped:Plain)++;}
		double Y=RowsY;
		if (Cards)
		{
			const double Each=(RowsWide-10*(Cards-1))/Cards;
			for (int32 I=Page+1,N=0;I<End;I++) if (Rows[I].bCard) {const double X=RowsX+N++*(Each+10);Out.Add({I,FBox2D(FVector2D(X,Y),FVector2D(X+Each,Y+60)),true});}
			Y+=76;
		}
		if (!Grouped)
		{
			const double Step=FMath::Min(50.,(RowsEnd-Y)/FMath::Max(1,Plain));
			for (int32 I=Page+1;I<End;I++) if (!Rows[I].bCard&&!Off(I)) {Out.Add({I,FBox2D(FVector2D(RowsX,Y),FVector2D(RowsX+RowsWide,Y+Step)),false});Y+=Step;}
			return Out;
		}
		// Groups flow into two columns; the second begins with the group that passes the half.
		TArray<int32> Heads;
		int32 First=Page+1;
		while (First<End&&Rows[First].bCard) First++; // the cards have their place already
		for (int32 I=First;I<End;I++) if (Rows[I].bGroup) Heads.Add(I);
		int32 Break=End;
		for (int32 N=1;N<Heads.Num();N++) if (FMath::Abs(2*(Heads[N]-First)-Grouped)<FMath::Abs(2*(Break-First)-Grouped)) Break=Heads[N];
		const double Units=FMath::Max(Break-First,End-Break)+.3*Heads.Num(); // a heading stands a little off the group before it
		const double Step=FMath::Min(46.,(RowsEnd-Y)/Units),Wide=(RowsWide-40)/2;
		double At=Y,X=RowsX;
		for (int32 I=First;I<End;I++)
		{
			if (Off(I)) continue;
			if (I==Break) {At=Y;X+=Wide+40;}
			else if (Rows[I].bGroup&&I>First) At+=.3*Step;
			Out.Add({I,FBox2D(FVector2D(X,At),FVector2D(X+Wide,At+Step)),true});At+=Step;
		}
		return Out;
	}
	// The part of a row where its value is moved: notches, a bar, or the two arrows.
	FBox2D TrackOf(const FBox2D& B,bool bNarrow) {return FBox2D(FVector2D(B.Max.X-(bNarrow?250:450),B.Min.Y),FVector2D(B.Max.X-(bNarrow?92:136),B.Max.Y));}
	// The list that has rolled down from a row. What stands in it is asked once, when it opens: the screen takes its time to name all it has.
	struct FGXRoll {int32 Row=-1,At=0,Now=0,Top=0;TArray<FString> Names;} GXRolled;
	constexpr int32 RollMost=12;constexpr double RollHigh=40;
	void Unroll(const FWWSettingRow& R,int32 I)
	{
		GXRolled.Names=R.Names();
		if (GXRolled.Names.IsEmpty()) return;
		GXRolled.Row=I;GXRolled.At=GXRolled.Now=FMath::Clamp(R.At(),0,GXRolled.Names.Num()-1);
		GXRolled.Top=FMath::Clamp(GXRolled.At-RollMost/2,0,FMath::Max(0,GXRolled.Names.Num()-RollMost));
	}
	void RollTo(int32 At) // and the lines that are seen go along
	{
		GXRolled.At=FMath::Clamp(At,0,GXRolled.Names.Num()-1);
		GXRolled.Top=FMath::Clamp(GXRolled.Top,GXRolled.At-RollMost+1,GXRolled.At);
	}
	FBox2D RollBox(const TArray<FGXRow>& All) // under its row, or over it where there is no room
	{
		const FGXRow* Its=All.FindByPredicate([](const FGXRow& R){return R.I==GXRolled.Row;});
		if (!Its) return FBox2D(FVector2D::ZeroVector,FVector2D::ZeroVector);
		const double High=RollHigh*FMath::Min(RollMost,GXRolled.Names.Num()),From=TrackOf(Its->B,Its->bNarrow).Min.X-20;
		const double Y=Its->B.Max.Y+High>990?Its->B.Min.Y-High:Its->B.Max.Y;
		return FBox2D(FVector2D(From,Y),FVector2D(Its->B.Max.X,Y+High));
	}
	FIntVector KeepShow=FIntVector::ZeroValue; // beside KeepSize and KeepMode: the size and rate of the full screen
	const TCHAR* const CardWords[][3]={{TEXT("oyun özü seçir"),TEXT("the game chooses"),TEXT("oyun seçer")},{TEXT("zəif kompüter"),TEXT("weak computer"),TEXT("zayıf bilgisayar")},{TEXT("çox FPS"),TEXT("many FPS"),TEXT("çok FPS")},{TEXT("ən gözəl görüntü"),TEXT("the finest picture"),TEXT("en güzel görüntü")}};
}

// ---- keys and clicks
void UGenesisSession::OpenSettings(bool bOpen)
{
	bSettings=bOpen;GXRolled.Row=-1;
	if (Title) C->bMenu=bOpen;
	if (bOpen) return;
	WWKeyWait=NAME_None;Drag=-1;
	C->Sound(C->UiBack,.6f);
}
void UGenesisSession::PauseChoose()
{
	C->Sound(C->UiSelect,.6f);
	switch (PauseRow)
	{
	case Resume: Command(15);break;
	case Share: OpenLobby(true);break;
	case SaveGame: if (bGuest) Save(true);else OpenSlots(false);break; // a guest's place is on the friend's PC
	case LoadGame: OpenSlots(true);break;
	case Options: OpenSettings(true);break;
	case Report: C->OpenReport();break;
	case TitleScreen: if (MayLeave()) ToTitle();break;
	case Leave: if (MayLeave()) FPlatformMisc::RequestExit(false);break;
	}
}
void UGenesisSession::SettingsPage(int32 Way)
{
	const auto& Rows=WWSettingRows();
	const TArray<int32> All=Pages(Rows);
	if (All.IsEmpty()) return;
	OpenPage(All[(FMath::Max(0,All.IndexOfByKey(TopOf(Rows,C->MenuRow)))+Way+All.Num())%All.Num()]);
}
void UGenesisSession::OpenPage(int32 Head)
{
	const auto& Rows=WWSettingRows();
	for (int32 I=Head+1;I<Rows.Num()&&!IsPage(Rows[I]);I++) if (Rows[I].Change) {C->MenuRow=I;break;}
	C->Sound(C->UiMove,.5f);
}
// A row takes its step. If the picture could be lost by it, the menu asks whether to keep it.
void UGenesisSession::Turn(int32 I,int32 Way)
{
	const auto& Rows=WWSettingRows();
	if (!Rows.IsValidIndex(I)||!Rows[I].Change||!Way||(Way==MIN_int32&&!Rows[I].Reset)) return;
	auto* Set=UWWUserSettings::Get();
	if (Way!=MIN_int32&&Rows[I].Idle&&Rows[I].Idle()) {C->Sound(C->UiBack,.4f);return;}
	const FIntPoint Had=Set->GetScreenResolution();
	const EWindowMode::Type Mode=Set->GetFullscreenMode();
	const FIntVector Show=Set->Shown();
	if (Way==MIN_int32) Rows[I].Reset(); // back to its first value: asked about like any other change
	else if (Rows[I].Pick&&GXRolled.Row==I) {const int32 At=GXRolled.At;GXRolled.Row=-1;if (At!=GXRolled.Now) Rows[I].Pick(At);}
	else Rows[I].Change(Way);
	C->Sound(C->UiMove,.45f);
	if (Rows[I].bAsk&&(Had!=Set->GetScreenResolution()||Mode!=Set->GetFullscreenMode()||Show!=Set->Shown()))
	{
		if (KeepUntil<=0) {KeepSize=Had;KeepMode=int32(Mode);KeepShow=Show;} // several steps in a row go back to the first
		KeepUntil=FPlatformTime::Seconds()+15;
	}
}
void UGenesisSession::Keep(bool bYes)
{
	if (KeepUntil<=0) return;
	KeepUntil=0;
	C->Sound(bYes?C->UiSelect:C->UiBack,.6f);
	if (bYes) return;
	auto* Set=UWWUserSettings::Get();
	Set->SetScreenResolution(KeepSize);Set->SetFullscreenMode(EWindowMode::Type(KeepMode));
	UWWUserSettings::Calm([Set]
	{
		if (Set->GetFullscreenMode()==EWindowMode::Windowed) Set->UseHz(); // the screen first, then the window on it
		Set->ApplyResolutionSettings(false);
	});
	Set->ShowAt(KeepShow); // saves too
}
// 27, 28 and 29: the page before, the next one, back to the first value; 30 the left arrow.
// True: it was meant for the menu. False for the Escape that closes it, and for what works everywhere.
bool UGenesisSession::MenuKey(int32 Key)
{
	if (!WWKeyWait.IsNone()) {if (Key==15) WWKeyWait=NAME_None;return true;}
	if (KeepUntil>0) {if (Key==9||Key==1) Keep(true);else if (Key==15||Key==10) Keep(false);return true;}
	if (Key==13||Key==14) return false; // saving and the frame counter work here too
	if (!bSettings)
	{
		if (Key==15||Key==10) return false;
		if (Key==11||Key==12) {PauseRow=(PauseRow+(Key==12?1:PauseRows-1))%PauseRows;C->Sound(C->UiMove,.5f);}
		else if (Key==9) PauseChoose();
		return true;
	}
	const auto& Rows=WWSettingRows();
	if (GXRolled.Row>=0)
	{
		if (Key==11||Key==12) {RollTo(GXRolled.At+(Key==12?1:-1));C->Sound(C->UiMove,.35f);}
		else if (Key==27||Key==28) {RollTo(GXRolled.At+(Key==28?RollMost:-RollMost));C->Sound(C->UiMove,.35f);}
		else if (Key==9) Turn(GXRolled.Row,1);
		else if (Key==15||Key==10||Key==30) {GXRolled.Row=-1;C->Sound(C->UiBack,.4f);}
		return true;
	}
	if (Key==15||Key==10) {OpenSettings(false);return true;}
	C->MenuRow=FMath::Clamp(C->MenuRow,0,Rows.Num()-1);
	const TArray<FGXRow> All=Laid(Rows,TopOf(Rows,C->MenuRow));
	const FGXRow* Now=All.FindByPredicate([&](const FGXRow& R){return R.I==C->MenuRow;});
	if (!Now) return true;
	const FVector2D At=Now->B.GetCenter();
	// The nearest row that way; up and down go round at the ends.
	auto Go=[&](bool bAcross,int32 Way)
	{
		const FGXRow* Best=nullptr;
		double Least=1e9;
		for (int32 Round=0;Round<(bAcross?1:2)&&!Best;Round++)
			for (const FGXRow& R:All)
			{
				if (!Rows[R.I].Change||R.I==C->MenuRow) continue;
				const FVector2D D=R.B.GetCenter()-At;
				const double Off=bAcross?FMath::Abs(D.Y):FMath::Max(0.,FMath::Max(R.B.Min.X-At.X,At.X-R.B.Max.X));
				double Far=(bAcross?D.X:D.Y)*Way;
				if (Round) Far+=2000;
				if (Far<8) continue;
				if (const double Sum=Far+Off*8;Sum<Least) {Least=Sum;Best=&R;}
			}
		if (Best&&(!bAcross||FMath::Abs(Best->B.GetCenter().Y-At.Y)<200)) {C->MenuRow=Best->I;C->Sound(C->UiMove,.5f);}
	};
	const FWWSettingRow& Row=Rows[C->MenuRow];
	const bool bOnce=Row.bCard||!Row.Key.IsNone()||Row.Value()==WWT(TEXT("press right arrow"));
	if (Key==11||Key==12) Go(false,Key==12?1:-1);
	else if (Row.Names&&(Key==3||Key==30||Key==9))
	{
		if (Row.Idle&&Row.Idle()) C->Sound(C->UiBack,.4f);
		else {Unroll(Row,C->MenuRow);C->Sound(C->UiSelect,.4f);}
	}
	else if (Key==3||Key==30) {if (bOnce) Go(true,Key==3?1:-1);else Turn(C->MenuRow,Key==3?1:-1);}
	else if (Key==9) {if (bOnce||Row.Switch) Turn(C->MenuRow,1);}
	else if (Key==27) SettingsPage(-1);
	else if (Key==28) SettingsPage(1);
	else if (Key==29&&Row.Reset) Turn(C->MenuRow,MIN_int32);
	return true;
}
void UGenesisSession::MenuClick(float X,float Y,float W)
{
	const FVector2D P(X,Y);
	if (!WWKeyWait.IsNone()||KeepUntil>0) return;
	if (!bSettings)
	{
		for (int32 I=0;I<PauseRows;I++) if (PauseBox(I).IsInside(P)) {PauseRow=I;PauseChoose();return;}
		return;
	}
	const auto& Rows=WWSettingRows();
	if (GXRolled.Row>=0) // one of the list, a page of it on the bar at its right, or beside it: it rolls up again
	{
		const FBox2D L=RollBox(Laid(Rows,TopOf(Rows,GXRolled.Row)));
		if (!L.IsInside(P)) {GXRolled.Row=-1;C->Sound(C->UiBack,.4f);return;}
		if (GXRolled.Names.Num()>RollMost&&X>L.Max.X-22) {RollTo(FMath::RoundToInt32((Y-L.Min.Y)/L.GetSize().Y*(GXRolled.Names.Num()-1)));return;}
		RollTo(GXRolled.Top+int32((Y-L.Min.Y)/RollHigh));Turn(GXRolled.Row,1);
		return;
	}
	for (int32 I=0;I<PageBoxes.Num();I++) if (PageBoxes[I].IsInside(P)) {OpenPage(Pages(Rows)[I]);return;}
	for (const FGXRow& R:Laid(Rows,TopOf(Rows,C->MenuRow)))
	{
		const FWWSettingRow& Row=Rows[R.I];
		if (!Row.Change||!R.B.IsInside(P)) continue;
		C->MenuRow=R.I;
		const FBox2D T=TrackOf(R.B,R.bNarrow);
		if (Row.Idle&&Row.Idle()) {C->Sound(C->UiBack,.4f);return;}
		if (Row.Names) {Unroll(Row,R.I);C->Sound(C->UiSelect,.4f);}
		else if (Row.Set) {if (X>T.Min.X-12&&X<T.Max.X+12) {Drag=R.I;DragBar(X,W);}}
		else if (Row.Level) {if (X>T.Min.X-6&&X<T.Max.X+6) Turn(R.I,FMath::Clamp(int32((X-T.Min.X)/T.GetSize().X*5),0,4)-Row.Level());}
		else if (Row.bCard||!Row.Key.IsNone()||Row.Switch) Turn(R.I,1);
		else if (X>T.Min.X-20) Turn(R.I,X<T.Min.X+60?-1:1); // the arrow at the left goes back
		return;
	}
}
void UGenesisSession::DragBar(float X,float W)
{
	const auto& Rows=WWSettingRows();
	for (const FGXRow& R:Laid(Rows,TopOf(Rows,Drag)))
		if (R.I==Drag) {const FBox2D T=TrackOf(R.B,R.bNarrow);Rows[Drag].Set(FMath::Clamp(float((X-T.Min.X)/T.GetSize().X),0.f,1.f));return;}
}
// The row under the mouse is the chosen one, but only when the mouse has moved: the arrow keys must not be pulled back by a mouse at rest.
bool UGenesisSession::MouseMoved(const AWWHUD& H,float K,FVector2D& P)
{
	const auto* PC=Cast<APlayerController>(C->GetController());
	float X,Y;
	if (!PC||!WWMouse(PC,X,Y)) return false;
	P=FVector2D(X,Y)/K;
	if (Lobby->EdgeOver(P)) return false; // the friends' panel lies over the page there
	const bool bMoved=FVector2D::DistSquared(P,MouseWas)>4;
	if (bMoved) MouseWas=P;
	return bMoved;
}

// ---- drawing
void UGenesisSession::DrawBack(AWWHUD& H,float W,float K)
{
	if (C->GetWorld()->GetMapName().EndsWith(TEXT("ElectricDreams_Env"))) return; // that map is worth looking at
	if (UTexture2D* Seen=Front?Front.Get():Forest.Get()) FGXPaint(H,W,K).Picture(Seen,FBox2D(FVector2D(0,0),FVector2D(W,1080)));
	else H.DrawRect(GXC::Hex(0x0B1114),0,0,W*K,1080*K);
}
// The keys that work here, along the foot. Each can be clicked too (Taps), so nobody has to leave the mouse.
void UGenesisSession::DrawTaps(FGXPaint& P,float X,std::initializer_list<FGXTap> All)
{
	for (const FGXTap& Tap:All)
	{
		const float From=X;
		TArray<FString> Keys;
		FString(Tap.Keys).ParseIntoArray(Keys,TEXT("|"));
		for (const FString& Key:Keys) X+=P.Cap(Key,X,1026)+10;
		X+=P.Write(Tap.Says,X,1026,18,GXC::Smoky);
		if (Tap.Key) Taps.Add({FBox2D(FVector2D(From-8,1002),FVector2D(X+8,1050)),Tap.Key});
		X+=34;
	}
}
bool UGenesisSession::TapClick(float X,float Y)
{
	for (const auto& Tap:Taps) if (Tap.Box.IsInside(FVector2D(X,Y))) {const int32 Key=Tap.Key;Command(Key);return true;}
	return false;
}
void UGenesisSession::DrawPause(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	FGXPaint P(H,W,K);
	FVector2D Mouse;
	if (MouseMoved(H,K,Mouse)) for (int32 I=0;I<PauseRows;I++) if (PauseBox(I).IsInside(Mouse)) PauseRow=I;
	const FLinearColor Dark=Hex(0x080D10,.95f),Thin=Hex(0x080D10,.34f);
	P.Across(0,W*.34,0,1080,Dark,Hex(0x080D10,.88f));P.Across(W*.34,W*.6,0,1080,Hex(0x080D10,.88f),Thin);P.Box(W*.6,0,W*.4,1080,Thin);
	const auto& Co=FGXCoop::Get();
	const bool bRuns=Co.Two()&&!Co.bBreak; // with a friend in it the world does not wait for a menu
	P.Write(bRuns?GX("Oyun davam edir","The game goes on","Oyun devam ediyor"):GX("Oyun dayanıb","The game is stopped","Oyun durdu"),98,136,26,Copper,TEXT("SemiBold"));
	P.Write(bRuns?GX("Menyu","Menu","Menü"):GX("Fasilə","Paused","Mola"),96,196,84,Text,TEXT("Bold"));
	const FString Names[]={GX("Oyuna qayıt","Back to the game","Oyuna dön"),GX("Dostlar","Friends","Arkadaşlar"),GX("Yadda saxla","Save game","Oyunu kaydet"),GX("Oyunu yüklə","Load game","Oyunu yükle"),GX("Ayarlar","Settings","Ayarlar"),GX("Problem bildir","Report a problem","Sorun bildir"),GX("Baş menyu","Main menu","Ana menü"),GX("Oyundan çıx","Quit the game","Oyundan çık")};
	for (int32 I=0;I<PauseRows;I++) DrawChoice(P,PauseBox(I),Names[I],I==PauseRow);
	SaveTick(); // the one written as this menu opened: the world stands still and does not ask
	if (bSaveBad) P.Squeeze(bUnsaved?GX("Saxlanılmadı: diskə yazmaq alınmır. Yer aç, ya da bir də bas, saxlamadan çıxacaqsan","Not saved: the disk cannot be written to. Make room, or press again to go without saving","Kaydedilmedi: diske yazılamıyor. Yer aç ya da bir daha bas, kaydetmeden çıkarsın")
		:GX("Saxlanılmadı: diskə yazmaq alınmır. Yer aç, sonra yenidən saxla","Not saved: the disk cannot be written to. Make room, then save again","Kaydedilmedi: diske yazılamıyor. Yer aç, sonra yeniden kaydet"),98,268,22,W*.6-130,Red);

	if (const FString News=Lobby->News();!News.IsEmpty())
	{
		const FBox2D B=PauseBox(Share);
		P.Squeeze(News,B.Max.X+20,B.GetCenter().Y,20,FMath::Max(120.,W-96-528-B.Max.X-50),Co.Two()?Green:Copper);
	}

	// Where the game stands. Not over a scene: the first of them comes before the island.
	if (bFilm) {DrawTaps(P,96,{{TEXT("Up|Down"),GX("Seç","Select","Seç"),0},{TEXT("Enter"),GX("Təsdiq","Confirm","Onayla"),9},{TEXT("Esc"),GX("Oyuna qayıt","Back to the game","Oyuna dön"),15}});return;}
	const auto& E=Eras()[S->Era];
	const bool Ended=S->Milestones.Contains("Genesis");
	const int32 Goals=Ended?3:E.Goals.Num();
	const float Wide=528,X=W-96-Wide,In=X+34,Right=X+Wide-34;
	P.Box(X,150,Wide,214+42*Goals,Panel);
	P.Squeeze(FString::Printf(TEXT("%s %d, %s %d"),*GX("Dövr","Era","Çağ"),S->Era+1,*GX("gün","day","gün"),FMath::FloorToInt32((S->Time/180+8)/24)+1),In,202,36,Wide-68,Text,TEXT("SemiBold"));
	const float Now=ClockHour();
	P.Write(FString::Printf(TEXT("%s %02d:%02d,  %s"),*GX("Saat","Time","Saat"),int32(Now),int32(Now*60)%60,*Played(FMath::Max(0.f,S->Played))),In,238,19,Smoky);
	P.Write(GX("İndi nə etməli","What to do now","Şimdi ne yapmalı"),In,286,24,Text,TEXT("SemiBold"));
	double Y=306;
	for (int32 I=0;I<Goals;I++,Y+=42)
	{
		P.Box(In,Y,Wide-68,1,Dim);
		FString What;int32 Have,Need;
		if (Ended) {const FGXGoal Open=Order(I);Need=Open.Count;Have=FMath::Min(Filled(I),Need);What=Name(Open.Item);}
		else {const FGXGoal& G=E.Goals[I];Need=G.Count;Have=FMath::Min(Reached(G),Need);What=G.Item=="Genesis"?FString(TEXT("GENESIS")):Name(G.Item);}
		const bool Done=Have>=Need;
		P.Squeeze(What,In,Y+21,19,300,Done?Smoky:Text);
		P.Write(Done?GX("Hazır","Done","Tamam"):FString::Printf(TEXT("%d / %d"),Have,Need),Right,Y+21,19,Done?Green:Smoky,nullptr,2);
	}
	P.Box(In,Y,Wide-68,1,Dim);
	P.Write(bGuest?GX("Dostunun kompüterində saxlanır","It is kept on your friend's PC","Arkadaşının bilgisayarında saklanır"):NoSave?GX("Sınaq rejimi: saxlanmır","Test mode: nothing is saved","Deneme modu: kaydedilmez"):FString::Printf(TEXT("Slot %d:  %s"),SlotNo,bSaveBad?*GX("oyun saxlanılmadı","the game is not saved","oyun kaydedilmedi"):*GX("oyun saxlanıldı","the game is saved","oyun kaydedildi")),In,Y+29,19,(NoSave&&!bGuest)||bSaveBad?Red:Green);
	DrawTaps(P,96,{{TEXT("Up|Down"),GX("Seç","Select","Seç"),0},{TEXT("Enter"),GX("Təsdiq","Confirm","Onayla"),9},{TEXT("Esc"),GX("Oyuna qayıt","Back to the game","Oyuna dön"),15}});
}
void UGenesisSession::DrawChoice(FGXPaint& P,const FBox2D& B,const FString& Says,bool On)
{
	P.Across(B.Min.X,B.Max.X,B.Max.Y-1,B.Max.Y,On?GXC::Copper:GXC::Dim,GXC::Hex(0xF28A3C,0));
    if (On) {P.Across(B.Min.X,B.Max.X,B.Min.Y,B.Max.Y,GXC::Hex(0xF28A3C,.3f),GXC::Hex(0xF28A3C,0));P.Box(B.Min.X,B.Min.Y,5,B.GetSize().Y,GXC::Copper);}
	P.Squeeze(Says,B.Min.X+26,B.GetCenter().Y,42,B.GetSize().X-40,On?FLinearColor::White:GXC::Hex(0xC3CECD),On?TEXT("SemiBold"):TEXT("Medium"));
}
FString UGenesisSession::Played(float Seconds) const
{
	const int32 Minutes=int32(Seconds)/60;
	return Minutes<60?FString::Printf(TEXT("%d %s"),Minutes,*GX("dəqiqə oynanıb","minutes played","dakika oynandı")):FString::Printf(TEXT("%d %s %d %s"),Minutes/60,*GX("saat","h","saat"),Minutes%60,*GX("dəqiqə oynanıb","min played","dakika oynandı"));
}
void UGenesisSession::DrawSettings(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	FGXPaint P(H,W,K);
	const auto& Rows=WWSettingRows();
	C->MenuRow=FMath::Clamp(C->MenuRow,0,Rows.Num()-1);
	if (!Rows[C->MenuRow].Change) for (int32 I=C->MenuRow+1;I<Rows.Num();I++) if (Rows[I].Change) {C->MenuRow=I;break;}
	const int32 Open=TopOf(Rows,C->MenuRow);
	const TArray<FGXRow> All=Laid(Rows,Open);
	FVector2D Mouse;
	if (MouseMoved(H,K,Mouse)&&Drag<0&&WWKeyWait.IsNone()&&KeepUntil<=0)
	{
		if (GXRolled.Row>=0)
		{
			const FBox2D L=RollBox(All);
			if (L.IsInside(Mouse)&&Mouse.X<L.Max.X-22) RollTo(GXRolled.Top+int32((Mouse.Y-L.Min.Y)/RollHigh));
		}
		else for (const FGXRow& R:All) if (Rows[R.I].Change&&R.B.IsInside(Mouse)) C->MenuRow=R.I;
	}
	const FWWSettingRow& Chosen=Rows[C->MenuRow];
	LiveLook();

	if (Title) DrawBack(H,W,K);
	P.Box(0,0,1150,1080,Hex(0x0A1013,.955f));P.Across(1150,1230,0,1080,Hex(0x0A1013,.955f),Hex(0x0A1013,0));
	P.Write(WWT(TEXT("SETTINGS")),96,76,54,Text,TEXT("Bold"));
	double X=96;
	Taps.Add({FBox2D(FVector2D(X-6,130),FVector2D(X+38,176)),27});
	X+=P.Cap(TEXT("Q"),X,152)+38;
	PageBoxes.Reset();
	const TArray<int32> Heads=Pages(Rows);
	for (const int32 I:Heads)
	{
		const bool On=I==Open;
		const FString Says=WWT(*Rows[I].Label);
		const float Wide=P.Write(Says,X,152,27,On?FLinearColor::White:Smoky,On?TEXT("SemiBold"):TEXT("Medium"));
		if (On) P.Box(X-4,179,Wide+8,4,Copper);
		PageBoxes.Add(FBox2D(FVector2D(X-16,124),FVector2D(X+Wide+16,184)));
		X+=Wide+(Heads.Num()>5?34:46);
	}
	Taps.Add({FBox2D(FVector2D(X-14,130),FVector2D(X+30,176)),28});
	P.Cap(TEXT("E"),X-8,152);
	P.Box(96,182,RowsWide,1,Dim);

	int32 Card=0;
	for (const FGXRow& R:All)
	{
		const FWWSettingRow& Row=Rows[R.I];
		const FBox2D& B=R.B;
		const double Y=B.GetCenter().Y,Right=B.Max.X-20,Tall=B.GetSize().Y;
		const bool On=R.I==C->MenuRow;
		const float Px=Tall<42?18:20;
		if (Row.bGroup) {P.Write(WWT(*Row.Label),B.Min.X+20,Y,Tall<42?24:27,Text,TEXT("SemiBold"));continue;}
		if (Row.bCard)
		{
			const bool bStands=Row.Switch&&Row.Switch(); // the game is set so now
			if (On) P.Box(B,Copper);else {P.Box(B,Hair);P.Rim(B,bStands?3:1,bStands?Copper:Dim);}
			P.Squeeze(WWT(*Row.Label),B.Min.X+16,Y-11,22,B.GetSize().X-26,On?OnEmber:Text,TEXT("SemiBold"));
			if (bStands) P.Squeeze(GX("Seçilib","Selected","Seçili"),B.Min.X+16,Y+14,16,B.GetSize().X-26,On?OnEmber:Copper,TEXT("SemiBold"));
			else if (Card<UE_ARRAY_COUNT(CardWords)) P.Squeeze(Tr(CardWords[Card][0],CardWords[Card][1],CardWords[Card][2]),B.Min.X+16,Y+14,16,B.GetSize().X-26,On?OnEmber:Smoky);
			Card++;
			continue;
		}
		const bool bIdle=Row.Idle&&Row.Idle();
		if (On) {P.Box(B,Glow);P.Box(B.Min.X,B.Min.Y,4,Tall,Copper);}
		P.Box(B.Min.X,B.Max.Y-1,B.GetSize().X,1,Hair);
		const FBox2D T=TrackOf(B,R.bNarrow);
		const double Room=(Row.Key.IsNone()?T.Min.X:Right-150)-B.Min.X-30;
		const FLinearColor Word=bIdle?Hex(0x6B7B7E):On?FLinearColor::White:Hex(0xC9D3D2),Lit=bIdle?Hex(0x6B7B7E):On?Copper:Hex(0xC9D3D2);
		P.Squeeze(WWT(*Row.Label),B.Min.X+20,Y,Px,Room,Word);
		const FString Value=Row.Value();
		if (!Row.Key.IsNone())
		{
			if (WWKeyWait==Row.Key) P.Write(Value,Right,Y,22,Copper,TEXT("SemiBold"),2);
			else P.Cap(Value,Right,Y,true,FMath::Min(32.,Tall-6));
		}
		else if (Row.Level)
		{
			const double Each=(T.GetSize().X-4*12)/5;
			for (int32 N=0;N<5;N++) P.Box(T.Min.X+N*(Each+12),Y-4,Each,8,N<=Row.Level()?Lit:Dim);
			P.Squeeze(Value,Right,Y,22,R.bNarrow?68:112,Word,TEXT("Medium"),2);
		}
		else if (Row.Set)
		{
			const float F=FMath::Clamp(Row.Get(),0.f,1.f);
			P.Box(T.Min.X,Y-3,T.GetSize().X,6,Dim);P.Box(T.Min.X,Y-3,T.GetSize().X*F,6,Lit);
			P.Box(T.Min.X+T.GetSize().X*F-5,Y-12,10,24,bIdle?Word:FLinearColor::White);
			P.Write(Value,Right,Y,22,Word,TEXT("Medium"),2);
		}
		else if (Row.Switch)
		{
			const bool bOn=Row.Switch();
			const double Left=T.Max.X-64;
			P.Box(Left,Y-14,64,28,bOn&&!bIdle?(On?Copper:Hex(0xC9D3D2)):Dim);
			P.Box(bOn?Left+34:Left+4,Y-10,26,20,bOn&&!bIdle?OnEmber:Smoky);
			P.Write(Value,Right,Y,22,Word,TEXT("Medium"),2);
		}
		else if (Value==WWT(TEXT("press right arrow")))
		{
			const FBox2D Button(FVector2D(Right-150,Y-15),FVector2D(Right,Y+15));
			P.Box(Button,On?Copper:Dim);
			P.Write(R.bNarrow?GX("Qaytar","Put back","Geri al"):GX("Aç","Open","Aç"),Button.GetCenter().X,Y,20,On?OnEmber:Text,TEXT("SemiBold"),1);
		}
		else if (Row.Names) // one of a list: a field with an arrow down
		{
			const FBox2D Field(FVector2D(T.Min.X-20,B.Min.Y+4),FVector2D(B.Max.X,B.Max.Y-4));
			P.Box(Field,On||GXRolled.Row==R.I?Dim:Hair);
			P.Squeeze(Value,Field.Min.X+18,Y,22,Field.GetSize().X-70,Word,TEXT("Medium"));
			P.Arrow(FVector2D(Right-8,Y),GXRolled.Row==R.I?3:1,6,bIdle?Word:On?Copper:Smoky);
		}
		else // one of several: an arrow at either side
		{
			const double Mid=(T.Min.X+Right)/2;
			P.Arrow(FVector2D(T.Min.X+8,Y),2,6,bIdle?Word:On?Copper:Smoky);P.Arrow(FVector2D(Right-8,Y),0,6,bIdle?Word:On?Copper:Smoky);
			P.Squeeze(Value,Mid,Y,22,Right-T.Min.X-50,Word,TEXT("Medium"),1);
		}
	}

	if (GXRolled.Row>=0&&TopOf(Rows,GXRolled.Row)==Open) // over the rows below it
	{
		const FBox2D L=RollBox(All);
		const bool bBar=GXRolled.Names.Num()>RollMost;
		const double EndX=L.Max.X-(bBar?16:0);
		P.Box(L,Hex(0x10191D));
		for (int32 N=0;N<RollMost&&GXRolled.Names.IsValidIndex(GXRolled.Top+N);N++)
		{
			const int32 I=GXRolled.Top+N;
			const FBox2D B(FVector2D(L.Min.X,L.Min.Y+RollHigh*N),FVector2D(EndX,L.Min.Y+RollHigh*(N+1)));
			if (I==GXRolled.At) P.Box(B,Copper);else if (I%2) P.Box(B,Hair);
			P.Squeeze(GXRolled.Names[I],B.Min.X+18,B.GetCenter().Y,21,B.GetSize().X-36,I==GXRolled.At?OnEmber:I==GXRolled.Now?Copper:Text,TEXT("Medium"));
		}
		if (bBar)
		{
			const double High=L.GetSize().Y,Part=double(RollMost)/GXRolled.Names.Num();
			P.Box(EndX+5,L.Min.Y,6,High,Dim);P.Box(EndX+5,L.Min.Y+High*GXRolled.Top/GXRolled.Names.Num(),6,High*Part,Smoky);
		}
		P.Rim(L,1,Copper);
	}

	// At the right: what the chosen row does, over the world it changes.
	const float Side=FMath::Min(608.f,W-1248-40),Left=1248,Inner=Side-64;
	if (Side>300)
	{
		const TCHAR* Idle=Chosen.Idle?Chosen.Idle():nullptr;
		const bool bLoad=Chosen.Load[0]+Chosen.Load[1]+Chosen.Load[2]>0;
		TArray<FString> Says=P.Lines(Chosen.About?WWT(Chosen.About):!Chosen.Key.IsNone()?GX("Enter bas, sonra yeni düyməni.","Press Enter, then the new key.","Enter'a bas, sonra yeni tuşa."):FString(),19,Inner);
		if (!Chosen.Key.IsNone()) Says.Append(P.Lines(GX("Başqa işdə olan düyməni seçsən, ikisi yerini dəyişir.","If the key has another job, the two change places.","Başka işteki bir tuşu seçersen ikisi yer değiştirir."),19,Inner));
		const TArray<FString> Why=Idle?P.Lines(WWT(Idle),19,Inner):TArray<FString>();
		const float High=88+29*(Says.Num()+Why.Num())+(Why.Num()?10:0)+(bLoad?104:0)+18;
		double Y=970-High;
		P.Box(Left,Y,Side,High,Panel);
		P.Squeeze(WWT(*Chosen.Label),Left+32,Y+46,34,Inner,Text,TEXT("SemiBold"));Y+=88;
		for (const FString& Line1:Says) {P.Write(Line1,Left+32,Y+4,19,Hex(0xD3DCDA));Y+=29;}
		if (Why.Num()) Y+=10;
		for (const FString& Line1:Why) {P.Write(Line1,Left+32,Y+4,19,Copper);Y+=29;}
		if (bLoad)
		{
			const FString Of[]={GX("Videokart","Graphics card","Ekran kartı"),GX("Video yaddaşı","Its memory","Ekran belleği"),GX("Prosessor","Processor","İşlemci")};
			for (int32 I=0;I<3;I++)
			{
				P.Write(Of[I],Left+32,Y+20+29*I,17,Smoky);
				for (int32 N=0;N<5;N++) P.Box(Left+188+41*N,Y+16+29*I,34,8,N<Chosen.Load[I]?Text:Dim);
			}
		}
		// How fast it is drawn now. A stopped world is still drawn anew every frame.
		MenuFrame=FMath::Lerp(MenuFrame,FMath::Clamp(float(FApp::GetDeltaTime()),.001f,.5f),.06f);
		const FString Fast=FString::Printf(TEXT("%.0f FPS"),1/MenuFrame),Live=Title?FString():GX("oyunun canlı görüntüsü","the game as it is now","oyunun canlı görüntüsü");
		const float A=P.Long(Fast,18),Z=Live.IsEmpty()?0:P.Long(Live,18)+12;
		P.Box(W-64-A-Z-36,52,A+Z+36,42,Hex(0x0B1114,.8f));
		P.Write(Fast,W-64-Z-18-A,73,18,Green);P.Write(Live,W-82,73,18,Text,nullptr,2);
	}
	const bool bOnce=Chosen.bCard||!Chosen.Key.IsNone()||Chosen.Names;
	const FGXTap Pick{TEXT("Up|Down"),GX("Seç","Select","Seç"),0},Way{TEXT("Left|Right"),GX("Dəyiş","Change","Değiştir"),0},Do{TEXT("Enter"),Chosen.Names?(GXRolled.Row>=0?GX("Bunu götür","Take this one","Bunu al"):GX("Siyahını aç","Open the list","Listeyi aç")):Chosen.bCard?GX("Tətbiq et","Apply","Uygula"):GX("Düyməni dəyiş","Change the key","Tuşu değiştir"),9},
		Back{TEXT("Backspace"),GX("İlkin qiymət","First value","İlk değer"),Chosen.Reset?29:0},Out{TEXT("Esc"),GX("Geri","Back","Geri"),15};
	if (Chosen.Reset) DrawTaps(P,96,{Pick,bOnce?Do:Way,Back,Out});else DrawTaps(P,96,{Pick,bOnce?Do:Way,Out});

	if (KeepUntil>0) // a new size or window: it goes back by itself if nobody can see it
	{
		const int32 Seconds1=FMath::CeilToInt32(KeepUntil-FPlatformTime::Seconds());
		if (Seconds1<=0) {Keep(false);return;}
		Taps.Reset();
		P.Box(0,0,W,1080,FLinearColor(0,0,0,.6f));
		const double M=W/2;
		P.Box(M-380,410,760,250,Hex(0x0B1114,.98f));P.Box(M-380,410,5,250,Copper);
		P.Write(GX("Görüntü belə qalsın?","Keep the picture like this?","Görüntü böyle kalsın mı?"),M-340,462,38,Text,TEXT("SemiBold"));
		P.Write(FString::Printf(TEXT("%d %s"),Seconds1,*GX("saniyəyə əvvəlki görüntü özü qayıdacaq.","seconds until the picture from before comes back.","saniye sonra önceki görüntü geri gelecek.")),M-340,512,20,Smoky);
		double At=M-340;
		for (const auto& Tap:{FGXTap{TEXT("Enter"),GX("Qalsın","Keep it","Kalsın"),9},FGXTap{TEXT("Esc"),GX("Əvvəlkini qaytar","Go back","Öncekine dön"),15}})
		{
			const double From=At;
			At+=P.Cap(Tap.Keys,At,602)+12;At+=P.Write(Tap.Says,At,602,20,Text);
			Taps.Add({FBox2D(FVector2D(From-8,576),FVector2D(At+8,628)),Tap.Key});At+=44;
		}
	}
}
// The box itself is the engine's own (AWWCharacter::OpenReport) and lies in the middle of the screen, over this. It says what goes out with the words.
void UGenesisSession::DrawReport(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	FGXPaint P(H,W,K);
	const double M=W/2;
	if (C->bReporting)
	{
		P.Box(0,0,W,1080,FLinearColor(0,0,0,.6f));
		P.Box(M-560,400,1120,300,Hex(0x0B1114,.98f));P.Box(M-560,400,5,300,Copper);
		const bool bReport=C->BoxTitle.IsEmpty(); // or a line of another kind: a name, a code, a word to the friend
		P.Squeeze(bReport?GX("Problem bildir","Report a problem","Sorun bildir"):C->BoxTitle,M-500,448,38,1000,Text,TEXT("SemiBold"));
		double Y=600;
		if (bReport) for (const FString& Line1:P.Lines(GX("Yazdığınla birlikdə oyunun versiyası, sistemin, prosessorun, videokartın, ekran ölçüsü, FPS, oyundakı yerin və oyunun donma qeydləri oyunun serverinə göndərilir.",
			"What you write goes to the game's server, together with the game's version, your system, processor, graphics card, screen size, FPS, where you are in the game and the game's log of its stops.",
			"Yazdığınla birlikte oyunun sürümü, sistemin, işlemcin, ekran kartın, ekran boyutu, FPS, oyundaki yerin ve oyunun donma kayıtları oyunun sunucusuna gönderilir."),18,1000)) {P.Write(Line1,M-500,Y,18,Smoky);Y+=26;}
		double At=M-500;
		At+=P.Cap(TEXT("Enter"),At,670)+12;At+=P.Write(bReport?GX("Göndər","Send","Gönder"):GX("Təsdiq","Confirm","Onayla"),At,670,20,Text)+44;
		At+=P.Cap(TEXT("Esc"),At,670)+12;P.Write(GX("Ləğv et","Cancel","Vazgeç"),At,670,20,Text);
	}
	else if (FPlatformTime::Seconds()<C->ReportStatusUntil)
	{
		const float Wide=P.Long(C->ReportStatus,20)+56;
		P.Box(M-Wide/2,40,Wide,54,Panel);P.Box(M-Wide/2,40,4,54,Copper);P.Write(C->ReportStatus,M,67,20,Text,nullptr,1);
	}
}
// The game stands still while the menu is open, and with it all that hands the settings to the eye. So the menu does it.
void UGenesisSession::LiveLook()
{
	const auto* Set=UWWUserSettings::Get();
	auto* PC=Cast<APlayerController>(C->GetController());
	if (Title||!PC||!PC->PlayerCameraManager||!PC->IsPaused()||FMath::IsNearlyEqual(C->Camera->FieldOfView,Set->FieldOfView,.05f)) return;
	C->Camera->SetFieldOfView(Set->FieldOfView);
	PC->PlayerCameraManager->UpdateCamera(0);
}

// ---- the small picture of a saved game. The words are left out for three frames, then the screen is taken and made small.
FString UGenesisSession::PictureFile(int32 N) const {return FPaths::ProjectSavedDir()/TEXT("SaveGames")/SlotFile(Title?FString(TEXT("Genesis_FirVale")):Slot,N)+TEXT("_view.jpg");}
void UGenesisSession::Snap() {if (!NoSave&&!Title&&Snapping<=0) Snapping=1;}
bool UGenesisSession::SnapTick() // true: nothing is to be drawn in this frame
{
	if (Snapping<=0) return false;
	auto* View=C->GetWorld()->GetGameViewport();
	if (!View||++Snapping>8) {if (View&&SnapHandle.IsValid()) View->OnScreenshotCaptured().Remove(SnapHandle);SnapHandle.Reset();Snapping=0;return false;} // it never came
	if (Snapping==4)
	{
		SnapHandle=View->OnScreenshotCaptured().AddWeakLambda(this,[this,File=PictureFile(SlotNo)](int32 Wide,int32 High,const TArray<FColor>& Seen)
		{
			auto* Me=this;
			const FString To=File; // Remove takes the lambda away, and what it holds with it
			if (auto* Port=Me->C->GetWorld()->GetGameViewport()) Port->OnScreenshotCaptured().Remove(FDelegateHandle(Me->SnapHandle));
			Me->SnapHandle.Reset();Me->Snapping=0;
			if (Wide<64||High<64||Seen.Num()<Wide*High) return;
			PicturesDone();
			GXPictured=Async(EAsyncExecution::ThreadPool,[To,Wide,High,Seen]
			{
				// 16:9 out of the middle, whatever the screen is.
				const int32 W1=FMath::Min(Wide,High*16/9),H1=FMath::Min(High,Wide*9/16),X0=(Wide-W1)/2,Y0=(High-H1)/2;
				constexpr int32 SW=640,SH=360;
				TArray<FColor> Small;Small.SetNumUninitialized(SW*SH);
				for (int32 Y=0;Y<SH;Y++) for (int32 X=0;X<SW;X++)
				{
					uint32 R=0,G=0,B=0,N=0;
					for (int32 V=Y*H1/SH;V<FMath::Max(Y*H1/SH+1,(Y+1)*H1/SH);V++) for (int32 U=X*W1/SW;U<FMath::Max(X*W1/SW+1,(X+1)*W1/SW);U++) {const FColor& P=Seen[(Y0+V)*Wide+X0+U];R+=P.R;G+=P.G;B+=P.B;N++;}
					Small[Y*SW+X]=FColor(R/N,G/N,B/N,255);
				}
				TArray64<uint8> Out;
				if (FImageUtils::CompressImage(Out,TEXT("jpg"),FImageView(Small.GetData(),SW,SH),88)) FFileHelper::SaveArrayToFile(Out,*To);
			});
		});
		FScreenshotRequest::RequestScreenshot(FString(),false,false);
		WWDiary::Pictured();
	}
	return true;
}
void UGenesisSession::PicturesDone() {if (GXPictured.IsValid()) GXPictured.Wait();}
void UGenesisSession::LoadPictures()
{
	PicturesDone();
	SlotArt.SetNum(SlotCount);SlotArtOf.SetNum(SlotCount);
	for (int32 I=0;I<SlotCount;I++)
	{
		const FString File=PictureFile(I+1);
		const FDateTime When=Kept.IsValidIndex(I)&&Kept[I].bWhole?IFileManager::Get().GetTimeStamp(*File):FDateTime::MinValue();
		if (When==SlotArtOf[I]) continue;
		SlotArtOf[I]=When;
		SlotArt[I]=When==FDateTime::MinValue()?nullptr:FImageUtils::ImportFileAsTexture2D(File);
	}
}
#undef GX

// The friends at the right edge of the menus: a narrow strip that is always there, and a panel that slides out of it when the pointer comes. See GenesisLobby.h.
// It is drawn over the title, the pause page and the lobby; whoever plays with the pad or the keys has the same things on the lobby page.
#include "GenesisLobby.h"
#include "GenesisCoop.h"
#include "GenesisFelt.h"
#include "GenesisParty.h"
#include "WWCharacter.h"
#include "WWLine.h"
#include "WWPad.h"
#include "WWSettings.h"
#include "WWText.h"
#include "HAL/PlatformApplicationMisc.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SEditableText.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SOverlay.h"

#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))
namespace WWMates
{
	constexpr double Strip=56,Wide=400,Pad=24,Top=208,Low=952; // the list lies between Top and Low
	FString Put(const FString& Words,const FString& A) {return FString::Format(*Words,{A});}
	FString Left(double Seconds) {const int32 S=FMath::Max(0,int32(Seconds));return FString::Printf(TEXT("%d:%02d"),S/60,S%60);}
	FBox2D At(double X,double Y,double Long,double High) {return FBox2D(FVector2D(X,Y),FVector2D(X+Long,Y+High));}
	const FLinearColor Ground=GXC::Hex(0x0B1114),Raised=GXC::Hex(0x151E22),Asleep=GXC::Hex(0x51606A); // solid: the list rolls away under the head and the foot
	/** The first letter of a name in a square, and whether they are in the game. */
	void Letter(FGXPaint& P,const FString& Name,double X,double Y,double Size,const FLinearColor& Dot,bool bLit)
	{
		using namespace GXC;
		const FBox2D B=At(X,Y,Size,Size);
		P.Box(B,Raised);
		P.Write(Name.Left(1).ToUpper(),X+Size/2,Y+Size/2,float(Size*.58),bLit?Text:Smoky*FLinearColor(1,1,1,.6f),TEXT("SemiBold"),1);
		P.Pen.Disc(FVector2D(B.Max.X-3,B.Max.Y-3),7,Ground);P.Pen.Disc(FVector2D(B.Max.X-3,B.Max.Y-3),5,Dot);P.Pen.Flush();
	}
	/** Two heads and shoulders. */
	void People(FGXPaint& P,double X,double Y,const FLinearColor& Tint)
	{
		for (int32 I=0;I<2;I++)
		{
			const FVector2D M(X+(I?-5:8),Y+(I?1:-1));
			const double R=I?1:.82;
			if (I) {P.Pen.Disc(M-FVector2D(0,6),7.5,Ground);P.Pen.Arc(M+FVector2D(0,12),0,13.5,PI,2*PI,Ground);}
			P.Pen.Disc(M-FVector2D(0,6),5.5*R,Tint);P.Pen.Arc(M+FVector2D(0,12),0,11*R,PI,2*PI,Tint);
		}
		P.Pen.Flush();
	}
	void Count(FGXPaint& P,double X,double Y,int32 Many)
	{
		P.Pen.Disc(FVector2D(X,Y),11,GXC::Copper);P.Pen.Flush();
		P.Write(Many>9?FString(TEXT("9+")):FString::FromInt(Many),X,Y,16,GXC::OnEmber,TEXT("SemiBold"),1);
	}
}

// ---- what the page and the panel both do with a friend
bool FGXLobby::With(const FString& Who) const
{
	const auto& Co=FGXCoop::Get();
	return FGXParty::Get().Mates.ContainsByPredicate([&](const FGXParty::FMate& Y){return Y.bIn&&Y.Name==Who;})||(Co.Guest()&&(Co.FriendId==Who||FWWLine::Get().RoomOf==Who));
}
bool FGXLobby::Goes(const FWWLine::FFriend& F) const {return F.bOpen&&!FGXCoop::Get().Guest()&&Home.Title&&FGXParty::Get().Mates.IsEmpty();} // whoever has company already invites, and does not walk off
FString FGXLobby::Stands(const FWWLine::FFriend& F,bool bHere,double Left) const
{
	if (bHere) return Home.Title?GX("lobbidədir","is in the lobby","lobide"):GX("səninlədir","is with you","seninle");
	if (Left>0) return GX("dəvət gözləyir ","invited ","davet bekliyor ")+WWMates::Left(Left);
	if (!F.bOn) return GX("oyunda deyil","is not in the game","oyunda değil");
	if (F.At==TEXT("table")) return GX("domino oynayır","plays dominoes","domino oynuyor");
	if (F.At==TEXT("world")) return F.bOpen?GX("dünyası dostlara açıqdır","their world is open","dünyası arkadaşlara açık"):GX("öz dünyasındadır","is in their world","kendi dünyasında");
	return F.bOpen?GX("lobbisi açıqdır","their lobby is open","lobisi açık"):GX("oyundadır","is in the game","oyunda");
}
void FGXLobby::Bring(const FString& Who,bool bGo)
{
	auto& Pa=FGXParty::Get();
	if (bGo) {Enter(Who);return;}
	if (Pa.In()&&Pa.Is.Who.size()>=size_t(Home.Title&&FWWLine::Get().bMany?WWParty::Most:2)) {Tell(GX("Lobbidə boş yer yoxdur","The lobby is full","Lobide boş yer yok"));return;}
	if (!Home.bLobby) Home.OpenLobby(true); // there it is seen who comes, and the host starts the game
	if (Home.Title&&!Pa.Mates.IsEmpty()&&Pa.Is.Play!=WWParty::Pairs) {Pa.Is.Play=WWParty::Pairs;bPicked=true;} // the third one is only for the table of four
	Pa.Invite(Who);
	Tell(WWMates::Put(GX("{0} dəvət olundu","{0} is invited","{0} davet edildi"),UWWUserSettings::Shown(Who)));
}

// ---- where it is, and what reaches it
bool FGXLobby::EdgeHere() const
{
	const auto* C=Home.C.Get();
	if (!C||bNaming||Home.bOpens||Home.bFilm||Home.Intro>0||Home.Faint>0||Home.Dead>0||C->bOwuiOpen||Home.Felt->Up()) return false;
	return C->bMenu?!Home.Title&&!Home.bSettings&&!Home.bSlots:Home.Title==1;
}
bool FGXLobby::EdgePointer(float K,FVector2D& P) const
{
	const auto* PC=Cast<APlayerController>(Home.C->GetController());
	if (!PC) return false;
	if (Edge.Types&&Edge.Over) // the page has no pointer of its own while somebody types
	{
		const FGeometry& G=Edge.Over->GetTickSpaceGeometry();
		if (G.GetLocalSize().X<1) return false;
		P=FVector2D(G.AbsoluteToLocal(FSlateApplication::Get().GetCursorPos()))*G.Scale/K;
		return true;
	}
	float X=0,Y=0;
	if (!WWMouse(PC,X,Y)) return false;
	P=FVector2D(X,Y)/K;
	return true;
}
bool FGXLobby::EdgeOver(const FVector2D& P) const {return EdgeHere()&&P.X>=Edge.Left;}
bool FGXLobby::EdgeClick(float X,float Y)
{
	if (!EdgeOver(FVector2D(X,Y))) return false;
	if (Edge.Its.Click(FVector2D(X,Y))&&Edge.Its.At!=TEXT("cover")) Beep();
	return true;
}
bool FGXLobby::EdgeRoll(int32 Key)
{
	if ((Key!=11&&Key!=12)||Edge.Out<=0||!EdgeOver(Edge.At)) return false;
	Edge.RollTo=FMath::Clamp(Edge.RollTo+(Key==12?96.:-96.),0.,Edge.Most);
	return true;
}

// ---- typing. The letters go to a field of Slate's that lies exactly on the one that is drawn.
void FGXLobby::EdgeType(int32 What)
{
	auto* PC=Cast<APlayerController>(Home.C->GetController());
	if (Edge.Types||!PC||!GEngine->GameViewport||Home.C->bReporting) return;
	Edge.Types=What;
	if (What==2) Edge.Draft.Reset();
	auto Ratio=[this] {const float Its=Edge.Over?Edge.Over->GetTickSpaceGeometry().Scale:1.f;return double(Edge.Scale)/(Its>0?Its:1.f);}; // from the page's units into Slate's
	TSharedPtr<SEditableText> Field;
	const FLinearColor Tint=GXC::Text;
	Edge.Over=SNew(SOverlay)
	+SOverlay::Slot()
	[
		SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("NoBorder")) // a click beside the field ends the typing, and does what it would have done
		.OnMouseButtonDown_Lambda([this](const FGeometry& G,const FPointerEvent& E)
		{
			const FVector2D P=FVector2D(G.AbsoluteToLocal(E.GetScreenSpacePosition()))*G.Scale/Edge.Scale;
			if (E.GetEffectingButton()!=EKeys::LeftMouseButton||Edge.Field.IsInside(P)) return FReply::Handled();
			if (Edge.Types==2&&Edge.Send.IsInside(P)) {EdgeSend();return FReply::Handled();}
			const float Page=float(Edge.Wide);
			EdgeShut();
			Home.Click(float(P.X),float(P.Y),Page);
			return FReply::Handled();
		})
	]
	+SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top)
	.Padding(TAttribute<FMargin>::CreateLambda([this,Ratio] {const double R=Ratio();return FMargin(float((Edge.Field.Min.X+14)*R),float(Edge.Field.Min.Y*R),0,0);}))
	[
		SNew(SBox).VAlign(VAlign_Center)
		.WidthOverride(TAttribute<FOptionalSize>::CreateLambda([this,Ratio] {return FOptionalSize(float((Edge.Field.GetSize().X-28)*Ratio()));}))
		.HeightOverride(TAttribute<FOptionalSize>::CreateLambda([this,Ratio] {return FOptionalSize(float(Edge.Field.GetSize().Y*Ratio()));}))
		[
			SAssignNew(Field,SEditableText)
			.Font(TAttribute<FSlateFontInfo>::CreateLambda([Ratio] {return FSlateFontInfo(GEngine->GetLargeFont(),FMath::Max(7.f,float(20*.75*Ratio())),"Regular");}))
			.ColorAndOpacity(FSlateColor(Tint))
			.Text(FText::FromString(What==1?Edge.Find:FString()))
			.SelectAllTextWhenFocused(true).ClearKeyboardFocusOnCommit(false)
			.OnTextChanged_Lambda([this](const FText& Now) {(Edge.Types==1?Edge.Find:Edge.Draft)=Now.ToString().Left(32);Edge.RollTo=0;})
			.OnTextCommitted_Lambda([this](const FText&,ETextCommit::Type How)
			{
				if (How==ETextCommit::OnEnter) {if (Edge.Types==2) EdgeSend();else EdgeShut();}
				else if (How==ETextCommit::OnCleared) EdgeShut();
			})
			.OnKeyDownHandler_Lambda([this](const FGeometry&,const FKeyEvent& E)
			{
				if (E.GetKey()!=EKeys::Escape) return FReply::Unhandled();
				if (Edge.Types==1) Edge.Find.Reset();
				EdgeShut();
				return FReply::Handled();
			})
		]
	];
	GEngine->GameViewport->AddViewportWidgetContent(Edge.Over.ToSharedRef(),90);
	PC->SetInputMode(FInputModeUIOnly().SetWidgetToFocus(Field));
}
void FGXLobby::EdgeShut()
{
	if (!Edge.Types) return;
	Edge.Types=0;
	if (Edge.Over&&GEngine&&GEngine->GameViewport) GEngine->GameViewport->RemoveViewportWidgetContent(Edge.Over.ToSharedRef());
	Edge.Over.Reset();
	auto* C=Home.C.Get();
	auto* PC=C?Cast<APlayerController>(C->GetController()):nullptr;
	if (!PC) return;
	// The same way back as from the box of a report (AWWCharacter::CloseReport).
	const bool bMenus=Home.IsModal();
	if (bMenus) PC->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false).SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
	else PC->SetInputMode(FInputModeGameOnly().SetConsumeCaptureMouseDown(false));
	PC->bShowMouseCursor=bMenus;
	FSlateApplication::Get().SetAllUserFocusToGameViewport();
}
void FGXLobby::EdgeSend()
{
	auto& Far=FWWLine::Get();
	const FString Its=UWWUserSettings::Typed(Edge.Draft);
	if (Its.IsEmpty()) return;
	EdgeShut();
	Edge.Draft.Reset();
	Beep();
	const FString Shown=UWWUserSettings::Shown(Its);
	if (Its.Equals(UWWUserSettings::Get()->Nickname,ESearchCase::IgnoreCase)) {Tell(GX("Bu sənin öz adındır","That is your own name","Bu senin kendi adın"));return;}
	if (Far.Friends.ContainsByPredicate([&](const FWWLine::FFriend& F){return F.Name.Equals(Its,ESearchCase::IgnoreCase);})) {Tell(WWMates::Put(GX("{0} artıq dostundur","{0} is your friend already","{0} zaten arkadaşın"),Shown));return;}
	if (!Far.Up()) {Tell(GX("Server cavab vermir, bir az sonra yenə yoxla","The server does not answer, try again in a moment","Sunucu cevap vermiyor, biraz sonra yine dene"));return;}
	Far.Said.Reset();
	Far.Tell(TEXT("ask"),TEXT("name"),Its);
	Tell(WWMates::Put(GX("{0}: dostluq istəyi göndərildi","{0}: the friend request is sent","{0}: arkadaşlık isteği gönderildi"),Shown));
}

// ---- drawing
void FGXLobby::DrawEdge(AWWHUD& H,float W,float K)
{
	using namespace WWMates;
	const double Now=FPlatformTime::Seconds(),Dt=FMath::Min(Now-Edge.Tick,.05);
	Edge.Tick=Now;
	if (!EdgeHere()) {EdgeShut();Edge.Out=0;Edge.Left=1e9;Edge.Its=FGXSpots();return;}
	Edge.Scale=K;Edge.Wide=W;
	// Out it comes when the pointer is at the edge, and back a moment after it has left.
	FVector2D Mouse(-1,-1);
	const bool bMouse=!Home.C->bReporting&&!(WWPad::Used()&&!Edge.Types)&&EdgePointer(K,Mouse)&&Mouse.Y>=0&&Mouse.Y<=1080&&Mouse.X<=W;
	Edge.At=bMouse?Mouse:FVector2D(-1,-1);
	if ((bMouse&&Mouse.X>=W-(Edge.Out>0?Wide:Strip))||Edge.Types) Edge.Seen=Now;
	const bool bOut=Now-Edge.Seen<.25;
	if (bOut&&Edge.Out<=0)
	{
		Home.C->Sound(Home.C->UiMove,.35f);
		Edge.Roll=Edge.RollTo=0;Edge.Open1.Reset();
		auto& Far=FWWLine::Get();
		if (!Far.Up()&&Far.Quiet()>20) Far.Want();
		if (FGXCoop::Get().Role==FGXCoop::ERole::Alone) Far.Said.Reset(); // what went wrong some time ago; one who is on the way somewhere still waits for it
	}
	Edge.Out=FMath::Clamp(Edge.Out+(bOut?Dt:-Dt)/.16,0.,1.);
	Edge.Roll+=(FMath::Clamp(Edge.RollTo,0.,Edge.Most)-Edge.Roll)*FMath::Min(1.,Dt*18);
	const double Eased=1-FMath::Pow(1-Edge.Out,3.);
	const double X=W-FMath::Lerp(Strip,Wide,Eased);
	Edge.Left=X;
	auto& Its=Edge.Its;
	Its.At.Reset(); // the pointer alone chooses here
	for (const auto& One:Its.All) if (One.B.IsInside(Edge.At)) Its.At=One.Id;
	FGXPaint P(H,W,K);
	if (Edge.Out>0) P.Across(X-28,X,0,1080,FLinearColor(0,0,0,0),FLinearColor(0,0,0,float(.45*Eased)));
	P.Box(X,0,W-X,1080,Ground);
	if (Eased<.3) DrawStrip(P);else DrawMates(P,X);
	P.Box(X,0,1,1080,GXC::Dim);
	Its.All=MoveTemp(Its.Now);Its.Now.Reset();
}
void FGXLobby::DrawStrip(FGXPaint& P)
{
	using namespace GXC;using namespace WWMates;
	const auto& Far=FWWLine::Get();
	const double X=P.W-Strip,Mid=P.W-Strip/2;
	People(P,Mid,36,Text);
	if (const int32 Many=Far.Asks.Num()+Far.Calls.Num()) Count(P,Mid+16,22,Many);
	P.Box(X+12,64,Strip-24,1,Dim);
	double Y=78;
	auto One=[&](const FString& Name,const FLinearColor& Dot,bool bLit,bool bCalls)
	{
		if (Y>1000) return;
		if (bCalls) P.Box(X,Y,4,40,Copper);
		Letter(P,Name,X+8,Y,40,Dot,bLit);
		Y+=50;
	};
	for (const auto& X1:Far.Calls) One(X1.Name,Copper,true,true);
	for (int32 Turn=0;Turn<3;Turn++) for (const auto& F:Far.Friends) // who is with us, who is in the game, and the rest
	{
		const bool bHere=With(F.Name);
		if ((bHere?0:F.bOn?1:2)!=Turn||Far.Calls.ContainsByPredicate([&](const FWWLine::FCall& Y1){return Y1.Name==F.Name;})) continue;
		One(F.Name,bHere?Copper:F.bOn?Green:Asleep,Turn<2,false);
	}
}
void FGXLobby::DrawMates(FGXPaint& P,double X)
{
	using namespace GXC;using namespace WWMates;
	auto& Co=FGXCoop::Get();
	auto& Far=FWWLine::Get();
	auto& Pa=FGXParty::Get();
	auto& Its=Edge.Its;
	const auto* Set=UWWUserSettings::Get();
	const double In=X+Pad,Long=Wide-2*Pad,Right=X+Wide-Pad,Now=FPlatformTime::Seconds();
	auto Press=[&](const FString& Id,const FBox2D& B,const FString& Says,TFunction<void()> Do,int32 Look=0,float Px=18) {GXButton(P,Its,Id,B,Says,MoveTemp(Do),Look,Look==1?FMath::Max(Px,21.f):Px);};
	const FWWLine::FFriend* Shows=nullptr; // beside whom the card is shown
	double ShowsAt=0;

	if (!Edge.bAdd)
	{
		const FString Find=UWWUserSettings::Typed(Edge.Find).ToLower();
		auto Fits=[&](const FString& Name) {return Find.IsEmpty()||UWWUserSettings::Typed(Name).ToLower().Contains(Find);};
		double Y=Top-Edge.Roll;
		const double Began=Y;
		auto Seen=[&](double High) {return Y+High>Top&&Y<Low;};
		auto Head=[&](int32 N,const FString& Says,int32 Many) // a group: one press folds it
		{
			const bool bShut=Edge.bFolded[N]&&Find.IsEmpty();
			if (Seen(38))
			{
				const bool On=Its.Add(FString::Printf(TEXT("group%d"),N),At(X,Y,Wide,38),[this,N] {Edge.bFolded[N]=!Edge.bFolded[N];});
				if (On) P.Box(X,Y,Wide,38,Raised);
				P.Write(FString::Printf(TEXT("%s  %d"),*Says,Many),In,Y+19,19,On?Text:Smoky,TEXT("SemiBold"));
				P.Arrow(FVector2D(Right-8,Y+19),bShut?0:1,6,On?Text:Smoky);
			}
			Y+=42;
			return !bShut;
		};
		// ---- who calls us
		TArray<FWWLine::FCall> Calls=Far.Calls.FilterByPredicate([&](const FWWLine::FCall& C1){return Fits(C1.Name)&&Now-C1.At<180;});
		if (Calls.Num()&&Head(0,GX("Dəvətlər","Invitations","Davetler"),Calls.Num())) for (const auto& One:Calls)
		{
			const FString Who=One.Name;
			if (Seen(112))
			{
				P.Box(X,Y,Wide,108,Raised);P.Box(X,Y,4,108,Copper);
				Letter(P,Who,In,Y+10,40,Copper,true);
				GXName(P,UWWUserSettings::Shown(Who),In+54,Y+20,21,Text,TEXT("SemiBold"),0,float(Long-54));
				P.Squeeze(GX("səni oyuna çağırır ","invites you to play ","seni oyuna çağırıyor ")+WWMates::Left(180-(Now-One.At)),In+54,Y+42,16,float(Long-54),Copper);
				auto Forget=[Who] {FWWLine::Get().Calls.RemoveAll([&](const FWWLine::FCall& Y1){return Y1.Name==Who;});};
				Press(TEXT("come/")+Who,At(In,Y+60,Long/2-4,38),GX("Qoşul","Join","Katıl"),[this,Who,Forget] {Forget();Enter(Who);},1);
				Press(TEXT("stay/")+Who,At(In+Long/2+4,Y+60,Long/2-4,38),GX("Rədd et","Refuse","Reddet"),[Who,Forget] {Forget();FWWLine::Get().Tell(TEXT("nay"),TEXT("name"),Who);});
			}
			Y+=112;
		}
		// ---- the friends: with us, in the game, not in the game
		TArray<const FWWLine::FFriend*> Of[3];
		for (const auto& F:Far.Friends) if (Fits(F.Name)) Of[With(F.Name)?0:F.bOn?1:2].Add(&F);
		const FString Heads[3]={Home.Title?GX("Lobbidə","In the lobby","Lobide"):GX("Səninlə","With you","Seninle"),GX("Oyunda","In the game","Oyunda"),GX("Oyunda deyil","Not in the game","Oyunda değil")};
		for (int32 N=0;N<3;N++)
		{
			if (Of[N].IsEmpty()||!Head(N+1,Heads[N],Of[N].Num())) continue;
			for (const auto* F:Of[N])
			{
				const FString Who=F->Name,Shown=UWWUserSettings::Shown(Who);
				const bool bWide=Edge.Open1==Who,bGo=Goes(*F);
				const double High=bWide?112:60,Waits=Pa.InvitedFor(Who);
				if (Seen(High))
				{
					const bool bCan=N==1&&!Co.Guest()&&(bGo||Waits<=0);
					const bool On=Its.Add(TEXT("mate/")+Who,At(X,Y,Wide,High-4),[this,Who,bWide] {Edge.Open1=bWide?FString():Who;});
					const FBox2D Quick=At(Right-92,Y+11,92,34);
					const bool bOver=On||Its.At==TEXT("ask/")+Who||Its.At==TEXT("end/")+Who||Its.At==TEXT("ask2/")+Who;
					if (bOver||bWide) P.Box(X,Y,Wide,High-4,Raised);
					if (bOver) {P.Box(X,Y,4,High-4,N==0?Copper:N==1?Green:Smoky);if (!Shows) {Shows=F;ShowsAt=Y;}}
					Letter(P,Who,In,Y+8,40,N==0?Copper:N==1?Green:Asleep,N<2);
					const bool bQuick=bCan&&!bWide;
					const float Room=float(Long-54-(bQuick?104:0));
					GXName(P,Shown,In+54,Y+18,21,N<2?Text:Smoky,TEXT("SemiBold"),0,Room);
					P.Squeeze(Stands(*F,!N,Waits),In+54,Y+40,16,Room,!N||Waits>0?Copper:N==1?Green:Smoky);
					if (bQuick) Press(TEXT("ask/")+Who,Quick,bGo?GX("Qoşul","Join","Katıl"):GX("Dəvət et","Invite","Davet et"),[this,Who,bGo] {Bring(Who,bGo);},0,17);
					if (bWide)
					{
						const FString Id=TEXT("end/")+Who;
						Press(TEXT("ask2/")+Who,At(In,Y+60,Long/2-4,38),!N?GX("Burada","Here","Burada"):bGo?GX("Qoşul","Join","Katıl"):GX("Dəvət et","Invite","Davet et"),bCan?TFunction<void()>([this,Who,bGo] {Bring(Who,bGo);}):TFunction<void()>(),1);
						Press(Id,At(In+Long/2+4,Y+60,Long/2-4,38),Sure(Id)?GX("Silim?","Sure?","Sileyim mi?"):GX("Dostluqdan çıxar","Remove friend","Arkadaşlıktan çıkar"),[this,Who,Id] {if (Asks(Id)) {FWWLine::Get().Tell(TEXT("end"),TEXT("name"),Who);Edge.Open1.Reset();}},0,17);
					}
				}
				Y+=High;
			}
		}
		if (Calls.IsEmpty()&&Of[0].IsEmpty()&&Of[1].IsEmpty()&&Of[2].IsEmpty())
		{
			const FString Says=!Find.IsEmpty()?GX("Bu adda dost tapılmadı","No friend by that name","Bu adda arkadaş bulunamadı")
				:Set->Nickname.IsEmpty()?GX("Əvvəl özünə ad seç, sonra dostlarını əlavə et.","Choose your own name first, then add your friends.","Önce kendine ad seç, sonra arkadaşlarını ekle.")
				:!Far.Up()?GX("Serverə qoşulur...","Reaching the server...","Sunucuya bağlanıyor...")
				:GX("Hələ dostun yoxdur. Yuxarıda \"Əlavə et\" bölməsinə keç və dostunun adını yaz.","No friends yet. Go to \"Add\" above and type your friend's name.","Henüz arkadaşın yok. Yukarıda \"Ekle\" bölümüne geç ve arkadaşının adını yaz.");
			double Y1=Y+24;
			for (const FString& One:P.Lines(Says,18,float(Long))) {P.Write(One,In,Y1,18,Smoky);Y1+=26;}
		}
		Edge.Most=FMath::Max(0.,Y-Began-(Low-Top)+12);
		if (Edge.Most>0)
		{
			const double High=Low-Top,Part=High*High/(High+Edge.Most);
			P.Box(X+Wide-6,Top,3,High,Hair);P.Box(X+Wide-6,Top+(High-Part)*Edge.Roll/Edge.Most,3,Part,Smoky);
		}
	}
	else DrawAdding(P,X);

	// ---- the head: who we are, the two pages, the search. It lies over what has rolled up under it.
	const double Over=Edge.bAdd?144:Top-4;
	P.Box(X,0,Wide,Over,Ground);
	Its.Add(TEXT("cover"),At(X,0,Wide,Over),[] {});
	if (Set->Nickname.IsEmpty()) Press(TEXT("name"),At(In,20,Long,48),GX("Özünə ad seç","Choose your name","Kendine ad seç"),[this] {if (!Home.bLobby) Home.OpenLobby(true);Names(true);},1,20);
	else
	{
		GXBadge(P,FVector2D(In+20,44),20,Set->Jacket);
		GXName(P,UWWUserSettings::Shown(Set->Nickname),In+54,35,24,Text,TEXT("SemiBold"),0,float(Long-54-110));
		P.Write(Far.Up()?GX("oyundasan","you are in the game","oyundasın"):GX("serverə qoşulur","reaching the server","sunucuya bağlanıyor"),In+54,58,16,Far.Up()?Green:Smoky);
		Press(TEXT("copy"),At(Right-100,26,100,36),GX("Kopyala","Copy","Kopyala"),[this]
		{
			FPlatformApplicationMisc::ClipboardCopy(*UWWUserSettings::Shown(UWWUserSettings::Get()->Nickname));
			Tell(GX("Adın kopyalandı. Dostuna göndər, səni əlavə etsin","Your name is copied. Send it to a friend, so that they add you","Adın kopyalandı. Arkadaşına gönder, seni eklesin"));
		},0,17);
	}
	P.Box(X,140,Wide,1,Dim);
	for (int32 N=0;N<2;N++)
	{
		const FBox2D B=At(X+N*Wide/2,88,Wide/2,52);
		const bool bIs=Edge.bAdd==(N==1);
		const bool On=Its.Add(FString::Printf(TEXT("page%d"),N),B,[this,N] {Edge.bAdd=N==1;Edge.Roll=Edge.RollTo=0;});
		const FString Says=N?GX("Əlavə et","Add","Ekle"):GX("Dostlar","Friends","Arkadaşlar");
		if (On&&!bIs) P.Box(B,Raised);
		P.Write(Says,B.GetCenter().X,B.GetCenter().Y,22,bIs||On?Text:Smoky,TEXT("SemiBold"),1);
		if (bIs) P.Box(B.Min.X,B.Max.Y-3,Wide/2,3,Copper);
		if (N&&Far.Asks.Num()) Count(P,B.GetCenter().X+P.Long(Says,22,TEXT("SemiBold"))/2+20,B.GetCenter().Y,Far.Asks.Num());
	}
	if (!Edge.bAdd)
	{
		const FBox2D B=At(In,152,Long,42);
		const bool bTypes=Edge.Types==1;
		const bool On=Its.Add(TEXT("find"),B,[this] {EdgeType(1);});
		if (bTypes) Edge.Field=B;
		P.Box(B,Raised);P.Rim(B,bTypes?2:1,bTypes?Copper:On?Smoky:Dim);
		if (!bTypes) P.Squeeze(Edge.Find.IsEmpty()?GX("Dost axtar","Find a friend","Arkadaş ara"):Edge.Find,In+14,173,20,float(Long-60),Edge.Find.IsEmpty()?Smoky:Text);
		if (!bTypes&&!Edge.Find.IsEmpty()) Press(TEXT("clear"),At(Right-38,156,34,34),TEXT("×"),[this] {Edge.Find.Reset();Edge.RollTo=0;},0,22);
	}

	// ---- the foot: what has just happened, and the way to the lobby
	P.Box(X,Low,Wide,1080-Low,Ground);P.Box(X,Low,Wide,1,Dim);
	Its.Add(TEXT("cover"),At(X,Low,Wide,1080-Low),[] {});
	const bool bBad=!Far.Said.IsEmpty(),bSaid=!Said.IsEmpty()&&Now<SaidTill;
	if (bBad||bSaid)
	{
		const auto Lines1=P.Lines(bBad?Far.Said:Said,17,float(Long));
		for (int32 N=0;N<Lines1.Num()&&N<2;N++) P.Write(Lines1[N],In,Low+(Lines1.Num()>1?20:32)+N*24,17,bBad?Red:Copper);
	}
	else P.Squeeze(Co.Role!=FGXCoop::ERole::Alone?Co.Says():GX("Dəvət et, lobbi özü açılır","Invite someone and the lobby opens","Davet et, lobi kendisi açılır"),In,Low+32,17,float(Long),Smoky);
	if (!Home.bLobby) Press(TEXT("lobby"),At(In,Low+66,Long,46),Co.Role==FGXCoop::ERole::Alone?GX("Lobbini aç","Open the lobby","Lobiyi aç"):GX("Lobbiyə qayıt","Back to the lobby","Lobiye dön"),[this] {Home.OpenLobby(true);},Co.Role==FGXCoop::ERole::Alone?0:1,20);
	else P.Squeeze(Co.Two()?FString():GX("Oyunu host başladır","The host starts the game","Oyunu host başlatır"),In,Low+89,17,float(Long),Smoky);

	// ---- a card beside the friend under the pointer
	if (Shows&&Edge.Out>=1&&Edge.At.Y>Top&&Edge.At.Y<Low)
	{
		const bool bHere=With(Shows->Name);
		const double X0=X-312,Y0=FMath::Clamp(ShowsAt,Top,Low-128);
		P.Box(X0,Y0,300,128,Ground);P.Box(X0,Y0,300,3,bHere?Copper:Shows->bOn?Green:Asleep);
		Letter(P,Shows->Name,X0+16,Y0+20,56,bHere?Copper:Shows->bOn?Green:Asleep,Shows->bOn);
		GXName(P,UWWUserSettings::Shown(Shows->Name),X0+90,Y0+36,25,Text,TEXT("SemiBold"),0,196);
		P.Squeeze(Stands(*Shows,bHere,Pa.InvitedFor(Shows->Name)),X0+90,Y0+62,17,196,Shows->bOn?Green:Smoky);
		P.Squeeze(Edge.Open1==Shows->Name?GX("Klik: bağla","Click: close","Tıkla: kapat"):GX("Klik: seçimlər","Click: choices","Tıkla: seçenekler"),X0+16,Y0+104,16,268,Smoky);
	}
}
void FGXLobby::DrawAdding(FGXPaint& P,double X)
{
	using namespace GXC;using namespace WWMates;
	auto& Far=FWWLine::Get();
	auto& Its=Edge.Its;
	const double In=X+Pad,Long=Wide-2*Pad;
	const bool bNamed=Far.Up()&&!Far.Name.IsEmpty();
	const FBox2D Whole=At(In,164,Long,52);
	Edge.Send=FBox2D(ForceInit);
	if (Edge.Types!=2) GXButton(P,Its,TEXT("add"),Whole,GX("+ Yeni dost əlavə et","+ Add a new friend","+ Yeni arkadaş ekle"),bNamed?TFunction<void()>([this] {EdgeType(2);}):TFunction<void()>(),1,21);
	else // the button has become a field, with its own small one beside it
	{
		Edge.Field=At(In,164,Long-60,52);Edge.Send=At(In+Long-52,164,52,52);
		P.Box(Edge.Field,Raised);P.Rim(Edge.Field,2,Copper);
		if (Edge.Draft.IsEmpty()) P.Write(TEXT("Ali#4821"),In+22,190,20,Smoky*FLinearColor(1,1,1,.5f));
		const bool bCan=!Edge.Draft.IsEmpty(),On=bCan&&Edge.Send.IsInside(Edge.At);
		P.Box(Edge.Send,bCan?On?Hex(0xFFA25C):Copper:Raised);
		const FVector2D M=Edge.Send.GetCenter();
		const FLinearColor V=bCan?OnEmber:Smoky;
		P.Pen.Line(M-FVector2D(9,0),M+FVector2D(9,0),3,V,V);P.Pen.Line(M-FVector2D(0,9),M+FVector2D(0,9),3,V,V);P.Pen.Flush();
	}
	double Y=240;
	const FString Help=UWWUserSettings::Get()->Nickname.IsEmpty()?GX("Əvvəl özünə ad seç, yuxarıda.","Choose your own name first, above.","Önce kendine ad seç, yukarıda.")
		:!Far.Up()?GX("Serverə qoşulur...","Reaching the server...","Sunucuya bağlanıyor...")
		:GX("Dostunun adını nömrəsi ilə yaz, məsələn Ali#4821. O qəbul edəndə hər ikinizin siyahısında görünürsünüz.","Type your friend's name with its number, for example Ali#4821. When they accept, you are in each other's list.","Arkadaşının adını numarasıyla yaz, örneğin Ali#4821. Kabul edince birbirinizin listesinde olursunuz.");
	for (const FString& One:P.Lines(Help,17,float(Long))) {P.Write(One,In,Y,17,Smoky);Y+=25;}
	Y+=14;
	P.Box(X,Y,Wide,1,Dim);
	P.Write(FString::Printf(TEXT("%s  %d"),*GX("Gələn istəklər","Requests","Gelen istekler"),Far.Asks.Num()),In,Y+30,19,Smoky,TEXT("SemiBold"));
	Y+=56;
	if (Far.Asks.IsEmpty()) {P.Write(GX("Dostluq istəyi yoxdur","There are no friend requests","Arkadaşlık isteği yok"),In,Y+16,18,Smoky);Edge.Most=0;return;}
	const double From1=Y;
	Edge.Most=FMath::Max(0.,Far.Asks.Num()*112-(Low-From1)+8);
	const double Step=FMath::RoundToDouble(FMath::Min(Edge.Roll,Edge.Most)/112); // whole rows: what stands above them does not cover them
	for (int32 N=int32(Step);N<Far.Asks.Num()&&Y+108<=Low;N++,Y+=112)
	{
		const FString Who=Far.Asks[N];
		P.Box(X,Y,Wide,108,Raised);P.Box(X,Y,4,108,Copper);
		Letter(P,Who,In,Y+10,40,Copper,true);
		GXName(P,UWWUserSettings::Shown(Who),In+54,Y+20,21,Text,TEXT("SemiBold"),0,float(Long-54));
		P.Squeeze(GX("dost olmaq istəyir","wants to be friends","arkadaş olmak istiyor"),In+54,Y+42,16,float(Long-54),Smoky);
		GXButton(P,Its,TEXT("yes/")+Who,At(In,Y+60,Long/2-4,38),GX("Qəbul et","Accept","Kabul et"),[Who] {FWWLine::Get().Tell(TEXT("yes"),TEXT("name"),Who);},1,21);
		GXButton(P,Its,TEXT("no/")+Who,At(In+Long/2+4,Y+60,Long/2-4,38),GX("Rədd et","Refuse","Reddet"),[Who] {FWWLine::Get().Tell(TEXT("no"),TEXT("name"),Who);},0,18);
	}
}
#undef GX

// See GenesisFelt.h. The rules are DominoGame.h, the table that is sent DominoNet.h, the tiles are drawn as at the table in the cellar (GenesisDomino.cpp).
#include "GenesisFelt.h"
#include "GenesisCoop.h"
#include "GenesisLobby.h"
#include "GenesisParty.h"
#include "GenesisTables.h"
#include "WWCharacter.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "WWTalk.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix,int32 Count); // WWCharacter.cpp
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWFeltNet
{
	constexpr double PanelWide=400,Left=40,StripHigh=96,HandHigh=172;
	const FLinearColor Amber=GXC::Hex(0xF0A93C),Blue=GXC::Hex(0x5AA9D6);
	const TCHAR* const Bold=TEXT("SemiBold");
	FString Fill(const FString& Text,const FString& A,const FString& B=FString()) {return FString::Format(*Text,{A,B});}
	// Where a tile would lie if it were put there. False: it may not.
	bool Would(const WWDomino::FRound& R,WWDomino::FPut P,WWDomino::FPlace& Out)
	{
		WWDomino::FRound Then=R;
		Then.Put(P);
		std::vector<WWDomino::FPlace> All;
		WWDomino::Layout(Then,WWDomino::FArea(),All);
		for (int32 I=0;I<Then.NLaid&&I<int32(All.size());I++) if (Then.Laid[I].Tile==P.Tile) {Out=All[size_t(I)];return true;}
		return false;
	}
	// Where this tile may go. On an empty table it is one place.
	TArray<WWDomino::FPut> Goes(const WWDomino::FRound& R,int32 T)
	{
		WWDomino::FPut All[WWDomino::Tiles*WWDomino::Arms];
		TArray<WWDomino::FPut> Out;
		const int32 N=R.Legal(All);
		for (int32 I=0;I<N;I++) if (All[I].Tile==T&&(R.NLaid>0||Out.IsEmpty())) Out.Add(All[I]);
		return Out;
	}
}
bool FGXFelt::Up() const {return FGXParty::Get().Up();}
FString FGXFelt::Name(int32 Seat) const
{
	using namespace WWFeltNet;
	const auto& S=FGXParty::Get().Seen.Seat[Seat&3];
	if (Seat==FGXParty::Get().Seen.Me) return GX("Sən","You","Sen");
	return S.Is==WWDomino::ESeat::Robot?GX("Robot","Robot","Robot"):FGXParty::NameOf(S.Name);
}
bool FGXFelt::Free() const {const auto& T=FGXParty::Get().Seen;return T.Mine()&&!Waits();}
void FGXFelt::Clack(const TCHAR* Set,int32 Many,float Loud)
{
	using namespace WWFeltNet;
	const auto Of=WWLoadSounds(Set,Many);
	if (Of.IsEmpty()) return;
	if (auto* Its=UGameplayStatics::CreateSound2D(Home.C,Of[FMath::RandHelper(Of.Num())],Loud,FMath::FRandRange(.95f,1.05f))) {Its->bIsUISound=true;Its->Play();} // heard over a world that stands still too
}

// ---- what he does
void FGXFelt::Lays(WWDomino::FPut P)
{
	using namespace WWFeltNet;
	WWDomino::FAct A;A.What=WWDomino::FAct::Lays;A.Tile=P.Tile;A.Arm=P.Arm;
	Chosen=-1;Sent=Serial;SentAt=FPlatformTime::Seconds();
	FGXParty::Get().Act(A);
}
void FGXFelt::Tile(int32 T)
{
	using namespace WWFeltNet;
	const auto& Now=FGXParty::Get().Seen;
	const auto& R=Now.R;
	if (Now.bEnded) return;
	if (!Now.Mine()) {Tell(Fill(GX("Növbə {0}: gözlə","It is {0}'s move: wait","Sıra {0} oyuncusunda: bekle"),Name(R.Turn)));return;}
	if (!Free()) return;
	const auto Ends=Goes(R,T);
	if (Ends.IsEmpty())
	{
		Chosen=-1;Home.C->Sound(Home.C->UiBack,.25f);
		Tell(R.MayDraw()?GX("Bu daş uyğun gəlmir, bazardan götür","This tile does not fit, draw from the market","Bu taş uymuyor, pazardan al"):R.Must>=0?GX("Oyunu işıqlanan daş açır","The lit tile opens the game","Oyunu parlayan taş açar"):GX("Bu daş uyğun gəlmir","This tile does not fit","Bu taş uymuyor"));
	}
	else if (Ends.Num()==1) Lays(Ends[0]);
	else if (Chosen==T) Chosen=-1;
	else {Chosen=T;Spots.At=FString::Printf(TEXT("end%d"),Ends[0].Arm);Home.C->Sound(Home.C->UiMove,.3f);}
}
void FGXFelt::Slot(int32 N)
{
	using namespace WWFeltNet;
	if (!Free()||!FGXParty::Get().Seen.Draws()) return;
	WWDomino::FAct A;A.What=WWDomino::FAct::Draws;A.Tile=N;
	Sent=Serial;SentAt=FPlatformTime::Seconds();
	FGXParty::Get().Act(A);
}
bool FGXFelt::Key(int32 Key)
{
	using namespace WWFeltNet;
	if (!Up()) return false;
	if (Key==13||Key==14) return false; // saving and the frame counter are the game's own
	if (Key==20)
	{
		float MX=0,MY=0;int32 Wide=0,High=0;
		const auto* PC=Cast<APlayerController>(Home.C->GetController());
		if (!PC||!WWMouse(PC,MX,MY)) return true;
		PC->GetViewportSize(Wide,High);
		const double K=FMath::Max(1,High)/1080.;
		if (Home.Lobby->NoticeClick(float(MX/K),float(MY/K))) return true;
		if (!Spots.Click(FVector2D(MX/K,MY/K))) Chosen=-1;
	}
	else if (Key==15) {if (Chosen>=0) Chosen=-1;else {FGXParty::Get().Rise();Home.C->Sound(Home.C->UiBack,.5f);}}
	else if (Key==10||Key==2) Chosen=-1;
	else if (Key==11||Key==12||Key==3||Key==30) {if (Spots.Go(Key)) Home.C->Sound(Home.C->UiMove,.35f);}
	else if (Key==9||Key==1) Spots.Press();
	return true; // nothing else happens while he sits there
}

// ---- what has happened, told by what is different now
void FGXFelt::News()
{
	using namespace WWFeltNet;
	const auto& T=FGXParty::Get().Seen;
	const FString Who=Name(T.DidBy);
	const bool bMe=T.DidBy==T.Me;
	const double Now=FPlatformTime::Seconds();
	Serial=T.Serial;DoneAt=Now;Flies=-1;
	if (!(T.Mine()&&Chosen>=0&&(T.R.Held[T.Me]>>Chosen&1))) Chosen=-1;
	const uint32 Held=T.R.Held[T.Me],Fresh=Held&~HeldWas;
	switch (T.Did)
	{
	case WWDomino::EDid::Dealt:
		Clack(TEXT("domino_mix"),4,.5f);
		Tell(T.Mine()?GX("Daşlar paylandı, sən başlayırsan","The tiles are dealt, you begin","Taşlar dağıtıldı, sen başlıyorsun"):Fill(GX("Daşlar paylandı, başlayır: {0}","The tiles are dealt, first is {0}","Taşlar dağıtıldı, başlayan: {0}"),Name(T.R.Turn)));
		break;
	case WWDomino::EDid::Put:
		Clack(TEXT("domino_put"),5,.75f);
		if (T.R.NLaid>0) {Flies=T.R.Laid[T.R.NLaid-1].Tile;FliesFrom=bMe&&Flies>=0?MyAt[Flies]:Sits[T.DidBy&3];}
		if (T.Got>0) Tell(FString::Printf(TEXT("%s  +%d"),*Who,T.Got));
		break;
	case WWDomino::EDid::Drew:
		Clack(TEXT("domino_tick"),4,.6f);
		if (bMe) {for (int32 I=0;I<WWDomino::Tiles;I++) if (Fresh>>I&1) {Flies=I;FliesFrom=Heap;}}
		else Tell(Fill(GX("{0} bazardan daş götürdü","{0} drew from the market","{0} pazardan taş aldı"),Who));
		break;
	case WWDomino::EDid::Passed:
		Tell(bMe?GX("Uyğun daşın yoxdur, növbə keçdi","No tile of yours fits, the move goes on","Uygun taşın yok, sıra geçti"):Fill(GX("{0} keçir: uyğun daşı yoxdur","{0} passes: no tile fits","{0} geçiyor: uygun taşı yok"),Who));
		break;
	default: break;
	}
	HeldWas=Held;
	if (T.Mine()&&!T.bEnded) {Home.C->Sound(Home.C->UiMove,.6f);if (!T.Draws()) for (int32 I=0;I<WWDomino::Tiles;I++) if ((Held>>I&1)&&Goes(T.R,I).Num()) {Spots.At=FString::Printf(TEXT("tile%d"),I);break;}} // the keys stand on a tile that may be played
}

// ---- the page
void FGXFelt::Stone(FGXPaint& P,int32 T,const FVector2D& Mid,const FVector2D& D,double Px1,double Face,const FLinearColor& Tint) {Home.Tables->DominoStone(P.H,P,T,Mid,D,Px1,Face,Tint);}
void FGXFelt::Draw(AWWHUD& H)
{
	using namespace WWFeltNet;
	if (!H.Canvas) return;
	auto& Pa=FGXParty::Get();
	const float K=H.Canvas->SizeY/1080.f,W=H.Canvas->SizeX/K;
	const double Now=FPlatformTime::Seconds();
	if (Now-DrawnAt>1) {Health=Home.C->Health;Serial=Pa.Seen.Serial-1;Sent=Serial-1;Chosen=-1;Hands=Pa.Went;HeldWas=Pa.Seen.R.Held[Pa.Seen.Me];for (auto& X:MyAt) X=FVector2D(W/2,900);for (auto& X:Sits) X=FVector2D(W/2,92);} // News asks for them before they are drawn
	DrawnAt=Now;
	if (!Home.Title&&FGXCoop::Get().Two()&&Home.C->Health<Health-.5f) // something bites: he is on his feet at once, and a robot plays on
	{
		Pa.Rise();
		Home.Feedback(GX("Sənə hücum var, yerində robot oynayır","You are under attack, a robot plays on for you","Saldırı altındasın, yerine robot oynuyor"));Home.ToastTime=6;
		return;
	}
	Health=Home.C->Health;
	if (Serial!=Pa.Seen.Serial||Hands!=Pa.Went) {Hands=Pa.Went;News();}
	FGXPaint P(H,W,K);
	if (Home.Title) Home.DrawBack(H,W,K);
	P.Box(0,0,W,1080,FLinearColor(.004f,.007f,.01f,.86f));
	FVector2D Mouse;
	const bool bMoved=Home.MouseMoved(H,K,Mouse);
	const FBox2D B(FVector2D(Left,24+StripHigh+12),FVector2D(W-PanelWide-60,1080-24-HandHigh-10));
	DrawOthers(P,FBox2D(FVector2D(B.Min.X-6,24),FVector2D(B.Max.X+6,24+StripHigh)));
	DrawTable(P,B);
	DrawMine(P,FBox2D(FVector2D(B.Min.X-6,B.Max.Y+10),FVector2D(B.Max.X+6,1080-24)));
	DrawPanel(P,W-PanelWide-40,PanelWide);
	if (Pa.Seen.bEnded&&Now-DoneAt>1.1) DrawEnd(P,B);
	else if (!Told1.IsEmpty()&&Now-ToldAt<2.8)
	{
		const double Long1=FMath::Min(P.Long(Told1,21,Bold)+48,float(B.GetSize().X-40)),Y=B.Max.Y-40,Mid=B.GetCenter().X;
		P.Box(Mid-Long1/2,Y-22,Long1,44,GXC::Panel);P.Squeeze(Told1,Mid,Y,21,float(Long1-30),GXC::Text,Bold,1);
	}
	Spots.Done(bMoved,Mouse);
}
// The others: next to him at the right, before him at the left, opposite in the middle. Their backs; when the hand is over the tiles lie open.
void FGXFelt::DrawOthers(FGXPaint& P,const FBox2D& B)
{
	using namespace WWFeltNet;
	const auto& T=FGXParty::Get().Seen;
	const int32 Seats=T.R.Seats,Many=Seats-1;
	const double Gap=12,Each=(B.GetSize().X-Gap*(Many-1))/Many;
	const FString Speaks=FGXCoop::Get().Two()?FWWTalk::Get().Heard()?FGXCoop::Get().Friend:FString():FGXParty::Get().Speaker();
	for (int32 N=0;N<Many;N++)
	{
		const int32 Seat=(T.Me+(Many==1?1:3-N))%Seats; // from the left: who plays before him, his partner, who plays after him
		const auto& S=T.Seat[Seat];
		const FBox2D In(FVector2D(B.Min.X+N*(Each+Gap),B.Min.Y),FVector2D(B.Min.X+N*(Each+Gap)+Each,B.Max.Y));
		const bool bTurn=!T.bEnded&&T.R.Turn==Seat,bMate=Seats==4&&(Seat&1)==(T.Me&1);
		Sits[Seat]=In.GetCenter()+FVector2D(0,20);
		P.Box(In,GXC::Panel);
		P.Box(In.Min.X,In.Min.Y,Each,3,bMate?GXC::Copper:Blue);
		if (bTurn) P.Rim(In,2,Amber);
		double X=In.Min.X+34;
		if (S.Is==WWDomino::ESeat::Robot) {P.Box(X-14,In.Min.Y+16,28,22,GXC::Hex(0x51606A));P.Box(X-8,In.Min.Y+23,5,6,Amber);P.Box(X+3,In.Min.Y+23,5,6,Amber);}
		else GXBadge(P,FVector2D(X,In.Min.Y+27),17,S.Coat,S.Is==WWDomino::ESeat::Away?.45f:1);
		if (S.Is!=WWDomino::ESeat::Robot&&Name(Seat)==Speaks) {P.Pen.Ring(FVector2D(X,In.Min.Y+27),21,3,GXC::Green);P.Pen.Flush();}
		X+=30;
		X+=GXName(P,Name(Seat),X,In.Min.Y+27,22,GXC::Text,Bold,0,float(Each*.55))+12;
		const bool bAway=S.Is==WWDomino::ESeat::Away;
		const double Room=In.Max.X-50-X;
		FString Says=bAway?GX("çıxıb, robot oynayır","has left, a robot plays","çıktı, robot oynuyor"):bMate?GX("sənin ortağın","your partner","senin ortağın"):FString();
		if (bAway&&P.Long(Says,16)>Room) Says=GX("robot","robot","robot");
		if (P.Long(Says,16)<=Room) P.Write(Says,X,In.Min.Y+27,16,bMate&&!bAway?GXC::Copper:GXC::Muted); // beside a long name on a narrow screen there is no room for it
		P.Write(FString::FromInt(T.Many[Seat]),In.Max.X-16,In.Min.Y+27,22,GXC::Muted,Bold,2);
		const double Px1=8,Step=FMath::Min(26.,(Each-40)/FMath::Max(1,T.Many[Seat]));
		TArray<int32> Open;
		if (T.bEnded) for (int32 I=0;I<WWDomino::Tiles;I++) if (T.Open[Seat]>>I&1) Open.Add(I);
		for (int32 I=0;I<T.Many[Seat];I++) Stone(P,Open.IsValidIndex(I)?Open[I]:0,FVector2D(In.GetCenter().X+(I-(T.Many[Seat]-1)/2.)*Step,In.Min.Y+70),FVector2D(0,-1),Px1,Open.IsValidIndex(I)?1:-1,FLinearColor::White);
	}
}
void FGXFelt::DrawTable(FGXPaint& P,const FBox2D& B)
{
	using namespace WWFeltNet;
	const auto& T=FGXParty::Get().Seen;
	const auto& R=T.R;
	const FVector2D Size=B.GetSize();
	P.Box(B.Min.X-6,B.Min.Y-6,Size.X+12,Size.Y+12,GXC::Hex(0x120B07));
	if (auto* Desk=Home.Pictured("DominoDesk")) P.Picture(Desk,B,FLinearColor(.62f,.60f,.58f));
	else P.Box(B,GXC::Hex(0x54351F));
	P.Down(B.Min.X,B.Max.X,B.Min.Y,B.Min.Y+70,FLinearColor(0,0,0,.35f),FLinearColor(0,0,0,0));
	P.Down(B.Min.X,B.Max.X,B.Max.Y-70,B.Max.Y,FLinearColor(0,0,0,0),FLinearColor(0,0,0,.35f));
	std::vector<WWDomino::FPlace> Places;
	WWDomino::Layout(R,WWDomino::FArea(),Places);
	// Where the chosen tile may go, or the one under the pointer.
	int32 Asks=Free()?Chosen:-1;
	if (Asks<0&&Free()&&Spots.At.StartsWith(TEXT("tile"))) Asks=FCString::Atoi(*Spots.At.Mid(4));
	TArray<TPair<WWDomino::FPlace,WWDomino::FPut>> Offers;
	if (Asks>=0&&Asks<WWDomino::Tiles) for (const auto& G:Goes(R,Asks)) if (WWDomino::FPlace A;Would(R,G,A)) Offers.Emplace(A,G);
	// As near as the whole chain allows.
	double U0=-14,U1=22,V0=-9,V1=9;
	auto Holds=[&](const WWDomino::FPlace& A) {const double Wu=A.DU?2.5:1.25,Wv=A.DU?1.25:2.5;U0=FMath::Min(U0,A.U-Wu);U1=FMath::Max(U1,A.U+Wu);V0=FMath::Min(V0,A.V-Wv);V1=FMath::Max(V1,A.V+Wv);};
	for (const auto& A:Places) Holds(A);
	for (const auto& G:Offers) Holds(G.Key);
	const float Dt=FMath::Min(.1f,float(FApp::GetDeltaTime())); // the world may stand still under it
	Px=FMath::FInterpTo(Px,FMath::Clamp(FMath::Min(Size.X/(U1-U0+7),Size.Y/(V1-V0+7)),8.,24.),Dt,5.f);
	U=FMath::FInterpTo(U,(U0+U1)/2,Dt,5.f);V=FMath::FInterpTo(V,(V0+V1)/2,Dt,5.f);
	auto Seen=[&](const WWDomino::FPlace& A) {return B.GetCenter()+FVector2D(A.U-U,V-A.V)*Px;};
	auto Way=[](const WWDomino::FPlace& A) {return FVector2D(A.DU,-A.DV)*(A.bLowFirst?1.:-1.);};
	const double Age=FPlatformTime::Seconds()-DoneAt,Gone1=FMath::SmoothStep(0.,.34,Age);
	const int32 Last=R.NLaid?R.Laid[R.NLaid-1].Tile:-1;
	for (int32 Pass=0;Pass<2;Pass++) for (const auto& A:Places) // the one on its way lies over the others
	{
		const bool bGoes=A.Tile==Flies&&T.Did==WWDomino::EDid::Put&&Gone1<1;
		if (bGoes!=(Pass==1)) continue;
		const FVector2D At=bGoes?FMath::Lerp(FliesFrom,Seen(A),Gone1):Seen(A),D=Way(A);
		Stone(P,A.Tile,At,D,Px*(bGoes?1+.25*FMath::Sin(Gone1*PI):1.),1,FLinearColor::White);
		if (A.Tile==Last&&!bGoes&&!T.bEnded) {const FVector2D Half=A.DU?FVector2D(2.6,1.35)*Px:FVector2D(1.35,2.6)*Px;P.Rim(FBox2D(At-Half,At+Half),3,Amber);}
	}
	for (const auto& G:Offers)
	{
		const FVector2D At=Seen(G.Key),Half=(G.Key.DU?FVector2D(2.5,1.25):FVector2D(1.25,2.5))*Px;
		const FBox2D Its(At-Half,At+Half);
		const bool On=Chosen>=0&&Spots.Add(FString::Printf(TEXT("end%d"),G.Value.Arm),Its.ExpandBy(6),[this,Put=G.Value] {Lays(Put);});
		Stone(P,Asks,At,Way(G.Key),Px,1,FLinearColor(1,1,1,On?.95f:.45f));
		P.Rim(Its.ExpandBy(3),3,On?FLinearColor::White:Amber);
	}
	if (Chosen>=0) {P.Box(B.GetCenter().X-190,B.Min.Y+14,380,40,GXC::Panel);P.Squeeze(GX("Hansı uca qoyursan?","Which end does it go to?","Hangi uca koyuyorsun?"),B.GetCenter().X,B.Min.Y+34,20,350,GXC::Text,Bold,1);}
}
void FGXFelt::DrawMine(FGXPaint& P,const FBox2D& B)
{
	using namespace WWFeltNet;
	const auto& T=FGXParty::Get().Seen;
	P.Box(B,GXC::Panel);
	if (T.Mine()) P.Rim(B,2,Amber);
	TArray<int32> Mine;
	for (int32 I=0;I<WWDomino::Tiles;I++) if (T.R.Held[T.Me]>>I&1) Mine.Add(I);
	const double Step=Mine.Num()>1?FMath::Min(82.,(B.GetSize().X-48-68)/(Mine.Num()-1)):0,Age=FPlatformTime::Seconds()-DoneAt;
	const bool bCan=Free()&&T.R.Can(T.Me);
	for (int32 I=0;I<Mine.Num();I++)
	{
		const int32 It=Mine[I];
		FVector2D At(B.GetCenter().X+(I-(Mine.Num()-1)/2.)*Step,B.GetCenter().Y);
		const FBox2D Its(At-FVector2D(FMath::Min(34.,FMath::Max(17.,Step/2)),70),At+FVector2D(FMath::Min(34.,FMath::Max(17.,Step/2)),70));
		const bool bFits=!T.Mine()||Goes(T.R,It).Num()>0;
		const bool On=!T.bEnded&&Spots.Add(FString::Printf(TEXT("tile%d"),It),Its,[this,It] {Tile(It);});
		At.Y-=Chosen==It?14:On?7:0;
		if (It==Flies&&T.Did==WWDomino::EDid::Drew&&Age<.34) At=FMath::Lerp(FliesFrom,At,FMath::SmoothStep(0.,.34,Age));
		MyAt[It]=At;
		Stone(P,It,At,FVector2D(0,-1),26,1,bFits&&(bCan||!T.Mine()||T.bEnded)?FLinearColor(1,1,1,Waits()?.6f:1.f):FLinearColor(.36f,.36f,.38f,1));
		if (Chosen==It||(T.R.Must==It&&T.Mine())||(On&&!T.bEnded)) P.Rim(FBox2D(At-FVector2D(35,68),At+FVector2D(35,68)),3,On&&Chosen!=It?FLinearColor::White:Amber);
	}
	if (Mine.IsEmpty()&&!T.bEnded) P.Write(GX("Daşın qalmayıb","You have no tiles left","Taşın kalmadı"),B.GetCenter().X,B.GetCenter().Y,22,GXC::Muted,nullptr,1);
}
void FGXFelt::DrawPanel(FGXPaint& P,double X0,double Wide)
{
	using namespace WWFeltNet;
	auto& Pa=FGXParty::Get();
	const auto& T=Pa.Seen;
	const auto& R=T.R;
	const double In=X0+24,Broad=Wide-48;
	const int32 Goal=WWDomino::Goal[R.Kind?1:0],Us=T.Me&1;
	const FString Kinds[2]={TEXT("101"),TEXT("Telefon")},Levels[3]={GX("zəif","weak","zayıf"),GX("orta","medium","orta"),GX("güclü","strong","güçlü")};
	P.Box(X0,24,Wide,1032,GXC::Panel);
	P.Write(Kinds[R.Kind?1:0],In,62,30,GXC::Text,TEXT("Bold"));
	P.Write(FString::Printf(TEXT("%s, %d"),R.Seats==4?*GX("2-yə 2","2 against 2","2'ye 2"):*GX("1-ə 1","1 against 1","1'e 1"),Goal),In+Broad,64,17,GXC::Muted,nullptr,2);
	P.Squeeze(T.Winner>=0?GX("Oyun bitdi","The game is over","Oyun bitti"):T.bEnded?GX("Əl bitdi","The hand is over","El bitti"):T.Draws()?GX("Uyğun daşın yoxdur, bazardan götür","No tile fits, draw from the market","Uygun taşın yok, pazardan al"):T.Mine()?GX("Növbə səndədir","It is your move","Sıra sende"):Fill(GX("Növbə: {0}","Now plays: {0}","Sıra: {0}"),Name(R.Turn)),In,98,20,float(Broad),T.Mine()?GXC::Copper:GXC::Muted,Bold);
	P.Box(In,122,Broad,1,GXC::Line);
	auto SideName=[&](int32 Side) {return R.Seats==4?Side==Us?GX("Siz","Your team","Siz"):GX("Onlar","The others","Onlar"):Name(Side);};
	for (int32 Row=0;Row<2;Row++)
	{
		const int32 Side=Row?1-Us:Us;
		const double Y=154+Row*62;
		GXName(P,SideName(Side),In,Y,24,GXC::Text,Bold,0,float(Broad*.6));
		P.Write(FString::FromInt(T.Score[Side]),In+Broad,Y,32,!T.bEnded&&(R.Turn&1)==Side?GXC::Copper:GXC::Text,TEXT("Bold"),2);
		P.Box(In,Y+23,Broad,5,GXC::Dim);P.Box(In,Y+23,Broad*FMath::Clamp(double(T.Score[Side])/Goal,0.,1.),5,Row?Blue:GXC::Copper);
	}
	double Y=268;
	if (R.Kind)
	{
		const int32 Sum=R.NLaid?R.Sum():0;
		P.Write(GX("Açıq ucların cəmi","The open ends add up to","Açık uçların toplamı"),In,Y,19,GXC::Muted);
		P.Write(FString::FromInt(Sum),In+Broad,Y,26,Sum>0&&Sum%5==0?GXC::Green:GXC::Text,Bold,2);
		Y+=36;
	}
	if (T.Carry>0) {P.Write(GX("Növbəti əli udana qalan xal","Waits for the next winner","Sonraki kazanana kalan puan"),In,Y,18,GXC::Muted);P.Write(FString::FromInt(T.Carry),In+Broad,Y,22,GXC::Text,Bold,2);Y+=34;}
	bool bRobots=false;
	for (int32 I=0;I<R.Seats;I++) bRobots|=T.Seat[I].Is!=WWDomino::ESeat::Human;
	if (bRobots) {P.Write(GX("Robotlar","Robots","Robotlar"),In,Y,18,GXC::Muted);P.Write(Levels[FMath::Clamp(T.Level,0,2)],In+Broad,Y,19,GXC::Text,nullptr,2);Y+=34;}
	// The hands so far, down to the market, or to the button when all tiles have been dealt.
	const double Low=1056-24-48-24,Market=Low-34-196,End=R.Seats==2?Market-52:Low-60;
	P.Box(In,Y,Broad,1,GXC::Line);Y+=24;
	P.Write(GX("Əl","Hand","El"),In,Y,17,GXC::Muted,Bold);
	for (int32 Row=0;Row<2;Row++) GXName(P,SideName(Row?1-Us:Us),In+Broad-(Row?0:140),Y,17,GXC::Muted,Bold,2,Row?120.f:150.f);
	const int32 Done=int32(T.Notes.size()),Rows=FMath::Max(1,FMath::FloorToInt32((End-Y)/28)),Before=T.Hands-Done; // the oldest notes are not sent
	for (int32 I=FMath::Max(0,Done-Rows);I<Done;I++)
	{
		Y+=28;
		if (I&1) P.Box(In-12,Y-14,Broad+24,28,GXC::Hair);
		P.Write(FString::FromInt(FMath::Max(0,Before)+I+1),In,Y,18,GXC::Muted);
		for (int32 Row=0;Row<2;Row++) {const int32 Got1=T.Notes[size_t(I)].Gain[Row?1-Us:Us];P.Write(FString::FromInt(Got1),In+Broad-(Row?0:140),Y,20,Got1?GXC::Text:GXC::Muted,Bold,2);}
	}
	if (R.Seats==2)
	{
		const bool bDraws=T.Draws();
		const int32 Free1=FMath::Max(0,int32(R.Left)-R.Stays());
		P.Write(GX("Bazar","Market","Pazar"),In,Market-22,20,bDraws?GXC::Copper:GXC::Text,Bold);
		P.Write(R.Stays()&&R.Left?FString::Printf(TEXT("%d   %s"),Free1,*GX("sonuncu 2 daş qalır","the last 2 stay","son 2 taş kalır")):FString::FromInt(Free1),In+Broad,Market-22,17,GXC::Muted,nullptr,2);
		const double Step=Broad/7;
		Heap=FVector2D(In+Broad/2,Market+96);
		for (int32 I=0;I<WWDomino::Tiles;I++) if (R.Market[I]>=0)
		{
			const FVector2D At(In+Step*(I%7+.5),Market+48+(I/7)*96);
			const FBox2D Its(At-FVector2D(22,44),At+FVector2D(22,44));
			const bool On=bDraws&&Free()&&Spots.Add(FString::Printf(TEXT("slot%d"),I),Its,[this,I,At] {Heap=At;Slot(I);});
			Stone(P,0,At-FVector2D(0,On?5:0),FVector2D(0,1),17,-1,bDraws?FLinearColor::White:FLinearColor(.55f,.55f,.55f,1));
			if (bDraws) P.Rim(Its.ExpandBy(1),On?2:1,On?FLinearColor::White:GXC::Copper*FLinearColor(1,1,1,.45f));
		}
	}
	const auto& Ear=FWWTalk::Get();
	if (const auto* Set=UWWUserSettings::Get();Set->TalkMode<2) P.Squeeze(Ear.On()?GX("Danışırsan","You are talking","Konuşuyorsun"):Set->TalkMode==0?WWKeySays("Talk")+GX("  basılı: danış","  held: talk","  basılı: konuş"):GX("Mikrofon açıqdır","The microphone is open","Mikrofon açık"),In,Low-14,17,float(Broad),Ear.On()?GXC::Copper:GXC::Muted);
	GXButton(P,Spots,TEXT("leave"),FBox2D(FVector2D(In,Low+8),FVector2D(In+Broad,Low+56)),GX("Masadan qalx","Leave the table","Masadan kalk")+TEXT("   Esc"),[this] {FGXParty::Get().Rise();});
}
// The hand is over, or the match.
void FGXFelt::DrawEnd(FGXPaint& P,const FBox2D& B)
{
	using namespace WWFeltNet;
	const auto& T=FGXParty::Get().Seen;
	const auto& Its=T.End;
	const bool bAll=T.Winner>=0,bTeams=T.R.Seats==4;
	const int32 Us=T.Me&1,Who=bAll?T.Winner:Its.Winner;
	const FString Them=bTeams?GX("Onlar","The others","Onlar"):Name(1-Us);
	const FString Head=Who<0?GX("Bərabər","Even","Berabere"):Who==Us?bAll?bTeams?GX("Oyunu siz uddunuz","Your team wins the game","Oyunu siz kazandınız"):GX("Oyunu sən uddun","You win the game","Oyunu sen kazandın"):bTeams?GX("Bu əli siz uddunuz","Your team takes this hand","Bu eli siz kazandınız"):GX("Bu əli sən uddun","You take this hand","Bu eli sen kazandın")
		:bAll?GX("Oyunu uduzdun","The game is lost","Oyunu kaybettin"):Fill(GX("Bu əl: {0}","This hand: {0}","Bu el: {0}"),Them);
	TArray<FString> Why;
	if (T.bStraight) Why.Add(GX("Uclar düz 35 etdi, oyun dərhal bitdi","The ends made exactly 35, that wins at once","Uçlar tam 35 etti, oyun hemen bitti"));
	if (Its.bFish) Why.Add(GX("Balıq: oyun bağlandı","A fish: the game was blocked","Balık: oyun kapandı"));
	if (!T.bStraight) Why.Add(FString::Printf(TEXT("%s: %d, %s: %d"),bTeams?*GX("Sizdə qalan","Left with you two","Sizde kalan"):*GX("Əlində qalan","Left in your hand","Elinde kalan"),Its.Pips1[Us],*Them,Its.Pips1[1-Us]));
	if (Its.bTooFew) Why.Add(GX("İlk xal 13-dən az ola bilməz, yazılmadı","The first gain must be at least 13, nothing was written","İlk puan 13'ten az olamaz, yazılmadı"));
	else if (Its.bNoMore) Why.Add(GX("300 xaldan sonra əldə qalan daşlar yazılmır","From 300 points on, tiles left in the hand are not written","300 puandan sonra elde kalan taşlar yazılmaz"));
	else if (Its.Winner<0&&!T.R.Kind) Why.Add(GX("Bu xallar növbəti əli udana qalır","These points go to the winner of the next hand","Bu puanlar sonraki eli kazanana kalır"));
	const double Mid=B.GetCenter().X,Wide=FMath::Min(700.,B.GetSize().X-40),Y=B.GetCenter().Y-140;
	P.Box(Mid-Wide/2,Y,Wide,284,GXC::Ink);P.Box(Mid-Wide/2,Y,Wide,3,Who==Us?GXC::Green:GXC::Copper);
	P.Squeeze(Head+(Its.Gain&&Who==Its.Winner?FString::Printf(TEXT("   +%d"),Its.Gain):FString()),Mid,Y+46,36,float(Wide-40),GXC::Text,TEXT("Bold"),1);
	P.Write(FString::Printf(TEXT("%d : %d"),T.Score[Us],T.Score[1-Us]),Mid,Y+92,28,GXC::Copper,TEXT("Bold"),1);
	for (int32 I=0;I<Why.Num();I++) P.Squeeze(Why[I],Mid,Y+126+I*22,17,float(Wide-40),GXC::Muted,nullptr,1);
	// All of them say when they are ready, and are not waited for longer than three quarters of a minute.
	const bool bReady=T.Seat[T.Me].bReady;
	FString Slow;
	for (int32 I=0;I<T.R.Seats;I++) if (I!=T.Me&&T.Seat[I].Is==WWDomino::ESeat::Human&&!T.Seat[I].bReady) Slow+=(Slow.IsEmpty()?TEXT(""):TEXT(", "))+Name(I);
	P.Squeeze(Slow.IsEmpty()?FString():bReady?Fill(GX("Gözlənilir: {0}","Waiting for {0}","Bekleniyor: {0}"),Slow):FString(),Mid,Y+202,17,float(Wide-40),GXC::Copper,nullptr,1);
	GXButton(P,Spots,TEXT("next"),FBox2D(FVector2D(Mid-210,Y+222),FVector2D(Mid-6,Y+270)),bReady?GX("Hazırsan","You are ready","Hazırsın"):bAll?GX("Yenə oynayaq","Play again","Tekrar oynayalım"):GX("Növbəti əl","Next hand","Sonraki el"),bReady?TFunction<void()>():[] {WWDomino::FAct A;A.What=WWDomino::FAct::Next;FGXParty::Get().Act(A);},1);
	GXButton(P,Spots,TEXT("rise"),FBox2D(FVector2D(Mid+6,Y+222),FVector2D(Mid+210,Y+270)),GX("Masadan qalx","Leave the table","Masadan kalk"),[] {FGXParty::Get().Rise();});
}
#undef GX

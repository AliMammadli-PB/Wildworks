// The cards on the table of the evening room: a patience for one, and Durak with the robot. What may be done stands in CardGame.h; here it is drawn and played.
// The page of Durak is drawn from FSeen alone, which is what the seat of this player may see: the other's cards are only counted. So another person can sit there later.
#include "GenesisCards.h"
#include "CardGame.h"
#include "GenesisPaint.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWSettings.h"
#include "Async/Async.h"
#include "Camera/CameraComponent.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "UObject/StrongObjectPtr.h"
#include <algorithm>
#include <atomic>
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWDeck
{
	enum ESpot : int32 {Place0=60,ToLone=100,ToTwo,Easy,Fair,Hard,Begin,GoOn,Anew,Back,Tip,Draw1,Up1,Other,Leave,Act}; // below 52 a card, from Place0 a place of the patience (WWCards::EPlace)
	enum EShape : int32 {King=4,Queen=5,Jack=6,Shapes};                                                         // 0 to 3 are the suits
	static const FLinearColor Paper=GXC::Hex(0xF4EEDD),RedInk=GXC::Hex(0xA81E19),BlackInk=GXC::Hex(0x17181C);
	static constexpr double Tall=1.4; // a card is so many times higher than wide

	static bool Holds(TConstArrayView<FVector2D> P,double X,double Y) // is the point inside the outline
	{
		bool bIn=false;
		for (int32 I=0,J=P.Num()-1;I<P.Num();J=I++) if ((P[I].Y>Y)!=(P[J].Y>Y)&&X<(P[J].X-P[I].X)*(Y-P[I].Y)/(P[J].Y-P[I].Y)+P[I].X) bIn=!bIn;
		return bIn;
	}
	static bool Near(double X,double Y,double X0,double Y0,double R) {return FMath::Square(X-X0)+FMath::Square(Y-Y0)<R*R;}
	static bool Heart(double X,double Y)
	{
		X=FMath::Abs(X);
		return Near(X,Y,.42,-.3,.44)||(Y>-.3&&Y<=-.0125&&X<.42)||(Y>-.0125&&X<(.86-Y)*.863);
	}
	static bool Stem(double X,double Y) {return Y>.2&&Y<.88&&FMath::Abs(X)<.05+FMath::Square(FMath::Max(0.,Y-.3))*.85;}
	static bool Inside(int32 Shape,double X,double Y) // -1 to 1, Y down
	{
		switch (Shape)
		{
		case WWCards::Spades:return Heart(X*1.04,-(Y+.03)*1.04)||Stem(X,Y);
		case WWCards::Hearts:return Heart(X,Y);
		case WWCards::Clubs:return Near(X,Y,0,-.46,.385)||Near(FMath::Abs(X),Y,.44,.13,.385)||Near(X,Y,0,-.02,.2)||Stem(X,Y);
		case WWCards::Diamonds:return FMath::Abs(X)/.68+FMath::Abs(Y)/.92<1;
		case King:
		{
			static const FVector2D Crown[]={{-.8,-.36},{-.44,.02},{0,-.6},{.44,.02},{.8,-.36},{.66,.36},{-.66,.36}};
			return Holds(Crown,X,Y)||(FMath::Abs(X)<.68&&Y>.44&&Y<.7)||Near(X,Y,0,-.72,.11)||Near(FMath::Abs(X),Y,.82,-.46,.1);
		}
		case Queen:
		{
			static const FVector2D Tiara[]={{-.76,-.12},{-.5,.2},{-.38,-.36},{-.16,.14},{0,-.56},{.16,.14},{.38,-.36},{.5,.2},{.76,-.12},{.62,.42},{-.62,.42}};
			return Holds(Tiara,X,Y)||(FMath::Abs(X)<.64&&Y>.5&&Y<.66)||Near(X,Y,0,-.67,.09)||Near(FMath::Abs(X),Y,.39,-.46,.08)||Near(FMath::Abs(X),Y,.79,-.21,.08);
		}
		case Jack:
			X=FMath::Abs(X);
			return Y>-.74&&X>.055&&FMath::Abs(Y+.16)>.055&&X<(Y<.1?.6:.6*FMath::Sqrt(FMath::Max(0.,1-FMath::Square((Y-.1)/.74))));
		}
		return false;
	}
	// Drawn once, on the first sitting down: no picture has to be shipped. Each pixel is asked nine times, so the edges are soft.
	static UTexture2D* Made(int32 Wide,int32 High,TFunctionRef<FLinearColor(double,double)> Ink)
	{
		TArray<FColor> Dots;Dots.SetNumUninitialized(Wide*High);
		for (int32 Y=0;Y<High;Y++) for (int32 X=0;X<Wide;X++)
		{
			FLinearColor Sum(0,0,0,0);
			for (int32 I=0;I<9;I++) {const FLinearColor V=Ink(X+(I%3+.5)/3,Y+(I/3+.5)/3);Sum+=FLinearColor(V.R*V.A,V.G*V.A,V.B*V.A,V.A);}
			Dots[Y*Wide+X]=Sum.A>0?FLinearColor(Sum.R/Sum.A,Sum.G/Sum.A,Sum.B/Sum.A,Sum.A/9).ToFColor(true):FColor(255,255,255,0);
		}
		auto* T=UTexture2D::CreateTransient(Wide,High,PF_B8G8R8A8);
		if (!T) return nullptr;
		T->Filter=TF_Bilinear;T->AddressX=T->AddressY=TA_Clamp;T->NeverStream=true;T->SRGB=true;
		auto& Mip=T->GetPlatformData()->Mips[0];
		FMemory::Memcpy(Mip.BulkData.Lock(LOCK_READ_WRITE),Dots.GetData(),Dots.Num()*sizeof(FColor));
		Mip.BulkData.Unlock();
		T->UpdateResource();
		return T;
	}
	static double Out(double X,double Y,double Wide,double High,double In1,double Round) // how far outside of a box with round corners
	{
		const double Qx=FMath::Abs(X-Wide/2)-(Wide/2-In1-Round),Qy=FMath::Abs(Y-High/2)-(High/2-In1-Round);
		return FMath::Sqrt(FMath::Square(FMath::Max(Qx,0.))+FMath::Square(FMath::Max(Qy,0.)))+FMath::Min(FMath::Max(Qx,Qy),0.)-Round;
	}
	static FString Word(const std::string& V) {return UTF8_TO_TCHAR(V.c_str());}
	static uint64 Dice() {return FPlatformTime::Cycles64()*0x9E3779B97F4A7C15ull^uint64(FMath::Rand());}
}

// One thought, away from the game's thread. It knows what the robot's seat sees.
struct FGXCardMind
{
	WWCards::FSeen Sees;
	int32 Level=1,Found=WWCards::Pass;
	uint64 Dice=0;
	std::atomic<bool> bDone{false};
};
struct FGXCards
{
	WWCards::FPatience Lone;
	WWCards::FEvening Two;
	int32 Game=0,Level=1,NextGame=0,NextLevel=1,Wins=0,Dealt=0; // Game: 0 the patience, 1 Durak; Next: what is marked in the window before a game
	FString Kept;                      // what the save says, as it was last read or written
	bool bAsk=true;                    // that window is open
	bool bByHand=false;                // he has taken something back: the rest does not run home by itself then
	bool bKeys=false;                  // he steers with the arrows
	int32 Col=0,Line=1,Deep=0,Hand=0;  // where they are

	FVector2D At[52],Goes[52];         // every card moves by itself to where it belongs
	float Face[52]={},Lag[52]={};      // 0 its back, 1 its face; seconds until it sets out
	bool Here[52]={},Open[52]={},Dull[52]={};
	TArray<int32> Row;                 // the cards as they lie, the lowest first
	FVector2D Stack=FVector2D(200,200),Theirs=FVector2D(700,0),Heap=FVector2D(-200,500); // where cards come from and go to
	double Wide=150;

	TArray<TPair<FBox2D,int32>> Spots; // what can be clicked; what is drawn later lies on top
	FBox2D Zone[12];
	FVector2D Mouse=FVector2D(-1,-1),Pressed=FVector2D(-1,-1);
	int32 On=-1,PressOn=-1,ClickOn=-1; // under the pointer; where it went down; what was clicked last
	bool bHold=false,bDrag=false;
	int32 Off=-1,Many=1;               // taken up: from this place, so many
	WWCards::FMove Hint;
	float Since=0,ClickAge=9,HintAge=9,ToldAge=9,HoldFor=0,Waited=0,Least=1;
	FString Told;
	WWCards::FSeen Last;               // the table as it was before it was cleared: seen for a moment longer
	TSharedPtr<FGXCardMind,ESPMode::ThreadSafe> Mind;

	TStrongObjectPtr<UTexture2D> Body,Rear,Large[WWDeck::Shapes],Small[4];
	void Paint()
	{
		using namespace WWDeck;
		if (Body.IsValid()) return;
		const FLinearColor Edge=GXC::Hex(0xBDB299),Deep1=GXC::Hex(0x15343B),Lace=GXC::Hex(0xB57A45);
		Body.Reset(Made(240,336,[&](double X,double Y){const double D=Out(X,Y,240,336,1,17);return D>0?FLinearColor(Edge.R,Edge.G,Edge.B,0):D>-2?Edge:Paper;}));
		Rear.Reset(Made(240,336,[&](double X,double Y)
		{
			const double D=Out(X,Y,240,336,1,17);
			if (D>0) return FLinearColor(Edge.R,Edge.G,Edge.B,0);
			if (D>-2) return Edge;
			if (D>-11) return Paper;
			if (D>-14) return Lace;
			const double R=FMath::Sqrt(FMath::Square(X-120)+FMath::Square(Y-168));
			if (R<38) return R>34||(R>10&&R<13)||(R<30&&R>15&&FMath::Abs(FMath::Sin(4*FMath::Atan2(Y-168,X-120)))<.16)?Lace:Deep1;
			const double A=FMath::Frac((X+Y)/24),B=FMath::Frac((X-Y)/24+100);
			return A<.09||B<.09?FMath::Lerp(Deep1,Lace,.62f):Near(A,B,.545,.545,.1)?FMath::Lerp(Deep1,Lace,.8f):Deep1;
		}));
		for (int32 I=0;I<Shapes;I++) Large[I].Reset(Made(128,128,[I](double X,double Y){return FLinearColor(1,1,1,Inside(I,X/64-1,Y/64-1)?1:0);}));
		for (int32 I=0;I<4;I++) Small[I].Reset(Made(40,40,[I](double X,double Y){return FLinearColor(1,1,1,Inside(I,X/20-1,Y/20-1)?1:0);}));
	}
	void Forget() {Mind.Reset();Waited=0;}
	void Clear1() {for (bool& B:Here) B=false;Off=-1;bDrag=bHold=false;HintAge=ToldAge=9;HoldFor=0;Deep=Hand=0;}
	void Tell(const FString& V) {Told=V;ToldAge=0;}
	bool LoneOn() const {return Lone.Live()&&!Lone.Won();}
	bool TwoOn() const {return Two.Live()&&Two.Now.Phase!=WWCards::Over;}
	WWCards::FSeen View() const {return HoldFor>0?Last:Two.Now.See(0);}
	bool Mine() const {return Game==1&&!bAsk&&HoldFor<=0&&Two.Live()&&Two.Now.Turn()==0;}
	// His hand as it lies before him: suit by suit, the trumps last.
	static TArray<int32> Sorted(const WWCards::FSeen& V)
	{
		TArray<int32> All;
		const int32 Trump=WWCards::Suit(V.Trump);
		for (int32 I=1;I<=4;I++) for (int32 R=0;R<13;R++) if (const int32 Its=WWCards::Card((Trump+I)%4,R);V.Mine&WWCards::Bit(Its)) All.Add(Its);
		return All;
	}
	// Where a card of the patience lies that can be taken, and with how many.
	bool Where(int32 Card,int32& Place,int32& Many1) const
	{
		for (int32 P=0;P<WWCards::Piles;P++) for (int32 I=Lone.Down[P];I<int32(Lone.Lies[P].size());I++) if (Lone.Lies[P][size_t(I)]==Card) {Place=P;Many1=int32(Lone.Lies[P].size())-I;return true;}
		for (int32 P=WWCards::Waste;P<WWCards::Stock;P++) if (Lone.Top(P)==Card) {Place=P;Many1=1;return true;}
		return false;
	}
};

void FGXParlour::CardsSay(const TCHAR* Prefix,int32 Count,const TCHAR* Instead,int32 Others,float Loud,float High)
{
	Home.Clatter(Prefix,Count,Instead,Others,C->Camera->GetComponentLocation()+C->Camera->GetForwardVector()*60-FVector(0,0,30),Loud,High,false);
}

// ---- the save: "1|game level won dealt|the patience|durak"
void FGXParlour::CardsRead()
{
	if (Cards&&Cards->Kept==S->Cards) return;
	Cards=MakeShared<FGXCards>();
	auto& X=*Cards;
	X.Kept=S->Cards;
	TArray<FString> Parts,Words;
	X.Kept.ParseIntoArray(Parts,TEXT("|"),false);
	if (Parts.Num()<4||Parts[0]!=TEXT("1")) return;
	Parts[1].ParseIntoArrayWS(Words);
	if (Words.Num()>3)
	{
		X.Game=X.NextGame=FMath::Clamp(FCString::Atoi(*Words[0]),0,1);X.Level=X.NextLevel=FMath::Clamp(FCString::Atoi(*Words[1]),0,2);
		X.Wins=FMath::Max(0,FCString::Atoi(*Words[2]));X.Dealt=FMath::Max(0,FCString::Atoi(*Words[3]));
	}
	X.Lone.Read(TCHAR_TO_UTF8(*Parts[2]));
	X.Two.Read(TCHAR_TO_UTF8(*Parts[3]));
}
void FGXParlour::CardsKeep()
{
	auto& X=*Cards;
	X.Kept=S->Cards=FString::Printf(TEXT("1|%d %d %d %d|%s|%s"),X.Game,X.Level,X.Wins,X.Dealt,*WWDeck::Word(X.Lone.Write()),*WWDeck::Word(X.Two.Write()));
}
bool FGXParlour::CardsGoOn() const {return Cards&&(Cards->LoneOn()||Cards->TwoOn());}
void FGXParlour::CardsOpen()
{
	CardsRead();
	auto& X=*Cards;
	X.Paint();X.Clear1();X.Forget();
	X.Spots.Reset(); // until they are drawn there is nothing to press: he is still sitting down
	X.bAsk=X.Game?!X.TwoOn():!X.LoneOn();
	X.NextGame=X.Game;X.NextLevel=X.Level;X.Since=0;X.bKeys=false;
	bCards=true;
	CardsSay(TEXT("card_mix"),3,TEXT("domino_mix"),4,.35f);
}
void FGXParlour::CardsClose()
{
	if (!bCards) return;
	bCards=false;
	if (Cards) {CardsKeep();Cards->Forget();Cards->bHold=Cards->bDrag=false;}
}

// ---- moves
bool FGXParlour::CardsMove(int32 Off,int32 To,int32 Many)
{
	auto& X=*Cards;
	const bool bTurned=Off==WWCards::Stock&&X.Lone.Left.empty();
	if (!X.Lone.Do({int8_t(Off),int8_t(To),int8_t(Many)})) return false;
	X.Off=-1;X.Deep=0;X.HintAge=X.ToldAge=9;
	if (bTurned) CardsSay(TEXT("card_mix"),3,TEXT("domino_mix"),4,.3f,1.1f);
	else if (Off==WWCards::Stock) CardsSay(TEXT("card_flip"),4,TEXT("domino_tick"),4,.4f);
	else CardsSay(TEXT("card_put"),5,TEXT("domino_tick"),4,.5f,To>=WWCards::Home0?1.08f:1.f);
	if (X.Lone.Won()) {X.Wins++;CardsSay(TEXT("uke"),3,TEXT("domino_mix"),4,.6f);}
	CardsKeep();
	return true;
}
bool FGXParlour::CardsUp(int32 Off)
{
	auto& X=*Cards;
	if (Off<0||Off>WWCards::Waste||X.Lone.Top(Off)<0) return false;
	X.bByHand=false;
	if (const int32 To=X.Lone.HomeOf(Off);To>=0) return CardsMove(Off,To,1);
	for (int32 To=0;To<WWCards::Piles;To++) if (To!=Off&&X.Lone.Top(To)>=0&&X.Lone.Can({int8_t(Off),int8_t(To),1})) return CardsMove(Off,To,1); // it cannot go home yet, but it fits there
	X.Off=-1;
	CardsSay(TEXT("domino_tick"),4,nullptr,0,.25f,.8f);
	return false;
}
void FGXParlour::CardsPlay(int32 Move)
{
	auto& X=*Cards;
	const int32 Who=X.Two.Now.Turn();
	auto Was=X.Two.Now.See(0);
	if (Who<0||!X.Two.Do(Move)) return;
	if (Move>=0)
	{
		if (Was.Phase==WWCards::Defend) Was.Beat[Was.NTable-1]=int8_t(Move);
		else {Was.Laid[Was.NTable]=int8_t(Move);Was.Beat[Was.NTable++]=-1;}
		if (Who) Was.Theirs--;else Was.Mine&=~WWCards::Bit(Move);
		CardsSay(TEXT("card_put"),5,TEXT("domino_put"),5,.6f,Was.Phase==WWCards::Defend?.94f:1.f);
	}
	else if (Who) X.Tell(Move==WWCards::Take?GX("Robot götürür","The robot takes","Robot alıyor"):GX("Robot: bitdi","The robot is done","Robot: bitti"));
	if (X.Two.Now.NTable==0) // the table is cleared: what was laid last is still seen, then it goes
	{
		X.Last=Was;X.Last.Phase=WWCards::Over;
		X.HoldFor=Move>=0?1.15f:.4f;
		CardsSay(TEXT("card_mix"),3,TEXT("domino_mix"),4,.25f,1.15f);
	}
	if (X.Two.Now.Phase==WWCards::Over&&X.Two.Now.Loser==1) CardsSay(TEXT("uke"),3,TEXT("domino_mix"),4,.6f);
	if (!Who&&Move>=0) X.Hand=FMath::Max(0,X.Hand-1);
	X.Waited=0;X.Least=FMath::FRandRange(.75f,1.35f);
	CardsKeep();
}
void FGXParlour::CardsDo(int32 Which)
{
	using namespace WWDeck;
	auto& X=*Cards;
	auto Deals=[&]
	{
		X.Clear1();X.Forget();X.bAsk=false;X.bByHand=false;X.Level=X.NextLevel;X.Game=X.NextGame;
		if (X.Game) X.Two.Begin(Dice());
		else {X.Lone.Deal(WWCards::Winnable(Dice()));X.Dealt++;}
		CardsSay(TEXT("card_mix"),3,TEXT("domino_mix"),4,.6f);
		CardsKeep();
	};
	switch (Which)
	{
	case ToLone:case ToTwo:X.NextGame=Which-ToLone;C->Sound(C->UiMove,.4f);return;
	case Easy:case Fair:case Hard:X.NextLevel=Which-Easy;C->Sound(C->UiMove,.4f);return;
	case Begin:Deals();return;
	case GoOn:X.Game=X.NextGame;X.Level=X.NextLevel;X.Clear1();X.Forget();X.bAsk=false;CardsSay(TEXT("card_mix"),3,TEXT("domino_mix"),4,.35f);CardsKeep();return;
	case Anew:if (X.Game&&!X.TwoOn()) Deals();else {X.NextGame=X.Game;X.NextLevel=X.Level;X.bAsk=true;X.Forget();C->Sound(C->UiSelect,.4f);}return; // a game that goes on is not thrown away by one press
	case Other:X.NextGame=1-X.Game;X.NextLevel=X.Level;X.bAsk=true;X.Forget();C->Sound(C->UiSelect,.4f);return;
	case Leave:C->Sound(C->UiBack,.4f);CardsClose();return;
	case Back:if (!X.Game&&X.LoneOn()&&X.Lone.Undo()) {X.bByHand=true;X.Off=-1;X.HintAge=X.ToldAge=9;CardsSay(TEXT("card_flip"),4,TEXT("domino_tick"),4,.35f,.92f);CardsKeep();}return;
	case Draw1:if (!X.Game&&X.LoneOn()) {X.bByHand=false;if (!CardsMove(WWCards::Stock,-1,1)) CardsSay(TEXT("domino_tick"),4,nullptr,0,.25f,.8f);}return;
	case Up1:
	{
		if (X.Game||!X.LoneOn()) return;
		int32 Place=X.Off,Many1=1;
		if (Place<0&&X.bKeys) Place=X.Line?X.Col:X.Col==1?int32(WWCards::Waste):-1;
		else if (Place<0&&X.On>=0&&X.On<52&&!X.Where(X.On,Place,Many1)) Place=-1;
		if (Place<0) Place=WWCards::Waste;
		CardsUp(Place);return;
	}
	case Tip:
		if (X.Game||!X.LoneOn()) return;
		X.Hint=X.Lone.Best();X.HintAge=0;X.Off=-1;
		if (X.Hint.None()) X.Tell(GX("Kömək edən gediş görünmür: geri qaytar və ya yeni kart payla","No move in sight that helps: take some back, or deal anew","İşe yarayan hamle görünmüyor: geri al ya da yeniden dağıt"));
		C->Sound(C->UiMove,.4f);return;
	case Act:if (X.Mine()) if (const int32 Its=X.Two.Now.Phase==WWCards::Defend?WWCards::Take:WWCards::Pass;X.Two.Now.See(0).May(Its)) CardsPlay(Its);return;
	default:return;
	}
}

// ---- the hand on the table
// Where the pointer is now, not where it was when the cards were last drawn: at a slow frame that is a card's width away.
void FGXParlour::CardsPoint()
{
	auto& X=*Cards;
	const FVector2D Was=X.Mouse;
	int32 Broad=0,High=0;
	if (float Mx=0,My=0;const auto* PC=Cast<APlayerController>(C->GetController())) if (WWMouse(PC,Mx,My)) {PC->GetViewportSize(Broad,High);if (High>0) X.Mouse=FVector2D(Mx,My)*(1080./High);}
	if (FVector2D::DistSquared(Was,X.Mouse)>4) X.bKeys=false;
}
void FGXParlour::CardsPress()
{
	auto& X=*Cards;
	CardsPoint();
	X.bKeys=false;
	X.On=-1;
	for (int32 I=X.Spots.Num()-1;I>=0;I--) if (X.Spots[I].Key.IsInside(X.Mouse)) {X.On=X.Spots[I].Value;break;}
	if (X.On>=WWDeck::ToLone) {CardsDo(X.On);return;}
	if (X.bAsk) return;
	X.PressOn=X.On;X.Pressed=X.Mouse;X.bHold=true;X.bDrag=false;
	if (X.On<0) {X.Off=-1;return;}
}
// The pointer has let go: it was a click, or what it carried is laid down.
void FGXParlour::CardsDrop()
{
	auto& X=*Cards;
	const bool bDragged=X.bDrag;
	const int32 Its=X.PressOn;
	X.bHold=X.bDrag=false;
	if (X.bAsk||Its<0) return;
	if (X.Game)
	{
		if (!X.Mine()||Its>=52||(bDragged&&X.Mouse.Y>X.Pressed.Y-60)) return;
		const auto V=X.Two.Now.See(0);
		if (V.May(Its)) {CardsPlay(Its);return;}
		X.Tell(V.Phase==WWCards::Defend?GX("Bu kart döymür: həmin mastın böyüyü və ya kozır lazımdır","It does not beat that: a higher one of the suit, or a trump","Bu kart kesmez: aynı türün büyüğü ya da koz gerek")
			:V.NTable>=V.Room?GX("Bu dəfə daha kart atmaq olmaz","No more cards may be laid this time","Bu elde daha kart atılamaz"):GX("Yalnız stolda olan dəyərləri atmaq olar","Only ranks that already lie there may be thrown in","Yalnız masadaki değerler atılabilir"));
		CardsSay(TEXT("domino_tick"),4,nullptr,0,.25f,.8f);
		return;
	}
	if (!X.LoneOn()) return;
	if (bDragged)
	{
		if (X.Off<0) return;
		// Where most of the card lies that he holds, of the places where it may go.
		const FVector2D Half(X.Wide/2,X.Wide*WWDeck::Tall/2);
		const int32 Low=X.Off<WWCards::Piles?X.Lone.Lies[X.Off][X.Lone.Lies[X.Off].size()-size_t(X.Many)]:X.Lone.Top(X.Off);
		const FVector2D Now1=X.Mouse+(X.Goes[Low]-X.Pressed);
		const FBox2D Held(Now1-Half,Now1+Half);
		int32 To=-1;double Most1=X.Wide*X.Wide*.12;
		for (int32 P=0;P<12;P++) if (X.Lone.Can({int8_t(X.Off),int8_t(P),int8_t(X.Many)}))
			if (const FBox2D Both=X.Zone[P].Overlap(Held);Both.bIsValid&&Both.GetArea()>Most1) {Most1=Both.GetArea();To=P;}
		X.bByHand=false;
		if (To<0||!CardsMove(X.Off,To,X.Many)) {X.Off=-1;CardsSay(TEXT("card_put"),5,TEXT("domino_tick"),4,.25f,.85f);}
		return;
	}
	const bool bTwice=X.ClickOn==Its&&X.ClickAge<.42f;
	X.ClickOn=Its;X.ClickAge=0;
	int32 Place=Its-WWDeck::Place0,Many1=1;
	if (Its<52&&!X.Where(Its,Place,Many1))
	{
		if (std::find(X.Lone.Left.begin(),X.Lone.Left.end(),int8_t(Its))!=X.Lone.Left.end()) Place=WWCards::Stock;else {X.Off=-1;return;}
	}
	if (Place==WWCards::Stock) {X.Off=X.ClickOn=-1;CardsDo(WWDeck::Draw1);return;} // the card lies on the waste now: the next click on it is its first
	if (bTwice&&Its<52&&Many1==1&&Place<=WWCards::Waste) {CardsUp(Place);return;}
	if (X.Off>=0&&X.Off!=Place)
	{
		X.bByHand=false;
		if (CardsMove(X.Off,Place,X.Many)) return;
	}
	const bool bSame=X.Off==Place&&X.Many==Many1;
	X.Off=-1;
	if (Its<52&&!bSame) {X.Off=Place;X.Many=Many1;X.HintAge=9;C->Sound(C->UiMove,.25f);}
}
void FGXParlour::CardsSteer(int32 Over,int32 Down)
{
	auto& X=*Cards;
	if (X.bAsk)
	{
		if (Over) {if (X.NextGame&&Down==0) CardsDo(WWDeck::Easy+FMath::Clamp(X.NextLevel+Over,0,2));}
		else if (Down) CardsDo(X.NextGame?WWDeck::ToLone:WWDeck::ToTwo);
		return;
	}
	if (!X.bKeys) {X.bKeys=true;if (X.Game) return;} // the first press only shows where he is
	if (X.Game)
	{
		const int32 N=WWCards::Count(X.View().Mine);
		if (N>0) X.Hand=(X.Hand+Over+N)%N;
		return;
	}
	if (Over) {X.Deep=0;do X.Col=(X.Col+Over+7)%7; while (!X.Line&&X.Col==2);} // above the third pile lies nothing
	else if (X.Line&&Down<0) {if (X.Deep+1<X.Lone.Run(X.Col)) X.Deep++;else {X.Line=0;X.Deep=0;if (X.Col==2) X.Col=1;}}
	else if (X.Line&&Down>0) X.Deep=FMath::Max(0,X.Deep-1);
	else if (Down>0) {X.Line=1;X.Deep=0;}
	C->Sound(C->UiMove,.2f);
}
void FGXParlour::CardsKey(int32 Which)
{
	using namespace WWDeck;
	auto& X=*Cards;
	const auto* PC=Cast<APlayerController>(C->GetController());
	switch (Which)
	{
	case 15:
		if (X.bAsk&&(X.Game?X.TwoOn():X.LoneOn())) {X.bAsk=false;X.NextGame=X.Game;X.NextLevel=X.Level;C->Sound(C->UiBack,.4f);} // he only looked at the other game
		else if (X.Off>=0) X.Off=-1;
		else CardsDo(Leave);
		return;
	case 20:CardsPress();return;
	case 2:CardsDo(Back);return;
	case 6:CardsDo(Up1);return;
	case 10:if (PC&&PC->WasInputKeyJustPressed(EKeys::RightMouseButton)) X.Off=-1;return;
	case 1:case 9:
		if (X.bAsk) {CardsDo(X.NextGame?(X.TwoOn()?GoOn:Begin):X.LoneOn()?GoOn:Begin);return;}
		if (X.Game&&X.Two.Now.Phase==WWCards::Over&&X.HoldFor<=0) {CardsDo(Anew);return;}
		if (!X.Game&&X.Lone.Won()) {CardsDo(Begin);return;}
		if (!X.bKeys) return;
		if (X.Game)
		{
			const auto All=FGXCards::Sorted(X.View());
			if (!All.IsValidIndex(X.Hand)) return;
			X.PressOn=All[X.Hand];
		}
		else
		{
			const int32 Place=X.Line?X.Col:X.Col==0?int32(WWCards::Stock):X.Col==1?int32(WWCards::Waste):int32(WWCards::Home0)+X.Col-3;
			X.PressOn=Place0+Place;
			if (Place<WWCards::Piles&&X.Lone.Run(Place)>0) X.PressOn=X.Lone.Lies[Place][X.Lone.Lies[Place].size()-size_t(FMath::Clamp(X.Deep+1,1,X.Lone.Run(Place)))];
			else if (Place!=WWCards::Stock&&X.Lone.Top(Place)>=0) X.PressOn=X.Lone.Top(Place);
		}
		X.bDrag=false;X.ClickAge=9;
		CardsDrop();
		return;
	default:return;
	}
}
void FGXParlour::CardsTick(float Dt)
{
	if (!bCards&&LampsIn) CardsRead(); // he is at the house: the line at the table says whether a game waits there
	if (!bCards||!Cards) return;
	auto& X=*Cards;
	auto* PC=Cast<APlayerController>(C->GetController());
	if (!PC) return;
	CardsPoint();
	X.Since+=Dt;X.ClickAge+=Dt;X.HintAge+=Dt;X.ToldAge+=Dt;
	const int32 Over=int32(PC->WasInputKeyJustPressed(EKeys::Right))-int32(PC->WasInputKeyJustPressed(EKeys::Left)),Down=int32(PC->WasInputKeyJustPressed(EKeys::Down))-int32(PC->WasInputKeyJustPressed(EKeys::Up));
	if (Over||Down) CardsSteer(Over,Down);
	if (PC->WasInputKeyJustPressed(EKeys::SpaceBar)&&!X.bAsk) CardsDo(X.Game?WWDeck::Act:WWDeck::Draw1);
	if (PC->WasInputKeyJustPressed(EKeys::H)&&!X.bAsk) CardsDo(WWDeck::Tip);
	if (!bCards) return;
	if (X.bHold)
	{
		if (!X.bDrag&&X.PressOn>=0&&X.PressOn<52&&FVector2D::DistSquared(X.Mouse,X.Pressed)>9*9)
		{
			if (X.Game) X.bDrag=X.Mine()&&(X.Two.Now.See(0).Mine&WWCards::Bit(X.PressOn));
			else if (int32 Place=-1,Many1=1;X.LoneOn()&&X.Where(X.PressOn,Place,Many1)) {X.bDrag=true;X.Off=Place;X.Many=Many1;X.HintAge=9;}
		}
		if (!PC->IsInputKeyDown(EKeys::LeftMouseButton)) CardsDrop();
	}
	if (X.bAsk) return;
	if (!X.Game)
	{
		// Nothing is hidden any more: the rest goes home by itself.
		if (X.Lone.Clear()&&!X.bByHand&&!X.bDrag&&(X.Waited+=Dt)>.14f)
		{
			X.Waited=0;
			int32 Best1=-1;
			for (int32 P=0;P<=WWCards::Waste;P++) if (X.Lone.HomeOf(P)>=0&&(Best1<0||WWCards::Step(X.Lone.Top(P))<WWCards::Step(X.Lone.Top(Best1)))) Best1=P;
			if (Best1>=0) CardsMove(Best1,X.Lone.HomeOf(Best1),1);
		}
		return;
	}
	if (X.HoldFor>0) {X.HoldFor-=Dt;return;}
	if (!X.TwoOn()||X.Two.Now.Turn()!=1||X.Since<1) return;
	X.Waited+=Dt;
	if (!X.Mind)
	{
		X.Mind=MakeShared<FGXCardMind,ESPMode::ThreadSafe>();
		X.Mind->Sees=X.Two.Now.See(1);X.Mind->Level=X.Level;X.Mind->Dice=WWDeck::Dice();
		AsyncTask(ENamedThreads::AnyBackgroundThreadNormalTask,[Its=X.Mind]
		{
			uint64_t Dice=Its->Dice;
			const auto Can=Its->Sees.Moves();
			if (!Its->Level&&!Can.empty()&&WWCards::Mix(Dice)%4==0) Its->Found=Can[size_t(WWCards::Mix(Dice)%Can.size())]; // the weak one does not always look
			else Its->Found=Its->Level?WWCards::Think(Its->Sees,Dice,Its->Level==1?14:160):WWCards::Thumb(Its->Sees);
			Its->bDone=true;
		});
	}
	if (X.Mind->bDone&&X.Waited>=X.Least)
	{
		const int32 Its=X.Mind->Found;
		const auto V=X.Two.Now.See(1);
		X.Mind.Reset();
		CardsPlay(V.May(Its)?Its:WWCards::Thumb(V));
	}
}

// ---- drawn
bool FGXParlour::CardsButton(FGXPaint& P,int32 Which,const FBox2D& B,const FString& Said,bool bLit,bool bCan)
{
	auto& X=*Cards;
	const bool bOver=bCan&&B.IsInside(X.Mouse);
	P.Box(B,bLit?GXC::Hot:bOver?GXC::Soft:GXC::Ink);
	P.Rim(B,bLit?2:1,bLit||bOver?GXC::Copper:GXC::Line);
	const float Px=float(FMath::Min(26.,B.GetSize().Y*.42));
	P.Squeeze(Said,B.GetCenter().X,B.GetCenter().Y,Px,B.GetSize().X-20,bCan?GXC::Text:GXC::Muted*FLinearColor(1,1,1,.5f),TEXT("SemiBold"),1);
	if (bCan) X.Spots.Emplace(B,Which);
	return bOver;
}
void FGXParlour::CardsShow(AWWHUD& H,FGXPaint& P,int32 Card,const FVector2D& At,double Wide,double Face,const FLinearColor& Tint) const
{
	const auto& X=*Cards;
	const double Flat=FMath::Abs(Face*2-1),High=Wide*WWDeck::Tall,K=P.K;
	if (Flat<.04) return;
	auto Pic=[&](const TStrongObjectPtr<UTexture2D>& T,double Mx,double My,double W1,double H1,const FLinearColor& V,bool bTurned=false)
	{
		if (T.IsValid()) H.DrawTexture(T.Get(),float((At.X+(Mx-W1/2)*Flat)*K),float((At.Y+My-H1/2)*K),float(W1*Flat*K),float(H1*K),0,bTurned?1:0,1,bTurned?-1:1,V*Tint);
	};
	Pic(X.Body,3/FMath::Max(.3,Flat),4,Wide,High,FLinearColor(0,0,0,.3f));
	if (Face<.5||Card<0) {Pic(X.Rear,0,0,Wide,High,FLinearColor::White);return;}
	Pic(X.Body,0,0,Wide,High,FLinearColor::White);
	const int32 Suit=WWCards::Suit(Card),Rank=WWCards::Rank(Card);
	const FLinearColor Ink=WWCards::Red(Card)?WWDeck::RedInk:WWDeck::BlackInk;
	const FString Its=Rank==WWCards::Ace?GX("T","A","A"):Rank==WWCards::King?GX("K","K","K"):Rank==WWCards::Queen?GX("D","Q","Q"):Rank==WWCards::Jack?GX("V","J","J"):FString::FromInt(Rank+2);
	const double Head=Wide*.155; // the middle of its first line: rank and suit side by side, so a card is known by the strip that looks out from under the next
	if (Flat>.85) P.Write(Its,At.X-Wide*.5*Flat+Wide*.065,At.Y-High/2+Head,float(Wide*.27),Ink*Tint,TEXT("Bold"));
	Pic(X.Small[Suit],-Wide*.5+Wide*(Rank==8?.42:.36),-High/2+Head,Wide*.2,Wide*.2,Ink);
	const double Mid=High*.105;
	if (Rank>=WWCards::Jack&&Rank<=WWCards::King)
	{
		const double Hx=Wide*.36*Flat,Y0=At.Y-High/2+Wide*.31,Y1=At.Y+High/2-Wide*.09;
		const FBox2D B(FVector2D(At.X-Hx,Y0),FVector2D(At.X+Hx,Y1));
		P.Box(B,Ink*FLinearColor(1,1,1,.07f)*Tint);P.Rim(B,1.5,Ink*FLinearColor(1,1,1,.55f)*Tint);
		Pic(X.Large[Rank==WWCards::King?WWDeck::King:Rank==WWCards::Queen?WWDeck::Queen:WWDeck::Jack],0,Mid-High*.115,Wide*.5,Wide*.5,Ink);
		Pic(X.Large[Suit],0,Mid+High*.175,Wide*.3,Wide*.3,Ink);
		return;
	}
	if (Rank==WWCards::Ace) {Pic(X.Large[Suit],0,Mid,Wide*.56,Wide*.56,Ink);return;}
	const int32 N=Rank+2;
	auto Pip=[&](double Mx,double My){Pic(Wide>120?X.Large[Suit]:X.Small[Suit],Mx*Wide*.25,Mid+My*High*.285,Wide*.2,Wide*.2,Ink,My>.01);};
	const int32 Rows1=N<4?0:N<6?2:N<9?3:4; // on each side
	for (int32 I=0;I<Rows1;I++) for (const double Side:{-1.,1.}) Pip(Side,-1+2.*I/(Rows1-1));
	if (N==2||N==3) {Pip(0,-1);Pip(0,1);}
	if (N==3||N==5||N==9) Pip(0,0);
	if (N==7||N==8) Pip(0,-.5);
	if (N==8) Pip(0,.5);
	if (N==10) {Pip(0,-2./3);Pip(0,2./3);}
}
// The cards one after another as they lie; those on their way are over the others, and what he holds over all.
void FGXParlour::CardsFlow(AWWHUD& H,FGXPaint& P)
{
	auto& X=*Cards;
	const float Dt=FMath::Min(.05f,C->GetWorld()->GetDeltaSeconds());
	uint64 Lies=0;
	for (const int32 Its:X.Row) Lies|=WWCards::Bit(Its);
	TArray<int32> Still,Moves;
	for (int32 I=0;I<52;I++) if (X.Here[I]&&!(Lies>>I&1)) // it has left the table: to the heap, or into the other's hand
	{
		X.Row.Insert(I,0);X.Dull[I]=false;
		X.Goes[I]=X.Game&&X.Two.Now.See(0).Known&WWCards::Bit(I)?X.Theirs:X.Heap;X.Open[I]=false;
	}
	for (const int32 I:X.Row)
	{
		if (X.Lag[I]>0) X.Lag[I]-=Dt;
		else
		{
			X.At[I]=FMath::Vector2DInterpTo(X.At[I],X.Goes[I],Dt,13.f);
			X.Face[I]=FMath::FInterpConstantTo(X.Face[I],X.Open[I]?1.f:0.f,Dt,5.5f);
		}
		const bool bFar=FVector2D::DistSquared(X.At[I],X.Goes[I])>4*4;
		if (!(Lies>>I&1)&&!bFar) {X.Here[I]=false;continue;}
		(bFar?Moves:Still).Add(I);
	}
	TArray<int32> Held;
	if (X.bDrag)
	{
		if (X.Game) Held.Add(X.PressOn);
		else if (X.Off>=0&&X.Off<WWCards::Piles) {const auto& L=X.Lone.Lies[X.Off];for (size_t I=L.size()-FMath::Min(size_t(X.Many),L.size());I<L.size();I++) Held.Add(L[I]);}
		else if (X.Off>=0&&X.Lone.Top(X.Off)>=0) Held.Add(X.Lone.Top(X.Off));
	}
	auto Shows=[&](int32 I){CardsShow(H,P,I,X.At[I],X.Wide,X.Face[I],X.Dull[I]?FLinearColor(.6f,.6f,.62f,1):FLinearColor::White);};
	for (const int32 I:Still) if (!Held.Contains(I)) Shows(I);
	for (const int32 I:Moves) if (!Held.Contains(I)) Shows(I);
	for (int32 N=0;N<Held.Num();N++)
	{
		const int32 I=Held[N];
		X.At[I]=X.Mouse+(X.Goes[I]-X.Pressed);X.Lag[I]=0; // held where it was taken hold of
		Shows(I);
	}
}
void FGXParlour::CardsLone(AWWHUD& H,FGXPaint& P,double X0,double X1)
{
	auto& X=*Cards;
	const auto& L=X.Lone;
	const double Wide=X.Wide=FMath::Min(150.,(X1-X0)/8.1),High=Wide*WWDeck::Tall,Gap=FMath::Min(Wide*.3,(X1-X0-7*Wide)/6),Left0=(X0+X1-7*Wide-6*Gap)/2+Wide/2;
	const double TopY=36+High/2,PileY=TopY+High+36;
	auto At=[&](int32 Place){return Place<WWCards::Piles?FVector2D(Left0+Place*(Wide+Gap),PileY):FVector2D(Left0+(Place==WWCards::Stock?0:Place==WWCards::Waste?1:Place-WWCards::Home0+3)*(Wide+Gap),TopY);};
	auto Round=[&](const FVector2D& Mid){return FBox2D(Mid-FVector2D(Wide,High)/2,Mid+FVector2D(Wide,High)/2);};
	X.Stack=At(WWCards::Stock);X.Heap=X.Stack;
	// The empty places.
	for (int32 Place=0;Place<=WWCards::Stock;Place++)
	{
		const FBox2D B=Round(At(Place));
		P.Box(B,FLinearColor(0,0,0,.2f));P.Rim(B,1.5,FLinearColor(1,1,1,.16f));
		if (Place>=WWCards::Home0&&Place<WWCards::Stock) if (const auto& T=X.Large[Place-WWCards::Home0];T.IsValid()) P.Picture(T.Get(),FBox2D(B.GetCenter()-FVector2D(Wide*.24),B.GetCenter()+FVector2D(Wide*.24)),FLinearColor(1,1,1,.2f));
		if (Place==WWCards::Stock&&!L.Open.empty()) {P.Pen.Arc(B.GetCenter(),Wide*.19,Wide*.225,-.35*PI,1.35*PI,FLinearColor(1,1,1,.4f));P.Pen.Flush();P.Arrow(B.GetCenter()+FVector2D(Wide*.12,-Wide*.18),1,Wide*.07,FLinearColor(1,1,1,.4f));} // turned over once more
		if (Place<12) X.Zone[Place]=B;
		X.Spots.Emplace(B,WWDeck::Place0+Place);
	}
	// The cards.
	X.Row.Reset();
	int32 Fresh=0;
	auto Put=[&](int32 Its,const FVector2D& Pos,bool bOpen)
	{
		if (!X.Here[Its]) {X.Here[Its]=true;X.At[Its]=X.Stack;X.Face[Its]=0;X.Lag[Its]=.05f+.022f*Fresh++;} // dealt from the stack, one after another
		X.Goes[Its]=Pos;X.Open[Its]=bOpen;X.Dull[Its]=false;X.Row.Add(Its);
		X.Spots.Emplace(Round(Pos),Its);
	};
	{int32 I=0;for (const int8_t Its:L.Left) {Put(Its,X.Stack-FVector2D(1,1)*(I/6)*1.5,false);I++;}}
	for (const int8_t Its:L.Open) Put(Its,At(WWCards::Waste),true);
	for (int32 Suit=0;Suit<4;Suit++) for (int32 I=0;I<L.Home[Suit];I++) Put(WWCards::Card(Suit,(I+12)%13),At(WWCards::Home0+Suit),true);
	FBox2D Lit[12];
	for (int32 Place=WWCards::Waste;Place<12;Place++) Lit[Place]=Round(At(Place));
	for (int32 Place=0;Place<WWCards::Piles;Place++)
	{
		const int32 N=int32(L.Lies[Place].size()),Hides=L.Down[Place],Run=N-Hides;
		const double Shut1=Wide*.12,Step1=FMath::Min(Wide*.31,Run>1?(1052-PileY-High/2-Hides*Shut1)/(Run-1):99.);
		FVector2D Pos=At(Place);
		if (N) Lit[Place]=Round(Pos);else Lit[Place]=X.Zone[Place];
		for (int32 I=0;I<N;I++)
		{
			Put(L.Lies[Place][size_t(I)],Pos,I>=Hides);
			Lit[Place]=Round(Pos);
			if (I+1<N) Pos.Y+=I<Hides?Shut1:Step1;
		}
		X.Zone[Place].Max.Y=Lit[Place].Max.Y+30;
	}
	CardsFlow(H,P);
	// What is marked: what he has taken up and where it may go, the hint, the arrows.
	auto Mark=[&](int32 Place,int32 Many1,const FLinearColor& V,double T)
	{
		FBox2D B=Place<12?Lit[Place]:Round(X.Stack);
		if (Place<WWCards::Piles&&Many1>1&&L.Run(Place)>=Many1) B.Min.Y=X.Goes[L.Lies[Place][L.Lies[Place].size()-size_t(Many1)]].Y-High/2;
		P.Rim(B.ExpandBy(2),T,V);
	};
	if (X.Off>=0)
	{
		if (!X.bDrag) Mark(X.Off,X.Many,GXC::Copper,4);
		for (int32 Place=0;Place<12;Place++) if (Place!=X.Off&&L.Can({int8_t(X.Off),int8_t(Place),int8_t(X.Many)})) Mark(Place,1,GXC::Green*FLinearColor(1,1,1,.8f),3);
	}
	if (X.HintAge<3&&!X.Hint.None())
	{
		const float Beat=.55f+.45f*FMath::Sin(X.HintAge*7);
		Mark(X.Hint.From,X.Hint.Many,GXC::Copper*FLinearColor(1,1,1,Beat),4);
		if (X.Hint.To>=0) Mark(X.Hint.To,1,GXC::Green*FLinearColor(1,1,1,Beat),4);
	}
	if (X.bKeys) Mark(X.Line?X.Col:X.Col==0?int32(WWCards::Stock):X.Col==1?int32(WWCards::Waste):int32(WWCards::Home0)+X.Col-3,X.Line?X.Deep+1:1,GXC::Text,2);
	if (L.Won()&&X.ClickAge>.2f)
	{
		const double Mid=(X0+X1)/2;
		const FBox2D B(FVector2D(Mid-300,470),FVector2D(Mid+300,700));
		P.Box(B,GXC::Panel);P.Box(B.Min.X,B.Min.Y,4,B.GetSize().Y,GXC::Copper);
		P.Write(GX("Pasyans açıldı","The patience came out","Pasyans açıldı"),Mid,528,40,GXC::Text,TEXT("Bold"),1);
		P.Write(FString::Printf(TEXT("%d %s"),int32(L.Done.size()),*GX("gediş","moves","hamle")),Mid,580,22,GXC::Muted,nullptr,1);
		CardsButton(P,WWDeck::Begin,FBox2D(FVector2D(Mid-140,620),FVector2D(Mid+140,672)),GX("Yenidən payla","Deal again","Yeniden dağıt")+TEXT("   Enter"),true,true);
	}
}
void FGXParlour::CardsTwo(AWWHUD& H,FGXPaint& P,double X0,double X1)
{
	auto& X=*Cards;
	const auto V=X.View();
	const bool bMine=X.Mine(),bEnd=X.Two.Now.Phase==WWCards::Over&&X.HoldFor<=0;
	const double Wide=X.Wide=FMath::Min(150.,(X1-X0)/7.2),High=Wide*WWDeck::Tall,Mid=(X0+X1)/2+Wide*.55;
	X.Theirs=FVector2D(Mid,40);X.Heap=FVector2D(X1+Wide*3.5,430);
	const FVector2D Trump(X0+Wide*.62,470);
	X.Stack=Trump+FVector2D(Wide*.42,0);
	auto Round=[&](const FVector2D& M){return FBox2D(M-FVector2D(Wide,High)/2,M+FVector2D(Wide,High)/2);};
	X.Row.Reset();
	int32 Fresh=0;
	auto Put=[&](int32 Its,const FVector2D& Pos,const FVector2D& Born,bool bOpen,bool bDull)
	{
		if (!X.Here[Its]) {X.Here[Its]=true;X.At[Its]=Born;X.Face[Its]=0;X.Lag[Its]=Born==X.Theirs?0:.12f+.09f*Fresh++;}
		X.Goes[Its]=Pos;X.Open[Its]=bOpen;X.Dull[Its]=bDull;X.Row.Add(Its);
	};
	// The stack, and the trump that looks out from under it.
	const FLinearColor TrumpInk=WWCards::Red(V.Trump)?GXC::Hex(0xE2574C):GXC::Hex(0xE9E4D6);
	const FString TrumpName=GX("Kozır","Trump","Koz");
	if (V.Deck>0) CardsShow(H,P,V.Trump,Trump,Wide,1,FLinearColor::White);
	else if (const auto& T=X.Large[WWCards::Suit(V.Trump)];T.IsValid()) P.Picture(T.Get(),FBox2D(Trump-FVector2D(Wide*.3),Trump+FVector2D(Wide*.3)),TrumpInk);
	for (int32 I=0;I<FMath::Min(4,(int32(V.Deck)+4)/8+(V.Deck>1?1:0));I++) CardsShow(H,P,-1,X.Stack-FVector2D(1,1)*I*2,Wide,0,FLinearColor::White);
	P.Write(TrumpName,Trump.X-Wide/2,470-High/2-24,20,GXC::Muted,TEXT("SemiBold"));
	P.Write(V.Deck?FString::Printf(TEXT("%d %s"),V.Deck,*GX("kart qalıb","cards left","kart kaldı")):GX("Kart qalmayıb","No cards left","Kart kalmadı"),Trump.X-Wide/2,470+High/2+26,20,GXC::Muted);
	// The robot's hand: only its backs are known.
	{
		const int32 N=V.Theirs;
		const double Step1=N>1?FMath::Min(Wide*.42,(X1-X0-Wide*3.2)/(N-1)):0;
		for (int32 I=0;I<N;I++) CardsShow(H,P,-1,X.Theirs+FVector2D((I-(N-1)/2.)*Step1,0),Wide,0,FLinearColor::White);
		const FString Name1=GX("Robot","Robot","Robot")+FString::Printf(TEXT("   %d"),N);
		const double Long1=P.Long(Name1,20,TEXT("SemiBold"))+28;
		P.Box(Mid-Long1/2,40+High/2+8,Long1,32,GXC::Panel);P.Write(Name1,Mid,40+High/2+24,20,GXC::Text,TEXT("SemiBold"),1);
	}
	// What lies between them.
	const int32 N=V.NTable,PerRow=N<=3?3:(N+1)/2;
	for (int32 I=0;I<N;I++)
	{
		const int32 Line1=I/PerRow,InRow=FMath::Min(PerRow,N-Line1*PerRow);
		const FVector2D Pos(Mid+(I%PerRow-(InRow-1)/2.)*Wide*1.5-Wide*.1,N<=3?450:338+Line1*(High+58));
		const bool bHis=V.Attacker==0;
		Put(V.Laid[I],Pos,bHis?FVector2D(Mid,930):X.Theirs,true,false);
		if (V.Beat[I]>=0) Put(V.Beat[I],Pos+FVector2D(Wide*.24,High*.17),bHis?X.Theirs:FVector2D(Mid,930),true,false);
	}
	// His own hand.
	const auto All=FGXCards::Sorted(V);
	const double Step1=All.Num()>1?FMath::Min(Wide*.72,(X1-X0-Wide-20)/(All.Num()-1)):0,HandY=1080-36-High/2;
	if (All.Num()) X.Hand=FMath::Clamp(X.Hand,0,All.Num()-1);
	const auto Now1=X.Two.Now.See(0);
	int32 OnCard=-1;
	if (bMine&&!X.bDrag) for (int32 I=0;I<All.Num();I++) if (Round(FVector2D((X0+X1)/2+(I-(All.Num()-1)/2.)*Step1,HandY)).ExpandBy(FVector2D(0,20)).IsInside(X.Mouse)) OnCard=I; // the last one lies on top
	if (X.bKeys&&bMine) OnCard=X.Hand;
	for (int32 I=0;I<All.Num();I++)
	{
		FVector2D Pos((X0+X1)/2+(I-(All.Num()-1)/2.)*Step1,HandY);
		X.Spots.Emplace(Round(Pos).ExpandBy(FVector2D(0,20)),All[I]);
		if (I==OnCard) Pos.Y-=22;
		Put(All[I],Pos,X.Stack,true,bMine&&!Now1.May(All[I]));
	}
	CardsFlow(H,P);
	if (X.bKeys&&bMine&&All.IsValidIndex(X.Hand)) P.Rim(Round(X.Goes[All[X.Hand]]).ExpandBy(2),3,GXC::Copper);
	// What is to be done now, over his hand.
	const double LineY=1080-36-High-46;
	if (!bEnd)
	{
		const bool bDefends=Now1.Phase==WWCards::Defend;
		const FString Said=X.ToldAge<2.6f?X.Told:!bMine?(X.HoldFor>0?FString():GX("Robot fikirləşir","The robot is thinking","Robot düşünüyor"))
			:bDefends?GX("Kartı döy və ya götür","Beat the card, or take it","Kartı kes ya da al"):Now1.Phase==WWCards::PileOn?GX("Robot götürür: uyğun kartın varsa, at","The robot takes: throw in what matches","Robot alıyor: uyan kartın varsa at")
			:Now1.NTable?GX("Davam et: eyni dəyərdə kart at","Go on: lay a card of the same rank","Devam et: aynı değerde kart at"):GX("Sən gedirsən: istədiyin kartı qoy","You attack: lay any card","Sıra sende: istediğin kartı koy");
		if (!Said.IsEmpty())
		{
			const double Most1=X1-X0-300,Long1=FMath::Min(double(P.Long(Said,22,TEXT("SemiBold"))),Most1)+44;
			P.Box((X0+X1)/2-Long1/2,LineY-24,Long1,48,GXC::Panel);
			P.Squeeze(Said,(X0+X1)/2,LineY,22,float(Most1),bMine?GXC::Text:GXC::Muted,TEXT("SemiBold"),1);
		}
		if (bMine&&Now1.May(bDefends?WWCards::Take:WWCards::Pass))
			CardsButton(P,WWDeck::Act,FBox2D(FVector2D(X1-(X1-X0>1000?210:134),LineY-28),FVector2D(X1,LineY+28)),bDefends?GX("Götür","Take","Al"):GX("Bitdi","Done","Bitti"),true,true);
		return;
	}
	const int32 Loser=X.Two.Now.Loser;
	const double Mx=(X0+X1)/2;
	const FBox2D B(FVector2D(Mx-310,360),FVector2D(Mx+310,600));
	P.Box(B,GXC::Panel);P.Box(B.Min.X,B.Min.Y,4,B.GetSize().Y,GXC::Copper);
	P.Write(Loser<0?GX("Heç-heçə","A draw","Berabere"):Loser?GX("Sən uddun","You win","Sen kazandın"):GX("Bu dəfə durak sənsən","This time you are the durak","Bu sefer durak sensin"),Mx,418,40,GXC::Text,TEXT("Bold"),1);
	P.Write(FString::Printf(TEXT("%s %d : %d %s"),*GX("Sən","You","Sen"),X.Two.Won[0],X.Two.Won[1],*GX("Robot","Robot","Robot")),Mx,470,24,GXC::Muted,TEXT("SemiBold"),1);
	CardsButton(P,WWDeck::Anew,FBox2D(FVector2D(Mx-150,514),FVector2D(Mx+150,566)),GX("Bir də oynayaq","Another game","Bir daha oynayalım")+TEXT("   Enter"),true,true);
}
// Before a game: which, and how strong the robot is.
void FGXParlour::CardsAsk(AWWHUD& H,FGXPaint& P,double W)
{
	using namespace WWDeck;
	auto& X=*Cards;
	X.Spots.Reset(); // what lies behind the window is not touched through it
	P.Box(0,0,W,1080,FLinearColor(0,0,0,.45f));
	const float L=FMath::Min(UWWUserSettings::Get()->Letters(),1.3f);
	const double Wide=FMath::Min(W-60,680.*L),X0=W/2-Wide/2,In=X0+34,Broad=Wide-68,Half=(Broad-12)/2;
	const bool bTwo=X.NextGame==1,bLies=bTwo?X.TwoOn():X.LoneOn();
	const FString Rules=bTwo
		?GX("Hər kəsdə 6 kart olur. Hücum edən kart qoyur, o biri onu eyni mastın böyüyü ilə və ya kozırla döyür. Döyə bilməyən hamısını götürür. Stolda olan dəyərlərdən əlavə atmaq olar. Axırda əlində kart qalan durakdır.",
			"Six cards each. One attacks with a card, the other beats it with a higher one of the same suit or with a trump. Who cannot takes them all up. Ranks that already lie on the table may be thrown in. Whoever is left with cards at the end is the durak, the fool.",
			"Herkeste 6 kart olur. Saldıran kart koyar, öbürü onu aynı türün büyüğüyle ya da kozla keser. Kesemeyen hepsini alır. Masadaki değerlerden eklenebilir. Sonunda elinde kart kalan duraktır.")
		:GX("Hər mastı tuzdan krala qədər yuxarıda yığ. Aşağıda kart özündən bir böyüyün üstünə düşür: qırmızı qaranın, qara qırmızının. Boş yerə yalnız kral qoyulur. Buradakı hər düzülüşü açmaq mümkündür.",
			"Build each suit up from ace to king at the top. Below, a card goes on one a step higher and of the other colour. Only a king may go to an empty place. Every deal here can be won.",
			"Her türü yukarıda astan papaza kadar diz. Aşağıda kart, bir büyüğünün üstüne gelir: kırmızı siyahın, siyah kırmızının. Boş yere yalnız papaz konur. Buradaki her dağıtım açılabilir.");
	const auto Lines=P.Lines(Rules,19*L,float(Broad));
	const double High=(86+36+70+24+(bTwo?98:0)+30)*L+Lines.Num()*28*L+(bLies?62:0)*L+62*L+46*L,Y0=FMath::Max(20.,540-High/2);
	auto Field=[](double Fx,double Fy,double Fw,double Fh){return FBox2D(FVector2D(Fx,Fy),FVector2D(Fx+Fw,Fy+Fh));};
	P.Box(Field(X0,Y0,Wide,High),GXC::Panel);P.Box(X0,Y0,4,High,GXC::Copper);
	double Y=Y0+48*L;
	P.Write(GX("Kart oyunları","Cards","Kâğıt oyunları"),In,Y,38*L,GXC::Text,TEXT("Bold"));
	Y+=52*L;P.Write(GX("Oyun","Game","Oyun"),In,Y,19*L,GXC::Muted,TEXT("SemiBold"));
	Y+=20*L;
	for (int32 I=0;I<2;I++)
	{
		const FBox2D B=Field(In+I*(Half+12),Y,Half,70*L);
		CardsButton(P,ToLone+I,B,FString(),X.NextGame==I,true);
		P.Write(I?GX("Durak","Durak","Durak"):GX("Pasyans","Patience","Pasyans"),B.Min.X+20,B.Min.Y+25*L,25*L,GXC::Text,TEXT("SemiBold"));
		P.Squeeze(I?GX("robotla ikilikdə","against the robot","robotla ikili"):GX("tək, özün üçün","alone, for yourself","tek başına"),B.Min.X+20,B.Min.Y+51*L,17*L,float(Half-40),X.NextGame==I?GXC::Copper:GXC::Muted);
	}
	Y+=70*L+24*L;
	if (bTwo)
	{
		P.Write(GX("Robot","Robot","Robot"),In,Y+6*L,19*L,GXC::Muted,TEXT("SemiBold"));Y+=26*L;
		const FString Levels[3]={GX("Zəif","Weak","Zayıf"),GX("Orta","Medium","Orta"),GX("Güclü","Strong","Güçlü")};
		for (int32 I=0;I<3;I++) CardsButton(P,Easy+I,Field(In+I*(Broad+12)/3,Y,(Broad-24)/3,48*L),Levels[I],X.NextLevel==I,true);
		Y+=72*L;
	}
	for (const auto& One:Lines) {P.Write(One,In,Y+10*L,19*L,GXC::Muted);Y+=28*L;}
	Y+=22*L;
	if (bLies) {CardsButton(P,GoOn,Field(In,Y,Broad,52*L),GX("Oyuna davam et","Go on with the game","Oyuna devam et")+TEXT("   Enter"),true,true);Y+=62*L;}
	CardsButton(P,Begin,Field(In,Y,Broad,52*L),(bLies?GX("Yenidən payla","Deal anew","Yeniden dağıt"):GX("Kartları payla","Deal the cards","Kartları dağıt"))+(bLies?TEXT(""):TEXT("   Enter")),!bLies,true);
	Y+=78*L;P.Write(TEXT("Esc   ")+GX("geri","back","geri"),In+Broad,Y,18*L,GXC::Muted,nullptr,2);
}
void FGXParlour::CardsPanel(AWWHUD& H,FGXPaint& P,double W)
{
	using namespace WWDeck;
	auto& X=*Cards;
	const float L=FMath::Min(UWWUserSettings::Get()->Letters(),1.3f);
	const double Wide=400*L,X0=W-Wide-24,In=X0+26,Broad=Wide-52;
	P.Box(X0,24,Wide,1032,GXC::Panel);P.Box(X0,24,4,1032,GXC::Copper);
	double Y=24+46*L;
	auto Tells=[&](const FString& What,const FString& Its,const FLinearColor& V){P.Write(What,In,Y,20*L,GXC::Muted);P.Write(Its,In+Broad,Y,22*L,V,TEXT("SemiBold"),2);Y+=34*L;};
	double Foot=1056-22;
	auto Press=[&](int32 Which,const FString& Said,bool bLit,bool bCan){Foot-=48*L;CardsButton(P,Which,FBox2D(FVector2D(In,Foot),FVector2D(In+Broad,Foot+48*L)),Said,bLit,bCan);Foot-=9*L;};
	P.Write(X.Game?GX("Durak","Durak","Durak"):GX("Pasyans","Patience","Pasyans"),In,Y,36*L,GXC::Text,TEXT("Bold"));Y+=52*L;
	const bool bCan=!X.bAsk;
	Press(Leave,GX("Kartları yığışdır","Put the cards away","Kartları topla")+TEXT("   Esc"),false,bCan);
	Press(Other,GX("O biri oyun","The other game","Öbür oyun"),false,bCan);
	Press(Anew,GX("Yeni oyun","New game","Yeni oyun"),false,bCan);
	TArray<FString> Notes;
	if (X.Game)
	{
		const FString Levels[3]={GX("zəif","weak","zayıf"),GX("orta","medium","orta"),GX("güclü","strong","güçlü")};
		Tells(GX("Robot","Robot","Robot"),Levels[X.Level],GXC::Text);
		Tells(GX("Sən uddun","You won","Sen kazandın"),FString::FromInt(X.Two.Won[0]),GXC::Text);
		Tells(GX("Robot uddu","The robot won","Robot kazandı"),FString::FromInt(X.Two.Won[1]),GXC::Text);
		if (X.Two.Draws) Tells(GX("Heç-heçə","Drawn","Berabere"),FString::FromInt(X.Two.Draws),GXC::Text);
		Notes={GX("Kart oynamaq: üstünə bas və ya yuxarı çək.","To play a card, click it or drag it up.","Kart oynamak için tıkla ya da yukarı sürükle."),
			GX("Parlaq kartları qoymaq olar, tutqunları yox.","Bright cards may be played, the dim ones not.","Parlak kartlar oynanabilir, soluk olanlar oynanamaz."),
			GX("Boşluq düyməsi: götür və ya bitdi.","Space: take, or done.","Boşluk tuşu: al ya da bitti.")};
	}
	else
	{
		Tells(GX("Gediş","Moves","Hamle"),FString::FromInt(int32(X.Lone.Done.size())),GXC::Text);
		Tells(GX("Yuxarıda","Home","Yukarıda"),FString::Printf(TEXT("%d / 52"),X.Lone.Home[0]+X.Lone.Home[1]+X.Lone.Home[2]+X.Lone.Home[3]),GXC::Text);
		Tells(GX("Açılıb","Came out","Açıldı"),FString::Printf(TEXT("%d / %d"),X.Wins,FMath::Max(X.Wins,X.Dealt)),GXC::Text);
		const bool bGoes=bCan&&X.LoneOn();
		Press(Draw1,GX("Kart aç","Draw a card","Kart aç")+TEXT("   ")+GX("Boşluq","Space","Boşluk"),false,bGoes);
		Press(Up1,GX("Yuxarı göndər","Send it up","Yukarı gönder")+TEXT("   ")+WWKeySays("Pocket"),false,bGoes);
		Press(Tip,GX("Kömək","Hint","İpucu")+TEXT("   H"),false,bGoes);
		Press(Back,GX("Geri qaytar","Take back","Geri al")+TEXT("   ")+WWKeySays("Undo"),false,bGoes&&!X.Lone.Done.empty());
		if (X.ToldAge<5) Notes={X.Told};
		else Notes={GX("Kartı sürüklə, ya da əvvəl karta, sonra yerə bas.","Drag a card, or click it and then its place.","Kartı sürükle ya da önce karta, sonra yerine tıkla."),
			GX("Kartı iki dəfə bas: yuxarı gedir.","Double click: it goes up.","Çift tıkla: yukarı gider."),
			GX("Oxlar və Enter də işləyir.","The arrows and Enter work too.","Oklar ve Enter de çalışır.")};
	}
	Y+=12*L;P.Box(In,Y,Broad,1,GXC::Line);Y+=26*L;
	for (const auto& One:Notes)
	{
		for (const auto& Said:P.Lines(One,18*L,float(Broad)))
		{
			if (Y>Foot-14*L) return;
			P.Write(Said,In,Y,18*L,!X.Game&&X.ToldAge<5?GXC::Text:GXC::Muted);Y+=26*L;
		}
		Y+=9*L;
	}
}
void FGXParlour::CardsDraw(AWWHUD& H)
{
	if (!bCards||!Cards||!H.Canvas) return;
	auto& X=*Cards;
	const float K=H.Canvas->SizeY/1080.f,W=H.Canvas->SizeX/K;
	FGXPaint P(H,W,K);
	CardsPoint();
	X.Spots.Reset();
	const FBox2D Whole(FVector2D(0,0),FVector2D(W,1080));
	P.Box(Whole,GXC::Hex(0x2C1D12));
	if (auto* Desk=Home.Pictured("DominoDesk")) P.Picture(Desk,Whole,FLinearColor(.42f,.40f,.38f));
	const double X0=28,X1=W-400*FMath::Min(UWWUserSettings::Get()->Letters(),1.3f)-24-28;
	const bool bLies=X.Game?X.Two.Live():X.Lone.Live();
	if (bLies) {if (X.Game) CardsTwo(H,P,X0,X1);else CardsLone(H,P,X0,X1);}
	CardsPanel(H,P,W);
	if (X.bAsk) CardsAsk(H,P,W);
	X.On=-1;
	for (int32 I=X.Spots.Num()-1;I>=0;I--) if (X.Spots[I].Key.IsInside(X.Mouse)) {X.On=X.Spots[I].Value;break;}
	if (X.Since<.35f) P.Box(Whole,FLinearColor(0,0,0,1-X.Since/.35f));
}
#undef GX

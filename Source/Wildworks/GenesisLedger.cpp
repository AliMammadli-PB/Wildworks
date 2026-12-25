// The factory window (P): power, machines, the valley's air, what is made and used a minute, goals and orders, the messages heard so far.
#include "GenesisPaint.h"
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWSettings.h"
#include "GameFramework/PlayerController.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

// The window speaks in pictures and numbers. At the top the power with its last minute, the machines and the air; under it a card for each
// thing that is made or used, and a tile for each kind of machine. At the right the gift, the orders and the goals as tiles, the messages
// as numbers. What a thing is called and how it stands is told where the mouse lies. The window is as high as what is in it.
// Drawing writes down where the gifts and the messages came to lie, and a click looks there.
namespace
{
	constexpr float GXLedgerW=1660,GXLedgerMain=1012,GXLedgerSide=548;
	struct FGXLedgerSpot {FBox2D Where;int32 Tale,Way;}; // Tale: which message, or -1 and Way is which gift
	TArray<FGXLedgerSpot> GXLedgerSpots;
	FBox2D GXLedgerAll(ForceInit); // the window itself
}
void UGenesisSession::DrawLedger(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	FGXPaint P(H,W,K);
	const TCHAR* const Bold=TEXT("SemiBold");
	constexpr float Gap=8,High0=176,Kind0=96,Goal0=108,Tape=44;
	GXLedgerSpots.Reset();
	FVector2D Mouse(-1,-1);
	{
		float MX=0,MY=0;
		if (const auto* PC=Cast<APlayerController>(C->GetController());PC&&WWMouse(PC,MX,MY)) Mouse=FVector2D(MX/K,MY/K);
	}
	FString TipName,TipSays;FLinearColor TipTint=Smoky;
	auto Place=[](double X,double Y,double Wide,double High){return FBox2D(FVector2D(X,Y),FVector2D(X+Wide,Y+High));};
	auto Over=[&](const FBox2D& B,const FString& Called,const FString& Says,const FLinearColor& Tint){if (!B.IsInside(Mouse)) return false;TipName=Called;TipSays=Says;TipTint=Tint;return true;};
	auto Card=[&](const FBox2D& B,bool bLit=false){P.Down(B.Min.X,B.Max.X,B.Min.Y,B.Max.Y,FLinearColor(1,1,1,bLit?.13f:.06f),FLinearColor(1,1,1,bLit?.08f:.025f));};
	auto Bar=[&](double X,double Y,double Wide,double High,double Part,const FLinearColor& V){P.Box(X,Y,Wide,High,Dim);P.Box(X,Y,Wide*FMath::Clamp(Part,0.,1.),High,V);};

	// ---- what there is to show: all the grids together, the machines by kind
	struct FGXSort {FName Kind;int32 Busy,All;FString Says;}; // Says: why the first of them that stands still does
	TArray<FGXSort> Sorts;
	float Supply=0,Demand=0,Firm=0,Stored=0;int32 Busy=0,All=0,Cells=0;
	FVector2f Past[60];int32 Newest=0;
	for (auto& One:Past) One=FVector2f(0,0);
	TSet<int32> Seen;
	for (int32 I:S->Machines)
	{
		const auto& U=S->Units[I];
		if (S->Def(U.Kind)->Seconds>0&&!UGenesisSave::Relay(U.Kind))
		{
			All++;Busy+=U.Busy;
			auto* Its=Sorts.FindByPredicate([&](const FGXSort& V){return V.Kind==U.Kind;});
			if (!Its) {Sorts.Add({U.Kind,0,0,FString()});Its=&Sorts.Last();}
			Its->All++;Its->Busy+=U.Busy;
			if (!U.Busy&&Its->Says.IsEmpty()) Its->Says=U.Tripped?GX("Qoruyucu atıb","Fuse blown","Sigorta attı"):Why(U);
		}
		bool Old=false;Seen.Add(U.Circuit,&Old);
		if (Old) continue;
		const auto& G=S->Grids[U.Circuit];Supply+=G.Supply;Demand+=G.Demand;Firm+=G.Firm;Stored+=G.Stored;Cells+=G.Cells;
		if (const auto* Line1=Meter.Find(U.Circuit))
		{
			const int32 Known=FMath::Min(Line1->Num(),60);
			Newest=FMath::Max(Newest,Known);
			for (int32 N=0;N<Known;N++) {Past[59-N].X+=(*Line1)[Line1->Num()-1-N].X;Past[59-N].Y+=(*Line1)[Line1->Num()-1-N].Y;}
		}
	}
	Sorts.StableSort([](const FGXSort& A,const FGXSort& B){return A.All-A.Busy>B.All-B.Busy;}); // those that stand still first
	const float Minutes=FMath::Max(1,FlowPast.Num())/12.f;
	TMap<FName,FIntPoint> Sum;
	for (const auto& Slice:FlowPast) for (const auto& Two:Slice) Sum.FindOrAdd(Two.Key,FIntPoint(0,0))+=Two.Value;
	TArray<FName> Goods;
	for (const auto& One:S->Catalog->Entries) if (Sum.Contains(One.Item)&&Goods.Num()<36) Goods.AddUnique(One.Item);
	Goods.StableSort([&](const FName& A,const FName& B){auto Short=[&](const FName& V){const FIntPoint N=Sum[V];return N.X<N.Y;};return Short(A)&&!Short(B);}); // what runs out comes first
	TArray<const FGXGoal*> Goals;int32 Open=0;
	for (int32 Pass=0;Pass<2;Pass++) for (const auto& Side:SideGoals()) // what is still open first
		if (Side.Era<=S->Age()&&!S->Kept(Side.Goal.Item)&&(Reached(Side.Goal)>=Side.Goal.Count)==(Pass==1)) {Goals.Add(&Side.Goal);Open+=!Pass;}
	const bool bOrders=S->Milestones.Contains("Genesis");
	const int32 Gift=S->OpenGift();

	// ---- how high it all is
	const int32 Many=Goods.Num(),Across=Many<=1?1:Many<=8?2:Many<=15?3:6,Rows=FMath::Max(1,(Many+Across-1)/Across),KindRows=FMath::Min(2,(Sorts.Num()+7)/8);
	const bool bSmall=Many>15;
	const float Least=bSmall?64:Many>8?92:104,Fixed=High0+58+(KindRows?18+KindRows*(Kind0+Gap)-Gap:0);
	const float SideFixed=(Gift>=0?38+72+30:0)+(bOrders?38+Goal0+30:0)+38+30+2*(34+Tape)+16;
	const int32 GoalRows=FMath::Min((Goals.Num()+4)/5,FMath::Max(1,FMath::FloorToInt32((960-132-SideFixed+Gap)/(Goal0+Gap))));
	const float Inside=FMath::Max(Fixed+Rows*(Least+Gap)-Gap,SideFixed+GoalRows*(Goal0+Gap)-Gap);
	const float High1=FMath::Min((Inside-Fixed+Gap)/Rows-Gap,bSmall?72.f:Many>1?150.f:Many?220.f:400.f); // the cards take what room is left
	const float GXLedgerH=Inside+132,L=(W-GXLedgerW)/2,T=(1080-GXLedgerH)/2,X0=L+36,X1=X0+GXLedgerMain,S0=L+GXLedgerW-36-GXLedgerSide,S1=S0+GXLedgerSide,Top=T+96;
	GXLedgerAll=Place(L,T,GXLedgerW,GXLedgerH);
	P.Box(0,0,W,1080,Hex(0x061015,.6f));
	P.Box(GXLedgerAll,Hex(0x0B1114,.975f));
	P.Box(L,T,GXLedgerW,3,Copper);

	// ---- the name, the ages as a road, and how to leave
	{
		const float Named=P.Write(GX("Zavod","Factory","Fabrika"),X0,T+50,48,Text,TEXT("Bold"));
		const int32 Ages=UGenesisSave::LastEra+1;
		for (int32 E=0;E<Ages;E++)
		{
			const FBox2D B=Place(X0+Named+30+46*E,T+38,42,28);
			P.Box(B.Min.X,T+52,42,6,E<S->Era?FGXPen::Faint(Copper,.55f):E==S->Era?Copper:Dim);
			if (E>S->Era||!Eras().IsValidIndex(E)) continue;
			const float From=S->EraAt[E],To=S->EraAt[E+1]>0?S->EraAt[E+1]:S->Time;
			const bool bKnown=!(E&&From<=0)&&!(E<S->Era&&S->EraAt[E+1]<=0); // not all were written down at the time
			Over(B,Tr(Eras()[E].Az,Eras()[E].En,Eras()[E].Turk),bKnown?FString::Printf(TEXT("%.0f %s"),(To-From)/60,*GX("dəqiqə","minutes","dakika")):FString(),Smoky);
		}
		float X=S1-P.Cap(TEXT("Esc"),S1,T+50,true,28)-8;X-=P.Cap(WWKeyName(WWKey("Ledger")),X,T+50,true,28)+30;
		// The one sentence of the window: the first trouble there is.
		if (const auto* Bad=Sorts.FindByPredicate([](const FGXSort& V){return !V.Says.IsEmpty();}))
		{
			const float From=X0+Named+30+46*Ages+34;
			P.Pen.Disc(FVector2D(From+6,T+55),6,Copper);P.Pen.Flush();
			Icon(H,Bad->Kind,From+44,T+52,48,K);
			P.Squeeze(Bad->Says,From+76,T+54,20,X-From-76,Copper);
		}
	}
	// ---- the power
	{
		const FBox2D B=Place(X0,Top,604,High0);
		const bool bShort=Demand>Supply+.5f;
		FString Says=FString::Printf(TEXT("%s %.0f kW, %s %.0f kW"),*GX("işlənir","used","harcanan"),Demand,*GX("istehsal","made","üretim"),Supply);
		if (Supply>Firm) Says+=FString::Printf(TEXT(". %s %.0f kW"),*GX("Külək dayansa, qalan","Without wind","Rüzgâr durursa kalan"),Firm);
		Card(B,Over(B,GX("Elektrik","Power","Elektrik"),Says,bShort?Red:Smoky));
		const float A=X0+20,Z=B.Max.X-20,Base0=B.Max.Y-14;
		P.Write(GX("Elektrik","Power","Elektrik"),A,Top+32,24,Text,Bold);
		float X=Z-P.Write(FString::Printf(TEXT("/ %.0f kW"),Supply),Z,Top+34,24,Smoky,Bold,2)-8;
		X-=P.Write(FString::Printf(TEXT("%.0f"),Demand),X,Top+30,42,bShort?Red:Supply>0?Copper:Smoky,Bold,2)+36;
		if (Cells)
		{
			const float Full=FMath::Clamp(Stored/(Cells*UGenesisSave::BatterySize),0.f,1.f);
			const FBox2D Cell=Place(X-64,Top+20,58,24);
			P.Rim(Cell,2,Smoky);P.Box(Cell.Max.X,Top+27,4,10,Smoky);P.Box(Cell.Min.X+4,Top+24,50*Full,16,Full<.15f?Red:Green);
			Over(Place(X-70,Top+10,76,44),GX("Batareya","Battery","Batarya"),FString::Printf(TEXT("%.0f %%"),100*Full),Full<.15f?Red:Green);
		}
		// Used is the filled part, made the light line over it.
		P.Box(A,Base0,Z-A,1,Dim);
		float Most=10;
		for (const auto& One:Past) Most=FMath::Max3(Most,One.X,One.Y);
		auto At=[&](int32 I,float V){return FVector2D(A+(Z-A)*I/59.,Base0-(High0-78)*V/Most);};
		for (int32 I=61-Newest;I<60;I++)
		{
			const FLinearColor Tint=Past[I].X>Past[I].Y+.5f?Red:Copper;
			P.Pen.Quad(At(I-1,Past[I-1].X),At(I,Past[I].X),At(I,0),At(I-1,0),FGXPen::Faint(Tint,.45f),FGXPen::Faint(Tint,.08f));
			P.Pen.Line(At(I-1,Past[I-1].X),At(I,Past[I].X),2.6,Tint,Tint);
		}
		for (int32 I=61-Newest;I<60;I++) P.Pen.Line(At(I-1,Past[I-1].Y),At(I,Past[I].Y),2.2,Text,Text);
		P.Pen.Flush();
	}
	// ---- the machines, the air: a ring each
	for (int32 I=0;I<2;I++)
	{
		const FBox2D B=Place(X0+612+204*I,Top,196,High0);
		const FLinearColor Tint=I?(S->Air<35?Red:Green):!All?Smoky:Busy<All?Copper:Green;
		const FString Called=I?GX("Vadinin havası","The valley's air","Vadinin havası"):GX("Maşınlar","Machines","Makineler");
		Card(B,Over(B,Called,I?FString::Printf(TEXT("%+.1f / %s"),S->AirRate,*GX("dəq","min","dk"))+(S->AirRate<0?GX(". Filtr tüstünü saxlayır",". A filter holds the smoke back",". Filtre dumanı tutar"):FString()):FString::Printf(TEXT("%d / %d %s"),Busy,All,*GX("işləyir","working","çalışıyor")),I&&S->AirRate<0?Red:Smoky));
		P.Write(I?GX("Hava","Air","Hava"):Called,B.GetCenter().X,Top+28,22,Text,Bold,1);
		const FVector2D Mid(B.GetCenter().X,Top+106);
		const double Part=I?S->Air/100.:All?double(Busy)/All:0;
		P.Pen.Ring(Mid,54,8,Dim);
		if (Part>.999) P.Pen.Ring(Mid,54,8,Tint);else if (Part>0) P.Pen.Arc(Mid,46,54,-HALF_PI,-HALF_PI+2*PI*Part,Tint);
		P.Pen.Flush();
		if (!I) P.Write(FString::Printf(TEXT("%d/%d"),Busy,All),Mid.X,Mid.Y,All>9?28:36,Text,Bold,1);
		else
		{
			P.Write(FString::Printf(TEXT("%.0f"),S->Air),Mid.X,Mid.Y-5,36,Text,Bold,1);
			if (FMath::Abs(S->AirRate)>=.05f) P.Arrow(Mid+FVector2D(0,24),S->AirRate<0?1:3,7,S->AirRate<0?Red:Green);
		}
	}
	// ---- made and used a minute: a column is what was made in five seconds, the light line over it what was used
	float Y=Top+High0+32;
	P.Write(GX("İstehsal, dəqiqədə","Production, a minute","Üretim, dakikada"),X0,Y,24,Text,Bold);
	Y+=26;
	const float Wide1=(GXLedgerMain-Gap*(Across-1))/Across;
	for (int32 I=0;I<Many;I++)
	{
		const FName Item=Goods[I];
		const FIntPoint N=Sum[Item];
		const float Made=N.X/Minutes,Used=N.Y/Minutes,Left=Made-Used;
		const FBox2D B=Place(X0+(Wide1+Gap)*(I%Across),Y+(High1+Gap)*(I/Across),Wide1,High1);
		const FLinearColor Tint=Left<-.5f?Red:Left>.5f?Green:Smoky;
		Card(B,Over(B,Name(Item),FString::Printf(TEXT("%s %.0f, %s %.0f"),*GX("hazır","made","yapılan"),Made,*GX("sərf","used","harcanan"),Used),Tint));
		if (Left<-.5f) P.Box(B.Min.X,B.Min.Y,4,High1,Red); // it runs out
		const double Mid=B.GetCenter().Y,Rand=B.Max.X-16;
		const float Pic=bSmall?52:FMath::Min(High1-20,108.f);
		Icon(H,Item,B.Min.X+(bSmall?38:14+Pic/2),Mid,Pic,K);
		const float Its=P.Write(FMath::Abs(Left)<.5f?FString(TEXT("0")):FString::Printf(TEXT("%+.0f"),Left),Rand,Mid,bSmall?28:Across==3?36:44,Tint,Bold,2);
		if (bSmall) continue;
		int32 Most=1;
		for (const auto& Slice:FlowPast) if (const auto* V=Slice.Find(Item)) Most=FMath::Max3(Most,V->X,V->Y);
		const double Line0=B.Min.X+Pic+34,Last=Rand-FMath::Max(Its,Across==3?64.f:84.f)-18,Each=(Last-Line0)/12,Base0=B.Max.Y-18,Tall=High1-36;
		P.Box(Line0,Base0,Last-Line0,1,Dim);
		for (int32 J=0;J<FlowPast.Num()&&J<12;J++) if (const auto* V=FlowPast[J].Find(Item))
		{
			const double At=Line0+Each*(12-FlowPast.Num()+J),Wide=Each*.72;
			P.Down(At,At+Wide,Base0-Tall*V->X/Most,Base0,Copper,FGXPen::Faint(Copper,.35f));
			if (V->Y) P.Box(At-1.5,Base0-Tall*V->Y/Most-1,Wide+3,2.5,Text);
		}
	}
	if (!Many)
	{
		// Nothing runs yet: what a first line is made of, one after the other. The generator is the first the catalogue has.
		FName First[]={NAME_None,"Miner","Chest"};
		int32 Early=MAX_int32;
		for (const auto& One:S->Catalog->Entries) if (One.Power>0&&One.Era<Early) {Early=One.Era;First[0]=One.Item;}
		const float Wide=(GXLedgerMain-2*48)/3;
		for (int32 I=0;I<3;I++)
		{
			const FBox2D B=Place(X0+(Wide+48)*I,Y,Wide,High1);
			Card(B,!First[I].IsNone()&&Over(B,Name(First[I]),FString(),Smoky));
			if (!First[I].IsNone()) Icon(H,First[I],B.GetCenter().X,B.GetCenter().Y,FMath::Min(High1-24,200.f),K);
			if (I) P.Arrow(FVector2D(B.Min.X-24,B.GetCenter().Y),0,10,Copper);
		}
	}
	Y+=(High1+Gap)*Rows-Gap+18;
	// ---- the kinds of machines
	for (int32 I=0;I<Sorts.Num()&&I<8*KindRows;I++)
	{
		const auto& One=Sorts[I];
		const float Wide=(GXLedgerMain-7*Gap)/8;
		const FBox2D B=Place(X0+(Wide+Gap)*(I%8),Y+(Kind0+Gap)*(I/8),Wide,Kind0);
		const FLinearColor Tint=One.Busy<One.All?Copper:Green;
		Card(B,Over(B,Name(One.Kind),One.Busy==One.All?GX("İşləyir","Working","Çalışıyor"):One.Says.IsEmpty()?GX("Gözləyir","Waiting","Bekliyor"):One.Says,Tint));
		Icon(H,One.Kind,B.Min.X+38,B.GetCenter().Y-2,60,K);
		P.Write(FString::Printf(TEXT("%d/%d"),One.Busy,One.All),B.Max.X-12,B.GetCenter().Y-2,24,Tint,Bold,2);
		Bar(B.Min.X,B.Max.Y-4,Wide,4,double(One.Busy)/One.All,Tint);
	}

	// ---- at the right: a gift to choose
	const float Wide5=(GXLedgerSide-4*Gap)/5;
	Y=Top+12;
	if (Gift>=0)
	{
		P.Write(GX("Hədiyyə","Gift","Hediye"),S0,Y,24,Text,Bold);
		Y+=26;
		for (int32 Way=0;Way<2;Way++)
		{
			const auto& Line1=GiftText(Gift,Way);
			const FBox2D B=Place(S0+(GXLedgerSide+Gap)/2*Way,Y,(GXLedgerSide-Gap)/2,72);
			GXLedgerSpots.Add({B,-1,Way});
			const bool bOver=B.IsInside(Mouse);
			P.Box(B,bOver?Copper:Glow);P.Rim(B,1.5,Copper);
			const auto Said=P.Lines(Tr(Line1[0],Line1[1],Line1[2]),18,B.GetSize().X-28);
			for (int32 N=0;N<Said.Num()&&N<2;N++) P.Write(Said[N],B.GetCenter().X,B.GetCenter().Y+(Said.Num()>1?22*N-11:0),18,bOver?OnEmber:Text,nullptr,1);
		}
		Y+=72+42;
	}
	// A tile: the picture, how far it is, and a line that fills.
	auto Tile=[&](const FBox2D& B,FName Item,int32 Have,int32 Need,const FString& Called,const FString& Says)
	{
		const bool bDone=Have>=Need;
		Card(B,Over(B,Called,Says,bDone?Green:Smoky));
		Icon(H,Item,B.GetCenter().X,B.Min.Y+42,68,K);
		if (bDone)
		{
			const FVector2D At(B.GetCenter().X,B.Max.Y-20);
			P.Pen.Line(At+FVector2D(-9,0),At+FVector2D(-3,6),3,Green,Green);P.Pen.Line(At+FVector2D(-3,6),At+FVector2D(9,-7),3,Green,Green);P.Pen.Flush();
		}
		else P.Write(FString::Printf(TEXT("%d/%d"),Have,Need),B.GetCenter().X,B.Max.Y-19,20,Have?Copper:Text,Bold,1);
		Bar(B.Min.X,B.Max.Y-4,B.GetSize().X,4,double(Have)/Need,bDone?Green:Copper);
	};
	// ---- the orders, once the road has ended
	if (bOrders)
	{
		P.Write(GX("Sifarişlər","Orders","Siparişler"),S0,Y,24,Text,Bold);
		P.Write(FString::Printf(TEXT("+%.0f %%"),100*(S->Boost()-1)),S1,Y,24,Green,Bold,2);
		Y+=26;
		const float Wide=(GXLedgerSide-2*Gap)/3;
		for (int32 I=0;I<3;I++)
		{
			const FGXGoal Order1=Order(I);
			Tile(Place(S0+(Wide+Gap)*I,Y,Wide,Goal0),Order1.Item,FMath::Min(Filled(I),Order1.Count),Order1.Count,Name(Order1.Item),FString::Printf(TEXT("%s +%.0f %%"),*GX("Maşınlar","Machines","Makineler"),100*(S->Boost()-1)));
		}
		Y+=Goal0+42;
	}
	// ---- the goals
	{
		P.Write(GX("Məqsədlər","Goals","Hedefler"),S0,Y,24,Text,Bold);
		const FString Room=FString::Printf(TEXT("%d / %d"),Carried(),PackRoom());
		const float Its=P.Write(Room,S1,Y,20,Smoky,Bold,2);
		Icon(H,"Bag",S1-Its-22,Y-1,32,K);
		Over(Place(S1-Its-42,Y-16,Its+42,32),GX("Çanta","Pack","Çanta"),GX("Hər məqsəd 25 yer əlavə edir","Each goal makes room for 25 more","Her hedef 25 yer ekler"),Smoky);
		Y+=26;
		const int32 Fit=GoalRows*5;
		for (int32 I=0;I<Goals.Num()&&I<Fit;I++)
		{
			const FBox2D B=Place(S0+(Wide5+Gap)*(I%5),Y+(Goal0+Gap)*(I/5),Wide5,Goal0);
			if (I==Fit-1&&Goals.Num()>Fit) {Card(B);P.Write(FString::Printf(TEXT("+%d"),Goals.Num()-I),B.GetCenter().X,B.GetCenter().Y,30,Smoky,Bold,1);break;}
			const auto& G=*Goals[I];
			Tile(B,G.Item,FMath::Min(Reached(G),G.Count),G.Count,Name(G.Item),Tr(G.Az,G.En,G.Turk));
		}
	}
	// ---- the messages: the radio, the notes. Those not heard yet are dark
	Y=T+GXLedgerH-36-2*(34+Tape)-16+12;
	for (int32 Side=0;Side<2;Side++)
	{
		P.Write(Side?GX("Qeydlər","Notes","Notlar"):GX("Radio","Radio","Radyo"),S0,Y,20,Text,Bold);
		Y+=22;
		const float Wide=(GXLedgerSide-6*(RadioTales-1))/RadioTales;
		for (int32 I=Side?RadioTales:0;I<(Side?TaleList().Num()-1:RadioTales);I++)
		{
			const int32 N=I-(Side?RadioTales:0);
			const FBox2D B=Place(S0+(Wide+6)*N,Y,Wide,Tape);
			if (!Told(I)) {P.Box(B,Hair);P.Box(B.GetCenter().X-6,B.GetCenter().Y-1,12,2,Dim);continue;}
			GXLedgerSpots.Add({B,I,0});
			const auto& Tale=TaleList()[TaleOf(I)];
			const bool bOn=Voice>0&&Speech==TaleOf(I),bOver=Over(B,Tr(Tale.Name[1],Tale.Name[0],Tale.Name[2]),FString(),Smoky);
			if (bOn) P.Box(B,Copper);else Card(B,bOver);
			const FVector2D Mid=B.GetCenter();
			if (bOn) for (int32 J=0;J<3;J++) P.Box(Mid.X-8+6*J,Mid.Y+8-(J==1?16:10),4,J==1?16:10,OnEmber); // it sounds
			else if (bOver) {P.Pen.Tri(Mid+FVector2D(-6,-8),Mid+FVector2D(9,0),Mid+FVector2D(-6,8),Copper,Copper,Copper);P.Pen.Flush();}
			else P.Write(FString::FromInt(N+1),Mid.X,Mid.Y,20,Text,Bold,1);
			if (!bOn) P.Box(B.Min.X,B.Max.Y-3,Wide,3,FGXPen::Faint(Copper,.55f));
		}
		Y+=Tape+28;
	}
	// ---- what lies under the mouse
	if (!TipName.IsEmpty())
	{
		const auto Said=P.Lines(TipSays,18,380);
		float Wide=P.Long(TipName,22,Bold);
		for (const FString& One:Said) Wide=FMath::Max(Wide,P.Long(One,18));
		const float High=48+24*Said.Num()+(Said.Num()?4:0);
		const FBox2D B=Place(FMath::Min(Mouse.X+20,double(W-Wide-52)),Mouse.Y+26+High>1072?Mouse.Y-High-14:Mouse.Y+26,Wide+36,High);
		P.Box(B,Hex(0x05090B,.98f));P.Rim(B,1,Hex(0x3A484C));P.Box(B.Min.X,B.Min.Y,3,High,Copper);
		P.Write(TipName,B.Min.X+18,B.Min.Y+25,22,Text,Bold);
		for (int32 N=0;N<Said.Num();N++) P.Write(Said[N],B.Min.X+18,B.Min.Y+54+24*N,18,TipTint);
	}
}
void UGenesisSession::LedgerClick(float X,float Y,float W)
{
	const FVector2D At(X,Y);
	if (!GXLedgerAll.IsInside(At)) {Command(22);return;}
	for (const auto& One:GXLedgerSpots)
	{
		if (!One.Where.IsInside(At)) continue;
		if (One.Tale>=0) Speak(One.Tale);
		else if (S->OpenGift()>=0) TakeGift(One.Way);
		return;
	}
}
#undef GX

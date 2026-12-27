// The factory window (P): power, machines, the valley's air, what is made and used a minute, goals and orders, the messages heard so far.
#include "GenesisPaint.h"
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWSettings.h"
#include "Algo/Count.h"
#include "GameFramework/PlayerController.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

// The window speaks in pictures and numbers. At the top the power with its last minute, the machines and the air; under it a card for each
// thing that is made or used, and a tile for each kind of machine. At the right the gift, the orders and the goals as tiles, the messages
// as numbers. What a thing is called and how it stands is told where the mouse lies. The window is as high as what is in it.
// Drawing writes down where the gifts and the messages came to lie, and a click looks there.
namespace
{
	constexpr float GXLedgerSide=548;
	struct FGXLedgerSpot {FBox2D Where;int32 Tale,Way;}; // Tale: which message, or -1 and Way is which gift, 2 the next goals
	TArray<FGXLedgerSpot> GXLedgerSpots;
	FBox2D GXLedgerAll(ForceInit); // the window itself
	// Where the machine stands in its picture (Art/genesis/works/Icon_*.png), in hundredths: left, top, right, bottom. So it can fill its plate.
	struct FGXInk {FName Of;int32 X0,Y0,X1,Y1;};
	const TArray<FGXInk>& GXLedgerInk()
	{
		static const TArray<FGXInk> All={
		{"Assembler",12,19,85,99},{"Battery",25,11,77,98},{"BatteryS",19,19,86,96},{"BatteryH",25,8,77,95},{"Belt",14,27,91,74},{"Bio",16,22,91,94},{"Booster",17,13,81,100},{"Burner",16,14,81,99},
		{"CoalGen",21,11,81,97},{"Drone",5,29,93,71},{"DronePort",19,13,82,95},{"Forester",18,18,81,99},{"FuelGen",15,22,93,93},{"Fusion",13,22,90,95},{"Merger",22,11,81,97},
		{"Miner",29,10,73,98},{"OilRig",20,15,81,99},{"Press",26,3,72,99},{"Pump",16,21,79,92},{"Refinery",26,6,75,100},{"Server",16,18,83,99},{"Smelter",21,7,77,100},
		{"Sorter",18,8,80,99},{"Splitter",23,7,77,99},{"Switch",30,4,70,99},{"Synth",18,13,80,100},{"Tank",20,11,79,99},{"Tower",40,2,59,93},{"Windmill",40,8,69,90}};
		return All;
	}
	int32 GXLedgerTurn=0; // which goals are shown: a page at a time
	// What there is to show: all the grids together, the machines by kind, what is made and used a minute, and the goals.
	struct FGXTally
	{
		using FGXGoal=UGenesisSession::FGXGoal;
		const UGenesisSession& Home;
		UGenesisSave* S;
		struct FGXSort {FName Kind;int32 Busy,All;FString Says;}; // Says: why the first of them that stands still does
		TArray<FGXSort> Sorts;
		float Supply=0,Demand=0,AtMost=0,Firm=0,Stored=0;int32 Busy=0,All=0,Cells=0;
		FVector2f Past[60];int32 Newest=0;
		float Minutes=1;
		TMap<FName,FIntPoint> Sum;
		TArray<FName> Goods;
		static constexpr float Much=30; // so many a minute to spare is a lot; less is in balance and stays quiet
		struct FGXAim {const FGXGoal* Of;double Part;};
		TArray<FGXAim> Goals;
		bool bOrders=false;
		int32 Gift=-1;
		int32 Rank(const FName& V) const {const FIntPoint N=Sum[V];const float Left=(N.X-N.Y)/Minutes;return Left<-.5f?0:Left>=Much?1:2;}
		FString Tr(const TCHAR* Az,const TCHAR* En,const TCHAR* Turk) const {return Home.Tr(Az,En,Turk);}
		explicit FGXTally(const UGenesisSession& Of):Home(Of),S(Of.S)
		{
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
					if (!U.Busy&&Its->Says.IsEmpty()) Its->Says=U.Tripped?GX("Qoruyucu atıb","Fuse blown","Sigorta attı"):Home.Why(U);
				}
				bool Old=false;Seen.Add(U.Circuit,&Old);
				if (Old) continue;
				const auto& G=S->Grids[U.Circuit];Supply+=G.Supply;Demand+=G.Demand;AtMost+=G.Most;Firm+=G.Firm;Stored+=G.Stored;Cells+=G.Cells;
				if (const auto* Line1=Home.Meter.Find(U.Circuit))
				{
					const int32 Known=FMath::Min(Line1->Num(),60);
					Newest=FMath::Max(Newest,Known);
					for (int32 N=0;N<Known;N++) {Past[59-N].X+=(*Line1)[Line1->Num()-1-N].X;Past[59-N].Y+=(*Line1)[Line1->Num()-1-N].Y;}
				}
			}
			Sorts.StableSort([](const FGXSort& A,const FGXSort& B){return A.All-A.Busy>B.All-B.Busy;}); // those that stand still first
			Minutes=FMath::Max(1,Home.FlowPast.Num())/12.f;
			for (const auto& Slice:Home.FlowPast) for (const auto& Two:Slice) Sum.FindOrAdd(Two.Key,FIntPoint(0,0))+=Two.Value;
			for (const auto& One:S->Catalog->Entries) if (Sum.Contains(One.Item)&&Goods.Num()<36) Goods.AddUnique(One.Item);
			Goods.StableSort([&](const FName& A,const FName& B){return Rank(A)<Rank(B);}); // what runs out comes first, then what piles up
			for (const auto& Side:Home.SideGoals()) if (Side.Era<=S->Age()&&!S->Kept(Side.Goal.Item)&&!(S->Def(Side.Goal.Item)&&Home.Shut(*S->Def(Side.Goal.Item))&&Home.Reached(Side.Goal)<=0)) Goals.Add({&Side.Goal,double(Home.Reached(Side.Goal))/FMath::Max(1,Side.Goal.Count)});
			Goals.StableSort([](const FGXAim& A,const FGXAim& B){return (A.Part>=1)!=(B.Part>=1)?B.Part>=1:A.Part>B.Part;}); // the nearest to done first, those done last
			bOrders=S->Milestones.Contains("Genesis");
			Gift=S->OpenGift();
		}
	};
	// The window itself: how high it all is, what it is drawn with, and its parts from the top down.
	struct FGXSheet:FGXTally
	{
		UGenesisSession& Whose;
		AWWHUD& H;
		const float W,K;
		FGXPaint P{H,W,K};
		const TCHAR* const Bold=TEXT("SemiBold");
		static constexpr float Gap=8,High0=184,Goal0=116,Tape=46,Head=44,Mark=44; // Head: a line with a sign, Mark: the sign, a quarter of it is air
		const float GXLedgerW=FMath::Min(1700.f,W-80),GXLedgerMain=GXLedgerW-688;
		FVector2D Mouse{-1,-1};
		FBox2D TipAt{ForceInit};
		FString TipName,TipSays;FLinearColor TipTint=GXC::Smoky;
		const int32 Many=Goods.Num(),Across=Many<=1?1:Many<=8?2:Many<=15?3:6,Rows=FMath::Max(1,(Many+Across-1)/Across),KindRows=FMath::Min(2,(Sorts.Num()+7)/8);
		const bool bSmall=Many>15;
		const int32 Loud=int32(Algo::CountIf(Goods,[this](const FName& One){return Rank(One)<2;}));
		const int32 Full0=bSmall?(Loud+Across-1)/Across:Rows; // rows of full height; the quiet ones have two thirds of it
		const float Kind0=KindRows>1?104:150,Units=Full0+(Rows-Full0)*2/3.f,Least=bSmall?64:84,Fixed=High0+Gap+(KindRows?Gap+KindRows*(Kind0+Gap)-Gap:0);
		const float SideFixed=(Gift>=0?Head+76+28:0)+(bOrders?Head+Goal0+28:0)+Head+Goal0+28+2*Tape+10;
		const float Inside=FMath::Max(Fixed+Units*Least+(Rows-1)*Gap,SideFixed);
		const float High1=FMath::Min((Inside-Fixed-(Rows-1)*Gap)/Units,bSmall?84.f:Many>1?140.f:Many?200.f:400.f); // the cards take what room is left
		const float GXLedgerH=Inside+124+54,L=(W-GXLedgerW)/2,T=(1080-GXLedgerH)/2,X0=L+56,X1=X0+GXLedgerMain,S0=L+GXLedgerW-56-GXLedgerSide,S1=S0+GXLedgerSide,Top=T+124;
		const float Wide5=(GXLedgerSide-4*Gap)/5;
		FGXSheet(UGenesisSession& Of,AWWHUD& On,float Wide,float Scale):FGXTally(Of),Whose(Of),H(On),W(Wide),K(Scale)
		{
			float MX=0,MY=0;
			if (const auto* PC=Cast<APlayerController>(Home.C->GetController());PC&&WWMouse(PC,MX,MY)) Mouse=FVector2D(MX/K,MY/K);
		}
		void Icon(AWWHUD& On,FName Item,float X,float Y,float Size,float Scale) {Whose.Icon(On,Item,X,Y,Size,Scale);}
		FString Name(FName Of) const {return Home.Name(Of);}
		UTexture2D* Pictured(FName Pic) {return Whose.Pictured(Pic);}
		static FBox2D Place(double X,double Y,double Wide,double High) {return FBox2D(FVector2D(X,Y),FVector2D(X+Wide,Y+High));}
		bool Over(const FBox2D& B,const FString& Called,const FString& Says,const FLinearColor& Tint) {if (!B.IsInside(Mouse)) return false;TipAt=B;TipName=Called;TipSays=Says;TipTint=Tint;return true;}
		// A plate of steel: its edges keep their width, the middle is stretched. The pictures are drawn at twice the size of the screen.
		bool Plate(FName Pic,const FBox2D& B,double Rim,double Headed,float Seen=1)
		{
			UTexture2D* T1=Pictured(Pic);
			if (!T1||T1->GetSizeX()<1) return false;
			const double Px=T1->GetSizeX(),Py=T1->GetSizeY();
			const double Xs[]={B.Min.X,B.Min.X+Rim,B.Max.X-Rim,B.Max.X},Ys[]={B.Min.Y,B.Min.Y+Headed,B.Max.Y-Rim,B.Max.Y},Us[]={0,2*Rim/Px,1-2*Rim/Px,1},Vs[]={0,2*Headed/Py,1-2*Rim/Py,1};
			for (int32 I=0;I<9;I++) {const int32 A=I%3,D=I/3;H.DrawTexture(T1,Xs[A]*K,Ys[D]*K,(Xs[A+1]-Xs[A])*K,(Ys[D+1]-Ys[D])*K,Us[A],Vs[D],Us[A+1]-Us[A],Vs[D+1]-Vs[D],FLinearColor(1,1,1,Seen));}
			return true;
		}
		void Card(const FBox2D& B,bool bLit=false,bool bShort=false)
		{
			using namespace GXC;
			if (Plate(bLit?"LedgerTileLit":bShort?"LedgerTileShort":"LedgerTile",B,10,10)) return;
			P.Down(B.Min.X,B.Max.X,B.Min.Y,B.Max.Y,FLinearColor(1,1,1,bLit?.13f:.06f),FLinearColor(1,1,1,bLit?.08f:.025f));
			if (bShort) P.Box(B.Min.X,B.Min.Y,4,B.GetSize().Y,Red);
		}
		// A picture on a lighter plate: the machines are dark, and so are the cards.
		void Show(FName Item,double X,double Y,double Size,double Wide,double High)
		{
			using namespace GXC;
			P.Box(X-Wide/2,Y-High/2,Wide,High,Hex(0x2B3238));
			if (const auto* InkOf=GXLedgerInk().FindByPredicate([&](const FGXInk& V){return V.Of==Item;}))
			{
				Size=FMath::Min3(Size*1.4,100*(Wide-8)/(InkOf->X1-InkOf->X0),100*(High-8)/(InkOf->Y1-InkOf->Y0));
				X+=Size*(.5-(InkOf->X0+InkOf->X1)/200.);Y+=Size*(.5-(InkOf->Y0+InkOf->Y1)/200.);
			}
			Icon(H,Item,X,Y,Size,K);
		}
		// A sign in place of a word; the word where the pictures are not there. Its name comes when the mouse is on it.
		void Sign(FName Pic,const FString& Called,double X,double Y,float Size)
		{
			using namespace GXC;
			UTexture2D* T1=Pictured(Pic);
			if (!T1) {P.Write(Called,X,Y,Size*.7f,Text,Bold);return;}
			H.DrawTexture(T1,(X-Size/8)*K,(Y-Size/2)*K,Size*K,Size*K,0,0,1,1);
			Over(Place(X,Y-Size/2,Size,Size),Called,FString(),Smoky);
		}
		void Lamp(FVector2D At,float Size,int32 State) // 0 good, 1 waits, 2 stands
		{
			using namespace GXC;
			if (UTexture2D* T1=Pictured(State==2?"LedgerLampRed":State?"LedgerLampAmber":"LedgerLampGreen")) H.DrawTexture(T1,(At.X-Size/2)*K,(At.Y-Size/2)*K,Size*K,Size*K,0,0,1,1);
			else {P.Pen.Disc(At,Size*.28,State==2?Red:State?Copper:Green);P.Pen.Flush();}
		}
		// A dial with its needle from -135 to +135 degrees, and a number under the hub.
		void Dial(FVector2D At,float Size,FName Face,double Part,const FString& Says,bool bBad)
		{
			using namespace GXC;
			const FLinearColor Its=bBad?Red:Copper; // the needle is red where the dial is
			if (UTexture2D* T1=Pictured(Face)) H.DrawTexture(T1,(At.X-Size/2)*K,(At.Y-Size/2)*K,Size*K,Size*K,0,0,1,1);
			else P.Pen.Arc(At,Size*.42,Size*.46,.75*PI,2.25*PI,Dim);
			const double A=(-.75+1.5*FMath::Clamp(Part,0.,1.))*PI;
			const FVector2D Way(FMath::Sin(A),-FMath::Cos(A));
			P.Pen.Line(At-Way*Size*.08,At+Way*Size*.32,3.4,Its,Its);P.Pen.Disc(At,Size*.05,Hex(0x46545A));P.Pen.Disc(At,Size*.022,Hex(0x1A2124));P.Pen.Flush();
			P.Write(Says,At.X,At.Y+Size*.235,Size*(Says.Len()>4?.13f:.17f),bBad?Red:Text,Bold,1);
		}
		void Bar(double X,double Y,double Wide,double High,double Part,const FLinearColor& V) {P.Box(X,Y,Wide,High,GXC::Dim);P.Box(X,Y,Wide*FMath::Clamp(Part,0.,1.),High,V);}
		// A tile: the picture, how far it is, and a line that fills.
		void Tile(const FBox2D& B,FName Item,int32 Have,int32 Need,const FString& Called,const FString& Says)
		{
			using namespace GXC;
			const bool bDone=Have>=Need;
			Card(B,Over(B,Called,Says,bDone?Green:Smoky));
			Show(Item,B.GetCenter().X,B.Min.Y+44,70,B.GetSize().X-16,72);
			if (bDone)
			{
				const FVector2D At(B.GetCenter().X,B.Max.Y-23);
				P.Pen.Line(At+FVector2D(-9,0),At+FVector2D(-3,6),3,Green,Green);P.Pen.Line(At+FVector2D(-3,6),At+FVector2D(9,-7),3,Green,Green);P.Pen.Flush();
			}
			else P.Write(FString::Printf(TEXT("%d/%d"),Have,Need),B.GetCenter().X,B.Max.Y-23,20,Have?Copper:Text,Bold,1);
			if (Have) Bar(B.Min.X+8,B.Max.Y-10,B.GetSize().X-16,3,double(Have)/Need,bDone?Green:Copper);
		}
		// The name, the ages as a road, and how to leave.
		void Road()
		{
			using namespace GXC;
			const float Named=P.Write(GX("Zavod","Factory","Fabrika"),X0,T+53,46,Text,TEXT("Bold"));
			const int32 Ages=UGenesisSave::LastEra+1;
			for (int32 E=0;E<Ages;E++)
			{
				const FBox2D B=Place(X0+Named+30+46*E,T+38,42,28);
				P.Box(B.Min.X,T+51,42,6,E<S->Era?FGXPen::Faint(Copper,.55f):E==S->Era?Copper:Dim);
				if (E>S->Era||!Home.Eras().IsValidIndex(E)) continue;
				const float From=S->EraAt[E],To=S->EraAt[E+1]>0?S->EraAt[E+1]:S->Time;
				const bool bKnown=!(E&&From<=0)&&!(E<S->Era&&S->EraAt[E+1]<=0); // not all were written down at the time
				Over(B,Tr(Home.Eras()[E].Az,Home.Eras()[E].En,Home.Eras()[E].Turk),bKnown?FString::Printf(TEXT("%.0f %s"),(To-From)/60,*GX("dəqiqə","minutes","dakika")):FString(),Smoky);
			}
			float X=S1-P.Cap(TEXT("Esc"),S1,T+53,true,28)-8;X-=P.Cap(WWKeySays("Ledger"),X,T+53,true,28)+30;
			// The one sentence of the window: the first trouble there is.
			if (const auto* Bad=Sorts.FindByPredicate([](const FGXSort& V){return !V.Says.IsEmpty();}))
			{
				const float From=X0+Named+30+46*Ages+34;
				Lamp(FVector2D(From+6,T+53),34,Bad->Busy?1:2);
				Icon(H,Bad->Kind,From+50,T+53,46,K);
				P.Squeeze(Bad->Says,From+84,T+54,20,X-From-84,Copper);
			}
		}
		// The power: what is made and used, and how it was in the last minute.
		void Power()
		{
			using namespace GXC;
			const FBox2D B=Place(X0,Top,GXLedgerMain-424,High0);
			const bool bShort=Demand>Supply+.5f;
			FString Says=FString::Printf(TEXT("%s %.0f kW, %s %.0f kW"),*GX("işlənir","used","harcanan"),Demand,*GX("istehsal","made","üretim"),Supply);
			if (AtMost>Demand+.5f) Says+=FString::Printf(TEXT(". %s %.0f kW"),*GX("Hamısı işləsə","With every machine at work","Hepsi çalışırsa"),AtMost);
			if (Supply>Firm) Says+=FString::Printf(TEXT(". %s %.0f kW"),*GX("Külək dayansa, qalan","Without wind","Rüzgâr durursa kalan"),Firm);
			Card(B,Over(B,GX("Elektrik","Power","Elektrik"),Says,bShort?Red:Smoky),bShort);
			const float A=X0+190,Z=B.Max.X-24,Base0=B.Max.Y-24;
			Dial(FVector2D(X0+94,Top+High0/2),160,"LedgerDialLoad",Supply>0?Demand/Supply/1.5:bShort?1:0,FString(),bShort);
			{
				const FVector2D At(X0+94,Top+High0/2+38); // a bolt under the hub
				const FLinearColor Tint=bShort?Red:Supply>0?Copper:Smoky;
				P.Pen.Tri(At+FVector2D(3,-14),At+FVector2D(-8,3),At+FVector2D(2,3),Tint,Tint,Tint);P.Pen.Tri(At+FVector2D(-3,14),At+FVector2D(8,-3),At+FVector2D(-2,-3),Tint,Tint,Tint);P.Pen.Flush();
			}
			float X=Z-P.Write(FString::Printf(TEXT("/ %.0f kW"),Supply),Z,Top+42,24,Smoky,Bold,2)-8;
			X-=P.Write(FString::Printf(TEXT("%.0f"),Demand),X,Top+38,44,bShort?Red:Supply>0?Copper:Smoky,Bold,2)+36;
			if (Cells)
			{
				const float Full=FMath::Clamp(Stored/(Cells*UGenesisSave::BatterySize),0.f,1.f);
				const FBox2D Cell=Place(X-64,Top+28,58,24);
				P.Rim(Cell,2,Smoky);P.Box(Cell.Max.X,Top+35,4,10,Smoky);P.Box(Cell.Min.X+4,Top+32,50*Full,16,Full<.15f?Red:Green);
				Over(Place(X-70,Top+18,76,44),GX("Batareya","Battery","Batarya"),FString::Printf(TEXT("%.0f %%"),100*Full),Full<.15f?Red:Green);
			}
			// Used is the filled part, made the light line over it.
			P.Box(A,Base0,Z-A,1,Dim);
			if (Newest<2) {Newest=60;for (auto& One:Past) One=FVector2f(Demand,Supply);} // no minute behind it yet: as it stands now
			float Most=10;
			for (const auto& One:Past) Most=FMath::Max3(Most,One.X,One.Y);
			auto At=[&](int32 I,float V){return FVector2D(A+(Z-A)*I/59.,Base0-(High0-98)*V/Most);};
			for (int32 I=61-Newest;I<60;I++)
			{
				const FLinearColor Tint=Past[I].X>Past[I].Y+.5f?Red:Copper;
				P.Pen.Quad(At(I-1,Past[I-1].X),At(I,Past[I].X),At(I,0),At(I-1,0),FGXPen::Faint(Tint,.45f),FGXPen::Faint(Tint,.08f));
				P.Pen.Line(At(I-1,Past[I-1].X),At(I,Past[I].X),2.6,Tint,Tint);
			}
			for (int32 I=61-Newest;I<60;I++) P.Pen.Line(At(I-1,Past[I-1].Y),At(I,Past[I].Y),2.2,Text,Text);
			P.Pen.Flush();
		}
		// The machines, the air: a dial each. They stand apart from the power, because their green is on the other side.
		void Dials()
		{
			using namespace GXC;
			for (int32 I=0;I<2;I++)
			{
				const FBox2D B=Place(X0+GXLedgerMain-400+204*I,Top,196,High0);
				const FString Called=I?GX("Vadinin havası","The valley's air","Vadinin havası"):GX("Maşınlar","Machines","Makineler");
				Card(B,Over(B,Called,I?FString::Printf(TEXT("%+.1f / %s"),S->AirRate,*GX("dəq","min","dk"))+(S->AirRate<0?GX(". Filtr tüstünü saxlayır",". A filter holds the smoke back",". Filtre dumanı tutar"):FString()):FString::Printf(TEXT("%d / %d %s"),Busy,All,*GX("işləyir","working","çalışıyor")),I&&S->AirRate<0?Red:Smoky));
				const double Part=I?S->Air/100.:All?double(Busy)/All:0;
				Dial(B.GetCenter()+FVector2D(6,2),160,"LedgerDialPart",Part,I?FString::Printf(TEXT("%.0f"),S->Air):FString::Printf(TEXT("%d/%d"),Busy,All),Part<1/3.&&(I||All));
				if (Pictured("LedgerSignGear")) Icon(H,I?"LedgerSignLeaf":"LedgerSignGear",B.Min.X+26,B.Min.Y+26,30,K);
				if (I&&FMath::Abs(S->AirRate)>=.05f) P.Arrow(FVector2D(B.Max.X-22,B.Min.Y+24),S->AirRate<0?1:3,7,S->AirRate<0?Red:Green);
			}
		}
		// Made and used a minute: a column is what was made in five seconds, the light line over it what was used.
		void Flow(float Y)
		{
			using namespace GXC;
			for (int32 I=0;I<Many;I++)
			{
				const FName Item=Goods[I];
				const FIntPoint N=Sum[Item];
				const float Made=N.X/Minutes,Used=N.Y/Minutes,Left=Made-Used;
				const int32 Row=I/Across,Here=bSmall?Across:FMath::Min(Across,Many-Row*Across),Class1=Rank(Item); // the last row fills the width as well
				const float Wide1=(GXLedgerMain-Gap*(Here-1))/Here,High=Row<Full0?High1:High1*2/3;
				const FBox2D B=Place(X0+(Wide1+Gap)*(I%Across),Y+(High1+Gap)*FMath::Min(Row,Full0)+(High1*2/3+Gap)*FMath::Max(0,Row-Full0),Wide1,High);
				const FLinearColor Tint=Class1==0?Red:Class1==1?Green:FMath::Abs(Left)<.5f?Smoky:Hex(0x8FA89E);
				const bool bOver=Over(B,Name(Item),FString::Printf(TEXT("%s %.0f, %s %.0f"),*GX("dəqiqədə hazır","made a minute","dakikada yapılan"),Made,*GX("sərf","used","harcanan"),Used),Tint);
				if (bSmall&&Class1==2&&!bOver) P.Box(B,FLinearColor(1,1,1,.025f));
				else Card(B,bOver,Class1==0); // red: it runs out
				const double Mid=B.GetCenter().Y,Rand=B.Max.X-20;
				const float Pic=bSmall?FMath::Min(High-6,52.f):FMath::Min(High-20,112.f);
				Show(Item,B.Min.X+(bSmall?40:10+Pic*.6f),Mid,Pic,bSmall?64:Pic*1.2f,bSmall?FMath::Min(High-6,54.f):Pic);
				const float Its=P.Write(FMath::Abs(Left)<.5f?FString(TEXT("0")):FString::Printf(TEXT("%+.0f"),Left),Rand,Mid,bSmall?(Class1==2?24:30):44,Tint,Bold,2);
				if (bSmall) continue;
				// A card that is wider than the others keeps columns as wide as theirs.
				int32 Most=1,Known=0;
				for (const auto& Slice:Home.FlowPast) if (const auto* V=Slice.Find(Item)) {Most=FMath::Max3(Most,V->X,V->Y);Known++;}
				const double Line0=B.Min.X+Pic*1.2+34,Slim=(GXLedgerMain-Gap*(FMath::Max(Across,2)-1))/FMath::Max(Across,2),Last=FMath::Min(Rand,B.Min.X+Slim-20)-FMath::Max(Its,84.f)-18,Each=(Last-Line0)/12,Tall=(High-20)*.5,Base0=Mid+Tall/2;
				if (Known<4)
				{
					// Too little is known for columns: one level, and a mark where the need is.
					const double Whole=FMath::Max3(Made,Used,1.f);
					P.Box(Line0,Mid-9,Last-Line0,18,Dim);
					P.Box(Line0,Mid-9,(Last-Line0)*Made/Whole,18,FGXPen::Faint(Copper,.6f));
					if (Used>0) P.Box(Line0+(Last-Line0)*Used/Whole-3,Mid-16,3,32,Text);
					continue;
				}
				P.Box(Line0,Base0,Last-Line0,1,Dim);
				for (int32 J=0;J<Home.FlowPast.Num()&&J<12;J++) if (const auto* V=Home.FlowPast[J].Find(Item))
				{
					const double At=Line0+Each*(12-Home.FlowPast.Num()+J),Wide=Each*.72;
					P.Down(At,At+Wide,Base0-Tall*V->X/Most,Base0,FGXPen::Faint(Copper,.5f),FGXPen::Faint(Copper,.18f));
					if (V->Y) P.Box(At-1.5,Base0-Tall*V->Y/Most-1,Wide+3,2,FGXPen::Faint(Text,.6f));
				}
			}
		}
		// The empty start.
		void FirstLine(float Y)
		{
			using namespace GXC;
			// Nothing runs yet: what a first line is made of, one after the other. The generator is the first the catalogue has.
			FName First[]={NAME_None,"Miner","Chest"};
			int32 Early=MAX_int32;
			for (const auto& One:S->Catalog->Entries) if (One.Power>0&&One.Era<Early) {Early=One.Era;First[0]=One.Item;}
			const float Wide=(GXLedgerMain-2*48)/3;
			for (int32 I=0;I<3;I++)
			{
				const FBox2D B=Place(X0+(Wide+48)*I,Y,Wide,High1);
				Card(B,!First[I].IsNone()&&Over(B,Name(First[I]),FString(),Smoky));
				if (!First[I].IsNone()) Show(First[I],B.GetCenter().X,B.GetCenter().Y,FMath::Min(High1-28,200.f),Wide-24,High1-24);
				if (I) P.Arrow(FVector2D(B.Min.X-24,B.GetCenter().Y),0,10,Copper);
			}
		}
		// The kinds of machines.
		void Works(float Y)
		{
			using namespace GXC;
			const int32 Kinds=FMath::Min(Sorts.Num(),8*KindRows),Beside=Kinds<3?4:FMath::Min(Kinds,8); // one or two do not grow over the whole row
			for (int32 I=0;I<Kinds;I++)
			{
				const auto& One=Sorts[I];
				const float Wide=(GXLedgerMain-(Beside-1)*Gap)/Beside;
				const FBox2D B=Place(X0+(Wide+Gap)*(I%8),Y+(Kind0+Gap)*(I/8),Wide,Kind0);
				const FLinearColor Tint=One.Busy<One.All?Copper:Green;
				Card(B,Over(B,Name(One.Kind),One.Busy==One.All?GX("İşləyir","Working","Çalışıyor"):One.Says.IsEmpty()?GX("Gözləyir","Waiting","Bekliyor"):One.Says,Tint));
				const FString Says=FString::Printf(TEXT("%d/%d"),One.Busy,One.All);
				const int32 Unlit=One.Says.IsEmpty()?1:2;
				if (Wide<180) // narrow: the lamp and the number share the card with the picture
				{
					const float Pic=FMath::Min(Kind0-44,Wide-24);
					Show(One.Kind,B.GetCenter().X,B.Min.Y+10+Pic/2,Pic,Wide-20,Pic);
					Lamp(FVector2D(B.Min.X+24,B.Max.Y-20),32,One.Busy==One.All?0:One.Busy?1:Unlit);
					P.Write(Says,B.Max.X-14,B.Max.Y-20,22,Text,Bold,2);
					continue;
				}
				const float Pic=FMath::Min(Kind0-20,Wide-100),From=B.Min.X+10+Pic+14;
				Show(One.Kind,B.Min.X+10+Pic/2,B.GetCenter().Y,Pic-8,Pic,Kind0-20);
				// A lamp for each machine, as many as there is room for: those that work first.
				const float End=B.Max.X-12;
				const int32 Most=FMath::Max(1,int32((End-From)/32)),Lamps=FMath::Min(One.All,Most*2);
				for (int32 J=0;J<Lamps;J++) Lamp(FVector2D(From+16+32*(J%Most),B.Min.Y+32+32*(J/Most)),36,J<One.Busy?0:Unlit);
				P.Write(Says,B.Max.X-20,B.Max.Y-32,32,Text,Bold,2);
			}
		}
		// At the right: a gift to choose.
		void Choice(float& Y)
		{
			using namespace GXC;
			Sign("LedgerSignGift",GX("Hədiyyə","Gift","Hediye"),S0,Y,Mark);
			Y+=Head/2+5;
			struct FGXBoon {FName Pic;const TCHAR* Says;};
			static const FGXBoon Boons[4][2]={{{"Bag",TEXT("+5")},{"Axe",TEXT("+50 %")}},{{"Miner",TEXT("+20 %")},{"Windmill",TEXT("+25 %")}},{{"Cable",TEXT("-15 %")},{"Fuel",TEXT("-25 %")}},{{"Assembler",TEXT("+20 %")},{"Chest",TEXT("60 m")}}}; // GiftText in a picture and a number
			for (int32 Way=0;Way<2;Way++)
			{
				const auto& Line1=Home.GiftText(Gift,Way);
				const FBox2D B=Place(S0+(GXLedgerSide+Gap)/2*Way,Y,(GXLedgerSide-Gap)/2,76);
				GXLedgerSpots.Add({B,-1,Way});
				const bool bOver=Over(B,Tr(Line1[0],Line1[1],Line1[2]),FString(),Smoky);
				Card(B,bOver);P.Box(B.Min.X+5,B.Min.Y+5,B.GetSize().X-10,66,Glow);
				const auto& Boon=Boons[FMath::Clamp(Gift,0,3)][Way];
				Show(Boon.Pic,B.Min.X+58,B.GetCenter().Y,58,84,58);
				P.Write(Boon.Says,B.Min.X+116,B.GetCenter().Y,36,Copper,Bold);
			}
			Y+=76+28+Head/2-5;
		}
		// The orders, once the road has ended.
		void Wanted(float& Y)
		{
			using namespace GXC;
			Icon(H,Pictured("LedgerSignMoney")?"LedgerSignMoney":"Truck",S0+17,Y,Mark,K);
			Over(Place(S0,Y-18,38,36),GX("Sifarişlər","Orders","Siparişler"),FString(),Smoky);
			P.Write(FString::Printf(TEXT("+%.0f %%"),100*(S->Boost()-1)),S1,Y,24,Green,Bold,2);
			Y+=Head/2+5;
			const float Wide=(GXLedgerSide-2*Gap)/3;
			for (int32 I=0;I<3;I++)
			{
				const FGXGoal Order1=Home.Order(I);
				Tile(Place(S0+(Wide+Gap)*I,Y,Wide,Goal0),Order1.Item,FMath::Min(Home.Filled(I),Order1.Count),Order1.Count,Name(Order1.Item),FString::Printf(TEXT("%s +%.0f %%"),*GX("Maşınlar","Machines","Makineler"),100*(S->Boost()-1)));
			}
			Y+=Goal0+28+Head/2-5;
		}
		// The goals.
		void Aims(float& Y)
		{
			using namespace GXC;
			Sign("LedgerSignFlag",GX("Məqsədlər","Goals","Hedefler"),S0,Y,Mark);
			const FString Room=FString::Printf(TEXT("%d / %d"),Home.PackUsed(),Home.PackRoom());
			const float Its=P.Write(Room,S1,Y,22,Text,Bold,2);
			Icon(H,"Bag",S1-Its-28,Y-1,Mark,K);
			Over(Place(S1-Its-48,Y-18,Its+48,36),GX("Çanta","Pack","Çanta"),GX("Dolu slotlar. Hər məqsəd bir slot əlavə edir","Slots in use. Each goal adds one more","Dolu slotlar. Her hedef bir slot ekler"),Smoky);
			Y+=Head/2+5;
			// One row, or two where the left side makes the window high enough: the last tile leads to the next ones if not all fit.
			const int32 Fit=Inside-SideFixed>=Goal0+Gap?10:5;
			const bool bAll=Goals.Num()<=Fit;
			const int32 Each=bAll?Fit:Fit-1,Turns=FMath::Max(1,(Goals.Num()+Each-1)/Each),From=Each*(GXLedgerTurn%Turns);
			for (int32 I=0;I<Each&&From+I<Goals.Num();I++)
			{
				const auto& G=*Goals[From+I].Of;
				Tile(Place(S0+(Wide5+Gap)*(I%5),Y+(Goal0+Gap)*(I/5),Wide5,Goal0),G.Item,FMath::Min(Home.Reached(G),G.Count),G.Count,Name(G.Item),Tr(G.Az,G.En,G.Turk));
			}
			if (!bAll)
			{
				const FBox2D B=Place(S0+(Wide5+Gap)*4,Y+(Goal0+Gap)*(Fit/5-1),Wide5,Goal0);
				GXLedgerSpots.Add({B,-1,2});
				const bool bOver=B.IsInside(Mouse);
				Card(B,bOver);
				P.Write(FString::Printf(TEXT("+%d"),Goals.Num()-Each),B.GetCenter().X,B.GetCenter().Y-12,30,bOver?Copper:Text,Bold,1);
				P.Arrow(FVector2D(B.GetCenter().X,B.GetCenter().Y+22),0,8,bOver?Copper:Smoky);
			}
			Y+=(Goal0+Gap)*FMath::Max(1,(FMath::Min(Fit,Goals.Num())+4)/5)-Gap+28;
		}
		// The messages: the radio, the notes. Those not heard yet are dark.
		void Letters(float& Y)
		{
			using namespace GXC;
			int32 Heard[2]={0,0};
			for (int32 I=0;I+1<Home.TaleList().Num();I++) Heard[I>=Home.RadioTales]+=Home.Told(I);
			for (int32 Side=0;Side<2;Side++)
			{
				// The sign stands before its row.
				const FName Pic=Side?"LedgerSignNote":"LedgerSignRadio";
				Icon(H,Pictured(Pic)?Pic:Side?FName("Note"):FName("Receiver"),S0+17,Y+Tape/2,Mark,K);
				Over(Place(S0,Y,38,Tape),Side?GX("Qeydlər","Notes","Notlar"):GX("Radio","Radio","Radyo"),FString::Printf(TEXT("%d / %d"),Heard[Side],Side?Home.TaleList().Num()-1-Home.RadioTales:Home.RadioTales),Smoky);
				const float Lead=50,Wide=(GXLedgerSide-Lead-6*(Home.RadioTales-1))/Home.RadioTales;
				for (int32 I=Side?Home.RadioTales:0;I<(Side?Home.TaleList().Num()-1:Home.RadioTales);I++)
				{
					const int32 N=I-(Side?Home.RadioTales:0);
					const FBox2D B=Place(S0+Lead+(Wide+6)*N,Y,Wide,Tape);
					if (!Home.Told(I)) {if (!Plate("LedgerTile",B,10,10,.4f)) P.Box(B,Hair);continue;}
					GXLedgerSpots.Add({B,I,0});
					const auto& Tale=Home.TaleList()[Home.TaleOf(I)];
					const bool bOn=Home.Voice>0&&Home.Speech==Home.TaleOf(I),bOver=Over(B,Tr(Tale.Name[1],Tale.Name[0],Tale.Name[2]),FString(),Smoky);
					Card(B,bOver);if (bOn) P.Box(B.Min.X+4,B.Min.Y+4,Wide-8,Tape-8,Copper);
					const FVector2D Mid=B.GetCenter();
					if (bOn) for (int32 J=0;J<3;J++) P.Box(Mid.X-8+6*J,Mid.Y+8-(J==1?16:10),4,J==1?16:10,OnEmber); // it sounds
					else if (bOver) {P.Pen.Tri(Mid+FVector2D(-6,-8),Mid+FVector2D(9,0),Mid+FVector2D(-6,8),Copper,Copper,Copper);P.Pen.Flush();}
					else P.Write(FString::FromInt(N+1),Mid.X,Mid.Y,20,Text,Bold,1);
				}
				Y+=Tape+10;
			}
		}
		// What lies under the mouse.
		void Tip()
		{
			using namespace GXC;
			const auto Said=P.Lines(TipSays,18,380);
			float Wide=P.Long(TipName,22,Bold);
			for (const FString& One:Said) Wide=FMath::Max(Wide,P.Long(One,18));
			const float High=48+24*Said.Num()+(Said.Num()?4:0);
			// Over what it tells of, or beside it where there is no room above: never on it.
			const bool bAbove=TipAt.Min.Y-12-High>=8,bRight=TipAt.Max.X+12+Wide+36<=W-8;
			const FBox2D B=bAbove?Place(FMath::Clamp(TipAt.Min.X,8.,FMath::Max(8.,double(W-Wide-44))),TipAt.Min.Y-12-High,Wide+36,High):Place(bRight?TipAt.Max.X+12:TipAt.Min.X-48-Wide,FMath::Min(TipAt.Min.Y,double(1072-High)),Wide+36,High);
			P.Box(B,Hex(0x05090B,.98f));P.Rim(B,1,Hex(0x3A484C));P.Box(B.Min.X,B.Min.Y,3,High,Copper);
			P.Write(TipName,B.Min.X+18,B.Min.Y+25,22,Text,Bold);
			for (int32 N=0;N<Said.Num();N++) P.Write(Said[N],B.Min.X+18,B.Min.Y+54+24*N,18,TipTint);
		}
		void Draw()
		{
			using namespace GXC;
			GXLedgerAll=Place(L,T,GXLedgerW,GXLedgerH);
			P.Box(0,0,W,1080,Hex(0x061015,.6f));
			if (!Plate("LedgerWindow",GXLedgerAll,40,112)) {P.Box(GXLedgerAll,Hex(0x0B1114,.975f));P.Box(L+40,T+93,GXLedgerW-80,4,Copper);}
			Road();Power();Dials();
			float Y=Top+High0+Gap;
			Flow(Y);
			if (!Many) FirstLine(Y);
			Y+=High1*Units+Gap*Rows;
			Works(Y);
			Y=Top+Head/2-5;
			if (Gift>=0) Choice(Y);
			if (bOrders) Wanted(Y);
			Aims(Y);Letters(Y);
			if (!TipName.IsEmpty()) Tip();
		}
	};
}
void UGenesisSession::DrawLedger(AWWHUD& H,float W,float K)
{
	GXLedgerSpots.Reset();
	FGXSheet(*this,H,W,K).Draw();
}
void UGenesisSession::LedgerClick(float X,float Y,float W)
{
	const FVector2D At(X,Y);
	if (!GXLedgerAll.IsInside(At)) {Command(22);return;}
	for (const auto& One:GXLedgerSpots)
	{
		if (!One.Where.IsInside(At)) continue;
		if (One.Tale>=0) Speak(One.Tale);
		else if (One.Way==2) {GXLedgerTurn++;C->Sound(C->UiSelect,.35f);}
		else if (S->OpenGift()>=0) TakeGift(One.Way);
		return;
	}
}
#undef GX

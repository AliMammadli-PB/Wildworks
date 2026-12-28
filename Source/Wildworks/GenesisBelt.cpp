// What runs between machines, and the decks they stand on: belts and pipes that bend from port to port and climb by a lift,
// wires that hang, the things that ride, and raised platforms with their columns. The rules of it are in GenesisWorld.cpp.
#include "GenesisSession.h"
#include "WWDiary.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "WWResourceNode.h"
#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/SplineMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "LandscapeProxy.h"
#include "Materials/MaterialInstanceDynamic.h"

static constexpr double GXCell=800, GXSlab=50, GXRise=400; // a platform's side and thickness, and how high a ramp climbs
static bool GXDeck(FName K){return K=="Platform"||K=="Ramp";}

// ---- ports
static bool GXOtherSide(FName K) {return K=="Windmill"||UGenesisSave::Packs(K)>0;} // their own cable comes out on the right (Art/blender/yard.py, cells.py)
static bool GXOldCell(const FGXUnit& U) {return !U.Big&&(U.Kind=="Battery"||U.Kind=="BatteryS");} // drawn as the battery of the house (Model)
float UGenesisSession::PlugYaw(const FGXUnit& U) {if (U.Kind=="BatteryH"||GXOldCell(U)) return U.Yaw;const auto* L=U.Big?Large(U.Kind):nullptr;return U.Yaw+((L?L->Sock.Y<0:GXOtherSide(U.Kind))?-90:90);}
FVector UGenesisSession::Socket(const FGXUnit& U) const
{
	const FRotator Face(0,U.Yaw,0);
	if (U.Kind=="Lamp") return U.Pos+Face.RotateVector(FVector(10,0,131)); // the iron box on its post
	if (U.Kind=="OldBox") return U.Pos+Face.RotateVector(FVector(0,0,110));
	if (U.Kind=="Radio") return U.Pos+Face.RotateVector(FVector(-6,0,14)); // at the back of the case
	if (U.Kind=="Reader") return U.Pos+Face.RotateVector(FVector(-15,12.8,6.9)); // its cable goes in low at the back
	if (U.Kind=="Antenna") return U.Pos+Face.RotateVector(FVector(-55,-24.5,3)); // the end of its cable, by the stones
	if (UGenesisSave::Relay(U.Kind)&&!(U.Big&&U.Kind=="Booster")) return U.Pos+Face.RotateVector(FVector(-50,57,82)); // on a corner: belts pass at the sides
	if (U.Kind=="TruckStop") return U.Pos+Face.RotateVector(FVector(-197,16,112)); // on the post at its back
	if (U.Kind=="CableTower") return U.Pos+Face.RotateVector(FVector(-114,118,112)); // on a leg
	if (U.Kind=="Burner"&&Models.FindRef("BurnerWheel")) return U.Pos+Face.RotateVector(FVector(-97,104,112)); // on the post at its corner
	if (U.Kind=="Greenhouse") return U.Pos+Face.RotateVector(FVector(300,208,112));
	if (U.Kind=="Solar") return U.Pos+Face.RotateVector(FVector(-46,0,122)); // on the back of its post (Art/blender/solar.py)
	if (U.Big&&U.Kind=="Miner") return U.Pos+Face.RotateVector(FVector(-62,124,112)); // on its own post by the cabinet
	if (const auto* L=U.Big?Large(U.Kind):nullptr) return U.Pos+Face.RotateVector(L->Sock);
	if (GXOldCell(U)) return U.Pos+Face.RotateVector(Large("BatteryH")->Sock);
	const double Z=U.Kind=="Pole"?742:U.Kind=="Tower"?TowerWire:U.Kind=="Socket"?0:U.Kind=="Switch"?118:112;
	const double Y=UGenesisSave::Grid(U.Kind)&&!UGenesisSave::Packs(U.Kind)?0:GXOtherSide(U.Kind)?-67:67; // poles hold a wire at the top; a machine has its socket on its left side
	return U.Pos+Face.RotateVector(FVector(U.Kind=="Socket"?5:0,Y,Z));
}
// Where a wire hangs at U. On the large machines a conduit leads from the socket up the wall to an insulator over the roof (Art/blender/heads.py),
// so that no wire runs through the machine it feeds.
FVector UGenesisSession::Hook(const FGXUnit& U) const
{
	static const TPair<FName,FVector> Heads[]={
		{"FuelGen",FVector(399,79,524)},{"CoalGen",FVector(-159,20,771)},{"Fusion",FVector(188,120,636)},{"Bio",FVector(63,-41,586)},
		{"Press",FVector(-64,-138,476)},{"Smelter",FVector(157,-120,376)},{"Assembler",FVector(-149,160,398)},{"Miner",FVector(-62,43,726)},
		{"Synth",FVector(111,-168,456)},{"Server",FVector(96,-133,386)},{"OilRig",FVector(-212,-64,406)},{"Pump",FVector(127,104,356)},{"Refinery",FVector(-6,-176,716)},{"Windmill",FVector(-124,-10,356)},{"Battery",FVector(94,-46,422)},{"BatteryS",FVector(196,-74,458)},{"BatteryH",FVector(-22,-32,196)},{"Booster",FVector(122,-134,426)},{"Forester",FVector(-132,118,446)},{"DronePort",FVector(138,-142,466)}};
	if (U.Kind=="Burner"&&Models.FindRef("BurnerWheel")) return U.Pos+FRotator(0,U.Yaw,0).RotateVector(FVector(-97,82,252));
	if (U.Big) for (const auto& One:Heads) if (One.Key==U.Kind) return U.Pos+FRotator(0,U.Yaw,0).RotateVector(One.Value);
	return Socket(U);
}
// Where a belt or pipe leaves (Out) or enters U, and Way: the direction things move there. A splitter gives to three
// sides, a merger takes from three; a machine that takes several parts takes them side by side.
FVector UGenesisSession::Gate(const FGXUnit& U,bool Out,int32 N,FVector& Way) const
{
	const FRotator R(0,U.Yaw,0);
	FVector At(Out?68:-68,0,62), Dir(1,0,0);
	if (N>0)
	{
		const double Side=N==1?1:-1;
		if (Out||U.Kind=="Merger"){At=FVector(0,Side*68,62);Dir=FVector(0,Out?Side:-Side,0);}
		else At.Y=Side*64;
	}
	if (U.Kind=="FuelGen"&&!Out&&N==0) At.Y=44; // its filler pipe
	if (U.Kind=="Greenhouse") {At=Out?FVector(318,0,60):FVector(312,-125,60);Dir=FVector(Out?1:-1,0,0);} // the door is at the other end
	if (U.Big&&U.Kind=="Miner") At.X=Out?150:-150; // under the hood of its crusher
	if (const auto* L=U.Big?Large(U.Kind):nullptr)
	{
		if (N>0&&(Out||U.Kind=="Merger")) At.Y=(N==1?1:-1)*L->Flank;
		else {At.X=Out?L->Mouth:-L->Mouth;if (!Out&&N>=0&&N<3) At.Y=L->In[N];}
		if (!Out&&N>0&&U.Kind=="Refinery") {At.X=L->Mouth;Dir=FVector(-1,0,0);} // its belts come in beside its way out
	}
	if (U.Kind=="Container") At.X=Out?210:-210;
	if (UGenesisSave::Loose(U.Kind)) At.X=0; // the belt ends over the post itself
	if (U.Kind=="CableTower") At.X=Out?122:-134; // between its legs
	if (U.Kind=="TruckStop") {At=FVector(-206,Out?-225:N==0?75:N==1?225:-75,62);Dir=FVector(Out?-1:1,0,0);} // all at its back: the truck stands before it
	Way=R.RotateVector(Dir);
	return U.Pos+R.RotateVector(At);
}
TArray<int32,TInlineAllocator<3>> UGenesisSession::Doors(const FGXUnit& U,bool Out,bool Pipe) const
{
	if (U.Kind=="Container"||UGenesisSave::Loose(U.Kind)||(U.Big&&U.Kind=="DronePort")) return {0}; // in at one end, out at the other
	const bool Wide=U.Kind=="Tank"||(Out?U.Kind=="Splitter"||U.Kind=="Sorter":U.Kind=="Merger"||U.Kind=="Smelter"||U.Kind=="Assembler"||U.Kind=="Synth"||UGenesisSave::Store(U.Kind));
	if (Wide) return {0,1,2};
	if (!Out&&UGenesisSave::Smoky(U.Kind))
	{
		// A plant has its hatch in the middle, a pipe for water beside it, and a third door for filters. A belt leaves the middle to
		// the pipe where the machine lives on a liquid.
		const auto* R=S->Recipe(U);
		if (Pipe) return {U.Kind=="CoalGen"?1:0};
		if (U.Kind=="CoalGen"||(R&&!R->Feed.IsEmpty()&&!UGenesisSave::Liquid(R->Feed[0].Item))) {if (U.Big&&U.Kind=="Refinery") return {1,2};return {0,2};}
		return {2};
	}
	return {0};
}
// The gate that was asked for, where it is one of U's and free; else the first free one.
int32 UGenesisSession::FreeGate(const FGXUnit& U,bool Out,bool Pipe,int32 Want) const
{
	auto Ways=Doors(U,Out,Pipe);
	if (Ways.Contains(Want)) Ways.Insert(Want,0);
	for (int32 I:Ways)
		if (!S->Links.ContainsByPredicate([&](const FGXLink& L){return UGenesisSave::Laid(L.Kind)&&(Out?L.From==U.Id&&L.Out==I:L.To==U.Id&&L.In==I);})) return I;
	return -1;
}
// ---- the way between two ports
namespace
{
	struct FSpan{FVector P0,T0,P1,T1;bool Lift=false,Post=false;double Pull=0;bool Round=false;}; // Pull: how far its ends hold their way; 0: by the distance. Round: part of a circle
	using FSpans=TArray<FSpan,TInlineAllocator<8>>;
	double Bend(const FSpan& G){return G.Pull>0?G.Pull:FMath::Clamp(FVector::Dist(G.P0,G.P1),60.,520.);}
	FVector On(const FSpan& G,double T){const double B=Bend(G);return FMath::CubicInterp(G.P0,G.T0*B,G.P1,G.T1*B,T);}
	FVector Along(const FSpan& G,double T){const double B=Bend(G);return FMath::CubicInterpDerivative(G.P0,G.T0*B,G.P1,G.T1*B,T);}
	constexpr double BeltClimb=.45; // what a belt climbs by itself, on the whole; in the middle of the slope it is half as steep again

	// Straight lengths from P to Q that leave P along H and come to Q along G, each turned from the one before by an eighth or a quarter of a circle where
	// the two ends allow it, with room for bends of radius R. Of all ways the shortest, and of two alike the one that turns less.
	bool GXCorners(FVector2D P,FVector2D H,FVector2D Q,FVector2D G,double R,bool bSquare,TArray<FVector2D>& Out)
	{
		const FVector2D D=Q-P;
		auto Cross=[](FVector2D A,FVector2D B){return A.X*B.Y-A.Y*B.X;};
		auto Angle=[&](FVector2D A,FVector2D B){return FMath::Atan2(FMath::Abs(Cross(A,B)),A|B);};
		auto Room=[&](FVector2D A,FVector2D B){return R*FMath::Tan(Angle(A,B)/2);};
		double Least=1e18;
		auto Try=[&](std::initializer_list<FVector2D> Ways,std::initializer_list<double> Longs)
		{
			const FVector2D* W=Ways.begin();const double* L=Longs.begin();
			const int32 N=int32(Ways.size());
			double Cost=0;
			for (int32 I=0;I<N;I++)
			{
				if (I>0&&Angle(W[I-1],W[I])>PI*.56) return;
				if (L[I]<(I>0?Room(W[I-1],W[I]):0)+(I+1<N?Room(W[I],W[I+1]):0)-.05) return;
				Cost+=L[I]+(I>0?20+120*Angle(W[I-1],W[I]):0);
			}
			if (Cost>=Least-.01) return;
			Least=Cost;Out.Reset();
			FVector2D At=P;
			for (int32 I=0;I+1<N;I++) Out.Add(At+=W[I]*L[I]);
		};
		// How far along A and along B, to have gone V.
		auto Split=[&](FVector2D V,FVector2D A,FVector2D B,double& X,double& Y){const double C=Cross(A,B);if (FMath::Abs(C)<.05) return false;X=Cross(V,B)/C;Y=Cross(A,V)/C;return true;};
		if ((H|G)>.99999&&FMath::Abs(Cross(H,D))<.6&&(H|D)>0) {Out.Reset();return true;}
		double X,Y;
		if (Split(D,H,G,X,Y)) Try({H,G},{X,Y});
		TArray<FVector2D,TInlineAllocator<16>> Mid;
		for (const FVector2D& From:{H,G}) for (int32 I=1;I<8;I++) if (!bSquare||I%2==0) {const FVector2D V=From.GetRotated(45*I);if (!Mid.ContainsByPredicate([&](FVector2D U){return (U|V)>.9999;})) Mid.Add(V);}
		for (const FVector2D& M:Mid)
		{
			const double A0=Room(H,M),B0=Room(M,G);
			if (Split(D-H*A0,M,G,X,Y)) Try({H,M,G},{A0,X,Y});
			if (Split(D-G*B0,H,M,X,Y)) Try({H,M,G},{X,Y,B0});
			if ((H|G)>.999&&Split(D,M,H,X,Y)) {Least+=1;Try({H,M,G},{Y/2,X,Y/2});if (Least<1e17) Least-=1;} // side by side: the step in the middle, if there is nothing against it
		}
		if (Least<1e17) return true;
		for (const FVector2D& M:Mid) for (const FVector2D& V:Mid)
			for (double Far:{0.,60.,200.})
			{
				const double A0=Room(H,M)+Far,B0=Room(V,G);
				if (Split(D-H*A0-G*B0,M,V,X,Y)) Try({H,M,V,G},{A0,X,Y,B0});
				if (Split(D-H*Room(H,M)-G*(B0+Far),M,V,X,Y)) Try({H,M,V,G},{Room(H,M),X,Y,B0+Far});
			}
		if (Least<1e17) return true;
		// The far end lies behind and looks the same way: out, back past the near one, and round again.
		for (const FVector2D& M:Mid) for (const FVector2D& V:Mid) for (const FVector2D& Back:{H*-1.,G*-1.})
		{
			const double A0=Room(H,M),B0=Room(V,G),First=A0+Room(M,Back),Last=Room(Back,V)+B0;
			if (Split(D-H*A0-M*First-G*B0,Back,V,X,Y)) Try({H,M,Back,V,G},{A0,First,X,Y,B0});
			if (Split(D-H*A0-V*Last-G*B0,M,Back,X,Y)) Try({H,M,Back,V,G},{A0,X,Y,Last,B0});
		}
		return Least<1e17;
	}
	// The same as spans. It climbs only where it is straight: on the longest length if that is enough, else on all of them.
	bool Angled(FVector A,FVector WayA,FVector B,FVector WayB,bool bSquare,FSpans& Out)
	{
		const FVector2D P(A),Q(B),H=FVector2D(WayA).GetSafeNormal(),G=FVector2D(WayB).GetSafeNormal();
		for (const double R:{150.,110.,75.})
		{
			TArray<FVector2D> Turns;
			if (!GXCorners(P,H,Q,G,R,bSquare,Turns)) continue;
			TArray<FVector2D> Pts={P};Pts.Append(Turns);Pts.Add(Q);
			const int32 N=Pts.Num()-1;
			TArray<FVector2D> Way;TArray<double> Cut,Long;
			for (int32 I=0;I<N;I++) Way.Add((Pts[I+1]-Pts[I]).GetSafeNormal());
			if (N>1) {Way[0]=H;Way[N-1]=G;}
			auto Turned=[&](int32 I){return FMath::Acos(FMath::Clamp(Way[I]|Way[I+1],-1.,1.));};
			for (int32 I=0;I+1<N;I++) Cut.Add(R*FMath::Tan(Turned(I)/2));
			double All=0;int32 Best=0;
			for (int32 I=0;I<N;I++)
			{
				Long.Add(FMath::Max(0.,FVector2D::Distance(Pts[I],Pts[I+1])-(I>0?Cut[I-1]:0)-(I+1<N?Cut[I]:0)));
				All+=Long[I];
				if (Long[I]>Long[Best]) Best=I;
			}
			const double Up=B.Z-A.Z;
			if (FMath::Abs(Up)>FMath::Max(12.,All*BeltClimb)) return false;
			const bool bOne=FMath::Abs(Up)<=FMath::Max(12.,Long[Best]*BeltClimb);
			double Z=A.Z;
			for (int32 I=0;I<N;I++)
			{
				const FVector W(Way[I],0);
				const FVector2D From=Pts[I]+(I>0?Way[I]*Cut[I-1]:FVector2D::ZeroVector),To=Pts[I+1]-(I+1<N?Way[I]*Cut[I]:FVector2D::ZeroVector);
				const double Next=I+1==N&&!bOne?B.Z:Z+(bOne?(I==Best?Up:0):Up*Long[I]/All);
				if (Long[I]>.5||N==1) Out.Add({FVector(From,Z),W,FVector(To,Next),W,false,false,FMath::Max(1.,Long[I])});
				else if (I==Best) return false;
				Z=Next;
				if (I+1<N) Out.Add({FVector(To,Z),W,FVector(Pts[I+1]+Way[I+1]*Cut[I],Z),FVector(Way[I+1],0),false,false,4*R*FMath::Tan(Turned(I)/4),true});
			}
			return true;
		}
		return false;
	}
	FSpans Leg1(FVector A,FVector WayA,FVector B,FVector WayB,int32 Form=0)
	{
		FSpans Out;
		if (Form>0&&Angled(A,WayA,B,WayB,Form==2,Out)) return Out;
		Out.Reset();
		const double Up=B.Z-A.Z, Flat=FVector::Dist2D(A,B);
		if (FMath::Abs(Up)<=FMath::Max(25.,Flat*BeltClimb)) {Out.Add({A,WayA,B,WayB});return Out;}
		// Too steep: level to the foot of a lift in front of the far port, straight up or down, then in.
		const FVector Top=B-WayB*75, Foot(Top.X,Top.Y,A.Z);
		if (Form<=0||!Angled(A,WayA,Foot,WayB,Form==2,Out)) {Out.Reset();Out.Add({A,WayA,Foot,WayB});}
		Out.Add({Foot,FVector(0,0,FMath::Sign(Up)),Top,FVector(0,0,FMath::Sign(Up)),true});
		Out.Add({Top,WayB,B,WayB});
		return Out;
	}
	// Over every post on the way. Laid before there was a choice: turned there to what comes after as much as to what was before, so that it runs in one bow.
	FSpans Spans(FVector A,FVector WayA,const FGXLay& Lay,FVector B,FVector WayB)
	{
		FSpans Out;
		const auto& Via=Lay.Via;
		FVector From=A,Way=WayA;
		for (int32 I=0;I<Via.Num();I++)
		{
			const FVector Next=I+1<Via.Num()?Via[I+1]:B;
			FVector Turn;
			if (Lay.Turn.IsValidIndex(I)) Turn=FRotator(0,Lay.Turn[I],0).Vector();
			else
			{
				Turn=(Via[I]-From).GetSafeNormal2D()+(Next-Via[I]).GetSafeNormal2D();
				if (Turn.SizeSquared()<.01) Turn=FVector(-(Next-Via[I]).Y,(Next-Via[I]).X,0); // straight back: round it
				Turn=Turn.GetSafeNormal2D();
			}
			Out.Append(Leg1(From,Way,Via[I],Turn,Lay.Form(I)));
			Out.Last().Post=true;
			From=Via[I];Way=Turn;
		}
		Out.Append(Leg1(From,Way,B,WayB,Lay.Form(Via.Num())));
		return Out;
	}
	double Sized(const FSpan& G)
	{
		if (G.Lift) return FVector::Dist(G.P0,G.P1);
		double Size=0;
		for (int32 I=0;I<24;I++) Size+=FVector::Dist(On(G,I/24.),On(G,(I+1)/24.));
		return Size;
	}
	int32 Pieces1(const FSpan& G,double Size) {return FMath::Max(1,FMath::CeilToInt32(Size/(G.Round?80:120)));} // a tight bend needs more of them to look round
	// The smallest circle in it, seen from above.
	double Tightest(const FSpan& G)
	{
		if (G.Lift||G.Round) return 1e9;
		double Least=1e9;
		for (int32 I=1;I<24;I++)
		{
			const FVector2D A(On(G,(I-1)/24.)),B(On(G,I/24.)),D(On(G,(I+1)/24.)),U=B-A,V=D-B;
			const double Turned=FMath::Abs(FMath::Atan2(U.X*V.Y-U.Y*V.X,U|V));
			if (Turned>.02) Least=FMath::Min(Least,(U.Size()+V.Size())/2/Turned);
		}
		return Least;
	}
}
// The way a belt, a pipe or a wire would take, as points: what is shown before it is laid.
TArray<FVector> UGenesisSession::Route(FVector P,FVector WayA,FVector Q,FVector WayB,bool Wire1,const FGXLay& Lay) const
{
	TArray<FVector> Way;
	if (Wire1)
	{
		const double Sag=FMath::Min(FVector::Dist(P,Q)*.05,120.);
		for (int32 I=0;I<=14;I++) {const double T=I/14.;Way.Add(FMath::Lerp(P,Q,T)-FVector(0,0,4*Sag*T*(1-T)));}
		return Way;
	}
	for (const FSpan& G:Spans(P,WayA,Lay,Q,WayB))
		if (G.Lift) {Way.Add(G.P0);Way.Add(G.P1);}
		else for (int32 I=0;I<=14;I++) Way.Add(On(G,I/14.));
	return Way;
}
// How long it is from post to post, and all of it.
TArray<double> UGenesisSession::Lengths(FVector P,FVector WayA,FVector Q,FVector WayB,const FGXLay& Lay) const
{
	TArray<double> Out={0};
	for (const FSpan& G:Spans(P,WayA,Lay,Q,WayB)) {Out.Last()+=Sized(G);if (G.Post) Out.Add(0);}
	return Out;
}
// Where the next post goes and which way the belt runs on it: straight on, or round one bend of 45 or 90 degrees, whichever comes nearest to At.
void UGenesisSession::Snap(FVector P,FVector Way,int32 Form,FVector& At,float& Turn)
{
	const FVector H=Way.GetSafeNormal2D(),Off(At.X-P.X,At.Y-P.Y,0);
	const double Ahead=Off|H,Side=H.X*Off.Y-H.Y*Off.X,Wide=FMath::Abs(Side),Sign=Side<0?-1:1;
	Turn=float(H.Rotation().Yaw);
	if (Form<=0) {if (Off.SizeSquared()>1) Turn=float(Off.Rotation().Yaw);return;}
	const FVector Out(-H.Y*Sign,H.X*Sign,0);
	double Go=FMath::Max(Ahead,60.),Over=0;
	if (Ahead<=0||Wide>=FMath::Max(45.,Ahead*.27))
	{
		if (Form==1&&Ahead-Wide>=63) {Over=Wide;Turn+=float(45*Sign);}
		else {Go=FMath::Max(Ahead,150.);Over=FMath::Max(Wide,150.);Turn+=float(90*Sign);}
	}
	Turn=FRotator::NormalizeAxis(Turn);
	const FVector To=P+H*Go+Out*Over;
	At.X=To.X;At.Y=To.Y;
}
// What speaks against this way, in words; empty: nothing.
FString UGenesisSession::Unfit(FVector P,FVector WayA,FVector Q,FVector WayB,const FGXLay& Lay,int32 From,int32 To,int32* By) const
{
	for (const double Long:Lengths(P,WayA,Q,WayB,Lay)) if (Long>BeltMost+1)
		return Tr(TEXT("Çox uzundur"),TEXT("Too long"),TEXT("Çok uzun"))+FString::Printf(TEXT("   %.0f / %.0f m.   "),FMath::CeilToDouble(Long/100),BeltMost/100)+Tr(TEXT("Araya dirək qoy"),TEXT("Set a post between"),TEXT("Araya direk koy"));
	for (const FSpan& G:Spans(P,WayA,Lay,Q,WayB)) if (Tightest(G)<50)
		return Tr(TEXT("Dönmə çox sıxdır, ən kiçik radius 0,5 m"),TEXT("The turn is too tight, the least radius is 0.5 m"),TEXT("Dönüş çok dar, en küçük yarıçap 0,5 m"));
	if (const FString Met=InTheWay(Route(P,WayA,Q,WayB,false,Lay),From,To,By);!Met.IsEmpty())
		return Tr(TEXT("Yolun üstündədir: "),TEXT("In the way: "),TEXT("Yolun üstünde: "))+Met+Tr(TEXT(". Yolu dirəklərlə ətrafından apar"),TEXT(". Lead it round on posts"),TEXT(". Yolu direklerle çevresinden götür"));
	return FString();
}
// What a belt or a pipe on this way would run through, by name: the ground, a machine, a tree. Empty: it is free. Walls let it through.
FString UGenesisSession::InTheWay(const TArray<FVector>& Way,int32 From,int32 To,int32* By) const
{
	const auto* Isle=AWWIsland::Of(C);
	FCollisionQueryParams Q;Q.AddIgnoredActor(C);SkipUnits(Q);
	double All=0,Gone=0;
	for (int32 I=1;I<Way.Num();I++) All+=FVector::Dist(Way[I-1],Way[I]);
	for (int32 I=1;I<Way.Num();I++)
	{
		const FVector A=Way[I-1],B=Way[I];
		const double Long=FVector::Dist(A,B);
		const int32 Steps=FMath::Max(1,FMath::CeilToInt32(Long/45));
		for (int32 J=1;J<=Steps;J++)
		{
			const FVector P=FMath::Lerp(A,B,double(J)/Steps);
			const double Here1=Gone+Long*J/Steps;
			if (Here1<70||All-Here1<70) continue; // the mouths themselves
			double Floor=0;
			if (Isle&&Isle->Ground(P.X,P.Y,Floor)&&Floor>P.Z+12) return Tr(TEXT("Yer"),TEXT("The ground"),TEXT("Zemin"));
			for (int32 N=0;N<S->Units.Num();N++)
			{
				const auto& U=S->Units[N];
				if (U.Id==From||U.Id==To||FVector::DistSquared(U.Pos,P)>900.*900||!Bodies.IsValidIndex(N)||!Bodies[N].Body.IsValid()) continue;
				if (S->Def(U.Kind)->Power==0&&!UGenesisSave::Crate(U.Kind)&&U.Kind!="Tank"&&U.Kind!="Bench"&&U.Kind!="Kiln") continue;
				if (U.Kind=="Lamp"||U.Kind=="Windmill") continue; // thin at the foot
				const auto* M=Bodies[N].Body->GetStaticMeshComponent();
				if (M->GetStaticMesh()&&M->GetStaticMesh()->GetBoundingBox().ExpandBy(-6).IsInside(M->GetComponentTransform().InverseTransformPosition(P))) {if (By) *By=U.Id;return Name(U.Kind);}
			}
			for (const auto& Site1:S->Sites) // and what is planned will stand there
			{
				const auto& U=Site1.U;
				if (FVector::DistSquared(U.Pos,P)>900.*900||U.Kind=="Lamp"||U.Kind=="Windmill") continue;
				if (S->Def(U.Kind)->Power==0&&!UGenesisSave::Crate(U.Kind)&&U.Kind!="Tank"&&U.Kind!="Bench"&&U.Kind!="Kiln") continue;
				const auto* Mesh=Models.Find(U.Big?Shown(U.Kind):U.Kind);
				if (Mesh&&*Mesh&&(*Mesh)->GetBoundingBox().ExpandBy(-6).IsInside(FRotator(0,U.Yaw,0).UnrotateVector(P-U.Pos))) return Tr(TEXT("Plan: "),TEXT("A plan: "),TEXT("Plan: "))+Name(U.Kind);
			}
		}
		FHitResult Hit;
		if (C->GetWorld()->SweepSingleByChannel(Hit,A,B,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(16),Q))
			if (const auto* Node=Cast<AWWResourceNode>(Hit.GetActor());Node&&!Node->bSpent&&Node->Item=="Wood") return Tr(TEXT("Ağac"),TEXT("A tree"),TEXT("Ağaç"));
		Gone+=Long;
	}
	return FString();
}
// What a cable between two sockets would run through: a hill, or a rock of more than half a metre. Trees and walls let it through. Empty: it is free.
FString UGenesisSession::WireMeets(FVector A,FVector B) const
{
	FCollisionQueryParams Q;Q.AddIgnoredActor(C);SkipUnits(Q);Q.bTraceComplex=true;
	FString Met;
	auto First=[&](FHitResult& H,FVector From,FVector To)
	{
		for (int32 N=0;N<8;N++)
		{
			if (!C->GetWorld()->LineTraceSingleByChannel(H,From,To,ECC_Visibility,Q)) return false;
			const auto* Node=Cast<AWWResourceNode>(H.GetActor());
			const auto* Seen=Cast<UStaticMeshComponent>(H.GetComponent());
			const FString Its=Seen&&Seen->GetStaticMesh()?Seen->GetStaticMesh()->GetName():FString();
			if (Node&&Node->Item!="Wood"&&!Node->bSpent) {Met=Name(Node->Item);return true;}
			if (Cast<ALandscapeProxy>(H.GetActor())) {Met=Tr(TEXT("Yer"),TEXT("The ground"),TEXT("Zemin"));return true;}
			if (!Node&&(Its.Contains(TEXT("Rock"))||Its.Contains(TEXT("Cliff"))||Its.Contains(TEXT("Boulder"))||Its.Contains(TEXT("Stone")))) {Met=Tr(TEXT("Qaya"),TEXT("A rock"),TEXT("Kaya"));return true;}
			if (Seen) Q.AddIgnoredComponent(Seen);else Q.AddIgnoredActor(H.GetActor());
		}
		return false;
	};
	FHitResult In,Out;
	if (!First(In,A,B)||!First(Out,B,A)||FVector::Dist(In.ImpactPoint,Out.ImpactPoint)<50) return FString();
	return Met;
}
// How far a belt runs on behind the edge of a mouth, so that it ends inside the machine and not in front of it.
double UGenesisSession::Tuck(FName K)
{
	return K=="Container"||K=="Miner"||K=="Press"||K=="Smelter"||K=="Assembler"?14:0;
}
static UStaticMeshComponent* GXPiece(AActor* A,UStaticMesh* Mesh,const FTransform& At,bool Shadow=true)
{
	auto* M=NewObject<UStaticMeshComponent>(A);
	M->SetMobility(EComponentMobility::Movable);
	M->SetStaticMesh(Mesh);
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	M->SetGenerateOverlapEvents(false);
	M->SetCastShadow(Shadow);
	M->SetupAttachment(A->GetRootComponent());
	M->SetWorldTransform(At);
	M->RegisterComponent();
	return M;
}
static USplineMeshComponent* GXBend(AActor* A,UStaticMesh* Mesh,FVector P0,FVector T0,FVector P1,FVector T1,double Wide=1)
{
	auto* M=NewObject<USplineMeshComponent>(A);
	M->SetMobility(EComponentMobility::Movable);
	M->SetStaticMesh(Mesh);
	M->SetForwardAxis(ESplineMeshAxis::X,false);
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	M->SetGenerateOverlapEvents(false);
	M->SetupAttachment(A->GetRootComponent());
	M->SetStartScale(FVector2D(Wide),false);M->SetEndScale(FVector2D(Wide),false);
	const FVector O=A->GetActorLocation();
	M->SetStartAndEnd(P0-O,T0,P1-O,T1,true);
	M->RegisterComponent();
	return M;
}
// Up from one pad, over the trees, down on the other. Travel runs there and back.
FVector UGenesisSession::DroneAt(const FGXLink& L,float Travel,float& Heading) const
{
	if (L.Kind=="Ropeway")
	{
		// One cabin goes out and comes back on the same rope; the other hangs from the second one and does the opposite. Its arm is on its left.
		const FVector From=S->Units[L.A].Pos,To=S->Units[L.B].Pos;
		const double All=FMath::Max(1.f,L.Length);
		Heading=(To-From).Rotation().Yaw;
		return RopeAt(From,To,FMath::Clamp((Travel<=All?Travel:2*All-Travel)/All,0.,1.),-170);
	}
	const FVector P=S->Units[L.A].Pos+FVector(0,0,PadOf(S->Units[L.A])),Q=S->Units[L.B].Pos+FVector(0,0,PadOf(S->Units[L.B]));
	const double Far=FMath::Max(1.f,L.Length),Way=Travel<=Far?Travel:2*Far-Travel;
	const double High=FMath::Min(2600.,Far*.5)*FMath::SmoothStep(0.,FMath::Min(1800.,Far*.5),FMath::Min(Way,Far-Way));
	Heading=(Travel<=Far?Q-P:P-Q).Rotation().Yaw;
	return FMath::Lerp(P,Q,FMath::Clamp(Way/Far,0.,1.))+FVector(0,0,High);
}
// Down to what a leg can stand on: the ground or a deck, not a machine it happens to pass over.
double UGenesisSession::Under(FVector P) const
{
	FHitResult H;
	FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(C);
	for (int32 I=0;I<Bodies.Num()&&I<S->Units.Num();I++)
		if (const FName K=S->Units[I].Kind;!GXDeck(K)&&K!="Base"&&K!="Floor")
			for (const auto& A:{Bodies[I].Body,Bodies[I].Part,Bodies[I].Light}) if (A.IsValid()) Q.AddIgnoredActor(A.Get());
	return C->GetWorld()->LineTraceSingleByChannel(H,P,P-FVector(0,0,8000),ECC_WorldStatic,Q)?H.Distance:-1;
}
void UGenesisSession::LegOf(double Down,FName& Best,double& Tall)
{
	Best="BeltLeg";Tall=100;
	for (const auto& [Which,High]:{MakeTuple(FName("BeltLegS"),48.),MakeTuple(FName("BeltLegL"),220.)})
		if (FMath::Abs(FMath::Loge(Down/High))<FMath::Abs(FMath::Loge(Down/Tall))&&Model(Which)) {Best=Which;Tall=High;}
}
// The belt or pipe that a click would lay, piece by piece where SpawnLink will put them, legs too. Its parts are kept and moved.
void UGenesisSession::LayGhost()
{
	auto* A=BeltGhost.Get();
	if (!Led.bOk||!Led.bSure||Led.bWire||!UGenesisSave::Laid(Building)||Led.Line.Num()<2) {if (A) A->SetActorHiddenInGame(true);return;}
	if (!A)
	{
		A=C->GetWorld()->SpawnActor<AStaticMeshActor>(Led.A,FRotator::ZeroRotator);
		A->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
		A->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		BeltGhost=A;BeltGhostKey=0;
	}
	A->SetActorHiddenInGame(false);
	const bool Pipe=Building=="Pipe";
	uint32 Now=Pipe?2:1;
	for (const FVector& P:Led.Line) Now=HashCombine(Now,GetTypeHash(FIntVector(FMath::RoundToInt32(P.X),FMath::RoundToInt32(P.Y),FMath::RoundToInt32(P.Z))));
	const bool bBad=!Led.Met.IsEmpty();
	if (Now==BeltGhostKey&&bBad==bGhostBad) return;
	BeltGhostKey=Now;bGhostBad=bBad;
	A->SetActorLocation(Led.A);
	TArray<USplineMeshComponent*> Bent;
	TArray<UStaticMeshComponent*> Stiff;
	A->ForEachComponent<UStaticMeshComponent>(false,[&](UStaticMeshComponent* M){if (auto* Of=Cast<USplineMeshComponent>(M)) Bent.Add(Of);else if (M!=A->GetStaticMeshComponent()) Stiff.Add(M);});
	int32 Used=0,Set=0;
	bool bNew=false;
	// A part that takes another shape puts its own paint on again: Holo makes the skin of that.
	auto Clad=[&](UStaticMeshComponent* M,UStaticMesh* Mesh,bool bMade){if (bMade||M->GetStaticMesh()!=Mesh) {M->EmptyOverrideMaterials();M->SetStaticMesh(Mesh);bNew=true;}M->SetVisibility(true);};
	auto Piece=[&](FName K,const FTransform& At)
	{
		auto* Mesh=Model(K);
		if (!Mesh) return;
		const bool bMade=!Stiff.IsValidIndex(Set);
		if (bMade) Stiff.Add(GXPiece(A,Mesh,At,false));
		auto* M=Stiff[Set++];
		Clad(M,Mesh,bMade);M->SetWorldTransform(At);
	};
	auto Leg=[&](FVector Top,FRotator Lie)
	{
		const double Down=Under(Top);
		if (Down<=8||Down>=3000) return;
		if (Pipe) {Piece("PipeLeg",FTransform(Lie,Top,FVector(1,1,Down/100+.02)));return;}
		FName Best;double Tall;
		LegOf(Down,Best,Tall);
		const int32 Parts=FMath::Max(1,FMath::RoundToInt32(Down/(Tall*1.15)));
		for (int32 I=0;I<Parts;I++) Piece(Best,FTransform(Lie,Top-FVector(0,0,Down*I/Parts),FVector(1,1,(Down/Parts+1)/Tall)));
	};
	double SinceLeg=0;
	for (const FSpan& G:Spans(Led.A,Led.WayA,Led.Lay,Led.B,Led.WayB))
	{
		if (G.Lift)
		{
			const FVector Low=G.P0.Z<G.P1.Z?G.P0:G.P1;
			const double All=FMath::Abs(G.P1.Z-G.P0.Z)+(Pipe?0:60),Bottom=Low.Z-(Pipe?0:30);
			const int32 Pieces=FMath::Max(1,FMath::RoundToInt32(All/100));
			for (int32 I=0;I<Pieces;I++) Piece(Pipe?"PipeRise":"LiftSeg",FTransform(Led.WayB.Rotation(),FVector(Low.X,Low.Y,Bottom+All*I/Pieces),FVector(1,1,All/Pieces/100)));
			if (!Pipe&&Model("LiftFoot")) Piece("LiftFoot",FTransform(Led.WayB.Rotation(),FVector(Low.X,Low.Y,Bottom)));
			if (!Pipe&&Model("LiftHead")) Piece("LiftHead",FTransform(Led.WayB.Rotation(),FVector(Low.X,Low.Y,Bottom+All)));
			continue;
		}
		const double Size=Sized(G);
		const int32 N=Pieces1(G,Size);
		for (int32 I=0;I<N;I++)
		{
			const double T0=double(I)/N,T1=double(I+1)/N,Mid=(T0+T1)*.5;
			auto* Mesh=Model(Pipe?"PipeSeg":"BeltSeg");
			const bool bMade=!Bent.IsValidIndex(Used);
			if (bMade) Bent.Add(GXBend(A,Mesh,On(G,T0),Along(G,T0)/N,On(G,T1),Along(G,T1)/N));
			auto* M=Bent[Used++];
			Clad(M,Mesh,bMade);
			M->SetStartAndEnd(On(G,T0)-Led.A,Along(G,T0)/N,On(G,T1)-Led.A,Along(G,T1)/N,true);
			if ((SinceLeg+=Size/N)<240||(G.Post&&I+1>=N)) continue;
			SinceLeg=0;
			Leg(On(G,Mid)-FVector(0,0,Pipe?0:14),FRotator(0,Along(G,Mid).Rotation().Yaw,0));
		}
		if (G.Post) {SinceLeg=0;Leg(G.P1-FVector(0,0,Pipe?0:14),FRotator(0,G.T1.Rotation().Yaw,0));}
	}
	if (bBend) {const FVector Way=Led.bOut?Led.WayB:Led.WayA;Leg(BendAt-FVector(0,0,Pipe?0:14),FRotator(0,Way.Rotation().Yaw,0));} // the post this click would set
	for (int32 I=Used;I<Bent.Num();I++) Bent[I]->SetVisibility(false);
	for (int32 I=Set;I<Stiff.Num();I++) Stiff[I]->SetVisibility(false);
	if (bNew) // all of them in their own paint first: the skin is made from its picture
	{
		for (auto* M:Bent) M->EmptyOverrideMaterials();
		for (auto* M:Stiff) M->EmptyOverrideMaterials();
		Holo(A);
	}
	HoloTint(A,bBad?GXC::HoloBad:GXC::HoloFits);
}
// What one stands on: boxes just under the rubber, each as long as the way runs straight, and a column round a lift. Only a body
// meets them: an eye, a builder's ray and whatever asks for the ground go through as before.
static void GXTread(AStaticMeshActor* A,const TArray<FVector>& Path)
{
	for (int32 I=0;I+1<Path.Num();)
	{
		const auto Straight=[&](int32 To){for (int32 K=I+1;K<To;K++) if (FMath::PointDistToSegment(Path[K],Path[I],Path[To])>.6) return false;return true;};
		int32 J=I+1;
		while (J+1<Path.Num()&&Straight(J+1)) J++;
		const FVector P=Path[I],Way=Path[J]-P;
		I=J;
		const double Long=Way.Size();
		if (Long<1) continue;
		const bool bRise=FMath::Abs(Way.Z)>.9*Long;
		auto* B=NewObject<UBoxComponent>(A,MakeUniqueObjectName(A,UBoxComponent::StaticClass(),"BeltMetal")); // a foot sounds on it by its name (AWWCharacter::SurfaceSound)
		B->SetMobility(EComponentMobility::Movable);
		B->InitBoxExtent(bRise?FVector(36,36,Long/2+30):FVector(Long/2+1,31,9));
		B->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		B->SetCollisionObjectType(ECC_WorldDynamic);
		B->SetCollisionResponseToAllChannels(ECR_Ignore);
		B->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
		B->SetGenerateOverlapEvents(false);
		B->CanCharacterStepUpOn=ECB_Yes;
		B->ComponentTags.Add("Belt");
		B->SetupAttachment(A->GetRootComponent());
		const FRotator Lie=bRise?FRotator::ZeroRotator:FRotationMatrix::MakeFromXZ(Way,FVector::UpVector).Rotator();
		B->SetWorldLocationAndRotation(P+Way/2-(bRise?FVector::ZeroVector:Lie.RotateVector(FVector(0,0,9))),Lie);
		B->RegisterComponent();
	}
}
// How far a running belt takes whoever stands on it in Dt: along its way and round its bends, on the side of it they stand on.
FVector UGenesisSession::Carried(const UPrimitiveComponent* Floor,FVector Feet,float Dt) const
{
	if (!Floor||!Floor->ComponentHasTag("Belt")) return FVector::ZeroVector;
	const auto* V=Lines.FindByPredicate([&](const FGXVisual& X){return X.Body.Get()==Floor->GetOwner();});
	if (!V||V->Pace<=0||V->Path.Num()<2) return FVector::ZeroVector;
	const auto& Path=V->Path;
	const auto Way=[&](int32 J){return (Path[J+1]-Path[J]).GetSafeNormal();};
	int32 K=0;
	double Best=1e18;
	FVector At=Path[0];
	for (int32 J=0;J+1<Path.Num();J++)
	{
		const FVector P=FMath::ClosestPointOnSegment(Feet,Path[J],Path[J+1]);
		if (const double D=FVector::DistSquared(P,Feet);D<Best) {Best=D;K=J;At=P;}
	}
	const FVector Was=Way(K);
	if (FMath::Abs(Was.Z)>.9) return FVector::ZeroVector; // on the head of a lift
	FVector To=At;
	double Left=V->Pace*Dt;
	for (;K+2<Path.Num()&&Left>FVector::Dist(To,Path[K+1])&&FMath::Abs(Way(K+1).Z)<=.9;K++) {Left-=FVector::Dist(To,Path[K+1]);To=Path[K+1];}
	const FVector Now=Way(K).IsZero()?Was:Way(K),Off=(Feet-At)*FVector(1,1,0);
	return To+Now*Left-At+FQuat::FindBetweenVectors(Was*FVector(1,1,0),Now*FVector(1,1,0)).RotateVector(Off)-Off;
}
void UGenesisSession::SpawnLink(FGXLink& L)
{
	auto& V=Lines.AddDefaulted_GetRef();
	const auto &U=S->Units[L.A],&W=S->Units[L.B];
	auto* A=C->GetWorld()->SpawnActor<AStaticMeshActor>(U.Pos,FRotator::ZeroRotator);
	A->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
	A->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	V.Body=A;
	if (L.Kind=="Wire")
	{
		// It hangs: the longer the span, the deeper, but never into the ground a pole keeps it from.
		FVector P,Q,Inside[2];
		WireEnds(U,W,P,Q,Inside);
		for (const FVector& From:Inside) if (!From.IsZero()) GXBend(A,Model("WireSeg"),From,FVector(0,0,45),From+FVector(0,0,45),FVector(0,0,45)); // indoors it goes up into the boards
		const double Far=FVector::Dist(P,Q),Sag=FMath::Min(Far*.05,120.);
		L.Length=Far;
		const int32 N=FMath::Clamp(FMath::CeilToInt32(Far/220),2,16);
		const auto At=[&](double T){return FMath::Lerp(P,Q,T)-FVector(0,0,4*Sag*T*(1-T));};
		const auto Way=[&](double T){return ((Q-P)-FVector(0,0,4*Sag*(1-2*T)))/N;};
		for (int32 I=0;I<N;I++) GXBend(A,Model("WireSeg"),At(double(I)/N),Way(double(I)/N),At(double(I+1)/N),Way(double(I+1)/N));
		return;
	}
	if (L.Kind=="Ropeway")
	{
		L.Length=FVector::Dist(U.Pos,W.Pos);
		StringRopes(L,A);
		float Heading=0;
		const FVector At=DroneAt(L,L.Travel,Heading);
		V.Part=Spawn("CableCabin",At,Heading,false);
		V.Light=Spawn("CableCabin",At,Heading+180,false);
		for (const auto& Cabin:{V.Part,V.Light}) if (Cabin.IsValid()) Cabin->GetStaticMeshComponent()->SetCastShadow(true);
		return;
	}
	if (L.Kind=="Air")
	{
		L.Length=FVector::Dist(U.Pos,W.Pos);
		float Heading=0;
		const FVector At=DroneAt(L,L.Travel,Heading);
		const bool bLarge=U.Big&&Model("DroneBig")&&Model("BladesBig");
		const double Arm=bLarge?84:52;
		V.Part=Spawn(bLarge?"DroneBig":"Drone",At,Heading,false);
		V.Part->GetStaticMeshComponent()->SetCastShadow(true);
		for (int32 I=0;I<4;I++) GXPiece(V.Part.Get(),Model(bLarge?"BladesBig":"Blades"),FTransform(FRotator(0,40*I,0),At+FRotator(0,Heading,0).RotateVector(FVector(I&1?Arm:-Arm,I&2?Arm:-Arm,bLarge?54:31))),false);
		return;
	}
	const bool Pipe=L.Kind=="Pipe";
	// The faster belts carry their colour on plates along both sides; a short one has no legs to hang them on.
	UMaterialInstanceDynamic* Badge=nullptr;
	if (L.Kind=="Belt2"||L.Kind=="Belt3")
	{
		Badge=UMaterialInstanceDynamic::Create(LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Signal.M_Signal")),A);
		if (Badge) Badge->SetVectorParameterValue("Color",L.Kind=="Belt2"?FLinearColor(.16f,.03f,.002f):FLinearColor(.002f,.05f,.14f));
	}
	// Legs come in three heights; the nearest is stretched the little that is left, so its feet and bolts keep their shape.
	const auto GXLeg=[&](FVector Top,FRotator Lie,double Down)
	{
		FName Best;double Tall;
		LegOf(Down,Best,Tall);
		// A high one is several, one bolted on the other: one that is drawn out long has long bolts.
		const int32 Parts=FMath::Max(1,FMath::RoundToInt32(Down/(Tall*1.15)));
		for (int32 I=0;I<Parts;I++) GXPiece(A,Model(Best),FTransform(Lie,Top-FVector(0,0,Down*I/Parts),FVector(1,1,(Down/Parts+1)/Tall)));
	};
	FVector WayA,WayB;
	FVector P=Gate(U,true,L.Out,WayA),Q=Gate(W,false,L.In,WayB);
	if (!Pipe) {P-=WayA*Tuck(U.Kind);Q+=WayB*Tuck(W.Kind);}
	V.Path.Reset();
	double SinceLeg=0;
	for (const FSpan& G:Spans(P,WayA,L.Lay(),Q,WayB))
	{
		if (G.Lift)
		{
			const double Tall=FMath::Abs(G.P1.Z-G.P0.Z);
			const FVector Low=G.P0.Z<G.P1.Z?G.P0:G.P1;
			// One piece to the metre, one on the other: a stretched one has stretched bolts and a stretched chain.
			const double All=Tall+(Pipe?0:60),Bottom=Low.Z-(Pipe?0:30);const int32 Pieces=FMath::Max(1,FMath::RoundToInt32(All/100));
			for (int32 I=0;I<Pieces;I++) GXPiece(A,Model(Pipe?"PipeRise":"LiftSeg"),FTransform(WayB.Rotation(),FVector(Low.X,Low.Y,Bottom+All*I/Pieces),FVector(1,1,All/Pieces/100)));
			const double Foot=!Pipe&&Model("LiftFoot")?30:0; // so far down its foot goes, where there is a model of it; the leg begins under that
			if (Foot>0) GXPiece(A,Model("LiftFoot"),FTransform(WayB.Rotation(),FVector(Low.X,Low.Y,Bottom)));
			if (!Pipe&&Model("LiftHead")) GXPiece(A,Model("LiftHead"),FTransform(WayB.Rotation(),FVector(Low.X,Low.Y,Bottom+All)));
			if (!Pipe) if (const double Down=Under(Low-FVector(0,0,32+Foot));Down>4) GXLeg(Low-FVector(0,0,30+Foot),WayB.Rotation(),Down+2);
			V.Path.Add(G.P0);V.Path.Add(G.P1);
			continue;
		}
		const double Size=Sized(G);
		const int32 N=Pieces1(G,Size);
		for (int32 I=0;I<N;I++)
		{
			const double T0=double(I)/N,T1=double(I+1)/N;
			GXBend(A,Model(Pipe?"PipeSeg":"BeltSeg"),On(G,T0),Along(G,T0)/N,On(G,T1),Along(G,T1)/N);
			const double Mid=(T0+T1)*.5;
			if (!Pipe&&I==0&&N>1&&V.Path.IsEmpty()&&Model("BeltDrive")&&FMath::Abs(Along(G,Mid).GetSafeNormal().Z)<.3) // the motor hangs under the first piece, where there is room for it
				if (const double Room=Under(On(G,Mid)-FVector(0,0,14));Room<0||Room>26) GXPiece(A,Model("BeltDrive"),FTransform(Along(G,Mid).Rotation(),On(G,Mid)));
			if (Badge&&I%2==0)
			{
				const FRotator Lie=Along(G,Mid).Rotation();
				for (int32 Side:{-1,1}) GXPiece(A,Model("Cube"),FTransform(Lie,On(G,Mid)+Lie.RotateVector(FVector(0,Side*31,-6)),FVector(.34,.012,.07)),false)->SetMaterial(0,Badge);
			}
			if (((SinceLeg+=Size/N)<240&&!(N==1&&V.Path.IsEmpty()))||(G.Post&&I+1>=N)) continue; // its own post is right there
			const FVector Here=On(G,Mid)-FVector(0,0,Pipe?0:14);
			if (const double Down=Under(Here);Down>8&&Down<3000)
			{
				SinceLeg=0;
				const FRotator Lie(0,Along(G,Mid).Rotation().Yaw,0);
				if (Pipe) GXPiece(A,Model("PipeLeg"),FTransform(Lie,Here,FVector(1,1,Down/100+.02)));
				else GXLeg(Here,Lie,Down);
			}
		}
		if (G.Post)
		{
			const FVector Here=G.P1-FVector(0,0,Pipe?0:14);
			if (const double Down=Under(Here);Down>8&&Down<3000)
			{
				SinceLeg=0;
				const FRotator Lie(0,G.T1.Rotation().Yaw,0);
				if (Pipe) GXPiece(A,Model("PipeLeg"),FTransform(Lie,Here,FVector(1,1,Down/100+.02)));
				else GXLeg(Here,Lie,Down);
			}
		}
		const int32 M=FMath::Max(1,FMath::CeilToInt32(Size/30));
		for (int32 I=0;I<=M;I++) V.Path.Add(On(G,double(I)/M));
	}
	// It ends in the open: the post there carries it from the ground.
	if (!Pipe) for (const FGXUnit* End:{&U,&W}) if (UGenesisSave::Loose(End->Kind))
	{
		const FVector Here=End->Pos+FVector(0,0,48);
		if (const double Down=Under(Here);Down>8&&Down<3000) GXLeg(Here,FRotator(0,End->Yaw,0),Down);
	}
	if (!Pipe)
	{
		GXTread(A,V.Path);
		// Laid through where he stands: he finds himself on it, or beside it.
		const double High=C->GetSimpleCollisionHalfHeight(),Stout=C->GetSimpleCollisionRadius();
		const FVector Foot=C->GetActorLocation()-FVector(0,0,High);
		for (int32 I=1;bPlaced&&I<V.Path.Num();I++)
		{
			const FVector On1=FMath::ClosestPointOnSegment(FVector(Foot.X,Foot.Y,V.Path[I].Z),V.Path[I-1],V.Path[I]);
			const double Off=FVector::Dist2D(On1,Foot);
			if (Off>=31+Stout||On1.Z<=Foot.Z+2||On1.Z-18>=Foot.Z+2*High) continue;
			if (Off<45) C->SetActorLocation(FVector(Foot.X,Foot.Y,On1.Z+High+3),false,nullptr,ETeleportType::TeleportPhysics);
			else C->SetActorLocation(C->GetActorLocation()+(Foot-On1).GetSafeNormal2D()*(33+Stout-Off),true);
			break;
		}
	}
	// A container has rollers of its own behind its mouths: things go on over them and are gone, or come, in the dark.
	if (!Pipe&&U.Kind=="Container") V.Path.Insert(P-WayA*40,0);
	if (!Pipe&&W.Kind=="Container") V.Path.Add(Q+WayB*40);
	L.Length=0;
	V.Along={0};
	for (int32 I=1;I<V.Path.Num();I++) V.Along.Add(L.Length+=FVector::Dist(V.Path[I-1],V.Path[I]));
	for (auto& Item:L.Load) Item.At=FMath::Min(Item.At,L.Length);
}
// What rides the belts, every frame: the simulation runs ten times a second, so between two of its steps things are carried on.
static bool GXLoose(FName K)
{
	static const TSet<FName> All={"Stone","IronOre","CopperOre","Coal","Clay","Sand","Quartz","Titanium","Sulfur","Salt","Biomass","Leaf","Berry","Seed","Silicon"};
	return All.Contains(K);
}
// The bar that has just left the mould glows, and cools on its way: a shell of light over it (Tools/heat.py). Only the newest: the one before it is cold by then.
static void GXGlow(FGXVisual& V,UStaticMesh* Bar,const FTransform& At,float Heat)
{
	auto* M=V.Turns.Get();
	if (Heat<=0||!Bar) {if (M&&M->GetVisibleFlag()) M->SetVisibility(false);return;}
	if (!M)
	{
		auto* Skin=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Heat.M_Heat"),nullptr,LOAD_NoWarn|LOAD_Quiet);
		if (!Skin||!V.Body.IsValid()) return;
		M=GXPiece(V.Body.Get(),Bar,At,false);
		if (!M) return;
		M->SetAbsolute(true,true,true);
		for (int32 I=0;I<M->GetNumMaterials();I++) M->CreateDynamicMaterialInstance(I,Skin);
		V.Turns=M;
	}
	if (M->GetStaticMesh()!=Bar)
	{
		auto* Skin=Cast<UMaterialInstanceDynamic>(M->GetMaterial(0));
		M->EmptyOverrideMaterials();M->SetStaticMesh(Bar);
		for (int32 I=0;I<M->GetNumMaterials();I++) M->SetMaterial(I,Skin);
	}
	M->SetWorldTransform(At);
	for (int32 I=0;I<M->GetNumMaterials();I++) if (auto* Skin=Cast<UMaterialInstanceDynamic>(M->GetMaterial(I))) Skin->SetScalarParameterValue("Heat",Heat);
	if (!M->GetVisibleFlag()) M->SetVisibility(true);
}
void UGenesisSession::Ride(float Dt)
{
	const FWWStep Step1(TEXT("belts"));
	UStaticMesh* Basin=Model("BeltTray");
	// Every thing keeps its body for as long as it rides. When they were handed out anew in each frame, all bodies leapt a place along whenever one thing went in at the
	// end, and the picture, which is made of many frames, smeared them or lost them in the shade. One that is given up rests a dozen frames before another thing has it.
	int32 Spare=0;RideNow++;
	const FVector Eye=C->Camera->GetComponentLocation();
	for (int32 I=0;I<Lines.Num()&&I<S->Links.Num();I++)
	{
		const auto& V=Lines[I];auto& L=S->Links[I];
		if (UGenesisSave::IsBelt(L.Kind)&&V.Body.IsValid())
			if (const float Pace=S->Units[L.A].Live&&UGenesisSave::Moves(L)?UGenesisSave::Speed(L):0;Pace!=Lines[I].Pace) // its rubber runs and stops with the machine that drives it, and stands when all on it waits for room
			{
				Lines[I].Pace=Pace;
				V.Body->ForEachComponent<USplineMeshComponent>(false,[&](USplineMeshComponent* M){M->SetCustomPrimitiveDataFloat(0,Pace/FMath::Max(20.,FVector::Dist(M->GetStartPosition(),M->GetEndPosition())));});
			}
		if (!UGenesisSave::IsBelt(L.Kind)||V.Path.Num()<2) continue; // a pipe shows nothing: what it carries is inside
		if (L.Load.IsEmpty()) {GXGlow(Lines[I],nullptr,FTransform::Identity,0);continue;}
		if (!V.Body.IsValid()) continue;
		double Off=FMath::Min(FVector::DistSquared(Eye,V.Path[0]),FVector::DistSquared(Eye,V.Path.Last())); // a long one is seen from either end
		for (const FVector& P:L.Via) Off=FMath::Min(Off,FVector::DistSquared(Eye,P));
		if (Off>9000.*9000) continue;
		const auto& New=L.Load.Last();
		if (New.At<Lines[I].Newest-1) Lines[I].Fresh=New.At<60?0:99; // one that was behind it, or one just laid on
		Lines[I].Newest=New.At;Lines[I].Fresh+=Dt;
		const float Heat=S->Units[L.A].Kind=="Smelter"&&(New.Item=="Ingot"||New.Item=="Copper")?.62f*FMath::Pow(FMath::Max(0.f,1-V.Fresh/2.4f),1.2f):0;
		if (Heat<=0) GXGlow(Lines[I],nullptr,FTransform::Identity,0);
		const float Pace=UGenesisSave::Speed(L),Ahead=S->Units[L.A].Live?Acc*Pace:0;
		float End=L.Length;
		int32 K=V.Path.Num()-2;
		for (auto& Item:L.Load)
		{
			float At=FMath::Clamp(FMath::Min(End,Item.At+Ahead),FMath::Min(Item.At,L.Length),L.Length);
			End=At-UGenesisSave::BeltGap;
			if (const auto* Its=Riders.IsValidIndex(Item.Body)?&Riders[Item.Body]:nullptr;Its&&Its->Seen==RideNow-1&&Its->Body.IsValid())
			{
				// A queue that is let go sets off within a tenth of a second, not all of it in one frame; and nothing slips back when the power fails.
				const float Most=.1f*Pace;
				At=Its->Shown>At?(Its->Shown-At<=Most+1?FMath::Min(Its->Shown,L.Length):At):FMath::Clamp(Its->Shown+1.6f*Pace*Dt,At-Most,At);
			}
			else
			{
				while (Riders.IsValidIndex(Spare)&&(Riders[Spare].Seen>=RideNow-12||!Riders[Spare].Body.IsValid())) Spare++;
				Item.Body=Spare;
			}
			while (K>0&&V.Along[K]>At) K--;
			const FVector From=V.Path[K],To=V.Path[K+1];
			const float Part=(At-V.Along[K])/FMath::Max(1.f,V.Along[K+1]-V.Along[K]);
			if (!Riders.IsValidIndex(Item.Body))
			{
				auto* A=C->GetWorld()->SpawnActor<AStaticMeshActor>(From,FRotator::ZeroRotator);
				A->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
				A->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Item.Body=Riders.Add({A});
			}
			auto& Its=Riders[Item.Body];
			Its.Seen=RideNow;Its.Shown=At;
			auto* A=Its.Body.Get();
			if (!A) continue;
			auto* M=A->GetStaticMeshComponent();
			const bool bTub=Basin&&GXLoose(Item.Item);
			static TMap<FName,FName> Heaps; // put together once, not for every tub in every frame
			const FName* Heap=bTub?Heaps.Find(Item.Item):nullptr;
			if (bTub&&!Heap) Heap=&Heaps.Add(Item.Item,FName(*(TEXT("Heap")+Item.Item.ToString())));
			UStaticMesh* Pile=Heap?Model(*Heap):nullptr; // a heap made for the tub, where there is one
			UStaticMesh* Mesh=Pile?Pile:Model(Item.Item);
			if (M->GetStaticMesh()!=Mesh)
			{
				M->EmptyOverrideMaterials();M->SetStaticMesh(Mesh);
				if (Mesh) A->SetActorScale3D(FVector(Pile?1.:(bTub?17:21)/FMath::Max(1.,Mesh->GetBounds().BoxExtent.GetMax()))); // it fills the belt between its rails, so that one sees from afar what is on it
			}
			const FVector Way=To-From;
			const FRotator Turn(0,Way.SizeSquared2D()>1?Way.Rotation().Yaw+(bTub?0.f:float(GetTypeHash(Item.Item)%16)-8):A->GetActorRotation().Yaw,0);
			const FBoxSphereBounds B=Mesh?Mesh->GetBounds():FBoxSphereBounds(ForceInit);
			const FVector On1=FMath::Lerp(From,To,Part);
			A->SetActorLocationAndRotation(On1+FVector(0,0,(bTub?1.6:0.)-(B.Origin.Z-B.BoxExtent.Z)*A->GetActorScale3D().Z),Turn);
			// What is dug or picked rides in a tub.
			UStaticMeshComponent* Tub=M->GetNumChildrenComponents()?Cast<UStaticMeshComponent>(M->GetChildComponent(0)):nullptr;
			if (bTub&&!Tub) {Tub=GXPiece(A,Basin,FTransform(On1));Tub->SetAbsolute(true,true,true);}
			if (Tub) {Tub->SetVisibility(bTub);if (bTub) Tub->SetWorldTransform(FTransform(Turn,On1));}
			A->SetActorHiddenInGame(false);
			if (Heat>0&&&Item==&New&&!bTub) GXGlow(Lines[I],Mesh,A->GetActorTransform(),Heat);
		}
	}
	for (int32 I=0;I<Lines.Num()&&I<S->Links.Num();I++)
	{
		const auto& L=S->Links[I];
		auto* A=UGenesisSave::Flies(L.Kind)?Lines[I].Part.Get():nullptr;
		if (!A) continue;
		// On the pad it stands still; on the way it hangs in the air when either port has lost its power.
		const bool Powered=S->Units[L.A].Live&&S->Units[L.B].Live,Flying=L.Travel>0,Goes=Powered&&Flying&&(L.Travel!=L.Length||L.Load.IsEmpty());
		float Heading=0;
		const FVector At=DroneAt(L,FMath::Min(L.Travel+(Goes?Acc*UGenesisSave::FlySpeed(L.Kind):0.f),L.Travel<L.Length?L.Length:2*L.Length),Heading);
		if (L.Kind=="Ropeway")
		{
			const FVector From=S->Units[L.A].Pos,To=S->Units[L.B].Pos;
			const double Part=FVector::Dist2D(At,RopeAt(From,To,0,-170))/FMath::Max(1.,FVector::Dist2D(From,To));
			const float Rock=Goes?1.6f*FMath::Sin(S->Time*1.1f+I):0; // it sways a little on the way
			A->SetActorLocationAndRotation(At,FRotator(Rock,Heading,0));
			if (auto* Other=Lines[I].Light.Get()) Other->SetActorLocationAndRotation(RopeAt(From,To,FMath::Clamp(1-Part,0.,1.),170),FRotator(-Rock,Heading+180,0));
			continue;
		}
		A->SetActorLocationAndRotation(At,FRotator(Goes&&FMath::Abs(At.Z-A->GetActorLocation().Z)<20?-9:0,FMath::FixedTurn(A->GetActorRotation().Yaw,Heading,260*Dt),0));
		if (Flying||!L.Load.IsEmpty()) for (const auto& Blade:A->GetStaticMeshComponent()->GetAttachChildren())
			if (Blade) {const FVector Arm=Blade->GetRelativeLocation();Blade->AddLocalRotation(FRotator(0,Dt*(Arm.X*Arm.Y>0?1700:-1700),0));} // neighbours turn against each other
	}
	for (const auto& Its:Riders) if (Its.Seen==RideNow-1&&Its.Body.IsValid()) Its.Body->SetActorHiddenInGame(true);
	Drill(Dt);RunWorks(Dt);
	// The parts of machines that move.
	for (int32 I:S->Machines)
	{
		auto* Part=Bodies.IsValidIndex(I)?Bodies[I].Part.Get():nullptr;
		const auto& U=S->Units[I];
		if (!Part||UGenesisSave::Store(U.Kind)) continue;
		// Whatever moves has its shadow drawn anew. The big ones are seen turning from far off, a drill or a saw is not.
		const double Seen=U.Kind=="Windmill"||U.Kind=="OilRig"?40000:15000;
		if (FVector::DistSquared(Eye,U.Pos)>Seen*Seen) continue;
		if (U.Kind=="Windmill") Part->AddActorLocalRotation(FRotator(0,0,Dt*(U.Live||U.Demand<=0?95:20))); // it turns with the wind, whether or not anyone uses it
		else if (U.Kind=="OilRig"&&Bodies[I].Turns.IsValid()) RunRig(U,Bodies[I],Dt); // it comes to rest by itself
		else if (!U.Live) continue;
		else if (U.Kind=="OilRig") Part->SetActorRotation(FRotator(11*FMath::Sin(S->Time*1.9f+U.Id),U.Yaw,0));
		else if (U.Kind=="Miner"&&U.Big) continue; // Drill
		else if (U.Kind=="Miner") Part->AddActorLocalRotation(FRotator(0,Dt*300,0));
		else if (U.Kind=="Forester"&&U.Busy) Part->SetActorRotation(FRotator(0,U.Yaw-43-24*FMath::Cos(U.Progress*PI/2),0)); // from the pile to the bench and back, once for every log
	}
}
// ---- into a belt that is there
// The straight place of a belt nearest to the look, long enough for a splitter between two mouths.
bool UGenesisSession::AimCut(FVector Eye,FVector Way,double Far)
{
	constexpr double Half1=68,Spare=20; // from its middle to its mouths, and what has to be left of the belt before and behind it
	CutLink=-1;
	double Near=60;
	for (int32 I=0;I<S->Links.Num()&&I<Lines.Num();I++)
	{
		const auto& V=Lines[I];const auto& L=S->Links[I];
		if (!UGenesisSave::IsBelt(L.Kind)||V.Path.Num()<2||V.Along.Num()!=V.Path.Num()) continue;
		double Off=Near,At=-1;
		for (int32 J=1;J<V.Path.Num();J++)
		{
			FVector P,Q;
			FMath::SegmentDistToSegmentSafe(Eye,Eye+Way*Far,V.Path[J-1],V.Path[J],P,Q);
			if (const double D=FVector::Dist(P,Q);D<Off) {Off=D;At=V.Along[J-1]+FVector::Dist(V.Path[J-1],Q);}
		}
		if (At<0) continue;
		auto Point=[&](double X){int32 J=1;while (J+1<V.Path.Num()&&V.Along[J]<X) J++;return FMath::Lerp(V.Path[J-1],V.Path[J],FMath::Clamp((X-V.Along[J-1])/FMath::Max(.01,double(V.Along[J]-V.Along[J-1])),0.,1.));};
		TArray<double> Stands; // how far along the posts it was led over stand: one inside the splitter would have the belt run past the mouth and back
		for (const FVector& P:L.Via)
		{
			int32 Near1=0;
			for (int32 J=1;J<V.Path.Num();J++) if (FVector::DistSquared(V.Path[J],P)<FVector::DistSquared(V.Path[Near1],P)) Near1=J;
			Stands.Add(V.Along[Near1]);
		}
		for (int32 K=0;K<30;K++) // here, or a little to either side
		{
			const double X=At+(K%2?1:-1)*((K+1)/2)*10;
			if (X<Half1+Spare||X>L.Length-Half1-Spare||Stands.ContainsByPredicate([&](double Post){return FMath::Abs(Post-X)<Half1+Spare;})) continue;
			const FVector A=Point(X-Half1),M=Point(X),B=Point(X+Half1);
			if (FMath::Abs(B.Z-A.Z)>4||FMath::PointDistToSegment(M,A,B)>1.5||FVector::Dist(A,B)<2*Half1-1) continue;
			Near=Off;CutLink=I;CutAt=X;
			Placement=M-FVector(0,0,62);Yaw=float((B-A).Rotation().Yaw);
			break;
		}
	}
	return CutLink>=0;
}
// ---- decks
void UGenesisSession::Prop(const FGXUnit& U,FGXVisual& V) // the column that carries a platform
{
	if (U.Big&&U.Kind=="Booster") return; // on its own foundation
	if (UGenesisSave::Relay(U.Kind)) // set into a belt that runs high: on two of the belt's legs
	{
		const double Room=Under(U.Pos+FVector(0,0,12))-12;
		if (Room<16||Room>3000) return;
		FName Best;double Tall;
		LegOf(Room,Best,Tall);
		const int32 Parts=FMath::Max(1,FMath::RoundToInt32(Room/(Tall*1.15)));
		const FRotator Face(0,U.Yaw,0);
		for (const double X:{-34.,34.}) for (int32 I=0;I<Parts;I++)
			GXPiece(V.Body.Get(),Model(Best),FTransform(Face,U.Pos+Face.RotateVector(FVector(X,0,3))-FVector(0,0,(Room+3)*I/Parts),FVector(1,1,((Room+3)/Parts+1)/Tall)));
		return;
	}
	const double Down=Under(U.Pos-FVector(0,0,GXSlab+4));
	if (Down<20) return;
	GXPiece(V.Body.Get(),Model("Column"),FTransform(FRotator(0,U.Yaw,0),U.Pos-FVector(0,0,GXSlab),FVector(1,1,(Down+10)/100)));
	const double Long=Down+4; // from under the deck to what it stands on
	if (auto* Foot=Long>60?Model("ColumnFoot"):nullptr) GXPiece(V.Body.Get(),Foot,FTransform(FRotator(0,U.Yaw,0),U.Pos-FVector(0,0,GXSlab+Long)));
	if (auto* Head=Long>260?Model("ColumnHead"):nullptr) GXPiece(V.Body.Get(),Head,FTransform(FRotator(0,U.Yaw,0),U.Pos-FVector(0,0,GXSlab))); // the stays of a high one
}
void UGenesisSession::Footing(const FGXUnit& U,FGXVisual& V) // the wall under a house on a slope: the floor brings the first 66 cm of it itself
{
	auto* Wall=Model("Footing");
	double Deep=0;
	for (int X:{-1,0,1}) for (int Y:{-1,0,1})
		if (const double Z=Land(U.Pos+FRotator(0,U.Yaw,0).RotateVector(FVector(X,Y,0)*147)).Z;Z>-1000000) Deep=FMath::Max(Deep,U.Pos.Z-Z);
	for (double At=0;Wall&&At+58<Deep&&At<401;At+=200) GXPiece(V.Body.Get(),Wall,FTransform(FRotator(0,U.Yaw,0),U.Pos-FVector(0,0,At)))->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
}
void UGenesisSession::ShowValid()
{
	HoloTint(Preview.Get(),!Valid?GXC::HoloBad:bDraft?GXC::HoloPlan:GXC::HoloFits);
}
bool UGenesisSession::Blocked(FVector Centre,FQuat R,FVector Half,const FCollisionQueryParams& Q,AActor** By) const
{
	TArray<FOverlapResult> Met;
	C->GetWorld()->OverlapMultiByChannel(Met,Centre,R,ECC_Pawn,FCollisionShape::MakeBox(Half),Q);
	// belts are asked about by their way, not by what one stands on
	for (const auto& O:Met)
		if (O.bBlockingHit&&O.GetActor()&&!O.GetActor()->GetClass()->GetName().Contains(TEXT("Landscape"))&&!(O.GetComponent()&&O.GetComponent()->ComponentHasTag("Belt"))) {if (By) *By=O.GetActor();return true;}
	return false;
}
// Where the next platform or ramp goes: on the free side of a deck the player looks at (or past), above one when raised by
// the wheel, or by itself over the ground.
void UGenesisSession::AimDeck(bool Hit,const FHitResult& H)
{
	const bool Slope=Building=="Ramp";
	const FVector Eye=C->Camera->GetComponentLocation(),Dir=C->Camera->GetForwardVector();
	const bool Lower=Slope&&FMath::RoundToInt(Yaw/90)%2!=0; // R: the ramp goes down instead of up
	double Near=1600; bool Found=false; float Turn=Yaw;
	auto Taken=[&](FVector P){bool bAny=false;EachPiece([&](const FGXUnit& U){bAny|=GXDeck(U.Kind)&&FVector::DistSquared(U.Pos,P)<100*100;});return bAny;};
	EachPiece([&](const FGXUnit& U)
	{
		if (!GXDeck(U.Kind)||FVector::DistSquared(U.Pos,Eye)>3200*3200) return;
		for (int32 I=0;I<4;I++)
		{
			if (U.Kind=="Ramp"&&I%2) continue;
			const FRotator Face(0,U.Yaw+90*I,0);
			const FVector Way=Face.Vector();
			FVector Cell=U.Pos+Way*GXCell;
			if (U.Kind=="Ramp"&&I==0) Cell.Z+=GXRise;
			if (FMath::Abs(Dir.Z)<.01) continue;
			const double T=(Cell.Z-Eye.Z)/Dir.Z;
			if (T<=0||T>=Near) continue;
			const FVector On=FRotator(0,U.Yaw,0).UnrotateVector(Eye+Dir*T-Cell);
			if (FMath::Abs(On.X)>GXCell/2||FMath::Abs(On.Y)>GXCell/2) continue;
			if (Lower) Cell.Z-=GXRise;
			if (Taken(Cell)) continue;
			Near=T;Found=true;Placement=Cell;
			Turn=Slope?Face.Yaw+(Lower?180:0):U.Yaw;
		}
	});
	const FGXUnit* Over=Plot>=0?&S->Sites[Plot].U:Hit?Target():nullptr;
	bool Good=Found;
	if (!Found&&Over&&Over->Kind=="Platform"&&!Slope)
	{
		Placement=Over->Pos+FVector(0,0,FMath::Max(300,Raise));Turn=Over->Yaw;
		Good=!Taken(Placement);
	}
	else if (!Found&&Hit&&Plot<0&&IsGround(H))
	{
		Placement=FVector(FMath::GridSnap(Aim.X,100.),FMath::GridSnap(Aim.Y,100.),0);
		double High=-1e9;
		if (Slope) High=Land(Placement-FRotator(0,Turn,0).Vector()*GXCell/2).Z-GXSlab; // the low edge lies on the ground
		else for (int X:{-1,0,1}) for (int Y:{-1,0,1}) High=FMath::Max(High,Land(Placement+FRotator(0,Turn,0).RotateVector(FVector(X,Y,0)*GXCell/2)).Z);
		Placement.Z=High+GXSlab+6+(Slope?0:Raise);
		Good=High>-1000000;
	}
	Preview->SetActorHiddenInGame(!Good);
	Valid=Good;
	if (!Good) return;
	const FQuat R=FRotator(0,Turn,0).Quaternion();
	DeckYaw=FRotator::NormalizeAxis(Turn);
	Preview->SetActorLocationAndRotation(Placement,R);
	if (!Slope) // a slab with the hill coming up through it is no floor
		for (int X:{-1,0,1}) for (int Y:{-1,0,1}) Valid&=Land(Placement+R.RotateVector(FVector(X,Y,0)*GXCell*.48)).Z<Placement.Z-8;
	FCollisionQueryParams Q;Q.AddIgnoredActor(C);
	const double Tall=Slope?GXRise:GXSlab;
	Fault=Valid?NAME_None:FName("Slope");
	AActor* By=nullptr;
	if (Blocked(Placement+FVector(0,0,Slope?Tall/2+12:-Tall/2),R,FVector(GXCell/2-6,GXCell/2-6,Tall/2-(Slope?14:4)),Q,&By)) {if (Valid) {Fault="Taken";FaultBy=By;}Valid=false;}
	FaultPlot=PlotAt(Building,Placement,DeckYaw,0);
	if (FaultPlot>=0) {if (Valid) {Fault="Taken";FaultBy=nullptr;}Valid=false;}
	if (FVector::Dist(Placement,Eye)>=2000) {Valid=false;Fault="Far";}
	DraftOrNot();
	ShowValid();
}

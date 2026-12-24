// What runs between machines, and the decks they stand on: belts and pipes that bend from port to port and climb by a lift,
// wires that hang, the things that ride, and raised platforms with their columns. The rules of it are in GenesisWorld.cpp.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "WWResourceNode.h"
#include "Camera/CameraComponent.h"
#include "Components/SplineMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Materials/MaterialInstanceDynamic.h"

static constexpr double GXCell=800, GXSlab=50, GXRise=400; // a platform's side and thickness, and how high a ramp climbs
static bool GXDeck(FName K){return K=="Platform"||K=="Ramp";}

// ---- ports
FVector UGenesisSession::Socket(const FGXUnit& U) const
{
	const FRotator Face(0,U.Yaw,0);
	if (U.Kind=="Lamp") return U.Pos+Face.RotateVector(FVector(10,0,131)); // the iron box on its post
	if (UGenesisSave::Relay(U.Kind)) return U.Pos+Face.RotateVector(FVector(-50,57,82)); // on a corner: belts pass at the sides
	if (U.Kind=="TruckStop") return U.Pos+Face.RotateVector(FVector(-197,16,112)); // on the post at its back
	if (U.Kind=="CableTower") return U.Pos+Face.RotateVector(FVector(-114,118,112)); // on a leg
	if (U.Kind=="Greenhouse") return U.Pos+Face.RotateVector(FVector(300,208,112));
	if (U.Big&&U.Kind=="Miner") return U.Pos+Face.RotateVector(FVector(-62,124,112)); // on its own post by the cabinet
	if (U.Kind=="BatteryS") return U.Pos+Face.RotateVector(FVector(0,56,112));
	const double Z=U.Kind=="Pole"?742:U.Kind=="Tower"?TowerWire:U.Kind=="Socket"?0:U.Kind=="Switch"?118:112;
	const double Y=UGenesisSave::Grid(U.Kind)&&!UGenesisSave::Packs(U.Kind)?0:67; // poles hold a wire at the top; a machine has its socket on its left side
	return U.Pos+Face.RotateVector(FVector(U.Kind=="Socket"?5:0,Y,Z));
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
	if (U.Kind=="Container") At.X=Out?210:-210;
	if (U.Kind=="CableTower") At.X=Out?122:-134; // between its legs
	if (U.Kind=="TruckStop") {At=FVector(-206,Out?-225:N==0?75:N==1?225:-75,62);Dir=FVector(Out?-1:1,0,0);} // all at its back: the truck stands before it
	Way=R.RotateVector(Dir);
	return U.Pos+R.RotateVector(At);
}
TArray<int32,TInlineAllocator<3>> UGenesisSession::Doors(const FGXUnit& U,bool Out,bool Pipe) const
{
	if (U.Kind=="Container") return {0}; // in at one end, out at the other
	const bool Wide=U.Kind=="Tank"||(Out?U.Kind=="Splitter"||U.Kind=="Sorter":U.Kind=="Merger"||U.Kind=="Smelter"||U.Kind=="Assembler"||U.Kind=="Synth"||UGenesisSave::Store(U.Kind));
	if (Wide) return {0,1,2};
	if (!Out&&UGenesisSave::Smoky(U.Kind))
	{
		// A plant has its hatch in the middle, a pipe for water beside it, and a third door for filters. A belt leaves the middle to
		// the pipe where the machine lives on a liquid.
		const auto* R=S->Recipe(U);
		if (Pipe) return {U.Kind=="CoalGen"?1:0};
		if (U.Kind=="CoalGen"||(R&&!R->Feed.IsEmpty()&&!UGenesisSave::Liquid(R->Feed[0].Item))) return {0,2};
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
	struct FSpan{FVector P0,T0,P1,T1;bool Lift=false,Post=false;};
	double Bend(const FSpan& G){return FMath::Clamp(FVector::Dist(G.P0,G.P1),60.,520.);}
	FVector On(const FSpan& G,double T){const double B=Bend(G);return FMath::CubicInterp(G.P0,G.T0*B,G.P1,G.T1*B,T);}
	FVector Along(const FSpan& G,double T){const double B=Bend(G);return FMath::CubicInterpDerivative(G.P0,G.T0*B,G.P1,G.T1*B,T);}
	TArray<FSpan,TInlineAllocator<3>> Leg1(FVector A,FVector WayA,FVector B,FVector WayB)
	{
		TArray<FSpan,TInlineAllocator<3>> Out;
		const double Up=B.Z-A.Z, Flat=FVector::Dist2D(A,B);
		if (FMath::Abs(Up)<=FMath::Max(25.,Flat*.45)) {Out.Add({A,WayA,B,WayB});return Out;} // what a belt can climb by itself
		// Too steep: level to the foot of a lift in front of the far port, straight up or down, then in.
		const FVector Top=B-WayB*75, Foot(Top.X,Top.Y,A.Z);
		Out.Add({A,WayA,Foot,WayB});
		Out.Add({Foot,FVector(0,0,FMath::Sign(Up)),Top,FVector(0,0,FMath::Sign(Up)),true});
		Out.Add({Top,WayB,B,WayB});
		return Out;
	}
	// Over every post on the way: level there, and turned to what comes after as much as to what was before, so that it runs in one bow.
	TArray<FSpan,TInlineAllocator<3>> Spans(FVector A,FVector WayA,const TArray<FVector>& Via,FVector B,FVector WayB)
	{
		TArray<FSpan,TInlineAllocator<3>> Out;
		FVector From=A,Way=WayA;
		for (int32 I=0;I<Via.Num();I++)
		{
			const FVector Next=I+1<Via.Num()?Via[I+1]:B;
			FVector Turn=(Via[I]-From).GetSafeNormal2D()+(Next-Via[I]).GetSafeNormal2D();
			if (Turn.SizeSquared()<.01) Turn=FVector(-(Next-Via[I]).Y,(Next-Via[I]).X,0); // straight back: round it
			Turn=Turn.GetSafeNormal2D();
			Out.Append(Leg1(From,Way,Via[I],Turn));
			Out.Last().Post=true;
			From=Via[I];Way=Turn;
		}
		Out.Append(Leg1(From,Way,B,WayB));
		return Out;
	}
}
// The way a belt, a pipe or a wire would take, as points: what is shown before it is laid.
TArray<FVector> UGenesisSession::Route(FVector P,FVector WayA,FVector Q,FVector WayB,bool Wire1,const TArray<FVector>& Via) const
{
	TArray<FVector> Way;
	if (Wire1)
	{
		const double Sag=FMath::Min(FVector::Dist(P,Q)*.05,120.);
		for (int32 I=0;I<=14;I++) {const double T=I/14.;Way.Add(FMath::Lerp(P,Q,T)-FVector(0,0,4*Sag*T*(1-T)));}
		return Way;
	}
	for (const FSpan& G:Spans(P,WayA,Via,Q,WayB))
		if (G.Lift) {Way.Add(G.P0);Way.Add(G.P1);}
		else for (int32 I=0;I<=14;I++) Way.Add(On(G,I/14.));
	return Way;
}
// What a belt or a pipe on this way would run through, by name: the ground, a machine, a tree. Empty: it is free. Walls let it through.
FString UGenesisSession::InTheWay(const TArray<FVector>& Way,int32 From,int32 To) const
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
				if (M->GetStaticMesh()&&M->GetStaticMesh()->GetBoundingBox().ExpandBy(-6).IsInside(M->GetComponentTransform().InverseTransformPosition(P))) return Name(U.Kind);
			}
		}
		FHitResult Hit;
		if (C->GetWorld()->SweepSingleByChannel(Hit,A,B,FQuat::Identity,ECC_Visibility,FCollisionShape::MakeSphere(16),Q))
			if (const auto* Node=Cast<AWWResourceNode>(Hit.GetActor());Node&&!Node->bSpent&&Node->Item=="Wood") return Tr(TEXT("Ağac"),TEXT("A tree"),TEXT("Ağaç"));
		Gone+=Long;
	}
	return FString();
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
static void GXBend(AActor* A,UStaticMesh* Mesh,FVector P0,FVector T0,FVector P1,FVector T1,double Wide=1)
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
	const FVector Pad(0,0,176),P=S->Units[L.A].Pos+Pad,Q=S->Units[L.B].Pos+Pad;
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
		const FVector P=Socket(U),Q=Socket(W);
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
		V.Part=Spawn("Drone",At,Heading,false);
		V.Part->GetStaticMeshComponent()->SetCastShadow(true);
		for (int32 I=0;I<4;I++) GXPiece(V.Part.Get(),Model("Blades"),FTransform(FRotator(0,40*I,0),At+FRotator(0,Heading,0).RotateVector(FVector(I&1?52:-52,I&2?52:-52,31))),false);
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
		const TCHAR* Best=TEXT("BeltLeg");double Tall=100;
		for (const auto& [Name,High]:{MakeTuple(TEXT("BeltLegS"),48.),MakeTuple(TEXT("BeltLegL"),220.)})
			if (FMath::Abs(FMath::Loge(Down/High))<FMath::Abs(FMath::Loge(Down/Tall))&&Model(Name)) {Best=Name;Tall=High;}
		// A high one is several, one bolted on the other: one that is drawn out long has long bolts.
		const int32 Parts=FMath::Max(1,FMath::RoundToInt32(Down/(Tall*1.15)));
		for (int32 I=0;I<Parts;I++) GXPiece(A,Model(Best),FTransform(Lie,Top-FVector(0,0,Down*I/Parts),FVector(1,1,(Down/Parts+1)/Tall)));
	};
	FVector WayA,WayB;
	FVector P=Gate(U,true,L.Out,WayA),Q=Gate(W,false,L.In,WayB);
	if (!Pipe) {P-=WayA*Tuck(U.Kind);Q+=WayB*Tuck(W.Kind);}
	V.Path.Reset();
	double SinceLeg=0;
	for (const FSpan& G:Spans(P,WayA,L.Via,Q,WayB))
	{
		if (G.Lift)
		{
			const double Tall=FMath::Abs(G.P1.Z-G.P0.Z);
			const FVector Low=G.P0.Z<G.P1.Z?G.P0:G.P1;
			// One piece to the metre, one on the other: a stretched one has stretched bolts and a stretched chain.
			const double All=Tall+(Pipe?0:60),Bottom=Low.Z-(Pipe?0:30);const int32 Pieces=FMath::Max(1,FMath::RoundToInt32(All/100));
			for (int32 I=0;I<Pieces;I++) GXPiece(A,Model(Pipe?"PipeRise":"LiftSeg"),FTransform(WayB.Rotation(),FVector(Low.X,Low.Y,Bottom+All*I/Pieces),FVector(1,1,All/Pieces/100)));
			if (!Pipe) if (const double Down=Under(Low-FVector(0,0,32));Down>4) GXLeg(Low-FVector(0,0,30),WayB.Rotation(),Down+2);
			V.Path.Add(G.P0);V.Path.Add(G.P1);
			continue;
		}
		double Size=0;
		for (int32 I=0;I<24;I++) Size+=FVector::Dist(On(G,I/24.),On(G,(I+1)/24.));
		const int32 N=FMath::Max(1,FMath::CeilToInt32(Size/120));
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
void UGenesisSession::Ride(float Dt)
{
	UStaticMesh* Basin=Model("BeltTray");
	int32 Used=0;
	const FVector Eye=C->Camera->GetComponentLocation();
	for (int32 I=0;I<Lines.Num()&&I<S->Links.Num();I++)
	{
		const auto& V=Lines[I];const auto& L=S->Links[I];
		if (UGenesisSave::IsBelt(L.Kind)&&V.Body.IsValid())
			if (const float Pace=S->Units[L.A].Live&&UGenesisSave::Moves(L)?UGenesisSave::Speed(L):0;Pace!=Lines[I].Pace) // its rubber runs and stops with the machine that drives it, and stands when all on it waits for room
			{
				Lines[I].Pace=Pace;
				V.Body->ForEachComponent<USplineMeshComponent>(false,[&](USplineMeshComponent* M){M->SetCustomPrimitiveDataFloat(0,Pace/FMath::Max(20.,FVector::Dist(M->GetStartPosition(),M->GetEndPosition())));});
			}
		if (!UGenesisSave::IsBelt(L.Kind)||V.Path.Num()<2||L.Load.IsEmpty()) continue; // a pipe shows nothing: what it carries is inside
		if (!V.Body.IsValid()) continue;
		double Off=FMath::Min(FVector::DistSquared(Eye,V.Path[0]),FVector::DistSquared(Eye,V.Path.Last())); // a long one is seen from either end
		for (const FVector& P:L.Via) Off=FMath::Min(Off,FVector::DistSquared(Eye,P));
		if (Off>9000.*9000) continue;
		const float Ahead=S->Units[L.A].Live?Acc*UGenesisSave::Speed(L):0;
		float End=L.Length;
		int32 K=V.Path.Num()-2;
		for (const auto& Item:L.Load)
		{
			const float At=FMath::Clamp(FMath::Min(End,Item.At+Ahead),FMath::Min(Item.At,L.Length),L.Length);
			End=At-UGenesisSave::BeltGap;
			while (K>0&&V.Along[K]>At) K--;
			const FVector From=V.Path[K],To=V.Path[K+1];
			const float Part=(At-V.Along[K])/FMath::Max(1.f,V.Along[K+1]-V.Along[K]);
			if (!Riders.IsValidIndex(Used))
			{
				auto* A=C->GetWorld()->SpawnActor<AStaticMeshActor>(From,FRotator::ZeroRotator);
				A->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
				A->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Riders.Add(A);
			}
			auto* A=Riders[Used++].Get();
			if (!A) continue;
			auto* M=A->GetStaticMeshComponent();
			const bool bTub=Basin&&GXLoose(Item.Item);
			UStaticMesh* Pile=bTub?Model(FName(*(TEXT("Heap")+Item.Item.ToString()))):nullptr; // a heap made for the tub, where there is one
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
		if (Flying||!L.Load.IsEmpty()) for (const auto& Blade:A->GetStaticMeshComponent()->GetAttachChildren()) if (Blade) Blade->AddLocalRotation(FRotator(0,Dt*1700,0));
	}
	for (int32 I=Used;I<Riders.Num();I++) if (Riders[I].IsValid()) Riders[I]->SetActorHiddenInGame(true);
	Drill(Dt);
	// The parts of machines that move.
	for (int32 I:S->Machines)
	{
		auto* Part=Bodies.IsValidIndex(I)?Bodies[I].Part.Get():nullptr;
		const auto& U=S->Units[I];
		if (!Part||UGenesisSave::Store(U.Kind)) continue;
		if (U.Kind=="Windmill") Part->AddActorLocalRotation(FRotator(0,0,Dt*(U.Live||U.Demand<=0?95:20))); // it turns with the wind, whether or not anyone uses it
		else if (!U.Live) continue;
		else if (U.Kind=="OilRig") Part->SetActorRotation(FRotator(11*FMath::Sin(S->Time*1.9f+U.Id),U.Yaw,0));
		else if (U.Kind=="Miner"&&U.Big) continue; // Drill
		else if (U.Kind=="Miner") Part->AddActorLocalRotation(FRotator(0,Dt*300,0));
		else if (U.Kind=="Forester"&&U.Busy) Part->SetActorRotation(FRotator(0,U.Yaw-43-24*FMath::Cos(U.Progress*PI/2),0)); // from the pile to the bench and back, once for every log
	}
}
// ---- decks
void UGenesisSession::Prop(const FGXUnit& U,FGXVisual& V) // the column that carries a platform
{
	const double Down=Under(U.Pos-FVector(0,0,GXSlab+4));
	if (Down<20) return;
	GXPiece(V.Body.Get(),Model("Column"),FTransform(FRotator(0,U.Yaw,0),U.Pos-FVector(0,0,GXSlab),FVector(1,1,(Down+10)/100)));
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
	for (const auto& O:Met)
		if (O.bBlockingHit&&O.GetActor()&&!O.GetActor()->GetClass()->GetName().Contains(TEXT("Landscape"))) {if (By) *By=O.GetActor();return true;}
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

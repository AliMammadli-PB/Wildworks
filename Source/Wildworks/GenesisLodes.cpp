// The ground a miner stands on: beds of cracked rock with the ore in the cracks (Art/blender/lodes.py), a few of them in every deposit,
// and the big miner (Art/blender/bigdrill.py) that is set down on one and works there. Where the models have not been brought in,
// and for a miner that was standing before there were any, all is as it was: any level place in a deposit will do.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "WWResourceNode.h"
#include "WWStream.h"
#include "WWSettings.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "LandscapeProxy.h"

namespace WWLode
{
	constexpr double Wide=340;      // how far a bed reaches from its middle
	constexpr double Apart=780;     // from one to the next
	constexpr double Seat=15;       // how high over the ground at its middle the skid of a miner lies
	constexpr double Steep=.14;     // the fall of the ground it still lies on
	constexpr double Pull=1230;     // from how far off it draws a miner that is being placed: as far as one builds (Far)
	constexpr double Hole=-20;      // of the miner, along its own X
	constexpr double Plunge=150;    // how far the head rides down
	constexpr int32 Lumps=6;        // that ride up the trough into the crusher
	// A piece of a machine that moves, on the actor that carries it.
	static UStaticMeshComponent* Fix(AActor* On,UStaticMesh* Mesh,const FTransform& At)
	{
		auto* M=NewObject<UStaticMeshComponent>(On);
		M->SetMobility(EComponentMobility::Movable);
		M->SetStaticMesh(Mesh);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetGenerateOverlapEvents(false);
		M->SetCastShadow(false);
		M->SetupAttachment(On->GetRootComponent());
		M->SetRelativeTransform(At);
		M->RegisterComponent();
		return M;
	}
	// A robot of the big assembler: where it stands, its elbow and its wrist as they were baked, from its foot (x out, z up); how far the wrist is over the tip of
	// the gripper; where that takes a part and where it sets it down; how far out it carries it and how high it lifts it, so that it comes past what stands round it
	// (measured against the points of the cell, Art/blender/bigworks.py).
	struct FGXRobot {FVector Foot;FVector2D Elbow,Wrist;double Tip;FVector From,To;double Reach,Lift;};
	const FGXRobot Robots[]={{{-60,-88,56},{-12,118},{62,124},78,{-10,-74,75},{-44,0,88},68,24},{{58,-90,56},{-20,112},{56,136},30,{-1,-74,75.5},{34,0,82},77,34}};
	const FVector2D Shoulder(8,62);
	const TCHAR* const Joints[]={TEXT("Turret"),TEXT("Arm"),TEXT("Fore"),TEXT("Grip"),TEXT("Held")};
	// The two take turns at the box: T 0 to 1 is one round of the first, the other is half a round behind. It lowers itself onto a part, carries it over, sets it down, waits, comes back.
	static void Swing(FGXVisual& V,int32 Side,double T)
	{
		const auto& R=Robots[Side];
		auto Way=[T](double A,double B){return FMath::SmoothStep(A,B,T);};
		const FVector A=R.From-R.Foot,B=R.To-R.Foot;
		const double Over=Way(.15,.35)-Way(.81,1),Up=1-Way(0,.06)+Way(.08,.16)-Way(.34,.43)+Way(.47,.56);
		const double Yaw=FMath::Atan2(A.Y,A.X)+FMath::FindDeltaAngleRadians(FMath::Atan2(A.Y,A.X),FMath::Atan2(B.Y,B.X))*Over;
		const double Out=A.Size2D()+(R.Reach-A.Size2D())*FMath::SmoothStep(0.,.25,Over)+(B.Size2D()-R.Reach)*FMath::SmoothStep(.65,1.,Over);
		const FVector2D Hand(Out,FMath::Lerp(A.Z,B.Z,Over)+R.Lift*Up+R.Wrist.Y-R.Tip),D=Hand-Shoulder,Upper=R.Elbow-Shoulder,Lower=R.Wrist-R.Elbow;
		const double L1=Upper.Size(),L2=Lower.Size(),L=D.Size();
		const double Rise=FMath::Atan2(D.Y,D.X)+FMath::Acos(FMath::Clamp((L1*L1+L*L-L2*L2)/(2*L1*L),-1.,1.));
		const FVector2D Bend=Shoulder+FVector2D(FMath::Cos(Rise),FMath::Sin(Rise))*L1;
		const double Fore=FMath::Atan2(Hand.Y-Bend.Y,Hand.X-Bend.X);
		const FQuat Round(FVector::ZAxisVector,Yaw);
		auto Set=[&](int32 K,FVector2D At,double Turn)
		{
			if (auto* M=V.Lumps[Side*5+K].Get()) M->SetRelativeLocationAndRotation(R.Foot+Round.RotateVector(FVector(At.X,0,At.Y)),Round*FQuat(FVector::YAxisVector,-Turn));
		};
		Set(0,FVector2D(0,28),0);
		Set(1,Shoulder,Rise-FMath::Atan2(Upper.Y,Upper.X));
		Set(2,Bend,Fore-FMath::Atan2(Lower.Y,Lower.X));
		Set(3,Hand,0);
		Set(4,FVector2D(Hand.X,Hand.Y-R.Wrist.Y+R.Tip),0);
		const bool Holds=T>.07&&T<.45;
		if (auto* M=V.Lumps[Side*5+4].Get();M&&M->GetVisibleFlag()!=Holds) M->SetVisibility(Holds);
	}
	// The big oil well: how far its beam leans while the crank stands at T (Art/blender/crankturn.py, pose). The arms reach from the pin of the crank to the tail
	// of the beam; Pin and Tail are where those are, x and z.
	static double Beam(double T,FVector2D& Pin,FVector2D& Tail)
	{
		constexpr double Hub=504,TailX=-116,TailZ=-40,Reach=348;
		Pin=FVector2D(-84-32*FMath::Cos(T),116+32*FMath::Sin(T));
		const double Dz=Pin.Y-Hub,D=FMath::Sqrt(Pin.X*Pin.X+Dz*Dz),R=FMath::Sqrt(TailX*TailX+TailZ*TailZ);
		const double At=FMath::Atan2(Dz,Pin.X)-FMath::Acos(FMath::Clamp((R*R+D*D-Reach*Reach)/(2*R*D),-1.,1.));
		Tail=FVector2D(R*FMath::Cos(At),Hub+R*FMath::Sin(At));
		return FMath::FindDeltaAngleRadians(FMath::Atan2(TailZ,TailX),At); // more than nought: the head is up
	}
	const FVector Ram(0,0,162),Guard(0,96,208),Melt(110,0,98),Mould(135,0,62),Bars(113,0,62.6); // where they rest, as Art/blender/bigworks.py cuts them off
}

// How the machine of a kind looks that is built now. The small miner is what older saves have standing.
FName UGenesisSession::Shape(FName K,bool bBig)
{
	if (K=="PlayerHouse") return bBig&&Model("BigHouse")?FName("BigHouse"):K;
	if (const auto* L=bBig?Large(K):nullptr;L&&Model(L->Look)) return L->Look;
	return K=="Miner"&&bBig&&Model("MinerBig")&&Model("MinerHead")&&Model("MinerAuger")?FName("MinerBig"):K;
}
FName UGenesisSession::Shown(FName K) const
{
	if (K=="PlayerHouse") return Models.FindRef("BigHouse")?FName("BigHouse"):K;
	if (const auto* L=Large(K);L&&Models.FindRef(L->Look)) return L->Look;
	return K=="Miner"&&Models.FindRef("MinerBig")&&Models.FindRef("MinerHead")&&Models.FindRef("MinerAuger")?FName("MinerBig"):K;
}
// The machines of a factory at their real size, as soon as their models are there. What stands in an older save keeps its small body and its belts.
const UGenesisSession::FGXLarge* UGenesisSession::Large(FName K)
{
	static const FGXLarge List[]={{"Smelter","SmelterBig",150,FVector(-54,186,112),FVector(-108,-142,560)},{"Assembler","AssemblerBig",150,FVector(-54,186,112),FVector::ZeroVector},{"Press","PressBig",68,FVector(-54,148,66),FVector::ZeroVector},
		// the power plants: fuel or coal, or water, comes in first, then the water of the coal plant, then the filters
		{"FuelGen","FuelGenBig",404,FVector(0,205,112),FVector(296,-58,452),1.6f,{44,64,-118}},{"CoalGen","CoalGenBig",346,FVector(0,205,112),FVector(-20,-136,808),1.6f,{10,-75,-160}},
		{"Bio","BioGenBig",406,FVector(40,205,112),FVector(366,-120,440),1.4f,{118,64,-64}},{"Fusion","FusionBig",446,FVector(100,315,112),FVector::ZeroVector,1,{40,64,-64}},
		// the batteries: no belt goes to them
		{"Battery","BatteryBig",0,FVector(23,82,112),FVector::ZeroVector},{"BatteryS","BatterySBig",0,FVector(24,104,112),FVector::ZeroVector},{"BatteryH","BatteryHBig",0,FVector(32,-29.5,31),FVector::ZeroVector},
		// the synthesiser, the servers, the oil well, the pump, the refinery (coal and filters come in on either side of its way out), the tank and the wind turbine: their sockets stand at the edge of the skid
		{"Synth","SynthBig",150,FVector(130,186,112),FVector::ZeroVector},{"Server","ServerBig",150,FVector(130,186,112),FVector::ZeroVector},{"OilRig","OilRigBig",230,FVector(212,142,112),FVector::ZeroVector},
		{"Pump","PumpBig",150,FVector(134,142,112),FVector::ZeroVector},{"Refinery","RefineryBig",150,FVector(130,186,112),FVector(122,-168,726),1.4f,{0,66.5,-66.5}},{"Tank","TankBig",150,FVector(134,-142,112),FVector::ZeroVector,1,{0,66.5,-66.5},154},{"Windmill","WindmillBig",0,FVector(-104,92,112),FVector::ZeroVector},
		// what parts, joins and sorts the belts: as wide as the small ones, so that they go into a running belt the same way; the wire is held where it was (Socket)
		{"Splitter","SplitterBig",68,FVector(-50,57,82),FVector::ZeroVector},{"Merger","MergerBig",68,FVector(-50,57,82),FVector::ZeroVector},{"Sorter","SorterBig",68,FVector(-50,57,82),FVector::ZeroVector},
		// the booster pump, the sawmill and the drone port
		{"Booster","BoosterBig",150,FVector(134,-142,112),FVector::ZeroVector},{"Forester","ForesterBig",150,FVector(-54,180,112),FVector::ZeroVector},{"DronePort","DronePortBig",150,FVector(96,-144,112),FVector::ZeroVector}};
	for (const auto& L:List) if (L.Kind==K) return &L;
	return nullptr;
}
// Art/blender: each piece is drawn round the point it turns about, and here is where that lies on its machine.
TConstArrayView<UGenesisSession::FGXPiece> UGenesisSession::Pieces()
{
	static const FVector O=FVector::ZeroVector;
	static const FGXPiece List[]={
		{"Synth","SynthReady",O,false},{"Synth","SynthRun",O,false},{"Synth","SynthHead",FVector(-27,0,172),true},{"Synth","SynthFanA",FVector(-52,-34,351),false},{"Synth","SynthFanB",FVector(52,-34,351),false},{"Synth","SynthGlass",O,false},
		{"Server","ServerReady",O,false},{"Server","ServerRun",O,false},{"Server","ServerCarriage",FVector(-8,61,118),false},{"Server","ServerFanA",FVector(-105,-12,259),false},{"Server","ServerFanB",FVector(-35,-12,259),false},{"Server","ServerFanC",FVector(35,-12,259),false},{"Server","ServerFanD",FVector(105,-12,259),false},{"Server","ServerGlass",O,false},
		{"OilRig","OilRigReady",O,false},{"OilRig","OilRigRun",O,false},{"OilRig","OilRigCrank",FVector(-84,0,116),true},{"OilRig","OilRigArms",FVector(-116,0,464),true},{"OilRig","OilRigBeam",FVector(0,0,504),true},{"OilRig","OilRigRod",FVector(116,0,0),true},
		{"Pump","PumpReady",O,false},{"Pump","PumpRun",O,false},{"Pump","PumpShaft",FVector(-46,22,149),false},{"Pump","PumpFan",FVector(-46,22,315),false},
		{"Refinery","RefineryReady",O,false},{"Refinery","RefineryRun",O,false},{"Refinery","RefineryWheel",FVector(-85.5,96,66),false},{"Refinery","RefineryFan",FVector(92,60,316),false},
		{"Tank","TankReady",O,false},{"Tank","TankRun",O,false},{"Tank","TankPointer",FVector(136,-85,90),false},{"Tank","TankLevel",FVector(136,-85,90),false},
		{"Windmill","WindReady",O,false},{"Windmill","WindRun",O,false},{"Windmill","WindRotor",FVector(146,0,1198),true},{"Windmill","WindBeacon",O,false},
		{"Splitter","SplitReady",O,false},{"Splitter","SplitRun",O,false},{"Splitter","SplitArm",FVector(0,0,163),false},
		{"Merger","MergeReady",O,false},{"Merger","MergeRun",O,false},{"Merger","MergeRollL",FVector(44,-34,94),false},{"Merger","MergeRollR",FVector(44,34,94),false},
		{"Sorter","SortReady",O,false},{"Sorter","SortRun",O,false},
		{"Booster","BoosterReady",O,false},{"Booster","BoosterRun",O,false},{"Booster","BoosterShaft",FVector(0,-46,100),false},
		{"Forester","WoodReady",O,false},{"Forester","WoodRun",O,false},{"Forester","WoodSaw",FVector(72,0,128),false},{"Forester","WoodCrane",FVector(-47,-71,323),true},
		{"DronePort","PortReady",O,false},{"DronePort","PortRun",O,false},{"DronePort","PortLift",FVector(-35,22,62),false}};
	return List;
}
// The foundation of a longer one goes deeper.
double UGenesisSession::Rests(FName Look) const
{
	const auto* M=Models.Find(Look);
	const double Long=M&&*M?FMath::Max((*M)->GetBounds().BoxExtent.X,(*M)->GetBounds().BoxExtent.Y):0;
	return Long>450?80:Long>250?45:22;
}
// ---- the beds
// Lies the ground here well enough? Then how the bed lies on it: half as steep as the ground, since the miner on it stands upright.
bool UGenesisSession::LodeLie(FVector P,float Heading,FTransform& Lie) const
{
	using namespace WWLode;
	double Ring[24],East=0,South=0;
	for (int32 I=0;I<24;I++)
	{
		const double Far=I<8?Wide:I<16?200:100;
		const FVector Out=FRotator(0,45.f*(I%8),0).Vector()*Far,At=Land(P+Out);
		if (At.Z<-1000000||InWater(At)) return false;
		Ring[I]=At.Z-P.Z;
		if (I<8) {East+=Out.X*Ring[I]/(4*Far*Far);South+=Out.Y*Ring[I]/(4*Far*Far);}
	}
	if (East*East+South*South>Steep*Steep) return false;
	double Lift=0;
	for (int32 I=0;I<24;I++)
	{
		const double Far=I<8?Wide:I<16?200:100;
		const FVector Out=FRotator(0,45.f*(I%8),0).Vector()*Far;
		const double Off=Ring[I]-(East*Out.X+South*Out.Y);
		if (FMath::Abs(Off)>(I<8?30:18)) return false;
		if (I>=8) Lift=FMath::Max(Lift,Ring[I]-.5*(East*Out.X+South*Out.Y)-8); // no hump of the ground stands up through the rock
	}
	const FVector Up=FVector(-East*.5,-South*.5,1).GetSafeNormal();
	Lie=FTransform(FQuat::FindBetweenNormals(FVector::UpVector,Up)*FRotator(0,Heading,0).Quaternion(),P+FVector(0,0,FMath::Min(Lift,10.)));
	return true;
}
// Once, when everything else has been set out. The places come from the map alone, never from what the player has built, so that
// they are the same each time; one that something older stands on is left bare.
void UGenesisSession::LayLodes()
{
	using namespace WWLode;
	Lodes.Reset();
	if (Slot!=TEXT("Genesis_FirVale")||!AWWIsland::Of(C)) return;
	TArray<FVector4> Rocks; // what lies there already: middle, and how near a bed may come
	for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A) if (A->Tags.Contains("Rim")) Rocks.Add(FVector4(A->GetActorLocation(),190+90*A->GetActorScale3D().X));
	for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A) Rocks.Add(FVector4(A->GetActorLocation(),A->Item=="Wood"?230:200+110*A->GetActorScale3D().X));
	auto Clear=[&](FVector P)
	{
		if (Rocks.ContainsByPredicate([&](const FVector4& R){return FVector::DistSquared2D(FVector(R),P)<R.W*R.W;})) return false;
		const auto* Brook=AWWStream::Of(C,P);
		return !(Brook&&Brook->By(P,Wide+40))&&!OnTrail(P,150);
	};
	struct FLay{FName Item;FTransform Lie;};
	TArray<FLay> Lay;
	auto Free=[&](FVector P){return !Lay.ContainsByPredicate([&](const FLay& L){return FVector::DistSquared2D(L.Lie.GetLocation(),P)<Apart*Apart;});};

	// Clay is dug from the bank by hand; beside each bank, where the ground is level, is now a bed of it too. They come last in the
	// list: the miners of older saves know their beds by the place.
	const int32 Before=Deposits.Num();
	int32 Banks=0;
	if (Model("LodeClay")) for (const FVector& Bank:ClayAt)
	{
		if (Deposits.ContainsByPredicate([&](const FGXDeposit& D){return D.Item=="Clay"&&FVector::DistSquared2D(D.Pos,Bank)<FMath::Square(D.Radius+100.);})) continue;
		Banks++;
		bool bFound=false;
		for (int32 I=0;I<72&&!bFound;I++) // round it, further out each time
		{
			const FVector P=Land(Bank+FRotator(0,30.f*(I%12)+11*(I/12),0).Vector()*(520+190*(I/12)));
			FTransform Lie;
			if (P.Z<-1000000||FVector::DistSquared2D(P,Origin)<1300.*1300||!Clear(P)||!Free(P)||!LodeLie(P,FRandomStream(I).FRandRange(0.f,360.f),Lie)) continue;
			if (Deposits.ContainsByPredicate([&](const FGXDeposit& D){return FVector::DistSquared2D(D.Pos,P)<FMath::Square(D.Radius+400.);})) continue;
			Deposits.Add({"Clay",P,430});
			Lay.Add({"Clay",Lie});
			bFound=true;
		}
		if (!bFound) UE_LOG(LogTemp,Warning,TEXT("GENESIS no level place for a bed of clay by the bank at %s"),*Bank.ToCompactString());
	}
	for (int32 N=0;N<Before;N++)
	{
		const FGXDeposit D=Deposits[N];
		if (D.Item=="Oil"||D.Key=="ShaftBed"||!Model(*(TEXT("Lode")+D.Item.ToString()))) continue;
		FRandomStream R(int32(D.Pos.X)*7^int32(D.Pos.Y));
		int32 Here=0;
		// The middle first, then rings; a small deposit has one, a wide one half a dozen.
		const int32 Most=D.Radius>1200?6:D.Radius>800?4:2;
		for (int32 I=0;I<60&&Here<Most;I++)
		{
			const double Far=FMath::Max(0.,FMath::Min(1.,(I+R.FRand())/36.))*FMath::Max(0.,D.Radius*.92-Wide*.6);
			const FVector P=Land(D.Pos+FRotator(0,R.FRandRange(0.f,360.f),0).Vector()*Far);
			const float Heading=R.FRandRange(0.f,360.f);
			FTransform Lie;
			if (P.Z<-1000000||FMath::Abs(P.Z-D.Pos.Z)>900||!Clear(P)||!Free(P)||!LodeLie(P,Heading,Lie)) continue;
			Lay.Add({D.Item,Lie});Here++;
		}
		if (!Here) UE_LOG(LogTemp,Display,TEXT("GENESIS no bed of rock fits into the deposit of %s at %s"),*D.Item.ToString(),*D.Pos.ToCompactString());
	}
	// Every place was measured before the first was laid, or one would lie on the rim of another.
	for (const auto& L:Lay)
	{
		const FVector P=L.Lie.GetLocation();
		const FVector Seat1=P+FVector(0,0,Seat);
		bool bHeld=false;
		EachPiece([&](const FGXUnit& U){bHeld|=FVector::DistSquared2D(U.Pos,P)<460.*460&&!(U.Big&&FVector::DistSquared2D(U.Pos,Seat1)<150.*150)&&FMath::Abs(U.Pos.Z-P.Z)<700;});
		if (bHeld) continue;
		auto* A=Spawn(*(TEXT("Lode")+L.Item.ToString()),P,0);
		A->SetActorTransform(L.Lie);
		A->Tags.Add("Lode");
		ClearWood(P,Wide-60);
		ALandscapeProxy::AddExclusionBox(A,FBox(P-FVector(240,240,100),P+FVector(240,240,100))); // the land's own grass; what stands in the cracks at the rim may stay
		Lodes.Add({L.Item,Seat1,A});
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS lodes: %d of %d places, %d of %d clay banks have one"),Lodes.Num(),Lay.Num(),Deposits.Num()-Before,Banks);
	TArray<FVector> Laid;
	for (const auto& L:Lay) Laid.Add(L.Lie.GetLocation());
	HandStones(Laid);
}
// Copper and iron are broken by hand before there is a miner. The beds near the camp have stones for that (FindBeds); the rich ones far out and those of
// the island had only big ones, and whoever followed the compass to one of them went home with nothing. It comes after the lodes: they lie where they did.
void UGenesisSession::HandStones(const TArray<FVector>& Laid)
{
	constexpr int32 Many=8;
	TArray<AStaticMeshActor*> Rims;
	for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A)
	{
		if (A->Tags.Contains("Rich")) A->Tags.AddUnique("Rim");
		if (A->Tags.Contains("Rim")) Rims.Add(*A);
	}
	TArray<FVector4> Rocks; // middle, and how near a small one may come
	TArray<TPair<FName,FVector>> Soft;
	for (const auto* A:Rims) Rocks.Add(FVector4(A->GetActorLocation(),90+90*A->GetActorScale3D().X));
	for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
	{
		Rocks.Add(FVector4(A->GetActorLocation(),A->Item=="Wood"?130:90+110*A->GetActorScale3D().X));
		Soft.Emplace(A->Item,A->GetActorLocation());
	}
	for (const auto& D:Deposits)
	{
		if ((D.Item!="CopperOre"&&D.Item!="IronOre")||D.Key=="ShaftBed") continue;
		int32 Here=0;
		for (const auto& One:Soft) Here+=One.Key==D.Item&&FVector::DistSquared2D(One.Value,D.Pos)<FMath::Square(D.Radius*1.2);
		if (auto* Mesh=Model(*(TEXT("Outcrop")+D.Item.ToString()));Mesh&&Here<3)
			for (int32 I=0;I<Many;I++)
			{
				// The places come from the map alone, as those of the lodes do: what has been broken is known by where it stood.
				FRandomStream R(int32(D.Pos.X)*13^int32(D.Pos.Y)*5^(I*7919));
				for (int32 Try=0;Try<24;Try++)
				{
					const FVector P=Land(D.Pos+FRotator(0,360.f*I/Many+R.FRandRange(-20.f,20.f),0).Vector()*D.Radius*R.FRandRange(Try<12?.76f:.45f,.9f));
					const float Size=R.FRandRange(.42f,.6f),Heading=R.FRandRange(0.f,360.f);
					if (P.Z<-1000000||InWater(P)||OnTrail(P,150)) continue;
					if (const auto* Brook=AWWStream::Of(C,P);Brook&&Brook->By(P,170)) continue;
					if (Rocks.ContainsByPredicate([&](const FVector4& Q){return FVector::DistSquared2D(FVector(Q),P)<Q.W*Q.W;})) continue;
					if (Laid.ContainsByPredicate([&](const FVector& Q){return FVector::DistSquared2D(Q,P)<FMath::Square(WWLode::Wide+60);})) continue;
					Rocks.Add(FVector4(P,150));
					bool bHeld=false; // something of the player's stands there: that one is left out
					EachPiece([&](const FGXUnit& U){bHeld|=FVector::DistSquared2D(U.Pos,P)<(U.Big?700.*700:300.*300)&&FMath::Abs(U.Pos.Z-P.Z)<700;});
					if (bHeld) break;
					const FTransform At(FRotator(0,Heading,0),P-FVector(0,0,14*Size+Dip(P,85*Size)),FVector(Size));
					auto* N=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),At,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
					N->Mesh->SetStaticMesh(Mesh);
					N->Item=D.Item;N->RequiredTool=EWWTool::Pickaxe;N->Hits=6;N->YieldPerHit=1;N->TrunkRadius=0;N->FallSeconds=0;
					N->FinishSpawning(At);
					Here++;
					break;
				}
			}
		if (Here<3) {UE_LOG(LogTemp,Warning,TEXT("GENESIS only %d stones for the pickaxe in the bed of %s at %s"),Here,*D.Item.ToString(),*D.Pos.ToCompactString());}
		else for (auto* A:Rims) if (FVector::DistSquared2D(A->GetActorLocation(),D.Pos)<FMath::Square(D.Radius*1.2)) A->Tags.AddUnique("Small"); // there are small ones beside it
	}
}
bool UGenesisSession::LodeTaken(const FGXLode& L) const
{
	bool bAny=false; // a planned one holds its bed too
	EachPiece([&](const FGXUnit& U){bAny|=U.Kind=="Miner"&&FVector::DistSquared2D(U.Pos,L.Seat)<200.*200;});
	return bAny;
}
// The bed of rock that a miner in hand goes to by itself: free, within reach, and nearest to where the player looks. It stays there while
// he looks about; only another bed that he turns to, or walking away, lets go.
const UGenesisSession::FGXLode* UGenesisSession::LodeAhead() const
{
	const FVector Eye=C->Camera->GetComponentLocation(),Look=C->Camera->GetForwardVector();
	const FGXLode* Best=nullptr;
	double Most=.45; // the cosine: some sixty degrees to each side
	for (const auto& L:Lodes)
	{
		const FVector Off=L.Seat-Eye;
		if (Off.SizeSquared()>FMath::Square(WWLode::Pull)) continue;
		const double Flat1=Off.Size2D(),Ahead=Flat1<250?1:(Off.GetSafeNormal2D()|Look.GetSafeNormal2D()); // standing on it is near enough
		if (Ahead<=Most||LodeTaken(L)) continue;
		Most=Ahead;Best=&L;
	}
	return Best;
}
const UGenesisSession::FGXLode* UGenesisSession::LodeFor(FVector P) const
{
	const FGXDeposit* D=DepositAt(P);
	const FGXLode* Best=nullptr;
	double Near=1e18;
	for (const auto& L:Lodes)
	{
		const double Off=FVector::DistSquared2D(L.Seat,P);
		if (Off>=Near||(Off>FMath::Square(WWLode::Wide)&&(!D||L.Item!=D->Item||FVector::DistSquared2D(L.Seat,D->Pos)>FMath::Square(double(D->Radius))))||LodeTaken(L)) continue;
		Near=Off;Best=&L;
	}
	return Best;
}
// The nearest free one to a rock that no pickaxe breaks, and how far from the player it is.
const UGenesisSession::FGXLode* UGenesisSession::LodeBy(FVector P,double& Off) const
{
	const FGXLode* Best=nullptr;
	double Near=6000;
	for (const auto& L:Lodes) if (const double Far=FVector::Dist2D(L.Seat,P);Far<Near&&!LodeTaken(L)) {Near=Far;Best=&L;}
	if (Best) Off=FVector::Dist2D(Best->Seat,C->GetActorLocation());
	return Best;
}
// Does something that is not a miner stand on a bed here? It would be in the way of one.
const UGenesisSession::FGXLode* UGenesisSession::LodeUnder(FVector P,double Reach) const
{
	return Lodes.FindByPredicate([&](const FGXLode& L){return FVector::DistSquared2D(L.Seat,P)<FMath::Square(WWLode::Wide*.8+Reach)&&FMath::Abs(L.Seat.Z-P.Z)<150;});
}
bool UGenesisSession::Lode(const AActor* A) const {return A&&A->ActorHasTag("Lode");}

// ---- the miner at work
void UGenesisSession::DressMiner(const FGXUnit& U,FGXVisual& V)
{
	using namespace WWLode;
	const FRotator Face(0,U.Yaw,0);
	V.Part=Spawn("MinerHead",U.Pos+Face.RotateVector(FVector(Hole,0,0)),U.Yaw,false);
	auto* Head=V.Part->GetStaticMeshComponent();
	V.Turns=Fix(V.Part.Get(),Model("MinerAuger"),FTransform::Identity);
	Head->SetCastShadow(true);
	if (Model("MinerWheel")) V.Wheel=Fix(V.Body.Get(),Model("MinerWheel"),FTransform(FVector(101,-57,96)));
	V.Lumps.Reset();
	for (int32 I=0;I<Lumps;I++)
	{
		auto* M=Fix(V.Body.Get(),Model(U.Mined()),FTransform(FRotator(37*I,71*I,0),FVector::ZeroVector,FVector(1)));
		M->SetVisibility(false);
		V.Lumps.Add(M);
	}
	V.Drill=FMath::Frac(U.Id*.37f); // no two in step
}
// The drill bites its way down, turning, and comes up again quickly; the ore rides up the trough; dust stands over the hole.
void UGenesisSession::Drill(float Dt)
{
	using namespace WWLode;
	const FVector Eye=C->Camera->GetComponentLocation();
	const bool bDust=UWWUserSettings::Get()->GetVisualEffectQuality()>0;
	DustClock+=Dt;
	const bool bPuff=bDust&&DustClock>.45f;
	if (bPuff) DustClock=0;
	TArray<TPair<double,int32>> Dusty;
	for (int32 I:S->Machines)
	{
		if (!Bodies.IsValidIndex(I)||!S->Units.IsValidIndex(I)||!S->Units[I].Big||S->Units[I].Kind!="Miner") continue;
		const auto& U=S->Units[I];
		auto& V=Bodies[I];
		auto* Head=V.Part.Get();
		if (!Head||!V.Turns.IsValid()) continue;
		const double Off=FVector::DistSquared(U.Pos,Eye);
		const bool Near=Off<4000.*4000,Runs=U.Live&&U.Busy;
		auto* Case=Head->GetStaticMeshComponent();
		if (bool(Case->CastShadow)!=Near) {Case->SetCastShadow(Near);V.Turns->SetCastShadow(Near);}
		const bool Rides=Near&&Off<3000.*3000;
		if (V.Lumps.Num()&&V.Lumps[0].IsValid()&&V.Lumps[0]->GetVisibleFlag()!=Rides) for (auto& M:V.Lumps) if (M.IsValid()) M->SetVisibility(Rides);
		if (!Runs||Off>12000.*12000) continue; // from so far away nobody sees it turn
		V.Drill=FMath::Frac(V.Drill+Dt/11);
		const float Down=V.Drill<.8f?FMath::Pow(V.Drill/.8f,.85f):1-FMath::SmoothStep(0.f,1.f,(V.Drill-.8f)/.2f);
		const bool Bites=V.Drill<.8f;
		const FRotator Face(0,U.Yaw,0);
		const FVector Hole1=U.Pos+Face.RotateVector(FVector(Hole,0,0));
		const float Shake=Near&&Bites?.35f*FMath::Sin(S->Time*61+U.Id):0; // it does not go through rock quietly
		Head->SetActorLocation(Hole1-FVector(0,0,Plunge*Down)+Face.RotateVector(FVector(0,Shake,0)));
		V.Turns->AddLocalRotation(FRotator(0,Dt*(Bites?310:120),0));
		if (Near&&V.Wheel.IsValid()) V.Wheel->AddLocalRotation(FRotator(-Dt*410,0,0));
		if (Rides)
		{
			// From the hole to the mouth of the crusher, as the trough of the model lies.
			const FVector A(Hole+40,0,31),B(88,0,130);
			V.Ride=FMath::Frac(V.Ride+Dt*U.Rate()*.28f);
			for (int32 J=0;J<V.Lumps.Num();J++) if (V.Lumps[J].IsValid())
			{
				const float T=FMath::Frac(V.Ride+float(J)/Lumps);
				V.Lumps[J]->SetRelativeLocation(FMath::Lerp(A,B,T)+FVector(0,((J*5)%7-3)*2.2,0));
				const float Size=FMath::Min(1.f,FMath::Min(T,1-T)*9)*(.75f+.09f*((J*3)%5)); // comes out of the hole and goes into the mouth, not out of nothing
				V.Lumps[J]->SetRelativeScale3D(FVector(FMath::Max(.01f,Size)));
			}
		}
		if (bPuff&&Bites&&Near) Dusty.Emplace(Off,I);
	}
	Dusty.Sort([](const auto& A,const auto& B){return A.Key<B.Key;});
	for (int32 N=0;N<FMath::Min(3,Dusty.Num());N++)
	{
		const auto& U=S->Units[Dusty[N].Value];
		const FName Of=U.Mined();
		const FLinearColor Dust=Of=="Coal"?FLinearColor(.05f,.05f,.05f,.16f):Of=="IronOre"?FLinearColor(.36f,.20f,.13f,.13f):Of=="Clay"?FLinearColor(.42f,.24f,.15f,.12f):Of=="Sulfur"?FLinearColor(.62f,.54f,.22f,.12f):Of=="Salt"||Of=="Quartz"?FLinearColor(.74f,.72f,.69f,.12f):FLinearColor(.44f,.39f,.32f,.12f);
		WWPuff(C,U.Pos+FRotator(0,U.Yaw,0).RotateVector(FVector(Hole+FMath::FRandRange(-26.f,26.f),FMath::FRandRange(-26.f,26.f),24)),Dust,1.25f,2,.6f);
	}
}
// Are the robots of the big assembler there, and the cell without them?
bool UGenesisSession::Robotic()
{
	if (!Model("AssemblerBigCell")) return false;
	for (const TCHAR* K:WWLode::Joints) for (const TCHAR* Side:{TEXT("A"),TEXT("B")}) if (!Model(FName(*FString::Printf(TEXT("Big%s%s"),K,Side)))) return false;
	return true;
}
// The press and the smelter of real size: what moves on them while they work. Models that have not been brought in are left out, and the machine stands as it is.
void UGenesisSession::DressWorks(const FGXUnit& U,FGXVisual& V)
{
	using namespace WWLode;
	auto Set=[&](TWeakObjectPtr<UStaticMeshComponent>& To,FName K,FVector At){if (auto* Mesh=Model(K)) To=Fix(V.Body.Get(),Mesh,FTransform(At));};
	V.Lumps.Reset();
	V.Drill=V.Ride=0;
	if (U.Kind=="Assembler"&&Robotic())
	{
		V.Body->GetStaticMeshComponent()->SetStaticMesh(Model("AssemblerBigCell")); // the same without its two robots
		V.Lumps.SetNum(10);
		for (int32 I=0;I<10;I++) Set(V.Lumps[I],FName(*FString::Printf(TEXT("Big%s%s"),Joints[I%5],I<5?TEXT("A"):TEXT("B"))),FVector::ZeroVector);
		V.Drill=FMath::Frac(U.Id*.37f); // no two in step
		for (int32 I=0;I<2;I++) Swing(V,I,FMath::Frac(V.Drill+.5*I));
	}
	if (U.Kind=="Press") {Set(V.Turns,"PressRam",Ram);Set(V.Wheel,"PressGuard",Guard);}
	if (Plant(U)) // the fans on the roof, the flywheel, the lid of the stack; the lamps that stand ready, that show it runs, and the beacon (RunGen, GenesisFactory.cpp)
	{
		V.Lumps.SetNum(5);
		if (U.Kind=="FuelGen") {Set(V.Turns,"FuelGenFanA",FVector(-186,-62,349));Set(V.Lumps[0],"FuelGenFanB",FVector(-52,-62,349));Set(V.Wheel,"FuelGenWheel",FVector(194,-40,110));Set(V.Lumps[1],"FuelGenFlap",FVector(312,-58,453));}
		if (U.Kind=="CoalGen") {Set(V.Turns,"CoalGenFan",FVector(244,-90,302));Set(V.Wheel,"CoalGenWheel",FVector(192,-34,124));}
		if (U.Kind=="Bio") {Set(V.Turns,"BioGenFan",FVector(296,-6,312));Set(V.Wheel,"BioGenWheel",FVector(220,-26,92));}
		if (U.Kind=="Fusion") Set(V.Turns,"FusionFan",FVector(322,-60,402));
		const FString Its=U.Kind=="Bio"?FString(TEXT("BioGen")):U.Kind.ToString();
		int32 N=2;
		for (const TCHAR* Lamps:{TEXT("Ready"),TEXT("Run"),TEXT("Beacon")}) Set(V.Lumps[N++],FName(*(Its+Lamps)),FVector::ZeroVector);
		V.Pace=0;V.Newest=-99;
	}
	if (UGenesisSave::Packs(U.Kind)) // its fans (the small one for the house has none), the lamp that says it is on the net, and five that show how full it is, a fifth each
	{
		V.Lumps.SetNum(7);
		if (U.Kind=="BatteryS") {Set(V.Turns,"BatterySFanA",FVector(-150,-13,274));Set(V.Lumps[0],"BatterySFanB",FVector(150,-13,274));}
		else if (U.Kind=="Battery") Set(V.Turns,"BatteryFan",FVector(-72,-10,238));
		const FString Its=U.Kind.ToString();
		Set(V.Lumps[1],FName(*(Its+TEXT("Ready"))),FVector::ZeroVector);
		for (int32 I=1;I<6;I++) Set(V.Lumps[I+1],FName(*FString::Printf(TEXT("%sCharge%d"),*Its,I)),FVector::ZeroVector);
		V.Pace=0;V.Newest=-99;V.Drill=U.Fuel;
	}
	if (Kitted(U))
	{
		for (const auto& P:Pieces()) if (P.Of==U.Kind) {auto& M=V.Lumps.AddDefaulted_GetRef();Set(M,P.Look,P.At);if (P.bCasts&&M.IsValid()) M->SetCastShadow(true);}
		V.Pace=0;V.Newest=-99;
		V.Ride=U.Gone;
		V.Drill=UGenesisSave::Relay(U.Kind)||U.Kind=="Forester"||U.Kind=="DronePort"?0:U.Kind=="Tank"?float(WWStacks::Count(U.Input,U.Input.IsEmpty()?FName():U.Input[0].Item))/UGenesisSave::TankRoom:FMath::Fmod(U.Id*1.7f,2*PI); // no two in step
		if (U.Kind=="Windmill"&&V.Lumps[2].IsValid()) V.Lumps[2]->SetRelativeRotation(FQuat(FVector::XAxisVector,V.Drill));
		RunKit(U,V,0);
	}
	// What fills a slope under the long ones (Art/blender/footings.py). On a deck it would hang out below.
	if (U.Kind=="BatteryS"||Plant(U))
	{
		const bool bDeck=S->Units.ContainsByPredicate([&](const FGXUnit& D){const FVector At=FRotator(0,D.Yaw,0).UnrotateVector(U.Pos-D.Pos);return D.Kind=="Platform"&&FMath::Abs(At.X)<=400&&FMath::Abs(At.Y)<=400&&FMath::Abs(At.Z)<30;});
		if (auto* Mesh=bDeck?nullptr:Model(FName(*((U.Kind=="Bio"?FString(TEXT("BioGen")):U.Kind.ToString())+TEXT("Foot"))))) Fix(V.Body.Get(),Mesh,FTransform::Identity);
	}
	if (U.Kind!="Smelter") return;
	Set(V.Turns,"SmelterStream",Melt);Set(V.Wheel,"SmelterGate",Mould);Set(V.Lumps.AddDefaulted_GetRef(),"SmelterBars",Bars);
	if (V.Turns.IsValid()) V.Turns->SetVisibility(false);
	if (V.Lumps[0].IsValid()) V.Lumps[0]->SetVisibility(false);
}
void UGenesisSession::DressRig(const FGXUnit& U,FGXVisual& V)
{
	auto *Crank=Model("OilCrank"),*Arms=Model("OilArms"),*Rod=Model("OilRod");
	if (!Crank||!Arms||!Rod||!V.Part.IsValid()) return;
	V.Turns=WWLode::Fix(V.Body.Get(),Crank,FTransform(FVector(-42,0,58)));
	V.Wheel=WWLode::Fix(V.Body.Get(),Arms,FTransform::Identity);
	V.Lumps.Reset();V.Lumps.Add(WWLode::Fix(V.Body.Get(),Rod,FTransform::Identity));
	V.Drill=FMath::Fmod(U.Id*1.7f,2*PI);V.Ride=0; // no two in step
	RunRig(U,V,0);
}
// The crank turns once in three seconds, two arms carry its round to the tail of the beam, and the head of that lifts the rod out of the well and lets it down.
// What the lengths are, Art/blender/works.py says; at every moment the joints meet.
void UGenesisSession::RunRig(const FGXUnit& U,FGXVisual& V,float Dt)
{
	V.Ride=FMath::FInterpConstantTo(V.Ride,U.Live?1.f:0.f,Dt,.6f); // it is heavy: it takes a second and a half to run up and to stand
	if ((Dt>0&&V.Ride<=0)||!V.Part.IsValid()||V.Lumps.IsEmpty()||!V.Lumps[0].IsValid()||!V.Wheel.IsValid()) return;
	V.Drill=FMath::Fmod(V.Drill+Dt*V.Ride*2*PI/3,2*PI);
	constexpr double TailX=-58,TailZ=-20,Hub=252,Arm=174.7; // the tail joint from the bearing of the beam, how high that is, how long the arms are
	const double Px=-42+16*FMath::Sin(V.Drill),Pz=58+16*FMath::Cos(V.Drill),Dz=Pz-Hub,D=FMath::Sqrt(Px*Px+Dz*Dz),R=FMath::Sqrt(TailX*TailX+TailZ*TailZ);
	const double At=FMath::Atan2(Dz,Px)-FMath::Acos(FMath::Clamp((R*R+D*D-Arm*Arm)/(2*R*D),-1.,1.));
	const double Tip=-FMath::FindDeltaAngleRadians(FMath::Atan2(TailZ,TailX),At); // how far the head is down
	const double Tx=R*FMath::Cos(At),Tz=Hub+R*FMath::Sin(At);
	V.Turns->SetRelativeRotation(FQuat(FVector::YAxisVector,V.Drill));
	V.Wheel->SetRelativeLocationAndRotation(FVector(Tx,0,Tz),FQuat(FVector::YAxisVector,FMath::Atan2(Tx-Px,Tz-Pz)));
	V.Lumps[0]->SetRelativeLocation(FVector(58,0,-58*Tip));
	V.Part->SetActorRotation(FRotator(0,U.Yaw,0).Quaternion()*FQuat(FVector::YAxisVector,Tip));
}
// The large synthesiser, servers, oil well, pump, refinery, tank and wind turbine, and what parts, joins and sorts the belts. The two lamps are first in Lumps, then come the pieces in the order of the table.
void UGenesisSession::RunKit(const FGXUnit& U,FGXVisual& V,float Dt)
{
	if (V.Lumps.Num()<2) return;
	const bool bMill=U.Kind=="Windmill",bTank=U.Kind=="Tank",bBoost=U.Kind=="Booster",bRelay=UGenesisSave::Relay(U.Kind)&&!bBoost,bPort=U.Kind=="DronePort";
	const float Clock=C->GetWorld()->GetTimeSeconds();
	const double Off=FVector::DistSquared(U.Pos,C->Camera->GetComponentLocation());
	bool bLands=false; // one of its drones stands on the roof, or is about to
	if (bPort&&U.Live&&Off<12000.*12000)
		for (const auto& L:S->Links)
			if (L.Kind=="Air"&&(L.From==U.Id||L.To==U.Id)) {const double Gone1=L.From==U.Id?FMath::Min(double(L.Travel),2.*L.Length-L.Travel):FMath::Abs(double(L.Travel)-L.Length);bLands|=Gone1<900;}
	if (bMill?U.Live||U.Demand<=0:bBoost?U.Live:bPort?bLands:bTank?!U.Input.IsEmpty():bRelay?U.Live&&float(U.Gone)!=V.Ride:U.Live&&U.Busy) V.Newest=Clock;
	if (bRelay) V.Ride=U.Gone;
	const bool Runs=Clock-V.Newest<(bRelay?3.f:1.5f); // it does not stop for a moment without work
	V.Pace=FMath::FInterpConstantTo(V.Pace,Runs?1.f:bMill?.2f:0.f,Dt,bMill?.12f:.5f); // it turns with the wind, whether or not anyone uses it
	if (Dt>0&&Off>(bMill?40000.*40000:9000.*9000)) return;
	auto Dark=[&](int32 I,float Out) // custom primitive data 1: 1 is dark
	{
		if (!V.Lumps.IsValidIndex(I)||!V.Lumps[I].IsValid()) return;
		const auto& Now=V.Lumps[I]->GetCustomPrimitiveData().Data;
		if (!Now.IsValidIndex(1)||FMath::Abs(Now[1]-Out)>.01f) V.Lumps[I]->SetCustomPrimitiveDataFloat(1,Out);
	};
	auto Turn=[&](int32 I,const FVector& Axis,float Speed){if (V.Lumps.IsValidIndex(I)&&V.Lumps[I].IsValid()) V.Lumps[I]->AddLocalRotation(FQuat(Axis,Dt*Speed));};
	auto Put=[&](int32 I,const FVector& At){if (V.Lumps.IsValidIndex(I)&&V.Lumps[I].IsValid()) V.Lumps[I]->SetRelativeLocation(At);};
	Dark(0,U.Live?0:1);
	Dark(1,Runs&&U.Live?0:1);
	if (bMill)
	{
		const float Blink=FMath::Frac(Clock*.5f+U.Id*.37f);
		Dark(3,1-FMath::SmoothStep(0.f,.08f,Blink)*(1-FMath::SmoothStep(.3f,.45f,Blink)));
		Turn(2,FVector::XAxisVector,V.Pace*(1.12f+.3f*FMath::Frac(U.Id*.37f))); // eleven to fourteen turns a minute
		return;
	}
	if (bTank) // the pointer beside its scale, two metres and twenty for a full one
	{
		const float Holds=float(WWStacks::Count(U.Input,U.Input.IsEmpty()?FName():U.Input[0].Item))/UGenesisSave::TankRoom;
		if (Dt>0&&FMath::Abs(Holds-V.Drill)<.002f) return;
		V.Drill=Dt>0?FMath::FInterpTo(V.Drill,Holds,Dt,1.5f):Holds;
		Put(2,FVector(136,-85,90+220*(V.Drill-.73f))); // drawn at 73 %, as its screen says
		if (V.Lumps.IsValidIndex(3)&&V.Lumps[3].IsValid()) V.Lumps[3]->SetRelativeScale3D(FVector(1,1,FMath::Max(V.Drill/.73f,.01f))); // the green bar beside it stands on its foot
		return;
	}
	if (bPort) // its lift goes up to the drone and down to the belts
	{
		V.Drill=FMath::FInterpConstantTo(V.Drill,bLands?1.f:0.f,Dt,.4f);
		Put(2,FVector(-35,22,62+140*FMath::SmoothStep(0.f,1.f,V.Drill)));
		return;
	}
	if (Dt>0&&V.Pace<=0) return;
	if (bBoost) {Turn(2,FVector::YAxisVector,V.Pace*13);return;}
	if (U.Kind=="Forester") // the claw goes from the pile over the bench and back, once for every log, always round by the way in; the blade runs all the time
	{
		Turn(2,FVector::YAxisVector,V.Pace*23);
		const auto* Log=S->Recipe(U);
		const float Long=FMath::Max(1.f,Log&&Log->Time>0?Log->Time:S->Def(U.Kind)->Seconds),Over=.5f-.5f*FMath::Cos(2*PI*FMath::Frac(U.Progress/Long));
		V.Drill=Dt>0?FMath::FInterpTo(V.Drill,Over,Dt,7.f):Over;
		if (V.Lumps.IsValidIndex(3)&&V.Lumps[3].IsValid()) V.Lumps[3]->SetRelativeRotation(FQuat(FVector::ZAxisVector,-PI*V.Drill));
		return;
	}
	if (bRelay)
	{
		if (U.Kind=="Merger") {Turn(2,FVector::ZAxisVector,-8*V.Pace);Turn(3,FVector::ZAxisVector,8*V.Pace);} // between them the load goes forward
		if (U.Kind!="Splitter"||!V.Lumps.IsValidIndex(2)||!V.Lumps[2].IsValid()) return;
		V.Drill=FMath::FInterpConstantTo(V.Drill,U.Sent==1?.21f:U.Sent==2?-.21f:0.f,Dt,.6f); // its three arrows lean towards the way the last thing took
		V.Lumps[2]->SetRelativeRotation(FQuat(FVector::ZAxisVector,V.Drill));
		return;
	}
	if (U.Kind=="OilRig") // seven strokes a minute
	{
		V.Drill=FMath::Fmod(V.Drill+Dt*V.Pace*2*PI/8.5f,2*PI);
		FVector2D Pin,Tail;
		const double Lean=WWLode::Beam(V.Drill,Pin,Tail);
		if (V.Lumps.Num()<6||!V.Lumps[2].IsValid()||!V.Lumps[3].IsValid()||!V.Lumps[4].IsValid()) return;
		V.Lumps[2]->SetRelativeRotation(FQuat(FVector::YAxisVector,V.Drill));
		V.Lumps[3]->SetRelativeLocationAndRotation(FVector(Tail.X,0,Tail.Y),FQuat(FVector::YAxisVector,FMath::Atan2(Tail.X-Pin.X,Tail.Y-Pin.Y)));
		V.Lumps[4]->SetRelativeRotation(FQuat(FVector::YAxisVector,-Lean));
		Put(5,FVector(116,0,115.4*Lean));
		return;
	}
	if (U.Kind=="Pump") {for (int32 I:{2,3}) Turn(I,FVector::ZAxisVector,V.Pace*12);return;}
	if (U.Kind=="Refinery") {Turn(2,FVector::XAxisVector,V.Pace*11);Turn(3,FVector::ZAxisVector,V.Pace*8);return;}
	const bool bSynth=U.Kind=="Synth";
	for (int32 I=3;I<(bSynth?5:7);I++) Turn(I,FVector::ZAxisVector,V.Pace*(I%2?9.f:-9.f));
	V.Drill+=Dt*V.Pace*(bSynth?1.3f:.45f);
	if (bSynth) {Put(2,FVector(-27+13*FMath::Sin(V.Drill),0,172));return;} // to and fro over the plate
	auto Bay=[](int32 N){return FMath::Frac(FMath::Sin(N*12.9898)*43758.5453);}; // the carriage goes from one shelf to another and waits there
	const int32 Step=FMath::FloorToInt32(V.Drill);
	Put(2,FVector(-8,61,58+110*FMath::Lerp(Bay(Step),Bay(Step+1),FMath::SmoothStep(0.,.55,double(FMath::Frac(V.Drill))))));
}
// A battery: its fans turn while it takes or gives, and of its five lamps as many shine as it holds fifths. The last one blinks: soon it is empty.
void UGenesisSession::RunPack(const FGXUnit& U,FGXVisual& V,float Dt)
{
	if (V.Lumps.Num()<7) return;
	const float Clock=C->GetWorld()->GetTimeSeconds();
	if (FMath::Abs(U.Fuel-V.Drill)>.01f) {V.Drill=U.Fuel;V.Newest=Clock;}
	V.Pace=FMath::FInterpConstantTo(V.Pace,Clock-V.Newest<1.5f?1.f:0.f,Dt,.4f);
	if (FVector::DistSquared(U.Pos,C->Camera->GetComponentLocation())>9000.*9000) return;
	auto Lit=[](TWeakObjectPtr<UStaticMeshComponent>& M,bool bOn) // custom primitive data 1: 1 is dark
	{
		if (!M.IsValid()) return;
		const auto& Now=M->GetCustomPrimitiveData().Data;
		if (const float Out=bOn?0.f:1.f;!Now.IsValidIndex(1)||Now[1]!=Out) M->SetCustomPrimitiveDataFloat(1,Out);
	};
	Lit(V.Lumps[1],U.Live);
	const float Fifths=5*U.Fuel/(UGenesisSave::Packs(U.Kind)*UGenesisSave::BatterySize);
	for (int32 I=0;I<5;I++) Lit(V.Lumps[I+2],I>0?Fifths>I:Fifths>1||(Fifths>.02f&&FMath::Frac(Clock*.7f)<.5f));
	if (V.Pace>0) for (auto* Fan:{&V.Turns,&V.Lumps[0]}) if (Fan->IsValid()) (*Fan)->AddLocalRotation(FQuat(FVector::ZAxisVector,Dt*V.Pace*9.5f));
}
// In step with what they make. The press: the guard comes down, only then the ram, and up again in the other order; its stroke ends as the plate comes out.
// The smelter: it pours, the gate of the mould drops, the bars slide out to the belt, the gate comes up.
void UGenesisSession::RunWorks(float Dt)
{
	using namespace WWLode;
	const FVector Eye=C->Camera->GetComponentLocation();
	auto Span=[](float From,float To,float X){return FMath::SmoothStep(From,To,X);};
	auto Show=[](TWeakObjectPtr<UStaticMeshComponent>& M,bool Now){if (M.IsValid()&&M->GetVisibleFlag()!=Now) M->SetVisibility(Now);};
	auto Move=[](TWeakObjectPtr<UStaticMeshComponent>& M,const FVector& At){if (M.IsValid()&&!M->GetRelativeLocation().Equals(At,.01)) M->SetRelativeLocation(At);};
	for (int32 I:S->Machines)
	{
		if (!Bodies.IsValidIndex(I)||!S->Units.IsValidIndex(I)) continue;
		const auto& U=S->Units[I];
		if (U.Kind=="Burner") {RunBurner(U,Bodies[I],Dt);continue;}
		if (!U.Big||(U.Kind!="Press"&&U.Kind!="Smelter"&&U.Kind!="Assembler"&&!UGenesisSave::Packs(U.Kind)&&!Plant(U)&&!Kitted(U))) continue;
		auto& V=Bodies[I];
		if (Plant(U)) {RunGen(U,V,Dt);continue;}
		if (Kitted(U)) {RunKit(U,V,Dt);continue;}
		if (UGenesisSave::Packs(U.Kind)) {RunPack(U,V,Dt);continue;}
		const double Off=FVector::DistSquared(U.Pos,Eye);
		if (Off>9000.*9000) continue; // as far as one sees what rides the belts
		const bool Near=Off<4000.*4000;
		for (auto* M:{&V.Turns,&V.Wheel}) if (M->IsValid()&&bool((*M)->CastShadow)!=Near) (*M)->SetCastShadow(Near);
		const auto* R=S->Recipe(U);
		const float Pace=S->Pace(U)*U.Rich,Long=FMath::Max(.1f,R&&R->Time>0?R->Time:S->Def(U.Kind)->Seconds);
		const bool Runs=U.Live&&U.Busy;
		if (U.Kind=="Assembler") // its robots go round once in six seconds; without work they come to a stand where they are
		{
			if (V.Lumps.Num()<10) continue;
			for (auto& M:V.Lumps) if (M.IsValid()&&bool(M->CastShadow)!=Near) M->SetCastShadow(Near);
			V.Ride=FMath::FInterpConstantTo(V.Ride,Runs?1.f:0.f,Dt,1.6f);
			if (V.Ride<=0) continue;
			V.Drill=FMath::Frac(V.Drill+Dt*V.Ride*FMath::Clamp(Pace,.5f,2.f)/6);
			for (int32 J=0;J<2;J++) Swing(V,J,FMath::Frac(V.Drill+.5*J));
			continue;
		}
		const float T=Runs?FMath::Min(1.f,(U.Progress+Acc*Pace)/Long):0;
		const float Quick=Runs?FMath::Max(6.f,18*Pace/Long):1.4f; // never a jump: when it stops, it goes back to its rest, and when it goes on, it catches up
		if (U.Kind=="Press")
		{
			const float X=T*3-1; // the second it waits comes first
			const float Above=V.Drill;
			V.Drill=FMath::FInterpConstantTo(V.Drill,Span(.75f,1.13f,X)-Span(1.35f,1.8f,X),Dt,Quick);
			if (Above<.94f&&V.Drill>=.94f&&Off<3000.*3000) Clatter(TEXT("press_hit"),3,nullptr,0,U.Pos+FVector(0,0,90),.7f,1.f,true); // Tools/press_audio.py
			V.Ride=FMath::FInterpConstantTo(V.Ride,Span(.45f,.75f,X)-Span(1.6f,1.9f,X),Dt,Quick);
			Move(V.Turns,Ram-FVector(0,0,56*V.Drill));
			Move(V.Wheel,Guard-FVector(0,0,100*V.Ride));
			continue;
		}
		V.Drill=FMath::FInterpConstantTo(V.Drill,Span(.56f,.66f,T)-Span(.92f,.99f,T),Dt,Quick);
		Move(V.Wheel,Mould-FVector(0,0,23.5*V.Drill));
		Show(V.Turns,Runs&&T>.04f&&T<.42f);
		if (V.Lumps.IsEmpty()) continue;
		Show(V.Lumps[0],Runs&&T>.4f&&(!R||R->Item!="Glass")); // a sheet of glass is no bar
		Move(V.Lumps[0],Bars+FVector(47*Span(.66f,.9f,T),0,0));
	}
}

// ---- check.ps1 era
void UGenesisSession::LodeTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const FString& What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS LODE ok: %s"),*What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS LODE FAIL: %s"),*What);}};
	for (FName Item:{FName("IronOre"),FName("CopperOre"),FName("Coal"),FName("Stone"),FName("Clay")})
		Expect(Lodes.ContainsByPredicate([&](const FGXLode& L){return L.Item==Item;}),TEXT("a bed of rock of ")+Item.ToString());
	for (const auto& D:Deposits) if (D.Item!="Oil"&&D.Key!="ShaftBed"&&!LodeFor(D.Pos)) UE_LOG(LogTemp,Warning,TEXT("GENESIS LODE no free bed in the deposit of %s at %s"),*D.Item.ToString(),*D.Pos.ToCompactString());
	const FGXLode* Bed=Lodes.FindByPredicate([&](const FGXLode& L){return L.Item=="Clay"&&!LodeTaken(L);});
	if (!Bed) return;
	const FVector Seat1=Bed->Seat;
	const FGXDeposit* In=DepositAt(Seat1);
	Expect(In&&In->Item=="Clay",TEXT("the bed lies in a deposit of clay"));
	Expect(FMath::Abs(Land(Seat1).Z-Seat1.Z)<22,FString::Printf(TEXT("the rock carries the miner: it is at %.0f cm of its seat"),Land(Seat1).Z-Seat1.Z));
	const FName Was=Building,WasFault=Fault;const FVector WasPlace=Placement;const int32 WasUnit=Unit,First=S->Units.Num();
	AddUnit("Miner",Seat1,0,0,0,true);
	auto& Made=S->Units.Last();Made.Ore=In?In->Item:NAME_None;
	Expect(Made.Big&&Bodies.Last().Turns.IsValid()&&Made.Mined()=="Clay",TEXT("a miner on it is the big one and digs clay"));
	Expect(LodeTaken(*Lodes.FindByPredicate([&](const FGXLode& L){return L.Seat==Seat1;})),TEXT("and takes the bed"));
	FVector Way;
	Expect(FMath::IsNearlyEqual((Gate(Made,true,0,Way)-Made.Pos).Size2D(),150,.5),TEXT("its belt begins under the hood"));
	AddUnit("Miner",Seat1+FVector(0,0,3000),0);
	Expect(!S->Units.Last().Big&&S->Units.Last().Kind=="Miner",TEXT("one of an older save stays small"));
	AddUnit("Press",Seat1+FVector(0,0,3000),0,0,0,true);
	if (auto& Pressed=S->Units.Last();Pressed.Big)
	{
		const auto Moves=[&]{return Bodies.Last().Turns.IsValid()&&Bodies.Last().Wheel.IsValid();};
		Expect(Moves(),TEXT("a press built now is the big one, with a ram and a guard that move"));
		Expect(FMath::IsNearlyEqual((Gate(Pressed,true,0,Way)-Pressed.Pos).Size2D(),68,.5),TEXT("and its belt begins where the small one's does"));
		const FVector Home1=Moves()?Bodies.Last().Turns->GetRelativeLocation():FVector::ZeroVector;
		const FVector WasEye=C->Camera->GetComponentLocation();
		C->Camera->SetWorldLocation(Pressed.Pos);
		S->Machines.AddUnique(S->Units.Num()-1);
		Pressed.Live=Pressed.Busy=true;
		float Low=0,Shut=0;bool bOrder=true;
		for (Pressed.Progress=0;Pressed.Progress<3;Pressed.Progress+=.02f)
		{
			RunWorks(.02f);
			Low=FMath::Max(Low,Bodies.Last().Drill);Shut=FMath::Max(Shut,Bodies.Last().Ride);
			bOrder&=Bodies.Last().Drill<.02f||Bodies.Last().Ride>.4f;
		}
		Expect(Low>.97f&&Shut>.97f&&bOrder,FString::Printf(TEXT("one stroke: the ram comes down %.0f %%, the guard %.0f %%, the ram never without the guard"),Low*100,Shut*100));
		Expect(Bodies.Last().Drill<.02f&&Bodies.Last().Ride<.02f,TEXT("both are up as the plate comes out"));
		for (Pressed.Progress=2;Pressed.Progress<2.2f;Pressed.Progress+=.02f) RunWorks(.02f);
		Pressed.Live=false;
		for (int32 J=0;J<60;J++) RunWorks(.02f);
		Expect(Moves()&&Bodies.Last().Turns->GetRelativeLocation().Equals(Home1,.1),TEXT("and without power it goes back up and stays there"));
		C->Camera->SetWorldLocation(WasEye);
	}
	AddUnit("Press",Seat1+FVector(0,0,3000),0);
	Expect(!S->Units.Last().Big,TEXT("a press of an older save stays small"));
	AddUnit("Assembler",Seat1+FVector(0,0,3000),0,0,0,true);
	if (auto& Robot=S->Units.Last();Robot.Big&&Robotic())
	{
		using namespace WWLode;
		const FVector WasEye=C->Camera->GetComponentLocation();
		C->Camera->SetWorldLocation(Robot.Pos);
		S->Machines.AddUnique(S->Units.Num()-1);
		Robot.Live=Robot.Busy=true;
		double Loose=0,Miss[4]={9e9,9e9,9e9,9e9},Most=0;FVector Before[2];bool bAll=true;
		for (int32 J=0;J<800;J++)
		{
			RunWorks(.01f);
			for (int32 Side=0;Side<2;Side++)
			{
				const auto& R=Robots[Side];const auto& Of=Bodies.Last().Lumps;
				auto At=[&](int32 K){return Of.IsValidIndex(Side*5+K)&&Of[Side*5+K].IsValid()?Of[Side*5+K]->GetRelativeLocation():FVector::ZeroVector;};
				bAll&=Of.Num()==10&&Of[Side*5].IsValid();
				Loose=FMath::Max3(Loose,FMath::Abs((At(2)-At(1)).Size()-(R.Elbow-Shoulder).Size()),FMath::Abs((At(3)-At(2)).Size()-(R.Wrist-R.Elbow).Size()));
				const FVector Tip=At(3)-FVector(0,0,R.Wrist.Y-R.Tip);
				Miss[Side*2]=FMath::Min(Miss[Side*2],(Tip-R.From).Size());Miss[Side*2+1]=FMath::Min(Miss[Side*2+1],(Tip-R.To).Size());
				if (J>0) Most=FMath::Max(Most,(Tip-Before[Side]).Size());
				Before[Side]=Tip;
			}
		}
		Expect(bAll,TEXT("the big assembler has its two robots"));
		Expect(Loose<.1,FString::Printf(TEXT("their joints hold together: %.2f cm apart at most"),Loose));
		Expect(FMath::Max(FMath::Max(Miss[0],Miss[1]),FMath::Max(Miss[2],Miss[3]))<1,FString::Printf(TEXT("each reaches the box and its pallet: %.1f %.1f %.1f %.1f cm off"),Miss[0],Miss[1],Miss[2],Miss[3]));
		Expect(Most<4,FString::Printf(TEXT("and none jumps: %.1f cm in a hundredth of a second at most"),Most));
		Robot.Live=false;
		for (int32 J=0;J<100;J++) RunWorks(.01f);
		const float Stands=Bodies.Last().Drill;
		for (int32 J=0;J<20;J++) RunWorks(.01f);
		Expect(Bodies.Last().Drill==Stands,TEXT("without power they stand still"));
		C->Camera->SetWorldLocation(WasEye);
	}
	// The large plants and batteries: every part they are dressed with is there, on the machine and not beside it, moves while it runs and stands when it doesn't.
	for (const TCHAR* Sort:{TEXT("FuelGen"),TEXT("CoalGen"),TEXT("Bio"),TEXT("Fusion"),TEXT("Battery"),TEXT("BatteryS"),TEXT("BatteryH")})
	{
		AddUnit(Sort,Seat1+FVector(0,0,3000),0,0,0,true);
		const int32 Last1=S->Units.Num()-1;
		if (!S->Units[Last1].Big||!Bodies.IsValidIndex(Last1)) {Expect(false,FString::Printf(TEXT("%s: there is no large one"),Sort));continue;}
		const bool bPack=UGenesisSave::Packs(Sort)>0;
		const double Holds=UGenesisSave::Packs(Sort)*UGenesisSave::BatterySize;
		const FVector Eye1=C->Camera->GetComponentLocation();
		C->Camera->SetWorldLocation(S->Units[Last1].Pos);
		S->Machines.AddUnique(Last1);
		auto& V=Bodies[Last1];
		TArray<UStaticMeshComponent*> Spins;
		for (auto* M:{&V.Turns,&V.Wheel}) if (M->IsValid()) Spins.Add(M->Get());
		if (V.Lumps.Num()&&V.Lumps[0].IsValid()) Spins.Add(V.Lumps[0].Get());
		int32 Lamps=0,Beside=0;
		const FBox Whole=V.Body->GetStaticMeshComponent()->Bounds.GetBox().ExpandBy(20);
		for (int32 I=bPack?1:2;I<V.Lumps.Num();I++) Lamps+=V.Lumps[I].IsValid();
		for (const auto* M:Spins) Beside+=!Whole.IsInside(M->Bounds.Origin);
		for (const auto& M:V.Lumps) if (M.IsValid()) Beside+=!Whole.IsInside(M->Bounds.Origin);
		const int32 Wanted=FCString::Strcmp(Sort,TEXT("BatteryH"))==0?0:FCString::Strcmp(Sort,TEXT("FuelGen"))==0?3:FCString::Strcmp(Sort,TEXT("Fusion"))==0||FCString::Strcmp(Sort,TEXT("Battery"))==0?1:2;
		Expect(Spins.Num()==Wanted&&Lamps==(bPack?6:3),FString::Printf(TEXT("%s: %d of %d turning parts, %d of %d lamps"),Sort,Spins.Num(),Wanted,Lamps,bPack?6:3));
		Expect(Beside==0,FString::Printf(TEXT("%s: %d of its parts beside the machine"),Sort,Beside));
		auto Lit=[&](int32 I){if (!V.Lumps.IsValidIndex(I)||!V.Lumps[I].IsValid()) return false;const auto& Its=V.Lumps[I]->GetCustomPrimitiveData().Data;return Its.IsValidIndex(1)&&Its[1]<.05f;};
		auto Turned=[&](bool bRuns) // how many of the parts are another way round after the last step
		{
			TArray<FQuat> Was1;int32 N=0;
			for (int32 J=0;J<1400;J++)
			{
				auto& U=S->Units[Last1];
				U.Live=U.Busy=bRuns;
				if (bPack) U.Fuel=bRuns?Holds*(.3+.2*J/1400):U.Fuel;
				if (!bRuns) V.Newest=-99;
				if (J==1399) for (const auto* M:Spins) Was1.Add(M->GetRelativeRotation().Quaternion());
				RunWorks(.01f);
			}
			for (int32 I=0;I<Spins.Num();I++) N+=!Spins[I]->GetRelativeRotation().Quaternion().Equals(Was1[I],1e-5);
			return N;
		};
		const int32 On=Turned(true);
		const bool bShines=bPack?Lit(1)&&Lit(2)&&Lit(3)&&Lit(4)&&!Lit(5)&&!Lit(6):Lit(2)&&Lit(3); // it holds half: three of five
		const int32 Off=Turned(false);
		Expect(On==Spins.Num()&&Off==0,FString::Printf(TEXT("%s: %d of %d turn while it runs, %d after it has stopped"),Sort,On,Spins.Num(),Off));
		Expect(bShines&&(bPack?!Lit(1):!Lit(2)&&!Lit(3)),FString::Printf(TEXT("%s: its lamps shine while it runs and are dark after it"),Sort));
		C->Camera->SetWorldLocation(Eye1);
	}
	// The other large machines: all their pieces are there, move while they work and stand when they don't.
	for (const TCHAR* Sort:{TEXT("Synth"),TEXT("Server"),TEXT("OilRig"),TEXT("Pump"),TEXT("Refinery"),TEXT("Tank"),TEXT("Windmill"),TEXT("Splitter"),TEXT("Merger"),TEXT("Sorter"),TEXT("Booster")})
	{
		AddUnit(Sort,Seat1+FVector(0,0,3000),0,0,0,true);
		const int32 Last2=S->Units.Num()-1;
		if (!S->Units[Last2].Big||!Bodies.IsValidIndex(Last2)) {Expect(false,FString::Printf(TEXT("%s: there is no large one"),Sort));continue;}
		const bool bTank=FCString::Strcmp(Sort,TEXT("Tank"))==0,bMill=FCString::Strcmp(Sort,TEXT("Windmill"))==0;
		const FVector Eye2=C->Camera->GetComponentLocation();
		C->Camera->SetWorldLocation(S->Units[Last2].Pos);
		S->Machines.AddUnique(Last2);
		auto& V=Bodies[Last2];
		TArray<UStaticMeshComponent*> Moves;
		int32 Asked=0,There=0,Beside=0;
		const FBox Whole=V.Body->GetStaticMeshComponent()->Bounds.GetBox().ExpandBy(60);
		for (const auto& P:Pieces()) if (P.Of==Sort)
		{
			auto* M=V.Lumps.IsValidIndex(Asked)?V.Lumps[Asked].Get():nullptr;
			Asked++;
			if (!M) continue;
			There++;Beside+=!Whole.IsInside(M->Bounds.Origin);
			if (!P.At.IsZero()) Moves.Add(M);
		}
		Expect(Asked>1&&There==Asked&&Beside==0,FString::Printf(TEXT("%s: %d of %d pieces, %d of them beside the machine"),Sort,There,Asked,Beside));
		auto Moved=[&](bool bRuns,int32 Before1) // how many of them are elsewhere a second later
		{
			TArray<FTransform> Was1;int32 N=0;
			auto& U=S->Units[Last2];
			U.Live=U.Busy=bRuns;
			if (bTank&&bRuns) U.Input={{"Water",300}};
			if (!bRuns) V.Newest=-99;
			for (int32 J=0;J<Before1+100;J++)
			{
				if (J==Before1) for (const auto* M:Moves) Was1.Add(M->GetRelativeTransform());
				if (bRuns) {U.Gone++;U.Sent=J/60%3;} // a relay: things pass, now this way, now that
				RunWorks(.01f);
			}
			for (int32 I=0;I<Moves.Num();I++) N+=!Moves[I]->GetRelativeTransform().Equals(Was1[I],1e-4);
			return N;
		};
		auto Lit=[&](int32 I){if (!V.Lumps.IsValidIndex(I)||!V.Lumps[I].IsValid()) return false;const auto& Its=V.Lumps[I]->GetCustomPrimitiveData().Data;return Its.IsValidIndex(1)&&Its[1]<.05f;};
		const int32 On=Moved(true,bTank?0:200);
		const bool bShines=Lit(0)&&Lit(1);
		const int32 Off=Moved(false,bTank?1500:300);
		Expect(On==Moves.Num()&&(bMill||Off==0),FString::Printf(TEXT("%s: %d of %d pieces move while it runs, %d after it has stopped"),Sort,On,Moves.Num(),Off));
		Expect(bShines&&!Lit(0)&&(bTank||!Lit(1)),FString::Printf(TEXT("%s: its lamps shine while it runs and are dark after it"),Sort));
		if (UGenesisSave::Relay(Sort)&&FCString::Strcmp(Sort,TEXT("Booster"))) // the booster pump at its real size is wider than a corner
		{
			FVector Way5;
			const auto& U=S->Units[Last2];
			const bool bJoins=FCString::Strcmp(Sort,TEXT("Merger"))==0;
			const FVector Ahead5=Gate(U,true,0,Way5)-U.Pos,Behind5=Gate(U,false,0,Way5)-U.Pos,Side1=Gate(U,!bJoins,1,Way5)-U.Pos,Side2=Gate(U,!bJoins,2,Way5)-U.Pos;
			Expect(Ahead5.Equals(FVector(68,0,62),.1)&&Behind5.Equals(FVector(-68,0,62),.1)&&Side1.Equals(FVector(0,68,62),.1)&&Side2.Equals(FVector(0,-68,62),.1),FString::Printf(TEXT("%s: the belts meet the large one where they met the small one"),Sort));
		}
		if (bTank)
		{
			const auto& U=S->Units[Last2];
			FVector Way4;
			const FVector Ahead1=Gate(U,true,0,Way4)-U.Pos,Left=Gate(U,true,1,Way4)-U.Pos,Right=Gate(U,true,2,Way4)-U.Pos;
			const double Up=Moves.Num()?Moves[0]->GetRelativeLocation().Z:0;
			Expect(Ahead1.Equals(FVector(150,0,62),.1)&&Left.Equals(FVector(0,154,62),.1)&&Right.Equals(FVector(0,-154,62),.1)&&FMath::Abs(Up-94.4)<2,FString::Printf(TEXT("the large tank gives out at its three flanges, and its pointer stands at %.0f cm for three quarters"),Up));
		}
		C->Camera->SetWorldLocation(Eye2);
	}
	{
		double Off=0,Most=0,Jump=0,Last3=0;
		for (int32 J=0;J<=360;J++)
		{
			FVector2D Pin,Tail;
			const double Lean=WWLode::Beam(J*PI/180,Pin,Tail);
			Off=FMath::Max(Off,FMath::Abs(FVector2D::Distance(Pin,Tail)-348));Most=FMath::Max(Most,FMath::Abs(Lean));
			if (J>0) Jump=FMath::Max(Jump,FMath::Abs(Lean-Last3));
			Last3=Lean;
		}
		Expect(Off<.01&&Most>.1&&Most<.5&&Jump<.02,FString::Printf(TEXT("the joints of the large oil well hold together: %.3f cm apart at most, its beam leans up to %.0f degrees"),Off,FMath::RadiansToDegrees(Most)));
	}
	while (S->Units.Num()>First) {Unit=S->Units.Num()-1;Remove();}
	Building="Miner";Fault=NAME_None;Placement=Origin;
	if (!DepositAt(Origin)) Expect(WhyNotHere().Contains(TEXT(" m"))||!CanMake(*S->Def("Miner")),TEXT("off the beds it says how far the nearest is: ")+WhyNotHere());
	Building=Was;Fault=WasFault;Placement=WasPlace;Unit=WasUnit;
#endif
}

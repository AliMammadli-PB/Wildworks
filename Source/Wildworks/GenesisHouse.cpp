// The player's own house (Art/blender/homestead.py): the first one he builds, and the one thing without which no age follows the Neolithic.
// It is one unit with a room in it. The shell is its body, the glass hangs on that, the leaf of the door is its part. Its numbers are those
// of the model, in centimetres from the middle of the floor, the door towards +X.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWStream.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#if WITH_EDITOR
#include "StaticMeshCompiler.h"
#endif

namespace WWHouse
{
	constexpr double RoomX=231,RoomY=311,Beams=233;           // half the free floor, and the height of the beams over it
	constexpr double Back=-300,Front=510,Side=385;            // the whole of it on the ground, with porch and steps
	constexpr double Clear=14;                                // so far the ground stays under the floor
	constexpr double Step=45,Deepest=125,StepMost=75;         // the ground the model was drawn for; how far its stones reach down; how deep the ground may lie before the lowest step
	constexpr double SlabX0=-230,SlabX1=-54,SlabY0=-242,SlabY1=-58,SlabHigh=5; // the stone under the hood
	constexpr double Swings=100;                              // the door, outwards
	const FVector Hinge(243,47.5,0),Hearth(-150,-150,SlabHigh);
	FVector Local(const FGXUnit& U,FVector P) {return FRotator(0,U.Yaw,0).UnrotateVector(P-U.Pos);}
}

FVector UGenesisSession::HouseMiddle(FVector Where,float Heading)
{
	return Where+FRotator(0,Heading,0).RotateVector(FVector((WWHouse::Back+WWHouse::Front)/2,0,0));
}
bool UGenesisSession::HouseHolds(FVector Where,float Heading,FVector P,double More)
{
	const FVector In=FRotator(0,Heading,0).UnrotateVector(P-Where);
	return In.X>WWHouse::Back-More&&In.X<WWHouse::Front+More&&FMath::Abs(In.Y)<WWHouse::Side+More;
}
bool UGenesisSession::InHouse(const FGXUnit& U,FVector P)
{
	if (U.Kind!="PlayerHouse") return false;
	const FVector In=WWHouse::Local(U,P);
	return FMath::Abs(In.X)<=WWHouse::RoomX&&FMath::Abs(In.Y)<=WWHouse::RoomY&&In.Z>-3&&In.Z<WWHouse::SlabHigh+6;
}
bool UGenesisSession::InRoom(const FGXUnit& U,FVector P)
{
	if (U.Kind!="PlayerHouse") return false;
	const FVector In=WWHouse::Local(U,P);
	return FMath::Abs(In.X)<=WWHouse::RoomX+10&&FMath::Abs(In.Y)<=WWHouse::RoomY+10&&In.Z>-10&&In.Z<440;
}
// The floor lies over the highest ground under it, and its stones must reach the lowest. Before the steps the ground may not fall away.
FName UGenesisSession::HouseSits(FVector& At,float Heading) const
{
	const FRotator Lies(0,Heading,0);
	const auto* Isle=AWWIsland::Of(C);
	double Top=-1e9,Low=1e9;
	bool bWet=false;
	for (double X:{WWHouse::Back,-100.,105.,310.,WWHouse::Front}) for (double Y:{-WWHouse::Side,-190.,0.,190.,WWHouse::Side})
	{
		const FVector P=Land(At+Lies.RotateVector(FVector(X,Y,0)));
		Top=FMath::Max(Top,P.Z);Low=FMath::Min(Low,P.Z);
		const auto* Brook=AWWStream::Of(C,P);
		bWet|=(Brook&&Brook->By(P,30))||(Isle&&Isle->Depth(P)>0);
	}
	const double Foot=Land(At+Lies.RotateVector(FVector(WWHouse::Front-30,0,0))).Z;
	At.Z=FMath::Max(Top+WWHouse::Clear,Foot+WWHouse::Step);
	if (Low<-1000000) return "Stand";
	if (bWet) return "Water";
	return At.Z-Low>WWHouse::Deepest||At.Z-Foot>WWHouse::StepMost?FName("Slope"):FName();
}
// In the room every hand's breadth counts, as in one of parts (Aim): finer steps, and what is aimed at a wall is moved in from it until it fits.
bool UGenesisSession::HouseSpot(FName K,const FGXUnit& U)
{
	const FRotator Lies(0,U.Yaw,0);
	FVector In=WWHouse::Local(U,Aim),Mid;
	if (K=="Kiln"&&In.X>WWHouse::SlabX0-5&&In.X<WWHouse::SlabX1&&In.Y>WWHouse::SlabY0-5&&In.Y<WWHouse::SlabY1)
	{
		Yaw=U.Yaw; // its mouth to the room, its pipe under the hood
		Placement=U.Pos+Lies.RotateVector(WWHouse::Hearth);
		return true;
	}
	const FQuat Turned=FRotator(0,Yaw-U.Yaw,0).Quaternion();
	const FVector Size=RoomOf(K,FVector::ZeroVector,Turned,Mid),Ax=Turned.GetAxisX().GetAbs(),Ay=Turned.GetAxisY().GetAbs();
	double Reach[2];
	for (int32 Axis=0;Axis<2;Axis++)
	{
		Reach[Axis]=Size.X*Ax[Axis]+Size.Y*Ay[Axis];
		const double Most=(Axis?WWHouse::RoomY:WWHouse::RoomX)-Reach[Axis]-2;
		In[Axis]=Most<0?-Mid[Axis]:FMath::Clamp(FMath::GridSnap(In[Axis],10.),-Most-Mid[Axis],Most-Mid[Axis]);
		if (Most<0) {Placement=U.Pos+Lies.RotateVector(FVector(In.X,In.Y,0));return false;} // too big for the room
	}
	const double X=In.X+Mid.X,Y=In.Y+Mid.Y;
	const bool bSlab=X+Reach[0]>WWHouse::SlabX0&&X-Reach[0]<WWHouse::SlabX1&&Y+Reach[1]>WWHouse::SlabY0&&Y-Reach[1]<WWHouse::SlabY1;
	In.Z=bSlab?WWHouse::SlabHigh:0;
	Placement=U.Pos+Lies.RotateVector(In);
	return In.Z+Mid.Z+Size.Z<WWHouse::Beams;
}
void UGenesisSession::Hang(const FGXUnit& U,FGXVisual& V)
{
	if (V.Body.IsValid()) if (auto* Glass=Model("PlayerHousePanes"))
	{
		auto* Panes=NewObject<UStaticMeshComponent>(V.Body.Get());
		Panes->SetMobility(EComponentMobility::Movable);
		Panes->SetupAttachment(V.Body->GetStaticMeshComponent());
		Panes->SetStaticMesh(Glass);
		Panes->SetCollisionProfileName("NoCollision");
		Panes->SetCastShadow(false);
		Panes->RegisterComponent();
		V.Body->AddInstanceComponent(Panes);
	}
	V.Part=Spawn("PlayerHouseDoor",U.Pos,U.Yaw);
	V.Part->GetStaticMeshComponent()->SetCastShadow(true);
	SwingDoor(U,V,true); // it was made in the middle of the room, and a body that is only moved gets there with the next step of the physics
}
void UGenesisSession::SwingDoor(const FGXUnit& U,FGXVisual& V,bool bAtOnce) const
{
	if (V.Part.IsValid()) V.Part->SetActorLocationAndRotation(U.Pos+FRotator(0,U.Yaw,0).RotateVector(WWHouse::Hinge),FRotator(0,U.Yaw+U.Progress*WWHouse::Swings,0),false,nullptr,bAtOnce?ETeleportType::TeleportPhysics:ETeleportType::None);
}
bool UGenesisSession::AtHouseDoor(const FGXUnit& U) const
{
	const int32* At=S->Index.Find(U.Id);
	if (At&&Bodies.IsValidIndex(*At)&&Focus.IsValid()&&Bodies[*At].Part.Get()==Focus.Get()) return true;
	const FVector In=WWHouse::Local(U,Aim); // or at its frame
	return FMath::Abs(In.X-WWHouse::Hinge.X)<60&&FMath::Abs(In.Y)<75&&In.Z>-15&&In.Z<230;
}

// Part of -gxeratest: he can afford it with a stone axe, it stands on the land, he walks in by the door, and his things fit into it.
void UGenesisSession::HouseTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS HOUSE ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS HOUSE FAIL: %s"),What);}};
	const auto* D=S->Def("PlayerHouse");
	Expect(D&&D->Era==1&&D->Requires.IsNone(),TEXT("it is known in the Neolithic and needs no bench"));
	if (!D) return;
	int32 Weighs=0;
	bool bReach=true;
	for (const auto& T:D->Cost)
	{
		Weighs+=T.Count;
		const auto* Of=S->Def(T.Item);
		bReach&=Of&&Of->Era<=1&&Of->Requires.IsNone()&&T.Item!="Clay"&&!T.Item.ToString().EndsWith(TEXT("Ore"))&&T.Item!="Coal"; // these want a pickaxe
	}
	Expect(bReach&&Weighs<=250&&WWStacks::Count(D->Cost,"Rope")>4,TEXT("the stone axe is enough for all of it, and the pack holds it at once"));
	Expect(Model("PlayerHouse")&&Model("PlayerHouseDoor")&&Model("PlayerHousePanes"),TEXT("its models are there"));
	if (!Model("PlayerHouse")||!Model("PlayerHouseDoor")) return;

	const FVector Here=C->GetActorLocation();
	const float Head=30;
	FVector Spot;
	bool bFound=false;
	for (int32 I=0;I<500&&!bFound;I++)
	{
		Spot=Land(Here+FRotator(0,137.5f*I,0).Vector()*(1200+40.*I));
		if (Spot.Z<-1000000||!HouseSits(Spot,Head).IsNone()) continue;
		FVector Mid;
		const FQuat R=FRotator(0,Head,0).Quaternion();
		const FVector Half=RoomOf("PlayerHouse",Spot,R,Mid);
		FCollisionQueryParams Q;Q.AddIgnoredActor(C);
		bFound=!Blocked(Mid,R,Half,Q)&&PlotAt("PlayerHouse",Spot,Head,0)<0;
	}
	Expect(bFound,TEXT("there is room for it within two hundred metres"));
	if (!bFound) return;
	UE_LOG(LogTemp,Display,TEXT("GENESIS HOUSE the nearest place found for it is %.0f m away"),FVector::Dist2D(Spot,Here)/100);
	const auto Bag=C->Inventory->GetStacks(),Made1=S->Made;
	const auto Miles=S->Milestones;
	const int32 Had=S->Units.Num(),WasUnit=Unit;
	const float WasYaw=Yaw;const FVector WasAim=Aim,WasPlace=Placement;
	AddUnit("PlayerHouse",Spot,Head);
	const FGXUnit U=S->Units.Last();
	auto At=[&](double X,double Y,double Z){return U.Pos+FRotator(0,Head,0).RotateVector(FVector(X,Y,Z));};
	Expect(Bodies.Last().Body.IsValid()&&Bodies.Last().Part.IsValid(),TEXT("it has a body and a door"));
	Expect(InHouse(U,At(0,0,0))&&InHouse(U,At(-220,300,0))&&!InHouse(U,At(300,0,0))&&!InHouse(U,At(0,0,200)),TEXT("its floor is known"));
	Expect(InRoom(U,At(0,0,165))&&!InRoom(U,At(380,0,165)),TEXT("under its roof he is indoors, on the porch not"));
	const float Radius=C->GetCapsuleComponent()->GetScaledCapsuleRadius(),Tall=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const auto Man=FCollisionShape::MakeCapsule(Radius,Tall);
	FCollisionQueryParams Q1;Q1.AddIgnoredActor(C);
	FHitResult H1;
	auto Walks=[&]{return !C->GetWorld()->SweepSingleByChannel(H1,At(360,0,Tall+8),At(100,0,Tall+8),FQuat::Identity,ECC_Pawn,Man,Q1);};
	Expect(C->GetWorld()->LineTraceSingleByChannel(H1,At(0,60,160),At(0,60,-60),ECC_Visibility,Q1)&&FMath::Abs(H1.ImpactPoint.Z-U.Pos.Z)<4,TEXT("he stands on its floor"));
	Expect(C->GetWorld()->LineTraceSingleByChannel(H1,At(0,60,160),At(0,60,700),ECC_Visibility,Q1),TEXT("the roof is over his head"));
#if WITH_EDITOR
	UStaticMesh* Leaf=Model("PlayerHouseDoor"); // the editor may still be building it, and until then it has no body
	FStaticMeshCompilingManager::Get().FinishCompilation(MakeArrayView(&Leaf,1));
	if (Bodies.Last().Part.IsValid()) Bodies.Last().Part->GetStaticMeshComponent()->RecreatePhysicsState();
#endif
	Expect(!Walks(),TEXT("the shut door stops him"));
	S->Units.Last().Progress=1;SwingDoor(S->Units.Last(),Bodies.Last(),true);
	Expect(Walks(),TEXT("through the open one he walks in"));
	S->Units.Last().Progress=0;SwingDoor(S->Units.Last(),Bodies.Last(),true);
	Yaw=Head;Aim=At(-150,-150,5);
	Expect(HouseSpot("Kiln",U)&&FVector::Dist(Placement,At(-150,-150,5))<1,TEXT("the kiln goes on the hearth"));
	for (FName K:{FName("Bed"),FName("Chest"),FName("Bench")})
	{
		FVector Mid;
		Yaw=Head;Aim=At(225,300,0);
		const bool bFits=Model(K)&&HouseSpot(K,U);
		const FVector Half=RoomOf(K,Placement,FRotator(0,Yaw,0).Quaternion(),Mid);
		Expect(bFits&&!Blocked(Mid+FVector(0,0,4),FRotator(0,Yaw,0).Quaternion(),Half-FVector(1,1,4),Q1),*FString::Printf(TEXT("%s fits into the corner, clear of the walls"),*K.ToString()));
	}
	Aim=At(0,0,0);
	Expect(!HouseSpot("Windmill",U),TEXT("a windmill does not"));
	C->Inventory->SetStacks({});
	Unit=S->Units.Num()-1;Remove();
	bool bBack=S->Units.Num()==Had&&Bodies.Num()==Had;
	for (const auto& T:D->Cost) bBack&=C->Inventory->CountOf(T.Item)>=T.Count;
	Expect(bBack,TEXT("taken down it gives back what it cost"));
	C->Inventory->SetStacks(Bag);S->Made=Made1;S->Milestones=Miles;Unit=WasUnit;Yaw=WasYaw;Aim=WasAim;Placement=WasPlace;
#endif
}

// A piece of the factory copied whole: look at a machine, press the key, and all that stands within 12 m of it, with its
// belts, pipes and wires, hangs before the player as a drawing to be set down again, as often as the pack can pay for it.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

static constexpr double GXPlanReach=1200;
static constexpr int32 GXPlanMost=40;
static bool GXRaised(FName K){return K=="Platform"||K=="Ramp";}

void UGenesisSession::DropPlan()
{
	for (auto& G:Ghosts) if (G.IsValid()) G->Destroy();
	Ghosts.Reset();PlanUnits.Reset();PlanLinks.Reset();PlanLow.Reset();PlanCost.Reset();PlanFine.Reset();
	PlanGood=false;
}
void UGenesisSession::CopyAround()
{
	const auto* Middle=Target();
	if (!Middle) return;
	if (S->Era<3) {Feedback(GX("Kopyalama Dəmir dövründə açılır","Copying opens in the Iron Age","Kopyalama Demir Çağında açılır"));return;}
	DropPlan();
	const FVector From=Middle->Pos;
	auto Part=[&](const FGXUnit& U){return U.Kind!="Socket"&&(S->Def(U.Kind)->Power!=0||UGenesisSave::Grid(U.Kind)||UGenesisSave::Store(U.Kind)||U.Kind=="Tank"||GXRaised(U.Kind));};
	if (!Part(*Middle)) return;
	TArray<int32> Near;
	for (int32 I=0;I<S->Units.Num();I++) if (Part(S->Units[I])&&FVector::Dist2D(S->Units[I].Pos,From)<GXPlanReach) Near.Add(I);
	Near.Sort([&](int32 A,int32 B){return FVector::DistSquared(S->Units[A].Pos,From)<FVector::DistSquared(S->Units[B].Pos,From);});
	const int32 Over=Near.Num()-GXPlanMost;
	if (Over>0) Near.SetNum(GXPlanMost);
	const double Floor=Land(From).Z;
	TSet<int32> In;
	for (int32 I:Near)
	{
		const auto& Was=S->Units[I];
		In.Add(Was.Id);
		FGXUnit U;
		U.Id=Was.Id;U.Kind=Was.Kind;U.Yaw=Was.Yaw;U.Recipe=Was.Recipe;U.Mark=Was.Mark;U.Light=Was.Light;U.Open=Was.Open;U.Parent=Was.Parent;U.Big=Was.Big||(U.Kind=="Miner"&&Shape(U.Kind)!=U.Kind); // a small one of an older save is copied small: its neighbours stand close
		U.Pos=Was.Pos-FVector(From.X,From.Y,Floor);
		PlanUnits.Add(U);
		PlanLow.Add(!GXRaised(U.Kind)&&FMath::Abs(Was.Pos.Z-Land(Was.Pos).Z)<40);
		auto* Ghost=Spawn(Shape(U.Kind,U.Big),Was.Pos,U.Yaw,false);
		Holo(Ghost);
		Ghosts.Add(Ghost);
	}
	for (const auto& Was:S->Links)
	{
		if (UGenesisSave::Flies(Was.Kind)||!In.Contains(Was.From)||!In.Contains(Was.To)) continue;
		FGXLink L;
		L.From=Was.From;L.To=Was.To;L.Kind=Was.Kind;L.Out=Was.Out;L.In=Was.In;
		L.Turn=Was.Turn;L.Forms=Was.Forms;
		for (const FVector& P:Was.Via) L.Via.Add(P-FVector(From.X,From.Y,Floor));
		PlanLinks.Add(L);
	}
	PlanFine.Init(true,PlanUnits.Num());
	PricePlan();
	PlanTurn=0;PlanNext=0;
	C->Sound(C->UiSelect,.6f);
	if (Over>0) {Feedback(FString::Printf(TEXT("%s   %d / %d"),*GX("Ən yaxın hissələr götürüldü:","The nearest parts were taken:","En yakın parçalar alındı:"),GXPlanMost,GXPlanMost+Over));ToastTime=5;}
}
// What can stand here, with the links between, and what that costs.
void UGenesisSession::PricePlan()
{
	PlanCost.Reset();
	auto Pay=[&](const TArray<FWWStack>& Cost1){for (const auto& T:Cost1) WWStacks::Add(PlanCost,T.Item,T.Count);};
	TSet<int32> In;
	for (int32 I=0;I<PlanUnits.Num();I++) if (PlanFine[I])
	{
		In.Add(PlanUnits[I].Id);
		Pay(S->Def(PlanUnits[I].Kind)->Cost);
		for (int32 M=2;M<=PlanUnits[I].Mark;M++) Pay(UGenesisSave::MarkCost(M,PlanUnits[I].Light));
	}
	for (const auto& L:PlanLinks) if (In.Contains(L.From)&&In.Contains(L.To)) for (int32 N=0;N<=L.Via.Num();N++) Pay(S->Def(L.Kind)->Cost);
}
bool UGenesisSession::PlanSpot(int32 I,FVector& At) const
{
	const auto& U=PlanUnits[I];
	const FName K=U.Kind,Body1=U.Big?Shown(K):K;
	const FRotator Turn(0,PlanTurn,0);
	At=PlanAt+Turn.RotateVector(U.Pos);
	const FVector Floor=Land(At);
	if (Floor.Z<-1000000) return false;
	if (PlanLow[I]) At.Z=Floor.Z;
	const float Heading=U.Yaw+PlanTurn;
	bool Good=true;
	if (K=="PlayerHouse") {if (!HouseSits(At,Heading,U.Big).IsNone()) return false;}
	const FGXLode* Rock=K=="Miner"&&PlanLow[I]?LodeFor(At):nullptr;
	if (Rock&&FVector::DistSquared2D(Rock->Seat,At)<450.*450) At=Rock->Seat; // each miner goes to the bed of rock beside its place
	else if (Rock) return false;
	else if (PlanLow[I]&&K!="PlayerHouse") Good=Level(At,Heading,Body1,K=="Pump"?26:K=="OilRig"?20:Body1!=K?22:13);
	else if (K=="Platform") for (int X:{-1,0,1}) for (int Y:{-1,0,1}) Good&=Land(At+FRotator(0,Heading,0).RotateVector(FVector(X,Y,0)*380)).Z<At.Z-8;
	const auto* Bed=DepositAt(At);
	if (K=="Miner") Good&=PlanLow[I]&&Bed&&Bed->Item!="Oil";
	if (K=="OilRig") Good&=PlanLow[I]&&Bed&&Bed->Item=="Oil";
	if (K=="Pump") Good&=PlanLow[I]&&PumpWater(At);
	if (K=="Forester") Good&=PlanLow[I]&&Grove(At)>=GroveFirs;
	const auto* Mesh=Models.Find(Body1);
	if (!Good||!Mesh||!*Mesh) return false;
	const auto Bounds=(*Mesh)->GetBounds();
	const FQuat R=FRotator(0,Heading,0).Quaternion();
	FVector Half=Bounds.BoxExtent,Mid1=At+R.RotateVector(Bounds.Origin);
	if (K=="Roof"||K=="Floor") Half.X=Half.Y=146; // as in Aim: the beams at its edge lie in those of its neighbour
	if (K=="PlayerHouse") Half=RoomOf(K,At,R,Mid1);
	FCollisionQueryParams Q;
	if (Ground) Q.AddIgnoredActor(Ground->GetOwner());
	if (K=="Miner") for (const auto& L:Lodes) Q.AddIgnoredActor(L.Body.Get());
	else if (PlanLow[I]&&K!="Pole"&&LodeUnder(At,FMath::Max(Half.X,Half.Y)*.7)) return false; // the rock is for miners
	if (PlotAt(K,At,Heading,0)>=0) return false;
	return !Blocked(Mid1+FVector(0,0,3),R,(Half-FVector(6)).ComponentMax(FVector(1)),Q);
}
void UGenesisSession::AimPlan()
{
	if (S->Time<PlanNext) return; // ten times a second: every part asks the ground
	PlanNext=S->Time+.1f;
	FHitResult H;
	FCollisionQueryParams Q;Q.AddIgnoredActor(C);
	const FVector Eye=C->Camera->GetComponentLocation(),Way=C->Camera->GetForwardVector();
	FVector At=C->GetWorld()->LineTraceSingleByChannel(H,Eye,Eye+Way*3000,ECC_WorldStatic,Q)?H.ImpactPoint:Eye+Way*2000;
	At=FVector(FMath::GridSnap(At.X,50.),FMath::GridSnap(At.Y,50.),0);
	PlanAt=At;PlanAt.Z=Land(At).Z;
	TArray<FVector> Spots;Spots.SetNum(PlanUnits.Num());
	for (int32 I=0;I<PlanUnits.Num();I++) PlanFine[I]=PlanSpot(I,Spots[I]);
	// What stood on a deck that cannot stand here does not stand either.
	for (bool More=true;More;)
	{
		More=false;
		for (int32 I=0;I<PlanUnits.Num();I++) if (PlanFine[I]&&PlanUnits[I].Parent)
			if (const int32 Under=PlanUnits.IndexOfByPredicate([&](const FGXUnit& U){return U.Id==PlanUnits[I].Parent;});Under>=0&&!PlanFine[Under]) {PlanFine[I]=false;More=true;}
	}
	// A miner off its bed or a pump on dry ground is left out, and the rest is built. The machine that was looked at must stand.
	PlanGood=PlanAt.Z>-1000000&&PlanFine[0];
	PricePlan();
	for (int32 I=0;I<PlanUnits.Num();I++)
	{
		const FVector Spot=Spots[I];
		const bool Fine=PlanFine[I];
		auto* Ghost=Ghosts[I].Get();
		if (!Ghost) continue;
		Ghost->SetActorHiddenInGame(Spot.Z<-1000000);
		Ghost->SetActorLocationAndRotation(Spot,FRotator(0,PlanUnits[I].Yaw+PlanTurn,0));
		HoloTint(Ghost,Fine?GXC::HoloFits:GXC::HoloBad);
	}
}
void UGenesisSession::PlacePlan()
{
	PlanNext=0;AimPlan();
	SetPlan();
	PlanNext=0;
}
void UGenesisSession::SetPlan()
{
	if (!PlanGood) {Feedback(GX("Baxdığın maşın burada dura bilmir","The machine you copied cannot stand there","Kopyaladığın makine orada duramaz"));return;}
	FGenesisDef Whole;Whole.Cost=PlanCost;
	if (!CanMake(Whole,true))
	{
		FString Short;
		for (const auto& T:PlanCost) if (const int32 Lack=T.Count-Has(T.Item);Lack>0) Short+=FString::Printf(TEXT("%d %s   "),Lack,*Name(T.Item));
		SelfLacks(Whole);Feedback(GX("Çatmır:   ","Missing:   ","Eksik:   ")+Short);ToastTime=5;
		return;
	}
	// All places first: what is set down must not stand in the way of the next piece.
	TArray<FVector> Spots;Spots.SetNum(PlanUnits.Num());
	for (int32 I=0;I<PlanUnits.Num();I++) PlanSpot(I,Spots[I]);
	TMap<int32,int32> New;
	int32 Set=0;
	for (int32 I=0;I<PlanUnits.Num();I++) if (PlanFine[I]) New.Add(PlanUnits[I].Id,S->NextId+Set++);
	for (int32 I=0;I<PlanUnits.Num();I++) if (PlanFine[I])
	{
		const auto& U=PlanUnits[I];
		AddUnit(U.Kind,Spots[I],FRotator::NormalizeAxis(U.Yaw+PlanTurn),New.FindRef(U.Parent),0,U.Big);
		auto& Made=S->Units.Last();
		Made.Recipe=U.Recipe;Made.Mark=U.Mark;Made.Light=U.Light;Made.Open=(U.Kind=="Switch"||U.Kind=="TruckStop")&&U.Open;
		if (U.Kind=="Miner") if (const auto* Bed=DepositAt(Spots[I])) {Made.Ore=Bed->Item;Made.Rich=Bed->Rich;}
		S->Did(U.Kind);S->Milestones.AddUnique(U.Kind);
	}
	for (const auto& Was:PlanLinks) if (New.Contains(Was.From)&&New.Contains(Was.To))
	{
		FGXLink L=Was;
		L.From=New[Was.From];L.To=New[Was.To];
		for (FVector& P:L.Via) {P=PlanAt+FRotator(0,PlanTurn,0).RotateVector(P);P.Z=FMath::Max(P.Z,Land(P).Z+62);}
		for (float& Way1:L.Turn) Way1=FRotator::NormalizeAxis(Way1+PlanTurn);
		S->Links.Add(L);
		S->Connect();
		SpawnLink(S->Links.Last());
		S->Did(L.Kind);
	}
	C->Sound(C->ForgeSounds,.7f);
	const int32 Off=PlanUnits.Num()-Set;
	Feedback(FString::Printf(TEXT("%s   %d"),*GX("Quruldu","Built","Kuruldu"),Set)+(Off?FString::Printf(TEXT("      %s   %d"),*GX("Burada dura bilməyən:","Could not stand here:","Burada duramayan:"),Off):FString()));
	if (Off) ToastTime=5;
}
// Part of -gxeratest: the chain that test has just built is copied and set down beside itself.
void UGenesisSession::PlanTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS PLAN ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS PLAN FAIL: %s"),What);}};
	const int32 Mill=S->Units.IndexOfByPredicate([](const FGXUnit& U){return U.Kind=="Windmill";});
	if (Mill<0) return;
	const auto Bag=C->Inventory->GetStacks();
	const int32 Old=Unit,Had=S->Units.Num(),HadLinks=S->Links.Num();
	Unit=Mill;CopyAround();
	Expect(Planning()&&PlanUnits.Num()>=2&&PlanLinks.Num()>=1&&Ghosts.Num()==PlanUnits.Num(),TEXT("a windmill and what is round it are copied"));
	const int32 Parts=PlanUnits.Num(),Ties=PlanLinks.Num();
	// Set down where the ground takes it: tried in rings round the camp.
	bool Found=false;
	for (int32 R=2000;R<9000&&!Found;R+=500) for (int32 A=0;A<360&&!Found;A+=20)
	{
		PlanAt=Land(Origin+FRotator(0,A,0).Vector()*R);
		Found=PlanAt.Z>-1000000;
		FVector Spot;
		for (int32 I=0;I<Parts&&Found;I++) Found=PlanSpot(I,Spot);
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS PLAN %d parts, %d links, a place for it: %d"),Parts,Ties,Found);
	C->Inventory->SetStacks({});
	const float Reach=ChestReach;ChestReach=0;StoresAt=0; // the camp's chests are not to pay for it
	FGenesisDef Whole;Whole.Cost=PlanCost;
	Expect(!CanMake(Whole),TEXT("it has a price"));
	if (Found)
	{
		C->Inventory->SetStacks(PlanCost);
		PlanGood=true;SetPlan();
		Expect(S->Units.Num()==Had+Parts&&S->Links.Num()==HadLinks+Ties&&Lines.Num()==S->Links.Num()&&Bodies.Num()==S->Units.Num(),TEXT("set down whole, with its links"));
		Expect(C->Inventory->GetStacks().IsEmpty(),TEXT("and paid for exactly"));
		// Again with the last part left out, as a miner off its bed is. Nothing asks here whether the place is free.
		const int32 Now=S->Units.Num();
		PlanFine.Last()=false;PricePlan();
		C->Inventory->SetStacks(PlanCost);SetPlan();
		Expect(S->Units.Num()==Now+Parts-1&&Lines.Num()==S->Links.Num()&&C->Inventory->GetStacks().IsEmpty(),TEXT("a part that cannot stand is left out and not paid for"));
	}
	DropPlan();
	Expect(!Planning()&&Ghosts.IsEmpty(),TEXT("and put away"));
	Unit=Old;C->Inventory->SetStacks(Bag);ChestReach=Reach;StoresAt=0;
#endif
}
#undef GX

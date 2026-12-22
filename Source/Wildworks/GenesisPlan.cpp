// A piece of the factory copied whole: look at a machine, press the key, and all that stands within 12 m of it, with its
// belts, pipes and wires, hangs before the player as a drawing to be set down again, as often as the pack can pay for it.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Materials/MaterialInstanceDynamic.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

static constexpr double GXPlanReach=1200;
static constexpr int32 GXPlanMost=40;
static bool GXRaised(FName K){return K=="Platform"||K=="Ramp";}

void UGenesisSession::DropPlan()
{
	for (auto& G:Ghosts) if (G.IsValid()) G->Destroy();
	Ghosts.Reset();PlanUnits.Reset();PlanLinks.Reset();PlanLow.Reset();PlanCost.Reset();
	PlanGood=false;
}
void UGenesisSession::CopyAround()
{
	const auto* Middle=Target();
	if (!Middle) return;
	if (S->Era<3) {Feedback(GX("Köçürmə Dəmir dövründə açılır","Copying opens in the Iron Age","Kopyalama Demir Çağında açılır"));return;}
	DropPlan();
	const FVector From=Middle->Pos;
	auto Part=[&](const FGXUnit& U){return U.Kind!="Socket"&&(S->Def(U.Kind)->Power!=0||UGenesisSave::Grid(U.Kind)||UGenesisSave::Store(U.Kind)||U.Kind=="Tank"||GXRaised(U.Kind));};
	if (!Part(*Middle)) return;
	TArray<int32> Near;
	for (int32 I=0;I<S->Units.Num();I++) if (Part(S->Units[I])&&FVector::Dist2D(S->Units[I].Pos,From)<GXPlanReach) Near.Add(I);
	Near.Sort([&](int32 A,int32 B){return FVector::DistSquared(S->Units[A].Pos,From)<FVector::DistSquared(S->Units[B].Pos,From);});
	if (Near.Num()>GXPlanMost) Near.SetNum(GXPlanMost);
	const double Floor=Land(From).Z;
	TSet<int32> In;
	auto Pay=[&](const TArray<FWWStack>& Cost1){for (const auto& T:Cost1) WWStacks::Add(PlanCost,T.Item,T.Count);};
	auto* Skin=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Preview.M_Preview"));
	for (int32 I:Near)
	{
		const auto& Was=S->Units[I];
		In.Add(Was.Id);
		FGXUnit U;
		U.Id=Was.Id;U.Kind=Was.Kind;U.Yaw=Was.Yaw;U.Recipe=Was.Recipe;U.Mark=Was.Mark;U.Open=Was.Open;U.Parent=Was.Parent;
		U.Pos=Was.Pos-FVector(From.X,From.Y,Floor);
		PlanUnits.Add(U);
		PlanLow.Add(!GXRaised(U.Kind)&&FMath::Abs(Was.Pos.Z-Land(Was.Pos).Z)<40);
		Pay(S->Def(U.Kind)->Cost);
		for (int32 M=2;M<=U.Mark;M++) Pay(UGenesisSave::MarkCost(M));
		auto* Ghost=Spawn(U.Kind,Was.Pos,U.Yaw,false);
		for (int32 M=0;M<Ghost->GetStaticMeshComponent()->GetNumMaterials();M++) Ghost->GetStaticMeshComponent()->CreateDynamicMaterialInstance(M,Skin);
		Ghosts.Add(Ghost);
	}
	for (const auto& Was:S->Links)
	{
		if (Was.Kind=="Air"||!In.Contains(Was.From)||!In.Contains(Was.To)) continue;
		FGXLink L;
		L.From=Was.From;L.To=Was.To;L.Kind=Was.Kind;L.Out=Was.Out;L.In=Was.In;
		PlanLinks.Add(L);
		Pay(S->Def(L.Kind)->Cost);
	}
	PlanTurn=0;PlanNext=0;
	C->Sound(C->UiSelect,.6f);
}
bool UGenesisSession::PlanSpot(int32 I,FVector& At) const
{
	const auto& U=PlanUnits[I];
	const FName K=U.Kind;
	const FRotator Turn(0,PlanTurn,0);
	At=PlanAt+Turn.RotateVector(U.Pos);
	const FVector Floor=Land(At);
	if (Floor.Z<-1000000) return false;
	if (PlanLow[I]) At.Z=Floor.Z;
	const float Heading=U.Yaw+PlanTurn;
	bool Good=true;
	if (PlanLow[I]) Good=Level(At,Heading,K,K=="Pump"?26:K=="OilRig"?20:13);
	else if (K=="Platform") for (int X:{-1,0,1}) for (int Y:{-1,0,1}) Good&=Land(At+FRotator(0,Heading,0).RotateVector(FVector(X,Y,0)*380)).Z<At.Z-8;
	const auto* Bed=DepositAt(At);
	if (K=="Miner") Good&=PlanLow[I]&&Bed&&Bed->Item!="Oil";
	if (K=="OilRig") Good&=PlanLow[I]&&Bed&&Bed->Item=="Oil";
	if (K=="Pump") Good&=PlanLow[I]&&Wetland(At);
	const auto* Mesh=Models.Find(K);
	if (!Good||!Mesh||!*Mesh) return false;
	const auto Bounds=(*Mesh)->GetBounds();
	const FQuat R=FRotator(0,Heading,0).Quaternion();
	FCollisionQueryParams Q;
	if (Ground) Q.AddIgnoredActor(Ground->GetOwner());
	return !Blocked(At+R.RotateVector(Bounds.Origin)+FVector(0,0,3),R,(Bounds.BoxExtent-FVector(6)).ComponentMax(FVector(1)),Q);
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
	PlanGood=PlanAt.Z>-1000000;
	for (int32 I=0;I<PlanUnits.Num();I++)
	{
		FVector Spot;
		const bool Fine=PlanSpot(I,Spot);
		PlanGood&=Fine;
		auto* Ghost=Ghosts[I].Get();
		if (!Ghost) continue;
		Ghost->SetActorHiddenInGame(Spot.Z<-1000000);
		Ghost->SetActorLocationAndRotation(Spot,FRotator(0,PlanUnits[I].Yaw+PlanTurn,0));
		auto* M=Ghost->GetStaticMeshComponent();
		for (int32 J=0;J<M->GetNumMaterials();J++) if (auto* Skin=Cast<UMaterialInstanceDynamic>(M->GetMaterial(J))) Skin->SetVectorParameterValue("Color",Fine?FLinearColor(.02,.94,.59):FLinearColor(1,.04,.01));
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
	if (!PlanGood) {Feedback(GX("Qırmızı hissələr burada dura bilmir","The red parts cannot stand there","Kırmızı parçalar orada duramaz"));return;}
	FGenesisDef Whole;Whole.Cost=PlanCost;
	if (!CanMake(Whole,true))
	{
		FString Short;
		for (const auto& T:PlanCost) if (const int32 Lack=T.Count-C->Inventory->CountOf(T.Item);Lack>0) Short+=FString::Printf(TEXT("%d %s   "),Lack,*Name(T.Item));
		Feedback(GX("Çatmır:   ","Missing:   ","Eksik:   ")+Short);ToastTime=5;
		return;
	}
	// All places first: what is set down must not stand in the way of the next piece.
	TArray<FVector> Spots;Spots.SetNum(PlanUnits.Num());
	for (int32 I=0;I<PlanUnits.Num();I++) PlanSpot(I,Spots[I]);
	TMap<int32,int32> New;
	for (int32 I=0;I<PlanUnits.Num();I++) New.Add(PlanUnits[I].Id,S->NextId+I);
	for (int32 I=0;I<PlanUnits.Num();I++)
	{
		const auto& U=PlanUnits[I];
		AddUnit(U.Kind,Spots[I],FRotator::NormalizeAxis(U.Yaw+PlanTurn),New.FindRef(U.Parent));
		auto& Made=S->Units.Last();
		Made.Recipe=U.Recipe;Made.Mark=U.Mark;Made.Open=U.Kind=="Switch"&&U.Open;
		if (U.Kind=="Miner") if (const auto* Bed=DepositAt(Spots[I])) {Made.Ore=Bed->Item;Made.Rich=Bed->Rich;}
		S->Did(U.Kind);S->Milestones.AddUnique(U.Kind);
	}
	for (const auto& Was:PlanLinks)
	{
		FGXLink L=Was;
		L.From=New[Was.From];L.To=New[Was.To];
		S->Links.Add(L);
		S->Connect();
		SpawnLink(S->Links.Last());
		S->Did(L.Kind);
	}
	C->Sound(C->ForgeSounds,.7f);
	Feedback(FString::Printf(TEXT("%s   %d"),*GX("Quruldu","Built","Kuruldu"),PlanUnits.Num()));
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
	FGenesisDef Whole;Whole.Cost=PlanCost;
	Expect(!CanMake(Whole),TEXT("it has a price"));
	if (Found)
	{
		C->Inventory->SetStacks(PlanCost);
		PlanGood=true;SetPlan();
		Expect(S->Units.Num()==Had+Parts&&S->Links.Num()==HadLinks+Ties&&Lines.Num()==S->Links.Num()&&Bodies.Num()==S->Units.Num(),TEXT("set down whole, with its links"));
		Expect(C->Inventory->GetStacks().IsEmpty(),TEXT("and paid for exactly"));
	}
	DropPlan();
	Expect(!Planning()&&Ghosts.IsEmpty(),TEXT("and put away"));
	Unit=Old;C->Inventory->SetStacks(Bag);
#endif
}
#undef GX

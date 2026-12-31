#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "GenesisBuilder.h"
#include "GenesisStove.h"
#include "WWDiary.h"
#include "Algo/Reverse.h"
#include "GenesisCoop.h"
#include "PhysicsEngine/BodySetup.h"
#include "UObject/UObjectIterator.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWResourceNode.h"
#include "WWIsland.h"
#include "WWStream.h"
#include "EngineUtils.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Misc/ScopeExit.h"
#include "WWSettings.h"

static constexpr double GXDeepest=250; // so far the ground may lie below a house's floor
static constexpr double GXEaves=289.4; // how high the walls of a house stand over its floor
static bool WallPiece(FName K){return K=="Wall"||K=="Door"||K=="Window";}
static bool Pitched(FName K){return K=="RoofSlope"||K=="RoofPeak";} // a cell of a roof with a fall: to one side, or to both
static bool Deck(FName K){return K=="Floor"||K=="Base"||K=="Roof"||K=="Platform";}
void UGenesisSession::AddUnit(FName K,FVector Where,float Heading,int32 Parent,int32 Id,bool bBig)
{
	auto& U=S->Units.AddDefaulted_GetRef();
	U.Id=Id>0?Id:S->NextId++; U.Kind=K; U.Pos=Where; U.Yaw=Heading; U.Parent=Parent; U.Big=bBig&&Shape(K)!=K;
	SpawnUnit(U);
	Tidy(K,Bodies.Last().Body.Get());
	if (K=="PlayerHouse") ClearWood(HouseMiddle(S->Units.Last()),HouseWide(S->Units.Last().Big));
	S->Connect();
}
void UGenesisSession::SpawnUnit(const FGXUnit& U)
{
	auto& V=Bodies.AddDefaulted_GetRef();
	V.Body=UGenesisSave::Loose(U.Kind)?Spawn(U.Kind,U.Pos+FVector(0,0,48),U.Yaw,false):Spawn(Shape(U.Kind,U.Big),U.Pos,U.Yaw); // the top of a post, the rest comes with its belt
	Furnish(U,V);
	const FRotator Face(0,U.Yaw,0);
	if (U.Kind=="Burner") Model("BurnerWheel"); // Socket asks whether it wears its own body
	const bool Plugged=S->Def(U.Kind)->Power!=0||UGenesisSave::Packs(U.Kind)>0;
	if (Plugged&&U.Kind!="Lamp"&&U.Kind!="Radio"&&U.Kind!="Reader"&&U.Kind!="Antenna")
	{
		// The socket its wire goes into, and a lamp above it: green while it works.
		V.Light=Spawn("Plug",Socket(U),PlugYaw(U),false);
		Color(V.Light->GetStaticMeshComponent(),FLinearColor::Red,V.Light->GetStaticMeshComponent()->GetNumMaterials()-1);
	}
	if (U.Kind=="Platform"||UGenesisSave::Relay(U.Kind)) Prop(U,V);
	if (U.Kind=="Base") Footing(U,V);
	// The part that moves (GenesisBelt.cpp, Ride).
	const bool bSmall=Shape(U.Kind,U.Big)==U.Kind; // the large ones carry their pieces themselves (DressWorks)
	if (U.Kind=="Windmill"&&bSmall) V.Part=Spawn("Rotor",U.Pos+Face.RotateVector(FVector(62,0,742)),U.Yaw,false);
	if (Shape(U.Kind,U.Big)=="MinerBig") DressMiner(U,V);
	else if (U.Big&&Large(U.Kind)) DressWorks(U,V);
	else if (U.Kind=="Miner") V.Part=Spawn("Drill",U.Pos+FVector(0,0,120),U.Yaw,false);
	if (U.Kind=="OilRig"&&bSmall) {V.Part=Spawn("Beam",U.Pos+FVector(0,0,252),U.Yaw,false);DressRig(U,V);}
	if (U.Kind=="Forester"&&bSmall) V.Part=Spawn("Grab",U.Pos+Face.RotateVector(FVector(-46,34,197)),U.Yaw-67,false);
	if (V.Part.IsValid()) V.Part->GetStaticMeshComponent()->SetCastShadow(true);
	if (U.Kind=="Door") V.Part=Spawn("DoorFrame",U.Pos,U.Yaw); // stays while the leaf swings
	if (U.Kind=="PlayerHouse") Hang(U,V);
	if (U.Kind=="Burner") DressBurner(U,V);
}
void UGenesisSession::AddLink(int32 From,int32 To,FName Kind,int32 Out,int32 In,const FGXLay& Lay)
{
	auto& L=S->Links.AddDefaulted_GetRef();
	L.From=From;L.To=To;L.Kind=Kind;L.Lie(Lay);
	S->Connect();
	if (UGenesisSave::Laid(Kind)) {L.Out=-1;L.In=-1;L.Out=FMath::Max(0,FreeGate(S->Units[L.A],true,Kind=="Pipe",Out));L.In=FMath::Max(0,FreeGate(S->Units[L.B],false,Kind=="Pipe",In));}
	SpawnLink(L);
}
void UGenesisSession::UpdateVisuals()
{
	const FWWStep Step1(TEXT("the machines' look"));
	for(int32 I:S->Machines)
	{
		const auto& U=S->Units[I];auto& V=Bodies[I];
		if (const int32 Out=U.Live?0:1;Out!=V.Dark&&U.Kind!="Lamp") // screens, lamps and coals go out with it
		{
			V.Dark=Out;
			for (const auto& A:{V.Body,V.Part}) if (A.IsValid()) A->ForEachComponent<UStaticMeshComponent>(false,[&](UStaticMeshComponent* M){M->SetCustomPrimitiveDataFloat(1,Out);});
		}
		if(!V.Light.IsValid()||U.Kind=="Lamp")continue;
		if (auto* M=Cast<UMaterialInstanceDynamic>(V.Light->GetStaticMeshComponent()->GetMaterial(V.Light->GetStaticMeshComponent()->GetNumMaterials()-1)))
			M->SetVectorParameterValue("Color",U.Live?FLinearColor(.03f,2,.45f):U.Tripped?FLinearColor(2,.065f,.025f):FLinearColor(.35f,.03f,.01f));
	}
}
// Of the story's own things there is one of each, and none before the story gives it.
bool UGenesisSession::OneIsSet(FName K) const {return FGXSignal::Single(K)&&(Signal->Hides(K)||Signal->Stands(K));}
void UGenesisSession::HandsOff() // out of building, with nothing in his hands to be set down
{
	Building=NAME_None;StartId=0;C->bBuild=false;
	if (Preview.IsValid()) Preview->Destroy();
	Preview.Reset();
}
bool UGenesisSession::CanDraft(const FGenesisDef& D) const
{
	return D.Era<=S->Age()&&!S->Kept(D.Item)&&!Shut(D)&&!OneIsSet(D.Item);
}
bool UGenesisSession::CanMake(const FGenesisDef& D,bool Charge)
{
	const FName R=D.Requires;
	if (OneIsSet(D.Item)) return false;
	if (D.Era>S->Age()||S->Kept(D.Item)||Shut(D)) return false;
	if ((R=="Bench"||R=="Kiln")&&!S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Kind==R && FVector::Dist(U.Pos,C->GetActorLocation())<440;})) return false;
	if (const auto* Oven=R=="Kiln"?KilnHere():nullptr;Oven&&(KilnFull(*Oven,D)||KilnOther(*Oven,D))) return false;
	if ((D.Item=="Pick"||D.Item=="Axe"||D.Item=="Lantern")&&C->Inventory->CountOf(D.Item)) return false;
	const auto Price=Stove->Price(D); // in the kiln anything that burns does for the log
	for (const auto& T:Price) if (Has(T.Item)<T.Count) return false;
	if (Charge) Pay(Price);
	return true;
}
FString UGenesisSession::WhyNot(const FGenesisDef& D) const
{
	if (OneIsSet(D.Item)) return Tr(TEXT("Bu artıq qurulub"),TEXT("This one stands already"),TEXT("Bu zaten kurulu"));
	if (Shut(D)) return Builder->WhyShut(D.Item);
	if (const FName R=D.Requires;R=="Bench"||R=="Kiln")
	{
		double Least=1e9;
		for (const auto& U:S->Units) if (U.Kind==R) Least=FMath::Min(Least,FVector::Dist(U.Pos,C->GetActorLocation()));
		if (const auto* Its=S->Def(R);Least>1e8&&Its&&Shut(*Its)) return Name(R)+TEXT(": ")+Builder->WhyShut(R);
		if (Least>1e8) return R=="Bench"?Tr(TEXT("İş masası lazımdır: B ilə qur"),TEXT("Needs a workbench: build one with B"),TEXT("Tezgah gerekli: B ile kur")):Tr(TEXT("Odun sobası lazımdır: B ilə qur"),TEXT("Needs a kiln: build one with B"),TEXT("Ocak gerekli: B ile kur"));
		if (Least>=440) return R=="Bench"?Tr(TEXT("İş masasına yaxınlaş"),TEXT("Go up to the workbench"),TEXT("Tezgaha yaklaş")):Tr(TEXT("Odun sobasına yaxınlaş"),TEXT("Go up to the kiln"),TEXT("Ocağa yaklaş"));
	}
	if (const auto* Oven=D.Requires=="Kiln"?KilnHere():nullptr;Oven&&KilnOther(*Oven,D)) return Tr(TEXT("Əvvəlcə sobadan çıxar: "),TEXT("Take this out of the kiln first: "),TEXT("Önce ocaktan çıkar: "))+Name(KilnLies(*Oven,0));
	if (const auto* Oven=D.Requires=="Kiln"?KilnHere():nullptr;Oven&&KilnFull(*Oven,D)) return Tr(TEXT("Soba doludur"),TEXT("The kiln is full"),TEXT("Ocak dolu"));
	if ((D.Item=="Pick"||D.Item=="Axe"||D.Item=="Lantern")&&C->Inventory->CountOf(D.Item)) return Tr(TEXT("Bu səndə artıq var"),TEXT("You already have one"),TEXT("Bu sende zaten var"));
	FString Out;
	for (const auto& T:Stove->Price(D))
		if (const int32 Short=T.Count-Has(T.Item);Short>0) Out+=(Out.IsEmpty()?FString():FString(TEXT(", ")))+FString::Printf(TEXT("%d "),Short)+Name(T.Item).ToLower();
	return Out.IsEmpty()?Out:Tr(TEXT("Çatmır:  "),TEXT("Missing:  "),TEXT("Eksik:  "))+Out;
}
const TArray<int32>& UGenesisSession::NearChests() const
{
	if (StoresAt==GFrameCounter) return Stores;
	StoresAt=GFrameCounter;
	const FVector Here=C->GetActorLocation();
	const double Reach=ChestReach*(S->Gift(3)==2?2:1);
	TArray<TPair<double,int32>> Found;
	for (const auto& U:S->Units)
		if (const double Far=FVector::DistSquared(U.Pos,Here);UGenesisSave::Crate(U.Kind)&&Far<Reach*Reach) Found.Emplace(Far,U.Id);
	Found.Sort([](const TPair<double,int32>& A,const TPair<double,int32>& B){return A.Key<B.Key;});
	Stores.Reset();
	for (const auto& F:Found) Stores.Add(F.Value);
	return Stores;
}
int32 UGenesisSession::Has(FName K) const
{
	int32 N=C->Inventory->CountOf(K);
	for (int32 Id:NearChests()) if (const int32* At=S->Index.Find(Id)) N+=WWStacks::Count(S->Units[*At].Input,K);
	return N;
}
void UGenesisSession::Pay(const TArray<FWWStack>& Cost)
{
	for (const auto& T:Cost)
	{
		int32 Left=T.Count;
		auto Take=[&](int32 There){const int32 N=FMath::Min(There,Left);Left-=N;return -N;};
		C->Inventory->Add(T.Item,Take(C->Inventory->CountOf(T.Item)));
		for (int32 Id:NearChests()) if (const int32* At=S->Index.Find(Id)) WWStacks::Add(S->Units[*At].Input,T.Item,Take(WWStacks::Count(S->Units[*At].Input,T.Item)));
	}
	Provide();
}
FString UGenesisSession::Sources() const
{
	const int32 N=NearChests().Num();
	return N?Tr(TEXT("Çanta"),TEXT("Pack"),TEXT("Çanta"))+FString::Printf(TEXT(" + %d "),N)+Tr(TEXT("sandıq"),N>1?TEXT("chests"):TEXT("chest"),TEXT("sandık")):FString();
}
void UGenesisSession::Select(FName K)
{
	Building=K; C->BuildPick=1; SideTurn=0; SideOf=0; HouseTurn=0; HouseWall=-1; bDraft=false; StartId=0;StartGate=-1;StartOut=true;Unlead();CutLink=-1;
	Yaw=FMath::GridSnap(C->GetControlRotation().Yaw+(K=="PlayerHouse"?180.:0.),90.); // his house turns its door to him
	if(Preview.IsValid())Preview->Destroy();
	Preview.Reset();
	if(S->Def(K)->Group=="Link")return;
	Preview=Spawn(Shape(K),C->GetActorLocation(),0,false);
	Holo(Preview.Get());
}
// Electric Dreams is built from instanced meshes, which can be neither felled nor carried. The moment the player looks at
// one of its trees or loose stones from arm's reach, that one instance becomes a real tree (axe, falls, leaves a stump)
// or a stone to pick up with E, and the instance itself is shrunk away.
// A loose thing that was taken stays taken for as long as a felled tree does (Lifted, LayBack). Only trees the map gave
// collision can be looked at (its far background trees have none).
// Path: the mesh's asset path. With it every small plant of the map's plant library counts as leaves, not only the named ones.
FName LooseKind(const FString& N,const FString& Path=FString()) // and for GenesisIsland.cpp
{
	if(N.Contains(TEXT("Ground"))&&!N.Contains(TEXT("GroundCover")))return NAME_None;
	if(Path.Contains(TEXT("/3D_Plants/"))&&!N.Contains(TEXT("Hornbeam"))&&!N.Contains(TEXT("Moss"))&&!N.Contains(TEXT("Lichen"))&&!N.Contains(TEXT("Palm")))return "Leaf";
	if(N.Contains(TEXT("Shamrock")))return "Leaf";
	if(N.Contains(TEXT("Gravel"))||N.Contains(TEXT("Cobble"))||N.Contains(TEXT("Pebble"))||N.Contains(TEXT("Stone"))||N.Contains(TEXT("Rock"))||N.Contains(TEXT("Boulder")))return "Stone";
	if(N.Contains(TEXT("Leaves"))||N.Contains(TEXT("Leaf"))||N.Contains(TEXT("Fern"))||N.Contains(TEXT("GroundCover")))return "Leaf";
	if(N.Contains(TEXT("Stick"))||N.Contains(TEXT("Twig"))||N.Contains(TEXT("Branch"))||N.Contains(TEXT("WoodWild")))return "Branch";
	return NAME_None;
}
// Can one carry it off? Size: its longest side, cm. Of the vale's dry branches one in ten is longer than a metre and a half; a group
// of stones is one model, each of its stones no larger than a head.
static bool Handy(FName Kind,const FString& Name,double Size)
{
	return !Kind.IsNone()&&Size>1&&Size<(Kind=="Leaf"?420:Kind=="Branch"?240:Name.Contains(TEXT("StoneGroup"))?150:65);
}
// How far beside the look a loose thing lies, cm; 1e9: it is not meant. A branch is meant at its ends too, not only at its middle.
static double Beside(const UStaticMesh* Mesh,const FTransform& At,FName Kind,const FVector& P,const FVector& D,double Far)
{
	const FBoxSphereBounds B=Mesh->GetBounds();
	const FVector Mid=At.TransformPosition(B.Origin),V=Mid-P;
	const double Along=V.Dot(D);
	double Off=Along>0&&Along<Far?(V-D*Along).Size():1e9;
	if(Off>=42)Off=1e9;
	if(Kind=="Branch"&&V.SizeSquared()<400*400)
	{
		const FVector E=B.BoxExtent;
		const FVector Half=At.TransformVector((E.X>=E.Y&&E.X>=E.Z?FVector(E.X,0,0):E.Y>=E.Z?FVector(0,E.Y,0):FVector(0,0,E.Z))*.9);
		FVector On,Its;
		FMath::SegmentDistToSegmentSafe(P+D*15,P+D*FMath::Max(Far,16.),Mid-Half,Mid+Half,On,Its);
		if(const double Side=FVector::Dist(On,Its);Side<24)Off=FMath::Min(Off,Side);
	}
	return Off;
}
void UGenesisSession::Sweep(UInstancedStaticMeshComponent* T)
{
	if(S->Lifted.IsEmpty())return;
	for(int32 I=0;I<T->GetInstanceCount();I++)
	{
		FTransform At;
		if(!T->GetInstanceTransform(I,At,true)||At.GetScale3D().GetAbsMax()<.005)continue;
		const int32 Id=UGenesisSave::LooseAt(At.GetLocation());
		if(!S->Lifted.Contains(Id))continue;
		LooseWas.Add(Id,FGXLain{T,I,At});
		At.SetScale3D(FVector(.001));T->UpdateInstanceTransform(I,At,true,true,true);
	}
}
void UGenesisSession::Claim(const FHitResult& H)
{
	auto* Many=Cast<UInstancedStaticMeshComponent>(H.GetComponent());
	FTransform At;
	if (!Many||!Many->GetStaticMesh()||!Many->GetInstanceTransform(H.Item,At,true)) return;
	UStaticMesh* Mesh=Many->GetStaticMesh();
	const FString Name=Mesh->GetName();
	const FVector Size=Mesh->GetBounds().BoxExtent*2*At.GetScale3D();
	const bool Tree=Name.Contains(TEXT("Hornbeam_Forest"))||Name.Contains(TEXT("Hornbeam_Field"));
	const FName Kind=LooseKind(Name,Mesh->GetPathName());
	const bool Stone=Handy(Kind,Name,Size.GetAbsMax());
	const bool Mine=!Stone&&Kind=="Stone"&&Size.GetAbsMax()>=65&&Size.GetAbsMax()<390
  &&!Name.Contains(TEXT("Cliff"))&&!Name.Contains(TEXT("Shelf"))&&!Name.Contains(TEXT("Path"))
  &&Size.GetAbs().Z>35;
	if ((!Tree&&!Stone&&!Mine)||At.GetScale3D().GetAbsMax()<.005)return;
	FTransform Gone=At; Gone.SetScale3D(FVector(.001));
	if(!Many->UpdateInstanceTransform(H.Item,Gone,true,true,true))return;
	if (Tree||Mine)
 {
  if(S->Cut.ContainsByPredicate([&](const FVector& P){return UGenesisSave::SameTree(P,At.GetLocation());}))return;
  auto* N=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),At,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		N->Mesh->SetStaticMesh(Mesh);
		for (int32 I=0;I<Many->GetNumMaterials();I++) N->Mesh->SetMaterial(I,Many->GetMaterial(I));
		if(Mine)
  {
   N->Item="Stone";N->RequiredTool=EWWTool::Pickaxe;N->Hits=4;N->YieldPerHit=2;
   N->TrunkRadius=0;N->FallSeconds=0;N->Mesh->SetCollisionProfileName(TEXT("BlockAll"));
   N->FinishSpawning(At);return;
  }
  N->Item="Wood"; N->RequiredTool=EWWTool::Axe; N->Hits=FMath::Clamp(int32(Size.Z/200),4,10); N->YieldPerHit=2; N->TrunkRadius=28;
		N->SpentMesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Props/tree_stump_01/StaticMeshes/tree_stump_01.tree_stump_01")); N->FallSeconds=2.6f;
		N->FinishSpawning(At);
		return;
	}
	const int32 Id=UGenesisSave::LooseAt(At.GetLocation());
	LooseWas.Add(Id,FGXLain{Many,H.Item,At});
	if(S->Lifted.Contains(Id))return;
	auto* A=C->GetWorld()->SpawnActor<AStaticMeshActor>(At.GetLocation(),At.Rotator());
	auto* M=A->GetStaticMeshComponent();
	M->SetMobility(EComponentMobility::Movable); M->SetStaticMesh(Mesh); A->SetActorScale3D(At.GetScale3D());
	for (int32 I=0;I<Many->GetNumMaterials();I++) M->SetMaterial(I,Many->GetMaterial(I));
	M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Items.Add({Id,Kind,A,Kind=="Stone"&&Size.GetAbsMax()>25?3:Size.GetAbsMax()>90?2:1});
}
// E held: takes whatever the crosshair passes over, one thing after another, also what it passed while the hand was still busy.
// Each thing once: with a full pack it would be tried for ever. Returns false when there is nothing to take.
bool UGenesisSession::Gather()
{
	if(Items.IsValidIndex(Pickup))Swept.AddUnique(Items[Pickup].Model);
	while(!Swept.IsEmpty())
	{
		const TWeakObjectPtr<AStaticMeshActor> Next=Swept[0];Swept.RemoveAt(0);
		if(!Next.IsValid()||Tried.Contains(Next))continue;
		const FVector At=Next->GetStaticMeshComponent()->Bounds.Origin;
		if(FVector::Dist(At,C->GetActorLocation())>430)continue;
		Tried.Add(Next);
		Contact=Next.Get();GrabPoint=At;
		Action=ActionLength=Swept.Num()>1?.18f:.27f;Pending="Grab";bContact=false;GrabLeft=!GrabLeft; // quicker than a single press: this is a sweep, not a reach
		return true;
	}
	return false;
}
// Not everything lies on the ground: loose bast and vines hang from a trunk, a broken bough is caught on it, a low twig is within reach.
void UGenesisSession::HangUp(FGXPickup& I,int32 Key)
{
	static const TMap<FName,FName> Looks={{"Fiber","HangFiber"},{"Branch","HangBranch"},{"Leaf","HangLeaf"},{"Berry","HangBerry"}};
	const FName* Look=Looks.Find(I.Kind);
	UStaticMesh* Mesh=Look?Model(*Look):nullptr;
	auto* A=I.Model.Get();
	if(!Mesh||!A)return; // not brought in yet
	const FVector P=A->GetActorLocation();
	TArray<FOverlapResult> Near;
	C->GetWorld()->OverlapMultiByObjectType(Near,P+FVector(0,0,120),FQuat::Identity,FCollisionObjectQueryParams(ECC_Destructible),FCollisionShape::MakeSphere(480));
	const AWWResourceNode* Tree=nullptr;
	for(const auto& O:Near)if(const auto* N=Cast<AWWResourceNode>(O.GetActor());N&&N->Item=="Wood"&&!N->bSpent&&N->TrunkRadius*N->GetActorScale3D().X>=11
		&&(!Tree||FVector::DistSquared2D(N->GetActorLocation(),P)<FVector::DistSquared2D(Tree->GetActorLocation(),P)))Tree=N;
	if(!Tree)return;
	const FVector Foot=Tree->GetActorLocation(),Way=(P-Foot).GetSafeNormal2D();
	if(Way.IsNearlyZero())return;
	FRandomStream R(Key*7+3);
	const FVector From(FVector(Foot.X,Foot.Y,FMath::Max(P.Z,Foot.Z)+R.FRandRange(I.Kind=="Branch"?134.f:112.f,168.f))+Way*230);
	FCollisionQueryParams Q;Q.bTraceComplex=true;Q.AddIgnoredActor(C);
	FHitResult H;
	if(!C->GetWorld()->LineTraceSingleByChannel(H,From,From-Way*235,ECC_Visibility,Q)||H.GetActor()!=Tree)return;
	auto* M=A->GetStaticMeshComponent();
	M->SetStaticMesh(Mesh);
	A->SetActorTransform(FTransform(FRotator(R.FRandRange(-7.f,7.f),float(Way.Rotation().Yaw)+R.FRandRange(-14.f,14.f),0),H.ImpactPoint-Way*1.5,FVector(R.FRandRange(.85f,1.15f))));
	M->SetCastShadow(true);
	M->SetCullDistance(5200);
	I.Tree=const_cast<AWWResourceNode*>(Tree);I.Fall=P;
	UE_LOG(LogTemp,Verbose,TEXT("GENESIS hangs: %s on %s at %s, %.0f degrees round it"),*I.Kind.ToString(),*Tree->GetName(),*A->GetActorLocation().ToCompactString(),Way.Rotation().Yaw);
}
// Whose tree is felled comes down with it; the first blow of an axe shakes it loose too, or it would hang before the edge.
void UGenesisSession::HangTick(const AActor* Shaken)
{
	// How each lies on the ground, and how high the end that was on the trunk: measured on the models. Bast hangs down and lies down; a twig stands out from
	// the trunk, and tipped over like bast it went 80 cm into the ground, berries and all.
	auto HowLies=[](FName K,double& Up1){Up1=K=="Fiber"?9:K=="Branch"?4:-5;return K=="Fiber"?-88.:K=="Leaf"?35.:40.;};
	const double Now1=C->GetWorld()->GetTimeSeconds();
	TArray<AActor*> Laid1;
	bHangs=false;
	for(auto& I:Items)if(!I.Fall.IsZero())
	{
		auto* A=I.Model.Get();
		if(I.Down<0)
		{
			if(I.Tree.IsValid()&&I.Tree.Get()!=Shaken&&!Cast<AWWResourceNode>(I.Tree.Get())->bSpent)continue;
			I.Down=0;I.DownAt=Now1;
			if(A)
			{
				I.Hung=A->GetActorTransform();
				if(const FVector Under=Land(I.Hung.GetLocation()+A->GetActorForwardVector().GetSafeNormal2D()*30);Under.Z>-1000000&&FMath::Abs(Under.Z-I.Hung.GetLocation().Z)<400)I.Fall=Under; // at the foot of its tree
			}
			UE_LOG(LogTemp,Verbose,TEXT("GENESIS swing: what hung on %s lets go at %s (%s)"),*GetNameSafe(I.Tree.Get()),*I.Hung.GetLocation().ToCompactString(),*I.Kind.ToString());
		}
		double Up1=0;
		const double Tips=HowLies(I.Kind,Up1);
		const FVector Lies=I.Fall+FVector(0,0,Up1);
		const double Drop=FMath::Max(I.Hung.GetLocation().Z-Lies.Z,1.);
		I.Down=A?FMath::Min(1.,490*FMath::Square(Now1-I.DownAt)/Drop):1; // free fall
		if(A)A->SetActorLocationAndRotation(FMath::Lerp(I.Hung.GetLocation(),Lies,double(I.Down)),
			FQuat::Slerp(I.Hung.GetRotation(),FRotator(Tips,I.Hung.Rotator().Yaw,0).Quaternion(),I.Down));
		if(I.Down<1){bHangs=true;continue;}
		if(A)Clatter(TEXT("chop_branch"),3,nullptr,0,Lies,.35f,1.25f,false);
		if(A&&I.Kind=="Berry")Laid1.Add(A);
		UE_LOG(LogTemp,Display,TEXT("GENESIS swing: %s lies at %s after %.1f s, the ground there at %.0f"),*I.Kind.ToString(),A?*A->GetActorLocation().ToCompactString():TEXT("-"),Now1-I.DownAt,Land(Lies).Z);
		I.Fall=FVector::ZeroVector;I.Down=-1;
	}
	for(AActor* A:Laid1)Tidy("Berry",A); // it is looked for by whoever is hungry
}
// Is the thing the player looks at plain ground (and not a building, a pickup, the station or a tree)?
bool UGenesisSession::IsGround(const FHitResult& H) const
{
	if (Ground) return H.GetComponent()==Ground;
	const AActor* A=H.GetActor();
	return A && PlaceOf(A)<0 && NoteOf(A).IsNone() && Unit<0 && Pickup<0 && A!=Station.Get() && !A->IsA<AWWResourceNode>();
}
// Small things on the ground, which the look need not meet exactly: what lies nearest to its line is meant.
void UGenesisSession::LookLoose(bool Hit,const FHitResult& H,const FVector& P,const FVector& D)
{
	if(!C->bBuild && Pickup<0 && (!Hit || IsGround(H)))
	{
		// Decorative foliage often has no collision. Query nearby instances only.
		if(!Ground&&S->Time>=ScanAt)
		{
			ScanAt=S->Time+.14f;
			const double Far=Hit?FMath::Min(345.,double(H.Distance)+18):345.;
			double Nearest=1e9;
			UInstancedStaticMeshComponent* SelectedMesh=nullptr;
			int32 Index=-1;
			for(auto Weak:Forage)if(auto* Mesh=Weak.Get();Mesh&&Mesh->GetStaticMesh()&&Mesh->Bounds.GetBox().ComputeSquaredDistanceToPoint(P)<360*360)
			{
				const FString Its=Mesh->GetStaticMesh()->GetName();
				const FName Kind=LooseKind(Its,Mesh->GetStaticMesh()->GetPathName());
				for(int32 Id:Mesh->GetInstancesOverlappingSphere(P+D*185,186,true))
				{
					FTransform At;
					if(!Mesh->GetInstanceTransform(Id,At,true)||At.GetScale3D().GetAbsMax()<.005)continue;
					if(!Handy(Kind,Its,(Mesh->GetStaticMesh()->GetBounds().BoxExtent*2*At.GetScale3D()).GetAbsMax()))continue;
					if(const double Dist=Beside(Mesh->GetStaticMesh(),At,Kind,P,D,Far);Dist<Nearest)
					{Nearest=Dist;SelectedMesh=Mesh;Index=Id;}
				}
			}
			if(SelectedMesh){FHitResult Loose;Loose.Component=SelectedMesh;Loose.Item=Index;Claim(Loose);}
		}
		double Best=1e9;
		const double Far=Hit?FMath::Min(345.,double(H.Distance)+20):345.;
		for(int32 I=0;I<Items.Num();I++) if(auto* A=Items[I].Model.Get();A&&A->GetStaticMeshComponent()->GetStaticMesh()&&FVector::DistSquared(A->GetActorLocation(),P)<600*600)
			if(const double Dist=Beside(A->GetStaticMeshComponent()->GetStaticMesh(),A->GetActorTransform(),Items[I].Kind,P,D,Far);Dist<Best){Best=Dist;Pickup=I;}
	}
}
// A plan, seen as if it were a thing.
void UGenesisSession::LookPlan(const FVector& P,const FVector& D,bool& Hit,FHitResult& H)
{
	// A plan has no body to meet: whichever is nearer, it or the thing behind it, is what is looked at.
	double Far=C->bBuild?1050:450;
	if(Hit)Far=FMath::Min(Far,double(H.Distance)+8);
	if(!C->bBuild&&Items.IsValidIndex(Pickup)&&Items[Pickup].Model.IsValid())Far=FMath::Min(Far,FVector::Dist(P,Items[Pickup].Model->GetStaticMeshComponent()->Bounds.Origin));
	FVector On=FVector::ZeroVector,Out=FVector::UpVector;
	// What lies or grows inside the drawing of a house is behind its face: looked at itself, it is what E takes.
	bool bThing=false;
	if(!C->bBuild&&Items.IsValidIndex(Pickup)&&Items[Pickup].Model.IsValid())
	{
		const FVector V=Items[Pickup].Model->GetStaticMeshComponent()->Bounds.Origin-P;
		bThing=Focus.Get()==Items[Pickup].Model.Get()||(V-D*V.Dot(D)).Size()<20;
	}
	// Whoever stands in the middle of the drawing of a house means it when he looks at bare ground or into the air, and no beast is near that he may want to strike.
	const bool bRound=!C->bBuild&&Unit<0&&Pickup<0&&(!Hit||IsGround(H))&&!Beasts.ContainsByPredicate([&](const auto& B){return B.IsValid()&&!B->bDead&&FVector::DistSquared(B->GetActorLocation(),P)<900.*900;});
	Plot=bThing?-1:FindSite(P,D,Far,On,Out,bRound);
	if(Plot>=0&&C->bBuild){const FName Its=S->Sites[Plot].U.Kind;if(!Deck(Its)&&!WallPiece(Its)&&!Pitched(Its)&&Its!="Stairs"&&Its!="Ramp")Plot=-1;} // nothing goes on a planned chest: he means the ground behind it
	if(Plot>=0)
	{
		Unit=Pickup=Link=-1;Focus=nullptr;Aim=On;Hit=true;
		H=FHitResult();H.ImpactPoint=H.Location=On;H.ImpactNormal=Out;H.Distance=float(FVector::Dist(P,On));
	}
}
// The machine a line is to be led to, also where the look goes through a gap in it.
void UGenesisSession::LookThrough(const FVector& P,const FVector& D,bool Hit,const FHitResult& H)
{
	if (Unit<0&&Pickup<0&&Plot<0)
	{
		double Close=Hit?double(H.Distance):1050.;
		for (int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++)
		{
			const auto& U=S->Units[I];
			if (U.Id==StartId||FVector::DistSquared(U.Pos,P)>1800.*1800||!Bodies[I].Body.IsValid()) continue;
			if (S->Def(U.Kind)->Power==0&&!UGenesisSave::Grid(U.Kind)&&!UGenesisSave::Crate(U.Kind)&&U.Kind!="Tank") continue;
			const auto* M=Bodies[I].Body->GetStaticMeshComponent();
			if (!M->GetStaticMesh()) continue;
			const FBox Room=M->GetStaticMesh()->GetBoundingBox();
			const FTransform& At=M->GetComponentTransform();
			const FVector From=At.InverseTransformPosition(P),To=At.InverseTransformPosition(P+D*Close);
			FVector Spot,Side;float Part=1;
			if (Room.IsInside(From)||!FMath::LineExtentBoxIntersection(Room,From,To,FVector::ZeroVector,Spot,Side,Part)) continue;
			Close*=Part;Unit=I;
		}
		if (Unit>=0) {Focus=Bodies[Unit].Body.Get();Aim=P+D*Close;}
	}
}
// A splitter, a merger or a sorter, put into a belt that runs already.
void UGenesisSession::PutInBelt(FName K,const FVector& P)
{
	const FQuat Face=FRotator(0,Yaw,0).Quaternion();
	FVector Middle;
	FVector Half=RoomOf(K,Placement,Face,Middle);
	Half.Z=FMath::Max(5.,Half.Z-14);Middle.Z+=14; // the belt runs level over ground that does not
	FCollisionQueryParams Check;Check.AddIgnoredActor(C);
	if (Ground) Check.AddIgnoredActor(Ground->GetOwner());
	AActor* By=nullptr;
	FaultPlot=PlotAt(K,Placement,Yaw,0); // a plan has no body, and its place is taken all the same
	Valid=!Blocked(Middle,Face,Half,Check,&By)&&FaultPlot<0;
	Fault=Valid?NAME_None:FName("Taken");FaultBy=By;
	if (FVector::Dist(Placement,P)>=1250) {Valid=false;Fault="Far";}
	if (!CanDraft(*S->Def(K))) Valid=false;
	Preview->SetActorHiddenInGame(false);
	Preview->SetActorLocationAndRotation(Placement,Face);
	ShowValid();
}
// The big house.
void UGenesisSession::PutHouse(FName K,const FVector& D,bool Flat)
{
	// The door looks at the player, and the house stands as far off as it must for him not to be inside it.
	FVector Off1=D.GetSafeNormal2D();
	if (Off1.IsNearlyZero()) Off1=FRotator(0,C->GetControlRotation().Yaw,0).Vector();
	FVector At1=Aim;
	for (int32 N=0;N<24&&HouseHolds(At1,Yaw,C->GetActorLocation(),60,Shape(K)!=K);N++) At1+=Off1*50;
	Placement=FVector(FMath::GridSnap(At1.X,10.),FMath::GridSnap(At1.Y,10.),0);
	Valid=Flat;
	if (!Flat) {Placement.Z=Aim.Z;Fault="Stand";}
	else if (const FName Why1=HouseSits(Placement,Yaw,Shape(K)!=K);!Why1.IsNone()) {Valid=false;Fault=Why1;}
}
// The floor of a house of his own, on the ground or beside the one that is looked at.
void UGenesisSession::PutBase(const FGXUnit* T,bool Floor)
{
	Placement.X=FMath::GridSnap(Aim.X,300.);
	Placement.Y=FMath::GridSnap(Aim.Y,300.);
	Placement.Z=FMath::GridSnap(Land(Placement).Z,10.)+30;
	if (Floor)
	{
		FVector V=Aim-T->Pos;
		Placement=T->Pos+(FMath::Abs(V.X)>FMath::Abs(V.Y)?FVector(FMath::Sign(V.X)*300,0,0):FVector(0,FMath::Sign(V.Y)*300,0));
		Valid=true;
	}
	// On a slope it lies level with the upper side, and its wall goes down to the ground on the lower one (Footing).
	double Top=Land(Placement).Z,Low=Top;
	for (int X:{-1,1}) for(int Y:{-1,1}) {const double Z=Land(Placement+FVector(X*125,Y*125,0)).Z;Top=FMath::Max(Top,Z);Low=FMath::Min(Low,Z);}
	if (!Floor&&Placement.Z-Top<=8) Placement.Z=FMath::GridSnap(Top,10.)+20;
	Valid&=Placement.Z-Top>8&&Placement.Z-Low<GXDeepest;
	if (!Valid&&Fault.IsNone()) Fault="Slope";
}
// A wall or a stair, at one of the four sides of a floor.
void UGenesisSession::PutWall(FName K,const FGXUnit* T,const FVector& D,bool Floor)
{
	Valid=Floor&&T->Kind!="Platform"; // walls stand on the house's own floor
	if (Valid)
	{
		Support=T->Id;
		// It goes to the side of the floor that is looked at, and R takes it on to the next one.
		const FVector Off=FVector::Dist2D(Aim,T->Pos)<45?D:Aim-T->Pos; // near the middle: the way the player looks
		const int32 Facing=FMath::RoundToInt32(FRotator::NormalizeAxis(Off.Rotation().Yaw-T->Yaw)/90)&3;
		if (SideOf!=T->Id*4+Facing) {SideOf=T->Id*4+Facing;SideTurn=0;}
		Yaw=FRotator::NormalizeAxis(T->Yaw+90.f*(Facing+SideTurn));
		const FVector Side=FRotator(0,Yaw,0).Vector();
		Placement=T->Pos+Side*(K=="Stairs"?300:150);
	}
}
// Everything else: on the ground, on a deck or in a room, and where its kind can work at all.
// A place in a room: moved in from the walls until it fits.
void UGenesisSession::SnapInRoom(FName K,const FGXUnit* T)
{
	// In a room every hand's breadth counts: finer steps, and what is aimed at a wall or into a corner is moved in from it until it fits.
	const FRotator Lies(0,T->Yaw,0);
	FVector In=Lies.UnrotateVector(Aim-T->Pos),Mid;
	In.X=FMath::GridSnap(In.X,10.);In.Y=FMath::GridSnap(In.Y,10.);
	const FQuat Turned=FRotator(0,Yaw-T->Yaw,0).Quaternion();
	const FVector Size=RoomOf(K,FVector::ZeroVector,Turned,Mid),Ax=Turned.GetAxisX().GetAbs(),Ay=Turned.GetAxisY().GetAbs();
	for (int32 Axis=0;Axis<2;Axis++)
	{
		const double Reach=Size.X*Ax[Axis]+Size.Y*Ay[Axis],Most=141-Reach;
		bool bWall[2]={false,false};
		for (int32 Far1=0;Far1<2;Far1++)
		{
			FVector Side(0);Side[Axis]=Far1?150:-150;
			const FVector Stands=T->Pos+Lies.RotateVector(Side);
			EachPiece([&](const FGXUnit& U){bWall[Far1]|=WallPiece(U.Kind)&&FVector::DistSquared(U.Pos,Stands)<30*30;}); // its own, or the next room's
		}
		if (bWall[1]) In[Axis]=FMath::Min(In[Axis],Most-Mid[Axis]);
		if (bWall[0]) In[Axis]=FMath::Max(In[Axis],-Most-Mid[Axis]);
		if (bWall[0]&&bWall[1]&&Most<0) In[Axis]=-Mid[Axis]; // too big for the room: the middle, and in red
	}
	const FVector Put1=T->Pos+Lies.RotateVector(In);
	Placement.X=Put1.X;Placement.Y=Put1.Y;
}
void UGenesisSession::PutMachine(FName K,const FGXUnit* T,const FGXLode* Seat,bool Flat,bool Floor,bool bRoom)
{
	Placement.X=FMath::GridSnap(Aim.X,50.);
	Placement.Y=FMath::GridSnap(Aim.Y,50.);
	Placement.Z=Floor?T->Pos.Z:Land(Placement).Z;
	if (Floor&&(T->Kind=="Base"||T->Kind=="Floor"))
	{
		SnapInRoom(K,T);
	}
	if (bRoom&&!HouseSpot(K,*T)) {Valid=false;Fault="Room";}
	if(Floor) Support=T->Id;
	const bool bAway=!Seat&&K=="Miner"&&LodeFor(Aim); // there is a free one in this deposit, but not here
	if(Seat)Placement=Seat->Seat; // and stands level there
	if(const auto* Brook=AWWStream::Of(C,Placement);Brook&&!Floor&&Flat&&Brook->By(Placement,30)){Valid=false;Fault="Water";} // nothing is set down in running water; a deck goes over it
	if(const auto* Isle=AWWIsland::Of(C);Isle&&!Floor&&Flat&&Isle->Depth(Placement)>25){Valid=false;Fault="Water";} // nor in a lake or the sea
	if(K=="Campfire"&&!Floor&&Flat&&(InWater(Placement)||Wetland(Placement)||(Placement.Z<-95&&(!AWWIsland::Of(C)||AWWIsland::InVale(Placement))))){Valid=false;Fault="Puddle";} // the hollows that fill with water: the same line as for a pump
	if (K=="FishTrap") // it stands on the bottom, to the knee or to the belt
	{
		const double Deep=AWWIsland::Over(C,Placement)-Placement.Z;
		Valid=Flat&&!Floor&&Deep>22&&Deep<115&&Level(Placement,Yaw,K,45);
	}
	else if(K=="Pump")Valid=Flat&&(Ground?Placement.Z<-120:PumpWater(Placement)&&Level(Placement,Yaw,Shape(K),26));
	else if (Flat&&!Seat&&!Level(Placement,Yaw,Shape(K),Shape(K)!=K?Rests(Shape(K)):K=="CableTower"?70:K=="TruckStop"||K=="Greenhouse"?35:K=="OilRig"?20:UGenesisSave::Crate(K)?22:13)) {Valid=false;if (Fault.IsNone()) Fault="Slope";} // a tower's foot goes deep, and a chest stands on skids
	if (!Seat&&(K=="Miner"||K=="OilRig"||K=="Pump"||K=="Forester")) {Valid&=Flat;if (Floor) Fault="Deck";} // these reach into the ground: a deck is in the way
	if (K=="Forester") Valid&=Grove(Placement)>=GroveFirs;
	if (K=="Windmill"&&Shape(K)!=K) // its blades reach five metres to either side
	{
		auto Near1=[&](const FGXUnit& U){return U.Kind==K&&FVector::DistSquared2D(U.Pos,Placement)<1000.*1000;};
		if (S->Units.ContainsByPredicate(Near1)||S->Sites.ContainsByPredicate([&](const FGXSite& P1){return Near1(P1.U);})) {Valid=false;if (Fault.IsNone()) Fault="Blades";}
	}
	if (K=="Miner")
	{
		const auto* Bed=DepositAt(Placement);
		bool Seam=Seat||(Bed&&Bed->Item!="Oil");
		if(Seat){Valid=true;Fault=NAME_None;}
		if(bAway){Valid=false;Fault="Lode";}
		if(Deposits.IsEmpty())for(TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A) // a map without beds: beside hand ore, as before
			if(A->Item=="IronOre"&&FVector::Dist2D(Placement,A->GetActorLocation())<=2500){Seam=true;break;}
		Valid&=Seam;
	}
	if (K=="OilRig"&&Deposits.ContainsByPredicate([](const FGXDeposit& B){return B.Item=="Oil";}))
	{
		const auto* Bed=DepositAt(Placement);
		Valid&=Bed&&Bed->Item=="Oil";
	}
}
// What may stand where it is to go: the ground, the piece under it, its own bed of rock, stumps.
void UGenesisSession::PassOver(FCollisionQueryParams& Check,FName K,const FHitResult& H,const FGXLode* Seat,const FVector& Half,const FVector& Middle)
{
	if (Ground)Check.AddIgnoredActor(Ground->GetOwner());
	else if (H.GetActor())Check.AddIgnoredActor(H.GetActor()); // the piece of ground it stands on
	for (int32 On:{Support,Plot<0&&Target()?Target()->Id:0}) if (const int32* At=S->Index.Find(On);At&&Bodies.IsValidIndex(*At)&&Support) Check.AddIgnoredActor(Bodies[*At].Body.Get());
	if (K=="Miner") for (const auto& L:Lodes) Check.AddIgnoredActor(L.Body.Get());
	else if (const auto* Under1=Valid&&Support<=0&&!WallPiece(K)&&!Pitched(K)&&K!="Pole"?LodeUnder(Placement,FMath::Max(Half.X,Half.Y)*.7):nullptr) {Valid=false;Fault="Taken";FaultBy=Under1->Body;} // the rock is for a miner
	if (Seat) // the ground under the rock may be another piece than the one looked at
	{
		FHitResult Under2;
		if (C->GetWorld()->LineTraceSingleByChannel(Under2,Placement+FVector(0,0,60),Placement-FVector(0,0,300),ECC_Visibility,Check)&&!Under2.GetActor()->IsA<AWWResourceNode>()) Check.AddIgnoredActor(Under2.GetActor());
	}
	if (Pitched(K)) // it lies on the walls and against its neighbours: only what stands inside it is in the way
	{
		for (int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++) if (const FName Of=S->Units[I].Kind;(Pitched(Of)||WallPiece(Of)||Of=="Roof"||Of=="Floor")&&FVector::DistSquared(S->Units[I].Pos,Placement)<700*700) Check.AddIgnoredActor(Bodies[I].Body.Get());
		for (const auto& A:RoofTrim) if (A.IsValid()) Check.AddIgnoredActor(A.Get());
	}
	// Whoever wants to build here has felled what stood here: the stumps do not keep a house or a great machine from its place, they are grubbed up when it stands (Grub).
	// Nor do the stones that are painted on the land (Stand): they are cleared away with the young wood when it stands (ClearWood).
	if (Posts&&(K=="PlayerHouse"||Large(K))) Check.AddIgnoredActor(Posts.Get());
	if (K=="PlayerHouse"||Large(K)) for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
		if (A->bSpent&&A->Item=="Wood"&&FVector::DistSquared2D(A->GetActorLocation(),Middle)<FMath::Square(Half.Size2D()+200)) Check.AddIgnoredActor(*A);
}
void UGenesisSession::LookAt()
{
	const FWWStep Timed1(TEXT("what is looked at"));
	if(Planning()||!C->bBuild){Led=FGXLed();LayGhost();}
	Plot=-1;
	if(Planning()){Unit=Pickup=Link=-1;Focus=nullptr;AimPlan();return;}
	if(bWreck){Unit=Pickup=Link=-1;Focus=nullptr;return;} // WreckTick looks for itself, and much farther
	Link=-1;
	FHitResult H;
	FCollisionQueryParams Q;Q.AddIgnoredActor(C);Q.bTraceComplex=true;
	const FVector P=C->Camera->GetComponentLocation(), D=C->Camera->GetForwardVector();
	bool Hit=C->GetWorld()->LineTraceSingleByChannel(H,P,P+D*(C->bBuild?1050:350),ECC_Visibility,Q);
	if(Hit&&!Ground&&!C->bBuild)
	{
		const int Before=Items.Num();
		Claim(H);
		if(Items.Num()>Before){Pickup=Before;Focus=Items[Before].Model.Get();Unit=-1;Valid=false;return;}
	}
	Focus=Hit?H.GetActor():nullptr;
	Aim=H.ImpactPoint;
	Unit=Focus.IsValid()?Bodies.IndexOfByPredicate([&](const FGXVisual& V){return V.Body.Get()==Focus.Get()||V.Light.Get()==Focus.Get()||V.Part.Get()==Focus.Get();}):-1;
	Pickup=Focus.IsValid()?Items.IndexOfByPredicate([&](const FGXPickup& I){return I.Model.Get()==Focus.Get();}):-1;
	LookLoose(Hit,H,P,D);
	if(!C->bBuild&&Pickup<0&&Unit<0&&!Cast<AWWResourceNode>(Focus.Get())&&Focus.Get()!=Station.Get())
	{
		// A switch is thin and its lines meet on it: whoever looks close beside it means the switch.
		const double Far=Hit?H.Distance+20:350;
		for(int32 I=0;I<S->Units.Num()&&Unit<0;I++)
			if(S->Units[I].Kind=="Switch"&&FVector::DistSquared(S->Units[I].Pos,P)<520.*520&&Bodies.IsValidIndex(I)&&Bodies[I].Body.IsValid())
				if(const FBox Room=Bodies[I].Body->GetStaticMeshComponent()->Bounds.GetBox().ExpandBy(16);FMath::LineBoxIntersection(Room,P,P+D*Far,D*Far))
				{Unit=I;Focus=Bodies[I].Body.Get();}
		// The well on fire: the filters are fitted from where its heat lets him stand.
		if(Unit<0&&Signal->Burning())
			for(int32 I=0;I<S->Units.Num()&&Unit<0;I++)
				if(S->Units[I].Kind=="OilRig"&&Bodies.IsValidIndex(I)&&Bodies[I].Body.IsValid())
				{
					const double Till=Hit?H.Distance+20:650;
					if(FMath::LineBoxIntersection(Bodies[I].Body->GetStaticMeshComponent()->Bounds.GetBox(),P,P+D*Till,D*Till)){Unit=I;Focus=Bodies[I].Body.Get();}
				}
		if(Unit<0)FindLink(P,D,Far);
	}
	// What the story has put there comes first: with a plant or the trunk behind it under the eye, E took the leaves and the words for the thing itself were not shown. Only the lighthouse door waits its turn.
	if (!C->bBuild&&!Ground&&Signal->Reach()>50) {Focus=nullptr;Unit=Pickup=Link=-1;}
	Valid=bDraft=false; Support=0;
	if (!Hit) {Fault="Far";FaultBy=nullptr;FaultPlot=-1;} // nothing within reach: the reason of the last place is not the reason of this one
	LookPlan(P,D,Hit,H);
	Ports.Reset();PortHot=-1;bBend=false;Led=FGXLed();
	if (C->bBuild&&!Preview.IsValid()&&!Building.IsNone())
	{
		// A mouth or a gap in a machine lets the look through: whatever's box it crosses first is meant all the same.
		LookThrough(P,D,Hit,H);
		AimPort(P,D);
	}
	LayGhost();
	if (!Preview.IsValid())return;
	if (Building=="Platform"||Building=="Ramp"){AimDeck(Hit,H);return;}
	const FGXLode* Seat=Building=="Miner"?LodeAhead():nullptr; // with a free bed of rock close by it sits there, whatever is looked at
	const auto K=Building;
	CutLink=-1;
	if ((K=="Splitter"||K=="Merger"||K=="Sorter")&&AimCut(P,D,Hit?FMath::Min(1050.,double(H.Distance)+40):1050))
	{
		PutInBelt(K,P);
		return;
	}
	// A roof or an upper floor may be shown to the open sky over a room: the cell the look goes through at the height of its walls.
	const FGXUnit* Above1=nullptr;
	if (Pitched(K)||K=="Roof"||K=="Floor")
	{
		double Close=Hit?FMath::Min(1050.,double(H.Distance)-15):1050.;
		EachPiece([&](const FGXUnit& U)
		{
			if (!WallPiece(U.Kind)) return;
			const FGXUnit* Room=PieceOf(U.Parent);
			if (!Room||D.Z<.05||P.Z>Room->Pos.Z+GXEaves) return;
			const double Along=(Room->Pos.Z+GXEaves-P.Z)/D.Z;
			const FVector In=FRotator(0,Room->Yaw,0).UnrotateVector(P+D*Along-Room->Pos);
			if (Along<Close&&FMath::Abs(In.X)<150&&FMath::Abs(In.Y)<150) {Close=Along;Above1=&U;}
		});
	}
	Preview->SetActorHiddenInGame(!Hit&&!Above1&&!Seat);
	if (!Hit&&!Above1&&!Seat)return;
	const FGXUnit* T=Seat?nullptr:Plot>=0?&S->Sites[Plot].U:Target();
	// Looking at the floor of a room is as good as looking at one of its walls when a roof is to go over it.
	if (Above1) T=Above1;
	else if ((Pitched(K)||K=="Roof"||K=="Floor")&&T&&(T->Kind=="Base"||T->Kind=="Floor"))
	{
		const FGXUnit* Held1=nullptr;
		EachPiece([&](const FGXUnit& U){if (!Held1&&WallPiece(U.Kind)&&U.Parent==T->Id) Held1=&U;});
		if (Held1) T=Held1;
	}
	const bool Flat=Plot<0&&IsGround(H);
	const bool bGoesIn=T&&Plot<0&&K!="Base"&&K!="Stairs"&&K!="PlayerHouse"&&!WallPiece(K);
	const bool bFoot=bGoesIn&&InRoom(*T,C->GetActorLocation())&&InRoom(*T,Aim)&&!InHouse(*T,Aim); // indoors he looks at a wall: it goes to its foot
	const bool bRoom=bGoesIn&&(bFoot||InHouse(*T,Aim)); // the floor of his own house; it has its walls
	const bool Floor=T&&(Deck(T->Kind)||bRoom);
	Placement=Aim;
	Valid=(Flat||Floor)&&(H.ImpactNormal.Z>.86||bRoom); // in his house a wall may be looked at anywhere, its lowest hand's breadth too: that counts as floor and was called too steep
	Fault=Valid?NAME_None:Flat||Floor?FName("Slope"):FName("Stand");
	if (K=="Socket")
	{
		// On a wall, on the side the player stands on.
		Valid=T&&(T->Kind=="Wall"||T->Kind=="Window")&&FMath::Abs(H.ImpactNormal.Z)<.3;
		if (Valid) {Support=T->Id;Yaw=H.ImpactNormal.Rotation().Yaw;}
	}
	else if (UGenesisSave::Lights(K)) AimLight(H,T);
	else if (K=="PlayerHouse")
	{
		PutHouse(K,D,Flat);
	}
	else if (K=="Base"&&T&&T->Kind=="Platform")
	{
		Placement=FVector(FMath::GridSnap(Aim.X,50.),FMath::GridSnap(Aim.Y,50.),T->Pos.Z+30); // a house on a deck
		Support=T->Id;
	}
	else if (K=="Base")
	{
		PutBase(T,Floor);
	}
	else if (WallPiece(K)||K=="Stairs")
	{
		PutWall(K,T,D,Floor);
	}
	else if(Pitched(K))
	{
		// Over the room behind the wall looked at, or going on from the roof that is there. Two slopes that climb towards each other
		// meet in a ridge; the ridge and the boards that close the ends come by themselves (Trim).
		Valid=T&&(WallPiece(T->Kind)||Pitched(T->Kind));
		if (Valid)
		{
			Support=T->Id;
			if (WallPiece(T->Kind))
			{
				const FGXUnit* Parent=PieceOf(T->Parent);
				if(!Parent){Valid=false;Preview->SetActorHiddenInGame(true);return;}
				Placement=Parent->Pos+FVector(0,0,GXEaves);
			}
			else
			{
				const FVector V=Aim-T->Pos,On=FMath::Abs(V.X)>FMath::Abs(V.Y)?FVector(FMath::Sign(V.X),0,0):FVector(0,FMath::Sign(V.Y),0);
				const auto Up=[](const FGXUnit& U){return FRotator(0,U.Yaw,0).Vector();};
				Placement=T->Pos+On*300;
				if (T->Kind=="RoofSlope"&&K=="RoofPeak"&&Up(*T).Dot(On)>.9) Placement.Z+=200; // the top between two slopes
				if (T->Kind=="RoofPeak"&&K=="RoofSlope"&&FMath::Abs(Up(*T).Dot(On))>.9&&FRotator(0,Yaw,0).Vector().Dot(On)<-.9) Placement.Z-=200; // and down from it
			}
			EachPiece([&](const FGXUnit& U){if (Pitched(U.Kind)&&FVector::DistSquared(U.Pos,Placement)<100*100) Valid=false;});
		}
	}
	else if(K=="Roof"||K=="Floor")
	{
		Valid=T&&(WallPiece(T->Kind)||T->Kind=="Stairs");
		if (Valid)
		{
			Support=T->Id;
			const FGXUnit* Parent=PieceOf(T->Parent);
			if(!Parent){Valid=false;Preview->SetActorHiddenInGame(true);return;}
			Placement=Parent->Pos+FVector(0,0,300);
			if (T->Kind=="Stairs") Placement=T->Pos+FRotator(0,T->Yaw,0).Vector()*300+FVector(0,0,300);
		}
	}
	else
	{
		PutMachine(K,T,Seat,Flat,Floor,bRoom);
	}
	const FQuat R=FRotator(0,Yaw,0).Quaternion();
	if(Placement.Z<-1000000){Valid=false;Preview->SetActorHiddenInGame(true);return;}
	if (Valid) Fault=NAME_None;
	else if (Fault.IsNone()||WallPiece(K)||Pitched(K)||K=="Stairs"||K=="Roof"||K=="Floor"||K=="Socket") Fault="Stand";
	Preview->SetActorLocationAndRotation(Placement,R);
	FVector Middle;
	FVector Half=RoomOf(K,Placement,R,Middle);
	FCollisionQueryParams Check;
	PassOver(Check,K,H,Seat,Half,Middle);
	AActor* By=nullptr;
	if (Blocked(Middle,R,Half,Check,&By)||(K=="PlayerHouse"&&(By=HouseShuts(Placement,Yaw,Shape(K)!=K))!=nullptr)) {if (Valid) {Fault="Taken";FaultBy=By;}Valid=false;}
	FaultPlot=PlotAt(K,Placement,Yaw,Support);
	if (FaultPlot>=0) {if (Valid) {Fault="Taken";FaultBy=nullptr;}Valid=false;}
	if (FVector::Dist(Placement,P)>=1250) {Valid=false;Fault="Far";}
	DraftOrNot();
	ShowValid();
}
// The box that has to be free where it is to stand.
FVector UGenesisSession::RoomOf(FName K,FVector Where,const FQuat& R,FVector& Middle) const
{
	const auto* Mesh=Models.Find(Shown(K));
	Middle=Where;
	if (!Mesh||!*Mesh) return FVector(1);
	const auto Bounds=(*Mesh)->GetBounds();
	Middle=Where+R.RotateVector(Bounds.Origin);
	FVector Half=Bounds.BoxExtent;
	if (K=="Door") Half.Y=145;
	if (WallPiece(K)) Half.Y-=10;
	if (K=="Base") {Half.Z=5;Middle=Where-FVector(0,0,5);}
	if (K=="PlayerHouse") {const double Ridge=HouseRidge(Shown(K)!=K);Half.Z=Ridge/2-5;Middle.Z=Where.Z+Ridge/2+5;} // from a hand over its floor to the ridge: what is lower is stone in the ground
	if (K=="Roof"||K=="Floor") Half.X=Half.Y=142; // the beams at its edge lie in those of its neighbour
	if (UGenesisSave::Crate(K)) if (const double Sunk=FMath::Max(0.,Bounds.BoxExtent.Z-Bounds.Origin.Z);Sunk>0) {Half.Z-=Sunk/2;Middle.Z+=Sunk/2;} // its skids go into the ground
	Half=(Half-FVector(2)).ComponentMax(FVector(1));
	if (Pitched(K)) {Half.X=Half.Y=130;Half.Z=FMath::Max(1.,Half.Z-10);} // it lies on the walls and against its neighbours
	return Half;
}
// Two pieces of a house touch and overlap by nature: among them only the like in the same place is in the way.
int32 UGenesisSession::PlotAt(FName K,FVector Where,float Heading,int32 Under) const
{
	auto Sort1=[](FName Of){return WallPiece(Of)?1:Pitched(Of)?2:Of=="Floor"||Of=="Base"||Of=="Roof"?3:Of=="Platform"||Of=="Ramp"?4:Of=="Stairs"?5:0;};
	const int32 Mine=Sort1(K);
	const FQuat R=FRotator(0,Heading,0).Quaternion();
	FVector Middle;
	const FVector Half=RoomOf(K,Where,R,Middle);
	for (int32 I=0;I<S->Sites.Num();I++)
	{
		const auto& U=S->Sites[I].U;
		if (U.Id==Under) continue;
		if (U.Kind=="PlayerHouse"&&HouseHolds(U.Pos,U.Yaw,Where,20,U.Big)&&FMath::Abs(Where.Z-U.Pos.Z)<600) return I; // however low it is, the floor would close over it
		if (const int32 Its=Sort1(U.Kind);Its&&Mine)
		{
			if (Its==Mine&&FVector::DistSquared(U.Pos,Where)<FMath::Square(Mine==1?40.:100.)) return I;
			continue;
		}
		const FQuat R1=FRotator(0,U.Yaw,0).Quaternion();
		FVector Middle1;
		const FVector Half1=RoomOf(U.Kind,U.Pos,R1,Middle1),Off=Middle1-Middle;
		if (FMath::Abs(Off.Z)>=Half.Z+Half1.Z) continue;
		bool bApart=false; // along one of the sides of either there is a gap between them
		for (const FQuat& Q:{R,R1}) for (const FVector& Axis:{Q.GetAxisX(),Q.GetAxisY()})
		{
			auto Reach=[&](const FQuat& P,const FVector& V){return V.X*FMath::Abs(P.GetAxisX().Dot(Axis))+V.Y*FMath::Abs(P.GetAxisY().Dot(Axis));};
			bApart|=FMath::Abs(Off.Dot(Axis))>=Reach(R,Half)+Reach(R1,Half1);
		}
		if (!bApart) return I;
	}
	return -1;
}
void UGenesisSession::Swivel(int32 Way)
{
	const FName K=Building;
	if (WallPiece(K)||Pitched(K)||Deck(K)||K=="Stairs"||K=="Ramp") {SideTurn=(SideTurn+(Way?Way:1)+4)%4;Yaw+=90*(Way?Way:1);} // a house has four sides
	else if (Way) Yaw+=15*Way;
	else Yaw=90*(FMath::FloorToFloat((Yaw+.5f)/90)+1);
	HouseTurn=(HouseTurn+(Way?Way:1)+4)%4; // in his own house things stand by its walls (HouseSpot)
	Yaw=FRotator::NormalizeAxis(Yaw);
	C->Sound(C->UiMove,.3f);
}
void UGenesisSession::AfterBuilt()
{
	auto& U=S->Units.Last();
	const FName K=U.Kind;
	S->Did(K);
	const bool bWood=S->Def(K)->Cost.ContainsByPredicate([](const auto& T){return T.Item=="Wood"||T.Item=="Plank"||T.Item=="Branch";});
	Clatter(bWood?TEXT("build_set"):TEXT("impact_generic_light"),bWood?5:3,TEXT("impact_wood_heavy"),5,U.Pos+FVector(0,0,30),.8f,bWood?1.f:.7f,true);
	if (U.Parent<=0&&K!="FishTrap") WWPuff(C,U.Pos+FVector(0,0,8),FLinearColor(.42f,.36f,.28f,.1f),1.1f,3);
	if (K=="Miner") if (const auto* Bed=DepositAt(U.Pos)) {U.Ore=Bed->Item;U.Rich=Bed->Rich;}
	if (UGenesisSave::Lights(K)) U.Fuel=UGenesisSave::LightFirst;
	S->Milestones.AddUnique(K);
	if (K=="PlayerHouse") S->Milestones.AddUnique("Roof");
	if (Pitched(K)) {S->Did("Roof");S->Milestones.AddUnique("Roof");} // a roof is a roof
	Appear(S->Units.Num()-1);
}
// What is led from one thing to another: a belt, a pipe, a cable, a rope or the way of a drone. A click begins it, sets a post, or ends it.
void UGenesisSession::PlaceLink(const FGenesisDef& D)
{
	if(bBend&&PortHot<0){SetBend();return;}
	auto* U=Target();
	const bool Power=Building=="Wire",Rope=Building=="Ropeway",Air=Building=="Air"||Rope;
	if(!MayJoin(U))return;
	const FGXPort* Hot=Ports.IsValidIndex(PortHot)&&Ports[PortHot].At==Unit?&Ports[PortHot]:nullptr;
	if(!StartId){Unlead();StartId=U->Id;StartGate=Hot?Hot->N:-1;StartOut=!Hot||Hot->Out;C->Sound(C->UiMove,.35f);return;}
	if(!S->Index.Contains(StartId)){Unlead();return;}
	if(U->Id==StartId){Feedback(Tr(TEXT("Buradan başlayır. İkinci ucu seç"),TEXT("It begins here. Choose the other end"),TEXT("Buradan başlıyor. Diğer ucu seç")));return;}
	FGXTie T;
	TieFrom(T,U,Hot);
	TieOver(T,*U,D);
	const auto& Source=S->Units[S->Index[T.First]];
	// A machine takes up what the belt brings it; a belt that is refused after all has taught it nothing, or it would take no other afterwards.
	ON_SCOPE_EXIT {if (const int32* Its=T.Learner?S->Index.Find(T.Learner):nullptr) S->Units[*Its].Recipe=NAME_None;};
	if(!TieReaches(T,Source,*U))return;
	if(!Power&&!Air&&!TieFeeds(T,Source,*U))return;
	if(!TieClear(T,Source,*U))return;
	if (!CanMake(T.Dear)) {SelfLacks(T.Dear);Feedback(WhyNot(T.Dear));return;}
	CanMake(T.Dear,true);
	T.Learner=0;
	if (Rope) TurnWheels(T.First,U->Id);
	Join(T.First,U->Id,Building,T.GateOut,T.GateIn,T.Lay);
	Unlead();
	S->Did(Building);
	C->Sound(C->UiSelect,.5f);
}
void UGenesisSession::SetBend() // one more post on the way
{
	const auto* Begun=S->Units.FindByPredicate([&](const FGXUnit& X){return X.Id==StartId;});
	if(!Begun){Unlead();return;}
	if(bBendEnd){EndOpen();return;}
	const double Far=Led.Longs.IsEmpty()?0:Led.Longs.Last();
	if(BeltPosts.Num()>=8)Feedback(Tr(TEXT("Bir yolda ən çoxu 8 dirək olur"),TEXT("One line takes 8 posts at most"),TEXT("Bir hatta en fazla 8 direk olur")));
	else if(Far>BeltMost+1)Feedback(Tr(TEXT("Çox uzaqdır"),TEXT("Too far"),TEXT("Çok uzak"))+FString::Printf(TEXT("   %.0f / %.0f m"),FMath::CeilToDouble(Far/100),BeltMost/100));
	else if(!Led.Met.IsEmpty()){Feedback(Led.Met);ToastTime=6;}
	else if(Far<=BeltLeast)Feedback(Tr(TEXT("Dirək çox yaxındır, ən azı 1 m"),TEXT("The post is too near, at least 1 m"),TEXT("Direk çok yakın, en az 1 m")));
	else
	{
		BeltPosts.Add(BendAt);BeltTurns.Add(BendTurn);BeltForms.Add(BeltForm);C->Sound(C->UiMove,.5f);
		if(UGenesisSave::IsBelt(Building)&&!S->Seen.Contains("BeltEndHint")){S->Seen.Add("BeltEndHint");Feedback(Tr(TEXT("Konveyeri burada bitirmək üçün həmin dirəyə yenə klik et. Sonra oradan davam etmək olar"),TEXT("Click the same post again to end the belt here. It can be carried on from there later"),TEXT("Bandı burada bitirmek için aynı direğe yine tıkla. Sonra oradan devam edilebilir")));ToastTime=6;}
	}
}
bool UGenesisSession::MayJoin(const FGXUnit* U) // can what is in the hand begin or end at the thing looked at? If not he is told why
{
	const bool Power=Building=="Wire",Rope=Building=="Ropeway",Air=Building=="Air"||Rope;
	if(!U)
	{
		Feedback(Power?Tr(TEXT("Burada yuva yoxdur. Maşına və ya dirəyə bax"),TEXT("No socket here. Look at a machine or a pole"),TEXT("Burada priz yok. Makineye veya direğe bak"))
			:Rope?Tr(TEXT("Kanat dirəyinə bax"),TEXT("Look at a cable tower"),TEXT("Teleferik direğine bak"))
			:Air?Tr(TEXT("Dron meydançasına bax"),TEXT("Look at a drone port"),TEXT("Dron istasyonuna bak"))
			:!StartId?Tr(TEXT("Burada çıxış və ya giriş yoxdur. Maşına bax"),TEXT("No output or input here. Look at a machine"),TEXT("Burada çıkış veya giriş yok. Makineye bak"))
			:Tr(TEXT("Burada birləşmə yeri yoxdur. Maşına və ya 11 m-dən yaxın yerə bax"),TEXT("Nothing to join here. Look at a machine or at the ground within 11 m"),TEXT("Burada bağlantı yok. Makineye veya 11 m içindeki zemine bak")));
		return false;
	}
	if (Rope&&U->Kind!="CableTower") {Feedback(Tr(TEXT("Kanat iki kanat dirəyi arasında çəkilir"),TEXT("A cable way runs between two cable towers"),TEXT("Teleferik hattı iki teleferik direği arasına çekilir")));return false;}
	if (Air&&!Rope&&U->Kind!="DronePort") {Feedback(Tr(TEXT("Dron iki dron meydançası arasında uçur"),TEXT("A drone flies between two drone ports"),TEXT("Dron iki dron istasyonu arasında uçar")));return false;}
	if (Power?S->Def(U->Kind)->Power==0&&!UGenesisSave::Grid(U->Kind):S->Def(U->Kind)->Power==0&&!UGenesisSave::Crate(U->Kind)&&U->Kind!="Tank"&&!UGenesisSave::Loose(U->Kind))
	{
		Feedback(Name(U->Kind)+Tr(TEXT(": bura heç nə qoşulmur"),TEXT(": nothing joins to this"),TEXT(": buna bir şey bağlanmaz")));
		return false;
	}
	if (Power&&S->Wires(U->Id)>=UGenesisSave::Sockets(U->Kind))
	{
		Feedback(Name(U->Kind)+FString::Printf(TEXT("   %d / %d   "),S->Wires(U->Id),UGenesisSave::Sockets(U->Kind))+Tr(TEXT("Boş yuva yoxdur. Dirək qoy"),TEXT("No free socket. Add a pole"),TEXT("Boş priz yok. Direk koy")));
		return false;
	}
	return true;
}
void UGenesisSession::TieFrom(FGXTie& T,FGXUnit*& U,const FGXPort* Hot) // which end gives, and which gate at either
{
	// Whichever end was shown first, a belt runs from what makes the thing to what takes it.
	auto& Lay=T.Lay;
	Lay=FGXLay(BeltPosts);
	if (UGenesisSave::Laid(Building)) {Lay.Turn=BeltTurns;Lay.Forms=BeltForms;Lay.Forms.Add(BeltForm);}
	T.First=StartId;T.GateOut=StartOut?StartGate:-1;T.GateIn=Hot&&!Hot->Out?Hot->N:-1;
	if (UGenesisSave::Laid(Building)&&U->Id!=StartId)
	{
		const bool bLiquid=Building=="Pipe";
		const auto& Begun=S->Units[S->Index[StartId]];
		const bool On=S->Sends(Begun,*U,bLiquid),Back=S->Sends(*U,Begun,bLiquid);
		if (Back&&(!On||!StartOut))
		{
			T.GateOut=Hot&&Hot->Out?Hot->N:-1;T.GateIn=StartOut?-1:StartGate;
			Lay.Flip();
			T.First=U->Id;Unit=S->Index[StartId];U=Target();
		}
	}
}
void UGenesisSession::TieOver(FGXTie& T,const FGXUnit& U,const FGenesisDef& D) // what it costs, and the belt that it takes the place of
{
	// Every post is paid for like the first length of it.
	auto& Dear=T.Dear;auto& Lay=T.Lay;
	Dear=D;
	auto Dearer=[&]{for (int32 I=0;I<D.Cost.Num();I++) Dear.Cost[I].Count=D.Cost[I].Count*(1+Lay.Via.Num());};
	Dearer();
	// A belt laid over another between the same two things takes its place, and its way, where no other was shown.
	if (UGenesisSave::IsBelt(Building))
	{
		const int32 Old=S->Links.IndexOfByPredicate([&](const FGXLink& L){return UGenesisSave::IsBelt(L.Kind)&&L.Kind!=Building&&L.From==T.First&&L.To==U.Id;});
		if (Old>=0&&Lay.Via.IsEmpty()) {Lay=S->Links[Old].Lay();Dearer();}
		// What the new one would be refused for is looked at first: the old one is not taken away for nothing.
		auto Fits=[&]
		{
			const auto& From1=S->Units[S->Index[T.First]];
			if (UGenesisSave::Loose(From1.Kind)||UGenesisSave::Loose(U.Kind)) return false; // the open end is the old one's own and would go with it
			const FName Product=S->Product(From1);
			return UGenesisSave::Relay(From1.Kind)||UGenesisSave::Store(From1.Kind)||S->Accepts(U,Product)||S->Learns(U,Product);
		};
		if (Old>=0&&CanMake(Dear)&&Fits()) {T.GateOut=S->Links[Old].Out;T.GateIn=S->Links[Old].In;EraseLink(Old);T.bOver=true;}
	}
}
bool UGenesisSession::TieReaches(const FGXTie& T,const FGXUnit& Source,const FGXUnit& U)
{
	const bool Power=Building=="Wire",Rope=Building=="Ropeway",Air=Building=="Air"||Rope;
	if (Air&&!Rope&&S->Links.ContainsByPredicate([&](const FGXLink& L){return L.Kind=="Air"&&L.From==T.First;})) {Feedback(Tr(TEXT("Bu meydançanın dronu var"),TEXT("This port has its drone"),TEXT("Bu istasyonun dronu var")));StartId=0;return false;}
	const double Reach=Rope?60000:Air?100000:!Power?2500:Source.Kind=="Tower"&&U.Kind=="Tower"?10000:3000;
	if (S->Links.ContainsByPredicate([&](const FGXLink& L){return L.Kind==Building && ((L.From==T.First&&L.To==U.Id)||((Power||Rope)&&L.To==T.First&&L.From==U.Id));}))
	{
		Feedback(Tr(TEXT("Bu ikisi artıq birləşib"),TEXT("These two are joined already"),TEXT("Bu ikisi zaten bağlı")));
		return false;
	}
	const double Longest=UGenesisSave::Laid(Building)?0:FVector::Dist(Source.Pos,U.Pos); // a belt is measured on its way: Unfit
	if (Longest>Reach)
	{
		Self("too.far");Feedback(Tr(TEXT("Çox uzaqdır"),TEXT("Too far"),TEXT("Çok uzak"))+FString::Printf(TEXT("   %.0f / %.0f m"),Longest/100,Reach/100));
		return false;
	}
	if (Rope)
	{
		if (FVector::Dist2D(Source.Pos,U.Pos)<3000) {Feedback(Tr(TEXT("Dirəklər arasında ən azı 30 m olmalıdır"),TEXT("The towers must stand at least 30 m apart"),TEXT("Direkler arasında en az 30 m olmalı")));return false;}
		if (const double Room=RopeRoom(Source.Pos,U.Pos);Room<60)
		{
			Feedback(Tr(TEXT("Kabina yolda yerə dəyir. Araya, təpənin üstünə bir dirək də qoy"),TEXT("The cabin would touch the ground on the way. Put one more tower on the hill between"),TEXT("Kabin yolda yere değiyor. Araya, tepenin üstüne bir direk daha koy")));
			return false;
		}
	}
	return true;
}
bool UGenesisSession::TieFeeds(FGXTie& T,const FGXUnit& Source,const FGXUnit& U) // does the one take what the other gives?
{
	const auto *Fed=S->Past(Source),*Eats=S->Past(U); // past an open end: what the whole line would join
	for (const FGXUnit* End:{&Source,&U}) if (UGenesisSave::Loose(End->Kind))
		if (const auto* Its=S->Links.FindByPredicate([&](const FGXLink& L){return L.From==End->Id||L.To==End->Id;});!Its||Its->Kind!=Building)
		{
			Feedback(Its?Tr(TEXT("Bu ucdan yalnız eyni növ davam edir: "),TEXT("Only the same kind goes on from this end: "),TEXT("Bu uçtan yalnızca aynı tür devam eder: "))+Name(Its->Kind):FString());
			return false;
		}
	if (!Fed||!Eats||Fed->Id==Eats->Id||Fed->Id==U.Id) {Feedback(Tr(TEXT("Konveyer öz-özünə bağlana bilməz"),TEXT("A belt cannot be joined to itself"),TEXT("Bant kendisine bağlanamaz")));return false;}
	const FName Kind=Fed->Kind,Product=S->Product(*Fed);
	const bool Relay=UGenesisSave::Relay(Kind)||UGenesisSave::Store(Kind)||UGenesisSave::Valve(Kind)||UGenesisSave::Loose(Kind)||UGenesisSave::Loose(Eats->Kind);
	if (Building!="Pipe"&&(UGenesisSave::Valve(Kind)||UGenesisSave::Valve(U.Kind)))
	{
		Feedback(Tr(TEXT("Maye üçün boru lazımdır"),TEXT("Liquids need a pipe"),TEXT("Sıvı için boru gerekir")));
		return false;
	}
	if (!Relay&&(Building=="Pipe")!=UGenesisSave::Liquid(Product))
	{
		Feedback(Building=="Pipe"?Tr(TEXT("Boru yalnız maye aparır"),TEXT("A pipe carries only liquids"),TEXT("Boru yalnızca sıvı taşır")):Tr(TEXT("Maye üçün boru lazımdır"),TEXT("Liquids need a pipe"),TEXT("Sıvı için boru gerekir")));
		return false;
	}
	if (Relay&&Building=="Pipe"&&!UGenesisSave::Valve(Kind)&&!UGenesisSave::Store(Kind))
	{
		Feedback(Name(Kind)+Tr(TEXT("   buna boru qoşulmur"),TEXT("   takes no pipe"),TEXT("   buna boru bağlanmaz")));
		return false;
	}
	if (!Relay&&!S->Accepts(*Eats,Product))
	{
		if (!S->Adopt(S->Units[S->Index[Eats->Id]],Product))
		{
			Feedback(Name(Eats->Kind)+Tr(TEXT("   bunu qəbul etmir: "),TEXT("   does not take: "),TEXT("   bunu almıyor: "))+Name(Product));
			return false;
		}
		T.Learner=Eats->Id;
	}
	if (!S->Takes(U,Building=="Pipe"))
	{
		Feedback(Name(U.Kind)+Tr(TEXT("   giriş yoxdur: ona heç nə verilmir"),TEXT("   has no input: nothing goes into it"),TEXT("   girişi yok: ona bir şey verilmez")));
		return false;
	}
	if (FreeGate(Source,true,Building=="Pipe")<0||FreeGate(U,false,Building=="Pipe")<0)
	{
		Self("no.port");Feedback(Tr(TEXT("Boş çıxış və ya giriş yoxdur. Bölücü və ya birləşdirici qoy"),TEXT("No free port. Add a splitter or a merger"),TEXT("Boş giriş veya çıkış yok. Ayırıcı veya birleştirici koy")));
		return false;
	}
	return true;
}
bool UGenesisSession::TieClear(const FGXTie& T,const FGXUnit& Source,const FGXUnit& U) // is there room for it on the way?
{
	const bool Power=Building=="Wire";
	if (!T.bOver&&UGenesisSave::IsBelt(Building)&&CanMake(T.Dear)&&S->Links.ContainsByPredicate([&](const FGXLink& L){return UGenesisSave::IsBelt(L.Kind)&&L.From==T.First&&L.To==U.Id;})) return false; // never two between the same two things
	if (UGenesisSave::Laid(Building)&&!T.bOver)
	{
		FVector WayA,WayB;
		const bool bLiquid=Building=="Pipe";
		const FVector P0=Gate(Source,true,FMath::Max(0,FreeGate(Source,true,bLiquid,T.GateOut)),WayA),P1=Gate(U,false,FMath::Max(0,FreeGate(U,false,bLiquid,T.GateIn)),WayB);
		if (const FString Met=Unfit(P0,WayA,P1,WayB,T.Lay,T.First,U.Id);!Met.IsEmpty()) {Feedback(Met);ToastTime=6;return false;}
	}
	FVector End1=FVector::ZeroVector,End2=FVector::ZeroVector;
	if (Power) WireEnds(Source,U,End1,End2);
	if (Power) if (const FString Met=WireMeets(End1,End2);!Met.IsEmpty())
	{
		Feedback(Tr(TEXT("Yolun üstündədir: "),TEXT("In the way: "),TEXT("Yolun üstünde: "))+Met+Tr(TEXT(". Kabeli dirəklə ətrafından apar"),TEXT(". Lead the cable round it on a pole"),TEXT(". Kabloyu direkle çevresinden götür")));ToastTime=6;
		return false;
	}
	return true;
}
void UGenesisSession::TurnWheels(int32 First,int32 Last) // of the two towers
{
	// A tower that carries no rope yet turns its wheels to the other one.
	for (const auto& End:{TPair<int32,int32>(First,Last),TPair<int32,int32>(Last,First)})
	{
		const int32 N=S->Index[End.Key];
		if (S->Links.ContainsByPredicate([&](const FGXLink& L){return L.Kind=="Ropeway"&&(L.From==End.Key||L.To==End.Key);})) continue;
		S->Units[N].Yaw=float((S->Units[S->Index[End.Value]].Pos-S->Units[N].Pos).Rotation().Yaw);
		if (Bodies[N].Body.IsValid()) Bodies[N].Body->SetActorRotation(FRotator(0,S->Units[N].Yaw,0));
		if (Bodies[N].Light.IsValid()) Bodies[N].Light->SetActorLocationAndRotation(Socket(S->Units[N]),FRotator(0,PlugYaw(S->Units[N]),0));
	}
	ClearAisle(S->Units[S->Index[First]].Pos,S->Units[S->Index[Last]].Pos);
}
void UGenesisSession::Place()
{
	if(Building.IsNone())return;
	if(InMine(C->GetActorLocation())){Feedback(Tr(TEXT("Yerin altında tikmək olmur"),TEXT("Nothing can be built underground"),TEXT("Yer altında inşa edilemez")));return;}
	LookAt();
	const auto& D=*S->Def(Building);
	if (Shut(D)) {Feedback(WhyNot(D));C->Sound(C->UiBack,.5f);return;}
	if (D.Group=="Link") PlaceLink(D);
	else if (CutLink>=0)
	{
		if (Valid&&PlaceCut()) return;
	}
	else if (Valid&&bDraft)
	{
		AddSite(Building,Placement,Building=="Platform"||Building=="Ramp"?DeckYaw:Yaw,Support);
		C->Sound(C->UiSelect,.5f);
		Plot=S->Sites.Num()-1;
		while(PlotFeed(false,true)) {} // what he carries for it goes in at once
		if(!S->Seen.Contains("SiteHint")){S->Seen.Add("SiteHint");Feedback(Tr(TEXT("Plan qoyuldu. Qalan materialları gətir, plana bax: %s bir-bir əlavə edir, klik hamısını"),TEXT("The plan is set. Bring the rest and look at it: %s adds one piece, a click adds all"),TEXT("Plan kondu. Kalan malzemeleri getir, plana bak: %s tek tek ekler, tıklama hepsini")).Replace(TEXT("%s"),*WWKeySays("Take")));ToastTime=7;}
	}
	else if (Valid&&CanMake(D,true))
	{
		AddUnit(Building,Placement,Building=="Platform"||Building=="Ramp"?DeckYaw:Yaw,Support,0,true);
		AfterBuilt();
		Action=ActionLength=.42f;Pending="Build";
		if (OneIsSet(Building)) {HandsOff();return;} // there is only the one
	}
	else Self("cannot.build");
	if(D.Group=="Link"||Valid) {}
	else if(Building=="Pump"&&!Ground&&!PumpWater(Placement))
	{
		// Not every wet field is a hollow that fills: the compass is set to the nearest water that will do.
		FName Nearest;double Off=1e18;
		for(const auto& P1:Spots())if(P1.Kind=="Water"||P1.Kind=="Stream")if(const double Way=FVector::DistSquared2D(P1.At,C->GetActorLocation());Way<Off){Off=Way;Nearest=P1.Kind;}
		if(!Nearest.IsNone())S->Seek=Nearest;
		Feedback(Tr(TEXT("Nasos palçıqlı çökəklikdə və dərənin kənarında su tapır. Kompas ən yaxın suyu göstərir"),TEXT("A pump finds water in the muddy hollow and beside the stream. The compass shows the nearest"),TEXT("Pompa çamurlu çukurda ve derenin kenarında su bulur. Pusula en yakın suyu gösteriyor")));
	}
	else Feedback(WhyNotHere());
}
FString UGenesisSession::WhyNotHere()
{
	const auto& D=*S->Def(Building);
	if(!CanDraft(D))return WhyNot(D);
	if(Fault=="Far")return Tr(TEXT("Çox uzaqdır, yaxınlaş"),TEXT("Too far, go closer"),TEXT("Çok uzak, yaklaş"));
	if(Fault=="Deck")return Tr(TEXT("Bu, yerin özündə durur, döşəmədə yox"),TEXT("This one stands on the ground, not on a floor"),TEXT("Bu, zemine kurulur, döşemeye değil"));
	if(Fault=="Taken")
	{
		if(S->Sites.IsValidIndex(FaultPlot))return Tr(TEXT("Burada plan durur:  "),TEXT("A plan stands here:  "),TEXT("Burada bir plan duruyor:  "))+Name(S->Sites[FaultPlot].U.Kind);
		const AActor* By=FaultBy.Get();
		if(const auto* L=Lode(By)?Lodes.FindByPredicate([&](const FGXLode& B){return B.Body.Get()==By;}):nullptr)return Tr(TEXT("Bu qaya mədən maşınının yeridir:  "),TEXT("This rock is a place for a miner:  "),TEXT("Bu kaya maden makinesinin yeridir:  "))+Name(L->Item);
		if(By&&By==static_cast<const AActor*>(C.Get()))return Tr(TEXT("Sən onun yerində durursan, kənara çəkil"),TEXT("You stand where it goes, step aside"),TEXT("Onun yerinde duruyorsun, kenara çekil"));
		const int32 At=By?Bodies.IndexOfByPredicate([&](const FGXVisual& V){return V.Body.Get()==By||V.Part.Get()==By;}):INDEX_NONE;
		const auto* Tree=Cast<AWWResourceNode>(By);
		FString What=S->Units.IsValidIndex(At)?Name(S->Units[At].Kind):Tree&&Tree->Item=="Wood"?Tr(TEXT("Ağac"),TEXT("A tree"),TEXT("Ağaç")):Tree?Name(Tree->Item):By&&By==Posts.Get()?Name("Stone"):FString();
		if(What.IsEmpty()&&By)if(const auto* Its=By->FindComponentByClass<UStaticMeshComponent>();Its&&Its->GetStaticMesh()) // the land's own things have no place in the lists: by their shape
		{
			const FString Of=Its->GetStaticMesh()->GetPathName();
			if(Of.Contains(TEXT("trunk"))||Of.Contains(TEXT("log_")))What=Tr(TEXT("Yıxılmış ağac"),TEXT("A fallen tree"),TEXT("Devrilmiş ağaç"));
			else if(Of.Contains(TEXT("rock"))||Of.Contains(TEXT("boulder"))||Of.Contains(TEXT("stone")))What=Name("Stone");
			else if(Of.Contains(TEXT("WeatherMast")))What=Tr(TEXT("Hava dirəyi"),TEXT("The weather mast"),TEXT("Hava direği"));
		}
		static TWeakObjectPtr<const AActor> Named; // once for each: a word of ours for the diary, where the screen has none
		if(What.IsEmpty()&&By&&Named.Get()!=By){Named=By;const auto* Of=By->FindComponentByClass<UStaticMeshComponent>();UE_LOG(LogTemp,Display,TEXT("GENESIS in the way of %s: %s, %s, %.0f cm off"),*Building.ToString(),*By->GetName(),Of&&Of->GetStaticMesh()?*Of->GetStaticMesh()->GetName():TEXT("no mesh"),FVector::Dist2D(By->GetActorLocation(),Placement));}
		return What.IsEmpty()?Tr(TEXT("Burada başqa şey durur"),TEXT("Something stands here"),TEXT("Burada başka bir şey duruyor")):Tr(TEXT("Yolda durur:  "),TEXT("In the way:  "),TEXT("Yolda duruyor:  "))+What;
	}
	if(Building=="Pump"&&!Ground&&!PumpWater(Placement))return Tr(TEXT("Nasos palçıqlı çökəklikdə və ya dərənin kənarında qurulur"),TEXT("A pump goes in the muddy hollow or beside the stream"),TEXT("Pompa çamurlu çukura ya da dere kenarına kurulur"));
	if(Building=="FishTrap")return Tr(TEXT("Səbət dayaz suya qoyulur: dizdən belədək dərinlikdə, göldə, dərədə və ya dəniz kənarında"),TEXT("The basket goes into shallow water, knee to waist deep: a lake, a stream or the edge of the sea"),TEXT("Sepet sığ suya konur: diz ile bel arası derinlikte, gölde, derede ya da deniz kıyısında"));
	if(Building=="OilRig"&&Deposits.ContainsByPredicate([](const FGXDeposit& B){return B.Item=="Oil";}))if(const auto* Bed=DepositAt(Placement);!Bed||Bed->Item!="Oil")
		return Tr(TEXT("Neft quyusu neft gölməçəsinin yanında qurulur.   C   /   yataqlar"),TEXT("An oil well goes by the oil seep.   C   /   deposits"),TEXT("Petrol kuyusu petrol sızıntısının yanına kurulur.   C   /   yataklar"));
	if(const int32 Firs=Building=="Forester"?Grove(Placement):GroveFirs;Firs<GroveFirs)
		return Firs<0?Tr(TEXT("İki meşə stansiyası arasında 20 m olmalıdır"),TEXT("Two foresters stand at least 20 m apart"),TEXT("İki orman istasyonu arasında 20 m olmalı"))
			:FString::Printf(TEXT("%s   %d / %d"),*Tr(TEXT("Yaxında dayanan küknar lazımdır (20 m)"),TEXT("It needs standing firs near by (20 m)"),TEXT("Yakında ayakta köknar gerekir (20 m)")),Firs,GroveFirs);
	if(Building=="Miner"&&(Fault=="Lode"||(!Deposits.IsEmpty()&&!DepositAt(Placement))))
	{
		// How far it is to the nearest place that will do, and of what.
		const FString Rock=Tr(TEXT("Mədən çatlı filiz qayasının üstündə qurulur"),TEXT("A miner goes on the cracked rock of a deposit"),TEXT("Maden, yatağın çatlak kayasına kurulur"));
		double Off=1e18;FName Of;
		for(const auto& L:Lodes)if(const double Way=FVector::DistSquared2D(L.Seat,Placement);Way<Off&&!LodeTaken(L)){Off=Way;Of=L.Item;}
		if(Of.IsNone())for(const auto& D1:Deposits)if(const double Way=FVector::DistSquared2D(D1.Pos,Placement);Way<Off&&D1.Item!="Oil"){Off=Way;Of=D1.Item;}
		if(Of.IsNone()||Off>30000.*30000)return Rock+TEXT(".   C   /   ")+Tr(TEXT("yataqlar"),TEXT("deposits"),TEXT("yataklar"));
		return Rock+FString::Printf(TEXT(".   %s   %.0f m"),*DepositName(Of),FMath::Sqrt(Off)/100);
	}
	if(Fault=="Blades")return Tr(TEXT("Pərləri qonşu turbinə dəyər. Aralarında 10 m saxla"),TEXT("Its blades would strike the turbine beside it. Leave 10 m between them"),TEXT("Kanatları yandaki türbine çarpar. Aralarında 10 m bırak"));
	if(Fault=="Puddle")return Tr(TEXT("Gölməçədə od yanmaz. Quru yer seç"),TEXT("A fire does not burn in a puddle. Choose a dry place"),TEXT("Su birikintisinde ateş yanmaz. Kuru bir yer seç"));
	if(Fault=="Water")return Tr(TEXT("Suda qurulmur. Suyun üstündən meydança keçir"),TEXT("Not in water. Lay a deck over it"),TEXT("Suya kurulmaz. Suyun üstüne platform kur"));
	if(Fault=="Slope"&&Building=="PlayerHouse")return Tr(TEXT("Yer ev üçün maildir. Daha düz yer seç və ya evi döndər"),TEXT("The ground is too steep for the house. Choose a more level place or turn it"),TEXT("Zemin ev için eğimli. Daha düz bir yer seç ya da evi döndür"));
	if(Fault=="Slope")return Tr(TEXT("Yer maildir. Düz yer seç və ya meydança qur"),TEXT("The ground is too steep. Choose a level place or build a deck"),TEXT("Zemin eğimli. Düz yer seç ya da platform kur"));
	if(Fault=="Room"&&Building=="Burner")return Tr(TEXT("Evdə onun yeri zirzəmidir, bacanın dibində"),TEXT("In the house its place is in the cellar, at the foot of the chimney"),TEXT("Evde yeri bodrumdur, bacanın dibinde"));
	if(Fault=="Room"&&Building=="Campfire")return Tr(TEXT("Taxta evin içində tonqal qalamaq olmaz"),TEXT("No open fire inside a house of wood"),TEXT("Ahşap evin içinde ateş yakılmaz"));
	if(Fault=="Room"&&Building=="Kiln")return Tr(TEXT("Sobanın yeri birinci mərtəbədə, bacanın altındadır"),TEXT("The place of the kiln is on the ground floor, under the chimney"),TEXT("Ocağın yeri zemin katta, bacanın altında"));
	if(Fault=="Room"&&(Building=="Battery"||Building=="BatteryS"))return Tr(TEXT("Bu batareya evə sığmır. Çöldə qoy, ev üçün kiçiyi var"),TEXT("This battery is too tall for the house. Set it outside, there is a small one for indoors"),TEXT("Bu batarya eve sığmaz. Dışarı kur, ev için küçüğü var"));
	if(Fault=="Room")return Tr(TEXT("Bura sığmır. Boş divara bax, R döndərir"),TEXT("It does not fit here. Look at a free wall, R turns it"),TEXT("Buraya sığmıyor. Boş duvara bak, R çevirir"));
	if(Building=="Torch")return Tr(TEXT("Məşəl divardan asılır, divara bax"),TEXT("A torch hangs on a wall, look at one"),TEXT("Meşale duvara asılır, duvara bak"));
	if(Building=="ClayLamp")return Tr(TEXT("Lampa masaya, sandığa və ya döşəməyə qoyulur, tavana baxsan asılır"),TEXT("The lamp goes on a table, a chest or the floor, or hangs from the ceiling you look at"),TEXT("Lamba masaya, sandığa ya da zemine konur, tavana bakarsan asılır"));
	if(Building=="Socket")return Tr(TEXT("Rozetka divardan asılır, divara bax"),TEXT("A socket hangs on a wall, look at one"),TEXT("Priz duvara asılır, duvara bak"));
	if(WallPiece(Building)||Building=="Stairs")return Tr(TEXT("Evin bünövrəsinin üstündə qurulur, bünövrəyə bax"),TEXT("It stands on the foundation of a house, look at one"),TEXT("Evin temelinin üstüne kurulur, temele bak"));
	if(Pitched(Building)||Building=="Roof"||Building=="Floor")return Tr(TEXT("Divarın üstünə qoyulur, divara və ya otağın döşəməsinə bax"),TEXT("It lies on walls, look at one or at the floor of the room"),TEXT("Duvarın üstüne konur, duvara ya da odanın zeminine bak"));
	return Tr(TEXT("Yerə bax, burada qurulmur"),TEXT("Look at the ground, it can't stand here"),TEXT("Yere bak, burada kurulmaz"));
}
// The ridge where two slopes meet and the boards that close a roof's ends are nobody's to place, pay for or take down: they are
// set again whenever something was built or removed.
void UGenesisSession::Trim()
{
	const int64 Now=int64(S->NextId)*100000+S->Units.Num();
	if (Now==TrimAt) return;
	TrimAt=Now;
	for (auto& A:RoofTrim) if (A.IsValid()) A->Destroy();
	RoofTrim.Reset();
	TArray<const FGXUnit*> Roofs,Walls;
	for (const auto& U:S->Units) if (Pitched(U.Kind)) Roofs.Add(&U);else if (WallPiece(U.Kind)) Walls.Add(&U);
	auto At=[](const TArray<const FGXUnit*>& All,FVector P,double Slack){const auto* const* It=All.FindByPredicate([&](const FGXUnit* U){return FVector::DistSquared(U->Pos,P)<Slack*Slack;});return It?*It:nullptr;};
	for (const FGXUnit* U:Roofs)
	{
		const FVector Up=FRotator(0,U->Yaw,0).Vector(),Side=FRotator(0,U->Yaw+90,0).Vector();
		if (U->Kind=="RoofSlope")
		{
			if (const auto* W=At(Roofs,U->Pos+Up*300,40);W&&W->Kind=="RoofSlope"&&U->Id<W->Id&&FRotator(0,W->Yaw,0).Vector().Dot(Up)<-.9) RoofTrim.Add(Spawn("RoofRidge",U->Pos+Up*150,U->Yaw));
			else if (!W&&!At(Roofs,U->Pos+Up*300+FVector(0,0,200),40)&&At(Walls,U->Pos+Up*150-FVector(0,0,GXEaves),60)) RoofTrim.Add(Spawn("RoofBack",U->Pos,U->Yaw)); // it leans on nothing: a wall up to its high edge
		}
		for (int32 S1:{-1,1})
			if (!At(Roofs,U->Pos+Side*S1*300,60)&&At(Walls,U->Pos+Side*S1*150-FVector(0,0,GXEaves),60)) RoofTrim.Add(Spawn(U->Kind=="RoofSlope"?"GableSlope":"GablePeak",U->Pos+Side*S1*150,U->Yaw));
	}
}
void UGenesisSession::Remove()
{
	if (S->Sites.IsValidIndex(Plot)) {PlotDrop(Plot);return;}
	if (!Target()){if (!S->Links.IsValidIndex(Link)&&NearTruck()>=0) PackTruck(NearTruck());else if (!S->Links.IsValidIndex(Link)&&SeaKey()==2) PackBoat();else EraseLink(Link);return;}
	const auto U=*Target();
	if (U.Kind=="OldBox") {Feedback(Tr(TEXT("Köhnə qutu yerə bərkidilib"),TEXT("The old box is fixed in the ground"),TEXT("Eski kutu yere sabitlenmiş")));return;}
	if (const int32 Air=S->Links.IndexOfByPredicate([&](const FGXLink& L){return L.Kind=="Air"&&L.From==U.Id;});Air>=0) // a drone in the air can't be aimed at: its port gives it back first
	{EraseLink(Air);C->Sound(C->PickSounds,.5f);Feedback(Tr(TEXT("Dron çantadadır. Meydançanı sökmək üçün yenə basılı saxla"),TEXT("The drone is in the pack. Hold again to take the port down"),TEXT("Dron çantada. İstasyonu sökmek için yine basılı tut")));return;}
	if (Bears(U.Id))
	{Feedback(Tr(TEXT("Əvvəlcə bunun üstündə duranları sök"),TEXT("First take down what stands on it"),TEXT("Önce bunun üstünde duranları sök")));return;}
	if (U.Kind=="PlayerHouse"&&U.Big&&HouseUnder(U,C->GetActorLocation()-FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-8))) // it would come down over his head
	{Feedback(Tr(TEXT("Əvvəlcə zirzəmidən yuxarı çıx"),TEXT("First go up out of the cellar"),TEXT("Önce bodrumdan yukarı çık")));return;}
	TArray<FWWStack> Back;
	auto Return=[&](const TArray<FWWStack>& V){for(const auto& I:V) Stow(I.Item,I.Count);Back.Append(V);};
	for(int32 I=S->Links.Num()-1;I>=0;I--)
	{
		if(S->Links.IsValidIndex(I)&&(S->Links[I].To==U.Id||S->Links[I].From==U.Id))EraseLink(I);
	}
	const int32* Still=S->Index.Find(U.Id); // the open ends of its belts went with them; an open end itself is gone too
	Unit=Still?*Still:-1;
	if(!Still)return;
	Return(S->Def(U.Kind)->Cost);
	S->Did(U.Kind,-1); // a goal counts what stands: one trap set three times is one trap
	if(!UGenesisSave::Valve(U.Kind)){Return(U.Input);Return(U.Output);} // what stood in a tank runs out on the ground
	for(int32 I=2;I<=U.Mark;I++)Return(UGenesisSave::MarkCost(I,U.Light));
	Vanish(Unit);
	if(auto& Co=FGXCoop::Get();Co.Two()&&!bGuest)Co.Buried.Add(U.Id,Back); // the friend may be taking it down in the same moment
	DropUnit(Unit); Unit=-1;
}

// One belt, pipe or wire, with what it carries: back into the pack.
void UGenesisSession::EraseLink(int32 I)
{
	Link=-1;
	if(!S->Links.IsValidIndex(I))return;
	const auto L=S->Links[I];
	for(const auto& T:S->Def(L.Kind)->Cost)Stow(T.Item,T.Count*(1+L.Via.Num()));
	S->Did(L.Kind,-1);
	for(const auto& Item:L.Load)Stow(Item.Item,1); // a liquid is lost with its pipe
	VanishLink(I);
	DropLink(I);
	DropEnds();
}
void UGenesisSession::DropLink(int32 I)
{
	for(auto A:{Lines[I].Body,Lines[I].Part,Lines[I].Light})if(A.IsValid())A->Destroy();
	Lines.RemoveAt(I);S->Links.RemoveAt(I);
	S->Connect();
}
void UGenesisSession::DropEnds()
{
	for (int32 I=S->Units.Num()-1;I>=0;I--)
	{
		const auto& U=S->Units[I];
		if (!UGenesisSave::Loose(U.Kind)||S->Links.ContainsByPredicate([&](const FGXLink& L){return L.From==U.Id||L.To==U.Id;})) continue;
		if (StartId==U.Id) Unlead();
		for (auto A:{Bodies[I].Body,Bodies[I].Part,Bodies[I].Light}) if (A.IsValid()) A->Destroy();
		Bodies.RemoveAt(I);S->Units.RemoveAt(I);
		Unit=-1;
	}
	S->Connect();
}
// A belt from First to Last. What ends in the open at either becomes one line with it: the posts there stay, what rides stays on it, and nothing is paid twice.
void UGenesisSession::Join(int32 First,int32 Last,FName Kind,int32 GateOut,int32 GateIn,FGXLay Lay)
{
	const FGXUnit A=S->Units[S->Index[First]],B=S->Units[S->Index[Last]];
	auto Hangs=[&](const FGXUnit& U,bool bComes){return UGenesisSave::Loose(U.Kind)?S->Links.IndexOfByPredicate([&](const FGXLink& L){return (bComes?L.To:L.From)==U.Id;}):INDEX_NONE;};
	const FVector Up(0,0,62);
	TArray<FGXCargo> Rides,Later;
	float Was=0;
	int32 At=Hangs(A,true);
	if (At>=0)
	{
		const FGXLink L=S->Links[At];
		FGXLay Whole=L.Lay();
		Whole.Follow(A.Pos+Up,A.Yaw,Lay);
		Lay=Whole;First=L.From;GateOut=L.Out;Later=L.Load;
		DropLink(At);S->Did(Kind,-1); // two are one now
	}
	At=Hangs(B,false);
	if (At>=0)
	{
		const FGXLink L=S->Links[At];
		Lay.Follow(B.Pos+Up,B.Yaw,L.Lay());
		Last=L.To;GateIn=L.In;Rides=L.Load;Was=L.Length;
		DropLink(At);S->Did(Kind,-1); // two are one now
	}
	AddLink(First,Last,Kind,GateOut,GateIn,Lay);
	auto& Made=S->Links.Last();
	for (auto Item:Rides) {Item.At=FMath::Clamp(Item.At+Made.Length-Was,0.f,Made.Length);Made.Load.Add(Item);}
	for (auto Item:Later) {Item.At=FMath::Min(Item.At,Made.Length);Made.Load.Add(Item);}
	DropEnds();
}
// The belt that is being led ends on its last post.
void UGenesisSession::EndOpen()
{
	const int32* Begun=S->Index.Find(StartId);
	if (!Begun||BeltPosts.IsEmpty()||!Led.bOk) return;
	if (!Led.Met.IsEmpty()) {Feedback(Led.Met);ToastTime=6;return;}
	const auto& From=S->Units[*Begun];
	const bool bOut=Led.bOut;
	if (FreeGate(From,bOut,false,StartGate)<0||!(bOut?S->Gives(From,false):S->Takes(From,false)))
	{
		Feedback(Tr(TEXT("Boş çıxış və ya giriş yoxdur. Bölücü və ya birləşdirici qoy"),TEXT("No free port. Add a splitter or a merger"),TEXT("Boş giriş veya çıkış yok. Ayırıcı veya birleştirici koy")));
		return;
	}
	if (const auto* Its=S->Links.FindByPredicate([&](const FGXLink& L){return UGenesisSave::Loose(From.Kind)&&(L.From==From.Id||L.To==From.Id);});Its&&Its->Kind!=Building)
	{
		Feedback(Tr(TEXT("Bu ucdan yalnız eyni növ davam edir: "),TEXT("Only the same kind goes on from this end: "),TEXT("Bu uçtan yalnızca aynı tür devam eder: "))+Name(Its->Kind));
		return;
	}
	FGenesisDef Dear=*S->Def(Building);
	for (auto& T:Dear.Cost) T.Count*=BeltPosts.Num();
	if (!CanMake(Dear)) {SelfLacks(Dear);Feedback(WhyNot(Dear));return;}
	CanMake(Dear,true);
	const FGXLay Lay=Led.Lay;
	const FVector Post=BeltPosts.Last();
	const int32 Id=StartId,Port1=StartGate;
	AddUnit("BeltEnd",Post-FVector(0,0,62),FRotator::NormalizeAxis(BeltTurns.Last()+(bOut?0.f:180.f)));
	const int32 New=S->Units.Last().Id;
	Join(bOut?Id:New,bOut?New:Id,Building,bOut?Port1:0,bOut?0:Port1,Lay);
	Unlead();
	S->Did(Building);
	C->Sound(C->UiSelect,.5f);
	Feedback(Tr(TEXT("Konveyer burada bitir. Davam etmək üçün ucunu seç"),TEXT("The belt ends here. Choose its end to carry it on"),TEXT("Bant burada bitiyor. Devam etmek için ucunu seç")));
}
// The belt is cut in two and the splitter stands between. A splitter's first way out is straight on, a merger's first way in from behind.
bool UGenesisSession::PlaceCut()
{
	if (!S->Links.IsValidIndex(CutLink)||!Lines.IsValidIndex(CutLink)) return false;
	const FGXLink Old=S->Links[CutLink];
	const double Mid=CutAt,Half1=68;
	const auto Path=Lines[CutLink].Path;const auto Gone=Lines[CutLink].Along;
	// Two belts give back one length more than one did when they are taken up: it is paid for now.
	FGenesisDef Dear=*S->Def(Building);
	for (const auto& T:S->Def(Old.Kind)->Cost) WWStacks::Add(Dear.Cost,T.Item,T.Count);
	if (!CanMake(Dear)) {SelfLacks(Dear);Feedback(WhyNot(Dear));return true;}
	CanMake(Dear,true);
	int32 Before=0; // the posts that come before the cut
	for (const FVector& P:Old.Via)
	{
		int32 Near=0;
		for (int32 I=1;I<Path.Num();I++) if (FVector::DistSquared(Path[I],P)<FVector::DistSquared(Path[Near],P)) Near=I;
		Before+=Gone[Near]<Mid;
	}
	const FGXLay Lay=Old.Lay();
	DropLink(CutLink);
	CutLink=-1;
	AddUnit(Building,Placement,Yaw,0,0,true);
	AfterBuilt();
	const int32 New=S->Units.Last().Id;
	AddLink(Old.From,New,Old.Kind,Old.Out,0,Lay.Part(0,Before));
	AddLink(New,Old.To,Old.Kind,0,Old.In,Lay.Part(Before,Old.Via.Num()));
	S->Did(Old.Kind);
	auto &First=S->Links[S->Links.Num()-2],&Second=S->Links.Last();
	for (auto Item:Old.Load)
	{
		if (Item.At>=Mid+Half1) {Item.At=FMath::Clamp(Item.At-Old.Length+Second.Length,0.f,Second.Length);Second.Load.Add(Item);}
		else if (Item.At<=First.Length) First.Load.Add(Item);
		else WWStacks::Add(S->Units.Last().Input,Item.Item,1);
	}
	Action=ActionLength=.42f;Pending="Build";
	Feedback(Name(Building)+Tr(TEXT("   konveyerə qoyuldu. Ona elektrik çək"),TEXT("   set into the belt. Bring it power"),TEXT("   banda kondu. Ona elektrik çek")));
	return true;
}
// Links have no body to look at: the one that passes closest to the line of sight, within a hand of it.
void UGenesisSession::FindLink(FVector Eye,FVector Way,float Far)
{
	double Near=1e9;
	for(int32 I=0;I<S->Links.Num();I++)
	{
		const auto& L=S->Links[I];
		{
			// No line is longer than its way, or than the two machines are apart with some room for tall ends and what hangs through: from further off it need not be looked along. Asked in every frame of a walk.
			const FVector& A=S->Units[L.A].Pos;
			const double Long=FMath::Max(double(L.Length),1.5*FVector::Dist(A,S->Units[L.B].Pos))+2500+Far;
			if(FVector::DistSquared(Eye,A)>Long*Long)continue;
		}
		const bool Wire=L.Kind=="Wire";
		double D=1e9;
		auto Pass=[&](FVector P,FVector Q){FVector On,At;FMath::SegmentDistToSegmentSafe(Eye,Eye+Way*Far,P,Q,On,At);D=FMath::Min(D,FVector::Dist(On,At));};
		const auto& Path=Lines[I].Path;
		if(L.Kind=="Ropeway"){const FVector P=S->Units[L.A].Pos,Q=S->Units[L.B].Pos;for(int32 J=0;J<24;J++)for(double Side:{-170.,170.})Pass(RopeAt(P,Q,J/24.,Side),RopeAt(P,Q,(J+1)/24.,Side));}
		else if(Wire){FVector From1,To1;WireEnds(S->Units[L.A],S->Units[L.B],From1,To1);Pass(From1,To1);}
		else for(int32 J=1;J<Path.Num();J++)Pass(Path[J-1],Path[J]);
		if(D<(L.Kind=="Ropeway"?60:UGenesisSave::IsBelt(L.Kind)?32:18)&&D<Near){Near=D;Link=I;}
	}
}
// Do the four corners of a thing's footprint meet the ground at one height, give or take Slack?
bool UGenesisSession::Level(FVector P,float Heading,FName K,float Slack) const
{
	const auto* M=Models.Find(K);
	if(!M||!*M)return false;
	const auto Half=(*M)->GetBounds().BoxExtent;
	for(int X:{-1,1}) for(int Y:{-1,1})
		if(FMath::Abs(Land(P+FRotator(0,Heading,0).RotateVector(FVector(Half.X*X,Half.Y*Y,0))).Z-P.Z)>=Slack)return false;
	return true;
}
// The borrowed map was made to be flown through: most of its rocks and trees are instanced meshes that nothing can
// touch. Rocks become solid in their true shape, tree trunks get a post. Asked again as more of the map streams in.
// ponytail: the true-shape collision is built on the spot, which an uncooked build can do; a packaged build needs it
// cooked into the meshes (or CPU access allowed on them).
bool UGenesisSession::Wetland(FVector P) const
{
	if(Mud.IsEmpty()||Mud.ContainsByPredicate([&](const FVector4& M){return FVector::Dist2D(FVector(M),P)<=M.W;}))return true;
	const auto* Brook=AWWStream::Of(C,P);
	const auto* Isle=AWWIsland::Of(C);
	return (Brook&&Brook->By(P,480))||(Isle&&!AWWIsland::InVale(P)&&(Isle->Biome(P)==EWWBiome::Fen||Isle->ByLake(P,600)));
}
// Where a pump finds water. Wherever the ground of the vale shows mud and puddles there is some: the same line as under the feet (WWCharacter::SurfaceSound).
// Apart from Wetland, which the beds of a new world are laid by.
bool UGenesisSession::PumpWater(FVector P) const
{
	if(Wetland(P))return true;
	if(AWWIsland::Of(C)&&!AWWIsland::InVale(P))return false;
	if(P.Z<-95)return true;
	FHitResult Bed1;FCollisionQueryParams Ask;Ask.bReturnPhysicalMaterial=true;Ask.AddIgnoredActor(C);
	return C->GetWorld()->LineTraceSingleByChannel(Bed1,P+FVector(0,0,120),P-FVector(0,0,120),ECC_Visibility,Ask)&&Bed1.PhysMaterial.IsValid()&&Bed1.PhysMaterial->GetFName()=="PM_Mud";
}
bool UGenesisSession::InWater(const FVector& Feet) const
{
 if(const auto* Brook=AWWStream::Of(C,Feet);Brook&&Brook->Depth(Feet)>2)return true;
 if(const auto* Isle=AWWIsland::Of(C);Isle&&Isle->Depth(Feet)>2)return true;
 for(auto Weak:WaterPlanes)
 {
  auto* Plane=Weak.Get();
  if(!Plane||!Plane->GetStaticMesh()||Plane->Bounds.GetBox().ComputeSquaredDistanceToPoint(Feet)>95*95)continue;
  const auto Box=Plane->GetStaticMesh()->GetBoundingBox();
  auto Touch=[&](const FTransform& X){
   FVector P=X.InverseTransformPosition(Feet);
   const double Depth=(Box.Max.Z-P.Z)*X.GetScale3D().Z;
   return Box.IsInsideXY(P)&&Depth>=-4&&Depth<95;
  };
  if(auto* Instances=Cast<UInstancedStaticMeshComponent>(Plane))
  {
   for(int Index:Instances->GetInstancesOverlappingSphere(Feet,95,true)){
    FTransform T;if(Instances->GetInstanceTransform(Index,T,true)&&Touch(T))return true;
   }
  }
  else if(Touch(Plane->GetComponentTransform()))return true;
 }
 return false;
}
void UGenesisSession::MakeSolid()
{
	const FWWStep Step1(TEXT("making the land solid"));
	int32 Made=0;
	for (TObjectIterator<UInstancedStaticMeshComponent> T; T; ++T)
	{
		if (T->GetWorld()!=C->GetWorld() || SolidDone.Contains(*T)) continue;
		SolidDone.Add(*T);
		if (T->GetOwner()&&T->GetOwner()->IsA<AWWIsland>()) continue; // it makes its own as they should be
		if (bRooted) {Rooted(*T);Thin(*T);}
		// Wind sway must not throw away the cached shadow maps: left alone, every swaying plant redraws its shadow pages
		// every frame and the shadows never settle.
		if(T->ShadowCacheInvalidationBehavior!=EShadowCacheInvalidationBehavior::Rigid){T->ShadowCacheInvalidationBehavior=EShadowCacheInvalidationBehavior::Rigid;T->MarkRenderStateDirty();}
		UStaticMesh* M=T->GetStaticMesh(); if (!M) continue;
		const FString N=M->GetName();
		const FBoxSphereBounds Box=M->GetBounds();
  if(N.Contains(TEXT("WaterPlane")))WaterPlanes.AddUnique(*T);
  // Thin decorative instances only. Keep cliffs, terrain and large supports intact. Not in Fir Vale: what grows there was
  // planted for the game, as thick as it should be, and lost six ferns in seven to this.
  const bool Borrowed=Slot!=TEXT("Genesis_FirVale");
  const bool Canopy=N.Contains(TEXT("Hornbeam"))||N.Contains(TEXT("PalmTree"));
  const bool Understory=M->GetPathName().Contains(TEXT("/3D_Plants/"))&&!N.Contains(TEXT("Moss"))&&Box.BoxExtent.Z<185;
  const bool Brush=Understory||LooseKind(N)=="Leaf"||N.Contains(TEXT("Grass"))||N.Contains(TEXT("Shrub"))||N.Contains(TEXT("Bush"))||N.Contains(TEXT("Ivy"));
  const bool Rubble=N.Contains(TEXT("SmallStones"))||N.Contains(TEXT("MossyRock"))||N.Contains(TEXT("BeachRock"));
  if(Borrowed&&(Canopy||Brush||Rubble)){
   TArray<int32> Remove;
   for(int Index=0;Index<T->GetInstanceCount();++Index){
    FTransform X;if(!T->GetInstanceTransform(Index,X,true))continue;
    if(Rubble&&(Box.BoxExtent*X.GetScale3D()).GetAbsMax()>105)continue;
    if(GetTypeHash(X.GetLocation())%100u<(Canopy?55u:Brush?85u:72u))Remove.Add(Index);
   }
   if(!Remove.IsEmpty())T->RemoveInstances(Remove);
  }
  if(const FName Kind=LooseKind(N,M->GetPathName());!Kind.IsNone()&&Box.BoxExtent.GetMax()<(Kind=="Leaf"?260:170)){Forage.Add(*T);Sweep(*T);}
		const bool Tree=N.Contains(TEXT("Hornbeam"))&&Box.BoxExtent.Z>150;
		const bool Rock=!Tree&&(N.Contains(TEXT("Boulder"))||N.Contains(TEXT("Rock"))||N.Contains(TEXT("Cliff")))&&Box.BoxExtent.GetMax()>40;
		if (!Tree&&!Rock) continue;
		if (!M->GetBodySetup()) M->CreateBodySetup();
		UBodySetup* B=M->GetBodySetup();
		if (B->AggGeom.GetElementCount()==0 && B->CollisionTraceFlag!=CTF_UseComplexAsSimple)
		{
			if (Tree)
			{
				// The trunk: a post at the mesh's own origin, from the ground to six tenths of the tree's height.
				FKSphylElem Trunk(FMath::Clamp(float(FMath::Min(Box.BoxExtent.X,Box.BoxExtent.Y))*.08f,14.f,45.f),float(Box.BoxExtent.Z)*1.2f);
				Trunk.Center=FVector(0,0,Box.Origin.Z-Box.BoxExtent.Z+Box.BoxExtent.Z*.6f);
				B->AggGeom.SphylElems.Add(Trunk);
			}
			else B->CollisionTraceFlag=CTF_UseComplexAsSimple;
			B->InvalidatePhysicsData();
			B->CreatePhysicsMeshes();
		}
		T->SetCollisionProfileName(TEXT("BlockAll"));
		T->RecreatePhysicsState();
		Made++;
	}
	if (Made) UE_LOG(LogTemp,Display,TEXT("GENESIS solid: %d more rock and tree components"),Made);
}

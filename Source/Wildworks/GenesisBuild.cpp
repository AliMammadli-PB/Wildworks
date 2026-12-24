#include "GenesisSession.h"
#include "Algo/Reverse.h"
#include "PhysicsEngine/BodySetup.h"
#include "UObject/UObjectIterator.h"
#include "WWCharacter.h"
#include "WWResourceNode.h"
#include "WWIsland.h"
#include "WWStream.h"
#include "EngineUtils.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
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
	S->Connect();
}
void UGenesisSession::SpawnUnit(const FGXUnit& U)
{
	auto& V=Bodies.AddDefaulted_GetRef();
	V.Body=Spawn(Shape(U.Kind,U.Big),U.Pos,U.Yaw);
	Furnish(U,V);
	const FRotator Face(0,U.Yaw,0);
	const bool Plugged=S->Def(U.Kind)->Power!=0||UGenesisSave::Packs(U.Kind)>0;
	if (Plugged&&U.Kind!="Lamp")
	{
		// The socket its wire goes into, and a lamp above it: green while it works.
		V.Light=Spawn("Plug",Socket(U),U.Yaw+90,false);
		Color(V.Light->GetStaticMeshComponent(),FLinearColor::Red,V.Light->GetStaticMeshComponent()->GetNumMaterials()-1);
	}
	if (U.Kind=="Platform") Prop(U,V);
	if (U.Kind=="Base") Footing(U,V);
	// The part that moves (GenesisBelt.cpp, Ride).
	if (U.Kind=="Windmill") V.Part=Spawn("Rotor",U.Pos+Face.RotateVector(FVector(62,0,742)),U.Yaw,false);
	if (Shape(U.Kind,U.Big)=="MinerBig") DressMiner(U,V);
	else if (U.Kind=="Miner") V.Part=Spawn("Drill",U.Pos+FVector(0,0,120),U.Yaw,false);
	if (U.Kind=="OilRig") V.Part=Spawn("Beam",U.Pos+FVector(0,0,252),U.Yaw,false);
	if (U.Kind=="Forester") V.Part=Spawn("Grab",U.Pos+Face.RotateVector(FVector(-46,34,197)),U.Yaw-67,false);
	if (V.Part.IsValid()) V.Part->GetStaticMeshComponent()->SetCastShadow(true);
	if (U.Kind=="Door") V.Part=Spawn("DoorFrame",U.Pos,U.Yaw); // stays while the leaf swings
}
void UGenesisSession::AddLink(int32 From,int32 To,FName Kind,int32 Out,int32 In,const TArray<FVector>& Via)
{
	auto& L=S->Links.AddDefaulted_GetRef();
	L.From=From;L.To=To;L.Kind=Kind;L.Via=Via;
	S->Connect();
	if (UGenesisSave::Laid(Kind)) {L.Out=-1;L.In=-1;L.Out=FMath::Max(0,FreeGate(S->Units[L.A],true,Kind=="Pipe",Out));L.In=FMath::Max(0,FreeGate(S->Units[L.B],false,Kind=="Pipe",In));}
	SpawnLink(L);
}
void UGenesisSession::UpdateVisuals()
{
	for(int32 I:S->Machines)
	{
		const auto& U=S->Units[I];auto& V=Bodies[I];
		if(!V.Light.IsValid()||U.Kind=="Lamp")continue;
		if (auto* M=Cast<UMaterialInstanceDynamic>(V.Light->GetStaticMeshComponent()->GetMaterial(V.Light->GetStaticMeshComponent()->GetNumMaterials()-1)))
			M->SetVectorParameterValue("Color",U.Live?FLinearColor(.03,2,.45):U.Tripped?FLinearColor(2,.065,.025):FLinearColor(.35,.03,.01));
	}
}
bool UGenesisSession::CanMake(const FGenesisDef& D,bool Charge)
{
	const FName R=D.Requires;
	if (D.Era>S->Age()||S->Kept(D.Item)) return false;
	if ((R=="Bench"||R=="Kiln")&&!S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Kind==R && FVector::Dist(U.Pos,C->GetActorLocation())<440;})) return false;
	if (const auto* Oven=R=="Kiln"?KilnHere():nullptr;Oven&&S->InKiln(*Oven)>=UGenesisSave::SmeltMost) return false;
	if ((D.Item=="Pick"||D.Item=="Axe"||D.Item=="Lantern")&&C->Inventory->CountOf(D.Item)) return false;
	for (const auto& T:D.Cost) if (Has(T.Item)<T.Count) return false;
	if (Charge) Pay(D.Cost);
	return true;
}
FString UGenesisSession::WhyNot(const FGenesisDef& D) const
{
	if (const FName R=D.Requires;R=="Bench"||R=="Kiln")
	{
		double Least=1e9;
		for (const auto& U:S->Units) if (U.Kind==R) Least=FMath::Min(Least,FVector::Dist(U.Pos,C->GetActorLocation()));
		if (Least>1e8) return R=="Bench"?Tr(TEXT("İş masası lazımdır: B ilə qur"),TEXT("Needs a workbench: build one with B"),TEXT("Tezgah gerekli: B ile kur")):Tr(TEXT("Odun sobası lazımdır: B ilə qur"),TEXT("Needs a kiln: build one with B"),TEXT("Ocak gerekli: B ile kur"));
		if (Least>=440) return R=="Bench"?Tr(TEXT("İş masasına yaxınlaş"),TEXT("Go up to the workbench"),TEXT("Tezgaha yaklaş")):Tr(TEXT("Odun sobasına yaxınlaş"),TEXT("Go up to the kiln"),TEXT("Ocağa yaklaş"));
	}
	if (const auto* Oven=D.Requires=="Kiln"?KilnHere():nullptr;Oven&&S->InKiln(*Oven)>=UGenesisSave::SmeltMost) return Tr(TEXT("Soba doludur"),TEXT("The kiln is full"),TEXT("Ocak dolu"));
	if ((D.Item=="Pick"||D.Item=="Axe"||D.Item=="Lantern")&&C->Inventory->CountOf(D.Item)) return Tr(TEXT("Bu səndə artıq var"),TEXT("You already have one"),TEXT("Bu sende zaten var"));
	FString Out;
	for (const auto& T:D.Cost)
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
}
FString UGenesisSession::Sources() const
{
	const int32 N=NearChests().Num();
	return N?Tr(TEXT("Çanta"),TEXT("Pack"),TEXT("Çanta"))+FString::Printf(TEXT(" + %d "),N)+Tr(TEXT("sandıq"),N>1?TEXT("chests"):TEXT("chest"),TEXT("sandık")):FString();
}
void UGenesisSession::Select(FName K)
{
	Building=K; C->BuildPick=1; SideTurn=0; SideOf=0; bDraft=false; StartId=0;StartGate=-1;StartOut=true;BeltPosts.Reset();BeltUp=0;
	Yaw=FMath::GridSnap(C->GetControlRotation().Yaw,90.);
	if(Preview.IsValid())Preview->Destroy();
	Preview.Reset();
	if(S->Def(K)->Group=="Link")return;
	Preview=Spawn(Shape(K),C->GetActorLocation(),0,false);
	Holo(Preview.Get());
}
// Electric Dreams is built from instanced meshes, which can be neither felled nor carried. The moment the player looks at
// one of its trees or loose stones from arm's reach, that one instance becomes a real tree (axe, falls, leaves a stump)
// or a stone to pick up with E, and the instance itself is shrunk away.
// ponytail: not saved, so a felled tree or a taken stone is back after loading; and only trees the map gave collision
// can be looked at (its far background trees have none).
// Path: the mesh's asset path. With it every small plant of the map's plant library counts as leaves, not only the named ones.
static FName LooseKind(const FString& N,const FString& Path=FString())
{
	if(N.Contains(TEXT("Ground"))&&!N.Contains(TEXT("GroundCover")))return NAME_None;
	if(Path.Contains(TEXT("/3D_Plants/"))&&!N.Contains(TEXT("Hornbeam"))&&!N.Contains(TEXT("Moss"))&&!N.Contains(TEXT("Lichen"))&&!N.Contains(TEXT("Palm")))return "Leaf";
	if(N.Contains(TEXT("Shamrock")))return "Leaf";
	if(N.Contains(TEXT("Gravel"))||N.Contains(TEXT("Cobble"))||N.Contains(TEXT("Pebble"))||N.Contains(TEXT("Stone"))||N.Contains(TEXT("Rock"))||N.Contains(TEXT("Boulder")))return "Stone";
	if(N.Contains(TEXT("Leaves"))||N.Contains(TEXT("Leaf"))||N.Contains(TEXT("Fern"))||N.Contains(TEXT("GroundCover")))return "Leaf";
	if(N.Contains(TEXT("Stick"))||N.Contains(TEXT("Twig"))||N.Contains(TEXT("Branch"))||N.Contains(TEXT("WoodWild")))return "Branch";
	return NAME_None;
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
	const bool Mine=Kind=="Stone"&&Size.GetAbsMax()>=65&&Size.GetAbsMax()<390
  &&!Name.Contains(TEXT("Cliff"))&&!Name.Contains(TEXT("Shelf"))&&!Name.Contains(TEXT("Path"))
  &&Size.GetAbs().Z>35;
 const bool Stone=!Kind.IsNone()&&Size.GetAbsMax()<(Kind=="Stone"?65:Kind=="Leaf"?420:150)&&Size.GetAbsMax()>1;
	if ((!Tree&&!Stone&&!Mine)||At.GetScale3D().GetAbsMax()<.005)return;
	FTransform Gone=At; Gone.SetScale3D(FVector(.001));
	if(!Many->UpdateInstanceTransform(H.Item,Gone,true,true,true))return;
	if (Tree||Mine)
 {
  if(S->Cut.ContainsByPredicate([&](const FVector& P){return P.Equals(At.GetLocation(),1);}))return;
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
	auto* A=C->GetWorld()->SpawnActor<AStaticMeshActor>(At.GetLocation(),At.Rotator());
	auto* M=A->GetStaticMeshComponent();
	M->SetMobility(EComponentMobility::Movable); M->SetStaticMesh(Mesh); A->SetActorScale3D(At.GetScale3D());
	for (int32 I=0;I<Many->GetNumMaterials();I++) M->SetMaterial(I,Many->GetMaterial(I));
	M->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	const int32 Id=1000000+int32(GetTypeHash(At.GetLocation())%1000000000u);
	if(S->Collected.Contains(Id)){A->Destroy();return;}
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
	const double Now1=C->GetWorld()->GetTimeSeconds();
	bHangs=false;
	for(auto& I:Items)if(!I.Fall.IsZero())
	{
		auto* A=I.Model.Get();
		if(I.Down<0)
		{
			if(I.Tree.IsValid()&&I.Tree.Get()!=Shaken&&!Cast<AWWResourceNode>(I.Tree.Get())->bSpent)continue;
			I.Down=0;I.DownAt=Now1;
			if(A)I.Hung=A->GetActorTransform();
			UE_LOG(LogTemp,Verbose,TEXT("GENESIS swing: what hung on %s lets go at %s (%s)"),*GetNameSafe(I.Tree.Get()),*I.Hung.GetLocation().ToCompactString(),*I.Kind.ToString());
		}
		const FVector Lies=I.Fall+FVector(0,0,6);
		const double Drop=FMath::Max(I.Hung.GetLocation().Z-Lies.Z,1.);
		I.Down=A?FMath::Min(1.,490*FMath::Square(Now1-I.DownAt)/Drop):1; // free fall
		if(A)A->SetActorLocationAndRotation(FMath::Lerp(I.Hung.GetLocation(),Lies,double(I.Down)),
			FQuat::Slerp(I.Hung.GetRotation(),FRotator(-78,I.Hung.Rotator().Yaw,0).Quaternion(),I.Down));
		if(I.Down<1){bHangs=true;continue;}
		if(A)Clatter(TEXT("chop_branch"),3,nullptr,0,Lies,.35f,1.25f,false);
		UE_LOG(LogTemp,Verbose,TEXT("GENESIS swing: it lies at %s after %.1f s, the ground there at %.0f"),A?*A->GetActorLocation().ToCompactString():TEXT("-"),Now1-I.DownAt,Land(Lies).Z);
		I.Fall=FVector::ZeroVector;I.Down=-1;
	}
}
// Is the thing the player looks at plain ground (and not a building, a pickup, the station or a tree)?
bool UGenesisSession::IsGround(const FHitResult& H) const
{
	if (Ground) return H.GetComponent()==Ground;
	const AActor* A=H.GetActor();
	return A && PlaceOf(A)<0 && NoteOf(A).IsNone() && Unit<0 && Pickup<0 && A!=Station.Get() && !A->IsA<AWWResourceNode>();
}
void UGenesisSession::LookAt()
{
	Plot=-1;
	if(Planning()){Unit=Pickup=Link=-1;Focus=nullptr;AimPlan();return;}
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
	if(!C->bBuild && Pickup<0 && (!Hit || IsGround(H)))
	{
		// Decorative foliage often has no collision. Query nearby instances only.
		if(!Ground&&S->Time>=ScanAt)
		{
			ScanAt=S->Time+.14f;
			double Nearest=42;
			UInstancedStaticMeshComponent* SelectedMesh=nullptr;
			int32 Index=-1;
			for(auto Weak:Forage)if(auto* Mesh=Weak.Get();Mesh&&Mesh->GetStaticMesh()&&Mesh->Bounds.GetBox().ComputeSquaredDistanceToPoint(P)<360*360)
			{
				for(int32 Id:Mesh->GetInstancesOverlappingSphere(P+D*185,186,true))
				{
					FTransform At;
					if(!Mesh->GetInstanceTransform(Id,At,true)||At.GetScale3D().GetAbsMax()<.005)continue;
					const auto Bounds=Mesh->GetStaticMesh()->GetBounds().TransformBy(At);
     const FName Kind=LooseKind(Mesh->GetStaticMesh()->GetName(),Mesh->GetStaticMesh()->GetPathName());
     if(Bounds.BoxExtent.GetMax()>=(Kind=="Leaf"?210:75)||(Bounds.BoxExtent.GetMax()>=32.5&&Kind=="Stone"))continue;
     const FVector V=Bounds.Origin-P;
					const double Along=V.Dot(D),Dist=(V-D*Along).Size();
					if(Along>15&&Along<345&&(!Hit||Along<H.Distance+18)&&Dist<Nearest)
					{Nearest=Dist;SelectedMesh=Mesh;Index=Id;}
				}
			}
			if(SelectedMesh){FHitResult Loose;Loose.Component=SelectedMesh;Loose.Item=Index;Claim(Loose);}
		}
		double Best=42;
		for(int32 I=0;I<Items.Num();I++) if(auto* A=Items[I].Model.Get())
		{
			const FVector V=A->GetStaticMeshComponent()->Bounds.Origin-P;
			const double Along=V.Dot(D);
			if(Along<0||Along>345||(Hit&&Along>H.Distance+20))continue;
			const double Dist=(V-D*Along).Size();
			if (Dist<Best){Best=Dist; Pickup=I;}
		}
	}
	if(!C->bBuild&&Pickup<0&&Unit<0&&!Cast<AWWResourceNode>(Focus.Get())&&Focus.Get()!=Station.Get())FindLink(P,D,Hit?H.Distance+20:350);
	Valid=bDraft=false; Support=0;
	{
		// A plan has no body to meet: whichever is nearer, it or the thing behind it, is what is looked at.
		double Far=C->bBuild?1050:450;
		if(Hit)Far=FMath::Min(Far,double(H.Distance)+8);
		if(!C->bBuild&&Items.IsValidIndex(Pickup)&&Items[Pickup].Model.IsValid())Far=FMath::Min(Far,FVector::Dist(P,Items[Pickup].Model->GetStaticMeshComponent()->Bounds.Origin));
		FVector On,Out;
		Plot=FindSite(P,D,Far,On,Out);
		if(Plot>=0&&C->bBuild){const FName Its=S->Sites[Plot].U.Kind;if(!Deck(Its)&&!WallPiece(Its)&&!Pitched(Its)&&Its!="Stairs"&&Its!="Ramp")Plot=-1;} // nothing goes on a planned chest: he means the ground behind it
		if(Plot>=0)
		{
			Unit=Pickup=Link=-1;Focus=nullptr;Aim=On;Hit=true;
			H=FHitResult();H.ImpactPoint=H.Location=On;H.ImpactNormal=Out;H.Distance=float(FVector::Dist(P,On));
		}
	}
	Ports.Reset();PortHot=-1;bBend=false;
	if (C->bBuild&&!Preview.IsValid()&&!Building.IsNone()) AimPort(P,D);
	if (!Preview.IsValid())return;
	if (Building=="Platform"||Building=="Ramp"){AimDeck(Hit,H);return;}
	const FGXLode* Seat=Building=="Miner"?LodeAhead():nullptr; // with a free bed of rock close by it sits there, whatever is looked at
	const auto K=Building;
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
	const bool Floor=T && Deck(T->Kind);
	Placement=Aim;
	Valid=(Flat||Floor)&&H.ImpactNormal.Z>.86;
	Fault=Valid?NAME_None:Flat||Floor?FName("Slope"):FName("Stand");
	if (K=="Socket")
	{
		// On a wall, on the side the player stands on.
		Valid=T&&(T->Kind=="Wall"||T->Kind=="Window")&&FMath::Abs(H.ImpactNormal.Z)<.3;
		if (Valid) {Support=T->Id;Yaw=H.ImpactNormal.Rotation().Yaw;}
	}
	else if (K=="Base"&&T&&T->Kind=="Platform")
	{
		Placement=FVector(FMath::GridSnap(Aim.X,50.),FMath::GridSnap(Aim.Y,50.),T->Pos.Z+30); // a house on a deck
		Support=T->Id;
	}
	else if (K=="Base")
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
	else if (WallPiece(K)||K=="Stairs")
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
		Placement.X=FMath::GridSnap(Aim.X,50.);
		Placement.Y=FMath::GridSnap(Aim.Y,50.);
		Placement.Z=Floor?T->Pos.Z:Land(Placement).Z;
		if (Floor&&(T->Kind=="Base"||T->Kind=="Floor"))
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
		if(Floor) Support=T->Id;
		const bool bAway=!Seat&&K=="Miner"&&LodeFor(Aim); // there is a free one in this deposit, but not here
		if(Seat)Placement=Seat->Seat; // and stands level there
		if(const auto* Brook=AWWStream::Of(C,Placement);Brook&&!Floor&&Flat&&Brook->By(Placement,30)){Valid=false;Fault="Water";} // nothing is set down in running water; a deck goes over it
		if(const auto* Isle=AWWIsland::Of(C);Isle&&!Floor&&Flat&&Isle->Depth(Placement)>25){Valid=false;Fault="Water";} // nor in a lake or the sea
		if (K=="FishTrap") // it stands on the bottom, to the knee or to the belt
		{
			const double Deep=AWWIsland::Over(C,Placement)-Placement.Z;
			Valid=Flat&&!Floor&&Deep>22&&Deep<115&&Level(Placement,Yaw,K,45);
		}
		else if(K=="Pump")Valid=Flat&&(Ground?Placement.Z<-120:PumpWater(Placement)&&Level(Placement,Yaw,K,26));
		else if (Flat&&!Seat&&!Level(Placement,Yaw,K=="Miner"?Shape(K):K,K=="Miner"&&Shape(K)!=K?22:K=="CableTower"?70:K=="TruckStop"||K=="Greenhouse"?35:K=="OilRig"?20:UGenesisSave::Crate(K)?22:13)) {Valid=false;if (Fault.IsNone()) Fault="Slope";} // a tower's foot goes deep, and a chest stands on skids
		if (!Seat&&(K=="Miner"||K=="OilRig"||K=="Pump"||K=="Forester")) {Valid&=Flat;if (Floor) Fault="Deck";} // these reach into the ground: a deck is in the way
		if (K=="Forester") Valid&=Grove(Placement)>=GroveFirs;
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
	const FQuat R=FRotator(0,Yaw,0).Quaternion();
	if(Placement.Z<-1000000){Valid=false;Preview->SetActorHiddenInGame(true);return;}
	if (Valid) Fault=NAME_None;
	else if (Fault.IsNone()||WallPiece(K)||Pitched(K)||K=="Stairs"||K=="Roof"||K=="Floor"||K=="Socket") Fault="Stand";
	Preview->SetActorLocationAndRotation(Placement,R);
	FVector Middle;
	FVector Half=RoomOf(K,Placement,R,Middle);
	FCollisionQueryParams Check;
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
	AActor* By=nullptr;
	if (Blocked(Middle,R,Half,Check,&By)) {if (Valid) {Fault="Taken";FaultBy=By;}Valid=false;}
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
	S->Milestones.AddUnique(K);
	if (Pitched(K)) {S->Did("Roof");S->Milestones.AddUnique("Roof");} // a roof is a roof
}
void UGenesisSession::Place()
{
	if(Building.IsNone())return;
	if(InMine(C->GetActorLocation())){Feedback(Tr(TEXT("Yerin altında tikmək olmur"),TEXT("Nothing can be built underground"),TEXT("Yer altında inşa edilemez")));return;}
	LookAt();
	const auto& D=*S->Def(Building);
	if (D.Group=="Link")
	{
		if(bBend&&PortHot<0)
		{
			const auto* Begun=S->Units.FindByPredicate([&](const FGXUnit& X){return X.Id==StartId;});
			if(!Begun)return;
			const double Far=FVector::Dist(BeltPosts.IsEmpty()?Begun->Pos:BeltPosts.Last(),BendAt);
			if(BeltPosts.Num()>=8)Feedback(Tr(TEXT("Bir yolda ən çoxu 8 dirək olur"),TEXT("One line takes 8 posts at most"),TEXT("Bir hatta en fazla 8 direk olur")));
			else if(Far>2500)Feedback(Tr(TEXT("Çox uzaqdır"),TEXT("Too far"),TEXT("Çok uzak"))+FString::Printf(TEXT("   %.0f / 25 m"),Far/100));
			else if(Far>120){BeltPosts.Add(BendAt);C->Sound(C->UiMove,.5f);}
			return;
		}
		auto* U=Target();
		if(!U)return;
		const bool Power=Building=="Wire",Rope=Building=="Ropeway",Air=Building=="Air"||Rope;
		if (Rope&&U->Kind!="CableTower") {Feedback(Tr(TEXT("Kanat iki kanat dirəyi arasında çəkilir"),TEXT("A cable way runs between two cable towers"),TEXT("Teleferik hattı iki teleferik direği arasına çekilir")));return;}
		if (Air&&!Rope&&U->Kind!="DronePort") {Feedback(Tr(TEXT("Dron iki dron meydançası arasında uçur"),TEXT("A drone flies between two drone ports"),TEXT("Dron iki dron istasyonu arasında uçar")));return;}
		if (Power?S->Def(U->Kind)->Power==0&&!UGenesisSave::Grid(U->Kind):S->Def(U->Kind)->Power==0&&!UGenesisSave::Crate(U->Kind)&&U->Kind!="Tank")return;
		if (Power&&S->Wires(U->Id)>=UGenesisSave::Sockets(U->Kind))
		{
			Feedback(Name(U->Kind)+FString::Printf(TEXT("   %d / %d   "),S->Wires(U->Id),UGenesisSave::Sockets(U->Kind))+Tr(TEXT("Boş yuva yoxdur. Dirək qoy"),TEXT("No free socket. Add a pole"),TEXT("Boş priz yok. Direk koy")));
			return;
		}
		const FGXPort* Hot=Ports.IsValidIndex(PortHot)&&Ports[PortHot].At==Unit?&Ports[PortHot]:nullptr;
		if(!StartId){StartId=U->Id;StartGate=Hot?Hot->N:-1;StartOut=!Hot||Hot->Out;BeltPosts.Reset();BeltUp=0;C->Sound(C->UiMove,.35f);return;}
		if(!S->Index.Contains(StartId)){StartId=0;return;}
		// Whichever end was shown first, a belt runs from what makes the thing to what takes it.
		TArray<FVector> Via=BeltPosts;
		int32 First=StartId,GateOut=StartOut?StartGate:-1,GateIn=Hot&&!Hot->Out?Hot->N:-1;
		if (UGenesisSave::Laid(Building)&&U->Id!=StartId)
		{
			const bool bLiquid=Building=="Pipe";
			const auto& Begun=S->Units[S->Index[StartId]];
			const bool On=S->Sends(Begun,*U,bLiquid),Back=S->Sends(*U,Begun,bLiquid);
			if (Back&&(!On||!StartOut))
			{
				GateOut=Hot&&Hot->Out?Hot->N:-1;GateIn=StartOut?-1:StartGate;
				Algo::Reverse(Via);
				First=U->Id;Unit=S->Index[StartId];U=Target();
			}
		}
		const auto& Source=S->Units[S->Index[First]];
		// Every post is paid for like the first length of it.
		FGenesisDef Dear=D;
		auto Dearer=[&]{for (int32 I=0;I<D.Cost.Num();I++) Dear.Cost[I].Count=D.Cost[I].Count*(1+Via.Num());};
		Dearer();
		// A belt laid over another between the same two things takes its place, and its way, where no other was shown.
		bool bOver=false;
		if (UGenesisSave::IsBelt(Building))
		{
			const int32 Old=S->Links.IndexOfByPredicate([&](const FGXLink& L){return UGenesisSave::IsBelt(L.Kind)&&L.Kind!=Building&&L.From==First&&L.To==U->Id;});
			if (Old>=0&&Via.IsEmpty()) {Via=S->Links[Old].Via;Dearer();}
			if (Old>=0&&CanMake(Dear)) {GateOut=S->Links[Old].Out;GateIn=S->Links[Old].In;EraseLink(Old);bOver=true;}
		}
		if (Air&&!Rope&&S->Links.ContainsByPredicate([&](const FGXLink& L){return L.Kind=="Air"&&L.From==First;})) {Feedback(Tr(TEXT("Bu meydançanın dronu var"),TEXT("This port has its drone"),TEXT("Bu istasyonun dronu var")));StartId=0;return;}
		const double Reach=Rope?60000:Air?100000:!Power?2500:Source.Kind=="Tower"&&U->Kind=="Tower"?10000:3000;
		if (First==U->Id || S->Links.ContainsByPredicate([&](const FGXLink& L){return L.Kind==Building && ((L.From==First&&L.To==U->Id)||((Power||Rope)&&L.To==First&&L.From==U->Id));}))return;
		double Longest=0; // from post to post, where it has any
		{FVector Last=Source.Pos;for (const FVector& P:Via) {Longest=FMath::Max(Longest,FVector::Dist(Last,P));Last=P;}Longest=FMath::Max(Longest,FVector::Dist(Last,U->Pos));}
		if (Longest>Reach)
		{
			Self("too.far");Feedback(Tr(TEXT("Çox uzaqdır"),TEXT("Too far"),TEXT("Çok uzak"))+FString::Printf(TEXT("   %.0f / %.0f m"),Longest/100,Reach/100)+(UGenesisSave::Laid(Building)?Tr(TEXT("   Araya, yerə dirək qoy"),TEXT("   Set a post on the ground between"),TEXT("   Araya, yere direk koy")):FString()));
			return;
		}
		if (Rope)
		{
			if (FVector::Dist2D(Source.Pos,U->Pos)<3000) {Feedback(Tr(TEXT("Dirəklər arasında ən azı 30 m olmalıdır"),TEXT("The towers must stand at least 30 m apart"),TEXT("Direkler arasında en az 30 m olmalı")));return;}
			if (const double Room=RopeRoom(Source.Pos,U->Pos);Room<60)
			{
				Feedback(Tr(TEXT("Kabina yolda yerə dəyir. Araya, təpənin üstünə bir dirək də qoy"),TEXT("The cabin would touch the ground on the way. Put one more tower on the hill between"),TEXT("Kabin yolda yere değiyor. Araya, tepenin üstüne bir direk daha koy")));
				return;
			}
		}
		if(!Power&&!Air)
		{
			const FName Kind=Source.Kind,Product=S->Product(Source);
			const bool Relay=UGenesisSave::Relay(Kind)||UGenesisSave::Store(Kind)||UGenesisSave::Valve(Kind);
			if (Building!="Pipe"&&(UGenesisSave::Valve(Kind)||UGenesisSave::Valve(U->Kind)))
			{
				Feedback(Tr(TEXT("Maye üçün boru lazımdır"),TEXT("Liquids need a pipe"),TEXT("Sıvı için boru gerekir")));
				return;
			}
			if (!Relay&&(Building=="Pipe")!=UGenesisSave::Liquid(Product))
			{
				Feedback(Building=="Pipe"?Tr(TEXT("Boru yalnız maye aparır"),TEXT("A pipe carries only liquids"),TEXT("Boru yalnızca sıvı taşır")):Tr(TEXT("Maye üçün boru lazımdır"),TEXT("Liquids need a pipe"),TEXT("Sıvı için boru gerekir")));
				return;
			}
			if (Relay&&Building=="Pipe"&&!UGenesisSave::Valve(Kind)&&!UGenesisSave::Store(Kind))return;
			if (!Relay&&!S->Accepts(*U,Product)&&!S->Adopt(*U,Product))
			{
				Feedback(Name(U->Kind)+Tr(TEXT("   bunu qəbul etmir: "),TEXT("   does not take: "),TEXT("   bunu almıyor: "))+Name(Product));
				return;
			}
			if (!S->Takes(*U,Building=="Pipe"))
			{
				Feedback(Name(U->Kind)+Tr(TEXT("   giriş yoxdur: ona heç nə verilmir"),TEXT("   has no input: nothing goes into it"),TEXT("   girişi yok: ona bir şey verilmez")));
				return;
			}
			if (FreeGate(Source,true,Building=="Pipe")<0||FreeGate(*U,false,Building=="Pipe")<0)
			{
				Self("no.port");Feedback(Tr(TEXT("Boş çıxış və ya giriş yoxdur. Bölücü və ya birləşdirici qoy"),TEXT("No free port. Add a splitter or a merger"),TEXT("Boş giriş veya çıkış yok. Ayırıcı veya birleştirici koy")));
				return;
			}
		}
		if (UGenesisSave::Laid(Building)&&!bOver)
		{
			FVector WayA,WayB;
			const bool bLiquid=Building=="Pipe";
			const FVector P0=Gate(Source,true,FMath::Max(0,FreeGate(Source,true,bLiquid,GateOut)),WayA),P1=Gate(*U,false,FMath::Max(0,FreeGate(*U,false,bLiquid,GateIn)),WayB);
			if (const FString Met=InTheWay(Route(P0,WayA,P1,WayB,false,Via),First,U->Id);!Met.IsEmpty())
			{Feedback(Tr(TEXT("Yolun üstündədir: "),TEXT("In the way: "),TEXT("Yolun üstünde: "))+Met+Tr(TEXT(". Yerə klik edib yolu dirəklərlə ətrafından apar"),TEXT(". Click on the ground to lead it round on posts"),TEXT(". Yere tıklayıp yolu direklerle çevresinden götür")));ToastTime=6;return;}
		}
		if (!CanMake(Dear,true)){Self("missing");return;}
		if (Rope)
		{
			// A tower that carries no rope yet turns its wheels to the other one.
			for (const auto& End:{TPair<int32,int32>(First,U->Id),TPair<int32,int32>(U->Id,First)})
			{
				const int32 N=S->Index[End.Key];
				if (S->Links.ContainsByPredicate([&](const FGXLink& L){return L.Kind=="Ropeway"&&(L.From==End.Key||L.To==End.Key);})) continue;
				S->Units[N].Yaw=float((S->Units[S->Index[End.Value]].Pos-S->Units[N].Pos).Rotation().Yaw);
				if (Bodies[N].Body.IsValid()) Bodies[N].Body->SetActorRotation(FRotator(0,S->Units[N].Yaw,0));
				if (Bodies[N].Light.IsValid()) Bodies[N].Light->SetActorLocationAndRotation(Socket(S->Units[N]),FRotator(0,S->Units[N].Yaw+90,0));
			}
			ClearAisle(S->Units[S->Index[First]].Pos,U->Pos);
		}
		AddLink(First,U->Id,Building,GateOut,GateIn,Via);
		StartId=0;BeltPosts.Reset();BeltUp=0;
		S->Did(Building);
		C->Sound(C->UiSelect,.5f);
	}
	else if (Valid&&bDraft)
	{
		AddSite(Building,Placement,Building=="Platform"||Building=="Ramp"?DeckYaw:Yaw,Support);
		C->Sound(C->UiSelect,.5f);
		Plot=S->Sites.Num()-1;
		while(PlotFeed(false,true)) {} // what he carries for it goes in at once
		if(!S->Seen.Contains("SiteHint")){S->Seen.Add("SiteHint");Feedback(Tr(TEXT("Plan qoyuldu. Qalan materialları gətir, plana bax: %s bir-bir əlavə edir, klik hamısını"),TEXT("The plan is set. Bring the rest and look at it: %s adds one piece, a click adds all"),TEXT("Plan kondu. Kalan malzemeleri getir, plana bak: %s tek tek ekler, tıklama hepsini")).Replace(TEXT("%s"),*WWKeyName(WWKey("Take"))));ToastTime=7;}
	}
	else if (Valid&&CanMake(D,true))
	{
		AddUnit(Building,Placement,Building=="Platform"||Building=="Ramp"?DeckYaw:Yaw,Support,0,Building=="Miner");
		AfterBuilt();
		Action=ActionLength=.42f;Pending="Build";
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
		const FString What=S->Units.IsValidIndex(At)?Name(S->Units[At].Kind):Tree&&Tree->Item=="Wood"?Tr(TEXT("Ağac"),TEXT("A tree"),TEXT("Ağaç")):Tree?Name(Tree->Item):FString();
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
	if(Fault=="Water")return Tr(TEXT("Suda qurulmur. Suyun üstündən meydança keçir"),TEXT("Not in water. Lay a deck over it"),TEXT("Suya kurulmaz. Suyun üstüne platform kur"));
	if(Fault=="Slope")return Tr(TEXT("Yer maildir. Düz yer seç və ya meydança qur"),TEXT("The ground is too steep. Choose a level place or build a deck"),TEXT("Zemin eğimli. Düz yer seç ya da platform kur"));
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
	if (const int32 Air=S->Links.IndexOfByPredicate([&](const FGXLink& L){return L.Kind=="Air"&&L.From==U.Id;});Air>=0) // a drone in the air can't be aimed at: its port gives it back first
	{EraseLink(Air);C->Sound(C->PickSounds,.5f);Feedback(Tr(TEXT("Dron çantadadır. Meydançanı sökmək üçün yenə basılı saxla"),TEXT("The drone is in the pack. Hold again to take the port down"),TEXT("Dron çantada. İstasyonu sökmek için yine basılı tut")));return;}
	if (Bears(U.Id))
	{Feedback(Tr(TEXT("Əvvəlcə bunun üstündə duranları sök"),TEXT("First take down what stands on it"),TEXT("Önce bunun üstünde duranları sök")));return;}
	auto Return=[&](const TArray<FWWStack>& V){for(const auto& I:V) Stow(I.Item,I.Count);};
	auto Erase=[](FGXVisual& V){for(auto A:{V.Body,V.Part,V.Light}) if(A.IsValid())A->Destroy();};
	for(int32 I=S->Links.Num()-1;I>=0;I--)
	{
		if(S->Links[I].To==U.Id||S->Links[I].From==U.Id)EraseLink(I);
	}
	Return(S->Def(U.Kind)->Cost);
	S->Did(U.Kind,-1); // a goal counts what stands: one trap set three times is one trap
	if(!UGenesisSave::Valve(U.Kind)){Return(U.Input);Return(U.Output);} // what stood in a tank runs out on the ground
	for(int32 I=2;I<=U.Mark;I++)Return(UGenesisSave::MarkCost(I,U.Light));
	Erase(Bodies[Unit]);Bodies.RemoveAt(Unit);S->Units.RemoveAt(Unit);
	S->Connect(); Unit=-1;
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
	for(auto A:{Lines[I].Body,Lines[I].Part,Lines[I].Light})if(A.IsValid())A->Destroy();
	Lines.RemoveAt(I);S->Links.RemoveAt(I);
	S->Connect();
}
// Links have no body to look at: the one that passes closest to the line of sight, within a hand of it.
void UGenesisSession::FindLink(FVector Eye,FVector Way,float Far)
{
	double Near=1e9;
	for(int32 I=0;I<S->Links.Num();I++)
	{
		const auto& L=S->Links[I];
		const bool Wire=L.Kind=="Wire";
		double D=1e9;
		auto Pass=[&](FVector P,FVector Q){FVector On,At;FMath::SegmentDistToSegmentSafe(Eye,Eye+Way*Far,P,Q,On,At);D=FMath::Min(D,FVector::Dist(On,At));};
		const auto& Path=Lines[I].Path;
		if(L.Kind=="Ropeway"){const FVector P=S->Units[L.A].Pos,Q=S->Units[L.B].Pos;for(int32 J=0;J<24;J++)for(double Side:{-170.,170.})Pass(RopeAt(P,Q,J/24.,Side),RopeAt(P,Q,(J+1)/24.,Side));}
		else if(Wire)Pass(Socket(S->Units[L.A]),Socket(S->Units[L.B]));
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
	int32 Made=0;
	for (TObjectIterator<UInstancedStaticMeshComponent> T; T; ++T)
	{
		if (T->GetWorld()!=C->GetWorld() || SolidDone.Contains(*T)) continue;
		SolidDone.Add(*T);
		if (T->GetOwner()&&T->GetOwner()->IsA<AWWIsland>()) continue; // it makes its own as they should be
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
  if(const FName Kind=LooseKind(N,M->GetPathName());!Kind.IsNone()&&Box.BoxExtent.GetMax()<(Kind=="Leaf"?260:170))Forage.Add(*T);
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

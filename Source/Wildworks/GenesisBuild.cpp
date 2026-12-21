#include "GenesisSession.h"
#include "PhysicsEngine/BodySetup.h"
#include "UObject/UObjectIterator.h"
#include "WWCharacter.h"
#include "WWResourceNode.h"
#include "EngineUtils.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/StaticMesh.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

static bool WallPiece(FName K){return K=="Wall"||K=="Door"||K=="Window";}
static bool Deck(FName K){return K=="Floor"||K=="Base"||K=="Roof";}
static FVector Port(const FGXUnit& U,bool Wire,bool Output)
{
	if (Wire) return U.Pos+FVector(0,0,U.Kind=="Pole"?252:92);
	return U.Pos+FRotator(0,U.Yaw,0).RotateVector(FVector(Output?58:-58,0,47));
}
void UGenesisSession::AddUnit(FName K,FVector Where,float Heading,int32 Parent)
{
	auto& U=S->Units.AddDefaulted_GetRef();
	U.Id=S->NextId++; U.Kind=K; U.Pos=Where; U.Yaw=Heading; U.Parent=Parent;
	SpawnUnit(U);
	S->Connect();
}
void UGenesisSession::SpawnUnit(const FGXUnit& U)
{
	auto& V=Bodies.AddDefaulted_GetRef();
	V.Body=Spawn(U.Kind,U.Pos,U.Yaw);
	if (S->Def(U.Kind)->Power!=0)
	{
		V.Part=Spawn("Gear",U.Pos+FVector(0,0,90),0,false);
		V.Part->SetActorScale3D(FVector(2.8));
		V.Part->SetActorLocation(U.Pos+FRotator(0,U.Yaw,0).RotateVector(FVector(0,-65,51)));
		V.Part->SetActorRotation(FRotator(0,U.Yaw,90));
		V.Light=Spawn("Cube",U.Pos+FRotator(0,U.Yaw,0).RotateVector(FVector(0,-65,81)),U.Yaw,false);
		V.Light->SetActorScale3D({.48,.06,.08});
		Color(V.Light->GetStaticMeshComponent(),FLinearColor::Red);
	}
	if (U.Kind=="Door")
	{
		for (int Sign:{-1,1})
		{
			auto* Frame=Spawn("Cube",U.Pos+FRotator(0,U.Yaw,0).RotateVector({0.,85.*Sign+22.5*Sign,150}),U.Yaw);
			Frame->SetActorScale3D({.13,.85,3});
			Color(Frame->GetStaticMeshComponent(),FLinearColor(.18,.082,.03));
			(Sign<0?V.Part:V.Light)=Frame;
		}
	}
}
void UGenesisSession::AddLink(int32 From,int32 To,FName Kind)
{
	auto& L=S->Links.AddDefaulted_GetRef();
	L.From=From;L.To=To;L.Kind=Kind;
	S->Connect();
	SpawnLink(L);
}
void UGenesisSession::SpawnLink(FGXLink& L)
{
	auto& V=Lines.AddDefaulted_GetRef();
	const bool Wire=L.Kind=="Wire", Pipe=L.Kind=="Pipe";
	const FVector A=Port(S->Units[L.A],Wire,true),B=Port(S->Units[L.B],Wire,false);
	const FVector D=B-A;
	L.Length=D.Size();
	V.Body=Spawn("Cube",(A+B)*.5,0,false);
	V.Body->SetActorRotation(D.Rotation());
	V.Body->SetActorScale3D(FVector(D.Size()/100.,Wire?.026:Pipe?.12:.43,Wire?.026:Pipe?.12:.07));
	Color(V.Body->GetStaticMeshComponent(),Wire?FLinearColor(.75,.29,.036):Pipe?FLinearColor(.04,.24,.3):FLinearColor(.045,.055,.058));
	if (!Wire)
	{
		V.Part=Spawn("Cube",A,0,false);
		V.Part->SetActorHiddenInGame(true);
		V.Light=Spawn("Cube",(A+B)*.5-FVector(0,0,6),0,false);
		V.Light->SetActorRotation(D.Rotation());
		V.Light->SetActorScale3D({D.Size()/100.,Pipe?.09:.46,.04});
		Color(V.Light->GetStaticMeshComponent(),FLinearColor(.78,.32,.035));
	}
}
void UGenesisSession::UpdateVisuals()
{
	for(int32 I:S->Machines)
	{
		const auto& U=S->Units[I];auto& V=Bodies[I];
		if(!V.Part.IsValid())continue;
		if (U.Live) V.Part->AddActorLocalRotation(FRotator(0,12,0));
		if (auto* M=Cast<UMaterialInstanceDynamic>(V.Light->GetStaticMeshComponent()->GetMaterial(0)))
			M->SetVectorParameterValue("Color",U.Live?FLinearColor(.03,2,.45):FLinearColor(1,.065,.025));
	}
	for(int32 I=0;I<Lines.Num();++I)
	{
		auto& V=Lines[I];const auto& L=S->Links[I];
		if(!V.Part.IsValid())continue;
		auto* Part=V.Part.Get();
		Part->SetActorHiddenInGame(L.Cargo.IsNone());
		if (L.Cargo.IsNone()) continue;
		Part->GetStaticMeshComponent()->SetStaticMesh(Model(L.Cargo));
		Part->SetActorLocation(FMath::Lerp(Port(S->Units[L.A],false,true),Port(S->Units[L.B],false,false),L.Travel)+FVector(0,0,5));
	}
}
bool UGenesisSession::CanMake(const FGenesisDef& D,bool Charge)
{
	const FName R=D.Requires;
	if (R=="Station"&&!S->Recording) return false;
	if (R=="Plate"&&!S->Milestones.Contains("Automatic")) return false;
	if (R=="CoalGen"&&!S->Milestones.Contains("CoalGen")) return false;
	if ((R=="Bench"||R=="Kiln")&&!S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Kind==R && FVector::Dist(U.Pos,C->GetActorLocation())<440;})) return false;
	if ((D.Item=="Pick"||D.Item=="Axe")&&C->Inventory->CountOf(D.Item)) return false;
	for (auto T:D.Cost) if(C->Inventory->CountOf(T.Item)<T.Count)return false;
	if(Charge) for(auto T:D.Cost) C->Inventory->Add(T.Item,-T.Count);
	return true;
}
void UGenesisSession::Select(FName K)
{
	Building=K; C->BuildPick=1; StartId=0;
	Yaw=FMath::GridSnap(C->GetControlRotation().Yaw,90.);
	if(Preview.IsValid())Preview->Destroy();
	Preview.Reset();
	if(S->Def(K)->Group=="Link")return;
	Preview=Spawn(K,C->GetActorLocation(),0,false);
	auto* M=Preview->GetStaticMeshComponent();
	auto* Mat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Preview.M_Preview"));
	auto* MID=UMaterialInstanceDynamic::Create(Mat,this);
	(void)M;
	Preview->ForEachComponent<UStaticMeshComponent>(false,[MID](UStaticMeshComponent* Part){for(int32 I=0;I<Part->GetNumMaterials();I++)Part->SetMaterial(I,MID);});
}
// Electric Dreams is built from instanced meshes, which can be neither felled nor carried. The moment the player looks at
// one of its trees or loose stones from arm's reach, that one instance becomes a real tree (axe, falls, leaves a stump)
// or a stone to pick up with E, and the instance itself is shrunk away.
// ponytail: not saved, so a felled tree or a taken stone is back after loading; and only trees the map gave collision
// can be looked at (its far background trees have none).
void UGenesisSession::Claim(const FHitResult& H)
{
	auto* Many=Cast<UInstancedStaticMeshComponent>(H.GetComponent());
	FTransform At;
	if (!Many||!Many->GetStaticMesh()||!Many->GetInstanceTransform(H.Item,At,true)) return;
	UStaticMesh* Mesh=Many->GetStaticMesh();
	const FString Name=Mesh->GetName();
	const FVector Size=Mesh->GetBounds().BoxExtent*2*At.GetScale3D();
	const bool Tree=Name.Contains(TEXT("Hornbeam_Forest"))||Name.Contains(TEXT("Hornbeam_Field"));
	const bool Stone=(Name.Contains(TEXT("Boulder"))||Name.Contains(TEXT("ForestRock")))&&Size.GetMax()<150;
	if (!Tree&&!Stone) return;
	FTransform Gone=At; Gone.SetScale3D(FVector(.001));
	Many->UpdateInstanceTransform(H.Item,Gone,true,true,true);
	if (Tree)
	{
		auto* N=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),At,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		N->Mesh->SetStaticMesh(Mesh);
		for (int32 I=0;I<Many->GetNumMaterials();I++) N->Mesh->SetMaterial(I,Many->GetMaterial(I));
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
	Items.Add({0,"Stone",A,Size.GetMax()>90?2:1});
}
// Is the thing the player looks at plain ground (and not a building, a pickup, the station or a tree)?
bool UGenesisSession::IsGround(const FHitResult& H) const
{
	if (Ground) return H.GetComponent()==Ground;
	const AActor* A=H.GetActor();
	return A && Unit<0 && Pickup<0 && A!=Station.Get() && !A->IsA<AWWResourceNode>();
}
void UGenesisSession::LookAt()
{
	FHitResult H;
	FCollisionQueryParams Q;Q.AddIgnoredActor(C);Q.bTraceComplex=true;
	const FVector P=C->Camera->GetComponentLocation(), D=C->Camera->GetForwardVector();
	bool Hit=C->GetWorld()->LineTraceSingleByChannel(H,P,P+D*(C->bBuild?1050:350),ECC_Visibility,Q);
	if (Hit&&!Ground&&!C->bBuild) Claim(H);
	Focus=Hit?H.GetActor():nullptr;
	Aim=H.ImpactPoint;
	Unit=Focus.IsValid()?Bodies.IndexOfByPredicate([&](const FGXVisual& V){return V.Body.Get()==Focus.Get()||V.Light.Get()==Focus.Get()||V.Part.Get()==Focus.Get();}):-1;
	Pickup=Focus.IsValid()?Items.IndexOfByPredicate([&](const FGXPickup& I){return I.Model.Get()==Focus.Get();}):-1;
	if(!C->bBuild && Pickup<0 && (!Hit || IsGround(H)))
	{
		double Best=24;
		for(int32 I=0;I<Items.Num();I++) if(auto* A=Items[I].Model.Get())
		{
			const FVector V=A->GetActorLocation()-P;
			const double Along=V.Dot(D);
			if(Along<0||Along>345)continue;
			const double Dist=(V-D*Along).Size();
			if (Dist<Best){Best=Dist; Pickup=I;}
		}
	}
	Valid=false; Support=0;
	if (!Preview.IsValid())return;
	Preview->SetActorHiddenInGame(!Hit);
	if (!Hit)return;
	const auto K=Building;
	const FGXUnit* T=Target();
	const bool Flat=IsGround(H);
	const bool Floor=T && Deck(T->Kind);
	Placement=Aim;
	Valid=(Flat||Floor)&&H.ImpactNormal.Z>.86;
	if (K=="Base")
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
		for (int X:{-1,1}) for(int Y:{-1,1})
		{
			const double Gap=Placement.Z-Land(Placement+FVector(X*125,Y*125,0)).Z;
			Valid&=Gap>8&&Gap<65;
		}
	}
	else if (WallPiece(K)||K=="Stairs")
	{
		Valid=Floor;
		if (Floor)
		{
			Support=T->Id;
			const FVector Side=FRotator(0,Yaw,0).Vector();
			Placement=T->Pos+Side*(K=="Stairs"?300:150);
		}
	}
	else if(K=="Roof"||K=="Floor")
	{
		Valid=T&&(WallPiece(T->Kind)||T->Kind=="Stairs");
		if (Valid)
		{
			Support=T->Id;
			Placement=S->Units[S->Index.FindChecked(T->Parent)].Pos+FVector(0,0,300);
			if (T->Kind=="Stairs") Placement=T->Pos+FRotator(0,T->Yaw,0).Vector()*300+FVector(0,0,300);
		}
	}
	else
	{
		Placement.X=FMath::GridSnap(Aim.X,50.);
		Placement.Y=FMath::GridSnap(Aim.Y,50.);
		Placement.Z=Floor?T->Pos.Z:Land(Placement).Z;
		if(Floor) Support=T->Id;
		if(K=="Pump")Valid=Flat&&(!Ground||Placement.Z<-120); // ponytail: on a map without the old river a pump goes anywhere flat
		else if (Flat)
		{
			const auto Half=Model(K)->GetBounds().BoxExtent;
			for(int X:{-1,1}) for(int Y:{-1,1})
				Valid&=FMath::Abs(Land(Placement+FRotator(0,Yaw,0).RotateVector(FVector(Half.X*X,Half.Y*Y,0))).Z-Placement.Z)<13;
		}
		if (K=="Miner")
		{
			bool Seam=false;
			for(TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
				if(A->Item=="IronOre"&&FVector::Dist2D(Placement,A->GetActorLocation())<=2500){Seam=true;break;}
			Valid&=Seam;
		}
	}
	const FQuat R=FRotator(0,Yaw,0).Quaternion();
	Preview->SetActorLocationAndRotation(Placement,R);
	const auto Bounds=Model(K)->GetBounds();
	const FVector Centre=Placement+R.RotateVector(Bounds.Origin);
	FVector Half=Bounds.BoxExtent;
	if (K=="Door")Half.Y=145;
	if(WallPiece(K))Half.Y-=10;
	if (K=="Base"){Half.Z=5;}
	Half=(Half-FVector(2)).ComponentMax(FVector(1));
	FCollisionQueryParams Check;
	if (Ground)Check.AddIgnoredActor(Ground->GetOwner());
	else if (H.GetActor())Check.AddIgnoredActor(H.GetActor()); // the piece of ground it stands on
	if (Support && T) Check.AddIgnoredActor(Bodies[Unit].Body.Get());
	Valid&=!C->GetWorld()->OverlapBlockingTestByChannel(K=="Base"?Placement-FVector(0,0,5):Centre,R,ECC_Pawn,FCollisionShape::MakeBox(Half),Check);
	Valid&=FVector::Dist(Placement,P)<1250 && CanMake(*S->Def(K));
	if (auto* M=Cast<UMaterialInstanceDynamic>(Preview->GetStaticMeshComponent()->GetMaterial(0)))
		M->SetVectorParameterValue("Color",Valid?FLinearColor(.02,.94,.59):FLinearColor(1,.04,.01));
}
void UGenesisSession::Place()
{
	if(Building.IsNone())return;
	LookAt();
	const auto& D=*S->Def(Building);
	if (D.Group=="Link")
	{
		auto* U=Target();
		if(!U)return;
		const bool Power=Building=="Wire";
		if (S->Def(U->Kind)->Power==0 && !(Power?U->Kind=="Pole":U->Kind=="Chest"))return;
		if(!StartId){StartId=U->Id;return;}
		if(!S->Index.Contains(StartId)){StartId=0;return;}
		const auto& Source=S->Units[S->Index[StartId]];
		if (StartId==U->Id || FVector::Dist(Source.Pos,U->Pos)>1800 ||
			S->Links.ContainsByPredicate([&](const FGXLink& L){return L.Kind==Building && ((L.From==StartId&&L.To==U->Id)||(Power&&L.To==StartId&&L.From==U->Id));}))return;
		if(!Power)
		{
			const FName Kind=Source.Kind;
			const FName Product=Kind=="Miner"?(Source.Open?FName("Coal"):FName("IronOre")):Kind=="Smelter"?FName("Ingot"):Kind=="Press"?FName("Plate"):Kind=="Pump"?FName("Water"):Kind=="OilRig"?FName("Oil"):Kind=="Refinery"?FName("Fuel"):NAME_None;
			const bool Liquid=Product=="Water"||Product=="Oil"||Product=="Fuel";
			if ((Building=="Pipe")!=Liquid || (Product.IsNone()?(Kind!="Splitter"&&Kind!="Merger"):!S->Accepts(*U,Product)))return;
			if (Kind!="Splitter" && !S->Routes[S->Index[StartId]].IsEmpty())return;
		}
		if (!CanMake(D,true))return;
		AddLink(StartId,U->Id,Building);
		StartId=0;
	}
	else if (Valid&&CanMake(D,true))
	{
		AddUnit(Building,Placement,Yaw,Support);
		S->Milestones.AddUnique(Building);
		Action=ActionLength=.42f;Pending="Build";
	}
}
void UGenesisSession::Remove()
{
	if (!Target())return;
	const auto U=*Target();
	if (S->Units.ContainsByPredicate([&](const FGXUnit& B){return B.Parent==U.Id;}))
	{Feedback(Tr(TEXT("İlk öncə dayanan hissələri sök"),TEXT("Remove supported pieces first"),TEXT("Önce üst parçaları sök")));return;}
	auto Return=[&](const TArray<FWWStack>& V){for(auto I:V) C->Inventory->Add(I.Item,I.Count);};
	auto Erase=[](FGXVisual& V){for(auto A:{V.Body,V.Part,V.Light}) if(A.IsValid())A->Destroy();};
	for(int32 I=S->Links.Num()-1;I>=0;I--)
	{
		auto& L=S->Links[I];if(L.To!=U.Id&&L.From!=U.Id)continue;
		Return(S->Def(L.Kind)->Cost);
		if(!L.Cargo.IsNone())C->Inventory->Add(L.Cargo,1);
		Erase(Lines[I]); Lines.RemoveAt(I);S->Links.RemoveAt(I);
	}
	Return(S->Def(U.Kind)->Cost); Return(U.Input);Return(U.Output);
	if(U.Upgrade)C->Inventory->Add("Gear",1);
	Erase(Bodies[Unit]);Bodies.RemoveAt(Unit);S->Units.RemoveAt(Unit);
	S->Connect(); Unit=-1;
}

// The borrowed map was made to be flown through: most of its rocks and trees are instanced meshes that nothing can
// touch. Rocks become solid in their true shape, tree trunks get a post. Asked again as more of the map streams in.
// ponytail: the true-shape collision is built on the spot, which an uncooked build can do; a packaged build needs it
// cooked into the meshes (or CPU access allowed on them).
void UGenesisSession::MakeSolid()
{
	int32 Made=0;
	for (TObjectIterator<UInstancedStaticMeshComponent> T; T; ++T)
	{
		if (T->GetWorld()!=C->GetWorld() || SolidDone.Contains(*T)) continue;
		SolidDone.Add(*T);
		UStaticMesh* M=T->GetStaticMesh(); if (!M) continue;
		const FString N=M->GetName();
		const FBoxSphereBounds Box=M->GetBounds();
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

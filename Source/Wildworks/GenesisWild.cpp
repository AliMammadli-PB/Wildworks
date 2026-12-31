// The wide valley round the first wood: its trees, the rich beds far out, the animals and berries that feed the player, hunger,
// and the eight places the crew left behind, each with a note by Sevda Quliyeva and another way to make something.
#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "WWDiary.h"
#include "GenesisCoop.h"
#include "GenesisNeeds.h"
#include "GenesisCards.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "WWIsland.h"
#include "WWStream.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "LandscapeProxy.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/ScopeExit.h"
#include "Sound/SoundBase.h"
#include "UObject/ObjectKey.h"
#include "UObject/UObjectIterator.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

static constexpr int32 GXBerries=48,GXBerryId=6000,GXClayId=4000;
TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count);
bool WWYoung(const FString& Mesh) { return Mesh.Contains(TEXT("sapling")) || (Mesh.Contains(TEXT("Young")) && !Mesh.Contains(TEXT("GX_Tree_"))) || Mesh.Contains(TEXT("SnowSpruceB")) || Mesh.Contains(TEXT("SnowSpruceC")); } // a tree that is no thicker than a wrist yet
static const TCHAR* GXVale=TEXT("Genesis_FirVale");
// The island has hundreds of handfuls of plants: only the ones that reach this far are asked for theirs. Their boxes tell, height aside.
static bool Close(const UInstancedStaticMeshComponent* T,FVector P,double Reach) {return FBox2D(FVector2D(T->Bounds.GetBox().Min),FVector2D(T->Bounds.GetBox().Max)).ComputeSquaredDistanceToPoint(FVector2D(P))<=Reach*Reach;}

// The same, by where its plants stand and not by the box the engine keeps for it: that one can lag behind while a handful is put in order.
// Plants shrink and come back but never move, so this is worked out once, and again when their number changes.
static bool PatchNear(const UInstancedStaticMeshComponent* T,FVector P,double Reach)
{
	struct FGXPatch{int32 Count=-1;FBox2D Box{ForceInit};};
	static TMap<TObjectKey<UInstancedStaticMeshComponent>,FGXPatch> Patches;
	if (Patches.Num()>1200) for (auto It=Patches.CreateIterator();It;++It) if (!It.Key().ResolveObjectPtr()) It.RemoveCurrent();
	auto& Patch=Patches.FindOrAdd(TObjectKey<UInstancedStaticMeshComponent>(T));
	if (const int32 Count=T->GetInstanceCount();Patch.Count!=Count)
	{
		Patch.Count=Count;Patch.Box=FBox2D(ForceInit);
		for (int32 I=0;I<Count;I++) if (FTransform X;T->GetInstanceTransform(I,X,true)) Patch.Box+=FVector2D(X.GetLocation());
	}
	return Patch.Box.bIsValid&&Patch.Box.ComputeSquaredDistanceToPoint(FVector2D(P))<=Reach*Reach;
}

// The painted young trees within Reach, counted one by one. Asked for a sphere, a handful that is being put in order again does not know of all
// it has, and that is so each time one of them has been taken out: he walked through saplings that did not stir, and the axe went past them.
static void Sprouts(const TArray<TWeakObjectPtr<UInstancedStaticMeshComponent>>& Of,FVector P,double Reach,TFunctionRef<void(UInstancedStaticMeshComponent*,int32,const FTransform&)> Do)
{
	for (const auto& Weak:Of)
	{
		auto* T=Weak.Get();
		if (!T||!T->GetStaticMesh()||!PatchNear(T,P,Reach)||!WWYoung(T->GetStaticMesh()->GetPathName())) continue; // the place first: a path is put together out of three names, for hundreds of handfuls
		for (int32 I=0;I<T->GetInstanceCount();I++) if (FTransform X;T->GetInstanceTransform(I,X,true)&&FVector::DistSquared2D(X.GetLocation(),P)<Reach*Reach) Do(T,I,X);
	}
}

// ---- the wood. Beyond the first 200 m the firs are foliage, which is cheap and cannot be felled. The ones near the player
// are lent out as real trees and go back when the player has gone, unless the axe has touched them.
void UGenesisSession::Dress(AWWResourceNode* Tree)
{
	for (int32 I=0;I<Tree->Mesh->GetNumMaterials();I++)
	{
		auto* Material=Tree->Mesh->GetMaterial(I);
		if (!Material||!Material->GetName().Contains(TEXT("twig"))) continue;
		if (!Needle) Needle=UMaterialInstanceDynamic::Create(Material,this);
		Tree->Mesh->SetMaterial(I,Needle);
	}
	// Two firs of three still have their dead lower branches (Art/blender/trunks.py); which, and how they stand, their place says.
	static const bool Bare=FParse::Param(FCommandLine::Get(),TEXT("gxnotwigs")); // dev: what they cost
	const uint32 Die=GetTypeHash(FIntPoint(FMath::RoundToInt32(Tree->GetActorLocation().X/10),FMath::RoundToInt32(Tree->GetActorLocation().Y/10)));
	if (!Bare&&Die%3&&Tree->Mesh->GetStaticMesh()&&Tree->Mesh->GetStaticMesh()->GetName().Contains(TEXT("Fir")))
	{
		const FString Look=FString::Printf(TEXT("GX_TrunkTwigs%d"),1+int32(Die/3%3));
		Tree->Twigs(LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/%s/StaticMeshes/%s.%s"),*Look,*Look,*Look),nullptr,LOAD_NoWarn|LOAD_Quiet),float(Die/9%360));
	}
}
void UGenesisSession::Scar(AWWResourceNode* Tree)
{
	if (const FGXWound* Was=S->Wounds.FindByPredicate([&](const FGXWound& W){return UGenesisSave::SameTree(W.Tree,Tree->GetActorLocation());})) Tree->Wound(Was->Places,Was->Blows,Was->Leans);
}
int32 UGenesisSession::Lend(FVector At,double Reach,int32 Most)
{
	int32 Lent=0;
	const FWWStep Step1(TEXT("trees to fell"));
	for (const auto& Weak:Woods)
	{
		auto* Wood=Weak.Get();
		if (!Wood||!Wood->GetStaticMesh()||!Close(Wood,At,Reach)) continue;
		for (int32 I:Wood->GetInstancesOverlappingSphere(At,Reach,true))
		{
			FTransform Was;
			if (!Wood->GetInstanceTransform(I,Was,true)||Was.GetScale3D().GetAbsMax()<.005||FVector::Dist2D(Was.GetLocation(),At)>Reach) continue;
			if (Lent>=Most) return Lent;
			FTransform Gone=Was;Gone.SetScale3D(FVector(.001));
			if (!Wood->UpdateInstanceTransform(I,Gone,true,true,true)) continue;
			auto* N=C->GetWorld()->SpawnActorDeferred<AWWResourceNode>(AWWResourceNode::StaticClass(),Was,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
			N->Mesh->SetStaticMesh(Wood->GetStaticMesh());
			N->Item="Wood";N->RequiredTool=EWWTool::Axe;N->Hits=6;N->YieldPerHit=2;N->TrunkRadius=28;N->FallSeconds=2.6f;
			N->SpentMesh=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Props/tree_stump_01/StaticMeshes/tree_stump_01.tree_stump_01"));
			N->FinishSpawning(Was);
			Dress(N);
			Loans.Add({N,Wood,I,Was});Lent++;
			if (const int32 Felled=S->Cut.IndexOfByPredicate([&](const FVector& P){return UGenesisSave::SameTree(P,Was.GetLocation());});Felled>=0)
			{
				N->StayFelled(S->CutWhere.IsValidIndex(Felled)?S->CutWhere[Felled]:FVector::ZeroVector);
				if (!N->OwnStump()) N->SetActorEnableCollision(false);
			}
			else Scar(N);
		}
	}
	return Lent;
}
void UGenesisSession::Rooted(UInstancedStaticMeshComponent* T)
{
	if (!T||T->GetWorld()!=C->GetWorld()||!T->GetStaticMesh()) return;
	const FString Name1=T->GetStaticMesh()->GetName(),Path=T->GetStaticMesh()->GetPathName();
	auto Bushy=[&]{for (const TCHAR* Word:{TEXT("Tamarisk"),TEXT("Saxaul"),TEXT("Mulga"),TEXT("DwarfPalm")}) if (Name1.Contains(Word)) return true;return false;}; // no trunk to fell
	if (Name1.StartsWith(TEXT("SM_Fir_"))||((Name1.StartsWith(TEXT("GX_Pine"))||Name1.Contains(TEXT("Spruce"))||(Name1.StartsWith(TEXT("GX_Tree_"))&&!Bushy()))&&!WWYoung(Name1))) {Woods.AddUnique(T);return;}
	if (WWYoung(Path)||Path.Contains(TEXT("rock_moss"))) Thicket.AddUnique(T);
	if (T->GetOwner()&&T->GetOwner()->GetClass()->GetName().Contains(TEXT("InstancedFoliage"))&&!Path.Contains(TEXT("rock"))) Herbs.AddUnique(T); // painted, and neither a tree nor a stone
}
bool UGenesisSession::Built(const FVector& P,double Room) const
{
	for (int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++)
		if (FVector::DistSquaredXY(S->Units[I].Pos,P)<1600.*1600&&Bodies[I].Body.IsValid()&&Bodies[I].Body->GetComponentsBoundingBox(true).ExpandBy(FVector(Room,Room,60)).IsInsideOrOn(P)) return true;
	return false;
}
// The land comes in piece by piece as the player walks, and goes again behind him: each time its plants stood whole in the machines he had built there.
void UGenesisSession::Thin(UInstancedStaticMeshComponent* T)
{
	const bool bTree=Woods.Contains(T),bBrush=Herbs.Contains(T)||Thicket.Contains(T);
	if (!bTree&&!bBrush) return;
	auto Gone=[&](int32 I) {if (FTransform X;T->GetInstanceTransform(I,X,true)&&X.GetScale3D().GetAbsMax()>.005) {X.SetScale3D(FVector(.001));T->UpdateInstanceTransform(I,X,true,true,true);}};
	const FBox All=T->Bounds.GetBox();
	for (int32 N=0;N<S->Units.Num()&&N<Bodies.Num();N++)
	{
		const auto* Body1=Bodies[N].Body.Get();
		if (!Body1||All.ComputeSquaredDistanceToPoint(S->Units[N].Pos)>1600.*1600) continue;
		const FBox Under=Body1->GetComponentsBoundingBox(true).ExpandBy(FVector(12,12,30));
		if (!All.Intersect(Under)) continue;
		for (int32 I:T->GetInstancesOverlappingBox(Under,true)) if (FTransform X;!bTree||(T->GetInstanceTransform(I,X,true)&&Under.IsInsideXY(X.GetLocation()))) Gone(I); // a tree only when its trunk stands there
	}
	if (Herbs.Contains(T)&&!Thicket.Contains(T)) return;
	auto Round=[&](const FVector& At,double Reach) // the open places, as FindLodes and FindWild clear them
	{
		if (All.ComputeSquaredDistanceToPoint(At)>FMath::Square(Reach)) return;
		for (int32 I:T->GetInstancesOverlappingSphere(At,Reach,true)) if (FTransform X;T->GetInstanceTransform(I,X,true)&&FVector::Dist2D(X.GetLocation(),At)<=Reach) Gone(I);
	};
	for (const auto& L:Lodes) Round(L.Seat,280);
	for (const auto& B:S->Outer) Round(B.Pos,B.Radius+150);
	for (const auto& B:S->Places) if (B.Radius>0) Round(B.Pos,B.Radius+100);
	for (const auto& U:S->Units) if (U.Kind=="PlayerHouse") Round(HouseMiddle(U),HouseWide(U.Big));
	if (Thicket.Contains(T)) for (const FVector& P:S->Pruned) if (All.ComputeSquaredDistanceToPoint(P)<130.*130)
		for (int32 I:T->GetInstancesOverlappingSphere(P,130,true)) if (FTransform X;T->GetInstanceTransform(I,X,true)&&UGenesisSave::SameTree(X.GetLocation(),P)) Gone(I); // the axe has been here
}
void UGenesisSession::Tidy(FName K,AActor* Body1,bool bIsle)
{
	if (!Body1) return;
	const double Wider=K=="Campfire"||K=="Kiln"?70:12;
	Weed(Body1,Body1->GetComponentsBoundingBox(true).ExpandBy(FVector(Wider,Wider,30)),bIsle);
}
void UGenesisSession::Weed(AActor* Body1,const FBox& Under,bool bIsle)
{
	ALandscapeProxy::AddExclusionBox(Body1,Under); // the land's own grass; it comes back by itself when the thing is taken down
	if (bIsle) if (auto* Isle=AWWIsland::Of(C)) Isle->Mow(Under);
	for (int32 I=Items.Num()-1;I>=0;I--) if (const auto* A=Items[I].Model.Get();A&&A!=Body1&&Items[I].Kind!="Bag"&&Items[I].Id>0&&Under.IsInsideOrOn(A->GetActorLocation())) // a plant to be picked is a plant too
	{
		Items[I].Model->Destroy();Items.RemoveAt(I);Pickup=-1;
	}
	Unbend();
	for (const auto& Weak:Young) if (auto* A=Weak.Get();A&&Under.IsInsideXY(A->GetActorLocation())&&FMath::Abs(A->GetActorLocation().Z-Under.Min.Z)<300) {S->Pruned.Add(A->GetActorLocation());A->Destroy();}
	if (Herbs.IsEmpty()) return;
	for (const auto& Weak:Herbs) if (auto* Low=Weak.Get();Low&&Low->Bounds.GetBox().Intersect(Under))
		for (int32 I:Low->GetInstancesOverlappingBox(Under,true))
			if (FTransform At;Low->GetInstanceTransform(I,At,true)&&At.GetScale3D().GetAbsMax()>.005) {At.SetScale3D(FVector(.001));Low->UpdateInstanceTransform(I,At,true,true,true);}
}
void UGenesisSession::ClearWood(FVector At,double Reach) // open ground: for a bed or a camp
{
	for (const auto* List:{&Woods,&Thicket}) for (const auto& Weak:*List)
	{
		auto* Wood=Weak.Get();
		if (!Wood||!Close(Wood,At,Reach)) continue;
		for (int32 I:Wood->GetInstancesOverlappingSphere(At,Reach,true))
		{
			FTransform T;
			if (!Wood->GetInstanceTransform(I,T,true)||T.GetScale3D().GetAbsMax()<.005||FVector::Dist2D(T.GetLocation(),At)>Reach) continue;
			T.SetScale3D(FVector(.001));
			Wood->UpdateInstanceTransform(I,T,true,true,true);
		}
	}
}

void UGenesisSession::MakeWay()
{
	// Only what stands inside a thing: a tree the player has built beside stays.
	for (const auto& U:S->Units) if (U.Kind=="PlayerHouse") ClearWood(HouseMiddle(U),HouseWide(U.Big));
	else if (const auto* Look=U.Big&&Large(U.Kind)?Models.Find(Shown(U.Kind)):nullptr;Look&&*Look&&FMath::Abs((*Look)->GetBounds().BoxExtent.X-(*Look)->GetBounds().BoxExtent.Y)>60)
	{
		// A long one: circles along it, so that what grows at its sides stays.
		const auto Box=(*Look)->GetBounds();
		const FRotator Lies(0,U.Yaw,0);
		const bool bAlong=Box.BoxExtent.X>Box.BoxExtent.Y;
		const double Wide=bAlong?Box.BoxExtent.Y:Box.BoxExtent.X,Ends=FMath::Abs(Box.BoxExtent.X-Box.BoxExtent.Y);
		const int32 Steps=FMath::CeilToInt32(2*Ends/Wide);
		for (int32 I=0;I<=Steps;I++) {const double Off=-Ends+2*Ends*I/Steps;ClearWood(U.Pos+Lies.RotateVector(FVector(Box.Origin.X+(bAlong?Off:0),Box.Origin.Y+(bAlong?0:Off),0)),Wide*1.3);}
	}
	else ClearWood(U.Pos,U.Kind=="Container"||(U.Big&&(U.Kind=="Miner"||(Large(U.Kind)&&(!UGenesisSave::Relay(U.Kind)||U.Kind=="Booster"))))?270:S->Def(U.Kind)->Power!=0||U.Kind=="Chest"||U.Kind=="Base"||U.Kind=="Floor"||U.Kind=="Bed"||U.Kind=="Bench"||U.Kind=="Kiln"?120:40);
	for (int32 J=0;J<Lines.Num()&&J<S->Links.Num();J++)
		if (UGenesisSave::Laid(S->Links[J].Kind)) for (int32 I=0;I<Lines[J].Path.Num();I+=2) ClearWood(Lines[J].Path[I],60);
}
// A forester thins and plants again: it only needs a wood to stand in.
int32 UGenesisSession::Grove(FVector P) const
{
	bool bOther=false; // a planned one keeps its distance too
	EachPiece([&](const FGXUnit& U){bOther|=U.Kind=="Forester"&&FVector::Dist2D(U.Pos,P)<GroveReach;});
	if (bOther) return -1;
	int32 Firs=0;
	for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A) Firs+=A->Item=="Wood"&&!A->bSpent&&FVector::Dist2D(A->GetActorLocation(),P)<=GroveReach;
	for (const auto& Weak:Woods)
	{
		if (Firs>=GroveFirs) break;
		const auto* Wood=Weak.Get();
		if (Wood&&Close(Wood,P,GroveReach)) for (int32 I:Wood->GetInstancesOverlappingSphere(P,GroveReach,true))
		{
			FTransform T; // one lent out as a real tree is shrunk to nothing here, and was counted above
			Firs+=Wood->GetInstanceTransform(I,T,true)&&T.GetScale3D().GetAbsMax()>=.005&&FVector::Dist2D(T.GetLocation(),P)<=GroveReach;
		}
	}
	return Firs;
}
// ---- the four sides: what grows there is Tools/vale_wide.py's, and this is the same sum as its `shares`
float UGenesisSession::SideShare(FVector P,float (&Share)[4]) const
{
	const double X=P.X-ValeX,Y=P.Y-ValeY;
	double A=FMath::RadiansToDegrees(FMath::Atan2(Y,X))+14*FMath::Sin((P.X+2*P.Y)/3100);
	A=FMath::Fmod(A+720,360.)/90;
	const int32 I=int32(A)%4;
	const float F=FMath::SmoothStep(.3f,.7f,float(A-FMath::FloorToDouble(A)));
	for (int32 J=0;J<4;J++) Share[J]=(J==I?1-F:0)+(J==(I+1)%4?F:0);
	if (AWWIsland::Of(C)&&!AWWIsland::InVale(P)) {IsleShare(P,Share);return 1;}
	return Slot==GXVale?FMath::Clamp(float(FMath::Sqrt(X*X+Y*Y)-9000)/4000,0.f,1.f):0;
}
FString UGenesisSession::SideName(int32 I) const
{
	return I==0?GX("Daşlı çöl","Stony heath","Taşlı bozkır"):I==1?GX("Qoca meşə","Old wood","Yaşlı orman"):I==2?GX("Bataqlıq","The fen","Bataklık"):I==3?GX("Çəmən","The meadow","Çayır")
		:I==4?GX("Sahil","The shore","Kıyı"):I==5?GX("Quru torpaq","Dry land","Kurak topraklar"):I==6?GX("Dağ","The mountain","Dağ"):GX("Qarlıq","The snow","Karlı topraklar");
}
bool UGenesisSession::Prowl() const {return !bGetsReady&&!bDreams&&!S->bAway&&Night()&&Alive()&&!Title&&!bFilm&&Intro<=0&&!C->bSwim&&FVector::DistSquared2D(C->GetActorLocation(),Origin)>9000.*9000;}
// ---- what is painted on the land and yet stands in the way: a stone its own size. Young trees do not: they bend (Bend).
// What does not come up to the hip is pushed through, with a rustle (AWWCharacter::Greenery).
void UGenesisSession::Stand(FVector Here)
{
	UWorld* Land1=C->GetWorld();
	if (!Posts)
	{
		Posts=Land1->SpawnActor<AActor>();
		if (!Posts) return;
		auto* Foot=NewObject<USceneComponent>(Posts);
		Posts->SetRootComponent(Foot);Foot->RegisterComponent();
	}
	int32 Used=0;
	auto Set=[&](const UStaticMesh* M,const FTransform& T)
	{
		if (!M||Used>=200||T.GetScale3D().GetAbsMax()<.005) return;
		const FBoxSphereBounds B=M->GetBounds();
		const FVector Size=B.BoxExtent*T.GetScale3D().GetAbs();
		if (Size.Z*2<45) return;
		const float Stout=float(FMath::Min(Size.X,Size.Y))*.85f,Half=FMath::Max(Stout,float(Size.Z));
		const FVector At=T.TransformPosition(B.Origin);
		if (!Stems.IsValidIndex(Used))
		{
			auto* New=NewObject<UCapsuleComponent>(Posts);
			New->SetupAttachment(Posts->GetRootComponent());
			New->SetCollisionObjectType(ECC_Destructible); // a post like the trunks (AWWResourceNode): a falling tree passes it
			New->SetCollisionResponseToAllChannels(ECR_Ignore);
			New->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
			New->RegisterComponent();
			Stems.Add(New);
		}
		auto* P=Stems[Used++].Get();
		if (!P->GetComponentLocation().Equals(At,1)||P->GetCollisionEnabled()==ECollisionEnabled::NoCollision)
		{
			P->SetCapsuleSize(Stout,Half);
			P->SetWorldLocation(At);
			P->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		}
	};
	for (const auto& Weak:Thicket)
	{
		const auto* Painted=Weak.Get();
		if (!Painted||!Painted->GetStaticMesh()||!Close(Painted,Here,1500)||!Painted->GetStaticMesh()->GetPathName().Contains(TEXT("rock"))) continue; // the place first, as in Sprouts
		for (int32 I:Painted->GetInstancesOverlappingSphere(Here,1500,true)) if (FTransform T;Painted->GetInstanceTransform(I,T,true)) Set(Painted->GetStaticMesh(),T);
	}
	for (int32 I=Used;I<Stems.Num();I++) if (Stems[I]->GetCollisionEnabled()!=ECollisionEnabled::NoCollision) Stems[I]->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}
// A young tree gives way to whoever walks into it, and springs back behind them. The painted one is taken out and a loose one stands in for it
// until it is still again: the same shape at the same place, so that nobody sees the change.
void UGenesisSession::Bend(float Dt)
{
	const FVector Me=C->GetActorLocation()-FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	if ((BendClock+=Dt)>.1f)
	{
		BendClock=0;
		auto Take=[&](const UStaticMeshComponent* M,const FTransform& T,UInstancedStaticMeshComponent* Painted,int32 I,AStaticMeshActor* A)
		{
			if (!Posts||!M->GetStaticMesh()||!WWYoung(M->GetStaticMesh()->GetPathName())||T.GetScale3D().GetAbsMax()<.005) return;
			if (FVector::DistSquared2D(T.GetLocation(),Me)>130*130||FMath::Abs(T.GetLocation().Z-Me.Z)>150) return;
			if (A&&Bends.ContainsByPredicate([&](const FGXBend& X){return X.One==A;})) return;
			if (Bends.Num()>=24) // what still swings behind him makes way for the one before him
			{
				int32 Last=-1;double Most=130*130;
				for (int32 J=0;J<Bends.Num();J++) if (const double D=FVector::DistSquared2D(Bends[J].Was.GetLocation(),Me);!Bends[J].bHeld&&D>Most) {Most=D;Last=J;}
				if (Last<0) return;
				Unbend(Last);
			}
			auto* Loose=NewObject<UStaticMeshComponent>(Posts);
			Loose->SetStaticMesh(M->GetStaticMesh());
			for (int32 K=0;K<M->GetNumMaterials();K++) Loose->SetMaterial(K,M->GetMaterial(K));
			Loose->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Loose->SetupAttachment(Posts->GetRootComponent());
			Loose->RegisterComponent();
			Loose->SetWorldTransform(T);
			auto& X=Bends.AddDefaulted_GetRef();
			X.Model=Loose;X.From=Painted;X.Which=I;X.One=A;X.Was=T;X.High=FMath::Max(80.,M->GetStaticMesh()->GetBounds().BoxExtent.Z*2*T.GetScale3D().Z);
			if (A) A->GetStaticMeshComponent()->SetVisibility(false);
			else {FTransform Gone=T;Gone.SetScale3D(FVector(.001));Painted->UpdateInstanceTransform(I,Gone,true,true,true);}
		};
		if ((SprigsOld+=.1f)>1||FVector::DistSquared2D(Me,SprigsAt)>250*250)
		{
			SprigsOld=0;SprigsAt=Me;Sprigs.Reset();
			Sprouts(Thicket,Me,450,[&](UInstancedStaticMeshComponent* T,int32 I,const FTransform&){Sprigs.Add({T,I});}); // kept for a few steps
		}
		for (const auto& G:Sprigs) if (auto* Painted=G.From.Get()) if (FTransform T;Painted->GetInstanceTransform(G.Which,T,true)) Take(Painted,T,Painted,G.Which,nullptr);
		for (const auto& Weak:Young) if (auto* A=Weak.Get();A&&FVector::DistSquared2D(A->GetActorLocation(),Me)<130*130) Take(A->GetStaticMeshComponent(),A->GetActorTransform(),nullptr,-1,A);
	}
	const FVector2D Going(C->GetVelocity());
	for (int32 I=Bends.Num()-1;I>=0;I--)
	{
		auto& X=Bends[I];
		auto* Loose=X.Model.Get();
		if (!Loose||(!X.From.IsValid()&&!X.One.IsValid())) {if (Loose) Loose->DestroyComponent();Bends.RemoveAtSwap(I);continue;}
		const FVector2D D(X.Was.GetLocation()-Me);
		// It is met by its branches first. Asked for the bare stem, he walked through a crown as wide as himself and it did not stir.
		const FVector Crown=Loose->GetStaticMesh()?Loose->GetStaticMesh()->GetBounds().BoxExtent*X.Was.GetScale3D().GetAbs():FVector::ZeroVector;
		const double Off=D.Size(),Reach=FMath::Clamp(C->GetCapsuleComponent()->GetScaledCapsuleRadius()+.55*FMath::Min(Crown.X,Crown.Y),40.,80.);
		if (Off<Reach&&!X.bHeld)
		{
			// It goes ahead of the body and out to the side it stands on, and keeps to that way until the body is past.
			const FVector2D Step=Going.GetSafeNormal(),Side(-Step.Y,Step.X);
			X.bHeld=true;
			X.Way=(D.GetSafeNormal()*.5+Side*((D|Side)<0?-1.:1.)).GetSafeNormal();
			if (X.Way.IsZero()) X.Way=FVector2D(1,0);
			if (const auto* Set=C->Steps.Find("brush");Set&&Set->List.Num()&&Going.Size()>40) WWSay(C,Set->List[FMath::RandHelper(Set->List.Num())],X.Was.GetLocation()+FVector(0,0,90),EWWReach::Step,float(FMath::GetMappedRangeValueClamped(FVector2D(60,520),FVector2D(.3,.8),Going.Size())),FMath::FRandRange(.9f,1.1f));
		}
		if (Off>Reach+6) X.bHeld=false;
		if (X.bHeld)
		{
			// So far along its way, at the height of the chest, that the stem lies against the body.
			const double Along=D|X.Way,Out=FMath::Clamp(-Along+FMath::Sqrt(FMath::Max(0.,Along*Along+Reach*Reach-Off*Off)),0.,FMath::Max(72.,Reach));
			const FVector2D Next=FMath::Vector2DInterpTo(X.At,X.Way*Out,Dt,16);
			X.Speed=FMath::Lerp(X.Speed,(Next-X.At)/FMath::Max(Dt,.001f),.4);X.At=Next;
		}
		else
		{
			const double W=2*PI*1.9/FMath::Sqrt(X.High/100); // the taller, the slower it swings
			for (float Left=Dt;Left>0;Left-=.008f) {const double H=FMath::Min(Left,.008f);X.Speed+=(X.At*(-W*W)-X.Speed*(2*.11*W))*H;X.At+=X.Speed*H;}
		}
		const double Far=X.At.Size();
		const FVector Axis=FVector::CrossProduct(FVector::UpVector,FVector(X.At,0)).GetSafeNormal();
		Loose->SetWorldRotation(Far>.05?FQuat(Axis,FMath::Atan2(Far,110.))*X.Was.GetRotation():X.Was.GetRotation());
		if (!X.bHeld&&Off>170&&Far<.5&&X.Speed.Size()<2) Unbend(I);
	}
}
void UGenesisSession::Unbend(int32 I) // the painted one stands there again; -1: all of them
{
	for (int32 J=Bends.Num()-1;J>=0;J--)
	{
		if (I>=0&&I!=J) continue;
		if (auto* From=Bends[J].From.Get()) From->UpdateInstanceTransform(Bends[J].Which,Bends[J].Was,true,true,true);
		if (auto* A=Bends[J].One.Get()) A->GetStaticMeshComponent()->SetVisibility(true);
		if (auto* Loose=Bends[J].Model.Get()) Loose->DestroyComponent();
		Bends.RemoveAt(J);
	}
}
// A young tree is no thicker than a wrist: the axe takes it in one blow, whole, and it gives branches. Aimed with the crosshair.
// A young tree goes over along Way. It is number Which of the painted ones in From, or One, set down by itself.
void UGenesisSession::Topple(const UStaticMeshComponent* Look,const FTransform& Was,UInstancedStaticMeshComponent* From,int32 Which,AStaticMeshActor* One,FVector Way)
{
	if (Posts)
	{
		auto* Down=NewObject<UStaticMeshComponent>(Posts);
		Down->SetStaticMesh(Look->GetStaticMesh());
		for (int32 I=0;I<Look->GetNumMaterials();I++) Down->SetMaterial(I,Look->GetMaterial(I));
		Down->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Down->SetupAttachment(Posts->GetRootComponent());
		Down->RegisterComponent();
		Down->SetWorldTransform(Was);
		Topples.Add({Down,Was.GetRotation(),FVector::CrossProduct(FVector::UpVector,Way.GetSafeNormal2D()).GetSafeNormal()});
	}
	if (One) One->Destroy();
	else {FTransform Gone=Was;Gone.SetScale3D(FVector(.001));From->UpdateInstanceTransform(Which,Gone,true,true,true);}
	S->Pruned.Add(Was.GetLocation());
}
// A tree has come down from Butt to Top, so thick: the young ones under it break and are pressed aside. How many.
int32 UGenesisSession::Crush(FVector Butt,FVector Top,double Thick)
{
	Unbend();
	int32 Broke=0;
	const FVector Along=(Top-Butt).GetSafeNormal2D(),Mid=(Butt+Top)/2;
	const double Half=FVector::Dist(Butt,Top)/2,Reach=Thick+45;
	auto Try=[&](const UStaticMeshComponent* M,const FTransform& T,UInstancedStaticMeshComponent* Painted,int32 I,AStaticMeshActor* A)
	{
		if (Broke>=16||!M->GetStaticMesh()||!WWYoung(M->GetStaticMesh()->GetPathName())||T.GetScale3D().GetAbsMax()<.005) return;
		const FVector P=T.GetLocation(),On=FMath::ClosestPointOnSegment(FVector(P.X,P.Y,0),FVector(Butt.X,Butt.Y,0),FVector(Top.X,Top.Y,0));
		if (FVector::DistSquared2D(P,On)>Reach*Reach||FMath::Abs(P.Z-FMath::Lerp(Butt.Z,Top.Z,FVector::Dist2D(On,Butt)/FMath::Max(1.,FVector::Dist2D(Butt,Top))))>400) return;
		FVector Aside=(P-FVector(On.X,On.Y,P.Z)).GetSafeNormal2D();
		if (Aside.IsZero()) Aside=FVector(-Along.Y,Along.X,0);
		Topple(M,T,Painted,I,A,Aside+Along*.7);
		Broke++;
	};
	Sprouts(TArray<TWeakObjectPtr<UInstancedStaticMeshComponent>>(Thicket),Mid,Half+Reach,[&](UInstancedStaticMeshComponent* Painted,int32 I,const FTransform& T){Try(Painted,T,Painted,I,nullptr);});
	for (const auto& Weak:Young) if (auto* A=Weak.Get();A&&FVector::DistSquared2D(A->GetActorLocation(),Mid)<FMath::Square(Half+Reach)) Try(A->GetStaticMeshComponent(),A->GetActorTransform(),nullptr,-1,A);
	if (Broke) if (const auto Of=WWLoadSounds(TEXT("chop_branch"),3);!Of.IsEmpty()) for (int32 N=0;N<FMath::Min(Broke,3);N++) WWSay(C,Of[FMath::RandHelper(Of.Num())],Butt+(Top-Butt)*FMath::FRandRange(.2f,.9f),EWWReach::Tree,.8f,FMath::FRandRange(.8f,1.1f));
	return Broke;
}
bool UGenesisSession::Prune(FVector Eye,FVector Way,double Far)
{
	Unbend(); // the axe looks for the painted ones
	UInstancedStaticMeshComponent* From=nullptr;AStaticMeshActor* One=nullptr;
	const UStaticMeshComponent* Look=nullptr;
	int32 Which=-1;FTransform Was;double Best=Far;
	auto Try=[&](const UStaticMeshComponent* M,const FTransform& T,UInstancedStaticMeshComponent* Painted,int32 I,AStaticMeshActor* A)
	{
		const FString Path1=M->GetStaticMesh()?M->GetStaticMesh()->GetPathName():FString();
		if (!WWYoung(Path1)||T.GetScale3D().GetAbsMax()<.005) return;
		const double High=M->GetStaticMesh()->GetBounds().BoxExtent.Z*2*T.GetScale3D().Z;
		FVector OnRay,OnStem;
		FMath::SegmentDistToSegmentSafe(Eye,Eye+Way*Far,T.GetLocation(),T.GetLocation()+FVector(0,0,High*.85),OnRay,OnStem);
		const double Off=(OnRay-Eye).Size();
		if (FVector::DistSquared(OnRay,OnStem)>18.*18||Off>=Best) return;
		Best=Off;From=Painted;Which=I;One=A;Was=T;Look=M;
	};
	Sprouts(Thicket,Eye,Far+60,[&](UInstancedStaticMeshComponent* Painted,int32 I,const FTransform& T){Try(Painted,T,Painted,I,nullptr);});
	for (const auto& Weak:Young) if (auto* A=Weak.Get();A&&FVector::DistSquared2D(A->GetActorLocation(),Eye)<FMath::Square(Far+100)) Try(A->GetStaticMeshComponent(),A->GetActorTransform(),nullptr,-1,A);
	if (!Look) return false;
	FHitResult Before;FCollisionQueryParams Ask(NAME_None,false,C);
	if (C->GetWorld()->LineTraceSingleByChannel(Before,Eye,Eye+Way*Best,ECC_Visibility,Ask)) return false; // a trunk or a wall stands before it
	if (!FitsAll({{"Branch",2},{"Fiber",1}},"bag.full")) return true; // it stands
	Topple(Look,Was,From,Which,One,Way); // it goes over away from the blow
	Stow("Branch",2);Stow("Fiber",1);
	S->Did("Branch",2);S->Did("Fiber",1);
	Feedback(FString::Printf(TEXT("+2   %s      +1   %s"),*Name("Branch"),*Name("Fiber")));
	static const TCHAR* Heard[]={TEXT("chop_hit"),TEXT("chop_branch")};
	for (const TCHAR* Kind:Heard) if (const auto Of=WWLoadSounds(Kind,3);!Of.IsEmpty()) WWSay(C,Of[FMath::RandHelper(Of.Num())],Was.GetLocation()+FVector(0,0,60),EWWReach::Blow,.7f,FMath::FRandRange(1.15f,1.3f));
	return true;
}
const FVector* UGenesisSession::NearClay() const
{
	const FVector Me=C->GetActorLocation();
	const FVector* Near=nullptr;
	for (const FVector& P:ClayAt)
		if ((!Near||FVector::DistSquared2D(P,Me)<FVector::DistSquared2D(*Near,Me))&&(Items.ContainsByPredicate([&](const FGXPickup& I){return I.Kind=="Clay"&&I.Model.IsValid()&&FVector::DistSquared2D(I.Model->GetActorLocation(),P)<500.*500;})
			||ClayBanks.ContainsByPredicate([&](const TWeakObjectPtr<AWWResourceNode>& B){return B.IsValid()&&!B->bSpent&&FVector::DistSquared2D(B->GetActorLocation(),P)<2200.*2200;}))) Near=&P;
	return Near;
}
bool UGenesisSession::WantsBerries(FVector& At) const
{
	if (S->Food>=50) return false;
	for (FName K:{FName("Berry"),FName("Roast"),FName("FishRoast"),FName("DriedMeat"),FName("Burnt"),FName("FishBurnt"),FName("Meat"),FName("Fish")}) if (C->Inventory->CountOf(K)>0) return false;
	const FVector Me=C->GetActorLocation();
	double Least=1e18;
	for (const auto& I:Items)
		if (I.Kind=="Berry"&&I.Model.IsValid())
			if (const double Far=FVector::DistSquared2D(I.Model->GetActorLocation(),Me);Far<Least) {Least=Far;At=I.Model->GetActorLocation();}
	return Least<1e18;
}
// Clay lies where water has cut the ground open: in six places on the bank of the stream, and in the hollows. Enough for a kiln in each.
void UGenesisSession::FindClay()
{
	FRandomStream R(3301);
	ClayAt.Reset();ClayBanks.Reset();
	const auto* Brook=AWWStream::Of(C,Origin);
	TArray<FVector> Spots;
	double Across=0;
	if (Brook&&Brook->Path.Num()>60)
	{
		int32 Near=0;
		for (int32 I=0;I<Brook->Path.Num();I++) if (FVector::DistSquared2D(FVector(Brook->Path[I]),Origin)<FVector::DistSquared2D(FVector(Brook->Path[Near]),Origin)) Near=I;
		for (int32 Step:{0,60,-70,150,-170,300}) // half a metre a step: the first is where the stream is nearest to the camp
		{
			const int32 I=Near+Step;
			if (!Brook->Path.IsValidIndex(I)||!Brook->Path.IsValidIndex(I+1)) continue;
			const FVector P(Brook->Path[I]),Down=(FVector(Brook->Path[I+1])-P).GetSafeNormal2D();
			FVector Side(-Down.Y,Down.X,0);
			if (((Origin-P)|Side)<0) Side=-Side; // the bank on the camp's side
			Spots.Add(P+Side*(Brook->Path[I].W+Brook->Bank(I,P+Side*100)*.6));
		}
	}
	const int32 ByWater=Spots.Num();
	for (const auto& M:Mud) if (Spots.Num()<8) Spots.Add(FVector(M)+FRotator(0,R.FRandRange(0.f,360.f),0).Vector()*M.W*.8);
	for (int32 N=0;N<Spots.Num();N++)
	{
		const FVector Bed=Land(Spots[N]);
		if (Bed.Z<-1000000||DepositAt(Bed)) continue;
		ClayAt.Add(Bed);
		if (Model("OutcropClay")) // the bank as it was dug: one with its cut face to the water, a smaller one beside it
		{
			const FVector Out=Brook&&N<ByWater?FVector(Brook->Path[Brook->Near(Bed,Across)])-Bed:FRotator(0,R.FRandRange(0.f,360.f),0).Vector();
			const float Turn=float(Out.Rotation().Yaw);
			// Both places are measured before either stands: the second one was laid on the first and hung in the air.
			TArray<FTransform> Lies;
			for (int32 I=0;I<2;I++)
				if (const FVector P=Land(Bed-FRotator(0,Turn+(I?70:0),0).Vector()*(I?190:70));P.Z>-1000000) Lies.Add(LieOf(P,Turn+(I?-35:0),I?.7f:1.f,155,I?14:6));
			for (const FTransform& At:Lies) SoftBank("Clay",At);
		}
		else // lumps as big as a sack, trodden flat and half under the ground
		for (int32 I=0;I<7;I++)
		{
			const float Size=R.FRandRange(4.5f,8.f),Heading=R.FRandRange(0.f,360.f);
			const FVector P=Land(Bed+FRotator(0,51.f*I+R.FRandRange(-15.f,15.f),0).Vector()*(I?R.FRandRange(60.f,190.f):0.f));
			if (P.Z<-1000000) continue;
			auto* A=Spawn("Clay",P-FVector(0,0,2.2f*Size),Heading);
			A->SetActorScale3D(FVector(Size,Size*R.FRandRange(.7f,1.f),Size*.55f));
			A->SetActorEnableCollision(false);
		}
		for (int32 I=0;I<4;I++)
		{
			const int32 Id=GXClayId+N*4+I;
			const float Heading=R.FRandRange(0.f,360.f);
			const FVector P=Land(Bed+FRotator(0,90.f*I+R.FRandRange(-30.f,30.f),0).Vector()*R.FRandRange(70.f,230.f));
			if (P.Z>-1000000&&!S->Collected.Contains(Id)) AddPickup("Clay",P+FVector(0,0,3),3,Id,Heading);
		}
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS clay: %d banks, the nearest %.0f m from the camp"),ClayAt.Num(),ClayAt.IsEmpty()?-1.:FVector::Dist2D(ClayAt[0],Origin)/100);
}

// The vale's brook was dug after its wood had been painted, and what stood on its banks hung over them: ferns a metre up, a fir, three boulders. Each
// goes down onto its own ground once, before anybody sees it. Measured like GroundTest measures: on the land, or on the bed laid over it.
void UGenesisSession::SitDown()
{
	auto* Isle=AWWIsland::Of(C);
	if (Slot!=GXVale||!Isle) return;
	const double Begun=FPlatformTime::Seconds();
	int32 Asked=0,Sunk=0;double Most=0;
	for (const auto& Weak:AWWStream::All(C))
	{
		const auto* Brook=Weak.Get();
		if (!Brook||Brook->Path.IsEmpty()||FMath::Abs(Brook->Path[0].X)>40000||FMath::Abs(Brook->Path[0].Y)>40000) continue; // the vale's own: the rivers of the island were there before their plants
		FBox2D Strip(ForceInit);
		for (const FVector4& Q:Brook->Path) Strip+=FVector2D(Q.X,Q.Y);
		Strip=Strip.ExpandBy(900);
		TArray<UStaticMeshComponent*> Beds;
		TInlineComponentArray<UStaticMeshComponent*> Sheets1;
		Brook->GetComponents(Sheets1);
		for (auto* One:Sheets1) if (One->ComponentHasTag("StreamBed")) Beds.Add(One);
		auto Under=[&](FVector P)
		{
			double Z=P.Z;
			if (!Isle->Ground(P.X,P.Y,Z)) return P.Z;
			for (auto* One:Beds) if (const FBox Of=One->Bounds.GetBox();P.X>Of.Min.X&&P.X<Of.Max.X&&P.Y>Of.Min.Y&&P.Y<Of.Max.Y)
				if (FHitResult Hit;One->LineTraceComponent(Hit,FVector(P.X,P.Y,Of.Max.Z+100),FVector(P.X,P.Y,Of.Min.Z-100),FCollisionQueryParams(NAME_None,true))) Z=FMath::Max(Z,double(Hit.ImpactPoint.Z));
			return Z;
		};
		// How far the lowest of five places of its foot is over the ground. A trunk stands on its own origin, its branches may hang lower.
		auto Hangs1=[&](const UStaticMesh* Look,const FTransform& At)
		{
			const FBox Box=Look->GetBoundingBox();
			const FVector Mid=Box.GetCenter(),Half1=Box.GetExtent();
			const FString Its=Look->GetName();
			if (!Its.Contains(TEXT("Rock"))&&!Its.Contains(TEXT("Stone"))&&Half1.Z>75&&Box.Min.Z>-Half1.Z*.5) return At.GetLocation().Z-Under(At.GetLocation())+12*FMath::Min(At.GetScale3D().Z,2.);
			double Least=1e9;
			for (const FVector2D& Rim:{FVector2D(0,0),FVector2D(1,0),FVector2D(-1,0),FVector2D(0,1),FVector2D(0,-1)})
			{
				const FVector P=At.TransformPosition(FVector(Mid.X+Rim.X*Half1.X*.5,Mid.Y+Rim.Y*Half1.Y*.5,Box.Min.Z));
				Least=FMath::Min(Least,P.Z-Under(P));
				if (Least<8) break;
			}
			return Least;
		};
		auto Beside=[&](const FVector& P) {return Strip.IsInside(FVector2D(P))&&Brook->By(P,700);};
		for (TObjectIterator<UInstancedStaticMeshComponent> T;T;++T)
		{
			const UStaticMesh* Look=T->GetStaticMesh();
			if (T->GetWorld()!=C->GetWorld()||!Look||!T->IsRegistered()||!T->GetOwner()||!T->GetOwner()->GetClass()->GetName().Contains(TEXT("InstancedFoliage"))) continue;
			for (int32 I=0;I<T->GetInstanceCount();I++)
			{
				FTransform At;
				if (!T->GetInstanceTransform(I,At,true)||At.GetScale3D().GetAbsMax()<.005||!Beside(At.GetLocation())) continue;
				Asked++;
				const double Off=Hangs1(Look,At);
				if (Off<8||Off>200) continue; // more than that is no plant on a bank
				At.AddToTranslation(FVector(0,0,-Off));
				T->UpdateInstanceTransform(I,At,true,true,true);
				Sunk++;Most=FMath::Max(Most,Off);
			}
		}
		for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A)
		{
			auto* M=A->GetStaticMeshComponent();
			const UStaticMesh* Look=M?M->GetStaticMesh():nullptr;
			if (!Look||A->IsHidden()||!Beside(A->GetActorLocation())) continue;
			const FString Path1=Look->GetPathName();
			if (!Path1.Contains(TEXT("fern"))&&!Path1.Contains(TEXT("Branch_"))&&!Path1.Contains(TEXT("rock_moss"))&&!Path1.Contains(TEXT("sapling"))&&!Path1.Contains(TEXT("dead_tree"))&&!Look->FindSocket("Trunk")) continue; // what grew or fell there, nothing anybody built
			Asked++;
			const double Off=Hangs1(Look,A->GetActorTransform());
			if (Off<8||Off>200) continue;
			M->SetMobility(EComponentMobility::Movable);
			A->SetActorLocation(A->GetActorLocation()-FVector(0,0,Off));
			Sunk++;Most=FMath::Max(Most,Off);
		}
	}
	// The wet stones of the island's rivers were laid at the height of the water, and where that is deep they swam in it. A heap goes down as one,
	// as far as most of it has under it: what lies nearer to the bank is then stuck in it.
	int32 Heaps=0;double Down1=0;
	for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A)
	{
		auto* M=A->GetStaticMeshComponent();
		const UStaticMesh* Look=M?M->GetStaticMesh():nullptr;
		if (!Look||!Look->GetName().Contains(TEXT("WetStones"))) continue;
		const FBox Box=Look->GetBoundingBox();
		const FVector Mid=Box.GetCenter(),Half1=Box.GetExtent();
		TArray<double> Gaps;
		for (int32 I=-1;I<2;I++) for (int32 J=-1;J<2;J++)
		{
			const FVector P=A->GetActorTransform().TransformPosition(FVector(Mid.X+I*Half1.X*.55,Mid.Y+J*Half1.Y*.65,Box.Min.Z));
			double Z=P.Z;
			if (Isle->Ground(P.X,P.Y,Z)) Gaps.Add(P.Z-Z);
		}
		if (Gaps.Num()<9) continue;
		Gaps.Sort();
		const double Off=Gaps[5]+3;
		if (Off<4||Off>150) continue;
		M->SetMobility(EComponentMobility::Movable);
		A->SetActorLocation(A->GetActorLocation()-FVector(0,0,Off));
		Heaps++;Down1=FMath::Max(Down1,Off);
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS rivers: %d heaps of wet stones set down on the bed, the deepest by %.0f cm"),Heaps,Down1);
	UE_LOG(LogTemp,Display,TEXT("GENESIS brook: %d of %d plants and stones on its banks set down, the highest by %.0f cm, in %.0f ms"),Sunk,Asked,Most,(FPlatformTime::Seconds()-Begun)*1000);
}

// ---- what is found far out: once, kept in the save, like the beds near by
void UGenesisSession::FindWild()
{
	if (Slot!=GXVale) return;
	for (TObjectIterator<UInstancedStaticMeshComponent> T;T;++T) Rooted(*T);
	bRooted=true;
	for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A)
		if (const UStaticMesh* M=A->GetStaticMeshComponent()->GetStaticMesh();M&&WWYoung(M->GetPathName())) Young.Add(*A);
	for (const FVector& P:S->Pruned) // the axe has been here
	{
		Sprouts(Thicket,P,130,[&](UInstancedStaticMeshComponent* Painted,int32 I,const FTransform& T)
		{
			if (!UGenesisSave::SameTree(T.GetLocation(),P)) return;
			FTransform Gone=T;Gone.SetScale3D(FVector(.001));Painted->UpdateInstanceTransform(I,Gone,true,true,true);
		});
		for (const auto& Weak:Young) if (auto* A=Weak.Get();A&&A->GetActorLocation().Equals(P,2)) A->Destroy();
	}
	auto Free=[&](FVector P,double Room)
	{
		const auto* Brook=AWWStream::Of(C,P);
		return !(Brook&&Brook->By(P,Room+400))&&!Deposits.ContainsByPredicate([&](const FGXDeposit& D){return FVector::Dist2D(D.Pos,P)<D.Radius+Room+600;})
			&&!S->Outer.ContainsByPredicate([&](const FGXBed& B){return FVector::Dist2D(B.Pos,P)<B.Radius+Room+600;})
			&&!S->Places.ContainsByPredicate([&](const FGXBed& B){return FVector::Dist2D(B.Pos,P)<B.Radius+Room+600;})
			&&!S->Units.ContainsByPredicate([&](const FGXUnit& U){return FVector::Dist2D(U.Pos,P)<Room+600;});
	};
	auto Edge1=[](FVector P){return FMath::Max(FMath::Abs(P.X-ValeX),FMath::Abs(P.Y-ValeY));};
	if (S->Outer.IsEmpty())
	{
		FRandomStream R(7411);
		for (FName Item:{FName("IronOre"),FName("CopperOre"),FName("Coal"),FName("Stone")})
		{
			FGXBed Best;int32 Most=5;
			constexpr double Wide=1800;
			for (int32 Try=0;Try<400&&Most<19;Try++)
			{
				const FVector Flat(ValeX+R.FRandRange(-ValeHalf+2400,ValeHalf-2400),ValeY+R.FRandRange(-ValeHalf+2400,ValeHalf-2400),Origin.Z);
				if (Edge1(Flat)<ValeNear+Wide+1500||!Free(Flat,Wide)) continue;
				const FVector P=Land(Flat);
				if (P.Z<-1000000) continue;
				int32 Room=Level(P,0,"Miner",13);
				for (int32 I=0;I<18;I++) Room+=Level(Land(P+FRotator(0,20*I,0).Vector()*Wide*(I%3==0?.25:I%3==1?.5:.75)),0,"Miner",13);
				if (Room>Most) {Most=Room;Best.Item=Item;Best.Pos=P;Best.Radius=Wide;}
			}
			if (Best.Radius>0) S->Outer.Add(Best);
			else UE_LOG(LogTemp,Warning,TEXT("GENESIS no level place far out for a bed of %s"),*Item.ToString());
		}
	}
	if (const int32 Known=S->Places.Num();Known<8) // four in saves from 0.5
	{
		FRandomStream R(9127+Known*77);
		for (int32 N=Known;N<8;N++) // one to each side of the first wood, and one to each corner
		{
			FGXBed Best;double Least=1e9;
			for (int32 Try=0;Try<260;Try++)
			{
				const FVector Flat=FVector(ValeX,ValeY,Origin.Z)+FRotator(0,90*(N%4)+(N<4?20:55)+R.FRandRange(-36.f,36.f)*(N<4?1:.6f),0).Vector()*R.FRandRange(N<4?13500.f:20000.f,N<4?23500.f:32000.f);
				if (Edge1(Flat)>ValeHalf-1200||!Free(Flat,700)) continue;
				const FVector P=Land(Flat);
				if (P.Z<-1000000) continue;
				double Lo=P.Z,Hi=P.Z;
				for (int32 I=0;I<8;I++) {const double Z=Land(P+FRotator(0,45*I,0).Vector()*(I%2?260:520)).Z;Lo=FMath::Min(Lo,Z);Hi=FMath::Max(Hi,Z);}
				if (Hi-Lo<Least) {Least=Hi-Lo;Best.Pos=P;Best.Radius=700;}
			}
			S->Places.Add(Best); // its number is its note: one that found no ground keeps its line, empty
			if (Best.Radius<=0) UE_LOG(LogTemp,Warning,TEXT("GENESIS no ground for place %d"),N);
		}
	}
	for (const auto& B:S->Outer)
	{
		Deposits.Add({B.Item,B.Pos,B.Radius,2});
		ClearWood(B.Pos,B.Radius+150);
		UE_LOG(LogTemp,Display,TEXT("GENESIS rich bed of %s at %s"),*B.Item.ToString(),*B.Pos.ToCompactString());
		FRandomStream R(int32(B.Pos.X));
		const FName Look(*(TEXT("Outcrop")+B.Item.ToString()));
		for (int32 I=0;I<16;I++)
		{
			const float Size=R.FRandRange(.9f,1.9f),Heading=R.FRandRange(0.f,360.f);
			const FVector P=Land(B.Pos+FRotator(0,22.5f*I+R.FRandRange(-8.f,8.f),0).Vector()*B.Radius*R.FRandRange(.96f,1.12f));
			if (P.Z<-1000000) continue;
			auto* Big=Spawn(Look,P-FVector(0,0,14*Size+Dip(P,85*Size)),Heading);
			Big->SetActorScale3D(FVector(Size));
			Big->Tags.Add("Rich"); // a rim like the others, once the lodes are laid (HandStones)
		}
	}
	if (FParse::Param(FCommandLine::Get(),TEXT("gxplaces"))) // dev: every place a save keeps, for Tools/vale_stream.py to go round
	{
		FString Out;
		for (const auto* List:{&S->Beds,&S->Outer,&S->Places}) for (const auto& B:*List) if (B.Radius>0) Out+=FString::Printf(TEXT("%s[%.0f,%.0f,%.0f]"),Out.IsEmpty()?TEXT(""):TEXT(","),B.Pos.X,B.Pos.Y,B.Radius);
		for (const auto& D:Deposits) Out+=FString::Printf(TEXT("%s[%.0f,%.0f,%.0f]"),Out.IsEmpty()?TEXT(""):TEXT(","),D.Pos.X,D.Pos.Y,D.Radius);
		FFileHelper::SaveStringToFile(TEXT("[")+Out+TEXT("]"),*(FPaths::ProjectSavedDir()/TEXT("vale_places.json")));
	}
}
void UGenesisSession::SeedWild()
{
	if (Slot!=GXVale) return;
	for (int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++) Tidy(S->Units[I].Kind,Bodies[I].Body.Get(),false); // the island's own plants know the units (Taken)
	FRandomStream R(2087);
	for (int32 I=0;I<Herd();I++) SpawnBeast(R,2500);
	UE_LOG(LogTemp,Display,TEXT("GENESIS wild: %d kinds of far firs, %d rich beds, %d places, %d animals"),Woods.Num(),S->Outer.Num(),S->Places.Num(),Beasts.Num());
}

// The vale was a wood of firs alone. Between them stand others now, by the side of the vale as on the island: single broad trees and birches near the
// camp, a mixed wood, willows in the fen, fruit trees in the meadow. Where each stands hangs on its square alone, so that a felled one stays felled.
void UGenesisSession::ValeTrees()
{
	auto* Isle=AWWIsland::Of(C);
	if (!Isle||FParse::Param(FCommandLine::Get(),TEXT("gxoldvale"))) return; // dev: to see what they cost
	static const TArray<TArray<const TCHAR*>> Sorts={
		{TEXT("Birch"),TEXT("BirchAutumn"),TEXT("Larch"),TEXT("LarchAutumn"),TEXT("Rowan"),TEXT("Juniper"),TEXT("BlackPine")},
		{TEXT("Oak"),TEXT("OakAutumn"),TEXT("Beech"),TEXT("BeechAutumn"),TEXT("Hornbeam"),TEXT("Linden"),TEXT("Maple"),TEXT("MapleAutumn"),TEXT("Yew"),TEXT("Ivied")},
		{TEXT("Alder"),TEXT("Willow"),TEXT("WeepingWillow"),TEXT("Aspen"),TEXT("AspenAutumn"),TEXT("BareOld")},
		{TEXT("Apple"),TEXT("CherryBloom"),TEXT("Walnut"),TEXT("Ash"),TEXT("MapleRed"),TEXT("Poplar"),TEXT("Hawthorn"),TEXT("Magnolia")},
		{TEXT("Birch"),TEXT("BirchAutumn"),TEXT("Oak"),TEXT("Maple"),TEXT("MapleAutumn"),TEXT("Rowan"),TEXT("Aspen")}};
	TArray<FVector> Stand1; // what stands there already, as X, Y and room
	for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A) if (A->Item=="Wood") Stand1.Add(A->GetActorLocation());
	for (const auto& Weak:Woods) if (const auto* T=Weak.Get();T&&Close(T,FVector(ValeX,ValeY,0),ValeHalf)) for (int32 I=0;I<T->GetInstanceCount();I++)
		if (FTransform X;T->GetInstanceTransform(I,X,true)&&X.GetScale3D().GetAbsMax()>.005&&AWWIsland::InVale(X.GetLocation())) Stand1.Add(X.GetLocation());
	TMap<FIntPoint,TArray<FVector>> Near1;
	auto Square=[](FVector P){return FIntPoint(FMath::FloorToInt32(P.X/500),FMath::FloorToInt32(P.Y/500));};
	for (const FVector& P:Stand1) Near1.FindOrAdd(Square(P)).Add(P);
	auto Room=[&](FVector P,double Wide)
	{
		const FIntPoint Q=Square(P);
		for (int32 Y=-1;Y<2;Y++) for (int32 X=-1;X<2;X++) if (const auto* L=Near1.Find(Q+FIntPoint(X,Y))) for (const FVector& O:*L) if (FVector::DistSquared2D(O,P)<Wide*Wide) return false;
		return true;
	};
	auto Clear=[&](FVector P)
	{
		const auto* Brook=AWWStream::Of(C,P);
		return !(Brook&&Brook->By(P,420))&&!InWater(P)&&!Deposits.ContainsByPredicate([&](const FGXDeposit& D){return FVector::Dist2D(D.Pos,P)<D.Radius+450;})
			&&!S->Places.ContainsByPredicate([&](const FGXBed& B){return B.Radius>0&&FVector::Dist2D(B.Pos,P)<B.Radius+350;})&&!S->Units.ContainsByPredicate([&](const FGXUnit& U){return FVector::Dist2D(U.Pos,P)<700;})
			&&!(Marks[0].Equals(P,900)||Marks[1].Equals(P,900)||Marks[2].Equals(P,900)||Marks[3].Equals(P,900));
	};
	constexpr double Wide=1350;
	const int32 Most=FMath::FloorToInt32((ValeHalf-500)/Wide);
	TMap<FString,TArray<FTransform>> Sets;
	int32 All=0;
	for (int32 Y=-Most;Y<Most;Y++) for (int32 X=-Most;X<Most;X++)
	{
		FRandomStream R(90001+(X+100)*611+(Y+100));
		const FVector Flat(ValeX+(X+R.FRandRange(.1f,.9f))*Wide,ValeY+(Y+R.FRandRange(.1f,.9f))*Wide,Origin.Z);
		const float Lot=R.FRand(),Pick=R.FRand(),Size=R.FRandRange(.72f,1.12f),Turn=R.FRandRange(0.f,360.f);
		const double Off=FVector::Dist2D(Flat,Origin);
		if (Off<2600) continue;
		float Share[4];
		const float Out=SideShare(Flat,Share);
		int32 Side=4;
		if (Out>.35f) for (int32 I=Side=0;I<4;I++) if (Share[I]>Share[Side]) Side=I;
		static const float Often[]={.17f,.34f,.24f,.2f,.2f};
		if (Lot>Often[Side]||!Clear(Flat)||!Room(Flat,430)) continue;
		const FVector P=Land(Flat);
		if (P.Z<-1000000||InWater(P)) continue;
		double Tip=0; // how much the land falls or rises a step away
		for (const FVector& Step:{FVector(130,0,0),FVector(-130,0,0),FVector(0,130,0)}) Tip=FMath::Max(Tip,FMath::Abs(Land(P+Step).Z-P.Z));
		if (Tip>62) continue; // and not on a boulder
		Sets.FindOrAdd(Sorts[Side][FMath::Min(Sorts[Side].Num()-1,int32(Pick*Sorts[Side].Num()))]).Add(FTransform(FRotator(R.FRandRange(-2.f,2.f),Turn,R.FRandRange(-2.f,2.f)),P-FVector(0,0,14+Tip*.45),FVector(Size)));
		Near1.FindOrAdd(Square(P)).Add(P);
		All++;
	}
	for (const auto& Set:Sets)
	{
		const FString Name1=TEXT("GX_Tree_")+Set.Key;
		if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/%s/StaticMeshes/%s.%s"),*Name1,*Name1,*Name1),nullptr,LOAD_NoWarn|LOAD_Quiet)) if (auto* T=Isle->Sow(Mesh,Set.Value)) Woods.Add(T);
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS vale: %d trees of %d looks among the %d that stood there"),All,Sets.Num(),Stand1.Num());
}

// Moss, needles, patches and young firs on the ground between them (the rows marked Vale in WWIsland.cpp).
bool UGenesisSession::ValeFloor()
{
	const FWWStep Step1(TEXT("the vale's floor"));
	auto* Isle=AWWIsland::Of(C);
	if (!Isle||Slot!=GXVale||FParse::Param(FCommandLine::Get(),TEXT("gxoldvale"))) return true;
	Isle->SideOf=[this](FVector P,float Draw)
	{
		float Share[4];
		const float Out=SideShare(P,Share);
		if (Draw>=Out) return EWWBiome::Vale;
		static const EWWBiome Sides[]={EWWBiome::Mountain,EWWBiome::OldWood,EWWBiome::Fen,EWWBiome::Meadow};
		float Left=Draw/Out;
		for (int32 I=0;I<4;I++) if ((Left-=Share[I])<0) return Sides[I];
		return EWWBiome::Vale;
	};
	return Isle->Settle(C->GetActorLocation(),.025); // the rest in the next frame
}

// ---- the crew's places
void UGenesisSession::Camps()
{
	struct FBit{const TCHAR* What;FVector At;FRotator Turn;float Size;}; // What: a model of ours, or /folder/mesh of the props
	static const TArray<TArray<FBit>> Sets={
		{ // where the last seven slept
			{TEXT("Campfire"),{0,0,0},{0,20,0},1}, // long dead: her tape says "by this fire"
			{TEXT("/dead_tree_trunk/dead_tree_trunk"),{-300,-60,0},{0,80,0},.8f},{TEXT("/wooden_crate_02/wooden_crate_02"),{-170,-250,0},{0,33,0},1},{TEXT("/Lantern_01/Lantern_01"),{-90,-290,0},{0,0,0},1}},
		{ // the first turbine, blown over
			{TEXT("Windmill"),{420,0,60},{-86,24,0},1},{TEXT("/metal_toolbox/metal_toolbox"),{-60,-210,0},{0,60,0},1},{TEXT("/power_box_01/power_box_01"),{-190,150,0},{0,-30,0},1},
			{TEXT("Pole"),{-330,-60,-25},{9,0,14},1},{TEXT("/wooden_crate_02/wooden_crate_02"),{60,-300,0},{0,12,0},1}},
		{ // the filter house, or what stands of it
			{TEXT("Base"),{0,0,24},{0,0,0},1},{TEXT("Base"),{300,0,24},{0,0,0},1},{TEXT("Wall"),{450,0,24},{0,0,0},1},{TEXT("Window"),{0,150,24},{0,90,0},1},{TEXT("Wall"),{300,150,24},{0,90,0},1},
			{TEXT("Roof"),{420,-330,40},{0,18,38},1},{TEXT("/portable_generator/portable_generator"),{330,60,24},{0,200,0},1},{TEXT("/metal_toolbox/metal_toolbox"),{40,-60,24},{0,15,0},1}},
		{ // the listening post
			{TEXT("Tower"),{260,120,-30},{0,30,4},1},{TEXT("/power_box_01/power_box_01"),{150,-140,0},{0,75,0},1},{TEXT("/portable_generator/portable_generator"),{-240,150,0},{0,40,0},1},
			{TEXT("/wooden_crate_02/wooden_crate_02"),{-160,-230,0},{0,-20,0},1},{TEXT("/dead_tree_trunk/dead_tree_trunk"),{-60,300,0},{0,5,0},.7f}},
		{ // the tower that was never finished
			{TEXT("Base"),{260,120,24},{0,0,0},1},{TEXT("Stairs"),{260,120,24},{0,0,0},1},{TEXT("Tower"),{520,-260,30},{-84,60,0},.8f},
			{TEXT("/metal_toolbox/metal_toolbox"),{-160,-230,0},{0,20,0},1},{TEXT("/wooden_crate_02/wooden_crate_02"),{40,330,0},{0,65,0},1}},
		{ // the mine that took a man
			{TEXT("Miner"),{270,90,-46},{14,30,17},1},{TEXT("OutcropIronOre"),{420,220,-20},{0,0,0},1.5f},{TEXT("OutcropIronOre"),{180,300,-16},{0,120,0},1.2f},{TEXT("OutcropStone"),{60,240,-16},{0,60,0},1.3f},
			{TEXT("/Lantern_01/Lantern_01"),{120,-40,0},{0,0,84},1},{TEXT("/wooden_crate_02/wooden_crate_02"),{-230,60,0},{0,28,0},1}},
		{ // the still in the wood
			{TEXT("Refinery"),{280,60,-22},{5,20,-9},1},{TEXT("Fuel"),{60,250,0},{0,0,0},3},{TEXT("Oil"),{-20,300,8},{88,40,0},3},{TEXT("Oil"),{120,320,0},{0,90,0},3},
			{TEXT("/portable_generator/portable_generator"),{-240,90,0},{0,130,0},1},{TEXT("/dead_tree_trunk/dead_tree_trunk"),{-120,-330,0},{0,30,0},.7f}},
		{ // the room where the first core was taught
			{TEXT("Base"),{0,0,24},{0,0,0},1},{TEXT("Base"),{300,0,24},{0,0,0},1},{TEXT("Server"),{320,30,24},{0,90,0},1},{TEXT("Wall"),{450,0,24},{0,0,0},1},{TEXT("Wall"),{300,150,24},{0,90,0},1},
			{TEXT("Window"),{0,150,24},{0,90,0},1},{TEXT("/power_box_01/power_box_01"),{180,90,24},{0,180,0},1},{TEXT("Computer"),{60,60,24},{0,30,0},1}}};
	for (int32 N=0;N<S->Places.Num()&&N<Sets.Num();N++)
	{
		const auto& Site=S->Places[N];
		if (Site.Radius<=0) continue;
		ClearWood(Site.Pos,Site.Radius+100);
		auto Put=[&](const TCHAR* What,FVector At,FRotator Turn,float Size)
		{
			const FVector Foot=Land(Site.Pos+FVector(At.X,At.Y,0));
			if (Foot.Z<-1000000) return (AStaticMeshActor*)nullptr;
			const bool Own=*What!='/';
			auto* A=Spawn(Own?FName(What):FName("Cube"),Foot+FVector(0,0,At.Z),0);
			FString Folder,Mesh;
			if (!Own&&FString(What+1).Split(TEXT("/"),&Folder,&Mesh)) A->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Props/%s/StaticMeshes/%s.%s"),*Folder,*Mesh,*Mesh)));
			A->SetActorRotation(Turn);A->SetActorScale3D(FVector(Size));
			A->Tags={"Place",FName(*FString::FromInt(N))};
			return A;
		};
		for (const auto& Bit:Sets[N]) if (auto* A=Put(Bit.What,Bit.At,Bit.Turn,Bit.Size);A&&FString(Bit.What)==TEXT("Campfire")) DeadFire(A);
		// The recorder, on its crate, and a lamp that still blinks: at night it is seen from far.
		auto* Crate=Put(TEXT("/old_military_crate/old_military_crate"),FVector(-20,-120,0),FRotator(0,40,0),1);
		if (!Crate) continue;
		const FBox Top=Crate->GetStaticMeshComponent()->Bounds.GetBox();
		if (auto* Set=Put(TEXT("/vintage_spacecraft_instrument/vintage_spacecraft_instrument"),FVector(-20,-120,0),FRotator(0,40,0),1))
		{
			const FBox Own=Set->GetStaticMeshComponent()->Bounds.GetBox();
			const FVector Mid=Top.GetCenter()-Own.GetCenter();
			Set->AddActorWorldOffset(FVector(Mid.X,Mid.Y,Top.Max.Z-Own.Min.Z));
			auto* L=NewObject<UPointLightComponent>(Set);
			L->SetMobility(EComponentMobility::Movable);
			L->SetupAttachment(Set->GetRootComponent());
			L->SetRelativeLocation(FVector(0,0,60));
			L->SetIntensityUnits(ELightUnits::Candelas);L->SetIntensity(S->Found.Contains(N)?0:9);
			L->SetAttenuationRadius(1400);L->SetLightColor(FLinearColor(1,.32f,.06f));L->SetCastShadows(false);
			L->ComponentTags.Add("Signal");
			L->RegisterComponent();
			Set->Tags.Add("Recorder");
			Recorders.Add(Set);
		}
	}
	LayFilters();
}
int32 UGenesisSession::PlaceOf(const AActor* A) const
{
	if (!FGXSignal::Old()) return -1;
	return A&&A->Tags.Num()>1&&A->Tags[0]=="Place"?FCString::Atoi(*A->Tags[1].ToString()):-1;
}
void UGenesisSession::Listen(int32 Site)
{
	const bool First=!S->Found.Contains(Site);
	S->Found.AddUnique(Site);
	Speak(RadioTales+Site,First);
	if (!First) return;
	static const TArray<FWWStack> Left[]={{{"Roast",4},{"Rope",6},{"Plank",20}},{{"Copper",20},{"Cable",12},{"Gear",6}},{{"Plate",30},{"Filter",4},{"Concrete",20}},{{"Motor",6},{"Circuit",6}},
		{{"Concrete",40},{"Plank",30}},{{"IronOre",40},{"Gear",10},{"Lantern",0}},{{"Fuel",12},{"Plastic",20},{"Filter",4}},{{"Computer",2},{"Silicon",30},{"NeuralChip",4}}};
	FString Got;
	if (Site>=0&&Site<UE_ARRAY_COUNT(Left))
		for (const auto& T:Left[Site]) if (T.Count>0) {Stow(T.Item,T.Count);Got+=FString::Printf(TEXT("+%d %s   "),T.Count,*Name(T.Item));}
	for (const auto& D:S->Catalog->Entries) if (D.Page==Site+1) Got+=FString::Printf(TEXT("%s: %s"),*GX("Yeni resept","New recipe","Yeni tarif"),*Name(D.Item));
	Feedback(Got);ToastTime=9;
	C->Sound(C->UiSelect,1.f);
	Save();
}

// ---- animals and berries
AWWAnimal* UGenesisSession::Breed(EWWAnimal Kind,FVector P,float Heading,AWWAnimal* Dam,bool bKid)
{
	const FTransform At(FRotator(0,Heading,0),P);
	auto* A=C->GetWorld()->SpawnActorDeferred<AWWAnimal>(AWWAnimal::StaticClass(),At,nullptr,nullptr,ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	A->Kind=Kind;
	A->bWild=true;
	A->Mother=Dam;A->bYoung=bKid;
	A->FinishSpawning(At);
	Beasts.Add(A);
	return A;
}
AWWAnimal* UGenesisSession::SpawnBeast(FRandomStream& R,double Away)
{
	for (int32 Try=0;Try<12;Try++)
	{
		const auto* Isle=AWWIsland::Of(C);
		const FVector Round=C->GetActorLocation()+FRotator(0,R.FRandRange(0.f,360.f),0).Vector()*R.FRandRange(float(Away),24000.f);
		const FVector P=Land(Isle?FVector(Round.X,Round.Y,0):FVector(ValeX+R.FRandRange(-ValeHalf+400,ValeHalf-400),ValeY+R.FRandRange(-ValeHalf+400,ValeHalf-400),0));
		const float Heading=R.FRandRange(0.f,360.f);
		const int32 Which=R.RandRange(0,Isle?9:5); // three in ten a hare, three a deer, two a boar, one a pack of wolves, one the goats of the heights
		if (P.Z<-1000000||FVector::Dist2D(P,C->GetActorLocation())<Away||FVector::Dist2D(P,Origin)<2500||InWater(P)) continue;
		if (const int32 G=GroundAt(P);G==4||G==5||(Isle&&G<0&&!AWWIsland::InVale(P))||(G==7&&Which>=3&&Which<8)||(Which==9&&G!=6&&G!=7)) continue; // none on the sand, no deer on the snow
		else if ((Which==6||Which==7)&&G!=1&&G!=2&&G!=3) continue; // boars in the old wood, the fen and the meadow
		else if (Which==8&&(FVector::Dist2D(P,Origin)<60000||(G!=1&&G!=6&&G!=7)||Beasts.ContainsByPredicate([](const TWeakObjectPtr<AWWAnimal>& B){return B.IsValid()&&B->Kind==EWWAnimal::Wolf&&!B->bDead;}))) continue; // one pack, far from the camp, in the old wood and the heights
		AWWAnimal* A=nullptr;
		for (int32 One=0;One<(Which>=8?3:1);One++)
		{
			const FVector Q=One?Land(P+FRotator(0,120.f*One,0).Vector()*350):P;
			if (Q.Z>-1000000) A=Breed(Which<3?EWWAnimal::Rabbit:Which<5?EWWAnimal::Doe:Which==5?EWWAnimal::Stag:Which<8?EWWAnimal::Boar:Which==8?EWWAnimal::Wolf:EWWAnimal::Goat,Q,Heading+40.f*One);
		}
		if (A&&A->Kind==EWWAnimal::Doe&&R.FRand()<.55f)
			if (const FVector Q=Land(P+FRotator(0,Heading+150,0).Vector()*190);Q.Z>-1000000&&!InWater(Q)) Breed(EWWAnimal::Doe,Q,Heading,A); // this year's fawn, never far from her
		return A;
	}
	return nullptr;
}
// The blow does not have to meet a mesh: an animal has no body to touch, so it is its middle that has to be near the edge.
bool UGenesisSession::Prey(FVector Eye,FVector Way,double Far)
{
	for (const auto& Weak:Beasts)
	{
		auto* A=Weak.Get();
		if (!A||A->bDead) continue;
		const FVector Middle=A->GetActorLocation()+FVector(0,0,A->Middle());
		if (FMath::PointDistToSegment(Middle,Eye,Eye+Way*Far)>A->Girth()) continue;
		Hunt(A);
		return true;
	}
	return false;
}
void UGenesisSession::Hunt(AWWAnimal* A)
{
	C->Jolt(1.8f);C->Sound(C->SwishSounds,.6f);
	if (A->bEcho) FGXCoop::Get().Claim(*A); // whoever strikes it has it from now on
	{
		const FVector Side1=A->GetActorLocation()+FVector(0,0,A->Middle())+(C->GetActorLocation()-A->GetActorLocation()).GetSafeNormal2D()*A->Girth()*.4f;
		Clatter(TEXT("hide_hit"),3,TEXT("impact_generic_light"),3,Side1,.8f,1.f,true);
		Shed(Side1,8,9,A->Kind==EWWAnimal::Wolf?FLinearColor(.2f,.19f,.18f):A->Kind==EWWAnimal::Boar?FLinearColor(.07f,.05f,.04f):FLinearColor(.24f,.15f,.08f),4); // hair of its coat, no blood
	}
	if (!A->Struck(C->GetActorLocation())) {Self("hunt.hit");return;} // it runs, wounded
	if (A->Kind==EWWAnimal::Wolf) for (const auto& B:Beasts) if (B.IsValid()&&B->Kind==EWWAnimal::Wolf) B->Leave(120); // the others have seen enough for tonight
	if(!Self("first.kill")&&S->Seen.Contains("Self.first.kill"))Self("hunt.kill");
	const int32 N=A->Meat(),Skins=A->Hide();
	if (FGXCoop::Get().Kill(*A,N,Skins)) Carve(N,Skins);
}
void UGenesisSession::Carve(int32 N,int32 Skins)
{
	Stow("Meat",N);
	S->Did("Meat",N);
	if (Skins&&S->Def("Hide")) {Stow("Hide",Skins);S->Did("Hide",Skins);}
	C->Sound(C->PickSounds,.9f);
	Feedback(FString::Printf(TEXT("+%d   %s%s      %s"),N,*Name("Meat"),*(Skins?FString::Printf(TEXT("      +%d   %s"),Skins,*Name("Hide")):FString()),*GX("Tonqalda E ilə qızart","Roast it at a campfire with E","Kamp ateşinde E ile kızart")));
}
void UGenesisSession::Berries()
{
	const FWWStep Step1(TEXT("berries"));
	const int32 Day=int32((S->Time/180+8)/24);
	if (Slot!=GXVale||Day==BerryDay) return;
	BerryDay=Day;
	for (int32 I=Items.Num()-1;I>=0;I--) if (Items[I].Kind=="Berry"&&Items[I].Id>0) {if (Items[I].Model.IsValid()) Items[I].Model->Destroy();Items.RemoveAt(I);}
	Pickup=-1;
	const int32 From=GXBerryId+(Day%500)*GXBerries;
	int32 Close=0,All=0,Low1=0;
	for (int32 I=0;I<GXBerries;I++)
	{
		FRandomStream R(501+I*97); // the same places every day, full again: a bush once found is worth remembering
		for (int32 Try=0;Try<8;Try++)
		{
			// Every third bush is within a short walk of the camp.
			const FVector Near=Origin+FRotator(0,R.FRandRange(0.f,360.f),0).Vector()*R.FRandRange(900.f,5200.f);
			const FVector Wide(ValeX+R.FRandRange(-ValeHalf+300,ValeHalf-300),ValeY+R.FRandRange(-ValeHalf+300,ValeHalf-300),0);
			const FVector P=Land(I%3?Wide:Near);
			if (P.Z<-1000000||InWater(P)||FMath::Abs(Land(P+FVector(110,0,0)).Z-P.Z)>130||FMath::Abs(Land(P-FVector(110,0,0)).Z-P.Z)>130) continue; // not on top of a trunk or a boulder
			All++;Close+=FVector::DistSquared2D(P,Origin)<5200.*5200;
			if (S->Collected.Contains(From+I)||Built(P,30)) break; // under a floor nobody finds it
			AddPickup("Berry",P,4,From+I,R.FRandRange(0.f,360.f));
			if (I%2) HangUp(Items.Last(),From+I);
			if (!Items.Last().Tree.IsValid()) {Low1++;Tidy("Berry",Items.Last().Model.Get());} // it is a hand high: the grass and the ferns round it hid it whole
			break;
		}
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS berries: %d places, %d of them within 52 m of the camp, %d on open ground"),All,Close,Low1);
}

// What building costs in this game: the book is copied and its prices changed, so everything that reads a price reads the right one.
void UGenesisSession::Price()
{
	auto* Book=LoadObject<UGenesisCatalog>(nullptr,TEXT("/Game/Genesis/Catalog.Catalog"));
	if (!Book||!S) return;
	S->Catalog=Book;
	if (S->CostX==1) return;
	S->Catalog=DuplicateObject<UGenesisCatalog>(Book,this);
	for (auto& D:S->Catalog->Entries) if (D.Group=="Build"||D.Group=="Link") for (auto& T:D.Cost) T.Count=FMath::Max(1,FMath::CeilToInt32(T.Count*S->CostX));
}
// Meat on the racks and plants under glass, as far as they have come. Once a second.
void UGenesisSession::Grows()
{
	for (int32 I=0;I<S->Units.Num()&&I<Bodies.Num();I++)
	{
		const auto& U=S->Units[I];
		const bool Rack=U.Kind=="SaltRack";
		if (!Rack&&U.Kind!="Greenhouse") continue;
		int32 Got=0;
		for (const auto& T:U.Output) Got+=T.Count;
		const auto* R=S->Recipe(U);
		const float Part=R&&R->Time>0?U.Progress/R->Time:0;
		const FName Now=Rack?(!U.Output.IsEmpty()||WWStacks::Count(U.Input,"Meat")+WWStacks::Count(U.Input,"Fish")>0?FName("SaltRackFull"):NAME_None):Got>8?FName("GreenhouseCrop3"):Got>0||(U.Live&&Part>.5f)?FName("GreenhouseCrop2"):FName("GreenhouseCrop1");
		auto& V=Bodies[I];
		if (!V.Part.IsValid()) {if (Now.IsNone()) continue;V.Part=Spawn(Now,U.Pos,U.Yaw,false);if (!V.Part.IsValid()) continue;V.Part->GetStaticMeshComponent()->SetCastShadow(true);}
		auto* M=V.Part->GetStaticMeshComponent();
		M->SetVisibility(!Now.IsNone());
		if (!Now.IsNone()) if (auto* Mesh=Model(Now);Mesh&&M->GetStaticMesh()!=Mesh) M->SetStaticMesh(Mesh);
	}
}
// A loss that nobody explains looks like a fault of the game. Soon: it has not happened yet and can still be helped.
void UGenesisSession::Danger(FName By,bool bSoon)
{
	if (bSoon&&(By=="Wolf"||By=="Boar"||By=="Stag")&&(Aboard||C->bSwim)) return; // none of them follows him onto the water
	if (bSoon&&By=="Tree") SelfUnder=C->GetActorLocation(); // it only leans: he shouts when it comes (Self, tree.falls)
	else if (bSoon) Self(By=="Wolf"?FName("wolf.near"):FName("boar.warns"));
	else if (By=="Water") Self("swim.tired");
	if (By=="Stag") Feedback(bSoon?GX("Maral geri çəkilmir. Yaxın getsən, buynuzla vuracaq","The stag stands its ground. Come closer and it will gore you","Geyik geri çekilmiyor. Yaklaşırsan boynuz vurur"):GX("Maral buynuzla vurdu. Yana qaç","The stag gored you. Step aside","Geyik boynuz vurdu. Yana kaç"));
	else if (By=="Boar") Feedback(bSoon?GX("Qaban yolunu kəsir. Yavaş-yavaş geri çəkil","The boar holds its ground. Back away slowly","Yaban domuzu yolunu kesiyor. Yavaşça geri çekil"):GX("Qaban dişi ilə vurdu. Yana qaç","The boar gored you. Step aside","Yaban domuzu seni yaraladı. Yana kaç"));
	else if (By=="Wolf") Feedback(bSoon?bLantern||bByLamp?GX("Canavarlar ətrafında dolanır, amma işığa girmirlər","Wolves circle you, but they will not come into the light","Kurtlar çevrende dolanıyor ama ışığa girmiyorlar"):GX("Canavarlar ətrafında dolanır. Fənəri yandır və ya oda yaxın dur","Wolves circle you. Light the lantern or stay by a fire","Kurtlar çevrende dolanıyor. Feneri yak ya da ateşin yanında dur"):GX("Canavar dişlədi. İşıq onları yaxın buraxmır","A wolf bit you. Light keeps them off","Kurt ısırdı. Işık onları uzak tutar"));
	else if (By=="Tree") Feedback(bSoon?GX("Ağac sənə tərəf düşəcək. Son zərbədən sonra yana çəkil","The tree will fall your way. Step aside after the last blow","Ağaç sana doğru düşecek. Son vuruştan sonra yana çekil"):GX("Ağac üstünə düşdü","The tree fell on you","Ağaç üstüne düştü"));
	else if (By=="Water") Feedback(GX("Gücün tükəndi. Axın səni sahilə qaytarır","Your strength is gone. The current carries you back to the shore","Gücün tükendi. Akıntı seni kıyıya geri götürüyor"));
	else if (By=="Fall") Feedback(GX("Hündürdən düşdün","You fell from too high","Yüksekten düştün"));
	else return;
	ToastTime=4.5f;
}
void UGenesisSession::WildTick(float Dt)
{
	const FWWStep Timed1(TEXT("the wild"));
	if (!bPlaced||Title||Intro>0||!Alive()) return;
	Care->Tick(Dt);
	const float Counts=S->bAway?0:Dt; // what a meal gave does not run out while nobody is there
	S->Fed=FMath::Max(0.f,S->Fed-Counts);
	S->Food=FMath::Max(0.f,S->Food-Dt*S->Need()*(C->bSprint?1.4f:1.f)*(S->Fed>0?.5f:1.f)/27); // three quarters of an hour from full to empty
	S->Strong=FMath::Max(0.f,S->Strong-Counts);
	// Wounds close slowly, so that a meal and a fire are worth something after a fight; whoever plays it calm has it as easy as before. One of the two helps, not both together.
	C->HealAfter=S->Mode==1?5.f:12.f;C->HealEach=S->Mode==1?6.f:1.5f;
	C->Heal=(S->Strong>0||((bCampNear||Parlour->Sits())&&S->Food>25)?2.f:S->Food>25?1.f:S->Food>0?.35f:0.f)*(S->Mode==2?.6f:1.f);
	ColdTick(Dt);
	Care->Starve(Dt);
	for (int32 I=Topples.Num()-1;I>=0;I--)
	{
		auto& Down=Topples[I];
		auto* Stick=Down.Model.Get();
		Down.Age+=Dt;
		if (!Stick||Down.Age>9) {if (Stick) Stick->DestroyComponent();Topples.RemoveAtSwap(I);continue;}
		Stick->SetWorldRotation(FQuat(Down.Axis,FMath::DegreesToRadians(84.f*FMath::Square(FMath::Min(1.f,Down.Age/.9f))))*Down.From);
		if (Down.Age>7) Stick->AddWorldOffset(FVector(0,0,-40*Dt)); // and the ground takes it
	}
	if (Slot==GXVale) Bend(Dt);
	for (int32 I=Flights.Num()-1;I>=0;I--) // what is taken comes along with the hand
	{
		auto& F=Flights[I];auto* Thing=F.Model.Get();
		F.Age+=Dt/.17f;
		if (!Thing||F.Age>=1) {if (Thing) Thing->Destroy();Flights.RemoveAtSwap(I);continue;}
		const float On=FMath::SmoothStep(0.f,1.f,F.Age);
		Thing->SetActorLocation(FMath::Lerp(F.From,C->Camera->GetComponentLocation()+C->Camera->GetForwardVector()*42-C->Camera->GetUpVector()*34,On));
		Thing->SetActorScale3D(FVector(F.Size*(1-.75f*On)));
	}
	if (bHangs) HangTick();
	if (Slot==GXVale&&(PostClock+=Dt)>.35f) {PostClock=0;Stand(C->GetActorLocation());HangTick();}
	if (bAsk&&Focus.Get()!=Station.Get()) bAsk=false;
	LifeTick(Dt);
	// Once a second, but not all of it in one frame: together it took as long as a whole frame has, and one was lost every second.
	if ((WildClock+=Dt)>=1&&!WildPart) {WildClock=0;WildPart=1;}
	if (!WildPart) return;
	const int32 Part=WildPart++;
	const FVector Here=C->GetActorLocation();
#if !UE_BUILD_SHIPPING
	// dev: -gxwildcost names every part that takes longer than a millisecond
	static const bool bCost=FParse::Param(FCommandLine::Get(),TEXT("gxwildcost"));
	const double Began=FPlatformTime::Seconds();
	ON_SCOPE_EXIT {if (const double Took=(FPlatformTime::Seconds()-Began)*1000;bCost&&Took>1) UE_LOG(LogTemp,Display,TEXT("GENESIS WILD part %d took %.1f ms"),Part,Took);};
#endif
	if (Part==1) {Provide();Berries();Grows();FirstTick();if (Slot!=GXVale) WildPart=0;return;}
	if (Part==2) {IsleTick();MapWalk();if (bScout) MapWalk(&ScoutAt);return;}
	if (Part==3) {NotesTick();return;}
	if (Part<8) // two trees at a time are lent and two given back
	{
		Lend(Here,3500,2);
		int32 Back=0;
		for (int32 I=Loans.Num()-1;I>=0&&Back<2;I--)
		{
			auto* Tree=Loans[I].Tree.Get();
			if (Tree&&(Tree->bSpent||Tree->HitsRemaining()<Tree->Hits||FVector::DistSquared2D(Loans[I].Was.GetLocation(),Here)<7000.*7000)) continue;
			if (Tree)
			{
				if (auto* Wood=Loans[I].From.Get()) Wood->UpdateInstanceTransform(Loans[I].At,Loans[I].Was,true,true,true);
				Tree->Destroy();Back++;
			}
			Loans.RemoveAtSwap(I);
		}
		return;
	}
	WildPart=0;
	const float Clock=C->GetWorld()->GetTimeSeconds();
	for (const auto& Weak:Recorders)
		if (auto* A=Weak.Get())
			if (auto* L=A->FindComponentByClass<UPointLightComponent>()) L->SetIntensity(S->Found.Contains(PlaceOf(A))?0:int32(Clock)%2?14:1);
	Beasts.RemoveAll([](const TWeakObjectPtr<AWWAnimal>& A){return !A.IsValid();});
	if ((BeastClock+=1)>20)
	{
		// They come and go with the air, one at a time and out of sight.
		BeastClock=0;
		if (AWWIsland::Of(C)) for (int32 I=Beasts.Num()-1;I>=0;I--) if (Beasts[I].IsValid()&&!Beasts[I]->bDead&&!Beasts[I]->bEcho&&FVector::Dist2D(Beasts[I]->GetActorLocation(),C->GetActorLocation())>32000) {Beasts[I]->Destroy();Beasts.RemoveAt(I);} // left behind
		for (int32 More=Herd()-Beasts.Num();AWWIsland::Of(C)&&More>3;More-=2) SpawnBeast(Wilds,9000);
		if (Beasts.Num()<Herd()) SpawnBeast(Wilds,9000);
		else if (Beasts.Num()>Herd())
			for (int32 I=0;I<Beasts.Num();I++) if (Beasts[I].IsValid()&&!Beasts[I]->bDead&&!Beasts[I]->bEcho&&FVector::Dist2D(Beasts[I]->GetActorLocation(),C->GetActorLocation())>9000) {Beasts[I]->Destroy();Beasts.RemoveAt(I);break;}
	}
}

// Part of -gxeratest: the wide valley through the lines the keys use.
void UGenesisSession::WildTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS WILD ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS WILD FAIL: %s"),What);}};
	const auto Bag=C->Inventory->GetStacks();
	const float Food=S->Food,Health=C->Health,Strong=S->Strong;
	C->Inventory->SetStacks({});
	S->Food=10;Eat();Expect(S->Food==10,TEXT("nothing to eat, nothing eaten"));
	C->Inventory->Add("Meat",1);C->Inventory->Add("Roast",1);C->Health=60;
	Eat();Expect(S->Food==55&&C->Inventory->CountOf("Roast")==0&&C->Inventory->CountOf("Meat")==1&&C->Health==72&&S->Strong==480,TEXT("the best thing first, and it gives strength"));
	Eat();Expect(S->Food==67&&C->Health==64,TEXT("raw meat makes sick"));
	// What is chosen in the pack: several at once, but none that he has no room for.
	S->Food=80;C->Inventory->Add("Berry",10);C->Inventory->Add("Roast",1);Eat("Berry",10);
	Expect(C->Inventory->CountOf("Berry")==7&&C->Inventory->CountOf("Roast")==1&&S->Food==100,TEXT("he eats what was chosen and stops when he is full"));
	S->Food=10;S->Strong=0;C->Inventory->SetStacks({{"Meat",1},{"Burnt",1}});C->Health=60;Eat();
	Expect(S->Food==25&&C->Health==60&&S->Strong==0&&C->Inventory->CountOf("Meat")==1,TEXT("burnt meat fills a little, before raw meat, and gives no strength"));
	S->Food=10;C->Inventory->SetStacks({{"Meat",3}});Eat("Meat",3);Expect(C->Inventory->CountOf("Meat")==2,TEXT("raw meat one at a time"));
	if (!IsModal()&&!C->bPack&&Action<=0)
	{
		S->Food=10;C->Inventory->SetStacks({{"Berry",1}});Eat("Berry");
		Command(20);Expect(bEating&&Action<=0,TEXT("a click does not strike while he eats"));
		for (int32 I=0;I<60&&bEating;I++) EatTick(.05f);
		Expect(!bEating&&C->Inventory->CountOf("Berry")==0,TEXT("the meal comes to its end"));
		C->Inventory->SetStacks({{"Berry",1}});S->Food=10;Eat("Berry");EatTick(.05f);C->Health-=11;EatTick(.05f);Expect(!bEating,TEXT("who is bitten drops the food"));C->Health+=11;
	}
	{
		// The button in the pack puts raw meat on a fire that stands near, with the wood it takes.
		const auto Made0=S->Made;const float Time0=S->Time;
		const int32 Units0=S->Units.Num(),Chosen0=Selected,Much0=PackMuch;
		AddUnit("Campfire",C->GetActorLocation()+FVector(150,0,-90),0);
		C->Inventory->SetStacks({{"Meat",3},{"Branch",5}});Selected=0;PackMuch=3;PutOn();
		auto* Pit=S->Units.IsValidIndex(Units0)?&S->Units[Units0]:nullptr;
		Expect(Pit&&FireHere()&&C->Inventory->CountOf("Meat")==0&&WWStacks::Count(FireHere()->Input,"Meat")==3&&C->Inventory->CountOf("Branch")<5,TEXT("raw meat goes from the pack to the fire, with wood under it"));
		if (Pit&&FireHere()==Pit)
		{
			for (int32 I=0;I<650;I++) S->Simulate(.1f);
			Spits(Units0);
			Expect(WWStacks::Count(S->Units[Units0].Output,"Roast")==3,TEXT("and is roasted there"));
			S->Units[Units0].Fuel=600;S->Units[Units0].Over=0;
			for (int32 I=0;I<2050;I++) S->Simulate(.1f);
			Spits(Units0);
			Expect(WWStacks::Count(S->Units[Units0].Output,"Burnt")==3&&Dishes(S->Units[Units0]).Contains(Name("Burnt")),TEXT("and burns when it is forgotten"));
		}
		if (S->Units.Num()>Units0)
		{
			for (auto A:{Bodies[Units0].Body,Bodies[Units0].Part,Bodies[Units0].Light}) if (A.IsValid()) A->Destroy();
			Bodies.RemoveAt(Units0);S->Units.RemoveAt(Units0);S->Connect();Unit=-1;
		}
		Selected=Chosen0;PackMuch=Much0;S->Made=Made0;S->Time=Time0;
	}
	bEating=false;
	for (int32 I=0;I<4&&Slot==GXVale;I++)
	{
		float Share[4];const float Far=SideShare(FVector(ValeX,ValeY,0)+FRotator(0,90*I,0).Vector()*20000,Share);
		Expect(Far>.99f&&Share[I]>.99f&&SideShare(FVector(ValeX,ValeY,0),Share)==0,*FString::Printf(TEXT("side %d is itself, and the first wood is none of them"),I));
		if (Marks[I].IsZero()) UE_LOG(LogTemp,Warning,TEXT("GENESIS WILD no landmark on side %d: run Tools/vale_wide.py"),I);
	}
	if (Slot==GXVale)
	{
		Expect(S->Outer.Num()==4,TEXT("four rich beds"));
		for (const auto& B:S->Outer)
		{
			int32 Room=0;
			for (double X=-B.Radius;X<=B.Radius;X+=300) for (double Y=-B.Radius;Y<=B.Radius;Y+=300) if (X*X+Y*Y<B.Radius*B.Radius) Room+=Level(Land(B.Pos+FVector(X,Y,0)),0,"Miner",13);
			UE_LOG(LogTemp,Display,TEXT("GENESIS WILD rich bed of %s: %d places for a miner, %.0f m from the camp"),*B.Item.ToString(),Room,FVector::Dist2D(B.Pos,Origin)/100);
			Expect(Room>=14,TEXT("a rich bed has room"));
			const auto* Bed=DepositAt(B.Pos);
			Expect(Bed&&Bed->Rich==2,TEXT("and is rich"));
		}
		int32 Set=0;
		for (TActorIterator<AStaticMeshActor> A(C->GetWorld());A;++A)
			if (A->Tags.Num()>2&&A->Tags[2]=="Recorder") {Set++;UE_LOG(LogTemp,Display,TEXT("GENESIS WILD recorder %d at %s, %.0f cm over the ground"),PlaceOf(*A),*A->GetActorLocation().ToCompactString(),A->GetActorLocation().Z-S->Places[PlaceOf(*A)].Pos.Z);}
		Expect(Set==8&&TaleList().Num()==RadioTales+9,TEXT("eight places, eight notes and two endings"));
		const auto Found=S->Found;S->Found.Reset();
		const auto* Coke=S->Def("CokeIron");
		Expect(Coke&&!S->Knows(*Coke),TEXT("another way is not known before its note"));
		Listen(0);
		Expect(Coke&&S->Knows(*Coke)&&Speech==RadioTales&&C->Inventory->CountOf("Rope")==6,TEXT("a note teaches it, once"));
		Listen(0);Expect(C->Inventory->CountOf("Rope")==6,TEXT("and gives its things only once"));
		S->Found=Found;Hush();
		Expect(Beasts.Num()>=Herd()*3/4,TEXT("animals in the valley"));
		if (Beasts.Num()&&Beasts[0].IsValid())
		{
			auto* A=Beasts[0].Get();const int32 Had=C->Inventory->CountOf("Meat");
			const FVector Middle=A->GetActorLocation()+FVector(0,0,A->Middle()),Eye=Middle+FVector(100,0,90);
			int32 Blows=0;while (!A->bDead&&Blows<9) {Prey(Eye,(Middle-Eye).GetSafeNormal(),185);Blows++;}
			Expect(A->bDead&&Blows<=4&&C->Inventory->CountOf("Meat")>Had,TEXT("hunted, and it gives meat"));
			Expect(!Prey(Eye,(Middle-Eye).GetSafeNormal(),185),TEXT("not twice"));
			C->Health=60;Expect(!C->Hurt(24)&&C->Health==36,TEXT("antlers hurt"));
		}
		// A far tree is lent, felled, and the same place knows it.
		const FVector Out=Land(FVector(ValeX+ValeNear+2500,ValeY,0));
		const int32 Here=Grove(Origin),There=Grove(Land(FVector(ValeX,ValeY+20000,0))),New=S->Units.Num();
		AddUnit("Forester",Origin,0);
		UE_LOG(LogTemp,Display,TEXT("GENESIS WILD firs for a forester: %d at the camp, %d in the old wood"),Here,There);
		Expect(There>=GroveFirs&&Grove(Origin+FVector(GroveReach/2,0,0))<0,TEXT("a forester stands among firs, and not beside another"));
		Unit=New;Remove();
		const int32 Had=Loans.Num();
		Lend(Out,2500,6);
		UE_LOG(LogTemp,Display,TEXT("GENESIS WILD %d far trees lent, %d before"),Loans.Num(),Had);
		Expect(Loans.Num()>Had&&Loans.Last().Tree.IsValid()&&Loans.Last().Tree->Mesh->GetStaticMesh(),TEXT("a far fir becomes a tree to fell"));
	}
	C->Inventory->SetStacks(Bag);S->Food=Food;C->Health=Health;S->Strong=Strong;
#endif
}
#undef GX

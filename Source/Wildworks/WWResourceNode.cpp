#include "WWResourceNode.h"
#include "EngineUtils.h"
#include "Engine/StaticMeshSocket.h"
#include "WWInventoryComponent.h"
#include "WWCharacter.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/CapsuleComponent.h"
#include "Components/DynamicMeshComponent.h"
#include "DynamicMesh/DynamicMesh3.h"
#include "DynamicMesh/DynamicMeshAttributeSet.h"
#include "DynamicMesh/MeshNormals.h"
#include "Components/StaticMeshComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Net/UnrealNetwork.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"

TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count);

AWWResourceNode::AWWResourceNode()
{
	bReplicates = true;
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false; // only ticks while shaking or falling
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>("Mesh");
	RootComponent = Mesh;
	Mesh->SetMobility(EComponentMobility::Movable); // it shudders, topples and swaps to a stump
	Trunk = CreateDefaultSubobject<UCapsuleComponent>("Trunk");
	Trunk->SetupAttachment(Mesh);
	Trunk->SetCollisionProfileName("BlockAll");
}

void AWWResourceNode::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	// A tree says how thick its trunk is and where it stands (the Trunk socket, Tools/tree_sockets.py); the blade and the
	// player meet that, not a guess.
	FVector Axis = FVector::ZeroVector;
	if (const UStaticMeshSocket* Told = TrunkRadius > 0.f && Mesh->GetStaticMesh() ? Mesh->GetStaticMesh()->FindSocket("Trunk") : nullptr)
	{
		TrunkRadius = Told->RelativeScale.X;
		Axis = FVector(Told->RelativeLocation.X, Told->RelativeLocation.Y, 0);
	}
	Trunk->SetCapsuleSize(FMath::Max(TrunkRadius, 1.f), 200.f);
	// Standing trunks are a kind of their own, so a falling one can pass them (Release): as thin posts four metres tall
	// they caught it across their tops and it lay rocking five metres up. Players, tools and builders meet them as before.
	Trunk->SetCollisionObjectType(ECC_Destructible);
	Trunk->SetRelativeLocation(Axis + FVector(0, 0, 200));
	Trunk->SetCollisionEnabled(TrunkRadius > 0.f ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
}

void AWWResourceNode::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AWWResourceNode, bSpent);
	DOREPLIFETIME(AWWResourceNode, FallYaw);
}

void AWWResourceNode::BeginPlay()
{
	Super::BeginPlay();
	FullMesh = Mesh->GetStaticMesh();
	RestRotation = GetActorRotation();
	HitsLeft = Hits;
	RestLocation = GetActorLocation(); RestScale = GetActorScale3D();
	// Real recordings (BigSoundBank, CC0; Tools/chop_audio.py): an axe on a log, a tree coming down.
	HitSounds = RequiredTool == EWWTool::Axe ? WWLoadSounds(TEXT("chop_hit"), 12) : WWLoadSounds(TEXT("impact_mining"), 5);
	BarkSounds = WWLoadSounds(TEXT("chop_bark"), 4);
	CrackSounds = WWLoadSounds(TEXT("chop_crack"), 1);
	BranchSounds = WWLoadSounds(TEXT("chop_branch"), 3);
	FallSounds = WWLoadSounds(TEXT("chop_thud"), 1);
	LeafSounds = WWLoadSounds(TEXT("nox_brush"), 9);
	if (bSpent) ShowSpent(); // felled before it began (StayFelled)
}

bool AWWResourceNode::Hit(UWWInventoryComponent* Harvester, EWWTool Tool, FVector From, FVector At)
{
	if (!HasAuthority() || !Harvester || bSpent || Tool != RequiredTool) return false;
	Harvester->Add(Item, YieldPerHit);
	MulticastStruck(At, From);
	--HitsLeft;
	if (HitsLeft <= 1 && FallSeconds > 0.f && Lean <= 0.f)
	{
		// Which way it will go is settled when the cut is nearly through: away from the cutter, pulled downhill by the
		// slope it stands on, with a little of the tree's own mind. Whatever stands in the way is the physics' business.
		FVector Way = (GetActorLocation() - From).GetSafeNormal2D();
		FHitResult Floor;
		if (GetWorld()->LineTraceSingleByChannel(Floor, GetActorLocation() + FVector(0, 0, 150), GetActorLocation() - FVector(0, 0, 300), ECC_WorldStatic, FCollisionQueryParams(NAME_None, false, this)))
			Way += FVector(Floor.ImpactNormal.X, Floor.ImpactNormal.Y, 0) * 2.5f;
		Way += FRotator(0, FMath::FRandRange(0.f, 360.f), 0).Vector() * .2f;
		FallYaw = Way.GetSafeNormal2D().Rotation().Yaw;
		// A tree goes down where there is room for it: of the ways near the one it wants, the first with no trunk standing
		// in it. Sent into a neighbour it hung on that trunk and rocked there for half a minute.
		const float Tall = Mesh->GetStaticMesh() ? Mesh->GetStaticMesh()->GetBounds().BoxExtent.Z * 2.f * GetActorScale3D().Z : 0.f;
		auto Clear = [this, Tall](float Yaw)
		{
			const FVector2D Dir(FRotator(0, Yaw, 0).Vector()), Foot(GetActorLocation());
			for (TActorIterator<AWWResourceNode> N(GetWorld()); N; ++N)
			{
				if (*N == this || N->bSpent || N->TrunkRadius <= 0.f) continue;
				const FVector2D To = FVector2D(N->GetActorLocation()) - Foot;
				const float Along = To | Dir;
				if (Along > 0.f && Along < Tall && FMath::Abs(To ^ Dir) < 110.f) return false;
			}
			return true;
		};
		for (float Off : { 0.f, 20.f, -20.f, 40.f, -40.f, 60.f, -60.f, 85.f, -85.f, 110.f, -110.f, 140.f, -140.f, 180.f })
		{
			if (!Clear(FallYaw + Off)) continue;
			if (Off != 0.f) UE_LOG(LogTemp, Verbose, TEXT("GENESIS tree turns %.0f degrees to fall clear of its neighbours"), Off);
			FallYaw += Off;
			break;
		}
		if (HitsLeft == 1) { Lean = 1.f; Say(CrackSounds, GetActorLocation() + FVector(0, 0, 150), .45f, 1.25f); } // one blow from going: it hangs and creaks
	}
	if (HitsLeft <= 0)
	{
		bSpent = true;
		OnRep_Spent();
		if (FTimerHandle T; RegrowSeconds > 0.f) GetWorldTimerManager().SetTimer(T, this, &AWWResourceNode::Regrow, RegrowSeconds);
	}
	return true;
}

// One of a set, never the one heard last, a little higher or lower and louder or softer each time.
void AWWResourceNode::Say(const TArray<TObjectPtr<USoundBase>>& Set, FVector At, float Volume, float Pitch)
{
	if (Set.IsEmpty()) return;
	static int32 Last = -1;
	int32 I = FMath::RandHelper(Set.Num());
	if (Set.Num() > 1 && I == Last) I = (I + 1 + FMath::RandHelper(Set.Num() - 1)) % Set.Num();
	Last = I;
	UGameplayStatics::PlaySoundAtLocation(this, Set[I], At, Volume * FMath::FRandRange(.88f, 1.f), Pitch * FMath::FRandRange(.94f, 1.06f));
}

// Dust: soft balls that swell, drift up and thin out by themselves (M_DustPuff, Tools/mud_dust_fx.py), each born now.
// What a pick knocks off a rock, an axe off dry bark, and a falling trunk throws up from the ground.
void WWPuff(AActor* Owner, FVector At, FLinearColor Color, float Size, int32 Count, float Rise)
{
	UStaticMesh* Ball = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* Smoke = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Props/FX/M_DustPuff.M_DustPuff"));
	if (!Owner || !Ball || !Smoke) return;
	for (int32 I = 0; I < Count; I++)
	{
		auto* P = NewObject<UStaticMeshComponent>(Owner);
		P->SetStaticMesh(Ball);
		P->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		P->SetCastShadow(false);
		P->SetUsingAbsoluteLocation(true); P->SetUsingAbsoluteRotation(true); P->SetUsingAbsoluteScale(true);
		P->SetupAttachment(Owner->GetRootComponent());
		P->SetBoundsScale(4.f); // it swells in the material
		P->RegisterComponent();
		P->SetWorldLocation(At + FMath::VRand() * Size * (Rise > 0.f ? 5.f : 22.f));
		P->SetWorldScale3D(FVector(Size * FMath::FRandRange(.22f, .4f)));
		if (auto* Skin = P->CreateDynamicMaterialInstance(0, Smoke))
		{
			Skin->SetScalarParameterValue("Born", Owner->GetWorld()->GetTimeSeconds() + I * .03f);
			Skin->SetScalarParameterValue("Life", Rise > 0.f ? FMath::FRandRange(2.6f, 3.2f) : FMath::FRandRange(1.f, 1.5f) * (Size > 1.5f ? 2.f : 1.f));
			if (Rise > 0.f) Skin->SetScalarParameterValue("Rise", Rise);
			Skin->SetScalarParameterValue("Grow", 55.f * Size);
			Skin->SetVectorParameterValue("Color", Color);
		}
		FTimerHandle Gone;
		Owner->GetWorldTimerManager().SetTimer(Gone, FTimerDelegate::CreateWeakLambda(P, [P] { P->DestroyComponent(); }), 3.4f, false);
	}
}

// Splinters: six shapes of split wood (Tools/chop_art.py), each thrown its own way, spinning, and gone in a moment.
// ponytail: thrown bodies, not a Niagara system: the project's effects are all made in code and a Niagara asset
// cannot be authored from a script. Swap in a system here if one is made by hand.
void AWWResourceNode::Throw(FVector At, FVector Out, int32 Count, FLinearColor Color, float Small, float Big, float Speed, float Seconds)
{
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Props/FX/M_Chip.M_Chip"));
	for (int32 i = 0; i < Count; ++i)
	{
		const int32 N = FMath::RandHelper(6);
		UStaticMesh* Shape = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Props/FX/Chip_%d.Chip_%d"), N, N));
		if (!Shape) continue;
		UStaticMeshComponent* Chip = NewObject<UStaticMeshComponent>(this);
		Chip->SetStaticMesh(Shape);
		if (Base)
		{
			UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, Chip);
			M->SetVectorParameterValue("Color", Color * FMath::FRandRange(.75f, 1.15f));
			Chip->SetMaterial(0, M);
		}
		Chip->SetWorldLocationAndRotation(At + Out * 4 + FMath::VRand() * 5, FRotator(FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f), FMath::FRandRange(0.f, 360.f)));
		Chip->SetWorldScale3D(FVector(1, FMath::FRandRange(.6f, 1.2f), 1) * FMath::FRandRange(Small, Big));
		Chip->SetCollisionProfileName("PhysicsActor");
		Chip->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		Chip->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
		Chip->SetCastShadow(false);
		Chip->RegisterComponent();
		Chip->SetSimulatePhysics(true);
		Chip->AddImpulse((Out * FMath::FRandRange(.5f, 1.3f) + FMath::VRand() * .6f + FVector(0, 0, FMath::FRandRange(.3f, 1.1f))) * Speed, NAME_None, true);
		Chip->AddAngularImpulseInDegrees(FMath::VRand() * FMath::FRandRange(300.f, 1500.f), NAME_None, true);
		FTimerHandle T;
		GetWorldTimerManager().SetTimer(T, FTimerDelegate::CreateWeakLambda(Chip, [Chip] { Chip->DestroyComponent(); }), Seconds * FMath::FRandRange(.7f, 1.f), false);
	}
}

void AWWResourceNode::MulticastStruck_Implementation(FVector At, FVector From)
{
	// The blow, the sound and the splinters are one moment, at the place the blade met the trunk.
	const bool bWood = RequiredTool == EWWTool::Axe;
	const FVector Where = At.IsZero() ? GetActorLocation() + FVector(0, 0, bWood ? 120.f : 60.f) : At;
	FVector Out = (Where - GetActorLocation()).GetSafeNormal2D();
	if (Out.IsZero()) Out = FVector::UpVector;
	Say(HitSounds, Where);
	Carve(At, From);
	Shake = 0.22f;
	SetActorTickEnabled(true);
	WWPuff(this, Where + Out * 6.f, bWood ? FLinearColor(.74f, .62f, .44f, .07f) : FLinearColor(.56f, .53f, .5f, .3f), bWood ? .35f : .8f, bWood ? 2 : 5);
	if (!bWood) { Throw(Where, Out, 7, FLinearColor(.3f, .3f, .3f), .15f, .4f, 260.f, 1.6f); return; }
	const bool bBark = HitsLeft * 2 > Hits; // the first blows are still going through bark
	if (bBark) Say(BarkSounds, Where, .55f);
	Throw(Where, Out, bBark ? 3 : 6, FLinearColor(.72f, .54f, .31f), .45f, 1.f, 240.f, 2.4f);   // split wood
	Throw(Where, Out, bBark ? 5 : 2, FLinearColor(.12f, .075f, .045f), .3f, .7f, 200.f, 2.f);    // bark
	Throw(Where, Out, 9, FLinearColor(.8f, .64f, .42f), .05f, .14f, 150.f, 1.1f);                // dust and crumbs
}

void AWWResourceNode::Tick(float Dt)
{
	Super::Tick(Dt);
	if (Falling >= 0.f)
	{
		// The trunk parts at the cut and goes over on the last fibres, slowly at first; the stump under the cut never moves.
		// From there it is a body like any other: gravity takes it, it meets whatever stands in its way, bounces and rolls
		// to rest. It lies beside its stump for a while and only then sinks away.
		const float Lie = 75.f, Sink = 6.f;
		Falling += Dt;
		if (!Body)
		{
			Release();
			if (!Body) { Falling = -1.f; ShowSpent(); }
			return;
		}
		const FVector Up = Body->GetUpVector();
		const FVector Crown = Body->GetComponentLocation() + Up * Body->GetScaledCapsuleHalfHeight() * .5f;
		if (!bCracked && Up.Z < .64f) { bCracked = true; Say(BranchSounds, Crown, .8f); } // past fifty degrees the branches start to go
		// The landing is read from the trunk itself: well over, its top moving fast, and then suddenly not.
		const float Speed = Body->GetPhysicsLinearVelocityAtPoint(Crown).Size();
		if (Landed < 0.f && Up.Z < .5f && TopSpeed > 250.f && Speed < TopSpeed * .6f) Thud();
		TopSpeed = Speed;
		// The last fibres are a hinge: until it is seventy degrees over, the butt stays on the stump and the trunk turns
		// about it under its own weight, so it comes down where it was sent. Left free from the start, a pole kicks its
		// foot five metres back, takes another lane than the one picked for it and hangs in a neighbour for half a minute.
		if (Up.Z > .34f && Landed < 0.f && Falling < 8.f)
		{
			const FVector Arm = Body->GetComponentQuat().RotateVector(ArmLocal);
			// .45: the crown is a sail, and the air under it slows a tree to about half of what a bare pole would do.
			const FVector Turn = Body->GetPhysicsAngularVelocityInRadians() + (Up ^ FVector::DownVector) * (.45f * 1.5f * 980.f / (2.f * Body->GetScaledCapsuleHalfHeight())) * Dt;
			Body->SetWorldLocation(Pivot + Arm, false, nullptr, ETeleportType::TeleportPhysics);
			Body->SetPhysicsAngularVelocityInRadians(Turn);
			Body->SetPhysicsLinearVelocity(Turn ^ Arm);
		}
		if (UE_LOG_ACTIVE(LogTemp, VeryVerbose) && FMath::Fmod(Falling, .5f) < Dt)
			UE_LOG(LogTemp, VeryVerbose, TEXT("GENESIS tree falling %.1f s: up %.2f, crown speed %.0f, middle %.0f cm from the stump and %.0f high, landed %.1f"), Falling, Up.Z, Speed, FVector::Dist2D(Body->GetComponentLocation(), RestLocation), Body->GetComponentLocation().Z - RestLocation.Z, Landed);
		if (Landed < 0.f && Falling > 14.f) Landed = 0.f; // hung up in something and never came down: it still has to end
		if (Landed >= 0.f)
		{
			Landed += Dt;
			// Once it lies still it is as solid as it looks: something to climb over or go round.
			if (Landed > 1.f && Speed < 20.f && Landed < Lie && Body->GetCollisionResponseToChannel(ECC_Pawn) != ECR_Block)
				if (const auto* Near = UGameplayStatics::GetPlayerPawn(this, 0); Near && FMath::PointDistToSegment(Near->GetActorLocation(), Body->GetComponentLocation() - Up * Body->GetScaledCapsuleHalfHeight(), Body->GetComponentLocation() + Up * Body->GetScaledCapsuleHalfHeight()) > Body->GetScaledCapsuleRadius() + 110.f)
				{
					Body->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
					Body->SetSimulatePhysics(false); // and the player's weight does not roll a tonne of wood
				}
			if (Landed > Lie)
			{
				if (Body->GetCollisionEnabled() != ECollisionEnabled::NoCollision) { Body->SetSimulatePhysics(false); Body->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
				Body->AddWorldOffset(FVector(0, 0, -420.f * Dt / Sink));
			}
			if (Landed > Lie + Sink) { Falling = -1.f; ShowSpent(); }
		}
		return;
	}
	const FQuat Hang(FRotator(0, FallYaw, 0).RotateVector(FVector::RightVector), FMath::DegreesToRadians(Lean));
	if (Shake > 0.f)
	{
		Shake -= Dt;
		const float A = FMath::Max(Shake, 0.f) * 5.f; // degrees, dying away
		SetActorRotation(Hang * (RestRotation + FRotator(FMath::Sin(Shake * 90.f) * A, 0, FMath::Cos(Shake * 70.f) * A)).Quaternion());
		return;
	}
	SetActorRotation(Hang * RestRotation.Quaternion());
	SetActorTickEnabled(false);
}

void AWWResourceNode::Regrow()
{
	HitsLeft = Hits;
	bSpent = false;
	Falling = -1.f;
	SetActorEnableCollision(true); // off for one that was loaded as a stump
	OnRep_Spent();
}

void AWWResourceNode::OnRep_Spent()
{
	Trunk->SetCollisionEnabled(!bSpent && TrunkRadius > 0.f ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	if (bSpent && FallSeconds > 0.f && HasActorBegunPlay() && GetGameTimeSinceCreation() > 1.f)
	{
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision); // a falling tree does not block or get chopped
		Shake = 0.f;
		Falling = 0.f; Landed = -1.f; bCracked = false;
		Say(CrackSounds, GetActorLocation() + FVector(0, 0, 200), 1.4f); // the trunk cracks as it starts to go
		SetActorTickEnabled(true);
		return;
	}
	ShowSpent();
}

void AWWResourceNode::ShowSpent()
{
	ClearLog();
	Lean = 0.f;
	if (HasActorBegunPlay()) SetActorLocation(RestLocation);
	SetActorRotation(RestRotation);
	if (bSpent && (bStump || Stump())) return; // its own foot stands on, cut where it was cut
	Heal();
	UStaticMesh* Show = bSpent ? SpentMesh.Get() : FullMesh.Get();
	if (Show) Mesh->SetStaticMesh(Show);
	Fit();
	Mesh->SetVisibility(Show != nullptr);
	Mesh->SetCollisionEnabled(Show ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
}

void AWWResourceNode::ClearLog()
{
	if (Log) { Log->DestroyComponent(); Log = nullptr; }
	if (Body) { Body->DestroyComponent(); Body = nullptr; }
}

// The trunk parts from the stump at the cut. The actor stays where it always stood and goes on as its own foot, drawn up to
// the cut; what was above it is handed to a capsule as long and as thick as that part, which the physics engine owns.
// ponytail: each machine topples its own copy, so two players can see the trunk come to rest a little differently.
// For co-op replicate the body's resting transform once it sleeps.
void AWWResourceNode::Release()
{
	if (!FullMesh) return;
	SetActorRotation(RestRotation);
	const FTransform Root = GetActorTransform();
	const FVector Scale = Root.GetScale3D(), Fall = FRotator(0, FallYaw, 0).Vector(), Axis = FRotator(0, FallYaw, 0).RotateVector(FVector::RightVector);
	const TArray<TObjectPtr<UMaterialInterface>> Before = Whole.IsEmpty() || !Whole[0] ? TArray<TObjectPtr<UMaterialInterface>>() : Whole;
	const bool bCut = Stump(); // false for the few kinds whose bark cannot be cut: they still leave the stump model
	const float R = (bCut ? CutAt.A : TrunkRadius) * Scale.X, Tall = FullMesh->GetBounds().BoxExtent.Z * 2.f * Scale.Z;
	const FVector Heart = Root.TransformPosition(bCut ? FVector(CutAt.R, CutAt.G, CutAt.B) : FVector(0, 0, 10));
	const float Thick = FMath::Max(R * 1.05f, 12.f), Half = FMath::Max((Tall - float(Heart.Z - Root.GetLocation().Z)) * .5f, Thick + 1.f);
	// It turns over the rim on the side it falls to, so no part of it goes through the stump on the way.
	Pivot = Heart + Fall * R * .8f;
	const FQuat Tip(Axis, FMath::DegreesToRadians(Lean));
	auto Tipped = [&](FTransform T) { T.SetLocation(Pivot + Tip.RotateVector(T.GetLocation() - Pivot)); T.SetRotation(Tip * T.GetRotation()); return T; };
	Log = NewObject<UStaticMeshComponent>(this);
	Log->SetStaticMesh(FullMesh);
	for (int32 I = 0; I < FullMesh->GetStaticMaterials().Num(); I++)
	{
		const int32 Skin = CutSlots.Find(I);
		if (bCut && Skin != INDEX_NONE)
		{
			auto* Above = Log->CreateDynamicMaterialInstance(I, CutSkins[Skin]->Parent);
			Above->CopyParameterOverrides(CutSkins[Skin]);
			Above->SetScalarParameterValue("Keep", 1.f);
		}
		else if (Before.IsValidIndex(I) && Before[I]) Log->SetMaterial(I, Before[I]);
		else if (!bCut) Log->SetMaterial(I, Mesh->GetMaterial(I));
	}
	Log->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Log->SetMobility(EComponentMobility::Movable);
	Body = NewObject<UCapsuleComponent>(this);
	Body->SetCapsuleSize(Thick, Half);
	Body->SetMobility(EComponentMobility::Movable);
	Body->SetUsingAbsoluteLocation(true); Body->SetUsingAbsoluteRotation(true); Body->SetUsingAbsoluteScale(true);
	Body->SetupAttachment(Mesh);
	Body->SetCollisionProfileName(TEXT("PhysicsActor"));
	Body->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);       // a tonne of tree does not shove or crush the player
	Body->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Body->SetCollisionResponseToChannel(ECC_Destructible, ECR_Ignore); // standing trunks: see OnConstruction
	Body->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore); // and is not something to chop or build on
	Body->RegisterComponent();
	Body->SetWorldTransform(Tipped(FTransform(Root.GetRotation(), Heart + Root.GetUnitAxis(EAxis::Z) * Half)));
	ArmLocal = Body->GetComponentQuat().UnrotateVector(Body->GetComponentLocation() - Pivot);
	Log->SetupAttachment(Body);
	Log->RegisterComponent();
	Log->SetWorldTransform(Tipped(Root));
	Log->AttachToComponent(Body, FAttachmentTransformRules::KeepWorldTransform);
	if (bCut) Cap(Log, true);
	else
	{
		if (SpentMesh) Mesh->SetStaticMesh(SpentMesh);
		Fit();
		Mesh->SetVisibility(SpentMesh != nullptr);
		Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	}
	Body->SetSimulatePhysics(true);
	// The weight of green softwood, about 0.8 g a cubic centimetre, for a cone as tall and as thick as this trunk.
	Body->SetMassOverrideInKg(NAME_None, FMath::Clamp(.0008f * PI * Thick * Thick * Half * 2.f / 3.f, 60.f, 2500.f));
	Body->SetAngularDamping(.45f);
	Body->SetLinearDamping(.05f);
	Body->SetNotifyRigidBodyCollision(true);
	Body->OnComponentHit.AddDynamic(this, &AWWResourceNode::LogHit);
	const FVector Spin = Axis * .16f; // already going over
	Body->SetPhysicsAngularVelocityInRadians(Spin);
	Body->SetPhysicsLinearVelocity(Spin ^ (Body->GetComponentLocation() - Pivot));
	UE_LOG(LogTemp, Display, TEXT("GENESIS tree parts: %s at %.0f cm of %.0f, radius %.1f, %s, %.0f kg"), *GetName(), Heart.Z - Root.GetLocation().Z, Tall, R, bCut ? TEXT("own stump") : TEXT("stump model"), Body->GetMass());
}

// The trunk as it really is at the height of the cut: its middle, its thickness and its outline, felt out from all round
// against the mesh's own triangles. The collision's radius is one number for the whole tree; near a flared foot or on a
// leaning trunk it was half of what stood there, and a strip of bark was left hanging in the mouth of the notch.
void AWWResourceNode::MeasureCut()
{
	const int32 Sides = 40;
	const FTransform T = Mesh->GetComponentTransform();
	const auto Was = Mesh->GetCollisionEnabled();
	const float Told = CutAt.A;
	Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	FCollisionQueryParams Ask; Ask.bTraceComplex = true;
	int32 Met = 0;
	// The trunk may stand well to one side of the tree's own middle (it leans), so the middle is sought in a few steps, each
	// to the middle of what two opposite rays feel. An average of the rays stuck at the bark, where the far side looks like a twig.
	const int32 Last = 6;
	for (int32 Pass = 0; Pass <= Last; Pass++)
	{
		const FVector Heart(CutAt.R, CutAt.G, CutAt.B);
		TArray<float> Far;
		Around.Init(-1.f, Sides); Met = 0;
		for (int32 I = 0; I < Sides; I++)
		{
			const float A = 2.f * PI * I / Sides;
			const FVector Way(FMath::Cos(A), FMath::Sin(A), 0);
			FHitResult H;
			if (!Mesh->LineTraceComponent(H, T.TransformPosition(Heart + Way * CutAt.A * (Pass == Last ? 1.8f : 3.5f)), T.TransformPosition(Heart), Ask)) continue;
			const FVector2D Q(T.InverseTransformPosition(H.ImpactPoint) - Heart);
			Around[I] = Q.Size(); Far.Add(Q.Size()); Met++;
		}
		if (Met < Sides / 2) { Around.Init(CutAt.A, Sides); break; } // nothing to feel: the collision's own circle
		const TArray<float> Felt = Around;
		Far.Sort();
		const float Mid = Far[Far.Num() / 2]; // a twig in the way of one ray does not count
		for (float& R : Around) if (R < Mid * .5f || R > Mid * 1.6f) R = Mid;
		if (Pass < Last)
		{
			TArray<float> Across;
			for (int32 I = 0; I < Sides / 2; I++) if (Felt[I] >= 0 && Felt[I + Sides / 2] >= 0) Across.Add(Felt[I] + Felt[I + Sides / 2]);
			Across.Sort();
			const float Wide = Across.IsEmpty() ? Mid * 2.f : Across[Across.Num() / 2];
			FVector2D Sum(0, 0); int32 N = 0;
			for (int32 I = 0; I < Sides / 2; I++)
			{
				const float A = 2.f * PI * I / Sides, Here = Felt[I], There = Felt[I + Sides / 2];
				if (Here < 0 && There < 0 || Here + There > Wide * 1.6f) continue;
				Sum += FVector2D(FMath::Cos(A), FMath::Sin(A)) * (Here < 0 ? -There : There < 0 ? Here : (Here - There) / 2); N++;
			}
			if (!N) break;
			CutAt.R += Sum.X / N; CutAt.G += Sum.Y / N; CutAt.A = FMath::Max(Wide / 2, Mid) * 1.05f;
			UE_LOG(LogTemp, VeryVerbose, TEXT("GENESIS tree outline step %d: %d felt, middle moved %.1f %.1f, half as thick %.1f"), Pass, Met, Sum.X / N, Sum.Y / N, Mid);
		}
		else CutAt.A = FMath::Max(FMath::Max(Around) * 1.02f, 3.f);
	}
	Mesh->SetCollisionEnabled(Was);
	UE_LOG(LogTemp, Verbose, TEXT("GENESIS tree outline: %d of %d sides felt, %.1f to %.1f, the collision said %.1f"), Met, Sides, FMath::Min(Around), FMath::Max(Around), Told);
}

// The wood the cut lays bare, on the stump or on the butt of the trunk: the axe's slope on the side it worked from, and
// torn fibres where the last of the trunk gave way. As wide as the bark is there, all the way round.
UDynamicMeshComponent* AWWResourceNode::Cap(UStaticMeshComponent* On, bool bLog)
{
	using namespace UE::Geometry;
	const int32 Rings = 9, Sides = Around.Num();
	if (Sides < 3) return nullptr;
	const float R = CutAt.A, Size = FMath::Max(float(Mesh->GetComponentScale().X), .01f);
	const FVector2D Side(CutWay.R, CutWay.G);
	auto Height = [&](const FVector2D& Q, float Rho)
	{
		const float Past = float(Q | Side) - (R - CutWay.B);
		const float Rough = FMath::PerlinNoise2D(Q * Size * .55) + .6f * FMath::PerlinNoise2D(Q * Size * 1.7);
		if (Past > 0.f) return (bLog ? 1.f : -1.f) * CutWay.A * Past / CutWay.B + Rough * .35f / Size * (1.f - Rho);
		return (FMath::Max(Rough + .15f, 0.f) * 7.f - 1.f) / Size * (1.f - FMath::Pow(Rho, 6.f)); // splinters, level at the bark
	};
	FDynamicMesh3 M;
	M.EnableAttributes();
	auto* UV = M.Attributes()->PrimaryUV();
	auto Point = [&](float Rho, int32 I)
	{
		const float A = 2.f * PI * I / Sides, Far = Around[I % Sides] * Rho * .995f;
		const FVector2D Q(FMath::Cos(A) * Far, FMath::Sin(A) * Far);
		M.AppendVertex(FVector3d(CutAt.R + Q.X, CutAt.G + Q.Y, CutAt.B + Height(Q, Rho)));
		UV->AppendElement(FVector2f(.5f + .5f * Rho * FMath::Cos(A), .5f + .5f * Rho * FMath::Sin(A)));
	};
	Point(0, 0);
	for (int32 K = 1; K <= Rings; K++) for (int32 I = 0; I < Sides; I++) Point(float(K) / Rings, I);
	auto Face = [&](int32 A, int32 B, int32 C)
	{
		const FIndex3i T = bLog ? FIndex3i(A, B, C) : FIndex3i(A, C, B); // seen from below on the log, from above on the stump
		const int32 Id = M.AppendTriangle(T);
		if (Id >= 0) UV->SetTriangle(Id, T);
	};
	auto At = [&](int32 K, int32 I) { return K == 0 ? 0 : 1 + (K - 1) * Sides + I % Sides; };
	for (int32 I = 0; I < Sides; I++)
	{
		Face(0, At(1, I), At(1, I + 1));
		for (int32 K = 1; K < Rings; K++) { Face(At(K, I), At(K + 1, I), At(K + 1, I + 1)); Face(At(K, I), At(K + 1, I + 1), At(K, I + 1)); }
	}
	FMeshNormals::InitializeOverlayToPerVertexNormals(M.Attributes()->PrimaryNormals());
	auto* Top = NewObject<UDynamicMeshComponent>(this);
	Top->SetupAttachment(On);
	Top->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Top->RegisterComponent();
	Top->SetMesh(MoveTemp(M));
	Top->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Props/FX/M_CutWood.M_CutWood")));
	return Top;
}

// Turns the standing (or just loaded) tree into its own stump. False when its bark has no twin that can be cut.
bool AWWResourceNode::Stump()
{
	if (!HasActorBegunPlay() || RequiredTool != EWWTool::Axe || TrunkRadius <= 0.f || !FullMesh) return false;
	if (Whole.IsEmpty())
	{
		if (Blow.IsZero()) // felled in a save older than the place of the cut: at the hip, from the south
		{
			const float Up = 85.f / FMath::Max(float(GetActorScale3D().Z), .01f);
			Blow = FVector(Trunk->GetRelativeLocation().X - TrunkRadius, Trunk->GetRelativeLocation().Y, Up);
		}
		if (Mesh->GetStaticMesh() != FullMesh) Mesh->SetStaticMesh(FullMesh);
		if (!Open()) return false;
	}
	if (CutSkins.IsEmpty()) return false;
	auto* Gone = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Props/FX/M_Gone.M_Gone"));
	if (!Gone) return false;
	HitsLeft = 0;
	Deepen();
	for (auto& F : Faces) if (F) F->DestroyComponent();
	Faces.Reset();
	for (auto& Skin : CutSkins) Skin->SetScalarParameterValue("Keep", -1.f);
	for (int32 I = 0; I < Mesh->GetNumMaterials(); I++) if (!CutSlots.Contains(I)) Mesh->SetMaterial(I, Gone); // needles and twigs went with the crown
	StumpTop = Cap(Mesh, false);
	Mesh->SetVisibility(true);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// It is in the way up to the cut, and no further.
	const float Tall = FMath::Max(CutAt.B * .5f, CutAt.A);
	Trunk->SetCapsuleSize(CutAt.A, Tall);
	Trunk->SetRelativeLocation(FVector(CutAt.R, CutAt.G, CutAt.B - Tall));
	Trunk->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	bStump = true;
	return true;
}

// The trunk meets the ground, another tree, a rock, a wall. The first hard meeting once it is well over is the landing:
// its weight is heard and felt, bark and twigs jump along it.
void AWWResourceNode::LogHit(UPrimitiveComponent* Self, AActor* Other, UPrimitiveComponent* OtherPart, FVector Impulse, const FHitResult& Hit)
{
	if (Body && Impulse.Size() > Body->GetMass() * 120.f && Body->GetUpVector().Z < .55f) Thud();
}

void AWWResourceNode::Thud()
{
	if (Landed >= 0.f || !Body) return;
	Landed = 0.f;
	const FVector Up = Body->GetUpVector(), Middle = Body->GetComponentLocation();
	const float Half = Body->GetScaledCapsuleHalfHeight();
	const FVector Crown = Middle + Up * Half * .5f;
	Say(FallSounds, Crown, 1.5f);
	Say(LeafSounds, Crown, 1.3f, .8f);
	Say(BranchSounds, Crown, .9f, .9f);
	for (float Far : { -.8f, -.5f, -.2f, .1f, .4f, .7f })
	{
		const FVector At = Middle + Up * Far * Half + FVector(0, 0, 30);
		Throw(At, FVector::UpVector, 5, FLinearColor(.12f, .075f, .045f), .5f, 1.4f, 260.f, 2.6f);
		Throw(At, FVector::UpVector, 8, FLinearColor(.2f, .27f, .1f), .08f, .25f, 320.f, 1.8f);
		WWPuff(this, FVector(At.X, At.Y, FMath::Min(At.Z, RestLocation.Z + 60.)) - FVector(0, 0, 20), FLinearColor(.42f, .36f, .28f, .11f), 1.7f, 3); // the ground answers
	}
	UE_LOG(LogTemp, Verbose, TEXT("GENESIS tree landed %.1f s after the last blow, its middle %.0f cm from the stump"), Falling, FVector::Dist2D(Middle, RestLocation));
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
		if (AWWCharacter* C = Cast<AWWCharacter>(PC->GetPawn()); C && FVector::Dist(C->GetActorLocation(), Middle) < 2500.f)
			C->Jolt(9.f);
}

// The cut is real: the trunk's material stops drawing a wedge of it (M_Default_Notch, Tools/notch_fx.py) and two faces of
// pale fresh wood close the wound, so it has depth, a silhouette and shadow from any side. One notch per tree, where the
// first blow went in; every blow after deepens and widens it, and it stays on the trunk when the tree comes down.
// ponytail: blows left are not replicated, so a co-op client would see the depth lag; replicate HitsLeft when co-op is done.
void AWWResourceNode::Carve(FVector At, FVector From)
{
	if (RequiredTool != EWWTool::Axe || bSpent || At.IsZero() || !Mesh->GetStaticMesh()) return;
	if (Whole.IsEmpty())
	{
		// The blade comes in from the right and meets the side of the trunk, but a cutter works the face in front of them: the
		// mouth is turned most of the way towards whoever struck, with the place that was hit still inside it.
		const FVector Axis(Trunk->GetComponentLocation().X, Trunk->GetComponentLocation().Y, At.Z);
		const FVector Way = ((At - Axis).GetSafeNormal2D() + (From - Axis).GetSafeNormal2D() * 1.6f).GetSafeNormal2D();
		Blow = Mesh->GetComponentTransform().InverseTransformPosition(Way.IsZero() ? At : Axis + Way * FVector::Dist2D(At, Axis));
		Open();
	}
	if (!CutSkins.IsEmpty()) Deepen();
}

// The first blow: the bark goes over to its twin that can be cut, and the two faces of the wound are made.
bool AWWResourceNode::Open()
{
	// The trunk's axis and thickness are the collision's, which were measured from the mesh.
	const FVector Heart(Trunk->GetRelativeLocation().X, Trunk->GetRelativeLocation().Y, Blow.Z);
	const FVector Side = (Blow - Heart).GetSafeNormal2D();
	if (Side.IsZero()) return false;
	CutAt = FLinearColor(Heart.X, Heart.Y, Heart.Z, FMath::Max(TrunkRadius, 6.f));
	MeasureCut();
	CutWay = FLinearColor(Side.X, Side.Y, 0, 0);
	bool Any = false;
	for (int32 I = 0; I < Mesh->GetNumMaterials(); I++)
	{
		UMaterialInterface* Was = Mesh->GetMaterial(I);
		Whole.Add(Was);
		const FString Twin = Was ? Was->GetOutermost()->GetName() + TEXT("_Cut") : FString();
		UMaterialInterface* Cut = !Twin.IsEmpty() && FPackageName::DoesPackageExist(Twin) ? LoadObject<UMaterialInterface>(nullptr, *(Twin + TEXT(".") + FPackageName::GetShortName(Twin))) : nullptr;
		if (!Cut) continue;
		CutSkins.Add(Mesh->CreateDynamicMaterialInstance(I, Cut)); CutSlots.Add(I);
		Any = true;
	}
	UMaterialInterface* Wood = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Props/FX/M_CutWood.M_CutWood"));
	if (!Any || !Wood) { Heal(); Whole.Add(nullptr); return false; } // this kind of tree has no twin: the old painted mark stays in charge
	for (int32 I = 0; I < 2; I++)
	{
		auto* F = NewObject<UDynamicMeshComponent>(this);
		F->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		F->SetCastShadow(false);
		F->SetupAttachment(Mesh);
		F->RegisterComponent();
		F->SetMaterial(0, Wood);
		Faces.Add(F);
	}
	return true;
}

// The wound as deep as the blows so far have made it.
void AWWResourceNode::Deepen()
{
	const float Size = FMath::Max(float(Mesh->GetComponentScale().X), .01f);
	const float R = CutAt.A, Done = 1.f - float(FMath::Max(HitsLeft - 1, 0)) / FMath::Max(Hits, 1);
	const float Deep = R * (.4f + 1.2f * Done), Tall = 1.5f / Size + Deep * .4f; // the last blow leaves a fifth of the trunk holding
	CutWay.B = Deep; CutWay.A = Tall;
	for (auto& Skin : CutSkins) if (Skin) { Skin->SetVectorParameterValue("CutAt", CutAt); Skin->SetVectorParameterValue("CutWay", CutWay); }
	UE_LOG(LogTemp, Verbose, TEXT("GENESIS tree notch on %s: heart %.1f %.1f %.1f radius %.1f, from %.2f %.2f, deep %.1f tall %.1f, %d skins, shown %s"), *GetName(), CutAt.R, CutAt.G, CutAt.B, CutAt.A, CutWay.R, CutWay.G, CutWay.B, CutWay.A, CutSkins.Num(), *GetNameSafe(Mesh->GetMaterial(1)));
	if (Faces.Num() < 2) return;
	for (int32 I = 0; I < 2; I++) Face(Faces[I], I == 0);
}

// One of the two faces of the wound: from the back of the wedge out to the bark, and no further. Its edge is the outline
// that was felt out (MeasureCut), so nothing stands out past a trunk that is not round.
void AWWResourceNode::Face(UDynamicMeshComponent* On, bool bUpper)
{
	using namespace UE::Geometry;
	const int32 Sides = Around.Num(), Across = 24, Rows = 6;
	if (!On || Sides < 3 || CutWay.B <= 0.f) return;
	const FVector2D Side(CutWay.R, CutWay.G), Wing(-Side.Y, Side.X);
	const float R = CutAt.A, Back = R - CutWay.B, Size = FMath::Max(float(Mesh->GetComponentScale().X), .01f);
	auto Rim = [&](const FVector2D& Q)
	{
		float A = FMath::Atan2(Q.Y, Q.X) / (2.f * PI); A = (A - FMath::FloorToFloat(A)) * Sides;
		const int32 I = FMath::FloorToInt(A);
		return FMath::Lerp(Around[I % Sides], Around[(I + 1) % Sides], A - I) * .995f;
	};
	auto In = [&](float V, float S) { const FVector2D Q = Wing * V + Side * S; return Q.Size() <= Rim(Q); };
	// Along one line towards the mouth: the first and the last place that is wood.
	auto Span = [&](float V, float& From, float& To)
	{
		const int32 N = 60; int32 First = -1, Last = -1;
		auto S = [&](int32 I) { return FMath::Lerp(Back, R, float(I) / N); };
		for (int32 I = 0; I <= N; I++) if (In(V, S(I))) { if (First < 0) First = I; Last = I; }
		if (First < 0) return false;
		auto Edge = [&](float Inside, float Outside) { for (int32 I = 0; I < 8; I++) { const float M = (Inside + Outside) * .5f; (In(V, M) ? Inside : Outside) = M; } return Inside; };
		From = First ? Edge(S(First), S(First - 1)) : Back;
		To = Last < N ? Edge(S(Last), S(Last + 1)) : R;
		return true;
	};
	float Ends[2] = { 0, 0 }, A, B;
	for (int32 E = 0; E < 2; E++)
	{
		const float Way = E ? 1.f : -1.f;
		for (int32 I = 100; I > 0; I--) if (Span(Way * R * I / 100.f, A, B)) { Ends[E] = Way * R * I / 100.f; break; }
	}
	FDynamicMesh3 M;
	M.EnableAttributes();
	auto* UV = M.Attributes()->PrimaryUV();
	for (int32 I = 0; I <= Across; I++)
	{
		const float V = FMath::Lerp(Ends[0], Ends[1], .5f - .5f * FMath::Cos(PI * I / Across));
		if (!Span(V, A, B)) A = B = Back;
		for (int32 K = 0; K <= Rows; K++)
		{
			const FVector2D Q = Wing * V + Side * FMath::Lerp(A, B, float(K) / Rows);
			const float Past = float(Q | Side) - Back, Rho = Q.Size() / FMath::Max(Rim(Q), .01f);
			const float Rough = K && K < Rows ? (FMath::PerlinNoise2D(Q * Size * .55) + .6f * FMath::PerlinNoise2D(Q * Size * 1.7)) * .3f / Size : 0.f;
			M.AppendVertex(FVector3d(CutAt.R + Q.X, CutAt.G + Q.Y, CutAt.B + (bUpper ? 1.f : -1.f) * CutWay.A * Past / CutWay.B + Rough * FMath::Min(1.f, Past * Size / 3.f)));
			const FVector2D To = Q.GetSafeNormal() * Rho * .5;
			UV->AppendElement(FVector2f(.5f + To.X, .5f + To.Y));
		}
	}
	auto Tri = [&](int32 P, int32 Q, int32 S)
	{
		const FIndex3i T = bUpper ? FIndex3i(P, Q, S) : FIndex3i(P, S, Q); // the upper one looks down, the lower one up
		const int32 Id = M.AppendTriangle(T);
		if (Id >= 0) UV->SetTriangle(Id, T);
	};
	for (int32 I = 0; I < Across; I++)
		for (int32 K = 0; K < Rows; K++)
		{
			const int32 P = I * (Rows + 1) + K, Q = P + Rows + 1;
			Tri(P, P + 1, Q + 1); Tri(P, Q + 1, Q);
		}
	FMeshNormals::InitializeOverlayToPerVertexNormals(M.Attributes()->PrimaryNormals());
	On->SetMesh(MoveTemp(M));
}

// The tree is whole again (or is a stump now): its own materials back, the wound forgotten.
void AWWResourceNode::Heal()
{
	for (int32 I = 0; I < Whole.Num() && I < Mesh->GetNumMaterials(); I++) if (Whole[I]) Mesh->SetMaterial(I, Whole[I]);
	Whole.Reset(); CutSkins.Reset(); CutSlots.Reset();
	if (StumpTop) { StumpTop->DestroyComponent(); StumpTop = nullptr; }
	if (bStump) // the trunk stands at its full height again
	{
		bStump = false;
		OnConstruction(GetActorTransform());
	}
	if (!bSpent) Blow = FVector::ZeroVector;
	for (auto& F : Faces) if (F) F->DestroyComponent();
	Faces.Reset();
	CutAt = CutWay = FLinearColor(0, 0, 0, 0);
}

void AWWResourceNode::Released()
{
	if (RequiredTool == EWWTool::Axe && !bSpent) Say(BarkSounds, GetActorLocation() + FVector(0, 0, 130), .28f, 1.4f);
}

// A stump is as wide as the trunk that stood on it, flare and all, whatever size the stump model was made.
void AWWResourceNode::Fit()
{
	if (!HasActorBegunPlay()) return;
	float Part = 1.f;
	if (bSpent && TrunkRadius > 0.f && Mesh->GetStaticMesh() == SpentMesh && SpentMesh)
		Part = FMath::Clamp(TrunkRadius * 1.9f / FMath::Max(1.f, float(FMath::Max(SpentMesh->GetBounds().BoxExtent.X, SpentMesh->GetBounds().BoxExtent.Y))), .05f, 1.f);
	SetActorScale3D(RestScale * Part);
	UE_LOG(LogTemp, Verbose, TEXT("GENESIS tree stump fit: part %.2f of scale %.2f, trunk %.1f, stump extent %s"), Part, RestScale.X, TrunkRadius, SpentMesh ? *SpentMesh->GetBounds().BoxExtent.ToString() : TEXT("-"));
}

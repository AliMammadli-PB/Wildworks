#include "WWResourceNode.h"
#include "EngineUtils.h"
#include "Engine/StaticMeshSocket.h"
#include "WWInventoryComponent.h"
#include "WWCharacter.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/CapsuleComponent.h"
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
	MulticastStruck(At);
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
		if (HitsLeft == 1) { Lean = 2.5f; Say(CrackSounds, GetActorLocation() + FVector(0, 0, 150), .45f, 1.25f); } // one blow from going: it hangs and creaks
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
static void WWPuff(AActor* Owner, FVector At, FLinearColor Color, float Size, int32 Count)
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
		P->SetWorldLocation(At + FMath::VRand() * Size * 22.f);
		P->SetWorldScale3D(FVector(Size * FMath::FRandRange(.22f, .4f)));
		if (auto* Skin = P->CreateDynamicMaterialInstance(0, Smoke))
		{
			Skin->SetScalarParameterValue("Born", Owner->GetWorld()->GetTimeSeconds() + I * .03f);
			Skin->SetScalarParameterValue("Life", FMath::FRandRange(1.f, 1.5f) * (Size > 1.5f ? 2.f : 1.f));
			Skin->SetScalarParameterValue("Grow", 55.f * Size);
			Skin->SetVectorParameterValue("Color", Color);
		}
		FTimerHandle Gone;
		Owner->GetWorldTimerManager().SetTimer(Gone, FTimerDelegate::CreateWeakLambda(P, [P] { P->DestroyComponent(); }), 3.4f, false);
	}
}

// Where a tree's foot meets the ground. Trees are planted a little into the earth, so the actor's own place is under it:
// a trunk hinged or let go from down there starts inside the ground, and the physics throws it out (18 m up, once).
static FVector WWFoot(const AActor* Tree, FVector Rest)
{
	FHitResult Floor;
	if (Tree->GetWorld()->LineTraceSingleByChannel(Floor, Rest + FVector(0, 0, 200), Rest - FVector(0, 0, 100), ECC_WorldStatic, FCollisionQueryParams(NAME_None, false, Tree)) && Floor.ImpactPoint.Z > Rest.Z)
		Rest.Z = Floor.ImpactPoint.Z;
	return Rest + FVector(0, 0, 3);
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

void AWWResourceNode::MulticastStruck_Implementation(FVector At)
{
	// The blow, the sound and the splinters are one moment, at the place the blade met the trunk.
	const bool bWood = RequiredTool == EWWTool::Axe;
	const FVector Where = At.IsZero() ? GetActorLocation() + FVector(0, 0, bWood ? 120.f : 60.f) : At;
	FVector Out = (Where - GetActorLocation()).GetSafeNormal2D();
	if (Out.IsZero()) Out = FVector::UpVector;
	Say(HitSounds, Where);
	Carve(At);
	Shake = 0.22f;
	SetActorTickEnabled(true);
	WWPuff(this, Where + Out * 6.f, bWood ? FLinearColor(.74f, .62f, .44f, .22f) : FLinearColor(.56f, .53f, .5f, .5f), bWood ? .5f : 1.f, bWood ? 2 : 4);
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
		// First the tree hangs on its last fibres and leans, slowly, the way it will go. Then it lets go of the stump and
		// from there it is a body like any other: gravity takes it, it meets whatever stands in its way, bounces and rolls
		// to rest. It lies beside its stump for a while and only then sinks away.
		const float Hang = .75f, Lie = 24.f, Sink = 4.f;
		Falling += Dt;
		if (!Body)
		{
			if (Falling < Hang)
			{
				const float Angle = Lean + (9.f - Lean) * FMath::Square(Falling / Hang);
				const FQuat Tip(FRotator(0, FallYaw, 0).RotateVector(FVector::RightVector), FMath::DegreesToRadians(Angle));
				SetActorRotation(Tip * RestRotation.Quaternion());
				return;
			}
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
		// The last fibres are a hinge: until it is seventy degrees over, the foot stays on the stump and the trunk turns
		// about it under its own weight, so it comes down where it was sent. Left free from the start, a pole kicks its
		// foot five metres back, takes another lane than the one picked for it and hangs in a neighbour for half a minute.
		if (Up.Z > .34f && Landed < 0.f && Falling < 8.f)
		{
			const FVector Arm = Up * (Body->GetScaledCapsuleHalfHeight() + 6.f);
			// .45: the crown is a sail, and the air under it slows a tree to about half of what a bare pole would do.
			const FVector Turn = Body->GetPhysicsAngularVelocityInRadians() + (Up ^ FVector::DownVector) * (.45f * 1.5f * 980.f / (2.f * Body->GetScaledCapsuleHalfHeight())) * Dt;
			Body->SetWorldLocation(WWFoot(this, RestLocation) + Arm, false, nullptr, ETeleportType::TeleportPhysics);
			Body->SetPhysicsAngularVelocityInRadians(Turn);
			Body->SetPhysicsLinearVelocity(Turn ^ Arm);
		}
		if (UE_LOG_ACTIVE(LogTemp, VeryVerbose) && FMath::Fmod(Falling, .5f) < Dt)
			UE_LOG(LogTemp, VeryVerbose, TEXT("GENESIS tree falling %.1f s: up %.2f, crown speed %.0f, middle %.0f cm from the stump and %.0f high, landed %.1f"), Falling, Up.Z, Speed, FVector::Dist2D(Body->GetComponentLocation(), RestLocation), Body->GetComponentLocation().Z - RestLocation.Z, Landed);
		if (Landed < 0.f && Falling > 14.f) Landed = 0.f; // hung up in something and never came down: it still has to end
		if (Landed >= 0.f)
		{
			Landed += Dt;
			if (Landed > Lie)
			{
				if (Body->IsSimulatingPhysics()) { Body->SetSimulatePhysics(false); Body->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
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
	if (StumpPart) { StumpPart->DestroyComponent(); StumpPart = nullptr; }
	ClearLog();
	Heal();
	Lean = 0.f;
	if (HasActorBegunPlay()) SetActorLocation(RestLocation);
	SetActorRotation(RestRotation);
	UStaticMesh* Show = bSpent ? SpentMesh.Get() : FullMesh.Get();
	if (Show) Mesh->SetStaticMesh(Show);
	Fit();
	Mesh->SetVisibility(Show != nullptr);
	Mesh->SetCollisionEnabled(Show ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
}

void AWWResourceNode::ClearLog()
{
	for (auto& F : Faces) if (F) F->DestroyComponent();
	Faces.Reset();
	if (Log) { Log->DestroyComponent(); Log = nullptr; }
	if (Body) { Body->DestroyComponent(); Body = nullptr; }
}

// The trunk parts from the stump. The actor becomes the stump where it always stood; the tree that was drawn is handed
// to a capsule as long and as thick as the trunk, which the physics engine owns from here on.
// ponytail: each machine topples its own copy, so two players can see the trunk come to rest a little differently.
// For co-op replicate the body's resting transform once it sleeps.
void AWWResourceNode::Release()
{
	if (!FullMesh) return;
	const FTransform Stood = GetActorTransform(); // leaning already
	const FVector Scale = Stood.GetScale3D(), Up = Stood.GetUnitAxis(EAxis::Z);
	const float Tall = FullMesh->GetBounds().BoxExtent.Z * 2.f * Scale.Z;
	const float Thick = FMath::Max(TrunkRadius * Scale.X * 1.15f, 14.f), Half = FMath::Max(Tall * .5f, Thick + 1.f);
	Log = NewObject<UStaticMeshComponent>(this);
	Log->SetStaticMesh(FullMesh);
	for (int32 I = 0; I < Mesh->GetNumMaterials(); I++) Log->SetMaterial(I, Mesh->GetMaterial(I)); // the notch goes with the trunk
	TArray<TObjectPtr<UStaticMeshComponent>> Wound = Faces;
	Faces.Reset();
	Heal(); // the stump gets its own materials back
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
	Body->SetWorldTransform(FTransform(Stood.GetRotation(), WWFoot(this, Stood.GetLocation()) + Up * (Half + 6.f)));
	Log->SetupAttachment(Body);
	Log->RegisterComponent();
	Log->SetWorldTransform(Stood);
	Log->AttachToComponent(Body, FAttachmentTransformRules::KeepWorldTransform);
	for (auto& F : Wound) if (F) F->AttachToComponent(Log, FAttachmentTransformRules::KeepWorldTransform);
	Faces = Wound;
	// The actor is the stump from now on. It does not push the trunk that is leaving it.
	SetActorRotation(RestRotation);
	if (SpentMesh) Mesh->SetStaticMesh(SpentMesh);
	Fit();
	Mesh->SetVisibility(SpentMesh != nullptr);
	Mesh->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Body->SetSimulatePhysics(true);
	Body->SetMassOverrideInKg(NAME_None, FMath::Clamp(Tall * Thick * .02f, 250.f, 1800.f));
	Body->SetAngularDamping(.45f);
	Body->SetLinearDamping(.05f);
	Body->SetNotifyRigidBodyCollision(true);
	Body->OnComponentHit.AddDynamic(this, &AWWResourceNode::LogHit);
	// It is already going over: carry that turn on, about the foot of the trunk.
	const FVector Axis = FRotator(0, FallYaw, 0).RotateVector(FVector::RightVector), Spin = Axis * .3f;
	Body->SetPhysicsAngularVelocityInRadians(Spin);
	Body->SetPhysicsLinearVelocity(Spin ^ (Up * Half));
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
	for (float Far : { -.5f, 0.f, .5f })
	{
		const FVector At = Middle + Up * Far * Half + FVector(0, 0, 30);
		Throw(At, FVector::UpVector, 5, FLinearColor(.12f, .075f, .045f), .5f, 1.4f, 260.f, 2.6f);
		Throw(At, FVector::UpVector, 8, FLinearColor(.2f, .27f, .1f), .08f, .25f, 320.f, 1.8f);
		WWPuff(this, At - FVector(0, 0, 20), FLinearColor(.5f, .43f, .32f, .45f), 2.4f, 3); // the ground answers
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
void AWWResourceNode::Carve(FVector At)
{
	if (RequiredTool != EWWTool::Axe || bSpent || At.IsZero() || !Mesh->GetStaticMesh()) return;
	const FTransform T = Mesh->GetComponentTransform();
	const float Size = FMath::Max(T.GetScale3D().X, .01f);
	if (Whole.IsEmpty())
	{
		// The trunk's axis and thickness are the collision's, which were measured from the mesh.
		const FVector Blow = T.InverseTransformPosition(At), Heart(Trunk->GetRelativeLocation().X, Trunk->GetRelativeLocation().Y, Blow.Z);
		const FVector Side = (Blow - Heart).GetSafeNormal2D();
		if (Side.IsZero()) return;
		CutAt = FLinearColor(Heart.X, Heart.Y, Heart.Z, FMath::Max(TrunkRadius, 6.f));
		CutWay = FLinearColor(Side.X, Side.Y, 0, 0);
		bool Any = false;
		for (int32 I = 0; I < Mesh->GetNumMaterials(); I++)
		{
			UMaterialInterface* Was = Mesh->GetMaterial(I);
			Whole.Add(Was);
			const FString Twin = Was ? Was->GetOutermost()->GetName() + TEXT("_Cut") : FString();
			UMaterialInterface* Cut = !Twin.IsEmpty() && FPackageName::DoesPackageExist(Twin) ? LoadObject<UMaterialInterface>(nullptr, *(Twin + TEXT(".") + FPackageName::GetShortName(Twin))) : nullptr;
			if (!Cut) continue;
			CutSkins.Add(Mesh->CreateDynamicMaterialInstance(I, Cut));
			Any = true;
		}
		UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
		UMaterialInterface* Wood = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Props/FX/M_NotchWood.M_NotchWood"));
		if (!Any || !Plane || !Wood) { Heal(); Whole.Add(nullptr); return; } // this kind of tree has no twin: the old painted mark stays in charge
		for (int32 I = 0; I < 2; I++)
		{
			auto* F = NewObject<UStaticMeshComponent>(this);
			F->SetStaticMesh(Plane);
			F->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			F->SetCastShadow(false);
			F->SetupAttachment(Mesh);
			F->RegisterComponent();
			F->CreateDynamicMaterialInstance(0, Wood);
			Faces.Add(F);
		}
	}
	if (Faces.Num() < 2) return;
	const float R = CutAt.A, Done = 1.f - float(FMath::Max(HitsLeft - 1, 0)) / FMath::Max(Hits, 1);
	const float Deep = R * (.4f + 1.2f * Done), Tall = 1.5f / Size + Deep * .4f; // the last blow leaves a fifth of the trunk holding
	CutWay.B = Deep; CutWay.A = Tall;
	for (auto& Skin : CutSkins) if (Skin) { Skin->SetVectorParameterValue("CutAt", CutAt); Skin->SetVectorParameterValue("CutWay", CutWay); }
	UE_LOG(LogTemp, Verbose, TEXT("GENESIS tree notch on %s: heart %.1f %.1f %.1f radius %.1f, from %.2f %.2f, deep %.1f tall %.1f, %d skins, shown %s"), *GetName(), CutAt.R, CutAt.G, CutAt.B, CutAt.A, CutWay.R, CutWay.G, CutWay.B, CutWay.A, CutSkins.Num(), *GetNameSafe(Mesh->GetMaterial(1)));
	// The two faces meet at the back of the wedge and open towards the bark, a little past it; their material trims them to the trunk.
	const FVector Heart(CutAt.R, CutAt.G, CutAt.B), Side(CutWay.R, CutWay.G, 0), Across = FVector::UpVector ^ Side;
	const float Run = Deep + R * .3f, Wide = R * 2.6f;
	for (int32 I = 0; I < 2; I++)
	{
		const FVector Along = Side * Run + FVector(0, 0, (I ? -1.f : 1.f) * Tall * Run / Deep);
		Faces[I]->SetRelativeTransform(FTransform(FRotationMatrix::MakeFromXY(Along, Across).ToQuat(), Heart + Side * (R - Deep) + Along * .5f, FVector(Along.Size() / 100.f, Wide / 100.f, 1.f)));
		if (auto* Skin = Cast<UMaterialInstanceDynamic>(Faces[I]->GetMaterial(0))) Skin->SetVectorParameterValue("Face", FLinearColor(R - Deep, Run, Wide, R));
	}
}

// The tree is whole again (or is a stump now): its own materials back, the wound forgotten.
void AWWResourceNode::Heal()
{
	for (int32 I = 0; I < Whole.Num() && I < Mesh->GetNumMaterials(); I++) if (Whole[I]) Mesh->SetMaterial(I, Whole[I]);
	Whole.Reset(); CutSkins.Reset();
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

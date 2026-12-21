#include "WWResourceNode.h"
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
	Trunk->SetCapsuleSize(FMath::Max(TrunkRadius, 1.f), 200.f);
	Trunk->SetRelativeLocation(FVector(0, 0, 200));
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
	RestLocation = GetActorLocation();
	// Real recordings (BigSoundBank, CC0; Tools/chop_audio.py): an axe on a log, a tree coming down.
	HitSounds = RequiredTool == EWWTool::Axe ? WWLoadSounds(TEXT("chop_hit"), 12) : WWLoadSounds(TEXT("impact_mining"), 5);
	BarkSounds = WWLoadSounds(TEXT("chop_bark"), 4);
	CrackSounds = WWLoadSounds(TEXT("chop_crack"), 1);
	BranchSounds = WWLoadSounds(TEXT("chop_branch"), 3);
	FallSounds = WWLoadSounds(TEXT("chop_thud"), 1);
	LeafSounds = WWLoadSounds(TEXT("nox_brush"), 9);
}

bool AWWResourceNode::Hit(UWWInventoryComponent* Harvester, EWWTool Tool, FVector From, FVector At)
{
	if (!HasAuthority() || !Harvester || bSpent || Tool != RequiredTool) return false;
	Harvester->Add(Item, YieldPerHit);
	MulticastStruck(At);
	if (--HitsLeft <= 0)
	{
		FallYaw = (GetActorLocation() - From).GetSafeNormal2D().Rotation().Yaw; // away from whoever cut it
		bSpent = true;
		OnRep_Spent();
		FTimerHandle T;
		GetWorldTimerManager().SetTimer(T, this, &AWWResourceNode::Regrow, RegrowSeconds);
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
	Shake = 0.22f;
	SetActorTickEnabled(true);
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
		const float Before = Falling, Lie = 24.f, Sink = 4.f;
		Falling += Dt;
		const float T = FMath::Min(Falling / FallSeconds, 1.f), After = Falling - FallSeconds;
		// It leans as if unsure, then goes with its whole weight. On the ground it bounces once, lies there for a while
		// beside its stump, and only then sinks away.
		float Angle = LandingAngle * FMath::Pow(T, 2.6f);
		if (After > 0.f) Angle = LandingAngle - 4.f * FMath::Exp(-After * 5.f) * FMath::Abs(FMath::Sin(After * 9.f));
		const FQuat Tip(FRotator(0, FallYaw, 0).RotateVector(FVector::RightVector), FMath::DegreesToRadians(Angle));
		SetActorRotation(Tip * RestRotation.Quaternion());
		const FVector Crown = Mesh->Bounds.Origin;
		if (Before < FallSeconds * .6f && Falling >= FallSeconds * .6f) Say(BranchSounds, Crown, .8f);
		if (Before < FallSeconds && After >= 0.f)
		{
			Say(FallSounds, Crown, 1.5f);
			Say(LeafSounds, Crown, 1.3f, .8f);
			Say(BranchSounds, Crown, .9f, .9f);
			const FVector Along = FRotator(0, FallYaw, 0).Vector();
			for (float Far : { -.5f, 0.f, .5f })   // bark, twigs and dust jump along the trunk
			{
				const FVector At = Crown + Along * Far * Mesh->Bounds.SphereRadius + FVector(0, 0, 30);
				Throw(At, FVector::UpVector, 5, FLinearColor(.12f, .075f, .045f), .5f, 1.4f, 260.f, 2.6f);
				Throw(At, FVector::UpVector, 8, FLinearColor(.2f, .27f, .1f), .08f, .25f, 320.f, 1.8f);
			}
			// The ground jumps under anyone standing close when the trunk lands.
			if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
				if (AWWCharacter* C = Cast<AWWCharacter>(PC->GetPawn()); C && FVector::Dist(C->GetActorLocation(), GetActorLocation()) < 2500.f)
					C->Jolt(9.f);
		}
		if (After > Lie) SetActorLocation(RestLocation - FVector(0, 0, 420.f * FMath::Square((After - Lie) / Sink)));
		if (After > Lie + Sink)
		{
			Falling = -1.f;
			ShowSpent();
		}
		return;
	}
	if (Shake > 0.f)
	{
		Shake -= Dt;
		const float A = FMath::Max(Shake, 0.f) * 5.f; // degrees, dying away
		SetActorRotation(RestRotation + FRotator(FMath::Sin(Shake * 90.f) * A, 0, FMath::Cos(Shake * 70.f) * A));
		return;
	}
	SetActorRotation(RestRotation);
	SetActorTickEnabled(false);
}

void AWWResourceNode::Regrow()
{
	HitsLeft = Hits;
	bSpent = false;
	OnRep_Spent();
}

void AWWResourceNode::OnRep_Spent()
{
	Trunk->SetCollisionEnabled(!bSpent && TrunkRadius > 0.f ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	if (bSpent && FallSeconds > 0.f && HasActorBegunPlay() && GetGameTimeSinceCreation() > 1.f)
	{
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision); // a falling tree does not block or get chopped
		Shake = 0.f;
		Falling = 0.f;
  // Sample the downslope as well as the uphill side. Stop at the first support along the trunk.
  const FVector Along=FRotator(0,FallYaw,0).Vector();
  const double Length=Mesh->Bounds.BoxExtent.Z*1.65;
  FCollisionQueryParams Query(NAME_None,false,this);
  Query.AddIgnoredActor(GetWorld()->GetFirstPlayerController()?GetWorld()->GetFirstPlayerController()->GetPawn():nullptr);
  double Highest=-1.e6;
  for(int I=2;I<=10;++I)
  {
   const double Distance=Length*I/10.;
   const FVector Point=RestLocation+Along*Distance;
   FHitResult Floor;
   if(GetWorld()->LineTraceSingleByChannel(Floor,Point+FVector(0,0,Distance+200),Point-FVector(0,0,Distance+500),ECC_WorldStatic,Query)
      &&Floor.ImpactNormal.Z>.5)
    Highest=FMath::Max(Highest,(Floor.ImpactPoint.Z-RestLocation.Z+TrunkRadius*.6)/FMath::Max(1.,Distance));
  }
  LandingAngle=Highest<-1.e5?87.f:float(FMath::Clamp(90.-FMath::RadiansToDegrees(FMath::Atan(Highest)),44.,140.));
		// The trunk cracks as it starts to go, and the stump is already there under it.
		Say(CrackSounds, GetActorLocation() + FVector(0, 0, 200), 1.4f);
		if (SpentMesh && !StumpPart)
		{
			StumpPart = NewObject<UStaticMeshComponent>(this);
			StumpPart->SetStaticMesh(SpentMesh);
			StumpPart->SetupAttachment(Mesh);
			StumpPart->SetUsingAbsoluteLocation(true); StumpPart->SetUsingAbsoluteRotation(true); StumpPart->SetUsingAbsoluteScale(true);
			StumpPart->RegisterComponent();
			StumpPart->SetWorldTransform(FTransform(RestRotation, RestLocation, GetActorScale3D()));
		}
		SetActorTickEnabled(true);
		return;
	}
	ShowSpent();
}

void AWWResourceNode::ShowSpent()
{
	if (StumpPart) { StumpPart->DestroyComponent(); StumpPart = nullptr; }
	if (HasActorBegunPlay()) SetActorLocation(RestLocation);
	SetActorRotation(RestRotation);
	UStaticMesh* Show = bSpent ? SpentMesh.Get() : FullMesh.Get();
	if (Show) Mesh->SetStaticMesh(Show);
	Mesh->SetVisibility(Show != nullptr);
	Mesh->SetCollisionEnabled(Show ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
}

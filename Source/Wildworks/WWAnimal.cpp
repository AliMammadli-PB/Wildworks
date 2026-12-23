#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWIsland.h"
#include "GenesisSession.h"
#include "WWSound.h"
#include "Animation/AnimationAsset.h"
#include "AnimationRuntime.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMeshActor.h"
#include "GameFramework/PlayerController.h"
#include "Net/UnrealNetwork.h"
#include "Sound/SoundBase.h"

TArray<TObjectPtr<USoundBase>> WWLoadSounds(const TCHAR* Prefix, int32 Count);

// Per kind: asset name, size against the model's own units, flee distance, walking and fleeing speed (cm/s),
// and the ground speed the run animation was made for at that size.
struct FWWAnimalDef { const TCHAR* Name; float Scale, Fear, Walk, Flee, Gait; const TCHAR* Rests[3]; };
static const FWWAnimalDef& Def(EWWAnimal Kind)
{
	static const FWWAnimalDef Defs[] = {
		{ TEXT("rabbit"), 0.029f, 450.f, 110.f, 620.f, 330.f, { TEXT("Idle"), TEXT("Look"), TEXT("Idle") } },
		{ TEXT("stag"), 0.33f, 900.f, 140.f, 900.f, 620.f, { TEXT("Idle"), TEXT("Look"), TEXT("Eat") } },
		{ TEXT("doe"), 0.30f, 900.f, 140.f, 900.f, 620.f, { TEXT("Idle"), TEXT("Look"), TEXT("Eat") } },
	};
	return Defs[int32(Kind)];
}

AWWAnimal::AWWAnimal()
{
	bReplicates = true;
	SetReplicateMovement(true);
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Body = CreateDefaultSubobject<USkeletalMeshComponent>("Body");
	Body->SetupAttachment(RootComponent);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision); // the blade finds them by their middle (UGenesisSession::Prey)
	Bulk = CreateDefaultSubobject<UCapsuleComponent>("Bulk");
	Bulk->SetupAttachment(RootComponent);
	Bulk->InitCapsuleSize(30.f, 60.f);
	Bulk->SetRelativeLocation(FVector(0, 0, 62));
	Bulk->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Bulk->SetCollisionObjectType(ECC_WorldDynamic);
	Bulk->SetCollisionResponseToAllChannels(ECR_Ignore);
	Bulk->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
}

void AWWAnimal::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AWWAnimal, Kind);
}

void AWWAnimal::BeginPlay()
{
	Super::BeginPlay();
	const FWWAnimalDef& D = Def(Kind);
	auto Asset = [&D](const TCHAR* Suffix) { return FString::Printf(TEXT("/Game/Props/%s/SkeletalMeshes/%s%s.%s%s"), D.Name, D.Name, Suffix, D.Name, Suffix); };
	if (USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *Asset(TEXT(""))))
	{
		Body->SetSkeletalMesh(Mesh);
		Body->SetRelativeScale3D(FVector(D.Scale));
		// Whichever way the model was drawn, turn it so its head leads along the actor's +X.
		const int32 Head = Mesh->GetRefSkeleton().FindBoneIndex("Head");
		if (Head != INDEX_NONE)
			Body->SetRelativeRotation(FRotator(0, -FAnimationRuntime::GetComponentSpaceTransformRefPose(Mesh->GetRefSkeleton(), Head).GetLocation().Rotation().Yaw, 0));
	}
	Run = LoadObject<UAnimationAsset>(nullptr, *Asset(TEXT("Run")));
	for (const TCHAR* Rest : D.Rests) Rests.Add(LoadObject<UAnimationAsset>(nullptr, *Asset(Rest)));
	Home = Goal = Last = GetActorLocation();
	bBold = bWild && Kind == EWWAnimal::Stag && FMath::RandBool();
	if (Kind == EWWAnimal::Rabbit) Bulk->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	else if (Kind == EWWAnimal::Stag) Snorts = WWLoadSounds(TEXT("stag_snort"), 3);
	Wait = FMath::FRandRange(0.f, 4.f);
}

// It blows through its nose before it comes, and the player is told once what that means.
void AWWAnimal::Snort(FName Why, APawn* To)
{
	if (!Snorts.IsEmpty()) WWSay(this, Snorts[FMath::RandHelper(Snorts.Num())], GetActorLocation() + GetActorForwardVector() * 60 + FVector(0, 0, 130), EWWReach::Step, 1.f, FMath::FRandRange(.92f, 1.06f));
	if (const auto* Man = Cast<AWWCharacter>(To); Man && Man->Genesis) Man->Genesis->Danger(Why, true);
}

bool AWWAnimal::Struck(FVector From)
{
	if (bDead) return false;
	if (++Wounds >= (Kind == EWWAnimal::Rabbit ? 1 : 3))
	{
		bDead = true;
		Bulk->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->Stop();
		return true;
	}
	if (bBold)
	{
		Rage = 7.f; // one that stood its ground turns on the hunter; any other runs, like a doe
		Wait = 0.f;
		return false;
	}
	Goal = GetActorLocation() + (GetActorLocation() - From).GetSafeNormal2D() * 1600.f;
	bFleeing = true;
	Wait = 0.f;
	Pace = Def(Kind).Flee * .6f;
	return false;
}

void AWWAnimal::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bDead)
	{
		// It goes down on its side, and is gone after a while.
		const float Was = FMath::Min(1.f, Lying / .45f);
		Lying += Dt;
		const float Now = FMath::Min(1.f, Lying / .45f);
		AddActorLocalRotation(FRotator(0, 0, 86.f * (Now * Now - Was * Was)));
		if (Lying > 25.f) Destroy();
		return;
	}
	const FWWAnimalDef& D = Def(Kind);
	FVector Loc = GetActorLocation();

	if (HasAuthority())
	{
		APawn* Foe = GetWorld()->GetFirstPlayerController() ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr;
		const float Gap = Foe ? FVector::Dist2D(Foe->GetActorLocation(), Loc) : 1.e6f;
		Shy = FMath::Max(0.f, Shy - Dt);
		const bool bStand = bBold && Shy <= 0.f && Rage <= 0.f && Gap < 1000.f;
		if (bStand)
		{
			// The warning: it stops and turns its antlers to the one who comes. Come nearer and it charges.
			Goal = Loc; Wait = .5f; bFleeing = false; Pace = 0.f;
			SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), FRotator(0, (Foe->GetActorLocation() - Loc).Rotation().Yaw, 0), Dt, 160.f));
			if (!bTold) { bTold = true; Snort("Stag", Foe); }
			if (Gap < 440.f) { Rage = 5.f; Snort(NAME_None, nullptr); }
		}
		else if (Gap > 1600.f) bTold = false;
		if (Rage > 0.f && Foe)
		{
			Rage -= Dt;
			Goal = Foe->GetActorLocation() + (Foe->GetActorLocation() - Loc).GetSafeNormal2D() * 300.f; // through, not up to
			bFleeing = true;
			Wait = 0.f;
			AWWCharacter* Man = Cast<AWWCharacter>(Foe);
			FCollisionQueryParams Way(NAME_None, false, this);
			if (Man) Way.AddIgnoredActor(Man);
			const bool bMet = Man && Gap < 150.f && Pace > 250.f && FMath::Abs(Man->GetActorLocation().Z - Loc.Z) < 220.f
				&& !GetWorld()->LineTraceTestByChannel(Loc + FVector(0, 0, 80), Man->GetActorLocation(), ECC_WorldStatic, Way); // antlers do not go through a wall
			if (bMet) Man->Hurt(20.f, (Man->GetActorLocation() - Loc).GetSafeNormal2D() * 620.f + FVector(0, 0, 260), Loc, "Stag");
			if (bMet || Rage <= 0.f)
			{
				Rage = 0.f; Shy = 25.f;
				Goal = Loc + GetActorForwardVector().GetSafeNormal2D() * 1800.f;
			}
		}
		// Bolt straight away from the nearest player who gets close.
		else if (!bStand) for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
			if (const APawn* P = It->Get() ? It->Get()->GetPawn() : nullptr; P && FVector::Dist2D(P->GetActorLocation(), Loc) < D.Fear * (Cast<AWWCharacter>(P) && CastChecked<AWWCharacter>(P)->Low() ? .2f : 1.f))
			{
				Goal = Loc + (Loc - P->GetActorLocation()).GetSafeNormal2D() * 1100.f;
				bFleeing = true;
				Wait = 0.f;
			}
		const FVector To = (Goal - Loc) * FVector(1, 1, 0);
		if ((Wait -= Dt) > 0.f) {}
		else if (To.Size() < 70.f)
		{
			bFleeing = false;
			Pace = 0.f;
			Wait = FMath::FRandRange(1.f, 6.f);
			Goal = Home + FVector(FMath::FRandRange(-1200.f, 1200.f), FMath::FRandRange(-1200.f, 1200.f), 0);
		}
		else
		{
			// It gathers speed and loses it, turns in an arc, and goes the way it faces: no sliding sideways to the goal.
			Pace = FMath::FInterpConstantTo(Pace, bFleeing ? D.Flee : FMath::Min(D.Walk, To.Size() + 40.f), Dt, bFleeing ? D.Flee * 2.2f : D.Walk * 1.6f);
			const float Yaw = FMath::FixedTurn(GetActorRotation().Yaw, To.Rotation().Yaw, (Rage > 0.f ? 105.f : bFleeing ? 400.f : 170.f) * Dt /* a charge can be sidestepped */);
			const FVector Dir = FRotator(0, Yaw, 0).Vector();
			Loc += Dir * Pace * Dt;
			FHitResult Ground; // keep its feet on the terrain; a tree or a machine in the way sends it somewhere else
			FCollisionQueryParams Params;
			Params.AddIgnoredActor(this);
			const auto* Isle = AWWIsland::Of(this);
			if (GetWorld()->LineTraceSingleByChannel(Ground, Loc + FVector(0, 0, 400), Loc - FVector(0, 0, 800), ECC_Visibility, Params)
				&& Ground.GetActor() && (bWild ? Ground.GetActor()->GetClass()->GetName().Contains(TEXT("Landscape")) : Ground.GetActor()->IsA<AStaticMeshActor>()) && Ground.ImpactNormal.Z > 0.6f
				&& (!Isle || Isle->Depth(Ground.ImpactPoint) < 35.f)) // and it does not go into deep water
			{
				Loc.Z = Ground.ImpactPoint.Z;
				// The body lies along the slope it stands on.
				FRotator Lie = FMath::RInterpTo(GetActorRotation(), FRotationMatrix::MakeFromZX(Ground.ImpactNormal, Dir).Rotator(), Dt, 5.f);
				Lie.Yaw = Yaw;
				SetActorLocationAndRotation(Loc, Lie);
			}
			else Goal = Loc;
		}
	}

	// Animation follows what the animal is seen to do, on every machine: the run cycle keeps pace with the ground
	// covered, and after a stop it stands, looks around or grazes.
	// ponytail: walking is the run cycle slowed down (the models have no walk); add walk cycles when there is art.
	if (bWild) // far ones think five times a second
	{
		const APawn* Near = GetWorld()->GetFirstPlayerController() ? GetWorld()->GetFirstPlayerController()->GetPawn() : nullptr;
		SetActorTickInterval(Near && FVector::DistSquared2D(Near->GetActorLocation(), Loc) > 9000.f * 9000.f ? .2f : 0.f);
	}
	const float Speed = Dt > 0.f ? FVector::Dist2D(GetActorLocation(), Last) / Dt : 0.f;
	Last = GetActorLocation();
	Still = Speed > 15.f ? 0.f : Still + Dt;
	UAnimationAsset* Want = Still < 0.25f ? Run.Get() : Playing != Run && Playing ? Playing.Get() : Rests[FMath::RandHelper(Rests.Num())].Get();
	if (Want && Want != Playing)
	{
		Body->PlayAnimation(Want, true);
		Playing = Want;
	}
	Body->SetPlayRate(Playing == Run ? FMath::Clamp(Speed / D.Gait, 0.45f, 1.6f) : 1.f);
}

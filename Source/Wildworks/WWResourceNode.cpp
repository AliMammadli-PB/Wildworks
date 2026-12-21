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
	HitSounds = WWLoadSounds(RequiredTool == EWWTool::Axe ? TEXT("impact_wood_medium") : TEXT("impact_mining"), 5);
	FallSounds = WWLoadSounds(TEXT("impact_wood_heavy"), 5);
}

bool AWWResourceNode::Hit(UWWInventoryComponent* Harvester, EWWTool Tool, FVector From)
{
	if (!HasAuthority() || !Harvester || bSpent || Tool != RequiredTool) return false;
	Harvester->Add(Item, YieldPerHit);
	MulticastStruck();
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

void AWWResourceNode::MulticastStruck_Implementation()
{
	if (!HitSounds.IsEmpty())
		UGameplayStatics::PlaySoundAtLocation(this, HitSounds[FMath::RandHelper(HitSounds.Num())], GetActorLocation() + FVector(0, 0, 120), 1.f, FMath::FRandRange(0.9f, 1.1f));
	Shake = 0.22f;
	SetActorTickEnabled(true);

	// Chips fly off where the blade bit: wood from a trunk, grit from a rock. They bounce and are gone in a moment.
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	const bool bWood = RequiredTool == EWWTool::Axe;
	for (int32 i = 0; Cube && Base && i < 7; ++i)
	{
		UStaticMeshComponent* Chip = NewObject<UStaticMeshComponent>(this);
		Chip->SetStaticMesh(Cube);
		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, Chip);
		M->SetVectorParameterValue("Color", bWood ? FLinearColor(0.55f, 0.38f, 0.2f) : FLinearColor(0.3f, 0.3f, 0.3f));
		Chip->SetMaterial(0, M);
		Chip->SetWorldLocation(GetActorLocation() + FVector(FMath::FRandRange(-35.f, 35.f), FMath::FRandRange(-35.f, 35.f), bWood ? 120.f : 60.f));
		Chip->SetWorldScale3D(FVector(FMath::FRandRange(0.03f, 0.07f), FMath::FRandRange(0.02f, 0.05f), 0.015f));
		Chip->SetCollisionProfileName("PhysicsActor");
		Chip->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		Chip->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
		Chip->SetCastShadow(false);
		Chip->RegisterComponent();
		Chip->SetSimulatePhysics(true);
		Chip->AddImpulse(FVector(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(0.6f, 1.6f)) * 260.f, NAME_None, true);
		FTimerHandle T;
		GetWorldTimerManager().SetTimer(T, FTimerDelegate::CreateWeakLambda(Chip, [Chip] { Chip->DestroyComponent(); }), 1.6f, false);
	}
}

void AWWResourceNode::Tick(float Dt)
{
	Super::Tick(Dt);
	if (Falling >= 0.f)
	{
		Falling += Dt;
		const float T = FMath::Min(Falling / FallSeconds, 1.f);
		// Tip about the base, slowly at first, towards FallYaw.
		const FQuat Tip(FRotator(0, FallYaw, 0).RotateVector(FVector::RightVector), FMath::DegreesToRadians(86.f * T * T * T));
		SetActorRotation(Tip * RestRotation.Quaternion());
		if (T >= 1.f)
		{
			if (!FallSounds.IsEmpty())
				UGameplayStatics::PlaySoundAtLocation(this, FallSounds[FMath::RandHelper(FallSounds.Num())], GetActorLocation(), 1.6f, 0.7f);
			// The ground jumps under anyone standing close when the trunk lands.
			if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
				if (AWWCharacter* C = Cast<AWWCharacter>(PC->GetPawn()); C && FVector::Dist(C->GetActorLocation(), GetActorLocation()) < 2500.f)
					C->Jolt(9.f);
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
		// The trunk groans as it starts to go.
		const int32 Which = FMath::RandHelper(3);
		if (USoundBase* Creak = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Audio/creak_%03d.creak_%03d"), Which, Which)))
			UGameplayStatics::PlaySoundAtLocation(this, Creak, GetActorLocation() + FVector(0, 0, 300), 1.5f, 0.8f);
		SetActorTickEnabled(true);
		return;
	}
	ShowSpent();
}

void AWWResourceNode::ShowSpent()
{
	SetActorRotation(RestRotation);
	UStaticMesh* Show = bSpent ? SpentMesh.Get() : FullMesh.Get();
	if (Show) Mesh->SetStaticMesh(Show);
	Mesh->SetVisibility(Show != nullptr);
	Mesh->SetCollisionEnabled(Show ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
}

#include "WWMachine.h"
#include "WWGameState.h"
#include "WWResourceNode.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "TimerManager.h"

AWWMachine::AWWMachine()
{
	bReplicates = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>("Mesh");
	RootComponent = Mesh;
	Mesh->SetMobility(EComponentMobility::Movable); // its mesh is chosen at run time
	Blocker = CreateDefaultSubobject<UBoxComponent>("Blocker");
	Blocker->SetupAttachment(Mesh);
	Blocker->SetCollisionProfileName("BlockAll");
	Belt = CreateDefaultSubobject<UStaticMeshComponent>("Belt");
	Belt->SetupAttachment(Mesh);
	Belt->SetUsingAbsoluteLocation(true);
	Belt->SetUsingAbsoluteRotation(true);
	Belt->SetUsingAbsoluteScale(true);
	Belt->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Belt->SetVisibility(false);
	Parcel = CreateDefaultSubobject<UStaticMeshComponent>("Parcel");
	Parcel->SetupAttachment(Mesh);
	Parcel->SetUsingAbsoluteLocation(true);
	Parcel->SetUsingAbsoluteRotation(true);
	Parcel->SetUsingAbsoluteScale(true);
	Parcel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Parcel->SetVisibility(false);
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false; // only while a belt runs
}

void AWWMachine::OnRep_Delivery()
{
	Travel = 0.f;
	SetActorTickEnabled(true);
}

void AWWMachine::Tick(float Dt)
{
	Super::Tick(Dt);
	Travel = FMath::Min(1.f, Travel + Dt / 0.92f);
	if (!IsValid(Target) || Travel >= 1.f)
	{
		Parcel->SetVisibility(false);
		SetActorTickEnabled(false);
		return;
	}
	Parcel->SetVisibility(true);
	const FVector A = GetActorLocation() + FVector(0, 0, 60), B = Target->GetActorLocation() + FVector(0, 0, 60);
	Parcel->SetWorldLocation(FMath::Lerp(A, B, Travel));
}

void AWWMachine::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AWWMachine, Def);
	DOREPLIFETIME(AWWMachine, bUpgraded);
	DOREPLIFETIME(AWWMachine, In);
	DOREPLIFETIME(AWWMachine, Out);
	DOREPLIFETIME(AWWMachine, State);
	DOREPLIFETIME(AWWMachine, Earned);
	DOREPLIFETIME(AWWMachine, Target);
	DOREPLIFETIME(AWWMachine, Deliveries);
}

void AWWMachine::BeginPlay()
{
	Super::BeginPlay();
	OnRep_Def();
	if (!HasAuthority() || !WWRules::Machines().IsValidIndex(Def)) return;
	if (Info().Kind == EWWMachineKind::Extract)
		for (TActorIterator<AWWResourceNode> It(GetWorld()); It; ++It)
			Nearby += It->Item == Info().Item && FVector::Dist2D(It->GetActorLocation(), GetActorLocation()) <= WWRules::ExtractRange;
	FTimerHandle T;
	GetWorldTimerManager().SetTimer(T, this, &AWWMachine::Work, 1.f, true);
}

void AWWMachine::OnRep_Def()
{
	if (!WWRules::Machines().IsValidIndex(Def)) return;
	const FWWMachineDef& D = Info();
	UStaticMesh* M = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Props/%s/StaticMeshes/%s.%s"), D.Mesh, D.Mesh, D.Mesh));
	Mesh->SetStaticMesh(M);
	SetActorScale3D(FVector(D.Scale));
	if (M)
	{
		Blocker->SetBoxExtent(M->GetBounds().BoxExtent);
		Blocker->SetRelativeLocation(M->GetBounds().Origin);
	}
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	Belt->SetStaticMesh(Cube);
	Parcel->SetStaticMesh(Cube);
	Parcel->SetWorldScale3D(FVector(0.22f));
}

// Rebuild the belt when routing changes.
void AWWMachine::OnRep_Target()
{
	Belt->SetVisibility(Target != nullptr);
	SetActorTickEnabled(Target && Travel < 1.f);
	Parcel->SetVisibility(false);
	if (!Target) return;
	const FVector A = GetActorLocation() + FVector(0, 0, 45), B = Target->GetActorLocation() + FVector(0, 0, 45);
	Belt->SetWorldLocationAndRotation((A + B) / 2, (B - A).Rotation());
	Belt->SetWorldScale3D(FVector((B - A).Size() / 100.f, 0.3f, 0.06f));
}

bool AWWMachine::Takes(FName Item) const
{
	if (Info().Kind == EWWMachineKind::Sell || Info().Kind == EWWMachineKind::Store) return WWRules::Price(Item) > 0;
	const FWWRecipe* R = Info().Kind == EWWMachineKind::Craft ? WWRules::RecipeFor(Info().Item) : nullptr;
	return R && R->Inputs.ContainsByPredicate([&](const FWWIngredient& I) { return I.Item == Item; });
}

void AWWMachine::Work()
{
	const FWWMachineDef& D = Info();
	AWWGameState* GS = GetWorld()->GetGameState<AWWGameState>();
	if (++Ticks >= CycleSeconds())
	{
		Ticks = 0;
		const bool bFull = WWStacks::Count(Out, D.Item) >= WWRules::MachineCap;
		if (D.Kind == EWWMachineKind::Extract)
		{
			State = !Nearby ? EWWMachineState::NoResource : bFull ? EWWMachineState::Full : EWWMachineState::Working;
			if (State == EWWMachineState::Working) WWStacks::Add(Out, D.Item, 1);
		}
		else if (const FWWRecipe* R = D.Kind == EWWMachineKind::Craft ? WWRules::RecipeFor(D.Item) : nullptr)
		{
			const bool bShort = R->Inputs.ContainsByPredicate([&](const FWWIngredient& I) { return WWStacks::Count(In, I.Item) < I.Count; });
			State = bShort ? EWWMachineState::Waiting : bFull ? EWWMachineState::Full : EWWMachineState::Working;
			if (State == EWWMachineState::Working)
			{
				for (const FWWIngredient& I : R->Inputs) WWStacks::Add(In, I.Item, -I.Count);
				WWStacks::Add(Out, D.Item, 1);
			}
		}
		else if (GS && D.Kind == EWWMachineKind::Sell)
		{
			int32 Gain = 0;
			for (const FWWStack& S : In) Gain += S.Count * WWRules::Price(S.Item);
			In.Reset();
			State = Gain ? EWWMachineState::Working : EWWMachineState::Waiting;
			GS->Money += Gain;
			Earned += Gain;
			if (Gain) GS->Evaluate(nullptr);
		}
	}

	// Hand one item a second to the nearest machine that uses what this one makes.
	// ponytail: looks at every machine each second; keep a list per link if factories reach the hundreds
	AWWMachine* Best = nullptr;
	if (D.Kind == EWWMachineKind::Extract || D.Kind == EWWMachineKind::Craft)
		for (TActorIterator<AWWMachine> It(GetWorld()); It; ++It)
		{
			if (*It == this || !WWRules::Machines().IsValidIndex(It->Def) || !It->Takes(D.Item)) continue;
			const double Dist = FVector::DistSquared(It->GetActorLocation(), GetActorLocation());
			if (Dist > FMath::Square(WWRules::LinkRange) || WWStacks::Count(It->In, D.Item) >= It->Cap()) continue;
			if (!Best || Dist < FVector::DistSquared(Best->GetActorLocation(), GetActorLocation())) Best = *It;
		}
	if (Best && WWStacks::Add(Out, D.Item, -1))
	{
		WWStacks::Add(Best->In, D.Item, 1);
		++Deliveries;
		OnRep_Delivery();
	}
	if (Target != Best)
	{
		Target = Best;
		OnRep_Target();
	}
}

void AWWMachine::Use(int32 Index, UWWInventoryComponent* Inv)
{
	AWWGameState* GS = GetWorld()->GetGameState<AWWGameState>();
	if (!HasAuthority() || !Inv || !GS) return;
	auto Give = [Inv](TArray<FWWStack>& From)
	{
		for (const FWWStack& S : From) Inv->Add(S.Item, S.Count);
		From.Reset();
	};

	if (Index == 0) Give(Info().Kind == EWWMachineKind::Store ? In : Out); // a storage crate hands back what it keeps
	else if (Index == 1)
	{
		const TArray<FWWStack> Pack = Inv->GetStacks(); // a copy: the pack changes as we take from it
		for (const FWWStack& S : Pack)
		{
			const int32 N = FMath::Min(S.Count, Cap() - WWStacks::Count(In, S.Item));
			if (Takes(S.Item) && N > 0 && Inv->Add(S.Item, -N)) WWStacks::Add(In, S.Item, N);
		}
	}
	else if (Index == 2)
	{
		Give(In);
		Give(Out);
		for (const FWWIngredient& I : Info().Cost) Inv->Add(I.Item, I.Count);
		GS->Money += Info().Marks + (bUpgraded ? UpgradeCost : 0);
		Destroy();
	}
	else if (Index == 3 && !bUpgraded && Info().Kind != EWWMachineKind::Store && GS->Money >= UpgradeCost)
	{
		GS->Money -= UpgradeCost;
		bUpgraded = true;
	}
	GS->Evaluate(Inv);
}

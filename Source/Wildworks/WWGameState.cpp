#include "WWGameState.h"
#include "WWGameMode.h"
#include "WWInventoryComponent.h"
#include "WWRules.h"
#include "Net/UnrealNetwork.h"
#include "Components/DirectionalLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "EngineUtils.h"

AWWGameState::AWWGameState() { PrimaryActorTick.bCanEverTick = true; }

// One full day takes 24 minutes and the game starts at eight in the morning.
float AWWGameState::Hour() const { return FMath::Fmod(8.f + GetServerWorldTimeSeconds() / 60.f, 24.f); }

// The level's one directional light is the sun by day and a dim blue moon by night, so the forest is never pitch black.
void AWWGameState::Tick(float Dt)
{
	Super::Tick(Dt);
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
	{
		UDirectionalLightComponent* L = Cast<UDirectionalLightComponent>(It->GetLightComponent());
		if (!L) continue;
		if (L->Mobility != EComponentMobility::Movable) L->SetMobility(EComponentMobility::Movable);
		// The sun moves in half-degree steps (every two seconds), not every frame: each move makes the renderer
		// redraw every cached shadow in the valley, and doing that every frame halves the frame rate.
		const float Height = FMath::RoundToFloat((Hour() - 6.f) * 15.f * 2.f) / 2.f; // degrees above the eastern horizon: 0 at 06:00, 90 at noon, 180 at 18:00
		static const bool bHold = FParse::Param(FCommandLine::Get(), TEXT("wwnosun")); // dev: the sun stands still, to measure what its steps cost
		if (Height == SunHeight || (bHold && SunHeight > -1000.f)) break;
		SunHeight = Height;
		const bool bDay = Height >= 0.f && Height <= 180.f;
		const float Up = FMath::Sin(FMath::DegreesToRadians(bDay ? Height : Height - 180.f)); // 0 at the horizon, 1 overhead
		It->SetActorRotation(FRotator(bDay ? -Height : -(Height - 180.f), 40.f, 0.f));
		L->SetIntensity((bDay ? 7.f : 0.35f) * FMath::Clamp(Up * 5.f, 0.f, 1.f));
		L->SetLightColor(bDay ? FLinearColor(1.f, FMath::Lerp(0.62f, 0.96f, Up), FMath::Lerp(0.38f, 0.9f, Up)) : FLinearColor(0.55f, 0.68f, 1.f));
		break;
	}
}

void AWWGameState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AWWGameState, Money);
	DOREPLIFETIME(AWWGameState, Objective);
	DOREPLIFETIME(AWWGameState, bBeaconRepaired);
}

void AWWGameState::Evaluate(const UWWInventoryComponent* Inv)
{
	if (!HasAuthority()) return;

	auto Met = [&](int32 Index)
	{
		switch (Index)
		{
		case 0: return Inv && Inv->CountOf("Wood") >= 10;
		case 1: return Inv && Inv->CountOf("Plank") >= 4;
		case 2: return Money >= 30;
		case 3: return Inv && Inv->CountOf("Stone") >= 8 && Inv->CountOf("IronOre") >= 6;
		case 4: return Inv && Inv->CountOf(WWRules::BeaconParts) >= 1;
		case 5: return bBeaconRepaired;
		default: return false;
		}
	};

	const int32 Before = Objective;
	while (Met(Objective)) ++Objective;
	if (Objective != Before)
		if (AWWGameMode* GM = GetWorld()->GetAuthGameMode<AWWGameMode>())
			GM->SaveNow();
}

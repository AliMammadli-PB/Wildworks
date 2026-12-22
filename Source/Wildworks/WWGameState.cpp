#include "WWGameState.h"
#include "WWGameMode.h"
#include "WWInventoryComponent.h"
#include "WWRules.h"
#include "Net/UnrealNetwork.h"
#include "Components/DirectionalLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Kismet/GameplayStatics.h"
#include "Camera/CameraComponent.h"
#include "WWCharacter.h"
#include "GenesisSession.h"
#include "EngineUtils.h"

AWWGameState::AWWGameState() { PrimaryActorTick.bCanEverTick = true; }

// One full day takes 72 minutes and the game starts at eight in the morning.
float AWWGameState::Hour() const
{
	// Genesis saves its clock; this world's own starts again at eight with every load, and the sun must follow the saved one.
	if (const auto* Player = Cast<AWWCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)); Player && Player->Genesis && Player->Genesis->S) return Player->Genesis->Hour();
	static float Skip = -1.f; // dev: -wwhour=21 starts the clock at nine in the evening
	if (Skip < 0.f) { Skip = 8.f; FParse::Value(FCommandLine::Get(), TEXT("wwhour="), Skip); }
	return FMath::Fmod(Skip + GetServerWorldTimeSeconds() / 180.f, 24.f);
}

// The level's one directional light is the sun by day and a dim blue moon by night, so the forest is never pitch black.
void AWWGameState::Tick(float Dt)
{
	Super::Tick(Dt);
	// Electric Dreams lights its sun in real-world units and its artists chose where it stands. The day there starts from
	// that placement (08:00) and turns from it, and brightness is a share of the map's own value, not a number of ours.
	if (GetWorld()->GetMapName().EndsWith(TEXT("ElectricDreams_Env")))
	{
		const float Turn = FMath::RoundToFloat((Hour() - 8.f + 24.f) * 15.f); // degrees the sky has turned since 08:00, in whole steps: one every 12 seconds. Each step redraws every shadow in the valley, and at a step every two seconds they never looked settled
		if (Turn == SunHeight) return;
		SunHeight = Turn;
		for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It) // every one: the map lights with more than a single sun
		{
			UDirectionalLightComponent* L = Cast<UDirectionalLightComponent>(It->GetLightComponent());
			if (!L) continue;
			FVector& Base = OwnSuns.FindOrAdd(*It, FVector(-1));
			if (Base.X < 0)
			{
				Base = FVector(L->Intensity, FMath::Clamp(-It->GetActorRotation().Pitch, 5.f, 175.f), It->GetActorRotation().Yaw);
				UE_LOG(LogTemp, Display, TEXT("WW sun %s: %.2f lux, %.0f deg up, heading %.0f, atmosphere %d"), *It->GetName(), Base.X, Base.Y, Base.Z, int32(L->IsUsedAsAtmosphereSunLight()));
				if (L->Mobility != EComponentMobility::Movable) L->SetMobility(EComponentMobility::Movable);
			}
			const float Height = FMath::Fmod(Base.Y + Turn, 360.f);
			const bool bDay = Height <= 180.f;
			const float Up = FMath::Sin(FMath::DegreesToRadians(bDay ? Height : Height - 180.f));
			It->SetActorRotation(FRotator(bDay ? -Height : -(Height - 180.f), Base.Z, 0.f));
			L->SetIntensity(Base.X * (bDay ? 1.f : 0.00002f) * FMath::Clamp(Up * 5.f, 0.f, 1.f)); // by night the same light is a moon: 2 lux
			// The eye of this map adapts to any light, so a moonlit forest would look like noon. By night the exposure is
			// held about a stop and a half under what moonlight needs: dark, with shapes still readable.
			// ponytail: a hard switch at dusk and dawn; blend the two bounds over the twilight if the pop is noticed.
			if (auto* Player = Cast<AWWCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
			{
				auto& View = Player->Camera->PostProcessSettings;
				View.bOverride_AutoExposureMinBrightness = View.bOverride_AutoExposureMaxBrightness = !bDay;
				View.AutoExposureMinBrightness = View.AutoExposureMaxBrightness = 1.5f; // 3 was pitch black in a test shot; this value is not yet looked at
			}
		}
		return;
	}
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
		// The moon takes over while the sun is still four degrees up and keeps between 35 degrees and overhead. Both used to
		// fade to nothing at the horizon: at six in the evening the screen was black for minutes.
		const bool bDay = Height >= 4.f && Height <= 176.f;
		const float Up = FMath::Sin(FMath::DegreesToRadians(Height)); // 0 at the horizon, 1 overhead
		const float Moon = 35.f + 110.f * FMath::Fmod(Height + 184.f, 360.f) / 188.f;
		It->SetActorRotation(FRotator(bDay ? -Height : -Moon, 40.f, 0.f));
		L->SetIntensity(bDay ? 7.f * FMath::Clamp(Up * 5.f, 0.f, 1.f) : 0.35f);
		L->SetLightColor(bDay ? FLinearColor(1.f, FMath::Lerp(0.62f, 0.96f, Up), FMath::Lerp(0.38f, 0.9f, Up)) : FLinearColor(0.55f, 0.68f, 1.f));
		// The eye may open only so far (EV100). Without a limit it makes noon of moonlight, and a fire burns out to white.
		// By day the light is always above it, so it needs no switch at dusk.
		if (auto* Player = Cast<AWWCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
		{
			static const float Asked = [] { float V = -99.f; FParse::Value(FCommandLine::Get(), TEXT("wwev="), V); return V; }(); // dev: -wwev=
			// Fir Vale's dark soil and closed wood give back a third of the light its sand-coloured ground did: half a stop more.
			const float Darkest = Asked > -99.f ? Asked : GetWorld()->GetMapName().EndsWith(TEXT("FirVale")) ? -1.7f : -1.2f;
			auto& View = Player->Camera->PostProcessSettings;
			View.bOverride_AutoExposureMinBrightness = true;
			View.AutoExposureMinBrightness = Darkest;
		}
		else SunHeight = -10000.f; // no eye yet: again next frame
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

#include "WWGameState.h"
#include "WWGameMode.h"
#include "WWInventoryComponent.h"
#include "WWRules.h"
#include "Net/UnrealNetwork.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "LandscapeProxy.h"
#include "Engine/SkyLight.h"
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
		const float Moon = 35.f + 110.f * FMath::Fmod(Height + 184.f, 360.f) / 188.f;
		// Britain is no place for a sun overhead: it climbs to 60 degrees and goes round by the south. At noon the light still
		// comes in between the trunks with long shadows, where a sun in the zenith lit nothing but the tops.
		static const bool bPlain = FParse::Param(FCommandLine::Get(), TEXT("wwplain")); // dev: the light as it was up to 0.6.0, to compare
		const float Turn = FMath::DegreesToRadians(Height), Lean = FMath::DegreesToRadians(bPlain ? 0.f : 30.f);
		const FVector Rise = FRotator(0.f, 0.f, 0.f).Vector(), South = FRotator(0.f, 90.f, 0.f).Vector(); // X is east, Y is south
		const FVector Way = Rise * FMath::Cos(Turn) + (FVector::UpVector * FMath::Cos(Lean) + South * FMath::Sin(Lean)) * FMath::Sin(Turn);
		const float Up = float(Way.Z); // 0 at the horizon, 1 overhead
		It->SetActorRotation(bDay ? (-Way).Rotation() : FRotator(-Moon, 180.f, 0.f));
		if (!bPlain && L->ContactShadowLength == 0.f)
		{
			L->ContactShadowLength = .018f; L->LightSourceAngle = .54f; L->MarkRenderStateDirty(); // a blade of grass and a twig meet their shadow; the sun's own half degree softens the far ones
			// The land itself throws none: in a low sun its own pixels drew a comb over sand and snow. What stands on it still does.
			for (TActorIterator<ALandscapeProxy> Land(GetWorld()); Land; ++Land)
				Land->ForEachComponent<UPrimitiveComponent>(false, [](UPrimitiveComponent* Piece) { if (!Piece->IsA<UInstancedStaticMeshComponent>()) Piece->SetCastContactShadow(false); });
		}
		Sun = L;
		SunFull = bDay ? 7.f * FMath::Clamp(Up * 5.f, 0.f, 1.f) : 0.35f;
		SunColor = bDay ? FLinearColor(1.f, FMath::Lerp(0.62f, 0.96f, Up), FMath::Lerp(0.38f, 0.9f, Up)) : FLinearColor(0.55f, 0.68f, 1.f);
		L->SetIntensity(SunFull * (1.f - .86f * GreyNow));
		L->SetLightColor(FMath::Lerp(SunColor, FLinearColor(.86f, .93f, 1.f), GreyNow));
		// The eye may open only so far (EV100). Without a limit it makes noon of moonlight, and a fire burns out to white.
		// By day the light is always above it, so it needs no switch at dusk.
		if (auto* Player = Cast<AWWCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
		{
			static const float Asked = [] { float V = -99.f; FParse::Value(FCommandLine::Get(), TEXT("wwev="), V); return V; }(); // dev: -wwev=
			// Fir Vale's dark soil and closed wood give back a third of the light its sand-coloured ground did: half a stop more.
			const float Darkest = Asked > -99.f ? Asked : GetWorld()->GetMapName().EndsWith(TEXT("FirVale")) || GetWorld()->GetMapName().EndsWith(TEXT("Island")) ? -1.7f : -1.2f;
			auto& View = Player->Camera->PostProcessSettings;
			View.bOverride_AutoExposureMinBrightness = true;
			View.AutoExposureMinBrightness = Darkest;
			if (!bPlain && (GetWorld()->GetMapName().EndsWith(TEXT("FirVale")) || GetWorld()->GetMapName().EndsWith(TEXT("Island"))))
			{
				// A photograph of a wood: greens a little greyer than the engine paints them, deep shadow under the crowns, and
				// neither the sky's holes nor the black under a fern lose their drawing (local exposure).
				if (!View.bOverride_ColorSaturation) View.ColorSaturation = FVector4(1.f, 1.f, 1.f, .92f); // from then on the side of the valley the player is on has its say (WeatherTick)
				View.bOverride_ColorSaturation = View.bOverride_ColorContrast = View.bOverride_LocalExposureHighlightContrastScale = View.bOverride_LocalExposureShadowContrastScale = true;
				View.ColorContrast = FVector4(1.f, 1.f, 1.f, 1.06f);
				View.LocalExposureHighlightContrastScale = .8f;
				View.LocalExposureShadowContrastScale = .85f;
				View.bOverride_VignetteIntensity = View.bOverride_SceneFringeIntensity = true;
				View.VignetteIntensity = .25f; View.SceneFringeIntensity = 0.f;
			}
		}
		else SunHeight = -10000.f; // no eye yet: again next frame
		break;
	}
}

void AWWGameState::Overcast(float Grey)
{
	if (!Sun.IsValid() || SunFull < 0.f || FMath::Abs(Grey - GreyNow) < (Grey > 0.f && Grey < 1.f ? .01f : .0001f)) return;
	if (!SkyLight.IsValid()) for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It) { SkyLight = It->GetLightComponent(); SkyFull = SkyLight->Intensity; break; }
	if (!Air.IsValid()) for (TActorIterator<ASkyAtmosphere> It(GetWorld()); It; ++It) { Air = It->GetComponent(); AirColor = Air->SkyLuminanceFactor; break; }
	GreyNow = Grey;
	Sun->SetIntensity(SunFull * (1.f - .86f * Grey));
	Sun->SetLightColor(FMath::Lerp(SunColor, FLinearColor(.86f, .93f, 1.f), Grey));
	// The sky takes its light from the sun: with that weak, the cloud gives back what it spreads, and greyer than a blue sky.
	if (Air.IsValid()) Air->SetSkyLuminanceFactor(AirColor * FMath::Lerp(FLinearColor::White, FLinearColor(3.3f, 2.8f, 2.2f), Grey));
	if (SkyLight.IsValid()) SkyLight->SetIntensity(SkyFull * FMath::Lerp(1.f, 1.25f, Grey));
}

void AWWGameState::Flash(float Bright)
{
	if (!Sun.IsValid() || SunFull < 0.f) return;
	Sun->SetIntensity(SunFull * (1.f - .86f * GreyNow) + Bright * (SunFull > 1.f ? 5.f : 1.8f)); // the eye is open wider at night
	if (SkyLight.IsValid()) SkyLight->SetIntensity(SkyFull * FMath::Lerp(1.f, 1.25f, GreyNow) * (1.f + 3.f * Bright));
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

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

static TAutoConsoleVariable<float> SunStep(TEXT("ww.SunStep"), -1.f, TEXT("How far the sun turns at once, degrees; 0: a little every frame; below 0: as far as the eye lets it pass, by the sun's height and the shadow setting."));

static TAutoConsoleVariable<float> LookVar(TEXT("ww.Look"), 1.f, TEXT("The daylight's look of 0.9.8 b20: 1 all of it, 0 the picture as it was before, between them a share."));
float AWWGameState::Look() { return FMath::Clamp(LookVar.GetValueOnGameThread(), 0.f, 1.f); }

// Each turn of the light draws every shadow twice: once because it moved, once more to be kept (FVirtualShadowMapPerLightCacheEntry::Update). So it should be
// rare, and no one may see it. A turn moves the tip of a 20 m tree's shadow by 20 m * turn / sin2 of the sun's height: a step of .05 was 2 cm at noon, but 9 cm at
// eight in the morning, every .6 s, and the wood was seen to jerk. What is held now is the way over the ground: 2.5 cm on the fine shadow settings.
// On the others it is 8 cm and never oftener than before, so that a weak card has less to do at noon and no more in the morning.
// (That the leaves' shadows no longer jump into another gust with each turn: r.Shadow.Virtual.Clipmap.WPODisableDistance.LodBias in DefaultEngine.ini.)
static float StepOf(float Up)
{
	if (const float Asked = SunStep.GetValueOnGameThread(); Asked >= 0.f) return Asked;
	if (Up <= 0.f) return .05f; // night: the moon stands high and goes half as fast
	static IConsoleVariable* const Shadows = IConsoleManager::Get().FindConsoleVariable(TEXT("sg.ShadowQuality"));
	const float Steep = FMath::Square(Up);
	return Shadows && Shadows->GetInt() >= 3 ? FMath::Clamp(.0716f * Steep, .015f, .05f) : FMath::Clamp(.23f * Steep, .05f, .1f);
}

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
		if (!L || L == Moon) continue;
		if (L->Mobility != EComponentMobility::Movable) L->SetMobility(EComponentMobility::Movable);
		// The sun goes in steps, since each one draws every shadow again. Up to 0.8.0 a step was half a degree, one every six seconds, and the
		// shadow of a tree's top sprang by a foot each time: the light seemed to change for no reason. How far it goes now: StepOf.
		// After a sleep, a faint or a film the clock is somewhere else, which is more than any step: the sun is there at once.
		const float Height = (Hour() - 6.f) * 15.f; // degrees along its way: 0 at 06:00 in the east, 90 at noon, 180 at 18:00
		static const bool bHold = FParse::Param(FCommandLine::Get(), TEXT("wwnosun")); // dev: the sun stands still, to measure what its steps cost
		const float Gone = FMath::Abs(Height - SunHeight);
		if (Gone == 0.f || Gone < StepOf(.866f * FMath::Sin(FMath::DegreesToRadians(Height))) || (bHold && SunHeight > -1000.f)) break; // .866: it climbs to 60 degrees
		SunHeight = Height;
		// Britain is no place for a sun overhead: it climbs to 60 degrees and goes round by the south. At noon the light still
		// comes in between the trunks with long shadows, where a sun in the zenith lit nothing but the tops.
		static const bool bPlain = FParse::Param(FCommandLine::Get(), TEXT("wwplain")); // dev: the light as it was up to 0.6.0, to compare
		const float Turn = FMath::DegreesToRadians(Height), Lean = FMath::DegreesToRadians(bPlain ? 0.f : 30.f);
		const FVector Rise = FRotator(0.f, 0.f, 0.f).Vector(), South = FRotator(0.f, 90.f, 0.f).Vector(); // X is east, Y is south
		const FVector Way = Rise * FMath::Cos(Turn) + (FVector::UpVector * FMath::Cos(Lean) + South * FMath::Sin(Lean)) * FMath::Sin(Turn);
		const float Up = float(Way.Z); // 0 at the horizon, 1 overhead
		It->SetActorRotation((-Way).Rotation());
		if (!bPlain && L->ContactShadowLength == 0.f)
		{
			L->ContactShadowLength = .018f; L->LightSourceAngle = .54f; L->MarkRenderStateDirty(); // a blade of grass and a twig meet their shadow; the sun's own half degree softens the far ones
			// The land itself throws none: in a low sun its own pixels drew a comb over sand and snow. What stands on it still does.
			for (TActorIterator<ALandscapeProxy> Land(GetWorld()); Land; ++Land)
				Land->ForEachComponent<UPrimitiveComponent>(false, [](UPrimitiveComponent* Piece) { if (!Piece->IsA<UInstancedStaticMeshComponent>()) Piece->SetCastContactShadow(false); });
		}
		// The moon is a light of its own and the two overlap at dusk and dawn. When one light was both, it leapt across the sky at four
		// degrees and turned from orange to blue between two frames.
		if (!Moon.IsValid())
		{
			FActorSpawnParameters Like;
			Like.Template = *It;
			Like.ObjectFlags |= RF_Transient;
			Like.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			if (auto* Second = GetWorld()->SpawnActor<ADirectionalLight>(ADirectionalLight::StaticClass(), FTransform::Identity, Like))
			{
				Moon = Cast<UDirectionalLightComponent>(Second->GetLightComponent());
				Moon->SetAtmosphereSunLightIndex(1);
				Moon->SetLightColor(FLinearColor(.55f, .68f, 1.f));
			}
		}
		const float Risen = FMath::Fmod(Height + 190.f + 360.f, 360.f); // degrees since it came up, a little before the sun is down; it goes 200 of them
		if (Moon.IsValid()) Moon->GetOwner()->SetActorRotation(FRotator(-(35.f + 110.f * FMath::Min(Risen / 200.f, 1.f)), 180.f, 0.f)); // between 35 degrees and overhead
		Sun = L;
		SunFull = 7.f * FMath::SmoothStep(-.1f, .2f, Up); // it lights the sky for a while from under the horizon
		MoonFull = .35f * FMath::SmoothStep(0.f, 14.f, Risen) * FMath::SmoothStep(0.f, 14.f, 200.f - Risen);
		const float High = FMath::Clamp(Up * 2.f, 0.f, 1.f);
		// The air it comes through reddens it by itself. Until 0.8.0 a low sun was given an orange of its own on top, and from 17:00 the whole
		// wood was one colour; now the shade also keeps more of the sky, so that it stays blue-grey and can be looked into.
		SunColor = bPlain ? FLinearColor(1.f, FMath::Lerp(.84f, .96f, High), FMath::Lerp(.68f, .9f, High)) : FLinearColor(1.f, FMath::Lerp(.98f, FMath::Lerp(.955f, .965f, Look()), High), FMath::Lerp(.98f, FMath::Lerp(.88f, .92f, Look()), High)); // its .88 of blue on top of the air's own yellow made the grass acid
		// The very last of it comes through so much air that nothing but red was left, and a house stood there as if it bled.
		if (!bPlain) SunColor = FMath::Lerp(FLinearColor(.55f, .85f, 1.f), SunColor, FMath::SmoothStep(-.04f, .14f, Up));
		SkyFill = bPlain ? 1.f : 1.f + .35f * FMath::SmoothStep(-.1f, .08f, Up) * (1.f - FMath::SmoothStep(.15f, .55f, Up));
		if (!bPlain) SkyFill += .1f * Look() * FMath::SmoothStep(.15f, .55f, Up); // a high sun left the shade to the sky alone, and it was near black
		Shine();
		// The eye may open only so far (EV100). Without a limit it makes noon of moonlight, and a fire burns out to white.
		// By day the light is always above it, so it needs no switch at dusk.
		if (auto* Player = Cast<AWWCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
		{
			static const float Asked = [] { float V = -99.f; FParse::Value(FCommandLine::Get(), TEXT("wwev="), V); return V; }(); // dev: -wwev=
			// Fir Vale's dark soil and closed wood give back a third of the light its sand-coloured ground did: half a stop more.
			const float Darkest = Asked > -99.f ? Asked : GetWorld()->GetMapName().EndsWith(TEXT("FirVale")) || GetWorld()->GetMapName().EndsWith(TEXT("Island")) ? -1.7f : -1.2f;
			auto& View = Player->Camera->PostProcessSettings;
			View.bOverride_AutoExposureMinBrightness = true;
			Player->EyeFloor = Darkest;
			View.AutoExposureMinBrightness = Darkest - Player->EyeWide;
			if (!bPlain && !View.bOverride_ColorContrast && (GetWorld()->GetMapName().EndsWith(TEXT("FirVale")) || GetWorld()->GetMapName().EndsWith(TEXT("Island"))))
			{
				// A photograph of a wood: greens a little greyer than the engine paints them, deep shadow under the crowns, and
				// neither the sky's holes nor the black under a fern lose their drawing (local exposure). Set once: what the day changes of it is EyeTick's.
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

void AWWGameState::Shine(float Bright)
{
	const bool bNight = SunFull < MoonFull && Moon.IsValid(); // the eye is open wider then
	// Under rain clouds the whole sky lights the ground: with 1.25 two in the afternoon looked like evening, and with 1.75 like night in a thunderstorm.
	Sun->SetIntensity(SunFull * (1.f - .86f * GreyNow) + (bNight ? 0.f : 5.f * Bright));
	Sun->SetLightColor(FMath::Lerp(SunColor, FLinearColor(.86f, .93f, 1.f), GreyNow));
	if (!SkyLight.IsValid()) for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It) { SkyLight = It->GetLightComponent(); SkyFull = SkyLight->Intensity; break; }
	if (SkyLight.IsValid()) SkyLight->SetIntensity(SkyFull * FMath::Lerp(SkyFill, bNight ? 1.25f : 2.5f, GreyNow) * (1.f + 3.f * Bright));
	if (!Moon.IsValid()) return;
	Moon->SetIntensity(MoonFull * (1.f - .86f * GreyNow) + (bNight ? 1.8f * Bright : 0.f));
	if (const int32 First = bNight ? 1 : 0; Moon->ForwardShadingPriority != First) { Moon->SetForwardShadingPriority(First); Sun->SetForwardShadingPriority(1 - First); } // water and fog take their light from one of them
}

void AWWGameState::Overcast(float Grey)
{
	if (!Sun.IsValid() || SunFull < 0.f || FMath::Abs(Grey - GreyNow) < (Grey > 0.f && Grey < 1.f ? .01f : .0001f)) return;
	if (!Air.IsValid()) for (TActorIterator<ASkyAtmosphere> It(GetWorld()); It; ++It) { Air = It->GetComponent(); AirColor = Air->SkyLuminanceFactor; break; }
	GreyNow = Grey;
	Shine();
	// The sky takes its light from the sun: with that weak, the cloud gives back what it spreads, and greyer than a blue sky.
	if (Air.IsValid()) Air->SetSkyLuminanceFactor(AirColor * FMath::Lerp(FLinearColor::White, FLinearColor(3.3f, 2.8f, 2.2f), Grey));
}

void AWWGameState::Flash(float Bright)
{
	if (!Sun.IsValid() || SunFull < 0.f) return;
	Shine(Bright);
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

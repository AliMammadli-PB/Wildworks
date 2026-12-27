#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameStateBase.h"
#include "WWGameState.generated.h"

class UWWInventoryComponent;

/** What the whole team shares: money and story progress. */
UCLASS()
class WILDWORKS_API AWWGameState : public AGameStateBase
{
	GENERATED_BODY()

public:
	UPROPERTY(Replicated, BlueprintReadOnly) int32 Money = 0;
	UPROPERTY(Replicated, BlueprintReadOnly) int32 Objective = 0;
	UPROPERTY(Replicated, BlueprintReadOnly) bool bBeaconRepaired = false;

	/** Server only. Advances the objective while its condition holds for this player (null: only what needs no pack). */
	void Evaluate(const UWWInventoryComponent* Inventory);

	AWWGameState();
	virtual void Tick(float Dt) override;
	/** Hours, 0..24. The same on every machine: it is read off the shared server clock. */
	float Hour() const;
	/** How grey the sky is, 0 to 1: the sun goes behind the cloud, the light comes from all of the sky. */
	void Overcast(float Grey);
	/** How much of the noon's sun comes through, 0 to 1. */
	float Sunny() const { return FMath::Clamp(SunFull / 7.f, 0.f, 1.f) * (1.f - .86f * GreyNow); }
	float Daylight() const { return FMath::Clamp(SunFull / 7.f, 0.f, 1.f); } // the same without the clouds
	static float Look(); // ww.Look: how much of the daylight's newer look is on, 0 to 1
	void Flash(float Bright); // lightning: for a moment the sky and the sun or moon shine more; 0 puts them back

private:
	TMap<TWeakObjectPtr<class ADirectionalLight>, FVector> OwnSuns; // a borrowed map's own suns as the game found them: brightness, degrees up, heading
	TWeakObjectPtr<class UDirectionalLightComponent> Sun, Moon; // the moon is made by the game, after the level's sun
	void Shine(float Bright = 0.f); // sets both as bright as the hour, the cloud and the lightning have them
	TWeakObjectPtr<class USkyLightComponent> SkyLight;
	TWeakObjectPtr<class USkyAtmosphereComponent> Air;
	float SunFull = -1.f, MoonFull = 0.f, SkyFull = 1.f, GreyNow = 0.f, SkyFill = 1.f; // as they shine from a clear sky
	FLinearColor SunColor = FLinearColor::White, AirColor = FLinearColor::White;
	float SunHeight = -1000.f; // where the sun was last put, degrees

public:

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
};

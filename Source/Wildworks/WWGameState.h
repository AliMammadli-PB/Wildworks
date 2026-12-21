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

private:
	TMap<TWeakObjectPtr<class ADirectionalLight>, FVector> OwnSuns; // a borrowed map's own suns as the game found them: brightness, degrees up, heading
	float SunHeight = -1000.f; // where the sun was last put, degrees

public:

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
};

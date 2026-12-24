#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "WWGameMode.generated.h"

UCLASS()
class WILDWORKS_API AWWGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AWWGameMode();

	/** Writes money, story progress and the host's inventory to the save slot. */
	void SaveNow();
	/** Builds machine number Def there. With a Payer the cost is checked and taken first; null means free (loading a save). */
	class AWWMachine* Build(int32 Def, FVector Location, float Yaw, class UWWInventoryComponent* Payer);
	virtual void StartPlay() override;

	virtual void InitGameState() override;
	virtual void PostLogin(APlayerController* NewPlayer) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	/** Dev: -wwselftest plays chapter 0 through the real rules and logs PASS/FAIL. Never saves. */
	void SelfTest();
	/** Dev: -wwshot=<seconds> saves a screenshot with the HUD, logs the frame rate, and quits. */
	void Shot();
	double SampleStart = 0;
	uint64 SampleFrame = 0;
	TArray<float> SampleTook; // every measured frame, ms

	UPROPERTY() TObjectPtr<class UWWSaveGame> Loaded;
	bool bNoSave = false;
};

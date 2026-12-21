#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "WWInventoryComponent.h"
#include "WWSaveGame.generated.h"

USTRUCT()
struct FWWSavedMachine
{
	GENERATED_BODY()

	UPROPERTY() FName Def;
	UPROPERTY() FVector Location = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0.f;
	UPROPERTY() TArray<FWWStack> In;
	UPROPERTY() TArray<FWWStack> Out;
	UPROPERTY() bool bUpgraded = false;
};

UCLASS()
class WILDWORKS_API UWWSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY() int32 Money = 0;
	UPROPERTY() int32 Objective = 0;
	UPROPERTY() bool bBeaconRepaired = false;
	// ponytail: host inventory only; key by player id when co-op lands (Faza 2). Felled trees are not saved, they regrow.
	UPROPERTY() TArray<FWWStack> HostStacks;
	UPROPERTY() TArray<FWWSavedMachine> Machines;
};

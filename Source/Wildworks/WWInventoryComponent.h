#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "WWInventoryComponent.generated.h"

USTRUCT(BlueprintType)
struct FWWStack
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, SaveGame) FName Item;
	UPROPERTY(BlueprintReadOnly, SaveGame) int32 Count = 0;
};

/** Item lists, shared by the player's pack and machine buffers. */
namespace WWStacks
{
	int32 Count(const TArray<FWWStack>& Stacks, FName Item);
	/** Negative Delta removes; returns false (and changes nothing) if there is not enough. */
	bool Add(TArray<FWWStack>& Stacks, FName Item, int32 Delta);
}

/** Per-player item store. Server-authoritative, replicated to the owner. */
UCLASS(ClassGroup = Wildworks, meta = (BlueprintSpawnableComponent))
class WILDWORKS_API UWWInventoryComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UWWInventoryComponent();

	/** Server only. Negative Delta removes; returns false (and changes nothing) if there is not enough. */
	UFUNCTION(BlueprintCallable) bool Add(FName Item, int32 Delta);
	UFUNCTION(BlueprintPure) int32 CountOf(FName Item) const;
	const TArray<FWWStack>& GetStacks() const { return Stacks; }
	/** Server only: replace everything (loading a save). */
	void SetStacks(const TArray<FWWStack>& In) { Stacks = In; }

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
	UPROPERTY(Replicated) TArray<FWWStack> Stacks;
};

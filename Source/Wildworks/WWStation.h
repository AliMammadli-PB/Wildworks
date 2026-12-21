#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WWRules.h"
#include "WWStation.generated.h"

class UWWInventoryComponent;

/** Something you walk up to and pick a numbered option on: workbench, market crate, beacon. */
UCLASS()
class WILDWORKS_API AWWStation : public AActor
{
	GENERATED_BODY()

public:
	AWWStation();

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(EditAnywhere) EWWStationType Type = EWWStationType::Workbench;

	FString Title() const;
	/** Menu lines for this player; option i is triggered with key i+1. */
	TArray<FString> Options(const UWWInventoryComponent* Inventory) const;
	/** Server only. */
	void Use(int32 Index, UWWInventoryComponent* Inventory);
};

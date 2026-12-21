#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WWInventoryComponent.h"
#include "WWRules.h"
#include "WWMachine.generated.h"

UENUM()
enum class EWWMachineState : uint8 { Working, NoResource, Waiting, Full };

/** A machine the player has built. It works by itself once a second on the server and passes its
 *  output to the nearest machine in range that uses it; the belt between them shows the link. */
UCLASS()
class WILDWORKS_API AWWMachine : public AActor
{
	GENERATED_BODY()

public:
	AWWMachine();

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	/** Props carry no simple collision; this stops the player walking through. */
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UBoxComponent> Blocker;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Belt;
	/** A crate riding the belt while goods flow. */
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Parcel;

	/** Index into WWRules::Machines(). Set before the spawn finishes. */
	UPROPERTY(ReplicatedUsing = OnRep_Def) int32 Def = -1;
	UPROPERTY(Replicated) TArray<FWWStack> In;
	UPROPERTY(Replicated) TArray<FWWStack> Out;
	UPROPERTY(Replicated) EWWMachineState State = EWWMachineState::Waiting;
	/** Marks a depot has earned since it was built. */
	UPROPERTY(Replicated) int32 Earned = 0;
	UPROPERTY(ReplicatedUsing = OnRep_Target) TObjectPtr<AWWMachine> Target;

	static constexpr int32 UpgradeCost = 20;
	UPROPERTY(Replicated) bool bUpgraded = false;
	int32 CycleSeconds() const { return WWRules::MachineSeconds - int32(bUpgraded); }

	const FWWMachineDef& Info() const { return WWRules::Machines()[Def]; }
	/** Would this machine use the item if it were handed over? */
	bool Takes(FName Item) const;
	/** How many of one item it holds on its input side. */
	int32 Cap() const { return Info().Kind == EWWMachineKind::Store ? WWRules::StoreCap : WWRules::MachineCap; }
	virtual void Tick(float Dt) override;
	/** Server only: one second of work. */
	void Work();
	/** Server only. 0 take the output, 1 put in materials from the pack, 2 dismantle, 3 upgrade. */
	void Use(int32 Index, UWWInventoryComponent* Inventory);

	virtual void BeginPlay() override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
	UFUNCTION() void OnRep_Def();
	UFUNCTION() void OnRep_Target();

	UPROPERTY(ReplicatedUsing = OnRep_Delivery) int32 Deliveries = 0;
	UFUNCTION() void OnRep_Delivery();
	float Travel = 1.f;
	int32 Ticks = 0;
	int32 Nearby = 0; // resource nodes an Extract machine can reach
};

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WWRules.h"
#include "WWResourceNode.generated.h"

class USoundBase;

/** A tree, rock or ore boulder: hit it with the right tool, it gives items, then it is spent until it regrows. */
UCLASS()
class WILDWORKS_API AWWResourceNode : public AActor
{
	GENERATED_BODY()

public:
	AWWResourceNode();

	/** Server only. One hit, struck from From. Returns false if the tool is wrong or the node is spent. */
	bool Hit(class UWWInventoryComponent* Harvester, EWWTool Tool, FVector From = FVector::ZeroVector);

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	/** Blocks walking through a tree trunk; tree meshes carry no collision of their own. */
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UCapsuleComponent> Trunk;
	/** cm. 0 = no trunk blocker (rocks use their mesh collision). */
	UPROPERTY(EditAnywhere, Category = Resource) float TrunkRadius = 0.f;

	UPROPERTY(EditAnywhere, Category = Resource) FName Item = "Wood";
	UPROPERTY(EditAnywhere, Category = Resource) EWWTool RequiredTool = EWWTool::Axe;
	UPROPERTY(EditAnywhere, Category = Resource) int32 YieldPerHit = 1;
	UPROPERTY(EditAnywhere, Category = Resource) int32 Hits = 5;
	/** Shown while spent (a stump). Empty = the node disappears. */
	UPROPERTY(EditAnywhere, Category = Resource) TObjectPtr<UStaticMesh> SpentMesh;
	UPROPERTY(EditAnywhere, Category = Resource) float RegrowSeconds = 420.f;
	/** Trees topple over before they turn into a stump. */
	UPROPERTY(EditAnywhere, Category = Resource) float FallSeconds = 0.f;

	UPROPERTY(ReplicatedUsing = OnRep_Spent, BlueprintReadOnly) bool bSpent = false;
	/** Compass direction the tree falls towards, degrees. */
	UPROPERTY(Replicated) float FallYaw = 0.f;

	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
	UFUNCTION() void OnRep_Spent();
	UFUNCTION(NetMulticast, Unreliable) void MulticastStruck();
	void ShowSpent();
	void Regrow();

	UPROPERTY() TObjectPtr<UStaticMesh> FullMesh;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> HitSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> FallSounds;
	FRotator RestRotation;
	int32 HitsLeft = 0;
	float Shake = 0.f;   // seconds of hit shudder left
	float Falling = -1.f; // seconds into the fall, or -1
};

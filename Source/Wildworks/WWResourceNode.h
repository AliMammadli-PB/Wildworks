#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WWRules.h"
#include "WWResourceNode.generated.h"

class USoundBase;

/** Soft balls of dust. With Rise (cm a second) it is smoke: it goes up from a chimney and lasts longer. */
void WWPuff(AActor* Owner, FVector At, FLinearColor Color, float Size, int32 Count, float Rise = 0.f);

/** A tree, rock or ore boulder: hit it with the right tool, it gives items, then it is spent until it regrows. */
UCLASS()
class WILDWORKS_API AWWResourceNode : public AActor
{
	GENERATED_BODY()

public:
	int32 HitsRemaining() const {return HitsLeft;}
	/** True once the axe has opened a real notch in the trunk (see Carve). */
	bool Carved() const {return CutWay.B > 0.f;}
	/** The blade is worked loose after a blow: wood lets go of it with a small dry creak. Local, heard by the one who struck. */
	void Released();
	/** Stands again, whole. Called by its own timer, or by the Genesis session, which keeps its own clock. */
	void Regrow();
	/** Felled in an earlier sitting: a stump at once, without the fall. */
	void StayFelled(FVector Where = FVector::ZeroVector) {bSpent = true; Blow = Where; if (HasActorBegunPlay()) ShowSpent();}
	/** Where it was cut, in its own space: goes into the save, so the stump is as high after loading as it was left. */
	FVector CutPlace() const {return Blow;}
	/** Its own foot stands where it was felled, not the stump model. */
	bool OwnStump() const {return bStump;}
	AWWResourceNode();

	/** Server only. One hit, struck from From. Returns false if the tool is wrong or the node is spent. */
	bool Hit(class UWWInventoryComponent* Harvester, EWWTool Tool, FVector From = FVector::ZeroVector, FVector At = FVector::ZeroVector);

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
	/** 0 = something else decides when. */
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
	UFUNCTION() void LogHit(UPrimitiveComponent* Self, AActor* Other, UPrimitiveComponent* OtherPart, FVector Impulse, const FHitResult& Hit);
	void Release();
	void Carve(FVector At, FVector From);
	bool Open();
	bool Stump();
	void Deepen();
	void MeasureCut();
	class UDynamicMeshComponent* Cap(UStaticMeshComponent* On, bool bLog);
	void Face(class UDynamicMeshComponent* On, bool bUpper);
	void Heal();
	void Thud();
	void ClearLog();
	UFUNCTION(NetMulticast, Unreliable) void MulticastStruck(FVector At, FVector From);
	void Say(const TArray<TObjectPtr<USoundBase>>& Set, FVector At, float Volume = 1.f, float Pitch = 1.f);
	void Throw(FVector At, FVector Out, int32 Count, FLinearColor Color, float Small, float Big, float Speed, float Seconds);
	void ShowSpent();

	UPROPERTY() TObjectPtr<UStaticMesh> FullMesh;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> HitSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> FallSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> BarkSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> CrackSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> BranchSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> LeafSounds;
	FVector RestLocation = FVector::ZeroVector;
	FRotator RestRotation;
	FVector RestScale = FVector::OneVector;
	void Fit();
	int32 HitsLeft = 0;
	float Shake = 0.f;   // seconds of hit shudder left
	float LandingAngle = 87.f;
	// The felled trunk: a heavy capsule the physics engine topples, with the tree drawn on it. The actor itself is the stump by then.
	UPROPERTY() TObjectPtr<class UCapsuleComponent> Body;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Log;
	float Landed = -1.f;  // seconds since the trunk first hit something hard, or -1
	// The notch, in the mesh's own space: CutAt = the trunk's axis at the cut (xyz) and its radius (a); CutWay = the side
	// it was cut from (xy), how deep the wedge goes (b) and its half height at the bark (a). Fed to the trunk's material.
	FLinearColor CutAt = FLinearColor(0, 0, 0, 0), CutWay = FLinearColor(0, 0, 0, 0);
	UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> Whole; // the materials before the cut
	UPROPERTY() TArray<TObjectPtr<class UMaterialInstanceDynamic>> CutSkins;
	TArray<int32> CutSlots; // the material slots CutSkins are in
	UPROPERTY() TArray<TObjectPtr<class UDynamicMeshComponent>> Faces;
	FVector Blow = FVector::ZeroVector; // where the first blow went in, own space
	TArray<float> Around;   // the trunk's real outline at the cut: its radius every few degrees
	UPROPERTY() TObjectPtr<class UDynamicMeshComponent> StumpTop; // the cut wood on the stump that stays
	bool bStump = false;    // the mesh is drawn only up to the cut
	FVector Pivot = FVector::ZeroVector, ArmLocal = FVector::ZeroVector; // the hinge the trunk goes over on, and the body's middle from it
	float TopSpeed = 0.f;
	float Lean = 0.f;     // degrees the wounded tree already hangs towards FallYaw
	bool bCracked = false;
 float Falling = -1.f; // seconds into the fall, or -1
};

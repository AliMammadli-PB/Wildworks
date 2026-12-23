#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WWAnimal.generated.h"

UENUM()
enum class EWWAnimal : uint8 { Rabbit, Stag, Doe };

/** Forest wildlife: wanders around where it was born and bolts when a player comes close, later when they come crouched.
 *  In the Genesis valley it can be hunted (GenesisWild.cpp).
 *  Models and animations: Cestmir Dammer's CC0 animals (kelgar.org), see Art/blender/prep_animals.py. */
UCLASS()
class WILDWORKS_API AWWAnimal : public AActor
{
	GENERATED_BODY()

public:
	AWWAnimal();

	/** Set before the spawn finishes. */
	UPROPERTY(Replicated) EWWAnimal Kind = EWWAnimal::Rabbit;

	/** Lives on a landscape, and keeps to it. */
	bool bWild = false;
	bool bDead = false;
	/** Seconds a stag still means to gore the player: when it has been struck, or by itself when a bold one is crowded. */
	float Rage = 0.f;
	/** One blow. True when it was the last; otherwise it runs. */
	bool Struck(FVector From);
	bool Bold() const {return bBold && !bDead;}

	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
	UPROPERTY() TObjectPtr<class UCapsuleComponent> Bulk; // a deer is walked round, not through; a rabbit has none
	UPROPERTY() TArray<TObjectPtr<class USoundBase>> Snorts;
	void Snort(FName Why, APawn* To);
	bool bTold = false; // it has given its warning
	UPROPERTY() TObjectPtr<UAnimationAsset> Run;
	UPROPERTY() TArray<TObjectPtr<UAnimationAsset>> Rests; // standing, looking around, grazing
	UPROPERTY() TObjectPtr<UAnimationAsset> Playing;

	FVector Home = FVector::ZeroVector, Goal = FVector::ZeroVector, Last = FVector::ZeroVector;
	float Wait = 0.f;   // seconds of standing still left
	float Still = 0.f;  // seconds since it last moved
	float Pace = 0.f;   // current ground speed, cm/s
	bool bFleeing = false;
	int32 Wounds = 0;
	bool bBold = false; // it stands its ground instead of running
	float Shy = 0.f;    // seconds before it dares again
	float Lying = 0.f;  // seconds since it died
};

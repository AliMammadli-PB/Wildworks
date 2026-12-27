#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WWWay.h"
#include "WWWind.h"
#include "WWAnimal.generated.h"

class UAnimationAsset;

UENUM()
enum class EWWAnimal : uint8 { Rabbit, Stag, Doe, Wolf, Boar, Goat };

/** Forest wildlife: wanders around where it was born and bolts when a player comes close, later when they come crouched.
 *  In the Genesis valley it can be hunted (GenesisWild.cpp). A boar stands its ground like a bold stag; wolves go in a pack, and at
 *  night they come for whoever walks without a light.
 *  Models: Tools/animals_import.py (Art/blender/animals.py, beasts.py); before that Cestmir Dammer's CC0 animals (Art/blender/prep_animals.py). */
UCLASS()
class WILDWORKS_API AWWAnimal : public AActor
{
	GENERATED_BODY()

public:
	AWWAnimal();

	/** Every kind's model and clips, to be kept while the world loads: the first boar and wolf of a night stopped the picture for 0.4 s. */
	static void Fetch(TArray<TObjectPtr<UObject>>& Into);
	static void Wants(TArray<FSoftObjectPath>& Into); // the same by name, to have them read from the disk before

	/** Set before the spawn finishes. */
	UPROPERTY(Replicated) EWWAnimal Kind = EWWAnimal::Rabbit;

	/** Lives on a landscape, and keeps to it. */
	bool bWild = false;
	TWeakObjectPtr<AWWAnimal> Mother; // a fawn stays by her, and runs when she runs. Set before the spawn finishes
	bool bTame = false; // dev: it stays where it is, to be looked at
	bool bYoung = false; // a fawn whose mother is not known here. Set before the spawn finishes
	// Two in one world (GenesisCoop.cpp): each beast is led by the PC of whoever is nearer to it, and only shown on the other.
	int32 Tag = 0;      // by which both know it
	bool bEcho = false; // it is the friend's PC that leads this one
	double Since = 0;   // when it became ours
	void Talk(FArchive& Ar);    // how it stands: written by the one who leads it
	static AWWAnimal* Hear(class UGenesisSession& G, FArchive& Ar, int32 Tag); // and shown by the other
	void Lead(bool bOurs);
	bool Calm() const {return Rage <= 0.f && !bDead && Act <= 0.f;}
	bool Fresh() const {return !bDead || Lying < 18.f;} // a carcass is told of until it is about to go
	bool bDead = false;
	/** Seconds a stag still means to gore the player: when it has been struck, or by itself when a bold one is crowded. */
	float Rage = 0.f;
	/** One blow. True when it was the last; otherwise it runs. */
	bool Struck(FVector From);
	bool Bold() const {return bBold && !bDead;}
	/** The pack has had enough: this one keeps away for so long. */
	void Leave(float Seconds) {Shy = Seconds; Rage = 0.f;}
	bool Bolts() const {return bFleeing;}
	float Middle() const; // how high over the ground a blow meets it, and how near that must be
	float Girth() const;
	int32 Meat() const;
	int32 Hide() const;

	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
	UPROPERTY() TObjectPtr<class UCapsuleComponent> Bulk; // a deer is walked round, not through; a rabbit has none
	UPROPERTY() TArray<TObjectPtr<class USoundBase>> Snorts;
	UPROPERTY() TArray<TObjectPtr<class USoundBase>> Snaps;
	UPROPERTY() TArray<TObjectPtr<class USoundBase>> Yelps;
	void Snort(FName Why, APawn* To);
	bool bTold = false; // it has given its warning
	UPROPERTY() TObjectPtr<UAnimationAsset> Run;
	UPROPERTY() TObjectPtr<UAnimationAsset> Walk;   // these only where the model has them
	UPROPERTY() TObjectPtr<UAnimationAsset> Trot;   // all but the rabbit
	UPROPERTY() TObjectPtr<UAnimationAsset> Strike;
	UPROPERTY() TObjectPtr<UAnimationAsset> Ache;
	UPROPERTY() TObjectPtr<UAnimationAsset> Fall;
	void Play(UAnimationAsset* What, bool bLoop, float Over); // goes over to it in so many seconds (WWBeastAnim.h)
	void Once(UAnimationAsset* What);
	bool Stalk(class AWWCharacter* Man, float Gap); // true while a wolf is after somebody
	void Cry(const TArray<TObjectPtr<class USoundBase>>& From, float Pitch = 1.f);
	float Act = 0.f;    // seconds left of a movement that is played once
	float Haste = 0.f;  // the pace it wants, when it is neither walking nor bolting
	float Veer = 0.f;   // the side it takes first
	float Swerve = 0.f; // how far aside it flees, degrees: straight away was no way out
	FWWGuide Guide;     // the way round what stands between it and its goal
	void Settle(float Dt, const struct FWWAnimalDef& D); // the clip and the lean that go with what it does
	float Faced = 0.f, Lean = 0.f, Drawn = 0.f; // its heading a tick ago; into the bend, degrees; which way the model was drawn
	bool bLunged = false;
	UPROPERTY() TArray<TObjectPtr<UAnimationAsset>> Rests; // standing, looking around, grazing
	UPROPERTY() TObjectPtr<UAnimationAsset> Playing;

	FVector Home = FVector::ZeroVector, Goal = FVector::ZeroVector, Last = FVector::ZeroVector;
	float Wait = 0.f;   // seconds of standing still left
	float Still = 0.f;  // seconds since it last moved
	float Pace = 0.f;   // current ground speed, cm/s
	float Going = 0.f;  // the speed its legs keep to: what it covers, smoothed
	float Spin = 0.f;   // how fast it is turning, degrees a second
	bool bFleeing = false;
	FWWWind Wind;       // a deer: how much of its flight is still in its legs
	void Alarm(FVector From); // one bolts, and those that graze with it are off a moment later
	int32 Wounds = 0;
	bool bBold = false; // it stands its ground instead of running
	bool bFawn = false;
	float Nose(const APawn* P) const;    // how far off it smells somebody, by the wind
	bool Waterside(FVector& Bank) const; // the nearest place to drink within 70 m
	bool bThirst = false;                // on its way there
	int32 Drank = -1;                    // the day it last went
	float Shy = 0.f;    // seconds before it dares again
	float Lying = 0.f;  // seconds since it died
	void Lie(float Dt);  // dead: it settles on the ground as it is there, and is gone after a while
	bool Slump();        // the clip has laid it down, from here on its weight does. False: it has no body for that
	void Stiffen(float Hold);
	int32 Limp = 0;      // 0 the clip has it, 1 its weight, 2 it lies for good
	float Quiet = 0.f;   // seconds that nothing in it has moved
	FTransform Stood;    // how the body hangs on the actor, to go back to
	FVector EchoAt = FVector::ZeroVector, EchoGo = FVector::ZeroVector;
	FRotator EchoLook = FRotator::ZeroRotator;
	double EchoTime = 0;
	uint8 Doing = 0;    // 1 it strikes, 2 it has been hurt: a number that grows with each, so that none is shown twice
	uint8 Shown = 0;
};

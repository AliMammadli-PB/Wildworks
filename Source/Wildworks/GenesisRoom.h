// A place in which a scene of the story is played instead of shown (GenesisScene.cpp): Coast 4, the room it all begins in, and the stages of the other scenes
// (Tools/room_set.py). It stands far above the island in a black shell of its own, so that neither its hour nor its weather comes in. What moves in it was moved in Blender, in the room's own measures: every person and
// the things on the table are bodies of bones that stand on the room's zero and play the clips of one name together, so a hand meets the glass here as it did there.
//   /Game/Genesis/Room/<Body>            NigarHere, NigarScarf and NigarHair (what hangs on her, Tools/drape.py), EliHere, EliShade (his head: only its shadow), RaufHere, RaufCap, RaufHair: skeletal meshes (Tools/room_import.py)
//   /Game/Genesis/Room/RoomProps         the things of Coast 4 that move; another stage's are <Stage>/Props
//   /Game/Genesis/Room/Set/<Piece>       what stands still
//   Content/Genesis/Stages/<Stage>.reel  how they all move, act by act (Tools/reel.py): bones, and the shapes of the face, of a sleeve, of the tea. <Act>_Loop goes round
//   Content/Genesis/Stages/<Stage>.json  what stands where, the lamps, what sounds when, how bright it is
// His eyes are a bone of the things (eye, eyeto, eyeup): they go where they went in the film, and the mouse turns them from there.
// In an act the player is free in ("free": the opening) the eyes only rest where the act has them: he looks where he likes for as long as he likes, and his body turns after his eyes (<Act>_Side, Tools/live_acts.py).
// A mouth goes by the recording (GenesisMouths.inl, Tools/story_mouths.py), unless the act was moved with its words in it (Ask, or <Act>_Said).
#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Async/Future.h"
#include "Components/SkeletalMeshComponent.h"
#include "GameFramework/Actor.h"
#include "Templates/SharedPointer.h"
#include "UObject/SoftObjectPath.h"
#include "Materials/MaterialParameters.h"
#include "GenesisRoom.generated.h"

class UGenesisSession;
namespace WWRoomKit {struct FStage;}
struct FStreamableHandle;

// One body in one act: 30 pictures a second.
struct FGXReelClip
{
	TSharedPtr<const TArray<FName>> Bones;
	TArray<FTransform> First;                 // where each bone is in the first picture; the lists below say which of them move
	TArray<int32> Turns,Goes,Grows;
	TArray<FName> Shapes;
	TArray<int16> Turn;TArray<FVector3f> Go;TArray<float> Grow,Shape; // picture by picture
	int32 Pictures=0;
	float Long() const {return FMath::Max(0,Pictures-1)/30.f;}
	void Take(float At,TArray<FTransform>& Out) const;
	float Is(FName Which,float At) const;     // of a shape
};

// Two clips at one time each, and how far the second has come through the first. Nothing else is asked of it.
UCLASS(Transient,NotBlueprintable)
class UGXActs : public UAnimInstance
{
	GENERATED_BODY()
public:
	TSharedPtr<const FGXReelClip> Now,Was;
	TSharedPtr<const FGXReelClip> NowSide,WasSide; // the same moments with his body turned to the side he looks to, and how far it has turned (FGXRoom::Turned)
	float NowAt=0,WasAt=0,In=1,Round=0;
	float Is(FName Shape) const;
protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};

// A body of a room or a part of one. Its clips walk away from where its bones rest, and the camera keeps what is where they are now: her scarf, small and at rest by the table, was not there at the door.
UCLASS(Transient,NotBlueprintable)
class UGXPlayedMesh : public USkeletalMeshComponent
{
	GENERATED_BODY()
public:
	float Round1=45;                          // how far flesh and cloth reach round the bones, in centimetres
	virtual FBoxSphereBounds CalcBounds(const FTransform& LocalToWorld) const override;
};

class FGXRoom
{
	UGenesisSession& Home;
public:
	explicit FGXRoom(UGenesisSession& Whose):Home(Whose) {}
	static bool Built(const FString& Stage); // it is in the game: without it the pictures tell the scene
	bool Open(const FString& Stage);         // and out of the one before it
	bool Fetch(const FString& Stage,const TArray<FSoftObjectPath>& More); // asked every frame: what Open will need, and More, is read beside the picture; true: it is here. Read by Open itself it stood still for .8 s
	bool IsOn(const FString& Stage) const;
	void Shut();
	bool IsOpen() const {return Set.IsValid();}
	float Act(const FString& Name,const FString& Then); // the clip all of them play now, and the one that goes round after it; how long it is
	bool Has(const FString& Name);    // somebody plays it here
	bool Settled();                   // the card is ready to draw every piece of it
	bool Acts() const {return !Loops&&ActAt<ActLong;}   // it is not over yet
	float Left(float Until) const {return Loops?0:FMath::Max(0.f,Until-ActAt);} // seconds until the act is so far
	void Say(const FString& Id,const FString& Who);     // whose mouth moves, by which recording; empty: nobody's
	void Tick(float Dt,class APlayerController* PC,bool bLook); // bLook: the eyes go with the mouse
	bool Asked(FVector& There) const;           // what his hand is asked for in this act: the radio, the glass
	void Around(TArray<FVector>& Out) const;    // where the others who are seen here have their bodies: no word is to lie on them
	void Dark(bool bOut);             // the lamp, the clock and the radio's dial go out; only its green lamp stays
	FString Where() const;            // dev
	inline static TArray<float> Aside; // dev: looked at from here instead of out of his eyes: metres as in Blender, and the ways to the side (0: the door, 90: the window) and up
private:
	struct FBody {TWeakObjectPtr<USkeletalMeshComponent> Mesh;TMap<FString,TSharedPtr<const FGXReelClip>> Clips;FString Name;TArray<FName> Shapes;};
	struct FLamp {TWeakObjectPtr<class ULocalLightComponent> Light;float Full=0;bool bStays=false,bTurns=false;float By=1;}; // By: how much of it the film has now; bTurns: it goes with two bones of the things
	struct FShine {TWeakObjectPtr<class UMaterialInstanceDynamic> Skin;FMaterialParameterInfo By;float Full=0;FString Bar,Name;float Is=1;}; // Name, Is: what the film makes brighter and darker, and how much of it there is now; Bar: which of the clock's (digit and letter), or "radio"
	void Pose(FBody& B,float Dt);
	FVector Place(const FString& Of) const;
	void Hear(float From,float To);   // the sounds of the act between two of its moments
	const FBody* Things() const;      // what they touch, and his eyes
	TSharedPtr<const WWRoomKit::FStage> On;
	FString Wants;                            // the stage that comes next: first its file is read, by another thread, then the pieces it names
	TFuture<TSharedPtr<const WWRoomKit::FStage>> Reads;
	TSharedPtr<const WWRoomKit::FStage> Near;
	TArray<TWeakObjectPtr<class UTexture>> Wears;int32 Asks=0; // every picture in it, for Settled, and how often it was asked
	TSharedPtr<FStreamableHandle> Comes,Keeps; // on their way, and here for as long as the room stands
	TWeakObjectPtr<AActor> Set;       // everything in it hangs on this one
	TWeakObjectPtr<class ACameraActor> Eye;
	TArray<FBody> Bodies;
	TArray<FLamp> Lamps;
	TArray<FShine> Shines;
	TArray<TWeakObjectPtr<class UStaticMeshComponent>> Rains;
	TWeakObjectPtr<UStaticMeshComponent> Drop;
	TWeakObjectPtr<class UMaterialInstanceDynamic> Water; // in the basin: the cold tea goes into it
	TWeakObjectPtr<ULocalLightComponent> Green; // the lamp on the radio: it beats evenly
	FString Name1,Then1;              // the act, and what goes round after it
	float ActAt=0,ActLong=0,Mix=1,Clock=0,Lit=1,LitTo=1,Rise=1;
	int32 Shown=0; // on the clock, in minutes, where the clock goes by the acts
	FVector2f ClockTo=FVector2f(-1,0); // what it is to show, and from which second of the act on; -1: it does already
	bool Loops=false,bCuts=false;     // bCuts: the next picture is another one
	FString Mouth,Speaks;             // the digits of the recording, and who says it
	float SaidFor=0,Jaw=0,Lips=0;
	FVector2D Look=FVector2D::ZeroVector; // degrees right and up of where the film looks
	float Turned=0;                   // how far his body has gone round after his eyes, to the door
	TArray<TWeakObjectPtr<class UAudioComponent>> Hums; // what goes on sounding for as long as an act lasts: the radio, from where it stands
	float Rests=0;                    // how long his hand has been off the mouse
	FVector2D Drift=FVector2D::ZeroVector; // degrees a second that they go by themselves meanwhile
};

// One of them on the island: Cavidan by the fire (GenesisSignal.cpp), as he sat there in the film. He stands on the actor's zero and faces along its X.
// Its stage has no room, only a reel and in its .json a seat: where he sat in the film, in metres, and which way he looked, in degrees.
UCLASS(Transient,NotBlueprintable)
class AGXGuest : public AActor
{
	GENERATED_BODY()
public:
	AGXGuest();
	bool Sit(const FString& Stage,const TCHAR* First=TEXT("Fire_Loop")); // false: it is not in the game
	void Play(const TCHAR* Act);             // one that does not go round stays at its last picture
	void Hear(const FString& Id);            // he says it: his mouth goes by the recording, and he looks up from the fire
	// He comes to where he sits: an act that ends there, made with its own way in it (Tools/arrive.py). Way: where it leads over the ground, a point every half second. False: it is not in the reel.
	bool Way(const TCHAR* Act,TArray<FVector>& Out) const;
	void Come(const TCHAR* Act);             // from its first picture, with nothing before it; then he sits as Sit was told
	bool Comes() const {return bComes;}
	FVector Hips() const;                    // what stands under them is the ground he walks on
	void Raise(float By);                    // so far over the ground his seat stands on
	virtual void Tick(float Dt) override;
private:
	struct FPart {TWeakObjectPtr<USkeletalMeshComponent> Mesh;TMap<FString,TSharedPtr<const FGXReelClip>> Clips;TArray<FName> Shapes;};
	TArray<FPart> Parts;
	FString Mouth,Doing,Calm;                // Calm: what he does when nobody speaks
	bool bHeld=false;                        // sits in something that moves, and goes with it when that goes
	float SaidFor=0,Jaw=0,Lips=0,Mix=1,Still=0; // Still: seconds since his last word
	bool bComes=false;
	FVector Under=FVector::ZeroVector;       // where his bodies hang on the actor
	struct FStep {FString Act,Sound,Bone;float At,Loud;};
	TArray<FStep> Steps;                     // what is heard of him as he moves
};

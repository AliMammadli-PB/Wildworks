#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "WWRules.h"
#include "WWResourceNode.generated.h"

class USoundBase;
namespace UE::Geometry { class FDynamicMesh3; }

/** Soft balls of dust. With Rise (cm a second) it is smoke: it goes up from a chimney and lasts longer. */
void WWPuff(AActor* Owner, FVector At, FLinearColor Color, float Size, int32 Count, float Rise = 0.f);
void WWSplash(AActor* Whose, FVector At, int32 Drops, float Size); // thrown water, At on its surface

/** What a thing is made of where it falls: wood and flesh are dull, and the engine's own surface throws a trunk back like a rubber ball. */
class UPhysicalMaterial* WWDull(UObject* Of, float Friction, float Bounce);

/** The found plants' leaves thin out before the eye (Tools/leaf_skins.py). bOnlyNear: their mask is asked for within three metres, and past
 *  that they are drawn as the solid shapes they are, or every leaf of the wood would pay for it. false: everywhere, as a cut in the bark needs. */
void WWNearMask(class UStaticMeshComponent* C, bool bOnlyNear);

/** One cut in a trunk, in the mesh's own space. */
struct FWWCut
{
	FVector Place = FVector::ZeroVector;       // where its first blow landed
	FLinearColor At = FLinearColor(0, 0, 0, 0);  // the trunk's axis at the cut (xyz) and its radius (a)
	FLinearColor Way = FLinearColor(0, 0, 0, 0); // the side it was cut from (xy), how deep the wedge goes (b), its half height at the bark (a)
	TArray<float> Around;                      // the trunk's real outline there: below the cut, at it and above it, the radius every few degrees
	float Step = 1.f;                          // how far below and above
	int32 Blows = 0;
	float Lean = 0.f;                          // how much it rises for each cm towards the striker's left: the slant of the blade that made it
	float Rise = 0.f;                          // a gash uses the outline of the cut beside it: how far it lies above that one
	/** How much higher the slanting cut is at P than at the trunk's axis. */
	double Slant(double X, double Y) const {return Lean * ((Y - At.G) * Way.R - (X - At.R) * Way.G);}
	/** Is P in the wedge it takes out of the trunk? */
	bool Takes(const FVector& P) const;
	/** The outline in the direction of Q, Up above the cut. */
	float Rim(const FVector2D& Q, float Up) const;
};

/** One blow of the axe: where it met the bark, how its blade slanted there, and the cut it went into. */
struct FWWBlow {FVector Place = FVector::ZeroVector; float Rises = 0.f; int32 Cut = 0;};

/** A tree, rock or ore boulder: hit it with the right tool, it gives items, then it is spent until it regrows. */
UCLASS()
class WILDWORKS_API AWWResourceNode : public AActor
{
	GENERATED_BODY()

public:
	int32 HitsRemaining() const {return HitsLeft;}
	int32 Given() const {return Gave;} // what the last blow brought
	/** What the next blow will bring. A tree gives nothing while it stands and all it holds as it goes. */
	int32 Owed() const {return RequiredTool != EWWTool::Axe ? YieldPerHit : HitsLeft <= 1 ? FMath::Max(YieldPerHit * Hits - Paid, 0) : 0;}
	/** All that is still to come of a tree when it goes; of a stone, what one blow brings. */
	int32 WholeYield() const {return RequiredTool != EWWTool::Axe ? YieldPerHit : FMath::Max(YieldPerHit * Hits - Paid, 0);}
	/** True once the axe has opened a real notch in the trunk (see Carve). */
	bool Carved() const {return !Cuts.IsEmpty() && !CutSkins.IsEmpty();}
	bool Marked() const {return !Cuts.IsEmpty();} // cut into somewhere, whether its bark can show it or not
	int32 LastCut() const {return Last;} // which of its cuts the last blow went into
	/** The last blow opened another place on a tree that was begun already: true once for each tree. */
	bool Strayed() {if (bToldStray || bSpent || Last < 1 || !Cuts.IsValidIndex(Last) || Cuts[Last].Blows != 1) return false; bToldStray = true; return true;}
	/** How thick the trunk was felt to be at the last cut, cm, and how many cuts there are. For the tree test. */
	float LastWide() const {return Cuts.IsValidIndex(Last) ? float(Cuts[Last].At.A * GetActorScale3D().X) : 0.f;}
	int32 CutCount() const {return Cuts.Num();}
	const class UCapsuleComponent* Fallen() const {return Body;} // the felled trunk while it is there
	const TArray<TObjectPtr<class UCapsuleComponent>>& Lying() const {return Posts;} // and what one walks into once it lies
	float LastDeep() const {return Cuts.IsValidIndex(Last) ? Cuts[Last].Way.B / FMath::Max(1.6f * Cuts[Last].At.A, .01f) : 0.f;} // 0 to 1
	/** The blade is worked loose after a blow: wood lets go of it with a small dry creak. Local, heard by the one who struck. */
	void Released();
	/** Stands again, whole. Called by its own timer, or by the Genesis session, which keeps its own clock. */
	void Regrow();
	/** Felled in an earlier sitting: a stump at once, without the fall. */
	void StayFelled(FVector Where = FVector::ZeroVector) {bSpent = true; Blow = Where; if (HasActorBegunPlay()) ShowSpent();}
	/** Where it was cut, in its own space: goes into the save, so the stump is as high after loading as it was left. */
	FVector CutPlace() const {return Cuts.IsEmpty() ? Blow : Cuts[Main()].Place;}
	/** Every cut in a trunk that still stands and the blows in it; and the same put back after loading. With Leans the single blows come after the
	 *  cuts, in their order, each with -1 - (the number of its cut) for a count; and a count of 0 says how much wood was given while it stood. */
	void Wounds(TArray<FVector>& Places, TArray<int32>& Blows, TArray<float>* Leans = nullptr) const;
	void Wound(const TArray<FVector>& Places, const TArray<int32>& Blows, const TArray<float>& Leans = {});
	void Twigs(UStaticMesh* Look, float Turn);
	/** Which of these nails can be driven in and something hung on it: the first whose way to the middle of the trunk meets wood, the trunk itself and not
	 *  the post that stands in for it, which goes straight down from there for 58 cm. At: on the bark. INDEX_NONE: it leans, or a branch is in the way. */
	int32 Plumb(const TArray<FVector>& Nails, FVector& At);
	/** Its own foot stands where it was felled, not the stump model. */
	bool OwnStump() const {return bStump;}
	AWWResourceNode();

	/** Server only. One hit, struck from From. Flat: square to the blade as it goes in, zero for a level cut. Returns false if the tool is wrong or the node is spent. */
	bool Hit(class UWWInventoryComponent* Harvester, EWWTool Tool, FVector From = FVector::ZeroVector, FVector At = FVector::ZeroVector, FVector Flat = FVector::ZeroVector);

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
	void Carve(FVector At, FVector Flat);
	int32 Meets(const FVector& P, bool bNearest) const;
	void Cleave(const FVector& P, int32 Into, TFunctionRef<float(const FWWCut&)> Slant);
	void Gash(const FWWCut& In, const FVector& P, float Rises);
	bool Swallowed(const FWWCut& Mark) const;
	bool Keep(FWWCut&& Mark);
	void Paint(int32 Which, const FVector& P, float Rises);
	void Grown(FWWCut& Cut) const;
	FVector2D MouthWay(const FWWCut& Cut, const FVector& P) const;
	float LeanOf(const FWWCut& Cut, const FVector& Flat) const;
	bool Open();
	bool Stump();
	void Deepen(int32 Only = INDEX_NONE);
	void Tell(class UMaterialInstanceDynamic* Skin) const;
	int32 Main() const;
	float DepthOf(const FWWCut& Cut, int32 Blows) const;
	/** The share of the trunk that still holds at its deepest cut, after More blows more in it. */
	float Held(int32 More) const;
	/** Blows left in the deepest cut before the rest cannot carry the tree. */
	int32 Left() const;
	FWWCut& NewCut(FVector Place);
	bool MeasureCut(FWWCut& Cut, float Reach = 3.5f);
	void TrueTrunk();
	bool Seek(FWWCut& Cut) const;
	bool Lies(const FWWCut& Cut) const;
public:
	bool SkirtGap(float& Most, float& Mean) const; // dev: how far the top of the roots stands off the bark, cm
private:
	class UDynamicMeshComponent* Wood(USceneComponent* On, UE::Geometry::FDynamicMesh3&& M, class UDynamicMeshComponent* Was = nullptr);
	void Trim(UE::Geometry::FDynamicMesh3& M, const FWWCut* Own, float Side, int32 From = 0, int32 To = MAX_int32) const;
	class UDynamicMeshComponent* Cap(UStaticMeshComponent* On, bool bLog);
	class UDynamicMeshComponent* Face(USceneComponent* On, int32 Which, bool bUpper, float Side, class UDynamicMeshComponent* Was = nullptr);
	class UDynamicMeshComponent* GashFaces(USceneComponent* On, float Side, class UDynamicMeshComponent* Was = nullptr);
	bool Wedge(UE::Geometry::FDynamicMesh3& M, const FWWCut& Cut, bool bUpper, int32 Across, int32 Rows, int32 Fine) const;
	void Heal();
	void Thud();
	void Surface();
	void ClearLog();
	UFUNCTION(NetMulticast, Unreliable) void MulticastStruck(FVector At, FVector From, FVector Flat);
	void Say(const TArray<TObjectPtr<USoundBase>>& Set, FVector At, float Volume = 1.f, float Pitch = 1.f, bool bFar = false, USceneComponent* On = nullptr);
	void Throw(FVector At, FVector Out, int32 Count, FLinearColor Color, float Small, float Big, float Speed, float Seconds);
	void ShowSpent();
	class UGenesisSession* Watcher() const;
	void Rain(FVector At, float Wide, int32 Count, float Loud);

	UPROPERTY() TObjectPtr<UStaticMesh> FullMesh;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Exact; // the scanned trunk, only for the rays of MeasureCut
	UPROPERTY() TArray<TObjectPtr<USoundBase>> HitSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> FallSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> BarkSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> CrackSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> BranchSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> LeafSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> SplashSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> RushSounds; // a whole crown going through the air, two or three seconds
	FVector RestLocation = FVector::ZeroVector;
	FRotator RestRotation;
	FVector RestScale = FVector::OneVector;
	void Fit();
	int32 HitsLeft = 0;
	int32 Paid = 0, Gave = 0; // the wood it has given so far, and at the last blow
	float Shake = 0.f;   // seconds of hit shudder left
	FVector ShakeWay = FVector::ZeroVector; // which way the blow pushed
	float LandingAngle = 87.f;
	// The felled trunk: a heavy capsule the physics engine topples, with the tree drawn on it. The actor itself is the stump by then.
	UPROPERTY() TObjectPtr<class UCapsuleComponent> Body;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Log;
	float Landed = -1.f;  // seconds since the trunk first hit something hard, or -1
	// What breaks off its crown as it comes down: its own boughs (Art/blender/limbs.py), each a small body that lies beside the trunk as long as that does.
	UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Boughs;               // the shapes, fetched while it falls
	UPROPERTY() TArray<TObjectPtr<class UBoxComponent>> Limbs;        // the ones that lie about
	TArray<float> Calm;                                               // how long each has lain still
	int32 Due = 0, Snaps = 0;                                         // how many have still to break, and of how many
	float NextSnap = 0.f;                                             // when the next one goes, seconds after the landing
	FTransform Lay;       // how the crown lies on the trunk's body when it has swung out (Sway)
	bool bSways = false;
	void Shatter();
	void Snap();
	void Tumble(float Dt, bool bSinks);
	void Sway();
	void Roll(float Out);
	TArray<FWWCut> Gashes; // the marks single blows left on and about the lips of a cut, each where the blade went in and slanting as it did
	bool bSlants = false; // its bark can show a slanting cut (Tools/notch_fx.py, build 10)
	int32 Slots = 16;     // how many cuts, and how many gashes besides, its bark can show
	TArray<FWWCut> Cuts;  // each fed to the trunk's material, which stops drawing its wedge. None is ever taken back while the tree stands
	TArray<FWWBlow> Struck; // every blow so far: what goes into the save
	UPROPERTY() TArray<TObjectPtr<class UDecalComponent>> Marks; // painted ones, where the bark cannot be cut or has no room for one more
	bool bToldStray = false;
	int32 Last = 0;       // the one the last blow went into
	int32 Settled = -1;   // the one that decided which way it goes
	UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> Whole; // the materials before the cut
	UPROPERTY() TArray<TObjectPtr<class UMaterialInstanceDynamic>> CutSkins;
	TArray<int32> CutSlots; // the material slots CutSkins are in
	UPROPERTY() TArray<TObjectPtr<class UDynamicMeshComponent>> Faces; // two to a cut, the lower and the upper one
	UPROPERTY() TObjectPtr<class UDynamicMeshComponent> Nicks;         // and all the gashes' in one
	FVector Blow = FVector::ZeroVector; // where it was cut, for a stump that was loaded
	UPROPERTY() TArray<TObjectPtr<class UDynamicMeshComponent>> LogFaces; // bared wood on the felled trunk
	float Closed = 0.f;     // how far over (radians) the mouth of the cut has shut and the trunk turns on its lip instead
	FVector Lip = FVector::ZeroVector;
	UPROPERTY() TObjectPtr<class UDynamicMeshComponent> StumpTop; // the cut wood on the stump that stays
	bool bStump = false;    // the mesh is drawn only up to the cut
	FVector Pivot = FVector::ZeroVector, ArmLocal = FVector::ZeroVector; // the hinge the trunk goes over on, and the body's middle from it
	TArray<FVector4> Spine; // the trunk above the cut as it has grown, in the tree's own space: where its middle runs and how thick it is
	void Grow();
	// A rock that is mined keeps its size and comes apart, in the pieces it was cut into beforehand (Art/blender/rubble.py, Tools/rubble_import.py).
	UPROPERTY() TArray<TObjectPtr<UStaticMesh>> Bits;                // the shapes of its pieces
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Shards;     // the ones that still stand, each at its own number; none before the first blow
	/** Way: which way it leaves the rock, a cm a second. Still: how long it has lain, -1 once it is laid to rest. Tilt: a piece that stands in the soil
	 *  does not fall; it leans out over this axis, from where it was. */
	struct FWWLoose {TWeakObjectPtr<UStaticMeshComponent> Bit; float Age = 0.f, Life = 60.f, Sunk = -1.f, Still = 0.f; bool bOut = false; FVector Way = FVector::ZeroVector, Tilt = FVector::ZeroVector, Foot = FVector::ZeroVector; FTransform Stood; float Tall = 0.f;};
	TArray<FWWLoose> Rubble;                                        // what has come off and lies about
	FTimerHandle RubbleClock;
	void Wear(FVector At);
	void Loosen(UStaticMeshComponent* Bit, const FVector& Flow, float Life, bool bSoft, bool bPiece);
	bool Clear(const UStaticMeshComponent* Bit) const;
	void Rouse(const FBox& Round);
	UStaticMeshComponent* Crumb(FVector At, float Size, bool bFresh, UStaticMesh* Shape = nullptr);
	void Settle();
	void Mend();
	UPROPERTY() TArray<TObjectPtr<class UCapsuleComponent>> Posts; // what one walks into once it lies: along the spine
	void Harden();
	void Tangle(const FVector& Up, float Dt);
	float Crackle = 0.f; // how far someone has gone through its crown since it last rustled, cm
	float TopSpeed = 0.f, Still = 0.f; // the crown's speed a frame ago; seconds the felled trunk has lain without moving
	float Lean = 0.f;     // degrees the wounded tree already hangs towards FallYaw
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Feet; // the roots: they stay as they are when the tree sways, falls or is a stump
	void Root();
	void Bare(const FWWCut& Cut);
	float Skirt = 0.f; // how high the roots were before a cut brought them down, or 0
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Dead; // dry twigs round the lower trunk; the first blow brings them down
	void Strip(bool bLoud);
	bool bMetMan = false; // this fall has already come down on the player
	bool bLoose = false;  // off the hinge
	void KickOff(const FVector& Up);
	void Cushion(const FVector& Up, float Dt);
	void Strike(const FVector& Up, float Dt);
	bool bCracked = false, bSwept = false; // the branches have gone; the crown's long rush has been heard
	float Rush = 0.f, Groan = 1.f; // how far the crown has swept since the air was last heard in it (cm), and the Up.Z the fibres last cried out at
 float Falling = -1.f; // seconds into the fall, or -1
};

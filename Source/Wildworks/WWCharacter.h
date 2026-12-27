#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "WWRules.h"
#include "WWCharacter.generated.h"

struct FInputActionValue;
class UInputAction;
class USoundBase;
class AWWResourceNode;
class AWWStation;
class AWWMachine;

USTRUCT()
struct FWWSoundSet
{
	GENERATED_BODY()
	UPROPERTY() TArray<TObjectPtr<USoundBase>> List;
};

// Going up a step is moving up, on and down again, and the engine takes it back when "on" was under 0.15 cm: too near the edge to stand.
// Whoever stands against a riser starts from rest, and above some hundred frames a second that first bit is always shorter: the player
// stood before a stair and did not go up. A step that failed for so little is tried again with one, three, six and ten centimetres.
UCLASS()
class WILDWORKS_API UWWMovement : public UCharacterMovementComponent
{
	GENERATED_BODY()
public:
	virtual float GetMaxSpeed() const override;
	virtual bool StepUp(const FVector& GravDir, const FVector& Delta, const FHitResult& Riser, FStepDownResult* OutStepDownResult = nullptr) override;
	int32 Tell = 0; // dev: so many more things that are touched and steps that are tried go to the log (-gxclimb)
	/** A running belt carries whoever stands on it. Velocity stays their own: on it one walks, stands and jumps as on the ground. */
	virtual void MaybeUpdateBasedMovement(float DeltaSeconds) override;
	virtual FVector GetImpartedMovementBaseVelocity() const override;
	FVector Borne = FVector::ZeroVector; // what the belt underfoot runs at, cm a second,
	float Grip = 0.f;                    // and how much of it they have: they pick it up, and lose it, in a fifth of a second
	bool bFlew = false;
protected:
	virtual void HandleImpact(const FHitResult& Hit, float TimeSlice = 0.f, const FVector& MoveDelta = FVector::ZeroVector) override;
};

UCLASS()
class WILDWORKS_API AWWCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	AWWCharacter(const FObjectInitializer& ObjectInitializer);
	friend class UGenesisSession;
	friend class FGXTables;
	friend class FGXParlour;
	friend class FGXLearn;
	friend class FGXSignal;
	friend class FGXScene;
	friend class FGXStove;
	friend class FGXBuilder;
	friend class FGXCoop;
	friend class FGXLobby;
	friend class FGXFelt;
	friend class FGXParty;
	friend struct FGXFinder;
	friend struct FGXHand; // dev: GenesisHand.cpp
	UPROPERTY(Transient) TObjectPtr<class UGenesisSession> Genesis;
	void FieldKey(int32 Value);
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	UPROPERTY(VisibleAnywhere) TObjectPtr<class UCameraComponent> Camera;
	float EyeFloor=-99.f, EyeWide=0.f; // the darkest the eye adapts to (EV100, WWGameState), and how much further under a roof by day (GenesisPose)
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> ToolMesh;
	/** First-person arms: a second copy of the body, frozen in a grip and carried by the tool. */
	UPROPERTY(VisibleAnywhere) TObjectPtr<USkeletalMeshComponent> Arms;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly) TObjectPtr<class UWWInventoryComponent> Inventory;

	/** How far the tool reaches, cm. */
	UPROPERTY(EditAnywhere, Category = Feel) float Reach = 320.f;
	UPROPERTY(EditAnywhere, Category = Feel) float SwingSeconds = 0.5f;
	UPROPERTY(EditAnywhere, Category = Feel) float WalkSpeed = 430.f;
	UPROPERTY(EditAnywhere, Category = Feel) float SprintSpeed = 900.f;

	/** 0..100. Long falls hurt; it mends by itself after a few quiet seconds. At 0 the player dies (GenesisDeath.cpp). */
	UPROPERTY(Replicated) float Health = 100.f;
	/** Always full: running does not tire you. Kept because the breathing and old huds read it. */
	float Stamina = 100.f;
	/** Shift + C while running: a slide. Seconds left in it, 0 when on your feet. */
	float Slide = 0.f;
	void StartSlide();
	/** How well a wound mends: the Genesis session lowers it with hunger. */
	float Heal = 1.f;
	bool bRunOn = false; // runs without the key being held (UWWUserSettings::bRunStays)
	float HealAfter = 5.f, HealEach = 6.f; // seconds after the last blow, and points a second (UGenesisSession::WildTick)
	/** Takes health away. True when that was the last of it. */
	bool Hurt(float Points, FVector Push = FVector::ZeroVector, FVector From = FVector::ZeroVector, FName By = NAME_None);
	/** The player's own voice. Not oftener than twice a second. */
	void Cry(bool bHard);
	/** What the screen shows of the last blow: where it came from (zero: nowhere) and how fresh it is, 1 to 0. */
	FVector HurtFrom = FVector::ZeroVector;
	float HurtShow = 0.f;
	/** Down low: an animal sees it late. */
	bool Low() const { return bDuck || Slide > 0.f; }
	/** Jumps chained by holding Space; each one adds speed. */
	int32 Hops = 0;
	static constexpr int32 MaxHops = 12;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	EWWTool Tool = EWWTool::Axe;
	/** What the crosshair is on right now (local player only); the HUD reads these. */
	TWeakObjectPtr<AWWResourceNode> TargetNode;
	TWeakObjectPtr<AWWStation> TargetStation;
	TWeakObjectPtr<AWWMachine> TargetMachine;
	/** Pack and hand-crafting panel (Tab). */
	bool bPack = false;
	/** Build mode (B): the menu while BuildPick is -1, then placing machine number BuildPick. */
	bool bBuild = false;
	int32 BuildPick = -1;
	/** The spot under the crosshair can take the machine. */
	bool bCanPlace = false;
	static bool SupportedSite(UWorld* World, const FVector& Base, float Yaw, UStaticMesh* Model, float Scale);
	/** Settings menu (Esc): open, and the selected row of WWSettingRows(). */
	bool bMenu = false;
	// The OWUI menu pack (Content/OWUI, blueprint only), when present, is the pause and settings interface.
	UPROPERTY() TObjectPtr<UActorComponent> Owui;
	bool bOwuiOpen = false, bOwuiTried = false;
	bool bOwuiEsc = false; float OwuiTime = 0, OwuiEscAt = 0;
	UObject* OwuiCall(const TCHAR* Name, const TCHAR* Spaced, UObject* Arg);
	void OwuiWatch(float Dt);
	/** Bug report box (F8): open, and the last result to show on the HUD. */
	bool bReporting = false;
	FString BoxTitle; // over the box when it asks for something else; empty: it is a report
	FString ReportStatus;
	double ReportStatusUntil = 0; // by the clock on the wall: the menu stops the world's
	void OpenReport();
	int32 MenuRow = 1;

	virtual void Tick(float Dt) override;
	virtual void BeginPlay() override;
	virtual void Landed(const FHitResult& Hit) override;
	/** Knocks the view down by this many cm; it springs back. A hit, a landing, a tree crashing nearby. */
	void Jolt(float Cm) { Dip = FMath::Min(Dip + Cm, 22.f); }
	void Snag(float By) { Caught = FMath::Max(Caught, By); } // branches hold him: told anew every frame, see Tangled
	/** One line to type into, over whatever is on the screen. Done gets what was typed, if Enter was pressed on anything. */
	void OpenBox(const FString& Hint, const FString& Was, TFunction<void(const FString&)> Done);

protected:
	virtual void SetupPlayerInputComponent(UInputComponent* Input) override;

private:
	void Move(const FInputActionValue& V);
	void Look(const FInputActionValue& V);
	void Use();
	void Strike();
	void SwitchTool();
	void Option(int32 Index);
	void Sprint(bool bOn);
	void ToggleMenu();
	void TogglePack();
	void ToggleBuild();
	void TurnGhost();
	void CloseReport();
	void SendReport(const FString& Text);
	void MenuNav(int32 Rows, int32 Dir);
	void Sound(const TArray<TObjectPtr<USoundBase>>& From, float Volume = 1.f);
	void Foot(const TArray<TObjectPtr<USoundBase>>& From, FVector At, float Volume, float Pitch = 1.f);
	void Footprint(bool bLeft);

	UFUNCTION(Server, Reliable) void ServerHit(AWWResourceNode* Node, EWWTool WithTool);
	UFUNCTION(Server, Reliable) void ServerUseStation(AWWStation* Station, int32 Index);
	UFUNCTION(Server, Reliable) void ServerSpeed(float MaxSpeed);
	void ApplySpeed();
	bool SurfaceSound(const FHitResult& Floor,float Volume,int32 Gait=0);
	float Wade=0; // how deep the feet stand in water, cm
	float Wedged=0; // seconds he has pushed without getting on
	float Tangled=0,Caught=0; // how much the crown of a felled tree holds him, 0 to 1, and what he has met of it since the last frame
	/** Deeper than the chest the ground lets go and the player swims. Some sixty metres from any shore the strength goes: a current draws them
	 *  to the nearest one, stronger than their arms, and lets go when it is close. Water never kills. */
	bool Shore(double Level, float From, float To, FVector& At) const; // the nearest place one can stand by the water
	void Swim(float Dt);
	bool bSwim=false, bWorn=false;
	FVector ShoreAt=FVector::ZeroVector; // where the current goes
	float ShoreIn=0;                     // seconds until it is looked for again
	float Dive=0;                        // how far the eye is under the water, cm
	FVector Stood=FVector::ZeroVector;   // the last place the feet stood on ground
	float Stroke=0, Afloat=0;            // cm since the last stroke was heard, seconds the current has made no way
	/** Somewhere to stand at the bank ahead, up to a man's reach over the water: Ashore finds it, and the arms pull the body up onto it. */
	bool Ashore(FVector Way, double Level, FVector& To) const;
	virtual void CalcCamera(float Dt, struct FMinimalViewInfo& Out) override;
	void LeaveWater();
	/** Under the surface: down with the crouch key, or by swimming on while looking down; up with the jump key. He holds his breath for three quarters
	 *  of a minute, then he is carried up. Water never kills. */
	void DiveTick(float Dt, double Level, const FVector& Feet, double Bed);
	void Submerge(double Level);         // how it looks and sounds with the eyes under water
	bool bUnder=false, bGasp=false, bNearWater=false; // gasp: out of breath, on the way up
	float Breath=1, UnderFor=0, NoDive=0;// what is left of it; seconds under; seconds until he can go down again
	float Drawn=0, DrawnTo=0;            // how much lower the eyes are than a standing man's: over a shallow bed he lies in the water, cm
	UPROPERTY(Transient) TObjectPtr<class UMaterialInstanceDynamic> Murk; // Tools/under_fx.py
	UPROPERTY(Transient) TObjectPtr<class USoundMix> Muffle;
	bool bMurk=false;
	/** What is too steep to walk, of earth or rock, is climbed with the hands while he pushes against it; and beside an edge the jump key, held, pulls him up. */
	bool Climb(float Dt, const FVector& Feet);
	bool Face(FVector Way, FHitResult& Wall) const; // ground of that kind, right before him
	void Hold(const FHitResult& Wall);
	void LetGo();
	void TakeBack();
	void PullUp(FVector To);
	float Scaling=0, ScaleBeat=0, Losing=0, Pushed=0; // seconds on the wall, where the arms are in their turn, seconds without a hold, seconds pushed without getting on
	FVector Grasp=FVector::ZeroVector;   // the way the wall faces
	float Haul=0, HaulLong=1, Stuck=0;   // how far the pull has come (0 none, to 1), its seconds; how long the swimmer has pushed against something
	FVector HaulFrom=FVector::ZeroVector, HaulTo=FVector::ZeroVector;
	FName HeldDry;                       // what the hand held on land
	bool bLeftFoot=false; // the foot that landed last
	int32 Greenery();
	void JumpKey(bool bDown);
	UFUNCTION(Server, Reliable) void ServerCraft(int32 Recipe);
	UFUNCTION(Server, Reliable) void ServerUseMachine(AWWMachine* Machine, int32 Index);
	UFUNCTION(Server, Reliable) void ServerBuild(int32 Def, FVector Location, float Yaw);

	// Input is built in code so the game does not depend on hand-made input assets.
	UPROPERTY() TObjectPtr<class UInputMappingContext> Mapping;
	UPROPERTY() TObjectPtr<UInputAction> MoveAction;
	UPROPERTY() TObjectPtr<UInputAction> LookAction;
	UPROPERTY() TObjectPtr<UInputAction> JumpAction;
	UPROPERTY() TObjectPtr<UInputAction> UseAction;
	UPROPERTY() TObjectPtr<UInputAction> ToolAction;
	UPROPERTY() TObjectPtr<UInputAction> SprintAction;
	UPROPERTY() TArray<TObjectPtr<UInputAction>> OptionActions; // also holds the menu actions
	TArray<TPair<FKey, UInputAction*>> FixedKeys; // kept alive by OptionActions
	TArray<TPair<FName, UInputAction*>> OwnKeys;  // by WWKeys' names
	void ApplyKeys();
	/** Shows where the machine being placed will stand. */
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Ghost;
	UPROPERTY() TObjectPtr<UStaticMesh> AxeMesh;
	UPROPERTY() TObjectPtr<UStaticMesh> PickaxeMesh;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> ForgeSounds;
 UPROPERTY() TArray<TObjectPtr<USoundBase>> WaterSteps;
 UPROPERTY() TArray<TObjectPtr<USoundBase>> StoneSteps;
 UPROPERTY() TArray<TObjectPtr<USoundBase>> StepSounds;
	UPROPERTY() TMap<FName, FWWSoundSet> Steps; // "grass_walk", "mud_run", "rock_jump", ..., "brush"
	TArray<TWeakObjectPtr<class UInstancedStaticMeshComponent>> Trees, Plants; // painted foliage, found on the first step
	float BrushLook = 0.f, BrushRun = 0.f;
	FVector PlantsFrom = FVector::ZeroVector; // where they were looked for
	bool bPlantsFound = false, bInPlants = false;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> SwishSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> RunSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> LandSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> PainSounds; // three for a knock, then three for a heavy blow (Tools/voice_audio.py)
	double Cried = -9.;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> SlideSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> PickSounds;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> UiMove;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> UiSelect;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> UiBack;
	UPROPERTY() TObjectPtr<UMaterialInterface> FootprintMaterial;
	UPROPERTY() TObjectPtr<UMaterialInterface> PrintDeep;  // Tools/rain_fx.py: the shape pressed in, and its shade
	UPROPERTY() TObjectPtr<UMaterialInterface> PrintShade;
	FName Underfoot; // what the last step was heard on

	TSharedPtr<class SWidget> ReportWidget;
	FString ReportDraft; // what could not be sent: it stands in the box the next time
	float GhostYaw = 0.f;
	FVector Camp = FVector::ZeroVector; // where a fallen player wakes up
	float SinceHurt = 0.f;
	float OnGround = 0.f;   // seconds since the last landing
	bool bSprint = false;
	bool bSand = false;     // the desert map: steps sound like sand
	const TArray<TObjectPtr<USoundBase>>& SandSounds() const { return SandSteps; }
	UPROPERTY() TArray<TObjectPtr<USoundBase>> SandSteps;
	bool bJumpHeld = false;
	float Swing = 0.f;      // seconds left in the current swing
	bool bStruck = false;   // this swing already landed
	float Stride = 0.f;     // walk cycle phase, radians
	float Stumble = 0.f;    // seconds until the legs carry again after a long fall
	float Dip = 0.f;        // camera drop after landing, cm, springs back to 0
	FVector BodyDrop = FVector::ZeroVector; // how far the body's own neck has gone forward (X) and down (Z) in a landing: the eyes go with it
	float Crouch = 0.f;     // camera drop while sliding or ducked, cm
	float Stoop = 0.f;      // how much lower the body is made in tight places, cm; the eyes stay up
	bool bDuck = false;     // crouch held at a walk
	FVector2D Sway = FVector2D::ZeroVector; // tool lag behind the mouse
};

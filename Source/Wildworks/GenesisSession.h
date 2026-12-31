#pragma once
#include "CoreMinimal.h"
#include <atomic>
#include "Engine/HitResult.h"
#include "CollisionQueryParams.h"
#include "GenesisWorld.h"
#include "GenesisSession.generated.h"

enum class EWWAnimal : uint8;
class AWWCharacter;
class AWWHUD;
class AWWIsland;
class AStaticMeshActor;
class UStaticMeshComponent;
class UAudioComponent;

// The interface palette, from docs/brand-guidelines.md. One accent (Ember); Moss and Rust only say can / cannot.
namespace GXC
{
	inline FLinearColor Hex(uint32 V, float A = 1.f) { FLinearColor C(FColor((V >> 16) & 255, (V >> 8) & 255, V & 255)); C.A = A; return C; }
	inline const FLinearColor Ink = Hex(0x0B1114, .94f), Soft = Hex(0x18242A, .92f), Line = Hex(0x2B3D44), Text = Hex(0xE6ECE8), Muted = Hex(0x8FA3A6),
		Green = Hex(0x5FD3A0), Copper = Hex(0xF28A3C), Red = Hex(0xE5533A), Hot = Hex(0x4A2A14, .96f), OnEmber = Hex(0x0B0703);
	// The drawing a building is before it stands: it fits; it fits, but as a plan, for want of materials; it cannot stand there.
	inline const FLinearColor HoloFits = Hex(0x8CC96B), HoloPlan = Hex(0x8FB9E6), HoloBad = Hex(0xE56A4E);
}
struct FGXVisual
{
	TWeakObjectPtr<AStaticMeshActor> Body;
	TWeakObjectPtr<AStaticMeshActor> Part;
	TWeakObjectPtr<AStaticMeshActor> Light;
	TArray<FVector> Path; // a belt: the way things ride, and how far along each point is
	TArray<float> Along;
	float Pace=0; // a belt: how fast its rubber runs now, cm a second
	float Fresh=99,Newest=MAX_flt; // a belt out of a smelter: how long ago the last bar came onto it, and where that one is (Turns is its heat)
	int32 Dark=-1; // a machine: whether what glows on it is out (custom primitive data 1, Tools/works_import.py)
	int32 Spits=-1; // a campfire: what its sticks show now (GenesisMeal.cpp)
	TWeakObjectPtr<class UStaticMeshComponent> Turns,Wheel; // the big miner (GenesisLodes.cpp): its auger, the wheel of its crusher, the ore on its trough. The big press: its ram and its guard. The big smelter: the melt, the gate of the mould, the bars. The oil well: its crank, its arms, its rod
	TArray<TWeakObjectPtr<class UStaticMeshComponent>> Lumps;
	TArray<TWeakObjectPtr<class UStaticMeshComponent>> Leaves;TArray<float> Ajar; // the doors of the player's house, the front one first, and how far each is open
	float Drill=0,Ride=0; // how far it is through one bite, and how far the trough has run; or how far down ram or gate, and guard, are; all 0 to 1. Of the oil well: the angle of its crank, and how fast that turns, 0 to 1. Of the big generator: Ride 1 while it runs, Pace how far it has run up, Fresh how long since it began or ended, Newest when it last gave power
};
struct FGXNews;
struct FGXTruth;
struct FGXStand;
struct FGXMate;
struct FGXHold; // GenesisPose.cpp: how a tool is held and swung
struct FGXStance;
struct FGXHudPen; // GenesisHUD.cpp
struct FGXPickup
{
	int32 Id;
	FName Kind;
	TWeakObjectPtr<AStaticMeshActor> Model;
	int32 Count;
	TWeakObjectPtr<AActor> Tree=nullptr; // what it hangs on, and where it comes down when that is felled
	FVector Fall=FVector::ZeroVector;
	FTransform Hung; double DownAt=0; float Down=-1; // on its way down: where from, since when, how much of the way
};
struct FGXKeptMate {FString Name;int64 Seen=0;float Together=0;}; // a friend who has played in it
struct FGXKept {bool bAny=false,bWhole=false,bNewer=false;int32 Era=0,Mode=0;float Time=0,Played=0;FDateTime When=FDateTime(0);TArray<FGXKeptMate> Mates;}; // a saved game as its place shows it: there is a file, it can be read, or it cannot because a newer game wrote it
struct FGXTap {const TCHAR* Keys;FString Says;int32 Key;}; // a hint at the foot of a menu: "Up|Down", what they do, and the key a click on it stands for (0: none)
struct FGXTapped {FBox2D Box;int32 Key;};
UCLASS()
class UGenesisSession : public UObject
{
	GENERATED_BODY()
public:
	/** Editor tool, for Tools/outfit_import.py: writes the drawn, skinned part of a cloth or outfit asset into an empty skeletal mesh (one with bones is left as it is) and gives it its skeleton. */
	UFUNCTION(BlueprintCallable, Category="Genesis") static bool ExportOutfit(UObject* Outfit, class USkeletalMesh* Mesh, class USkeleton* Skeleton);
	/** Editor tool, for Tools/build_plains.py: a landscape of Components x Components pieces (126 m each), centred on the origin of Context's level: flat, but for gentle swells and hollows Rough cm high. */
	UFUNCTION(BlueprintCallable, Category="Genesis") static bool MakeLandscape(AActor* Context, class UMaterialInterface* Material, int32 Components, float Rough, float Hills, const TArray<FVector4>& Shapes);
	/** Editor tool: bakes what the landscape's material says about grass and physical materials into the level Context is in. Do it before saving, or a game run has neither. */
	UFUNCTION(BlueprintCallable, Category="Genesis") static bool BakeLandscape(AActor* Context);
	UFUNCTION(BlueprintCallable, Category="Genesis") static int32 CheckGrass(AActor* Context); // editor: how many pieces of the landscape keep their grass at another height than their ground
	UGenesisSession();
	UPROPERTY() TObjectPtr<AWWCharacter> C;
	UPROPERTY() TObjectPtr<UGenesisSave> S;
	UPROPERTY() TMap<FName,TObjectPtr<UStaticMesh>> Models;
	double TowerWire=905; // how high a tower holds its wire; the newer model is taller
	UPROPERTY() TMap<FName,TObjectPtr<class USoundBase>> Sounds;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> ViewParts;
	UPROPERTY() TObjectPtr<class UPoseableMeshComponent> Fingers[2]; // the skinned gloves, right then left
	UPROPERTY() TObjectPtr<class UPoseableMeshComponent> Body; // your own body: the ready-made mannequin (GenesisArms.cpp)
	UPROPERTY() TArray<TObjectPtr<class UAnimSequence>> BodyClips;
	UPROPERTY() TArray<TObjectPtr<UObject>> BeastModels; // AWWAnimal::Fetch
	TSharedPtr<struct FGXBody> Rig;
	UPROPERTY() TObjectPtr<class UPoseableMeshComponent> Shade;  // the same body, unseen: the player's shadow on the ground
	UPROPERTY() TObjectPtr<class UPoseableMeshComponent> Figure; // and whole, in the suit window; only the supplied character
	bool bOwnHands=false; // the supplied character: its own gloved hands hold the tools
	void MakeBody();
	TSharedPtr<FGXBody> BonesOf(class USkeletalMesh* Skin,bool Own,float& Lift,FVector2D Slants,float Flesh); // Slants: how far aslant the axe's shaft crosses the right palm and the left, degrees; Flesh: from a finger's bone to its skin
	void PoseFigure(const FQuat& Turn);
	void PoseBody(float Dt,const FTransform* Grip,const bool* Shown,const bool* OnShaft,bool Seen);
	// and its limbs
	void PlantFeet(float Plant,const TArray<FTransform>& World);
	void FeetOnRungs(float Rungs,const TArray<FTransform>& World,const FTransform& Faces,const FVector* Ankles);
	void PoseArm(float Dt,int32 Side,const FTransform* Grip,const bool* OnShaft,const TArray<FTransform>& World,const FTransform& Faces,const FTransform& View,bool UsePick);
	void MeasureHands(float& Held);
	float HealthTrail=-1,HealthLast=-1,HealthFlash=0;
	bool bAllGoals=false; // the compass key is held: the corner tells everything, not only what is next
	const void* HintOf=nullptr;float HintFor=0; // the goal whose hint stands in the corner, and for how many seconds it has been read
	FString HintEnd;float HintEndFor=0; // the same of what is only good to know
	float GoalsLow=0; // where the goals in the corner end, on the 1080 screen: a machine's box stands under them
 float Curl[2]={0,0}; // how closed each hand is, 0 open to 1 round a tool
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Veil; // rain or snow in the air
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> VeilLook;
	UPROPERTY() TObjectPtr<class UInstancedStaticMeshComponent> Rings; // where drops meet the ground
	UPROPERTY() TObjectPtr<class UInstancedStaticMeshComponent> Crowns; // and what they throw up
	UPROPERTY() TObjectPtr<class UDecalComponent> SoakOver[2]; // the wet on all that stands in the rain
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> Soaks[2];
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Stroke; // the last lightning, seen
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> StrokeLook;
	bool bStroke=false;
	float Roofed=0;
	float RoofLook=0,FireLook=0; bool bOverhead=false; // something of the island's own is over his head: a house, a wagon, a wreck's deck
	bool Overhead() const;
	UPROPERTY() TObjectPtr<class UMaterialParameterCollection> Skies; // Wet: how wet the ground is
	TArray<float> RingAge;
	float Flurry=0,Damp=0,Pours=-1,Force=1,Cloud=0,Mist=0,Windy=0,SnowSpell=0,Icy=0; // all 0 to 1, and slow
	int32 Spell() const {return int32(S->Time/420);} // seven minutes of one weather, nearly two and a half hours of the day
	UPROPERTY() TObjectPtr<class UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> Soil;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> Needle;
	UPROPERTY() TObjectPtr<class UMaterialParameterCollection> Climate;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> Ground;
	UPROPERTY() TObjectPtr<UAudioComponent> WindLoop;
	UPROPERTY() TObjectPtr<UAudioComponent> NoteVoice; // reads the open page aloud
	UPROPERTY() TObjectPtr<class USoundWave> NoteWave; // it is about to
	UPROPERTY() TObjectPtr<UAudioComponent> RainLoop;
	UPROPERTY() TArray<TObjectPtr<UAudioComponent>> Rains; // rain_light, rain, rain_heavy, rain_roof; empty where they have not been brought in
	UPROPERTY() TObjectPtr<UAudioComponent> BirdLoop;
	UPROPERTY() TObjectPtr<UAudioComponent> LeafLoop;
	UPROPERTY() TObjectPtr<UAudioComponent> MusicLoop;
	UPROPERTY() TObjectPtr<UAudioComponent> NightLoop;
	UPROPERTY() TObjectPtr<UAudioComponent> BreathLoop;
	UPROPERTY() TObjectPtr<UAudioComponent> Radio;
	UPROPERTY() TObjectPtr<UAudioComponent> MateVoice; // the friend, talking (WWTalk)
	TArray<FGXVisual> Bodies;
	TArray<FGXVisual> Lines;
	TArray<FGXPickup> Items;
	static constexpr int32 ShelfCount=8;
 TArray<int32> Shelves[ShelfCount];
 int32 Shelf=0,BuildHover=-1;
 UPROPERTY() TObjectPtr<UTexture2D> SiteKit[2];
	TArray<int32> Recipes;
	TWeakObjectPtr<AStaticMeshActor> Station;
	TWeakObjectPtr<AStaticMeshActor> Preview;
	TWeakObjectPtr<AActor> Focus;
	TWeakObjectPtr<AActor> Contact;
	FVector Placement, Aim;
	FName Building, Pending;
	int32 Unit=-1, Pickup=-1, StartId=0, Support=0, Page=0, Selected=-1, BagPage=0, Weather=-1;
	float Yaw=0, Acc=0, Intro=0, Action=0, ActionLength=0, OpenAmount=0, Spin=0, Equip=0;
	float Wet=0, Gust=0, Voice=0, ToastTime=0, SinceSave=0, Average=.02f, RotationOffset=0;
	bool Valid=false, ShowFPS=false, NoSave=false, TestWeather=false, Covered=false, ShowSuit=false;
	bool bEndless=false; // the pack has no bottom: the creative game; dev, -gxkit
	bool bLedger=false;  // the factory window is open
	bool bPointer=false, bReady=false, bRecorded=false, bContact=false;
	// The title screen: 0 playing, 1 main rows, 2 new game (how to play it), 3 load game (the places), 4 new game with all places taken (pick one).
	int32 Title=0, TitleRow=0, Map=0;
	// A map with no single "Terrain" mesh (Electric Dreams: landscape, streamed in pieces). Everything the game stands on the
	// ground is placed around Origin, and only once the pieces around the player have arrived (Populate).
	FVector Origin=FVector::ZeroVector;
	bool bPlaced=false, bDemo=false, bResumed=false;
	float PlaceWait=0, LoadShown=0; // LoadShown: the share on the loading screen, which never goes back
	double LoadSeen=0;
	uint8 PlacementStage=0;
	// Placed, but still behind the loading picture until it can be drawn without stops (GenesisReady.cpp).
	bool bGetsReady=false;
	bool bSetDown=false; // dev: everything of this world has been set down; bGetsReady says the rest
	double ReadyFrom=0, ReadyLast=0, ReadyMoved=0, ReadyMean=.05, ReadyLookAt=0, ReadyEnd=0, ReadyBusy=0, ReadyCount=0, ReadyGrew=0;
	int32 ReadyCalm=0, ReadyWay=0, ReadyLeft=0, ReadyMost=0, ReadySlow=0, ReadyWants=0, ReadySeen=0, ReadyPoor=0, ReadyLeast=0, ReadyRest=0, ReadyStuck=0, ReadyGrass=0, ReadyQuiet=0, ReadyFits=0; bool bReadyLate=false;
	const TCHAR* ReadyLate=nullptr; // what came last
	float ReadyShare=0; // of this last part of the way
	FRotator ReadyView=FRotator::ZeroRotator;
	bool Ready(float Dt);
	bool BarFull(double Now1);
	void Fetch(); // what play would read from the disk at its first need, a file at a time
	TSharedPtr<struct FStreamableHandle> Soon; // keeps it
	void TryLamp(); // the shaders of a lamp's shadow are made ready with the rest
	TWeakObjectPtr<class UPointLightComponent> ReadyLamp;
	bool Weighs(double Took); // what of the picture a slow card is slow at
	int32 WeighAt=-1, WeighFrame=0;
	float WeighWas=0;
	double WeighSum=0;
	FString WeighTold;
	void ReadyLook(struct FMinimalViewInfo& Out) const;
	bool bOpens=false; // the program has just begun: the title itself waits behind the loading picture
	void Opening();
	void TitleRests(bool bFirst=false); // the world behind the title's painted picture is not drawn, nor the one that is just being furnished
	bool Stocked();       // what furnishing the island reads from the disk has been read beside the picture
	bool Furnish();       // the parts of Populate, one a frame; true: all is done
	bool Arrange();
	int32 PlacePart=0, PlaceOwn=0; // which part is next; how many trees of the map's own can be felled
	TArray<TWeakObjectPtr<class AWWResourceNode>> PlaceNodes; // those that still wait for their branches and their notches
	TArray<TWeakObjectPtr<UStaticMeshComponent>> WaterPlanes;
 bool InWater(const FVector& Feet) const;
 float SolidWait=0; TSet<TWeakObjectPtr<class UInstancedStaticMeshComponent>> SolidDone; void MakeSolid();
	void Populate();
	void Seams();
	bool OwnTrees(double Until);
	void SpawnNodes();
	float Halt=0, Bitten=-1; // a blow that lands stops the tool for a moment; seconds since it landed, -1 when it met nothing
	// One swing of a held tool (GenesisPlay.cpp, Strike): Length of the blow in seconds, From..To the part of it in which the
	// edge can bite, Radius of the edge and Reach from the eye in cm, Jolt of the view, Stop and Pull: seconds held in the wood and dragged out of it.
	struct FGXTool{FName Name;float Length,From,To,Radius,Reach,Jolt,Stop,Pull;};
	static const FGXTool& Tool(FName Held);
	bool TooFar(const class AWWResourceNode* Node) const; // looked at, but its tool does not reach it from here
	void Strike();
	void Bite(const FHitResult& H,FVector Way,float Progress);
	TArray<FVector,TInlineAllocator<3>> Edge; // where the edge's three points were last frame, as directions from the eye
	float EdgeAt=0, BiteAt=0; // how far through the blow the edge was last frame, and where it bit
	int32 SwingId=0; // every swing has its own number: one swing, one bite
	int32 AxeWay=0; // which of the axe's blows it is (GenesisPose.cpp, HoldOf): 0 aslant over the shoulder, 1 steeply down, 2 level, 3 rising
	void NextAxeWay();
	FVector BladeFlat() const; // square to the flat of the axe as it goes in, in the world: how its mark slants
	float Pull=0, Queued=0;
	bool bHoldSpent=false,bWasWindow=false; // the button that is down was pressed in a window, or he has eaten since: it strikes again only after it was let go
	bool bStruck=false, bSwished=false;
	FName Swung;
	TWeakObjectPtr<const AActor> Barred; // what else the edge met in this swing
	bool bHangs=false; // a dead branch is on its way down
	struct FGXDeposit{FName Item;FVector Pos;float Radius;float Rich=1;FName Key;}; // Rich: how many times faster a miner fills on it. Key: one of the island's, by which the save knows it was seen
	TArray<FGXDeposit> Deposits;
	const FGXDeposit* DepositAt(FVector P) const {return Deposits.FindByPredicate([&](const FGXDeposit& D){return FVector::Dist2D(D.Pos,P)<=D.Radius;});}
	// GenesisLodes.cpp: the beds of cracked rock in a deposit, and the big miner that stands on one
	struct FGXLode{FName Item;FVector Seat;TWeakObjectPtr<AStaticMeshActor> Body;}; // Seat: where the miner stands
	TArray<FGXLode> Lodes;
	void LayLodes();
	void HandStones(const TArray<FVector>& Laid); // stones small enough for the pickaxe, in the beds that have none; Laid: where lodes lie or would
	void LodeTest();
	bool LodeLie(FVector P,float Heading,FTransform& Lie) const;
	const FGXLode* LodeAhead() const; // the free one that a miner in hand sits on by itself
	const FGXLode* LodeFor(FVector P) const; // the nearest free one of the deposit there
	bool LodeTaken(const FGXLode& L) const;
	const FGXLode* LodeUnder(FVector P,double Reach) const;
	const FGXLode* LodeBy(FVector P,double& Off) const; // the nearest free one to a place, and how far it is from the player
	bool Lode(const AActor* A) const;
	FName Shape(FName K,bool bBig=true); // the model of a kind as it is built now
	FName Shown(FName K) const; // the same, where nothing may be brought in
	struct FGXLarge{FName Kind,Look;double Mouth;FVector Sock,Flue;float Thick=1;double In[3]={0,64,-64};double Flank=68;}; // Mouth: from the middle to where a belt goes in and out; Sock: where its wire is plugged in; Flue: where its smoke comes out; Thick: how much more of it than from the small one; In: how far to the side its ways in lie; Flank: how far out its ways out at the sides
	double Rests(FName Look) const; // how far the ground may fall away under the corners of a machine at its real size
	static const FGXLarge* Large(FName K);
	static double PadOf(const FGXUnit& U) {return U.Big?330:176;} // how high over the ground a drone stands on its port
	void DressMiner(const FGXUnit& U,FGXVisual& V);
	void Drill(float Dt);
	void DressWorks(const FGXUnit& U,FGXVisual& V); // what moves on the big press and the big smelter
	void RunWorks(float Dt);
	void RunPack(const FGXUnit& U,FGXVisual& V,float Dt);
	bool Robotic(); // the two robots of the big assembler and its cell without them have been brought in
	static bool Plant(const FGXUnit& U) {return U.Big&&(U.Kind=="FuelGen"||U.Kind=="CoalGen"||U.Kind=="Bio"||U.Kind=="Fusion");}
	void DressBurner(const FGXUnit& U,FGXVisual& V); // the first generator: its flywheel and its fire
	void RunBurner(const FGXUnit& U,FGXVisual& V,float Dt);
	void RunGen(const FGXUnit& U,FGXVisual& V,float Dt); // a big power plant: how it starts, runs and comes to rest
	struct FGXPiece{FName Of,Look;FVector At;bool bCasts;}; // a piece of a large machine: what moves on it, its two lamps (Ready and Run come first), its panes; bCasts: with a shadow
	static TConstArrayView<FGXPiece> Pieces();
	static bool Kitted(const FGXUnit& U) {return U.Big&&Pieces().ContainsByPredicate([&](const FGXPiece& P){return P.Of==U.Kind;});}
	void RunKit(const FGXUnit& U,FGXVisual& V,float Dt);
	void DressRig(const FGXUnit& U,FGXVisual& V); // the crank, the arms and the rod of the oil well, where there are models of them
	void RunRig(const FGXUnit& U,FGXVisual& V,float Dt);
	float DustClock=0;
	void Claim(const FHitResult& H);
	struct FGXLain{TWeakObjectPtr<UInstancedStaticMeshComponent> From;int32 At=0;FTransform Was;};
	TMap<int32,FGXLain> LooseWas;               // where each loose thing that was claimed or taken lay in the map
	void Sweep(UInstancedStaticMeshComponent* T); // hides those of a handful that have been taken
	void PutBack(int32 Id);
	void LayBack(FVector Here);             // what was only looked at goes back into the map behind the player, what was taken after a time
	bool BuiltOn(FVector At);
	void LooseTest();
	bool Gather();
	bool IsGround(const FHitResult& H) const;
	int32 TitleMode=0;            // how hard the new game will be, as UGenesisSave::Mode
	void TitleTurn(int32 Way);
	int32 TitleCost=1,TitlePower=1; // 0 half, 1 as it is, 2 double
	static float GXTimes(int32 I) {return I<=0?.5f:I==1?1.f:2.f;}
	void Price();
	void Grows();
	bool TitleConfirm=false;      // what would write over a saved game asks once more
	double TitleAsked=0;          // when it asked: the second half of a double click is no answer
	bool SaveLost=false;          // there is one, and none of its files can be read
	UPROPERTY() TArray<TObjectPtr<class UTexture2D>> MapArt;
	UPROPERTY() TObjectPtr<UTexture2D> BuildSupplies;
	UPROPERTY() TObjectPtr<UTexture2D> Wolf;
	UPROPERTY() TObjectPtr<UTexture2D> HealthBar;
	UPROPERTY() TObjectPtr<UTexture2D> Kit;
	UPROPERTY() TObjectPtr<UTexture2D> Forest;
	TArray<TWeakObjectPtr<UInstancedStaticMeshComponent>> Forage;
	float ScanAt=0;
 FVector GrabPoint=FVector::ZeroVector;
 UPROPERTY() TObjectPtr<UTexture2D> Loot;
 UPROPERTY() TObjectPtr<UTexture2D> CraftActions;
 void Icon(AWWHUD& H,FName Item,float X,float Y,float Size,float K);
 UTexture2D* Pictured(FName Item);
	bool JabLeft=false,GrabLeft=false;
	int32 Blow1=0; // how the bare hand strikes: 0 straight, 1 from the side, 2 both palms push, 3 the open hand across
	// What empty hands do by themselves (Anim): the way they hang, and a habit now and then. X, Y of a turn: the palm's, the fingers'.
	FVector Loll[2]={FVector(0),FVector(0)},LollTo[2]={FVector(0),FVector(0)};
	FVector2D LollNow[2]={FVector2D(0),FVector2D(0)},LollTurn[2]={FVector2D(0),FVector2D(0)};
	int32 Habit=-1,HabitWas=-1,HabitOut=0;
	// How far each hand is up from where it hangs, how much of that is seen in the arm (PoseBody), how much it goes on in line with the forearm, and how long the fists stay up after a blow.
	float Hoist[2]={0,0},Hanging[2]={0,0},InLine1[2]={0,0},ArmsOpen=0,FistsUp=0,Stride1=0,Squat=0;
	FVector Heft=FVector::ZeroVector,HeftSpeed=FVector::ZeroVector; // how far the axe's heavy head trails the hands, a turn in degrees about X, Y and Z of the view
	bool bLeans=false; // the picture leans with a blow of the axe
	FQuat HeftSeen=FQuat::Identity,HeftHeld=FQuat::Identity;       // the view and the axe's own turn a frame ago
	float Drawn1=0,Parted[2]={0,0};FVector ShaftP[2]={FVector(0),FVector(0)};FQuat ShaftQ[2]={FQuat::Identity,FQuat::Identity}; // from empty hands to a tool and back (Anim)
	float LollIn=0,HabitIn=14,HabitAt=0,HabitUp=0;
	// E held: what the crosshair passed over is taken, one after another, even if it was passed quickly.
	TArray<TWeakObjectPtr<AStaticMeshActor>> Swept,Tried;
	struct FGXFlight{TWeakObjectPtr<AStaticMeshActor> Model;FVector From;float Age=0,Size=1;};
	TArray<FGXFlight> Flights; // taken, and on its way into the hand
	void HangUp(FGXPickup& I,int32 Key);
	void HangTick(const AActor* Shaken=nullptr);
	bool Frozen() const {return bGetsReady||Intro>0||Title>0||Sleep>0||bDreams||bFilm||bPhoto||bTracks||bShore||bReturn||bAgain||DarkFor>0||Seated()||!Alive();}
	// GenesisFilm.cpp: the films, and lying where the opening one leaves the player
	UPROPERTY() TObjectPtr<class UMediaPlayer> FilmPlayer;
	UPROPERTY() TObjectPtr<class UMediaTexture> FilmPicture;
	UPROPERTY() TObjectPtr<UAudioComponent> FilmSound;
	UPROPERTY() TObjectPtr<UAudioComponent> FilmVoice;
	UPROPERTY() TArray<TObjectPtr<UTexture2D>> FilmStills; // told over these, one after the other, while there is no film that moves
	TArray<float> StillFrom; // the second each of them begins
	double StillAt=0,StillHeld=0; int32 StillNow=0; float StillLong=0; // since when the one shown, how long the one before it stood, how long all of it takes
	FName FilmName="Opening";
	bool bFilm=false,bFilmOn=false,bStill=false,bLying=false; // bStill: there is no picture that moves, the words come one after another over a still one
	int32 FilmCue=0;float FilmCueEnd=0;FString FilmSay,FilmWho; // which line is next; when the last one has ended; what stands on the screen
	void PlayFilm(FName Which);
	void FilmOver(FName Which);
	double FilmBegan=0,FilmMoved=0,FilmDrawn=0;
	float FilmAt=0,FilmHold=0,FilmHint=0,FilmShut=0; // FilmShut: seconds the eyes take to open after it, below nought: they are open
	bool FilmDue() const;
	void LandHere();
	static constexpr float StandUp=7; // seconds from lying to standing
	void Rises(float T,FVector& Eye,FRotator& Way) const; // that many seconds into it: the eye from his feet, forward, right and up, and how it looks from straight ahead
	void Lie(float T);
	double RadioLies=0; // how much higher than his feet the ground is under the radio that fell beside him
	void FilmHush(bool bOn);
	void EndFilm();
	FString FilmFile() const;
	void DrawFilm(AWWHUD& H,float W,float K);
	// Night, camp and the end of the story (GenesisCamp.cpp).
	static constexpr double ValeX=6000,ValeY=12000,ValeNear=10000,ValeHalf=26000; // Fir Vale is played on a square of 520 m; the inner 200 m are the first wood and its beds, the middle 100 m were furnished by hand
	static constexpr float CorePowerNeed=200; // kW to spare at the observatory, and not from the wind
	float Hour() const; // of the day, 0..24: the one clock the sun, the screen and the bed go by
	double TimeRest=0; // seconds of the world's clock that were too few for S->Time to hold (WorkTick)
	float ClockHour() const; // and what a clock shows of it: it stands at 23:16 as long as the current is cut (GenesisSignal.cpp)
	bool Night() const {const float H=Hour();return H>=19||H<5.5f;}
	bool BedTime() const {const float H=Hour();return H>=18||H<5.5f;} // it is dark in the wood an hour before the cold of the night
	bool bDreams=false; // he sits by the fire and sleeps: he can look round, nothing else (GenesisDream.cpp)
	float Sleep=0; bool bSlept=false; // seconds left of lying down and getting up; the night passes in the middle of it
	void LieDown();
	void PassNight();
	bool bLantern=false;
	UPROPERTY() TObjectPtr<class UPointLightComponent> LanternLight;
	void Lantern();
	void Furnish(const FGXUnit& U,FGXVisual& V); // the light, flame and sound of a campfire or a lamp
	void CampTick(float Dt);
	// The parts of it
	void FireTick(float Clock);
	void DevCamp();
	void Grub(); // the stumps under a house or a great machine
	void GrowBack();
	void Fell(FVector At,FVector Where=FVector::ZeroVector); // remembers that what stood there is gone, and since when
	float GrowClock=0;
	float ShadeClock=0;
	void Shades();
	bool bMega=false; // MegaLights light the lamps just now
	bool bTripped=false;
	// The four sides of Fir Vale (GenesisWild.cpp): 0 stony heath, 1 old wood, 2 fen, 3 meadow. Each has its air, its light and its sound.
	FVector Marks[4]={FVector::ZeroVector,FVector::ZeroVector,FVector::ZeroVector,FVector::ZeroVector}; // their landmarks, from the map
	float SideShare(FVector P,float (&Share)[4]) const; // how much of each there is at a place; returns how far out of the first wood it is, 0 to 1
	FString SideName(int32 I) const;
	void MakeWay(); // plants that a newer map has set where the player built
	int32 SideAt=-1; float SideShow=0; // the name of the side just come to
	void DrawSide(AWWHUD& H,float W,float K);
	TArray<FVector4> Mud; // wet hollows the map marks: middle and radius. Where there are any, a pump goes there and nowhere else
	bool Wetland(FVector P) const, PumpWater(FVector P) const; // a pump finds water here: in a hollow, or beside the stream
	static constexpr int32 GroveFirs=6;static constexpr double GroveReach=2000;
	int32 Grove(FVector P) const; // the firs that stand near by, for a forester; -1 beside another one
	bool Level(FVector P,float Heading,FName K,float Slack) const;
	void FindOil();
	void FindBeds();
	// GenesisWild.cpp: the wide valley round the first wood, what lives in it, hunger, and what the crew left there.
	void WildTick(float Dt);
	void FindWild();
	void SeedWild();
	void SitDown();
	int32 Herd() const {return FMath::RoundToInt32(14+34*(S->Air-15)/85);} // animals the valley's air keeps
	// GenesisMeal.cpp: what is eaten, how it looks in the hand, and what roasts over a fire.
	struct FGXMeal{FName Item;float Food,Health;FName Held[3];float Grip,Face;}; // the model before the first bite, after it, after the second; how far up it is held, cm; its turn, so that the bites are seen
	static const FGXMeal* MealOf(FName K);
	void Eat(FName What=NAME_None,int32 Most=1); // none: the best thing in the pack
	void EatChosen();            // the thing chosen in the craft window
	void EatTick(float Dt);
	bool PoseMeal(FTransform& Hand,class UStaticMeshComponent* Shown); // where the left hand is while it eats, and the food in it
	FGXUnit* FireHere() const;   // the nearest campfire within reach
	FString Dishes(const FGXUnit& U) const; // what lies ready on a campfire, for the line on the screen
	void PutOn();                // the chosen raw meat or fish goes to that fire
	void HoldRow(float Across);  // the row of the craft window under the amounts: 0 its left end, 1 its right
	void Spits(int32 I);
	bool bEating=false;
	FName EatItem;
	float EatFor=0,EatUp=0;
	float EatLife=0; // his health a frame ago
	FVector EatAlong=FVector::UpVector; // the way the stick in the left hand points, seen from the eyes
	void Hunt(class AWWAnimal* A);
	void Carve(int32 N,int32 Skins); // what a beast gives
	bool Prey(FVector Eye,FVector Way,double Far); // strikes the animal that stands in the way of a blow
	class AWWAnimal* SpawnBeast(FRandomStream& R,double Away);
	class AWWAnimal* Breed(EWWAnimal Kind,FVector P,float Heading,class AWWAnimal* Dam=nullptr,bool bKid=false);
	void Berries();
	int32 Lend(FVector At,double Reach,int32 Most); // how many it lent; 0: all that stand there are real ones
	void ValeTrees();
	bool ValeFloor();
	bool OnTrail(FVector P,double Room) const; // something of the trail lies there, or will
	void ClearWood(FVector At,double Reach);
	void Tidy(FName K,AActor* Body,bool bIsle=true); // no grass comes through a floor, and no bush through a fire
	void Weed(AActor* By,const FBox& Under,bool bIsle=true); // nothing grows in that box as long as By is there
	void Rooted(UInstancedStaticMeshComponent* T); // painted plants: a wood to fell, a thicket that bends, or herbs
	void Thin(UInstancedStaticMeshComponent* T);   // what the map brought in later: nothing of it stands in what is built already
	bool Built(const FVector& P,double Room=0) const; // is a machine or a house over that place
	void Dress(class AWWResourceNode* Tree);
	void Camps();
	int32 PlaceOf(const AActor* A) const; // which of the crew's places it belongs to, or -1
	void Listen(int32 Place);
	void WildTest();
	// GenesisPlan.cpp: a piece of the factory copied whole and set down again.
	TArray<FGXUnit> PlanUnits;TArray<FGXLink> PlanLinks;TArray<bool> PlanLow; // Low: it stood on the ground
	TArray<FWWStack> PlanCost;
	TArray<bool> PlanFine; // which parts can stand where the plan hangs now: only those are built and paid for
	void PricePlan();
	TArray<TWeakObjectPtr<AStaticMeshActor>> Ghosts;
	FVector PlanAt=FVector::ZeroVector;float PlanTurn=0,PlanNext=0;bool PlanGood=false;
	bool Planning() const {return !PlanUnits.IsEmpty();}
	void CopyAround();
	void AimPlan();
	bool PlanSpot(int32 I,FVector& At) const; // where its unit I goes; false: it cannot stand there
	void PlacePlan(); // the button: where the crosshair is
	void SetPlan();   // at PlanAt
	// GenesisPhoto.cpp: a free camera while the world stands still.
	void Photo(bool bOn);
	bool PhotoKey(int32 Key);
	void PhotoTick();
	void DrawPhoto(AWWHUD& H,float W,float K);
	bool bPhoto=false;
	TWeakObjectPtr<class ACameraActor> PhotoEye;
	FVector PhotoFrom=FVector::ZeroVector,PhotoGo=FVector::ZeroVector;
	float PhotoLens=90,PhotoHint=0;
	// The same camera from a drone port in reach: a drone goes up, the world runs on, and it comes home by itself. bScout: the eye is in it.
	bool Launch();
	void ScoutTick(float Dt);
	void DrawScout(AWWHUD& H,float W,float K);
	void ScoutTest();
	bool bScout=false,bScoutHome=false;
	FVector ScoutAt=FVector::ZeroVector,ScoutGo=FVector::ZeroVector,ScoutPad=FVector::ZeroVector;
	float ScoutPower=0,ScoutHealth=0;
	TWeakObjectPtr<AStaticMeshActor> ScoutBody; // it is in the air as long as this is there
	int32 PhotoShot=0; // frames since the button: the words leave the screen before the picture is taken
	FString PhotoFile;
	// GenesisDeath.cpp: the end, the bag that is left there, and the way back to the last save.
	bool Alive() const {return Dead<=0&&Waking<=0&&Faint<=0;}
	void Die(FName By);
	void Restore();
	void Revive();
	void Unfade(); // the picture back, whoever had made it black
	bool SavePoint();
	FVector SafePlace();
	void DeadTick(float Dt);
	void DeadKey(int32 Key);
	void DeadClick(float X,float Y,float W);
	void DeadChoose(int32 Row);
	bool DrawDead(AWWHUD& H,float W,float K);
	FString WhoseBag(const FGXUnit& D) const; // the friend's name, if it is not the player's own
	void DeathTest();
	// With a friend in the world one lies for a minute first, and can be helped up.
	bool Faints(FName By);
	void LetGo(); // of everything the hands were at
	void Raised();
	bool ByFallen() const; // the friend lies within reach
	void DrawFaint(AWWHUD& H,float W,float K);
	float Faint=0,Lifting=0;
	FName FaintBy;
	bool bLost=false,bFellThere=false; // nobody comes; the friend is known to lie
	float Dead=0,Waking=0,FadeIn=0; // seconds since the fall; seconds in the dark on the way back; how much of the dark is left
	float SinceAuto=0;
	bool bUnsaved=false; // the way out was chosen and the disk did not take the game: the next press goes all the same
	bool MayLeave();
	void ToTitle();
	void KeepModels(); // what the title will want again is held over the change of maps
	int32 DeadRow=0,Dropped=0; // the button chosen; how many things the bag holds
	FName DiedOf;
	bool bTellBag=false;
	float Chill(int32 On,bool Dark,bool Fire,bool Roof,bool Coat) const;
	void ColdTick(float Dt);
	void ColdTest();
	void ColdShow(const FString& What);
	FString Why(const FGXUnit& U) const;
	float Soaked=0,ColdLook=0,BreathIn=2; // how wet the clothes are; until the fires near by are looked for again; until the next breath is seen
	bool bByFire=false,bByLamp=false,bHearth=false,bCampNear=false; // the last: a burning campfire within seven metres, where wounds heal faster
	FVector HearthAt=FVector::ZeroVector; // the open fire within reach of the hands
	float SoakShown=0; // what the clothes were last told
	float RungUp[4]={0,0,0,0},RungLift[4]={0,0,0,0}; // on a ladder: how far each limb (LadderLimb: hands, then feet) is given to it, and how far it is off its rung
	FVector RungAt[4]={FVector::ZeroVector,FVector::ZeroVector,FVector::ZeroVector,FVector::ZeroVector},RungThumb[2]={FVector::UpVector,FVector::UpVector},RungAhead=FVector::ForwardVector; // where that is, as the eyes have it; in the world, where each thumb points and which way the ladder is
	FQuat RungTurn[2]={FQuat::Identity,FQuat::Identity};
	void RungTick(float Dt);
	float Swum=0,SwimBeat=0; // how far the hands are given to swimming; where in the stroke they are, 0 to 1
	float Warming=0,CosyFor=0; // how far the empty hands are out to it; how long the player has stood so
	bool Lit() const {return bLantern||bByLamp||Covered;} // wolves do not come into the light, nor under a roof
	bool Prowl() const; // nor to the camp of the first evenings
	// The paper map (GenesisMap.cpp)
	bool HasMap() const;
	bool MayBuild(FName Kind) const; // GenesisLearn.cpp: is it open to be built now? Before the house stands: the house alone
	void MapWalk(const FVector* Scout=nullptr); // Scout: seen from the drone, not on foot
	bool MapKey(int32 Key);
	void MapTick(float Dt);
	void DrawMap();
	FVector2D OnPage(FVector P) const;
	void ByDay(UPrimitiveComponent* Sheet) const;
	bool bMap=false,bMapStale=true;
	float MapUp=0,MapZoom=0,MapNear=0,MapDraw=0;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> MapSheet;
	UPROPERTY() TObjectPtr<class UTextureRenderTarget2D> MapInk;
	UPROPERTY() TObjectPtr<UTexture2D> MapWalked;
	// What the two friends left behind, as pages in the hand (GenesisNotes.cpp)
	FName NoteOf(const AActor* A) const; // which of them this thing is, or none
	FString NoteText(FName Id) const;
	FName PageOf(FName Id) const;
	void LayNotes();
	void LayTrail(bool bNow); // the pages whose turn has come; bNow: also under the player's eyes, while the world is furnished
	bool MayLie(FName Id) const; // has the turn of this page come?
	bool SearchOn() const {return S->SearchAt>=0;}
	void SearchTick();
	double CanopySeen=0; // seconds the orange canopy has been in clear view
	void LayNote(FName Id,FVector At,float Turn);
	class UMaterialInstanceDynamic* NoteSkin(UStaticMeshComponent* M,FName Id);
	bool Visit();
	void NotesTick();
	int32 TrailRead() const; // how many of the friends' pages he has read
	// GenesisFriends.cpp: the first half hour
	bool ShortCall() const; // this world began with the first half of her call
	bool KnowsOf(bool bHurt) const; // that Rauf came down in the snow; bHurt: that he is hurt
	FString FriendsGoal() const;
	void FriendsTick();
	bool FriendsHaul();
	void FriendsTest();
	int32 FriendSays=-1; // which of their words is on the air
	double FriendAt=-1000; // when the last one ended
	double OtherAt=-1000;  // and when somebody else was last heard: the engineer, the observatory
	FString AiredNow,AiredLast; // the scene on the air, and the last one that was heard to its end
	void LayLog();
	void Confess();
	void NoteTick(float Dt);
	bool NoteKey(int32 Key);
	void ReadNote(FName Id);
	bool Calls();
	void NotesTest();
	bool bNote=false,bNotesTest=false;
	float NoteUp=0,CallAt=20; // how far the page is up; seconds until the last call
	FName NoteId,NoteThen; // the page in the hands; the one just read for the first time, he has a word to say about it
	UPROPERTY() TObjectPtr<UStaticMeshComponent> NoteSheet;
	TArray<TWeakObjectPtr<AStaticMeshActor>> NotesLaid;
	FVector WakeAt(FVector Camp);
	float Numb=0; // 0 to 1: how stiff the cold has made the player
	void Danger(FName By,bool bSoon); // says in a line what hurt the player, or is about to
	// Mossy stones are painted on the land, and paint has no body: the ones near the player are lent one.
	UPROPERTY() TObjectPtr<AActor> Posts;
	UPROPERTY() TArray<TObjectPtr<class UCapsuleComponent>> Stems;
	TArray<TWeakObjectPtr<AStaticMeshActor>> Young; // the ones that were set down one by one
	float PostClock=0;
	void Stand(FVector Here);
	// Young trees bend out of the player's way. At: how far the stem is pushed at the height of the chest, cm.
	struct FGXBend{TWeakObjectPtr<UStaticMeshComponent> Model;TWeakObjectPtr<UInstancedStaticMeshComponent> From;TWeakObjectPtr<AStaticMeshActor> One;int32 Which=-1;FTransform Was;double High=100;FVector2D At{0,0},Speed{0,0},Way{0,0};bool bHeld=false;};
	TArray<FGXBend> Bends;
	float BendClock=0,SprigsOld=0;
	struct FGXSprig{TWeakObjectPtr<UInstancedStaticMeshComponent> From;int32 Which=-1;}; // the painted young trees round him
	TArray<FGXSprig> Sprigs;
	FVector SprigsAt{1e9,0,0};
	void Bend(float Dt);
	void Unbend(int32 I=-1);
	void BodyTest(float Dt); // GenesisBody.cpp, dev
	void TreeTest(float Dt);
	void TreeQA(float Dt);
	bool Prune(FVector Eye,FVector Way,double Far); // the axe takes a young tree in one blow
	void Topple(const UStaticMeshComponent* Look,const FTransform& Was,UInstancedStaticMeshComponent* From,int32 Which,AStaticMeshActor* One,FVector Way);
	int32 Crush(FVector Butt,FVector Top,double Thick);
	struct FGXTopple{TWeakObjectPtr<UStaticMeshComponent> Model;FQuat From;FVector Axis;float Age=0;};
	TArray<FGXTopple> Topples;
	TArray<FVector> ClayAt; // where clay lies by the water, for the compass
	TArray<TWeakObjectPtr<class AWWResourceNode>> ClayBanks; // the banks themselves: soft enough for a pickaxe
	/** How a wide flat thing lies on a slope: turned with the ground, and so deep that no edge of it hangs in the air. Reach: from its middle to its edge at size 1. */
	FTransform LieOf(FVector P, float Heading, float Size, float Reach, float Sink) const;
	class AWWResourceNode* SoftBank(FName Item, const FTransform& At);
	// The compass and the ring that asks what to look for (GenesisSeek.cpp). Sign: a picture of ours, Glyph_<Sign>; none: the item's own.
	struct FGXSpot{FName Kind;FString Label;FVector At;FName Sign;int32 Group=1;bool Rich=false;};
	TArray<FGXSpot> Spots() const;
	FLinearColor SeekTint(FName Kind) const;
	void DrawSeek(AWWHUD& H,float W,float K,bool bHeld);
	bool Seeking() const; // the ring is open
	void SeekPoint(FVector2D Turned);
	TArray<FName> SeekRing; // what stands round it
	FVector2D SeekAim{0,0};
	bool bSeek=false;
	double SeekSeen=0;
	float SeekHeld=0;
	double SeekEach() const; // degrees one sector takes
	const FVector* NearClay() const; // the nearest of them that still has some
	bool WantsBerries(FVector& At) const; // hungry, with nothing to eat in the pack: the nearest berries
	static bool TooBig(const AActor* A) {return A&&A->ActorHasTag("Rim");} // a stone on the rim of a bed: work for a miner
	void FindClay();
	// GenesisIsland.cpp: the land round the vale
	void FindIsland();
	bool FillIsland(int32 Part);
	void Ruins();
	void IsleTick();
	void IsleTest();
	void IsleShare(FVector P,float (&Share)[4]) const;
	int32 GroundAt(FVector P) const; // the number SideName knows its ground by; -1 in the vale and at sea
	void Sprout(UInstancedStaticMeshComponent* T); // a handful of plants has been set out: what they are to the game
	FString PlaceName(FName K) const;
	FString DepositName(FName K) const;
	float Winds[4]={0,0,0,0}; // the shares WeatherTick goes by, eased from one ground to the next
	int32 GroundWas=-1; float GroundFor=0;
	void DropPlan();
	void PlanTest();
	bool bAsk=false; // the observatory waits for an answer: who leads
	void Choose(int32 Way);
	int32 TaleOf(int32 N) const {return N==RadioTales-1&&S->Path==2?TaleList().Num()-1:N;} // the last message hangs on that answer
	TArray<TWeakObjectPtr<class AWWAnimal>> Beasts;
	struct FGXLoan{TWeakObjectPtr<class AWWResourceNode> Tree;TWeakObjectPtr<UInstancedStaticMeshComponent> From;int32 At;FTransform Was;};
	TArray<FGXLoan> Loans; // trees of the wide wood that are real ones while the player is near
	TArray<TWeakObjectPtr<UInstancedStaticMeshComponent>> Woods,Thicket,Herbs; bool bRooted=false; // the wild has been gone through once
	float WildClock=0,BeastClock=0;
	int32 WildPart=0; // which part of the work of once a second comes next; 0: none until the second is over
	FBox CanopyBox=FBox(ForceInit); // where the orange cloth of the story lies: nothing grows through it
	int32 LowFire=0; // the campfire he has been told of that it is dying (NotesTick)
	TArray<TWeakObjectPtr<AStaticMeshActor>> Recorders; // of the crew, with the lamp that blinks
	int32 BerryDay=-1;
	FRandomStream Wilds{2087};
	static constexpr int32 RadioTales=UGenesisSave::LastEra+2; // of TaleList(); what follows them are the notes of the places, and the other last message
	bool Told(int32 N) const {return N<RadioTales?N<S->Heard:S->Found.Contains(N-RadioTales);}
	int32 Link=-1; // the belt, pipe or wire under the crosshair, when nothing else is
	void FindLink(FVector Eye,FVector Way,float Far);
	void EraseLink(int32 I);
	static const TArray<FWWStack>& CoreNeeds();
	bool CoreFull() const;
	float SpareAt(FVector At,bool Firm) const; // the most any live grid with a pole within 20 m has to spare, in kW; below zero with no pole there. Firm: what does not hang on the wind
	float CorePower() const;
	bool bCoreAsk() const {return S&&S->Era>=UGenesisSave::LastEra;}
	void FeedCore();
	void Awaken(bool bNow);
	float Finale=0;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Beam;
	UPROPERTY() TMap<FName,TObjectPtr<UTexture2D>> Icons;
	void CampTest();
	// The craft window (GenesisCraft.cpp).
	int32 Craft=0;        // the chosen row of CraftList()
	bool OnlyCan=false;   // list only what the pack can pay for
	FName CraftAt;        // the workbench or the kiln whose list is open; none: what the hands make
	FGXUnit* KilnHere() const; // the nearest one within reach
	bool bOnMake=false; // the mouse is on the button that makes the chosen thing
	FName MakeNext;int32 MakeLeft=0; // clicks on it that came while the hands were busy: so many more of this
	float Undoing=0; int32 UndoUnit=-1, UndoLink=-1; // seconds the key for taking down has been held, and on what
	static constexpr float UndoHold=.45f;
	FString MadeAt(FName Where) const; // the names of what is made there, as far as it is known
	float AdaptClock=0;
	int32 DevClick=0;
	void Listen();
	void Scar(AWWResourceNode* Tree); // puts back the marks a standing tree had when it was saved
	int32 Drag=-1;        // the settings row whose bar the mouse is dragging
	FVector2D SwayLate=FVector2D::ZeroVector; // the look sway as the off hand feels it, a moment after the leading hand
	float Run=0; // 0 walking .. 1 at a full sprint, eased
	FVector Lag=FVector::ZeroVector; // how far the arms trail the body: sideways (Y) and up-down (Z), -1..1
	int32 HoverCell=-1;
	// The pack in the craft window: a thing is dragged to another cell, onto a button or out of the window.
	FName PackDrag;       // what the mouse was pressed on
	FIntPoint PackViewport=FIntPoint::ZeroValue; // Cancel a drag if the viewport changes before release.
	FVector2D PackFrom=FVector2D::ZeroVector; // and where
	int32 PackLot=0;      // and how much lay in that slot
	bool bPackDrag=false,bPackWas=false; // it has moved since; it was the chosen one already
	double PackFlip=0;    // since when it is held over the page button
	int32 PackMuch=0;     // 0 one, 1 ten, 2 half, 3 all
	FName PackTrash;      // the next click on the button destroys it
	int32 PackAmount() const;
	void MovePack(int32 From,int32 To);
	void TrashItem(int32 N=0);
	void PackTick(class APlayerController* PC);
	// The small menu beside a thing, opened with the right button (GenesisPackMenu.cpp). While PackTrash names the same thing it asks whether to destroy it.
	FName PackMenu;       // the thing it is open for; none: closed
	bool bPackMenuChest=false,bPackSlide=false; // the thing lies in the chest and not in the pack; the bar is being pulled
	int32 PackMenuN=0;    // how many
	FVector2D PackMenuAt=FVector2D::ZeroVector; // beside this
	TArray<int32> PackMenuRows() const;
	int32 PackMenuHas() const; // how many there are at most, 0 when it is gone
	void OpenPackMenu(FName Item,bool bChest,FVector2D At,int32 N,bool bAsks=false);
	void ClosePackMenu();
	void PackMenuDo(int32 Row1);
	void PackMenuAnswer(); // yes, destroy it
	void PackMenuClick(float X,float Y);
	bool PackMenuTick(class APlayerController* PC); // true while it is open
	void DrawPackMenu(struct FGXWare& Ware);
	// The window of a chest (GenesisChest.cpp).
	int32 ChestOpen=0;    // the Id of the chest whose window is open instead of the craft window
	int32 ChestPage=0;
	bool bChestSide=false; // what is dragged came out of the chest
	FGXUnit* ChestHere() const;
	int32 ChestMove(FName Item,int32 N,bool bTell=true); // every change of a chest by hand; N below 0: out of it
	void ChestAll(bool bIn); // in: of what already lies there
	void OpenChest(int32 Id);
	void ChestKey(int32 Key);
	FName ChestLies(int32 Hit) const; // what lies in that cell of the window
	void ChestClick(float X,float Y,float W);
	void ChestTick(class APlayerController* PC);
	void DrawChest(AWWHUD& H,float W,float K);
	void DrawToast(AWWHUD& H,float K);
	// ---- the kiln, in the same window (GenesisKiln.cpp)
	const FGenesisDef* KilnMakes(FName Raw) const; // what comes of this ore, if it is known
	bool KilnKnows(const FGenesisDef& D) const; // iron and copper melt in every age; glass and silicon wait for theirs
	FString KilnRefuses(FName Item) const; // why it does not go in, and what does
	void KilnLater(FName Done); // what was taken out has no use yet: from which age on it has
	int32 KilnRole(FName Item) const; // 0 it is smelted, 1 it burns, -1 the kiln has no use for it
	bool KilnUses(const FGXUnit& U,FName Item) const; // it can go in beside what lies there now
	FName KilnLies(const FGXUnit& U,int32 Place) const; // 0 the ore in it, 1 the fuel, 2 what is done
	bool KilnFull(const FGXUnit& U,const FGenesisDef& D) const {return S->InKiln(U)>=UGenesisSave::SmeltMost||WWStacks::Count(U.Input,D.Cost[0].Item)>=UGenesisSave::SmeltMost*D.Cost[0].Count;} // no more of it goes in
	bool KilnOther(const FGXUnit& U,const FGenesisDef& D) const {const FName Ore=KilnLies(U,0);return !Ore.IsNone()&&Ore!=D.Cost[0].Item;} // another ore lies in it: they do not melt together
	int32 KilnMove(FGXUnit& U,FName Item,int32 N,bool bTell);
	void KilnLoad(bool bOnly=false); // ore and fuel for it, from the pack and the chests near by; bOnly: for what was chosen and nothing else
	static bool Melting(FName K) {return K=="Kiln"||K=="Smelter";} // these two share the window, and what they make is chosen in it
	TArray<int32> KilnChoices(const FGXUnit& U) const; // the entries it can make now, the oldest first
	const FGenesisDef* KilnChosen(const FGXUnit& U) const; // none yet: nullptr
	void KilnPick(int32 Entry); // what does not belong to it comes back to the pack, and what it needs goes in
	int32 SmelterMove(FGXUnit& U,FName Item,int32 N,bool bTell);
	void SmelterLoad();
	void KilnTake();
	void DrawKiln(struct FGXWare& Ware,const struct FChestLay& P,const FGXUnit& U,int32 Hover,bool bOver);
	int32 KilnTest(); // how many failed
	void ChestTest();
	float ViewW=1920;     // screen width in 1080-high units, for hanging the item models where the window draws their cells
	TArray<int32> CraftList();
	int32 CraftTop(int32 Count) const;
	FVector2D SlotAt(int32 I) const;
	FVector2D ShowAt() const;
	void Make(const FGenesisDef& D);
	bool CraftKey(int32 Key);
	void CraftClick(float X,float Y,float W);
	void DrawCraft(AWWHUD& H,float W,float K);
	TArray<int32> TitleRows() const;
	void TitleKey(int32 Key);
	void TitleChoose();
	void TitleClick(float X,float Y,float W);
	void DrawTitle(AWWHUD& H,float W,float K);
	void Play(int32 Index,bool Fresh,int32 N,bool bBefore=false); // N: the place
	FString Toast,Slot;
	FRandomStream Random{8523};
	TArray<float> Samples;
	float Benchmark=0;
	int32 ScaleIndex=2;
	void Begin(AWWCharacter* Owner);
	void Tick(float Dt);
	// What Tick does, each part on its own
	void DevFell();
	void KeepIn();
	void PointerTick(APlayerController* PC);
	void TossTick(float Dt);
	void DevWhat(APlayerController* PC);
	void DevGrip(APlayerController* PC);
	void DevFilm(float Dt,APlayerController* PC);
	void FitTick(float Dt);
	void WorkTick(float Dt);
	void DoorTick(float Dt);
	void DevPlay(float Dt,APlayerController* PC,bool& HoldMine,bool& HoldUse);
	void HeldKeys(float Dt,APlayerController* PC);
	void DevMine(float Dt,APlayerController* PC,bool& HoldMine);
	void DevForage(float Dt,APlayerController* PC);
	void ActionTick(float Dt);
	void AgainTick(float Dt,bool HoldUse);
	void BenchTick(float Dt);
	// The saved game on the disk (GenesisDisk.cpp): the file, the one being written, and an older copy.
	static bool WriteSave(const FString& To,TArray<uint8> Data);
	static UGenesisSave* ReadSave(const FString& From,UGenesisCatalog* Book,FString* Took=nullptr,float* Latest=nullptr); // the first of them that loses nothing, else the one that loses least (UGenesisSave::Lost), or null. Took: which file it was. Latest: up to when the newest of them was played
	static UGenesisSave* OpenSave(const FString& Name,UGenesisCatalog* Book); // to be played: one that lost something is first put aside as it is, as <name>_damaged, and the diary says what it lost
	static bool HasSave(const FString& Name); // is there any of them, readable or not?
	static bool IsNewer(const FString& Name); // did a newer game write one of them? Then none is read, and nothing is written over them
	static bool RenewSave(const FString& Name,UGenesisCatalog* Book); // one of an older game is written anew, so that the older game leaves it alone; false: the disk would not
	static void MoveSave(const FString& From,const FString& To);
	static void CopySave(const FString& From,const FString& To); // To is gone if there is no From
	static FGXKept PeekSave(const FString& Name,UGenesisCatalog* Book); // read once, and again only when the file has changed
	static void WipeSave(const FString& Name,UGenesisCatalog* Book); // for a new game. What cannot be read is put aside as <name>_damaged, for it may be mended, and that of a newer game as <name>_newer
	int32 DiskTest();
	int32 TellLost=0; // to be said once the player stands: so much could not be read
	int32 TellOlder=0; // and so many minutes were lost with a damaged file
	void SaveTick();                    // says how the one written aside has ended
	void SaveFails(const TCHAR* Why,bool Own); // Own: the game that is played, in its own place
	bool bTellSave=false;               // the automatic one is told of when it lies on the disk
	bool bSaveBad=false;                // the last one of the game that is played did not get to its own place
	static inline std::atomic<const TCHAR*> SaveStop{TEXT("")}; // what the last one that failed stumbled over
	bool Save(bool Wait=false,const TCHAR* Aside=TEXT(""),int32 To=0); // the file is written aside; Wait: be back only when it lies on the disk. Aside: a copy under another name, which the ordinary save leaves alone. To: another of the sixteen places than the one that is played
	// The sixteen places (GenesisSlots.cpp).
	static constexpr int32 SlotCount=16;
	int32 SlotNo=1; // the one this game is written into
	bool bFromFile=false; // this game was read from the disk, or its file could not be
	bool bSlots=false; // the page is open in the pause menu
	TArray<FGXKept> Kept,Shore; // per place: the game, and the one from before the choice on the shore (GenesisEnd.cpp)
	FString SlotTold;
	bool bSlotBad=false; // what it tells is no good news
	static FString SlotFile(const FString& Of,int32 N);
	void LookAtSlots();
	int32 LastSlot() const;
	int32 FreeSlot() const;
	void HouseOld();
	bool SaveTo(int32 N);
	void OpenSlots(bool bLoad=false); // out of the pause menu: to save into one of them, or to load one
	bool bSlotLoad=false;
	// The menu that Escape opens (GenesisMenu.cpp): C->bMenu is on; the pause page, or with bSettings the settings. On the title screen only the settings.
	bool bSettings=false;
	int32 PauseRow=0;
	// Playing together (GenesisLobby.cpp): over the title screen, or over the pause page.
	bool bLobby=false;
	void OpenLobby(bool bOpen);
	bool MenuKey(int32 Key);
	void MenuClick(float X,float Y,float W);
	void PauseChoose();
	void OpenSettings(bool bOpen);
	void SettingsPage(int32 Way);
	void OpenPage(int32 Head);
	void Turn(int32 I,int32 Way);
	void DragBar(float X,float W);
	void Keep(bool bYes); // the answer to "keep the picture like this?"
	double KeepUntil=0; // it is asked until then; 0: it is not
	FIntPoint KeepSize=FIntPoint::ZeroValue;int32 KeepMode=0; // what it goes back to
	void DrawPause(AWWHUD& H,float W,float K);
	void DrawSettings(AWWHUD& H,float W,float K);
	void LiveLook();
	FString Played(float Seconds) const;
	void DrawLoading(AWWHUD& H,float W,float K);
	void DrawChoice(struct FGXPaint& P,const FBox2D& B,const FString& Says,bool On);
	void DrawTaps(struct FGXPaint& P,float X,std::initializer_list<FGXTap> All);
	bool TapClick(float X,float Y);
	TArray<FGXTapped> Taps; // of the page as it was drawn last
	TArray<FBox2D> PageBoxes;
	bool MouseMoved(const AWWHUD& H,float K,FVector2D& P);
	FVector2D MouseWas=FVector2D::ZeroVector;
	float MenuFrame=.016f;
	// A small picture of each saved game, beside its file.
	FString PictureFile(int32 N) const;
	void Snap();
	bool SnapTick();
	static void PicturesDone();
	void LoadPictures();
	int32 Snapping=0;
	FDelegateHandle SnapHandle;
	UPROPERTY() TArray<TObjectPtr<UTexture2D>> SlotArt;
	TArray<FDateTime> SlotArtOf;
	UPROPERTY() TObjectPtr<UTexture2D> Front; // behind the title screen
	void DrawBack(AWWHUD& H,float W,float K);
	FBox2D SlotBox(int32 I,float W) const;
	bool HasStrip(int32 I) const;
	void SlotKey(int32 Key);
	void SlotClick(float X,float Y,float W);
	void SlotChoose();
	void DrawSlots(AWWHUD& H,float W,float K);
	void Command(int32 Key);
	void MenuHolds();
	void Option(int32 N);
	void Click(float X,float Y,float W);
	void Draw(AWWHUD& H,float W,float Scale);
	// What Draw shows, each part on its own
	void DrawWaking(const FGXHudPen& Pen,float W);
	void DrawSuit(const FGXHudPen& Pen,float W);
	void DrawBreath(AWWHUD& H,float W,float K);
	void DrawSight(AWWHUD& H,float W,float K,FString& Msg);
	void DrawPickup(AWWHUD& H,float W,float K);
	void SaysUnit(AWWHUD& H,float W,float K,FGXUnit* U,FString& Msg);
	void DrawCosts(const FGXHudPen& Pen,AWWHUD& H,float W,float K,FString& Msg);
	void DrawAsk(AWWHUD& H,float W,float K);
	void DrawVitals(const FGXHudPen& Pen,AWWHUD& H,float W,float K);
	void DrawKeys(AWWHUD& H,float W,float K);
	void DrawFinale(AWWHUD& H,float W,float K);
	void WeatherTick(float Dt);
	// The parts of it
	void RainOnFires(float Dt);
	void NewGround(float Dt,int32 GroundNow,float Out,const float* Share);
	void LightningTick(float Dt,bool Below1);
	void EyeTick(bool Below1);
	void SoakTick(bool Below1);
	void DropTick(float Dt,float Falls);
	int32 Indoors=-1; // what WWRoom was told last: 0 the open, 1 a roof
	float Groan=9; // until the next trunk creaks in the wind
	float Cold=0,Lying=0,CallIn=8; // how much of the high ground's winter is in the air; until a gull or a wolf is heard. Lying: the fog over the fen
	FLinearColor HazeTint=FLinearColor(0,0,0,0),HazeOwn=FLinearColor::White; // what the ground does to the colour of the haze; the map's own
	UPROPERTY() TObjectPtr<UAudioComponent> WinterLoop;
	UPROPERTY() TArray<TObjectPtr<class USoundBase>> Gulls;
	UPROPERTY() TArray<TObjectPtr<class USoundBase>> Howls;
	void IsleAir(float Dt,int32 GroundNow,float Blow,float Daylight);
	void Mists(float Dt,int32 GroundNow); // GenesisMist.cpp
	struct FGXMist{TWeakObjectPtr<class ULocalFogVolumeComponent> Fog;int32 At=-1;float Up=0,Shown=-1;bool bStays=false;}; // one volume: over which place, how far it has come up
	TArray<FGXMist> MistFog;
	TArray<FVector> MistAt; // places over water, on its level
	float MistNow=0,MistLook=0;
	static float IsleHaze(int32 Ground1);
	UPROPERTY() TArray<TObjectPtr<class USoundBase>> Trunks;
	void ShowPart(int32 I,bool Visible); // of what hangs before the eye (ViewParts)
	void PosePart(int32 I,FVector P,FQuat Q,FVector Size);
	void Anim(float Dt);
	// What Anim does, each part on its own
	void IntroTick(float Dt,float Breath);
	void PaddleHand(int32 Side,FVector& P,FVector& Way1,FVector& Thumb,float T,float Going);
	void HabitTick(float Dt,bool Idle1);
	void DangleHand(int32 Side,FVector& P,FQuat& Q,float T,float Exert,const FQuat& Eye1);
	void FidgetHand(int32 Side,FVector& P,FVector& Way1,FVector& Thumb,float& Close,int32 Doing1);
	void ToyTick(float Dt,FGXStance& Stance);
	void HeftTick(float Dt,float T,bool bAxe,float Progress,const FGXHold& Hold,FGXStance& Stance);
	void AimEdge(bool Carry,const FGXHold& Hold,float Progress,float Back1,float Away,FGXStance& Stance);
	void BlowHand(int32 Side,int32 Sign,float Progress,float LookDown,bool Struck,bool Punch,FVector& P,FVector& Palm1,FVector& Thumb1);
	void BendFingers(class UPoseableMeshComponent* F,int32 Side,bool OnShaft,bool Punch);
	void BagParts(float T,float Open,bool bDine);
	void GearParts(float T,float Breath);
	void MakeRig();
	void CycleTool();
	void Perform();
	void LookAt();
	// The parts of it: what is looked at, then where that which is to be built would stand
	void LookLoose(bool Hit,const FHitResult& H,const FVector& P,const FVector& D);
	void LookPlan(const FVector& P,const FVector& D,bool& Hit,FHitResult& H);
	void LookThrough(const FVector& P,const FVector& D,bool Hit,const FHitResult& H);
	void PutInBelt(FName K,const FVector& P);
	void PutHouse(FName K,const FVector& D,bool Flat);
	void PutBase(const FGXUnit* T,bool Floor);
	void PutWall(FName K,const FGXUnit* T,const FVector& D,bool Floor);
	void PutMachine(FName K,const FGXUnit* T,const FGXLode* Seat,bool Flat,bool Floor,bool bRoom);
	void SnapInRoom(FName K,const FGXUnit* T);
	void PassOver(FCollisionQueryParams& Check,FName K,const FHitResult& H,const FGXLode* Seat,const FVector& Half,const FVector& Middle);
	void Select(FName Kind);
	void Place();
	void Remove();
	bool TakesBack(); // is there room for what Remove() gives now
	void Interact();
	int32 GivesE(const FGXUnit& U) const;
	FString TakesE(const FGXUnit& U) const; // the same in words, for the line under the crosshair
	void UpdateVisuals();
	void AddUnit(FName Kind,FVector Location,float Heading,int32 Parent=0,int32 Id=0,bool bBig=false);
	void AddLink(int32 From,int32 To,FName Kind,int32 Out=-1,int32 In=-1,const FGXLay& Lay=FGXLay()); // Out, In: the gates asked for
	void SpawnUnit(const FGXUnit& U);
	void SpawnLink(FGXLink& L);
	// GenesisBelt.cpp
	FVector Socket(const FGXUnit& U) const; // where a wire goes in
	FVector Hook(const FGXUnit& U) const; // where it hangs
	void WireEnds(const FGXUnit& A,const FGXUnit& B,FVector& P,FVector& Q,FVector* In=nullptr) const; // and from where to where a wire between two of them runs (GenesisHouse.cpp)
	static float PlugYaw(const FGXUnit& U); // and which way its post looks
	FVector Gate(const FGXUnit& U,bool Out,int32 N,FVector& Way) const;
	TArray<int32,TInlineAllocator<3>> Doors(const FGXUnit& U,bool Out,bool Pipe) const; // which of its gates a belt or a pipe may use
	int32 FreeGate(const FGXUnit& U,bool Out,bool Pipe=false,int32 Want=-1) const; // -1: all taken
	TArray<FVector> Route(FVector P,FVector WayA,FVector Q,FVector WayB,bool Wire1,const FGXLay& Lay=FGXLay()) const;
	TArray<double> Lengths(FVector P,FVector WayA,FVector Q,FVector WayB,const FGXLay& Lay) const;
	static void Snap(FVector P,FVector Way,int32 Form,FVector& At,float& Turn);
	FString Unfit(FVector P,FVector WayA,FVector Q,FVector WayB,const FGXLay& Lay,int32 From,int32 To,int32* By=nullptr) const; // By: the machine that is in the way
	static constexpr double BeltMost=2500,BeltLeast=100; // cm from post to post
	TArray<FVector> BeltPosts; // the posts of the belt that is being led, from the end that was chosen first
	TArray<float> BeltTurns;TArray<int32> BeltForms; // the way it is led on over each, and the form of the length that comes to it
	int32 BeltForm=1; // of the next length (FGXLay): the wheel with the key for running
	FVector BendAt=FVector::ZeroVector;bool bBend=false; // where a click would set the next one
	float BendTurn=0;bool bBendEnd=false; // bBendEnd: the last post is looked at, and a click ends the belt there
	bool LeadFrom(const FGXUnit& From,FVector& At,FVector& Way) const; // where the next length begins, and how it is led on
	void Unlead() {StartId=0;BeltPosts.Reset();BeltTurns.Reset();BeltForms.Reset();BeltUp=0;}
	void Join(int32 First,int32 Last,FName Kind,int32 GateOut,int32 GateIn,FGXLay Lay); // AddLink, and one line with what ended in the open at either
	void EndOpen();
	void DropLink(int32 I); // gone, and nothing given back
	void DropEnds(); // open ends that no belt comes to any more
	// A splitter, a merger or a sorter goes into a belt that is there: which one, how far along it, and what the other part of it costs.
	int32 CutLink=-1;double CutAt=0;
	bool AimCut(FVector Eye,FVector Way,double Far);
	bool PlaceCut();
	int32 BeltUp=0; // cm it is lifted there, by the wheel
	void AimBend(FVector Eye);
	struct FGXLed{bool bOk=false,bSure=false,bWire=false,bOut=true;FVector A,WayA,B,WayB,First,FirstWay;FGXLay Lay;TArray<FVector> Line;TArray<double> Longs;FString Met;int32 MetBy=0;}; // A, B: from where to where things go. First: the end that was chosen first
	FGXLed Led; // the way that is being led now
	void Lead(FVector Eye);
	void LayGhost(); // and the belt or pipe itself on it, to be looked through
	TWeakObjectPtr<AStaticMeshActor> BeltGhost;
	uint32 BeltGhostKey=0;bool bGhostBad=false;
	void LegOf(double Down,FName& Best,double& Tall); // the belt's leg that needs the least stretching
	FString InTheWay(const TArray<FVector>& Way,int32 From,int32 To,int32* By=nullptr) const;
	FString WireMeets(FVector A,FVector B) const; // the same of a cable
	double Tuck(FName K);
	// GenesisPorts.cpp: while a belt, a pipe or a wire is in the hand, where it can go shows through everything, and the aim finds it.
	struct FGXPort{int32 At;bool Out;int32 N;FVector Pos,Way;bool Open;bool Fits;}; // At: in S->Units. Fits: a click may choose it now
	// The parts of Place that lead something from one thing to another (GenesisBuild.cpp).
	struct FGXTie {FGenesisDef Dear;FGXLay Lay;int32 First=0,GateOut=-1,GateIn=-1,Learner=0;bool bOver=false;}; // what is led from one thing to another, before it is there. Dear: what it costs with its posts. First: the end that gives. Learner: the machine that has just taken up its goods. bOver: an old belt made room for it
	void PlaceLink(const FGenesisDef& D);
	void SetBend();
	bool MayJoin(const FGXUnit* U);
	void TieFrom(FGXTie& T,FGXUnit*& U,const FGXPort* Hot);
	void TieOver(FGXTie& T,const FGXUnit& U,const FGenesisDef& D);
	bool TieReaches(const FGXTie& T,const FGXUnit& Source,const FGXUnit& U);
	bool TieFeeds(FGXTie& T,const FGXUnit& Source,const FGXUnit& U);
	bool TieClear(const FGXTie& T,const FGXUnit& Source,const FGXUnit& U);
	void TurnWheels(int32 First,int32 Last);
	TArray<FGXPort> Ports;
	int32 PortHot=-1; // the one a click would take
	// What a thing that carries power could be wired to from where it is held.
	enum class EGXWired:uint8 {Fits,Full,Barred,Far};
	struct FGXReached{int32 At;double Long,Most;EGXWired How;FString Met;}; // At: in S->Units. Long, Most: cm. Met: what stands in the way of the cable
	TArray<FGXReached> InReach; // the nearest first
	TArray<double> ReachRim; // how high the ground is along the edge of the reach, all the way round
	FVector ReachOf=FVector::ZeroVector;FName ReachKind;double ReachAt=-1;
	static double WireMost(FName A,FName B) {return A=="Tower"&&B=="Tower"?10000:3000;}
	void FindReach(const FGXUnit& Of);
	FString ReachSays() const;
	// Taking down from afar (GenesisWreck.cpp).
	struct FGXDoomed{int32 Id=0;bool bPlan=false,bLink=false;FName Kind;int32 From=0,To=0,Out=0,In=0;TWeakObjectPtr<AStaticMeshActor> Shell;}; // Id: of the building or plan. A belt or a wire has none and is known by its ends
	static constexpr double WreckReach=10000;static constexpr int32 WreckMost=50;
	bool bWreck=false;
	float Wrecking=0; // seconds the button has been held
	FGXDoomed WreckAim;TArray<FGXDoomed> Doomed; // what is looked at, and what is marked
	bool WreckKey(int32 Key);
	void WreckTick(float Dt);
	void StopWreck();
	FGXDoomed AimWreck();
	int32 WreckAt(const FGXDoomed& X) const; // where it is now, in S->Units, S->Sites or S->Links
	void Redden(FGXDoomed& X);
	TArray<FWWStack> WreckGives(const FGXDoomed& X) const;
	int32 WreckNow();
	void DrawWreck(AWWHUD& H,float W,float K);
	void WreckTest();
	int32 StartGate=-1;bool StartOut=true; // the gate that was chosen first
	void FindPorts(FVector Eye);
	void AimPort(FVector Eye,FVector Way);
	void DrawPorts(AWWHUD& H,float W,float K);
	void DrawFull(AWWHUD& H,float K); // over a chest that takes no more
	void PortTest();
	double Under(FVector P) const;
	FVector DroneAt(const FGXLink& L,float Travel,float& Heading) const;
	FVector RopeAt(FVector P,FVector Q,double T,double Side) const; // GenesisRoad.cpp: the ropes between two cable towers at P and Q
	double RopeRoom(FVector P,FVector Q) const; // the least room under a cabin on the way, cm
	bool ByRope(FVector P,double Room) const; // is that place in the aisle of a cable way?
	void ClearAisle(FVector P,FVector Q);
	void StringRopes(const FGXLink& L,AStaticMeshActor* A);
	// The truck. At: where its body is drawn; Broke: where it last pressed the young trees down.
	struct FGXRig
	{
		TWeakObjectPtr<AStaticMeshActor> Body;TArray<TWeakObjectPtr<UStaticMeshComponent>> Wheels,Cargo;
		TWeakObjectPtr<class USpotLightComponent> Lamps;TWeakObjectPtr<UAudioComponent> Hum;
		FVector At=FVector::ZeroVector,Track=FVector::ZeroVector,Broke=FVector::ZeroVector;FRotator Lean=FRotator::ZeroRotator;
		float Roll=0,Steer=0,Go=0,Rev=.6f;
	};
	UPROPERTY() TArray<TObjectPtr<class UMaterialInterface>> TyreMarks; // on earth, on snow
	TArray<FGXRig> Rigs; // one for each of S->Trucks
	int32 Driving=-1;
	float IdleFor=0;
	FVector IdleAt=FVector::ZeroVector;
	FRotator IdleView=FRotator::ZeroRotator;
	bool bRides=false; // beside the friend, who has the wheel or the oar
	bool Steers(int32 I) const {return I==Driving&&!bRides;}
	bool MateDrives(FVector Seat) const; // the friend sits there
	// GenesisSelf.cpp: Ali, the one who is played, talks to himself
	struct FGXSelf{const TCHAR* Id;const TCHAR* On;bool Once;bool Rude;bool Half;bool Lost;const TCHAR* Az;const TCHAR* En;const TCHAR* Tr;}; // Half: one of a strong and a calm line; Lost: not once the friends have answered
	static const TArray<FGXSelf>& SelfLines();
	static int32 SelfRank(FName On);
	bool Self(FName On); // something happened he may have a word on; true when he says something
	bool SelfLacks(FName K);                  // something is wanting, and he names it: a thing of the catalogue, or Power, Burn (what gives a fire), Bench, Kiln, Pick
	bool SelfLacks(const FGenesisDef& D);     // the first of what this one still costs
	bool SelfLacksAt(const FGXUnit& U);       // what this machine waits for
	bool Utter(FName On,int32 Rank);
	bool Hushed() const;
	bool SelfFits(const FString& Id); // what this line names is there just now
	void SelfTick(float Dt);
	// What SelfTick does, each part on its own
	void SelfWaits(double Now,const FVector& Me,int32 Much);
	void SelfMakes();
	void SelfRuns(const FVector& Me);
	void SelfGoals(double Now,const FVector& Me,int32 Much);
	void SelfBody(double Now);
	void SelfWeather(double Now,const FVector& Me,int32 Part,int32 Ground1);
	void SelfPlace(const FVector& Me,const FVector& Eye,const FVector& Ahead,int32 Part,int32 Ground1,bool bFoot);
	void SelfFinds(const FVector& Me,const FVector& Eye,const FRotator& Eyes);
	void SelfBeasts(const FVector& Me);
	void SelfThoughts(double Now,const FVector& Me,bool bFoot);
	bool SelfUnsaid(const TCHAR* K) const;
	bool SelfSees(FVector At,double Reach,double Cone,const AActor* Who) const;
	void SelfSight(const TCHAR* K,bool bThere,double Long=.9);
	bool bSelfOld=false; // the world was under way when he first looked round: what stands there is no news
	void SelfBreak(float Fade);
	void DrawSelf(AWWHUD& H,float W,float K);
	FString SelfWords() const; // what he is saying just now
	void SelfTest();
	void DevClayAndSound();
	UPROPERTY() TObjectPtr<UAudioComponent> SelfVoice;
	int32 SelfLine=-1,SelfNow=9,SelfEra=-1,SelfPart=-1,Missed=0; // SelfNow: the rank of what he said last
	double SelfEnd=-1000,SelfBlow=-1000,SelfQuiet=-1000; // SelfQuiet: until then no lesson and no chatter, a scene of the story has just been told
	bool bGrave=false; // what is on the air is such a scene
	TMap<FName,double> SelfAt;
	TMap<FName,TPair<int32,double>> SelfErr; // how often in a row, and when last
	TMap<FName,int32> SelfFault;             // how much stood when he said it
	FName SelfSore;                          // the beast he has yet to swear at
	int32 SelfSky=-1;
	TSet<int32> SelfUsed;
	TMap<FName,int32> SelfKnown; // how many of each he had taken, made or set up when it was last looked
	TMap<FName,double> SelfWait; // the few that may wait for the end of a sentence, and since when
	TMap<FName,double> SelfSince; // since when it is on the screen
	FName SelfSlip; // the mistake he scolds himself for
	// The world is heard first, then he: see GXLead in GenesisSelf.cpp
	UPROPERTY() TObjectPtr<class USoundBase> SelfWave; // chosen, and not begun yet
	double SelfStart=-1000;                            // when it begins, and the words below it with it
	TMap<FName,double> SelfDue;                        // what is said of a thing when it is done: a meal, meat on the fire
	double SelfClap=-1,SelfTrunk=-1,SelfHowl=-1000,SelfFaint=-1; // when the thunder that is on its way is heard; the last blow, while the trunk still falls; a wolf far off; his strength is going
	float SelfClapOff=0,SelfHunger=100;                // how far that lightning was, in metres; what he was like before the meal
	FVector SelfTrunkAt=FVector::ZeroVector,SelfUnder=FVector::ZeroVector; // the tree that falls; where he stood when it leaned his way
	int32 SelfHowlDay=-1;
	void SelfHouse(); // the plan of his house: it is set, a load is in it, it nears its end
	int32 SelfLaid=-2;double SelfLaidAt=-1; // pieces in it when it was last looked (-2 not looked yet, -1 no plan), and when the last one went in
	bool bSelfDue=false,bSelfLanded=false,bSelfSnow=false;
	void SelfFell(FVector Foot);   // the last blow is struck
	void SelfLanded(FVector Near); // and the trunk lies
	void SelfThunder();            // counts from the lightning to the clap
	double SelfRan=-1000; // machines before him were running then
	float SelfSwam=0;
	bool bSelfOver=false,bSelfDown=false,bSelfOpen=false; // the fight is over; this blow felled it; the world has been looked over
	FString SelfGoal;double SelfGoalAt=-1000; // what is to be done, and since when it has been that
	FRotator SelfEyes=FRotator::ZeroRotator;
	FVector SelfSpot=FVector::ZeroVector;
	float SelfStill=0,SelfLook=0,SelfAlone=0,SelfHealth=100,SelfFood=100,SelfWarm=100,SelfDry=1;
	bool bSelfTest=false,bWasCold=false,bSelfSwim=false,bSelfRain=false;
	int32 TruckStopAt(FVector P,double Room) const;
	int32 NearTruck() const;
	int32 RoadKey() const;
	FString RoadSays(int32 What) const;
	void RoadUse(int32 What);
	void GetOut();
	void PackTruck(int32 I);
	void Garage();
	double RoadUnder(FVector P,const AActor* Own) const;
	bool Rest(const AActor* Own,FVector At,float Course,FVector& On,FRotator& Lean) const;
	void Drive(FGXTruck& T,FGXRig& R,FVector Push,bool Fast,float Dt);
	void LearnWay(FGXTruck& T,float Pace);
	void RoadTick(float Dt);
	void RoadShow(const FString& What);
	void RoadTest();
	void Ride(float Dt);
	FVector Carried(const class UPrimitiveComponent* Floor,FVector Feet,float Dt) const; // how far a running belt takes whoever stands on it (UWWMovement)
	void Prop(const FGXUnit& U,FGXVisual& V);
	void Footing(const FGXUnit& U,FGXVisual& V);
	void ShowValid();
	bool Blocked(FVector Centre,FQuat R,FVector Half,const FCollisionQueryParams& Q,AActor** By=nullptr) const;
	// GenesisSite.cpp: plans, set down without the materials and filled piece by piece.
	TArray<TWeakObjectPtr<AStaticMeshActor>> SiteBodies; // one for each of S->Sites
	int32 Plot=-1, UndoPlot=-1, FaultPlot=-1; // the one looked at; the one the key for taking down is held on; the one in the way of what is being placed
	int32 SideOf=0; // the floor and the side of it a wall was last held over
	void Swivel(int32 Way); // the wheel: one step to either side; 0: R, on to the next quarter
	int32 SideTurn=0; // R: so many sides on from the one a wall would take by itself
	bool bDraft=false; // what is held fits, but only as a plan: something for it is missing
	float PlotHeld=0; // seconds E has been held on plans
	static constexpr float PlotWait=.35f, PlotEach=.1f;
	void AddSite(FName K,FVector Where,float Heading,int32 Parent);
	void SpawnSite(const FGXSite& P);
	int32 FindSite(FVector Eye,FVector Way,double Far,FVector& On,FVector& Out,bool bRound=false) const; // bRound: also the one he stands in, if he looks at no other
	int32 PlotAt(FName K,FVector Where,float Heading,int32 Under) const; // the plan that stands where this would, or -1
	// The player's own house (GenesisHouse.cpp): one thing with a room in it, a door that swings and glass in its windows.
	static double HouseWide(bool bBig); // round its middle no plant stays
	static double HouseRidge(bool bBig);
	static FVector HouseMiddle(FVector Where,float Heading,bool bBig);
	static FVector HouseMiddle(const FGXUnit& U) {return HouseMiddle(U.Pos,U.Yaw,U.Big);}
	static FVector HouseChimney(const FGXUnit& U,bool bBelow=false); // where the smoke of its stove comes out, or that of the generator in its cellar
	AActor* HouseShuts(FVector Where,float Heading,bool bBig) const; // what lies or stands where the house is to go, however low
	static bool HouseHolds(FVector Where,float Heading,FVector P,double More,bool bBig); // P is within its walls, its porch or its steps, or that near to them
	static bool InHouse(const FGXUnit& U,FVector P); // P is on the floor of one of its rooms
	static bool InRoom(const FGXUnit& U,FVector P); // P is in one of its rooms, under its roof
	static double HouseFloor(const FGXUnit& U,FVector P); // how high the floor of the room is that P is in
	FName HouseSits(FVector& At,float Heading,bool bBig) const; // sets the height it stands at; what is wrong with the place, or nothing
	int32 HouseTurn=0,HouseWall=-1; // R: so many quarters on from the way a thing takes by itself in a room; the wall it has its back to
	int32 HouseSunk=0;float HouseLook=0;bool bCellar=false; // how often he was found under a house; he was in its cellar a second ago
	int32 HouseDoor(const FGXUnit& U) const; // the door he looks at, or its frame: 0 the front door, then those inside; -1 none
	static bool HouseShows(const FGXUnit& U,const FVector& P,bool bBelow); // the lamps of its cellar, or those of its rooms, are to be seen from P
	static bool HouseUnder(const FGXUnit& U,const FVector& P); // under the floor of a big house, within its walls
	void HouseGround(); // the ground under the house: not for his body, and not drawn where the stairs go through it
	bool HouseGlance(const FGXUnit& U) const; // he looks into the opening over the stairs to the cellar, and no window or door shows him the land
	void SkipGround(FCollisionQueryParams& Q,const FVector& P) const; // P is within the walls of a big house: a ray from there does not see the ground
	void HouseMend(); // an older game: what stands where the stairs of the cellar are now
	UPROPERTY() TObjectPtr<class UMaterialParameterCollection> Holes; // HouseAt, HouseTurn: the house whose way down the ground leaves out
	FLinearColor HoleAt=FLinearColor(0,0,0,0);
	float GroundLook=0,GlanceRest=0;
	bool bGroundOff=false,bHoles=false,bLandHid=false;
	FString HouseSays(const FGXUnit& U) const;
	static void HouseLeaves(TFunctionRef<void(FName,const FVector&,float)> Each); // the doors of the big one, shut
	void HouseUse(FGXUnit& U);
	void HouseTick(float Dt);
	bool HouseSpot(FName K,const FGXUnit& U); // Placement of a thing on its floor: clear of the walls, a kiln on the hearth
	void Hang(const FGXUnit& U,FGXVisual& V); // its door and its glass
	void SwingDoor(const FGXUnit& U,FGXVisual& V,bool bAtOnce=false) const; // at once: put there, not swung
	void HouseTest();
	TSharedPtr<class FGXBuilder> Builder; // GenesisBuilder.h: the list that B opens, the keys 1 to 9, what a plan still needs
	TSharedPtr<class FGXTables> Tables; // GenesisTables.h: chess and dominoes in its cellar
	TSharedPtr<class FGXNeeds> Care; // GenesisNeeds.h: hunger, whether anybody is at the game, and the bag he fell with
	TSharedPtr<class FGXParlour> Parlour; // GenesisCards.h: what can be done in his house: the cards, sitting down, lamps and candles, the small things, and how its floors sound
	TSharedPtr<class FGXStove> Stove; // GenesisStove.h: what goes on a fire, and the row of fuels in the window of the kiln
	TSharedPtr<class FGXLobby> Lobby; // GenesisLobby.h: the page of the friends, and what they ask while one is somewhere else
	TSharedPtr<class FGXFelt> Felt; // GenesisFelt.h: dominoes with friends, each at their own PC
	TSharedPtr<class FGXLearn> Lore; // GenesisLearn.h: the board in his house, what he has learned and may build
	TSharedPtr<class FGXScene> Story; // GenesisScene.h: its scenes that are watched
	TSharedPtr<class FGXSignal> Signal; // GenesisSignal.h: the story: the radio, the cut at 23:16, the night that begins again
	bool bAgain=false; // it does so now: all is dark
	FVector CrankPin(); // where the crank turns on the radio
	bool Learning() const; // he stands at that board
	bool Seated() const; // he sits at one of them: the pointer is free, and his keys go to the game
	FVector RoomOf(FName K,FVector Where,const FQuat& R,FVector& Middle) const; // the half size of the box that has to be free for it, and the middle of that
	const FGXUnit* PieceOf(int32 Id) const; // of what stands or is planned
	template<class F> void EachPiece(F Do) const {for (const auto& U:S->Units) Do(U);for (const auto& P:S->Sites) Do(P.U);}
	bool Bears(int32 Id) const; // does something stand on it, or is planned to?
	bool Shut(const FGenesisDef& D) const {return (D.Group=="Build"||D.Group=="Link"||D.Item=="Raft"||D.Item=="Rowboat"||D.Item=="Truck")&&!MayBuild(D.Item);} // not open yet: his house comes first, then what he learns in it
	bool CanDraft(const FGenesisDef& D) const; // it may be set down, if only as a plan
	bool OneIsSet(FName K) const; // of the story's own things there is one of each: that one stands, or is not found yet
	void HandsOff();
	void DraftOrNot(); // whether what is held fits as a building or as a plan
	bool PlotFeed(bool bSay,bool bQuiet=false); // one piece of what the plan looked at still needs
	void PlotDone(int32 I); // all of it is there: it stands
	void AfterBuilt(); // what follows when the last of S->Units has just been built
	void PlotDrop(int32 I);
	TArray<FWWStack> PlansLack() const; // what all the plans together still ask for
	void PlotTick(float Dt,bool bHeld);
	void PlotTest();
	void Holo(AStaticMeshActor* A);
	void HoloTint(AStaticMeshActor* A,FLinearColor V,float Done=0) const;
	void DrawBuildBar(AWWHUD& H,float W,float K);
	uint64 BarAt=0;float BarTop=1080; // the frame one was last drawn at the foot of the screen, and how high it reached
	float Lift() const {return BarAt+1>=GFrameCounter?FMath::Max(0.f,935-BarTop):0.f;} // so much higher stands what is said there
	FName Fault; // why what is being built can't stand where it is held: Far, Water, Slope, Deck, Taken, Stand
	TWeakObjectPtr<AActor> FaultBy;
	FString WhyNotHere(); // the same in words
	void AimDeck(bool Hit,const FHitResult& H);
	void Trim(); int64 TrimAt=-1; TArray<TWeakObjectPtr<AStaticMeshActor>> RoofTrim;
	int32 Raise=0; // cm a new platform is lifted, by the wheel
	float DeckYaw=0;
	struct FGXRider{TWeakObjectPtr<AStaticMeshActor> Body;int64 Seen=0;float Shown=0;}; // what shows a thing on a belt, when it last did, and how far along
	TArray<FGXRider> Riders;int64 RideNow=100;
	// GenesisEra.cpp
	struct FGXGoal{FName Item;int32 Count;bool Auto;const TCHAR* Az;const TCHAR* En;const TCHAR* Turk;FName Or=NAME_None;int32 OrCount=1;}; // Or: another way to meet it, that many of the other thing. Auto: made by machines. The words say how to begin
	struct FGXEra{const TCHAR* Az;const TCHAR* En;const TCHAR* Turk;TArray<FGXGoal> Goals;};
	static const TArray<FGXEra>& Eras();
	int32 Reached(const FGXGoal& G) const;
	// GenesisFirst.cpp
	struct FGXNeed{FString Says;int32 Have,Need;FName Item;};
	TArray<FGXNeed> Needs(const FGXGoal& G) const; // what a goal still takes, and what of it is at hand
	void FirstTick();
	void ReachTick(bool bQuiet); // a goal that has just been met, a side goal, a stove that is done, a trap that has caught something: said once each
	int32 Gathered(const FGXGoal& G) const; // of a thing that is built once, how much of what it takes is at hand, in percent; -1: it is counted another way
	bool Toward(FName K); // beside the line of what was just gathered: how much of it the goal has now
	void Chime(); // two short tones: something is done
	const FGXGoal* StillGoal=nullptr;int32 StillEra=-1; // the goal that stood there a second ago, and in which era
	const FGXGoal* GoalMet=nullptr;double GoalMetTill=0; // what has just been met stands in its place a little longer
	FString ToastSum;bool bToastFull=false; // the end of the line at the upper left: 24 / 40
	bool bSidesRead=false;TMap<int32,int32> Awaited;float TrapSaid=-1000; // what burned in a stove (or whether a trap was full) when it was last looked at
	float StillGlow() const; // 0..1: how bright the goal's line glows for whoever has not moved on
	void Jot(const FString& What) const; // a line in the trial's log
	FName StillOf;int32 StillHad=0,StillPack=0,StillFor=0; // the goal, how far it was, what the pack held, and the seconds since either grew
	TMap<int32,int32> HaulWas; // what lay in a chest a belt runs to
	const FGXGoal* NextGoal() const; // the first goal of this era still open
	void Sort(); // recipes and shelves hold what has been discovered
	void DrawGoals(AWWHUD& H,float W,float K);
	void DrawAllGoals(AWWHUD& H,float W,float K,float Top);
	void DrawEra(AWWHUD& H,float W,float K);
	void DrawPower(AWWHUD& H,float W,float K,float Top);
	// GenesisPanels.cpp
	float DrawMachine(AWWHUD& H,const FGXUnit& U,float W,float K);
	void DrawNotice(AWWHUD& H,const FString& Said,float W,float K,bool bBad);
	void DrawWords(AWWHUD& H,const FString& Who,const FString& Said,float Foot,float W,float K);
	void Cycle(); // the machine looked at takes its next recipe
	void Discover();
	void Meet(int32 E); // its goals, as if they had been played
	void Grown(int32 N); // -gxera=N
	int32 BeginEra=0;
	void EraTest();
	float EraShow=0;
	// Beside the road: things worth making that no era waits for, and after the end three lines of orders without end.
	struct FGXSide{int32 Era;FGXGoal Goal;};
	static const TArray<FGXSide>& SideGoals();
	const FGXGoal* NextSide() const;
	FGXGoal Order(int32 Line) const;
	int32 Filled(int32 Line) const; // how much of the open order has been made
	void Orders();
	// What the pack holds: GenesisStory.cpp
	int32 PackRoom() const; // in slots
	int32 Carried() const;  // in pieces, without the tools
	void Provide(); // the creative game: what is open, and what the pack always holds
	static constexpr int32 SlotMost=40; // so many of one thing lie in a slot. The pack is full when no slot is free, however much is in it
	static constexpr int32 EndlessMost=250; // so many of each the creative game keeps in it
	static int32 SlotsFor(int32 N) {return (FMath::Max(0,N)+SlotMost-1)/SlotMost;}
	static int32 SlotsOf(const TArray<FWWStack>& What);
	int32 PackUsed() const; // slots, of PackRoom()
	struct FPackSlot{int32 Stack=0,Count=0;}; // which row of the pack lies in it, and how much of it
	TArray<FPackSlot> PackSlots() const;
	int32 PackPages(int32 Of) const; // of a window that shows so many slots at once
	int32 PackSlotRow(int32 At) const; // the row that lies in it; behind the last one if it is empty: for MovePack
	int32 RoomFor(FName K) const; // how many more of it go in
	bool Fits(int32 N,FName K,FName Says="full"); // and if they do not, he is told why; Says: what he says to it
	bool FitsAll(const TArray<FWWStack>& What,FName Says="full"); // all of it together
	FWWStack TooMuch(const TArray<FWWStack>& What) const; // the first that does not go in
	void NoRoom(FName Says);
	bool FitsMade(const FGenesisDef& D); // what is made takes the place of what it is made from
	void Stow(FName K,int32 N);   // into the pack, all of it: what is given is never lost nor laid on the ground. Whoever can wait asks FitsAll first; otherwise the pack is too heavy for a while (bHeavy)
	FVector FeetSpot() const;     // the ground under him, or where he last had ground
	void Unload(TArray<FWWStack>& From); // into the pack, as much as goes in
	bool bHeavy=false;
	// The radio: one message for each era and one after the end.
	struct FGXTale{const TCHAR* Name[3];}; // English, Azerbaijani, Turkish; what is said in it is the scene "tale.<number>"
	static const TArray<FGXTale>& TaleList();
	static const TCHAR* const (&GiftText(int32 I,int32 Way))[3];
	void TakeGift(int32 Way); // 0 or 1
	void Speak(int32 N,bool bFirst=false);
	void Tales(float Dt);
	int32 Speech=-1; // which message Voice counts down; -1 another scene or the observatory's own recording
	// GenesisTalk.cpp: scenes of several voices
	bool Air(const FString& Scene,bool bFirst=true);
	void Hush();
	void TalkTick(float Dt);
	static class USoundBase* Spoken(const TCHAR* Of,const FString& Id);
	static FString SpokenAt(const FString& Id);
	static FString Written(const TCHAR* Az,const TCHAR* En,const TCHAR* Turkish); // like Tr, for what stands below a voice: in the language of the subtitles
	void DrawReport(AWWHUD& H,float W,float K); // GenesisMenu.cpp: round the box a problem is typed into, and what became of it
	void DrawTalk(AWWHUD& H,float W,float K);
	FString Called(const FString& Who) const;
	bool Fits(const FString& Id) const;
	void Subtitle(AWWHUD& H,float W,float K,const FString& Words);
	TArray<int32> Speakers; // the parts of the scene that is on
	int32 OnAir=-1;     // and which of them is being said
	float PartLeft=0;
	float TaleWait=0;
	// GenesisFactory.cpp: the factory window, the sound and smoke of machines at work
	void Tally(); // once a second
	void DrawLedger(AWWHUD& H,float W,float K);
	void LedgerClick(float X,float Y,float W);
	TArray<TMap<FName,FIntPoint>> FlowPast; // made and used, five seconds each, the last minute
	int32 PastClock=0;
	void Hum(float Dt);
	void Smoke();
	float HumClock=0;
	UPROPERTY() TArray<TObjectPtr<UAudioComponent>> Voices;
	TArray<int64> VoiceOf;
	TMap<int64,float> LastRan; // when each machine and belt was last at work, for its sound
	UPROPERTY() TObjectPtr<class USoundAttenuation> Earshot;
	void BigFactory(int32 N);
	UPROPERTY() TObjectPtr<class UPointLightComponent> HandLight;
	static class UPointLightComponent* NearLight(AActor* On,USceneComponent* To); // one such, for what is held close before the eyes
	void LightHands(bool bNow); // the hands' light, made when it is first needed, as strong as the hour and what he holds ask for; bNow: at once, otherwise Hum brings it there softly
	bool bNearLit=false;   // what it falls on has been told so
	float HandLit=.3f;     // candelas of it; more while the radio is held up against the sky (FGXSignal::Hand)
	int32 Track=0;float Quiet=0; // the music: which piece, and how long it has been quiet
	TMap<int32,TArray<FVector2f>> Meter; // power used and given, a point a second, per grid
	float MeterClock=0;
	void SpawnPickups();
 void RefreshTrail();
 TArray<FIntPoint> TrailCells; void LayTrail();
 void AddPickup(FName K,FVector P,int32 N,int32 Key,float Heading);
	struct FToss{TWeakObjectPtr<AActor> What;FVector From,To;FQuat Turn;float Way=0;};
	TArray<FToss> Tosses; // dropped things on their way from the hand to the ground
	void Unseat(FVector Middle,float Wide,float Wait); // what lay on something that has just gone comes down
	void DropItem(int32 N=0); // of the chosen thing; 0: as many as PackAmount says
	void Demo();
	void Checkpoint();
	// On the water, and the lamp on the rock (GenesisSea.cpp).
	bool Afloat(FVector P,double& Level,double& Deep) const;
	void PackBoat();
	void Moor();
	int32 SeaKey() const;
	FName Pocket() const;
	FString SeaSays() const;
	bool SeaUse();
	void Ashore();
	void SeaTick(float Dt);
	void LampTick(float Dt);
	static FVector BoatWay() {return FRotator(0,150,0).Vector();} // from the shore of the rock to where the boat comes from
	// GenesisEnd.cpp: the lamp, the old test, the answer, the shore and the four endings
	bool EndSeen() const;
	bool News() const;
	void LayTower();
	void DropTape();
	void EndFix();
	bool Upstairs(FVector In) const;
	bool AtBoard(FVector In) const;
	bool Dusky() const;
	int32 EndKey() const;
	FString EndSays(int32 What) const;
	void EndUse(int32 What);
	bool EndKnock();
	void Answer(bool bVoice);
	bool TrackKey(int32 Key);
	bool ShoreKey(int32 Key);
	void Depart(bool bLeave);
	void DrawEnd(AWWHUD& H,float W,float K);
	void TowerTick(float Dt);
	static void Stillness(bool bOn);
	void Layer(float Left1);
	void PassTo(float At);
	void AtDark(int32 What);
	FString EndGoal() const;
	void EndShow(const FString& What);
	void EndTest();
	// GenesisThings.cpp: the cup, the boot, the badge
	void LayThings();
	void MoveBadge();
	void HouseLight(); // in the house on the lake
	void HangBadge();
	void LayCup();
	int32 ThingKey() const;
	FString ThingSays(int32 What) const;
	void ThingUse(int32 What);
	void ThingTest();
	// GenesisAfter.cpp: the count, the young tree, and what comes after the end
	void LayAfter();
	void LayDrag();
	FVector DragFrom=FVector::ZeroVector,DragTo=FVector::ZeroVector; // the way the lifeboat was dragged, from the shore to behind the huts
	double OffDrag(FVector P) const {return DragTo.IsZero()?1e9:FVector::Dist(FVector(P.X,P.Y,0),FMath::ClosestPointOnSegment(FVector(P.X,P.Y,0),FVector(DragFrom.X,DragFrom.Y,0),FVector(DragTo.X,DragTo.Y,0)));}
	void RaiseSapling();
	FVector FirstStump() const;
	class AWWAnimal* Aimed() const;
	int32 AfterKey() const;
	FString AfterSays(int32 What) const;
	void AfterUse(int32 What);
	void Graze();
	void CensusEnd();
	void AfterTick(float Dt);
	FString AfterGoal() const;
	void DrawAfter(AWWHUD& H,float W);
	void AfterTest();
	bool bLookout=false,bLonely=false,bAfterTest=false;
	FTransform LookoutAt; // it looks to +X
	TWeakObjectPtr<AStaticMeshActor> HandCount,AerialCard,Sapling;
	float CensusFor=0,NightLook=0; // seconds of counting left; until the grid is looked at again
	TArray<TWeakObjectPtr<class AWWAnimal>> Tallied; // deer counted this morning
	int32 TallyFawn=0,Grazed=-1; // the day whose herd has come
	// GenesisOldCamp.cpp: what the seven left, and the box the tapes come from
	static void DeadFire(class AStaticMeshActor* A);
	bool ClearSpot(FVector P,double Room,double Near) const;
	void LayOldCamp(FVector Camp);
	void BoxTick(float Dt);
	int32 CampKey() const;
	FString CampSays(int32 What) const;
	void CampUse(int32 What);
	TWeakObjectPtr<AStaticMeshActor> TapeCase,Wage;
	TArray<TWeakObjectPtr<AStaticMeshActor>> Shutters;
	float BoxShown=-1; // so many of its windows stand open
	// GenesisBridge.cpp: the ship's bridge and the chair behind its door
	void LayBridge();
	void BridgePose();
	void BridgeTick(float Dt);
	void DevLook(); // GenesisLook.cpp: -gxby, -gxlay, -gxroots
	int32 BridgeKey() const;
	FString BridgeSays(int32 What) const;
	void BridgeUse(int32 What);
	void BridgeTest();
	bool bShip=false;
	FTransform ShipAt; // of the stern, the bridge and the gangway
	TWeakObjectPtr<AStaticMeshActor> ShipDoor,ShipChair,ShipLog;
	float ShipSwing=0,ShipFall=0; // the door, the chair: 0 to 1
	// GenesisFilters.cpp: the hut with the lever
	void LayFilters();
	void FilterPose();
	void FilterTick(float Dt);
	int32 FilterKey1() const;
	FString FilterSays(int32 What) const;
	void FilterUse(int32 What);
	void FilterTest();
	FTransform FilterAt; // the middle of its floor, its door to +X
	TWeakObjectPtr<AStaticMeshActor> FilterDoor,FilterArm;
	float FilterSwing=0,FilterDown=0; // the door, the lever: 0 to 1
	TWeakObjectPtr<AStaticMeshActor> CupThing,BootThing,BadgeThing;
	TArray<TWeakObjectPtr<class UPointLightComponent>> HouseLamps;
	FTransform BoardOn;
	bool bTower=false;FTransform TowerAt; // the foot of the lighthouse, its door to +X
	TWeakObjectPtr<AStaticMeshActor> TowerDoor,TowerSwitch,TowerArm,TapeBox;
	UPROPERTY() TArray<TObjectPtr<class UMaterialInstanceDynamic>> BoardGlass; // the main line, the reserve, the six
	UPROPERTY() TArray<TObjectPtr<class UPointLightComponent>> BoardShine;
	TArray<TWeakObjectPtr<AActor>> LayerBanks;
	int32 BoardWas=-1,Trial=0,Sure=0,DarkDo=0; // Trial: 1 the tape plays, 2 it waits before the order, 3 the line is cut. Sure: which way is picked on the shore, 0 with them, 1 here, 2 not yet. DarkDo: what happens when the screen is dark
	float TrialFor=0,SureFor=0,DarkFor=0,ClearFor=0,Tear=0,LayerWas=-1,LastTalk=0,TowerOpen=0,SwitchAt=0,ArmAt=0,SwitchShown=-1,ArmShown=-1; // ClearFor: seconds the weather stays as it was in the film
	bool bShore=false,bSure=false; // the choice on the shore is open; it is being asked for once more
	bool bTracks=false,bReturn=false; // the two tracks lie before the player; an ending is over and the island waits
	float TrackOff=0,TrackFor=0,TrackBeat=0;
	void SeaTest();
	void SwimTest(float Dt);
	void GroundTest(); // GenesisGround.cpp
	void SeaShow(const FString& What);
	// GenesisLadder.cpp: the ladders on the machines
	int32 LadderStage=0,LadderOn=0,LadderBeat=-1; // 0 on none; 1 taking hold, 2 on the rungs, 3 over the edge onto the deck, 4 from the deck back onto them; whose it is; the last rung heard
	double LadderAt=0;float LadderFor=0,LadderYaw=0; // how high the feet are, cm from the machine's foot; how long this stage has lasted; where he looked when it began
	FVector LadderFrom=FVector::ZeroVector,LadderWas=FVector::ZeroVector;
	FName LadderHeld; // the tool he put away for it
	TWeakObjectPtr<AStaticMeshActor> LadderBody;
	bool Climbing() const {return LadderStage>0;}
	int32 LadderKey(int32* Which=nullptr) const;
	FName LadderLook(const FGXUnit& U) const;
	FString LadderSays() const;
	bool LadderUse();
	void LadderOff();
	void LadderStep(float Loud);
	void LadderTick(float Dt);
	float LadderLimb(int32 Limb,FVector& At,FVector& Along,float& Lift) const; // for the pose: where each hand and foot holds
	FVector LadderEye(const FVector& At) const;
	// GenesisMine.cpp: the closed shaft and what lies under it
	bool bMine=false;
	FTransform MineFoot;FVector MineMouth=FVector::ZeroVector; // the foot of the shaft; the entrance on the ground
	int32 MineGo=0;float MineFade=0; // on the way: 1 down, -1 up; 2 and -2 in the lift
	bool bMineLit=false;float MineLook=0,MineDrain=0,MineDoorAt=0;double MineLift=0; // power below; the seconds the pump still needs; how far the door is open; how high the cage hangs
	TWeakObjectPtr<AStaticMeshActor> MineCage,MineDoor,MineRelic;
	TArray<TWeakObjectPtr<class UPointLightComponent>> MineLamps;
	UPROPERTY() TObjectPtr<UAudioComponent> MineHum;
	UPROPERTY() TObjectPtr<UAudioComponent> MinePumps;
	void MineBed();
	void MineDoorTo(float Open);
	void MineRide(int32 Way);
	void LayMine();
	bool InMine(FVector P) const;
	FVector Above(FVector P) const; // the same place, or the entrance for one in the mine: nobody wakes under the ground
	int32 MineKey() const;
	FString MineSays(int32 What) const;
	void MineUse(int32 What);
	void MineTick(float Dt);
	void MineTest();
	// GenesisLife.cpp: birds, ducks, fish, and what the body says
	struct FGXWing{int32 Kind=0;FVector At,Go;double Level=0;float Age=0,Phase=0,Turn=0,Fast=0;};
	TArray<FGXWing> Flock;
	UPROPERTY() TObjectPtr<AActor> Heaven;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Wings;
	bool FlockOut[5]={};
	FVector GullAt=FVector::ZeroVector;
	float GullRest=0,DuckRest=6,FishIn=2,FrogIn=5,OwlIn=40,LizardIn=2,CricketIn=1,Strolled=0,NextFlush=5000,BellyIn=20,CoughIn=2,RoomClock=0,Fumes=0; // Fumes: how thick the smoke stands in the house, 0 to 1
	bool bShut=false,bSooty=false,bScented=false;
	bool LifeReady();
	int32 Flying(int32 Kind) const;
	void Flush(FVector At,int32 Kind,int32 N);
	bool Wade(FVector P,double& Top,double& Deep) const;
	void LifeTick(float Dt);
	// What LifeTick does, each part on its own
	void FlockTick(float Dt,const FVector& Me,const AWWIsland* Isle,float Pace1,bool Day,bool Deep1);
	void WaterLife(const FVector& Me,const AWWIsland* Isle,bool Day,bool Deep1);
	void LandLife(float Dt,const FVector& Me,const AWWIsland* Isle,float Pace1,float Clock,bool Day,bool Deep1,int32 On);
	void DrawFlock();
	void BodySays(float Dt);
	void LifeTest();
	void Startle(FVector Near); // birds leave the place where a tree came down
	void Unhang(); // his own parachute comes down with the first of the firs that hold it
	double StartleAt=0;
	// GenesisRest.cpp: what flies off and drifts down, and what he does while nobody touches the keys
	struct FGXShred{TWeakObjectPtr<UStaticMeshComponent> Part;FVector At=FVector::ZeroVector,Go=FVector::ZeroVector,Size=FVector::OneVector;FRotator Face=FRotator::ZeroRotator,Spin=FRotator::ZeroRotator;float Age=0,Life=0,Ground=0,Sinks=0,Turn=0;int32 Sort1=0;bool bLies=false;};
	TArray<FGXShred> Shreds;
	int32 ShredNext=0;
	TWeakObjectPtr<AActor> Tray;
	void Shed(FVector From,float Wide,int32 Count,FLinearColor Tint,int32 Sort1);
	void ShedTick(float Dt);
	static bool CrownOf(const FString& Tree,FLinearColor& Tint,int32& Sort1);
	// GenesisVanish.cpp: what is taken down comes apart in half a second, what is built lights up from the foot to the top
	void Vanish(int32 Which); // just before the unit is erased: takes its actors over, so that the one who erases it finds none
	void VanishLink(int32 Which); // the same for a belt, a pipe or a wire, before DropLink
	void Appear(int32 Which); // just after a unit was built
	bool Dissolve(TArrayView<AActor* const> Parts,bool bWood);
	// GenesisTorch.cpp: where the smoke of a kiln comes out; the torch on the wall and the lamp of clay
	FVector FlueOf(const FGXUnit& U) const;
	void TendFlues(); // the pipe of a kiln through the roof over it
	TMap<int32,double> Flues; // how high it ends, by the kiln's number
	float FlueClock=9;
	bool LampHangs(const FGXUnit& U) const; // from a ceiling; else it stands
	bool Relamp(AStaticMeshActor* A,bool bHangs);
	void AimLight(const FHitResult& H,const FGXUnit* T);
	void DressTorch(const FGXUnit& U,FGXVisual& V);
	void TorchTick(float Dt);
	void HouseLamp(class UStaticMeshComponent* Lamp,FName Its,float More=1,int32 Sort=0); // Sort: 0 one that hangs with four flames, 1 a torch, 2 a lantern
	void UseLight(FGXUnit& U);
	FString LightSays(const FGXUnit& U) const;
	void Clatter(const TCHAR* Prefix,int32 Count,const TCHAR* Instead,int32 Others,FVector Spot1,float Loud,float High,bool bFar);
	void RestTick(float Dt);
	UPROPERTY() TObjectPtr<UAudioComponent> RestVoice;
	FRotator RestEyes=FRotator::ZeroRotator;
	float AfkFor=0,RestHealth=0,YawnIn=0;
	bool Squats() const {return bResting||bDreams;}
	bool bResting=false,bYawned=false;
	int32 Toy=0;          // what he does with the tool in his hands meanwhile: turns it over, weighs it, lets it sink
	float ToyAt=0,ToyUp=0,ToyIn=0;
	bool bToy=false;
	FVector WindWay() const; // where the wind blows to
	void Scented();
	TWeakObjectPtr<AStaticMeshActor> Vessel,LampLens,Friends;
	UPROPERTY() TObjectPtr<UAudioComponent> BoatHum;
	bool Aboard=false;
	float Bolt=14,BoltAge=9,BoltNear=0;TArray<TPair<float,FVector>> Rolls; // the next lightning, how old and how bright the last one is, and the thunder still on its way (WeatherTick)
	UPROPERTY() TArray<TObjectPtr<USoundBase>> Claps;
	UPROPERTY() TArray<TObjectPtr<USoundBase>> Rumbles;
	float BoatGo=0,OarRun=0,OarSide=1,RayDark=-1,Coming=0,FriendsAt=0;
	TArray<TWeakObjectPtr<USkeletalMeshComponent>> FriendsIn; // Nigar and Rauf in their boat; FriendsAt: where in their clip
	int32 LensLook=0;
	FVector BerthAt=FVector::ZeroVector,BerthFrom=FVector::ZeroVector;
	// Two in one world (GenesisCoop.cpp). A guest plays in the friend's world: it is kept on the friend's PC, and nothing of it here.
	bool bGuest=false;
	TArray<uint8> WorldFor(const FString& Who,const FString& Called);
	void Learn(FGXNews& N,TArray<FWWStack>& Owe);
	void Right(FGXTruth& T);
	void Replay(FVector Tree,FVector At,FVector From);
	void PruneAt(FVector P);
	void DropUnit(int32 I);
	FGXStand Standing() const;
	void SkipNight();
	void DrawCoop(AWWHUD& H,float W,float K);
	void Picked(FName What,int32 Way);
	FString PickSays(FName What,int32 Way) const;
	void CoopTest();
	void CoopPlay(float Dt);
	TWeakObjectPtr<AActor> Mate; // the friend, as they are seen here (GenesisArms.cpp)
	UPROPERTY() TObjectPtr<class UPoseableMeshComponent> MateBody;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> MateTool;
	UPROPERTY() TObjectPtr<class UPointLightComponent> MateLamp;
	TSharedPtr<FGXMate> MateRig;
	void MateTick(float Dt);
	FString Whereabouts() const;
	void Feedback(const FString& Text) { Toast=Text; ToastTime=3.f; ToastSum.Reset(); }
	FString WhyNot(const FGenesisDef& D) const; // in words: what keeps it from being made here and now
	bool CanMake(const FGenesisDef& D,bool Charge=false);
	// What is built or made by hand may be paid for out of the chests near by: the pack first, then the nearest chest.
	float ChestReach=3000; // cm
	mutable TArray<int32> Stores; // their ids, nearest first, looked up once a frame
	mutable uint64 StoresAt=0;
	const TArray<int32>& NearChests() const;
	int32 Has(FName K) const;
	void Pay(const TArray<FWWStack>& Cost);
	FString Sources() const; // "Pack + 3 chests", or nothing
	bool IsModal() const;
	bool AtTitle() const { return Title>0; }
	FString Name(FName K) const;
	FString Cost(const FGenesisDef& D) const;
	FString Tr(const TCHAR* Az,const TCHAR* En,const TCHAR* TrText) const;
	FVector Land(FVector P) const;
	double Dip(FVector P, double Reach) const; // so far the ground falls away under a thing as wide as that: what stands there goes as much deeper
	void SkipUnits(FCollisionQueryParams& Q) const; // what the player built is not ground
	FGXUnit* Target() const {return S && S->Units.IsValidIndex(Unit)? &S->Units[Unit]:nullptr;}
	UStaticMesh* Model(FName K);
	AStaticMeshActor* Spawn(FName K,FVector P,float Heading=0,bool Solid=true);
	void Color(UStaticMeshComponent* Mesh,FLinearColor Tint,int32 Index=0);
};

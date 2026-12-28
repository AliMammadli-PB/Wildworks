#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Engine/DataAsset.h"
#include "GameFramework/SaveGame.h"
#include "WWInventoryComponent.h"
#include "GenesisWorld.generated.h"

UCLASS()
class AGenesisGrove : public AActor
{
	GENERATED_BODY()
public:
	AGenesisGrove();
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UHierarchicalInstancedStaticMeshComponent> Plants;
};

USTRUCT(BlueprintType)
struct FGenesisDef
{
	GENERATED_BODY()
	UPROPERTY(EditAnywhere) FName Item;
	UPROPERTY(EditAnywhere) FString Title;
	UPROPERTY(EditAnywhere) FString English;
	UPROPERTY(EditAnywhere) FString Turkish;
	UPROPERTY(EditAnywhere) FName Group;
	UPROPERTY(EditAnywhere) FName Requires;
	UPROPERTY(EditAnywhere) TArray<FWWStack> Cost;
	UPROPERTY(EditAnywhere) float Power = 0;
	UPROPERTY(EditAnywhere) float Seconds = 0;
	UPROPERTY(EditAnywhere) int32 Era = 0; // the age that discovers it (GenesisEra.cpp)
	// How a machine makes this item by itself: which one, from what, in how many seconds. Cost is what the hand pays.
	UPROPERTY(EditAnywhere) FName Machine;
	UPROPERTY(EditAnywhere) TArray<FWWStack> Feed;
	UPROPERTY(EditAnywhere) float Time = 0;
	// Another way to make the thing it gives, known once that note of the crew (1..) has been found (GenesisWild.cpp).
	UPROPERTY(EditAnywhere) FName Gives;
	UPROPERTY(EditAnywhere) int32 Page = 0;
};

UCLASS(BlueprintType)
class UGenesisCatalog : public UDataAsset
{
	GENERATED_BODY()
public:
	UPROPERTY(EditAnywhere) TArray<FGenesisDef> Entries;
};

USTRUCT()
struct FGXUnit
{
	GENERATED_BODY()
	UPROPERTY() int32 Id = 0;
	UPROPERTY() FName Kind;
	UPROPERTY() FVector Pos = FVector::ZeroVector;
	UPROPERTY() float Yaw = 0;
	UPROPERTY() TArray<FWWStack> Input;
	UPROPERTY() TArray<FWWStack> Output;
	UPROPERTY() int32 Parent = 0;
	UPROPERTY() float Fuel = 0;
	bool Rained = false; // a fire under the open sky in hard rain: its fuel goes twice as fast, but it does not go out (GenesisPose.cpp, WeatherTick)
	UPROPERTY() float Progress = 0;
	UPROPERTY() bool Open = false;
	UPROPERTY() FName Ore; // a Miner: what the bed under it holds
	FName Mined() const {return !Ore.IsNone()?Ore:Open?FName("Coal"):FName("IronOre");} // a Miner from before the beds keeps its old switch
	UPROPERTY() FName Recipe; // what a machine with a choice makes; none: the first it knows
	UPROPERTY() bool Tripped = false;
	UPROPERTY() bool Upgrade = false; // saves from when there were two marks: moved into Mark by Validate
	UPROPERTY() int32 Mark = 1; // I, II or III
	UPROPERTY() bool Light = false; // its third mark was made with titanium
	float Rate() const {return Mark>=3?2.25f:Mark==2?1.5f:1.f;} // how much faster it works, and how much more power it draws
	UPROPERTY() int32 Route = 0;
	UPROPERTY() bool Big = false; // a miner: the big one on a bed of rock (GenesisLodes.cpp). The small ones of older saves stay as they are
	UPROPERTY() float Rich = 1; // a miner or a well on one of the wide outer beds gives more
	UPROPERTY() float Clean = 0; // seconds the filter in its chimney still lasts
	UPROPERTY() float Over = 0; // a campfire: for how many seconds what is done has been left over the flames with nothing raw beside it
	UPROPERTY() int32 Doors = 0; // the player's house: those of its inner doors that stand open, a bit each
	UPROPERTY() bool Held = false; // GENESIS has stopped it: Rein
	bool Live = false;
	bool Busy = false; // it did something in the last step
	bool Ready = false; // it has something to do, power or no power
	float Idle = 99; // seconds since it last had: when it has run out it asks for no power
	int32 Gone = 0, Sent = 0; // how many things it has put on a belt since the game was opened, and by which of its ways the last one went
	float Calm = 1; // a turbine: what its neighbours leave of the wind. A solar panel: 0 under a roof. A trap: how little the machines near by frighten the game away
	float Demand = 0, Supply = 0, Stored = 0; // of its grid
	int32 Circuit = -1;
};

USTRUCT()
struct FGXSite // a building that is only planned: where it will stand, and what has been put into it so far
{
	GENERATED_BODY()
	UPROPERTY() FGXUnit U; // it keeps this Id when it is built, so what is planned on top of it still stands on it
	UPROPERTY() TArray<FWWStack> Given;
};

USTRUCT()
struct FGXCargo // one thing riding a belt or a pipe
{
	GENERATED_BODY()
	UPROPERTY() FName Item;
	UPROPERTY() float At = 0; // cm from the start
	int32 Body = -1; // which of the session's Riders shows it: not saved, not sent
};

// How a belt or a pipe is led from its first end to its last: the posts it goes over, the way it runs on each of them (yaw), and the form of every length between
// them. Forms: 0 a free curve, 1 straight with round bends of 45 and 90 degrees, 2 the same with 90 alone. Without Turn and Forms: as all were before there was a choice.
struct FGXLay
{
	TArray<FVector> Via;
	TArray<float> Turn;
	TArray<int32> Forms;
	FGXLay() {}
	FGXLay(const TArray<FVector>& Posts):Via(Posts) {}
	int32 Form(int32 Leg) const {return Forms.IsValidIndex(Leg)?Forms[Leg]:0;}
	void Flip();
	void Follow(const FVector& Post,float Way,const FGXLay& Next); // goes on over Post with Next
	FGXLay Part(int32 From,int32 To) const; // its lengths From to To, with the posts between them
};

USTRUCT()
struct FGXLink
{
	GENERATED_BODY()
	UPROPERTY() int32 From = 0;
	UPROPERTY() int32 To = 0;
	UPROPERTY() FName Kind;
	UPROPERTY() FName Cargo; // saves from when a belt held one thing: moved into Load by Connect
	UPROPERTY() float Travel = 0;
	UPROPERTY() TArray<FGXCargo> Load; // the first is the furthest along
	UPROPERTY() float Length = 0;
	UPROPERTY() float Wait = 0; // a drone: seconds it has stood at home for a load
	// A pipe holds a liquid, not things one behind the other: how much of what is in it, in the units the machines count.
	UPROPERTY() FName Fluid;
	UPROPERTY() float Fill = 0;
	UPROPERTY() float Draw = 0; // part of the next unit in at one end,
	UPROPERTY() float Drip = 0; // and out at the other
	float Rate = 0; // units a minute that reach the far end
	bool Weak = false; // the far end is higher than the pressure lifts it
	UPROPERTY() int32 Out = 0; // which gate of each end it uses
	UPROPERTY() int32 In = 0;
	UPROPERTY() TArray<FVector> Via; // the posts it was led over, from its first end to its last
	UPROPERTY() TArray<float> Turn; // FGXLay
	UPROPERTY() TArray<int32> Forms;
	FGXLay Lay() const {FGXLay V(Via);V.Turn=Turn;V.Forms=Forms;return V;}
	void Lie(const FGXLay& V) {Via=V.Via;Turn=V.Turn;Forms=V.Forms;}
	int32 A = -1, B = -1;
	float Rise = 0; // cm from one end up to the other
};

USTRUCT()
struct FGXHalt // where a truck's way passes a truck stop
{
	GENERATED_BODY()
	UPROPERTY() int32 Id = 0; // the stop
	UPROPERTY() int32 At = 0; // the point of the way
};

USTRUCT()
struct FGXTruck
{
	GENERATED_BODY()
	UPROPERTY() FVector Pos = FVector::ZeroVector; // on the road between its axles
	UPROPERTY() float Yaw = 0;
	UPROPERTY() TArray<FWWStack> Load;
	UPROPERTY() TArray<FVector4> Way; // as the player drove it once, a point every few metres; W: which way it faced
	UPROPERTY() TArray<FGXHalt> Halts; // the first and the last are the same stop
	UPROPERTY() bool Knows = false; // the way is closed
	UPROPERTY() bool Runs = false; // it drives itself
	UPROPERTY() bool Stands = false; // at Halts[Next], loading or unloading
	UPROPERTY() int32 Next = 0; // the halt it goes to
	UPROPERTY() float Travel = 0; // how far along, in points of the way
	UPROPERTY() float Idle = 0; // seconds since the last thing went on or off
	float Beat = 0, Go = 0; // cm a second
	bool Blocked = false; // somebody stands in its way
	FVector4 Spot(float T) const;
};

USTRUCT()
struct FGXWound // a tree that was cut and still stands: its cuts, and after them every single blow (AWWResourceNode::Wounds)
{
	GENERATED_BODY()
	UPROPERTY() FVector Tree = FVector::ZeroVector;
	UPROPERTY() TArray<FVector> Places;
	UPROPERTY() TArray<int32> Blows;
	UPROPERTY() TArray<float> Leans; // how each of them slants; saves before 0.9.3 b10 have none, and their cuts are level
};

USTRUCT()
struct FGXBed // a seam a Miner stands on, found once by the game where the map marks none
{
	GENERATED_BODY()
	UPROPERTY() FName Item;
	UPROPERTY() FVector Pos = FVector::ZeroVector;
	UPROPERTY() float Radius = 0;
};

USTRUCT()
struct FGXPerson // of the save, what belongs to the one who plays and not to the world: a friend has their own
{
	GENERATED_BODY()
	UPROPERTY() FString Key; // who it is: made once on their PC. Names change, and two may choose the same one
	UPROPERTY() FString Name;
	UPROPERTY() FVector Location = FVector::ZeroVector;
	UPROPERTY() FRotator View = FRotator::ZeroRotator;
	UPROPERTY() TArray<FWWStack> Bag;
	UPROPERTY() FName Held;
	UPROPERTY() float Fed = 0;
	UPROPERTY() float Food = 100;
	UPROPERTY() float Warmth = 100;
	UPROPERTY() float Strong = 0;
	UPROPERTY() FName Seek;
	UPROPERTY() TArray<FName> Notes;
	UPROPERTY() int32 Heard = 0;
	UPROPERTY() int32 HomeBed = 0;
	UPROPERTY() int32 LastFire = 0;
	UPROPERTY() FVector SavedAt = FVector::ZeroVector;
	UPROPERTY() FRotator SavedView = FRotator::ZeroRotator;
	UPROPERTY() float SavedTime = 0;
	UPROPERTY() bool Down = false;
	UPROPERTY() int32 Era = -1; // how far the world was when they left it: era, goals reached, places found
	UPROPERTY() int32 Goals = 0;
	UPROPERTY() int32 Places = 0;
	UPROPERTY() int64 Seen = 0; // when they were last here, in seconds since 1970, and for how many seconds in all. Kept by the host alone (FGXCoop::Together)
	UPROPERTY() float Together = 0;
};

UCLASS()
class UGenesisSave : public USaveGame
{
	GENERATED_BODY()
public:
	// 2: there are building plans in it. A game up to 0.9.2 does not know them and would lose them with all that lies in them when it
	// saves, but it opens nothing except a 1. The default stays 1: what equals the default is not written into the file, and the older
	// game would then read its own 1. So Save sets it.
	// 3: friends who have played in it, and what they carry (Guests). A game that does not know them would drop their things without a word.
	static constexpr int32 Newest = 4;
	UPROPERTY() int32 Version = 1;
	UPROPERTY() int32 NextId = 1;
	UPROPERTY() int32 Chapter = 0;
	UPROPERTY() bool Recording = false;
	UPROPERTY() bool Awakened = false;
	UPROPERTY() float Time = 0;
	UPROPERTY() float Played = -1; // seconds at the game; Time is the world's clock, and a night slept through moves that by hours. -1: a save from before it was counted
	UPROPERTY() FVector Location = FVector::ZeroVector;
	UPROPERTY() FVector Camp = FVector::ZeroVector; // the clearing a landscape map was furnished around; zero in older saves
	UPROPERTY() FRotator View = FRotator::ZeroRotator;
	UPROPERTY() TArray<FWWStack> Bag;
	UPROPERTY() FName Held;
	UPROPERTY() TArray<FGXUnit> Units;
	UPROPERTY() TArray<FGXLink> Links;
	UPROPERTY() TArray<FGXSite> Sites; // apart from Units: nothing that works, counts or carries ever sees a plan
	int32 Lacks(const FGXSite& P,FName K) const; // how many more K it needs
	bool Filled(const FGXSite& P) const;
	UPROPERTY() TArray<FGXTruck> Trucks;
	UPROPERTY() TArray<FVector> Cut;
	static bool SameTree(const FVector& A,const FVector& B) {return FVector::DistSquared2D(A,B)<2&&FMath::Abs(A.Z-B.Z)<130;} // before 0.9.3 trees stood higher
	UPROPERTY() TArray<float> CutAt; // when each of Cut was felled or mined out, in Time; it grows back from there
	UPROPERTY() TArray<FVector> CutWhere; // where on each trunk the axe went in, in the tree's own space; empty in older saves
	UPROPERTY() TArray<FVector> Pruned; // young trees the axe has taken
	UPROPERTY() TArray<FGXWound> Wounds; // the marks of the axe on trees that still stand
	UPROPERTY() FVector Oil = FVector::ZeroVector; // where the oil seeps out, once found (GenesisCamp.cpp)
	UPROPERTY() TArray<FWWStack> Core; // what the observatory has been given for the GENESIS core
	UPROPERTY() int32 Era = 0; // 0 Mesolithic .. LastEra artificial intelligence
	UPROPERTY() TArray<float> EraAt; // Time when each era began, and last the end; 0: not known (saves from before it was kept)
	UPROPERTY() TArray<FWWStack> Made; // gathered, crafted and built by hand, ever
	UPROPERTY() TArray<FWWStack> Auto; // made by machines, ever
	UPROPERTY() TArray<FGXBed> Beds;
	UPROPERTY() TArray<int32> Collected;
	UPROPERTY() TArray<int32> Lifted; // the map's own loose branches and stones that were taken, each by the number of its place, and when: they lie there again after a time, so this list stays short
	UPROPERTY() TArray<float> LiftedAt;
	static bool IsLoose(int32 Id) {return Id>=1000000&&Id<1100000000;} // below: what is laid out by number; above: the trail's cells
	static int32 LooseAt(const FVector& P) // to the centimetre, so that a thing put back has the number it had
	{
		uint32 H=uint32(FMath::RoundToInt32(P.X))*0x9E3779B1u^uint32(FMath::RoundToInt32(P.Y))*0x85EBCA77u;
		H^=H>>15;H*=0x2C1B3C6Du;H^=H>>12;
		return 1000000+int32(H%1000000000u);
	}
	UPROPERTY() TArray<FGXUnit> Drops;
	UPROPERTY() TArray<FName> Milestones;
	UPROPERTY() int32 CallNight=-1; // the last night whose 23:16 is behind him (GenesisSignal.cpp),
	UPROPERTY() int32 Missed=0;     // how often running the voice was lost,
	UPROPERTY() int32 Kept2316=0;   // and how often it was kept to its end
	UPROPERTY() int32 DreamNight=-9; // the night in which his friend last sat beside him (GenesisDream.cpp)
	UPROPERTY() float ChatAt=-99;   // the hour at which he last talked with Rauf over the radio, since the first midnight
	bool bCut=false; // these seconds no generator gives anything: it is 23:16
	UPROPERTY() TArray<FGXBed> Outer; // the rich beds far out, found once like the others
	UPROPERTY() TArray<FGXBed> Places; // what the crew left behind; Item is not used
	UPROPERTY() TArray<int32> Found; // which of them have been listened to
	UPROPERTY() int32 Sides = 0; // a bit for each side of the valley that has been walked into, and for each ground of the island
	UPROPERTY() FName Seek; // the kind of thing the compass looks for; none: everything
	UPROPERTY() TArray<FName> Seen; // beds and places of the island that the player has come near to: only those are on the compass
	UPROPERTY() float CostX = 1; // what is built costs so many times as much, and machines draw so many times the power: chosen with a new game
	UPROPERTY() float PowerX = 1;
	UPROPERTY() float Fed = 0; // seconds that dried meat still holds the hunger back
	UPROPERTY() int32 Mode = 0; // chosen with a new game: 0 as it was meant, 1 calm, 2 hard, 3 creative
	bool Ample() const {return Mode==3;} // the creative game: every era is open, the pack is never empty and nothing hurts (GenesisStory.cpp, Provide)
	bool bRests=false; // with two: whoever has not touched a key for five minutes sits, and neither hunger nor cold goes on
	bool bAway=false;  // nobody is at the game just now, or has only just come back: nothing takes hold of him, and nothing hunts him (FGXNeeds)
	float Need() const {return Mode==1||Ample()||bRests||bAway?0.f:Mode==2?1.5f:1.f;} // how fast hunger and cold take hold
	float Pain() const {return Mode==1?.6f:Mode==2?1.5f:1.f;} // how much a blow or a fall takes
	UPROPERTY() float Food = 100;
	UPROPERTY() float Warmth = 100; // 0 to 100: snow, the high ground and wet clothes at night take it, a fire gives it back (GenesisCold.cpp)
	UPROPERTY() TArray<uint8> Walked; // the paper map: a bit for each 16 m of the island that has been seen from near (GenesisMap.cpp)
	UPROPERTY() TArray<FVector> Pins; // and the player's own marks on it
	UPROPERTY() TArray<FVector> Shots; // where the camera drone took a picture; Z is the way it looked
	UPROPERTY() TArray<FName> Notes; // which pages of the two friends have been read, and last_call once it was heard (GenesisNotes.cpp)
	UPROPERTY() FVector FirstCut = FVector::ZeroVector; // the first tree that was felled
	UPROPERTY() FVector SaplingAt = FVector::ZeroVector; // the young one planted beside its stump, and when (GenesisAfter.cpp)
	UPROPERTY() float SaplingTime = 0;
	UPROPERTY() int32 Counted = 0; // deer of the last morning that was counted, and that day
	UPROPERTY() int32 CountDay = -1;
	UPROPERTY() float JobAt = 0; // when the end had been seen
	UPROPERTY() int32 Nights = 0; // without a break in the core's grid; the one that is on, and whether it is spoilt
	UPROPERTY() int32 NightOn = -1;
	UPROPERTY() bool NightBad = false;
	UPROPERTY() float ShipAt = 0; // when the ship was first heard on the receiver
	UPROPERTY() float HouseAt = -1; // when his house stood (or by the older rule a house of parts, or three traps); -1: not yet
	UPROPERTY() float SearchAt = -1; // when the search for the two friends began: the first morning after that (GenesisNotes.cpp)
	UPROPERTY() FVector CampNote = FVector::ZeroVector; // where Nigar left hers by the player's fire; zero: she has not come yet
	UPROPERTY() int32 LastFire = 0; // the fire the player sat by last
	UPROPERTY() FName Boat; // the raft or the boat on the water, where it lies and which way it looks (GenesisSea.cpp)
	UPROPERTY() FVector BoatAt = FVector::ZeroVector;
	UPROPERTY() float BoatYaw = 0;
	UPROPERTY() int32 HomeBed = 0; // the bed slept in last
	UPROPERTY() FVector SavedAt = FVector::ZeroVector; // where the player saved last, and comes back to after dying (GenesisDeath.cpp)
	UPROPERTY() FRotator SavedView = FRotator::ZeroRotator;
	UPROPERTY() float SavedTime = 0;
	UPROPERTY() bool Down = false; // the game was left on the screen that dying brings
	UPROPERTY() float Strong = 0; // seconds a hot meal still carries the player: quicker blows, wounds that close twice as fast
	UPROPERTY() float Air = 60; // the valley's, 15 to 100: smoke brings it down, it comes back by itself. It is seen and heard, and slows nothing
	UPROPERTY() int32 AirSaid = 0; // which of the two lines about it have been said; 4: that GENESIS cannot stop the smoke without the lights going out
	UPROPERTY() FString Chess; // the game against the robot in the cellar, move by move, and how often who has won (GenesisChess.cpp)
	UPROPERTY() FString Domino; // the same of the domino table (GenesisDomino.cpp)
	UPROPERTY() FString Cards; // his patience and his game of Durak, move by move, and what was won (GenesisCards.cpp)
	UPROPERTY() FString Parlour; // the lamps and candles he has seen to in his house, what he has had of its stores today, his best darts (GenesisHome.cpp)
	UPROPERTY() bool Taught = false; // the board in his house keeps what he has learned (GenesisLearn.h); false: a save from before it
	UPROPERTY() FName LearnPin; // the topic he has set himself as the next goal
	float AirRate = 0; // what it gains a minute now
	UPROPERTY() TArray<FGXPerson> Guests; // friends who have played in this world (GenesisCoop.cpp)
	FGXPerson Person() const;
	void Be(const FGXPerson& P);
	UPROPERTY() int32 Path = 0; // how GENESIS was woken: 1 it leads the machines, 2 it obeys the hand
	UPROPERTY() TArray<int32> Gifts; // at each of GiftEra: 0 not chosen yet, 1 or 2 which of the two was taken
	UPROPERTY() int32 Heard = 0; // how many of the radio messages have been played (GenesisStory.cpp)
	UPROPERTY() TArray<int32> OrderDone; // after the end: orders filled on each of the three lines,
	UPROPERTY() TArray<int32> OrderFrom; // and what had been made of the thing when the open one began
	TMap<FName,FIntPoint> Flow; // made and used by machines since the statistics last looked
	UPROPERTY(Transient) TObjectPtr<UGenesisCatalog> Catalog;
	TMap<FName,int32> Lookup;
	TMap<FName,TArray<int32>> Makes; // machine: the entries it can make, in catalogue order
	TMap<int32,int32> Index;
	TArray<TArray<int32>> Routes;
	TArray<int32> Machines;
	struct FGrid {float Supply=0, Firm=0, Demand=0, Most=0, Stored=0, Room=0; int32 Cells=0; bool Tripped=false; int32 Makers=0;}; // Supply is what the generators can give, Firm what of it does not hang on the wind, Demand what is asked for now, Most what it would be with everything at work, Makers how many generators there are, running or not
	static constexpr float RunsOut = 3; // seconds a machine still draws power after its last piece of work: else the numbers would jump with every plate
	bool Works(const FGXUnit& U) const; // has it anything to do
	TArray<FGrid> Grids;
	const FGenesisDef* Def(FName Key) const;
	void Connect();
	bool Accepts(const FGXUnit& U,FName K) const;
	void Simulate(float Step);
	void Fly(FGXLink& L,float Step);
	void Pour(FGXLink& L,float Step);
	static bool Smoky(FName K) {return K=="CoalGen"||K=="FuelGen"||K=="Refinery";}
	static constexpr float FilterSeconds=300;
	float Fume(FGXUnit& U,float Work);
	static constexpr float ReinFrom=25, ReinBack=35; // the air at which a free GENESIS begins to stop smoking machines, and at which it gives them back
	void Rein(float Step);
	float ReinFor=60; int32 JustHeld=0; bool Helpless=false; // seconds since it stopped one; which one, until it has been said; it would have to put the lights out
	double Head(const FGXUnit& U,bool Lift) const; // how high the liquid in it stands; Lift: how high it can push
	static float Volume(const FGXLink& L) {return FMath::Max(4.f,L.Length/50);}
	int32 Age() const {return Ample()||Milestones.Contains("Genesis")?LastEra+1:Era;} // what may be built: after the end there is one shelf more
	static constexpr int32 LastEra=8;
	static constexpr int32 GiftEra[4]={2,4,6,8}; // copper, industry, oil, artificial intelligence
	int32 Gift(int32 I) const {return Gifts.IsValidIndex(I)?Gifts[I]:0;}
	int32 OpenGift() const {if (Ample()) return -1;for (int32 I=0;I<4;I++) if (Era>=GiftEra[I]&&!Gift(I)) return I;return -1;} // the one that waits for an answer
	static constexpr int32 SignalFrom[8]={2,5,6,7,4,5,6,8}; // the era from which each of the crew's places is heard
	bool Signals(int32 Place) const {return Place<8&&Era>=SignalFrom[Place];}
	static constexpr float BeltGap=110; // cm between two things on a belt
	static constexpr int32 ChestRoom=400;
	static bool Crate(FName K) {return K=="Chest"||K=="Container";} // holds things and draws no power
	static int32 Capacity(FName K) {return K=="Container"?1600:ChestRoom;} // of anything that is a Store
	static bool IsBelt(FName K) {return K=="Belt"||K=="Belt2"||K=="Belt3";}
	static bool Relay(FName K) {return K=="Splitter"||K=="Merger"||K=="Sorter"||K=="Booster";}
	static bool Valve(FName K) {return K=="Tank"||K=="Booster";} // liquids stand in it or pass through
	static bool Store(FName K) {return Crate(K)||K=="DronePort"||K=="CableTower"||K=="TruckStop";} // a TruckStop that is Open is where a truck is emptied // it holds anything and gives anything back
	static bool Loose(FName K) {return K=="BeltEnd";} // the open end of a belt on its post: another goes on from there, and the two are one
	const FGXUnit* Past(const FGXUnit& U) const; // what is at the other end of the belt that ends in the open at U; any other U itself
	static bool Laid(FName K) {return K=="Pipe"||IsBelt(K);} // between gates; a wire and a drone's way are not
	static bool Flies(FName K) {return K=="Air"||K=="Ropeway";} // goes there and back over the ground: a drone, or the cabin of a cable way
	static float FlySpeed(FName K) {return K=="Air"?DroneSpeed:600.f;}
	static constexpr int32 TruckRoom=200;
	static constexpr float TruckPace=750;
	void Haul(FGXTruck& T,float Step);
	static int32 FlyLoad(FName K) {return K=="Air"?DroneLoad:200;}
	static constexpr float DroneSpeed=2000, TrapSeconds=240, FishSeconds=200, CookSeconds=20, SmeltSeconds=8;
	static constexpr float CharSeconds=180,CharNext=10; // so long after the last piece is done the first one burns, and then one after the other
	static constexpr int32 CookMost=20; // pieces over a campfire
	static constexpr int32 SmeltMost=10; // pieces a kiln holds
	static constexpr int32 DroneLoad=100,TankRoom=400,BurnerRoom=20; // logs in the wood generator, or as much of anything else that burns
	static constexpr float PipeMost=10; // units a second through a short full pipe
	static float Speed(const FGXLink& L); // cm a second of a belt, by its mark
	static float PerMinute(const FGXLink& L) {return 60*Speed(L)/BeltGap;}
	float Wind() const {return .85f+.1f*FMath::Cos(Time/97)+.05f*FMath::Cos(Time/41);} // .7 to 1 of what a turbine can give
	float Boost() const {int32 N=0;for (int32 D:OrderDone) N+=D;return 1+.05f*FMath::Min(N,10)+(Path==1?.25f:0);} // every order filled makes all machines a little faster
	float Thrift() const {return PowerX*(Path==2?.7f:1)*(Gift(2)==1?.85f:1);} // what machines draw: less when the hand leads
	float Pace(const FGXUnit& U) const {return U.Rate()*Boost()*((U.Kind=="Miner"&&Gift(1)==1)||(U.Kind=="Assembler"&&Gift(3)==1)?1.2f:1);}
	float Sun() const {const float H=FMath::Fmod(8+Time/180,24.f);return H<6||H>18?0:FMath::Min(1.f,1.7f*FMath::Sin(UE_PI*(H-6)/12));} // of what a solar panel can give: nothing at night, all of it from half past eight to half past three
	float Gale(const FGXUnit& U) const {return Wind()*U.Calm*(Gift(1)==2?1.25f:1);} // what of its power a turbine gives now
	static TArray<FWWStack> MarkCost(int32 Mark,bool Light=false); // Light: the third mark with titanium in it takes half the motors and circuits
	static int32 Packs(FName K) {return K=="BatteryH"?1:K=="Battery"?3:K=="BatteryS"?9:0;} // a battery, by how many of the small house ones it is worth
	static constexpr float DrySeconds=60;
	static constexpr float BatterySize=6000, BatteryRate=50/3.f; // of the smallest: kW seconds held, and kW given or taken at most
	static int32 Sockets(FName K) {return K=="Pole"||K=="Socket"||K=="OldBox"?4:K=="Tower"?8:2;} // how many wires a thing takes: a machine passes the power on to the next one
	int32 Wires(int32 Id) const {int32 N=0;for(const auto& L:Links)N+=L.Kind=="Wire"&&(L.From==Id||L.To==Id);return N;}
	static bool Grid(FName K) {return K=="Pole"||K=="OldBox"||K=="Tower"||K=="Socket"||K=="Switch"||Packs(K)>0;} // carries power, makes and uses none
	void Did(FName K,int32 N=1) {WWStacks::Add(Made,K,N);}
	void Migrate(); // a save from before the eras is put in the era it had reached
	const FGenesisDef* Recipe(const FGXUnit& U) const;
	const FGenesisDef* Smelts(const FGXUnit& U) const; // what a kiln makes now of what lies in it; nullptr: it has no ore, or nothing that burns under it (GenesisFuel.cpp)
	bool Starved(const FGXUnit& U) const; // the ore is there, the fuel is not
	void TendKiln(FGXUnit& U,float Step);
	int32 InKiln(const FGXUnit& U) const; // how many pieces its ore and its fuel are enough for
	// The cost of a thing from the kiln names its ore first and its fuel last. What melts over a log melts over anything that burns; what names coal wants coal.
	static bool Fires(const FGenesisDef& D,FName Fuel);
	static float KilnNeeds(const FGenesisDef& D); // seconds of fuel for one piece
	static bool Burnt(const FGXUnit& From,const FGXUnit& To,FName K); // a belt between them may bring it into the fire of the second
	// The two drawings that are earned after the end; a world whose GENESIS was woken before that was so has them.
	bool Kept(FName K) const {return !Ample()&&((K=="Seed"&&!Milestones.Contains("Capsule")&&Milestones.Contains("AfterStory"))||(K=="Fusion"&&!Milestones.Contains("Reactor")&&Milestones.Contains("AfterStory")));}
	bool Knows(const FGenesisDef& D) const {return D.Era<=Age()&&(!D.Page||Ample()||Found.Contains(D.Page-1))&&!Kept(D.Item);}
	FName Product(const FGXUnit& U) const; // what comes out of it; none for a chest, a splitter or a generator
	bool Full(const FGXUnit& U,FName K) const; // no room for one more K
	const FGenesisDef* Learns(const FGXUnit& U,FName K) const; // the known recipe that uses K which an idle machine would take up
	bool Adopt(FGXUnit& U,FName K); // and it does
	bool Gives(const FGXUnit& U,bool Pipe) const; // has it a door a belt (or a pipe) can leave by,
	bool Takes(const FGXUnit& U,bool Pipe) const; // or come in by?
	bool Sends(const FGXUnit& A,const FGXUnit& B,bool Pipe) const; // would a belt or a pipe from A to B carry anything?
	static bool Moves(const FGXLink& L); // a belt: is there anything on it that can still move on, or is it empty? Its rubber stands when all of it queues
	void Mend(); // belts of older saves that were laid from a chest to a miner, and so ran the wrong way
	static bool Liquid(FName K) {return K=="Water"||K=="Oil"||K=="Fuel";}
	static bool Lights(FName K) {return K=="Torch"||K=="ClayLamp";} // burns without current and is fed by hand (GenesisTorch.cpp). Its Fuel is in seconds, Open: put out
	static constexpr float LightMost=2400,LightFirst=1200; // forty minutes at most, the length of a night; a new one burns for twenty
	static float LightSeconds(FName K) {return K=="Wood"||K=="Burnt"?1200.f:K=="Meat"?1800.f:K=="Fish"||K=="FishBurnt"?900.f:600.f;}
	static float BurnSeconds(FName K); // one piece of it on a campfire, 0: it does not burn. All fuel is in one table: FuelRules.h
	static float Burning(const FGXUnit& U); // how long a campfire burns on with what lies in it
	bool Validate();
	int32 Lost=0; // how many things and lines the last Validate left out because they made no sense. Not saved
	int32 Older=0; // so many minutes of play lay in a newer file that was passed over because it is damaged (OpenSave). Not saved
	TArray<FString> LeftOut; // which, for the diary
	void Test();
	// The parts of it
	void TestTorn();
	void TestKiln(UGenesisSave* Sim);
	void TestSorter();
	void TestFood();
	void TestDry();
	void TestWays();
	void TestParts();
	void TestWater();
	void TestAir();
	void TestGifts();
	void TestRest();
	void TestPlants();
	void TestBattery();
	void TestEras();
	void TestBelts();
};

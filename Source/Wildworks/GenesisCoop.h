#pragma once
#include "CoreMinimal.h"
#include "GenesisWorld.h"
#include "WWWire.h"

class UGenesisSession;

// Two players in one world. Each PC runs its own game on the same island; the host's save is the world, and what one of the two changes is told to
// the other as news. Nothing in the rest of the game has to know: ten times a second the save is held against a copy of how it stood at the last word,
// and what differs is what the player on this side has done. The machines run on both sides alike, and the host's truth sets the guest's right.

/** The parts of the save that belong to both, as they stood when the other side last heard of them. */
struct FGXWorld
{
	TArray<FGXUnit> Units,Drops;
	TArray<FGXLink> Links;
	TArray<FGXTruck> Trucks;
	TArray<FVector> Cut,CutWhere,Pruned;
	TArray<float> CutAt;
	TArray<FGXWound> Wounds;
	TArray<int32> Collected,Found,Loose;
	TArray<FName> Milestones,Marks;
	TArray<FWWStack> Made,Core;
	TArray<FGXSite> Sites;
	TArray<uint8> Walked;
	// The story: small enough to be told whole.
	struct FTale
	{
		int32 Path=0;
		bool Recording=false;
		TArray<int32> Gifts;
		FVector CampNote=FVector::ZeroVector,BoatAt=FVector::ZeroVector;
		FName Boat;
		float BoatYaw=0,HouseAt=-1,SearchAt=-1;
		FString Chess,Domino;
		bool operator==(const FTale& B) const
		{
			return Path==B.Path&&Recording==B.Recording&&Gifts==B.Gifts&&CampNote==B.CampNote&&Boat==B.Boat&&HouseAt==B.HouseAt&&SearchAt==B.SearchAt&&Chess==B.Chess&&Domino==B.Domino
				&&FVector::DistSquared2D(BoatAt,B.BoatAt)<25&&FMath::Abs(BoatYaw-B.BoatYaw)<1; // the waves lift it on each PC by themselves
		}
	} Tale;
	void Take(const UGenesisSave& S);
	static FTale TaleOf(const UGenesisSave& S);
	static TArray<FName> MarksOf(const UGenesisSave& S); // of what has been seen, only what an era waits for
};

/** What one side has done since the last word. How many of a thing there are is told as a difference: two hands in one chest do not undo each other. */
struct FGXNews
{
	enum EKind : uint8 {Recipe=1,Open=2,Trip=4,Better=8,Burns=16,Filter=32,Leaves=64};
	struct FUnit {int32 Id=0; uint8 What=0; TArray<FWWStack> In,Out; FGXUnit Is;}; // Is: only what What says is to be looked at
	struct FFelled {FVector At,Where; float When=0;};
	int32 Number=0; // counted by the one who tells
	TArray<FGXUnit> Built,Dropped;
	TArray<int32> Gone,Lifted;
	TArray<FUnit> Units;
	TArray<FGXLink> Laid,Cut;
	struct FRig {int32 I=0; bool bWay=false; FGXTruck Is;}; // the way it knows is long: told only when it has changed
	bool bTrucks=false,bTale=false; // bTrucks: the whole list, one has come or gone
	TArray<FGXTruck> Trucks;
	TArray<FRig> Rigs;
	TArray<FFelled> Felled;
	TArray<FVector> Grown,Pruned;
	TArray<FGXWound> Wounds;
	TArray<int32> Collected,Back,Found,Loose,LaidBack; // Loose: branches and stones of the map itself
	TArray<FName> Milestones,Marks;
	struct FGiven {int32 Id=0; TArray<FWWStack> More;};
	TArray<FGXSite> Planned;
	TArray<int32> Unplanned; // given up, or built: then it is in Built under the same number
	TArray<FGiven> Given;
	TArray<FWWStack> Made,Core;
	TArray<TPair<int32,uint8>> Walked;
	FGXWorld::FTale Tale;

	static FGXNews Between(const FGXWorld& Was,const UGenesisSave& S);
	bool Empty() const;
	void Talk(FArchive& Ar);
};

/** How the machines and belts stand on the host's side, a handful at a time. */
struct FGXTruth
{
	int32 Heard=0; // the last news of the guest that is in it
	float Time=0,Air=100;
	TArray<FWWStack> Auto;
	TArray<FGXUnit> Units;
	TArray<FGXLink> Links;
	TArray<FGXTruck> Trucks;
	bool bSums=false; // Auto, Trucks, the era and the orders are in it
	int32 Era=0;
	TArray<float> EraAt;
	TArray<int32> OrderDone,OrderFrom;
	void Talk(FArchive& Ar);
};

FArchive& operator<<(FArchive& Ar,FWWStack& T);
FArchive& operator<<(FArchive& Ar,FGXUnit& U);
FArchive& operator<<(FArchive& Ar,FGXLink& L);
FArchive& operator<<(FArchive& Ar,FGXTruck& T);
FArchive& operator<<(FArchive& Ar,FGXWound& W);
FArchive& operator<<(FArchive& Ar,FGXPerson& P);

/** How the other one stands, twenty times a second. */
struct FGXStand
{
	enum EBit : uint16 {Duck=1,Swim=2,Air=4,Lamp=8,Lies=16,Busy=32,Hurt=64,Drives=128,Under=256,Climbs=512}; // Lies: dead or asleep; Hurt: down, and to be helped up; Under: swims below the surface; Climbs: up a bank by the hands
	FVector At=FVector::ZeroVector,Go=FVector::ZeroVector; // the feet, and how fast they go
	float Yaw=0,Pitch=0;
	uint16 Bits=0;
	FName Held,Doing; // what is in the hand, and what the hands are at
	float Done=0,Long=0; // seconds since that began, and how many it takes
	void Talk(FArchive& Ar);
};

/** The line to the friend, and who says what on it. There is one for the whole run of the game: it goes on while a map is loaded. */
class FGXCoop
{
public:
	enum class ERole : uint8 {Alone,Host,Guest};
	enum class EStage : uint8 {Idle,Calling,Asking,Loading,In}; // Idle on the host's side: open, and nobody has come yet
	static FGXCoop& Get();

	TWeakObjectPtr<UGenesisSession> Here; // the game that is up now
	ERole Role=ERole::Alone;
	EStage Stage=EStage::Idle;
	FString Friend; // the name of the other one, as it is shown: "Ali#4821"
	FString FriendId; // and as the switchboard knows it: "Ali-4821"
	FString Called; // where the guest has called: that friend's name, a code, or an address in the same house
	static constexpr int32 Speech=8; // goes up when the words change
	int32 Jacket=0; // and the colour of what they wear
	FGXStand They;
	double TheyAt=0; // when that was heard
	TArray<uint8> World; // the host's world, for the guest whose map is being loaded

	bool Two() const {return Stage==EStage::In;} // the friend is in the world
	bool Guest() const {return Role==ERole::Guest;}
	bool Open() const {return Role==ERole::Host;}
	bool Asks() const {return Open()&&Stage==EStage::Asking&&!bAdmitted;} // somebody stands at the door
	/** The friend has come into the host's room and waits there: only the host starts the game. The same on both sides. */
	bool InRoom() const {return Stage==EStage::Asking&&bAdmitted;}
	bool Knocks() const {return Asks()&&AsksFor()>0;} // 1 and 2 answer it without the menu
	void Party(const uint8* Data,int32 Size); // a word of the lobby or the table for the other one (GenesisParty.h)
	void Named(const FString& Name);
	bool bStarting=false; // the host has said go: the friend gets the world as soon as it stands here
	float TheyLoad=-1; // how far the other one's loading picture is, 0 to 1; -1: they load nothing
	void Begin();
	void DevRoom(); // dev: -gxcooproom, a room opened from the title screen, its game started by itself
	float AsksFor() const; // seconds left to answer
	bool Fresh() const {return Two()&&FPlatformTime::Seconds()-Since<25;} // just come together
	bool TheirNight() const {return bTheirNight;}
	/** The player has lain down. True when the night is to pass now, here. */
	bool Night();
	void Switch(); // opens a room, on the title screen or in a world, or closes it
	void Call(const FString& Where); // an address, a code or a friend's name
	void Answer(bool bYes); // to who knocks: into the room, or not. To who is in it: the game begins, or they go
	void Leave(const FString& Why=FString()); // ends it, on either side
	void Closing(const UGenesisSession* G); // that game is going down
	void Watch(); // from now on, once a frame
	FString Says() const; // how it stands, in a line for the menus
	FString Address() const;
	/** Before the machines take their step: what the player here has done since the last one goes out. */
	void Gather();
	/** And after it: what the machines did is no news, the friend's do the same. */
	void Settle();
	void Blow(FVector Tree,FVector At,FVector From);
	void Claim(class AWWAnimal& A); // the friend's PC led it, now this one does
	bool Kill(class AWWAnimal& A,int32 Meat,int32 Hide); // is what it gives mine at once? A guest hears that from the host, so that nobody gets it twice
	/** A choice for good is made when both have picked the same. True when it is to be done now, here; what the friend picked comes in as Pick. */
	bool Agree(FName What,int32 Way);
	void Point(FVector At); // "there": both see it for twenty seconds
	FVector Marked[2]={FVector::ZeroVector,FVector::ZeroVector}; // ours, theirs
	double MarkedAt[2]={-99,-99};
	void Raise(); // helps the friend up
	void Break(bool bOn); // the world stands still for both, or goes on
	bool bBreak=false;
	FString BreakBy;
	void Write(); // a line of text to the friend, for those without a microphone
	void Me(); // the guest's person, for the host's save
	int32 Mine=0; // the last news told
	TMap<int32,int32> Touched; // by the guest: the unit, and the news it was in
	TMap<int32,TArray<FWWStack>> Buried; // by the host: what has been taken down or up here, and what came back for it

private:
	friend class FGXParty;
	enum class EWord : uint8 {Hello,No,World,Ready,News,Truth,Stand,Blow,Me,Owe,Night,Bye,Voice,Line,Beasts,Lead,Raise,Break,Pick,Point,Kill,Room,Party};
	TSharedPtr<FWWWire> Wire,Door; // Door: where the host listens, while the friend is on the line of our own switchboard
	FGXWorld Shadow;
	FString Key,Told; // who they are to the save; the last thing there was to say
	double Since=0,Shut=0; // when this stage began; when a refused caller is hung up on
	float HerdIn=0,GiveIn=0;
	int32 Tags=0;
	TSet<int32> Paid; // beasts whose meat has been given, by the host's book
	float StandIn=0,TruthIn=0,SumsIn=0,MeIn=0;
	int32 Heard=0,UnitAt=0,LinkAt=0;
	bool bFar=false,bMeStale=false,bMyNight=false,bTheirNight=false,bWatching=false;

	bool Tick(float Dt);
	void Tell(EWord Word,TFunctionRef<void(FArchive&)> Fill);
	void Hear(TArray<uint8>& Message);
	void HearDoor(EWord Word,FArchive& Ar,UGenesisSession* G);
	void HearWorld(EWord Word,FArchive& Ar,UGenesisSession* G);
	void HearFriend(EWord Word,FArchive& Ar,UGenesisSession* G);
	void Refuse(int32 Why);
	void Admit();
	void Hand(UGenesisSession& G); // the world goes over the line
	void SayRoom(); // who we are, and how far our loading is
	bool bAdmitted=false,bEntered=false; // bEntered: in the lobby by the switchboard's room, not on a line of our own
	double TickAt=0,Grace=0,RoomAt=0,NoteAt=0; // Grace: a map was being loaded here, and what came meanwhile has yet to be read
	int64 Sent=0,Got=0; // bytes, for the diary
	void Truth(UGenesisSession& G,bool bSums);
	void Herd(UGenesisSession& G,float Dt); // the beasts each side leads
	void Talk(); // the microphone and the key that opens it
	void Hang(); // lets go of the line, not of the door
	void Keep(bool bHere); // by the guest: whose world this is, to come back to it after a broken line or a crash. False: goodbye was said
	void Together(float Dt); // by the host: how long, and when last, the friend has been in this world
	double KeptAt=0;
	void Go(EStage To);
	void Stop(bool bOn);
	FName MyPick,TheirPick;
	int32 MyWay=0,TheirWay=0;
	TArray<int32> Away; // what the world has gained since this friend was last in it: eras, goals, places
	bool bAgreed=false,bFirst=false; // bFirst: the friend has never been in this world
};

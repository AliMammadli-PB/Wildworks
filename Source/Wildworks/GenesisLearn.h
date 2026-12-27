// The learning board in the player's house: topics that are learned by handing things in, and the great step from one age to the next. The topics stand in
// GenesisLearn.cpp, how they were weighed in docs/LEARNING.md, and Tools/learn_check.py walks through them with the catalog.
// A part of the session with a class of its own, as the tables in the cellar are (GenesisTables.h). What is learned are names among the milestones
// ("learn.Belt"), what has been handed in lies in Core ("learn.Belt/Plank"): both are shared with a friend already.
#pragma once
#include "GenesisSession.h"

struct FGXWare;

class FGXLearn
{
	UGenesisSession& Home;
	TObjectPtr<AWWCharacter>& C; // the session's own two, by the names they have there
	TObjectPtr<UGenesisSave>& S;
public:
	using FGoal=UGenesisSession::FGXGoal;
	struct FTopic
	{
		FName Id,Mark;           // "Belt"; "learn.Belt", the milestone
		int32 Era=0,Next=0;      // the age it is learned in; a great step: the age it leads to
		TArray<FName> First;     // what is learned before it
		TArray<FWWStack> Hand;   // what is handed in
		TArray<FName> Lies;      // where that is counted
		TArray<FName> Opens;     // what may be built with it
		TArray<FName> Finds;     // the beds it makes known
		FWWStack Deed;           // what has to be done as well, or none
		bool bAuto=false;        // by machines
		const TCHAR *Az=nullptr,*En=nullptr,*Turk=nullptr,*SaysAz=nullptr,*SaysEn=nullptr,*SaysTurk=nullptr;
		FGoal Goal={};           // it, where the goal of the moment stands
	};
	explicit FGXLearn(UGenesisSession& Whose):Home(Whose),C(Whose.C),S(Whose.S) {}
	static const TArray<FTopic>& Topics();
	static const FTopic* Of(FName Id);
	static const FTopic* Opener(FName Kind); // the one topic that opens it; none: it is always open
	static const FTopic* Finder(FName Item); // the one topic that makes its bed known; none: it is always known
	static const FTopic* Step(int32 Era);    // the great one of that age; none in the first and in the last

	void Begin();                 // a save from before the board: what he has, has made or has behind him is learned
	void Pass(int32 Era);         // all of an age at once: for a game that begins later, and for the tests
	bool Stands() const;          // his house stands, or has
	bool Learned(const FTopic& T) const;
	bool Open(const FTopic& T) const; // it can be learned now
	bool MayBuild(FName Kind) const;
	bool Finds(FName Item) const; // the ring and the compass show where it lies
	bool AgeDone() const;         // the goals of the age and its great step

	// The goal of the moment
	const FGoal* Own() const;     // the first of the age's goals that is not met
	const FGoal* Leads(const FGoal* Its) const; // that, or what has to be learned for it, or what he has pinned
	bool Owns(const FGoal& G) const;
	int32 Reached(const FGoal& G) const;
	TArray<UGenesisSession::FGXNeed> Needs(const FGoal& G) const;
	FString Called(FName Item) const; // the name of a topic, or the name as it is
	FString Titled(const FGoal& G) const; // as it stands large in the corner
	FName Pic(FName Item) const;
	bool Shows(const FGoal* G,FVector& At) const; // the way to the board is shown, once all of it is at hand

	// The board on the wall and its page
	bool bOpen=false;
	void Dress(const FGXUnit& U,FGXVisual& V);
	bool Blocks(const FGXUnit& U,const FBox& Takes) const; // nothing is set down before it
	FString Says(const FGXUnit& U) const; // the line under the crosshair; empty: he does not look at it
	void Use(const FGXUnit& U);
	void Close();
	void Tick(float Dt);
	bool Key(int32 Key);          // true: it was meant for the board
	void Pick(int32 N);           // the number keys: one of the things alone
	void Click(float X,float Y);
	void Draw(AWWHUD& H);
#if !UE_BUILD_SHIPPING
	int32 Test();                 // how much went wrong
#endif
private:
	struct FSet {int32 Unit;TWeakObjectPtr<UStaticMeshComponent> Root;};
	TArray<FSet> Sets;
	const FSet* SetOf(int32 Unit) const;
	FTransform Place(const FGXUnit& U) const;
	bool There(const FTopic& T) const; // the catalog has something of what it opens
	bool HandedIn(const FTopic& T) const;
	int32 Given(const FTopic& T,int32 I) const;
	int32 Done(const FTopic& T) const;  // of its deed
	const FTopic* Pinned() const;
	const FTopic* Before(const FTopic& T) const; // what has to be learned before it, and is not; for a great step all of its age
	const FTopic& Leading(const FTopic& T) const; // the first that is missing on the way to it
	TArray<const FTopic*> Shown(int32 Era) const;
	void Give(const FTopic& T,int32 Which=-1);
	void Settle();
	void Pin(const FTopic& T);
	void Turn(int32 Era);
	void Do(int32 Which);         // a button, a card, a row
	FString Tip1(const FTopic& T) const; // why it cannot be learned yet
	void DrawHand(FGXWare& Ware,const FTopic& T,float X,float Y,float Wide,float High,int32 Id);
	bool Over(double X,double Y,double Wide,double High,int32 Id,bool bCan=true);
	int32 Age1=1,Row1=0,Last=0;   // the age that is shown, the card that is chosen (after the topics: the great step), the topic in the middle
	int32 AgeWas=-1;
	TArray<TPair<FBox2D,int32>> Spots; // what can be clicked, from the last picture
	FVector2D Mouse=FVector2D(-1,-1);
	int32 On=0,OnWas=0;
	FString Hint;
	TSet<FName> Told;             // what is learned and has been said
	bool bRead=false;
	float Clock=0,Flash=0;
	FName FlashOf;
	FVector From=FVector::ZeroVector; // where he stood when he opened it
};

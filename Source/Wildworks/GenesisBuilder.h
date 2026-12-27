// What whoever builds sees and has at hand: the list that B opens, the things put on the keys 1 to 9 and the belt that shows them, what a plan that waits
// still needs, and when the word for taking down is said. A part of the session with a class of its own, like FGXTables. The code is in GenesisBuilder.cpp.
#pragma once
#include "GenesisSession.h"

class FGXBuilder
{
	UGenesisSession& Home;
	TObjectPtr<AWWCharacter>& C; // the session's own two, by the names they have there
	TObjectPtr<UGenesisSave>& S;
public:
	explicit FGXBuilder(UGenesisSession& Whose):Home(Whose),C(Whose.C),S(Whose.S) {}

	// ---- the list that B opens
	void DrawMenu(AWWHUD& H,float W,float K);
	void MenuClick(float X,float Y,float W);
	bool HouseOnly() const; // nothing else is open yet: the house has the whole window
	FString WhyShut(FName K=NAME_None) const; // what has to be done before it opens

	// ---- the keys 1 to 9. What stands on them is kept in the settings: it is the player's, not the world's, and a friend's guest has their own.
	static constexpr int32 Keys=9;
	FName PackHot; // what the pointer is on in the pack (DrawCraft)
	bool Number(int32 N); // the key was pressed: true if it was meant for one of these, or else it goes on to Option
	void PutNext();       // a pad has no numbers: what is pointed at goes on the first free one
	void Step(int32 Way); // nor in play: it goes from one to the next
	int32 Bound(FName K) const; // the number it stands on, or -1
	FString Digit(int32 N) const; // the key of a machine's own use of that number, as long as the number itself has not gone to something else
	void DrawBelt(AWWHUD& H,float W,float K,float Foot); // tools and what stands on the numbers, over his health

	// ---- what the plan still needs, at the foot of the screen: large beside it, one line while he gathers
	void DrawPlan(AWWHUD& H,float W,float K);

	// ---- "X   Take down" is said the first few times and where it is the matter at hand, not at every wall
	bool SaysUndo(int64 Of); // Of: what is looked at
	FString Worded(const FString& Line); // the line under the crosshair without it
#if !UE_BUILD_SHIPPING
	void Test(); // a part of PlotTest
#endif
private:
	FName On(int32 N) const;
	bool Opens(FName K) const; // it can come to hand now, as far as this world has got
	static bool Handy(FName K) {return K=="Axe"||K=="Pick"||K=="Lantern"||UGenesisSession::MealOf(K)!=nullptr;}
	FName Pointed() const;
	void Put(int32 N,FName K);
	void Take(FName K);
	void DrawHouse(AWWHUD& H,float W,float K);
	int32 PlanAt(bool& bNear,double& Off);
	int32 Last=-1;    // the one Step came to
	int32 NearId=0;   // the plan that is shown large
	int64 LookAt=0;double LookFrom=0;bool bLookSays=false,bLookTold=false;
};

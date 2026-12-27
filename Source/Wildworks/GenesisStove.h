// The player's hand at a fire: the row of fuels in the window of the kiln (what burns, for how long, how much of it there is), what goes on by itself with the
// quick key at a campfire or a wood generator, what only goes on when he says so, and the words for what does not burn.
// What burns and for how long is in FuelRules.h. A part of the session with a class of its own, held the way FGXTables is.
#pragma once
#include "GenesisSession.h"

struct FGXWare;
struct FChestLay;
class FGXStove
{
	UGenesisSession& Home;
	TObjectPtr<AWWCharacter>& C; // the session's own two, by the names they have there
	TObjectPtr<UGenesisSave>& S;
public:
	static constexpr int32 First = 10; // the number of the first fuel among the places of the window (FChestLay::Hit)
	explicit FGXStove(UGenesisSession& Whose) : Home(Whose), C(Whose.C), S(Whose.S) {}
	// ---- in the window of the kiln
	TArray<FName> Row(const FGXUnit& U) const;       // the fuels that are shown: what is known by now, lies in the fire or in his pack. None but in a kiln
	int32 Count(const FGXUnit& U) const { return Row(U).Num(); }
	int32 Fit(const FGXUnit& U, FName K) const;      // how many more of it go in: as much is taken as ten pieces of what is melted want
	float Heat(const FGXUnit& U, const FGenesisDef& D) const; // seconds of fuel in it that are of use for D, with what the piece in the fire has had already
	TArray<FWWStack> Lay(const FGenesisDef& D, float& Lack) const; // fuel for that many seconds out of what he has, and what still lacks then: logs, branches, leaves, fibre, coal; never what is dear
	TArray<FWWStack> Price(const FGenesisDef& D) const; // the cost of a thing, with other fuel in it where there is no log
	int32 Put(FGXUnit& U, FName K, int32 N);         // from the pack and the chests near by; below 0 back into the pack. How many went
	void Click(int32 I, bool bAll);                  // one of the I-th, or as many as go in
	void Wheel(int32 I, bool bIn);                   // one in, one out
	void Key(int32 I);                               // the number keys from 3 on
	void TakeBack();                                 // all that has not burnt yet
	float Lasts(const FGXUnit& U) const;             // seconds the kiln burns on with what lies in it, under the ore that lies there
	float Usable(const FGXUnit& U) const;            // seconds of fuel that lie in it and melt what is melted now: logs under sand do not count
	float Room(const FGXUnit& U) const;              // as much as it takes: enough for ten pieces
	FString Bill(const FGenesisDef& D) const;        // "2 iron ore + fuel"
	FString Tip(const FGXUnit& U, int32 I) const;
	void Draw(FGXWare& Ware, const FChestLay& P, const FGXUnit& U, int32 Hover) const; // the row
	void DrawFire(FGXWare& Ware, const FBox2D& B, const FGXUnit& U) const; // what lies in the fire, in the place where one piece of ore would lie
	// ---- at a fire without a window
	static bool Feeds(FName Kind) { return Kind == "Campfire" || Kind == "Burner" || Kind == "Bio"; }
	bool Ready(const FGXUnit& U) const;              // he carries something for its quick key
	int32 Quick(FGXUnit& U);                         // logs, branches, leaves, fibre: how many went
	FGXUnit* Near(FName K) const;                    // the fire within reach that would take it
	void Burn(FName K, int32 N);                     // chosen in the pack: that goes on, however dear it is
	// ---- in words
	void Tell(const FGXUnit& U) const;               // the quick key found nothing: what it needs, or how to burn what he does have
	FString Refuses(FName K) const;                  // why it does not burn, and what does
	static FString Secs(const UGenesisSession& Of, float T); // "0,8 s", "12 s", "2:30"
};

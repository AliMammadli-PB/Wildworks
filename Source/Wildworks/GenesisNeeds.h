// What his body needs while somebody plays him, and what becomes of his things when it fails.
// Nobody at the game (another window in front, or two minutes without a key): hunger and cold stand still and no beast comes near, while the
// machines, the fires and the hours go on. Hunger alone wears him down slowly, tells him so again and again, and lets him hang on for a while
// before it kills. Who falls at home or a few steps from where he wakes keeps his things; a bag that lies farther off is named and pointed to.
// A part of the session with a class of its own, held the way FGXTables is.
#pragma once
#include "GenesisSession.h"

class FGXNeeds
{
	UGenesisSession& Home;
	TObjectPtr<AWWCharacter>& C; // the session's own two, by the names they have there
	TObjectPtr<UGenesisSave>& S;
public:
	static constexpr float Rest=15;     // so much of his health hunger leaves him at first
	static constexpr float Bites=.25f;  // and takes so much of it a second
	static constexpr float Last=180;    // seconds he hangs on at Rest before it goes on
	static constexpr float Keeps=1000;  // a bag nearer than this to where he wakes needs no looking for
	explicit FGXNeeds(UGenesisSession& Whose):Home(Whose),C(Whose.C),S(Whose.S) {}
	void Tick(float Dt);                // before hunger, cold and the beasts are counted; sets S->bAway
	void Starve(float Dt);              // what an empty stomach does
	float Lasts() const;                // seconds until an empty stomach kills him
	// The things he fell with
	bool AtHome(const FVector& P) const;    // within the walls of his house, or a few steps from where he would wake
	bool Lost(const FGXUnit& D) const;      // a bag he fell with himself: not a friend's, nor a heap of what did not fit
	const FGXUnit* Bag() const;             // the last one that still lies somewhere
	int32 TakeBack();                       // out of the bags that lie where he wakes; how many things that were
	void Heaps();                           // an older save does not tell the two kinds of bag apart
	void Tell();                            // begins the notice of the bag, or says that nothing was lost
	void Draw(AWWHUD& H,float W,float K);   // that notice: no other message can take its place
	FString Way(const FVector& From,const FVector& To) const; // "340 m to the north-west"
	static int32 Count(const TArray<FWWStack>& Of);
	bool bKept=false;                       // his things stayed with him when he fell
private:
	bool Nobody(float Dt);
	void Warn(float Dt);
	float Behind=0,Still=0,Gone=0,Grace=0;  // seconds: the window has not been in front; he has done nothing; nobody has been there; left of the peace after coming back
	float Worn=0,Groan=0,Again=0,Shows=0;   // how long he has hung on; until the next groan, the next warning; left of the notice
	int32 Stage=0;                          // of hunger, as he was last told: 1 hungry, 2 very, 3 it takes his health, 4 near the end
	bool bLooked=false;
	void Test();
	friend class UGenesisSession;
};

// Dominoes as they are played in Azerbaijan: "101" and "Telefon" (to 365), one against one. The rules, where the tiles lie on the table, and a head that plays.
// Standard library only, so that Tools/domino/domino_test.cpp can play thousands of games without the engine. The rules and where they come from: docs/DOMINO.md.
#pragma once
#include <atomic>
#include <cstdint>
#include <string>
#include <vector>

namespace WWDomino
{
	constexpr int Tiles=28,Each=7,Arms=4;
	enum EKind : int {Hundred=0,Phone=1};
	inline constexpr int Goal[2]={101,365};
	inline constexpr int Least=13;     // 101: what a side writes first is at least this
	inline constexpr int Lone=10;      // 0-0 alone in the hand
	inline constexpr int Straight=35;  // Telefon: open ends of exactly this win the match
	inline constexpr int NoMore=300;   // Telefon: from here on what is left in the other's hand is not written
	// A tile is a number, 0 to 27: 0-0, 0-1, 1-1, 0-2 ...
	int Low(int T);
	int High(int T);
	int Tile(int A,int B);
	inline bool Twin(int T) {return Low(T)==High(T);}
	inline int Pips(int T) {return Low(T)+High(T);}
	int Pips(uint32_t Hand); // 0-0 alone counts Lone
	int Count(uint32_t Hand);

	struct FPut {int8_t Tile=-1,Arm=-1;bool None() const {return Tile<0;}};   // Arm: 0 left, 1 right; from the phone also 2 away from the player, 3 towards him
	struct FLaid {int8_t Tile=-1,Arm=-1,Outer=0,By=0;};                       // Arm -1: the first one; Outer: the number that looks outwards
	// One hand, from the dealing until somebody is out or nobody can go on. Plain data: the head copies it by the thousand.
	struct FRound
	{
		int Kind=Hundred,Turn=0,Must=-1;   // Must: the very first tile of a match
		uint32_t Held[2]={0,0};
		int8_t Market[Tiles];              // face down, each at its place; -1: taken
		int8_t Left=0,NLaid=0,Phone1=-1;   // so many are in the market; so many lie on the table; which of them is the phone
		FLaid Laid[Tiles];
		int8_t Tip[Arms]={-1,-1,-1,-1};    // the number each arm ends with; -1: no such arm
		int8_t Long[Arms]={0,0,0,0},TipTile[Arms]={-1,-1,-1,-1};
		uint8_t Lacks[2]={0,0};            // numbers this side is known not to have
		int8_t Last=0;                     // who laid the last one

		void Deal(int Kind1,uint64_t Seed,int Starter); // Starter -1: the first hand of a match, the tile decides
		int Stays() const {return Kind==Hundred?2:0;}    // 101: the last two of the market are never drawn
		int Sum() const;                                 // of the open ends; an open double counts whole
		bool Fits(int T,int Arm) const;
		int Legal(FPut* Out) const;                      // Out holds at least 28*4
		bool Can(int Who) const;
		bool MayDraw() const {return !Can(Turn)&&Left>Stays();}
		bool MustPass() const {return !Over()&&!Can(Turn)&&Left<=Stays();}
		void Put(FPut P);                                // points are the match's affair
		int Draw(int Slot);                              // which tile it was
		void Pass();
		bool Dead() const;                               // no tile outside the table fits any more: "fish"
		bool Over() const {return NLaid>0&&(!Held[0]||!Held[1]||Dead());}
	};
	struct FEnd {int Winner=-1,Gain=0,Pips1[2]={0,0};bool bFish=false,bTooFew=false,bNoMore=false;}; // Winner -1: equal
	// A match: hands are played until one side is there.
	struct FMatch
	{
		FRound Now;
		int Kind=Hundred,Score[2]={0,0},Carry=0,Hands=0;
		int Winner=-1;             // of the match
		bool bStraight=false;      // won with 35
		bool bEnded=false;         // the hand is over and written down
		FEnd End;
		struct FNote {int Gain[2]={0,0};};
		std::vector<FNote> Notes;  // hand by hand
		// What the hand began with, and what was done in it: enough to come back to it.
		uint64_t Seed=1;
		int Was[2]={0,0},WasCarry=0,Starter=-1;
		std::string Deeds;

		void Begin(int Kind1,uint64_t Seed1);
		void NextHand();
		int Put(FPut P);           // what it brought at once
		int Draw(int Slot);
		void Pass();
		std::string Write() const;
		bool Read(const std::string& From);
	private:
		void Settle();
	};

	// Where the tiles lie: centimetres, U to the player's right, V away from him, nought in the middle. The way out of a tile is (DU,DV); a double lies across its arm.
	constexpr double Long1=5.0,Wide1=2.5,Gap=.06;
	struct FArea {double U0=-41,U1=51,V0=-26,V1=26;};
	struct FPlace {int Tile=-1;double U=0,V=0;int DU=1,DV=0;bool bLowFirst=true;}; // (DU,DV): along the tile; bLowFirst: its lower number is at the back end
	bool Layout(const FRound& R,const FArea& In,std::vector<FPlace>& Out);         // false: it did not fit without touching

	// How the robot plays. It never looks at what it cannot see: it deals the unseen tiles anew many times and plays those hands out.
	FPut Think(const FMatch& M,int Level,uint64_t Seed,const std::atomic<bool>* Stop=nullptr);
}

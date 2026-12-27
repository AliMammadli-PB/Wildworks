// A domino table whose players sit at different PCs. One of them, the host, keeps the match and is the only one who deals; the others are sent the table as their
// own eyes see it, and send back what they want to do. A robot sits wherever nobody else does. The rules are DominoGame.h; how it looks is GenesisFelt.cpp.
// Standard library only: Tools/domino/net_test.cpp plays it without the engine, and holds it against everything a forged message could say.
#pragma once
#include "DominoGame.h"
#include "PartyTalk.h"

namespace WWDomino
{
	enum class ESeat : uint8_t {Robot=0,Human=1,Away=2};  // Away: it is somebody's who has left; a robot plays for them until they come back
	enum class EDid : uint8_t {Nothing=0,Dealt,Put,Drew,Passed};
	struct FSeat
	{
		ESeat Is=ESeat::Robot;
		int Peer=-1;               // by the host only: who it is on the line
		std::string Key,Name;      // Key: by the host only, how they are known again
		int Coat=0;
		bool bReady=false;         // for the next hand
	};
	// The table as one of them sees it. It holds nothing that this one may not know, so nothing else ever leaves the host.
	struct FSeen
	{
		int Me=0;
		FRound R;                  // the hands of the others are empty here, and what lies in the market is not said: 0 where a tile is, -1 where none
		int Many[Seats4]={0,0,0,0};       // how many tiles each has
		uint32_t Open[Seats4]={0,0,0,0};  // when the hand is over all lie open
		int Level=1,Score[2]={0,0},Carry=0,Hands=0,Winner=-1;
		bool bEnded=false,bStraight=false;
		FEnd End;
		std::vector<FMatch::FNote> Notes;
		FSeat Seat[Seats4];
		uint32_t Serial=0;         // goes up with every deal, tile, draw and pass
		EDid Did=EDid::Nothing;int DidBy=0,Got=0; // the last thing that did; Got: points at once
		bool Mine() const {return !bEnded&&Winner<0&&R.Turn==Me;}
		bool Draws() const {return Mine()&&R.MayDraw();}
		std::vector<uint8_t> Pack() const;
		bool Unpack(const uint8_t* From,size_t Size); // false: not a table that can be, and nothing is changed
	};
	struct FAct // what one of them wants to do. Serial: of the table he saw when he did it; what comes too late counts for nothing
	{
		enum EWhat : uint8_t {Lays=0,Draws=1,Next=2};
		int What=Lays,Tile=-1,Arm=0; // Draws: Tile is the place in the market
		uint32_t Serial=0;
		std::vector<uint8_t> Pack() const;
		bool Unpack(const uint8_t* From,size_t Size);
	};
	class FHost
	{
	public:
		FMatch M;
		FSeat Seat[Seats4];
		int Level=1;
		uint32_t Serial=0;
		uint64_t Luck=1;           // the next match is dealt from it: whoever keeps the host stirs it with the clock
		bool bOn=false;
		bool bNews=false;          // something is to be sent out again: whoever does that sets it back
		EDid Did=EDid::Nothing;int DidBy=0,Got=0;

		void Begin(int Kind,int Seats,int Level1); // who sits where stays
		int Of(int Peer) const;                    // where they sit, -1: nowhere
		/** To this seat, or to the one they had left, or to the first a robot has. Returns where, -1: no place. */
		int Sit(int Peer,const std::string& Key,const std::string& Name,int Coat,int Where=-1);
		void Rise(int Peer);
		int Humans() const;
		bool Act(int Peer,const FAct& A);          // false: he may not, and nothing has happened
		bool Robots() const {return bOn&&!M.bEnded&&Seat[M.Now.Turn].Is!=ESeat::Human;} // it is a robot's move
		bool Passes() const {return bOn&&!M.bEnded&&M.Now.MustPass();}                  // whoever's move it is cannot go on
		void Pass();
		void Lay(FPut P);                          // for a robot, or for one who has fallen asleep
		void Draw(int Slot);
		void NextHand();                           // or the next match, when this one has been won
		FSeen See(int Who) const;
	private:
		void Happened(EDid What,int Who,int Points);
	};
}

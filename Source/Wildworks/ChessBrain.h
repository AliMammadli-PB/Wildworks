// The robot's head: the rules of chess, and a player of three strengths. Our own work from the first line, with no other program's code or numbers in it.
// It knows nothing of the game round it and needs only the standard library, so that Tools/chess builds the same two files by themselves: that is where the
// rules are counted out (perft) and the strengths are measured. How strong each level is, and how that was found, stands in docs/CHESS.md.
#pragma once
#include <atomic>
#include <cstdint>
#include <functional>
#include <memory>
#include <string>
#include <vector>

namespace WWChess
{
	// Squares: 0 is a1, 7 is h1, 63 is h8. Pieces: 0 pawn, 1 knight, 2 bishop, 3 rook, 4 queen, 5 king; 6 is none. Sides: 0 white, 1 black.
	enum : int { Pawn=0,Knight=1,Bishop=2,Rook=3,Queen=4,King=5,Nothing=6 };
	// A move: from, to, and what is special about it.
	enum : int { Plain=0,Leap=1,Castle=2,Passing=3,ToKnight=4,ToBishop=5,ToRook=6,ToQueen=7 };
	struct FMove
	{
		uint16_t Bits=0;
		FMove()=default;
		FMove(int A,int B,int Kind) : Bits(uint16_t(A|(B<<6)|(Kind<<12))) {}
		int From() const {return Bits&63;}
		int To() const {return (Bits>>6)&63;}
		int Kind() const {return Bits>>12;}
		int Becomes() const {return Kind()>=ToKnight?Kind()-ToKnight+Knight:int(Nothing);}
		bool None() const {return !Bits;}
		bool operator==(const FMove& O) const {return Bits==O.Bits;}
	};
	struct FBoard
	{
		uint64_t Of[2][6]={};
		uint64_t All[2]={};
		uint8_t At[64]={};       // piece + 8 for black, 6 where there is none
		uint64_t Key=0;
		int8_t Turn=0,Gap=-1;    // whose move; the square behind a pawn that has just leapt
		uint8_t Rights=0;        // 1 white short, 2 white long, 4 black short, 8 black long
		uint8_t Quiet=0;         // half moves since a pawn moved or something was taken
		int16_t Number=1;

		static FBoard Start();
		bool Read(const std::string& Fen);     // false: not a position, and the board is as it was
		std::string Write() const;
		int Piece(int Square) const {return At[Square]&7;}
		int Side(int Square) const {return At[Square]==Nothing?-1:At[Square]>>3;}
		bool Hit(int Square,int By) const;     // does that side strike there
		int KingAt(int Who) const;
		bool Check() const {return Hit(KingAt(Turn),1-Turn);}
		void Do(FMove M);
		void Pass();
		std::vector<FMove> Legal() const;
		FMove Find(const std::string& Text) const; // "e2e4", "e7e8q"; none if it is not legal
		static std::string Name(FMove M);
		std::string Spoken(FMove M) const;     // "Nf3", "exd5", "O-O", before it is made
	};
	enum class EEnd : uint8_t { Going,Mate,Stalemate,Fifty,Threefold,Bare };
	// A game from its first position on.
	struct FGame
	{
		FBoard Now;
		std::vector<uint64_t> Seen;            // the keys of all positions before this one
		std::vector<std::string> Told;         // the moves as spoken
		std::vector<FMove> Made;               // and as they are
		void Begin() {Now=FBoard::Start();Seen.clear();Told.clear();Made.clear();}
		void Do(FMove M);
		EEnd End() const;
		std::string Pgn(const std::string& White,const std::string& Black,const std::string& Day,const std::string& Result) const; // as chess sites read it; Day: 2026.12.25, Result: 1-0, 0-1, 1/2-1/2, or * for one that was left
	};
	struct FLevel
	{
		int Nodes=0;     // how many positions it looks at; not seconds, so that it is as strong on a slow computer as on a fast one
		int Fog=0;       // how badly it judges, in hundredths of a pawn
		int Slip=0;      // out of 100 moves, on how many it does not look at what the other side will do
		bool Book=false; // plays known openings
		int Elder=0;     // if there is a stronger one: how many positions that one looks at instead
	};
	const FLevel& Level(int I); // 0 weak, 1 medium, 2 strong
	struct FThought {FMove Move;int Score=0;int Depth=0;long long Nodes=0;}; // Score: hundredths of a pawn for the side that moves; over 29000 a mate is seen
	struct FStudy {FMove Best;int Score=0;int Depth=0;std::vector<FMove> Line;}; // as FThought; Line: how both would go on, with Best at its head
	// A stronger one that may be asked instead. False: it does not answer.
	typedef std::function<bool(const FGame&,int Nodes,const std::atomic<bool>* Stop,FMove Not,FStudy& Out)> FElder;
	class FMind
	{
	public:
		explicit FMind(int Bits=19); // 19: 8 MB of memory, each more is twice as much
		~FMind();
		FThought Think(const FGame& G,const FLevel& L,uint64_t Seed,const std::atomic<bool>* Stop,double Seconds=0);
		// Looks at a position as well as it can, with no level of its own. Not: a move it has to do without (there must be another).
		FStudy Study(const FGame& G,int Nodes,const std::atomic<bool>* Stop,FMove Not=FMove());
		FElder Elder; // Study asks it first, and Think at a level that has it; no more once it did not answer
	private:
		struct FInner;
		std::unique_ptr<FInner> In;
	};
	bool Gains(const FBoard& B,FMove M,int Least); // when all have taken on that square, is at least so much won (hundredths of a pawn)
	int Judge(const FBoard& B);                 // for the tests
	long long Count(const FBoard& B,int Depth); // perft
}

// Goes through a game that has been played, as chess sites do: who stood better after each move, how good it was, what was better, and why, in sentences that the
// robot can say (ChessWords.inl). Like the head itself (ChessBrain.h) it needs only the standard library; Tools/chess/coach_test.cpp tries it outside the game.
#pragma once
#include "ChessBrain.h"

namespace WWChess
{
	enum class EGrade : uint8_t { None,Book,Forced,Brilliant,Great,Best,Fine,Good,Slip,Missed,Error,Blunder,Num };
	struct FStep // one move of the game, and what is to be said to it
	{
		FBoard Before;
		FMove Move;
		std::string Told;             // "Nf3"
		EGrade Grade=EGrade::None;
		int Score=0;                  // after it, for white, in hundredths of a pawn; over 29000 white mates
		double Win=50;                // the same as white's chances out of 100
		double Loss=0;                // how much of the mover's chances it gave away
		FMove Best;                   // what was best instead
		std::vector<FMove> Line,After; // how it would have gone on from there, and how it goes on now
		int Book=-1;                  // the opening it is known from (Opening), as long as it is one
		std::string Why,For,Does;     // what was wrong with it; what speaks for the best move; what a good one does
	};
	struct FReview
	{
		std::string White,Black,Day,Result;
		FBoard Start=FBoard::Start();
		std::vector<FStep> Steps;
		double First=50;              // white's chances before the first move
		double Exact[2]={0,0};        // out of 100, as chess sites count it
		int Counts[2][int(EGrade::Num)]={};
		int Book=-1;                  // the last known opening
		bool bDone=false;
		const FBoard At(int I) const {if (I<=0||Steps.empty()) return Start;const FStep& S=Steps[size_t(I)-1];FBoard B=S.Before;B.Do(S.Move);return B;} // after so many moves
		FGame Game(int I) const;      // the same with all that was before it
	};
	struct FOpening {const char* Eco;const char* Az;const char* En;const char* Moves;int Family;};
	const FOpening& Opening(int I);
	// A game as chess sites and programs write it. False: there is none in it. Remarks, side lines and marks are left out; it stops at a move it can't read.
	bool ReadPgn(const std::string& Text,FReview& Out);
	void Take(const FGame& G,FReview& Out); // the moves of a game that was played here
	double Chances(int Score);              // of the side the score is for, out of 100
	// Nodes: how long each position is looked at. Done counts positions, of Steps.size()+1.
	// Elder: who thinks instead of our own head; it has threads of its own, so that one of ours is enough. Calm: what each thread that is started here does first.
	bool Review(FReview& R,int Nodes,const std::atomic<bool>* Stop,std::atomic<int>* Done,int Threads=1,const FElder& Elder=nullptr,void (*Calm)()=nullptr);
	void Judge(FReview& R,int I,const FStudy& Was,const FStudy& Is); // one move, by what was seen before and after it
	bool Try(FReview& R,FMove M,FMind& Mind,int Nodes,const std::atomic<bool>* Stop,FStudy& Is); // one more move at the end of R, and judges it; Is: the position that arises
	const char* Reason(const FReview& R,int I,FMove M,const std::vector<FMove>& Line,int Score); // what speaks for M instead of move I; Score: for the mover

	// What it says, as names of sentences and of their parts.
	// A name that begins with # is not spoken: it says what the board shows from there on. "#b3": three moves of Line after the position before the move; "#a3": three of After, after it; "#.": the board as it stood.
	typedef std::vector<std::string> FSpeech;
	struct FScene {FBoard Board;FMove Last;bool bShown=false;};
	FScene Scene(const FReview& R,int I,const std::string& Sign);
	void Say(FSpeech& Out,const FBoard& B,FMove M);                  // "knight takes", "f3"
	FSpeech Speech(const FReview& R,int I,int Me,bool bRobot);       // to move I; Me: the side that is taught; bRobot: the other one is the robot itself
	FSpeech Greeting(const FReview& R,int Me),Farewell(const FReview& R,int Me);
	std::string Words(const FSpeech& S,int Language);                // 0 Azerbaijani, 1 English, 2 Turkish; UTF-8
}

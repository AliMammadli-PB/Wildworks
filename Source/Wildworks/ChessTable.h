// The chess table as it stands in the cellar: which piece is where, what each of the robot's hands is doing, how long it takes. It knows the rules (ChessBrain.h)
// and the arms (ChessArm.h) but nothing of the engine, so that Tools/chess/table_test.cpp can play whole games on it. GenesisChess.cpp shows it and gives it the clock.
#pragma once
#include "ChessArm.h"
#include "ChessBrain.h"
#include <deque>
#include <string>
#include <vector>

namespace WWArm
{
	enum class ESaid : uint8_t { Lift,Put,Take,Clock,Fall }; // what is to be heard
	struct FHeard {ESaid What;V3 At;};
	struct FMan
	{
		int Kind=0,Side=0;
		int Square=-1;    // -1: taken
		int Slot=-1;      // its place among the taken
		V3 At;            // the middle of its foot, now
		double Lies=0;    // 1: it was laid down, a king that has lost
	};
	class FTable
	{
	public:
		WWChess::FGame Game;
		std::vector<WWChess::FMove> Moves; // the whole game; all else follows from it
		std::vector<FMan> Men;
		std::vector<FHeard> Heard;         // since the last look; whoever plays the sounds empties it
		bool bBlack=false;                 // the player has the black pieces
		V3 Wrist[2]={Rest(0),Rest(1)};     // 0 the left one, 1 the right one, which moves the pieces
		double Open[2]={.12,.12};          // how far each finger stands out, radians

		FTable() {Begin(false);}
		void Begin(bool bPlayerBlack);                             // a new game
		bool Resume(bool bPlayerBlack,const std::string& Played);  // "e2e4 e7e5 ..."; false: it does not fit the rules, and a new game stands there
		std::string Played() const;
		bool Mine() const {return (Game.Now.Turn==1)==bBlack;}     // it is the player's turn
		void Move(WWChess::FMove M);                               // by whoever's turn it is: the player's pieces glide, the robot's are carried
		void Back();                                               // takes the last two back, or one if the robot has not answered
		void Tick(double Dt);
		bool Busy() const {return !Glides.empty()||Now[0].bOn||Now[1].bOn||!Next[0].empty()||!Next[1].empty();}
		void Finish();                                             // everything at its place at once
		void LayDown(int Side);                                    // that king
		int ManOn(int Sq) const;
		int Held() const {return Holds;}
		const V3& Looks() const {return Gaze;}                     // what the right hand is about, for the robot's eyes
		static double Grip(int Kind);                              // so high over its foot a piece is held
		static double Tall(int Kind);
	private:
		struct FStep {V3 To;double For=0;double Open=0;int Does=0,Man=-1,Turns=-1;}; // Does, when it is over: 1 takes hold of Man, 2 lets it go, 3 strikes the clock. Turns: into what the pawn turns
		struct FNow {FStep Step;V3 From;double At=0,Was=0;bool bOn=false;} Now[2];
		struct FGlide {int Man;V3 From,To;double At=0,For=.5;int Turns=-1;double Wait=0;ESaid Ends=ESaid::Put;};
		std::deque<FStep> Next[2];
		std::vector<FGlide> Glides;
		int Holds=-1,Falls=-1;
		V3 Gaze{0,0,Top};
		double Until=0; // the left hand waits for the right one

		void Place();
		V3 Home(const FMan& M) const {return M.Square>=0?Square(M.Square,bBlack):Taken(M.Slot,RobotTook(M));}
		bool RobotTook(const FMan& M) const {return (M.Side==1)==bBlack;} // the player's own pieces are those the robot took
		int Slots(bool bByRobot) const;
		void Fetch(int Man,const V3& From,const V3& To,V3& Hand1,int Turns);
	};
}

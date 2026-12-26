// The domino table as it stands in the cellar: where each of the twenty-eight tiles is, what the robot's hands do with them, how long it takes. It knows the rules
// (DominoGame.h) and the arms of the chess robot (ChessArm.h), nothing of the engine. GenesisDomino.cpp shows it and gives it the clock.
// The table's frame is that of the chess table: centimetres, the player at -X, the robot at +X, Y to the player's right.
#pragma once
#include "ChessArm.h"
#include "DominoGame.h"
#include <deque>

namespace WWDomino
{
	using WWArm::V3;
	constexpr double Thick=1.0,Desk=77;                 // how thick a tile is; how high the table
	constexpr double Finger=.95;                        // so far over a tile's middle the fingers' pads hold it
	enum class EHear : uint8_t {Lift,Put,Rack,Mix};
	struct FHear {EHear What;V3 At;};
	struct FPose1 {V3 At;double Yaw=0,Pitch=0;};        // Pitch 0: face up; 90: it stands and its face looks back along its own way; 180: face down
	class FBoard1
	{
	public:
		FMatch M;
		FPose1 Stones[Tiles];
		std::vector<FPlace> Places;                     // as Layout has it, one for each that lies
		std::vector<int> Rack[2];                       // as they stand, from the left as the player sees it
		std::vector<FHear> Heard;
		V3 Wrist[2]={Idle(0),Idle(1)};
		double Open[2]={.12,.12},Turned[2]={-45,45};    // the fingers, radians; the hand, degrees
		int Shown[2]={0,0};                             // the score as it may be told: what a tile brings counts when it lies
		struct FGot {int Who=0,Points=0;double Age=99;} Got;

		FBoard1() {Begin(Hundred,1);Finish();}
		void Begin(int Kind,uint64_t Seed);
		bool Resume(const std::string& From);
		void NextHand();
		void Put(FPut P);
		void Draw(int Slot);
		void Pass() {M.Pass();}
		void Tick(double Dt);
		void Finish();
		bool Busy() const;
		bool Hands() const {return Now[0].bOn||Now[1].bOn||!Next[0].empty()||!Next[1].empty();}
		bool Moves(int T) const {return Held==T||!Ways[T].empty();}
		bool Mine() const {return !M.bEnded&&M.Now.Turn==0;}
		const V3& Looks() const {return Gaze;}
		static V3 Idle(int Right) {return {38,Right?-37.:37.,Desk+WWArm::Tip+.3};}
		static FPose1 Market(int Slot);
		static FPose1 Lies(const FPlace& P);
	private:
		struct FWay {FPose1 To;double For=.4,Wait=0,Lift=0;int Says=-1;};
		struct FStep {V3 To;double For=0,Open=0,Turn=0;int Does=0,Stone=-1;FPose1 As;}; // Does, at its end: 1 takes hold, 2 lets go
		struct FNow {FStep Step;V3 From;double At=0,Was=0,WasTurn=0;FPose1 Held;bool bOn=false;} Now[2];
		std::deque<FWay> Ways[Tiles];
		FPose1 From1[Tiles];double Since[Tiles]={};
		std::deque<FStep> Next[2];
		FPose1 Goal[Tiles];
		int Held=-1,ByHand=-1,Waits=0;                  // Waits: points that are told when the robot's tile lies
		V3 Gaze{0,0,Desk};
		FPose1 Home(int T) const;
		void Arrange(double For,double Wait=0);         // whatever is not where it belongs goes there by itself
		void Deal();
		void Fetch(int T,const FPose1& To);
		void Racks();
		void Tell(int Who,int Points);
	};
}

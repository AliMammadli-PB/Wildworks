// The arms of the chess robot (GenesisChess.cpp): where shoulder, elbow, wrist and fingers are, and how a hand travels with a piece. Plain numbers, so that
// Tools/chess/arm_test.cpp can try every move there is without the game. Centimetres in the table's frame as the game has it: nought is the table's middle on the
// floor, the player sits at -X, the robot at +X looks at him; Y to the player's right. Art/blender/robotchess.py has the same joints, with Y the other way round.
#pragma once
#include <algorithm>
#include <cmath>

namespace WWArm
{
	struct V3
	{
		double X=0,Y=0,Z=0;
		V3 operator+(const V3& O) const {return {X+O.X,Y+O.Y,Z+O.Z};}
		V3 operator-(const V3& O) const {return {X-O.X,Y-O.Y,Z-O.Z};}
		V3 operator*(double S) const {return {X*S,Y*S,Z*S};}
		double Dot(const V3& O) const {return X*O.X+Y*O.Y+Z*O.Z;}
		double Long() const {return std::sqrt(Dot(*this));}
		V3 Unit() const {const double L=Long();return L>1e-9?*this*(1/L):V3{1,0,0};}
	};
	inline double Ease(double T) {T=std::clamp(T,0.,1.);return T*T*T*(T*(T*6-15)+10);} // begins and ends without a jerk
	inline V3 Mix(const V3& A,const V3& B,double T) {return A+(B-A)*T;}

	constexpr double Upper=52,Fore=50;       // from joint to joint
	constexpr double Pad=16.6;               // from the wrist down to the middle of the fingers' pads
	constexpr double Tip=18;                 // and down to their ends
	constexpr double Top=77;                 // the squares of the board
	constexpr double Tray=75.45;             // the felt beside it, where taken pieces stand
	constexpr double Cell=6;
	constexpr double Over=19;                // so high over the board the fingers carry a piece: the king under it is 10 tall
	inline V3 Shoulder(int Right) {return {60,Right?-26.:26.,122};}
	inline V3 Neck() {return {64,0,137};}
	inline V3 Clock() {return {14,46,75};}     // the clock's foot, on the table
	inline V3 Button() {return {20.2,46,85.6};} // the end of its beam on the robot's side
	inline V3 Rest(int Right) {return {38,Right?-34.:34.,75+Tip+.3};}  // where a wrist is while the hand waits, its finger ends on the wood
	// Where a square's middle is. bBlack: the player has the black pieces, so the eighth rank is his.
	inline V3 Square(int Sq,bool bBlack)
	{
		const int F=Sq&7,R=Sq>>3;
		return {(bBlack?3.5-R:R-3.5)*Cell,(bBlack?3.5-F:F-3.5)*Cell,Top};
	}
	// Taken pieces stand in rows of six on the felt: what the robot took at its right hand, what the player took at his.
	inline V3 Taken(int N,bool bByRobot)
	{
		const double Along=(N%6)*6-15.,Out=37.6+(N/6)*6.;
		return bByRobot?V3{18+Along,-Out,Tray}:V3{-18-Along,Out,Tray};
	}
	struct FPose {V3 Elbow,Wrist,Up;bool bFar=false;}; // Up: which way the elbow stands out; bFar: it was out of reach, and the wrist is as near as it gets
	// Two bones from the shoulder to the wrist; the elbow stands up and out to its own side.
	inline FPose Bend(int Right,const V3& To)
	{
		FPose Out;
		const V3 S=Shoulder(Right);
		V3 Way=To-S;
		double Far=Way.Long();
		const double Most=Upper+Fore-.5,Least=16;
		if (Far>Most) {Out.bFar=true;Far=Most;}
		if (Far<Least) Far=Least;
		Way=Way.Unit();
		Out.Wrist=S+Way*Far;
		const double Along=(Upper*Upper-Fore*Fore+Far*Far)/(2*Far),Off=std::sqrt(std::max(0.,Upper*Upper-Along*Along));
		V3 Pole{.25,Right?-.85:.85,.75};
		Pole=(Pole-Way*Pole.Dot(Way)).Unit();
		Out.Elbow=S+Way*Along+Pole*Off;Out.Up=Pole;
		return Out;
	}
	// The way of a wrist between two places over the board: up, across in an arc and down are one movement, not three.
	inline V3 Carry(const V3& A,const V3& B,double T,double High)
	{
		const double Flat=std::hypot(B.X-A.X,B.Y-A.Y);
		const double E=Ease(T);
		if (Flat<.5) return Mix(A,B,E);
		// It climbs nearly straight before it goes aside, and is over its goal before it sinks.
		const double Side=Ease((T-.16)/.68);
		const double Up=Ease(T/.30),Down=Ease((T-.70)/.30);
		V3 P=Mix(A,B,Side);
		P.Z=T<.5?A.Z+(High-A.Z)*Up:High+(B.Z-High)*Down;
		return P;
	}
	inline double Lasts(const V3& A,const V3& B) {return .75+std::hypot(B.X-A.X,B.Y-A.Y)*.0125;} // seconds
}

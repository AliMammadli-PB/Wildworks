// The two tables in the cellar of the player's house and the robots at them: chess (GenesisChess.cpp, GenesisCoach.cpp) and dominoes (GenesisDomino.cpp).
// They are a part of the session with a class of its own. The session calls Dress, Says, Use, Tick, Key and Draw; what they need of the session they ask Home for.
#pragma once
#include "GenesisSession.h"

struct FGXPaint;
namespace WWChess {struct FMove;}

class FGXTables
{
	UGenesisSession& Home;
	TObjectPtr<AWWCharacter>& C; // the session's own two, by the names they have there
	TObjectPtr<UGenesisSave>& S;
public:
	explicit FGXTables(UGenesisSession& Whose):Home(Whose),C(Whose.C),S(Whose.S) {}
	// GenesisChess.cpp: the chess table and the robot that plays at it. At: the middle of the table on the floor, the player at -X of it, the robot at +X.
	TSharedPtr<struct FGXChess> Chess;
	bool bChess=false; // he sits at it
	void ChessDress(const FGXUnit& U,FGXVisual& V,const FTransform& At);
	void ChessShow(bool bAll);
	FString ChessSays(const FGXUnit& U) const; // the line under the crosshair; empty: he does not look at the table
	void ChessUse(FGXUnit& U);
	void ChessRise();
	void ChessKeep(); // the game as it stands goes into the save
	void ChessPaired();   // the game with the friend begins
	void ChessUnpaired(); // it is cleared away, and the one with the robot stands there again
	void ChessTick(float Dt);
	bool ChessKey(int32 Key); // true: it was meant for the table
	void ChessPick(int32 Sq);
	void ChessDo(int32 Which); // a button
	int32 ChessSquare() const; // the one under the pointer, or -1
	void ChessHold(); // a piece of the flat board that hangs on the pointer is let go
	bool ChessPlay(int32 Sq,bool bDropped);
	void ChessGoes(WWChess::FMove M,bool bSlides);
	void ChessSlide(WWChess::FMove M,bool bSlides);
	void ChessDraw(AWWHUD& H);
	void ChessFlat(AWWHUD& H,const FVector2D& Mouse,int32& On); // the board as it is drawn over the picture, with its own panel
	void ChessMood(float Dt); // what he thinks of the game while he plays it, aloud
	void ChessPlays(float Dt); // dev: -gxchessplays
	// GenesisCoach.cpp: a game that has been played is gone through, on the same flat board
	void ChessStudy(const FString& File); // empty: the one that has just been played here
	void ChessTeach(float Dt);
	void ChessGo(int32 Ply,bool bTold);   // to the position after so many moves
	void ChessTry(WWChess::FMove M,bool bSlides);
	bool ChessAsk(int32 Which);           // a button; true: it was one of its own
	void ChessOld();                      // looks for the games that are kept
	void ChessMarks(struct FGXPaint& P);  // arrows and badges on the board, and the bar beside it
	void ChessReview(AWWHUD& H,struct FGXPaint& P,const FVector2D& Mouse,int32& On);
	void ChessBubble(struct FGXPaint& P,const FString& Who,const FString& Said); // beside the flat board
	class USceneComponent* ChessForWalk(int32 House); // dev: the chess table of that house, and a finished game to be gone through
	// GenesisDomino.cpp: the other table, "101" and "Telefon". At as for the chess table; bHigher: no beam is over it, its lamp hangs from the ceiling.
	TSharedPtr<struct FGXDomino> Domino;
	bool bDomino=false; // he sits at it
	void DominoDress(const FGXUnit& U,FGXVisual& V,const FTransform& At,bool bHigher);
	void DominoShow(bool bAll);
	FString DominoSays(const FGXUnit& U) const;
	void DominoUse(FGXUnit& U);
	void DominoRise();
	void DominoKeep();
	void DominoGoes(); // what he has chosen is done on the table
	void DominoTick(float Dt);
	bool DominoKey(int32 Key);
	bool DominoOver() const; // a match lies there and has been won
	void DominoStand(bool bChess1=false); // dev: -gxshow=domino|chess
	void DominoPlays(float Dt); // dev: -gxdominoplays
	void DominoDo(int32 Which); // a button, a tile, an end of the chain
	void DominoDraw(AWWHUD& H);
	void DominoFlat(AWWHUD& H,struct FGXPaint& P,const FVector2D& Mouse,int32& On);
	void DominoMarks(AWWHUD& H,struct FGXPaint& P,const FVector2D& Mouse,int32& On);
	void DominoStone(AWWHUD& H,struct FGXPaint& P,int32 T,const FVector2D& Mid,const FVector2D& D,double Px,double Face,const FLinearColor& Tint);
};

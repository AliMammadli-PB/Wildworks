// The strong program that the analysis of a chess game asks, and the robot at its strong level (GenesisMaster.cpp).
#pragma once
#include "CoreMinimal.h"
#include "ChessBrain.h"

namespace WWLesson
{
	WWChess::FElder Master(bool bPlays=false); // none, or it falls silent: our own head thinks. bPlays: at the table, with one thread
	bool HasMaster();         // as far as is known: its file is there, the processor can run it, and it has not failed since the game was started
	int32 Crew();             // how many threads may think while the game is drawn
	void Calm();              // the thread that calls it stands back behind the game's
}

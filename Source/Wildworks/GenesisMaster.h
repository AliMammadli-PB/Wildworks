// The strong program that the analysis of a chess game asks (GenesisMaster.cpp).
#pragma once
#include "CoreMinimal.h"
#include "ChessBrain.h"

namespace WWLesson
{
	WWChess::FElder Master(); // none, or it falls silent: our own head thinks
	int32 Crew();             // how many threads may think while the game is drawn
	void Calm();              // the thread that calls it stands back behind the game's
}

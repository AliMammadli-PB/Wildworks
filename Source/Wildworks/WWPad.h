#pragma once
#include "CoreMinimal.h"

/** A gamepad. Its buttons press the keys the actions stand on (WWKey), so everything a key does works with it, also after the player has moved his keys.
	While one plays, the left stick walks and the right one is the mouse; with a pointer on the screen the left stick moves that and A is its button. */
namespace WWPad
{
	void Plug();                // once, at the start of the game
	bool Used();                // the pad was touched last, not the keys or the mouse
	FVector2D Walk();           // the left stick while one plays: X right, Y forward, at most one long
	FString Name(FName Action); // the button an action is on ("LB+A": with LB held); empty: on none
}

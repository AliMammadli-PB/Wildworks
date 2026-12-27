#pragma once
#include "CoreMinimal.h"

class UAudioComponent;
class USoundBase;

/** What keeps the loading picture alive. Its picture is drawn by the engine, on the threads that also load the map and make the shaders: when one of these stands for seconds, the picture stands with it.
    So the light that runs along its bar is a small window of its own, drawn by a thread of its own, and goes on whatever the game does. Windows is answered in the long steps, and the music plays on
    from the title through the loading into the world. */
namespace WWLoading
{
	void Open();                       // once, as the program starts
	void Show(bool bNow);              // the loading picture is there, or is gone. May be said in every frame. Game thread
	bool Shown();
	void Breathe();                    // in a long step on the way in: lets Windows see that the window lives. Costs nothing when called often
	UAudioComponent* Tune(const UObject* On, USoundBase* First); // the one voice of the music. It outlives the map; none in the editor
}

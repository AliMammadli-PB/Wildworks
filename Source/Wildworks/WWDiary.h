#pragma once
#include "CoreMinimal.h"

/** What the game writes down about itself, in every build: the players' one has no UE_LOG at all. A file for each start in Saved/Logs, Wildworks-<when>.txt, the newest ten are kept:
    this computer, every step on the way into the world, each frame that took long with what went on in it, a line now and then on how it goes and where, the settings and what is changed in them,
    saves, eras, goals and deaths, and where in the program it crashed or stood still (Tools/where.py makes names of those numbers).
    No name of a person, an account or a folder goes in. The newest part goes out with a problem report (AWWCharacter::SendReport), and only then. */
namespace WWDiary
{
	void Open();                     // once, as the program starts
	void Line(const FString& What);  // from any thread; the file is written by a thread of its own, which also sees when the game stands still
	void Entered();                  // the loading picture is gone: from here on a long frame is the player's
	int32 Shaders();                 // so many are being made ready beside the game, or wait for it
	bool Preparing();                // shaders are on their way, or a frame waited for one in the last two seconds; never later than 90 s after Entered
	bool Settling();                 // the first twenty seconds of play: textures, shapes and light still come in, and how fast it runs now says nothing about this computer
	bool CardMemory(double& Used, double& May, double& Beside); // of the graphics card, in MB: what this game holds, what Windows lets it hold, and what lies in the computer's own memory instead. False: not told
	FString Newest(int32 Most);      // the head (this computer) and the end, no more than so many characters; before them the end of the start before this one, if that did not close by itself
	bool Cut();                      // the start before this one did not close by itself
	void Rest();                     // the game stands still on purpose until the next frame: no stop to be told of
	bool Rested();                   // asked once a frame: it stood on purpose, or for a picture, and is no measure of the computer (game thread)
	void Pictured();                 // a picture is being written: the stop of the next frames is its own (game thread)
	void Did(const TCHAR* What);     // the player's last deed; the text stays
	/** The last frame, ms: the game's own thread, the one that draws, the one that hands over to the driver, and the card. */
	struct FTimes { double Game = 0, Draw = 0, Hand = 0, Card = 0; };
	FTimes Times();
	FString Costs(int32 Most = 10);  // our own steps since the last asking, the dearest first: ms a frame, and the worst frame of each. A step that holds others counts them too
	extern TFunction<FString()> Where; // the place and the state of the world in some words, asked for with each line on how it goes
}
#define WWNote(Format, ...) WWDiary::Line(FString::Printf(Format, ##__VA_ARGS__))

/** Put at the top of a function whose time is worth knowing (game thread only): a long frame names the steps in it. Name: a text that stays, TEXT("..."). */
struct FWWStep
{
	explicit FWWStep(const TCHAR* Name);
	~FWWStep();
private:
	int32 Mine = INDEX_NONE, Above = INDEX_NONE;
	double Began = 0;
};

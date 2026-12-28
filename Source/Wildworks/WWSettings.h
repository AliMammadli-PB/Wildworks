#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameUserSettings.h"
#include "InputCoreTypes.h"
#include "Misc/SecureHash.h"
#include "WWSettings.generated.h"

/** The engine's saved video settings plus the few of our own. Lives in GameUserSettings.ini. */
UCLASS(config = GameUserSettings)
class WILDWORKS_API UWWUserSettings : public UGameUserSettings
{
	GENERATED_BODY()

public:
	/** Degrees of turn per mouse count. */
	UPROPERTY(config) float MouseSensitivity = 0.07f;
	UPROPERTY(config) float FieldOfView = 90.f;
	UPROPERTY(config) float MasterVolume = 1.f;
	UPROPERTY(config) float MusicVolume = .5f;
	UPROPERTY(config) float EffectVolume = 1.f; // steps, blows, machines, beasts, buttons
	UPROPERTY(config) float NatureVolume = 1.f; // wind, rain, birds, water
	UPROPERTY(config) float VoiceVolume = 1.f;  // the radio, the friends, pages read aloud
	void Loud(); // hands all of them to those who make the sounds
	/** Ali, the one who is played, talking to himself (GenesisSelf.cpp): 0 never, 1 only what helps, 2 normal, 3 much. */
	UPROPERTY(config) int32 SelfTalk = 2;
	UPROPERTY(config) float SelfVolume = 1.f;
	UPROPERTY(config) bool bRude = true; // he swears
	UPROPERTY(config) bool bHeadBob = true;
	/** For eyes that tell some colours badly: 0 the picture as it is, 1 weak for green, 2 for red, 3 for blue; and how strongly it is put right, 0 to 1. */
	UPROPERTY(config) int32 ColourSight = 0;
	UPROPERTY(config) float ColourHelp = 1.f;
	UPROPERTY(config) float TextSize = 1.f;    // of the subtitles and of what has just happened, 1 to 1.6
	float Letters() const { return FMath::Clamp(TextSize, 1.f, 1.6f); }
	UPROPERTY(config) bool bRunStays = false;  // the key for running is pressed once, not held
	UPROPERTY(config) float PadSpeed = 150.f;  // degrees a second with the gamepad's right stick pushed all the way
	UPROPERTY(config) bool bAnimalsAttack = true; // off: boars and stags run like a doe, wolves keep away at night too
	UPROPERTY(config) bool bShowFPS = false;
	UPROPERTY(config) bool bAllRows = false;    // the settings show also what the game sets by itself (FWWSettingRow::bFine)
	UPROPERTY(config) bool bInvertY = false;    // the mouse pushed away looks down
	UPROPERTY(config) bool bMotionBlur = false;
	/** The picture's single touches. They stand over the quality groups, which set the same things in their own way (OwnTouches). */
	UPROPERTY(config) bool bManyCores = true;  // several cores of the processor hand the picture to the card
	UPROPERTY(config) bool bCastShadows = true;
	UPROPERTY(config) bool bVignette = true;   // the corners a little darker
	UPROPERTY(config) bool bBloom = true;
	UPROPERTY(config) bool bDistortion = true; // water and glass bend what is behind them
	UPROPERTY(config) bool bClarity = false;   // the small differences of light come out more
	UPROPERTY(config) bool bSharpen = false;
	/** How edges are smoothed: 0 automatic, 1 not at all, 2 FXAA, 3 TAA, 4 TSR. DLSS has a way of its own and is off with any of the last four. */
	UPROPERTY(config) int32 Smoothing = 0;
	/** How many samples a texture seen at a slant is read with, 1 to 16; 0: as the texture quality has it. */
	UPROPERTY(config) int32 Slant = 0;
	UPROPERTY(config) float Brightness = .5f;  // 0 to 1, the middle is the picture as it was made
	void Shine(); // hands the brightness to the screen
	/** NVIDIA DLSS: 0 off, 1 DLAA (native), 2 Quality, 3 Balanced, 4 Performance. Does nothing without the plugin or an RTX card. */
	UPROPERTY(config) int32 DLSS = 0;
	/** DLSS frame generation: 0 off, else that many made-up frames per drawn one (1 to 3). Turns NVIDIA Reflex on with it. */
	UPROPERTY(config) int32 FrameGen = 0;
	/** The screen's pictures a second while the game is open: 0 the fastest it has, -1 as Windows has it, else that many. */
	UPROPERTY(config) int32 Hz = 0;
	/** The screen's size in full screen while the game is open; 0: its own. */
	UPROPERTY(config) int32 Wide = 0;
	UPROPERTY(config) int32 High = 0;
	bool UseHz();
	/** Does something that changes the size or rate of window or screen. While the card makes frames up that has crashed Unreal games, so those rest first, and come back a little later. */
	static void Calm(TFunction<void()> Do);
	FIntVector Shown() const { return FIntVector(Wide, High, Hz); }
	void ShowAt(FIntVector To); // another one of these, applied and saved
	/** How finely the picture is drawn, in percent of the resolution above: over 100 it has more pixels than the screen, and every one shown is made of several. */
	UPROPERTY(config) int32 Fine = 100;
	// Adaptive resolution: the frame rate the game holds by drawing fewer pixels when it has to. 0 = off.
	UPROPERTY(config) int32 AdaptiveFPS = 0;
	float AdaptiveScale = 0; // the render scale it is using now, in percent; 0 = the player's own
	void Adapt(float FPS);
	bool Fit(bool bFirst); // behind the loading picture: DLSS and the quality step go at once to what this card needs for the frame rate it is to hold, and made-up frames begin. True: it has just been changed
	void Rescale(); // the chosen scale and DLSS at once, after a change by hand
	void Tally(int32 Gait = 0); // called every frame of play with what the player does (0 stands, 1 walks, 2 runs, 3 drives or sails; -1: this frame does not count); writes some lines a minute into the log
	// The light that things throw on one another is drawn a step coarser for now, because the card falls behind (Adapt): a tenth faster, and hardly seen.
	bool bLean = false;
	void Lean(bool bOn);
	static void LightStep(int32 Level); // the light's group to that step without standing the game
	// Where fewer pixels were not enough, no quality group is drawn higher than this step for now; -1: all as chosen. The choice itself stays in the menu and in the
	// file, the player is told, and it goes back up by itself (Strain). It used to be written over the choice: one busy minute left the game at Low for good.
	int32 Eased = -1;
	void Ease(int32 To, bool bUnseen = false);
	int32 Thinned = -1; // the same for Effects and Foliage: a step there builds the whole world's drawing anew and sows all the grass, so it is taken only while the loading picture hides it
	bool Simpler(); // one step down at once, or to High from above it: for a picture that crawls before play has begun. False: there is none, or no frame rate is to be held
	/** The settings were changed at this start because the card cannot hold them; the title says so once. */
	bool bRefitted = false;
	/** Made-up frames stand down before the world stops being drawn: the card hears of it only with a drawn world. True: it has let go of them, now the world may rest. False again: they may come back. */
	bool GenRests(bool bRest);
	float PoolShare = 1.f; // of the textures' room in the card's memory, less where that has run over
	/** The step it had to stay at for minutes on end: the next start begins there and tries to go up again. -1: none. */
	UPROPERTY(config) int32 Measured = -1;
	UPROPERTY(config) FString MeasuredOn; // the build, card, driver and lines it was measured with; with others it counts for nothing
	void Rise(); // the menu, a scene or the dark of a night hides the game: what has room for it goes up now
	void Told(); // to the diary: all of them once, then what was changed
	void Chose(); // the player has set something himself: it is drawn as he set it
	virtual void SaveSettings() override; // the engine writes down what is set, not what was chosen: never the coarser step
private:
	bool Strain(float FPS, float Could, bool bMore, bool bFull);
	bool bRises = false, bLightRises = false; // there is room for a step up; it waits for Rise
	float Spare = 1; // how many times the frame rate it needs the card could do, at the least, while that room was seen
	int32 Starved = 0, Roomy = 0, Patience = 40, Stood = 0; // in half seconds; Starved counts two for one under 25 frames a second and four under 12
	bool bRose = false;
public:
	/** 0 English, 1 Azerbaijani, 2 Turkish. */
	UPROPERTY(config) int32 Language = 0;
	/** What is spoken and what is written under it, numbered like Language; -1 goes by Language, as every settings file from before does. */
	UPROPERTY(config) int32 VoiceLanguage = -1;
	UPROPERTY(config) int32 SubtitleLanguage = -1;
	/** The language the voices really have: one without recordings gives way to Azerbaijani, in which all of it was first spoken. */
	int32 SpokenIn() const;
	int32 WrittenIn() const { return SubtitleLanguage >= 0 && SubtitleLanguage < 3 ? SubtitleLanguage : FMath::Clamp(Language, 0, 2); }
	static bool Recorded(int32 Tongue);
	/** Keys the player moved, as "Crouch=LeftControl"; an action that is not listed is on its default key. */
	UPROPERTY(config) TArray<FString> KeyBinds;
	UPROPERTY(config) TArray<FName> QuickKeys; // what stands on the keys 1 to 9: things to build, tools, food (GenesisBuilder.h)
	UPROPERTY(config) int32 UndoTold = 0; // how often the word for taking down has been read; after a few times it is known
	bool KeysChanged = false; // the character maps its keys again
	/** Two in one world: what the friend reads over this player's head, the address called last, and by what a friend's save knows this PC. */
	UPROPERTY(config) FString Nickname; // "Ali-4821": a name and its number. Whoever took one before there were numbers keeps it as it is
	UPROPERTY(config) bool bNickAsked = false; // the page that asks for it has been answered, or put off
	UPROPERTY(config) int32 Jacket = 0; // 0 to 5: what the friend sees this player in (GXJackets)
	UPROPERTY(config) FString LastCall;
	UPROPERTY(config) FString CoopKey;
	/** Talking to them: 0 while the key is held, 1 always, 2 not at all. */
	UPROPERTY(config) int32 TalkMode = 0;
	UPROPERTY(config) float TalkVolume = .5f; // the own microphone; .5 leaves it as it is
	UPROPERTY(config) float FriendVolume = 1.f;
	UPROPERTY(config) bool bTalkTold = false; // that nothing is recorded
	/** The friend whose world or lobby this player fell out of (a broken line, a crash): how they were called, their name, and when, in seconds since 1970. Empty after a goodbye. */
	UPROPERTY(config) FString BackTo;
	UPROPERTY(config) FString BackName;
	UPROPERTY(config) int64 BackAt = 0;
	FString Nick() const;
	/** The switchboard knows "Ali-4821"; the player sees and types "Ali#4821". */
	static bool Tagged(const FString& Name, FString* Bare = nullptr, FString* Tag = nullptr);
	static FString Shown(const FString& Name);
	static FString Typed(const FString& Text);
	static FString NewTag();
	const FString& PersonKey(); // a secret between this PC and our switchboard: it owns the name
	FString PersonId() { return FMD5::HashAnsiString(*(TEXT("friend:") + PersonKey())); } // and what a friend's save may know
	static FString Clean(const FString& Name);
	/** 0 until the first-run defaults have been written. */
	UPROPERTY(config) int32 DefaultsVersion = 0;

	static UWWUserSettings* Get();
	/** Call once when the local player starts: writes first-run defaults, applies volume. */
	void Startup();
};

/** Something the player does with a key. The settings menu lists these; the character maps them (AWWCharacter::ApplyKeys). */
struct FWWKey
{
	FName Id;
	const TCHAR* Label;
	FKey Default;
};
const TArray<FWWKey>& WWKeys();
/** The key an action is on now. */
FKey WWKey(FName Id);
/** What a key is called on screen: "Ctrl", "LMB", "E". */
FString WWKeyName(const FKey& Key);
/** What to press for an action: its key, or the gamepad's button while that is in the hand. Where that is not the default key's name, it ends in an unseen mark, so that
	WWKeyed and the line under the crosshair do not take it for the default key of another action: X is a button of the gamepad, too. WWDrawn takes the mark away. */
FString WWKeySays(FName Id);
FString WWDrawn(const FString& Line); // the line as it goes to the font: without the marks, and with letters that the engine's font has
/** Puts an action on a key and saves; the action that had that key takes this one's old key. False for a key the menus need. */
bool WWBind(FName Id, const FKey& Key);
/** A line of screen text written with the default keys ("E   Equip"), with the player's own keys in their place. */
FString WWKeyed(const FString& Line);
/** The action whose row in the menu is waiting for a key, or none. */
extern FName WWKeyWait;
/** Where the pointer is, in pixels: the mouse, or the test that plays from a file (GenesisHand.cpp, -gxhand). */
bool WWMouse(const class APlayerController* PC, float& X, float& Y);
bool WWByFile();
void WWHand();

/** One line of the settings menu. A row without Change is a heading: a page of its own, or with bGroup a part of the page. */
struct FWWSettingRow
{
	FString Label;
	TFunction<FString()> Value;
	TFunction<void(int32 Dir)> Change; // Dir is -1 or +1
	TFunction<float()> Get;            // a range only: where the value stands, 0..1
	TFunction<void(float)> Set;        // a range only: put it there (applies at once; the menu saves when the drag ends)
	bool bGroup = false;
	bool bFine = false;                // only shown with bAllRows: the game sets it by itself
	bool bCard = false;                // something that happens once and is shown as a card, side by side with its like
	TFunction<int32()> Level;          // one of five steps, drawn as notches
	TFunction<bool()> Switch;          // on or off
	TFunction<void()> Reset;           // back to how the game comes
	TFunction<const TCHAR*()> Idle;    // why it changes nothing just now, or null
	TFunction<TArray<FString>()> Names; // one of a list that rolls down: what stands in it,
	TFunction<int32()> At;             // which of them holds now,
	TFunction<void(int32)> Pick;       // and take that one
	FName Key;                         // a key's row: its action
	const TCHAR* About = nullptr;      // what it does, in a sentence or two (English, a row of WWText.cpp)
	int32 Load[3] = { 0, 0, 0 };       // how much it asks of the graphics card, its memory and the processor, 0 to 5
	bool bAsk = false;                 // the picture may be lost by it: the menu asks whether to keep it
};
const TArray<FWWSettingRow>& WWSettingRows();
/** How the picture is really drawn now, for the log. */
FString WWPicture();

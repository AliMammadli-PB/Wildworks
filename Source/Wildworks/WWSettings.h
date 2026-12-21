#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameUserSettings.h"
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
	UPROPERTY(config) bool bHeadBob = true;
	UPROPERTY(config) bool bShowFPS = false;
	/** NVIDIA DLSS: 0 off, 1 DLAA (native), 2 Quality, 3 Balanced, 4 Performance. Does nothing without the plugin or an RTX card. */
	UPROPERTY(config) int32 DLSS = 0;
	/** DLSS frame generation: 0 off, else that many made-up frames per drawn one (1 to 3). Turns NVIDIA Reflex on with it. */
	UPROPERTY(config) int32 FrameGen = 0;
	// Adaptive resolution: the frame rate the game holds by drawing fewer pixels when it has to. 0 = off.
	UPROPERTY(config) int32 AdaptiveFPS = 0;
	float AdaptiveScale = 0; // the render scale it is using now, in percent; 0 = the player's own
	void Adapt(float FPS);
	/** 0 English, 1 Azerbaijani, 2 Turkish. */
	UPROPERTY(config) int32 Language = 0;
	/** 0 until the first-run defaults have been written. */
	UPROPERTY(config) int32 DefaultsVersion = 0;

	static UWWUserSettings* Get();
	/** Call once when the local player starts: writes first-run defaults, applies volume. */
	void Startup();
};

/** One line of the settings menu. A row without Change is a section heading. */
struct FWWSettingRow
{
	FString Label;
	TFunction<FString()> Value;
	TFunction<void(int32 Dir)> Change; // Dir is -1 or +1
	TFunction<float()> Get;            // a range only: where the value stands, 0..1
	TFunction<void(float)> Set;        // a range only: put it there (applies at once; the menu saves when the drag ends)
};
const TArray<FWWSettingRow>& WWSettingRows();

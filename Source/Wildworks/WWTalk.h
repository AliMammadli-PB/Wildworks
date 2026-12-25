#pragma once

#include "CoreMinimal.h"

class IVoiceCapture;
class IVoiceDecoder;
class IVoiceEncoder;
class UAudioComponent;

/**
 * Two players talking to each other. The microphone is open only while it is asked for; nothing is written down.
 * One voice at 16 kHz, packed by the engine's Opus into pieces of about 40 ms.
 */
class FWWTalk
{
public:
	static FWWTalk& Get();
	/** Once a frame. While bWanted the microphone is open and what it hears is handed to Out, packed. */
	void Listen(bool bWanted, float Gain, TFunctionRef<void(TArray<uint8>&)> Out);
	/** A piece of a voice, played by From (made here the first time and given back, for the game to keep). Far 0: from the mouth, 1: over the receiver. Side: -1 left to 1 right. */
	UAudioComponent* Hear(UObject* World, UAudioComponent* From, const TArray<uint8>& Piece, float Loud, float Side, float Far);
	void Close();

	bool On() const { return bOn; }
	bool Heard() const { return FPlatformTime::Seconds() - HeardAt < .5; }
	bool Speaks() const { return FPlatformTime::Seconds() - SpokeAt < .4; }
	bool bDeaf = false; // there is no microphone
	bool bTest = false; // the player hears themselves, from the settings

private:
	TSharedPtr<IVoiceCapture> Mic;
	TSharedPtr<IVoiceEncoder> Packs;
	TSharedPtr<IVoiceDecoder> Opens;
	TArray<uint8> Rest;
	double Until = 0, SpokeAt = -9, HeardAt = -9;
	bool bOn = false;
	float Low = 0, High = 0, WasLeft = 0, WasRight = 0, WasFar = 0; // the receiver's small loudspeaker, and how the last piece ended
};

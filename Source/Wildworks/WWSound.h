#pragma once

#include "CoreMinimal.h"

class UAudioComponent;
class USceneComponent;
class USoundAttenuation;
class USoundBase;

/** How far a sound carries and what the way to the ear does to it. */
enum class EWWReach : uint8
{
	Step,  // a foot, a rustle: gone in 35 m
	Blow,  // an axe on a trunk, a pick on rock: heard through the wood for 140 m
	Tree,  // a trunk that breaks and comes down: 320 m
	Water, // a stream: one ear on it at five metres, a whisper at fifty
	Machine, // a machine at work: its place in a hall by ear, a hum over the hill
	Count
};

/** The world's own rules for a sound: it comes from where it is made, loses its height and then its strength with the way,
 *  brings back more of the wood the further off it is, and is dulled by whatever stands between. */
USoundAttenuation* WWReach(EWWReach Reach);

/** Makes a sound at a place. What is far off is heard late, at 343 m a second. With On it stays on that thing and moves with it. */
void WWSay(const UObject* World, USoundBase* Sound, FVector At, EWWReach Reach, float Volume = 1.f, float Pitch = 1.f, USceneComponent* On = nullptr);

/** While someone speaks, wind, rain, birds and water step back: the share of their loudness that is left (UGenesisSession::WeatherTick). */
inline float WWDuck = 1.f;

/** The sound of the place itself: an open wood answers late and softly, a roof close and short. Call it when that changes. */
void WWRoom(const UObject* World, bool bRoof);

/** Dev: -wwlisten=30,8,name records what the ear hears for 8 s, from second 30, into Saved/BouncedWavFiles/name.wav, for Tools/listen.py. */
void WWListen(const UObject* World);

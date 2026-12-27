// The table of FuelRules.h by the names the game has for things. What a kiln does with it in the world is in GenesisFuel.cpp, what the player does with it in GenesisStove.
#pragma once
#include "CoreMinimal.h"

struct FWWStack;
namespace WWBurn { struct FFuel; }
namespace WWFuel
{
	const WWBurn::FFuel* Of(FName K);    // nullptr: it does not burn
	bool Burns(FName K);
	bool Dear(FName K);                  // only burns where it was put on purpose
	float Open(FName K);                 // seconds on a campfire
	float Kiln(FName K);                 // seconds in a kiln
	float Burner(FName K);               // kW seconds out of the wood generator,
	float Bio(FName K);                  // and out of the biomass burner; 0: that does not take it
	float Lies(const TArray<FWWStack>& In); // how long all of it would burn on an open fire
	const TArray<FName>& Row();          // all that burns, as the window of the kiln shows it
	const TArray<FName>& Order();        // and as a fire burns it: what flares up first, what lasts last
	const TArray<FName>& Quick();        // what goes on by itself with the quick key
}

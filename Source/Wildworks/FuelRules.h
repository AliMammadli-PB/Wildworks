// What burns, for how long, and how a kiln burns it: one table for the campfire, the kiln, the wood generator and the biomass burner.
// Standard library only, so that Tools/fuel_test.cpp can try it without the engine. The game asks through WWFuel (GenesisFuel.h).
#pragma once
#include <algorithm>
#include <cstring>

namespace WWBurn
{
	struct FFuel
	{
		const char* Item;
		float Open;   // seconds one piece burns on an open fire; the kiln and the wood generator are reckoned from it, by the log
		float Bio;    // kW seconds the biomass burner gets out of one, 0: it does not take it
		bool bQuick;  // goes on the fire by itself with the quick key, in the order of this table
		bool bDear;   // took work to make: only ever burns where it was put on purpose
	};
	// In the order in which the window of the kiln shows them. A new thing that burns is a new row, at the end.
	// Nothing burns longer for having been made into something else, but for planks: they are dry, and two logs went into one.
	inline constexpr FFuel All[] = {
		{ "Wood",    300,  720, true,  false },
		{ "Branch",  120,  360, true,  false },
		{ "Leaf",     30,  300, true,  false }, // flares up and is gone
		{ "Fiber",    45,  300, true,  false },
		{ "Plank",   450,  900, false, true  },
		{ "Rope",    135,  900, false, true  }, // its three of fibre
		{ "Coal",    600,    0, false, false },
		{ "Biomass",  90, 1500, false, false }, // its three of leaves; the biomass burner makes gas of it
		{ "Oil",     480,    0, false, true  },
		{ "Fuel",    540,    0, false, true  } };
	inline constexpr float Log = 300;        // the measure of all of them
	inline constexpr float KilnLog = 8;      // seconds a log burns in a kiln: it melts one piece of ore, as it always has
	inline constexpr float BurnerLog = 240;  // kW seconds the wood generator gets out of a log
	inline constexpr float Least = 1e-3f;    // less than this is nothing: what is left over when tenths of a second are added up

	inline constexpr float InKiln(const FFuel& F) { return F.Open * KilnLog / Log; }
	inline constexpr float InBurner(const FFuel& F) { return F.Open * BurnerLog / Log; }
	inline const FFuel* Of(const char* Item)
	{
		for (const FFuel& F : All) if (!std::strcmp(F.Item, Item)) return &F;
		return nullptr;
	}

	enum class EKiln { Out, Burns, Done };
	/** One step of a kiln. Left: seconds the piece in the fire still burns. Done: seconds the ore has been in the heat, of Takes. Draw: seconds of fuel that go in one second.
		Next() puts one more piece in and says how long it burns; 0: there is none. What is left of a piece when the last ore is out stays for the next time. */
	template<class TNext> EKiln Kiln(float& Left, float& Done, float Step, float Takes, float Draw, TNext&& Next)
	{
		EKiln Out = EKiln::Out;
		while (Step > Least)
		{
			if (Left <= Least)
			{
				const float More = Next();
				if (More <= 0) { Left = 0; break; }
				Left = More;
			}
			const float Goes = std::min(Step, std::min(Left / Draw, Takes - Done));
			Left -= Goes * Draw; Done += Goes; Step -= Goes;
			Out = EKiln::Burns;
			if (Done > Takes - Least) { Done = 0; return EKiln::Done; }
		}
		return Out;
	}
}

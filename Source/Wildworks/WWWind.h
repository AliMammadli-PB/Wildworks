#pragma once

#include "CoreMinimal.h"

/** How long an animal can keep up its flight. A deer is as fast as a running man, but only for a while: then it tires and he gains on it, and a wounded one
 *  tires sooner. It gets its breath back when it stands or grazes. It knows no actors, and was tried outside the engine too. */
struct FWWWind
{
	static constexpr float Fresh = 3.5f; // seconds at full pace
	static constexpr float Blown = 6.5f; // after so many it is down to its least
	static constexpr float Least = .72f; // the share of its pace that is left then: a deer at 650 cm/s, a man runs 900
	static constexpr float Rest = .3f;   // seconds got back for every second without running: 22 s for all of it

	float Spent = 0.f; // seconds of flight in its legs

	void Tick(float Dt, bool bRuns) { Spent = FMath::Clamp(Spent + (bRuns ? Dt : -Dt * Rest), 0.f, Blown); }
	void Hit() { Spent = FMath::Min(Blown, Spent + 2.5f); }
	/** The share of its full pace that it can run now, with so many wounds. */
	float Share(int32 Wounds) const
	{
		const float Tired = FMath::Clamp((Spent - Fresh) / (Blown - Fresh), 0.f, 1.f);
		return (1.f - (1.f - Least) * Tired) * (1.f - .06f * FMath::Min(Wounds, 3));
	}
};

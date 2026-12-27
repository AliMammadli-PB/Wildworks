// When the first half hour speaks of the two friends: nothing but the rules, without the engine, so that they can be played through on any computer
// (Tools/friends_test.cpp). What has been said is kept in the save by its name; everything else is asked of the world each second.
#pragma once

namespace WWFriends
{
	enum class ESay {None,Rest,Rauf,Smoke,Promise,Handle,Meet,Hangar,Glass,Table,Last};

	struct FNow
	{
		bool bShort=false;   // this world began with the first half of her call. A world from before knows the whole of it, and nothing here is for it
		bool bQuiet=false;   // nobody speaks, nothing is written across the screen, no window is open
		float Alone=1e6f;    // seconds since the last word of or about them
		float Still=1e6f;    // seconds since he himself last said something
		bool bTalks=true;    // he thinks aloud (a setting)
		int Age=0;
		bool bSearch=false;  // it has begun
		float Other=1e6f;    // seconds since any other voice but these: the engineer's tapes, the observatory
		float Laid=0;        // how much of his house is laid, 0..1
		bool bDusk=false;    // six in the evening or later, or before the morning
		bool bFire=false;    // he stands by a fire that burns
		bool bPick=false;    // the pickaxe is in his hand
		float House=-1;      // seconds since the house stood; below nought: there is none
		bool bPower=false;   // a generator runs
		bool bHaul=false;    // ore has come into a chest by belt
		bool bTower=false;   // he stands at the observatory
		bool bAnyPage=false; // he has read one of theirs
		bool bSnow=false;    // he knows that Rauf came down in the snow
		bool bHurt=false;    // he knows that Rauf is hurt
		bool bRest=false,bRauf=false,bSmoke=false,bPromise=false,bHandle=false,bMeet=false,bHangar=false,bGlass=false,bTable=false,bLast=false; // said before
	};

	// What is to be said now. News goes before his own thoughts; Rauf is never heard before it is known where he fell, and not before the machine works alone.
	inline ESay Next(const FNow& N)
	{
		if (!N.bShort||!N.bQuiet) return ESay::None;
		if ((N.bPower||N.bHaul)&&!N.bRest&&!N.bSnow&&N.Still>=1.5f&&N.Alone>=20) return ESay::Rest;
		if (N.bHaul&&!N.bRauf&&!N.bHurt&&(N.bRest||N.bSnow)&&N.Still>=1.5f&&N.Alone>=20) return ESay::Rauf;
		if (N.bTalks&&N.bFire&&!N.bSmoke&&N.Age<=1&&!N.bSearch&&N.Still>=1.5f) return ESay::Smoke;
		if (N.bTalks&&N.House>=0&&N.House<600&&!N.bPromise&&!N.bSearch&&N.Still>=4&&N.Alone>=180) return ESay::Promise;
		if (N.bTalks&&N.bPick&&!N.bHandle&&N.Age<=1&&!N.bSearch&&N.Still>=12&&N.Alone>=180) return ESay::Handle;
		// What the receiver kept from before the flight, a piece at a time: they fill the long hauling for the house, and the evening after it.
		// Only until he looks for them. Rauf is heard here as he was that day; where he is now is still not known.
		if (!N.bSearch&&!N.bSnow&&!N.bHurt&&!N.bAnyPage&&N.Still>=4&&N.Other>=45)
		{
			if (!N.bHangar) {if (N.Alone>=300||(N.Laid>=.1f&&N.Alone>=210)) return ESay::Hangar;}
			else if (!N.bGlass) {if (N.Alone>=300) return ESay::Glass;}
			else if (!N.bTable) {if (N.Alone>=480||(N.House>=0&&N.Alone>=300)) return ESay::Table;}
			else if (!N.bLast&&N.bDusk&&N.Alone>=(N.House>=0?300:540)) return ESay::Last;
		}
		if (N.bTower&&!N.bMeet&&!N.bAnyPage&&N.Age<5) return ESay::Meet;
		return ESay::None;
	}
	// Does the search begin? bMorning: one has come since the house stood. Whoever has a house waits for it; without one an age or the third morning opens it.
	inline bool Begins(bool bShort,int Age,bool bHouse,bool bMorning,int Mornings,bool bPage)
	{
		return bPage||Mornings>=3||(bHouse&&bMorning)||Age>=(bShort&&bHouse?3:2);
	}
}

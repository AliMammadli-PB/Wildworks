#pragma once

#include "CoreMinimal.h"

/** How an animal finds its way: it feels ahead as far as its pace asks for and leans to the free side in time, and where that does not do it looks for
 *  a way round (A*, a few places a tick, so no frame pays for all of it). It asks nothing of the world but one question, given with every call:
 *  Free(from, place, height of the ground there in and out, only the way): may it stand there, and does nothing low lie
 *  across the way from the one to the other? So trees, stones, water, walls and belts count as soon as they are there, and no navigation mesh has to be built again round an
 *  island that plants its wood as one walks. It knows no actors, and was tried outside the engine too. */
struct FWWGuide
{
	/** One moment of turning and gathering speed. Aside: how far to the side its way lies (degrees). It turns no faster than its feet can hold the ground
	 *  at that pace (Grip, cm/s2) nor than Quick, begins and ends the turn softly, and slows down for a way that lies to the side or behind. */
	static void Turn(float Aside, float Dt, float Want, float Gain, float Grip, float Quick, float& Spin, float& Pace)
	{
		const float Hold = FMath::Clamp(float(FMath::RadiansToDegrees(double(Grip / FMath::Max(Pace, 60.f)))), 45.f, Quick), Off = FMath::Abs(Aside);
		Want *= Off < 30.f ? 1.f : FMath::Max(.22f, 1.f - (Off - 30.f) / 90.f);
		Spin += (FMath::Clamp(Aside * 5.f, -Hold, Hold) - Spin) * FMath::Min(1.f, Dt * 9.f);
		const float Step = Gain * Dt * (Want < Pace ? 1.4f : 1.f);
		Pace += FMath::Clamp(Want - Pace, -Step, Step);
	}

	// ---- what the last look said
	bool bHold = false;  // it thinks: a calm animal stands still for that
	bool bLost = false;  // there is no way to the goal, nor nearer to it: think of another
	float Clear = 1.e6f; // how far it is free straight before its nose, cm
	int32 Tests = 0;     // places asked about so far (dev)

	void Drop() { Route.Reset(); bSeek = bPart = bHold = bLost = false; Skirt = 0.f; Tries = 0; Rest = 0.f; }
	bool Led() const { return !Route.IsEmpty(); }

	/** The pace at which it can still turn off or stop before what stands in front of it. */
	float Safe(float Want, float Gain) const { return FMath::Min(Want, FMath::Max(130.f, float(FMath::Sqrt(double(1.6f * Gain * FMath::Max(0.f, Clear - 45.f)))))); }

	/** Which way to go now (degrees), from At, facing Yaw, to Goal at this pace. Driven: it runs or hunts, its goal moves, and it does not stop to think.
	 *  Cell: how fine it looks. Budget: places it may still ask about in this frame. */
	template <class TFree> float Lead(const FVector& At, float Yaw, const FVector& Goal, float Pace, float Dt, bool bDriven, float Cell, int32& Budget, TFree&& Free)
	{
		bLost = false;
		const FVector2D Here(At.X, At.Y), Want(Goal.X, Goal.Y);
		Rest = FMath::Max(0.f, Rest - Dt);
		if ((Age += Dt) > (bDriven ? 3.f : 40.f)) { Route.Reset(); bPart = false; }
		if (!bDriven && Led() && FVector2D::Distance(Want, Meant) > 400.) { Route.Reset(); bPart = false; } // whom it follows has gone on
		while (!Route.IsEmpty() && FVector2D::Distance(Route[0], Here) < 60.f + Pace * .14f)
		{
			Route.RemoveAt(0);
			if (Route.IsEmpty() && bPart) { bPart = false; bLost = !bDriven; } // as near as it could come
		}
		const FVector2D Aim = Route.IsEmpty() ? Want : Route[0];
		const double Gap = FVector2D::Distance(Aim, Here);

		if ((Sense -= Dt) <= 0.f)
		{
			Sense = .1f;
			Feel(At, Aim, FMath::Min(double(FMath::Clamp(Pace * .6f, 150.f, 560.f)), Gap), Budget, Free);
			const double Reach = FMath::Clamp(Pace * .6f, 150.f, 560.f), Nose = FMath::DegreesToRadians(double(Yaw));
			Clear = float(Walk(At, Nose, Reach, Budget, Free));
			if (Clear >= Reach) Clear = 1.e6f;
		}
		// It has been trying for a while and is still in the same place.
		if ((Since += Dt) > 1.2f)
		{
			if (FVector2D::Distance(Mark, Here) < 45.f && Gap > 90.f && !bSeek) bShut = true;
			else Tries = 0;
			Mark = Here; Since = 0.f;
		}
		if ((bShut || (!bDriven && Skirt != 0.f && Route.IsEmpty())) && !bSeek && Rest <= 0.f)
		{
			if (++Tries > 4 && !bDriven) { Tries = 0; bLost = true; }
			else Seek(At, Want, Cell);
			Rest = 1.f;
		}
		if (bSeek) Step(Budget, Free);
		bHold = bSeek && !bDriven;
		bShut = bShut && bSeek;
		return float(FMath::RadiansToDegrees(FMath::Atan2(Aim.Y - Here.Y, Aim.X - Here.X))) + Skirt;
	}

private:
	struct FSpot { float Z = 0.f, Cost = 0.f; FIntPoint From = FIntPoint(0, 0); bool bFree = false, bEdge = false, bDone = false, bIn = false; };
	struct FNext { float Rank; FIntPoint At; bool operator<(const FNext& B) const { return Rank < B.Rank; } };
	static constexpr double Far = 2600.; // how far round itself it looks for a way, cm
	static constexpr int32 Most = 1600;  // places, then it takes the nearest it found

	TArray<FVector2D> Route;
	TMap<FIntPoint, FSpot> Spots;
	TArray<FNext> Heap;
	FVector2D Origin = FVector2D(0, 0), End = FVector2D(0, 0), Meant = FVector2D(0, 0), Mark = FVector2D(0, 0);
	FIntPoint Best = FIntPoint(0, 0);
	double Size = 100., Nearest = 0., Whole = 0.;
	float Skirt = 0.f, Side = 1.f, Sense = 0.f, Age = 0.f, Since = 0.f, Rest = 0.f;
	int32 Asked = 0, Tries = 0;
	bool bSeek = false, bShut = false, bPart = false, bInIt = false;

	// How far it is free along a line, at most Run.
	template <class TFree> double Walk(const FVector& At, double A, double Run, int32& Budget, TFree&& Free)
	{
		double Got = 0., Z = At.Z;
		FVector From(At.X, At.Y, At.Z);
		for (double D = FMath::Min(bInIt ? 110. : 70., Run);; D = FMath::Min(D + 70., Run))
		{
			double Next = Z;
			++Tests; --Budget;
			const FVector2D To(At.X + FMath::Cos(A) * D, At.Y + FMath::Sin(A) * D);
			if (!Free(From, To, Next, false) || FMath::Abs(Next - Z) > 110.) break;
			Got = D; Z = Next; From = FVector(To.X, To.Y, Next);
			if (D >= Run) break;
		}
		return Got;
	}
	// The nearest free course to the one it wants; it keeps to the side it has begun with.
	template <class TFree> void Feel(const FVector& At, const FVector2D& Aim, double Reach, int32& Budget, TFree&& Free)
	{
		const double Way = FMath::Atan2(Aim.Y - At.Y, Aim.X - At.X);
		double Longest = 0.; float Pick = 0.f;
		bShut = false;
		double Floor = At.Z;
		++Tests; --Budget;
		bInIt = !Free(At, FVector2D(At.X, At.Y), Floor, false); // its flank touches something: only what lies beyond that counts
		for (const float Off : { 0.f, 18.f, 36.f, 56.f, 80.f, 105.f }) for (const float On : { Side, -Side })
		{
			if (Off == 0.f && On != Side) continue;
			const double Run = Off > 60.f ? FMath::Min(Reach, 200.) : Reach, A = Way + FMath::DegreesToRadians(Off * On);
			const double Got = Walk(At, A, Run, Budget, Free);
			if (Got >= Run) { Skirt = Off * On; Side = Off == 0.f ? Side : On; return; }
			if (Got > Longest + 40.) { Longest = Got; Pick = Off * On; }
		}
		Skirt = Pick; // nothing is free all the way: along the longest, and look for a way
		bShut = true;
	}

	void Seek(const FVector& At, const FVector2D& To, float Cell)
	{
		Spots.Reset(); Heap.Reset();
		Meant = To; Size = Cell; Origin = FVector2D(At.X, At.Y); Asked = 0; Best = FIntPoint(0, 0); bSeek = true;
		const FVector2D Way = To - Origin;
		Whole = FMath::Max(1., FMath::Sqrt(Way.X * Way.X + Way.Y * Way.Y));
		End = Whole > Far ? Origin + Way * (Far / Whole) : To;
		Nearest = FVector2D::Distance(Origin, End);
		FSpot& First = Spots.Add(FIntPoint(0, 0));
		First.Z = float(At.Z); First.bFree = First.bIn = true;
		Heap.HeapPush(FNext{ float(Nearest), FIntPoint(0, 0) });
	}
	FVector2D Place(FIntPoint C) const { return FVector2D(Origin.X + C.X * Size, Origin.Y + C.Y * Size); }
	template <class TFree> bool Ask(FIntPoint C, float Z, int32& Budget, TFree&& Free)
	{
		if (const FSpot* Known = Spots.Find(C)) return Known->bFree;
		double Out = Z;
		++Tests; ++Asked; --Budget;
		const FVector2D To = Place(C);
		const bool bYes = Free(FVector(To.X, To.Y, Z), To, Out, false); // the place by itself; the way there is asked for in Step
		FSpot& New = Spots.Add(C);
		New.bFree = bYes; New.Z = float(Out);
		return bYes;
	}
	template <class TFree> void Step(int32& Budget, TFree&& Free)
	{
		const FIntPoint Last(FMath::RoundToInt32((End.X - Origin.X) / Size), FMath::RoundToInt32((End.Y - Origin.Y) / Size));
		while (Budget > 0)
		{
			if (Heap.IsEmpty() || Asked > Most) { Finish(false); return; }
			FNext Now;
			Heap.HeapPop(Now);
			const FSpot Here = Spots[Now.At];
			if (Here.bDone) continue;
			Spots[Now.At].bDone = true;
			const double Left = FVector2D::Distance(Place(Now.At), End);
			if (Left < Nearest - 1.) { Nearest = Left; Best = Now.At; }
			const FSpot* There = Spots.Find(Last); // the goal itself may lie in a stone: then a free place next to it will do
			if (Left < Size * (There && !There->bFree ? 2.6 : .8)) { Best = Now.At; Finish(true); return; }
			bool Open[3][3] = {};
			for (int32 Slant = 0; Slant < 2; Slant++) for (int32 Y = -1; Y <= 1; Y++) for (int32 X = -1; X <= 1; X++)
			{
				if (FMath::Abs(X) + FMath::Abs(Y) != Slant + 1) continue;
				if (Slant && !(Open[1][X + 1] && Open[Y + 1][1])) continue; // not between two things that touch at the corner
				const FIntPoint C(Now.At.X + X, Now.At.Y + Y);
				if (FVector2D::Distance(Place(C), Origin) > Far * 1.25 || !Ask(C, Here.Z, Budget, Free)) continue;
				FSpot& Next = Spots[C];
				const double Long = Size * (Slant ? 1.4142 : 1.), Rise = FMath::Abs(Next.Z - Here.Z);
				if (Rise > Long * 1.2) continue;
				Open[Y + 1][X + 1] = true;
				const float Cost = float(Here.Cost + Long + Rise * 1.5);
				if (Next.bDone || (Next.bIn && Next.Cost <= Cost)) continue;
				const FVector2D A = Place(Now.At), B = Place(C);
				double Out = Next.Z;
				--Budget;
				if (!Free(FVector(A.X, A.Y, Here.Z), B, Out, true)) // a belt or a sill between two free places
				{
					Next.bEdge = Spots[Now.At].bEdge = true; Open[Y + 1][X + 1] = false;
					continue;
				}
				Next.Cost = Cost; Next.From = Now.At; Next.bIn = true;
				Heap.HeapPush(FNext{ float(Cost + 1.25 * FVector2D::Distance(Place(C), End)), C });
			}
		}
	}
	void Finish(bool bThere)
	{
		bSeek = false; Route.Reset(); Age = 0.f; Sense = 0.f; Mark = Origin; Since = 0.f;
		const bool bNearer = Nearest < FVector2D::Distance(Origin, End) - Size * 1.5;
		bPart = !bThere;
		if (!bThere && !bNearer) { bPart = false; bLost = true; Skirt = 0.f; return; }
		TArray<FIntPoint> Back;
		for (FIntPoint C = Best; C != FIntPoint(0, 0); C = Spots[C].From) Back.Add(C);
		// The corners only: from each the farthest place that is seen across free ground.
		auto Seen = [&](FIntPoint A, FIntPoint B)
		{
			const int32 N = 2 * FMath::Max(FMath::Abs(B.X - A.X), FMath::Abs(B.Y - A.Y));
			for (int32 I = 1; I < N; I++) for (const double Wide : { -.3, .3 })
			{
				const double T = double(I) / N, X = A.X + (B.X - A.X) * T, Y = A.Y + (B.Y - A.Y) * T;
				const FSpot* S = Spots.Find(FIntPoint(FMath::RoundToInt32(X + Wide * (B.Y - A.Y) / (N * .5)), FMath::RoundToInt32(Y - Wide * (B.X - A.X) / (N * .5))));
				if (!S || !S->bFree || S->bEdge) return false;
			}
			return true;
		};
		FIntPoint From(0, 0);
		for (int32 I = Back.Num() - 1; I >= 0;)
		{
			int32 J = I;
			while (J > 0 && Seen(From, Back[J - 1])) J--;
			From = Back[J];
			Route.Add(Place(From));
			I = J - 1;
		}
		Skirt = 0.f;
	}
};

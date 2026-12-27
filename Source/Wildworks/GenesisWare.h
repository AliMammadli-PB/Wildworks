#pragma once
// What the windows of the pack, the chest and the kiln are drawn with. Their frames, cells, buttons and signs are pictures made in Blender
// (Art/blender/pack_ui.py, brought in by Tools/interface_import.py); where one is missing, plain boxes and lines stand in.
#include "GenesisPaint.h"

struct FGXWare
{
	FGXPaint P;
	TFunction<UTexture2D*(FName)> Art; // UGenesisSession::Pictured
	FGXWare(AWWHUD& On, float Wide, float Scale, TFunction<UTexture2D*(FName)> From) : P(On, Wide, Scale), Art(MoveTemp(From)) {}

	void Frame(float X, float Y, float Wide, float High, const FLinearColor& V) { P.Rim(FBox2D(FVector2D(X, Y), FVector2D(X + Wide, Y + High)), 2, V); }
	/** A picture whose corners keep their size: Edge is their part of its width and of its height, Thick how wide they are drawn. Its cuts fall on whole pixels. */
	bool Nine(FName Name1, float X, float Y, float Wide, float High, float EdgeU, float EdgeV, float Thick, float Alpha = 1)
	{
		UTexture2D* T = Art(Name1);
		if (!T) return false;
		const float K = P.K, D = FMath::Min(Thick, FMath::Min(Wide, High) / 2);
		const float Xs[] = { X, X + D, X + Wide - D, X + Wide }, Ys[] = { Y, Y + D, Y + High - D, Y + High };
		const float Us[] = { 0, EdgeU, 1 - EdgeU, 1 }, Vs[] = { 0, EdgeV, 1 - EdgeV, 1 };
		for (int32 I = 0; I < 3; I++)
			for (int32 J = 0; J < 3; J++)
			{
				const float X0 = FMath::RoundToFloat(Xs[I] * K), X1 = FMath::RoundToFloat(Xs[I + 1] * K), Y0 = FMath::RoundToFloat(Ys[J] * K), Y1 = FMath::RoundToFloat(Ys[J + 1] * K);
				if (X1 > X0 && Y1 > Y0) P.H.DrawTexture(T, X0, Y0, X1 - X0, Y1 - Y0, Us[I], Vs[J], Us[I + 1] - Us[I], Vs[J + 1] - Vs[J], FLinearColor(1, 1, 1, Alpha));
			}
		return true;
	}
	/** One of the signs, round X and Y. */
	void Sign(FName Name1, float X, float Y, float Size, float Alpha = 1, bool bTurned = false)
	{
		const float K = P.K;
		if (UTexture2D* T = Art(Name1)) P.H.DrawTexture(T, (X - Size / 2) * K, (Y - Size / 2) * K, Size * K, Size * K, bTurned ? 1 : 0, 0, bTurned ? -1 : 1, 1, FLinearColor(1, 1, 1, Alpha));
	}
	/** The window itself, 1700 by 860 or narrower: in three columns or in two halves. */
	void Window(float X, float Y, float Wide, float High, bool bHalves)
	{
		const float K = P.K;
		if (UTexture2D* T = Art(bHalves ? "PackHalves" : "PackWindow")) { P.H.DrawTexture(T, X * K, Y * K, Wide * K, High * K, 0, 0, 1, 1); return; }
		P.Box(X, Y, Wide, High, GXC::Ink); P.Box(X, Y + 70, Wide, 3, GXC::Copper); Frame(X, Y, Wide, High, GXC::Line);
		for (const float At : { .287f, .64f }) if (!bHalves) P.Box(X + Wide * At, Y + 73, 2, High - 73, GXC::Line);
		if (bHalves) P.Box(X + Wide / 2, Y + 73, 2, High - 73, GXC::Line);
	}
	void Heading(const FString& Says, float X, float Y, float Most) { P.Squeeze(Says, X, Y, 21, Most, GXC::Text); }
	/** A cell, framed. */
	void Cell(float X, float Y, float Wide, float High, bool bLit, bool bChosen = false)
	{
		if (Nine(bChosen ? "PackSlotOn" : bLit ? "PackSlotLit" : "PackSlot", X, Y, Wide, High, .1125f, .1125f, 14)) return;
		P.Box(X, Y, Wide, High, bChosen ? GXC::Hot : bLit ? GXC::Line : GXC::Soft);
		Frame(X, Y, Wide, High, bChosen || bLit ? GXC::Copper : GXC::Line);
	}
	/** How many, on a tag in the upper right corner of a cell. */
	void Count(int32 Many, float Right, float Top)
	{
		const FString Says = FString::FromInt(Many);
		const float Wide = FMath::Max(38.f, P.Long(Says, 19) + 18);
		if (!Nine("PackTag", Right - Wide - 3, Top + 3, Wide, 27, .15f, .3f, 7)) P.Box(Right - Wide - 3, Top + 3, Wide, 27, GXC::Copper);
		P.Write(Says, Right - Wide / 2 - 3, Top + 16.5f, 19, GXC::OnEmber, nullptr, 1);
	}
	enum class ELook : uint8 { Plain, Main, Red };
	/** Its face alone. Only one button of a window is the main one. */
	void Face(float X, float Y, float Wide, float High, bool bLit, ELook Look = ELook::Plain)
	{
		const FName Of = Look == ELook::Main ? "PackKeyMain" : Look == ELook::Red ? "PackKeyRed" : bLit ? "PackKeyLit" : "PackKey";
		if (Nine(Of, X, Y, Wide, High, .125f, .125f, 14)) { if (bLit && Look != ELook::Plain) P.Box(X + 4, Y + 4, Wide - 8, High - 8, FLinearColor(1, 1, 1, .13f)); return; }
		P.Box(X, Y, Wide, High, Look == ELook::Main ? GXC::Copper : Look == ELook::Red ? GXC::Red : bLit ? GXC::Line : GXC::Soft);
		Frame(X, Y, Wide, High, bLit || Look == ELook::Main ? GXC::Copper : GXC::Line);
	}
	/** A button: its sign and its word stand together in the middle of it. */
	void Button(FName Of, const FString& Says, float X, float Y, float Wide, float High, bool bLit, ELook Look = ELook::Plain, float Px = 19, float SignSize = 0, const FLinearColor& Tint = GXC::Text)
	{
		Face(X, Y, Wide, High, bLit, Look);
		const TCHAR* Weight = Look == ELook::Main ? TEXT("SemiBold") : nullptr;
		if (Weight) Px *= 1.2f; // its letters are narrow
		const float Size = Of.IsNone() ? 0 : SignSize > 0 ? SignSize : High * .74f, Gap = Of.IsNone() ? 0 : 8;
		const float Most = Wide - 24 - Size - Gap, Long1 = FMath::Min(Most, P.Long(Says, Px, Weight)), X0 = X + (Wide - Size - Gap - Long1) / 2;
		if (!Of.IsNone()) Sign(Of, X0 + Size / 2, Y + High / 2, Size);
		P.Squeeze(Says, X0 + Size + Gap, Y + High / 2, Px, Most, Look == ELook::Main ? GXC::OnEmber : Tint, Weight);
	}
	/** Which page of how many, between the arrows back and on. The one that leads nowhere is faint. */
	void Leaf(int32 Now, int32 All, float X, float Y, float Wide, float High, bool bLit)
	{
		Face(X, Y, Wide, High, bLit);
		P.Write(FString::Printf(TEXT("%d / %d"), Now, All), X + Wide / 2, Y + High / 2, 19, GXC::Text, nullptr, 1);
		const float Size = FMath::Min(38.f, High * .72f);
		Sign("PackSignOn", X + 14 + Size / 2, Y + High / 2, Size, Now > 1 ? 1 : .3f, true); Sign("PackSignOn", X + Wide - 14 - Size / 2, Y + High / 2, Size, Now < All ? 1 : .3f);
	}
	/** The page after a click on that button: its left half goes back, its right half on. Counted from 0. */
	static int32 Turned(int32 Now, int32 All, float Click, float X, float Wide)
	{
		return FMath::Clamp(Now + (Click < X + Wide / 2 ? -1 : 1), 0, FMath::Max(0, All - 1));
	}
	/** How much of something is used up. */
	void Bar(float X, float Y, float Wide, float High, float Part, const FLinearColor& V = GXC::Copper)
	{
		P.Box(X, Y, Wide, High, GXC::Hex(0x05090B)); P.Box(X, Y, Wide * FMath::Clamp(Part, 0.f, 1.f), High, V);
	}
	/** "Room 345 / 400" and a bar of it, from X on, Wide in all; or, without a limit, the word for that. */
	void Room(const FString& Word, int32 Now, int32 Most, const FString& Endless1, float X, float Y, float Wide)
	{
		const bool bOver = Now > Most;
		float At = X + P.Write(Word, X, Y, 18, GXC::Muted) + 8;
		if (!Endless1.IsEmpty()) { P.Write(Endless1, At, Y, 18, GXC::Text); return; }
		At += P.Write(FString::Printf(TEXT("%d / %d"), Now, Most), At, Y, 18, bOver ? GXC::Red : GXC::Text) + 20;
		if (X + Wide - At > 40) Bar(At, Y - 5, X + Wide - At, 10, float(Now) / FMath::Max(1, Most), bOver ? GXC::Red : GXC::Copper);
	}
	/** What the mouse is on, in words beside it. */
	void Tip(const FString& Says, float X, float Y)
	{
		const float Wide = P.Long(Says, 18) + 24, X0 = FMath::Min(X + 22, P.W - Wide - 8);
		P.Box(X0, Y + 20, Wide, 34, GXC::Hex(0x0B1114, .97f)); Frame(X0, Y + 20, Wide, 34, GXC::Copper); P.Write(Says, X0 + 12, Y + 37, 18, GXC::Text);
	}
};

/** The menu beside a thing (GenesisPackMenu.cpp), in 1080-high units: what it is, a bar for how many, four amounts to jump to, and what can be done, row under row. */
struct FGXPackMenuLay
{
	static constexpr float Wide = 372;
	float X, Y, High;
	FGXPackMenuLay(FVector2D At, int32 Rows, float W)
	{
		High = 222 + 66 * Rows + 14;
		const float Beside = float(At.X) - Wide - 6;
		X = FMath::Min(Beside >= 10 ? Beside : float(At.X) + 150, W - Wide - 10);
		Y = FMath::Clamp(float(At.Y) - 12, 10.f, 1070 - High);
	}
	bool In(float PX, float PY) const { return PX >= X && PX < X + Wide && PY >= Y && PY < Y + High; }
	float GrooveX() const { return X + 78; }
	float GrooveW() const { return Wide - 156; }
	FBox2D Step(bool bMore) const { return Made(bMore ? X + Wide - 66 : X + 20, Y + 102, 46, 46); }
	FBox2D Jump(int32 I) const { return Made(X + 20 + 84.5f * I, Y + 162, 78.5f, 44); }
	FBox2D Row(int32 I) const { return Made(X + 20, Y + 222 + 66 * I, Wide - 40, 58); }
	static FBox2D Made(float X0, float Y0, float Wide1, float High1) { return FBox2D(FVector2D(X0, Y0), FVector2D(X0 + Wide1, Y0 + High1)); }
	static bool On(const FBox2D& B, float PX, float PY) { return PX >= B.Min.X && PX < B.Max.X && PY >= B.Min.Y && PY < B.Max.Y; }
	/** How many the bar says when it is held at PX. */
	int32 Many(float PX, int32 Most) const { return Most <= 1 ? Most : 1 + FMath::RoundToInt32(FMath::Clamp((PX - GrooveX() - 6) / (GrooveW() - 12), 0.f, 1.f) * (Most - 1)); }
};

// The window of a chest, and of the kiln. In 1080-high units, the size of the craft window. Two halves of five by four cells, a row of buttons under them.
struct FChestLay
{
	float L, T, Wd, H, Half, Pitch, S;
	int32 Fuels; // in the row of a kiln (FGXStove); a chest and the electric smelter have none
	explicit FChestLay(float W, int32 Fuels1 = 0) : Fuels(Fuels1)
	{
		Wd = FMath::Min(1700.f, W - 60); L = (W - Wd) / 2; T = 110; H = 860; S = Wd / 1700;
		Half = 797 * S; Pitch = 161 * S;
	}
	static constexpr float CellHigh = 134, FootY = 724, FootH = 108;
	float Left(bool bPack) const { return L + (bPack ? 874 : 32) * S; }
	FVector2D Cell(int32 I, bool bPack) const { return FVector2D(Left(bPack) + Pitch * (I % 5), T + 140 + 142 * (I / 5)); }
	float Page(bool bPack) const { return Left(bPack) + Half - 150; } // the page button, beside the room
	FBox2D Bin() const { return FGXPackMenuLay::Made(Left(true) + Half - 142 * S, T + FootY, 142 * S, FootH); }
	/** The buttons below: 0 take all, 1 sort the chest, 2 lay in, 3 sort the pack. The kiln has no use for the second. */
	FBox2D Foot(int32 I, bool bKiln) const
	{
		const float W1 = I == 0 && bKiln ? Half : I < 2 ? Half / 2 - 4 : (Half - 142 * S) / 2 - 8;
		return FGXPackMenuLay::Made(Left(I > 1) + (I % 2) * (W1 + 8), T + FootY, W1, FootH);
	}
	// 0..19 a cell of the chest, 100..119 of the pack, 200 and 201 their page buttons,
	// 310 take all, 311 lay in what is there already, 312 and 313 sort, 320 the bin, 400 close, 500 beside the window, -1 nothing
	// In a kiln or a smelter 30 and up: what it can make, of which there are so many. In a kiln 10 and up: its fuels.
	int32 Hit(float X, float Y, bool bKiln, int32 Choices = 0) const
	{
		if (X < L || X > L + Wd || Y < T || Y > T + H) return 500;
		if (Y < T + 70) return X > L + Wd - 74 ? 400 : -1;
		if (FGXPackMenuLay::On(Bin(), X, Y)) return 320;
		static constexpr int32 Ids[] = { 310, 312, 311, 313 };
		for (int32 I = 0; I < 4; I++) if (!(bKiln && I == 1) && FGXPackMenuLay::On(Foot(I, bKiln), X, Y)) return Ids[I];
		for (int32 Side = bKiln ? 1 : 0; Side < 2; Side++)
		{
			const float DX = X - Left(Side == 1), DY = Y - T - 140;
			if (DX < 0 || DX >= Half) continue;
			if (DY >= 0 && DY < 568) return Side * 100 + int32(DY / 142) * 5 + FMath::Min(4, int32(DX / Pitch));
			if (Y >= T + 94 && Y < T + 130 && DX >= Half - 150) return 200 + Side;
		}
		if (bKiln) for (int32 I = 0; I < 3; I++) if (FGXPackMenuLay::On(Place(I), X, Y)) return I;
		for (int32 I = 0; I < Fuels; I++) if (FGXPackMenuLay::On(FuelCell(I), X, Y)) return 10 + I;
		for (int32 I = 0; I < Choices; I++) if (FGXPackMenuLay::On(Choice(I, Choices), X, Y)) return 30 + I;
		return -1;
	}
	/** Above the three places of a kiln: one key for each thing it can make. */
	FBox2D Choice(int32 I, int32 Of) const
	{
		const float Wide = FMath::Min(260.f, (Half - 8 * (Of - 1)) / FMath::Max(1, Of));
		return FGXPackMenuLay::Made(Left(false) + I * (Wide + 8), T + 82, Wide, 56);
	}
	// The kiln has three places on its side instead of cells: 0 what is smelted, 1 what it burns, 2 what is done.
	FBox2D Place(int32 I) const
	{
		const bool bRow = Fuels > 0; // the row of fuels takes its height from them
		const float Size = (I < 2 ? 170 : 190) - (bRow ? 20 : 0), X = I < 2 ? Left(false) : Left(false) + Half - Size, Y = T + (I == 0 ? (bRow ? 180 : 176) : I == 1 ? (bRow ? 396 : 440) : (bRow ? 262 : 294));
		return FGXPackMenuLay::Made(X, Y, Size, Size);
	}
	float Hearth() const { return T + (Fuels ? 346 : 390); } // the middle of the picture between them
	float FuelY() const { return T + 602; }
	FBox2D FuelCell(int32 I) const
	{
		const float Pitch1 = FMath::Min(104.f, Half / FMath::Max(1, Fuels));
		return FGXPackMenuLay::Made(Left(false) + I * Pitch1, FuelY(), Pitch1 - 6, 106);
	}
};

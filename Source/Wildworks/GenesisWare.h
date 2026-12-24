#pragma once
// What the windows of the pack, the bench and the chest are drawn with: cells, rows and buttons in the look of the menus (GenesisPaint.h).
#include "GenesisPaint.h"

struct FGXWare
{
	FGXPaint P;
	FGXWare(AWWHUD& On, float Wide, float Scale) : P(On, Wide, Scale) {}

	void Heading(const FString& Says, float X, float Y, float Most) { P.Squeeze(Says, X, Y, 34, Most, GXC::Text, TEXT("SemiBold")); }
	/** A cell or a row. The chosen one glows and has a bar at its left edge. */
	void Cell(float X, float Y, float Wide, float High, bool bLit, bool bChosen = false)
	{
		P.Box(X, Y, Wide, High, bChosen ? GXC::Glow : bLit ? GXC::Hex(0xFFFFFF, .13f) : GXC::Hex(0xFFFFFF, .06f));
		if (bChosen) P.Box(X, Y, 4, High, GXC::Copper);
	}
	/** How many, in the lower right corner of a cell. */
	void Count(const FString& Many, float Right, float Bottom, const FLinearColor& Tint)
	{
		P.Box(Right - P.Long(Many, 22, TEXT("SemiBold")) - 12, Bottom - 30, P.Long(Many, 22, TEXT("SemiBold")) + 12, 30, GXC::Panel);
		P.Write(Many, Right - 6, Bottom - 15, 22, Tint, TEXT("SemiBold"), 2);
	}
	/** Only one button of a window is the main one. A key, if it has one, stands before the words. */
	void Button(const FString& Says, float X, float Y, float Wide, float High, bool bLit, bool bMain = false, const FString& Key = FString(), const FLinearColor& Tint = GXC::Text)
	{
		P.Box(X, Y, Wide, High, bMain ? (bLit ? GXC::Hex(0xFFA25E) : GXC::Copper) : bLit ? FLinearColor(1, 1, 1, .17f) : GXC::Dim);
		float From = X + 16;
		if (!Key.IsEmpty()) From += P.Cap(Key, From, Y + High / 2, false, 28) + 12;
		const float Most = X + Wide - 12 - From;
		if (Key.IsEmpty()) P.Squeeze(Says, X + Wide / 2, Y + High / 2, 20, Most, bMain ? GXC::OnEmber : Tint, nullptr, 1);
		else P.Squeeze(Says, From, Y + High / 2, 20, Most, bMain ? GXC::OnEmber : Tint);
	}
	/** Which page of how many, between the arrows back and on. The one that leads nowhere is faint. */
	void Leaf(int32 Now, int32 All, float X, float Y, float Wide, float High, bool bLit)
	{
		Cell(X, Y, Wide, High, bLit);
		P.Write(FString::Printf(TEXT("%d / %d"), Now, All), X + Wide / 2, Y + High / 2, 20, bLit ? GXC::Text : GXC::Smoky, nullptr, 1);
		for (int32 Way = 0; Way < 2; Way++)
		{
			const float At = Way ? X + Wide - 38 : X + 10;
			P.Cap(Way ? TEXT("Right") : TEXT("Left"), At, Y + High / 2, false, 28);
			if (Way ? Now >= All : Now <= 1) P.Box(At, Y + High / 2 - 14, 28, 28, GXC::Hex(0x0B1114, .72f));
		}
	}
	/** The page after a click on that button: its left half goes back, its right half on. Counted from 0. */
	static int32 Turned(int32 Now, int32 All, float Click, float X, float Wide)
	{
		return FMath::Clamp(Now + (Click < X + Wide / 2 ? -1 : 1), 0, FMath::Max(0, All - 1));
	}
	/** A box that is ticked or not. X is its right edge. */
	void Tick(float X, float Y, bool bOn)
	{
		const FBox2D B(FVector2D(X - 24, Y - 12), FVector2D(X, Y + 12));
		if (!bOn) { P.Rim(B, 2, GXC::Hex(0x6D8085)); return; }
		P.Box(B, GXC::Copper);
		P.Pen.Line(FVector2D(X - 19, Y), FVector2D(X - 14, Y + 5), 3, GXC::OnEmber, GXC::OnEmber); P.Pen.Line(FVector2D(X - 14, Y + 5), FVector2D(X - 5, Y - 5), 3, GXC::OnEmber, GXC::OnEmber); P.Pen.Flush();
	}
	void Cross(float X, float Y, bool bLit)
	{
		const FLinearColor& V = bLit ? GXC::Text : GXC::Smoky;
		P.Pen.Line(FVector2D(X - 9, Y - 9), FVector2D(X + 9, Y + 9), 2.5, V, V); P.Pen.Line(FVector2D(X - 9, Y + 9), FVector2D(X + 9, Y - 9), 2.5, V, V); P.Pen.Flush();
	}
};

// The window of a chest, and of the kiln. In 1080-high units, the size of the craft window. Two halves of five by four cells, a row of buttons under them.
struct FChestLay
{
	float L, T, Wd, H, Half, Pitch;
	explicit FChestLay(float W)
	{
		Wd = FMath::Min(1700.f, W - 60); L = (W - Wd) / 2; T = 110; H = 860;
		Half = Wd / 2 - 40; Pitch = Half / 5;
	}
	float Left(bool bPack) const { return bPack ? L + Wd / 2 + 16 : L + 24; }
	FVector2D Cell(int32 I, bool bPack) const { return FVector2D(Left(bPack) + Pitch * (I % 5), T + 130 + 140 * (I / 5)); }
	float Wide() const { return (Wd - 484) / 2; } // each of the two long buttons
	// 0..19 a cell of the chest, 100..119 of the pack, 200 and 201 their page buttons, 300..303 how many,
	// 310 take all, 311 lay in what is there already, 400 close, 500 beside the window, -1 nothing
	int32 Hit(float X, float Y) const
	{
		if (X < L || X > L + Wd || Y < T || Y > T + H) return 500;
		if (Y < T + 70) return X > L + Wd - 74 ? 400 : -1;
		for (int32 Side = 0; Side < 2; Side++)
		{
			const float DX = X - Left(Side == 1), DY = Y - T - 130;
			if (DX < 0 || DX >= Half) continue;
			if (DY >= 0 && DY < 560) return Side * 100 + int32(DY / 140) * 5 + FMath::Min(4, int32(DX / Pitch));
			if (Y >= T + 696 && Y < T + 742 && DX >= Half - 158) return 200 + Side;
		}
		if (Y < T + 764 || Y >= T + 834) return -1;
		if (X >= L + 24 && X < L + 440) return 300 + int32((X - L - 24) / 104);
		if (X >= L + 460 && X < L + 460 + Wide() - 8) return 310;
		if (X >= L + 460 + Wide() && X < L + 460 + 2 * Wide()) return 311;
		return -1;
	}
	// The kiln has three places on its side instead of cells: 0 what is smelted, 1 what it burns, 2 what is done.
	FBox2D Place(int32 I) const
	{
		const float X = I < 2 ? L + 24 : L + 24 + Half - 8 - 190, Y = I == 0 ? T + 176 : I == 1 ? T + 454 : T + 306, Size = I < 2 ? 170 : 190;
		return FBox2D(FVector2D(X, Y), FVector2D(X + Size, Y + Size));
	}
	int32 HitKiln(float X, float Y) const
	{
		if (X >= L + Wd / 2 || Y >= T + 750 || X < L || Y < T + 70) return Hit(X, Y);
		for (int32 I = 0; I < 3; I++)
			if (const FBox2D B = Place(I); X >= B.Min.X && X < B.Max.X && Y >= B.Min.Y && Y < B.Max.Y) return I;
		return -1;
	}
};

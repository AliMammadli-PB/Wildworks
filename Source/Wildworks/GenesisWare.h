#pragma once
// What the windows of the chest and the kiln are drawn with, in the look of the craft window: frames, number tags and an orange line under the title.
#include "GenesisPaint.h"

struct FGXWare
{
	FGXPaint P;
	FGXWare(AWWHUD& On, float Wide, float Scale) : P(On, Wide, Scale) {}

	void Frame(float X, float Y, float Wide, float High, const FLinearColor& V) { P.Rim(FBox2D(FVector2D(X, Y), FVector2D(X + Wide, Y + High)), 2, V); }
	/** The window itself: its ground, the line under the title and the frame. */
	void Window(float X, float Y, float Wide, float High)
	{
		P.Box(X, Y, Wide, High, GXC::Ink); P.Box(X, Y + 70, Wide, 3, GXC::Copper); Frame(X, Y, Wide, High, GXC::Line);
	}
	void Heading(const FString& Says, float X, float Y) { P.H.Text(Says, X, Y - 14, GXC::Text, 1.1f); }
	/** A cell or a row, framed. */
	void Cell(float X, float Y, float Wide, float High, bool bLit, bool bChosen = false)
	{
		P.Box(X, Y, Wide, High, bChosen ? GXC::Hot : bLit ? GXC::Line : GXC::Soft);
		Frame(X, Y, Wide, High, bChosen || bLit ? GXC::Copper : GXC::Line);
	}
	/** How many, on a tag in the upper right corner of a cell; red when no more of it can be carried. */
	void Count(int32 Many, float Right, float Top, bool bFull = false)
	{
		const FString Says = FString::FromInt(Many);
		const float Wide = FMath::Max(50.f, P.Long(Says, 20) * 1.1f + 14);
		P.Box(Right - Wide - 2, Top + 2, Wide, 27, bFull ? GXC::Red : GXC::Copper);
		P.H.Text(Says, Right - Wide + 4, Top + 2, GXC::OnEmber, 1.04f);
	}
	/** Only one button of a window is the main one. */
	void Button(const FString& Says, float X, float Y, float Wide, float High, bool bLit, bool bMain = false)
	{
		P.Box(X, Y, Wide, High, bMain ? (bLit ? GXC::Hex(0xFFBC68) : GXC::Copper) : bLit ? GXC::Line : GXC::Soft);
		Frame(X, Y, Wide, High, bMain || bLit ? GXC::Copper : GXC::Line);
		P.Squeeze(Says, X + 18, Y + High / 2, 18, Wide - 32, bMain ? GXC::OnEmber : GXC::Text);
	}
	/** Which page of how many, between the arrows back and on. The one that leads nowhere is faint. */
	void Leaf(int32 Now, int32 All, float X, float Y, float Wide, float High, bool bLit)
	{
		P.Box(X, Y, Wide, High, bLit ? GXC::Line : GXC::Soft);
		P.Write(FString::Printf(TEXT("%d / %d"), Now, All), X + Wide / 2, Y + High / 2, 18, GXC::Text, nullptr, 1);
		P.Arrow(FVector2D(X + 20, Y + High / 2), 2, 7, Now > 1 ? GXC::Text : GXC::Hex(0x41555D)); P.Arrow(FVector2D(X + Wide - 20, Y + High / 2), 0, 7, Now < All ? GXC::Text : GXC::Hex(0x41555D));
	}
	/** The page after a click on that button: its left half goes back, its right half on. Counted from 0. */
	static int32 Turned(int32 Now, int32 All, float Click, float X, float Wide)
	{
		return FMath::Clamp(Now + (Click < X + Wide / 2 ? -1 : 1), 0, FMath::Max(0, All - 1));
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

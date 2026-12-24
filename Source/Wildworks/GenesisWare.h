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

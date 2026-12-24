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
		P.Box(X, Y, Wide, High, bChosen ? GXC::Glow : bLit ? GXC::Dim : GXC::Hair);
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
	/** Which page of how many, and the arrow to the next. */
	void Leaf(int32 Now, int32 All, float X, float Y, float Wide, float High, bool bLit)
	{
		Cell(X, Y, Wide, High, bLit);
		P.Write(FString::Printf(TEXT("%d / %d"), Now, All), X + Wide / 2 - 18, Y + High / 2, 20, bLit ? GXC::Text : GXC::Mist, nullptr, 1);
		P.Cap(TEXT("Right"), X + Wide - 10, Y + High / 2, true, 28);
	}
	void Cross(float X, float Y, bool bLit)
	{
		const FLinearColor& V = bLit ? GXC::Text : GXC::Mist;
		P.Pen.Line(FVector2D(X - 9, Y - 9), FVector2D(X + 9, Y + 9), 2.5, V, V); P.Pen.Line(FVector2D(X - 9, Y + 9), FVector2D(X + 9, Y - 9), 2.5, V, V); P.Pen.Flush();
	}
};

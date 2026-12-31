#pragma once
// What the menus are drawn with (GenesisMenu.cpp, GenesisTitle.cpp, GenesisSlots.cpp). Everything in units of a screen 1080 high.
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GenesisPen.h"
#include "GenesisSession.h"
#include "WWHUD.h"
#include "WWSettings.h"

namespace GXC
{
	inline const FLinearColor Mist = Hex(0xA3B4B6), Smoky = Mist, Panel = Hex(0x0B1114, .92f), Glow = Hex(0xF28A3C, .17f), Hair = FLinearColor(1, 1, 1, .035f), Dim = FLinearColor(1, 1, 1, .09f);
}
/** The letters of titles and keys: Barlow Condensed, "Medium", "SemiBold" or "Bold". Null if its files are not there; the engine's own font then stands in. */
UFont* GXTitleFont();

struct FGXPaint
{
	AWWHUD& H;
	float W, K;
	FGXPen Pen;
	bool bDry=false; // only measures: Box, Write and Cap return what they would take and draw nothing
	FGXPaint(AWWHUD& On, float Wide, float Scale) : H(On), W(Wide), K(Scale), Pen{ On.Canvas->Canvas, Scale, {} } {}

	void Box(double X, double Y, double Wide, double High, const FLinearColor& V) { if (!bDry) H.DrawRect(V, X * K, Y * K, Wide * K, High * K); }
	void Box(const FBox2D& B, const FLinearColor& V) { Box(B.Min.X, B.Min.Y, B.GetSize().X, B.GetSize().Y, V); }
	void Rim(const FBox2D& B, double T, const FLinearColor& V)
	{
		Box(B.Min.X, B.Min.Y, B.GetSize().X, T, V); Box(B.Min.X, B.Max.Y - T, B.GetSize().X, T, V);
		Box(B.Min.X, B.Min.Y + T, T, B.GetSize().Y - 2 * T, V); Box(B.Max.X - T, B.Min.Y + T, T, B.GetSize().Y - 2 * T, V);
	}
	/** One colour runs into the other from left to right. */
	void Across(double X0, double X1, double Y0, double Y1, const FLinearColor& A, const FLinearColor& B)
	{
		Pen.Quad({ X0, Y1 }, { X0, Y0 }, { X1, Y0 }, { X1, Y1 }, A, B); Pen.Flush();
	}
	/** A soft dark ground under words in the middle: over the snow, the grass, the sky or the radio in his hand they were not to be read. */
	void Ground(double X, double Half, double Y0, double Y1, float By = 1)
	{
		const FLinearColor Full(0, 0, 0, .46f * By), None(0, 0, 0, 0);
		Half += 14; Across(X - Half - 70, X - Half, Y0, Y1, None, Full); Across(X - Half, X + Half, Y0, Y1, Full, Full); Across(X + Half, X + Half + 70, Y0, Y1, Full, None);
	}
	/** The same from the top down. */
	void Down(double X0, double X1, double Y0, double Y1, const FLinearColor& A, const FLinearColor& B)
	{
		Pen.Quad({ X0, Y0 }, { X1, Y0 }, { X1, Y1 }, { X0, Y1 }, A, B); Pen.Flush();
	}
	/** Fills the box with the picture and cuts off what is too much of it. */
	void Picture(UTexture2D* T, const FBox2D& B, const FLinearColor& V = FLinearColor::White)
	{
		if (!T || T->GetSizeX() < 1 || T->GetSizeY() < 1) return;
		const double Wide = B.GetSize().X, High = B.GetSize().Y, Its = double(T->GetSizeX()) / T->GetSizeY(), Mine = Wide / High;
		const double U = Its > Mine ? Mine / Its : 1, Q = Its > Mine ? 1 : Its / Mine;
		H.DrawTexture(T, B.Min.X * K, B.Min.Y * K, Wide * K, High * K, (1 - U) / 2, (1 - Q) / 2, U, Q, V);
	}

	/** Px is the size of the letters. Weight: none for running text, or one of the title font's. */
	FSlateFontInfo Face(float Px, const TCHAR* Weight) const
	{
		const float Points = FMath::Max(7.f, FMath::RoundToFloat(Px * K * .75f));
		if (Weight) if (const UFont* Title = GXTitleFont()) return FSlateFontInfo(Title, Points, Weight);
		return FSlateFontInfo(GEngine->GetLargeFont(), Points, Weight ? "Bold" : "Regular");
	}
	static FString Fit(const FString& V, const TCHAR* Weight) // the title font has every letter of ours
	{
		return Weight && GXTitleFont() ? V.Replace(TEXT("\x2060"), TEXT(""), ESearchCase::CaseSensitive) : WWDrawn(V);
	}
	float Long(const FString& V, float Px, const TCHAR* Weight = nullptr) const
	{
		return FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Fit(V, Weight), Face(Px, Weight)).X / K;
	}
	/** Y is the middle of the line. Align: 0 from X on, 1 round X, 2 up to X. Returns how wide it came out. */
	float Write(const FString& Said, double X, double Y, float Px, const FLinearColor& V, const TCHAR* Weight = nullptr, int32 Align = 0)
	{
		if (Said.IsEmpty()) return 0;
		const FString Now = Fit(Said, Weight);
		const FSlateFontInfo F = Face(Px, Weight);
		const FVector2D Size(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Now, F));
		if (bDry) return Size.X / K;
		FCanvasTextItem Item(FVector2D(FMath::RoundToDouble(X * K - Size.X * Align * .5), FMath::RoundToDouble(Y * K - Size.Y * .5)), FText::FromString(Now), F, V);
		H.Canvas->DrawItem(Item);
		WWWrote(Said, Item.Position, Size);
		return Size.X / K;
	}
	/** Smaller letters if it is wider than Most. */
	float Squeeze(const FString& V, double X, double Y, float Px, float Most, const FLinearColor& Tint, const TCHAR* Weight = nullptr, int32 Align = 0)
	{
		const float Wide = Long(V, Px, Weight);
		return Write(V, X, Y, Wide > Most ? FMath::Max(16.f, Px * Most / Wide) : Px, Tint, Weight, Align);
	}
	TArray<FString> Lines(const FString& V, float Px, float Most) const
	{
		TArray<FString> Out, Words;
		V.ParseIntoArray(Words, TEXT(" "));
		for (const FString& One : Words)
			if (Out.Num() && Long(Out.Last() + TEXT(" ") + One, Px) <= Most) Out.Last() += TEXT(" ") + One;
			else Out.Add(One);
		return Out;
	}
	/** A key as it looks on the keyboard; an arrow for "Up", "Down", "Left", "Right". X is its left edge, or its right one. Returns its width. */
	float Cap(const FString& Key, double X, double Y, bool bToLeft = false, float High = 32)
	{
		const int32 Way = Key == TEXT("Right") ? 0 : Key == TEXT("Down") ? 1 : Key == TEXT("Left") ? 2 : Key == TEXT("Up") ? 3 : -1;
		const float Wide = Way >= 0 ? High : FMath::Max(High, Long(Key, High * .6f, TEXT("SemiBold")) + 18);
		if (bToLeft) X -= Wide;
		const FBox2D B(FVector2D(X, Y - High / 2), FVector2D(X + Wide, Y + High / 2));
		Box(B, GXC::Panel); Rim(B, 1, GXC::Hex(0x6D8085)); Box(X, B.Max.Y - 3, Wide, 3, GXC::Hex(0x6D8085));
		if (bDry) return Wide;
		if (Way < 0) Write(Key, X + Wide / 2, Y - 1, High * .6f, GXC::Text, TEXT("SemiBold"), 1);
		else Arrow(FVector2D(X + Wide / 2, Y - 1), Way, High * .17f, GXC::Text);
		return Wide;
	}
	/** A mouse, drawn like a key: its left button is lit, or its wheel. X is its left edge. Returns its width. */
	float Mouse(double X, double Y, bool bWheel, float High = 32)
	{
		const double Wide = High * .75, R = Wide / 2 - 1;
		const FVector2D A(X + Wide / 2, Y - High / 2 + R + 1), B(X + Wide / 2, Y + High / 2 - R - 1), Side(R - .75, 0);
		const FLinearColor Edge = GXC::Hex(0x6D8085), Lit = GXC::Copper;
		if (!bWheel) { Pen.Arc(A, 0, R - 1.5, PI, 1.5 * PI, Lit); Pen.Quad(A - FVector2D(R - 1.5, 0), A, A + FVector2D(0, 4), A + FVector2D(1.5 - R, 4), Lit, Lit); }
		Pen.Arc(A, R - 1.5, R, PI, 2 * PI, Edge); Pen.Arc(B, R - 1.5, R, 0, PI, Edge);
		Pen.Line(A - Side, B - Side, 1.5, Edge, Edge); Pen.Line(A + Side, B + Side, 1.5, Edge, Edge);
		if (bWheel) Pen.Line(A - FVector2D(0, 4), A + FVector2D(0, 5), 4, Lit, Lit);
		else Pen.Line(A - FVector2D(0, R), A + FVector2D(0, 4), 1.5, Edge, Edge);
		Pen.Flush();
		return Wide;
	}
	/** "Esc  leave      Shift  faster": the keys as keys with what each does, on a dark strip round Mid. Two spaces part a key from its word. */
	void Hints(const FString& Line, double Mid, double Y)
	{
		TArray<FString> Each; TArray<FString> Two;
		Line.ParseIntoArray(Each, TEXT("      "));
		double Wide = -30;
		for (const FString& One : Each) { One.ParseIntoArray(Two, TEXT("  ")); Wide += 30 + FMath::Max(32.f, Long(Two[0], 19.2f, TEXT("SemiBold")) + 18) + (Two.Num() > 1 ? 10 + Long(Two[1], 18) : 0); }
		double X = Mid - Wide / 2;
		Box(X - 20, Y - 28, Wide + 40, 56, GXC::Panel);
		for (const FString& One : Each) { One.ParseIntoArray(Two, TEXT("  ")); X += Cap(Two[0], X, Y); if (Two.Num() > 1) X += 10 + Write(Two[1], X + 10, Y, 18, GXC::Text); X += 30; }
	}
	/** 0 right, 1 down, 2 left, 3 up */
	void Arrow(FVector2D At, int32 Way, double R, const FLinearColor& V)
	{
		const double A = Way * HALF_PI;
		const FVector2D F(FMath::RoundToDouble(FMath::Cos(A)), FMath::RoundToDouble(FMath::Sin(A))), S(-F.Y, F.X);
		Pen.Line(At - F * R * .5 - S * R, At + F * R * .5, 2, V, V); Pen.Line(At - F * R * .5 + S * R, At + F * R * .5, 2, V, V); Pen.Flush();
	}
};

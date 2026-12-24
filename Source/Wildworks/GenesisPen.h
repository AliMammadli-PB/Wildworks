#pragma once
#include "CoreMinimal.h"
#include "CanvasItem.h"
#include "CanvasTypes.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Texture.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"

/** Shapes with soft edges, in the HUD's own units. They are drawn when Flush is called: before a picture or a word that lies on them. */
struct FGXPen
{
	FCanvas* On;
	float K;
	TArray<FCanvasUVTri> All;
	static FLinearColor Faint(FLinearColor V,float A) {V.A*=A;return V;}
	void Tri(FVector2D A,FVector2D B,FVector2D D,const FLinearColor& Ca,const FLinearColor& Cb,const FLinearColor& Cd)
	{
		auto& T=All.AddDefaulted_GetRef();
		T.V0_Pos=A*K;T.V1_Pos=B*K;T.V2_Pos=D*K;T.V0_Color=Ca;T.V1_Color=Cb;T.V2_Color=Cd;
		T.V0_UV=T.V1_UV=T.V2_UV=FVector2D(.5,.5);
	}
	void Quad(FVector2D A,FVector2D B,FVector2D D,FVector2D E,const FLinearColor& Cab,const FLinearColor& Cde) {Tri(A,B,D,Cab,Cab,Cde);Tri(A,D,E,Cab,Cde,Cde);}
	static FVector2D Round(FVector2D At,double R,double A) {return At+FVector2D(FMath::Cos(A),FMath::Sin(A))*R;}
	/** From R0 to R1 and from A0 to A1 (radians, clockwise from the right), Gap off both sides. */
	void Arc(FVector2D At,double R0,double R1,double A0,double A1,const FLinearColor& V,double Gap=0)
	{
		const double Soft=1.1/K;
		const FLinearColor None=Faint(V,0);
		const int32 N=FMath::Max(2,FMath::CeilToInt32((A1-A0)*FMath::Sqrt(R1*K)*.9));
		const bool bWhole=A1-A0>2*PI-.001;
		auto P=[&](double R,int32 I){const double In=bWhole||R<1?0:Gap/R;return Round(At,R,FMath::Lerp(A0+In,A1-In,double(I)/N));};
		for (int32 I=0;I<N;I++)
		{
			if (R0<=0) Tri(At,P(R1,I),P(R1,I+1),V,V,V);
			else {Quad(P(R0,I),P(R0,I+1),P(R1,I+1),P(R1,I),V,V);Quad(P(R0,I),P(R0,I+1),P(R0-Soft,I+1),P(R0-Soft,I),V,None);}
			Quad(P(R1,I),P(R1,I+1),P(R1+Soft,I+1),P(R1+Soft,I),V,None);
		}
		if (bWhole||R0<=0) return;
		for (int32 I:{0,N})
		{
			const FVector2D A=P(R0,I),B=P(R1,I),Away=FVector2D((B-A).Y,-(B-A).X).GetSafeNormal()*(I?-Soft:Soft);
			Quad(A,B,B+Away,A+Away,V,None);
		}
	}
	void Disc(FVector2D At,double R,const FLinearColor& V) {Arc(At,0,R,0,2*PI,V);}
	void Ring(FVector2D At,double R,double Wide,const FLinearColor& V) {Arc(At,R-Wide,R,0,2*PI,V);}
	void Line(FVector2D A,FVector2D B,double Wide,const FLinearColor& Ca,const FLinearColor& Cb)
	{
		const FVector2D S=FVector2D((B-A).Y,-(B-A).X).GetSafeNormal(),In=S*(Wide/2),Out=S*(Wide/2+1/K);
		auto Side=[&](FVector2D O,FVector2D I0,const FLinearColor& X,const FLinearColor& Y){Tri(A+I0,B+I0,B+O,X,Y,Faint(Y,0));Tri(A+I0,B+O,A+O,X,Faint(Y,0),Faint(X,0));};
		Tri(A-In,B-In,B+In,Ca,Cb,Cb);Tri(A-In,B+In,A+In,Ca,Cb,Ca);Side(Out,In,Ca,Cb);Side(-Out,-In,Ca,Cb);
	}
	void Flush()
	{
		if (All.IsEmpty()) return;
		FCanvasTriangleItem Item(All,GWhiteTexture);
		Item.BlendMode=SE_BLEND_Translucent;
		On->DrawItem(Item);
		All.Reset();
	}
};

/** A line of the keys: the caps, one beside the other, and what they do. */
struct FGXHint {TArray<FString> Caps;FString Say;};
/** Panels, words and key caps of the interface, in the HUD's own units (the screen is 1080 high). Y of a word or a key is the middle of its line. */
struct FGXSheet
{
	UCanvas* On;
	float K;
	static constexpr float CapHigh=32,CapPad=9,CapGap=6,SayGap=10; // a key cap, and what lies round it
	static FLinearColor Of(uint32 V,float A) {FLinearColor T(FColor((V>>16)&255,(V>>8)&255,V&255));T.A=A;return T;}
	static FLinearColor Ink() {return Of(0x0B1114,.92f);}
	static FLinearColor Hair() {return FLinearColor(1,1,1,.07f);}
	static FLinearColor Cell() {return FLinearColor(1,1,1,.05f);}
	static FString Click() {return TEXT("<click>");} // caps drawn as a mouse: its left button, its wheel
	static FString Wheel() {return TEXT("<wheel>");}
	static FString Safe(const FString& V) {return V.Replace(TEXT("\x018F"),TEXT("\x04D8"),ESearchCase::CaseSensitive);} // the font has no capital schwa of ours, but its Cyrillic twin
	FSlateFontInfo Face(float Px,bool bBold) const {return FSlateFontInfo(GEngine->GetLargeFont(),FMath::Max(8,FMath::RoundToInt32(Px*K*.75f)),bBold?"Bold":"Regular");}
	FVector2D Size(const FString& V,float Px,bool bBold) const {return FVector2D(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Safe(V),Face(Px,bBold)));}
	float Long(const FString& V,float Px,bool bBold) const {return float(Size(V,Px,bBold).X)/K;}
	void Box(float X,float Y,float W,float H,const FLinearColor& V) const
	{
		FCanvasTileItem Item(FVector2D(X*K,Y*K),FVector2D(W*K,H*K),V);
		Item.BlendMode=SE_BLEND_Translucent;
		On->DrawItem(Item);
	}
	/** Align: 0 from X on, 1 round X, 2 up to X. */
	void Word(const FString& V,float X,float Y,float Px,const FLinearColor& Tint,int32 Align,bool bBold) const
	{
		const FVector2D Whole=Size(V,Px,bBold);
		FCanvasTextItem Item(FVector2D(FMath::RoundToDouble(X*K-Whole.X*Align*.5),FMath::RoundToDouble(Y*K-Whole.Y*.5)),FText::FromString(Safe(V)),Face(Px,bBold),Tint);
		On->DrawItem(Item);
	}
	/** Dark, with square corners and a bar down its left side that tells how things stand. */
	void Panel(float X,float Y,float W,float H,const FLinearColor& Mark) const {Box(X,Y,W,H,Ink());Box(X,Y,4,H,Mark);}
	float CapLong(const FString& V) const {return V==Click()||V==Wheel()?24.f:FMath::Max(CapHigh,Long(V,19,true)+2*CapPad);}
	void Cap(const FString& V,float X,float Y) const
	{
		const float W=CapLong(V),Top=Y-CapHigh/2;
		const FLinearColor Edge=Of(0x6D8085,1),Lit=Of(0xF28A3C,1);
		if (V==Click()||V==Wheel())
		{
			FGXPen Pen{On->Canvas,K,{}};
			const double R=W/2-1;
			const FVector2D A(X+W/2,Top+R+1),B(X+W/2,Top+CapHigh-R-1),Side(R-.75,0);
			if (V==Click()) {Pen.Arc(A,0,R-1.5,PI,1.5*PI,Lit);Pen.Quad(A-FVector2D(R-1.5,0),A,A+FVector2D(0,4),A+FVector2D(1.5-R,4),Lit,Lit);}
			Pen.Arc(A,R-1.5,R,PI,2*PI,Edge);Pen.Arc(B,R-1.5,R,0,PI,Edge);
			Pen.Line(A-Side,B-Side,1.5,Edge,Edge);Pen.Line(A+Side,B+Side,1.5,Edge,Edge);
			if (V==Wheel()) Pen.Line(A-FVector2D(0,4),A+FVector2D(0,5),4,Lit,Lit);
			else Pen.Line(A-FVector2D(0,R),A+FVector2D(0,4),1.5,Edge,Edge);
			Pen.Flush();
			return;
		}
		Box(X,Top,W,CapHigh,Edge);
		Box(X+1,Top+1,W-2,CapHigh-4,Of(0x0B1114,1)); // its lower edge is thicker, as a key's is
		Word(V,X+W/2,Y-1,19,Of(0xE6ECE8,1),1,true);
	}
	float HintLong(const FGXHint& V) const
	{
		float W=SayGap+Long(V.Say,18,false)-CapGap;
		for (const auto& Name:V.Caps) W+=CapLong(Name)+CapGap;
		return W;
	}
	/** Draws it from X on and gives back how long it is. */
	float Hint(const FGXHint& V,float X,float Y) const
	{
		float At=X;
		for (const auto& Name:V.Caps) {Cap(Name,At,Y);At+=CapLong(Name)+CapGap;}
		Word(V.Say,At-CapGap+SayGap,Y,18,Of(0xA3B4B6,1),0,false);
		return HintLong(V);
	}
};

#pragma once
#include "CoreMinimal.h"
#include "CanvasItem.h"
#include "CanvasTypes.h"
#include "Engine/Texture.h"
#include "GlobalRenderResources.h"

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


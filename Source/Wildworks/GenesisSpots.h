#pragma once
// A page whose buttons are laid down while it is drawn: each says where it is and what it does, and the keys go from one to the nearest in that direction.
// The friends' page (GenesisLobby.cpp) and the domino table for several people (GenesisFelt.cpp) are made of them.
#include "GenesisPaint.h"

struct FGXSpot
{
	FString Id;             // what it is, for as long as it is there: friends come and go above and below it
	FBox2D B=FBox2D(ForceInit);
	TFunction<void()> Do;
	bool bAway=false;       // rolled out of its list: only the keys get there
};
struct FGXSpots
{
	TArray<FGXSpot> All,Now; // Now: being laid; All: as they were drawn last, what clicks and keys go by
	FString At;
	/** True: it is the one the player is on. */
	bool Add(const FString& Id,const FBox2D& B,TFunction<void()> Do,bool bAway=false) {const bool On=At==Id;Now.Add({Id,B,MoveTemp(Do),bAway});return On;}
	/** The page is drawn. With bMoved the pointer picks. Returns whether another one was picked. */
	bool Done(bool bMoved,const FVector2D& Mouse)
	{
		All=MoveTemp(Now);Now.Reset();
		const FString Was=At;
		if (bMoved) for (const auto& X:All) if (!X.bAway&&X.B.IsInside(Mouse)) At=X.Id;
		if (All.Num()&&!All.ContainsByPredicate([&](const FGXSpot& X){return X.Id==At;})) {At=All[0].Id;return false;}
		return At!=Was;
	}
	const FGXSpot* On() const {return All.FindByPredicate([&](const FGXSpot& X){return X.Id==At;});}
	/** 11 up, 12 down, 3 right, 30 left: to the nearest one there. True: it has moved. */
	bool Go(int32 Key)
	{
		const auto* From=On();
		if (!From) {if (All.Num()) At=All[0].Id;return All.Num()>0;}
		const bool bUpDown=Key==11||Key==12;
		const double Way=Key==12||Key==3?1:-1;
		auto Gap=[](double A0,double A1,double B0,double B1){return FMath::Max3(0.,B0-A1,A0-B1);};
		const FGXSpot* Best=nullptr;
		double Least=1e9;
		for (const auto& X:All)
		{
			const FVector2D D=X.B.GetCenter()-From->B.GetCenter();
			const double Along=(bUpDown?D.Y:D.X)*Way;
			if (&X==From||Along<4) continue;
			const double Aside=bUpDown?Gap(From->B.Min.X,From->B.Max.X,X.B.Min.X,X.B.Max.X):Gap(From->B.Min.Y,From->B.Max.Y,X.B.Min.Y,X.B.Max.Y);
			const double Far=Along+Aside*3+FMath::Abs(bUpDown?D.X:D.Y)*.15;
			if (Far<Least) {Least=Far;Best=&X;}
		}
		if (Best) At=Best->Id;
		return Best!=nullptr;
	}
	bool Press() {const auto* X=On();if (!X||!X->Do) return false;const auto Does=X->Do;Does();return true;} // a copy: what it does may lay the page anew
	bool Click(const FVector2D& P)
	{
		for (int32 I=All.Num()-1;I>=0;I--) if (!All[I].bAway&&All[I].Do&&All[I].B.IsInside(P)) {At=All[I].Id;const auto Does=All[I].Do;Does();return true;} // what is drawn last lies on top
		return false;
	}
};
/** A button, laid as a spot. Without Do it is dimmed and does nothing. Look: 0 a quiet one, 1 the one the page is about, 2 what is chosen among several. */
inline void GXButton(FGXPaint& P,FGXSpots& Spots,const FString& Id,const FBox2D& B,const FString& Says,TFunction<void()> Do,int32 Look=0,float Px=20)
{
	const bool bCan=bool(Do),On=bCan&&Spots.Add(Id,B,MoveTemp(Do));
	P.Box(B,On?GXC::Copper:Look==1&&bCan?GXC::Hex(0xF28A3C,.34f):Look==2?GXC::Hex(0xF28A3C,.22f):bCan?GXC::Dim:GXC::Hair);
	if (Look&&!On&&(bCan||Look==2)) P.Rim(B,1,GXC::Copper);
	P.Squeeze(Says,B.GetCenter().X,B.GetCenter().Y,Px,float(B.GetSize().X-16),On?GXC::OnEmber:bCan||Look==2?GXC::Text:GXC::Smoky*FLinearColor(1,1,1,.6f),Look==1?TEXT("SemiBold"):nullptr,1);
}
/** "Ali#4821" with its number dimmed. Smaller letters if it is wider than Most. Returns how wide it came out. */
inline float GXName(FGXPaint& P,const FString& Name,double X,double Y,float Px,const FLinearColor& Tint,const TCHAR* Weight=nullptr,int32 Align=0,float Most=1e4)
{
	int32 At=INDEX_NONE;
	Name.FindLastChar('#',At);
	const FString Bare=At>0?Name.Left(At):Name,Tag=At>0?Name.Mid(At):FString();
	float Size=Px,Wide=P.Long(Bare,Px,Weight)+P.Long(Tag,Px,Weight);
	if (Wide>Most) {Size=FMath::Max(14.f,Px*Most/Wide);Wide=P.Long(Bare,Size,Weight)+P.Long(Tag,Size,Weight);}
	X-=Wide*Align*.5;
	X+=P.Write(Bare,X,Y,Size,Tint,Weight);
	P.Write(Tag,X,Y,Size,Tint*FLinearColor(1,1,1,.5f),Weight);
	return Wide;
}
/** A player as a badge: head and shoulders in their jacket's colour. */
inline void GXBadge(FGXPaint& P,const FVector2D& M,double R,int32 Coat,float Alpha=1)
{
	static const FLinearColor Coats[]={GXC::Hex(0x6A6359),GXC::Hex(0xC2443C),GXC::Hex(0xDDAE3E),GXC::Hex(0x9AA3A8),GXC::Hex(0x9A6A42),GXC::Hex(0x8A5BB8)}; // in the order of UWWUserSettings::Jacket
	const FLinearColor Dim1(1,1,1,Alpha),Its=Coats[FMath::Clamp(Coat,0,5)]*Dim1;
	P.Pen.Arc(M,0,R,0,2*PI,GXC::Hex(0x16232A)*Dim1);
	P.Pen.Arc(M,R*.94,R,0,2*PI,Its);
	P.Pen.Arc(M+FVector2D(0,R*.70),0,R*.56,PI,2*PI,Its);
	P.Pen.Arc(M-FVector2D(0,R*.16),0,R*.30,0,2*PI,GXC::Hex(0xD0A78A)*Dim1);
	P.Pen.Arc(M-FVector2D(0,R*.20),R*.18,R*.32,PI*1.04,PI*1.96,GXC::Hex(0x33241B)*Dim1);
	P.Pen.Flush();
}

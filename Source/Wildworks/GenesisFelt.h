#pragma once
// The domino table for players at different PCs, one against one or two against two: a flat table over the title screen, or over the world two are in.
// It shows what the host says there is (WWDomino::FSeen in FGXParty) and sends back what the player does; it knows nothing else, and decides nothing.
#include "CoreMinimal.h"
#include "DominoNet.h"
#include "GenesisSpots.h"

class FGXFelt
{
public:
	explicit FGXFelt(UGenesisSession& Whose):Home(Whose) {}
	bool Up() const;
	bool Key(int32 Key);                   // true: it was meant for the table
	void Draw(AWWHUD& H);

private:
	UGenesisSession& Home;
	FGXSpots Spots;
	uint32 Serial=0,Sent=0;                // of the table that is drawn; and of the one he has answered to
	double SentAt=-9,DoneAt=-9,ToldAt=-9;  // when he did; when the last thing happened; when something was said
	int32 Hands=-1,Chosen=-1,Flies=-1;     // the tile that asks which end it goes to; the one that is on its way
	double DrawnAt=-9;                     // when the page was last up: after a while it begins anew
	FVector2D FliesFrom=FVector2D::ZeroVector,Sits[4],MyAt[28],Heap=FVector2D::ZeroVector; // where each of them sits on the page, his own tiles, the market
	uint32 HeldWas=0;
	FString Told1;
	double Px=20,U=5,V=0;                  // so many units to a centimetre, and what lies in the middle
	float Health=0;

	void News();                           // something has happened at the table
	void Tell(const FString& Said) {Told1=Said;ToldAt=FPlatformTime::Seconds();}
	void Clack(const TCHAR* Set,int32 Many,float Loud);
	void Tile(int32 T);
	void Lays(WWDomino::FPut P);
	void Slot(int32 N);
	bool Waits() const {return Sent==Serial&&FPlatformTime::Seconds()-SentAt<3;} // what he did has not come back yet
	bool Free() const;
	FString Name(int32 Seat) const;
	void DrawTable(FGXPaint& P,const FBox2D& B);
	void DrawOthers(FGXPaint& P,const FBox2D& B);
	void DrawMine(FGXPaint& P,const FBox2D& B);
	void DrawPanel(FGXPaint& P,double X,double Wide);
	void DrawEnd(FGXPaint& P,const FBox2D& B);
	void Stone(FGXPaint& P,int32 T,const FVector2D& Mid,const FVector2D& D,double Px1,double Face,const FLinearColor& Tint);
};

#pragma once
// Friends: the page that the title screen and the Escape menu open. On the left who they are, in the middle the lobby: who is in it and what will be played.
// Also the page that asks for the player's name before the first title screen, and what comes from a friend while one is somewhere else (an invitation, a
// knock, a game of dominoes): one box over everything, answered with 1 and 2. What it all does is done by FGXCoop and FGXParty.
#include "CoreMinimal.h"
#include "GenesisSpots.h"
#include "WWLine.h"

class FGXLobby
{
public:
	explicit FGXLobby(UGenesisSession& Whose):Home(Whose) {}
	void Open(bool bOpen);
	bool Key(int32 Key);
	void Click(float X,float Y) {if (Spots.Click(FVector2D(X,Y))) Beep();}
	void Draw(AWWHUD& H,float W,float K);
	void Tell(const FString& Text) {Said=Text;SaidTill=FPlatformTime::Seconds()+6;}
	FString News() const;                  // what waits there for the player, in a few words beside the menu's row
	void First();                          // on the title: whoever has no name yet is asked for one, once
	// ---- the box
	bool Answer(int32 N);                  // 0 yes, 1 no. True: there was something to answer
	bool NoticeClick(float X,float Y);
	void DrawNotice(AWWHUD& H,float W,float K);
	// ---- the panel at the right edge of the title, the pause page and the lobby (GenesisMates.cpp): it slides out when the pointer comes there
	bool EdgeOver(const FVector2D& P) const; // the pointer is on it, and the page below must not follow
	bool EdgeClick(float X,float Y);         // true: it was meant for the panel
	bool EdgeRoll(int32 Key);                // the wheel
	void EdgeShut();                         // whoever types there stops, and the keys go back to the game

private:
	struct FNotice {FString Id,Says,Yes,No;float Share=1;TFunction<void()> Do,Dont;};
	UGenesisSession& Home;
	FGXSpots Spots;
	FString Said,AskFor,NoticeWas;         // AskFor: what cannot be taken back is asked for twice within four seconds
	double SaidTill=0,AskAt=-9,TriedAt=-99;
	FBox2D NoticeBox[2]={FBox2D(ForceInit),FBox2D(ForceInit)};
	bool bNaming=false,bFirst1=false;      // the page of the name is up; and it came by itself
	FString Bare,Tag1;                     // what stands on it
	int32 From=0,FromWorld=0,Swaps=-1;     // the first line shown of the friends, of the worlds; the seat that is to be exchanged
	bool bPicked=false;                    // the player has chosen what to play: it is not chosen for them any more
	int32 Were=0;
	struct FEdge
	{
		double Out=0,Tick=0,Seen=0;                  // how far it is out, 0 to 1; when it was drawn last; when the pointer was on it last
		double Left=1e9,Wide=1920;                   // where it began when it was drawn last; and the page
		double Roll=0,RollTo=0,Most=0;
		bool bAdd=false,bFolded[4]={false,false,false,false};
		int32 Types=0;                               // what is being typed: 1 a search, 2 a friend's name
		float Scale=1;
		FString Find,Draft,Open1;                    // Open1: the friend whose row is unfolded
		FBox2D Field=FBox2D(ForceInit),Send=FBox2D(ForceInit);
		FVector2D At=FVector2D(-1,-1);               // the pointer
		FGXSpots Its;
		TSharedPtr<class SWidget> Over;
	} Edge;

	void Beep();
	bool Sure(const FString& Id) const {return AskFor==Id&&FPlatformTime::Seconds()-AskAt<4;}
	bool Asks(const FString& Id) {const bool bYes=Sure(Id);AskFor=bYes?FString():Id;AskAt=FPlatformTime::Seconds();return bYes;}
	void Enter(const FString& Where);      // to that friend, or that code
	void Names(bool bUp);
	void Named();
	void Button(FGXPaint& P,const FString& Id,const FBox2D& B,const FString& Says,TFunction<void()> Do,int32 Look=0,float Px=20) {GXButton(P,Spots,Id,B,Says,MoveTemp(Do),Look,Px);}
	bool Notice(FNotice& Out);
	TArray<int32> Worlds() const;          // the saved games, those with friends first
	FString World(int32 N,bool bShort) const;
	void DrawName(FGXPaint& P);
	void DrawHead(FGXPaint& P);
	void DrawFriends(FGXPaint& P,double X,double Wide);
	void DrawSlots(FGXPaint& P,double X,double Wide);
	void DrawPlays(FGXPaint& P,double X,double Wide);
	void DrawChoice(FGXPaint& P,double X,double Wide);
	void DrawFoot(FGXPaint& P,double X,double Wide);
	void Plus();
	bool EdgeHere() const;
	bool EdgePointer(float K,FVector2D& P) const;
	void EdgeType(int32 What);
	void EdgeSend();
	void DrawEdge(AWWHUD& H,float W,float K);
	void DrawStrip(FGXPaint& P);
	void DrawMates(FGXPaint& P,double X);
	void DrawAdding(FGXPaint& P,double X);
	// What both the page and the panel do with a friend.
	bool With(const FString& Who) const;                                   // they are in our lobby or our world
	bool Goes(const FWWLine::FFriend& F) const;                            // one goes to them; otherwise they are invited
	FString Stands(const FWWLine::FFriend& F,bool bHere,double Left) const; // Left: seconds our invitation still holds
	void Bring(const FString& Who,bool bGo);
};

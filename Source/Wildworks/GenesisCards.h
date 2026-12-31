// What can be done in the player's house besides building: a game of cards at the table of the evening room (GenesisCards.cpp), places to sit, lamps and candles,
// the small things on its shelves and walls, and how its floors sound (GenesisHome.cpp). A class of its own that the session holds, like FGXTables.
// Points are in the plan of the house: centimetres from the middle of the ground floor, +X towards the porch (Art/blender/housethings.py with Y turned round).
#pragma once
#include "GenesisSession.h"

struct FGXPaint;

class FGXParlour
{
	UGenesisSession& Home;
	TObjectPtr<AWWCharacter>& C; // the session's own two, by the names they have there
	TObjectPtr<UGenesisSave>& S;
public:
	explicit FGXParlour(UGenesisSession& Whose):Home(Whose),C(Whose.C),S(Whose.S) {}
	bool bCards=false;                              // the cards are on the screen: the pointer is free
	FString Says(const FGXUnit& U) const;           // the line under the crosshair; empty: he looks at nothing of this
	bool Use(const FGXUnit& U);                     // E; false: it was not for us
	void SitBed(const FGXUnit& U);                  // by day a bed is only sat on
	bool Sits() const {return bSits;}
	bool OnBed() const;                             // on the edge of one
	void Tick(float Dt);                            // after the walk has put the camera in its place, before the crosshair looks
	bool Key(int32 Which);                          // true: it was meant for the cards, or for getting up
	bool Draw(AWWHUD& H);                           // true: the cards cover everything
	bool Step(const FVector& Foot,float Loud,int32 Gait); // a footfall in or at a house, by the place; false: none of ours

private:
	// ---- GenesisHome.cpp
	struct FSeat {FVector At;float Face=0;FVector Along=FVector::ZeroVector;double Slides=0;int32 Sort=0;FBox Box=FBox(ForceInit);}; // At: the middle of what one sits on; Slides: so far to both sides of it along a bench
	struct FFound {int32 What=-1,Which=0;double Big=0;FVector On=FVector::ZeroVector;};
	struct FLit {TWeakObjectPtr<class UPointLightComponent> Glow;FVector In;FName Its;bool bGlass=false;}; // a lamp of the house, that burns by itself at dusk until he sees to it; Its: the name it goes by (HouseLamp)
	struct FKept {uint32 Wicks=0;TMap<FIntVector,bool> Lamps;}; // of one house: candles and lanterns he has lit; lamps he has put out, or lit against the hour
	static const TArray<FSeat>& Seats(bool bBig);
	const FGXUnit* Around(const FVector& P) const;  // the house P is in or at
	FFound Look(const FGXUnit& U) const;
	bool Sit(const FGXUnit& U,const FSeat& On);
	void Rise(bool bAtOnce=false);
	void Hide(bool bGone);
	void SeatTick(float Dt);
	void LampTick();
	void Hands();
	void Wick(const FGXUnit& U,int32 Which,bool bOn);
	bool Burns(const FGXUnit& U,const FFound& F) const;
	void Switch(const FGXUnit& U,const FFound& F);
	void Dart(const FGXUnit& U);
	void Spin();
	int32 Today() const;
	void Read();
	void Keep();
	FString Kept;                                   // what the save says, as it was last read or written
	TMap<int32,FKept> Houses;
	TArray<FLit> Lamps1;int32 LampsIn=0;            // those of the house he is at
	int32 HandsIn=0;float HandsAt=-1;               // the clock there, and the hour its hands were last turned to
	int32 AteDay=-1,WoodDay=-1,DrankDay=-1,WashDay=-1,Best=0; // the last day he took of the larder, of the firewood, of the water to drink, of that in the bucket; his best three darts
	int32 Thrown=0,Leg=0,Leaf=-1;
	TWeakObjectPtr<class UStaticMeshComponent> Stuck[3];
	float WarmAge=1000,LampLook=0,TickIn=1,CreakAge=9,BusyFor=0;
	bool bSits=false,bHid=false,bRocks=false,bWent=false;
	int32 SitsIn=0;
	FVector Eye=FVector::ZeroVector,From=FVector::ZeroVector,Stood=FVector::ZeroVector; // where his eyes are when he sits, where they were before, where he himself stands meanwhile
	float Faces=0,Weight=0,Turns=0,SatFor=0,Health1=0,Rocks=0;
	TArray<TWeakObjectPtr<class UPrimitiveComponent>> Hid;

	// ---- GenesisCards.cpp
	TSharedPtr<struct FGXCards> Cards;
	void CardsRead();                               // the save's games, if they are not here yet
	bool CardsGoOn() const;                         // one of them lies there unfinished
	void CardsOpen();
	void CardsClose();
	void CardsKeep();
	void CardsTick(float Dt);
	void CardsKey(int32 Which);
	void CardsPoint();                              // where the pointer is
	void CardsPress();                              // the pointer goes down
	void CardsDrop();                               // and up again
	void CardsDo(int32 Which);                      // a button
	bool CardsMove(int32 Off,int32 To,int32 Many);  // the patience
	bool CardsUp(int32 Off);                        // home with its top card, or wherever it fits
	void CardsPlay(int32 Move);                     // durak, for whoever's turn it is
	void CardsSteer(int32 Over,int32 Down);         // the arrows
	void CardsDraw(AWWHUD& H);
	void CardsFlow(AWWHUD& H,FGXPaint& P);         // every card a little nearer to where it belongs
	void CardsLone(AWWHUD& H,FGXPaint& P,double X0,double X1);
	void CardsTwo(AWWHUD& H,FGXPaint& P,double X0,double X1);
	void CardsAsk(AWWHUD& H,FGXPaint& P,double W);
	void CardsPanel(AWWHUD& H,FGXPaint& P,double W);
	void CardsShow(AWWHUD& H,FGXPaint& P,int32 Card,const FVector2D& At,double Wide,double Face,const FLinearColor& Tint) const;
	bool CardsButton(FGXPaint& P,int32 Which,const FBox2D& B,const FString& Said,bool bLit,bool bCan);
	void CardsSay(const TCHAR* Prefix,int32 Count,const TCHAR* Instead,int32 Others,float Loud,float High=1);
};

// As much of the player and the session as the goods pass through: what is asked of the world, the screen and the ear answers nothing here. For pack_test.cpp.
#pragma once
#include "GenesisWorld.h"
#include "GenesisFuel.h"
#include "WWInventoryComponent.h"
#define SAY(A,E,T) TEXT(A),TEXT(E),TEXT(T)
inline uint64 GFrameCounter=1;
struct FVector2D {double X=0,Y=0;FVector2D()=default;FVector2D(double A,double B):X(A),Y(B) {}};
struct FBox2D {FVector2D Min,Max;};
struct FLinearColor {float R=0,G=0,B=0,A=1;};
struct UTexture2D {};
struct FKey {};
inline FKey WWKey(const char*) {return {};}
inline FString WWKeySays(const char* K) {return K;}
struct WWPad {static bool Used() {return false;}};
class APlayerController:public UObject {public: bool IsInputKeyDown(FKey) const {return false;}};
class AWWCharacter:public UObject
{
public:
	UWWInventoryComponent* Inventory=new UWWInventoryComponent;
	FVector At;
	float Health=100;
	bool bPack=false,bBuild=false,bSwim=false;
	int32 UiSelect=0,UiMove=0,UiBack=0,PickSounds=0,ForgeSounds=0;
	bool HasAuthority() const {return true;}
	FVector GetActorLocation() const {return At;}
	FRotator GetActorRotation() const {return FRotator::ZeroRotator;}
	UObject* GetController() const {return nullptr;}
	void Sound(int32,float) {}
	void Hurt(float N) {Health-=N;}
};
struct FGXBuilder {FString WhyShut(FName) const {return "shut";}};
class FGXStove;
struct FGXWare;struct FChestLay;
class UGenesisSession:public UObject
{
public:
	AWWCharacter* C=new AWWCharacter;
	UGenesisSave* S=nullptr;
	FGXStove* Stove=nullptr;
	FGXBuilder* Builder=new FGXBuilder;
	struct FGXGoal{FName Item;int32 Count;bool Auto;const TCHAR* Az;const TCHAR* En;const TCHAR* Turk;FName Or=NAME_None;int32 OrCount=1;};
	struct FGXSide{int32 Era;FGXGoal Goal;};
	struct FGXEra{const TCHAR *Az,*En,*Turk;};
	struct FGXMeal{FName Item;float Food,Health;FName Held[3];float Grip,Face;};
	static constexpr int32 SlotMost=40,EndlessMost=250;
	static int32 SlotsFor(int32 N) {return (FMath::Max(0,N)+SlotMost-1)/SlotMost;}
	static int32 SlotsOf(const TArray<FWWStack>& What);int32 PackUsed() const;struct FPackSlot{int32 Stack=0,Count=0;};TArray<FPackSlot> PackSlots() const;
	bool bEndless=false,bLantern=false,bEating=false,bChestSide=false,bPackDrag=false,bPackSlide=false,bPackMenuChest=false,Aboard=false;
	int32 Unit=-1,Selected=-1,ChestOpen=0,ChestPage=0,BagPage=0,PackMuch=0,PackMenuN=0,MakeLeft=0;
	float ToastTime=0,Action=0,ActionLength=0,Equip=0,EatFor=0,EatLife=0;
	FName Pending,MakeNext,EatItem,PackMenu,PackTrash,PackDrag;
	FVector2D PackMenuAt;
	FString Toast;
	float ChestReach=3000;
	mutable TArray<int32> Stores;
	mutable uint64 StoresAt=0;
	// What the world would answer.
	FString Tr(const TCHAR*,const TCHAR* En,const TCHAR*) const {return En;}
	FString Name(FName K) const {const auto* D=S->Def(K);return D?D->English:K.ToString();}
	void Feedback(const FString& Text) {Toast=Text;ToastTime=3;}
	bool Self(const FString&) {return true;}
	bool Self(FName) {return true;}
	bool Self(const char*) {return true;}
	bool SelfLacks(FName) {return true;}
	bool SelfLacks(const FGenesisDef&) {return true;}
	bool SelfLacksAt(const FGXUnit&) {return true;}
	bool Shut(const FGenesisDef&) const {return false;}
	bool OneIsSet(FName) const {return false;}
	void Sort() {}
	void Lantern() {bLantern=true;}
	int32 Reached(const FGXGoal& G) const {return WWStacks::Count(S->Made,G.Item);}
	const FGXGoal* NextGoal() const {return nullptr;}
	static const TArray<FGXEra>& Eras() {static const TArray<FGXEra> All=[]{TArray<FGXEra> Out;for (int32 I=0;I<=UGenesisSave::LastEra+1;I++) Out.Add({"e","e","e"});return Out;}();return All;}
	void Command(int32 Key) {if (Key==16) {C->bPack=!C->bPack;if (!C->bPack) {ChestOpen=0;ClosePackMenu();}}}
	void AddUnit(FName K,FVector Where,float) {auto& U=S->Units.AddDefaulted_GetRef();U.Id=S->NextId++;U.Kind=K;U.Pos=Where;S->Connect();}
	void Remove() // without what hangs on it: that is for the game's own test
	{
		const auto U=S->Units[Unit];
		for (const auto& L:{S->Def(U.Kind)->Cost,U.Input,U.Output}) for (const auto& T:L) Stow(T.Item,T.Count);
		S->Did(U.Kind,-1);S->Units.RemoveAt(Unit);S->Connect();Unit=-1;
	}
	void DropItem(int32 N) // the goods of the real one; where it lies and how it flies is not asked here
	{
		const auto& Bag=C->Inventory->GetStacks();
		if (!Bag.IsValidIndex(Selected)) return;
		const FName K=Bag[Selected].Item;
		N=FMath::Min(N>0?N:PackAmount(),Bag[Selected].Count);
		if (!C->Inventory->Add(K,-N)) return;
		if (C->Inventory->CountOf(K)<=0) {if (S->Held==K) S->Held=NAME_None;Selected=-1;}
		auto& Drop=S->Drops.AddDefaulted_GetRef();
		Drop.Id=S->NextId++;Drop.Kind=K;Drop.Pos=C->At;Drop.Output={{K,N}};
	}
	FVector FeetSpot() const {return C->At;}
	void AddPickup(FName,FVector,int32,int32,float) {}
	static bool Melting(FName K) {return K=="Kiln"||K=="Smelter";}
	// Cut out of the game (pack.py).
	int32 PackRoom() const;int32 Carried() const;void Provide();int32 RoomFor(FName K) const;bool Fits(int32 N,FName K,FName Says="full");bool FitsAll(const TArray<FWWStack>& What,FName Says="full");FWWStack TooMuch(const TArray<FWWStack>& What) const;void NoRoom(FName Says);bool FitsMade(const FGenesisDef& D);
	void Stow(FName K,int32 N);void Unload(TArray<FWWStack>& From);static const TArray<FGXSide>& SideGoals();
	bool CanMake(const FGenesisDef& D,bool Charge=false);FString WhyNot(const FGenesisDef& D) const;const TArray<int32>& NearChests() const;int32 Has(FName K) const;void Pay(const TArray<FWWStack>& Cost);
	FGXUnit* ChestHere() const;int32 ChestMove(FName Item,int32 N,bool bTell=true);void ChestAll(bool bIn);
	bool KilnKnows(const FGenesisDef& D) const;const FGenesisDef* KilnMakes(FName Raw) const;int32 KilnRole(FName Item) const;FString KilnRefuses(FName Item) const;void KilnLater(FName Done);
	TArray<int32> KilnChoices(const FGXUnit& U) const;const FGenesisDef* KilnChosen(const FGXUnit& U) const;void KilnPick(int32 Entry);bool KilnUses(const FGXUnit& U,FName Item) const;FName KilnLies(const FGXUnit& U,int32 Place) const;bool KilnFull(const FGXUnit& U,const FGenesisDef& D) const {return S->InKiln(U)>=UGenesisSave::SmeltMost||WWStacks::Count(U.Input,D.Cost[0].Item)>=UGenesisSave::SmeltMost*D.Cost[0].Count;}bool KilnOther(const FGXUnit& U,const FGenesisDef& D) const {const FName Ore=KilnLies(U,0);return !Ore.IsNone()&&Ore!=D.Cost[0].Item;}
	int32 KilnMove(FGXUnit& U,FName Item,int32 N,bool bTell);int32 SmelterMove(FGXUnit& U,FName Item,int32 N,bool bTell);void SmelterLoad();void KilnLoad(bool bOnly=false);void KilnTake();int32 KilnTest();
	FGXUnit* KilnHere() const;void Make(const FGenesisDef& D);int32 PackAmount() const;void MovePack(int32 From,int32 To);
	TArray<int32> PackMenuRows() const;int32 PackMenuHas() const;void OpenPackMenu(FName Item,bool bChest,FVector2D At,int32 N,bool bAsks=false);void ClosePackMenu();void PackMenuDo(int32 Row1);void PackMenuAnswer();
	static const FGXMeal* MealOf(FName K);void Eat(FName What,int32 Most=1);void EatChosen();FGXUnit* FireHere() const;void PutOn();
};

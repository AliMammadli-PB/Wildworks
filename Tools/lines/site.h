// As much of the player, the session and the world as building passes through. What the world would say of a place is thrown for: see bMet. For lines_test.cpp.
#pragma once
#include "GenesisWorld.h"
#include "GenesisFuel.h"
#include "WWInventoryComponent.h"
inline uint64 GFrameCounter=1;
struct FLinearColor {float R=0,G=0,B=0,A=1;};
struct FGuard {std::function<void()> F;~FGuard() {F();}};
#define ON_SCOPE_EXIT FGuard Guard1; Guard1.F=[&]()
template<class T> struct TWeakObjectPtr {T* P=nullptr;TWeakObjectPtr()=default;TWeakObjectPtr(T* X):P(X) {}bool IsValid() const {return P!=nullptr;}T* operator->() const {return P;}T* Get() const {return P;}};
struct AStaticMeshActor:AActor {bool bGone=false;void Destroy() {if (bGone) UE_LOG(LogTemp,Error,"a body is destroyed twice");bGone=true;}void SetActorRotation(FRotator) {}void SetActorLocationAndRotation(FVector,FRotator) {}};
struct UWorld {double GetTimeSeconds() const {return 0;}};
struct FCapsule {FVector At;FVector GetComponentLocation() const {return At;}double GetScaledCapsuleRadius() const {return 34;}double GetScaledCapsuleHalfHeight() const {return 88;}};
namespace GXC {inline const FLinearColor HoloPlan;}
class AWWCharacter:public UObject
{
public:
	UWWInventoryComponent* Inventory=new UWWInventoryComponent;
	FVector At;
	int32 UiSelect=0,UiMove=0,UiBack=0,PickSounds=0;
	bool bSwim=false;
	FVector GetActorLocation() const {return At;}
	FRotator GetActorRotation() const {return FRotator::ZeroRotator;}
	void Sound(int32,float) {}
	mutable FCapsule Capsule;
	const FCapsule* GetCapsuleComponent() const {Capsule.At=At;return &Capsule;}
};
struct FGXVisual {TWeakObjectPtr<AStaticMeshActor> Body,Part,Light;TArray<FVector> Path;TArray<float> Along;};
struct FGXLarge {FVector Sock;double Mouth=0,Flank=0,In[3]={0,0,0};};
struct FGXCoop {struct {void Add(int32,const TArray<FWWStack>&) {}} Buried;bool Two() const {return false;}static FGXCoop& Get() {static FGXCoop One;return One;}};
inline FString WWKeySays(const char* K) {return K;}
inline void WWPuff(UObject*,FVector,FLinearColor,float,int32) {}
struct FGXDeposit {FName Item;float Rich=1;};
struct FGXSpot {FName Kind;FVector At;};
class UGenesisSession:public UObject
{
public:
	AWWCharacter* C=new AWWCharacter;
	UGenesisSave* S=nullptr;
	static constexpr int32 SlotMost=40,EndlessMost=250;
	static int32 SlotsFor(int32 N) {return (FMath::Max(0,N)+SlotMost-1)/SlotMost;}
	static int32 SlotsOf(const TArray<FWWStack>& What);int32 PackUsed() const;struct FPackSlot{int32 Stack=0,Count=0;};TArray<FPackSlot> PackSlots() const;
	static constexpr double BeltMost=2500,BeltLeast=100;
	struct FGXGoal {FName Item;int32 Count;};
	struct FGXSide {int32 Era;FGXGoal Goal;};
	int32 Reached(const FGXGoal&) const {return 0;}
	static const TArray<FGXSide>& SideGoals() {static const TArray<FGXSide> None;return None;}
	struct FGXPort {int32 At;bool Out;int32 N;FVector Pos,Way;bool Open;bool Fits;};
	struct FGXLed {bool bOk=false,bSure=false,bWire=false,bOut=true;FVector A,WayA,B,WayB,First,FirstWay;FGXLay Lay;TArray<FVector> Line;TArray<double> Longs;FString Met;int32 MetBy=0;} Led;
	bool bEndless=false,bGuest=false,Valid=false,bDraft=false,bBend=false,bBendEnd=false,StartOut=true,Ground=false,Aboard=false;
	int32 Unit=-1,Link=-1,Plot=-1,FaultPlot=-1,StartId=0,StartGate=-1,PortHot=-1,CutLink=-1,Support=0,BeltUp=0,BeltForm=1;
	int64 TrimAt=0;
	double CutAt=0;
	float ToastTime=0,Action=0,ActionLength=0,Yaw=0,DeckYaw=0,BendTurn=0,ChestReach=3000;
	FName Pending,Building,Fault;
	FVector Placement,BendAt;
	FString Toast;
	TArray<FVector> BeltPosts;TArray<float> BeltTurns;TArray<int32> BeltForms;
	TArray<FGXPort> Ports;
	TArray<FGXVisual> Bodies,Lines;
	TArray<TWeakObjectPtr<AStaticMeshActor>> SiteBodies;
	mutable TArray<int32> Stores;
	mutable uint64 StoresAt=0;
	// What the world would say.
	bool bMet=false; // something stands in the way of whatever is led now
	double Room=100; // under a cabin
	FString Unfit(FVector,FVector,FVector,FVector,const FGXLay&,int32,int32) const {return bMet?"in the way":"";}
	FString WireMeets(FVector,FVector) const {return bMet?"in the way":"";}
	double RopeRoom(FVector,FVector) const {return Room;}
	bool InMine(FVector) const {return false;}
	bool PumpWater(FVector) const {return true;}
	bool InRoom(const FGXUnit&,FVector) const {return false;}
	static bool HouseUnder(const FGXUnit&,const FVector&) {return false;}
	const FGXDeposit* DepositAt(FVector) const {static const FGXDeposit Bed{"IronOre",1};return &Bed;}
	TArray<FGXSpot> Spots() const {return {};}
	int32 NearTruck() const {return -1;}
	void PackTruck(int32) {}
	int32 SeaKey() const {return 0;}
	void PackBoat() {}
	static const FGXLarge* Large(FName) {return nullptr;}
	FVector Socket(const FGXUnit& U) const {return U.Pos;}
	static float PlugYaw(const FGXUnit& U) {return U.Yaw;}
	void WireEnds(const FGXUnit& A,const FGXUnit& B,FVector& P,FVector& Q) const {P=A.Pos;Q=B.Pos;}
	FName Shape(FName K,bool=true) const {return K;}
	void ClearAisle(FVector,FVector) {}
	void ClearWood(FVector,FVector) {}
	FVector HouseMiddle(const FGXUnit& U) const {return U.Pos;}
	static FVector HouseWide(bool) {return FVector();}
	void Tidy(FName,AStaticMeshActor*) {}
	void Vanish(int32 I) {if (!S->Units.IsValidIndex(I)) UE_LOG(LogTemp,Error,"nothing there to vanish");}
	void VanishLink(int32 I) {if (!S->Links.IsValidIndex(I)) UE_LOG(LogTemp,Error,"no line there to vanish");}
	void Appear(int32) {}
	template<class... A> void Clatter(A...) {}
	void LookAt() {}
	FString Tr(const TCHAR*,const TCHAR* En,const TCHAR*) const {return En;}
	FString Name(FName K) const {const auto* D=S->Def(K);return D?D->English:K.ToString();}
	int32 Said=0;
	void Feedback(const FString& Text) {Toast=Text;ToastTime=3;Said++;}
	bool Self(const char*) {return true;}
	bool Self(FName) {return true;}
	bool SelfLacks(const FGenesisDef&) {return true;}
	bool Shut(const FGenesisDef&) const {return false;}
	bool OneIsSet(FName) const {return false;}
	void HandsOff() {}
	bool CanDraft(const FGenesisDef& D) const {return D.Era<=S->Age()&&!S->Kept(D.Item)&&!Shut(D);}
	bool CanMake(const FGenesisDef& D,bool Charge=false) {if (D.Era>S->Age()||S->Kept(D.Item)) return false;for (const auto& T:D.Cost) if (Has(T.Item)<T.Count) return false;if (Charge) Pay(D.Cost);return true;}
	FString WhyNot(const FGenesisDef&) const {return "missing";}
	FString WhyNotHere() const {return "not here";}
	FVector FeetSpot() const {return C->At;}
	void AddPickup(FName,FVector,int32,int32,float) {}
	FGXUnit* Target() const {return S->Units.IsValidIndex(Unit)?&S->Units[Unit]:nullptr;}
	void SpawnUnit(const FGXUnit&) {Bodies.AddDefaulted_GetRef().Body=new AStaticMeshActor;}
	void SpawnSite(const FGXSite&) {SiteBodies.Add(new AStaticMeshActor);}
	void SpawnLink(FGXLink& L) // straight from post to post
	{
		auto& V=Lines.AddDefaulted_GetRef();V.Body=new AStaticMeshActor;
		V.Path={S->Units[L.A].Pos};V.Path.Append(L.Via);V.Path.Add(S->Units[L.B].Pos);
		V.Along={0};
		for (int32 I=1;I<V.Path.Num();I++) V.Along.Add(V.Along.Last()+float(FVector::Dist(V.Path[I-1],V.Path[I])));
		L.Length=V.Along.Last();
	}
	static FVector RoomOf(FName,FVector Where,const FQuat&,FVector& Middle) {Middle=Where+FVector(0,0,60);return FVector(60,60,60);}
	void HoloTint(AStaticMeshActor*,FLinearColor,float) const {}
	template<class F> void EachPiece(F Do) const {for (const auto& U:S->Units) Do(U);for (const auto& P:S->Sites) Do(P.U);}
	void Unlead() {StartId=0;BeltPosts.Reset();BeltTurns.Reset();BeltForms.Reset();BeltUp=0;}
	// Cut out of the game (lines.py).
	int32 PackRoom() const;int32 Carried() const;void Provide() {}int32 RoomFor(FName K) const;bool Fits(int32 N,FName K,FName Says="full");bool FitsAll(const TArray<FWWStack>& What,FName Says="full");FWWStack TooMuch(const TArray<FWWStack>& What) const;void NoRoom(FName Says);
	struct FGXDoomed {int32 Id=0;bool bPlan=false,bLink=false;FName Kind;int32 From=0,To=0,Out=0,In=0;TWeakObjectPtr<AStaticMeshActor> Shell;};
	FGXDoomed WreckAim;TArray<FGXDoomed> Doomed;int32 WreckAt(const FGXDoomed& X) const;TArray<FWWStack> WreckGives(const FGXDoomed& X) const;bool TakesBack();int32 WreckNow();
	void Stow(FName K,int32 N);
	FVector Gate(const FGXUnit& U,bool Out,int32 N,FVector& Way) const;TArray<int32> Doors(const FGXUnit& U,bool Out,bool Pipe) const;int32 FreeGate(const FGXUnit& U,bool Out,bool Pipe=false,int32 Want=-1) const;
	void AddUnit(FName K,FVector Where,float Heading,int32 Parent=0,int32 Id=0,bool bBig=false);void AddLink(int32 From,int32 To,FName Kind,int32 Out=-1,int32 In=-1,const FGXLay& Lay=FGXLay());
	const TArray<int32>& NearChests() const;int32 Has(FName K) const;void Pay(const TArray<FWWStack>& Cost);void AfterBuilt();void Place();void Remove();void EraseLink(int32 I);void DropLink(int32 I);void DropEnds();
	void Join(int32 First,int32 Last,FName Kind,int32 GateOut,int32 GateIn,FGXLay Lay);void EndOpen();bool PlaceCut();
	struct FGXTie {FGenesisDef Dear;FGXLay Lay;int32 First=0,GateOut=-1,GateIn=-1,Learner=0;bool bOver=false;};
	void PlaceLink(const FGenesisDef& D);void SetBend();bool MayJoin(const FGXUnit* U);void TieFrom(FGXTie& T,FGXUnit*& U,const FGXPort* Hot);void TieOver(FGXTie& T,const FGXUnit& U,const FGenesisDef& D);
	bool TieReaches(const FGXTie& T,const FGXUnit& Source,const FGXUnit& U);bool TieFeeds(FGXTie& T,const FGXUnit& Source,const FGXUnit& U);bool TieClear(const FGXTie& T,const FGXUnit& Source,const FGXUnit& U);void TurnWheels(int32 First,int32 Last);
	void AddSite(FName K,FVector Where,float Heading,int32 Parent);const FGXUnit* PieceOf(int32 Id) const;bool Bears(int32 Id) const;void DraftOrNot();bool PlotFeed(bool bSay,bool bQuiet=false);void PlotDone(int32 I);void PlotDrop(int32 I);TArray<FWWStack> PlansLack() const;
	void DropUnit(int32 I);
};

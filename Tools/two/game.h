// The parts of the game that the co-op code speaks to, without a picture: a save, a character, a session. For Tools/two (see ue.h).
#pragma once
#include "ue.h"
#include "GenesisWorld.h"
#include "GenesisCoop.h"
#include "WWTalk.h"
#include "WWDiary.h"
#include "WWSettings.h"
#include "WWText.h"
struct UWWInventoryComponent:UActorComponent
{
	TArray<FWWStack> Stacks;
	bool Add(FName K,int32 N) {return WWStacks::Add(Stacks,K,N);}
	int32 CountOf(FName K) const {return WWStacks::Count(Stacks,K);}
	const TArray<FWWStack>& GetStacks() const {return Stacks;}
};
struct UCameraComponent {FVector GetComponentLocation() const {return {};}FVector GetRightVector() const {return {0,1,0};}};
struct UCapsuleComponent {float GetScaledCapsuleHalfHeight() const {return 88;}float GetScaledCapsuleRadius() const {return 34;}};
struct AWWAnimal:AActor
{
	int32 Tag=0;bool bEcho=false,bDead=false,bTame=false;double Since=0;
	void Lead(bool) {}
	bool Calm() const {return true;}
	bool Fresh() const {return true;}
	void Talk(FArchive&) {}
	static void Hear(class UGenesisSession&,FArchive&,int32) {}
};
struct AWWResourceNode:AActor
{
	bool bSpent=false;
	void StayFelled(FVector) {}
	bool OwnStump() const {return true;}
	void SetActorEnableCollision(bool) {}
	void Regrow() {}
	bool Marked() const {return true;}
};
struct AWWCharacter:AActor
{
	bool bMenu=false,bSwim=false,bReporting=false;
	FVector Stood;FRotator View;
	int32 UiSelect=0,UiMove=0,ForgeSounds=0;
	UCameraComponent Eye;UCapsuleComponent Body;UWWInventoryComponent Pack;APlayerController PC;
	UCameraComponent* Camera=&Eye;UWWInventoryComponent* Inventory=&Pack;
	UCapsuleComponent* GetCapsuleComponent() {return &Body;}
	APlayerController* GetController() {return &PC;}
	FRotator GetControlRotation() const {return View;}
	void Sound(int32,float) {}
	void OpenBox(const FString&,const FString&,TFunction<void(const FString&)> Does) {Does(Typed);}
	FString Typed;
};
class FGXLobby {public:bool bNaming=false;void Tell(const FString&) {}void EdgeShut() {}};
struct FGXKept {bool bWhole=false;float Time=0;};
struct FGXTables {bool bChess=false,bDomino=false;};
namespace GXC {inline const int HoloPlan=0;}
struct FGXBody {TWeakObjectPtr<AActor> Body,Part,Light;};
struct FGXItem {int32 Id=0;TWeakObjectPtr<AActor> Model;};
class UGenesisSession
{
public:
	UGenesisSave* S=nullptr;AWWCharacter* C=nullptr;
	bool bPlaced=false,bReady=false,bGetsReady=false,bFilm=false,bLobby=false,bGuest=false,NoSave=false,bTidy=false,bRides=false,bMapStale=false;
	int32 Title=0,TitleRow=0,SlotNo=1,Slot=0,TrimAt=-1,Plot=-1,UndoPlot=-1,FaultPlot=-1,Unit=-1,Link=-1,Pickup=-1,Driving=-1,Craft=0;
	float ToastTime=0,LoadShown=0,Intro=0,EraShow=0,Acc=0;
	bool Aboard=false,bHurt=false;
	FString Toast;
	FGXLobby Page;FGXLobby* Lobby=&Page;
	FGXTables Its;FGXTables* Tables=&Its;
	TArray<FGXKept> Kept;
	UAudioComponent* MateVoice=nullptr;
	TArray<TWeakObjectPtr<AWWAnimal>> Beasts;
	TArray<FGXBody> Bodies;TArray<FGXItem> Items;TArray<TWeakObjectPtr<AActor>> SiteBodies;TArray<TWeakObjectPtr<UPrimitiveComponent>> Forage;
	void Feedback(const FString& Text);
	void Self(const char* What);
	bool Alive() const {return !bHurt;}
	bool BedTime() const {return true;}
	void OpenLobby(bool bOpen);
	void Play(int32 Index,bool Fresh,int32 N,bool bBefore=false);
	void Save(bool) {}
	static FString SlotFile(int32,int32 N) {return FString::Printf(TEXT("Slot%d"),N);}
	FVector SafePlace() const {return {100,200,300};}
	TArray<uint8> WorldFor(const FString& Who,const FString& Called);
	void Learn(FGXNews& N,TArray<FWWStack>& Owe);
	void Right(FGXTruth& T);
	void Replay(FVector,FVector,FVector) {WWSays("blow",FString());}
	FGXStand Standing() const;
	void SkipNight();
	void Raised() {WWSays("raised",FString());}
	void Picked(FName What,int32 Way) {WWSays("picked",FString::Printf(TEXT("%s %d"),*What.ToString(),Way));}
	FString PickSays(FName What,int32 Way) const {return FString::Printf(TEXT("pick %s %d"),*What.ToString(),Way);}
	void Carve(int32 Meat,int32 Hide) {C->Pack.Add("RawMeat",Meat);C->Pack.Add("Hide",Hide);}
	void Stow(FName K,int32 N) {C->Pack.Add(K,N);}
	const FGXUnit* Target() const {return nullptr;}
	int32 Dropped=0;
	// Only what is seen of it is missing.
	void DropUnit(int32 I) {S->Units.RemoveAt(I);S->Connect();}
	void DropLink(int32 J) {S->Links.RemoveAt(J);S->Connect();}
	void VanishLink(int32) {}
	void Vanish(int32) {}
	void SpawnSite(const FGXSite&) {}
	void HoloTint(AActor*,int,float) {}
	void SpawnUnit(const FGXUnit&) {Bodies.AddDefaulted_GetRef();}
	void SpawnLink(const FGXLink&) {}
	void Tidy(FName,AActor*) {}
	void ClearWood(FVector,float) {}
	static FVector HouseMiddle(const FGXUnit& U) {return U.Pos;}
	static float HouseWide(bool) {return 0;}
	void Appear(int32) {}
	void Garage() {}
	bool Steers(int32 I) const {return I==Driving;}
	void AddPickup(FName,FVector,int32,int32,float) {}
	void Sweep(UPrimitiveComponent*) {}
	void PutBack(int32) {}
	void Fell(FVector At,FVector Where) {S->Cut.Add(At);S->CutWhere.Add(Where);S->CutAt.Add(S->Time);}
	void Lend(FVector,float,int32) {}
	void Scar(AWWResourceNode*) {}
	void PruneAt(FVector P) {S->Pruned.Add(P);}
	void Awaken(bool) {}
	void Moor() {}
	void Sort() {}
	void Provide() {}
	static double Frac(double V) {return V;}
};

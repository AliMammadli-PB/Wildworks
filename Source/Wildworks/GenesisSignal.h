// The story of "23:16": the radio with its crank, the half minute at 23:16 every night in which the island's current is cut, the night that begins again when
// the voice was lost, the shadow at the fire, what is heard under water, and the two knocks he tries a dream with. A part of the session with a class of its
// own (GenesisSession.h, Signal). What has happened is in S->Milestones and S->Seen, all by names that begin with "S."; S->CallNight, S->Missed are its two numbers.
// What is said and when: Tools/story.json, through Tools/story_lines.py. The story before it (İlkin the engineer, the letters, four endings) sleeps: -gxoldtale wakes it.
#pragma once
#include "GenesisSession.h"

class FGXSignal
{
	UGenesisSession& Home;
	TObjectPtr<AWWCharacter>& C; // the session's own two, by the names they have there
	TObjectPtr<UGenesisSave>& S;
public:
	explicit FGXSignal(UGenesisSession& Whose):Home(Whose),C(Whose.C),S(Whose.S) {}
	enum class EWhy : uint8 {None,Machine,Fuel,Wire,Load,Hand,Box,Air}; // why the voice was lost: no generator, nothing in it, no line to the radio, too much on it, he let go of the crank, the old box is not on the line, the well took the air

	static bool Old();  // the story before this one is told instead
	bool Tells() const; // it is the story of this world: not of a creative one, nor of a guest's
	bool On() const;    // and it goes on now
	bool Opens() const {return Tells()&&S->Era<1&&S->Units.IsEmpty()&&!S->Awakened;} // a new game: how it began is shown (GenesisScene.cpp, "giris"), from its beginning again if he left in the middle of it
	bool Has(const TCHAR* Step) const {return S->Milestones.Contains(FName(Step));}
	void Mark(const TCHAR* Step);
	void Land();        // the first moment of a new game
	void Tick(float Dt);
	void Knock();       // his two knocks
	float Clock() const; // how fast the hours go: 1, twice that beside the shadow, 0 while 23:15 waits for him
	float Works() const {return Fell>0?0.f:Clock()>1?2.f:1.f;} // and how fast the factory works
	bool Early(FName Kind) const; // open to be built before the house stands
	float Wakes(float Morning) const; // the hour sleep takes him to
	bool Dream(bool bBed); // the night is to pass (bBed: he lies down; else he fell asleep by his fire). True: not yet, his friend comes first (GenesisDream.cpp)
	AActor* Friend() const {return Rauf.Get();} // by the fire, or nobody
	bool Dreaming() const {return Dreamt>=0;}
	void DreamDraw(AWWHUD& H,float W,float K) const;
	void Slept();       // he has slept; the night after the first whole sentence he dreamt
	int32 ShelfNow();   // the shelf of the building list on which lies what is asked for, once for each such thing; else -1
	bool Stills() const {return Fell>0;} // it is dark, the night is about to begin again
	FString Goal() const;
	// The radio in his hand: a tap of its key takes it out and puts it away, and Rauf talks over it by day too; held, the key turns the crank.
	bool InHand() const {return bOpen;}
	bool Raised() const {return Up>0;} // or on its way up or down
	float HandUp() const {return Up;}
	float Cranks() const {return Crank1;}     // 1: the right hand is on the crank
	bool Grip(int32 Side,FTransform& Out) const; // where that hand holds it, before the eye
	float Closes(int32 Side) const {return Side&&!bGrip?.34f:.95f;} // how far its fingers are bent there
	void PutAway() {bOpen=false;}
	bool Presses() const; // what it asks for cannot wait: it stands large in the corner, in the place of the goal
	bool Cuts() const;    // the box of the cut stands under the crosshair
	bool Shows(FVector& At,FString& What) const; // where the next step is, or what he lacks once he has failed twice
	bool Stuck() const; // what any clock shows is 23:16, from the cut until the current is back: 23:17 is seen for the first time in the lighthouse
	FString UnitSays(const FGXUnit& U) const; // the line under the crosshair at the radio
	// ---- GenesisTrail.cpp: what stands on the island for it, and the order of its steps after the first night
	void SceneOver(const FString& Name,int32 Pick); // a scene has been watched to its end; Pick: which of two was chosen
	int32 Reach() const;       // which of the story's things E would use now, or 0 (GenesisSea.cpp, SeaKey)
	FString ReachSays(int32 What) const;
	void ReachUse(int32 What);
	bool Takes(FGXUnit& U);  // E at a thing that was built: true, it was meant for the story
	bool AtStation();        // E at the computer house
	FString StationSays() const;
	bool Hides(FName Kind) const; // not to be seen on the shelves yet
	FGXUnit* ShoreFire() const; // the fire of the last shore
	bool Burning() const {return Has(TEXT("S.fire1"))&&!Has(TEXT("S.filter"));} // the well is on fire
	bool Stands(FName Kind) const {return S->Units.ContainsByPredicate([Kind](const FGXUnit& U){return U.Kind==Kind;});}
	static bool Single(FName Kind) {return Kind=="Radio"||Kind=="Antenna"||Kind=="Reader";} // there is one of it
	bool Target(FVector& At,FString& What) const; // where the next step is
	void Jump(const FString& Step); // dev: as if everything up to that step were done
	void Draw(AWWHUD& H,float W,float K);
	FString Where() const; // dev: how far the story is, and what it asks for

	static constexpr double CallAt=23+16/60.,WarnAt=22+55/60.,WaitAt=23.25,AgainAt=21,LandAt=15;
	static constexpr float CutLong=30,Reserve=8,DarkLong=7.4f;
	static constexpr float NeedAntenna=12,NeedReader=75,NeedOil=145,NeedStored=14400; // kW, and kW seconds: four kWh
	static constexpr int32 NeedFilters=4;
	void Beep(const TCHAR* Name,float Loud,float High=1);
	FVector Spot(const TCHAR* Name) const {const FVector* P=Spots.Find(FName(Name));return P?*P:FVector::ZeroVector;}
	void Glow(class UStaticMeshComponent* M,bool bLit,float Of=1); // the green lamp on the radio's face
	void LieBy(bool bThere,float Of=1); // the radio on the ground beside his head, after the fall; Of: how strongly its lamp still beats
	bool Fallen() const {return Fell1.IsValid();}
	float Shine() const {return Fallen()?LiesLit:1+3*FMath::SmoothStep(0.f,1.f,Up);} // so many times the hands' own light: held up against the sky the radio was a black block; by day that is about a quarter of the sun
	static constexpr float LiesLit=5; // it gets so many times what the hands get: its front looks away from the sky, and was black
	static FVector RadioBy() {return FVector(4+58*.342,9+58*.94,0);} // where, from his feet: forward and to the right
	FString Places() const; // for the walks: what stands where, and how it lies on the ground
private:
	double Hours() const {return S->Time/180.+8;} // since the first midnight
	int32 Night() const {return FMath::FloorToInt32((Hours()-12)/24);} // from noon to noon
	double HourAt(double Hour) const {return 24.*Night()+Hour;} // that hour of this night, in Hours
	void SetClock(double To) {S->Time=float((To-8)*180);}
	const FGXUnit* Radio() const;
	EWhy Lacks() const;
	FString Keeps(const FGXUnit& R) const; // how long the batteries on its line would carry all that hangs there through the cut
	double WoodLasts() const; // until which hour the generators beside the radio run, in Hours
	bool MayHold() const;
	bool MayCrank() const;
	void ChatTick(float Dt);
	const struct FGXChat* NextChat() const; // what Rauf would say now
	void CrankTick(float Dt);
	void CallTick(float Dt);
	void Begin();
	void Lose(EWhy Of);
	void Keep();
	void FireTick(float Dt);
	void WaterTick(float Dt);
	void KnockTick(float Dt);
	int32 NextDream() const;
	bool BySide(const FVector& Fire,double From,double Far,double Least,double Most,FVector& At) const;
	AActor* SitDown(const FVector& Over,const FVector& Faces); // the friend, as high as one sits on a stump, turned to that
	static class UStaticMesh* Stump(); // what he sits on
	void DreamTick(float Dt);
	void Wake();
	void Tell(float Dt);
	bool Once(const TCHAR* Step,const TCHAR* Scene);
	bool Quiet() const; // nothing is being said, shown or slept through
	class UAudioComponent* Loop(const TCHAR* Name);
	void Hand(float Dt);
	double Sees() const; // how straight he looks to where the voice comes from, -1 to 1
	// GenesisTrail.cpp
	void Lay();
	void Shape1(); // what stands or lies there as far as the story is
	void Ashore(); // onto the last shore, behind its fire
	void StepTick();
	FName Due() const; // the talk that tonight's 23:16 is waited for with, or none
	void Heard1(FName Talk); // it was heard to its end
	FString NextStep() const; // what to do next, after the first night
	float Power(const TCHAR* Kind) const; // kW of the line that thing hangs on; 0: there is none, or no line
	float Total() const;  // of all lines together
	float Stored() const; // of the fullest line, kW seconds
	bool Reads(bool bStation) const; // the reader runs, on enough

	bool bOpen=false,bKey=false,bTurned=false; // it is out; the key is down; it went down to turn what he builds, and is not up again yet
	float KeyFor=0,OpenFor=0,Crank1=0,Calls=0; // seconds the key is held, and it has been out; Calls: until it crackles in the pocket again
	bool bCranks=false,bFed=false,bWaits=false,bWarned=false,bFell=false;
	float Cranked=0;     // seconds in this pull
	float Left=Reserve;  // what the radio still has in it
	float CutFor=-1;     // seconds into the cut
	float Fell=0;        // seconds until the night begins again
	int32 Clicks=0,WarnNight=-1;
	EWhy Why=EWhy::None;
	float SelfRan=0;     // of the cut, seconds the radio ran on batteries
	float Sat=0,Flash=0,Under=0,Round=0;
	int32 Dreamt=INDEX_NONE,Woken=INDEX_NONE,DreamPart=0,DreamPick=0; // which dream, the one he has just woken from, how far it is, what he chose to say
	float DreamFor=0,DreamDrop=0,DreamFed=0,DreamRise=0; // DreamRise: how much higher the ground is where he walks than where he will sit
	FString DreamWay;                    // the act he comes to the fire by; empty: he sits there already
	bool bDreamBed=false;
	FVector DreamFrom=FVector::ZeroVector;FRotator DreamLook=FRotator::ZeroRotator;
	int32 Shade=0;       // the fire the shadow sits at
	float Knocks=-1,Third=-1;
	int32 Hits=0;
	FString Heard;float HeardFor=0; // what was heard, in brackets
	float Up=0,Spin=0,Think=0;
	TWeakObjectPtr<class UAudioComponent> Hiss,Ratchet;
	TWeakObjectPtr<class UStaticMeshComponent> Body,Lever;
	bool bGrip=false;    // the one in his hand has a grip on its left and a clock on it (GX_HandRadio); without that model the old one stands on his palm
	TWeakObjectPtr<class UStaticMeshComponent> Digit[4];int32 DigitNow[4]={-1,-1,-1,-1};
	void ClockFace();    // of the one in his hand
	void Reels(float Dt);
	TWeakObjectPtr<class UStaticMeshComponent> Reel[4]; // of the tape reader: left and right, the tape between them, and the right one of the reader that stands in the filter house
	float Wound=0;
	TWeakObjectPtr<class AStaticMeshActor> Fell1; // the radio beside his head
	TWeakObjectPtr<AActor> Rauf;
	FName Tonight;       // the talk this cut is waited for with
	float ReadRan=0;     // of the cut, seconds the reader ran on batteries
	bool bLaid=false,bDream=false,bEvening=false;
	int32 Stood=-1,Shelved=0; // which of the single things stand; what the building list was last opened for
	int32 Rounds=0;      // how often the last night by the fire has come again
	TMap<FName,FVector> Spots;
	TMap<FName,TWeakObjectPtr<class AStaticMeshActor>> Props;
	TWeakObjectPtr<class AWWResourceNode> VestTree; // what Rauf's jacket hangs on
	FVector VestAt=FVector::ZeroVector,VestTrunk=FVector::ZeroVector; // its place in the wood, and where that tree stands, once it is chosen
	double VestLook=0;
	bool bVestFell=false,bVestWide=false; // Wide: none close by will do, it is looked for further round
	void HangVest();
	TWeakObjectPtr<class UPointLightComponent> Blaze; // the fire of the well: its light, its tongues, and when the next smoke goes up
	TArray<TWeakObjectPtr<class UStaticMeshComponent>> Tongues;
	float BlazeAt=0,Waited=0; // Waited: how long 23:15 has stood still for his way to the lighthouse
	void BlazeTick(float Dt);
};

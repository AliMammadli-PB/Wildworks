// The domino table in the cellar of the big house: "101" and "Telefon" (to 365) against the robot. The rules and its head are DominoGame.h, where the tiles are and
// what the hands do DominoTable.h; here it is shown, heard, sat down to and written into the save. The rules and where they come from: docs/DOMINO.md.
// It is built like the chess table (GenesisChess.cpp), and its robot has the same parts. In the table's frame nought is its middle on the floor, the player sits
// at -X, the robot at +X, Y is to the player's right. He plays on a flat table drawn over the picture (bFlat), or with one key on the table itself.
#include "GenesisTables.h"
#include "DominoTable.h"
#include "GenesisCoop.h"
#include "GenesisParty.h"
#include "GenesisPaint.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWHUD.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Async/Async.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "CanvasItem.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "TextureResource.h"
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))

// One thought, away from the game's thread. Whoever does not want its answer any more says stop and lets go of it.
struct FGXDominoMind
{
	std::atomic<bool> bStop{false},bDone{false};
	WWDomino::FPut Found;
};
struct FGXDomino
{
	struct FSet // one for each house that has the table; all of them show the same game
	{
		int32 Unit=0;
		TWeakObjectPtr<UStaticMeshComponent> Root,Upper1[2],Fore1[2],Hand1[2],Finger1[2][2],Head1,Eyes1;
		TWeakObjectPtr<UStaticMeshComponent> Stones[WWDomino::Tiles];
	};
	TArray<FSet> Sets;
	WWDomino::FBoard1 Table;
	FString Kept;                     // what the save says, as it was last read or written
	int32 Kind1=0,NextKind=0,Level1=1,NextLevel=1;
	bool bOn=false;                   // a match lies there
	double Took=0;bool bWhole1=false; // seconds he sat over it; it was begun in this session, so that they are all of them
	int32 Score1[2][3][2]={};         // of each game and level: matches won, lost
	TSharedPtr<FGXDominoMind,ESPMode::ThreadSafe> Mind;
	float Waited=0,Least=1;           // how long it has thought, or somebody could not go on; how long it takes at the least

	// At the table
	int32 SitsAt=0;                   // the house he sits in
	TWeakObjectPtr<ACameraActor> Eye;
	FVector Gaze=FVector(50,0,112);
	float Health1=0,Aside=0;          // Aside: degrees he looks past the middle, for the panel's sake
	bool bAsk=false,bFlat=true;       // the choice before a match is open; the flat table
	int32 Chosen=-1;                  // the tile that asks which end it goes to
	WWDomino::FPut Next1;             // played while the robot's hands were still at work: the table comes to it when they are away
	int32 NextSlot=-1;                // the same for a tile out of the market
	TArray<TPair<FBox2D,int32>> Spots;
	int32 SpotOn=0;
	FString Told1;float ToldAge=99;   // what has just happened, in a line over the hand
	double Px=20;FVector2D Mid1=FVector2D(4,0); // the flat table: so many units to a centimetre, and what lies in its middle

	// The robot
	FRotator Turned=FRotator(-14,0,0);
	float BlinkIn=3,Look1=0,LookAt1=0;
	bool bHums[2]={false,false};
	WWDomino::V3 WristWas[2]={WWDomino::FBoard1::Idle(0),WWDomino::FBoard1::Idle(1)};

	bool Going() const {return bOn&&!Table.M.bEnded;}
	bool Free() const {return Going()&&!bAsk&&Table.Mine()&&Next1.None()&&NextSlot<0&&(bFlat||!Table.Busy());} // he may do something
	void LetGo() {Chosen=-1;}
	void Forget() {if (Mind) Mind->bStop=true;Mind.Reset();Waited=0;}
	~FGXDomino() {Forget();}
	FSet* Of(int32 Unit) {return Sets.FindByPredicate([&](const FSet& X){return X.Unit==Unit&&X.Root.IsValid();});}
	FString Which1() const {static const TCHAR* const L[]={TEXT("weak"),TEXT("medium"),TEXT("strong")};return FString::Printf(TEXT("%s, %s robot"),Kind1?TEXT("Telefon to 365"):TEXT("101"),L[Level1]);} // for the diary
	void Note1(const TCHAR* How) const
	{
		const auto& M=Table.M;
		WWNote(TEXT("DOMINO %s: %s, player %d robot %d, %d hands, %.0f s at the table%s"),How,*Which1(),M.Score[0],M.Score[1],M.Hands,Took,bWhole1?TEXT(""):TEXT(" since the save was opened"));
	}
	void Count1() // called once, right after what ended it
	{
		if (!bOn||Table.M.Winner<0) return;
		Score1[Kind1][Level1][Table.M.Winner?1:0]++;
		Note1(Table.M.Winner?TEXT("the robot won"):Table.M.bStraight?TEXT("the player won with 35"):TEXT("the player won"));
	}
	void Tell(const FString& Said) {Told1=Said;ToldAge=0;}
	void Read(const FString& From);
	FString Write() const;
};
namespace WWFelt
{
	enum : int32 {Weak=1,Middle=2,Strong=3,To101=4,To365=5,Start=6,Anew=7,Leave=8,GoOn=9,View=10,NextHand=11,Versus=12,Beside=13,LTile=100,LSlot=200,End=300};
	static const FVector Seat(-82,0,133);
	constexpr double PanelWide=400,Left=40,StripHigh=84,BoardTop=116,HandHigh=176; // of a screen 1080 high
	static FVector To(const WWDomino::V3& P) {return FVector(P.X,P.Y,P.Z);}
	static void Bring(UStaticMeshComponent* M,const FTransform& At) {if (M&&!M->GetRelativeTransform().Equals(At,.0005)) M->SetRelativeTransform(At,false,nullptr,ETeleportType::TeleportPhysics);}
	static FTransform Lies(const WWDomino::FPose1& P) // 90: it stands on its long edge's end and its face looks back along its own way
	{
		return FTransform(FRotator(P.Pitch,P.Yaw,0).Quaternion(),To(P.At));
	}
	static FBox2D Area(double W) {return FBox2D(FVector2D(Left,BoardTop),FVector2D(W-PanelWide-60,1080-24-HandHigh-10));}
	// Where a tile would lie if it were put there. False: it may not.
	static bool Would(const WWDomino::FRound& R,WWDomino::FPut P,WWDomino::FPlace& Out)
	{
		WWDomino::FRound Then=R;
		Then.Put(P);
		std::vector<WWDomino::FPlace> All;
		WWDomino::Layout(Then,WWDomino::FArea(),All);
		for (int32 I=0;I<Then.NLaid&&I<int32(All.size());I++) if (Then.Laid[I].Tile==P.Tile) {Out=All[size_t(I)];return true;}
		return false;
	}
	// Where this tile may go. On an empty table, or if two ends come to the same, it is one.
	static TArray<WWDomino::FPut> Goes(const WWDomino::FRound& R,int32 T)
	{
		WWDomino::FPut All[WWDomino::Tiles*WWDomino::Arms];
		TArray<WWDomino::FPut> Out;
		const int32 N=R.Legal(All);
		for (int32 I=0;I<N;I++) if (All[I].Tile==T&&(R.NLaid>0||Out.IsEmpty())) Out.Add(All[I]);
		return Out;
	}
}
// ---- what is written into the save: "1|on game level solid|twelve numbers|the match (FMatch::Write)"
FString FGXDomino::Write() const
{
	const bool bGoing1=bOn&&Table.M.Winner<0;
	FString Out=FString::Printf(TEXT("1|%d %d %d %d|"),bGoing1?1:0,Kind1,Level1,bFlat?0:1);
	for (const auto& K:Score1) for (const auto& L:K) for (const int32 N:L) Out+=FString::Printf(TEXT("%d "),N);
	return Out+TEXT("|")+(bGoing1?FString(UTF8_TO_TCHAR(Table.M.Write().c_str())):FString());
}
void FGXDomino::Read(const FString& From)
{
	Forget();
	Kept=From;
	bOn=false;LetGo();Next1=WWDomino::FPut();NextSlot=-1;ToldAge=99;Took=0;bWhole1=false;
	for (auto& K:Score1) for (auto& L:K) for (int32& N:L) N=0;
	Table.Begin(WWDomino::Hundred,1);Table.Finish();
	TArray<FString> Parts,Words;
	From.ParseIntoArray(Parts,TEXT("|"),false);
	if (Parts.Num()<4||Parts[0]!=TEXT("1")) return; // an older save has nothing here
	auto Number=[&](int32 I){return Words.IsValidIndex(I)?FCString::Atoi(*Words[I]):0;};
	Parts[2].ParseIntoArrayWS(Words);
	for (int32 I=0;I<12;I++) Score1[I/6][I/2%3][I%2]=FMath::Max(0,Number(I));
	Parts[1].ParseIntoArrayWS(Words);
	NextKind=Kind1=FMath::Clamp(Number(1),0,1);NextLevel=Level1=FMath::Clamp(Number(2),0,2);bFlat=Number(3)!=1;
	if (Number(0)) bOn=Table.Resume(TCHAR_TO_UTF8(*Parts[3]));
}

// ---- the table is put into the house
void FGXTables::DominoDress(const FGXUnit& U,FGXVisual& V,const FTransform& At,bool bHigher)
{
	auto* House1=V.Body.Get();
	if (!House1||!S) return;
	auto Its=[&](const FString& Part)->UStaticMesh*
	{
		const FName K(*Part);
		if (const auto* M=Home.Models.Find(K)) return M->Get();
		const FString Name1=TEXT("GX_")+Part;
		return Home.Models.Add(K,LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/%s/StaticMeshes/%s.%s"),*Name1,*Name1,*Name1),nullptr,LOAD_NoWarn|LOAD_Quiet)).Get();
	};
	if (!Its(TEXT("DominoTable"))||!Its(TEXT("DominoTile66"))||!Its(TEXT("ChessRobot"))) return; // not brought in yet
	if (!Domino) {Domino=MakeShared<FGXDomino>();Domino->Read(S->Domino);}
	else if (S->Domino!=Domino->Kept) Domino->Read(S->Domino); // another save was opened
	Domino->Sets.RemoveAll([&](const FGXDomino::FSet& X){return X.Unit==U.Id||!X.Root.IsValid();});
	auto& T=Domino->Sets.AddDefaulted_GetRef();
	T.Unit=U.Id;
	auto Put=[&](const FString& Part,USceneComponent* On,const FTransform& Where,bool bSolid,bool bShadow)->UStaticMeshComponent*
	{
		auto* M=NewObject<UStaticMeshComponent>(House1);
		M->SetMobility(EComponentMobility::Movable);
		M->SetupAttachment(On);
		M->SetStaticMesh(Its(Part));
		M->SetRelativeTransform(Where);
		M->SetGenerateOverlapEvents(false);
		M->SetCollisionProfileName(bSolid?"BlockAll":"NoCollision");
		M->SetCastShadow(bShadow);
		M->SetCullDistance(bSolid?3000:1600); // it is under the ground: from farther off nobody sees it
		M->RegisterComponent();
		House1->AddInstanceComponent(M);
		return M;
	};
	auto* Root=Put(TEXT("DominoTable"),House1->GetStaticMeshComponent(),At,true,true);
	T.Root=Root;
	Put(TEXT("ChessRobot"),Root,FTransform::Identity,true,true);
	Put(TEXT("ChessStool"),Root,FTransform(FVector(-72,0,0)),true,true);
	T.Head1=Put(TEXT("ChessHead"),Root,FTransform(WWFelt::To(WWArm::Neck())),false,true);
	T.Eyes1=Put(TEXT("ChessEyes"),T.Head1.Get(),FTransform::Identity,false,false);
	for (int32 H=0;H<2;H++)
	{
		T.Upper1[H]=Put(TEXT("ChessUpper"),Root,FTransform::Identity,false,true);
		T.Fore1[H]=Put(TEXT("ChessFore"),Root,FTransform::Identity,false,true);
		T.Hand1[H]=Put(TEXT("ChessHand"),Root,FTransform::Identity,false,true);
		for (auto& F:T.Finger1[H]) F=Put(TEXT("ChessFinger"),T.Hand1[H].Get(),FTransform::Identity,false,true);
	}
	for (int32 I=0;I<WWDomino::Tiles;I++) T.Stones[I]=Put(FString::Printf(TEXT("DominoTile%d%d"),WWDomino::Low(I),WWDomino::High(I)),Root,WWFelt::Lies(Domino->Table.Stones[I]),false,true);
	if (auto* Lamp=Home.Model("HangLamp")) // like the house's own one it burns while somebody is below
	{
		const FTransform Hook(FVector(0,0,bHigher?248:228)); // the rope ends at a beam, or at the bare ceiling
		auto* M=Put(TEXT("ChessRope"),Root,Hook,false,false);
		Put(TEXT("ChessRope"),Root,Hook,false,false);
		M->SetStaticMesh(Lamp);
		Home.HouseLamp(M,"Cellar",2);
	}
	DominoShow(true);
}
// Every tile, both arms and the head, as they are now.
void FGXTables::DominoShow(bool bAll)
{
	using namespace WWFelt;
	if (!Domino) return;
	auto& X=*Domino;
	const FVector Me=C->GetActorLocation();
	for (auto& T:X.Sets)
	{
		if (!T.Root.IsValid()||(!bAll&&FVector::DistSquared(T.Root->GetComponentLocation(),Me)>1500.*1500)) continue;
		for (int32 I=0;I<WWDomino::Tiles;I++) Bring(T.Stones[I].Get(),Lies(X.Table.Stones[I]));
		for (int32 H=0;H<2;H++)
		{
			const auto Pose=WWArm::Bend(H,X.Table.Wrist[H]);
			const FVector From=To(WWArm::Shoulder(H)),Elbow=To(Pose.Elbow),Wrist=To(Pose.Wrist),Up=To(Pose.Up);
			Bring(T.Upper1[H].Get(),FTransform(FRotationMatrix::MakeFromXZ(Elbow-From,Up).ToQuat(),From));
			Bring(T.Fore1[H].Get(),FTransform(FRotationMatrix::MakeFromXZ(Wrist-Elbow,Up).ToQuat(),Elbow));
			Bring(T.Hand1[H].Get(),FTransform(FRotator(0,X.Table.Turned[H],0),Wrist));
			for (int32 F=0;F<2;F++)
				Bring(T.Finger1[H][F].Get(),FTransform(FRotator(-FMath::RadiansToDegrees(X.Table.Open[H]),0,0),FVector(-2.1,0,-9.4))*FTransform(FRotator(0,180*F,0)));
		}
		Bring(T.Head1.Get(),FTransform(FRotator(X.Turned.Pitch,180+X.Turned.Yaw,0),To(WWArm::Neck())));
		if (auto* E=T.Eyes1.Get()) if (const bool bOpen=X.BlinkIn>0;E->IsVisible()!=bOpen) E->SetVisibility(bOpen);
	}
}

// ---- he sits down, and gets up
FString FGXTables::DominoSays(const FGXUnit& U) const
{
	const auto* T=Domino?Domino->Of(U.Id):nullptr;
	if (!T||FVector::DistSquared(T->Root->GetComponentLocation()+FVector(0,0,80),C->GetActorLocation())>330.*330) return FString();
	const FVector In=T->Root->GetComponentTransform().InverseTransformPosition(Home.Aim);
	if (In.X<-95||In.X>100||FMath::Abs(In.Y)>68||In.Z<-2||In.Z>180) return FString();
	return Domino->bOn&&Domino->Table.M.Winner<0?GX("Domino     E   Oyuna davam et","Dominoes     E   Go on with the game","Domino     E   Oyuna devam et"):GX("Domino     E   Robotla oyna","Dominoes     E   Play the robot","Domino     E   Robotla oyna");
}
void FGXTables::DominoUse(FGXUnit& U)
{
	auto* PC=Cast<APlayerController>(C->GetController());
	auto* T=Domino?Domino->Of(U.Id):nullptr;
	if (!PC||!T||bDomino||Home.IsModal()||Home.Frozen()||C->bBuild||Home.Action>0) return;
	auto& X=*Domino;
	const FTransform Its=T->Root->GetComponentTransform();
	const FVector From=Its.TransformPosition(WWFelt::Seat);
	X.Gaze=FVector(50,0,112);
	auto* Eye1=C->GetWorld()->SpawnActor<ACameraActor>(From,(Its.TransformPosition(X.Gaze)-From).Rotation());
	if (!Eye1) return;
	auto* Lens=Eye1->GetCameraComponent();
	Lens->SetConstraintAspectRatio(false);
	Lens->PostProcessSettings=C->Camera->PostProcessSettings;
	X.Eye=Eye1;X.SitsAt=U.Id;X.Health1=C->Health;
	X.LetGo();X.Spots.Reset();X.ToldAge=99;
	if (X.Table.M.Winner>=0) X.bOn=false;
	X.bAsk=!X.bOn;
	C->GetCharacterMovement()->StopMovementImmediately();
	PC->SetViewTarget(Eye1);
	C->SetActorHiddenInGame(true);
	bDomino=true;
	Home.Clatter(TEXT("sit"),3,TEXT("impact_wood_medium"),5,Its.TransformPosition(FVector(-72,0,48)),.4f,1.f,false);
}
void FGXTables::DominoRise()
{
	if (!bDomino) return;
	bDomino=false;
	C->SetActorHiddenInGame(false);
	if (auto* PC=Cast<APlayerController>(C->GetController())) PC->SetViewTarget(C);
	if (Domino)
	{
		auto& X=*Domino;
		if (X.Eye.IsValid()) X.Eye->Destroy();
		X.Eye.Reset();X.LetGo();X.bAsk=false;X.Spots.Reset();X.Forget();
		if (!X.Next1.None()||X.NextSlot>=0) {X.Table.Finish();DominoGoes();} // he got up before the robot's hand was out of the way
		DominoKeep();
	}
	C->Sound(C->UiBack,.35f);
	if (Home.Alive()) Home.Save();
}
void FGXTables::DominoKeep() {if (Domino&&S) S->Domino=Domino->Kept=Domino->Write();}
// What he has chosen to do is done on the table.
void FGXTables::DominoGoes()
{
	auto& X=*Domino;
	const auto P=X.Next1;
	const int32 Slot1=X.NextSlot;
	X.Next1=WWDomino::FPut();X.NextSlot=-1;
	if (!X.Going()||!X.Table.Mine()) return;
	const auto& R=X.Table.M.Now;
	if (!P.None())
	{
		bool bMay=false;
		for (const auto& G:WWFelt::Goes(R,P.Tile)) bMay|=G.Arm==P.Arm;
		if (!bMay) return;
		X.Table.Put(P);
	}
	else if (Slot1>=0&&Slot1<WWDomino::Tiles&&R.MayDraw()&&R.Market[Slot1]>=0) X.Table.Draw(Slot1);
	else return;
	X.Waited=0;X.Count1();DominoKeep();
}

// ---- time goes by
void FGXTables::DominoTick(float Dt)
{
	using namespace WWFelt;
	if (!Domino) return;
	auto& X=*Domino;
	X.Sets.RemoveAll([](const FGXDomino::FSet& T){return !T.Root.IsValid();});
	const auto* Mine1=bDomino?X.Of(X.SitsAt):nullptr;
	if (bDomino&&(!Mine1||!X.Eye.IsValid()||!Home.Alive()||Home.Title>0||C->bMenu||C->Health<X.Health1-.5f)) {DominoRise();Mine1=nullptr;} // the house is gone, or something bites: he is on his feet at once
	if (bDomino) X.Health1=C->Health;
	if (X.Sets.IsEmpty()) {X.Forget();return;}
	if (!bDomino&&S->Domino!=X.Kept) {X.Read(S->Domino);DominoShow(true);} // the friend has played on it
	if (bDomino&&X.Going()&&!X.bAsk) X.Took+=Dt;
#if !UE_BUILD_SHIPPING
	DominoPlays(Dt);
#endif
	const FVector Me=C->GetActorLocation();
	const FGXDomino::FSet* By=Mine1;
	if (!By) for (const auto& T:X.Sets) if (const FVector Off=Me-T.Root->GetComponentLocation();Off.Size2D()<900&&FMath::Abs(Off.Z)<250) By=&T; // not from the room above it
	if (!By) return;
	const FTransform Its=By->Root->GetComponentTransform();
	auto& T=X.Table;
	Dt=FMath::Min(Dt,.1f);
	const bool bFlat1=bDomino&&X.bFlat;
	T.Tick(bFlat1?Dt*1.9f:Dt); // on the flat table one plays faster: its hands keep up
	X.ToldAge+=Dt;
	if (!T.Busy()&&(!X.Next1.None()||X.NextSlot>=0)) DominoGoes();

	// What the hands and the tiles do is heard.
	for (const auto& Said:T.Heard)
	{
		const FVector At=Its.TransformPosition(To(Said.At));
		switch (Said.What)
		{
		case WWDomino::EHear::Put:Home.Clatter(TEXT("domino_put"),5,TEXT("chess_put"),4,At,.60f,1.f,false);break;
		case WWDomino::EHear::Rack:Home.Clatter(TEXT("domino_tick"),4,TEXT("chess_put"),4,At,.34f,1.f,false);break;
		case WWDomino::EHear::Lift:Home.Clatter(TEXT("domino_tick"),4,TEXT("chess_put"),4,At,.20f,1.2f,false);break;
		case WWDomino::EHear::Mix:Home.Clatter(TEXT("domino_mix"),4,TEXT("domino_tick"),4,At,.30f,1.f,false);break;
		}
	}
	T.Heard.clear();
	for (int32 H=0;H<2&&Dt>0;H++)
	{
		const double Fast=(T.Wrist[H]-X.WristWas[H]).Long()/Dt;
		X.WristWas[H]=T.Wrist[H];
		if (Fast>9&&!X.bHums[H]) {X.bHums[H]=true;Home.Clatter(TEXT("chess_servo"),4,nullptr,0,Its.TransformPosition(To(WWArm::Shoulder(H))),H?.34f:.26f,1.f,false);}
		else if (Fast<2) X.bHums[H]=false;
	}

	// Whoever cannot go on passes by himself. The robot takes from the market until one fits; when it can lay a tile it thinks on another thread.
	if (bDomino&&X.Going()&&!X.bAsk&&!T.Busy())
	{
		auto& R=T.M.Now;
		if (R.MustPass())
		{
			if (X.Waited<=0) X.Tell(R.Turn?GX("Robotun uyğun daşı yoxdur, növbə səndədir","The robot has no tile that fits, it is your move","Robotun uygun taşı yok, sıra sende"):GX("Uyğun daşın yoxdur, bazardan da götürmək olmur. Növbə robota keçir","No tile fits and none can be drawn. The robot goes on","Uygun taşın yok, pazardan da alınamıyor. Sıra robota geçiyor"));
			X.Waited+=Dt;
			if (X.Waited>=1.6f) {X.Forget();X.LetGo();T.Pass();X.Count1();DominoKeep();}
		}
		else if (R.Turn==1&&R.MayDraw())
		{
			X.Waited+=Dt;
			if (X.Waited>=(bFlat1?.25f:.45f))
			{
				TArray<int32> There;
				for (int32 I=0;I<WWDomino::Tiles;I++) if (R.Market[I]>=0) There.Add(I);
				X.Forget();
				if (There.Num()) {X.Tell(GX("Robot bazardan daş götürür","The robot draws from the market","Robot pazardan taş alıyor"));T.Draw(There[FMath::RandRange(0,There.Num()-1)]);X.Count1();DominoKeep();}
			}
		}
		else if (R.Turn==1)
		{
			if (!X.Mind)
			{
				X.Mind=MakeShared<FGXDominoMind,ESPMode::ThreadSafe>();X.Waited=0;
				X.Least=FMath::FRandRange(.6f,1.5f)*(bFlat1?.6f:1.f);
				AsyncTask(ENamedThreads::AnyBackgroundThreadNormalTask,[Its1=X.Mind,Match1=T.M,Level2=X.Level1,Seed=uint64(FPlatformTime::Cycles64())]
				{
					Its1->Found=WWDomino::Think(Match1,Level2,Seed,&Its1->bStop);
					Its1->bDone=true;
				});
			}
			X.Waited+=Dt;
			if (X.Mind->bDone&&X.Waited>=X.Least)
			{
				const auto Found=X.Mind->Found;
				X.Forget();
				if (!Found.None()) {T.Put(Found);X.Count1();DominoKeep();}
			}
		}
	}

	// Its head: on what its hand is about; over the table while it thinks; at him, now and then, while he does.
	X.BlinkIn-=Dt;
	if (X.BlinkIn<-.13f) X.BlinkIn=FMath::FRandRange(2.4f,6.5f);
	X.Look1-=Dt;
	if (X.Look1<=0) {X.Look1=FMath::FRandRange(1.2f,3.6f);X.LookAt1=FMath::FRand();}
	const FVector Face=bDomino?Seat:Its.InverseTransformPosition(C->Camera->GetComponentLocation());
	FVector Sees(4+22*FMath::Sin(X.LookAt1*40),24*FMath::Sin(X.LookAt1*90),77);
	if (T.Hands()) Sees=To(T.Looks());
	else if (!X.Going()||(T.Mine()&&X.LookAt1>.55f)) Sees=Face;
	else if (!T.Mine()&&X.LookAt1>.6f) Sees=FVector(33,14*FMath::Sin(X.LookAt1*70),80); // its own tiles
	const FVector Way=Sees-FVector(56,0,151);
	const FRotator Wants(FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(Way.Z,Way.Size2D())),-46.,16.),FMath::Clamp(FRotator::NormalizeAxis(FMath::RadiansToDegrees(FMath::Atan2(Way.Y,Way.X))-180),-68.,68.),0);
	X.Turned=FMath::RInterpTo(X.Turned,Wants,Dt,4.5f);

	if (auto* Eye1=X.Eye.Get();bDomino&&Eye1)
	{
		const FVector Rests=X.bFlat||X.bAsk?FVector(50,0,112):X.Going()&&T.Mine()&&!T.Busy()?FVector(-2,0,77):FVector(8,0,82);
		X.Gaze=FMath::VInterpTo(X.Gaze,Rests,Dt,2.f);
		if (auto* PC=Cast<APlayerController>(C->GetController()))
		{
			int32 Wide=0,High=0;PC->GetViewportSize(Wide,High);
			const double Shape=High>0?FMath::Clamp(double(Wide)/High,1.2,3.6):16./9,Half=FMath::Tan(FMath::DegreesToRadians(25.5))*FMath::Max(1.,16./9/Shape); // a narrower screen sees as much of the table's width: else the market is off it and the ends of a long chain lie under the panel
			Eye1->GetCameraComponent()->SetFieldOfView(FMath::RadiansToDegrees(2*FMath::Atan(Half*Shape)));
			const double Aside1=X.bFlat?0:FMath::Atan((PanelWide+40)/(1080*Shape)*Half*Shape); // the panel stands on the right: the table's middle goes to the middle of what is left
			X.Aside=FMath::FInterpTo(X.Aside,float(FMath::RadiansToDegrees(Aside1)),Dt,5.f);
		}
		const FVector From=Its.TransformPosition(Seat);
		FRotator Looks=(Its.TransformPosition(X.Gaze)-From).Rotation();
		Looks.Yaw+=X.Aside;
		Eye1->SetActorLocationAndRotation(From,Looks);
	}
	DominoShow(false);
}

// ---- what he does
bool FGXTables::DominoKey(int32 Key)
{
	if (!bDomino||!Domino) return false;
	if (Key==13||Key==14) return false; // saving and the frame counter are the game's own
	auto& X=*Domino;
	const bool bRests=X.bOn&&X.Table.M.bEnded&&!X.Table.Busy();
	if (Key==15) DominoRise();
	else if (Key==9) {if (X.bAsk) DominoDo(WWFelt::Start);else if (bRests) DominoDo(X.Table.M.Winner<0?WWFelt::NextHand:WWFelt::Anew);}
	else if (Key==11||Key==12) {if (X.bAsk) DominoDo(FMath::Clamp(X.NextLevel+(Key==11?-1:1),0,2)+WWFelt::Weak);}
	else if (Key==3) DominoDo(WWFelt::View);
	else if (Key==10||Key==2) X.LetGo();
	else if (Key==20)
	{
		float MX=0,MY=0;int32 Wide=0,High=0;
		if (const auto* PC=Cast<APlayerController>(C->GetController());PC&&WWMouse(PC,MX,MY))
		{
			PC->GetViewportSize(Wide,High);
			const double K=FMath::Max(1,High)/1080.;
			for (int32 I=X.Spots.Num()-1;I>=0;I--) if (X.Spots[I].Key.IsInside(FVector2D(MX/K,MY/K))) {const int32 Which=X.Spots[I].Value;DominoDo(Which);return true;} // what is drawn last lies on top
		}
		X.LetGo();
	}
	return true; // nothing else happens while he sits there
}
void FGXTables::DominoDo(int32 Which)
{
	using namespace WWFelt;
	auto& X=*Domino;
	auto& T=X.Table;
	if (Which>=Weak&&Which<=Strong) {X.NextLevel=Which-Weak;C->Sound(C->UiMove,.35f);}
	else if (Which==To101||Which==To365) {X.NextKind=Which-To101;C->Sound(C->UiMove,.35f);}
	else if (Which==Start)
	{
		if (X.bOn&&T.M.Winner<0) X.Note1(TEXT("given up"));
		X.Forget();X.LetGo();X.Next1=WWDomino::FPut();X.NextSlot=-1;X.ToldAge=99;X.Took=0;X.bWhole1=true;
		X.Level1=X.NextLevel;X.Kind1=X.NextKind;X.bOn=true;X.bAsk=false;
		T.Begin(X.Kind1,FPlatformTime::Cycles64()|1);
		WWNote(TEXT("DOMINO begins: %s"),*X.Which1());
		C->Sound(C->UiSelect,.5f);
		DominoKeep();
	}
	else if (Which==Anew) {X.bAsk=true;X.LetGo();X.Forget();C->Sound(C->UiSelect,.4f);}
	else if (Which==GoOn) {X.bAsk=false;C->Sound(C->UiSelect,.4f);}
	else if (Which==View) {X.bFlat=!X.bFlat;X.LetGo();C->Sound(C->UiSelect,.4f);DominoKeep();}
	else if (Which==NextHand) {if (X.bOn&&T.M.bEnded&&T.M.Winner<0) {X.Forget();X.LetGo();X.ToldAge=99;T.NextHand();C->Sound(C->UiSelect,.4f);DominoKeep();}}
	else if (Which==Leave) DominoRise();
	else if (Which==Versus||Which==Beside) {FGXParty::Get().Dare(X.NextKind,Which==Versus?2:4,X.NextLevel);C->Sound(C->UiSelect,.5f);} // with the friend in this world: both get the table of GenesisFelt.cpp
	else if (Which>=LTile&&Which<LTile+WWDomino::Tiles)
	{
		if (!X.Free()) return;
		const int32 Its=Which-LTile;
		const auto Ends=Goes(T.M.Now,Its);
		if (Ends.IsEmpty()) {X.LetGo();X.Tell(T.M.Now.MayDraw()?GX("Bu daş uyğun gəlmir, bazardan götür","This tile does not fit, draw from the market","Bu taş uymuyor, pazardan al"):T.M.Now.Must>=0?GX("Oyunu işıqlanan daş açır","The lit tile opens the game","Oyunu parlayan taş açar"):GX("Bu daş uyğun gəlmir","This tile does not fit","Bu taş uymuyor"));C->Sound(C->UiBack,.25f);return;}
		if (Ends.Num()==1) {X.LetGo();X.Next1=Ends[0];}
		else {X.Chosen=X.Chosen==Its?-1:Its;C->Sound(C->UiMove,.3f);}
	}
	else if (Which>=LSlot&&Which<LSlot+WWDomino::Tiles) {if (X.Free()&&T.M.Now.MayDraw()) X.NextSlot=Which-LSlot;}
	else if (Which>=End&&Which<End+WWDomino::Arms&&X.Chosen>=0&&X.Free())
	{
		for (const auto& P:Goes(T.M.Now,X.Chosen)) if (P.Arm==Which-End) X.Next1=P;
		X.LetGo();
	}
}

// ---- for a test that nobody watches (Tools/walks/domino.txt)
bool FGXTables::DominoOver() const {return Domino&&Domino->bOn&&Domino->Table.M.Winner>=0&&!Domino->Table.Busy();}
#if !UE_BUILD_SHIPPING
// -gxshow=domino: a big house is put up on the nearest place that has room for it, and he stands in its cellar before the table. Nothing is saved from then on.
// -gxshow=chess: the same before the chess table (Tools/walks/chess-study.txt).
void FGXTables::DominoStand(bool bChess1)
{
	const FVector Here=C->GetActorLocation();
	const float Head=30;
	const bool bBig1=Home.Shape("PlayerHouse")!="PlayerHouse";
	FVector Spot=FVector::ZeroVector;
	bool bFound=false;
	for (int32 I=0;I<500&&!bFound&&bBig1;I++) // as HouseTest looks for one
	{
		Spot=Home.Land(Here+FRotator(0,137.5f*I,0).Vector()*(1200+40.*I));
		if (Spot.Z<-1000000||!Home.HouseSits(Spot,Head,bBig1).IsNone()) continue;
		FVector Mid;
		const FVector Half=Home.RoomOf("PlayerHouse",Spot,FRotator(0,Head,0).Quaternion(),Mid);
		FCollisionQueryParams Q;Q.AddIgnoredActor(C);
		bFound=!Home.Blocked(Mid,FRotator(0,Head,0).Quaternion(),Half,Q)&&Home.PlotAt("PlayerHouse",Spot,Head,0)<0;
	}
	if (!bFound) {WWNote(TEXT("DOMINO ?? there is no %s"),bBig1?TEXT("room for the house"):TEXT("model of the big house"));return;}
	Home.NoSave=true;
	Home.AddUnit("PlayerHouse",Spot,Head,0,0,true);
	const auto* T=Domino?Domino->Of(S->Units.Last().Id):nullptr;
	USceneComponent* Root1=bChess1?ChessForWalk(S->Units.Last().Id):T?T->Root.Get():nullptr;
	if (!Root1) {WWNote(TEXT("DOMINO ?? the house has no table: its models were not brought in"));return;}
	const FTransform Its=Root1->GetComponentTransform();
	const float Tall=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector To1=Its.TransformPosition(FVector(-140,0,Tall+4));
	C->GetCharacterMovement()->StopMovementImmediately();
	C->SetActorLocation(To1,false,nullptr,ETeleportType::TeleportPhysics);
	if (auto* PC=C->GetController()) PC->SetControlRotation((Its.TransformPosition(FVector(0,0,WWDomino::Desk))-Its.TransformPosition(FVector(-140,0,165))).Rotation());
	FCollisionQueryParams Q1;Q1.AddIgnoredActor(C);
	const bool bFree=!C->GetWorld()->OverlapBlockingTestByChannel(To1,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(C->GetCapsuleComponent()->GetScaledCapsuleRadius()-1,Tall-1),Q1);
	WWNote(TEXT("DOMINO he stands before the table, %.0f m from where he was%s"),FVector::Dist2D(To1,Here)/100,bFree?TEXT(""):TEXT(" ?? and something is in his way there"));
}
// -gxdominoplays: once a match has begun his tiles are played for him, by what the table offers on the screen, as a pointer would choose it. Beginning and ending are left to whoever tests.
void FGXTables::DominoPlays(float Dt)
{
	using namespace WWFelt;
	static const bool bPlays=FParse::Param(FCommandLine::Get(),TEXT("gxdominoplays"));
	static float Idle1=0,Lacks1=0;
	if (!bPlays||!bDomino) return;
	auto& X=*Domino;
	S->Food=S->Warmth=100; // it takes many minutes
	const bool bNext=X.bOn&&X.Table.M.bEnded&&X.Table.M.Winner<0&&!X.Table.Busy()&&!X.bAsk;
	if (!bNext&&(!X.Free()||X.Table.Busy()||X.Table.M.Now.MustPass())) {Idle1=0;return;}
	if ((Idle1+=Dt)<(bNext?3.f:.5f)) return;
	Idle1=0;
	int32 Which=NextHand;
	if (!bNext)
	{
		const auto P=WWDomino::Think(X.Table.M,0,uint64(FPlatformTime::Cycles64()));
		if (P.None()) {Which=LSlot;while (Which<LSlot+WWDomino::Tiles-1&&X.Table.M.Now.Market[Which-LSlot]<0) Which++;}
		else Which=X.Chosen==P.Tile?End+P.Arm:LTile+P.Tile;
		if (X.Chosen>=0&&X.Chosen!=P.Tile) for (const auto& G:Goes(X.Table.M.Now,X.Chosen)) Which=End+G.Arm; // the tile is taken up already: it goes to one of its ends
	}
	if (!X.Spots.ContainsByPredicate([&](const TPair<FBox2D,int32>& One){return One.Value==Which;}))
	{
		if ((Lacks1+=1)<=5) WWNote(TEXT("DOMINO ?? the screen does not offer %d"),Which);
	}
	DominoDo(Which);
}
#endif

// ---- a tile on the screen: Mid its middle, D towards its higher number, Px so many units to a centimetre; Face: 1 looks at him, 0 on its edge, -1 its back
void FGXTables::DominoStone(AWWHUD& H,struct FGXPaint& P,int32 T,const FVector2D& Mid,const FVector2D& D,double Px,double Face,const FLinearColor& Tint)
{
	const double K=P.K,Along=5*Px*FMath::Max(.2,FMath::Abs(Face)),Over=2.5*Px;
	const bool bFace=Face>0,bUp=FMath::Abs(D.Y)>.9995,bLevel=FMath::Abs(D.X)>.9995;
	auto* Pic=Home.Pictured(bUp?(bFace?"DominoFaceUp":"DominoBackUp"):(bFace?"DominoFace":"DominoBack"));
	const FVector2D Size=bUp?FVector2D(Over,Along):FVector2D(Along,Over);
	if (!Pic) P.Box(Mid.X-Size.X/2,Mid.Y-Size.Y/2,Size.X,Size.Y,(bFace?GXC::Hex(0xE4D9BE):GXC::Hex(0x1D1815))*Tint); // its picture was not brought in
	else for (int32 Pass=0;Pass<2;Pass++) // its shadow, and then it
	{
		const FVector2D At=(Mid+(Pass?FVector2D(0,0):FVector2D(.10,.16)*Px)-Size/2)*K;
		const FLinearColor Its=Pass?Tint:FLinearColor(0,0,0,.42f*Tint.A);
		if (bUp||bLevel) H.DrawTexture(Pic,At.X,At.Y,Size.X*K,Size.Y*K,0,0,1,1,Its);
		else
		{
			FCanvasTileItem Item(At,Pic->GetResource(),Size*K,FVector2D(0,0),FVector2D(1,1),Its);
			Item.BlendMode=SE_BLEND_Translucent;Item.PivotPoint=FVector2D(.5,.5);Item.Rotation=FRotator(0,FMath::RadiansToDegrees(FMath::Atan2(D.Y,D.X)),0);
			H.Canvas->DrawItem(Item);
		}
	}
	if (!bFace) return;
	static const int8 Pits[7][6][2]={{},{{0,0}},{{-1,-1},{1,1}},{{-1,-1},{0,0},{1,1}},{{-1,-1},{-1,1},{1,-1},{1,1}},{{-1,-1},{-1,1},{0,0},{1,-1},{1,1}},{{-1,-1},{0,-1},{1,-1},{-1,1},{0,1},{1,1}}}; // as in Art/blender/dominoset.py
	auto* Pit=Home.Pictured("DominoPip");
	const FVector2D N(D.Y,-D.X);
	const double Wide=.60*Px,Flat1=Along/(5*Px);
	for (int32 Half=0;Half<2;Half++)
	{
		const int32 Many=Half?WWDomino::High(T):WWDomino::Low(T);
		for (int32 I=0;I<Many;I++)
		{
			const FVector2D At=Mid+D*(((Half?1.25:-1.25)+.66*Pits[Many][I][0])*Px*Flat1)+N*(.70*Pits[Many][I][1]*Px);
			if (Pit) H.DrawTexture(Pit,(At.X-Wide/2)*K,(At.Y-Wide/2)*K,Wide*K,Wide*K,0,0,1,1,Tint);
			else P.Box(At.X-Wide*.42,At.Y-Wide*.42,Wide*.84,Wide*.84,GXC::Hex(0x15100D)*Tint);
		}
	}
}
// ---- the flat table, both hands above and below it
void FGXTables::DominoFlat(AWWHUD& H,struct FGXPaint& P,const FVector2D& Mouse,int32& On)
{
	using namespace WWFelt;
	auto& X=*Domino;
	const auto& T=X.Table;
	const auto& R=T.M.Now;
	const TCHAR* const Bold=TEXT("SemiBold");
	static const FLinearColor Amber=GXC::Hex(0xF0A93C);
	const double W=P.W;
	const FBox2D B=Area(W);
	const FVector2D Size=B.GetSize();
	P.Box(B.Min.X-6,B.Min.Y-6,Size.X+12,Size.Y+12,GXC::Hex(0x120B07));
	if (auto* Desk=Home.Pictured("DominoDesk")) P.Picture(Desk,B,FLinearColor(.62f,.60f,.58f));
	else P.Box(B,GXC::Hex(0x54351F));
	P.Down(B.Min.X,B.Max.X,B.Min.Y,B.Min.Y+70,FLinearColor(0,0,0,.35f),FLinearColor(0,0,0,0));
	P.Down(B.Min.X,B.Max.X,B.Max.Y-70,B.Max.Y,FLinearColor(0,0,0,0),FLinearColor(0,0,0,.35f));

	// Where the chosen tile may go, or the one under the pointer.
	TArray<TPair<WWDomino::FPlace,int32>> Offers;
	int32 Asks=X.Chosen;
	if (Asks<0&&X.Free()&&X.SpotOn>=LTile&&X.SpotOn<LTile+WWDomino::Tiles) Asks=X.SpotOn-LTile;
	if (Asks>=0&&X.Free()) for (const auto& G:Goes(R,Asks)) if (WWDomino::FPlace A;Would(R,G,A)) Offers.Emplace(A,G.Arm);
	// As near as the whole chain allows.
	double U0=-14,U1=22,V0=-9,V1=9;
	auto Holds=[&](const WWDomino::FPlace& A){const double Wu=A.DU?2.5:1.25,Wv=A.DU?1.25:2.5;U0=FMath::Min(U0,A.U-Wu);U1=FMath::Max(U1,A.U+Wu);V0=FMath::Min(V0,A.V-Wv);V1=FMath::Max(V1,A.V+Wv);};
	if (X.bOn) {for (const auto& A:T.Places) Holds(A);for (const auto& G:Offers) Holds(G.Key);}
	const double Px1=FMath::Clamp(FMath::Min(Size.X/(U1-U0+7),Size.Y/(V1-V0+7)),8.,24.);
	const float Dt=FMath::Min(.1f,C->GetWorld()->GetDeltaSeconds());
	X.Px=FMath::FInterpTo(X.Px,Px1,Dt,5.f);
	X.Mid1=FMath::Vector2DInterpTo(X.Mid1,FVector2D((U0+U1)/2,(V0+V1)/2),Dt,5.f);
	auto Seen=[&](double U,double V){return B.GetCenter()+FVector2D(U-X.Mid1.X,X.Mid1.Y-V)*X.Px;};
	auto Way=[](double Deg){double Sn=0,Cs=0;FMath::SinCos(&Sn,&Cs,FMath::DegreesToRadians(Deg));return FVector2D(Sn,-Cs);}; // of the table's X, on the screen
	const int32 Last1=R.NLaid?R.Laid[R.NLaid-1].Tile:-1;
	if (X.bOn) for (int32 Pass=0;Pass<2;Pass++) for (int32 I=0;I<WWDomino::Tiles;I++) // those that are on their way lie over the others
	{
		const auto& A=T.Stones[I];
		const bool bGoes=T.Moves(I);
		if (bGoes!=(Pass==1)||A.At.Y<-41||FMath::Abs(A.At.X)>29.5) continue;
		const FVector2D At=Seen(A.At.Y,A.At.X),D=Way(A.Yaw);
		if (!B.ExpandBy(-1.4*X.Px).IsInside(At)) continue;
		const double Up=1+FMath::Clamp((A.At.Z-WWDomino::Desk-.5)*.02,0.,.35);
		DominoStone(H,P,I,At,D,X.Px*Up,FMath::Cos(FMath::DegreesToRadians(A.Pitch)),FLinearColor::White);
		if (I==Last1&&!bGoes&&!T.M.bEnded)
		{
			const FVector2D Half=FMath::Abs(D.X)>.7?FVector2D(2.6,1.35)*X.Px:FVector2D(1.35,2.6)*X.Px;
			P.Rim(FBox2D(At-Half,At+Half),3,Amber);
		}
	}
	for (const auto& G:Offers)
	{
		const FVector2D At=Seen(G.Key.U,G.Key.V),D=FVector2D(G.Key.DU,-G.Key.DV)*(G.Key.bLowFirst?1.:-1.),Half=(G.Key.DU?FVector2D(2.5,1.25):FVector2D(1.25,2.5))*X.Px;
		const FBox2D Its(At-Half,At+Half);
		const bool bOver1=X.Chosen>=0&&Its.ExpandBy(6).IsInside(Mouse);
		DominoStone(H,P,Asks,At,D,X.Px,1,FLinearColor(1,1,1,bOver1?.95f:.45f));
		P.Rim(Its.ExpandBy(3),3,bOver1?FLinearColor::White:Amber);
		if (X.Chosen>=0) {X.Spots.Emplace(Its.ExpandBy(6),End+G.Value);if (bOver1) On=End+G.Value;}
	}

	// The robot's hand: their backs; when the hand is over it lies open.
	const FBox2D Top1(FVector2D(B.Min.X-6,24),FVector2D(B.Max.X+6,24+StripHigh)),Low1(FVector2D(B.Min.X-6,B.Max.Y+10),FVector2D(B.Max.X+6,1080-24));
	P.Box(Top1,GXC::Panel);P.Box(Low1,GXC::Panel);
	const bool bOpen=X.bOn&&T.M.bEnded&&!T.Busy();
	const FString Levels[3]={GX("zəif","weak","zayıf"),GX("orta","medium","orta"),GX("güclü","strong","güçlü")};
	P.Write(GX("Robot","Robot","Robot"),Top1.Min.X+20,Top1.Min.Y+30,24,GXC::Text,Bold);
	if (X.bOn) P.Write(Levels[X.Level1],Top1.Min.X+20,Top1.Min.Y+56,17,GXC::Muted);
	auto Row=[&](int32 Who,const FBox2D& In,double Px2,double Step1,TFunctionRef<void(int32,const FVector2D&)> Each)
	{
		const auto& Rack=T.Rack[Who];
		const double Many=double(Rack.size()),Step2=Many>1?FMath::Min(Step1,(In.GetSize().X-2.5*Px2)/(Many-1)):0;
		for (size_t I=0;I<Rack.size();I++)
		{
			const auto& A=T.Stones[Rack[I]];
			if (T.Moves(Rack[I])&&(FMath::Abs(FMath::Abs(A.At.X)-33)>3||FMath::Abs(A.At.Y)>40)) continue; // it is still on its way here
			Each(Rack[I],FVector2D(In.GetCenter().X+(double(I)-(Many-1)/2)*Step2,In.GetCenter().Y));
		}
	};
	if (X.bOn)
	{
		Row(1,FBox2D(FVector2D(Top1.Min.X+130,Top1.Min.Y),FVector2D(Top1.Max.X-110,Top1.Max.Y)),13,46,[&](int32 I,const FVector2D& At){DominoStone(H,P,I,At,FVector2D(0,-1),13,bOpen?1:-1,FLinearColor::White);});
		P.Write(FString::FromInt(int32(T.Rack[1].size()))+TEXT(" ")+GX("daş","tiles","taş"),Top1.Max.X-20,Top1.GetCenter().Y,20,GXC::Muted,Bold,2);
		// His own: those that fit are bright, the one under the pointer rises.
		const bool bHis=X.Going()&&T.Mine()&&X.Next1.None()&&X.NextSlot<0&&R.Can(0);
		Row(0,FBox2D(Low1.Min+FVector2D(24,0),Low1.Max-FVector2D(24,0)),26,82,[&](int32 I,const FVector2D& At0)
		{
			const FBox2D Its(At0-FVector2D(34,68),At0+FVector2D(34,68));
			const bool bFits=!X.Going()||!bHis||Goes(R,I).Num()>0,bOver1=X.Free()&&bFits&&bHis&&Its.IsInside(Mouse),bOut=X.Next1.Tile==I;
			const FVector2D At=At0-FVector2D(0,X.Chosen==I||bOut?12:bOver1?7:0);
			DominoStone(H,P,I,At,FVector2D(0,-1),26,1,bFits?FLinearColor(1,1,1,bOut?.5f:1.f):FLinearColor(.36f,.36f,.38f,1));
			if (X.Chosen==I||(R.Must==I&&X.Going())) P.Rim(FBox2D(At-FVector2D(35,68),At+FVector2D(35,68)),3,Amber);
			if (X.Free()) {X.Spots.Emplace(Its,LTile+I);if (Its.IsInside(Mouse)) On=LTile+I;}
		});
	}
}
// ---- on the table itself: his tiles and those of the market where the eye sees them, and the ends the chosen one may go to
void FGXTables::DominoMarks(AWWHUD& H,struct FGXPaint& P,const FVector2D& Mouse,int32& On)
{
	using namespace WWFelt;
	auto& X=*Domino;
	const auto* Set1=X.Of(X.SitsAt);
	if (!Set1||!X.Free()) return;
	const auto& R=X.Table.M.Now;
	const FTransform Its=Set1->Root->GetComponentTransform();
	const FLinearColor Amber=GXC::Hex(0xF0A93C);
	// The four corners of its upper face, and the box round the whole tile.
	auto Mark=[&](const WWDomino::FPose1& At,int32 Which,const FLinearColor* Lit)
	{
		const FTransform Where=Lies(At)*Its;
		FBox2D Round1(ForceInit);
		FVector2D Face[4];
		for (int32 I=0;I<8;I++)
		{
			const FVector S1=H.Project(Where.TransformPosition(FVector((I&3)==1||(I&3)==2?2.6:-2.6,(I&3)>1?1.35:-1.35,I<4?.5:-.5)));
			if (S1.Z<=0) return;
			const FVector2D Q(S1.X/P.K,S1.Y/P.K);
			Round1+=Q;
			if (I<4) Face[I]=Q;
		}
		const bool bOver1=Round1.IsInside(Mouse);
		if (bOver1) On=Which;
		X.Spots.Emplace(Round1,Which);
		if (!Lit&&!bOver1) return;
		const FLinearColor V=bOver1?FLinearColor::White:*Lit;
		for (int32 I=0;I<4;I++) P.Pen.Line(Face[I],Face[(I+1)%4],bOver1?3:2,V,V);
		P.Pen.Flush();
	};
	for (const int32 I:X.Table.Rack[0]) if (Goes(R,I).Num()) Mark(X.Table.Stones[I],LTile+I,X.Chosen==I||R.Must==I?&Amber:nullptr);
	if (R.MayDraw()) for (int32 I=0;I<WWDomino::Tiles;I++) if (R.Market[I]>=0) Mark(X.Table.Stones[R.Market[I]],LSlot+I,&Amber);
	if (X.Chosen>=0) for (const auto& G:Goes(R,X.Chosen)) if (WWDomino::FPlace A;Would(R,G,A)) Mark(WWDomino::FBoard1::Lies(A),End+G.Arm,&Amber);
}

// ---- what is written over it
void FGXTables::DominoDraw(AWWHUD& H)
{
	using namespace WWFelt;
	if (!bDomino||!Domino||!H.Canvas) return;
	auto& X=*Domino;
	const auto& T=X.Table;
	const auto& M=T.M;
	const float K=H.Canvas->SizeY/1080.f,W=H.Canvas->SizeX/K;
	FGXPaint P(H,W,K);
	const TCHAR* const Bold=TEXT("SemiBold");
	X.Spots.Reset();
	FVector2D Mouse(-1,-1);
	if (float MX=0,MY=0;const auto* PC=Cast<APlayerController>(C->GetController())) if (WWMouse(PC,MX,MY)) Mouse=FVector2D(MX/K,MY/K);
	int32 On=0;
	auto Button=[&](int32 Which,const FBox2D& B,const FString& Said,bool bLit,bool bCan)
	{
		const bool bOver1=bCan&&B.IsInside(Mouse);
		P.Box(B,bLit?GXC::Hot:bOver1?GXC::Soft:GXC::Ink);
		P.Rim(B,bLit?2:1,bLit||bOver1?GXC::Copper:GXC::Line);
		P.Squeeze(Said,B.GetCenter().X,B.GetCenter().Y,20,B.GetSize().X-20,bCan?GXC::Text:GXC::Muted*FLinearColor(1,1,1,.5f),Bold,1);
		if (bCan) X.Spots.Emplace(B,Which);
		if (bOver1) On=Which;
	};
	auto Field=[](double X0,double Y0,double Wide,double High){return FBox2D(FVector2D(X0,Y0),FVector2D(X0+Wide,Y0+High));};
	const FString Levels[3]={GX("Zəif","Weak","Zayıf"),GX("Orta","Medium","Orta"),GX("Güclü","Strong","Güçlü")},Names[2]={TEXT("101"),GX("Telefon","Telefon","Telefon")};

	// Before a match: which game, how strong.
	if (X.bAsk)
	{
		if (X.bFlat) P.Box(0,0,W,1080,FLinearColor(0,0,0,.45f));
		const bool bFriend=FGXCoop::Get().Two();
		const double Wide=640,High=bFriend?800:700,X0=W/2-Wide/2,Y0=bFriend?130:180,Half=(Wide-68-12)/2;
		P.Box(Field(X0,Y0,Wide,High),GXC::Panel);P.Box(X0,Y0,4,High,GXC::Copper);
		P.Write(GX("Robotla domino","Dominoes with the robot","Robotla domino"),X0+34,Y0+48,38,GXC::Text,TEXT("Bold"));
		P.Write(GX("Oyun","Game","Oyun"),X0+34,Y0+104,19,GXC::Muted,Bold);
		for (int32 I=0;I<2;I++)
		{
			const FBox2D B=Field(X0+34+I*(Half+12),Y0+124,Half,64);
			Button(To101+I,B,FString(),X.NextKind==I,true);
			P.Write(Names[I],B.Min.X+20,B.GetCenter().Y,26,GXC::Text,Bold);
			P.Write(I?GX("365 xala qədər","up to 365","365 puana kadar"):GX("101 xala qədər","up to 101","101 puana kadar"),B.Max.X-18,B.GetCenter().Y,17,X.NextKind==I?GXC::Copper:GXC::Muted,nullptr,2);
		}
		const FString Rules=X.NextKind
			?GX("Hər dəfə açıq ucların cəmi 5-ə bölünürsə, o qədər xal yazırsan. İlk qoşa daş iki yanı bağlananda telefon olur və dörd tərəfə oynanır. Uclar düz 35 edəndə oyunu dərhal udursan. Əl bitəndə rəqibin əlində qalan da sənə yazılır.",
				"Whenever the open ends add up to a multiple of 5, you write that many points. The first double becomes the telephone once both its sides are covered: from it one plays four ways. Ends of exactly 35 win at once. At the end of a hand you also get what is left in the other's hand.",
				"Açık uçların toplamı 5'e bölünürse o kadar puan yazarsın. İlk çift, iki yanı kapanınca telefon olur ve dört yöne oynanır. Uçlar tam 35 ederse oyunu hemen kazanırsın. El bitince rakibin elinde kalan da sana yazılır.")
			:GX("Daşlarını birinci bitirən rəqibin əlində qalan xalları yazır. İlk dəfə ən azı 13 xal lazımdır. Uyğun daşın yoxdursa, bazardan götürürsən. Oyun bağlananda, yəni balıqda, xalı az olan udur.",
				"Whoever is out first writes the points left in the other's hand. The first time it takes at least 13. If no tile fits, you draw from the market. When the game is blocked, a fish, the lower hand wins.",
				"Taşlarını ilk bitiren, rakibin elinde kalan puanları yazar. İlk seferde en az 13 puan gerekir. Uygun taşın yoksa pazardan alırsın. Oyun kapanırsa, yani balıkta, puanı az olan kazanır.");
		const auto Lines1=P.Lines(Rules,18,Wide-68);
		for (int32 I=0;I<Lines1.Num();I++) P.Write(Lines1[I],X0+34,Y0+214+I*25,18,GXC::Muted);
		P.Write(GX("Səviyyə","Level","Seviye"),X0+34,Y0+366,19,GXC::Muted,Bold);
		for (int32 I=0;I<3;I++)
		{
			const FBox2D B=Field(X0+34,Y0+386+I*62,Wide-68,54);
			Button(Weak+I,B,FString(),X.NextLevel==I,true);
			P.Write(Levels[I],B.Min.X+20,B.GetCenter().Y,24,GXC::Text,Bold);
			if (const auto& Won=X.Score1[X.NextKind][I];Won[0]+Won[1]) P.Write(FString::Printf(TEXT("%s %d : %d"),*GX("qələbə və məğlubiyyət","won and lost","galibiyet ve yenilgi"),Won[0],Won[1]),B.Max.X-18,B.GetCenter().Y,18,GXC::Muted,nullptr,2);
		}
		Button(Start,Field(X0+34,Y0+592,Half,56),GX("Başla","Start","Başla"),true,true);
		if (X.bOn&&M.Winner<0) Button(GoOn,Field(X0+46+Half,Y0+592,Half,56),GX("Oyuna qayıt","Back to the game","Oyuna dön"),false,true);
		else Button(Leave,Field(X0+46+Half,Y0+592,Half,56),GX("Qalx","Get up","Kalk"),false,true);
		if (bFriend)
		{
			const bool bAsked=FGXParty::Get().MyDareAt>0;
			P.Box(X0+34,Y0+690,Wide-68,1,GXC::Line);
			Button(Versus,Field(X0+34,Y0+706,Half,48),GX("Dostuna qarşı, 1-ə 1","Against your friend, 1 against 1","Arkadaşına karşı, 1'e 1"),false,!bAsked);
			Button(Beside,Field(X0+46+Half,Y0+706,Half,48),GX("Dostunla robotlara qarşı","With your friend against robots","Arkadaşınla robotlara karşı"),false,!bAsked);
			if (bAsked) P.Squeeze(FString::Format(*GX("{0} cavab verir...","{0} is answering...","{0} cevap veriyor..."),{FGXCoop::Get().Friend}),X0+Wide/2,Y0+776,17,Wide-68,GXC::Copper,nullptr,1);
		}
		if (X.bOn&&M.Winner<0) P.Write(GX("Başla bassan, yarımçıq oyun silinir","Start clears the unfinished game","Başla dersen yarım kalan oyun silinir"),X0+Wide/2,Y0+672,16,GXC::Muted,nullptr,1);
	}
	else
	{
		if (X.bFlat) DominoFlat(H,P,Mouse,On);
		else DominoMarks(H,P,Mouse,On);
		const double Mid=(W-PanelWide-40)/2;
		const auto& R=M.Now;
		const bool bHis=X.Going()&&T.Mine(),bDraws=bHis&&R.MayDraw()&&X.NextSlot<0&&!T.Busy();
		// The panel: whose move it is, the score, the hands so far, the market.
		const double X0=W-PanelWide-40,Wide=PanelWide,In=X0+24,Broad=Wide-48;
		P.Box(Field(X0,24,Wide,1032),GXC::Panel);
		P.Write(Names[X.Kind1],In,62,30,GXC::Text,TEXT("Bold"));
		P.Write(X.Kind1?GX("365 xala qədər","up to 365","365 puana kadar"):GX("101 xala qədər","up to 101","101 puana kadar"),In+Broad,64,17,GXC::Muted,nullptr,2);
		P.Squeeze(M.bEnded?GX("Əl bitdi","The hand is over","El bitti"):bDraws?GX("Uyğun daşın yoxdur, bazardan götür","No tile fits, draw from the market","Uygun taşın yok, pazardan al"):bHis?GX("Növbə səndədir","It is your move","Sıra sende"):R.MayDraw()?GX("Robot bazardan götürür","The robot draws","Robot pazardan alıyor"):GX("Robot düşünür","The robot is thinking","Robot düşünüyor"),In,98,20,Broad,bHis?GXC::Copper:GXC::Muted,Bold);
		P.Box(In,122,Broad,1,GXC::Line);
		const int32 Goal1=WWDomino::Goal[X.Kind1];
		for (int32 Who=0;Who<2;Who++)
		{
			const double Y=154+Who*62;
			P.Write(Who?GX("Robot","Robot","Robot"):GX("Sən","You","Sen"),In,Y,24,GXC::Text,Bold);
			if (T.Got.Who==Who&&T.Got.Age<2.6) P.Write(FString::Printf(TEXT("+%d"),T.Got.Points),In+Broad-84,Y,26,GXC::Green*FLinearColor(1,1,1,float(FMath::Clamp(2.6-T.Got.Age,0.,1.))),TEXT("Bold"),2);
			P.Write(FString::FromInt(T.Shown[Who]),In+Broad,Y,32,Who==(R.Turn?1:0)&&X.Going()?GXC::Copper:GXC::Text,TEXT("Bold"),2);
			P.Box(In,Y+23,Broad,5,GXC::Dim);P.Box(In,Y+23,Broad*FMath::Clamp(double(T.Shown[Who])/Goal1,0.,1.),5,Who?GXC::Muted:GXC::Copper);
		}
		double Y=268;
		if (X.Kind1)
		{
			const int32 Sum=R.NLaid?R.Sum():0;
			P.Write(GX("Açıq ucların cəmi","The open ends add up to","Açık uçların toplamı"),In,Y,19,GXC::Muted);
			P.Write(FString::FromInt(Sum),In+Broad,Y,26,Sum>0&&Sum%5==0?GXC::Green:GXC::Text,Bold,2);
			Y+=36;
		}
		if (M.Carry>0) {P.Write(GX("Növbəti əli udana qalan xal","Waits for the next winner","Sonraki kazanana kalan puan"),In,Y,18,GXC::Muted);P.Write(FString::FromInt(M.Carry),In+Broad,Y,22,GXC::Text,Bold,2);Y+=34;}
		const double Market1=1056-24-48-10-48-24-196;
		{
			P.Box(In,Y,Broad,1,GXC::Line);Y+=24;
			P.Write(GX("Əl","Hand","El"),In,Y,17,GXC::Muted,Bold);P.Write(GX("Sən","You","Sen"),In+Broad-120,Y,17,GXC::Muted,Bold,2);P.Write(GX("Robot","Robot","Robot"),In+Broad,Y,17,GXC::Muted,Bold,2);
			const int32 Done1=int32(M.Notes.size())-(M.bEnded&&!T.Busy()?0:1),Rows=FMath::Max(1,FMath::FloorToInt32((Market1-52-Y)/28)),Before=M.Hands-int32(M.Notes.size()); // the oldest notes are not kept
			for (int32 I=FMath::Max(0,Done1-Rows);I<Done1;I++)
			{
				Y+=28;
				if (I&1) P.Box(In-12,Y-14,Broad+24,28,GXC::Hair);
				P.Write(FString::FromInt(FMath::Max(0,Before)+I+1),In,Y,18,GXC::Muted);
				for (int32 Who=0;Who<2;Who++) {const int32 Got1=M.Notes[size_t(I)].Gain[Who];P.Write(Got1?FString::FromInt(Got1):FString(TEXT("0")),In+Broad-(Who?0:120),Y,20,Got1?GXC::Text:GXC::Muted,Bold,2);}
			}
		}
		{
			const int32 Free1=FMath::Max(0,int32(R.Left)-R.Stays());
			P.Write(GX("Bazar","Market","Pazar"),In,Market1-22,20,bDraws?GXC::Copper:GXC::Text,Bold);
			P.Write(R.Stays()&&R.Left?FString::Printf(TEXT("%d   %s"),Free1,*GX("sonuncu 2 daş qalır","the last 2 stay","son 2 taş kalır")):FString::FromInt(Free1),In+Broad,Market1-22,17,GXC::Muted,nullptr,2);
			const double Step1=Broad/7,Px1=17;
			for (int32 I=0;I<WWDomino::Tiles;I++) if (R.Market[I]>=0)
			{
				const FVector2D At(In+Step1*(I%7+.5),Market1+48+(I/7)*96);
				const FBox2D Its(At-FVector2D(22,44),At+FVector2D(22,44));
				const bool bOver1=bDraws&&X.Free()&&Its.IsInside(Mouse);
				DominoStone(H,P,R.Market[I],At-FVector2D(0,bOver1?5:0),FVector2D(0,1),Px1,-1,bDraws||!X.Going()?FLinearColor::White:FLinearColor(.55f,.55f,.55f,1));
				if (bDraws) P.Rim(Its.ExpandBy(1),bOver1?2:1,bOver1?GXC::Copper:GXC::Copper*FLinearColor(1,1,1,.45f));
				if (bDraws&&X.Free()) {X.Spots.Emplace(Its,LSlot+I);if (bOver1) On=LSlot+I;}
			}
		}
		Button(View,Field(In,1056-24-48-10-48,Broad,48),(X.bFlat?GX("3D masaya bax","Look at the table","3D masaya bak"):GX("2D masa","Flat table","2D masa"))+TEXT("   ")+WWKeySays("Page"),false,true);
		Button(Anew,Field(In,1056-24-48,(Broad-10)/2,48),GX("Yeni oyun","New game","Yeni oyun"),false,true);
		Button(Leave,Field(In+(Broad+10)/2,1056-24-48,(Broad-10)/2,48),GX("Qalx","Get up","Kalk")+TEXT("   Esc"),false,true);

		// What has just happened, over his hand.
		const FString Now1=X.Chosen>=0?GX("Hansı uca qoyursan","Which end does it go to","Hangi uca koyuyorsun"):X.ToldAge<2.4f?X.Told1:FString();
		if (!Now1.IsEmpty()&&!M.bEnded)
		{
			const double Long1=P.Long(Now1,21,Bold)+48,Y1=X.bFlat?Area(W).Max.Y-40:1080-150;
			P.Box(Field(Mid-Long1/2,Y1-22,Long1,44),GXC::Panel);P.Write(Now1,Mid,Y1,21,GXC::Text,Bold,1);
		}
		// The hand is over, or the match.
		if (M.bEnded&&!T.Busy())
		{
			const auto& Its=M.End;
			const bool bAll=M.Winner>=0;
			const int32 Who=bAll?M.Winner:Its.Winner;
			const FString Head=bAll?(Who?GX("Oyunu robot uddu","The robot wins the game","Oyunu robot kazandı"):GX("Oyunu sən uddun","You win the game","Oyunu sen kazandın")):Who<0?GX("Bərabər","Even","Berabere"):Who?GX("Bu əli robot uddu","The robot takes this hand","Bu eli robot kazandı"):GX("Bu əli sən uddun","You take this hand","Bu eli sen kazandın");
			TArray<FString> Why;
			if (M.bStraight) Why.Add(GX("Uclar düz 35 etdi, oyun dərhal bitdi","The ends made exactly 35, that wins at once","Uçlar tam 35 etti, oyun hemen bitti"));
			if (Its.bFish) Why.Add(GX("Balıq: oyun bağlandı","A fish: the game was blocked","Balık: oyun kapandı"));
			if (!M.bStraight) Why.Add(FString::Printf(TEXT("%s: %d, %s: %d"),*GX("Əlində qalan","Left in your hand","Elinde kalan"),Its.Pips1[0],*GX("robotda","in the robot's","robotta"),Its.Pips1[1]));
			if (Its.bTooFew) Why.Add(GX("İlk xal 13-dən az ola bilməz, yazılmadı","The first gain must be at least 13, nothing was written","İlk puan 13'ten az olamaz, yazılmadı"));
			else if (Its.bNoMore) Why.Add(GX("300 xaldan sonra əldə qalan daşlar yazılmır","From 300 points on, tiles left in the hand are not written","300 puandan sonra elde kalan taşlar yazılmaz"));
			else if (Its.Winner<0&&!X.Kind1) Why.Add(GX("Bu xallar növbəti əli udana qalır","These points go to the winner of the next hand","Bu puanlar sonraki eli kazanana kalır"));
			const double Broad1=FMath::Min(700.,W-PanelWide-120),Y1=X.bFlat?300:620;
			P.Box(Field(Mid-Broad1/2,Y1,Broad1,260),X.bFlat?GXC::Ink:GXC::Panel);P.Box(Mid-Broad1/2,Y1,Broad1,3,Who==0?GXC::Green:GXC::Copper);
			P.Write(Head+(Its.Gain&&Who==Its.Winner?FString::Printf(TEXT("   +%d"),Its.Gain):FString()),Mid,Y1+48,36,GXC::Text,TEXT("Bold"),1);
			P.Write(FString::Printf(TEXT("%d : %d"),M.Score[0],M.Score[1]),Mid,Y1+94,28,GXC::Copper,TEXT("Bold"),1);
			for (int32 I=0;I<Why.Num();I++) P.Squeeze(Why[I],Mid,Y1+126+I*22,17,Broad1-40,GXC::Muted,nullptr,1);
			Button(bAll?Anew:NextHand,Field(Mid-210,Y1+198,204,48),bAll?GX("Yeni oyun","New game","Yeni oyun"):GX("Növbəti əl","Next hand","Sonraki el"),true,true);
			Button(Leave,Field(Mid+6,Y1+198,204,48),GX("Qalx","Get up","Kalk"),false,true);
		}
	}
	if (On!=X.SpotOn&&On) C->Sound(C->UiMove,.18f);
	X.SpotOn=On;
}
#undef GX

// The chess table in the cellar of the big house, and the robot that plays at it with its own hands. The rules and its head are ChessBrain.h, the table and the
// arms ChessTable.h; here it is shown, heard, sat down to and written into the save. How strong it is, and how that was measured: docs/CHESS.md.
// The table stands there from the start, as parts of the house's own body (ChessDress). In its frame nought is its middle on the floor, the player sits at -X,
// the robot at +X; Y is to the player's right.
#include "GenesisSession.h"
#include "ChessTable.h"
#include "GenesisPaint.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Async/Async.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

// One search, away from the game's thread. Whoever does not want its answer any more says stop and lets go of it.
struct FGXChessMind
{
	std::atomic<bool> bStop{false},bDone{false};
	WWChess::FThought Found;
	std::shared_ptr<WWChess::FMind> Head; // it remembers from move to move what it has seen; only one search at a time is in it
};
struct FGXChess
{
	struct FSet // one for each house that has the table; all of them show the same game
	{
		int32 Unit=0;
		TWeakObjectPtr<UStaticMeshComponent> Root,Upper1[2],Fore1[2],Hand1[2],Finger1[2][2],Head1,Eyes1;
		TArray<TWeakObjectPtr<UStaticMeshComponent>> Men,Marks;
		TArray<FName> Wears; // which model each of the men has now
	};
	TArray<FSet> Sets;
	WWArm::FTable Table;
	FString Kept;                     // what the save says, as it was last read or written
	int32 Level1=1,NextLevel=1;
	bool bNextBlack=false;
	bool bOn=false,bOver=false;       // a game stands there; it has ended
	bool bHelped=false;               // a move was taken back in it: it counts for nothing
	bool bGaveUp=false;
	int32 Score1[3][3]={};            // of each level: won, lost, drawn
	double Spent[2]={0,0};            // seconds the player has thought, and the robot
	TSharedPtr<FGXChessMind,ESPMode::ThreadSafe> Mind;
	std::shared_ptr<WWChess::FMind> Head;
	float Waited=0,Least=1;           // how long it has thought, and how long it takes at the least: nobody likes an answer before the piece has stopped

	// At the table
	int32 SitsAt=0;                   // the house he sits in
	TWeakObjectPtr<ACameraActor> Eye;
	FVector Gaze=FVector(40,0,118);   // what the player's eyes rest on
	float Health1=0;
	bool bAsk=false;                  // the choice before a game is open
	int32 Chosen=-1,Hover=-1;
	WWChess::FMove Pawn1;             // a pawn that has arrived, while it is asked what it becomes
	TArray<TPair<FBox2D,int32>> Spots;
	int32 SpotOn=0;

	// The robot
	FRotator Turned=FRotator(-14,0,0); // its head, from looking straight at the player
	float BlinkIn=3,Look1=0,LookAt1=0;
	bool bHums[2]={false,false};
	WWArm::V3 WristWas[2]={WWArm::Rest(0),WWArm::Rest(1)};

	void Forget() {if (Mind&&!Mind->bDone) {Mind->bStop=true;Head.reset();}Mind.Reset();Waited=0;} // a head that is still at work is left to its own search
	~FGXChess() {Forget();}
	FSet* Of(int32 Unit) {return Sets.FindByPredicate([&](const FSet& X){return X.Unit==Unit&&X.Root.IsValid();});}
	void Read(const FString& From);
	FString Write() const;
};
namespace WWTable
{
	enum : int32 {Weak=1,Middle=2,Strong=3,White=4,Black=5,Start=6,Anew=7,TakeBack=8,Resign=9,Leave=10,GoOn=11,Becomes=20};
	const FName Kinds[6]={"Pawn","Knight","Bishop","Rook","Queen","King"};
	const FVector Seat(-82,0,133);
	inline FVector To(const WWArm::V3& P) {return FVector(P.X,P.Y,P.Z);}
	inline FString Text(const std::string& From) {return FString(UTF8_TO_TCHAR(From.c_str()));}
	FString Watch(double Seconds) {const int32 All=FMath::FloorToInt32(Seconds);return All<3600?FString::Printf(TEXT("%d:%02d"),All/60,All%60):FString::Printf(TEXT("%d:%02d:%02d"),All/3600,All/60%60,All%60);}
	// From a thing to where it should be, only if it is not there yet: most of the thirty-two stand still.
	void Bring(UStaticMeshComponent* M,const FTransform& At) {if (M&&!M->GetRelativeTransform().Equals(At,.0005)) M->SetRelativeTransform(At,false,nullptr,ETeleportType::TeleportPhysics);}
	// How a piece stands or lies. A king that has lost goes over the edge of its foot.
	FTransform Stands(const WWArm::FMan& M,int32 No,bool bBlack)
	{
		const double Askew=((No*37)%11-5)*(M.Kind==WWChess::Knight?1.1:4.); // no two are set down alike
		const FQuat Way(FRotator(0,((M.Side==1)==bBlack?0:180)+Askew,0));
		if (M.Lies<=0) return FTransform(Way,To(M.At));
		const FQuat Over(FVector(1,0,0),-FMath::DegreesToRadians(84.*M.Lies));
		const FVector Edge(0,2.0,0);
		return FTransform(Over*Way,To(M.At)+Edge-Over.RotateVector(Edge));
	}
}

// ---- what is written into the save: "2|on level black helped|spent spent|nine numbers|e2e4 e7e5 ..."
FString FGXChess::Write() const
{
	const bool bGoing=bOn&&!bOver;
	FString Out=FString::Printf(TEXT("2|%d %d %d %d|%d %d|"),bGoing?1:0,Level1,Table.bBlack?1:0,bHelped?1:0,FMath::FloorToInt32(Spent[0]),FMath::FloorToInt32(Spent[1]));
	for (const auto& L:Score1) for (const int32 N:L) Out+=FString::Printf(TEXT("%d "),N);
	return Out+TEXT("|")+(bGoing?WWTable::Text(Table.Played()):FString());
}
void FGXChess::Read(const FString& From)
{
	Forget();
	Kept=From;
	bOn=bOver=bHelped=bGaveUp=false;Chosen=-1;Pawn1=WWChess::FMove();
	Spent[0]=Spent[1]=0;
	for (auto& L:Score1) for (int32& N:L) N=0;
	Table.Begin(false);
	TArray<FString> Parts,Words;
	From.ParseIntoArray(Parts,TEXT("|"),false);
	if (Parts.Num()<5||Parts[0]!=TEXT("2")) return; // an older save has nothing here
	auto Number=[&](int32 I){return Words.IsValidIndex(I)?FCString::Atoi(*Words[I]):0;};
	Parts[3].ParseIntoArrayWS(Words);
	for (int32 I=0;I<9;I++) Score1[I/3][I%3]=FMath::Max(0,Number(I));
	Parts[2].ParseIntoArrayWS(Words);
	Spent[0]=Number(0);Spent[1]=Number(1);
	Parts[1].ParseIntoArrayWS(Words);
	NextLevel=Level1=FMath::Clamp(Number(1),0,2);
	bNextBlack=Number(2)==1;bHelped=Number(3)==1;
	if (Number(0)) bOn=Table.Resume(bNextBlack,TCHAR_TO_UTF8(*Parts[4]));
	bOver=bOn&&Table.Game.End()!=WWChess::EEnd::Going; // it was left between the last move and the word about it: that was counted already
}

// ---- the table is put into the house
void UGenesisSession::ChessDress(const FGXUnit& U,FGXVisual& V,const FTransform& At)
{
	auto* House1=V.Body.Get();
	if (!House1||!S) return;
	auto Its=[&](const TCHAR* Part)->UStaticMesh*
	{
		const FName K(*(FString(TEXT("Chess"))+Part));
		if (const auto* M=Models.Find(K)) return M->Get();
		const FString Name1=TEXT("GX_")+K.ToString();
		return Models.Add(K,LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/%s/StaticMeshes/%s.%s"),*Name1,*Name1,*Name1),nullptr,LOAD_NoWarn|LOAD_Quiet)).Get();
	};
	if (!Its(TEXT("Table"))||!Its(TEXT("Robot"))||!Its(TEXT("PawnW"))) return; // not brought in yet
	if (!Chess) {Chess=MakeShared<FGXChess>();Chess->Read(S->Chess);}
	else if (S->Chess!=Chess->Kept) Chess->Read(S->Chess); // another save was opened
	Chess->Sets.RemoveAll([&](const FGXChess::FSet& X){return X.Unit==U.Id||!X.Root.IsValid();});
	auto& T=Chess->Sets.AddDefaulted_GetRef();
	T.Unit=U.Id;
	auto Put=[&](const TCHAR* Part,USceneComponent* On,const FTransform& Where,bool bSolid,bool bShadow)->UStaticMeshComponent*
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
	auto* Root=Put(TEXT("Table"),House1->GetStaticMeshComponent(),At,true,true);
	T.Root=Root;
	Put(TEXT("Robot"),Root,FTransform::Identity,true,true);
	Put(TEXT("Stool"),Root,FTransform(FVector(-72,0,0)),true,true);
	Put(TEXT("Clock"),Root,FTransform(WWTable::To(WWArm::Clock())),false,true);
	T.Head1=Put(TEXT("Head"),Root,FTransform(WWTable::To(WWArm::Neck())),false,true);
	T.Eyes1=Put(TEXT("Eyes"),T.Head1.Get(),FTransform::Identity,false,false);
	for (int32 H=0;H<2;H++)
	{
		T.Upper1[H]=Put(TEXT("Upper"),Root,FTransform::Identity,false,true);
		T.Fore1[H]=Put(TEXT("Fore"),Root,FTransform::Identity,false,true);
		T.Hand1[H]=Put(TEXT("Hand"),Root,FTransform::Identity,false,true);
		for (auto& F:T.Finger1[H]) F=Put(TEXT("Finger"),T.Hand1[H].Get(),FTransform::Identity,false,true);
	}
	for (int32 I=0;I<32;I++) {T.Men.Add(Put(TEXT("PawnW"),Root,FTransform::Identity,false,true));T.Wears.Add("PawnW");}
	const TCHAR* const Lit[]={TEXT("MarkHeld"),TEXT("MarkCheck"),TEXT("MarkLast"),TEXT("MarkLast"),TEXT("MarkLast")};
	for (int32 I=0;I<5+28+8;I++)
	{
		auto* M=Put(I<5?Lit[I]:I<33?TEXT("MarkGo"):TEXT("MarkTake"),Root,FTransform::Identity,false,false);
		M->SetVisibility(false);
		T.Marks.Add(M);
	}
	if (auto* Lamp=Model("HangLamp")) // over the board; like the house's own one it burns while somebody is below
	{
		auto* M=Put(TEXT("Clock"),Root,FTransform(FVector(0,0,274)),false,false);
		M->SetStaticMesh(Lamp);
		HouseLamp(M,"Cellar");
	}
	ChessShow(true);
}
// Every piece, both arms, the head and what is lit on the board, as they are now.
void UGenesisSession::ChessShow(bool bAll)
{
	using namespace WWTable;
	if (!Chess) return;
	auto& X=*Chess;
	const FVector Me=C->GetActorLocation();
	const auto& Now=X.Table.Game.Now;
	for (auto& T:X.Sets)
	{
		if (!T.Root.IsValid()||(!bAll&&FVector::DistSquared(T.Root->GetComponentLocation(),Me)>1500.*1500)) continue;
		for (int32 I=0;I<T.Men.Num();I++) if (auto* M=T.Men[I].Get())
		{
			const bool bThere=I<int32(X.Table.Men.size());
			if (M->IsVisible()!=bThere) M->SetVisibility(bThere);
			if (!bThere) continue;
			const auto& Man=X.Table.Men[I];
			const FName Look(*(Kinds[Man.Kind].ToString()+(Man.Side?TEXT("B"):TEXT("W"))));
			if (T.Wears[I]!=Look)
			{
				const FString Name1=TEXT("GX_Chess")+Look.ToString();
				if (auto* Mesh=LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/%s/StaticMeshes/%s.%s"),*Name1,*Name1,*Name1),nullptr,LOAD_NoWarn|LOAD_Quiet)) M->SetStaticMesh(Mesh);
				T.Wears[I]=Look;
			}
			Bring(M,Stands(Man,I,X.Table.bBlack));
		}
		for (int32 H=0;H<2;H++)
		{
			const auto Pose=WWArm::Bend(H,X.Table.Wrist[H]);
			const FVector From=To(WWArm::Shoulder(H)),Elbow=To(Pose.Elbow),Wrist=To(Pose.Wrist),Up=To(Pose.Up);
			Bring(T.Upper1[H].Get(),FTransform(FRotationMatrix::MakeFromXZ(Elbow-From,Up).ToQuat(),From));
			Bring(T.Fore1[H].Get(),FTransform(FRotationMatrix::MakeFromXZ(Wrist-Elbow,Up).ToQuat(),Elbow));
			Bring(T.Hand1[H].Get(),FTransform(FRotator(0,H?45:0,0),Wrist)); // cornerwise the fingers have the most room between the neighbours
			for (int32 F=0;F<2;F++)
				Bring(T.Finger1[H][F].Get(),FTransform(FRotator(-FMath::RadiansToDegrees(X.Table.Open[H]),0,0),FVector(-2.1,0,-9.4))*FTransform(FRotator(0,180*F,0)));
		}
		Bring(T.Head1.Get(),FTransform(FRotator(X.Turned.Pitch,180+X.Turned.Yaw,0),To(WWArm::Neck())));
		if (auto* E=T.Eyes1.Get()) if (const bool bOpen=X.BlinkIn>0;E->IsVisible()!=bOpen) E->SetVisibility(bOpen);
		// What is lit: 0 the piece he has chosen, 1 a king in check, 2 and 3 the last move, 4 the square under the pointer, then where the piece may go and what it may take.
		TArray<int32> Shines;Shines.Init(-1,T.Marks.Num());
		if (bChess&&X.bOn&&!X.Table.Busy())
		{
			if (Now.Check()) Shines[1]=Now.KingAt(Now.Turn);
			if (!X.Table.Moves.empty()) {Shines[2]=X.Table.Moves.back().From();Shines[3]=X.Table.Moves.back().To();}
			if (!X.bOver&&X.Table.Mine()&&!X.bAsk)
			{
				Shines[0]=X.Chosen;
				if (X.Hover>=0&&X.Hover!=X.Chosen) Shines[4]=X.Hover;
				int32 Go=5,Take=33;
				if (X.Chosen>=0) for (const auto M:Now.Legal()) if (M.From()==X.Chosen&&(M.Becomes()==WWChess::Nothing||M.Becomes()==WWChess::Queen))
				{
					int32& Next=Now.Side(M.To())>=0||M.Kind()==WWChess::Passing?Take:Go;
					if (Shines.IsValidIndex(Next)&&(&Next==&Take||Next<33)) Shines[Next++]=M.To();
				}
			}
		}
		for (int32 I=0;I<T.Marks.Num();I++) if (auto* M=T.Marks[I].Get())
		{
			if (M->IsVisible()!=(Shines[I]>=0)) M->SetVisibility(Shines[I]>=0);
			if (Shines[I]>=0) Bring(M,FTransform(To(WWArm::Square(Shines[I],X.Table.bBlack))));
		}
	}
}

// ---- he sits down, and gets up
FString UGenesisSession::ChessSays(const FGXUnit& U) const
{
	const auto* T=Chess?Chess->Of(U.Id):nullptr;
	if (!T||FVector::DistSquared(T->Root->GetComponentLocation()+FVector(0,0,80),C->GetActorLocation())>330.*330) return FString();
	const FVector In=T->Root->GetComponentTransform().InverseTransformPosition(Aim);
	if (In.X<-95||In.X>100||FMath::Abs(In.Y)>68||In.Z<-2||In.Z>180) return FString();
	return Chess->bOn&&!Chess->bOver?GX("Şahmat     E   Oyuna davam et","Chess     E   Go on with the game","Satranç     E   Oyuna devam et"):GX("Şahmat     E   Robotla oyna","Chess     E   Play the robot","Satranç     E   Robotla oyna");
}
void UGenesisSession::ChessUse(FGXUnit& U)
{
	auto* PC=Cast<APlayerController>(C->GetController());
	auto* T=Chess?Chess->Of(U.Id):nullptr;
	if (!PC||!T||bChess||IsModal()||Frozen()||C->bBuild||Action>0) return;
	const FTransform Its=T->Root->GetComponentTransform();
	const FVector From=Its.TransformPosition(WWTable::Seat);
	Chess->Gaze=FVector(50,0,118);
	auto* Eye1=C->GetWorld()->SpawnActor<ACameraActor>(From,(Its.TransformPosition(Chess->Gaze)-From).Rotation());
	if (!Eye1) return;
	auto* Lens=Eye1->GetCameraComponent();
	Lens->SetConstraintAspectRatio(false);
	Lens->PostProcessSettings=C->Camera->PostProcessSettings;
	Chess->Eye=Eye1;Chess->SitsAt=U.Id;Chess->Health1=C->Health;
	Chess->Chosen=Chess->Hover=-1;Chess->Pawn1=WWChess::FMove();Chess->Spots.Reset();
	if (Chess->bOver) Chess->bOn=false;
	Chess->bAsk=!Chess->bOn;
	C->GetCharacterMovement()->StopMovementImmediately();
	PC->SetViewTarget(Eye1);
	C->SetActorHiddenInGame(true);
	bChess=true;
	Clatter(TEXT("sit"),3,TEXT("impact_wood_medium"),5,Its.TransformPosition(FVector(-72,0,48)),.4f,1.f,false);
}
void UGenesisSession::ChessRise()
{
	if (!bChess) return;
	bChess=false;
	C->SetActorHiddenInGame(false);
	if (auto* PC=Cast<APlayerController>(C->GetController())) PC->SetViewTarget(C);
	if (Chess)
	{
		if (Chess->Eye.IsValid()) Chess->Eye->Destroy();
		Chess->Eye.Reset();Chess->Chosen=Chess->Hover=-1;Chess->Pawn1=WWChess::FMove();Chess->bAsk=false;Chess->Spots.Reset();
		ChessKeep();
	}
	C->Sound(C->UiBack,.35f);
	if (Alive()) Save();
}
void UGenesisSession::ChessKeep() {if (Chess&&S) S->Chess=Chess->Kept=Chess->Write();}

// ---- time goes by
void UGenesisSession::ChessTick(float Dt)
{
	using namespace WWTable;
	if (!Chess) return;
	auto& X=*Chess;
	X.Sets.RemoveAll([](const FGXChess::FSet& T){return !T.Root.IsValid();});
	const auto* Mine1=bChess?X.Of(X.SitsAt):nullptr;
	if (bChess&&(!Mine1||!X.Eye.IsValid()||!Alive()||Title>0||C->bMenu||C->Health<X.Health1-.5f)) {ChessRise();Mine1=nullptr;} // the house is gone, or something bites: he is on his feet at once
	if (bChess) X.Health1=C->Health;
	if (X.Sets.IsEmpty()) {X.Forget();return;}
	const FVector Me=C->GetActorLocation();
	const FGXChess::FSet* By=Mine1;
	if (!By) for (const auto& T:X.Sets) if (const FVector Off=Me-T.Root->GetComponentLocation();Off.Size2D()<900&&FMath::Abs(Off.Z)<250) By=&T; // not from the room above it
	if (!By) return; // nobody is there to see it: it waits with its move
	const FTransform Its=By->Root->GetComponentTransform();
	auto& T=X.Table;
	Dt=FMath::Min(Dt,.1f);
	T.Tick(Dt);
	const bool bGoing=X.bOn&&!X.bOver,bEnds=T.Game.End()!=WWChess::EEnd::Going;

	// What the hands and the pieces do is heard.
	for (const auto& Said:T.Heard)
	{
		const FVector At=Its.TransformPosition(To(Said.At));
		switch (Said.What)
		{
		case WWArm::ESaid::Put:Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,At,.55f,1.f,false);break;
		case WWArm::ESaid::Take:Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,At,.28f,.82f,false);break; // felt lies under these
		case WWArm::ESaid::Lift:Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,At,.14f,1.35f,false);break;
		case WWArm::ESaid::Clock:Clatter(TEXT("chess_clock"),2,TEXT("tool_touch"),4,At,.6f,1.f,false);break;
		case WWArm::ESaid::Fall:Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,At,.8f,.8f,false);break;
		}
	}
	T.Heard.clear();
	for (int32 H=0;H<2&&Dt>0;H++)
	{
		const double Fast=(T.Wrist[H]-X.WristWas[H]).Long()/Dt;
		X.WristWas[H]=T.Wrist[H];
		if (Fast>9&&!X.bHums[H]) {X.bHums[H]=true;Clatter(TEXT("chess_servo"),4,nullptr,0,Its.TransformPosition(To(WWArm::Shoulder(H))),H?.34f:.22f,1.f,false);}
		else if (Fast<2) X.bHums[H]=false;
	}

	if (bGoing&&!bEnds&&bChess&&!X.bAsk) X.Spent[T.Mine()?0:1]+=Dt;
	// The end is told when the last piece stands.
	if (bGoing&&!T.Busy()&&(bEnds||X.bGaveUp))
	{
		const bool bMate=!X.bGaveUp&&T.Game.End()==WWChess::EEnd::Mate,bWon=bMate&&!T.Mine();
		X.bOver=true;X.Forget();
		if (!X.bHelped) X.Score1[X.Level1][bWon?0:bMate||X.bGaveUp?1:2]++;
		if (bMate||X.bGaveUp) T.LayDown((bWon?!T.bBlack:T.bBlack)?1:0);
		C->Sound(bWon?C->UiSelect:C->UiBack,.6f);
		ChessKeep();
	}
	// Its move: it thinks on another thread, and never answers in the same breath.
	else if (bGoing&&!T.Mine()&&!T.Busy()&&!X.bAsk)
	{
		if (!X.Mind)
		{
			X.Mind=MakeShared<FGXChessMind,ESPMode::ThreadSafe>();X.Waited=0;
			if (!X.Head) X.Head=std::make_shared<WWChess::FMind>();
			X.Mind->Head=X.Head;
			const float Hard=FMath::Min(1.f,T.Moves.size()/16.f);
			X.Least=FMath::FRandRange(.7f,1.2f)+Hard*FMath::FRandRange(0.f,1.6f);
			AsyncTask(ENamedThreads::AnyBackgroundThreadNormalTask,[Its1=X.Mind,Game=T.Game,Level2=X.Level1,Seed=uint64(FPlatformTime::Cycles64())]
			{
				Its1->Found=Its1->Head->Think(Game,WWChess::Level(Level2),Seed,&Its1->bStop);
				Its1->bDone=true;
			});
		}
		X.Waited+=Dt;
		if (X.Mind->bDone&&X.Waited>=X.Least)
		{
			const auto Found=X.Mind->Found.Move;
			X.Forget();
			if (!Found.None()) {T.Move(Found);ChessKeep();}
		}
	}

	// Its head: on what its hand is about; over the board while it thinks; at him, now and then, while he does.
	X.BlinkIn-=Dt;
	if (X.BlinkIn<-.13f) X.BlinkIn=FMath::FRandRange(2.4f,6.5f);
	X.Look1-=Dt;
	if (X.Look1<=0) {X.Look1=FMath::FRandRange(1.2f,3.6f);X.LookAt1=FMath::FRand();}
	const FVector Face=bChess?Seat:Its.InverseTransformPosition(C->Camera->GetComponentLocation());
	FVector Sees(-8+22*FMath::Sin(X.LookAt1*40),18*FMath::Sin(X.LookAt1*90),77); // somewhere on the board
	if (T.Busy()) Sees=To(T.Mine()||T.Moves.empty()?T.Looks():WWArm::Square(T.Moves.back().To(),T.bBlack)); // its own piece, or where the player's is going
	else if (!bGoing) Sees=Face;
	else if (T.Mine()&&X.Chosen>=0) Sees=To(WWArm::Square(X.Chosen,T.bBlack));
	else if (T.Mine()&&X.LookAt1>.55f) Sees=Face;
	const FVector Way=Sees-FVector(56,0,151);
	const FRotator Wants(FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(Way.Z,Way.Size2D())),-46.,16.),FMath::Clamp(FRotator::NormalizeAxis(FMath::RadiansToDegrees(FMath::Atan2(Way.Y,Way.X))-180),-68.,68.),0);
	X.Turned=FMath::RInterpTo(X.Turned,Wants,Dt,4.5f);

	// The player's eyes: on the board while it is his move, a little higher while the arms are at work, on its face when there is something to say.
	if (auto* Eye1=X.Eye.Get();bChess&&Eye1)
	{
		const FVector Rests=X.bAsk||X.bOver?FVector(50,0,118):T.Mine()&&!T.Busy()?FVector(9,0,78):FVector(24,0,90);
		X.Gaze=FMath::VInterpTo(X.Gaze,Rests,Dt,2.f);
		const FVector From=Its.TransformPosition(Seat);
		Eye1->SetActorLocationAndRotation(From,(Its.TransformPosition(X.Gaze)-From).Rotation());
		if (auto* PC=Cast<APlayerController>(C->GetController()))
		{
			int32 Wide=0,High=0;PC->GetViewportSize(Wide,High);
			const double Shape=High>0?FMath::Clamp(double(Wide)/High,1.2,3.6):16./9;
			Eye1->GetCameraComponent()->SetFieldOfView(FMath::RadiansToDegrees(2*FMath::Atan(FMath::Tan(FMath::DegreesToRadians(23.6))*Shape))); // the whole board from top to bottom, on a wide screen too
			X.Hover=X.SpotOn||X.bAsk||!X.Pawn1.None()?-1:ChessSquare();
		}
	}
	else X.Hover=-1;
	ChessShow(false);
}
// The square under the pointer: that of the piece it lies on, or the bare one. If a piece hides a square the chosen one may go to, that square counts.
int32 UGenesisSession::ChessSquare() const
{
	const auto* T=Chess?Chess->Of(Chess->SitsAt):nullptr;
	const auto* PC=Cast<APlayerController>(C->GetController());
	float MX=0,MY=0;
	FVector From,Way;
	if (!T||!PC||!WWMouse(PC,MX,MY)||!PC->DeprojectScreenPositionToWorld(MX,MY,From,Way)) return -1;
	const FTransform Its=T->Root->GetComponentTransform();
	From=Its.InverseTransformPosition(From);Way=Its.InverseTransformVector(Way).GetSafeNormal();
	if (Way.Z>-.02) return -1;
	const auto& X=*Chess;
	int32 Bare=-1;
	{
		const FVector On=From+Way*((WWArm::Top-From.Z)/Way.Z);
		const int32 Row=FMath::FloorToInt32(On.X/WWArm::Cell+4),Col=FMath::FloorToInt32(On.Y/WWArm::Cell+4);
		if (Row>=0&&Row<8&&Col>=0&&Col<8) Bare=X.Table.bBlack?(7-Row)*8+7-Col:Row*8+Col;
	}
	if (X.Chosen>=0&&Bare>=0) for (const auto M:X.Table.Game.Now.Legal()) if (M.From()==X.Chosen&&M.To()==Bare) return Bare;
	int32 Best=-1;
	double Nearest=1e9;
	for (const auto& Man:X.Table.Men) if (Man.Square>=0) // each of them a post: where the ray passes its middle, seen from above, and how high it is there
	{
		const FVector Foot=WWTable::To(Man.At)-From;
		const double Along=(Foot.X*Way.X+Foot.Y*Way.Y)/FMath::Max(1e-6,Way.X*Way.X+Way.Y*Way.Y);
		const FVector P=Way*Along-Foot;
		const double Tall=WWArm::FTable::Tall(Man.Kind);
		if (Along>0&&Along<Nearest&&FVector2D(P.X,P.Y).Size()<1.5&&P.Z>-.6&&P.Z<Tall+.3) {Nearest=Along;Best=Man.Square;}
	}
	return Best>=0?Best:Bare;
}

// ---- what he does
bool UGenesisSession::ChessKey(int32 Key)
{
	if (!bChess||!Chess) return false;
	if (Key==13||Key==14) return false; // saving and the frame counter are the game's own
	auto& X=*Chess;
	if (Key==15) ChessRise();
	else if (Key==18) ChessDo(WWTable::TakeBack);
	else if (Key==9) {if (X.bAsk) ChessDo(WWTable::Start);}
	else if (Key==11||Key==12) {if (X.bAsk) ChessDo(FMath::Clamp(X.NextLevel+(Key==11?1:-1),0,2)+WWTable::Weak);}
	else if (Key==10||Key==2) {X.Pawn1=WWChess::FMove();X.Chosen=-1;}
	else if (Key==20)
	{
		float MX=0,MY=0;int32 Wide=0,High=0;
		if (const auto* PC=Cast<APlayerController>(C->GetController());PC&&WWMouse(PC,MX,MY))
		{
			PC->GetViewportSize(Wide,High);
			const double K=FMath::Max(1,High)/1080.;
			for (const auto& Spot:X.Spots) if (Spot.Key.IsInside(FVector2D(MX/K,MY/K))) {const int32 Which=Spot.Value;ChessDo(Which);return true;}
		}
		if (X.bOn&&!X.bOver&&!X.bAsk&&X.Pawn1.None()&&X.Table.Mine()&&!X.Table.Busy()) ChessPick(ChessSquare());
	}
	return true; // nothing else happens while he sits there
}
void UGenesisSession::ChessPick(int32 Sq)
{
	auto& X=*Chess;
	const auto& Now=X.Table.Game.Now;
	if (Sq<0) {X.Chosen=-1;return;}
	if (Now.Side(Sq)==Now.Turn)
	{
		X.Chosen=X.Chosen==Sq?-1:Sq;
		C->Sound(C->UiMove,.3f);
		return;
	}
	if (X.Chosen<0) return;
	WWChess::FMove Goes;
	for (const auto M:Now.Legal()) if (M.From()==X.Chosen&&M.To()==Sq) Goes=M;
	if (Goes.None()) {X.Chosen=-1;C->Sound(C->UiBack,.25f);return;}
	if (Goes.Becomes()!=WWChess::Nothing) {X.Pawn1=Goes;C->Sound(C->UiMove,.4f);return;} // which piece it becomes is asked first
	X.Table.Move(Goes);X.Chosen=-1;
	ChessKeep();
}
void UGenesisSession::ChessDo(int32 Which)
{
	using namespace WWTable;
	auto& X=*Chess;
	auto& T=X.Table;
	const bool bGoing=X.bOn&&!X.bOver;
	if (Which>=Weak&&Which<=Strong) {X.NextLevel=Which-Weak;C->Sound(C->UiMove,.35f);}
	else if (Which==White||Which==Black) {X.bNextBlack=Which==Black;C->Sound(C->UiMove,.35f);}
	else if (Which==Start)
	{
		X.Forget();X.Head.reset();
		X.Level1=X.NextLevel;X.bOn=true;X.bOver=X.bHelped=X.bGaveUp=X.bAsk=false;
		X.Spent[0]=X.Spent[1]=0;X.Chosen=-1;X.Pawn1=WWChess::FMove();
		T.Begin(X.bNextBlack);
		C->Sound(C->UiSelect,.5f);
		ChessKeep();
	}
	else if (Which==Anew) {X.bAsk=true;X.Chosen=-1;X.Pawn1=WWChess::FMove();C->Sound(C->UiSelect,.4f);}
	else if (Which==GoOn) {X.bAsk=false;C->Sound(C->UiSelect,.4f);}
	else if (Which==TakeBack)
	{
		if (!bGoing||X.bAsk||!T.Mine()||T.Busy()||int32(T.Moves.size())<(T.bBlack?3:2)) return;
		T.Back();X.bHelped=true;X.Chosen=-1;X.Pawn1=WWChess::FMove();
		Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,C->GetActorLocation(),.4f,1.f,false);
		ChessKeep();
	}
	else if (Which==Resign) {if (bGoing&&!X.bAsk) {X.Forget();X.Chosen=-1;X.Pawn1=WWChess::FMove();X.bGaveUp=true;}}
	else if (Which==Leave) ChessRise();
	else if (Which>Becomes&&Which<Becomes+int32(WWChess::King)&&!X.Pawn1.None())
	{
		const auto Asked=X.Pawn1;
		X.Pawn1=WWChess::FMove();X.Chosen=-1;
		if (!bGoing||!T.Mine()||T.Busy()) return;
		for (const auto M:T.Game.Now.Legal()) if (M.From()==Asked.From()&&M.To()==Asked.To()&&M.Becomes()==Which-Becomes) {T.Move(M);ChessKeep();return;}
	}
}

// ---- what is written over it
void UGenesisSession::ChessDraw(AWWHUD& H)
{
	using namespace WWTable;
	if (!bChess||!Chess||!H.Canvas) return;
	auto& X=*Chess;
	const auto& T=X.Table;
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
	const FString Levels[3]={GX("Zəif","Weak","Zayıf"),GX("Orta","Medium","Orta"),GX("Güclü","Strong","Güçlü")};
	static const int32 Elo[3]={1000,1550,2300};
	const bool bGoing=X.bOn&&!X.bOver;

	if (X.bAsk)
	{
		const double X0=70,Y0=250,Wide=520;
		P.Box(Field(X0,Y0,Wide,560),GXC::Panel);P.Box(X0,Y0,4,560,GXC::Copper);
		P.Write(GX("Robotla şahmat","Chess with the robot","Robotla satranç"),X0+34,Y0+48,38,GXC::Text,TEXT("Bold"));
		P.Write(GX("Səviyyə","Level","Seviye"),X0+34,Y0+104,19,GXC::Muted,Bold);
		for (int32 I=0;I<3;I++)
		{
			const FBox2D B=Field(X0+34,Y0+126+I*70,Wide-68,60);
			Button(Weak+I,B,FString(),X.NextLevel==I,true);
			P.Write(Levels[I],B.Min.X+20,B.GetCenter().Y,24,GXC::Text,Bold);
			P.Write(FString::Printf(TEXT("%s %d Elo"),*GX("təxminən","about","yaklaşık"),Elo[I]),B.Min.X+150,B.GetCenter().Y,19,X.NextLevel==I?GXC::Copper:GXC::Muted);
			const auto& Won=X.Score1[I];
			if (Won[0]+Won[1]+Won[2]) P.Write(FString::Printf(TEXT("%d : %d : %d"),Won[0],Won[2],Won[1]),B.Max.X-18,B.GetCenter().Y,19,GXC::Muted,nullptr,2);
		}
		P.Write(GX("Sağdakı rəqəmlər: qələbə, heç-heçə, məğlubiyyət","On the right: won, drawn, lost","Sağdaki sayılar: galibiyet, beraberlik, yenilgi"),X0+34,Y0+348,15,GXC::Muted);
		P.Write(GX("Fiqurların","Your pieces","Taşların"),X0+34,Y0+384,19,GXC::Muted,Bold);
		const double Half=(Wide-68-12)/2;
		Button(White,Field(X0+34,Y0+404,Half,50),GX("Ağ","White","Beyaz"),!X.bNextBlack,true);
		Button(Black,Field(X0+46+Half,Y0+404,Half,50),GX("Qara","Black","Siyah"),X.bNextBlack,true);
		Button(Start,Field(X0+34,Y0+478,Half,54),GX("Başla","Start","Başla"),true,true);
		if (bGoing) Button(GoOn,Field(X0+46+Half,Y0+478,Half,54),GX("Oyuna qayıt","Back to the game","Oyuna dön"),false,true);
		else Button(Leave,Field(X0+46+Half,Y0+478,Half,54),GX("Qalx","Get up","Kalk"),false,true);
	}
	else if (X.bOn)
	{
		// The game: who plays, whose move it is, how long each has thought, the last moves.
		const double X0=36,Y0=36,Wide=330,High=430;
		P.Box(Field(X0,Y0,Wide,High),GXC::Panel);P.Box(X0,Y0,4,High,GXC::Copper);
		P.Write(GX("Robot","Robot","Robot"),X0+24,Y0+34,24,GXC::Text,Bold);
		P.Write(FString::Printf(TEXT("%s, %d"),*Levels[X.Level1],Elo[X.Level1]),X0+110,Y0+35,17,GXC::Muted);
		P.Write(Watch(X.Spent[1]),X0+Wide-22,Y0+34,22,bGoing&&!T.Mine()?GXC::Copper:GXC::Muted,Bold,2);
		P.Write(GX("Sən","You","Sen"),X0+24,Y0+70,24,GXC::Text,Bold);
		P.Write(T.bBlack?GX("qara","black","siyah"):GX("ağ","white","beyaz"),X0+110,Y0+71,17,GXC::Muted);
		P.Write(Watch(X.Spent[0]),X0+Wide-22,Y0+70,22,bGoing&&T.Mine()?GXC::Copper:GXC::Muted,Bold,2);
		P.Box(X0+24,Y0+96,Wide-46,1,GXC::Line);
		const auto& Told=T.Game.Told;
		const int32 Pairs=int32(Told.size()+1)/2,First=FMath::Max(0,Pairs-10);
		for (int32 I=First;I<Pairs;I++)
		{
			const double Y=Y0+118+(I-First)*30;
			P.Write(FString::Printf(TEXT("%d."),I+1),X0+58,Y,18,GXC::Muted,nullptr,2);
			for (int32 J=0;J<2;J++) if (const size_t N=size_t(I*2+J);N<Told.size()) P.Write(Text(Told[N]),X0+80+J*112,Y,19,N+1==Told.size()?GXC::Copper:GXC::Text);
		}
		const double Mid=W/2;
		if (X.bOver)
		{
			const auto End=T.Game.End();
			const bool bMate=End==WWChess::EEnd::Mate&&!X.bGaveUp,bWon=bMate&&!T.Mine();
			const FString Head=X.bGaveUp?GX("Təslim oldun","You resigned","Pes ettin"):bWon?GX("Mat, sən uddun","Checkmate, you win","Mat, kazandın"):bMate?GX("Mat, robot uddu","Checkmate, the robot wins","Mat, robot kazandı"):GX("Heç-heçə","A draw","Beraberlik");
			FString Why=X.bGaveUp||bMate?FString():End==WWChess::EEnd::Stalemate?GX("Gediş yoxdur, şah da yoxdur","No move is left and there is no check","Hamle kalmadı, şah da yok")
				:End==WWChess::EEnd::Threefold?GX("Eyni vəziyyət üç dəfə təkrarlandı","The same position came three times","Aynı konum üç kez tekrarlandı")
				:End==WWChess::EEnd::Fifty?GX("Əlli gediş heç nə götürülmədi, heç bir piyada getmədi","Fifty moves without a capture or a pawn move","Elli hamle boyunca taş alınmadı, piyon oynanmadı")
				:GX("Mat etməyə fiqur qalmadı","Too few pieces are left for a mate","Mat etmeye yetecek taş kalmadı");
			if (X.bHelped) Why+=(Why.IsEmpty()?FString():FString(TEXT(". ")))+GX("Gediş geri götürüldüyü üçün hesaba yazılmır","A move was taken back, so it is not counted","Hamle geri alındığı için sayılmaz");
			P.Box(Field(Mid-330,770,660,190),GXC::Panel);P.Box(Mid-330,770,660,3,bWon?GXC::Green:GXC::Copper);
			P.Write(Head,Mid,816,36,GXC::Text,TEXT("Bold"),1);
			P.Squeeze(Why,Mid,856,18,620,GXC::Muted,nullptr,1);
			Button(Anew,Field(Mid-250,888,240,50),GX("Yeni oyun","New game","Yeni oyun"),true,true);
			Button(Leave,Field(Mid+10,888,240,50),GX("Qalx","Get up","Kalk"),false,true);
		}
		else if (!X.Pawn1.None())
		{
			P.Box(Field(Mid-330,860,660,130),GXC::Panel);
			P.Write(GX("Piyada nəyə çevrilsin","What does the pawn become","Piyon neye dönüşsün"),Mid,888,20,GXC::Muted,Bold,1);
			const FString Each[4]={GX("Vəzir","Queen","Vezir"),GX("Top","Rook","Kale"),GX("Fil","Bishop","Fil"),GX("At","Knight","At")};
			for (int32 I=0;I<4;I++) Button(Becomes+int32(WWChess::Queen)-I,Field(Mid-310+I*157,914,148,54),Each[I],I==0,true);
		}
		else
		{
			const bool bHis=T.Mine()&&!T.Busy(),bCheck=T.Game.Now.Check()&&!T.Busy();
			const FString Says=bHis?(bCheck?GX("Şah. Növbə səndədir","Check. It is your move","Şah. Sıra sende"):GX("Növbə səndədir","It is your move","Sıra sende")):T.Mine()?GX("Robot gedir","The robot moves","Robot oynuyor"):GX("Robot düşünür","The robot is thinking","Robot düşünüyor");
			P.Box(Field(Mid-190,30,380,46),GXC::Panel);
			P.Write(Says,Mid,53,21,bCheck?GXC::Red:bHis?GXC::Text:GXC::Muted,Bold,1);
			const bool bBack=bHis&&int32(T.Moves.size())>=(T.bBlack?3:2);
			Button(TakeBack,Field(X0,Y0+High+12,Wide,44),GX("Gedişi geri götür","Take the move back","Hamleyi geri al"),false,bBack);
			Button(Resign,Field(X0,Y0+High+64,Wide/2-5,44),GX("Təslim ol","Resign","Pes et"),false,true);
			Button(Anew,Field(X0+Wide/2+5,Y0+High+64,Wide/2-5,44),GX("Yeni oyun","New game","Yeni oyun"),false,true);
		}
	}
	if (!X.bOver&&X.Pawn1.None()) P.Hints(X.bAsk?GX("Esc  qalx","Esc  get up","Esc  kalk"):GX("Esc  qalx      R  gedişi geri götür","Esc  get up      R  take the move back","Esc  kalk      R  hamleyi geri al"),W/2,1030);
	if (On!=X.SpotOn&&On) C->Sound(C->UiMove,.18f);
	X.SpotOn=On;
}
#undef GX

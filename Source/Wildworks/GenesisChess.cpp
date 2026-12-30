// The chess table in the cellar of the big house, and the robot that plays at it with its own hands. The rules and its head are ChessBrain.h, the table and the
// arms ChessTable.h; here it is shown, heard, sat down to and written into the save. How strong it is, and how that was measured: docs/CHESS.md.
// The table stands there from the start, as parts of the house's own body (ChessDress). In its frame nought is its middle on the floor, the player sits at -X,
// the robot at +X; Y is to the player's right. He plays on a flat board drawn over the picture (bFlat), while the robot does with its hands what is played there;
// with one key he looks at the table itself and plays on that.
#include "GenesisChess.h"
#include "GenesisTables.h"
#include "GenesisCoop.h"
#include "GenesisParty.h"
#include "GenesisMaster.h"
#include "GenesisPaint.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWHUD.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Async/Async.h"
#include "Camera/CameraComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Misc/CommandLine.h"
#include "Misc/DateTime.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))

// Strong: the engine beside the game plays; without it our own head, as well as it can.
int32 ChessElo(int32 Level) {return Level==0?1000:Level==1?1550:WWLesson::HasMaster()?3200:2800;}
// Every game that ends stays as a file of its own, Saved/Chess/robot-2026-12-25-213000.pgn: chess sites and programs open it as it is.
FString FGXChess::Rival() const
{
	const FString& Friend=FGXCoop::Get().Friend;
	return !bPair?FString(TEXT("Robot")):Friend.IsEmpty()?FString(TEXT("Friend")):Friend;
}
void FGXChess::Record(const char* Result) const
{
	if (Table.Game.Told.size()<2) return; // nothing was played
	static const char* const Its[3]={"weak","medium","strong"};
	const std::string Robot=bPair?std::string(TCHAR_TO_UTF8(*Rival())):std::string("Robot, ")+Its[Level1]+" (about "+std::to_string(ChessElo(Level1))+")",He="Player";
	const FDateTime Now1=FDateTime::Now();
	const std::string Text1=Table.Game.Pgn(Table.bBlack?Robot:He,Table.bBlack?He:Robot,TCHAR_TO_UTF8(*Now1.ToString(TEXT("%Y.%m.%d"))),Result);
	FFileHelper::SaveStringToFile(FString(UTF8_TO_TCHAR(Text1.c_str())),*(FPaths::ProjectSavedDir()/TEXT("Chess")/((bPair?TEXT("friend-"):TEXT("robot-"))+Now1.ToString(TEXT("%Y-%m-%d-%H%M%S"))+TEXT(".pgn"))),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
}
// ---- what is written into the save: "2|on level black helped solid mute|spent spent|nine numbers|e2e4 e7e5 ..."
FString FGXChess::Write() const
{
	const bool bGoing=bOn&&!bOver;
	FString Out=FString::Printf(TEXT("2|%d %d %d %d %d %d|%d %d|"),bGoing?1:0,Level1,Table.bBlack?1:0,bHelped?1:0,bFlat?0:1,Coach.bVoice?0:1,FMath::FloorToInt32(Spent[0]),FMath::FloorToInt32(Spent[1]));
	for (const auto& L:Score1) for (const int32 N:L) Out+=FString::Printf(TEXT("%d "),N);
	return Out+TEXT("|")+(bGoing?WWTable::Text(Table.Played()):FString());
}
void FGXChess::Read(const FString& From)
{
	Forget();Coach.Close();Mood.Begin();
	Kept=From;
	bOn=bOver=bHelped=bGaveUp=bPair=bYielded=false;LetGo();Next1=WWChess::FMove();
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
	bNextBlack=Number(2)==1;bHelped=Number(3)==1;bFlat=Number(4)!=1;Coach.bVoice=Number(5)!=1;
	if (Number(0)) bOn=Table.Resume(bNextBlack,TCHAR_TO_UTF8(*Parts[4]));
	// If it was left between the last move and the word about it, ChessTick counts it now: once that is done it is written as not going on.
}

// ---- the table is put into the house
void FGXTables::ChessDress(const FGXUnit& U,FGXVisual& V,const FTransform& At)
{
	auto* House1=V.Body.Get();
	if (!House1||!S) return;
	auto Its=[&](const TCHAR* Part)->UStaticMesh*
	{
		const FName K(*(FString(TEXT("Chess"))+Part));
		if (const auto* M=Home.Models.Find(K)) return M->Get();
		const FString Name1=TEXT("GX_")+K.ToString();
		return Home.Models.Add(K,LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Found/%s/StaticMeshes/%s.%s"),*Name1,*Name1,*Name1),nullptr,LOAD_NoWarn|LOAD_Quiet)).Get();
	};
	if (!Its(TEXT("Table"))||!Its(TEXT("Robot"))||!Its(TEXT("PawnW"))) return; // not brought in yet
	if (!Chess) {Chess=MakeShared<FGXChess>();Chess->Read(S->Chess);}
	else if (!Chess->bPair&&S->Chess!=Chess->Kept) Chess->Read(S->Chess); // another save was opened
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
	if (auto* Lamp=Home.Model("HangLamp")) // over the board; like the house's own one it burns while somebody is below
	{
		auto* M=Put(TEXT("Clock"),Root,FTransform(FVector(0,0,228)),false,false);
		M->SetStaticMesh(Lamp);
		Home.HouseLamp(M,"Cellar",2); // lower and twice as bright: a dark robot before dark stones
		Put(TEXT("Rope"),Root,FTransform(FVector(0,0,228)),false,false); // up to the beam
	}
	ChessShow(true);
}
// Every piece, both arms, the head and what is lit on the board, as they are now.
void FGXTables::ChessShow(bool bAll)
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
		if (bChess&&X.bOn&&!X.Table.Busy()&&!X.Flat())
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
FString FGXTables::ChessSays(const FGXUnit& U) const
{
	const auto* T=Chess?Chess->Of(U.Id):nullptr;
	if (!T||FVector::DistSquared(T->Root->GetComponentLocation()+FVector(0,0,80),C->GetActorLocation())>330.*330) return FString();
	const FVector In=T->Root->GetComponentTransform().InverseTransformPosition(Home.Aim);
	if (In.X<-95||In.X>100||FMath::Abs(In.Y)>68||In.Z<-2||In.Z>180) return FString();
	if (!Chess->bPair&&FGXParty::Get().Pair.Stage==WWPair::FPair::EStage::Invited) return FString::Format(*GX("Şahmat     E   {0} ilə oyna","Chess     E   Play {0}","Satranç     E   {0} ile oyna"),{FGXCoop::Get().Friend});
	return Chess->bPair||(Chess->bOn&&!Chess->bOver)?GX("Şahmat     E   Oyuna davam et","Chess     E   Go on with the game","Satranç     E   Oyuna devam et"):GX("Şahmat     E   Robotla oyna","Chess     E   Play the robot","Satranç     E   Robotla oyna");
}
void FGXTables::ChessUse(FGXUnit& U)
{
	auto* PC=Cast<APlayerController>(C->GetController());
	auto* T=Chess?Chess->Of(U.Id):nullptr;
	if (!PC||!T||bChess||Home.IsModal()||Home.Frozen()||C->bBuild||Home.Action>0) return;
	const FTransform Its=T->Root->GetComponentTransform();
	const FVector From=Its.TransformPosition(WWTable::Seat);
	Chess->Gaze=FVector(50,0,118);
	auto* Eye1=C->GetWorld()->SpawnActor<ACameraActor>(From,(Its.TransformPosition(Chess->Gaze)-From).Rotation());
	if (!Eye1) return;
	auto* Lens=Eye1->GetCameraComponent();
	Lens->SetConstraintAspectRatio(false);
	Lens->PostProcessSettings=C->Camera->PostProcessSettings;
	Chess->Eye=Eye1;Chess->SitsAt=U.Id;Chess->Health1=C->Health;
	Chess->LetGo();Chess->Spots.Reset();
	if (Chess->bOver&&!Chess->bPair) Chess->bOn=false;
	Chess->bAsk=!Chess->bOn;
	C->GetCharacterMovement()->StopMovementImmediately();
	PC->SetViewTarget(Eye1);
	C->SetActorHiddenInGame(true);
	bChess=true;
	if (auto& Pair=FGXParty::Get().Pair;Chess->bPair) Pair.Sits(true);
	else if (Pair.Stage==WWPair::FPair::EStage::Invited) {Pair.Accept();ChessPaired();}
	Home.Clatter(TEXT("sit"),3,TEXT("impact_wood_medium"),5,Its.TransformPosition(FVector(-72,0,48)),.4f,1.f,false);
}
void FGXTables::ChessRise()
{
	if (!bChess) return;
	bChess=false;
	C->SetActorHiddenInGame(false);
	if (auto* PC=Cast<APlayerController>(C->GetController())) PC->SetViewTarget(C);
	if (Chess)
	{
		if (Chess->Eye.IsValid()) Chess->Eye->Destroy();
		Chess->Eye.Reset();Chess->LetGo();Chess->bAsk=false;Chess->Spots.Reset();
		Chess->Coach.Close();Chess->Mood.Drop();
		ChessKeep();
		auto& Pair=FGXParty::Get().Pair;
		Pair.Withdraw();
		if (Chess->bPair&&Chess->bOver) {Pair.Close();ChessUnpaired();}
		else if (Chess->bPair) Pair.Sits(false);
	}
	C->Sound(C->UiBack,.35f);
	if (Home.Alive()) Home.Save();
}
void FGXTables::ChessKeep()
{
	if (!Chess||!S) return;
	if (auto& X=*Chess;!bChess&&!X.Next1.None()) {const auto M=X.Next1;X.Next1=WWChess::FMove();X.Table.Move(M);} // he got up before the robot's hand was out of the way
	if (Chess->bPair) return; // what is in the save is the game with the robot
	S->Chess=Chess->Kept=Chess->Write();
}

// ---- the friend sits on the other side. The robot's hands move the friend's pieces; it does not think.
void FGXTables::ChessPaired()
{
	auto& X=*Chess;
	X.Coach.Close();
	if (!X.Next1.None()) {const auto M=X.Next1;X.Next1=WWChess::FMove();X.Table.Move(M);}
	ChessKeep(); // the game with the robot goes on another time
	X.Forget();X.Head.reset();X.LetGo();
	X.bPair=X.bOn=true;X.bOver=X.bHelped=X.bGaveUp=X.bYielded=X.bAsk=false;
	X.Spent[0]=X.Spent[1]=0;X.SlideAge=9;X.Sure=0;
	X.Table.Begin(FGXParty::Get().Pair.bBlack);X.Mood.Begin();
	ChessShow(true);
	C->Sound(C->UiSelect,.8f);
	WWNote(TEXT("chess with the friend begins, %s pieces here"),X.Table.bBlack?TEXT("black"):TEXT("white"));
}
void FGXTables::ChessUnpaired()
{
	auto& X=*Chess;
	const bool bFlat1=X.bFlat;
	X.Read(S->Chess);
	X.bFlat=bFlat1;X.SlideAge=9;X.Sure=0;
	if (bChess) X.bAsk=true;
	ChessShow(true);
}

// ---- time goes by
void FGXTables::ChessTick(float Dt)
{
	using namespace WWTable;
	if (!Chess) return;
	auto& X=*Chess;
	X.Sets.RemoveAll([](const FGXChess::FSet& T){return !T.Root.IsValid();});
	const auto* Mine1=bChess?X.Of(X.SitsAt):nullptr;
	if (bChess&&(!Mine1||!X.Eye.IsValid()||!Home.Alive()||Home.Title>0||C->bMenu||C->Health<X.Health1-.5f)) {ChessRise();Mine1=nullptr;} // the house is gone, or something bites: he is on his feet at once
	if (bChess) X.Health1=C->Health;
	if (auto& Pair=FGXParty::Get().Pair;X.bPair) {if (!Pair.On()&&!X.bOver&&!Pair.Waits()&&!Pair.bYielded&&!X.bGaveUp&&!X.Table.Busy()&&X.Table.Game.End()==WWChess::EEnd::Going) ChessUnpaired();} // the friend has cleared it away, or has left. How it ended is still shown
	else if (Pair.On()) {if (bChess) ChessPaired();else Pair.Close();}
	if (X.Sets.IsEmpty()) {X.Forget();return;}
	if (!bChess&&!X.bPair&&S->Chess!=X.Kept) {X.Read(S->Chess);ChessShow(true);} // the friend has played on it
	const FVector Me=C->GetActorLocation();
	const FGXChess::FSet* By=Mine1;
	if (!By) for (const auto& T:X.Sets) if (const FVector Off=Me-T.Root->GetComponentLocation();Off.Size2D()<900&&FMath::Abs(Off.Z)<250) By=&T; // not from the room above it
	if (!By) return; // nobody is there to see it: it waits with its move
	const FTransform Its=By->Root->GetComponentTransform();
	auto& T=X.Table;
	Dt=FMath::Min(Dt,.1f);
	const bool bFlat1=bChess&&X.Flat();
	T.Tick(bFlat1?Dt*1.9f:Dt); // on the flat board one plays faster: its hands keep up
	X.SlideAge+=Dt;X.Sure-=Dt;
	if (bChess) ChessHold();
	if (!T.Busy()&&!X.Next1.None())
	{
		const auto M=X.Next1;
		X.Next1=WWChess::FMove();
		if (X.bOn&&!X.bOver&&!X.bGaveUp) {T.Move(M);ChessKeep();}
	}
	const bool bGoing=X.bOn&&!X.bOver,bEnds=T.Game.End()!=WWChess::EEnd::Going;

	// What the hands and the pieces do is heard.
	for (const auto& Said:T.Heard)
	{
		if (bFlat1&&(Said.What==WWArm::ESaid::Put||Said.What==WWArm::ESaid::Take||Said.What==WWArm::ESaid::Lift)) continue; // the flat board has said it (ChessSlide)
		const FVector At=Its.TransformPosition(To(Said.At));
		switch (Said.What)
		{
		case WWArm::ESaid::Put:Home.Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,At,.55f,1.f,false);break;
		case WWArm::ESaid::Take:Home.Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,At,.28f,.82f,false);break; // felt lies under these
		case WWArm::ESaid::Lift:Home.Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,At,.14f,1.35f,false);break;
		case WWArm::ESaid::Clock:Home.Clatter(TEXT("chess_clock"),2,TEXT("tool_touch"),4,At,.6f,1.f,false);break;
		case WWArm::ESaid::Fall:Home.Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,At,.8f,.8f,false);break;
		}
	}
	T.Heard.clear();
	for (int32 H=0;H<2&&Dt>0;H++)
	{
		const double Fast=(T.Wrist[H]-X.WristWas[H]).Long()/Dt;
		X.WristWas[H]=T.Wrist[H];
		if (Fast>9&&!X.bHums[H]) {X.bHums[H]=true;Home.Clatter(TEXT("chess_servo"),4,nullptr,0,Its.TransformPosition(To(WWArm::Shoulder(H))),H?.34f:.22f,1.f,false);}
		else if (Fast<2) X.bHums[H]=false;
	}

	if (bGoing&&!bEnds&&bChess&&!X.bAsk) X.Spent[T.Mine()&&X.Next1.None()?0:1]+=Dt;
	// The end is told when the last piece stands.
	if (X.bPair&&FGXParty::Get().Pair.bYielded) X.bYielded=true;
	if (bGoing&&!T.Busy()&&(bEnds||X.bGaveUp||X.bYielded))
	{
		const bool bMate=!X.bGaveUp&&T.Game.End()==WWChess::EEnd::Mate,bYields=X.bYielded&&!X.bGaveUp&&!bEnds,bWon=(bMate&&!T.Mine())||bYields;
		X.bYielded=bYields;X.bOver=true;X.Forget();
		X.Record(bMate||X.bGaveUp||bYields?(bWon!=T.bBlack?"1-0":"0-1"):"1/2-1/2");
		if (!X.bHelped&&!X.bPair) X.Score1[X.Level1][bWon?0:bMate||X.bGaveUp?1:2]++;
		if (bChess&&!X.bPair) {Home.SelfBreak(.1f);Home.Self(X.bGaveUp?"chess.resign":bWon?"chess.win":bMate?"chess.lose":"chess.draw");}
		if (bMate||X.bGaveUp||bYields) T.LayDown((bWon?!T.bBlack:T.bBlack)?1:0);
		C->Sound(bWon?C->UiSelect:C->UiBack,.6f);
		ChessKeep();
	}
	// The friend's move, as it was told; the board here has the last word on whether it can be.
	else if (X.bPair)
	{
		std::string Name1;
		if (bGoing&&!T.Mine()&&!T.Busy()&&X.Next1.None()&&FGXParty::Get().Pair.Take(int32(T.Moves.size()),Name1))
		{
			if (const auto M=T.Game.Now.Find(Name1);!M.None()) {ChessSlide(M,true);T.Move(M);}
			else
			{
				WWNote(TEXT("chess with the friend: a move does not fit after %d, the game is closed"),int32(T.Moves.size()));
				FGXParty::Get().Pair.Close();
				Home.Feedback(GX("Şahmat lövhələri fərqləndi, oyun bağlandı","The two chess boards did not agree, the game was closed","Satranç tahtaları uyuşmadı, oyun kapandı"));
			}
		}
	}
	// Its move: it thinks on another thread, and never answers in the same breath.
	else if (bGoing&&!T.Mine()&&!T.Busy()&&!X.bAsk&&(bChess||!FGXCoop::Get().Two())) // with a friend in the world only where one sits: else it would play twice
	{
		if (!X.Mind)
		{
			X.Mind=MakeShared<FGXChessMind,ESPMode::ThreadSafe>();X.Waited=0;
			if (!X.Head) {X.Head=std::make_shared<WWChess::FMind>(X.Level1==2?21:19);if (X.Level1==2) X.Head->Elder=WWLesson::Master(true);}
			X.Mind->Head=X.Head;
			const float Hard=FMath::Min(1.f,T.Moves.size()/16.f);
			X.Least=(FMath::FRandRange(.7f,1.2f)+Hard*FMath::FRandRange(0.f,1.6f))*(bFlat1?.6f:1.f);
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
			if (!Found.None()) {ChessSlide(Found,true);T.Move(Found);ChessKeep();}
		}
	}

	if (X.Head&&!X.Mind&&(!bChess||X.bOver)) X.Head.reset(); // nobody plays: the engine beside the game is ended

	if (bChess&&X.Coach.bOn) ChessTeach(Dt);
	else if (bChess&&X.bOn&&!X.bOver&&!X.bGaveUp&&!X.bAsk)
	{
		ChessMood(Dt);
#if !UE_BUILD_SHIPPING
		ChessPlays(Dt);
#endif
	}

	// Its head: on what its hand is about; over the board while it thinks; at him, now and then, while he does.
	X.BlinkIn-=Dt;
	if (X.BlinkIn<-.13f) X.BlinkIn=FMath::FRandRange(2.4f,6.5f);
	X.Look1-=Dt;
	if (X.Look1<=0) {X.Look1=FMath::FRandRange(1.2f,3.6f);X.LookAt1=FMath::FRand();}
	const FVector Face=bChess?Seat:Its.InverseTransformPosition(C->Camera->GetComponentLocation());
	FVector Sees(-8+22*FMath::Sin(X.LookAt1*40),18*FMath::Sin(X.LookAt1*90),77); // somewhere on the board
	if (T.Busy()) Sees=To(T.Mine()||T.Moves.empty()?T.Looks():WWArm::Square(T.Moves.back().To(),T.bBlack)); // its own piece, or where the player's is going
	else if (X.Coach.bOn) {if (X.Coach.bSpeaks) Sees=Face;}
	else if (!bGoing) Sees=Face;
	else if (T.Mine()&&X.Chosen>=0) Sees=To(WWArm::Square(X.Chosen,T.bBlack));
	else if (T.Mine()&&X.LookAt1>.55f) Sees=Face;
	const FVector Way=Sees-FVector(56,0,151);
	const FRotator Wants(FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(Way.Z,Way.Size2D())),-46.,16.),FMath::Clamp(FRotator::NormalizeAxis(FMath::RadiansToDegrees(FMath::Atan2(Way.Y,Way.X))-180),-68.,68.),0);
	X.Turned=FMath::RInterpTo(X.Turned,Wants,Dt,4.5f);

	// The player's eyes: on the board while it is his move, a little higher while the arms are at work, on its face when there is something to say.
	if (auto* Eye1=X.Eye.Get();bChess&&Eye1)
	{
		const FVector Rests=X.Flat()?FVector(50,0,112):X.bAsk||X.bOver?FVector(50,0,118):T.Mine()&&!T.Busy()?FVector(9,0,78):FVector(24,0,90);
		X.Gaze=FMath::VInterpTo(X.Gaze,Rests,Dt,2.f);
		if (auto* PC=Cast<APlayerController>(C->GetController()))
		{
			int32 Wide=0,High=0;PC->GetViewportSize(Wide,High);
			const double Shape=High>0?FMath::Clamp(double(Wide)/High,1.2,3.6):16./9;
			Eye1->GetCameraComponent()->SetFieldOfView(FMath::RadiansToDegrees(2*FMath::Atan(FMath::Tan(FMath::DegreesToRadians(23.6))*Shape))); // the whole board from top to bottom, on a wide screen too
			// Beside the flat board the robot stands in the gap before the panel: he looks past it by so much.
			double Aside=0;
			if (const double W=1080*Shape;X.Flat()&&W>1600)
				Aside=FMath::Atan(((BoardLeft+8*CellOf(W)+W-PanelWide-40)/W-1)*FMath::Tan(FMath::DegreesToRadians(23.6))*Shape);
			X.Aside=FMath::FInterpTo(X.Aside,float(FMath::RadiansToDegrees(Aside)),Dt,5.f);
			X.Hover=X.SpotOn||X.bAsk||!X.Pawn1.None()?-1:ChessSquare();
		}
	}
	else X.Hover=-1;
	if (auto* Eye1=X.Eye.Get();bChess&&Eye1)
	{
		const FVector From=Its.TransformPosition(Seat);
		FRotator Looks=(Its.TransformPosition(X.Gaze)-From).Rotation();
		Looks.Yaw-=X.Aside;
		Eye1->SetActorLocationAndRotation(From,Looks);
	}
	ChessShow(false);
}
// He judges the game as it goes, and swears, is glad or groans. Which words, and whether it is time for any, is Self's affair (GenesisSelf.cpp).
void FGXTables::ChessMood(float Dt)
{
	auto& X=*Chess;
	if (X.bPair) return; // he would give away what the friend has overlooked
	auto& M=X.Mood;
	const auto& T=X.Table;
	const size_t Now=T.Moves.size();
	constexpr int Unknown=-99999;
	if (M.Score.size()>Now+1) {M.Drop();M.Score.resize(Now+1);M.Best.resize(Now+1);} // a move was taken back
	if (M.Work&&M.Work->bDone)
	{
		const auto Work=M.Work;
		M.Work.Reset();
		const size_t At=Work->Game.Seen.size();
		if (At!=Now) return; // the game has gone on: that was too late
		const int32 His=T.bBlack?1:0;
		while (M.Score.size()<At) {M.Score.push_back(Unknown);M.Best.push_back(WWChess::FMove());}
		M.Score.push_back(Work->Game.Now.Turn==His?Work->Found.Score:-Work->Found.Score);M.Best.push_back(Work->Found.Best);
		M.Long1=0;
		if (!At||M.Score[At-1]==Unknown||T.Game.End()!=WWChess::EEnd::Going) return;
		const auto Stood=[&](size_t I){return M.Score[I]==Unknown?WWChess::Chances(M.Score[At]):WWChess::Chances(M.Score[I]);};
		const double Was=Stood(At-1),Is=Stood(At);
		const auto Made=T.Moves[At-1];
		WWChess::FBoard B=WWChess::FBoard::Start();
		for (size_t I=0;I+1<At;I++) B.Do(T.Moves[I]);
		const int32 Got=B.Piece(Made.To());
		const bool bPiece=Got>WWChess::Pawn&&Got<WWChess::King&&WWChess::Gains(B,Made,280); // a whole piece, and nothing given for it
		if (B.Turn==His)
		{
			if (Was-Is>=18) Home.Self("chess.blunder");
			else if (Was-Is>=8) Home.Self("chess.slip");
			else if (bPiece) Home.Self("chess.took");
			else if (Made==M.Best[At-1]&&((At>1&&Was-Stood(At-2)>=10)||M.Score[At]>29000)) Home.Self("chess.good"); // the robot had erred, and he has seen it
		}
		else if (Is-Was>=12&&Is>12) Home.Self("chess.gift");
		else if (bPiece) Home.Self("chess.lost");
		else if (At<8) {}
		else if (Is<15) Home.Self("chess.losing");
		else if (Is>88) Home.Self("chess.winning");
		else if (Is<42&&(Is<Stood(At>6?At-6:0)-5||T.Game.Now.Check())) Home.Self("chess.pressed");
		return;
	}
	if (!M.Work&&M.Score.size()<=Now&&T.Game.End()==WWChess::EEnd::Going)
	{
		M.Work=MakeShared<FGXChessWork,ESPMode::ThreadSafe>();
		if (!M.Head) M.Head=std::make_shared<WWChess::FMind>();
		M.Work->Head=M.Head;M.Work->Game=T.Game;
		AsyncTask(ENamedThreads::AnyBackgroundThreadNormalTask,[Its=M.Work]{Its->Found=Its->Head->Study(Its->Game,60000,&Its->bStop);Its->bDone=true;});
	}
	if (T.Mine()&&X.Next1.None()&&!T.Busy()&&(M.Long1+=Dt)>50&&Home.Self("chess.long")) M.Long1=10;
}
#if !UE_BUILD_SHIPPING
// -gxchessplays: once a game has begun his moves are made for him, the ones he himself holds for the best (ChessMood). Beginning and ending are left to whoever tests or films it.
void FGXTables::ChessPlays(float Dt)
{
	static const bool bPlays=FParse::Param(FCommandLine::Get(),TEXT("gxchessplays"));
	static float Thinks1=0;
	auto& X=*Chess;
	if (!bPlays||!X.Free()||X.Table.Busy()) {Thinks1=0;return;}
	S->Food=S->Warmth=100; // it takes many minutes
	const size_t Ply1=X.Table.Moves.size();
	if ((Thinks1+=Dt)<1.5f||X.Mood.Best.size()<=Ply1||X.Mood.Best[Ply1].None()) return;
	Thinks1=0;
	ChessGoes(X.Mood.Best[Ply1],true);
}
#endif
// The square under the pointer: that of the piece it lies on, or the bare one. While one is chosen, where it may go counts first: what it can take under the pointer, then the bare square, also if a piece hides them.
int32 FGXTables::ChessSquare() const
{
	const auto* T=Chess?Chess->Of(Chess->SitsAt):nullptr;
	const auto* PC=Cast<APlayerController>(C->GetController());
	float MX=0,MY=0;
	if (!T||!PC||!WWMouse(PC,MX,MY)) return -1;
	if (Chess->Flat())
	{
		int32 Wide=0,High=0;PC->GetViewportSize(Wide,High);
		const double K=FMath::Max(1,High)/1080.;
		return WWTable::CellUnder(Wide/K,FVector2D(MX/K,MY/K),Chess->Below());
	}
	FVector From,Way;
	if (!PC->DeprojectScreenPositionToWorld(MX,MY,From,Way)) return -1;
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
	bool bGoes[64]={},bTakes=false;
	if (X.Chosen>=0) for (const auto M:X.Table.Game.Now.Legal()) if (M.From()==X.Chosen) bGoes[M.To()]=true;
	int32 Best=-1;
	double Nearest=1e9;
	for (const auto& Man:X.Table.Men) if (Man.Square>=0) // each of them a post: where the ray passes its middle, seen from above, and how high it is there
	{
		const FVector Foot=WWTable::To(Man.At)-From;
		const double Along=(Foot.X*Way.X+Foot.Y*Way.Y)/FMath::Max(1e-6,Way.X*Way.X+Way.Y*Way.Y);
		const FVector P=Way*Along-Foot;
		const double Tall=WWArm::FTable::Tall(Man.Kind);
		if (Along<=0||FVector2D(P.X,P.Y).Size()>=1.5||P.Z<=-.6||P.Z>=Tall+.3) continue;
		const bool bThis=bGoes[Man.Square];
		if (bThis!=bTakes?bThis:Along<Nearest) {Nearest=Along;Best=Man.Square;bTakes=bThis;}
	}
	if (!bTakes&&Bare>=0&&bGoes[Bare]) return Bare;
	return Best>=0?Best:Bare;
}

// ---- what he does
bool FGXTables::ChessKey(int32 Key)
{
	if (!bChess||!Chess) return false;
	if (Key==13||Key==14) return false; // saving and the frame counter are the game's own
	auto& X=*Chess;
	if (X.Coach.bOn&&Key!=20) // its arrows and the wheel are looked at in ChessTeach
	{
		if (Key==15) ChessDo(WWTable::LClose);
		else if (Key==9) ChessDo(WWTable::LRound);
		else if (Key==10||Key==2) X.LetGo();
		return true;
	}
	if (Key==15) ChessRise();
	else if (Key==18) ChessDo(WWTable::TakeBack);
	else if (Key==9) {if (X.bAsk) ChessDo(WWTable::Start);}
	else if (Key==11||Key==12) {if (X.bAsk) ChessDo(FMath::Clamp(X.NextLevel+(Key==11?-1:1),0,2)+WWTable::Weak);}
	else if (Key==3) ChessDo(WWTable::View);
	else if (Key==10||Key==2) X.LetGo();
	else if (Key==20)
	{
		float MX=0,MY=0;int32 Wide=0,High=0;
		if (const auto* PC=Cast<APlayerController>(C->GetController());PC&&WWMouse(PC,MX,MY))
		{
			PC->GetViewportSize(Wide,High);
			const double K=FMath::Max(1,High)/1080.;
			for (const auto& Spot:X.Spots) if (Spot.Key.IsInside(FVector2D(MX/K,MY/K))) {const int32 Which=Spot.Value;ChessDo(Which);return true;}
		}
		if (!X.Pawn1.None()) X.LetGo(); // beside the four it may become: he has thought better of it
		else if (X.Free()) ChessPick(ChessSquare());
	}
	return true; // nothing else happens while he sits there
}
void FGXTables::ChessPick(int32 Sq)
{
	auto& X=*Chess;
	if (X.Coach.Before()) X.Coach.Quiet(); // the board comes back to where he is
	const auto Now=X.Plays();
	if (Sq<0) {X.Chosen=-1;return;}
	if (Now.Side(Sq)==Now.Turn)
	{
		if (X.Coach.bOn&&(X.Coach.bSpeaks||X.Coach.bTour)) {X.Coach.bTour=false;X.Coach.Quiet();} // he tries something himself: it would take the piece out of his hand
		X.bAgain=X.Chosen==Sq;
		if (X.Flat()) X.Chosen=X.Carried=Sq; // it hangs on the pointer until the button is let go
		else X.Chosen=X.bAgain?-1:Sq;
		C->Sound(C->UiMove,.3f);
		return;
	}
	if (X.Chosen>=0&&!ChessPlay(Sq,false)) {X.Chosen=-1;C->Sound(C->UiBack,.25f);}
}
// The button is let go: what hung on the pointer is put down where it may stand, or goes back.
void FGXTables::ChessHold()
{
	auto& X=*Chess;
	const auto* PC=Cast<APlayerController>(C->GetController());
	if (X.Carried<0||!PC||PC->IsInputKeyDown(EKeys::LeftMouseButton)) return;
	const int32 From=X.Carried,Sq=ChessSquare();
	X.Carried=-1;
	if (!X.Free()) return;
	if (Sq==From) {if (X.bAgain) X.Chosen=-1;}
	else if (Sq>=0&&X.Chosen==From) ChessPlay(Sq,true);
}
// The chosen piece to that square; false: it may not go there.
bool FGXTables::ChessPlay(int32 Sq,bool bDropped)
{
	auto& X=*Chess;
	WWChess::FMove Goes;
	for (const auto M:X.Plays().Legal()) if (M.From()==X.Chosen&&M.To()==Sq) Goes=M;
	if (Goes.None()) return false;
	if (Goes.Becomes()!=WWChess::Nothing) {X.Pawn1=Goes;C->Sound(C->UiMove,.4f);return true;} // which piece it becomes is asked first
	ChessGoes(Goes,!bDropped);
	return true;
}
void FGXTables::ChessGoes(WWChess::FMove M,bool bSlides)
{
	auto& X=*Chess;
	X.LetGo();
	if (X.Coach.bOn) {ChessTry(M,bSlides);return;}
	ChessSlide(M,bSlides);
	if (X.bPair) FGXParty::Get().Pair.Goes(int32(X.Table.Moves.size()),WWChess::FBoard::Name(M));
	if (X.Table.Busy()) {X.Next1=M;return;} // the robot's hand is still over the table: that is moved when it is away
	X.Table.Move(M);
	ChessKeep();
}
// On the flat board a move is seen and heard at once. Called before it is made.
void FGXTables::ChessSlide(WWChess::FMove M,bool bSlides)
{
	auto& X=*Chess;
	if (!bChess||!X.bFlat) return;
	X.Slides=M;X.SlideAge=bSlides?0:9;
	const bool bTakes=X.Table.Game.Now.Side(M.To())>=0||M.Kind()==WWChess::Passing;
	Home.Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,X.Eye.IsValid()?X.Eye->GetActorLocation()+X.Eye->GetActorForwardVector()*60:C->GetActorLocation(),bTakes?.6f:.45f,bTakes?.86f:1.05f,false);
}
void FGXTables::ChessDo(int32 Which)
{
	using namespace WWTable;
	auto& X=*Chess;
	auto& T=X.Table;
	const bool bGoing=X.bOn&&!X.bOver;
	if (ChessAsk(Which)) return;
	if (Which>=Weak&&Which<=Strong) {X.NextLevel=Which-Weak;C->Sound(C->UiMove,.35f);}
	else if (Which==White||Which==Black) {X.bNextBlack=Which==Black;C->Sound(C->UiMove,.35f);}
	else if (Which==Versus)
	{
		auto& Pair=FGXParty::Get().Pair;
		if (!X.bAsk||X.bPair||!FGXCoop::Get().Two()) return;
		Pair.Call(X.bNextBlack);
		if (Pair.On()) ChessPaired(); // the friend had asked first
		else C->Sound(C->UiSelect,.4f);
	}
	else if (Which==Start)
	{
		if (X.bPair) return;
		FGXParty::Get().Pair.Withdraw();
		if (bGoing) X.Record(X.bGaveUp?(T.bBlack?"1-0":"0-1"):"*"); // a new one is begun over it
		X.Forget();X.Head.reset();
		X.Level1=X.NextLevel;X.bOn=true;X.bOver=X.bHelped=X.bGaveUp=X.bAsk=false;
		X.Spent[0]=X.Spent[1]=0;X.LetGo();X.Next1=WWChess::FMove();X.SlideAge=9;X.Sure=0;
		T.Begin(X.bNextBlack);X.Mood.Begin();
		C->Sound(C->UiSelect,.5f);
		ChessKeep();
		Home.Self("chess.sit");
	}
	else if (Which==Anew&&X.bPair) {if (X.bOver) {FGXParty::Get().Pair.Close();ChessUnpaired();C->Sound(C->UiSelect,.4f);}} // a game that is going on is given up first
	else if (Which==Anew) {X.bAsk=true;X.LetGo();C->Sound(C->UiSelect,.4f);}
	else if (Which==GoOn) {FGXParty::Get().Pair.Withdraw();X.bAsk=false;C->Sound(C->UiSelect,.4f);}
	else if (Which==View) {X.bFlat=!X.bFlat;X.LetGo();X.SlideAge=9;C->Sound(C->UiSelect,.4f);ChessKeep();}
	else if (Which==TakeBack)
	{
		if (X.bPair) return; // what the friend has seen stands
		if (bGoing&&!X.bAsk&&!X.Next1.None()) {X.Next1=WWChess::FMove();X.LetGo();return;} // it had not been made on the table yet
		if (!bGoing||X.bAsk||!T.Mine()||(T.Busy()&&!X.bFlat)||int32(T.Moves.size())<(T.bBlack?3:2)) return;
		T.Finish();T.Back();X.bHelped=true;X.LetGo();X.SlideAge=9;
		Home.Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,C->GetActorLocation(),.4f,1.f,false);
		ChessKeep();
	}
	else if (Which==Resign&&X.Sure<=0) {if (bGoing&&!X.bAsk) {X.Sure=4;C->Sound(C->UiSelect,.4f);}} // a second click, soon after, does it
	else if (Which==Resign) {if (bGoing&&!X.bAsk&&X.Sure<3.6f) {X.Sure=0;X.Forget();X.LetGo();X.Next1=WWChess::FMove();X.bGaveUp=true;if (X.bPair) FGXParty::Get().Pair.GiveUp();}}
	else if (Which==Leave) ChessRise();
	else if (Which>Becomes&&Which<Becomes+int32(WWChess::King)&&!X.Pawn1.None())
	{
		const auto Asked=X.Pawn1;
		X.LetGo();
		if (!X.Free()) return;
		for (const auto M:X.Plays().Legal()) if (M.From()==Asked.From()&&M.To()==Asked.To()&&M.Becomes()==Which-Becomes) {ChessGoes(M,false);return;}
	}
}

// ---- the flat board
void FGXTables::ChessFlat(AWWHUD& H,const FVector2D& Mouse,int32& On)
{
	using namespace WWTable;
	auto& X=*Chess;
	const auto& T=X.Table;
	const float K=H.Canvas->SizeY/1080.f,W=H.Canvas->SizeX/K;
	FGXPaint P(H,W,K);
	const TCHAR* const Bold=TEXT("SemiBold");
	static const FLinearColor Light=GXC::Hex(0xD9C3A0),Dark=GXC::Hex(0x8A5F40),Amber=GXC::Hex(0xF0A93C,.50f),Gone=GXC::Hex(0x1A120C,.26f);
	const auto& Co=X.Coach;
	const bool bGoing=X.bOn&&!X.bOver,bBlack=X.bOn||Co.bOn?X.Below():X.bNextBlack,bShown=X.bOn||Co.bOn;
	const auto B=X.Seen();
	const double Cell1=CellOf(W),Side=8*Cell1,Bottom=BoardTop+Side;
	const FVector2D Hand(FMath::Clamp(Mouse.X,BoardLeft,BoardLeft+Side),FMath::Clamp(Mouse.Y,BoardTop,Bottom));
	auto Man=[&](int32 Kind,int32 Whose,FVector2D Mid,double Size)
	{
		if (auto* Pic=Home.Pictured(FName(*(TEXT("Chess")+Kinds[Kind].ToString()+(Whose?TEXT("B"):TEXT("W")))))) H.DrawTexture(Pic,(Mid.X-Size/2)*K,(Mid.Y-Size/2)*K,Size*K,Size*K,0,0,1,1);
		else P.Write(FString(TEXT("PNBRQK")).Mid(Kind,1),Mid.X,Mid.Y,Size*.6f,Whose?GXC::Hex(0x15100D):FLinearColor::White,TEXT("Bold"),1); // its picture was not brought in
	};

	// Squares, the last move, the chosen piece, a king in check; the letters and numbers stand in the corners.
	P.Box(BoardLeft-8,BoardTop-8,Side+16,Side+16,GXC::Hex(0x17100B));
	const int32 Shown1=Co.At;
	const WWChess::FMove Last1=Co.bOn?(Co.Before()?Co.Show.Last:!Co.Own.empty()?Co.Own.back():Shown1>0?Co.R.Steps[size_t(Shown1)-1].Move:WWChess::FMove()):!X.Next1.None()?X.Next1:T.Moves.empty()?WWChess::FMove():T.Moves.back();
	const int32 Struck=bShown&&B.Check()?B.KingAt(B.Turn):-1;
	for (int32 Sq=0;Sq<64;Sq++)
	{
		const FBox2D Its=CellAt(W,Sq,bBlack);
		const bool bDark=(((Sq&7)+(Sq>>3))&1)==0;
		P.Box(Its,bDark?Dark:Light);
		if (bShown&&((!Last1.None()&&(Sq==Last1.From()||Sq==Last1.To()))||Sq==X.Chosen)) P.Box(Its,Amber);
		if (Sq==Struck) P.Box(Its,GXC::Hex(0xD8321E,.62f));
		const FLinearColor& Ink1=bDark?Light:Dark;
		if (Its.Min.X<BoardLeft+1) P.Write(FString::FromInt((Sq>>3)+1),Its.Min.X+6,Its.Min.Y+14,17,Ink1,Bold);
		if (Its.Max.Y>Bottom-1) P.Write(FString(TEXT("abcdefgh")).Mid(Sq&7,1),Its.Max.X-6,Its.Max.Y-13,17,Ink1,Bold,2);
	}
	// Where the chosen piece may go: a dot, or a ring round what it takes.
	if (X.Free()&&X.Chosen>=0)
	{
		for (const auto M:B.Legal()) if (M.From()==X.Chosen&&(M.Becomes()==WWChess::Nothing||M.Becomes()==WWChess::Queen))
		{
			const FVector2D Mid=CellAt(W,M.To(),bBlack).GetCenter();
			if (B.Side(M.To())>=0||M.Kind()==WWChess::Passing) P.Pen.Ring(Mid,Cell1*.48,Cell1*.085,Gone);
			else P.Pen.Disc(Mid,Cell1*.155,Gone);
		}
		P.Pen.Flush();
		if (X.Carried>=0) if (const int32 Under=CellUnder(W,Mouse,bBlack);Under>=0) P.Rim(CellAt(W,Under,bBlack),4,FLinearColor(1,1,1,.75f));
	}
	// The men. One that has just moved slides there; one that is carried hangs on the pointer, over all the others.
	const float Slid=FMath::SmoothStep(0.f,1.f,X.SlideAge/.20f);
	auto Comes=[&](int32 Sq)->int32 // from where
	{
		if (Slid>=1||X.Slides.None()) return Sq;
		if (Sq==X.Slides.To()) return X.Slides.From();
		if (X.Slides.Kind()==WWChess::Castle) {const int32 A=X.Slides.From(),Z=X.Slides.To();if (Sq==(A+Z)/2) return Z>A?A+3:A-4;}
		return Sq;
	};
	for (int32 Pass=0;Pass<2;Pass++) for (int32 Sq=0;Sq<64;Sq++)
	{
		if (B.Side(Sq)<0||Sq==X.Carried||(!X.Pawn1.None()&&Sq==X.Pawn1.From())) continue;
		const int32 Was=Comes(Sq);
		if ((Was!=Sq)!=(Pass==1)) continue;
		const FVector2D Goes=CellAt(W,Sq,bBlack).GetCenter(),From=CellAt(W,Was,bBlack).GetCenter();
		Man(B.Piece(Sq),B.Side(Sq),From+(Goes-From)*Slid,Cell1*.96);
	}
	if (Co.bOn) ChessMarks(P);
	if (X.Carried>=0&&B.Side(X.Carried)>=0) Man(B.Piece(X.Carried),B.Side(X.Carried),Hand,Cell1*1.08);
	// A pawn has arrived: the four it may become stand over its square.
	if (!X.Pawn1.None())
	{
		P.Box(BoardLeft,BoardTop,Side,Side,FLinearColor(0,0,0,.45f));
		static const int32 Each[4]={WWChess::Queen,WWChess::Knight,WWChess::Rook,WWChess::Bishop};
		const FBox2D First1=CellAt(W,X.Pawn1.To(),bBlack);
		const double Way=First1.Min.Y>BoardTop+4*Cell1?-Cell1:Cell1; // they hang down from the upper edge, or stand on the lower one
		for (int32 I=0;I<4;I++)
		{
			const FBox2D Its(First1.Min+FVector2D(0,I*Way),First1.Max+FVector2D(0,I*Way));
			const bool bOver1=Its.IsInside(Mouse);
			P.Box(Its,bOver1?GXC::Hex(0xF3E6CC):GXC::Hex(0xCDB88F));
			Man(Each[I],B.Turn,Its.GetCenter(),Cell1*(bOver1?1.02:.92));
			X.Spots.Emplace(Its,Becomes+Each[I]);
			if (bOver1) On=Becomes+Each[I];
		}
	}

	if (Co.bOn) {ChessReview(H,P,Mouse,On);return;}

	// Over the board the robot, under it he: what each has taken, by how much he is ahead, the clock.
	const FString Levels[3]={GX("zəif","weak","zayıf"),GX("orta","medium","orta"),GX("güclü","strong","güçlü")};
	static const int32 Worth[6]={1,3,3,5,9,0},Whole[6]={8,2,2,2,1,1};
	int32 Has1[2][6]={},Sum[2]={0,0};
	for (int32 Sq=0;Sq<64;Sq++) if (const int32 S1=B.Side(Sq);S1>=0) {Has1[S1][B.Piece(Sq)]++;Sum[S1]+=Worth[B.Piece(Sq)];}
	const bool bHis=X.bOn&&T.Mine()&&X.Next1.None();
	for (int32 Who=0;Who<2;Who++) // 0 the robot, 1 he
	{
		const double Y=Who?Bottom+42:BoardTop-46;
		const int32 Colour=Who==(bBlack?1:0)?1:0,Other=1-Colour;
		P.Box(BoardLeft-8,Y-26,Side+16,52,GXC::Panel);
		double At=BoardLeft+10;
		At+=P.Write(Who?GX("Sən","You","Sen"):X.Rival(),At,Y,24,GXC::Text,Bold)+12;
		if (!Who&&X.bOn&&!X.bPair) At+=P.Write(FString::Printf(TEXT("%s, %d Elo"),*Levels[X.Level1],ChessElo(X.Level1)),At,Y+1,18,GXC::Muted)+12;
		if (X.bOn)
		{
			At=FMath::Max(At+6,BoardLeft+250.);
			for (int32 Kind=0;Kind<5;Kind++) for (int32 N=Has1[Other][Kind];N<Whole[Kind];N++) {Man(Kind,Other,FVector2D(At+11,Y),32);At+=N+1<Whole[Kind]?13:24;}
			if (const int32 More=Sum[Colour]-Sum[Other];More>0) P.Write(FString::Printf(TEXT("+%d"),More),At+4,Y+1,18,GXC::Muted,Bold);
			const bool bRuns=bGoing&&(Who!=0)==bHis;
			const FBox2D Its(FVector2D(BoardLeft+Side-118,Y-20),FVector2D(BoardLeft+Side+2,Y+20));
			P.Box(Its,bRuns?GXC::Copper:GXC::Soft);
			P.Write(Watch(X.Spent[Who?0:1]),Its.GetCenter().X,Y,23,bRuns?GXC::OnEmber:GXC::Muted,Bold,1);
		}
	}
	if (const FString Mutters=Home.SelfWords();!Mutters.IsEmpty()) ChessBubble(P,GX("Əli","Ali","Ali"),Mutters);
	if (X.bAsk||!X.bOn) return;

	// The panel: whose move it is, the moves, what else he can do.
	const double X0=W-PanelWide-40,Wide=PanelWide;
	auto Field=[](double A,double Y0,double Broad,double High){return FBox2D(FVector2D(A,Y0),FVector2D(A+Broad,Y0+High));};
	auto Button=[&](int32 Which,const FBox2D& Its,const FString& Said,bool bCan)
	{
		const bool bOver1=bCan&&Its.IsInside(Mouse);
		P.Box(Its,bOver1?GXC::Soft:GXC::Ink);P.Rim(Its,1,bOver1?GXC::Copper:GXC::Line);
		P.Squeeze(Said,Its.GetCenter().X,Its.GetCenter().Y,20,Its.GetSize().X-20,bCan?GXC::Text:GXC::Muted*FLinearColor(1,1,1,.5f),Bold,1);
		if (bCan) X.Spots.Emplace(Its,Which);
		if (bOver1) On=Which;
	};
	P.Box(Field(X0,BoardTop-72,Wide,Side+140),GXC::Panel);
	P.Write(X.bPair?GX("Dostla şahmat","Chess with a friend","Arkadaşla satranç"):GX("Robotla şahmat","Chess with the robot","Robotla satranç"),X0+24,BoardTop-34,27,GXC::Text,TEXT("Bold"));
	const FString Theirs=!X.bPair?FString():FString::Format(FGXParty::Get().Pair.bAway?*GX("{0} masadan qalxıb","{0} has got up from the table","{0} masadan kalktı"):*GX("{0} düşünür","{0} is thinking","{0} düşünüyor"),{X.Rival()});
	const FString Says=X.bOver||X.bGaveUp?GX("Oyun bitdi","The game is over","Oyun bitti"):Struck>=0?(bHis?GX("Şah, növbə səndədir","Check, it is your move","Şah, sıra sende"):GX("Şah","Check","Şah")):bHis?GX("Növbə səndədir","It is your move","Sıra sende"):X.bPair?Theirs:GX("Robot düşünür","The robot is thinking","Robot düşünüyor");
	P.Squeeze(Says,X0+24,BoardTop+2,20,Wide-48,Struck>=0?GXC::Red:bHis?GXC::Copper:GXC::Muted,Bold);
	P.Box(X0+24,BoardTop+26,Wide-48,1,GXC::Line);
	const double Foot=Bottom+68-232;
	const auto& Told=T.Game.Told;
	const int32 Rows=FMath::Max(1,FMath::FloorToInt32((Foot-BoardTop-44)/34)),Pairs=int32(Told.size()+1)/2,First=FMath::Max(0,Pairs-Rows);
	for (int32 I=First;I<Pairs;I++)
	{
		const double Y=BoardTop+52+(I-First)*34;
		if (I&1) P.Box(X0+12,Y-17,Wide-24,34,GXC::Hair);
		P.Write(FString::Printf(TEXT("%d."),I+1),X0+64,Y,18,GXC::Muted,nullptr,2);
		for (int32 J=0;J<2;J++) if (const size_t N=size_t(I*2+J);N<Told.size())
		{
			if (N+1==Told.size()) P.Box(X0+84+J*146,Y-15,128,30,GXC::Hot);
			P.Write(Text(Told[N]),X0+96+J*146,Y,20,GXC::Text,Bold);
		}
	}
	const double Half=(Wide-24*2-10)/2;
	const bool bBack=bGoing&&!X.bPair&&(!X.Next1.None()||(bHis&&int32(T.Moves.size())>=(T.bBlack?3:2)));
	Button(View,Field(X0+24,Foot,Wide-48,48),GX("3D masaya bax","Look at the table","3D masaya bak")+TEXT("   ")+WWKeySays("Page"),true);
	Button(TakeBack,Field(X0+24,Foot+58,Wide-48,48),GX("Gedişi geri götür","Take the move back","Hamleyi geri al")+TEXT("   ")+WWKeySays("Turn"),bBack);
	Button(Resign,Field(X0+24,Foot+116,Half,48),X.Sure>0?GX("Təslim olum","Yes, resign","Evet, pes et"):GX("Təslim ol","Resign","Pes et"),bGoing);
	Button(Anew,Field(X0+34+Half,Foot+116,Half,48),GX("Yeni oyun","New game","Yeni oyun"),!X.bPair||X.bOver);
	P.Write(X.bPair?GX("Esc ilə qalxırsan, oyun masada gözləyir","Esc gets you up, the game waits on the table","Esc ile kalkarsın, oyun masada bekler"):GX("Esc ilə qalxırsan, oyun yadda qalır","Esc gets you up, the game is kept","Esc ile kalkarsın, oyun saklanır"),X0+Wide/2,Foot+192,16,GXC::Muted,nullptr,1);
}

// ---- what is written over it
void FGXTables::ChessDraw(AWWHUD& H)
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
	const bool bGoing=X.bOn&&!X.bOver;

	if (X.Flat()) ChessFlat(H,Mouse,On);
	else Home.DrawSelf(H,W,K);
	if (X.Coach.bOn) {} // the analysis has a panel of its own
	else if (X.bAsk)
	{
		const bool bFriend=FGXCoop::Get().Two();
		const double X0=X.bFlat?W-560:70,Y0=220,Wide=520,High=bFriend?712:624;
		P.Box(Field(X0,Y0,Wide,High),GXC::Panel);P.Box(X0,Y0,4,High,GXC::Copper);
		P.Write(GX("Robotla şahmat","Chess with the robot","Robotla satranç"),X0+34,Y0+48,38,GXC::Text,TEXT("Bold"));
		P.Write(GX("Səviyyə","Level","Seviye"),X0+34,Y0+104,19,GXC::Muted,Bold);
		for (int32 I=0;I<3;I++)
		{
			const FBox2D B=Field(X0+34,Y0+126+I*70,Wide-68,60);
			Button(Weak+I,B,FString(),X.NextLevel==I,true);
			P.Write(Levels[I],B.Min.X+20,B.GetCenter().Y,24,GXC::Text,Bold);
			P.Write(FString::Printf(TEXT("%s %d Elo"),*GX("təxminən","about","yaklaşık"),ChessElo(I)),B.Min.X+150,B.GetCenter().Y,19,X.NextLevel==I?GXC::Copper:GXC::Muted);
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
		Button(LOld,Field(X0+34,Y0+544,Wide-68,50),GX("Köhnə oyunları analiz et","Analyse old games","Eski oyunları analiz et"),false,true);
		if (bFriend)
		{
			const auto Stage=FGXParty::Get().Pair.Stage;
			const bool bAsked=Stage==WWPair::FPair::EStage::Asked;
			Button(Versus,Field(X0+34,Y0+608,Wide-68,50),FString::Format(Stage==WWPair::FPair::EStage::Invited?*GX("{0} səni gözləyir, oyna","{0} is waiting for you, play","{0} seni bekliyor, oyna"):*GX("{0} ilə oyna","Play {0}","{0} ile oyna"),{FGXCoop::Get().Friend}),Stage==WWPair::FPair::EStage::Invited,!bAsked);
			if (bAsked) P.Squeeze(FString::Format(*GX("{0} çağırıldı, masaya oturması gözlənilir","{0} has been asked and is expected at the table","{0} çağrıldı, masaya oturması bekleniyor"),{FGXCoop::Get().Friend}),X0+Wide/2,Y0+684,17,Wide-68,GXC::Copper,nullptr,1);
		}
	}
	else if (X.bOn&&!X.bFlat)
	{
		// The game: who plays, whose move it is, how long each has thought, the last moves.
		const double X0=36,Y0=36,Wide=330,High=430;
		P.Box(Field(X0,Y0,Wide,High),GXC::Panel);P.Box(X0,Y0,4,High,GXC::Copper);
		P.Squeeze(X.Rival(),X0+24,Y0+34,24,X.bPair?200:80,GXC::Text,Bold);
		if (!X.bPair) P.Write(FString::Printf(TEXT("%s, %d Elo"),*Levels[X.Level1],ChessElo(X.Level1)),X0+110,Y0+35,17,GXC::Muted);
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
	}
	if (X.bOn&&!X.bAsk&&!X.Coach.bOn)
	{
		const double Mid=X.bFlat?BoardLeft+4*CellOf(W):W/2,Low=X.bFlat?-320:0; // over the middle of the flat board, or under the table
		if (X.bOver)
		{
			const auto End=T.Game.End();
			const bool bMate=End==WWChess::EEnd::Mate&&!X.bGaveUp,bWon=(bMate&&!T.Mine())||X.bYielded;
			const FString Head=X.bGaveUp?GX("Təslim oldun","You resigned","Pes ettin"):X.bYielded?FString::Format(*GX("{0} təslim oldu, sən uddun","{0} resigned, you win","{0} pes etti, kazandın"),{X.Rival()}):bMate&&!bWon&&X.bPair?FString::Format(*GX("Mat, {0} uddu","Checkmate, {0} wins","Mat, {0} kazandı"),{X.Rival()}):bWon?GX("Mat, sən uddun","Checkmate, you win","Mat, kazandın"):bMate?GX("Mat, robot uddu","Checkmate, the robot wins","Mat, robot kazandı"):GX("Heç-heçə","A draw","Beraberlik");
			FString Why=X.bGaveUp||X.bYielded||bMate?FString():End==WWChess::EEnd::Stalemate?GX("Gediş yoxdur, şah da yoxdur","No move is left and there is no check","Hamle kalmadı, şah da yok")
				:End==WWChess::EEnd::Threefold?GX("Eyni vəziyyət üç dəfə təkrarlandı","The same position came three times","Aynı konum üç kez tekrarlandı")
				:End==WWChess::EEnd::Fifty?GX("Əlli gedişdə nə fiqur alındı, nə piyada getdi","Fifty moves without a capture or a pawn move","Elli hamle boyunca taş alınmadı, piyon oynanmadı")
				:GX("Mat etməyə fiqur qalmadı","Too few pieces are left for a mate","Mat etmeye yetecek taş kalmadı");
			if (X.bHelped) Why+=(Why.IsEmpty()?FString():FString(TEXT(". ")))+GX("Gediş geri götürüldüyü üçün hesaba yazılmır","A move was taken back, so it is not counted","Hamle geri alındığı için sayılmaz");
			P.Box(Field(Mid-330,770+Low,660,190),X.bFlat?GXC::Ink:GXC::Panel);P.Box(Mid-330,770+Low,660,3,bWon?GXC::Green:GXC::Copper);
			P.Squeeze(Head,Mid,816+Low,36,620,GXC::Text,TEXT("Bold"),1);
			P.Squeeze(Why,Mid,856+Low,18,620,GXC::Muted,nullptr,1);
			Button(LStudy,Field(Mid-310,888+Low,200,50),GX("Analiz et","Analyse","Analiz et"),true,T.Game.Told.size()>1);
			Button(Anew,Field(Mid-100,888+Low,200,50),GX("Yeni oyun","New game","Yeni oyun"),false,true);
			Button(Leave,Field(Mid+110,888+Low,200,50),GX("Qalx","Get up","Kalk"),false,true);
		}
		else if (X.bFlat) {} // all else is in its own panel
		else if (!X.Pawn1.None())
		{
			P.Box(Field(Mid-330,860,660,130),GXC::Panel);
			P.Write(GX("Piyada nəyə çevrilsin","What does the pawn become","Piyon neye dönüşsün"),Mid,888,20,GXC::Muted,Bold,1);
			const FString Each[4]={GX("Vəzir","Queen","Vezir"),GX("Top","Rook","Kale"),GX("Fil","Bishop","Fil"),GX("At","Knight","At")};
			for (int32 I=0;I<4;I++) Button(Becomes+int32(WWChess::Queen)-I,Field(Mid-310+I*157,914,148,54),Each[I],I==0,true);
		}
		else
		{
			const double X0=36,Y0=36,Wide=330,High=430;
			const bool bHis=T.Mine()&&!T.Busy(),bCheck=T.Game.Now.Check()&&!T.Busy();
			const FString Says=bHis?(bCheck?GX("Şah. Növbə səndədir","Check. It is your move","Şah. Sıra sende"):GX("Növbə səndədir","It is your move","Sıra sende")):X.bPair?FString::Format(T.Mine()?*GX("{0} gedir","{0} moves","{0} oynuyor"):FGXParty::Get().Pair.bAway?*GX("{0} masadan qalxıb","{0} has got up from the table","{0} masadan kalktı"):*GX("{0} düşünür","{0} is thinking","{0} düşünüyor"),{X.Rival()}):T.Mine()?GX("Robot gedir","The robot moves","Robot oynuyor"):GX("Robot düşünür","The robot is thinking","Robot düşünüyor");
			P.Box(Field(Mid-190,30,380,46),GXC::Panel);
			P.Squeeze(Says,Mid,53,21,360,bCheck?GXC::Red:bHis?GXC::Text:GXC::Muted,Bold,1);
			const bool bBack=bHis&&!X.bPair&&int32(T.Moves.size())>=(T.bBlack?3:2);
			Button(TakeBack,Field(X0,Y0+High+12,Wide,44),GX("Gedişi geri götür","Take the move back","Hamleyi geri al"),false,bBack);
			Button(Resign,Field(X0,Y0+High+64,Wide/2-5,44),X.Sure>0?GX("Təslim olum","Yes, resign","Evet, pes et"):GX("Təslim ol","Resign","Pes et"),false,true);
			Button(Anew,Field(X0+Wide/2+5,Y0+High+64,Wide/2-5,44),GX("Yeni oyun","New game","Yeni oyun"),false,!X.bPair);
			Button(View,Field(X0,Y0+High+116,Wide,44),GX("2D lövhə","Flat board","2D tahta"),false,true);
		}
	}
	if (!X.bOver&&X.Pawn1.None()&&!X.Flat()) P.Hints(X.bAsk?GX("Esc  qalx","Esc  get up","Esc  kalk"):GX("Esc  qalx      R  gedişi geri götür","Esc  get up      R  take the move back","Esc  kalk      R  hamleyi geri al"),W/2,1030);
	if (On!=X.SpotOn&&On&&On<LJump) C->Sound(C->UiMove,.18f);
	X.SpotOn=On;
}
#undef GX

// The robot goes through a game with the player, as chess sites do: the bar that shows who stands better, marks on good and bad moves, the right move as an arrow,
// and a word on why. What it thinks is worked out in ChessCoach.cpp; here it is shown on the flat board of GenesisChess.cpp and spoken. It speaks nowhere else.
// Its voice are pieces joined together (/Game/Genesis/Coach, Tools/coach_voice.py): a sentence, the name of a piece, a square. They exist in Azerbaijani; what
// stands beside the board is in the language of the subtitles.
#include "GenesisChess.h"
#include "GenesisTables.h"
#include "GenesisPaint.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Async/Async.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sound/SoundBase.h"
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWLesson
{
	using WWChess::EGrade;
	FLinearColor Tint(EGrade G)
	{
		switch (G)
		{
		case EGrade::Book: return GXC::Hex(0xB08B62);
		case EGrade::Brilliant: return GXC::Hex(0x26C2A3);
		case EGrade::Great: return GXC::Hex(0x5B9BD5);
		case EGrade::Best: case EGrade::Fine: return GXC::Hex(0x81B64C);
		case EGrade::Good: return GXC::Hex(0x95B776);
		case EGrade::Slip: return GXC::Hex(0xF2C045);
		case EGrade::Missed: return GXC::Hex(0xE88A6A);
		case EGrade::Error: return GXC::Hex(0xE8903A);
		case EGrade::Blunder: return GXC::Hex(0xE0402F);
		default: return GXC::Hex(0x7C8A8E);
		}
	}
	// The sign of a grade in a disc. Drawn, not written, where the letters may lack it.
	void Badge(FGXPaint& P,EGrade G,const FVector2D& At,double R)
	{
		if (G==EGrade::None) return;
		const FLinearColor White=FLinearColor::White;
		P.Pen.Disc(At,R+1.5,GXC::Hex(0x17100B,.55f));P.Pen.Disc(At,R,Tint(G));
		const auto Line=[&](double X0,double Y0,double X1,double Y1){P.Pen.Line(At+FVector2D(X0,Y0)*R,At+FVector2D(X1,Y1)*R,R*.2,White,White);};
		const TCHAR* Sign=nullptr;
		switch (G)
		{
		case EGrade::Book: for (double Y:{-.38,0.,.38}) Line(-.45,Y,.45,Y);break;
		case EGrade::Forced: Line(-.5,0,.45,0);Line(.45,0,.1,-.35);Line(.45,0,.1,.35);break;
		case EGrade::Best: case EGrade::Fine: case EGrade::Good: Line(-.48,.02,-.12,.38);Line(-.12,.38,.5,-.36);break;
		case EGrade::Missed: Line(-.34,-.34,.34,.34);Line(-.34,.34,.34,-.34);break;
		case EGrade::Brilliant: Sign=TEXT("!!");break;
		case EGrade::Great: Sign=TEXT("!");break;
		case EGrade::Slip: Sign=TEXT("?!");break;
		case EGrade::Error: Sign=TEXT("?");break;
		case EGrade::Blunder: Sign=TEXT("??");break;
		default: break;
		}
		P.Pen.Flush();
		if (Sign) P.Write(Sign,At.X,At.Y,float(R*1.35),White,TEXT("Bold"),1);
	}
	FString Points(int32 Score) // for white: "+1.3", "-0.4"; "M5": a mate in five
	{
		if (FMath::Abs(Score)>29000) return (Score<0?FString(TEXT("-M")):FString(TEXT("M")))+FString::FromInt((30000-FMath::Abs(Score)+1)/2);
		return FString::Printf(TEXT("%s%d.%d"),Score<0?TEXT("-"):TEXT("+"),FMath::Abs(Score)/100,FMath::Abs(Score)/10%10);
	}
	bool Notable(const WWChess::FReview& R,int32 I,int32 Me)
	{
		const auto& S=R.Steps[size_t(I)];
		if (S.Grade==EGrade::Brilliant||S.Grade==EGrade::Great||(S.Book==-1&&I>0&&R.Steps[size_t(I)-1].Book!=-1)) return true;
		return S.Grade>=(S.Before.Turn==Me?EGrade::Slip:EGrade::Missed);
	}
	int32 NextWrong(const WWChess::FReview& R,int32 From,int32 Me) // the move, or -1
	{
		const int32 N=int32(R.Steps.size());
		for (int32 J=0;J<N;J++) {const int32 I=(FMath::Max(0,From)+J)%N;const auto& S=R.Steps[size_t(I)];if (S.Before.Turn==Me&&S.Grade>=EGrade::Slip&&!S.Best.None()) return I;}
		return -1;
	}
	// Its breath between two pieces: none inside a move, a short one after a colon.
	float Breath(const std::string& Id)
	{
		if (Id.size()==2&&(Id[0]=='p'||Id[0]=='x')) return .02f;
		return Id.compare(0,6,"better")==0||Id=="answers"||Id=="opening"?.1f:.28f;
	}
	void Look(FGXCoach& Co) // at what the player tries
	{
		Co.Drop();
		if (Co.Own.empty()) return;
		Co.Live=MakeShared<FGXChessWork,ESPMode::ThreadSafe>();
		if (!Co.Head) {Co.Head=std::make_shared<WWChess::FMind>(21);Co.Head->Elder=Master();}
		Co.Live->Head=Co.Head;Co.Live->R=Co.R;Co.Live->R.Steps.resize(size_t(Co.At));Co.Live->Own=Co.Own;
		AsyncTask(ENamedThreads::AnyBackgroundThreadNormalTask,[Its=Co.Live]
		{
			// His moves before the last one only have to be known; that one is judged.
			WWChess::FStudy Rough;
			for (size_t I=0;I<Its->Own.size();I++) if (!WWChess::Try(Its->R,Its->Own[I],*Its->Head,I+1<Its->Own.size()?20000:1000000,&Its->bStop,I+1<Its->Own.size()?Rough:Its->Found)) return;
			Its->bDone=true;
		});
	}
	void Speak(FGXCoach& Co,const WWChess::FSpeech& What)
	{
		Co.Quiet();
		Co.Says=What;
		Co.bSpeaks=!What.empty();Co.Rest1=.25f;
	}
	void Folder(FString& Out) {Out=FPaths::ProjectSavedDir()/TEXT("Chess");}
}

// ---- a game is taken up
void FGXTables::ChessStudy(const FString& File)
{
	auto& X=*Chess;
	auto& Co=X.Coach;
	WWChess::FReview R;
	if (File.IsEmpty())
	{
		WWChess::Take(X.Table.Game,R);
		const auto End=X.Table.Game.End();
		const bool bBlack=X.Table.bBlack,bBeaten=X.bGaveUp||(End==WWChess::EEnd::Mate&&X.Table.Mine());
		(bBlack?R.White:R.Black)=X.bPair?std::string(TCHAR_TO_UTF8(*X.Rival())):std::string("Robot");(bBlack?R.Black:R.White)="Player";
		R.Result=bBeaten?(bBlack?"1-0":"0-1"):End==WWChess::EEnd::Mate||X.bYielded?(bBlack?"0-1":"1-0"):"1/2-1/2";
	}
	else
	{
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToArray(Bytes,*File)||Bytes.IsEmpty()||!WWChess::ReadPgn(std::string(reinterpret_cast<const char*>(Bytes.GetData()),size_t(Bytes.Num())),R)) {C->Sound(C->UiBack,.4f);return;}
	}
	if (R.Steps.empty()) return;
	Co.Close();X.LetGo();X.SlideAge=9;
	Co.Me=R.White.compare(0,5,"Robot")==0||R.Black=="Player"?1:0;
	Co.bRobot=R.White.compare(0,5,"Robot")==0||R.Black.compare(0,5,"Robot")==0;
	Co.R=R;Co.File=File;Co.At=0;Co.Bar=50;Co.Says.clear();Co.Stage=0;Co.bOn=true;
	Co.Work=MakeShared<FGXChessWork,ESPMode::ThreadSafe>();
	Co.Work->R=R;
	AsyncTask(ENamedThreads::AnyBackgroundThreadNormalTask,[Its=Co.Work]{Its->bDone=WWChess::Review(Its->R,1000000,&Its->bStop,&Its->Seen1,WWLesson::Crew(),WWLesson::Master(),&WWLesson::Calm);});
	C->Sound(C->UiSelect,.5f);
}
void FGXTables::ChessOld()
{
	auto& Co=Chess->Coach;
	Co.Close();
	Co.bOn=Co.bList=true;Co.Page=0;Co.Old.Reset();Co.R=WWChess::FReview();Co.At=0;Co.Me=0;Co.Bar=50;Co.Says.clear();
	FString Where;
	WWLesson::Folder(Where);
	TArray<FString> Names1;
	IFileManager::Get().FindFiles(Names1,*(Where/TEXT("*.pgn")),true,false);
	TArray<TPair<FDateTime,FString>> Files;
	for (const FString& N:Names1) Files.Emplace(IFileManager::Get().GetTimeStamp(*(Where/N)),Where/N);
	Files.Sort([](const TPair<FDateTime,FString>& A,const TPair<FDateTime,FString>& B){return A.Key>B.Key;});
	if (Files.Num()>200) Files.SetNum(200);
	const FTimespan Zone=FDateTime::Now()-FDateTime::UtcNow(); // files are stamped with the time of Greenwich
	for (const auto& F:Files)
	{
		TArray<uint8> Bytes;
		WWChess::FReview R;
		if (!FFileHelper::LoadFileToArray(Bytes,*F.Value)||Bytes.IsEmpty()||!WWChess::ReadPgn(std::string(reinterpret_cast<const char*>(Bytes.GetData()),size_t(Bytes.Num())),R)) continue;
		auto& Its=Co.Old.AddDefaulted_GetRef();
		const bool bRobot1=R.White.compare(0,5,"Robot")==0;
		Its.File=F.Value;Its.Moves=int32(R.Steps.size()+1)/2;Its.Result=WWTable::Text(R.Result);
		Its.Day=(F.Key+Zone).ToString(TEXT("%d.%m.%Y  %H:%M"));
		Its.Who=bRobot1||R.Black.compare(0,5,"Robot")==0?(bRobot1?GX("Robotla, qara ilə","With the robot, as black","Robotla, siyahla"):GX("Robotla, ağ ilə","With the robot, as white","Robotla, beyazla")):WWTable::Text(R.White)+TEXT("  ")+WWTable::Text(R.Black);
	}
	C->Sound(C->UiSelect,.4f);
}

// ---- to and fro in it
void FGXTables::ChessGo(int32 Ply,bool bTold)
{
	auto& X=*Chess;
	auto& Co=X.Coach;
	const int32 Was=Co.At,N=int32(Co.R.Steps.size());
	const bool bOwn=!Co.Own.empty();
	Co.Quiet();Co.Drop();Co.Own.clear();Co.bFind=false;Co.Told1=0;X.LetGo();
	Co.At=FMath::Clamp(Ply,0,N);
	X.SlideAge=9;
	if (Co.At==Was+1&&!bOwn)
	{
		const auto& S1=Co.R.Steps[size_t(Was)];
		const bool bTakes=S1.Before.Side(S1.Move.To())>=0||S1.Move.Kind()==WWChess::Passing;
		X.Slides=S1.Move;X.SlideAge=0;
		Home.Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,X.Eye.IsValid()?X.Eye->GetActorLocation()+X.Eye->GetActorForwardVector()*60:C->GetActorLocation(),bTakes?.6f:.45f,bTakes?.86f:1.05f,false);
	}
	Co.Says.clear();
	if (bTold&&Co.R.bDone) WWLesson::Speak(Co,Co.At>0?WWChess::Speech(Co.R,Co.At-1,Co.Me,Co.bRobot):WWChess::Greeting(Co.R,Co.Me));
}
void FGXTables::ChessTry(WWChess::FMove M,bool bSlides)
{
	auto& X=*Chess;
	auto& Co=X.Coach;
	const auto B=Co.Board();
	const bool bTakes=B.Side(M.To())>=0||M.Kind()==WWChess::Passing;
	Co.Quiet();Co.bTour=false;
	Co.Own.push_back(M);
	Co.bTried=false;
	if (!Co.bFind) Co.Says.clear();
	X.Slides=M;X.SlideAge=bSlides?0:9;
	Home.Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,X.Eye.IsValid()?X.Eye->GetActorLocation()+X.Eye->GetActorForwardVector()*60:C->GetActorLocation(),bTakes?.6f:.45f,bTakes?.86f:1.05f,false);
	WWLesson::Look(Co);
}
bool FGXTables::ChessAsk(int32 Which)
{
	using namespace WWTable;
	auto& X=*Chess;
	auto& Co=X.Coach;
	const int32 N=int32(Co.R.Steps.size());
	if (Which==LStudy) {ChessStudy(FString());return true;}
	if (Which==LOld) {ChessOld();return true;}
	if (!Co.bOn) return false;
	if (Which>Becomes&&Which<Becomes+int32(WWChess::King)) return false; // what the pawn becomes is asked here as in a game
	if (Which==LClose) {Co.Close();X.LetGo();X.SlideAge=9;C->Sound(C->UiBack,.35f);}
	else if (Which>=LJump) {Co.bTour=false;ChessGo(Which-LJump,true);}
	else if (Which>=LRow) {if (Co.Old.IsValidIndex(Which-LRow)) {const FString File=Co.Old[Which-LRow].File;ChessStudy(File);}}
	else if (Which==LNewer) Co.Page=FMath::Max(0,Co.Page-1);
	else if (Which==LOlder) Co.Page++;
	else if (Which==LFirst) {Co.bTour=false;ChessGo(0,true);}
	else if (Which==LEnd) {Co.bTour=false;ChessGo(N,true);}
	else if (Which==LBack)
	{
		Co.bTour=false;
		if (Co.Own.empty()) ChessGo(Co.At-1,true);
		else
		{
			Co.Quiet();Co.Own.pop_back();Co.Says.clear();X.LetGo();X.SlideAge=9;
			if (Co.Own.empty()) ChessGo(Co.At,true);else WWLesson::Look(Co);
		}
	}
	else if (Which==LOn) {Co.bTour=false;if (Co.Own.empty()&&Co.At<N) ChessGo(Co.At+1,true);}
	else if (Which==LTurn) {Co.Me=1-Co.Me;X.LetGo();X.SlideAge=9;C->Sound(C->UiMove,.3f);}
	else if (Which==LMute)
	{
		Co.bVoice=!Co.bVoice;
		if (!Co.bVoice) {if (auto* A=Co.Sound1.Get()) A->FadeOut(.08f,0);Co.Sound1.Reset();}
		C->Sound(C->UiMove,.35f);ChessKeep();
	}
	else if (!Co.R.bDone) return true;
	else if (Which==LWrong)
	{
		Co.bTour=false;
		if (const int32 I=WWLesson::NextWrong(Co.R,Co.At,Co.Me);I>=0) ChessGo(I+1,true);
	}
	else if (Which==LFind)
	{
		Co.bTour=false;
		const auto* Now=Co.At>0?&Co.R.Steps[size_t(Co.At)-1]:nullptr;
		const int32 I=Now&&Now->Before.Turn==Co.Me&&Now->Grade>=WWChess::EGrade::Good&&!(Now->Best==Now->Move)&&!Now->Best.None()?Co.At-1:WWLesson::NextWrong(Co.R,Co.At,Co.Me);
		if (I<0) return true;
		ChessGo(I,false);
		Co.bFind=true;
		WWLesson::Speak(Co,{"try"});
	}
	else if (Which==LRound)
	{
		if (Co.bTour) {Co.bTour=false;Co.Quiet();}
		else
		{
			Co.bTour=true;X.LetGo();
			if (Co.At>=N||!Co.Own.empty()) ChessGo(Co.At>=N?0:Co.At,false);
			Co.Stage=Co.At?1:0;Co.Rest1=.1f;Co.bSpeaks=false;
			if (!Co.At) WWLesson::Speak(Co,WWChess::Greeting(Co.R,Co.Me));
		}
	}
	return true;
}

// ---- time goes by
void FGXTables::ChessTeach(float Dt)
{
	using namespace WWTable;
	auto& X=*Chess;
	auto& Co=X.Coach;
	if (Co.Work&&Co.Work->bDone)
	{
		Co.R=Co.Work->R;Co.Work.Reset();
		Co.bTour=true;Co.Stage=0;Co.At=0;
		WWLesson::Speak(Co,WWChess::Greeting(Co.R,Co.Me));
	}
	if (const auto* PC=Cast<APlayerController>(C->GetController()))
	{
		if (Co.bList)
		{
			if (PC->WasInputKeyJustPressed(EKeys::MouseScrollUp)||PC->WasInputKeyJustPressed(EKeys::PageUp)) ChessAsk(LNewer);
			if (PC->WasInputKeyJustPressed(EKeys::MouseScrollDown)||PC->WasInputKeyJustPressed(EKeys::PageDown)) ChessAsk(LOlder);
		}
		else if (PC->WasInputKeyJustPressed(EKeys::Left)||PC->WasInputKeyJustPressed(EKeys::MouseScrollUp)) ChessAsk(LBack);
		else if (PC->WasInputKeyJustPressed(EKeys::Right)||PC->WasInputKeyJustPressed(EKeys::MouseScrollDown)) ChessAsk(LOn);
		else if (PC->WasInputKeyJustPressed(EKeys::Home)) ChessAsk(LFirst);
		else if (PC->WasInputKeyJustPressed(EKeys::End)) ChessAsk(LEnd);
	}
	if (Co.Live&&Co.Live->bDone)
	{
		Co.Sees=Co.Live->Found;Co.bSees=true;Co.Tried=Co.Live->R;Co.bTried=true;Co.Live.Reset();
		if (Co.bFind&&!Co.Own.empty()&&Co.At<int32(Co.R.Steps.size()))
		{
			const auto& S1=Co.R.Steps[size_t(Co.At)];
			const double White=Co.At?Co.R.Steps[size_t(Co.At)-1].Win:Co.R.First,Was=S1.Before.Turn?100-White:White,Is=100-WWChess::Chances(Co.Sees.Score);
			if (Co.Own[0]==S1.Best||Was-Is<3)
			{
				Co.bFind=false;Co.Told1=1;
				WWChess::FSpeech What{"found"};
				// What it is good for, and the plan: as it would be told of a good move, without the praise.
				if (Co.Tried.Steps.back().Grade>=WWChess::EGrade::Good) {if (Co.Own[0]==S1.Best&&!S1.For.empty()) What.push_back(S1.For);}
				else for (const std::string& Id:WWChess::Speech(Co.Tried,int32(Co.Tried.Steps.size())-1,S1.Before.Turn,false)) if (Id.compare(0,4,"best")!=0&&Id.compare(0,4,"fine")!=0) What.push_back(Id);
				WWLesson::Speak(Co,What);
			}
			else
			{
				Co.Told1=2;Co.Own.clear();Co.Drop();X.LetGo();X.SlideAge=9;
				WWLesson::Speak(Co,{"notyet"});
			}
		}
		else if (!Co.Own.empty())
		{
			// Whatever he tries, for either side, it says what it thinks of it and what the answer is.
			const auto& S1=Co.Tried.Steps.back();
			auto What=WWChess::Speech(Co.Tried,int32(Co.Tried.Steps.size())-1,S1.Before.Turn,false);
			if (S1.Grade<WWChess::EGrade::Good&&!Co.Sees.Best.None()) {What.push_back("answers");WWChess::Say(What,Co.Board(),Co.Sees.Best);}
			WWLesson::Speak(Co,What);
		}
	}
	// The bar glides to where it should be.
	const int32 Shown=Co.At;
	double Wants=!Co.R.bDone?50:Shown>0?Co.R.Steps[size_t(Shown)-1].Win:Co.R.First;
	if (!Co.Own.empty()) {const auto B=Co.Board();Wants=Co.bSees?(B.Turn?100-WWChess::Chances(Co.Sees.Score):WWChess::Chances(Co.Sees.Score)):Co.Bar;}
	Co.Bar=FMath::FInterpTo(Co.Bar,float(Wants),Dt,6.f);

	// It speaks, one piece after the other; in the round it goes on by itself when it has said what there is to say.
	if (!Co.bSpeaks&&!Co.bTour) return;
	if (X.Chosen>=0||!X.Pawn1.None()) return; // he holds a piece: the board stays as it is until he has put it down
	if ((Co.Rest1-=Dt)>0) return;
	if (Co.bSpeaks&&Co.Clip<int32(Co.Says.size()))
	{
		const std::string Id=Co.Says[size_t(Co.Clip++)];
		if (Id[0]=='#') // the board goes along with it
		{
			Co.Show=WWChess::Scene(Co.Of(),Co.OfMove(),Id);
			X.LetGo();X.Slides=Co.Show.Last;X.SlideAge=Co.Show.Last.None()?9:0;
			if (!Co.Show.Last.None()) Home.Clatter(TEXT("chess_put"),4,TEXT("impact_wood_medium"),5,X.Eye.IsValid()?X.Eye->GetActorLocation()+X.Eye->GetActorForwardVector()*60:C->GetActorLocation(),.35f,1.05f,false);
			Co.Rest1=Co.Show.Last.None()?.05f:.12f;
			return;
		}
		auto* Wave=Home.Spoken(TEXT("Coach"),Text(Id));
		float Long=0;
		if (Wave&&Co.bVoice&&WWTalk>0) {Co.Sound1=UGameplayStatics::SpawnSound2D(C,Wave,WWTalk,1,0,nullptr,false,true);Long=Wave->GetDuration();}
		else Long=.3f+.055f*Text(WWChess::Words({Id},0)).Len(); // time to read it
		const bool bGoesOn=Co.Clip+1<int32(Co.Says.size())&&Co.Says[size_t(Co.Clip)][0]=='#'&&Co.Says[size_t(Co.Clip)]!="#."; // the next move of a line
		Co.Rest1=Long+(bGoesOn?.16f:WWLesson::Breath(Id));
		return;
	}
	if (Co.bSpeaks) {Co.bSpeaks=false;Co.Show=WWChess::FScene();Co.Sound1.Reset();if (Co.bTour) Co.Rest1=.5f;return;}
	const int32 N=int32(Co.R.Steps.size());
	if (Co.Stage==0) Co.Stage=1;
	if (Co.Stage==1&&Co.At<N)
	{
		const bool bWord=WWLesson::Notable(Co.R,Co.At,Co.Me);
		ChessGo(Co.At+1,bWord);
		if (bWord&&Co.bSpeaks) Co.Rest1=.55f; // the piece arrives first
		else Co.Rest1=.65f;
	}
	else if (Co.Stage==1) {Co.Stage=2;WWLesson::Speak(Co,WWChess::Farewell(Co.R,Co.Me));}
	else Co.bTour=false;
}

// ---- how it looks
void FGXTables::ChessMarks(FGXPaint& P)
{
	using namespace WWTable;
	const auto& X=*Chess;
	const auto& Co=X.Coach;
	const double Cell1=CellOf(P.W),Side=8*Cell1;
	const bool bBlack=Co.Me==1;
	if (Co.bList) return;
	auto Points1=[&](WWChess::FMove M,const FLinearColor& V)
	{
		if (M.None()) return;
		const FVector2D A=CellAt(P.W,M.From(),bBlack).GetCenter(),B=CellAt(P.W,M.To(),bBlack).GetCenter(),Way=(B-A).GetSafeNormal(),Aside(-Way.Y,Way.X);
		const double Head=Cell1*.36;
		const FVector2D Neck=B-Way*Head;
		P.Pen.Line(A+Way*Cell1*.3,Neck,Cell1*.17,V,V);
		P.Pen.Tri(Neck+Aside*Head*.62,B+Way*Cell1*.06,Neck-Aside*Head*.62,V,V,V);
	};
	const FLinearColor Good1=GXC::Hex(0x7FB52E,.86f),Bad=GXC::Hex(0xD8402E,.80f),Own1=GXC::Hex(0x4C93D0,.82f);
	const bool bBefore=Co.Before();
	if (Co.R.bDone&&!Co.bFind&&!bBefore)
	{
		if (!Co.Own.empty()) {if (Co.bSees) Points1(Co.Sees.Best,Own1);}
		else if (Co.At>0)
		{
			const auto& S1=Co.R.Steps[size_t(Co.At)-1];
			if (S1.Grade>=WWChess::EGrade::Slip&&!bBefore&&!S1.After.empty()) Points1(S1.After.front(),Bad);
			if (S1.Grade>=WWChess::EGrade::Good&&!(S1.Best==S1.Move)) Points1(S1.Best,Good1);
		}
		P.Pen.Flush();
		if (Co.Own.empty()&&Co.At>0&&!bBefore)
		{
			const auto& S1=Co.R.Steps[size_t(Co.At)-1];
			const FBox2D Its=CellAt(P.W,S1.Move.To(),bBlack);
			const double R=Cell1*.19;
			WWLesson::Badge(P,S1.Grade,FVector2D(FMath::Min(Its.Max.X-R*.45,BoardLeft+Side-R),FMath::Max(Its.Min.Y+R*.45,BoardTop+R)),R);
		}
	}
	// The bar: white's share of the chances, from white's side of the board.
	const FBox2D Bar(FVector2D(12,BoardTop-8),FVector2D(42,BoardTop+Side+8));
	const double High=Bar.GetSize().Y,White=High*Co.Bar/100;
	P.Box(Bar,GXC::Hex(0x2B2622));
	P.Box(Bar.Min.X,bBlack?Bar.Min.Y:Bar.Max.Y-White,Bar.GetSize().X,White,GXC::Hex(0xEDE6D8));
	P.Box(Bar.Min.X,Bar.GetCenter().Y-1,Bar.GetSize().X,2,GXC::Hex(0xB5502A,.9f));
	const auto B=Co.Board();
	const int32 Shown=Co.At;
	if (Co.R.bDone&&(Co.Own.empty()?Shown>0:Co.bSees))
	{
		const int32 Score=!Co.Own.empty()?(B.Turn?-Co.Sees.Score:Co.Sees.Score):Co.R.Steps[size_t(Shown)-1].Score;
		const bool bWhite=Score>=0;
		P.Squeeze(FMath::Abs(Score)>29999?FString(TEXT("#")):WWLesson::Points(FMath::Abs(Score)).Replace(TEXT("+"),TEXT("")),Bar.GetCenter().X,bWhite!=bBlack?Bar.Max.Y-14:Bar.Min.Y+14,16,28,bWhite?GXC::Hex(0x2B2622):GXC::Hex(0xEDE6D8),TEXT("Bold"),1);
	}
}
// What is said stands beside the board, in the gap where the robot is seen. A narrow screen has none: there it lies over the end of the list of moves.
void FGXTables::ChessBubble(FGXPaint& P,const FString& Who,const FString& Said)
{
	using namespace WWTable;
	const double Side=8*CellOf(P.W),From=BoardLeft+Side+28,To=P.W-PanelWide-40-20;
	const bool bGap=To-From>300;
	const double X0=bGap?From:P.W-PanelWide-40+12,Wide=bGap?To-From:PanelWide-24;
	const TArray<FString> Rows=P.Lines(Said,21,float(Wide-44));
	const double High=54+Rows.Num()*29,Y0=BoardTop+Side+(bGap?68:-182)-High;
	P.Box(X0,Y0,Wide,High,bGap?GXC::Panel:GXC::Hex(0x0B1114));P.Box(X0,Y0,4,High,GXC::Copper);
	P.Write(Who,X0+22,Y0+22,17,GXC::Copper,TEXT("SemiBold"));
	for (int32 I=0;I<Rows.Num();I++) P.Write(Rows[I],X0+22,Y0+52+I*29,21,GXC::Text);
}
void FGXTables::ChessReview(AWWHUD& H,FGXPaint& P,const FVector2D& Mouse,int32& On)
{
	using namespace WWTable;
	auto& X=*Chess;
	const auto& Co=X.Coach;
	const auto& R=Co.R;
	const TCHAR* const Bold=TEXT("SemiBold");
	const double Side=8*CellOf(P.W),Bottom=BoardTop+Side,X0=P.W-PanelWide-40,Wide=PanelWide,In=X0+24,Room=Wide-48;
	const int32 N=int32(R.Steps.size());
	auto Name=[this](WWChess::EGrade G)->FString
	{
		switch (G)
		{
		case WWChess::EGrade::Book: return GX("Nəzəriyyə","Book move","Teori");
		case WWChess::EGrade::Forced: return GX("Məcburi gediş","Forced","Zorunlu hamle");
		case WWChess::EGrade::Brilliant: return GX("Parlaq gediş","Brilliant","Muhteşem hamle");
		case WWChess::EGrade::Great: return GX("Əla gediş","Great move","Harika hamle");
		case WWChess::EGrade::Best: return GX("Ən yaxşı gediş","Best move","En iyi hamle");
		case WWChess::EGrade::Fine: return GX("Çox yaxşı","Excellent","Çok iyi");
		case WWChess::EGrade::Good: return GX("Yaxşı","Good","İyi");
		case WWChess::EGrade::Slip: return GX("Dəqiq deyil","Inaccuracy","İsabetsiz");
		case WWChess::EGrade::Missed: return GX("Fürsət qaçdı","Missed chance","Kaçan fırsat");
		case WWChess::EGrade::Error: return GX("Səhv","Mistake","Hata");
		case WWChess::EGrade::Blunder: return GX("Kobud səhv","Blunder","Ağır hata");
		default: return FString();
		}
	};
	auto Field=[](double A,double Y0,double Broad,double High){return FBox2D(FVector2D(A,Y0),FVector2D(A+Broad,Y0+High));};
	auto Button=[&](int32 Which,const FBox2D& Its,const FString& Said,bool bCan,bool bLit=false)
	{
		const bool bOver1=bCan&&Its.IsInside(Mouse);
		P.Box(Its,bLit?GXC::Hot:bOver1?GXC::Soft:GXC::Ink);P.Rim(Its,bLit?2:1,bLit||bOver1?GXC::Copper:GXC::Line);
		if (!Said.IsEmpty()) P.Squeeze(Said,Its.GetCenter().X,Its.GetCenter().Y,19,float(Its.GetSize().X-14),bCan?GXC::Text:GXC::Muted*FLinearColor(1,1,1,.5f),Bold,1);
		if (bCan) X.Spots.Emplace(Its,Which);
		if (bOver1) On=Which;
	};
	P.Box(Field(X0,BoardTop-72,Wide,Side+140),GXC::Panel);
	const double Foot=Bottom+68;

	if (Co.bList)
	{
		P.Write(GX("Köhnə oyunlar","Old games","Eski oyunlar"),In,BoardTop-34,27,GXC::Text,TEXT("Bold"));
		const int32 Fits=FMath::Max(1,FMath::FloorToInt32((Foot-BoardTop-150)/62)),Pages=FMath::Max(1,(Co.Old.Num()+Fits-1)/Fits),Leaf=FMath::Min(Co.Page,Pages-1);
		X.Coach.Page=Leaf;
		if (Co.Old.IsEmpty())
		{
			const TArray<FString> Rows=P.Lines(GX("Hələ heç bir oyun saxlanmayıb. Bitən hər oyun özü burada qalır.","No game is kept yet. Every game that ends stays here by itself.","Henüz saklanan oyun yok. Biten her oyun kendiliğinden burada kalır."),20,float(Room));
			for (int32 I=0;I<Rows.Num();I++) P.Write(Rows[I],In,BoardTop+20+I*28,20,GXC::Muted);
		}
		for (int32 I=0;I<Fits&&Leaf*Fits+I<Co.Old.Num();I++)
		{
			const auto& G=Co.Old[Leaf*Fits+I];
			const FBox2D Its=Field(X0+14,BoardTop+4+I*62,Wide-28,56);
			const bool bOver1=Its.IsInside(Mouse);
			P.Box(Its,bOver1?GXC::Soft:GXC::Hair);
			P.Squeeze(G.Who,Its.Min.X+14,Its.Min.Y+19,20,float(Its.GetSize().X-110),GXC::Text,Bold);
			P.Write(G.Day,Its.Min.X+14,Its.Min.Y+41,15,GXC::Muted);
			P.Write(G.Result,Its.Max.X-14,Its.Min.Y+19,19,GXC::Copper,Bold,2);
			P.Write(FString::Printf(TEXT("%d %s"),G.Moves,*GX("gediş","moves","hamle")),Its.Max.X-14,Its.Min.Y+41,15,GXC::Muted,nullptr,2);
			X.Spots.Emplace(Its,LRow+Leaf*Fits+I);
			if (bOver1) On=LRow+Leaf*Fits+I;
		}
		const double Y=Foot-124,Third=(Room-20)/3;
		if (Pages>1)
		{
			Button(LNewer,Field(In,Y,Third,44),GX("Yeni","Newer","Yeni"),Leaf>0);
			P.Write(FString::Printf(TEXT("%d / %d"),Leaf+1,Pages),In+Room/2,Y+22,18,GXC::Muted,nullptr,1);
			Button(LOlder,Field(In+Room-Third,Y,Third,44),GX("Köhnə","Older","Eski"),Leaf+1<Pages);
		}
		Button(LClose,Field(In,Foot-68,Room,48),GX("Bağla","Close","Kapat"),true);
		return;
	}

	// Who sat where, and how exactly each of them played.
	auto Who=[&](int32 Colour)->FString
	{
		const std::string& Its=Colour?R.Black:R.White;
		if (Its.compare(0,5,"Robot")==0) return GX("Robot","Robot","Robot");
		return Co.bRobot||Its=="Player"||Its.empty()?(Co.bRobot?GX("Sən","You","Sen"):Colour?GX("Qara","Black","Siyah"):GX("Ağ","White","Beyaz")):Text(Its);
	};
	P.Box(BoardLeft-8,BoardTop-72,Side+16,52,GXC::Panel);P.Box(BoardLeft-8,Bottom+16,Side+16,52,GXC::Panel);
	for (int32 Low=0;Low<2;Low++)
	{
		const int32 Colour=Low?Co.Me:1-Co.Me;
		const double Y=Low?Bottom+42:BoardTop-46;
		P.Pen.Disc(FVector2D(BoardLeft+16,Y),10,Colour?GXC::Hex(0x2B2622):GXC::Hex(0xEDE6D8));P.Pen.Ring(FVector2D(BoardLeft+16,Y),10,1.5,GXC::Muted);P.Pen.Flush();
		P.Squeeze(Who(Colour),BoardLeft+38,Y,23,float(Side*.45),GXC::Text,Bold);
		if (R.bDone) P.Write(FString::Printf(TEXT("%s %d.%d"),*GX("Dəqiqlik","Accuracy","İsabet"),FMath::FloorToInt32(R.Exact[Colour]),FMath::FloorToInt32(R.Exact[Colour]*10)%10),BoardLeft+Side-8,Y,20,GXC::Muted,Bold,2);
	}
	double Y=BoardTop-34;
	P.Write(GX("Oyunun analizi","Game analysis","Oyun analizi"),In,Y,27,GXC::Text,TEXT("Bold"));
	P.Write(Text(R.Result),X0+Wide-24,Y,21,GXC::Copper,Bold,2);
	Y=BoardTop+2;
	if (!R.bDone)
	{
		const double Part=Co.Work?double(Co.Work->Seen1.load())/(N+1):0;
		P.Write(GX("Robot hər gedişə baxır","The robot looks at every move","Robot her hamleye bakıyor"),In,Y,20,GXC::Muted);
		P.Box(In,Y+26,Room,10,GXC::Ink);P.Box(In,Y+26,Room*FMath::Clamp(Part,0.,1.),10,GXC::Copper);
		Button(LClose,Field(In,Foot-68,Room,48),GX("Bağla","Close","Kapat"),true);
		return;
	}
	{
		int32 Book=-1;
		for (int32 I=0;I<FMath::Max(1,Co.At)&&I<N;I++) if (R.Steps[size_t(I)].Book>=0) Book=R.Steps[size_t(I)].Book;
		if (Book>=0)
		{
			const auto& O=WWChess::Opening(Book);
			FString Named=UTF8_TO_TCHAR(O.Eco)+FString(TEXT("  "))+Home.Tr(UTF8_TO_TCHAR(O.Az),UTF8_TO_TCHAR(O.En),UTF8_TO_TCHAR(O.En));
			// The longest names do not fit the panel: they lose their last variation.
			for (int32 Cut=0;P.Long(Named,16)>Room&&(Named.FindLastChar(TEXT(','),Cut)||Named.FindLastChar(TEXT(' '),Cut));) Named=Named.Left(Cut);
			P.Squeeze(Named,In,Y,18,float(Room),GXC::Muted);
		}
	}
	// How many of each kind: the upper row is his, the lower one the other's.
	Y+=30;
	static const WWChess::EGrade Kinds1[7]={WWChess::EGrade::Brilliant,WWChess::EGrade::Great,WWChess::EGrade::Best,WWChess::EGrade::Slip,WWChess::EGrade::Missed,WWChess::EGrade::Error,WWChess::EGrade::Blunder};
	const double Names1=64,Step=(Room-Names1)/7;
	int32 Told=-1;
	P.Squeeze(Who(Co.Me),In,Y+34,16,float(Names1-8),GXC::Muted);P.Squeeze(Who(1-Co.Me),In,Y+58,16,float(Names1-8),GXC::Muted);
	for (int32 I=0;I<7;I++)
	{
		const double Mid=In+Names1+Step*(I+.5);
		WWLesson::Badge(P,Kinds1[I],FVector2D(Mid,Y+8),11);
		for (int32 Low=0;Low<2;Low++) if (const int32 Many=R.Counts[Low?1-Co.Me:Co.Me][int32(Kinds1[I])]) P.Write(FString::FromInt(Many),Mid,Y+34+Low*24,18,Low?GXC::Muted:GXC::Text,Bold,1);
		if (Field(Mid-Step/2,Y-6,Step,76).IsInside(Mouse)) Told=I;
	}
	// The chances through the game; a click goes there.
	Y+=80;
	const FBox2D Graph=Field(In,Y,Room,84);
	P.Box(Graph,GXC::Hex(0x2B2622));
	for (int32 I=0;I<N;I++)
	{
		const double A=I?R.Steps[size_t(I)-1].Win:R.First,B=R.Steps[size_t(I)].Win,Xa=Graph.Min.X+Room*I/N,Xb=Graph.Min.X+Room*(I+1)/N;
		const FLinearColor Pale=GXC::Hex(0xD9D2C4);
		P.Pen.Tri(FVector2D(Xa,Graph.Max.Y),FVector2D(Xa,Graph.Max.Y-84*A/100),FVector2D(Xb,Graph.Max.Y-84*B/100),Pale,Pale,Pale);
		P.Pen.Tri(FVector2D(Xa,Graph.Max.Y),FVector2D(Xb,Graph.Max.Y-84*B/100),FVector2D(Xb,Graph.Max.Y),Pale,Pale,Pale);
	}
	P.Pen.Flush();
	P.Box(Graph.Min.X,Graph.GetCenter().Y,Room,1,GXC::Hex(0xB5502A,.9f));
	for (int32 I=0;I<N;I++)
	{
		const auto& S1=R.Steps[size_t(I)];
		const FBox2D Its(FVector2D(Graph.Min.X+Room*I/N,Graph.Min.Y),FVector2D(Graph.Min.X+Room*(I+1)/N,Graph.Max.Y));
		if (S1.Grade>=WWChess::EGrade::Error||S1.Grade==WWChess::EGrade::Brilliant||S1.Grade==WWChess::EGrade::Great) P.Pen.Disc(FVector2D(Its.Max.X,FMath::Clamp(Graph.Max.Y-84*S1.Win/100,Graph.Min.Y+4,Graph.Max.Y-4)),4,WWLesson::Tint(S1.Grade));
		X.Spots.Emplace(Its,LJump+I+1);
		if (Its.IsInside(Mouse)) {On=LJump+I+1;P.Box(Its.Max.X-1,Graph.Min.Y,2,84,GXC::Hex(0xF0A93C,.6f));}
	}
	P.Pen.Flush();
	P.Box(Graph.Min.X+Room*Co.At/FMath::Max(1,N)-1,Graph.Min.Y,3,84,GXC::Copper);
	// The move that stands on the board.
	Y+=106;
	const auto* Now=Co.At>0?&R.Steps[size_t(Co.At)-1]:nullptr;
	if (Told>=0) P.Write(Name(Kinds1[Told]),In,Y,20,WWLesson::Tint(Kinds1[Told]),Bold);
	else if (!Co.Own.empty())
	{
		P.Write(GX("Sənin variantın","Your own line","Senin varyantın"),In,Y,20,GXC::Hex(0x6FB0E6),Bold);
		const auto B=Co.Board();
		if (Co.bSees) P.Write(WWLesson::Points(B.Turn?-Co.Sees.Score:Co.Sees.Score),X0+Wide-24,Y,20,GXC::Text,Bold,2);
	}
	else if (Co.bFind) P.Write(GX("Daha yaxşı gedişi tap","Find the better move","Daha iyi hamleyi bul"),In,Y,20,GXC::Copper,Bold);
	else if (Now)
	{
		WWLesson::Badge(P,Now->Grade,FVector2D(In+11,Y),11);
		const double At=In+30+P.Write(Text(Now->Told),In+30,Y,20,GXC::Text,Bold)+10;
		P.Write(Name(Now->Grade),At,Y,18,WWLesson::Tint(Now->Grade));
		if (FMath::Abs(Now->Score)<=29999) P.Write(WWLesson::Points(Now->Score),X0+Wide-24,Y,20,GXC::Text,Bold,2);
	}
	Y+=20;
	P.Box(In,Y,Room,1,GXC::Line);
	// The moves.
	const double Keys=Foot-240,Top=Y+8;
	const int32 Pairs=(N+1)/2,Rows=FMath::Max(1,FMath::FloorToInt32((Keys-6-Top)/32)),First=FMath::Clamp(FMath::Max(0,Co.At-1)/2-Rows/2,0,FMath::Max(0,Pairs-Rows));
	const int32 Skip=R.Start.Turn; // it may begin with black's move
	for (int32 I=First;I<Pairs+Skip&&I<First+Rows;I++)
	{
		const double Yr=Top+16+(I-First)*32;
		if (I&1) P.Box(X0+12,Yr-16,Wide-24,32,GXC::Hair);
		P.Write(FString::Printf(TEXT("%d."),I+1),X0+62,Yr,17,GXC::Muted,nullptr,2);
		for (int32 J=0;J<2;J++) if (const int32 M=I*2+J-Skip;M>=0&&M<N)
		{
			const auto& S1=R.Steps[size_t(M)];
			const FBox2D Its=Field(X0+74+J*156,Yr-15,150,30);
			const bool bOver1=Its.IsInside(Mouse),bSay=S1.Grade>=WWChess::EGrade::Slip||S1.Grade==WWChess::EGrade::Great||S1.Grade==WWChess::EGrade::Brilliant;
			if (M+1==Co.At||bOver1) P.Box(Its,M+1==Co.At?GXC::Hot:GXC::Soft);
			P.Write(Text(S1.Told),Its.Min.X+12,Yr,19,bSay?WWLesson::Tint(S1.Grade):GXC::Text,Bold);
			if (bSay) WWLesson::Badge(P,S1.Grade,FVector2D(Its.Max.X-16,Yr),9);
			X.Spots.Emplace(Its,LJump+M+1);
			if (bOver1) On=LJump+M+1;
		}
	}
	// What he can do.
	const double Quarter=(Room-30)/4,Half=(Room-10)/2;
	const bool bLine=!Co.Own.empty(),bWrong=WWLesson::NextWrong(R,0,Co.Me)>=0;
	Button(LFirst,Field(In,Keys,Quarter,44),FString(),Co.At>0||bLine);
	Button(LBack,Field(In+Quarter+10,Keys,Quarter,44),FString(),Co.At>0||bLine);
	Button(LOn,Field(In+(Quarter+10)*2,Keys,Quarter,44),FString(),Co.At<N&&!bLine);
	Button(LEnd,Field(In+(Quarter+10)*3,Keys,Quarter,44),FString(),Co.At<N||bLine);
	for (int32 I=0;I<4;I++)
	{
		const FVector2D Mid(In+(Quarter+10)*I+Quarter/2,Keys+22);
		const bool bEnd=I==0||I==3;
		P.Arrow(Mid,I<2?2:0,9,GXC::Text);
		if (bEnd) P.Box(Mid.X+(I?8:-10),Mid.Y-9,2,18,GXC::Text);
	}
	Button(LRound,Field(In,Keys+52,Room,46),Co.bTour?GX("Dayandır","Stop","Durdur"):GX("Robot izah etsin","Let the robot explain","Robot anlatsın"),true,!Co.bTour);
	Button(LWrong,Field(In,Keys+106,Half,44),GX("Sonrakı səhv","Next mistake","Sonraki hata"),bWrong);
	Button(LFind,Field(In+Half+10,Keys+106,Half,44),GX("Özüm tapım","Let me find it","Ben bulayım"),bWrong,Co.bFind);
	const double Third=(Room-20)/3;
	Button(LMute,Field(In,Keys+158,Third,44),Co.bVoice?GX("Səsi bağla","Mute","Sesi kapat"):GX("Səsi aç","Unmute","Sesi aç"),true);
	Button(LOld,Field(In+Third+10,Keys+158,Third,44),GX("Köhnə oyunlar","Old games","Eski oyunlar"),true);
	Button(LClose,Field(In+(Third+10)*2,Keys+158,Third,44),GX("Bağla","Close","Kapat"),true);

	if (!Co.Says.empty())
	{
		// While it speaks, what belongs together: the mistake with its answer, then the better line with its plan. Afterwards all of it.
		int32 From=0,To=int32(Co.Says.size());
		if (Co.bSpeaks) for (int32 I=0;I<int32(Co.Says.size());I++) if (Co.Says[size_t(I)]=="#b0"||Co.Says[size_t(I)]=="#.") {if (I<Co.Clip) From=I;else {To=I;break;}}
		if (From>=To-1&&From>0) From=0;
		const WWChess::FSpeech Now1(Co.Says.begin()+From,Co.Says.begin()+To);
		const FString Az=Text(WWChess::Words(Now1,0)),En=Text(WWChess::Words(Now1,1)),Tu=Text(WWChess::Words(Now1,2));
		ChessBubble(P,GX("Robot","Robot","Robot"),UGenesisSession::Written(*Az,*En,*Tu));
	}
}
#if !UE_BUILD_SHIPPING
USceneComponent* FGXTables::ChessForWalk(int32 House)
{
	const auto* T=Chess?Chess->Of(House):nullptr;
	if (!T) return nullptr;
	// Paul Morphy's game in the Paris opera, 1858, as if the robot had been he: the other side makes the mistakes.
	FString Where;
	WWLesson::Folder(Where);
	FFileHelper::SaveStringToFile(TEXT("[White \"Robot\"]\n[Black \"Player\"]\n[Result \"1-0\"]\n\n1. e4 e5 2. Nf3 d6 3. d4 Bg4 4. dxe5 Bxf3 5. Qxf3 dxe5 6. Bc4 Nf6 7. Qb3 Qe7 8. Nc3 c6 9. Bg5 b5 10. Nxb5 cxb5 11. Bxb5+ Nbd7 12. O-O-O Rd8 13. Rxd7 Rxd7 14. Rd1 Qe6 15. Bxd7+ Nxd7 16. Qb8+ Nxb8 17. Rd8# 1-0\n"),*(Where/TEXT("walk.pgn")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	return T->Root.Get();
}
#endif
#undef GX

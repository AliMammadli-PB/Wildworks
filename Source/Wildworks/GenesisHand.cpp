// dev: -gxhand plays the game from a file, for a test by hand on a computer that somebody else is working at: with -RenderOffscreen there is no window,
// the real keyboard and mouse are not touched, and between two orders the game stands still. It reads orders, one to a line, from Saved/Hand/in.txt
// as they are added to the end of it, presses the same keys a player would, and writes what came of each to Saved/Hand/out.txt. Not in the Shipping build.
//   tap E [3]         press and let go (so many times)        hold W 2.5    hold down so many seconds      down LeftShift / up LeftShift
//   face 90 -5        turn the mouse until the view looks there (yaw, pitch)      turn 30 0     the same, from where it looks now
//   go 12.5 -40 [30]  walk there with W (metres), at most so many seconds; stops where it no longer gets on
//   at 960 540        lay the pointer there, in a picture 1080 high                click 960 540 [RMB]       drag 400 300 700 300 [0.5]
//   world / title     wait until the loading picture is gone and he stands in the world, or on the title
//   var sg.ShadowQuality 1      set a console variable
//   match 900         wait until the match of dominoes he sits at has been won, at most so many seconds (with -gxdominoplays)
//   wheel -1          wait 5          shot name  (Saved/Hand/name.png)             say (where he stands)     quit
// -gxhandfile=<file> takes all the orders from that file instead and plays them in one go, the way a person would: the game never stands still between them,
// so its frames can be read in the diary (Tools/walks has such files). A file without quit at its end leaves the game running.
// Keys by the engine's names (W, E, One, SpaceBar, LeftControl, Escape, Tab) or LMB, RMB, or @Take for the key that action is on.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWSettings.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformProcess.h"
#include "HAL/ThreadHeartBeat.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

#if !UE_BUILD_SHIPPING
struct FGXHand
{
	TArray<FString> Orders,Words; // all that were read; the words of the one in hand
	int32 Next=0,Frame=0;         // the next order; frames since the one in hand began
	bool bBusy=false,bWhole=false; // all of them are there already
	float Clock=0,Since=0;        // seconds in it; seconds without getting on
	FVector2D Pointer=FVector2D(960,540); // in a picture 1080 high
	FRotator Goal=FRotator::ZeroRotator,Before=FRotator::ZeroRotator;
	FVector2D Pushed=FVector2D::ZeroVector;
	double PerDegree=5,Best=0,Asked=0;    // counts of the mouse for a degree, learned from the turn before

	static FString Folder() {return FPaths::ProjectSavedDir()/TEXT("Hand");}
	static APlayerController* Player()
	{
		UWorld* World=GEngine&&GEngine->GameViewport?GEngine->GameViewport->GetWorld():nullptr;
		return World?World->GetFirstPlayerController():nullptr;
	}
	FString Word(int32 I) const {return Words.IsValidIndex(I)?Words[I]:FString();}
	double Number(int32 I,double Else=0) const {return Words.IsValidIndex(I)?FCString::Atod(*Words[I]):Else;}
	FKey KeyOf(int32 I) const
	{
		const FString K=Word(I);
		if (K.StartsWith(TEXT("@"))) return WWKey(*K.RightChop(1));
		return K==TEXT("LMB")?EKeys::LeftMouseButton:K==TEXT("RMB")?EKeys::RightMouseButton:FKey(*K);
	}
	static void Press(APlayerController* PC,const FKey& K,bool bOn) {PC->InputKey(FInputKeyEventArgs::CreateSimulated(K,bOn?IE_Pressed:IE_Released,bOn?1.f:0.f));}
	void Push(APlayerController* PC,double X,double Y) // the mouse moved so many counts
	{
		if (X!=0) PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseX,IE_Axis,float(X),1));
		if (Y!=0) PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseY,IE_Axis,float(Y),1));
		Pushed=FVector2D(X,Y);
	}
	bool Turn(APlayerController* PC) // true once the view is there
	{
		const FRotator Now=PC->GetControlRotation();
		const double Moved=FMath::Abs(FRotator::NormalizeAxis(Now.Yaw-Before.Yaw))+FMath::Abs(FRotator::NormalizeAxis(Now.Pitch-Before.Pitch));
		if (const double Pushed1=FMath::Abs(Pushed.X)+FMath::Abs(Pushed.Y);Pushed1>1&&Moved>.05) PerDegree=FMath::Clamp(FMath::Lerp(PerDegree,Pushed1/Moved,.5),.2,200.);
		Before=Now;
		const double Yaw=FRotator::NormalizeAxis(Goal.Yaw-Now.Yaw),Pitch=FRotator::NormalizeAxis(Goal.Pitch-Now.Pitch);
		if (FMath::Abs(Yaw)<.4&&FMath::Abs(Pitch)<.4) {Pushed=FVector2D::ZeroVector;return true;}
		// The key's movement is seen a frame later: half of what is left each time, and no faster than a hand turns.
		Push(PC,FMath::Clamp(Yaw*.5,-6.,6.)*PerDegree,FMath::Clamp(Pitch*.5,-6.,6.)*PerDegree);
		return false;
	}
	void Read()
	{
		if (bWhole) return;
		FString All;
		const FString File=Folder()/TEXT("in.txt");
		if (!IFileManager::Get().FileExists(*File)||!FFileHelper::LoadFileToString(All,*File)) return;
		All.ReplaceInline(TEXT("\r"),TEXT(""));
		int32 End; if (!All.FindLastChar(TEXT('\n'),End)) return; // a line counts once it is ended
		All.LeftInline(End);
		All.ParseIntoArray(Orders,TEXT("\n"),false);
	}
	void Tell(APlayerController* PC,const FString& What)
	{
		FString Line=FString::Printf(TEXT("%d %s"),Next,*What);
		if (const auto* C=PC?Cast<AWWCharacter>(PC->GetPawn()):nullptr)
		{
			const FVector At=C->GetActorLocation()/100; const FRotator Way=PC->GetControlRotation();
			Line+=FString::Printf(TEXT(" | at %.1f %.1f %.1f | looks %.0f %.0f"),At.X,At.Y,At.Z,FRotator::NormalizeAxis(Way.Yaw),FRotator::NormalizeAxis(Way.Pitch));
			if (const UGenesisSession* G=C->Genesis; G&&G->S)
				Line+=FString::Printf(TEXT(" | health %.0f food %.0f warmth %.0f%s%s%s%s | %s"),C->Health,G->S->Food,G->S->Warmth,G->Title?TEXT(" title"):TEXT(""),C->bMenu?TEXT(" menu"):TEXT(""),
					C->bPack?TEXT(" pack"):TEXT(""),C->bBuild?TEXT(" build"):TEXT(""),*G->Toast);
		}
		UE_LOG(LogTemp,Display,TEXT("GENESIS hand %s"),*Line);
		FFileHelper::SaveStringToFile(Line+LINE_TERMINATOR,*(Folder()/TEXT("out.txt")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM,&IFileManager::Get(),FILEWRITE_Append);
	}
	// One order, a frame at a time. True once it is done; What then says how it ended.
	bool Do(APlayerController* PC,FString& What)
	{
		const FString Order=Word(0);
		const auto* C=Cast<AWWCharacter>(PC->GetPawn());
		if (Order==TEXT("wait")) return Clock>=Number(1,1);
		if (Order==TEXT("say")) return true;
		if (Order==TEXT("match"))
		{
			const auto* G=C?C->Genesis.Get():nullptr;
			if (!G||!G->bDomino) {What+=TEXT(" ?? he does not sit at the table");WWNote(TEXT("HAND ?? he does not sit at the table"));return true;}
			if (G->DominoOver()) return true;
			if (Clock<Number(1,900)) return false;
			What+=TEXT(" ?? it is not over");WWNote(TEXT("HAND ?? the match is not over after %.0f s"),Clock);
			return true;
		}
		if (Order==TEXT("var")) // what a change of the picture costs shows in the diary's next long frame
		{
			if (auto* Var=IConsoleManager::Get().FindConsoleVariable(*Word(1)))
			{
				WWNote(TEXT("HAND %s %s -> %s"),*Word(1),*Var->GetString(),*Word(2));
				Var->SetWithCurrentPriority(*Word(2));
			}
			else What+=TEXT(" ?? no such variable");
			return true;
		}
		if (Order==TEXT("world")||Order==TEXT("title")) // until the loading picture is gone and he stands there; seven minutes at most
		{
			const auto* G=C?C->Genesis.Get():nullptr;
			if (G&&G->bReady&&!G->bGetsReady&&!G->bOpens&&(G->Title!=0)==(Order==TEXT("title"))) return true;
			if (FPlatformTime::Seconds()-Asked<420) return false;
			What+=TEXT(" ?? it never came");
			WWNote(TEXT("HAND the %s never came in seven minutes%s"),*Order,bWhole?TEXT(": the walk ends here"):TEXT(""));
			if (bWhole) FPlatformMisc::RequestExit(false);
			return true;
		}
		if (Order==TEXT("quit")) {if (Frame==2) FPlatformMisc::RequestExit(false);return Frame>2;}
		if (Order==TEXT("shot"))
		{
			if (Frame==1) FScreenshotRequest::RequestScreenshot(Folder()/(FPaths::MakeValidFileName(Word(1))+TEXT(".png")),true,false);
			return Frame>5;
		}
		if (Order==TEXT("tap")||Order==TEXT("hold")||Order==TEXT("down")||Order==TEXT("up"))
		{
			const FKey K=KeyOf(1);
			if (!K.IsValid()) {What+=TEXT(" ?? no such key");return true;}
			if (Order==TEXT("down")||Order==TEXT("up")) {Press(PC,K,Order==TEXT("down"));return true;}
			if (Order==TEXT("hold")) {if (Frame==1) Press(PC,K,true);if (Clock<Number(2,1)) return false;Press(PC,K,false);return true;}
			const int32 Times=FMath::Max(1,int32(Number(2,1))),Step=(Frame-1)%12; // four frames down, eight up
			if (Step==0) Press(PC,K,true);
			if (Step==4) Press(PC,K,false);
			return Frame>=Times*12;
		}
		if (Order==TEXT("wheel"))
		{
			const int32 Turns=int32(Number(1,1)),Step=(Frame-1)%4; const FKey K=Turns>0?EKeys::MouseScrollUp:EKeys::MouseScrollDown;
			if (Step==0) Press(PC,K,true);
			if (Step==1) Press(PC,K,false);
			return Frame>=FMath::Abs(Turns)*4;
		}
		if (Order==TEXT("at")) {Pointer=FVector2D(Number(1),Number(2));return Frame>2;}
		if (Order==TEXT("click"))
		{
			const FKey K=Words.IsValidIndex(3)?KeyOf(3):EKeys::LeftMouseButton;
			Pointer=FVector2D(Number(1),Number(2));
			if (Frame==4) Press(PC,K,true);
			if (Frame==8) Press(PC,K,false);
			return Frame>12;
		}
		if (Order==TEXT("drag"))
		{
			const FVector2D From(Number(1),Number(2)),To(Number(3),Number(4)); const float Long=FMath::Max(.1f,float(Number(5,.5)));
			if (Frame<=6) {Pointer=From;Clock=0;if (Frame==4) Press(PC,EKeys::LeftMouseButton,true);return false;}
			Pointer=FMath::Lerp(From,To,FMath::Min(1.f,Clock/Long));
			if (Clock<Long+.1f) return false;
			Press(PC,EKeys::LeftMouseButton,false);
			return true;
		}
		if (Order==TEXT("face")||Order==TEXT("turn"))
		{
			if (Frame==1)
			{
				Before=PC->GetControlRotation();Pushed=FVector2D::ZeroVector;
				Goal=Order==TEXT("face")?FRotator(Number(2),Number(1),0):FRotator(FRotator::NormalizeAxis(Before.Pitch)+Number(2),Before.Yaw+Number(1),0);
				Goal.Pitch=FMath::Clamp(Goal.Pitch,-85.,85.);
			}
			if (Turn(PC)) return true;
			if (Clock<8) return false;
			What+=TEXT(" ?? did not get there");
			return true;
		}
		if (Order==TEXT("go")&&C)
		{
			const FVector2D To(Number(1)*100,Number(2)*100),Me(C->GetActorLocation()); const double Left=FVector2D::Distance(To,Me);
			if (Frame==1) {Before=PC->GetControlRotation();Pushed=FVector2D::ZeroVector;Best=Left;Since=0;Press(PC,WWKey("Forward"),true);}
			Goal=FRotator(-6,FMath::RadiansToDegrees(FMath::Atan2(To.Y-Me.Y,To.X-Me.X)),0);
			Turn(PC);
			if (Left<Best-30) {Best=Left;Since=0;}
			const bool bThere=Left<120,bStuck=Since>3,bLate=Clock>Number(3,60);
			if (!bThere&&!bStuck&&!bLate) return false;
			Press(PC,WWKey("Forward"),false);
			if (!bThere) What+=FString::Printf(TEXT(" ?? %s, %.1f m short"),bStuck?TEXT("stuck"):TEXT("time is up"),Left/100);
			return true;
		}
		if (!Order.IsEmpty()&&!Order.StartsWith(TEXT("#"))) What+=TEXT(" ?? unknown order");
		return true;
	}
	bool Tick(float Dt)
	{
		APlayerController* PC=Player();
		if (!PC||!PC->GetPawn()) return true; // a map is being loaded
		if (!bBusy)
		{
			// Nothing to do: the whole game stands still here, on the thread it runs on, until the file grows.
			if (bWhole&&!Orders.IsValidIndex(Next)) return false;
			for (Read();!Orders.IsValidIndex(Next);Read()) {WWDiary::Rest();if (IsEngineExitRequested()) return false;FThreadHeartBeat::Get().HeartBeat();FPlatformProcess::Sleep(.05f);}
			Orders[Next].ParseIntoArrayWS(Words);
			bBusy=true;Asked=FPlatformTime::Seconds();Frame=0;Clock=Since=0;Dt=0;
		}
		Dt=FMath::Min(Dt,.1f);Clock+=Dt;Since+=Dt;++Frame;
		FString What=Orders.IsValidIndex(Next)?Orders[Next]:FString();
		if (!Do(PC,What)) return true;
		++Next;bBusy=false;
		Tell(PC,What);
		return true;
	}
};
static FGXHand* GXHand=nullptr;
#endif

void WWHand()
{
#if !UE_BUILD_SHIPPING
	FString Whole;
	const bool bWhole=FParse::Value(FCommandLine::Get(),TEXT("gxhandfile="),Whole);
	if (GXHand||(!bWhole&&!FParse::Param(FCommandLine::Get(),TEXT("gxhand")))) return;
	GXHand=new FGXHand;
	if (bWhole)
	{
		GXHand->bWhole=true;
		if (!FFileHelper::LoadFileToStringArray(GXHand->Orders,*Whole)) UE_LOG(LogTemp,Error,TEXT("GENESIS hand cannot read %s"),*Whole);
	}
	IFileManager::Get().MakeDirectory(*FGXHand::Folder(),true);
	IFileManager::Get().Delete(*(FGXHand::Folder()/TEXT("in.txt"))); // the orders of the run before
	IFileManager::Get().Delete(*(FGXHand::Folder()/TEXT("out.txt")));
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float Dt){return GXHand->Tick(Dt);}));
#endif
}

bool WWMouse(const APlayerController* PC,float& X,float& Y)
{
#if !UE_BUILD_SHIPPING
	if (GXHand)
	{
		int32 Wide=0,High=0;PC->GetViewportSize(Wide,High);
		X=float(GXHand->Pointer.X*High/1080);Y=float(GXHand->Pointer.Y*High/1080);
		return High>0;
	}
#endif
	return PC->GetMousePosition(X,Y);
}
bool WWByFile()
{
#if !UE_BUILD_SHIPPING
	return GXHand!=nullptr;
#else
	return false;
#endif
}

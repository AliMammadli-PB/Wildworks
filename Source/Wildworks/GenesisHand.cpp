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
// To set the scene, where walking there is not what is tried:
//   stand 12.5 -40 [90]         set down on the ground there, looking that way        near Tree [1.8]     before the nearest one, so many metres off, looking at it
//   give Wood 20      hour 21      sky 2 (-1: the game's own again)      set health|food|warmth 40      put Kiln [3]  (built so many metres before him)
//   load Kiln Wood 10           into the nearest one of that kind
// near knows: Tree, Rock, Animal or a kind of them (Stag, Wolf, ...), what a node gives (CopperOre, Clay), what lies about (Branch, Berry), what is built (Chest), the beds, and all the compass shows.
// And to judge what came of it (Fact, below, has the list of what can be asked):
//   mark [has:Wood]   from here on the frames are counted anew, and +has:Wood is what has come to it since
//   expect +has:Wood >= 3       expect toast has qapı       expect worst < 250       await 20 beast < 12     (waits for it, twenty seconds at most)
// What does not hold is written with FAILED, into out.txt and the diary; quit counts them up ("HAND RESULT") and leaves with their number.
// -gxhandfile=<file> takes all the orders from that file instead and plays them in one go, the way a person would: the game never stands still between them,
// so its frames can be read in the diary (Tools/walks has such files). A file without quit at its end leaves the game running.
// Keys by the engine's names (W, E, One, SpaceBar, LeftControl, Escape, Tab) or LMB, RMB, or @Take for the key that action is on.
#include "GenesisSession.h"
#include "GenesisCoop.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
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
	int32 Right=0,Wrong=0;                // what was expected, and came or did not
	double Worst=0,Sum=0,Last=0; int32 Frames=0,Slow=0; // the frames since the last mark
	TMap<FString,double> Marked;
	FVector Set=FVector::ZeroVector,LookTo=FVector::ZeroVector; // where he is set down, and what at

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
	// What can be asked, by its name. Numbers: health food warmth hour day time era, x y z (metres), speed, climb (cm a second upwards), above (cm from his feet down to the ground),
	// has:<item> (in the pack) carried (all of it) made:<item> (by hand, ever) auto:<item> (by machines), unit:<kind> (built; unit:* all) links sites drops lifted trees (felled), bin:<kind>:<item> (what the nearest one of that kind holds),
	// beast[:<kind>] (metres to the nearest), far:<kind> (as near looks for it), worst (ms of the longest frame since the mark) long (how many over 100 ms) fps;
	// 0 or 1: title menu pack build ledger map note chess domino dead sleeps swims under eats modal valid lamp film lobby settings two.
	// Words: held, toast, hint, focus (what the crosshair is on), goal (what the next one asks for).
	FString Fact(const AWWCharacter* C,const FString& Asks) const
	{
		const UGenesisSession* G=C?C->Genesis.Get():nullptr;
		if (!G||!G->S) return TEXT("?");
		if (Asks.StartsWith(TEXT("+"))) {const FString Of=Asks.RightChop(1);return FString::SanitizeFloat(FCString::Atod(*Fact(C,Of))-Marked.FindRef(Of));}
		FString K,Of,In;
		if (!Asks.Split(TEXT(":"),&K,&Of)) K=Asks;
		if (K==TEXT("bin")) {FString Kind1;if (Of.Split(TEXT(":"),&Kind1,&In)) Of=Kind1;}
		const FName Named(*Of);
		auto Num=[](double V){return FString::SanitizeFloat(V);};
		auto Yes=[](bool b){return FString(b?TEXT("1"):TEXT("0"));};
		const FVector Me=C->GetActorLocation();
		if (K==TEXT("health")) return Num(C->Health);
		if (K==TEXT("food")) return Num(G->S->Food);
		if (K==TEXT("warmth")) return Num(G->S->Warmth);
		if (K==TEXT("hour")) return Num(G->Hour());
		if (K==TEXT("day")) return Num(int32((G->S->Time/180+8)/24)+1);
		if (K==TEXT("time")) return Num(G->S->Time);
		if (K==TEXT("era")) return Num(G->S->Era);
		if (K==TEXT("x")) return Num(Me.X/100);
		if (K==TEXT("y")) return Num(Me.Y/100);
		if (K==TEXT("z")) return Num(Me.Z/100);
		if (K==TEXT("speed")) return Num(C->GetVelocity().Size2D());
		if (K==TEXT("climb")) return Num(C->GetVelocity().Z);
		if (K==TEXT("above")) return Num(Me.Z-C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()-G->Land(Me).Z);
		if (K==TEXT("has")) return Num(C->Inventory->CountOf(Named));
		if (K==TEXT("made")) return Num(WWStacks::Count(G->S->Made,Named));
		if (K==TEXT("auto")) return Num(WWStacks::Count(G->S->Auto,Named));
		if (K==TEXT("unit"))
		{
			int32 N=0;
			for (const auto& U:G->S->Units) N+=Of==TEXT("*")||U.Kind==Named;
			return Num(N);
		}
		if (K==TEXT("links")) return Num(G->S->Links.Num());
		if (K==TEXT("sites")) return Num(G->S->Sites.Num());
		if (K==TEXT("drops")) return Num(G->S->Drops.Num());
		if (K==TEXT("lifted")) return Num(G->S->Lifted.Num()+G->S->Collected.Num());
		if (K==TEXT("trees")) return Num(G->S->Cut.Num());
		if (K==TEXT("bin"))
		{
			const FGXUnit* U=Nearest(G,Named,Me);
			return U?Num(WWStacks::Count(U->Input,*In)+WWStacks::Count(U->Output,*In)):FString(TEXT("none"));
		}
		if (K==TEXT("beast")||K==TEXT("far"))
		{
			FVector At; double Room;
			const bool bAny=K==TEXT("beast")&&Of.IsEmpty();
			return Find(G,bAny?FString(TEXT("Animal")):Of,Me,At,Room)?Num(FVector::Dist2D(At,Me)/100):FString(TEXT("9999"));
		}
		if (K==TEXT("worst")) return Num(Worst*1000);
		if (K==TEXT("long")) return Num(Slow);
		if (K==TEXT("fps")) return Num(Sum>0?Frames/Sum:0);
		if (K==TEXT("title")) return Yes(G->Title!=0);
		if (K==TEXT("menu")) return Yes(C->bMenu);
		if (K==TEXT("settings")) return Yes(G->bSettings);
		if (K==TEXT("lobby")) return Yes(G->bLobby);
		if (K==TEXT("pack")) return Yes(C->bPack);
		if (K==TEXT("build")) return Yes(C->bBuild);
		if (K==TEXT("valid")) return Yes(G->Valid);
		if (K==TEXT("ledger")) return Yes(G->bLedger);
		if (K==TEXT("map")) return Yes(G->bMap);
		if (K==TEXT("note")) return Yes(G->bNote);
		if (K==TEXT("chess")) return Yes(G->bChess);
		if (K==TEXT("domino")) return Yes(G->bDomino);
		if (K==TEXT("dead")) return Yes(!G->Alive());
		if (K==TEXT("sleeps")) return Yes(G->Sleep>0);
		if (K==TEXT("eats")) return Yes(G->bEating);
		if (K==TEXT("film")) return Yes(G->bFilm);
		if (K==TEXT("lamp")) return Yes(G->bLantern);
		if (K==TEXT("modal")) return Yes(G->IsModal());
		if (K==TEXT("swims")) return Yes(C->bSwim);
		if (K==TEXT("under")) return Yes(C->bUnder);
		if (K==TEXT("two")) return Yes(FGXCoop::Get().Two());
		if (K==TEXT("carried")) return Num(G->Carried());
		if (K==TEXT("goal")) {const auto* Next1=G->NextGoal();return Next1?Next1->Item.ToString():FString(TEXT("none"));}
		if (K==TEXT("held")) return G->S->Held.ToString();
		if (K==TEXT("toast")) return G->ToastTime>0?G->Toast:FString();
		if (K==TEXT("hint")) return G->Hint;
		if (K==TEXT("focus"))
		{
			if (G->Items.IsValidIndex(G->Pickup)) return G->Items[G->Pickup].Kind.ToString();
			if (G->S->Units.IsValidIndex(G->Unit)) return G->S->Units[G->Unit].Kind.ToString();
			const auto* Node=Cast<AWWResourceNode>(G->Focus.Get());
			return Node?Node->Item.ToString():FString(TEXT("none"));
		}
		return TEXT("?");
	}
	static const FGXUnit* Nearest(const UGenesisSession* G,FName Kind,const FVector& Me)
	{
		const FGXUnit* One=nullptr;
		for (const auto& U:G->S->Units) if (U.Kind==Kind&&(!One||FVector::DistSquared(U.Pos,Me)<FVector::DistSquared(One->Pos,Me))) One=&U;
		return One;
	}
	// The nearest thing of that name: where a man would look at it, and how far its body reaches from there, cm.
	static bool Find(const UGenesisSession* G,const FString& What,const FVector& Me,FVector& At,double& Room)
	{
		double Off=1e18; const FName K(*What);
		auto Take=[&](const FVector& P,double Wide){if (const double D=FVector::DistSquared2D(P,Me);D<Off) {Off=D;At=P;Room=Wide;}};
		const bool bTree=What==TEXT("Tree"),bRock=What==TEXT("Rock"),bAnimal=What==TEXT("Animal");
		for (TActorIterator<AWWResourceNode> A(G->C->GetWorld());A;++A)
			if (!A->bSpent&&(bTree?A->RequiredTool==EWWTool::Axe&&A->TrunkRadius>0:bRock?A->RequiredTool==EWWTool::Pickaxe:A->TrunkRadius<=0&&A->Item==K))
			{
				const FBoxSphereBounds B=A->Mesh->Bounds;
				if (bTree) Take(A->GetActorLocation()+FVector(0,0,115),A->TrunkRadius*A->GetActorScale3D().X);
				else Take(FVector(B.Origin.X,B.Origin.Y,B.Origin.Z),FMath::Min(B.BoxExtent.X,B.BoxExtent.Y));
			}
		for (TActorIterator<AWWAnimal> A(G->C->GetWorld());A;++A)
			if (!A->bDead&&(bAnimal||StaticEnum<EWWAnimal>()->GetNameStringByValue(int64(A->Kind))==What)) Take(A->GetActorLocation()+FVector(0,0,A->Middle()),A->Girth());
		if (Off<1e18||bTree||bRock||bAnimal) return Off<1e18;
		for (const auto& I:G->Items) if (I.Kind==K&&I.Model.IsValid()) Take(I.Model->GetStaticMeshComponent()->Bounds.Origin,10);
		for (int32 I=0;I<G->S->Units.Num();I++) if (G->S->Units[I].Kind==K&&G->Bodies.IsValidIndex(I)&&G->Bodies[I].Body.IsValid())
		{
			const FBoxSphereBounds B=G->Bodies[I].Body->GetStaticMeshComponent()->Bounds;
			Take(B.Origin,FMath::Max(B.BoxExtent.X,B.BoxExtent.Y));
		}
		if (Off<1e18) return true;
		for (const auto& D:G->Deposits) if (D.Item==K) Take(D.Pos,D.Radius);
		for (const auto& One:G->Spots()) if (One.Kind==K) Take(One.At,50);
		return Off<1e18;
	}
	// <fact> <op> <value>, from the word From on
	bool Holds(const AWWCharacter* C,int32 From,FString& Is) const
	{
		Is=Fact(C,Word(From));
		const FString Op=Word(From+1); FString Than;
		for (int32 I=From+2;I<Words.Num();I++) Than+=(I>From+2?TEXT(" "):TEXT(""))+Words[I];
		if (Op==TEXT("has")) return Is.Contains(Than);
		if (Op==TEXT("lacks")) return !Is.Contains(Than);
		if (!Is.IsNumeric()||!Than.IsNumeric()) return Op==TEXT("=")?Is==Than:Op==TEXT("!=")&&Is!=Than;
		const double A=FCString::Atod(*Is),B=FCString::Atod(*Than);
		return Op==TEXT("<")?A<B:Op==TEXT("<=")?A<=B:Op==TEXT(">")?A>B:Op==TEXT(">=")?A>=B:Op==TEXT("=")?FMath::Abs(A-B)<.001:Op==TEXT("!=")&&FMath::Abs(A-B)>=.001;
	}
	void Judge(bool bGood,const FString& Is,FString& What)
	{
		++(bGood?Right:Wrong);
		What=(bGood?TEXT("ok "):TEXT("FAILED "))+What+TEXT(" : it is ")+Is;
		if (!bGood) WWNote(TEXT("HAND %s"),*What);
	}
	void SetDown(APlayerController* PC,AWWCharacter* C,const UGenesisSession* G)
	{
		const double Down=G->Land(Set).Z; // far below any map where there is no ground yet
		C->GetCharacterMovement()->StopMovementImmediately();
		C->SetActorLocation(FVector(Set.X,Set.Y,Down<-15000?C->GetActorLocation().Z+500:Down+C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4),false,nullptr,ETeleportType::TeleportPhysics);
		if (!LookTo.IsZero()) PC->SetControlRotation((LookTo-C->Camera->GetComponentLocation()).Rotation());
	}
	// One order, a frame at a time. True once it is done; What then says how it ended.
	bool Do(APlayerController* PC,FString& What)
	{
		const FString Order=Word(0);
		auto* C=Cast<AWWCharacter>(PC->GetPawn());
		if (Order==TEXT("wait")) return Clock>=Number(1,1);
		if (Order==TEXT("mark"))
		{
			Worst=Sum=0;Frames=Slow=0;
			for (int32 I=1;I<Words.Num();I++) Marked.Add(Words[I],FCString::Atod(*Fact(C,Words[I])));
			return true;
		}
		if (Order==TEXT("expect")) {FString Is;const bool bGood=Holds(C,1,Is);Judge(bGood,Is,What);return true;}
		if (Order==TEXT("await"))
		{
			FString Is;const bool bGood=Holds(C,2,Is);
			if (!bGood&&Clock<Number(1,10)) return false;
			Judge(bGood,FString::Printf(TEXT("%s after %.1f s"),*Is,Clock),What);
			return true;
		}
		if (auto* G=C?C->Genesis.Get():nullptr;G&&G->S)
		{
			if (Order==TEXT("give")) {if (!C->Inventory->Add(*Word(1),int32(Number(2,1)))) What+=TEXT(" ?? no");return true;}
			if (Order==TEXT("hour")) {G->S->Time+=float(FMath::Fmod(Number(1)-G->Hour()+24,24)*180);return true;}
			if (Order==TEXT("sky")) {G->TestWeather=Number(1)>=0;G->Weather=int32(Number(1));return true;}
			if (Order==TEXT("set"))
			{
				if (Word(1)==TEXT("health")) C->Health=float(Number(2,100));
				else if (Word(1)==TEXT("food")) G->S->Food=float(Number(2,100));
				else if (Word(1)==TEXT("warmth")) G->S->Warmth=float(Number(2,100));
				else What+=TEXT(" ?? no such thing");
				return true;
			}
			if (Order==TEXT("put"))
			{
				const FRotator Way(0,PC->GetControlRotation().Yaw,0);
				if (!G->S->Def(*Word(1))) {What+=TEXT(" ?? no such building");return true;}
				G->AddUnit(*Word(1),G->Land(C->GetActorLocation()+Way.Vector()*Number(2,3)*100),Way.Yaw+180);
				return true;
			}
			if (Order==TEXT("load"))
			{
				auto* U=const_cast<FGXUnit*>(Nearest(G,*Word(1),C->GetActorLocation()));
				if (!U||!WWStacks::Add(U->Input,*Word(2),int32(Number(3,1)))) What+=TEXT(" ?? no");
				return true;
			}
			// Set down at once, and again after a second and two: far from here the ground arrives a little later.
			if (Order==TEXT("stand")||Order==TEXT("near"))
			{
				if (Frame==1)
				{
					Since=0;
					if (Order==TEXT("stand")) {Set=FVector(Number(1)*100,Number(2)*100,0);LookTo=FVector::ZeroVector;if (Words.Num()>3) PC->SetControlRotation(FRotator(0,Number(3),0));}
					else
					{
						const FVector Me=C->GetActorLocation(); FVector At; double Room=0;
						if (!Find(G,Word(1),Me,At,Room)) {What+=TEXT(" ?? there is none");++Wrong;WWNote(TEXT("HAND FAILED %s"),*What);return true;}
						const FVector Out=(Me-At).GetSafeNormal2D(1e-4,FVector::ForwardVector);
						Set=At+Out*(Room+Number(2,1.8)*100);LookTo=At;
					}
					SetDown(PC,C,G);
					return false;
				}
				if (Since>.9f&&Clock<2.5f) {Since=0;SetDown(PC,C,G);}
				return Clock>=3;
			}
		}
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
		if (Order==TEXT("quit"))
		{
			if (Frame==1) {What=FString::Printf(TEXT("HAND RESULT %d right, %d FAILED"),Right,Wrong);WWNote(TEXT("%s"),*What);return false;}
			if (Frame==2) FPlatformMisc::RequestExitWithStatus(false,uint8(FMath::Min(Wrong,250)));
			return Frame>2;
		}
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
		const double Now=FPlatformTime::Seconds(),Took=Last>0?Now-Last:0;
		Last=Now;
		if (!PC||!PC->GetPawn()) return true; // a map is being loaded
		if (Took>0) {++Frames;Sum+=Took;Worst=FMath::Max(Worst,Took);Slow+=Took>.1?1:0;}
		if (!bBusy)
		{
			// Nothing to do: the whole game stands still here, on the thread it runs on, until the file grows.
			if (bWhole&&!Orders.IsValidIndex(Next)) return false;
			for (Read();!Orders.IsValidIndex(Next);Read()) {WWDiary::Rest();Last=0;if (IsEngineExitRequested()) return false;FThreadHeartBeat::Get().HeartBeat();FPlatformProcess::Sleep(.05f);}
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

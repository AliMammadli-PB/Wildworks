// dev: -gxhand plays the game from a file, for a test by hand on a computer that somebody else is working at: with -RenderOffscreen there is no window,
// the real keyboard and mouse are not touched, and between two orders the game stands still. It reads orders, one to a line, from Saved/Hand/in.txt
// as they are added to the end of it, presses the same keys a player would, and writes what came of each to Saved/Hand/out.txt. Not in the Shipping build.
//   tap E [3]         press and let go (so many times)        hold W 2.5    hold down so many seconds      down LeftShift / up LeftShift
//   face 90 -5        turn the mouse until the view looks there (yaw, pitch)      turn 30 0     the same, from where it looks now
//   pan 90 6 [-5]     the view goes round by so many degrees in so many seconds, softly and evenly, for a film (and so many up)
//   go 12.5 -40 [30]  walk there with W (metres), at most so many seconds; stops where it no longer gets on
//   at 960 540        lay the pointer there, in a picture 1080 high                click 960 540 [RMB]       drag 400 300 700 300 [0.5]
//   press Təslim ol   click on the words that stand on the screen: those that read so, or else the first in which they are found
//   world / title     wait until the loading picture is gone and he stands in the world, or on the title
//   var sg.ShadowQuality 1      set a console variable
//   rise              he gets up from the chess board or the dominoes
//   match 900         wait until the match of dominoes he sits at has been won, at most so many seconds (with -gxdominoplays; -gxchessplays makes his moves at the chess board)
//   wheel -1          wait 5          shot name  (Saved/Hand/name.png)             say (where he stands)     quit
// To set the scene, where walking there is not what is tried:
//   stand 12.5 -40 [90]         set down on the ground there, looking that way        near Tree [1.8]     before the nearest one, so many metres off, looking at it
//   give Wood 20      hour 21      day 63 (the same hour of a later day)      sky 2 (-1: the game's own again)      set health|food|warmth 40      put Kiln [3] [big]  (built so many metres before him; big: at the size it is built in now, without it the small one of older saves)
//   load Kiln Wood 10           into the nearest one of that kind                     link Belt Chest Press    from the nearest one to the nearest other
//   place 12.5 -40 3.1 [90]     set down just there, as say tells it: under the ground, in a house      in PlayerHouse 1 2 .5 [90]   the same, from the middle of the nearest one and turned with it
//   on Belt [.5]      set down on top of the nearest one, half the way along it, looking the way it runs
//   story beds        as if all of the story of 23:16 up to that step were done (GenesisTrail.cpp, Jump)      scene yuxu    shows one of its scenes      answers 1   and presses the keys in them
//   eye .9 -.4 1.4 150 -5       a played scene is looked at from there (metres of its room; to the side, 0 the door and 90 the window, and up); eye: out of his own eyes again
//   craft Plank 10    the hands (or the bench he stands at) make so many               era 4       did Burner [3]      what the goals count
//   chase Stag 30     runs after the nearest one, at most so many seconds (down LeftShift before it)      slow 40    every frame takes so many ms longer; slow 0: no more
// near knows: Tree (Tree:Palm, one whose model is called so; Tree:40, one at least so thick, cm in radius), Stump, Log (a felled trunk: beside it, square to it), Sapling, Rock, Animal or a kind of them (Stag, Wolf, ...), what a node gives (CopperOre, Clay), what lies about (Branch, Berry),
// what is built (Chest), the beds, and all the compass shows.
//   read              writes down every word that stands on the screen
// And to judge what came of it (Fact, below, has the list of what can be asked):
//   mark [has:Wood]   from here on the frames are counted anew, and +has:Wood is what has come to it since
//   expect +has:Wood >= 3       expect toast has qapı       expect worst < 250       await 20 beast < 12     (waits for it, twenty seconds at most)
//   watch voices <= 1           from here on it has to hold in every frame, for half a second it may not; watch alone, or quit, ends it and says so
// What does not hold is written with FAILED, into out.txt and the diary; quit counts them up ("HAND RESULT") and leaves with their number.
// -gxhandfile=<file> takes all the orders from that file instead and plays them in one go, the way a person would: the game never stands still between them,
// so its frames can be read in the diary (Tools/walks has such files). A file without quit at its end leaves the game running.
// Keys by the engine's names (W, E, One, SpaceBar, LeftControl, Escape, Tab) or LMB, RMB, or @Take for the key that action is on.
#include "GenesisTables.h"
#include "GenesisChess.h"
#include "GenesisCoop.h"
#include "GenesisScene.h"
#include "GenesisSignal.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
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
static TArray<FString> GXOnScreen; // the words on the screen, in the order they were written there
static TArray<FBox2D> GXScreenOn; // and where, in dots of the picture
static uint64 GXScreenAt=0;      // in which frame
bool WWYoung(const FString& Mesh); // GenesisWild.cpp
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
	FVector SpotAt=FVector::ZeroVector; double SpotOut=0;        // a place of the story he is set down at, and how far from it
	FVector Outward=FVector::ForwardVector;                      // from there to him
	TWeakObjectPtr<AWWResourceNode> Tree;                        // the one near took him to last
	double Drag=0;                                               // slow
	struct FWatch {TArray<FString> Asks;double Off=0;bool bBroken=false;};
	TArray<FWatch> Watches;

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
				Line+=FString::Printf(TEXT(" | sees %s %.0f | health %.0f food %.0f warmth %.0f%s%s%s%s | %s"),*GetNameSafe(G->Focus.Get()),FVector::Dist(C->Camera->GetComponentLocation(),G->Aim),C->Health,G->S->Food,G->S->Warmth,G->Title?TEXT(" title"):TEXT(""),C->bMenu?TEXT(" menu"):TEXT(""),
					C->bPack?TEXT(" pack"):TEXT(""),C->bBuild?TEXT(" build"):TEXT(""),*G->Toast);
		}
		UE_LOG(LogTemp,Display,TEXT("GENESIS hand %s"),*Line);
		FFileHelper::SaveStringToFile(Line+LINE_TERMINATOR,*(Folder()/TEXT("out.txt")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM,&IFileManager::Get(),FILEWRITE_Append);
	}
	// What can be asked, by its name. Numbers: health food warmth hour day time era, x y z (metres), speed, climb (cm a second upwards), above (cm from his feet down to the ground), aloft (cm from what sees, the photo camera too, down to it),
	// yaw pitch (where he looks), across (metres from what near took him to: below 0 he has come through it), pruned (young trees cut) bent (how many lean away just now), ride (1: a belt carries him), voices (that speak at once),
	// of the tree that near took him to, or he looks at: radius girth (cm, at the last cut) blows left cuts, log (cm a second: how fast the felled trunk goes; none: there is none) spin (degrees a second),
	// weather (0 clear 1 breeze 2 rain 3 fog 4 wind), var:<console variable>, ring:<kind> (1: the ring of Alt shows it),
	// has:<item> (in the pack) carried (all of it) made:<item> (by hand, ever) auto:<item> (by machines), unit:<kind> (built; unit:* all) links sites drops lifted trees (felled), bin:<kind>:<item> (what the nearest one of that kind holds),
	// of the nearest one of a kind: live:<kind> tripped:<kind> (0 or 1), charge:<kind> (a battery, percent), supply:<kind> demand:<kind> stored:<kind> (of the grid it hangs on, kW),
	// beast[:<kind>] (metres to the nearest), far:<kind> (as near looks for it), worst (ms of the longest frame since the mark) long (how many over 100 ms) fps;
	// 0 or 1: title menu pack build ledger map note chess domino dead sleeps swims under eats modal valid lamp radio (in his hand) film lobby settings two speaks (the robot, in the analysis). study: 0 there is none, 1 the list of old games, 2 it thinks, 3 it is done; ply: the move that stands there.
	// Words: held, toast, focus (what the crosshair is on), goal (what the next one asks for), seek (what the compass points to), said (which line he spoke last), screen (all that is written there: expect screen has naqil), overlap (the first two writings of which one lies upon the other; or none).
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
		if (K==TEXT("played")) return Num(G->S->Played);
		if (K==TEXT("era")) return Num(G->S->Era);
		if (K==TEXT("story")) return Of.IsEmpty()?G->Signal->Where():Yes(G->S->Milestones.Contains(*(Of.StartsWith(TEXT("S."))?Of:TEXT("S.")+Of))); // story: all of it in words; story:beds, 1 when it has happened
		if (K==TEXT("scene")) return G->Story->Where(); // the scene that is shown, or nothing
		if (K==TEXT("x")) return Num(Me.X/100);
		if (K==TEXT("y")) return Num(Me.Y/100);
		if (K==TEXT("z")) return Num(Me.Z/100);
		if (K==TEXT("speed")) return Num(C->GetVelocity().Size2D());
		if (K==TEXT("climb")) return Num(C->GetVelocity().Z);
		if (K==TEXT("aloft"))
		{
			const auto* Sees=Cast<APlayerController>(C->GetController());
			if (!Sees) return TEXT("?");
			FVector Eyes;FRotator Gaze;
			Sees->GetPlayerViewPoint(Eyes,Gaze);
			return Num(Eyes.Z-G->Land(Eyes).Z);
		}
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
		static const TSet<FString> OfUnit={TEXT("live"),TEXT("tripped"),TEXT("charge"),TEXT("supply"),TEXT("demand"),TEXT("stored")};
		if (OfUnit.Contains(K))
		{
			const FGXUnit* U=Nearest(G,Named,Me);
			if (!U) return TEXT("none");
			if (K==TEXT("live")) return Yes(U->Live);
			if (K==TEXT("tripped")) return Yes(U->Tripped);
			if (K==TEXT("charge")) return Num(100*U->Fuel/FMath::Max(1.,double(UGenesisSave::Packs(U->Kind)*UGenesisSave::BatterySize)));
			return Num(K==TEXT("supply")?U->Supply:K==TEXT("demand")?U->Demand:U->Stored);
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
		if (K==TEXT("chess")) return Yes(G->Tables->bChess);
		if (K==TEXT("domino")) return Yes(G->Tables->bDomino);
		if (K==TEXT("study")) {const auto* X=G->Tables->Chess.Get();return Num(!X||!X->Coach.bOn?0:X->Coach.bList?1:!X->Coach.R.bDone?2:3);}
		if (K==TEXT("ply")) return Num(G->Tables->Chess?G->Tables->Chess->Coach.At:0);
		if (K==TEXT("speaks")) return Yes(G->Tables->Chess&&G->Tables->Chess->Coach.bSpeaks);
		if (K==TEXT("dead")) return Yes(!G->Alive());
		if (K==TEXT("sleeps")) return Yes(G->Sleep>0);
		if (K==TEXT("eats")) return Yes(G->bEating);
		if (K==TEXT("film")) return Yes(G->bFilm);
		if (K==TEXT("lamp")) return Yes(G->bLantern);
		if (K==TEXT("radio")) return Yes(G->Signal->InHand());
		if (K==TEXT("modal")) return Yes(G->IsModal());
		if (K==TEXT("swims")) return Yes(C->bSwim);
		if (K==TEXT("under")) return Yes(C->bUnder);
		if (K==TEXT("two")) return Yes(FGXCoop::Get().Two());
		if (K==TEXT("carried")) return Num(G->Carried());
		if (K==TEXT("goal")) {const auto* Next1=G->NextGoal();return Next1?Next1->Item.ToString():FString(TEXT("none"));}
		if (K==TEXT("held")) return G->S->Held.ToString();
		if (K==TEXT("toast")) return G->ToastTime>0?G->Toast:FString();
		if (K==TEXT("yaw")) return Num(FRotator::NormalizeAxis(C->GetControlRotation().Yaw));
		if (K==TEXT("pitch")) return Num(FRotator::NormalizeAxis(C->GetControlRotation().Pitch));
		if (K==TEXT("across")) return Num((Me-LookTo)|Outward/100);
		if (K==TEXT("pruned")) return Num(G->S->Pruned.Num());
		if (K==TEXT("bent")) {int32 N=0;for (const auto& X:G->Bends) N+=X.At.Size()>10?1:0;return Num(N);}
		if (K==TEXT("ride")) {const auto* Under=Cast<UPrimitiveComponent>(C->GetMovementBaseObject());return Yes(Under&&Under->ComponentHasTag("Belt"));}
		if (K==TEXT("weather")) return Num(G->Weather<0?G->ClearFor>0?0:G->Spell()%5:G->Weather);
		if (K==TEXT("ring")) return Yes(G->SeekRing.Contains(Named));
		if (K==TEXT("seek")) return G->S->Seek.ToString();
		if (K==TEXT("screen")) return FString::Join(Screen(),TEXT(" "));
		if (K==TEXT("overlap")) return Overlap();
		if (K==TEXT("said")) return UGenesisSession::SelfLines().IsValidIndex(G->SelfLine)?FString(UGenesisSession::SelfLines()[G->SelfLine].Id):FString(TEXT("none"));
		if (K==TEXT("voices"))
		{
			int32 N=0;
			for (const UAudioComponent* One:{G->SelfVoice.Get(),G->NoteVoice.Get(),G->Radio.Get(),G->FilmVoice.Get(),G->RestVoice.Get()}) N+=One&&One->IsPlaying()?1:0;
			for (const auto& One:G->Voices) N+=One&&One->IsPlaying()?1:0;
			return Num(N);
		}
		if (K==TEXT("var")) {const auto* Var=IConsoleManager::Get().FindConsoleVariable(*Of);return Var?Var->GetString():FString(TEXT("none"));}
		static const TSet<FString> OfTree={TEXT("radius"),TEXT("girth"),TEXT("blows"),TEXT("left"),TEXT("cuts"),TEXT("log"),TEXT("spin")};
		if (OfTree.Contains(K))
		{
			const auto* T=Tree.IsValid()?Tree.Get():Cast<AWWResourceNode>(G->Focus.Get());
			if (!T) return TEXT("none");
			if (K==TEXT("radius")) return Num(T->TrunkRadius*T->GetActorScale3D().X);
			if (K==TEXT("girth")) return Num(T->LastWide());
			if (K==TEXT("left")) return Num(T->HitsRemaining());
			if (K==TEXT("cuts")) return Num(T->CutCount());
			if (K==TEXT("blows"))
			{
				TArray<FVector> Places; TArray<int32> Each; int32 N=0;
				T->Wounds(Places,Each);
				for (int32 One:Each) N+=One;
				return Num(N);
			}
			auto* Falls=const_cast<UCapsuleComponent*>(T->Fallen()); // it does not say its speed to a const
			return !Falls?FString(TEXT("none")):Num(K==TEXT("log")?Falls->GetPhysicsLinearVelocity().Size():Falls->GetPhysicsAngularVelocityInDegrees().Size());
		}
		if (K==TEXT("focus"))
		{
			if (G->Items.IsValidIndex(G->Pickup)) return G->Items[G->Pickup].Kind.ToString();
			if (G->S->Units.IsValidIndex(G->Unit)) return G->S->Units[G->Unit].Kind.ToString();
			const auto* Node=Cast<AWWResourceNode>(G->Focus.Get());
			return Node?Node->Item.ToString():FString(TEXT("none"));
		}
		return TEXT("?");
	}
	static TArray<FString> Screen() {return GXScreenAt+3<GFrameCounter?TArray<FString>():GXOnScreen;}
	// The letters fill about the middle six tenths of the height that is kept for a line. The same words twice are a shadow or a glow.
	static FString Overlap()
	{
		const auto Has=Screen();
		if (Has.Num()!=GXScreenOn.Num()) return TEXT("none");
		auto Core=[](const FBox2D& B){const FVector2D Mid=B.GetCenter(),Half=B.GetExtent()*FVector2D(1,.6);return FBox2D(Mid-Half,Mid+Half);};
		for (int32 I=0;I<Has.Num();I++) for (int32 J=I+1;J<Has.Num();J++)
		{
			if (!GXScreenOn[I].bIsValid||!GXScreenOn[J].bIsValid||Has[I].Contains(Has[J])||Has[J].Contains(Has[I])) continue;
			const FBox2D A=Core(GXScreenOn[I]),B=Core(GXScreenOn[J]);
			if (A.Intersect(B)&&A.Overlap(B).GetArea()>.12*FMath::Min(A.GetArea(),B.GetArea())) return Has[I]+TEXT(" <> ")+Has[J];
		}
		return TEXT("none");
	}
	// What has to hold in every frame.
	void Look(const AWWCharacter* C,double Took)
	{
		for (auto& One:Watches) if (!One.bBroken)
		{
			FString Is;
			Swap(Words,One.Asks);
			const bool bGood=Holds(C,1,Is);
			const FString Asked1=FString::Join(Words,TEXT(" "));
			Swap(Words,One.Asks);
			One.Off=bGood||Is==TEXT("?")?0:One.Off+FMath::Min(Took,.1);
			if (One.Off<.5) continue;
			One.bBroken=true;
			FString What=Asked1;
			Judge(false,Is,What);
			Tell(Player(),What);
		}
	}
	void EndWatch()
	{
		for (auto& One:Watches) if (!One.bBroken) {FString What=FString::Join(One.Asks,TEXT(" "));Judge(true,TEXT("so in every frame"),What);Tell(Player(),What);}
		Watches.Reset();
	}
	static const FGXUnit* Nearest(const UGenesisSession* G,FName Kind,const FVector& Me)
	{
		const FGXUnit* One=nullptr;
		for (const auto& U:G->S->Units) if (U.Kind==Kind&&(!One||FVector::DistSquared(U.Pos,Me)<FVector::DistSquared(One->Pos,Me))) One=&U;
		return One;
	}
	// The nearest thing of that name: where a man would look at it, and how far its body reaches from there, cm. Its: the tree, where it is one; Along: how a felled trunk lies.
	static bool Find(const UGenesisSession* G,const FString& What,const FVector& Me,FVector& At,double& Room,AWWResourceNode** Its=nullptr,FVector* Along=nullptr)
	{
		double Off=1e18; const FName K(*What);
		auto Take=[&](const FVector& P,double Wide){if (const double D=FVector::DistSquared2D(P,Me);D<Off) {Off=D;At=P;Room=Wide;return true;}return false;};
		if (What==TEXT("Log"))
		{
			for (TActorIterator<AWWResourceNode> A(G->C->GetWorld());A;++A)
				if (const UCapsuleComponent* Falls=A->Fallen()) if (Take(Falls->GetComponentLocation(),Falls->GetScaledCapsuleRadius()))
				{
					if (Its) *Its=*A;
					if (Along) *Along=Falls->GetUpVector();
				}
			return Off<1e18;
		}
		if (What==TEXT("Sapling"))
		{
			const auto One=[&](const UStaticMesh* M,const FTransform& T)
			{
				if (!M||!WWYoung(M->GetPathName())||T.GetScale3D().GetAbsMax()<.005) return;
				if (const double High=M->GetBounds().BoxExtent.Z*2*T.GetScale3D().Z;High>130) Take(T.GetLocation()+FVector(0,0,100),10);
			};
			for (const auto& Weak:G->Thicket) if (const auto* P=Weak.Get()) for (int32 I=0;I<P->GetInstanceCount();I++) if (FTransform T;P->GetInstanceTransform(I,T,true)) One(P->GetStaticMesh(),T);
			for (const auto& Weak:G->Young) if (const auto* A=Weak.Get()) One(A->GetStaticMeshComponent()->GetStaticMesh(),A->GetActorTransform());
			return Off<1e18;
		}
		if (What.StartsWith(TEXT("spot:"))) // a place of the story: spot:Tape
		{
			const FVector P=G->Signal->Spot(*What.RightChop(5));
			return !P.IsZero()&&Take(P,40);
		}
		const FString Model=What.StartsWith(TEXT("Tree:"))?What.RightChop(5):FString();
		const bool bStump=What==TEXT("Stump"),bTree=What==TEXT("Tree")||!Model.IsEmpty()||bStump,bRock=What==TEXT("Rock"),bAnimal=What==TEXT("Animal");
		for (TActorIterator<AWWResourceNode> A(G->C->GetWorld());A;++A)
			if (A->bSpent==bStump&&(Model.IsEmpty()||(Model.IsNumeric()?A->TrunkRadius*A->GetActorScale3D().X>=FCString::Atod(*Model):A->Mesh->GetStaticMesh()&&A->Mesh->GetStaticMesh()->GetName().Contains(Model)))&&(bTree?A->RequiredTool==EWWTool::Axe&&A->TrunkRadius>0:bRock?A->RequiredTool==EWWTool::Pickaxe:A->TrunkRadius<=0&&A->Item==K))
			{
				const FBoxSphereBounds B=A->Mesh->Bounds;
				if (bTree) {if (Take(A->GetActorLocation()+FVector(0,0,bStump?30:115),A->TrunkRadius*A->GetActorScale3D().X)&&Its) *Its=*A;}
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
	// A thing of the story may lie under a roof or beside a wall: he comes to it on the side where the ground is at its own height and nothing stands between.
	void SpotSide(const AWWCharacter* C)
	{
		const FCollisionQueryParams Not(SCENE_QUERY_STAT(HandSpot),true,C);
		const double Stands=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		for (int32 I=0;I<8;I++)
		{
			const FVector To=SpotAt+FRotator(0,45*((I+1)/2)*(I%2?1:-1),0).RotateVector(Outward)*SpotOut;
			FHitResult Foot1,Between;
			if (!C->GetWorld()->LineTraceSingleByChannel(Foot1,FVector(To.X,To.Y,SpotAt.Z+170),FVector(To.X,To.Y,SpotAt.Z-250),ECC_Visibility,Not)||Foot1.bStartPenetrating||Foot1.ImpactPoint.Z>SpotAt.Z+75) continue; // nor on the wall beside it
			if (C->GetWorld()->LineTraceSingleByChannel(Between,Foot1.ImpactPoint+FVector(0,0,165),SpotAt+FVector(0,0,40),ECC_Visibility,Not)&&FVector::Dist2D(Between.ImpactPoint,SpotAt)>100) continue;
			Set=Foot1.ImpactPoint+FVector(0,0,Stands+4);
			return;
		}
		Set=SpotAt+Outward*SpotOut+FVector(0,0,Stands+20); // not there yet, or shut in: at its height
	}
	void SetDown(APlayerController* PC,AWWCharacter* C,const UGenesisSession* G)
	{
		C->GetCharacterMovement()->StopMovementImmediately();
		if (!SpotAt.IsZero()) SpotSide(C);
		if (Set.Z!=0) // place, in, a place of the story
		{
			C->SetActorLocation(Set,false,nullptr,ETeleportType::TeleportPhysics);
			if (!LookTo.IsZero()) PC->SetControlRotation((LookTo-C->Camera->GetComponentLocation()).Rotation());
			return;
		}
		const double Down=G->Land(Set).Z; // far below any map where there is no ground yet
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
		if (Order==TEXT("watch")) {if (Words.Num()>1) Watches.AddDefaulted_GetRef().Asks=Words;else EndWatch();return true;}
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
			if (Order==TEXT("give")) // "slot": what is still missing in its last slot
			{
				const int32 Of=UGenesisSession::SlotMost,Wants1=Word(2)==TEXT("slot")?Of-C->Inventory->CountOf(*Word(1))%Of:int32(Number(2,1));
				if (!C->Inventory->Add(*Word(1),Wants1)) What+=TEXT(" ?? no");
				return true;
			}
			if (Order==TEXT("hour")) {G->S->Time+=float(FMath::Fmod(Number(1)-G->Hour()+24,24)*180);return true;}
			if (Order==TEXT("day")) {G->S->Time+=float(FMath::Max(0.,Number(1)-FCString::Atod(*Fact(C,TEXT("day"))))*24*180);return true;}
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
				FVector To=G->Land(C->GetActorLocation()+Way.Vector()*Number(2,3)*100);
				if (Word(1)==TEXT("PlayerHouse")) G->HouseSits(To,float(Way.Yaw+180),Word(3)==TEXT("big")); // over the highest ground under it: the slope went through its rooms, unseen, and every look in there met it
				G->AddUnit(*Word(1),To,Way.Yaw+180,0,0,Word(3)==TEXT("big"));
				return true;
			}
			if (Order==TEXT("load"))
			{
				auto* U=const_cast<FGXUnit*>(Nearest(G,*Word(1),C->GetActorLocation()));
				if (!U||!WWStacks::Add(U->Input,*Word(2),int32(Number(3,1)))) What+=TEXT(" ?? no");
				return true;
			}
			if (Order==TEXT("link"))
			{
				const FGXUnit *From=Nearest(G,*Word(2),C->GetActorLocation()),*To=Nearest(G,*Word(3),C->GetActorLocation());
				if (From&&To&&From!=To) G->AddLink(From->Id,To->Id,*Word(1));
				else What+=TEXT(" ?? there are not both");
				return true;
			}
			if (Order==TEXT("craft"))
			{
				const auto* D=G->S->Def(*Word(1));
				if (Frame==1) Best=0;
				if (!D||Best>=Number(2,1)) {if (!D) What+=TEXT(" ?? no such thing");return true;}
				if (G->Action>0) return false;
				if (!G->CanMake(*D)) {What+=TEXT(" ?? ")+G->WhyNot(*D);return true;}
				G->Make(*D);Best++;
				return false;
			}
			if (Order==TEXT("era"))
			{
				const int32 N=FMath::Clamp(int32(Number(1)),0,UGenesisSave::LastEra);
				for (int32 E=0;E<N;E++) {G->Meet(E);G->S->EraAt[E+1]=G->S->Time;}
				G->S->Era=G->S->Chapter=G->S->Heard=N;
				G->Sort();
				return true;
			}
			if (Order==TEXT("places")) {What+=G->Signal->Places();return true;} // what the story has put on the island, and how it lies there
			if (Order==TEXT("story")) {G->Signal->Jump(Word(1));return true;} // as if everything of the story up to that step were done: story beds
			if (Order==TEXT("dream")) {if (!G->Signal->Dream(Word(1)==TEXT("bed"))) What+=TEXT(" ?? none is due, or no fire near");return true;} // he falls asleep now: dream, or dream bed
			if (Order==TEXT("scene")) {if (!G->Story->Play(*Word(1))) What+=TEXT(" ?? no such scene");return true;} // scene yuxu
			if (Order==TEXT("answers")) {G->Story->bAuto=Number(1,1)>0;G->Story->Helped=Number(2,2)<2?1:2;return true;} // answers 1: its keys are pressed for the player; answers 1 1: and at the choice he stays
			if (Order==TEXT("eye")) {FGXRoom::Aside.Reset();for (int32 I=1;I<6&&!Word(I).IsEmpty();I++) FGXRoom::Aside.Add(Number(I));return true;} // eye .9 -.4 1.4 150 -5; eye: his own again
			if (Order==TEXT("did")) {G->S->Did(*Word(1),int32(Number(2,1)));G->S->Milestones.AddUnique(*Word(1));return true;}
			// Set down at once, and again after a second and two: far from here the ground arrives a little later.
			if (Order==TEXT("stand")||Order==TEXT("near")||Order==TEXT("place")||Order==TEXT("in")||Order==TEXT("on"))
			{
				if (Frame==1)
				{
					Since=0;SpotAt=FVector::ZeroVector;
					if (Order==TEXT("on"))
					{
						const FVector Me=C->GetActorLocation(); const FName K(*Word(1)); FVector To=FVector::ZeroVector,Way=FVector::ZeroVector;
						for (int32 I=0;I<G->S->Links.Num()&&I<G->Lines.Num();I++)
						{
							const auto& Path=G->Lines[I].Path;
							if (G->S->Links[I].Kind!=K||Path.Num()<2) continue;
							double Long=0;
							for (int32 J=0;J+1<Path.Num();J++) Long+=FVector::Dist(Path[J],Path[J+1]);
							double Left=Long*FMath::Clamp(Number(2,.5),0.,1.); int32 J=0;
							for (;J+2<Path.Num()&&Left>FVector::Dist(Path[J],Path[J+1]);J++) Left-=FVector::Dist(Path[J],Path[J+1]);
							const FVector Its1=(Path[J+1]-Path[J]).GetSafeNormal(),At1=Path[J]+Its1*Left;
							if (Way.IsZero()||FVector::DistSquared(At1,Me)<FVector::DistSquared(To,Me)) {To=At1;Way=Its1;}
						}
						if (Way.IsZero()) {What+=TEXT(" ?? there is none");++Wrong;WWNote(TEXT("HAND FAILED %s"),*What);return true;}
						Set=To+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+6);LookTo=FVector::ZeroVector;
						PC->SetControlRotation(FRotator(-20,Way.Rotation().Yaw,0));
					}
					else if (Order==TEXT("place")||Order==TEXT("in"))
					{
						const FGXUnit* House=Order==TEXT("in")?Nearest(G,*Word(1),C->GetActorLocation()):nullptr;
						if (Order==TEXT("in")&&!House) {What+=TEXT(" ?? there is none");++Wrong;WWNote(TEXT("HAND FAILED %s"),*What);return true;}
						const int32 N=House?2:1; const FRotator Way(0,House?House->Yaw:0,0);
						Set=(House?House->Pos:FVector::ZeroVector)+Way.RotateVector(FVector(Number(N),Number(N+1),Number(N+2))*100);
						if (Set.Z==0) Set.Z=.1; // 0: SetDown looks for the ground
						LookTo=FVector::ZeroVector;
						if (Words.Num()>N+3) PC->SetControlRotation(FRotator(0,Way.Yaw+Number(N+3),0));
					}
					else if (Order==TEXT("stand")) {Set=FVector(Number(1)*100,Number(2)*100,0);LookTo=FVector::ZeroVector;if (Words.Num()>3) PC->SetControlRotation(FRotator(0,Number(3),0));}
					else
					{
						const FVector Me=C->GetActorLocation(); FVector At,Along=FVector::ZeroVector; double Room=0; AWWResourceNode* Its=nullptr;
						if (!Find(G,Word(1),Me,At,Room,&Its,&Along)) {What+=TEXT(" ?? there is none");++Wrong;WWNote(TEXT("HAND FAILED %s"),*What);return true;}
						Tree=Its;Outward=(Me-At).GetSafeNormal2D(1e-4,FVector::ForwardVector);
						if (const FVector Square=(Along^FVector::UpVector).GetSafeNormal();!Square.IsZero()) Outward=Square*((Square|Outward)<0?-1.:1.);
						Set=At+Outward*(Room+Number(2,1.8)*100);Set.Z=0;LookTo=At;
						if (Word(1).StartsWith(TEXT("spot:"))) {SpotAt=At;SpotOut=Room+Number(2,1.8)*100;}
					}
					SetDown(PC,C,G);
					return false;
				}
				if (Since>.9f&&Clock<2.5f) {Since=0;SetDown(PC,C,G);}
				return Clock>=3;
			}
		}
		if (Order==TEXT("say")) return true;
		if (Order==TEXT("read")) {What+=TEXT(" : ")+FString::Join(Screen(),TEXT(" / "));return true;}
		if (Order==TEXT("slow")) {Drag=FMath::Clamp(Number(1),0.,1000.);return true;}
		if (Order==TEXT("rise"))
		{
			const auto* G=C?C->Genesis.Get():nullptr;
			if (!G||(!G->Tables->bChess&&!G->Tables->bDomino)) {What+=TEXT(" ?? he does not sit at a table");return true;}
			G->Tables->ChessRise();G->Tables->DominoRise(); // each only from its own
			return true;
		}
		if (Order==TEXT("match"))
		{
			const auto* G=C?C->Genesis.Get():nullptr;
			if (!G||!G->Tables->bDomino) {What+=TEXT(" ?? he does not sit at the table");WWNote(TEXT("HAND ?? he does not sit at the table"));return true;}
			if (G->Tables->DominoOver()) return true;
			if (Clock<Number(1,900)) return false;
			What+=TEXT(" ?? it is not over");WWNote(TEXT("HAND ?? the match is not over after %.0f s"),Clock);
			return true;
		}
		if (Order==TEXT("light")) {UWWUserSettings::LightStep(int32(Number(1)));return true;} // as the game itself steps it in play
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
			if (G&&G->bReady&&G->bSetDown&&!G->bGetsReady&&!G->bOpens&&(G->Title!=0)==(Order==TEXT("title"))) return true;
			if (FPlatformTime::Seconds()-Asked<420) return false;
			What+=TEXT(" ?? it never came");
			WWNote(TEXT("HAND the %s never came in seven minutes%s"),*Order,bWhole?TEXT(": the walk ends here"):TEXT(""));
			if (bWhole) FPlatformMisc::RequestExit(false);
			return true;
		}
		if (Order==TEXT("quit"))
		{
			if (Frame==1) {EndWatch();What=FString::Printf(TEXT("HAND RESULT %d right, %d FAILED"),Right,Wrong);WWNote(TEXT("%s"),*What);return false;}
			if (Frame==2) FPlatformMisc::RequestExitWithStatus(false,uint8(FMath::Min(Wrong,250)));
			return Frame>2;
		}
		if (Order==TEXT("shot"))
		{
			if (Frame==1) {FScreenshotRequest::RequestScreenshot(Folder()/(FPaths::MakeValidFileName(Word(1))+TEXT(".png")),true,false);WWDiary::Pictured();}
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
		if (Order==TEXT("click")||Order==TEXT("press"))
		{
			const FKey K=Order==TEXT("click")&&Words.IsValidIndex(3)?KeyOf(3):EKeys::LeftMouseButton;
			if (Order==TEXT("click")) Pointer=FVector2D(Number(1),Number(2));
			else if (Frame==1)
			{
				const FString Reads=What.RightChop(6).TrimStartAndEnd(); const auto Has=Screen(); int32 At1=Has.Find(Reads);
				if (At1<0) At1=Has.IndexOfByPredicate([&](const FString& One){return One.Contains(Reads);});
				if (!GXScreenOn.IsValidIndex(At1)||!GXScreenOn[At1].bIsValid) {What+=TEXT(" ?? it does not stand there");++Wrong;WWNote(TEXT("HAND FAILED %s"),*What);return true;}
				int32 Wide=0,High=1080;PC->GetViewportSize(Wide,High);
				Pointer=GXScreenOn[At1].GetCenter()*1080./FMath::Max(1,High);
			}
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
		if (Order==TEXT("pan"))
		{
			if (Frame==1) Before=PC->GetControlRotation();
			const double Part=FMath::Min(1.,Clock/FMath::Max(.1,Number(2,5))),Soft=Part*Part*(3-2*Part);
			PC->SetControlRotation(FRotator(FMath::Clamp(FRotator::NormalizeAxis(Before.Pitch)+Number(3)*Soft,-85.,85.),Before.Yaw+Number(1)*Soft,0));
			return Part>=1;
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
		if (Order==TEXT("chase")&&C)
		{
			if (Frame==1) {Before=PC->GetControlRotation();Pushed=FVector2D::ZeroVector;Press(PC,WWKey("Forward"),true);}
			const FVector Me=C->GetActorLocation(); FVector At; double Room=0;
			const bool bAny=C->Genesis&&Find(C->Genesis.Get(),Word(1),Me,At,Room);
			const double Left=bAny?FVector::Dist2D(At,Me)-Room:1e9;
			if (bAny&&Left>220&&Clock<Number(2,30)) {Goal=FRotator(-6,(At-Me).Rotation().Yaw,0);Turn(PC);return false;}
			Press(PC,WWKey("Forward"),false);
			What+=!bAny?FString(TEXT(" ?? there is none")):FString::Printf(TEXT("%s, %.1f m from it after %.1f s"),Left>220?TEXT(" ?? it got away"):TEXT(" : caught up"),Left/100,Clock);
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
		if (Drag>0) FPlatformProcess::Sleep(float(Drag/1000));
		if (Took>0) {++Frames;Sum+=Took;Worst=FMath::Max(Worst,Took);Slow+=Took>.1?1:0;}
		if (Watches.Num()) Look(Cast<AWWCharacter>(PC->GetPawn()),Took);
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
void WWWrote(const FString& Words,FVector2D From,FVector2D Size)
{
	if (!GXHand) return;
	if (GXScreenAt!=GFrameCounter) {GXOnScreen.Reset();GXScreenOn.Reset();GXScreenAt=GFrameCounter;}
	if (Words.IsEmpty()) return;
	GXScreenOn.Add(Size.X>0?FBox2D(From,From+Size):FBox2D(ForceInit));
	GXOnScreen.Add(Words.Replace(TEXT("\x04D8"),TEXT("\x018F"),ESearchCase::CaseSensitive)); // the twin of a letter the font lacks: WWHUD.cpp
}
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

#include "GenesisScene.h"
#include "GenesisSignal.h"
#include "GenesisPaint.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWHUD.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "CanvasItem.h"
#include "Components/AudioComponent.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "MediaPlayer.h"
#include "MediaTexture.h"
#include "Misc/App.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Engine/AssetManager.h"
#include "Sound/SoundWave.h"
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWScene
{
	struct FBeat {const TCHAR *Scene,*Kind,*Of,*Who;float Secs;const TCHAR* Words[3];};
	const FBeat Beats[]={
#include "GenesisScenes.inl"
	};
	constexpr int32 Many=UE_ARRAY_COUNT(Beats);
	const FLinearColor Bright(.93f,.92f,.89f); // the light behind the tower's door: an act named ..._White ends in it, and one named White_... comes out of it
	constexpr float Dims=.9f; // seconds a played scene takes to go dark
	bool Is(const TCHAR* A,const TCHAR* B) {return FCString::Strcmp(A,B)==0;}
	bool Waits(const FBeat& B) {return Is(B.Kind,TEXT("Press"))||Is(B.Kind,TEXT("Hold"))||Is(B.Kind,TEXT("Choose"));}
}
static FString GXBeatWords(const WWScene::FBeat& B) {return UGenesisSession::Written(B.Words[0],B.Words[1],B.Words[2]);}

void FGXScene::Seek(int32 I)
{
	using namespace WWScene;
	Ahead.Reset();Voices.Reset();
	if (I<0||I>=Many) return;
	AheadOf=Beats[I].Scene;
	for (;I<Many&&Is(Beats[I].Scene,*AheadOf);I++)
	{
		const auto& B=Beats[I];
		if (Is(B.Kind,TEXT("Act"))&&FCString::Strlen(B.Of))
		{
			FString Stage=TEXT("otaq"),Its;
			FString(B.Of).Split(TEXT("/"),&Stage,&Its);
			if (Room.IsOn(Stage)||Stage==Ahead) continue;
			if (!Ahead.IsEmpty()) break;
			Ahead=Stage;
		}
		else if (!Ahead.IsEmpty()&&(Is(B.Kind,TEXT("Line"))||Is(B.Kind,TEXT("Radio"))))
			if (const FString File=UGenesisSession::SpokenAt(B.Of);!File.IsEmpty()) Voices.AddUnique(FSoftObjectPath(File+TEXT(".")+FPackageName::GetShortName(File)));
	}
}
// The pictures of the next beats, what is heard in them and who speaks there come from the disk while this one is looked at: read at the cut itself they held the picture.
void FGXScene::Soon()
{
	using namespace WWScene;
	NextOf=At;
	TArray<FSoftObjectPath> All;
	auto Want=[&All](const FString& Path) {if (!Path.IsEmpty()&&FPackageName::DoesPackageExist(Path)) All.AddUnique(FSoftObjectPath(Path+TEXT(".")+FPackageName::GetShortName(Path)));};
	for (int32 I=FMath::Max(At+1,0);I<Many&&I<=At+6&&Is(Beats[I].Scene,*Name1);I++)
	{
		const auto& B=Beats[I];
		if (!FCString::Strlen(B.Of)) continue;
		if (Is(B.Kind,TEXT("Shot"))) {Want(FString(TEXT("/Game/Genesis/Film/Still_"))+B.Of);Want(FString(TEXT("/Game/Genesis/Film_"))+B.Of);}
		else if (Is(B.Kind,TEXT("Around"))) Want(FString(TEXT("/Game/"))+B.Of);
		else if (Is(B.Kind,TEXT("Line"))||Is(B.Kind,TEXT("Radio"))) Want(UGenesisSession::SpokenAt(B.Of));
	}
	NextUp=All.Num()?UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(All)):nullptr;
}
bool FGXScene::Fetch(const TCHAR* Name)
{
	using namespace WWScene;
	if (Plays()) return true;
	if (AheadOf!=Name) for (int32 I=0;I<Many;I++) if (Is(Beats[I].Scene,Name)) {Seek(I);break;}
	return AheadOf!=Name||Ahead.IsEmpty()||Room.Fetch(Ahead,Voices);
}
bool FGXScene::Play(const TCHAR* Name)
{
	using namespace WWScene;
	int32 First=INDEX_NONE;
	for (int32 I=0;I<Many&&First<0;I++) if (Is(Beats[I].Scene,Name)) First=I;
	if (First<0) return false;
	// -gxfromshot=H07: one part of it to be looked at (Ali, 29 December: the plane), without what comes before. The sound that is around it goes with it.
	static const FString From=[]{FString Shot;FParse::Value(FCommandLine::Get(),TEXT("gxfromshot="),Shot);return Shot;}();
	for (int32 I=From.IsEmpty()?Many:First;I<Many&&Is(Beats[I].Scene,Name);I++) if (Is(Beats[I].Kind,TEXT("Shot"))&&From==Beats[I].Of)
	{
		First=I>0&&Is(Beats[I-1].Kind,TEXT("Around"))?I-1:I;
		break;
	}
	static const bool bPressed=FParse::Param(FCommandLine::Get(),TEXT("gxsceneauto"));
	bAuto|=bPressed;
	Name1=Name;At=First-1;Drawn=0;bRaised=false;SkipFor=0;ShotFor=99;ShotLong=0;Raps=0;RapFor=-1;Pick=0;bWasDown=true;Ended=0;bWasHeld=false;
	Leave(); // one that begins while another room is still settling does not shut its own
	Seek(First);
	Close();Fade=1;
	Home.Hush();
	Home.bFilm=Home.bFilmOn=true;
	Home.FilmHush(true);
	UE_LOG(LogTemp,Display,TEXT("GENESIS scene %s begins"),Name);
	Next();
	return true;
}
void FGXScene::Close()
{
	for (auto* One:{&Player,&OldPlayer}) {if (*One) (*One)->Close();One->Reset();}
	Film.Reset();OldFilm.Reset();Now.Reset();Was.Reset();
	if (FilmFx.IsValid()) FilmFx->FadeOut(.15f,0);
	FilmFx.Reset();bFilmFx=bCut=bGoesOn=bRan=false;
}
void FGXScene::Picture(const FString& Id)
{
	const FWWStep Step1(TEXT("a scene: its film or picture is opened"));
	// What is not drawn yet leaves the picture before it standing: that is better than black in the middle of it. (H07x2: what a film goes on with after a key.)
	if (!Last.IsEmpty()&&(Now||Player)&&!FPackageName::DoesPackageExist(TEXT("/Game/Genesis/Film/Still_")+Id)
		&&!IFileManager::Get().FileExists(*(FPaths::ProjectContentDir()/TEXT("Movies")/Id+TEXT(".mp4"))))
	{
		UE_LOG(LogTemp,Display,TEXT("GENESIS scene %s: no picture %s, the one before it stays"),*Name1,*Id);
		return;
	}
	Was=Now;WasFor=NowFor;Now.Reset();NowFor=0;Fade=0;
	// The second half of a pair takes the place of the first in the same frame: it draws nearer from where that one was.
	if (Id.EndsWith(TEXT("_2"))&&Last==Id.LeftChop(1)+TEXT("1")) NowFor=WasFor;
	if (Id.Contains(TEXT("_d"))&&Last.LeftChop(1)==Id.LeftChop(1)) NowFor=WasFor; // and so does the same desk a day later
	const bool bRound=Id.EndsWith(TEXT("_loop")); // H27_loop: what goes round and round after H27, while he makes up his mind
	const bool bPair=(Id.EndsWith(TEXT("_2"))&&Last==Id.LeftChop(1)+TEXT("1"))||(bRound&&Last==Id.LeftChop(5));
	bGoesOn=(Id==TEXT("H08b")||Id.Contains(TEXT("x"),ESearchCase::CaseSensitive))&&Last.Left(3)==Id.Left(3); // H09x2 after H09_loop: the same film after the key, wherever the round was just then
	Last=Id;
	if (OldPlayer) OldPlayer->Close();
	OldPlayer=Player;OldFilm=Film;
	Player.Reset();Film.Reset();
	if (FilmFx.IsValid()&&!bPair) FilmFx->FadeOut(.15f,0);
	if (!bPair) {FilmFx.Reset();bFilmFx=false;}
	bRan=bCut=false;
	const FString File=FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir()/TEXT("Movies")/Id+TEXT(".mp4")),Still=TEXT("Still_")+Id;
	Now.Reset(LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Film/%s.%s"),*Still,*Still),nullptr,LOAD_NoWarn|LOAD_Quiet));
	if (IFileManager::Get().FileExists(*File))
	{
		Player.Reset(NewObject<UMediaPlayer>(GetTransientPackage()));
		Player->PlayOnOpen=true;
		if (bRound) Player->SetLooping(true);
		Film.Reset(NewObject<UMediaTexture>(GetTransientPackage()));
		Film->SetMediaPlayer(Player.Get());Film->UpdateResource();
		if (!Player->OpenFile(File)) {Player.Reset();Film.Reset();}
		else
		{
			bCut=!bPair&&!bGoesOn;
			if (auto* Wave=LoadObject<USoundBase>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Film_%s.Film_%s"),*Id,*Id),nullptr,LOAD_NoWarn|LOAD_Quiet))
			{
				bFilmFx=true;
				if (bRound) if (auto* Whole=Cast<USoundWave>(Wave)) Whole->bLooping=true;
				if (auto* Its=UGameplayStatics::SpawnSound2D(C,Wave,WWFx,1,0,nullptr,false,false)) {Its->bIsUISound=true;Its->SetPaused(true);FilmFx=Its;} // it begins with the first picture
			}
		}
	}
	if (!Now&&!Player) UE_LOG(LogTemp,Display,TEXT("GENESIS scene %s: no picture %s"),*Name1,*Id);
}
// To the stage of an act that is to be played instead of a picture: "Knock" is in Coast 4, "qayiq/Row" on the stage named qayiq. False: it is not in the game, and the picture tells it.
bool FGXScene::Enter(const FString& Of)
{
	const FWWStep Step1(TEXT("a scene: its room is opened"));
	FString Stage=TEXT("otaq"),Its;
	Of.Split(TEXT("/"),&Stage,&Its);
	if (Room.IsOn(Stage)) return true;
	if (!Room.Open(Stage)) return false;
	UE_LOG(LogTemp,Display,TEXT("GENESIS scene %s is played in %s"),*Name1,*Stage);
	UGameplayStatics::SetGamePaused(C,false); // bodies, light and the picture's memory of the last frame need a world that runs
	// A film's last picture stands before the stage until all of it can be drawn, and melts into it: the player is not to see where the one ends and the other begins (Ali, 29 December).
	const auto Its1=Player;const auto Its2=Film;
	const bool bFilmed=bRan&&Player&&Film&&!Its.StartsWith(TEXT("White"));
	if (bFilmed) {Player.Reset();Film.Reset();}
	Close();
	Stays=0;
	if (bFilmed) {OldPlayer=Its1;OldFilm=Its2;Stays=1;}
	if (auto* PC=Cast<APlayerController>(C->GetController());PC&&PC->PlayerCameraManager) PC->PlayerCameraManager->SetManualCameraFade(1,Its.StartsWith(TEXT("White"))?WWScene::Bright:FLinearColor::Black,false);
	bWhite=false;bSettles=true;
	Seek(At+1);
	return true;
}
// ---- he wakes
void FGXScene::Awake(const TCHAR* How)
{
	using namespace WWScene;
	auto* PC=Cast<APlayerController>(C->GetController());
	if (Is(How,TEXT("Dies"))) {bWeak=true;return;}
	if (!bHere)
	{
		auto* E=PC?C->GetWorld()->SpawnActor<ACameraActor>(C->Camera->GetComponentLocation(),C->Camera->GetComponentRotation()):nullptr;
		if (!E) return;
		Close();
		Eye=E;bHere=true;bWeak=false;HereFor=Calm=0;Glance=FVector2D::ZeroVector;
		auto* Lens=E->GetCameraComponent();
		Lens->SetConstraintAspectRatio(false);
		Lens->SetFieldOfView(C->Camera->FieldOfView);
		Lens->PostProcessSettings=C->Camera->PostProcessSettings;Lens->PostProcessBlendWeight=C->Camera->PostProcessBlendWeight; // the game's own picture, or it would change when he stands up
		UGameplayStatics::SetGamePaused(C,false); // the wind goes through the wood, and the light over his face
		C->SetActorHiddenInGame(true);
		PC->SetViewTarget(E);
		Home.Signal->LieBy(true); // before the look at it is worked out: it lies on the ground as that is there
		Home.LightHands(true); // in a new game nothing had asked for it yet: it came half a second after he was to be seen, and the radio stood black till then
		UGenesisSession::NearLight(E,Lens)->SetIntensity(Home.HandLit*FGXSignal::LiesLit); // his own is hidden with him; it is the same one, from the same place
		if (auto* Wave=LoadObject<USoundWave>(nullptr,TEXT("/Game/Genesis/Breath.Breath"),nullptr,LOAD_NoWarn|LOAD_Quiet))
		{
			Wave->bLooping=true;
			if (auto* Its=UGameplayStatics::SpawnSound2D(C,Wave,.42f*WWFx,.92f,0,nullptr,false,false)) {Its->bIsUISound=true;Its->FadeIn(2.5f,1.f);Lungs=Its;}
		}
		UE_LOG(LogTemp,Display,TEXT("GENESIS scene %s: he wakes on the island at %s"),*Name1,*C->GetActorLocation().ToCompactString());
	}
	EyeFrom=EyeIs;WayFrom=WayIs;TurnFor=0;
	if (Is(How,TEXT("Side")))
	{
		FRotator Way;
		Home.Rises(0,EyeTo,Way);WayTo=Way.Quaternion();TurnLong=2.9f; // from where he then gets up
	}
	else {EyeTo=EyeFrom=EyeIs=FVector(0,0,21);WayTo=WayFrom=WayIs=FRotator(66,-6,0).Quaternion();TurnLong=0;}
}
void FGXScene::HereTick(float Dt,APlayerController* PC,bool bLook)
{
	using namespace WWScene;
	auto* E=Eye.Get();
	if (!bHere||!E) return;
	HereFor+=Dt;TurnFor+=Dt;
	const double X=TurnLong>0?FMath::Clamp(double(TurnFor/TurnLong),0.,1.):1.,By=X*X*X*(X*(X*6-15)+10); // from rest to rest, as a head turns
	EyeIs=FMath::Lerp(EyeFrom,EyeTo,By);WayIs=FQuat::Slerp(WayFrom,WayTo,By);
	FVector2D Goes=FVector2D::ZeroVector;
	if (bLook&&PC->PlayerInput&&HereFor>6)
	{
		Goes=FVector2D(PC->PlayerInput->GetRawKeyValue(EKeys::MouseX),PC->PlayerInput->GetRawKeyValue(EKeys::MouseY))*UWWUserSettings::Get()->MouseSensitivity*2.;
		Goes+=FVector2D(PC->GetInputAnalogKeyState(EKeys::Gamepad_RightX),PC->GetInputAnalogKeyState(EKeys::Gamepad_RightY))*Dt*80;
		if (UWWUserSettings::Get()->bInvertY) Goes.Y=-Goes.Y;
	}
	Calm=Goes.SizeSquared()>.0004?0.f:Calm+Dt;
	const bool bLast=At+1>=Many||!Is(Beats[At+1].Scene,*Name1); // then he gets up, and out of just this look
	if (bLast) Goes=FVector2D::ZeroVector;
	Glance=FVector2D(FMath::Clamp(Glance.X+Goes.X,-34.,34.),FMath::Clamp(Glance.Y+Goes.Y,-20.,26.));
	if (bLast||Calm>2.2f) Glance=FMath::Vector2DInterpTo(Glance,FVector2D::ZeroVector,Dt,bLast?4.f:1.3f);
	// He breathes, and a head that lies on the ground is never quite still. Both are gone when he gets up.
	const float Still=bLast?1-FMath::SmoothStep(.2f,1.6f,Since):1;
	const FVector Breath(0,0,Still*.55*FMath::Sin(HereFor*1.75f));
	const FRotator Stirs(Still*(.5f*FMath::PerlinNoise1D(HereFor*.41f)+.22f*FMath::Sin(HereFor*1.75f-.5f)),Still*.6f*FMath::PerlinNoise1D(HereFor*.33f+17),Still*.5f*FMath::PerlinNoise1D(HereFor*.27f+31));
	const FQuat Faces=FRotator(0,C->GetActorRotation().Yaw,0).Quaternion();
	const FVector Feet=C->GetActorLocation()-FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	E->SetActorLocationAndRotation(Feet+Faces.RotateVector(EyeIs+Breath),Faces*WayIs*(FRotator(Glance.Y,Glance.X,0)+Stirs).Quaternion());
	// The eyes find the far first, then what is near: all is soft until they do.
	auto& View=E->GetCameraComponent()->PostProcessSettings;
	const float Sharp=FMath::SmoothStep(5.f,8.4f,HereFor),Near=FMath::SmoothStep(.35f,1.f,EyeTo.Equals(EyeFrom)?0.f:float(X));
	if (Sharp<1||Near>0)
	{
		View.bOverride_DepthOfFieldFocalDistance=View.bOverride_DepthOfFieldFstop=View.bOverride_DepthOfFieldSensorWidth=true;
		View.DepthOfFieldSensorWidth=36;
		View.DepthOfFieldFocalDistance=FMath::Lerp(FMath::Lerp(14.f,900.f,Sharp*Sharp),62.f,Near);
		View.DepthOfFieldFstop=bLast?FMath::Lerp(4.f,22.f,FMath::SmoothStep(.2f,1.8f,Since)):FMath::Lerp(1.4f,4.f,Sharp); // and nothing of it is left when he gets up
	}
	else View.bOverride_DepthOfFieldFocalDistance=View.bOverride_DepthOfFieldFstop=View.bOverride_DepthOfFieldSensorWidth=false;
	Home.Signal->LieBy(true,bWeak?.22f:1.f);
}
void FGXScene::HereEnds()
{
	if (!bHere) return;
	bHere=false;
	if (auto* PC=Cast<APlayerController>(C->GetController())) PC->SetViewTarget(C); // its own eye lies just there (LandHere)
	C->SetActorHiddenInGame(false);
	Home.LightHands(true); // or the radio would blink here
	if (Eye.IsValid()) Eye->Destroy();
	Eye.Reset();
	if (Lungs.IsValid()) Lungs->FadeOut(1.8f,0);
	Lungs.Reset();
	Home.FilmShut=-1;
}
// Two heavy lids: they open a slit, fall shut, open half way, and then for good; and once more they close when the head turns.
void FGXScene::Lids(FGXPaint& P,float W) const
{
	static const float Path[][2]={{0,0},{3.1f,0},{4.f,.17f},{4.35f,.15f},{4.75f,0},{5.2f,0},{6.2f,.46f},{6.7f,.42f},{6.95f,.04f},{7.1f,.04f},{8.f,1}};
	float Open=1;
	for (int32 I=0;I+1<int32(UE_ARRAY_COUNT(Path));I++) if (HereFor<Path[I+1][0]) {Open=FMath::Lerp(Path[I][1],Path[I+1][1],FMath::SmoothStep(Path[I][0],Path[I+1][0],HereFor));break;}
	if (TurnLong>0) Open*=1-FMath::SmoothStep(.35f,.5f,TurnFor)*(1-FMath::SmoothStep(.54f,.76f,TurnFor));
	if (Open>=1) return;
	// One bent band from edge to edge: in upright boxes it was a staircase.
	constexpr int32 Rows=72,Soft=7;
	const float High=1180*Open,Edge=30+150*Open;
	auto At1=[&](int32 I,bool bUpper,float In) // the lid's line at that part of the width; In: 0 where the black ends, 1 where nothing of it is left
	{
		const float X=float(I)/Rows*2-1,Bow=1-.42f*X*X;
		return FVector2D(double(I)*W/Rows,bUpper?540-.52f*High*Bow-Edge*(1-In):540+.48f*High*Bow+Edge*(1-In));
	};
	auto Dark=[](float In) {return FLinearColor(0,0,0,FMath::SmoothStep(0.f,1.f,1-In));};
	for (int32 I=0;I<Rows;I++) for (const bool bUpper:{true,false})
	{
		const double Out=bUpper?-1:1081;
		const FVector2D A=At1(I,bUpper,0),B=At1(I+1,bUpper,0);
		if (bUpper?FMath::Max(A.Y,B.Y)>0:FMath::Min(A.Y,B.Y)<1080) P.Pen.Quad(FVector2D(A.X,Out),FVector2D(B.X,Out),B,A,FLinearColor::Black,FLinearColor::Black);
		for (int32 N=0;N<Soft;N++) // the lashes' edge, out of the black
		{
			const float From1=float(N)/Soft,To1=float(N+1)/Soft;
			P.Pen.Quad(At1(I,bUpper,From1),At1(I+1,bUpper,From1),At1(I+1,bUpper,To1),At1(I,bUpper,To1),Dark(From1),Dark(To1));
		}
	}
	P.Pen.Flush();
	if (Open<.02f) P.Box(0,0,W,1080,FLinearColor::Black);
}
void FGXScene::Leave()
{
	HereEnds();
	const FWWStep Step1(TEXT("a scene: its room is shut"));
	bDims=bSettles=false;
	Stays=0;
	if (!Room.IsOpen()) return;
	Room.Shut();
	if (auto* PC=Cast<APlayerController>(C->GetController());PC&&PC->PlayerCameraManager) PC->PlayerCameraManager->StopCameraFade();
	UGameplayStatics::SetGamePaused(C,true);
	bRaised=false;
	if (Plays()) Seek(At+1); // after this film it may be the same room again: read at the cut it was .14 s, and the one after it had been fetched in its place
}
float FGXScene::FilmLeft(float Till) const // seconds until the film is so far; 0: it is there, or there is none and the still tells it
{
	if (Room.IsOpen()||!Player||!Film||(!bRan&&ShotFor>=2)) return 0;
	const float Is=bRan?float(Player->GetTime().GetTotalSeconds()):0;
	return Player->IsPlaying()||!bRan?FMath::Max(0.f,Till-Is):0;
}
void FGXScene::Silent() {if (Voice.IsValid()) Voice->FadeOut(.08f,0);Voice.Reset();Room.Say(FString(),FString());}
float FGXScene::Speak(const TCHAR* Id,const TCHAR* Who,bool bRadio)
{
	const FWWStep Step1(TEXT("a scene: a voice"));
	auto* Wave=FCString::Strlen(Id)?Home.Spoken(TEXT("Tale"),Id):nullptr;
	if (!Wave) {UE_LOG(LogTemp,Warning,TEXT("GENESIS voice: scene %s, nobody says %s"),*Name1,Id);return 0;}
	UE_LOG(LogTemp,Display,TEXT("GENESIS voice: scene %s, %s, %.1f s%s"),*Name1,Id,Wave->GetDuration(),bRadio?TEXT(", out of the receiver"):TEXT(""));
	const float Loud=WWScene::Is(Who,TEXT("Ali"))?UWWUserSettings::Get()->SelfVolume:WWTalk;
	if (auto* Its=Loud>0?UGameplayStatics::CreateSound2D(C,Wave,Loud):nullptr)
	{
		Its->bIsUISound=true; // the game stands still behind the scene
		if (bRadio) {Its->SetLowPassFilterEnabled(true);Its->SetLowPassFilterFrequency(3200);}
		Its->Play();Voice=Its;
		if (!bRadio) Room.Say(Id,Who);
	}
	return Wave->GetDuration();
}
void FGXScene::Next()
{
	using namespace WWScene;
	Silent();
	for (;;)
	{
		At++;Since=0;Held=0;bGrip=false;Pick=0;
		if (At>=Many||!Is(Beats[At].Scene,*Name1)) {Over();return;}
		const auto& B=Beats[At];
		const float Read=FMath::Max(1.9f,1.f+.062f*GXBeatWords(B).Len());
		const bool bMeets=Room.IsOpen()&&At+1<Many&&Is(Beats[At+1].Kind,TEXT("Act"))&&Is(Beats[At+1].Who,TEXT("@")); // what is played goes on: these words end where its next moment comes
		const bool bCutIn=At+1<Many&&Is(Beats[At+1].Who,TEXT("@film"))&&FilmLeft(Beats[At+1].Secs)>0;
		const float Meets=bMeets?FMath::Max(1.2f,Room.Left(Beats[At+1].Secs)):bCutIn?FMath::Max(1.2f,FilmLeft(Beats[At+1].Secs)):1000;
		if (Is(B.Kind,TEXT("Act"))) // Of: what they do now, Who: what goes round after it
		{
			if (Is(B.Who,TEXT("@film"))) {if (FilmLeft(B.Secs)<=0) continue;Long=FilmLeft(B.Secs);return;}
			if (!Room.IsOpen()) continue;
			if (Is(B.Who,TEXT("@"))) {Long=Room.Left(B.Secs);if (Long<=0) continue;return;} // until the act is so far
			const FString Its=FPaths::GetCleanFilename(B.Of);
			if (Its.Len()) bToWhite=Its.EndsWith(TEXT("_White"));
			const float Whole=Its.Len()?Room.Act(Its,B.Who):0; // no name: they go on, and only the words wait
			if (B.Secs==0) continue;
			Long=B.Secs<0?Whole:B.Secs;
			return;
		}
		if (Is(B.Kind,TEXT("Shot")))
		{
			if (At+1<Many&&Is(Beats[At+1].Kind,TEXT("Act"))&&!Is(Beats[At+1].Who,TEXT("@film"))&&(FCString::Strlen(Beats[At+1].Of)?Enter(Beats[At+1].Of):Room.IsOpen())) // it is played instead
			{
				if (!bSettles) continue;
				Long=1.6f;return;
			}
			bWhite=Room.IsOpen()&&bToWhite;
			Leave();
		}
		if (Is(B.Kind,TEXT("Shot"))) {Picture(B.Of);ShotFor=0;ShotLong=B.Secs;Long=1.1f;return;}
		if (Is(B.Kind,TEXT("Wake"))) {Awake(B.Of);if (B.Secs<=0) continue;Long=B.Secs;return;}
		if (Is(B.Kind,TEXT("Black"))&&Room.IsOpen()) // what is played goes dark first, and is left when nothing of it is to be seen any more
		{
			if (auto* PC=Cast<APlayerController>(C->GetController());PC&&PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(0,1,WWScene::Dims,FLinearColor::Black,false,true);
			bDims=true;Long=FMath::Max(.6f,B.Secs)+WWScene::Dims;
			return;
		}
		if (Is(B.Kind,TEXT("Black"))) {Leave();Was=Now;WasFor=NowFor;Now.Reset();NowFor=0;Fade=0;{TStrongObjectPtr<UTexture2D> Kept=Was;Close();Was=Kept;}Long=FMath::Max(.6f,B.Secs);return;}
		if (Is(B.Kind,TEXT("Sound"))) {if (!bFilmFx&&(!Room.IsOpen()||Room.IsOn(TEXT("otaq")))) Home.Signal->Beep(B.Of,B.Secs);continue;} // the later stages' acts bring every sound with them
		if (Is(B.Kind,TEXT("Around")))
		{
			if (Around.IsValid()) Around->FadeOut(1.2f,0);
			Around.Reset();
			if (auto* Wave=FCString::Strlen(B.Of)?LoadObject<USoundWave>(nullptr,*FString::Printf(TEXT("/Game/%s.%s"),B.Of,*FPaths::GetCleanFilename(B.Of)),nullptr,LOAD_NoWarn|LOAD_Quiet):nullptr)
			{
				Wave->bLooping=true;
				if (auto* Its=UGameplayStatics::SpawnSound2D(C,Wave,B.Secs*WWFx,1,0,nullptr,false,false)) {Its->bIsUISound=true;Its->FadeIn(1.2f,1.f);Around=Its;}
			}
			continue;
		}
		if (const bool bRadio=Is(B.Kind,TEXT("Radio"));bRadio||Is(B.Kind,TEXT("Line")))
		{
			const float Said=Speak(B.Of,B.Who,bRadio);
			Long=Said>0?FMath::Max(Said+.1f,FMath::Min(FMath::Max(Said+.55f,Read*.6f),Meets)):FMath::Min(Read+.35f,Meets);
			return;
		}
		Long=Waits(B)?-1:FMath::Min(Meets,Is(B.Kind,TEXT("Read"))?FMath::Max(B.Secs,GXBeatWords(B).IsEmpty()?0.f:Read):Is(B.Kind,TEXT("Wait"))||Is(B.Kind,TEXT("Title"))?B.Secs:Read+.35f);
		return;
	}
}
void FGXScene::Over()
{
	Leave();
	Ahead.Reset();AheadOf.Reset();Voices.Reset();NextUp.Reset();NextOf=-2;
	const FString Done=Name1;
	const int32 Chosen=Ended>0?int32(Ended)-1:0;
	Name1.Reset();
	Silent();
	if (Around.IsValid()) Around->FadeOut(1.5f,0);
	Around.Reset();
	Close();
	UE_LOG(LogTemp,Display,TEXT("GENESIS scene %s over"),*Done);
	if (Done==TEXT("giris")) {Home.FilmAt=1;Home.EndFilm();}
	else
	{
		Home.bFilm=Home.bFilmOn=false;
		if (GEngine&&GEngine->GameViewport) GEngine->GameViewport->bDisableWorldRendering=false;
		UWWUserSettings::Get()->GenRests(false);
		Home.FilmHush(false);
	}
	Home.Signal->SceneOver(Done,Chosen);
}
// To the next thing that cannot be left out, or to the end.
void FGXScene::Skip()
{
	using namespace WWScene;
	for (int32 I=At+1;I<Many&&Is(Beats[I].Scene,*Name1);I++) if (Is(Beats[I].Kind,TEXT("Choose"))) {At=I-1;Next();return;}
	if (Is(Beats[At].Kind,TEXT("Choose"))) return;
	Over();
}
bool FGXScene::Down(APlayerController* PC,FName Key) const
{
	if (Key=="Letgo") Key="Take";
	return PC->IsInputKeyDown(WWKey(Key))||(Key=="Take"&&(PC->IsInputKeyDown(EKeys::LeftMouseButton)||PC->IsInputKeyDown(EKeys::Enter)));
}
void FGXScene::PressTick(float Dt,APlayerController* PC)
{
	using namespace WWScene;
	const auto& B=Beats[At];
	const FName Key(B.Of);
	const bool bLate=B.Secs>0&&Is(B.Kind,TEXT("Press"))&&Since>B.Secs,bHelp=bAuto&&Since>.7f;
	if (Is(B.Kind,TEXT("Choose")))
	{
		const bool bUp=PC->IsInputKeyDown(EKeys::Up)||PC->IsInputKeyDown(EKeys::Left)||PC->IsInputKeyDown(WWKey("Forward"))||PC->IsInputKeyDown(EKeys::One);
		const bool bDn=PC->IsInputKeyDown(EKeys::Down)||PC->IsInputKeyDown(EKeys::Right)||PC->IsInputKeyDown(WWKey("Back"))||PC->IsInputKeyDown(EKeys::Two);
		if (bUp||bDn) {if (Pick!=(bUp?1:2)) C->Sound(C->UiMove,.4f);Pick=bUp?1:2;}
		const bool bDown=Down(PC,"Take");
		if (Pick&&Since>.8f&&((bDown&&!bWasDown)||bHelp)) {Ended=Pick;C->Sound(C->UiSelect,.6f);bWasDown=true;Next();return;}
		if (bHelp&&!Pick) Pick=Helped;
		bWasDown=bDown;
		return;
	}
	const bool bDown=Down(PC,Key);
	if (Key=="Letgo")
	{
		// He has to be holding it, and to open his hand himself.
		if (bDown) bGrip=true;
		if ((bGrip&&!bDown)||bLate||bHelp) {bWasDown=bDown;Next();return;}
	}
	else if (Is(B.Kind,TEXT("Hold")))
	{
		if (!bGrip&&(bDown||bHelp||Since>14)) // Who: what his hand does while he holds, and what goes round after it
		{
			bGrip=true;
			FString Does,After;
			if (Room.IsOpen()&&FString(B.Who).Split(TEXT("|"),&Does,&After)) Room.Act(Does,After);
		}
		if (bDown||bHelp||Since>14) Held+=Dt; else Held=FMath::Max(0.f,Held-Dt*.8f);
		if (Held>=B.Secs) {C->Sound(C->UiSelect,.4f);bWasDown=bDown;Next();return;}
	}
	else if (((bDown&&!bWasDown)||bLate||bHelp)&&RapFor<0)
	{
		if (Key=="Knock")
		{
			RapFor=0;Raps=0;RapLong=0;
			const bool bSeen=Room.IsOpen()&&Room.Has(TEXT("Knock"));
			const float Its=bSeen?Room.Act(TEXT("Knock"),Room.Has(TEXT("Quiet_Loop"))?TEXT("Quiet_Loop"):TEXT("")):0;
			if (bSeen&&!Room.IsOn(TEXT("otaq"))) RapLong=Its; // there the act brings its own two knocks, and the scene goes on when it is over
		}
		else {C->Sound(C->PickSounds,.5f);bWasDown=bDown;Next();return;}
	}
	bWasDown=bDown;
}
void FGXScene::Say(AWWHUD& H,float W,const FString& Who,const FString& Words) const
{
	int32 Cut=-1;
	const float Z=UWWUserSettings::Get()->Letters();
	if (Words.Len()*Z>78) for (int32 I=0;I<Words.Len();I++) if (Words[I]==' '&&(Cut<0||FMath::Abs(I-Words.Len()/2)<FMath::Abs(Cut-Words.Len()/2))) Cut=I;
	if (!Who.IsEmpty()) H.Middle(Who,W/2,Cut<0?896:864,GXC::Copper,1.05f);
	if (Cut<0) H.Middle(Words,W/2,934,FLinearColor::White,1.5f*Z);
	else {H.Middle(Words.Left(Cut),W/2,902,FLinearColor::White,1.5f*Z);H.Middle(Words.Mid(Cut+1),W/2,942,FLinearColor::White,1.5f*Z);}
}
// The word for a key stands by the thing it is for, as long as that is before his eyes. Else it stands at the foot, and beside whoever stands there: over Nigar's scarf it was in the way of both.
bool FGXScene::Beside(AWWHUD& H,float W,float K,float Wide,float Dt,FVector2D& Out)
{
	auto* PC=Cast<APlayerController>(C->GetController());
	const FVector2D Foot(W/2-Wide/2,934);
	Out=Foot;
	if (!Live()||!PC||!PC->PlayerCameraManager) {Spot=SpotOf=-1;return false;}
	const FVector Right=PC->PlayerCameraManager->GetCameraRotation().RotateVector(FVector::RightVector);
	TArray<FVector> Its,Them; // Them: X and Y on the screen, Z how far around it they reach
	Room.Around(Its);
	for (const FVector& One:Its)
	{
		const FVector At1=H.Project(One),By=H.Project(One+Right*17);
		if (At1.Z>0) Them.Add(FVector(At1.X/K,At1.Y/K,FMath::Abs(By.X-At1.X)/K));
	}
	FVector2D Spots[]={Foot,Foot,FVector2D(W*.25f-Wide/2,934),FVector2D(W*.75f-Wide/2,934),FVector2D(FMath::Max(60.f,W*.12f-Wide/2),934),FVector2D(FMath::Min(W-60-Wide,W*.88f-Wide/2),934)}; // the last two: when her elbows reach the quarters
	bool bFits[]={false,true,true,true,true,true};
	constexpr int32 Places=UE_ARRAY_COUNT(Spots);
	if (FVector Thing;Room.Asked(Thing))
	{
		const FVector At1=H.Project(Thing);
		Spots[0]=FVector2D(At1.X/K-Wide/2,At1.Y/K);
		bFits[0]=At1.Z>0&&Spots[0].X>80&&Spots[0].X+Wide<W-80&&Spots[0].Y>140&&Spots[0].Y<930;
	}
	int32 Best=-1;
	for (int32 I=0;I<Places;I++)
	{
		if (bFits[I]) for (const FVector& One:Them)
		{
			const FVector2D Near(FMath::Clamp(One.X,Spots[I].X-16,Spots[I].X+Wide+16),FMath::Clamp(One.Y,Spots[I].Y-28,Spots[I].Y+28));
			if (FVector2D::DistSquared(Near,FVector2D(One.X,One.Y))<One.Z*One.Z) {bFits[I]=false;break;}
		}
		if (bFits[I]&&Best<0) Best=I;
	}
	if (Best<0) Best=1; // she fills the picture
	if (SpotOf!=At) {SpotOf=At;Spot=Best;SpotFor=0;Slides=FVector2D::ZeroVector;}
	SpotFor=Best==Spot?0.f:SpotFor+Dt;
	if (SpotFor>(bFits[Spot]?.7f:.12f)) {Slides+=Spots[Spot]-Spots[Best];if (Slides.Size()>700) Slides=FVector2D::ZeroVector;Spot=Best;SpotFor=0;} // not for every step she takes
	Slides=FMath::Vector2DInterpTo(Slides,FVector2D::ZeroVector,Dt,9);
	Out=Spots[Spot]+Slides;
	return Spot==0;
}
void FGXScene::Draw(AWWHUD& H,float W,float K)
{
	using namespace WWScene;
	using namespace GXC;
	auto* PC=Cast<APlayerController>(C->GetController());
	if (!Live()) H.DrawRect(bWhite?Bright:FLinearColor::Black,0,0,W*K,1080*K);
	if (!PC||!Plays()) return;
	const double Clock=FApp::UseFixedTimeStep()?FApp::GetCurrentTime():FPlatformTime::Seconds(); // filmed picture by picture it goes by the film, not by how long a picture takes to write
	const bool bHeld=C->bMenu; // the menu stands over it
	const float Dt=Drawn>0&&!bHeld?FMath::Clamp(float(Clock-Drawn),0.f,.1f):0;
	if (bHeld!=bWasHeld)
	{
		bWasHeld=bHeld;
		for (auto* One:{Voice.Get(),Around.Get(),bRan?FilmFx.Get():nullptr}) if (One) One->SetPaused(bHeld);
		if (Player) {if (bHeld) Player->Pause(); else Player->Play();}
		if (!bHeld) bWasDown=true; // the click that shut the menu gives no answer in the scene
	}
	if (Drawn>0&&!bRaised) {const FWWStep Step1(TEXT("a scene: a finer picture is made ready"));bRaised=true;UWWUserSettings::Get()->Rise();} // the black is on the screen: a finer picture may be made ready behind it
	Drawn=Clock;
	if (GEngine&&GEngine->GameViewport) GEngine->GameViewport->bDisableWorldRendering=UWWUserSettings::Get()->GenRests(!Live())&&!Live();
	{const FWWStep Step1(TEXT("a scene: its room moves"));Room.Tick(Dt,PC,!bHeld);HereTick(Dt,PC,!bHeld);}
	if (!Ahead.IsEmpty()) {const FWWStep Step1(TEXT("a scene: the next room is fetched"));Room.Fetch(Ahead,Voices);} // the next room comes from the disk while this one, or the film before it, is looked at
	if (NextOf!=At) {const FWWStep Step1(TEXT("a scene: the next beats are fetched"));Soon();}
	Since+=Dt;ShotFor+=Dt;NowFor+=Dt;WasFor+=Dt;
	if (bDims&&Since>=WWScene::Dims) Leave();
	if (bSettles&&Since>(Stays>0?1.f:.12f)&&(Since>=1.5f||Room.Settled())) // nobody moves or speaks before every piece can be drawn: the glasses came a moment after the table
	{
		bSettles=false;
		if (PC->PlayerCameraManager&&Stays>0) PC->PlayerCameraManager->StopCameraFade(); // the film's last picture stands before it
		else if (PC->PlayerCameraManager) PC->PlayerCameraManager->StartCameraFade(1,0,1.1f,PC->PlayerCameraManager->FadeColor); // out of the light, or out of the dark
		Next();
		if (!Plays()) return;
	}
	const bool bRuns=Player&&Film&&Player->IsReady()&&Player->GetTime().GetTotalSeconds()>.01;
	const bool bOpens=Player&&Film&&!bRuns&&!bRan&&ShotFor<2; // the last picture stands until the film moves
	if (bRuns&&!bRan) {bRan=true;ShotFor=0;if (FilmFx.IsValid()) FilmFx->SetPaused(bHeld);}
	if (!bOpens) Fade=FMath::Min(1.f,Fade+Dt/(bCut?.05f:bGoesOn?.3f:.9f));
	if (RapFor>=0)
	{
		const float Old=RapFor;
		RapFor+=Dt;
		const float Lifts=Room.IsOpen()&&Room.Has(TEXT("Knock"))?.84f:0; // in the room his hand comes up first
		if (RapLong<=0) for (const float T:{.01f,.33f}) if (Old<T+Lifts&&RapFor>=T+Lifts) Home.Signal->Beep(TEXT("Signal_knock"),.8f,T>.1f?1.03f:1.f);
		if (RapFor>=(RapLong>0?RapLong:1.1f+Lifts*.9f)) {RapFor=-1;Next();if (!Plays()) return;}
	}

	// The pictures: the new one comes through the last, and both draw nearer slowly.
	auto Lay=[&](UTexture* T,float For,float Seen,bool bMoves)
	{
		if (!T||Seen<=0) return;
		const float Whole=FMath::Max(W,1920.f),More=bMoves?0.f:Whole*.05f*(1-FMath::Exp(-For/18)),Wide=Whole+More;
		// It grows about its middle, but where something stands by an edge (the clock by the right one, the kettle in her hand and the glasses by the lower) that edge stays.
		const FString Its=T->GetName();
		const float AtX=Its==TEXT("Still_H04")||Its==TEXT("Still_H05a")?1.f:.5f,AtY=Its==TEXT("Still_H01b")||Its==TEXT("Still_H04")||Its.StartsWith(TEXT("Still_H05"))?1.f:.5f;
		H.DrawTexture(T,((W-Whole)/2-More*AtX)*K,((1080-Whole*9/16)/2-More*9/16*AtY)*K,Wide*K,Wide*9/16*K,0,0,1,1,FLinearColor(1,1,1,Seen),BLEND_Translucent);
	};
	const float In=FMath::SmoothStep(0.f,1.f,Fade);
	if (Stays>0)
	{
		if (!bSettles) Stays=FMath::Max(0.f,Stays-Dt/.9f);
		Lay(OldFilm.Get(),0,FMath::SmoothStep(0.f,1.f,Stays),true);
	}
	else if (In<1&&OldFilm) Lay(OldFilm.Get(),WasFor,Now||Player?1:1-In,true);
	else if (OldPlayer) {OldPlayer->Close();OldPlayer.Reset();OldFilm.Reset();}
	if (In<1&&!OldFilm) Lay(Was.Get(),WasFor,Now||Player?1:1-In,false);
	if (!bRuns&&!bOpens) Lay(Now.Get(),NowFor,In,false); // the still, where the film will not run
	if (bRuns) Lay(Film.Get(),NowFor,In,true);
	if (In>=1&&(Now||Player)) bWhite=false;

	const auto& B=Beats[At];
	const FString Words=GXBeatWords(B);
	FGXPaint P(H,W,K);
	if (bHere) Lids(P,W);
	if (bHeld) {}
	else if (Waits(B)) PressTick(Dt,PC);
	else if (Since>=(WWScene::Is(B.Who,TEXT("@film"))?Since+FilmLeft(B.Secs)-.01f:Long))
	{
		// The next picture waits until this one has been seen.
		const int32 N=At+1;
		const bool bTurns=N<Many&&Is(Beats[N].Scene,*Name1)&&(Is(Beats[N].Kind,TEXT("Shot"))||Is(Beats[N].Kind,TEXT("Black")));
		if (!bTurns||ShotFor>=ShotLong||!(Now||Player)||bAuto) Next();
	}
	if (!Plays()) return;
	if (&B!=&Beats[At]) return; // the new beat is drawn from the next frame on

	const bool bAsks=(Is(B.Kind,TEXT("Press"))||Is(B.Kind,TEXT("Hold")))&&!Words.IsEmpty()&&RapFor<0;
	FString Key,Does;
	float Wide=0;
	FVector2D Place=FVector2D::ZeroVector;
	bool bThere=false;
	if (bAsks)
	{
		const bool bGo=FCString::Strcmp(B.Of,TEXT("Letgo"))==0;
		Key=WWKeySays(bGo?FName("Take"):FName(B.Of));
		Does=bGo&&!bGrip?UGenesisSession::Written(TEXT("Basılı saxla"),TEXT("Hold it down"),TEXT("Basılı tut")):Is(B.Kind,TEXT("Hold"))?UGenesisSession::Written(TEXT("Basılı saxla: "),TEXT("Hold: "),TEXT("Basılı tut: "))+Words:Words;
		Wide=FMath::Max(40.f,P.Long(Key,24,TEXT("SemiBold"))+22)+14+P.Long(Does,26);
		bThere=Beside(H,W,K,Wide,Dt,Place);
	}
	const float Z=UWWUserSettings::Get()->Letters();
	auto Heard=[&](const FString& Its) {P.Ground(W/2,P.Long(Its,25*Z)/2,927,934+34*Z);H.Middle(Its,W/2,934,Text,1.35f*Z);}; // what is heard and not said: thin and grey, it was lost over a coat in the light
	// A soft dark foot under the words, so that they are read over any picture.
	const bool bFoot=Is(B.Kind,TEXT("Line"))||(Live()&&Is(B.Kind,TEXT("Title")))||Is(B.Kind,TEXT("Radio"))||Is(B.Kind,TEXT("Cap"))||((Is(B.Kind,TEXT("Press"))||Is(B.Kind,TEXT("Hold")))&&!bThere)||(Is(B.Kind,TEXT("Read"))&&!Words.IsEmpty());
	if (bFoot&&(Now||Player||Live())) for (int32 I=0;I<144;I++) P.Box(0,800+I*2,W,2,FLinearColor(0,0,0,.612f*(I+1)/144));   // thin, or their edges are seen on a white plate
	if (Since<Long||Long<0)
	{
		if (Is(B.Kind,TEXT("Line"))) Say(H,W,Home.Called(B.Who),Words);
		else if (Is(B.Kind,TEXT("Radio"))) Say(H,W,Home.Called(B.Who)+TEXT("   /   ")+UGenesisSession::Written(TEXT("radio"),TEXT("radio"),TEXT("telsiz")),Words);
		else if (Is(B.Kind,TEXT("Read"))) Say(H,W,FString(),Words); // at the foot: in the middle it lay over the writing itself (T182)
		else if (Is(B.Kind,TEXT("Cap"))) Heard(Words);
		else if (Is(B.Kind,TEXT("Title")))
		{
			const float Seen=FMath::Min(FMath::Clamp(Since/.5f,0.f,1.f),FMath::Clamp((Long-Since)/.5f,0.f,1.f));
			const TArray<FString> Rows=P.Lines(Words,Words.Len()<14?64.f:34.f,1300);
			const float Px=Words.Len()<14?64:34,Mid=Live()?884:540; // played in its room it stands at the foot: in the middle it lay over his face
			if (!Live()&&(Now||Player)) P.Box(0,Mid-Rows.Num()*Px*.7f-46,W,Rows.Num()*Px*1.4f+92,FLinearColor(0,0,0,.5f*Seen));
			for (int32 I=0;I<Rows.Num();I++) P.Write(Rows[I],W/2,Mid+(I-.5f*(Rows.Num()-1))*Px*1.4f,Px,FLinearColor(Text.R,Text.G,Text.B,Seen),TEXT("SemiBold"),1);
		}
	}
	if (bAsks)
	{
		if (bThere||Spot>1) P.Box(Place.X-14,Place.Y-28,Wide+28,56,FLinearColor(0,0,0,.42f)); // no dark foot there, or she stands in it
		const float Off=P.Cap(Key,Place.X,Place.Y,false,40),Mid=float(Place.X)+Wide/2,Under=float(Place.Y)+42;
		P.Write(Does,Place.X+Off+14,Place.Y,26,Text);
		if (Is(B.Kind,TEXT("Hold"))) {P.Box(Mid-150,Under,300,6,FLinearColor(1,1,1,.18f));P.Box(Mid-150,Under,300*FMath::Clamp(Held/B.Secs,0.f,1.f),6,Copper);}
	}
	if (RapFor>=0&&(RapLong<=0||RapFor>.8f)) Heard(UGenesisSession::Written(TEXT("(iki zərbə)"),TEXT("(two knocks)"),TEXT("(iki vuruş)")));
	if (Is(B.Kind,TEXT("Choose")))
	{
		FString One,Two;
		Words.Split(TEXT("|"),&One,&Two);
		// The left one by the fire's left, the right one before the boat: between them the fire burns and Cavidan sits (scene 27's own list of places).
		const TArray<FString> Rows[]={P.Lines(One,26,300),P.Lines(Two,26,300)};
		const float High=FMath::Max(Rows[0].Num(),Rows[1].Num())*34+34;
		for (int32 I=0;I<2;I++)
		{
			const float Left=(I?1400:230)*W/1920-200,Mid=1036-High/2;
			const bool bThis=Pick==I+1;
			P.Box(Left,Mid-High/2,400,High,bThis?Hex(0x182126,.9f):FLinearColor(0,0,0,.62f));P.Box(Left,Mid-High/2,bThis?6:3,High,bThis?Copper:Hex(0x6D8085));
			P.Cap(FString::FromInt(I+1),Left+20,Mid);
			for (int32 R=0;R<Rows[I].Num();R++) P.Write(Rows[I][R],Left+76,Mid+(R-.5f*(Rows[I].Num()-1))*34,26,Text,bThis?TEXT("SemiBold"):nullptr);
		}
		if (Pick) P.Write(WWKeySays("Take")+UGenesisSession::Written(TEXT("   seç"),TEXT("   choose"),TEXT("   seç")),W/2+20,1014,18,Text,nullptr,1);
		else P.Write(TEXT("1  /  2")+UGenesisSession::Written(TEXT("   birini işarələ"),TEXT("   mark one of them"),TEXT("   birini işaretle")),W/2+20,1014,18,Smoky,nullptr,1); // E did nothing before that, and no word said why
	}

	// Nothing leads past it (Ali, 28 December): the whole story is to be understood. Only a test may, -gxsceneskip: Escape held.
	static const bool bMayPass=FParse::Param(FCommandLine::Get(),TEXT("gxsceneskip"));
	SkipFor=bMayPass&&PC->IsInputKeyDown(EKeys::Escape)?SkipFor+Dt:0;
	if (SkipFor>1.2f) {SkipFor=0;Skip();}
}
FString FGXScene::Where() const
{
	return Plays()?FString::Printf(TEXT("scene %s, beat %d (%s %s), %.1f s: %s %s"),*Name1,At,WWScene::Beats[At].Kind,WWScene::Beats[At].Of,Since,*GXBeatWords(WWScene::Beats[At]),*Room.Where()):FString();
}
#undef GX

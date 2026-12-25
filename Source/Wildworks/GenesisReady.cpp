// The last part of the way into the world: the land and the camp are there, the picture is not yet. A computer that opens the game for the first time makes hundreds of shaders
// the moment something is first seen, and reads textures and shapes from the disk; all of it used to happen under the player's hands. Now it happens behind the loading picture:
// the eye is turned once round, everything round the camp is drawn, and the picture goes when nothing is on the way any more and the frames come evenly.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWSettings.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/PlayerController.h"
#include "PipelineStateCache.h"
#include "UObject/UObjectGlobals.h"

namespace WWReady
{
	constexpr int32 Ways=6;            // so many looks round, sixty degrees apart
	constexpr double Longest=150,      // seconds; a slow processor with no shader made yet
		Idle=25,                        // no longer than this when no shader is on the way
		MayPass=10;                     // from then on Enter goes in at once
	bool bRests=false;                  // the title's world does

	void Rest(bool bNow)
	{
		bRests=bNow;
		if (GEngine&&GEngine->GameViewport) GEngine->GameViewport->bDisableWorldRendering=bNow;
	}
	// A standing picture needs no thousand frames a second. The player's own limit comes back with the world.
	void Limit(bool bNow)
	{
		auto* Most=IConsoleManager::Get().FindConsoleVariable(TEXT("t.MaxFPS"));
		const float Own=UWWUserSettings::Get()->GetFrameRateLimit(),Want=!bNow?Own:Own>0?FMath::Min(Own,120.f):120.f;
		if (Most&&!FMath::IsNearlyEqual(Most->GetFloat(),Want)) Most->SetWithCurrentPriority(Want);
	}
}

// The program has just begun. The engine makes the shaders ready that every picture needs, some thousands on a computer that sees the game for the first time or has a new driver, and until then
// the title waits behind the loading picture. Once for each start; on later ones the driver has them and it is over in a moment.
void UGenesisSession::Opening()
{
	static bool bOver=false;
	if (bOver||Title!=1) {bOpens=false;return;}
	auto* PC=Cast<APlayerController>(C->GetController());
	const double Now1=FPlatformTime::Seconds();
	const int32 Left=WWDiary::Shaders();
	if (!bOpens)
	{
		bOpens=true;
		ReadyFrom=ReadyLast=ReadyMoved=Now1;ReadyMean=.05;ReadyCalm=ReadyMost=0;
		PipelineStateCache::PrecachePSOsBoostToHighestPriority(true);
	}
	const double Took=Now1-ReadyLast,Been=Now1-ReadyFrom;
	ReadyLast=Now1;
	if (Left!=ReadyLeft) ReadyMoved=Now1;
	ReadyLeft=Left;ReadyMost=FMath::Max(ReadyMost,Left);
	ReadyCalm=bPlaced&&Left==0&&GetNumAsyncPackages()==0&&Took<ReadyMean*1.7+.012?ReadyCalm+1:0;
	ReadyMean=FMath::Lerp(ReadyMean,FMath::Min(Took,.3),.12);
	const bool bPass=Been>WWReady::MayPass&&PC&&PC->WasInputKeyJustPressed(EKeys::Enter);
	if ((ReadyCalm<12||Been<1.5)&&!bPass&&Been<WWReady::Longest&&(Been<WWReady::Idle||Now1-ReadyMoved<WWReady::Idle/2)) return;
	PipelineStateCache::PrecachePSOsBoostToHighestPriority(false);
	bOver=true;bOpens=false;ReadyFrom=0;
	WWNote(TEXT("the title is open after %.1f s behind the loading picture%s; at most %d shaders on the way at once, a frame takes %.0f ms"),Been,bPass?TEXT(", the player did not want to wait"):TEXT(""),ReadyMost,ReadyMean*1000);
}

// On the title a painted picture covers the whole screen, and the world behind it was drawn all the same: with everything at Cinematic an RTX 5060 Ti with 8 GB gave three frames a second there
// (a player's log, 0.9.5), and the menu hardly answered.
void UGenesisSession::TitleRests()
{
	const bool bNow=Title>0&&Title!=9&&!C->bOwuiOpen&&!C->GetWorld()->GetMapName().EndsWith(TEXT("ElectricDreams_Env"));
	Opening();
	static bool bHeard=false;
	if (bNow&&!bHeard) FCoreUObjectDelegates::PreLoadMapWithContext.AddLambda([](const FWorldContext&,const FString&) {UWWUserSettings::Get()->GenRests(false);WWReady::Rest(false);WWReady::Limit(false);}); // whatever comes next is drawn
	bHeard|=bNow;
	if (bNow!=WWReady::bRests&&(UWWUserSettings::Get()->GenRests(bNow)||!bNow)) // back from play it takes some frames
	{
		WWReady::Rest(bNow);
		if (!bNow) WWReady::Limit(false);
		WWNote(TEXT("the world behind the title %s"),bNow?TEXT("is not drawn"):TEXT("is drawn again"));
	}
	if (bNow) WWReady::Limit(true); // every frame: the settings page writes its own
	if (Title==1&&UWWUserSettings::Get()->bRefitted)
	{
		UWWUserSettings::Get()->bRefitted=false;
		Feedback(Tr(TEXT("Qrafika videokartına uyğunlaşdırıldı. İstəsən, Ayarlar, Qrafika-dan dəyiş"),TEXT("The graphics now fit your card. You can change them in Settings, Graphics"),TEXT("Grafik ekran kartına uyarlandı. İstersen Ayarlar, Grafik'ten değiştir")));
		ToastTime=15;
	}
}

bool UGenesisSession::Ready(float Dt)
{
	auto* PC=Cast<APlayerController>(C->GetController());
	const double Now1=FPlatformTime::Seconds();
	const int32 Left=WWDiary::Shaders();
	if (!ReadyFrom)
	{
		ReadyFrom=ReadyLast=ReadyMoved=Now1;
		ReadyView=PC?PC->GetControlRotation():FRotator::ZeroRotator;
		ReadyMean=.05;ReadyCalm=ReadyWay=ReadyMost=ReadySlow=0;
		if (!bGuest) {S->Simulate(.1f);UpdateVisuals();} // the machines wear what they wear at work
		WWNote(TEXT("the land is there; the picture is made ready, shaders on the way %d, packages %d"),Left,GetNumAsyncPackages());
	}
	const double Took=Now1-ReadyLast,Been=Now1-ReadyFrom;
	ReadyLast=Now1;
	if (Left!=ReadyLeft) ReadyMoved=Now1;
	ReadyLeft=Left;ReadyMost=FMath::Max(ReadyMost,Left);
	// Even: no frame much longer than the ones before it. A slow computer has long frames all the time and is ready all the same.
	const bool bEven=Left==0&&GetNumAsyncPackages()==0&&Took<ReadyMean*1.7+.012;
	ReadyMean=FMath::Lerp(ReadyMean,FMath::Min(Took,.3),.12);
	ReadyCalm=bEven?ReadyCalm+1:0;
	// Where the picture crawls though nothing is on the way, it is made simpler here already, not under the player's hands.
	ReadySlow=Left==0&&GetNumAsyncPackages()==0&&ReadyMean>.09?ReadySlow+1:0;
	if (ReadySlow>=20&&UWWUserSettings::Get()->Simpler())
	{
		ReadySlow=ReadyCalm=ReadyWay=0;ReadyMoved=Now1;
		PipelineStateCache::PrecachePSOsBoostToHighestPriority(true);
	}
	WeatherTick(Dt); // the hour's light and the weather, not the ones the map was saved with
	const bool bTurns=PC&&!bFilm&&Intro<=0; // the film and the waking have a camera of their own
	if (ReadyCalm>=(ReadyWay==0||ReadyWay>=WWReady::Ways||!bTurns?12:4)&&ReadyWay<=WWReady::Ways)
	{
		ReadyCalm=0;
		ReadyWay=bTurns?ReadyWay+1:WWReady::Ways+1;
	}
	if (bTurns) PC->SetControlRotation(ReadyWay>0&&ReadyWay<WWReady::Ways?FRotator(-6,ReadyView.Yaw+360./WWReady::Ways*ReadyWay,0):ReadyView);
	const bool bPass=Been>WWReady::MayPass&&PC&&PC->WasInputKeyJustPressed(EKeys::Enter);
	const TCHAR* Why=ReadyWay>WWReady::Ways?TEXT("all of it is there"):bPass?TEXT("the player did not want to wait"):
		Been>WWReady::Longest?TEXT("it took too long"):Been>WWReady::Idle&&Now1-ReadyMoved>WWReady::Idle/2?TEXT("nothing more came, the frames are uneven all the same"):nullptr;
	if (!Why) return false;
	if (bTurns) PC->SetControlRotation(ReadyView);
	PipelineStateCache::PrecachePSOsBoostToHighestPriority(false);
	bGetsReady=false;ReadyFrom=0;
	Average=.02f;AdaptClock=-3.f;
	WWNote(TEXT("ready after %.1f s behind the loading picture: %s; at most %d shaders on the way at once, a frame takes %.0f ms"),Been,Why,ReadyMost,ReadyMean*1000);
	WWDiary::Entered();
	return true;
}

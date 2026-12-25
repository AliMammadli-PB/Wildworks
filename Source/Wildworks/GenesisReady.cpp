// The last part of the way into the world: the land and the camp are there, the picture is not yet. A computer that opens the game for the first time makes hundreds of shaders
// the moment something is first seen, and reads textures and shapes from the disk; all of it used to happen under the player's hands. Now it happens behind the loading picture:
// the eye is turned once round, everything round the camp is drawn, and the picture goes when nothing is on the way any more and the frames come evenly.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "GameFramework/PlayerController.h"
#include "PipelineStateCache.h"
#include "UObject/UObjectGlobals.h"

namespace WWReady
{
	constexpr int32 Ways=6;            // so many looks round, sixty degrees apart
	constexpr double Longest=150,      // seconds; a slow processor with no shader made yet
		Idle=25,                        // no longer than this when no shader is on the way
		MayPass=10;                     // from then on Enter goes in at once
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
		ReadyMean=.05;ReadyCalm=ReadyWay=ReadyMost=0;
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

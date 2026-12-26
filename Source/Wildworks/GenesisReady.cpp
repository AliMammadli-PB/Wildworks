// The last part of the way into the world: the land and the camp are there, the picture is not yet. Shaders are made the moment something is first seen, textures and shapes come from the disk
// when they are first drawn, shadows and the light thrown back from the ground build up over some seconds. All of it happens behind the loading picture: the eye is turned round twice and down to
// the ground, each look stays until nothing is on the way for it any more, and at last the player's own look stands still until light and shadow have settled. That may take a minute or two.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWSettings.h"
#include "WWVersion.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/PlayerController.h"
#include "Camera/CameraTypes.h"
#include "Components/PointLightComponent.h"
#include "ContentStreaming.h"
#include "Engine/AssetManager.h"
#include "Engine/ObjectLibrary.h"
#include "Engine/StreamableManager.h"
#include "Engine/StreamableRenderAsset.h"
#include "EngineUtils.h"
#include "LandscapeProxy.h"
#include "LandscapeSubsystem.h"
#include "PipelineStateCache.h"
#include "WorldPartition/WorldPartitionSubsystem.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Parse.h"
#include "UObject/UObjectGlobals.h"
#include "UObject/UObjectIterator.h"

namespace WWReady
{
	constexpr int32 Round=8, Looks=2*Round+2; // eight looks round, two down to the ground, eight round again to see that nothing new comes; then the player's own (Looks+1)
	constexpr double Longest=240,      // seconds; a slow processor with no shader made yet, a slow disk
		MayPass=90,                     // the way out of a start that hangs: from then on Enter goes in as it is
		TitleLongest=150, TitleIdle=25, TitlePass=20;
	/** Where the eye looks at step N, 1 to Looks. */
	FRotator Look(int32 N,double Yaw)
	{
		if (N==Round+1||N==Round+2) return FRotator(-50,Yaw+(N==Round+1?0:180),0);
		return FRotator(-6,Yaw+360./Round*(N>Round?N-Round-2:N-1),0);
	}
	/** The share of the whole way that is done when step N begins: the first look makes most of the shaders, the last waits for the light. */
	float Behind(int32 N) {return N<=1?0.f:N>Looks+1?1.f:.3f+.5f*float(N-2)/(Looks-1);}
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
	const bool bPass=Been>WWReady::TitlePass&&PC&&PC->WasInputKeyJustPressed(EKeys::Enter);
	if (ReadyEnd<=0&&(ReadyCalm<12||Been<1.5)&&!bPass&&Been<WWReady::TitleLongest&&(Been<WWReady::TitleIdle||Now1-ReadyMoved<WWReady::TitleIdle/2))
	{
		ReadyShare=.96f*(ReadyMost>0?1.f-float(Left)/ReadyMost:FMath::Min(ReadyCalm/12.f,1.f));
		return;
	}
	if (!BarFull(Now1)&&!bPass) return;
	PipelineStateCache::PrecachePSOsBoostToHighestPriority(false);
	bOver=true;bOpens=false;ReadyFrom=ReadyEnd=0;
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
	if (bNow) // with Reflex on, the limit is left to the card, and a card that draws nothing does not keep it: 860 frames a second behind the loading picture, while shaders wait for the processor
	{
		static double Last=0;
		if (const double Early=Last+(bOpens?1/60.:1/125.)-FPlatformTime::Seconds();Early>.001) FPlatformProcess::Sleep(float(Early));
		Last=FPlatformTime::Seconds();
	}
	if (Title==1&&UWWUserSettings::Get()->bRefitted)
	{
		UWWUserSettings::Get()->bRefitted=false;
		Feedback(Tr(TEXT("Qrafika videokartına uyğunlaşdırıldı. İstəsən, Ayarlar, Qrafika-dan dəyiş"),TEXT("The graphics now fit your card. You can change them in Settings, Graphics"),TEXT("Grafik ekran kartına uyarlandı. İstersen Ayarlar, Grafik'ten değiştir")));
		ToastTime=15;
	}
	static bool bTold=false;
	if (Title==1&&!bOpens&&!bTold&&ToastTime<=0)
	{
		bTold=true;
		if (WWDiary::Cut())
		{
			Feedback(Tr(TEXT("Keçən dəfə oyun yarımçıq bağlandı. Problemi bildirsən, oyunun qeydləri də göndərilir"),TEXT("Last time the game did not close by itself. If you report the problem, the game's notes are sent with it"),TEXT("Geçen sefer oyun yarıda kapandı. Sorunu bildirirsen oyunun kayıtları da gönderilir")));
			ToastTime=12;
		}
	}
}

// Sounds, icons and small models were read from the disk in the very frame that first asked for them: a bird, a stove pipe, all the pictures of the pack when it is opened. They are some
// tens of megabytes together, and are fetched while the loading picture is there.
void UGenesisSession::Fetch()
{
	if (Soon.IsValid()) return;
	auto* Library=UObjectLibrary::CreateLibrary(UObject::StaticClass(),false,true);
	Library->LoadAssetDataFromPaths({TEXT("/Game/Audio"),TEXT("/Game/Genesis")});
	TArray<FAssetData> All;
	Library->GetAssetDataList(All);
	TArray<FSoftObjectPath> Want;
	for (const FAssetData& One:All)
	{
		const FString Its=One.AssetName.ToString(),In=One.PackagePath.ToString();
		if (In==TEXT("/Game/Audio")||(In==TEXT("/Game/Genesis")&&Its.StartsWith(TEXT("M_")))||(In==TEXT("/Game/Genesis/UI")&&(Its.StartsWith(TEXT("Icon_"))||Its.StartsWith(TEXT("Glyph_"))))) Want.Add(One.GetSoftObjectPath());
	}
	for (const TCHAR* Its:{TEXT("FluePipe"),TEXT("FlueCap"),TEXT("FlueCollar"),TEXT("Torch"),TEXT("Grouse"),TEXT("Gull"),TEXT("Duck"),TEXT("DuckSwim"),TEXT("Lizard"),TEXT("LizardRun"),TEXT("BadgeBoard"),TEXT("Badge")})
		Want.Add(FSoftObjectPath(FString::Printf(TEXT("/Game/Genesis/Found/GX_%s/StaticMeshes/GX_%s.GX_%s"),Its,Its,Its)));
	WWNote(TEXT("fetched before play: %d sounds, icons, skins and small models"),Want.Num());
	Soon=UAssetManager::GetStreamableManager().RequestAsyncLoad(MoveTemp(Want));
}

// The first lamp that throws a shadow needs shaders of its own, and so does the way of drawing many lamps at night (Shades): made in play, each stopped the game, .7 s on an RTX 5080. A small lamp
// stands in every look but the player's own, in the first round with the plain way, after it with the other.
extern UPointLightComponent* GXLight(AActor* On,USceneComponent* To,FVector At,float Candela,float Reach,FLinearColor Tint);
void UGenesisSession::TryLamp()
{
	const int32 Quality=UWWUserSettings::Get()->GetShadowQuality();
	const bool bLast=ReadyWay>WWReady::Looks;
	if (!bLast&&!ReadyLamp.IsValid()&&Quality>=2)
	{
		ReadyLamp=GXLight(C,C->GetRootComponent(),FVector::ZeroVector,11,900,FLinearColor(1,.7f,.4f));
		ReadyLamp->SetAbsolute(true,true,true);
		ReadyLamp->SetCastShadows(true);
	}
	if (bLast&&ReadyLamp.IsValid()) {ReadyLamp->DestroyComponent();ReadyLamp.Reset();Shades();HouseLight();} // as the world itself wants it
	if (bLast||!ReadyLamp.IsValid()) return;
	ReadyLamp->SetWorldLocation(C->GetActorLocation()+FVector(0,0,64)+WWReady::Look(ReadyWay,ReadyView.Yaw).Vector()*260+FVector(0,0,-30));
	static IConsoleVariable* const Many=IConsoleManager::Get().FindConsoleVariable(TEXT("r.MegaLights.Allowed"));
	const int32 Want=Quality>=3&&ReadyWay>WWReady::Round+2&&!FParse::Param(FCommandLine::Get(),TEXT("wwnomega"))?1:0;
	if (Many&&Many->GetInt()!=Want) Many->Set(Want,ECVF_SetByGameSetting);
}

// A computer on which the picture crawls tells in its diary what takes the time: behind the loading picture each part of it is made coarse for some frames, one after the other, and the frames are
// timed. Once for each version. True while it goes on.
bool UGenesisSession::Weighs(double Took)
{
	static const TCHAR* Parts[]={TEXT("nothing"),TEXT("r.ScreenPercentage"),TEXT("sg.ShadowQuality"),TEXT("sg.GlobalIlluminationQuality"),TEXT("sg.ReflectionQuality"),TEXT("sg.ShadingQuality"),TEXT("sg.PostProcessQuality"),TEXT("sg.ViewDistanceQuality")};
	constexpr int32 Settle=5,Count=5,Most=UE_ARRAY_COUNT(Parts);
	if (WeighAt>=Most) return false;
	if (WeighAt<0)
	{
		FString Had;
		if (GConfig) GConfig->GetString(TEXT("Wildworks"),TEXT("Weighed"),Had,GGameUserSettingsIni);
		if (Had==WW_VERSION) {WeighAt=Most;return false;}
		if (GConfig) {GConfig->SetString(TEXT("Wildworks"),TEXT("Weighed"),WW_VERSION,GGameUserSettingsIni);GConfig->Flush(false,GGameUserSettingsIni);}
		WeighAt=WeighFrame=0;WeighSum=0;WeighTold.Reset();
	}
	auto* Part=IConsoleManager::Get().FindConsoleVariable(Parts[WeighAt]);
	if (WeighFrame==0&&Part) {WeighWas=Part->GetFloat();Part->SetWithCurrentPriority(WeighAt==1?FMath::Max(25.f,WeighWas*.5f):0.f);}
	if (++WeighFrame>Settle) WeighSum+=Took;
	if (WeighFrame<Settle+Count) return true;
	if (Part) Part->SetWithCurrentPriority(WeighWas);
	WeighTold+=FString::Printf(TEXT("%s %s %.0f ms"),WeighAt?TEXT(","):TEXT(""),WeighAt==0?TEXT("as it is"):WeighAt==1?TEXT("half the pixels"):*FString(Parts[WeighAt]).Mid(3).Replace(TEXT("Quality"),TEXT(" lowest")),WeighSum/Count*1000);
	WeighFrame=0;WeighSum=0;
	if (++WeighAt<Most) return true;
	double Used=0,May=0,Beside=0;
	WWDiary::CardMemory(Used,May,Beside);
	WWNote(TEXT("WHAT TAKES THE TIME, a frame with:%s | the card's memory %.0f of %.0f MB, %.0f beside it | %s"),*WeighTold,Used,May,Beside,*WWPicture());
	return false;
}

// The bar is seen to reach its end before the picture goes.
bool UGenesisSession::BarFull(double Now1)
{
	ReadyShare=1;
	if (ReadyEnd<=0) ReadyEnd=Now1;
	return LoadShown>=.995f||Now1-ReadyEnd>1.5;
}

// While the picture is made ready the camera looks where Ready wants it, whatever the film, the waking or the player's body do with it.
void UGenesisSession::ReadyLook(FMinimalViewInfo& Out) const
{
	if (!bGetsReady||ReadyFrom<=0||ReadyWay<1||ReadyWay>WWReady::Looks) return;
	Out.Location=C->GetActorLocation()+FVector(0,0,64);
	Out.Rotation=WWReady::Look(ReadyWay,ReadyView.Yaw);
}

// What is on the way and can be counted: shaders, packages, pieces of land, grass that is being sown (a few pieces a frame) and what textures and shapes have been asked for and not come yet.
// The engine has no number for Nanite's pages, for shadows and for the light that Lumen gathers: for these every look is drawn for a while after all else is there.
bool UGenesisSession::Ready(float Dt)
{
	auto* PC=Cast<APlayerController>(C->GetController());
	const double Now1=FPlatformTime::Seconds();
	auto* World=C->GetWorld();
	auto* Cells=World->GetSubsystem<UWorldPartitionSubsystem>();
	auto* Lands=World->GetSubsystem<ULandscapeSubsystem>();
	const int32 Left=WWDiary::Shaders(),Packs=GetNumAsyncPackages();
	const bool bLand=!Cells||Cells->IsAllStreamingCompleted();
	int32 Grass=0; // pieces sown. Its tasks are over within the frame while it is hurried, so only the growing number tells that more is to come; those left behind are dropped again
	for (TActorIterator<ALandscapeProxy> A(World);A;++A) Grass+=A->FoliageCache.CachedGrassComps.Num();
	auto Next=[&]
	{
		ReadyWay++;ReadyCalm=ReadySeen=0;ReadyLookAt=ReadyMoved=ReadyBusy=Now1;ReadyLeast=MAX_int32;
	};
	if (ReadyFrom<=0)
	{
		ReadyFrom=ReadyLast=Now1;ReadyEnd=ReadyCount=0;ReadyGrass=0;ReadyGrew=Now1;
		ReadyView=PC?PC->GetControlRotation():FRotator::ZeroRotator;
		ReadyMean=.05;ReadyWay=ReadyMost=ReadySlow=ReadyPoor=ReadyLeft=ReadyRest=ReadyStuck=0;ReadyLate=TEXT("nothing");
		if (!bGuest) {S->Simulate(.1f);UpdateVisuals();} // the machines wear what they wear at work
		Fetch();Shades();HouseLight();
		if (auto* Set=UWWUserSettings::Get();Set->Thinned!=Set->Eased) Set->Ease(Set->Eased,true); // what would stop the game in play is done now
		PipelineStateCache::PrecachePSOsBoostToHighestPriority(true);
		if (Lands) Lands->PrioritizeGrassCreation(true); // four times as many at once
		Next();
	}
	if (Now1-ReadyCount>.2)
	{
		ReadyCount=Now1;ReadyWants=0;
		for (TObjectIterator<UStreamableRenderAsset> A;A;++A) ReadyWants+=A->HasPendingInitOrStreaming();
		if (ReadyMost==0&&ReadyWay==1&&ReadySeen==0) WWNote(TEXT("the land is there; the picture is made ready: shaders on the way %d, packages %d, pieces of grass %d, textures and shapes %d"),Left,Packs,Grass,ReadyWants);
	}
	const double Took=Now1-ReadyLast,Been=Now1-ReadyFrom,Here=Now1-ReadyLookAt;
	ReadyLast=Now1;ReadySeen++;
	if (Grass>ReadyGrass) ReadyGrew=Now1;
	ReadyGrass=Grass;
	const bool bSows=Now1-ReadyGrew<.5;
	const TCHAR* Late=Left>0?TEXT("shaders"):Packs>0?TEXT("packages"):!bLand?TEXT("land"):bSows?TEXT("grass"):ReadyWants>ReadyRest?TEXT("textures and shapes"):nullptr;
	if (Late) {ReadyBusy=Now1;ReadyLate=Late;}
	if (Left!=ReadyLeft||ReadyWants<ReadyLeast||Packs>0||bSows||!bLand) ReadyMoved=Now1;
	ReadyLeft=Left;ReadyLeast=FMath::Min(ReadyLeast,ReadyWants);ReadyMost=FMath::Max(ReadyMost,Left);
	const bool bOwn=ReadyWay>WWReady::Looks,bFirst=ReadyWay<=WWReady::Round+2;
	// Even: no frame much longer than the ones before it. A slow computer has long frames all the time and is ready all the same.
	const bool bEven=!Late&&Took<ReadyMean*1.7+.012;
	ReadyMean=FMath::Lerp(ReadyMean,FMath::Min(Took,.3),.12);
	ReadyCalm=bEven?ReadyCalm+1:0;
	// Where the picture crawls though nothing is on the way, it is made simpler here already, not under the player's hands.
	ReadySlow=!Late&&ReadyMean>.09?ReadySlow+1:0;
	if ((ReadySlow>=20||WeighFrame>0)&&Weighs(Took)) return false;
	if (ReadySlow>=20&&UWWUserSettings::Get()->Simpler())
	{
		WWNote(TEXT("the picture crawls, %.0f ms a frame: it is made simpler and looked at anew"),ReadyMean*1000);
		ReadySlow=ReadyWay=0;Next();
		return false;
	}
	TryLamp();
	WeatherTick(Dt); // the hour's light and the weather, not the ones the map was saved with
	// A look has been seen when all was there for half a second of even frames and it has been drawn often enough for its shapes, shadows and light; the player's own look stands some seconds.
	// Where the store of textures is full something is always wanted, and some cards never have even frames: there the look goes on when for three seconds nothing has changed.
	const double Least=bOwn?4:bFirst?.8:.4; // of seconds; on a slow card the frames below decide
	const bool bDone=Here>=Least&&ReadySeen>=(bOwn?60:bFirst?20:10)&&ReadyCalm>=8&&Now1-ReadyBusy>=.5,
		bNoMore=Here>=Least+3&&ReadySeen>=20&&Left==0&&Packs==0&&!bSows&&bLand&&Now1-ReadyMoved>3,bStuck=Here>(ReadyWay==1?120:15);
	if (!bDone&&(bNoMore||bStuck)&&ReadyEnd<=0) {ReadyPoor++;ReadyRest=FMath::Max(ReadyRest,ReadyWants);} // what does not come is not waited for at every look anew
	const float Part=bDone?1.f:ReadyWay==1&&Left>0?.9f*(1.f-float(Left)/FMath::Max(1,ReadyMost)):float(FMath::Min(Here/(Least+1),.95));
	if (ReadyEnd<=0) ReadyShare=FMath::Lerp(WWReady::Behind(ReadyWay),WWReady::Behind(ReadyWay+1),Part);
	if ((bDone||bNoMore||bStuck)&&!bOwn)
	{
		if (!bDone&&bStuck&&++ReadyStuck>=4) ReadyWay=WWReady::Looks; // something is always on the way here: the other looks would each wait for it in vain
		Next();
	}
	const bool bPass=Been>WWReady::MayPass&&PC&&PC->WasInputKeyJustPressed(EKeys::Enter);
	const TCHAR* Why=bOwn&&bDone?TEXT("all of it is there"):bOwn&&(bNoMore||bStuck)?TEXT("nothing more came"):bPass?TEXT("the player did not want to wait"):Been>WWReady::Longest?TEXT("it took too long"):nullptr;
	if (ReadyEnd<=0&&!Why) return false;
	if (ReadyEnd<=0)
	{
		auto& Store=IStreamingManager::Get().GetRenderAssetStreamingManager();
		WWNote(TEXT("ready after %.1f s behind the loading picture: %s; last on the way were %s, %.1f s ago; at most %d shaders at once, %d of %d looks not seen to the end; still wanted: shaders %d, packages %d, textures and shapes %d%s; pieces of grass %d; the textures ask for %.0f of %.0f MB; a frame takes %.0f ms"),
			Been,Why,ReadyLate,Now1-ReadyBusy,ReadyMost,ReadyPoor,WWReady::Looks+1,Left,Packs,ReadyWants,bLand?TEXT(""):TEXT(", land"),Grass,double(Store.GetRequiredPoolSize())/1048576,double(Store.GetPoolSize())/1048576,ReadyMean*1000);
	}
	if (!BarFull(Now1)) return false;
	PipelineStateCache::PrecachePSOsBoostToHighestPriority(false);
	if (Lands) Lands->PrioritizeGrassCreation(false);
	bGetsReady=false;ReadyFrom=ReadyEnd=0;
	Average=.02f;AdaptClock=-3.f;
	WWDiary::Entered();
	return true;
}

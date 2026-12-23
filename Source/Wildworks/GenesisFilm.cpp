// The opening film: three friends, a flock of geese, three old parachutes. It plays once, when a new game begins, over the
// finished world, and hands over to the game on its last picture: the player lies under the torn canopy and stands up.
// Content/Movies/Opening.mp4 is the picture (Tools/film), /Game/Genesis/Film/FilmAZ, FilmEN and FilmTR its sound in each
// language, and the lines are drawn here. Whatever is missing or will not play, the game begins as it did without it.
// -gxnofilm leaves it out. No test sits through it; -gxfilm asks for it in one, and -gxfilmfrom=60 begins at that second; -gxfilmskip=5 holds a key from then on.
#include "Camera/CameraComponent.h"
#include "CanvasItem.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "FileMediaSource.h"
#include "GameFramework/PlayerController.h"
#include "GenesisSession.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "MediaPlayer.h"
#include "MediaTexture.h"
#include "Misc/Paths.h"
#include "Sound/SoundBase.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWIsland.h"
#include "WWText.h"

#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
namespace
{
	const FString& GXFilmFile() { static const FString File=FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir()/TEXT("Movies/Opening.mp4")); return File; }
	constexpr double GXLandX=9200,GXLandY=9800,GXLandYaw=14.2; // where the film leaves the player, and which way they look: Art/island/places.json, "Start"
	constexpr float GXStandUp=2.6f; // seconds from lying to standing
}

bool UGenesisSession::FilmDue() const
{
	const TCHAR* Cmd=FCommandLine::Get();
	if (FParse::Param(Cmd,TEXT("gxnofilm"))||!IFileManager::Get().FileExists(*GXFilmFile())) return false;
	return FParse::Param(Cmd,TEXT("gxfilm"))||(!NoSave&&!FParse::Param(Cmd,TEXT("gxnew")));
}

// A new game on the island begins where the parachute came down, 40 m from the old camp.
void UGenesisSession::LandHere()
{
	if (bResumed||S->Awakened||Title||!AWWIsland::Of(C)) return;
	const FVector Down=Land(FVector(GXLandX,GXLandY,Origin.Z));
	if (Down.Z<-1000000) return;
	C->SetActorLocation(Down+FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+4),false,nullptr,ETeleportType::TeleportPhysics);
	if (auto* PC=C->GetController()) PC->SetControlRotation(FRotator(0,GXLandYaw,0));
	C->SetActorRotation(FRotator(0,GXLandYaw,0));
	bLying=true; Intro=GXStandUp; Lie(0);
}

// The eye between lying (0, the film's last picture) and standing (1).
void UGenesisSession::Lie(float Up)
{
	const float Push=FMath::Sin(Up*PI);
	C->Camera->bUsePawnControlRotation=false;
	C->Camera->SetRelativeLocation({14*Push,-5*Push,FMath::Lerp(41.f-C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(),64.f,Up)});
	C->Camera->SetRelativeRotation(FRotator(-34.8f*(1-Up)-9*Push,0,7*Push));
}

void UGenesisSession::FilmHush(bool bOn)
{
	for (const auto& L:Rains) if (L) L->SetPaused(bOn);
	for (UAudioComponent* L:{WindLoop.Get(),RainLoop.Get(),BreathLoop.Get(),BirdLoop.Get(),LeafLoop.Get(),NightLoop.Get(),MusicLoop.Get()}) if (L) L->SetPaused(bOn);
	UGameplayStatics::SetGamePaused(C,bOn);
}

void UGenesisSession::EndFilm()
{
	const bool Seen=FilmAt>0;
	bFilm=false;
	if (FilmSound) FilmSound->FadeOut(.25f,0);
	if (FilmPlayer) FilmPlayer->Close();
	FilmSound=nullptr; FilmPlayer=nullptr; FilmPicture=nullptr;
	if (GEngine&&GEngine->GameViewport) GEngine->GameViewport->bDisableWorldRendering=false;
	FilmHush(false);
	UE_LOG(LogTemp,Display,TEXT("GENESIS film over at %.1f s%s"),FilmAt,Seen?TEXT(""):TEXT(": it did not play"));
}

// Drawn, not ticked: the game stands still while it plays, so that no hour and no hunger passes.
void UGenesisSession::DrawFilm(AWWHUD& H,float W,float K)
{
	const double Now=FPlatformTime::Seconds();
	auto* PC=Cast<APlayerController>(C->GetController());
	H.DrawRect(FLinearColor::Black,0,0,W*K,1080*K);
	if (!PC) return;
	if (!FilmPlayer)
	{
		FilmPlayer=NewObject<UMediaPlayer>(this);
		FilmPlayer->PlayOnOpen=false;
		FilmPicture=NewObject<UMediaTexture>(this);
		FilmPicture->SetMediaPlayer(FilmPlayer); FilmPicture->UpdateResource();
		FilmBegan=FilmMoved=Now; FilmAt=0; FilmHold=0; FilmDrawn=Now;
		FilmHush(true);
		if (!FilmPlayer->OpenFile(GXFilmFile())) EndFilm();
		return;
	}
	const float Dt=FMath::Min(.1f,float(Now-FilmDrawn)); FilmDrawn=Now;
	const float Long=FilmPlayer->GetDuration().GetTotalSeconds();
	if (!FilmSound&&FilmAt<=0)
	{
		if (FilmPlayer->HasError()||Now-FilmBegan>10) { EndFilm(); return; }
		if (!FilmPlayer->IsReady()) return;
		float From=0; FParse::Value(FCommandLine::Get(),TEXT("gxfilmfrom="),From);
		if (!FilmPlayer->IsPlaying()) { if (From>0) FilmPlayer->Seek(FTimespan::FromSeconds(From)); FilmPlayer->Play(); return; }
		const float T=FilmPlayer->GetTime().GetTotalSeconds();
		if (T<=From) return;
		const FString Sound=TEXT("Film")+Tr(TEXT("AZ"),TEXT("EN"),TEXT("TR"));
		if (auto* Wave=LoadObject<USoundBase>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Film/%s.%s"),*Sound,*Sound),nullptr,LOAD_NoWarn|LOAD_Quiet))
			FilmSound=UGameplayStatics::SpawnSound2D(C,Wave,1,1,T,nullptr,false,false);
		FilmAt=T; FilmMoved=Now;
		UE_LOG(LogTemp,Display,TEXT("GENESIS film plays: %.1f s, %d x %d, by %s"),Long,FilmPlayer->GetVideoTrackDimensions(INDEX_NONE,INDEX_NONE).X,FilmPlayer->GetVideoTrackDimensions(INDEX_NONE,INDEX_NONE).Y,*FilmPlayer->GetPlayerName().ToString());
	}
	const float T=FilmPlayer->GetTime().GetTotalSeconds();
	if (T>FilmAt) FilmMoved=Now;
	// Over when it says so, when it went back to its beginning, or when it has stood still for four seconds.
	if (T<FilmAt-1||T>=Long-.06f||(!FilmPlayer->IsPlaying()&&Now-FilmMoved>.3)||Now-FilmMoved>4) { FilmShut=0; EndFilm(); return; }
	FilmAt=FMath::Max(T,FilmAt);
	// The world behind it rests, and is drawn again for the last seconds, so that its light has settled when the film ends on it.
	if (GEngine&&GEngine->GameViewport) GEngine->GameViewport->bDisableWorldRendering=T<Long-4;
	const float Wide=FMath::Max(W,1920.f),High=Wide*9/16; // fills the window; what is over goes off its edges
	H.DrawTexture(FilmPicture,(W-Wide)*K/2,(1080-High)*K/2,Wide*K,High*K,0,0,1,1,FLinearColor::White,BLEND_Opaque);
	const float Close=FMath::SmoothStep(Long-.14f,Long-.02f,T); // a blink, and the game's own picture is there when the eyes open
	if (Close>0) H.DrawRect(FLinearColor(0,0,0,Close),0,0,W*K,1080*K);

	struct FLine{float Full,Short,Last;const TCHAR *Who,*Az,*En,*Tr;}; // when it begins in the long and in the short film, and for how long it stands
	static const FLine Script[]={
		{.35f,.35f,4.9f,TEXT(""),TEXT("Bura müşahidə stansiyasıdır. Kimsə eşidirsə, biz hələ buradayıq."),TEXT("This is the observatory. If anyone hears this, we are still here."),TEXT("Burası gözlem istasyonu. Duyan varsa, biz hâlâ buradayız.")},
		{11.6f,6.1f,4.05f,TEXT("Rauf"),TEXT("Hər axşam eyni səs. Xəritədə isə sudan başqa heç nə yoxdur."),TEXT("Every evening, the same voice. And the chart shows nothing but water."),TEXT("Her akşam aynı ses. Haritada ise sudan başka bir şey yok.")},
		{17.4f,11.4f,1.4f,TEXT("Nigar"),TEXT("Budur sənin suyun."),TEXT("There is your water."),TEXT("İşte senin suyun.")},
		{19.1f,13.1f,1.95f,TEXT("Rauf"),TEXT("Nigar, bunlar on doqquz il əvvəl yığılıb."),TEXT("Nigar, these were packed nineteen years ago."),TEXT("Nigar, bunlar on dokuz yıl önce katlanmış.")},
		{21.75f,15.75f,2.f,TEXT("Nigar"),TEXT("Onda dua et ki, lazım olmasın."),TEXT("Then we had better not need them."),TEXT("O zaman dua et, lazım olmasın.")},
		{28.6f,19.94f,2.2f,TEXT("Nigar"),TEXT("Mühərrik getdi. Tullanın. İndi."),TEXT("Engine is gone. Get out. Now."),TEXT("Motor gitti. Atlayın. Hemen.")},
		{35.f,22.f,3.1f,TEXT("Rauf"),TEXT("Səsin dalınca gedin. Orada görüşərik."),TEXT("Follow the voice. We meet there."),TEXT("Sesin peşinden gidin. Orada buluşuruz.")},
		{70.7f,38.7f,3.5f,TEXT("Nigar"),TEXT("Mən yerdəyəm... deyəsən, səndən şərqdə. Rauf şimala düşdü. Sən..."),TEXT("I am down... east of you, I think. Rauf went north. Can you..."),TEXT("Yerdeyim... sanırım senin doğunda. Rauf kuzeye düştü. Sen...")},
	};
	for (const FLine& L:Script)
		if (const float From=Long>60?L.Full:L.Short;T>=From&&T<From+L.Last)
		{
			const FString Name=L.Who;
			if (!Name.IsEmpty()) H.Middle(Name,W/2,908,GXC::Copper,1.1f);
			H.Middle(Tr(L.Az,L.En,L.Tr),W/2,940,FLinearColor::White,1.72f);
		}
	// Any key, held for a second. The key that chose "new game" may still be down: it counts once it has been let go.
	static const TArray<FKey> Every=[]{TArray<FKey> All;EKeys::GetAllKeys(All);All.RemoveAll([](const FKey& One){return One.IsAnalog()||One.IsTouch()||One==EKeys::AnyKey;});return All;}();
	if (static float Press=[]{float At=1e9f;FParse::Value(FCommandLine::Get(),TEXT("gxfilmskip="),At);return At;}();T>=Press) // dev: Space goes down at that second and stays
	{
		Press=1e9f; PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::SpaceBar,IE_Pressed,1.f));
	}
	const bool Down=Every.ContainsByPredicate([&](const FKey& One){return PC->IsInputKeyDown(One);});
	if (!Down) FilmHold=0;
	else if (FilmHold>=0&&Now-FilmBegan>.5) FilmHold+=Dt;
	else FilmHold=-1;
	if (Down) FilmHint=T+2.5f;
	if (T<4||T<FilmHint)
	{
		const FString Skip=GX("Keçmək üçün istənilən düyməni saxla","Hold any key to skip","Geçmek için herhangi bir tuşu basılı tut");
		H.Text(Skip,W-24-Skip.Len()*9.6f,1026,GXC::Muted,.9f);
		if (FilmHold>0) H.DrawRect(GXC::Copper,(W-24-Skip.Len()*9.6f)*K,1052*K,Skip.Len()*8.6f*FMath::Min(1.f,FilmHold)*K,3*K);
	}
	if (FilmHold>=1) { FilmShut=.9f; EndFilm(); }
}

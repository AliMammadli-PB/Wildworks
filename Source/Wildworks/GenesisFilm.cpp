// The films. The opening one plays once, when a new game begins, over the finished world, and hands over to the game on its last picture: the
// player lies under the torn canopy and stands up. Light is the first night of the lighthouse lamp, End1 to End4 are the four endings
// (GenesisEnd.cpp; what they change in the world is done and saved before they begin).
// Content/Movies/<name>.mp4 is the picture, /Game/Genesis/Film/Sound_<name> its sound. The words are apart from both: GenesisFilms.inl says when each
// line may begin, its voice is the one of GenesisTalk.cpp, and it is drawn here. A film whose picture is missing or will not play is told over a still
// or some (/Game/Genesis/Film/Still_<name>_1 and on, or one Still_<name>) or on black; without the opening one the game simply begins.
// -gxnofilm leaves the opening one out. No test sits through any; -gxfilm asks for them in one, and -gxfilmfrom=60 begins at that second; -gxfilmskip=5 holds a key from then on.
#include "Algo/AnyOf.h"
#include "Algo/Find.h"
#include "Camera/CameraComponent.h"
#include "CanvasItem.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Texture2D.h"
#include "FileMediaSource.h"
#include "GameFramework/PlayerController.h"
#include "GenesisSession.h"
#include "GenesisSignal.h"
#include "GenesisScene.h"
#include "GenesisPaint.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "MediaPlayer.h"
#include "MediaTexture.h"
#include "Misc/Paths.h"
#include "Sound/SoundBase.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWHUD.h"
#include "WWIsland.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "WWText.h"

#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
namespace
{
	struct FGXCue{const TCHAR *Film,*Id,*Who;float At;const TCHAR* Words[3];}; // At: the second it may begin; it waits for the one before it
	const FGXCue GXCues[]={
#include "GenesisFilms.inl"
	};
	// The shots of the films that are told over still pictures: the second each begins, and how long all of it is. As in design/kino/kadrlar-0.9.1.md
	// and the sounds of Tools/film/endings.py. A shot more than there are pictures is black.
	// The first ending has no picture of the cup (20 s): the one before it stays until the wireless is heard.
	struct FGXShots{const TCHAR* Film;float Long;TArray<float> From;};
	const FGXShots GXShots[]={{TEXT("Light"),30,{0,3,5.5f,9.5f,13.5f,21,27}},{TEXT("End1"),33,{0,6,11,26}},{TEXT("End2"),35,{0,7,14,22,29}},{TEXT("End3"),34,{0,7,12,23,28}},{TEXT("End4"),36,{0,7,16,22,31}}};
	constexpr double GXLandX=9200,GXLandY=9800,GXLandYaw=14.2; // where the film leaves the player, and which way they look: Art/island/places.json, "Start"
}

// The picture of the film that is due, in the version that fits what the player has done, or nothing.
FString UGenesisSession::FilmFile() const
{
	const FString Name=FilmName.ToString();
	TArray<FString> Any={Name};
	if (FilmName=="End1") Any.Insert(Name+(S->Air<60?TEXT("_a"):TEXT("_b")),0); // a light goes out under a chimney, or the greenhouse opens its panes
	if (FilmName=="End4") Any.Insert(Name+(S->Milestones.Contains("Badge")?TEXT("_a"):TEXT("_b"))+(S->Milestones.Contains("CupLaid")?TEXT("b"):TEXT("a")),0); // the badge carried out or not; the cup kept or laid down in the mine
	for (const FString& One:Any)
	{
		const FString File=FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir()/TEXT("Movies")/One+TEXT(".mp4"));
		if (IFileManager::Get().FileExists(*File)) return File;
	}
	return FString();
}
bool UGenesisSession::FilmDue() const
{
	const TCHAR* Cmd=FCommandLine::Get();
	if (FParse::Param(Cmd,TEXT("gxnofilm"))) return false;
	if (!FGXSignal::Old()) return Signal->Opens()&&(FParse::Param(Cmd,TEXT("gxfilm"))||!FParse::Param(Cmd,TEXT("gxnew"))); // a scene of its own (GenesisScene.cpp)
	if (FilmFile().IsEmpty()) return false;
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
	bLying=true; Intro=StandUp; Lie(0);
	Signal->Land();
}

// He gets up from where he fell. His head lies on the ground, turned to the radio beside him (GenesisScene.cpp, Awake); he comes up on his elbow, then on his knees, takes the radio, and stands. It was 2.6 seconds straight up.
void UGenesisSession::Rises(float T,FVector& Eye,FRotator& Way) const
{
	const double Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(),Down=FMath::RadiansToDegrees(FMath::Atan2(RadioLies+11-16,58.));
	const struct {double At,V[6];} Keys[]={ // forward, right, up; pitch, yaw, roll
		{0,{4,9,16,Down,70,62}},{1.8,{9,17,43,-22,66,27}},{3.3,{8,21,79,-53,62,6}},{4.2,{9,23,75,-56,58,4}},{5.7,{7,8,132,-19,21,-3}},{StandUp,{0,0,Half+64,0,0,0}}};
	constexpr int32 Many=UE_ARRAY_COUNT(Keys);
	const double Now=FMath::Clamp(double(T),0.,double(StandUp));
	int32 I=0;
	while (I<Many-2&&Now>Keys[I+1].At) I++;
	const double Long=Keys[I+1].At-Keys[I].At,X=(Now-Keys[I].At)/Long;
	double Is[6];
	for (int32 N=0;N<6;N++)
	{
		auto Goes=[&](int32 K) {return K<=0||K>=Many-1?0.:(Keys[K+1].V[N]-Keys[K-1].V[N])/(Keys[K+1].At-Keys[K-1].At);}; // from rest, through each without a stop, to rest
		Is[N]=FMath::CubicInterp(Keys[I].V[N],Goes(I)*Long,Keys[I+1].V[N],Goes(I+1)*Long,X);
	}
	Eye=FVector(Is[0],Is[1],Is[2]);Way=FRotator(Is[3],Is[4],Is[5]);
}
void UGenesisSession::Lie(float T)
{
	FVector Eye;FRotator Way;
	Rises(T,Eye,Way);
	C->Camera->bUsePawnControlRotation=false;
	C->Camera->SetRelativeLocation(Eye-FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
	C->Camera->SetRelativeRotation(Way);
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
	const FName Was=FilmName;
	bFilm=bFilmOn=bStill=false;
	for (UAudioComponent* One:{FilmSound.Get(),FilmVoice.Get()}) if (One) One->FadeOut(.25f,0);
	if (FilmPlayer) FilmPlayer->Close();
	FilmSound=FilmVoice=nullptr; FilmPlayer=nullptr; FilmPicture=nullptr; FilmStills.Reset();
	FilmSay.Reset(); FilmWho.Reset(); FilmName="Opening";
	if (GEngine&&GEngine->GameViewport) GEngine->GameViewport->bDisableWorldRendering=false;
	UWWUserSettings::Get()->GenRests(false);
	FilmHush(false);
	UE_LOG(LogTemp,Display,TEXT("GENESIS film %s over at %.1f s%s"),*Was.ToString(),FilmAt,Seen?TEXT(""):TEXT(": it did not play"));
	if (Was!="Opening") FilmOver(Was);
}

// Drawn, not ticked: the game stands still while it plays, so that no hour and no hunger passes.
void UGenesisSession::DrawFilm(AWWHUD& H,float W,float K)
{
	if (!Story->Plays()&&FilmName=="Opening"&&Signal->Tells()) {const FWWStep Step1(TEXT("a scene: it begins"));Story->Play(TEXT("giris"));}
	if (Story->Plays()) {Story->Draw(H,W,K);return;}
	const double Now=FPlatformTime::Seconds();
	auto* PC=Cast<APlayerController>(C->GetController());
	H.DrawRect(FLinearColor::Black,0,0,W*K,1080*K);
	if (!PC) return;
	const FString Film=FilmName.ToString();
	const bool bOpening=FilmName=="Opening";
	// No picture that moves: the opening one is left out, the others are told all the same.
	auto Still=[&]
	{
		if (FilmPlayer) FilmPlayer->Close();
		FilmPlayer=nullptr; FilmPicture=nullptr; FilmBegan=FilmMoved=Now;
		if (bOpening) {EndFilm();return;}
		bStill=true;
		FilmStills.Reset(); StillNow=0; StillAt=Now; StillHeld=0;
		auto Take=[&](const FString& Name1)
		{
			auto* One=LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Film/%s.%s"),*Name1,*Name1),nullptr,LOAD_NoWarn|LOAD_Quiet);
			if (One) FilmStills.Add(One);
			return One!=nullptr;
		};
		for (int32 I=1;I<20;I++) if (!Take(FString::Printf(TEXT("Still_%s_%d"),*Film,I))) break;
		if (FilmStills.IsEmpty()) Take(TEXT("Still_")+Film);
		StillLong=1.8f;
		for (const FGXCue& One:GXCues) if (Film==One.Film)
		{
			const FString Id=One.Id;
			const auto* Wave=Spoken(Id.StartsWith(TEXT("story_"))?TEXT("Self"):TEXT("Tale"),Id);
			StillLong+=1.1f+(Wave?Wave->GetDuration():3.f);
		}
		StillLong=FMath::Max(StillLong,3.2f*FilmStills.Num());
		StillFrom.Reset();
		if (const auto* Plan=Algo::FindByPredicate(GXShots,[&](const FGXShots& One){return Film==One.Film;});Plan&&FilmStills.Num()>0&&(FilmStills.Num()==Plan->From.Num()||FilmStills.Num()==Plan->From.Num()-1))
			{StillFrom=Plan->From;StillLong=Plan->Long;}
		else for (int32 I=0;I<FilmStills.Num();I++) StillFrom.Add(StillLong*I/FilmStills.Num()); // some are missing: they share the time
		UE_LOG(LogTemp,Display,TEXT("GENESIS film %s has no picture that moves: told over %d still ones in %.0f s"),*Film,FilmStills.Num(),StillLong);
	};
	auto Noise=[&](float From)
	{
		FString Sound=TEXT("Sound_")+Film;
		auto* Wave=LoadObject<USoundBase>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Film/%s.%s"),*Sound,*Sound),nullptr,LOAD_NoWarn|LOAD_Quiet);
		if (!Wave&&bOpening)
		{
			Sound=TEXT("Film")+Tr(TEXT("AZ"),TEXT("EN"),TEXT("TR"));
			Wave=LoadObject<USoundBase>(nullptr,*FString::Printf(TEXT("/Game/Genesis/Film/%s.%s"),*Sound,*Sound),nullptr,LOAD_NoWarn|LOAD_Quiet);
		}
		if (Wave) FilmSound=UGameplayStatics::SpawnSound2D(C,Wave,1,1,From,nullptr,false,false);
	};
	if (!bFilmOn)
	{
		bFilmOn=true; bStill=false; FilmCue=0; FilmCueEnd=0;
		FilmBegan=FilmMoved=FilmDrawn=Now; FilmAt=0; FilmHold=0; FilmHint=0;
		FilmHush(true);
		const FString File=FilmFile();
		if (File.IsEmpty()) {Still();return;}
		FilmPlayer=NewObject<UMediaPlayer>(this);
		FilmPlayer->PlayOnOpen=false;
		FilmPicture=NewObject<UMediaTexture>(this);
		FilmPicture->SetMediaPlayer(FilmPlayer); FilmPicture->UpdateResource();
		if (!FilmPlayer->OpenFile(File)) Still();
		return;
	}
	const float Dt=FMath::Min(.1f,float(Now-FilmDrawn)); FilmDrawn=Now;
	const float Long=bStill?1e6f:FilmPlayer->GetDuration().GetTotalSeconds();
	float T=0;
	if (bStill)
	{
		T=Now-FilmBegan;
		if (FilmAt<=0) Noise(0);
		FilmAt=FMath::Max(T,.001f);
		if (GEngine&&GEngine->GameViewport) GEngine->GameViewport->bDisableWorldRendering=UWWUserSettings::Get()->GenRests(true);
		if (!FilmStills.IsEmpty())
		{
			// The next one comes through the last, and all move in slowly.
			if (StillNow+1<StillFrom.Num()&&T>=StillFrom[StillNow+1]) {StillNow++;StillHeld=Now-StillAt;StillAt=Now;}
			auto Lay=[&](int32 I,double Since,float Seen1)
			{
				if (!FilmStills.IsValidIndex(I)||!FilmStills[I]||Seen1<=0) return;
				const float Wide=FMath::Max(W,1920.f)*float(1+.07*(1-FMath::Exp(-FMath::Max(Since,0.)/16))),High=Wide*9/16;
				H.DrawTexture(FilmStills[I],(W-Wide)*K/2,(1080-High)*K/2,Wide*K,High*K,0,0,1,1,FLinearColor(1,1,1,Seen1),BLEND_Translucent);
			};
			const float In1=FMath::SmoothStep(0.f,1.2f,float(Now-StillAt));
			if (In1<1) Lay(StillNow-1,StillHeld+Now-StillAt,FilmStills.IsValidIndex(StillNow)?1:1-In1);
			Lay(StillNow,Now-StillAt,In1);
		}
	}
	else
	{
		if (FilmAt<=0)
		{
			if (FilmPlayer->HasError()||Now-FilmBegan>10) {Still();return;}
			if (!FilmPlayer->IsReady()) return;
			float From=0; FParse::Value(FCommandLine::Get(),TEXT("gxfilmfrom="),From);
			if (!FilmPlayer->IsPlaying()) { if (From>0) FilmPlayer->Seek(FTimespan::FromSeconds(From)); FilmPlayer->Play(); return; }
			T=FilmPlayer->GetTime().GetTotalSeconds();
			if (T<=From) return;
			Noise(T);
			FilmAt=T; FilmMoved=Now;
			while (FilmCue<UE_ARRAY_COUNT(GXCues)&&(Film!=GXCues[FilmCue].Film||GXCues[FilmCue].At<From)) FilmCue++;
			UE_LOG(LogTemp,Display,TEXT("GENESIS film plays: %s, %.1f s, %d x %d, by %s"),*Film,Long,FilmPlayer->GetVideoTrackDimensions(INDEX_NONE,INDEX_NONE).X,FilmPlayer->GetVideoTrackDimensions(INDEX_NONE,INDEX_NONE).Y,*FilmPlayer->GetPlayerName().ToString());
		}
		T=FilmPlayer->GetTime().GetTotalSeconds();
		if (T>FilmAt) FilmMoved=Now;
		// Over when it says so, when it went back to its beginning, or when it has stood still for four seconds.
		if (T<FilmAt-1||T>=Long-.06f||(!FilmPlayer->IsPlaying()&&Now-FilmMoved>.3)||Now-FilmMoved>4) { FilmShut=0; EndFilm(); return; }
		FilmAt=FMath::Max(T,FilmAt);
		// The world behind it rests, and is drawn again for the last seconds, so that its light has settled when the film ends on it.
		if (GEngine&&GEngine->GameViewport) GEngine->GameViewport->bDisableWorldRendering=T<Long-4&&UWWUserSettings::Get()->GenRests(true);
		const float Wide=FMath::Max(W,1920.f),High=Wide*9/16; // fills the window; what is over goes off its edges
		H.DrawTexture(FilmPicture,(W-Wide)*K/2,(1080-High)*K/2,Wide*K,High*K,0,0,1,1,FLinearColor::White,BLEND_Opaque);
		const float Close=FMath::SmoothStep(Long-.14f,Long-.02f,T); // a blink, and the game's own picture is there when the eyes open
		if (Close>0) H.DrawRect(FLinearColor(0,0,0,Close),0,0,W*K,1080*K);
	}
	auto Say=[&](const FString& Name,const FString& Words)
	{
		int32 Cut=-1;
		if (Words.Len()>84) for (int32 I=0;I<Words.Len();I++) if (Words[I]==' '&&(Cut<0||FMath::Abs(I-Words.Len()/2)<FMath::Abs(Cut-Words.Len()/2))) Cut=I;
		if (!Name.IsEmpty()) H.Middle(Name,W/2,Cut<0?908:880,GXC::Copper,1.1f);
		if (Cut<0) H.Middle(Words,W/2,940,FLinearColor::White,1.72f);
		else {H.Middle(Words.Left(Cut),W/2,910,FLinearColor::White,1.72f);H.Middle(Words.Mid(Cut+1),W/2,952,FLinearColor::White,1.72f);}
	};
	if (bOpening&&Long<50)
	{
		// ponytail: the short film of 0.8.0 and 0.9.0, for as long as there is no Opening.mp4 of the new story; its lines go with it.
		struct FLine{float Full,Short,Last;const TCHAR *Who,*Az,*En,*Tr;}; // when it begins in the long and in the short film, and for how long it stands
		static const FLine Script[]={
			{.35f,.35f,4.9f,TEXT(""),TEXT("Bura müşahidə stansiyasıdır. Kimsə eşidirsə, biz hələ buradayıq."),TEXT("This is the observatory. If anyone hears this, we are still here."),TEXT("Burası gözlem istasyonu. Duyan varsa, biz hâlâ buradayız.")},
			{11.6f,6.1f,4.05f,TEXT("Rauf"),TEXT("Hər axşam eyni səs. Xəritədə isə sudan başqa heç nə yoxdur."),TEXT("Every evening, the same voice. And the chart shows nothing but water."),TEXT("Her akşam aynı ses. Haritada ise sudan başka bir şey yok.")},
			{17.4f,11.4f,1.4f,TEXT("Nigar"),TEXT("Budur sənin suyun."),TEXT("There is your water."),TEXT("İşte senin suyun.")},
			{19.1f,13.1f,1.95f,TEXT("Rauf"),TEXT("Nigar, bunlar on doqquz il əvvəl yığılıb."),TEXT("Nigar, these were packed nineteen years ago."),TEXT("Nigar, bunlar on dokuz yıl önce katlanmış.")},
			{21.75f,15.75f,2.f,TEXT("Nigar"),TEXT("Onda dua et ki, lazım olmasın."),TEXT("Then we had better not need them."),TEXT("O zaman dua et, lazım olmasın.")},
			{28.6f,19.94f,2.2f,TEXT("Nigar"),TEXT("Mühərrik getdi. Tullanın. İndi."),TEXT("Engine is gone. Get out. Now."),TEXT("Motor gitti. Atlayın. Hemen.")},
			{35.f,22.f,3.1f,TEXT("Rauf"),TEXT("Səsin dalınca gedin. Orada görüşərik."),TEXT("Follow the voice. We meet there."),TEXT("Sesin peşinden gidin. Orada buluşuruz.")},
			{71.2f,41.2f,3.5f,TEXT("Nigar"),TEXT("Mən yerdəyəm... deyəsən, səndən şərqdə. Cavidan şimala düşdü. Sən..."),TEXT("I am down... east of you, I think. Javidan went north. Can you..."),TEXT("Yerdeyim... sanırım senin doğunda. Cavidan kuzeye düştü. Sen...")},
		};
		for (const FLine& L:Script) if (const float From=Long>60?L.Full:L.Short;T>=From&&T<From+L.Last) Say(Called(L.Who),Written(L.Az,L.En,L.Tr));
	}
	else
	{
		while (FilmCue<UE_ARRAY_COUNT(GXCues)&&Film!=GXCues[FilmCue].Film) FilmCue++;
		if (FilmCue<UE_ARRAY_COUNT(GXCues)&&T>=(bStill&&FilmStills.IsEmpty()?FilmCueEnd+1.1f:FMath::Max(GXCues[FilmCue].At,FilmCueEnd+.2f)))
		{
			const auto& Cue=GXCues[FilmCue++];
			const FString Id=Cue.Id;
			auto* Wave=Spoken(Id.StartsWith(TEXT("story_"))?TEXT("Self"):TEXT("Tale"),Id);
			FilmSay=Written(Cue.Words[0],Cue.Words[1],Cue.Words[2]); FilmWho=Called(Cue.Who);
			FilmVoice=Wave?UGameplayStatics::SpawnSound2D(C,Wave,FCString::Strcmp(Cue.Who,TEXT("Ali"))==0?UWWUserSettings::Get()->SelfVolume:WWTalk,1,0,nullptr,false,false):nullptr;
			FilmCueEnd=T+(Wave?Wave->GetDuration():FMath::Max(1.6f,.7f+.06f*FilmSay.Len()));
		}
		if (T<FilmCueEnd+.25f&&!FilmSay.IsEmpty()) Say(FilmWho,FilmSay);
		else if (bStill&&T>FilmCueEnd+1.8f&&T>=(FilmStills.IsEmpty()?0:StillLong)&&!Algo::AnyOf(GXCues,[&](const FGXCue& One){return &One>=GXCues+FilmCue&&Film==One.Film;})) {EndFilm();return;}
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
		FGXPaint P(H,W,K);
		const float Wide=P.Write(Skip,W-36,1032,18,GXC::Muted,nullptr,2);
		if (FilmHold>0) P.Box(W-36-Wide,1048,Wide*FMath::Min(1.f,FilmHold),4,GXC::Copper);
	}
	if (FilmHold>=1) { FilmShut=.9f; EndFilm(); }
}
#undef GX

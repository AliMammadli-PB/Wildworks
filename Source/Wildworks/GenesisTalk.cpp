// What the others say: the engineer's tapes, Sevda's, the friends' calls, GENESIS, and what Ali answers them. Each is a scene of a
// few parts, one voice after another, written by Tools/talk_lines.py from Ali's script. A part with a recording
// (/Game/Genesis/Tale/<id>_<AZ|EN|TR>) lasts as long as it; one without is only read.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWSettings.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

struct FGXPart{const TCHAR* Scene;const TCHAR* Id;const TCHAR* Who;bool After;int32 Rude;const TCHAR* Words[3];}; // After: only the first time; Rude: 1 only with swearing on, -1 only with it off
static const FGXPart GXParts[]={
#include "GenesisTalk.inl"
};
static int32 GXTongue() {static const int32 Of[]={1,0,2};return Of[FMath::Clamp(UWWUserSettings::Get()->Language,0,2)];} // Azerbaijani, English, Turkish
// In the language of the game, or else as it was first spoken, in Azerbaijani, with the words below in the other.
USoundBase* UGenesisSession::Spoken(const TCHAR* Of,const FString& Id)
{
	static const TCHAR* const Names[]={TEXT("_AZ"),TEXT("_EN"),TEXT("_TR")};
	for (const TCHAR* Tongue:{Names[GXTongue()],Names[0]})
	{
		const FString File=Id+Tongue;
		if (auto* Wave=LoadObject<USoundBase>(nullptr,*FString::Printf(TEXT("/Game/Genesis/%s/%s.%s"),Of,*File,*File),nullptr,LOAD_NoWarn|LOAD_Quiet)) return Wave;
	}
	return nullptr;
}
static FString GXPartText(const FGXPart& P) {return P.Words[GXTongue()];}

// A scene begins, and whatever was being said is cut off. False: there is none of that name.
bool UGenesisSession::Air(const FString& Scene,bool bFirst)
{
	TArray<int32> Next;
	const int32 Without=UWWUserSettings::Get()->bRude?-1:1;
	for (int32 I=0;I<UE_ARRAY_COUNT(GXParts);I++) if (const auto& P=GXParts[I];Scene==P.Scene&&(bFirst||!P.After)&&P.Rude!=Without) Next.Add(I);
	if (Next.IsEmpty()) return false;
	Hush();
	Speakers=MoveTemp(Next);OnAir=-1;PartLeft=.3f;Voice=PartLeft+1;
	return true;
}
void UGenesisSession::Hush()
{
	Speakers.Reset();OnAir=-1;Voice=0;Speech=-1;
	if (Radio) Radio->Stop();
	Radio=nullptr;
}
// Voice, which the rest of the game goes by, stays above nothing until the last part has ended.
void UGenesisSession::TalkTick(float Dt)
{
	if (Speakers.IsEmpty()) return;
	if ((PartLeft-=Dt)<=0)
	{
		const int32 At=OnAir<0?0:Speakers.Find(OnAir)+1;
		if (At>=Speakers.Num()) {Hush();return;}
		OnAir=Speakers[At];
		const auto& P=GXParts[OnAir];
		const bool bOwn=FCString::Strcmp(P.Who,TEXT("Ali"))==0;
		const FString Id=P.Id;
		auto* Wave=Spoken(Id.StartsWith(TEXT("story_"))?TEXT("Self"):TEXT("Tale"),Id);
		const float Loud=bOwn?UWWUserSettings::Get()->SelfVolume:1.f;
		Radio=Wave&&Loud>0?UGameplayStatics::SpawnSound2D(C,Wave,Loud,1,0,nullptr,false,false):nullptr;
		PartLeft=(Wave?Wave->GetDuration():FMath::Max(1.8f,.9f+.062f*GXPartText(P).Len()))+.7f;
	}
	Voice=PartLeft+1;
}
// His own words, low in the middle: in two rows when they are long, broken at the space nearest the half.
void UGenesisSession::Subtitle(AWWHUD& H,float W,const FString& Words)
{
	int32 Cut=-1;
	if (Words.Len()>64) for (int32 I=0;I<Words.Len();I++) if (Words[I]==' '&&(Cut<0||FMath::Abs(I-Words.Len()/2)<FMath::Abs(Cut-Words.Len()/2))) Cut=I;
	const FLinearColor Tint(.93f,.9f,.83f);
	if (Cut<0) H.Middle(Words,W/2,884,Tint,1.25f);
	else {H.Middle(Words.Left(Cut),W/2,860,Tint,1.25f);H.Middle(Words.Mid(Cut+1),W/2,892,Tint,1.25f);}
}
void UGenesisSession::DrawTalk(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	if (OnAir<0) return;
	const auto& P=GXParts[OnAir];
	if (FCString::Strcmp(P.Who,TEXT("Ali"))==0) {Subtitle(H,W,GXPartText(P));return;}
	TArray<FString> Words,Rows;
	GXPartText(P).ParseIntoArray(Words,TEXT(" "));
	Rows.AddDefaulted();
	for (const FString& Word:Words)
	{
		if (Rows.Last().Len()+Word.Len()>80) Rows.AddDefaulted();
		Rows.Last()+=(Rows.Last().IsEmpty()?TEXT(""):TEXT(" "))+Word;
	}
	const float High=43+27*Rows.Num(),Top=920-High;
	H.DrawRect(Ink,(W/2-430)*K,Top*K,860*K,High*K);H.DrawRect(Copper,(W/2-430)*K,Top*K,4*K,High*K);
	const FString Who=FCString::Strcmp(P.Who,TEXT("Ilkin"))==0?GX("İlkin","Ilkin","İlkin"):FString(P.Who);
	const FString Of=TaleList().IsValidIndex(Speech)?Tr(TaleList()[Speech].Name[1],TaleList()[Speech].Name[0],TaleList()[Speech].Name[2]):GX("Qəbuledici","Receiver","Alıcı");
	H.Text(Of+TEXT("   /   ")+Who+(FCString::Strcmp(P.Scene,TEXT("call.Rauf"))==0?GX("   (yazı)","   (a recording)","   (kayıt)"):FString()),W/2-407,Top+5,Copper,.82f);
	for (int32 R=0;R<Rows.Num();R++) H.Text(Rows[R],W/2-407,Top+34+27*R,Text,.96f);
}
#undef GX

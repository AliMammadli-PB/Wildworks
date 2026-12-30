// What the others say: the engineer's tapes, Sevda's, the friends' calls, GENESIS, and what Ali answers them. Each is a scene of a
// few parts, one voice after another, written by Tools/talk_lines.py from Ali's script. A part with a recording
// (/Game/Genesis/Tale/<id>_<AZ|EN|TR>) lasts as long as it; one without is only read.
#include "GenesisSession.h"
#include "Misc/PackageName.h"
#include "GenesisSignal.h"
#include "GenesisRoom.h"
#include "WWDiary.h"
#include "WWCharacter.h"
#include "GenesisPaint.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Algo/AnyOf.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#define GX(A,E,T) Written(TEXT(A),TEXT(E),TEXT(T)) // all of this file is subtitles

struct FGXPart{const TCHAR* Scene;const TCHAR* Id;const TCHAR* Who;bool After;int32 Rude;const TCHAR* Words[3];}; // After: only the first time; Rude: 1 only with swearing on, -1 only with it off
static const FGXPart GXParts[]={
#include "GenesisTalk.inl"
	{TEXT("new"),TEXT(""),TEXT(""),false,0,{TEXT(""),TEXT(""),TEXT("")}}, // from here on the story of 23:16 (GenesisSignal.cpp)
#include "GenesisStory2316.inl"
};
static bool GXToldNow(int32 I) {static const int32 First=[]{int32 N=0;while (FCString::Strcmp(GXParts[N].Scene,TEXT("new"))!=0) N++;return N;}();return FGXSignal::Old()?I<First:I>First;}
static int32 GXTongue(int32 Setting) {static const int32 Of[]={1,0,2};return Of[FMath::Clamp(Setting,0,2)];} // the settings count English, Azerbaijani, Turkish; the lines Azerbaijani, English, Turkish
FString UGenesisSession::Written(const TCHAR* Az,const TCHAR* En,const TCHAR* Turkish) {const int32 L=UWWUserSettings::Get()->WrittenIn();return L==1?Az:L==2?Turkish:En;}
// In the language of the voices, or else as it was first spoken, in Azerbaijani. The words below have a language of their own.
USoundBase* UGenesisSession::Spoken(const TCHAR* Of,const FString& Id)
{
	FString In,Name;
	if (Id.Split(TEXT("/"),&In,&Name)) return Spoken(*In,Name); // the lines of 23:16 bring their own folder (voice() in Tools/story_lines.py)
	static const TCHAR* const Names[]={TEXT("_AZ"),TEXT("_EN"),TEXT("_TR")};
	for (const TCHAR* Tongue:{Names[GXTongue(UWWUserSettings::Get()->SpokenIn())],Names[0]})
	{
		const FString File=Id+Tongue;
		if (auto* Wave=LoadObject<USoundBase>(nullptr,*FString::Printf(TEXT("/Game/Genesis/%s/%s.%s"),Of,*File,*File),nullptr,LOAD_NoWarn|LOAD_Quiet)) return Wave;
	}
	return nullptr;
}
FString UGenesisSession::SpokenAt(const FString& Id) // the same for one who only wants it fetched: "Tale/N_...", empty if nobody has said it
{
	static const TCHAR* const Names[]={TEXT("_AZ"),TEXT("_EN"),TEXT("_TR")};
	for (const TCHAR* Tongue:{Names[GXTongue(UWWUserSettings::Get()->SpokenIn())],Names[0]})
		if (const FString File=TEXT("/Game/Genesis/")+Id+Tongue;FPackageName::DoesPackageExist(File)) return File;
	return FString();
}
static bool GXHere(const TCHAR* Scene) {return FCString::Strncmp(Scene,TEXT("s12."),4)==0||FCString::Strncmp(Scene,TEXT("s20.f"),5)==0||FCString::Strncmp(Scene,TEXT("yuxu."),5)==0;} // where the others stand beside him
static FString GXPartText(const FGXPart& P) {return P.Words[GXTongue(UWWUserSettings::Get()->WrittenIn())];}

// What he says only when he knows, or does not know, something.
bool UGenesisSession::Fits(const FString& Id) const
{
	if (Id==TEXT("story_lever_1")) return S->Seen.Contains("Confession"); // there he speaks of his own minute: not before he has told of it
	if (Id.StartsWith(TEXT("story_tape_"))) return UWWUserSettings::Get()->SelfTalk>0; // what he answers an old recording: not with his thoughts off
	if (Id==TEXT("D047")||Id==TEXT("X002")) return S->Milestones.Contains("Cup")==(Id==TEXT("D047")); // who Tofiq is, he has from the cup
	return true;
}
// A scene begins, and whatever was being said is cut off. False: there is none of that name.
bool UGenesisSession::Air(const FString& Scene,bool bFirst)
{
	const FWWStep Step1(TEXT("a talk begins"));
	TArray<int32> Next;
	const int32 Without=UWWUserSettings::Get()->bRude?-1:1;
	for (int32 I=0;I<UE_ARRAY_COUNT(GXParts);I++) if (const auto& P=GXParts[I];GXToldNow(I)&&Scene==P.Scene&&(bFirst||!P.After)&&P.Rude!=Without&&Fits(P.Id)) Next.Add(I);
	if (Next.IsEmpty()) return false;
	Hush();
	Speakers=MoveTemp(Next);AiredNow=Scene;OnAir=-1;PartLeft=.3f;Voice=PartLeft+1;bGrave=Scene.StartsWith(TEXT("scene."));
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
		if (At>=Speakers.Num()) {AiredLast=AiredNow;Hush();return;}
		OnAir=Speakers[At];
		const auto& P=GXParts[OnAir];
		const bool bOwn=FCString::Strcmp(P.Who,TEXT("Ali"))==0;
		const FString Id=P.Id;
		auto* Wave=Spoken(Id.StartsWith(TEXT("story_"))||Id.StartsWith(TEXT("lonely_"))?TEXT("Self"):TEXT("Tale"),Id);
		const float Loud=bOwn?UWWUserSettings::Get()->SelfVolume:WWTalk;
		Radio=Wave&&Loud>0?UGameplayStatics::SpawnSound2D(C,Wave,Loud,1,0,nullptr,false,false):nullptr;
		const float Dull=bOwn?0:FCString::Strncmp(P.Scene,TEXT("tape."),5)==0?2800:!FGXSignal::Old()&&!GXHere(P.Scene)?3200:0; // recorded in a room, heard here out of the receiver
		if (Radio&&Dull>0) {Radio->SetLowPassFilterEnabled(true);Radio->SetLowPassFilterFrequency(Dull);}
		if (Id.Contains(TEXT("/"))) UE_LOG(LogTemp,Display,TEXT("GENESIS voice: %s, %s, %s"),P.Scene,*Id,Wave?*FString::Printf(TEXT("%.1f s%s"),Wave->GetDuration(),Dull>0?TEXT(", out of the receiver"):TEXT("")):TEXT("nobody says it"));
		if (Signal&&GXHere(P.Scene)&&FCString::Strcmp(P.Who,TEXT("Rauf"))==0) if (auto* He=Cast<AGXGuest>(Signal->Friend())) He->Hear(Id); // he sits there
		PartLeft=(Wave?Wave->GetDuration():FMath::Max(1.8f,.9f+.062f*GXPartText(P).Len()))+.7f;
	}
	Voice=PartLeft+1;
}
// His own words, low in the middle: in two rows when they are long, broken at the space nearest the half.
void UGenesisSession::Subtitle(AWWHUD& H,float W,float K,const FString& Words)
{
	int32 Cut=-1;
	const float Z=UWWUserSettings::Get()->Letters();
	if (Words.Len()*Z>64) for (int32 I=0;I<Words.Len();I++) if (Words[I]==' '&&(Cut<0||FMath::Abs(I-Words.Len()/2)<FMath::Abs(Cut-Words.Len()/2))) Cut=I;
	const FLinearColor Tint(.93f,.9f,.83f);
	const FString First=Cut<0?Words:Words.Left(Cut),Second=Cut<0?FString():Words.Mid(Cut+1);
	const float Foot=(Cut<0?884:892)-Lift(),Top=Cut<0?Foot:Foot-32*Z;
	// A soft dark ground under them: over the snow, the sky or the radio in his hand they were not to be read.
	FGXPaint P(H,W,K);
	const float Half=FMath::Max(P.Long(First,23*Z),Second.IsEmpty()?0.f:P.Long(Second,23*Z))/2+14,Y0=Top-7,Y1=Foot+34*Z;
	const FLinearColor Shade1(0,0,0,.46f),Clear1(0,0,0,0);
	P.Across(W/2-Half-70,W/2-Half,Y0,Y1,Clear1,Shade1);P.Across(W/2-Half,W/2+Half,Y0,Y1,Shade1,Shade1);P.Across(W/2+Half,W/2+Half+70,Y0,Y1,Shade1,Clear1);
	H.Middle(First,W/2,Top,Tint,1.25f*Z);
	if (!Second.IsEmpty()) H.Middle(Second,W/2,Foot,Tint,1.25f*Z);
}
FString UGenesisSession::Called(const FString& Who) const
{
	return Who==TEXT("Rauf")?GX("Cavidan","Javidan","Cavidan"):Who==TEXT("Ilkin")?GX("İlkin","Ilkin","İlkin"):Who==TEXT("Ali")?GX("Əli","Ali","Ali"):Who==TEXT("Young")?GX("Gənc Əli","Young Ali","Genç Ali"):Who==TEXT("Archive")?GX("Arxiv","Archive","Arşiv")
		:Who==TEXT("Officer")?GX("Növbətçi","Duty officer","Nöbetçi"):Who==TEXT("Patrol")?GX("Patrul","Patrol","Devriye"):Who==TEXT("Cup")?GX("Fincan","The cup","Fincan"):Who==TEXT("Tape")?GX("Əli, yorğun səslə","Ali, in a tired voice","Ali, yorgun bir sesle"):Who==TEXT("Knock")||Who==TEXT("Cap")?FString():Who;
}
void UGenesisSession::DrawTalk(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	if (OnAir<0) return;
	const auto& P=GXParts[OnAir];
	if (FCString::Strcmp(P.Who,TEXT("Ali"))==0) {Subtitle(H,W,K,GXPartText(P));return;}
	if (FCString::Strcmp(P.Who,TEXT("Cap"))==0) {H.Middle(GXPartText(P),W/2,892-Lift(),Smoky,1.15f*UWWUserSettings::Get()->Letters());return;} // a sound
	if (!FGXSignal::Old()) {DrawWords(H,Called(P.Who)+(GXHere(P.Scene)?FString():TEXT("   /   ")+(FCString::Strcmp(P.Who,TEXT("Tape"))==0?GX("Lent","Tape","Bant"):GX("Radio","Radio","Radyo"))),GXPartText(P),935,W,K);return;}
	static const TCHAR* const Tapes[]={TEXT("scene.confession"),TEXT("scene.computer"),TEXT("scene.knock"),TEXT("scene.order")};
	const bool bTape=Algo::AnyOf(Tapes,[&](const TCHAR* K){return FCString::Strcmp(P.Scene,K)==0;});
	const FString Who=Called(P.Who);
	// Who stands here has no receiver before the name: he himself, and the two in the boat.
	const bool bHere=FCString::Strcmp(P.Who,TEXT("Ali"))==0||FCString::Strncmp(P.Scene,TEXT("scene.shore"),11)==0||FCString::Strncmp(P.Scene,TEXT("scene.wait"),10)==0;
	const FString Of=TaleList().IsValidIndex(Speech)?Written(TaleList()[Speech].Name[1],TaleList()[Speech].Name[0],TaleList()[Speech].Name[2]):bTape?GX("Arxiv","Archive","Arşiv"):GX("Qəbuledici","Receiver","Alıcı");
	DrawWords(H,bHere||FCString::Strcmp(P.Who,TEXT("Cup"))==0?Who:Of+(Who.IsEmpty()?FString():TEXT("   /   ")+Who)+(FCString::Strcmp(P.Scene,TEXT("call.Rauf"))==0||FCString::Strcmp(P.Scene,TEXT("call.rest"))==0||FCString::Strncmp(P.Scene,TEXT("tape."),5)==0?GX("   (yazı)","   (a recording)","   (kayıt)"):FString()),GXPartText(P),920-Lift(),W,K);
}
#undef GX

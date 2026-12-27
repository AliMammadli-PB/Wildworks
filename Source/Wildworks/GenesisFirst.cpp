// The first half hour, made plain: what the next step still needs, a word before hunger, the first ore that comes in by itself, a sign for
// whoever has been standing at one goal for three minutes, and a log of the minutes for a trial. Plan: Oyun dizayneri's design/ilk-30/plan.md.
#include "GenesisSession.h"
#include "GenesisTables.h"
#include "GenesisCards.h"
#include "GenesisLearn.h"
#include "GenesisCoop.h"
#include "WWDiary.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWSettings.h"
#include "WWSound.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "TimerManager.h"
#define GX(A,B,T) Tr(TEXT(A),TEXT(B),TEXT(T))

// What the rest of a goal is made of, and how much of it is at hand. Nothing for what machines
// make and for what is picked up from the ground: there the goal's own words are enough.
TArray<UGenesisSession::FGXNeed> UGenesisSession::Needs(const FGXGoal& G) const
{
	if (Lore->Owns(G)) return Lore->Needs(G);
	TArray<FGXNeed> Out;
	if (G.Auto||Reached(G)>=G.Count) return Out;
	const auto* D=S->Def(G.Item);
	if (!D) return Out;
	for (const auto& T:D->Cost)
	{
		int32 Here=Has(T.Item);
		for (const auto& P:S->Sites) if (P.U.Kind==G.Item) Here+=WWStacks::Count(P.Given,T.Item); // nor what lies in its plan already
		if (D->Requires=="Kiln") for (const auto& U:S->Units) if (U.Kind=="Kiln") Here+=WWStacks::Count(U.Input,T.Item); // what lies in the fire is not missing
		Out.Add({Name(T.Item),Here,T.Count*(G.Count-Reached(G)),T.Item});
	}
	return Out;
}
int32 UGenesisSession::Gathered(const FGXGoal& G) const
{
	if (G.Count!=1) return -1;
	int32 Have=0,Need=0;
	for (const auto& N:Needs(G)) {Have+=FMath::Min(N.Have,N.Need);Need+=N.Need;}
	return Need>0?100*Have/Need:-1;
}
bool UGenesisSession::Toward(FName K)
{
	const auto* G=StillGoal&&StillEra==S->Era?StillGoal:NextGoal(); // that of a second ago: the last piece of it reads 40 / 40
	if (!G||G->Auto) return false;
	int32 Have=0,Need=0;
	if (G->Item==K&&G->Count>1) {Have=Reached(*G);Need=G->Count;}
	else for (const auto& N:Needs(*G)) if (N.Item==K) {Have=FMath::Min(N.Have,N.Need);Need=N.Need;}
	if (Need<=0) return false;
	ToastSum=FString::Printf(TEXT("%d / %d"),Have,Need);bToastFull=Have>=Need;
	return true;
}
void UGenesisSession::Chime()
{
	if (C->UiSelect.IsEmpty()) return;
	UGameplayStatics::PlaySound2D(C,C->UiSelect[0],.6f*WWFx);
	FTimerHandle After;
	C->GetWorldTimerManager().SetTimer(After,FTimerDelegate::CreateWeakLambda(C.Get(),[Who=C.Get()]{UGameplayStatics::PlaySound2D(Who,Who->UiSelect[0],.6f*WWFx,1.335f);}),.12f,false);
}
void UGenesisSession::ReachTick(bool bQuiet)
{
	// The goal that stood large a second ago has been met. A new age has a banner of its own.
	if (const auto* Now=NextGoal();Now&&StillGoal&&StillGoal!=Now&&StillEra==S->Era&&EraShow<=0&&Reached(*StillGoal)>=StillGoal->Count)
		if (const FName Met=*FString::Printf(TEXT("Goal.%d.%s%s"),S->Era,*StillGoal->Item.ToString(),StillGoal->Auto?TEXT(".Auto"):TEXT(""));!S->Seen.Contains(Met))
		{
			S->Seen.Add(Met);
			GoalMet=StillGoal;GoalMetTill=C->GetWorld()->GetTimeSeconds()+2.5;
			Chime();
		}
	// The side goals. Those a save comes with are not news.
	for (const auto& Side:SideGoals()) if (Reached(Side.Goal)>=Side.Goal.Count)
	{
		const FName Met=*(TEXT("Side.")+Side.Goal.Item.ToString());
		if (S->Seen.Contains(Met)||(bSidesRead&&(!bQuiet||ToastTime>0))) continue;
		S->Seen.Add(Met);
		if (!bSidesRead) continue;
		Feedback(GX("Əlavə məqsəd hazırdır: çantaya +1 slot","Side goal done: one more slot in the pack","Yan hedef tamam: çantaya +1 slot"));ToastTime=5;
		Chime();
	}
	bSidesRead=true;
	// What went on without him, within sixty metres.
	for (const auto& U:S->Units)
	{
		const bool bTrap=U.Kind=="Trap";
		if (!bTrap&&U.Kind!="Kiln") continue;
		const int32 Burns=bTrap?U.Output.IsEmpty():S->InKiln(U);
		int32& Was=Awaited.FindOrAdd(U.Id,Burns);
		if (Burns>0||U.Output.IsEmpty()) {Was=Burns;continue;}
		const double Off=FVector::DistSquared(U.Pos,C->GetActorLocation());
		if (IsModal()&&Off<400.*400) Was=0; // he stands at it with its window open
		if (Was<=0||!bQuiet||ToastTime>0||(bTrap&&S->Time-TrapSaid<240)||Off>6000.*6000) continue;
		Was=0;
		if (bTrap) {TrapSaid=S->Time;Feedback(GX("Tələyə ov düşdü","The trap has caught something","Tuzağa av düştü"));}
		else Feedback(GX("Soba işini bitirdi: ","The kiln is done: ","Ocak işini bitirdi: ")+FString::Printf(TEXT("%d %s"),U.Output[0].Count,*Name(U.Output[0].Item)));
		ToastTime=5;C->Sound(C->UiSelect,.6f);
	}
}
// Once a second.
void UGenesisSession::FirstTick()
{
	if (Title||bFilm||NoSave) return;
	const auto* Want=NextGoal();
	const FName Its=Want?Want->Item:NAME_None;
	int32 Got=0;
	if (Want) {Got=Reached(*Want)*10000;for (const auto& N:Needs(*Want)) Got+=FMath::Min(N.Have,N.Need);}
	const int32 Bears=Carried();const bool bMore=Bears>StillPack;StillPack=Bears; // whoever cuts trees for the house is not standing still
	if (Its!=StillOf||Got!=StillHad||bMore)
	{
		if (Its!=StillOf) Jot(FString::Printf(TEXT("goal,%d,%s"),S->Era+1,*Its.ToString()));
		StillOf=Its;StillHad=Got;StillFor=0;
	}
	else if (!IsModal()&&!C->bMenu&&Sleep<=0) StillFor++;

	const bool bQuiet=ToastTime<=0&&Voice<=0&&Sleep<=0&&EraShow<=0&&!IsModal()&&!C->bMenu;
	ReachTick(bQuiet);
	StillGoal=Want;StillEra=S->Era;
	// Hunger is named once while there is still time to look for something.
	if (bQuiet&&S->Need()>0&&S->Food<60&&S->Food>=25&&!S->Seen.Contains("EatSaid"))
	{
		S->Seen.Add("EatSaid");
		Feedback(FString::Printf(TEXT("%s   "),*WWKeySays("Eat"))+GX("Acmağa başlamısan. Giləmeyvə yığ və ye","You are getting hungry. Pick berries and eat","Acıkmaya başladın. Böğürtlen topla ve ye"));ToastTime=8;
	}
	// The first ore that a belt lays into a chest: what all of it was for. Told by a chest that fills while no window is open.
	if (!S->Seen.Contains("FirstHaul"))
	{
		if (S->Age()>2) S->Seen.Add("FirstHaul"); // long past it
		else for (const auto& L:S->Links) if (UGenesisSave::IsBelt(L.Kind)) if (const int32* At=S->Index.Find(L.To);At&&UGenesisSave::Crate(S->Units[*At].Kind))
		{
			int32 Lies=0;
			for (const auto& T:S->Units[*At].Input) Lies+=T.Count;
			int32& Was=HaulWas.FindOrAdd(L.To,Lies);
			const bool bCame=Lies>Was&&!IsModal();
			Was=Lies;
			if (!bCame||!bQuiet) continue;
			S->Seen.Add("FirstHaul");Jot(TEXT("first haul"));
			C->Sound(C->UiSelect,1.f);
			if (FriendsHaul()) break;
			Feedback(GX("Filiz özü yığılır. Əllərin başqa işə qaldı","The ore comes in by itself. Your hands are free for other work","Cevher kendi birikiyor. Ellerin başka işe kaldı"));ToastTime=8;
			Self("works");
			break;
		}
	}
}
// Three minutes at one goal and nothing gathered: its line glows for six seconds, and again every two minutes. Only in the first three ages; later a goal takes its time.
float UGenesisSession::StillGlow() const
{
	if (S->Era>2||StillFor<180||(StillFor-180)%120>=6) return 0;
	return .5f-.5f*FMath::Cos(float(C->GetWorld()->GetRealTimeSeconds())*4);
}
// For a trial with new players, in the packaged game too: -wwtrial writes the minutes of a play into Saved/trial.csv: real minutes since the start, the game's
// day and hour, what happened. The file stays on this computer.
// In a few words where the player is and what the world has to carry: with every line of the diary on how it goes (WWDiary.h). No names.
FString UGenesisSession::Whereabouts() const
{
	if (!S||!C) return FString();
	const FVector P=C->GetActorLocation()/100;
	const float H=Hour();
	return FString::Printf(TEXT("at %.0f %.0f %.0f m, day %d %02d:%02d, weather %d, era %d, %d buildings, %d links, %d things about%s%s"),P.X,P.Y,P.Z,int32((S->Time/180+8)/24)+1,int32(H),int32(H*60)%60,Weather,S->Era,S->Units.Num(),S->Links.Num(),Items.Num(),
		Tables->bChess?TEXT(", at the chess board"):Tables->bDomino?TEXT(", at the dominoes"):Parlour->bCards?TEXT(", at the cards"):C->bMenu?TEXT(", in the menu"):C->bPack?TEXT(", in the pack"):C->bBuild?TEXT(", building"):Title?TEXT(", on the title"):C->bSwim?TEXT(", swimming"):TEXT(""),FGXCoop::Get().Two()?(bGuest?TEXT(", a friend's guest"):TEXT(", with a friend")):TEXT(""));
}
void UGenesisSession::Jot(const FString& What) const
{
	static const bool bOn=FParse::Param(FCommandLine::Get(),TEXT("wwtrial"));
	if (!S) return;
	WWNote(TEXT("STORY %s | %s"),*What,*Whereabouts());
	if (!bOn) return;
	static const double From=FPlatformTime::Seconds();
	const float H=Hour();
	FFileHelper::SaveStringToFile(FString::Printf(TEXT("%.1f,%d,%02d:%02d,%s\n"),(FPlatformTime::Seconds()-From)/60,int32((S->Time/180+8)/24)+1,int32(H),int32(H*60)%60,*What),
		*(FPaths::ProjectSavedDir()/TEXT("trial.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM,&IFileManager::Get(),FILEWRITE_Append);
}
#undef GX

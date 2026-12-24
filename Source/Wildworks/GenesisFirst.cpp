// The first half hour, made plain: what the next step still needs, a word before hunger, the first ore that comes in by itself, a sign for
// whoever has been standing at one goal for three minutes, and a log of the minutes for a trial. Plan: Oyun dizayneri's design/ilk-30/plan.md.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWSettings.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#define GX(A,B,T) Tr(TEXT(A),TEXT(B),TEXT(T))

// Four parts on four hills are no house: they count when they stand within nine metres of one foundation. Where none stands (a game begun in a later
// age, the tests) it goes by what has been made.
UGenesisSession::FGXHome UGenesisSession::Home() const
{
	FGXHome Best;
	bool bAny=false;
	if (!NoSave) for (const auto& B:S->Units) if (B.Kind=="Base")
	{
		bAny=true;
		FGXHome One;One.Base=1;
		for (const auto& U:S->Units)
		{
			if (FVector::DistSquared2D(U.Pos,B.Pos)>900.*900) continue;
			One.Walls+=U.Kind=="Wall"||U.Kind=="Window";
			One.Door|=int32(U.Kind=="Door");
			One.Roof|=int32(U.Kind=="Roof"||U.Kind=="RoofSlope"||U.Kind=="RoofPeak");
		}
		if (One.Sum()*100+FMath::Min(One.Walls,3)>Best.Sum()*100+FMath::Min(Best.Walls,3)) Best=One;
		if (Best.Sum()>3) return Best;
	}
	if (bAny) return Best;
	auto Of=[&](FName K){return WWStacks::Count(S->Made,K);};
	Best.Base=Of("Base")>0;Best.Walls=Of("Wall")+Of("Window");Best.Door=Of("Door")>0;Best.Roof=Of("Roof")>0;
	return Best;
}
// What the rest of a goal is made of, and how much of it is at hand; of a house the parts that are not there yet. Nothing for what machines
// make and for what is picked up from the ground: there the goal's own words are enough.
TArray<UGenesisSession::FGXNeed> UGenesisSession::Needs(const FGXGoal& G) const
{
	TArray<FGXNeed> Out;
	if (G.Auto||Reached(G)>=G.Count) return Out;
	if (G.Item=="House")
	{
		const auto Now=Home();
		if (const int32 Laid1=WWStacks::Count(S->Made,"Trap");Laid1>0&&Now.Base+Now.Walls+Now.Door+Now.Roof<=0) // he lives by the hunt
		{
			Out.Add({Name("Trap"),Laid1,G.OrCount});
			return Out;
		}
		if (!Now.Base) Out.Add({GX("bünövrə","foundation","temel"),0,1});
		if (Now.Walls<3) Out.Add({Now.Walls==2?GX("1 divar","1 wall","1 duvar"):FString::FromInt(3-Now.Walls)+GX(" divar"," walls"," duvar"),0,1});
		if (!Now.Door) Out.Add({GX("qapı","door","kapı"),0,1});
		if (!Now.Roof) Out.Add({GX("dam","roof","çatı"),0,1});
		return Out;
	}
	const auto* D=S->Def(G.Item);
	if (!D) return Out;
	for (const auto& T:D->Cost)
	{
		int32 Here=Has(T.Item);
		if (D->Requires=="Kiln") for (const auto& U:S->Units) if (U.Kind=="Kiln") Here+=WWStacks::Count(U.Input,T.Item); // what lies in the fire is not missing
		Out.Add({Name(T.Item),Here,T.Count*(G.Count-Reached(G))});
	}
	return Out;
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
	// Hunger is named once while there is still time to look for something.
	if (bQuiet&&S->Need()>0&&S->Food<60&&S->Food>=25&&!S->Seen.Contains("EatSaid"))
	{
		S->Seen.Add("EatSaid");
		Feedback(FString::Printf(TEXT("%s   "),*WWKeyName(WWKey("Eat")))+GX("Acmağa başlamısan. Giləmeyvə yığ və ye","You are getting hungry. Pick berries and eat","Acıkmaya başladın. Böğürtlen topla ve ye"));ToastTime=8;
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
void UGenesisSession::Jot(const FString& What) const
{
	static const bool bOn=FParse::Param(FCommandLine::Get(),TEXT("wwtrial"));
	if (!bOn||!S) return;
	static const double From=FPlatformTime::Seconds();
	const float H=Hour();
	FFileHelper::SaveStringToFile(FString::Printf(TEXT("%.1f,%d,%02d:%02d,%s\n"),(FPlatformTime::Seconds()-From)/60,int32((S->Time/180+8)/24)+1,int32(H),int32(H*60)%60,*What),
		*(FPaths::ProjectSavedDir()/TEXT("trial.csv")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM,&IFileManager::Get(),FILEWRITE_Append);
}
#undef GX

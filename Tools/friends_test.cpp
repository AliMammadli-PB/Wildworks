// Plays the first half hour of the two friends without the engine: the rules of Source/Wildworks/GenesisFriends.h against several players' timelines.
//   g++ -std=c++20 -Wall -Wextra Tools/friends_test.cpp -o /tmp/friends_test && /tmp/friends_test
#include "../Source/Wildworks/GenesisFriends.h"
#include <cstdio>
#include <random>
#include <string>
#include <vector>
using namespace WWFriends;

// Minutes of real time; a day is 72 minutes, it begins at 8:00 and the first morning (6:00) comes at minute 66, or when he sleeps.
// Stone: the Neolithic begins, and with it the hauling for the house, which is laid evenly until House; Ilkin's second tape is heard then.
struct FPlayer{const char* Name;double Call,Stone,House,Fire,Pick,Copper,Slept,Power,Haul,Iron;double Page=1e9;bool bShort=true,bTalks=true;double Tower=1e9;};
struct FSaid{std::string What;double At;};
static int Bad=0;
static void Expect(bool Good,const std::string& What){printf("  %s %s\n",Good?"ok  ":"FAIL",What.c_str());Bad+=!Good;}

// LoadEvery: seconds between leaving the game and coming back; what was on the air then is cut off, and only what the save holds is left.
static std::vector<FSaid> Play(const FPlayer& P,int LoadEvery=0,double Until=90)
{
	std::vector<FSaid> Out;
	FNow N;N.bShort=P.bShort;N.bTalks=P.bTalks;
	ESay On=ESay::None;double Ends=0,Last=-1e6,Own=-1e6,Toast=0,Tape=-1e6;bool bSearch=false,bSearchSaid=false;
	Out.push_back({"call",P.Call});Last=P.Call*60+16;
	for (double T=P.Call*60+16;T<Until*60;T++)
	{
		const double M=T/60;
		if (LoadEvery&&int(T)%LoadEvery==0) {On=ESay::None;Last=-1e6;Own=-1e6;Toast=0;Tape=-1e6;}
		if (On!=ESay::None)
		{
			if (T<Ends) continue;
			(On==ESay::Rest?N.bRest:On==ESay::Rauf?N.bRauf:On==ESay::Smoke?N.bSmoke:On==ESay::Promise?N.bPromise:On==ESay::Handle?N.bHandle:On==ESay::Hangar?N.bHangar:On==ESay::Glass?N.bGlass:On==ESay::Table?N.bTable:N.bLast)=true;
			static const char* const Names[]={"","rest","Rauf","smoke","promise","handle","meet","hangar","glass","table","last"};
			Out.push_back({Names[int(On)],M});Last=T;On=ESay::None;
			continue;
		}
		N.Age=M>=P.Iron?3:M>=P.Copper?2:M>=P.Stone?1:0;
		const bool bHouse=M>=P.House,bMorning=M>=(P.Slept>0?P.Slept:66);
		if (!bSearch&&Begins(P.bShort,N.Age,bHouse,bMorning,bMorning?1:0,M>=P.Page)) bSearch=true;
		if (bSearch&&!bSearchSaid&&T>=Toast&&T-Own>1.5) {bSearchSaid=true;Out.push_back({"search",M});Toast=T+8;Last=T;}
		for (double At:{P.Fire,P.Pick,P.House,P.Copper,P.Power,P.Haul}) if (T>=At*60&&T<At*60+1) Own=T+4; // his own line on the deed
		if (M>=P.Haul&&!N.bHaul&&T>=Toast) {N.bHaul=true;Out.push_back({"free",M});Toast=T+8;Last=T-12;if (!bSearch) bSearch=true;bSearchSaid=true;}
		if (T>=P.Stone*60+5&&T<P.Stone*60+40) Tape=T;
		N.bSearch=bSearch;N.bQuiet=T>=Toast&&T>Tape;N.Alone=T-Last;N.Still=T-Own;N.Other=T-Tape;
		N.Laid=bHouse?1:M<P.Stone?0:float((M-P.Stone)/(P.House-P.Stone));N.bDusk=M>=30&&!bMorning;
		N.bFire=M>=P.Fire&&(M<P.Fire+2);N.bPick=M>=P.Pick;N.House=bHouse?T-P.House*60:-1;N.bPower=M>=P.Power;N.bTower=M>=P.Tower&&M<P.Tower+1;
		N.bAnyPage=N.bSnow=M>=P.Page;
		On=Next(N);
		if (On==ESay::Meet) {N.bMeet=true;Out.push_back({"meet",M});Toast=T+8;On=ESay::None;}
		else if (On!=ESay::None) Ends=T+(On==ESay::Hangar?18:On>=ESay::Glass?11:4); // the old recordings with his answer
	}
	return Out;
}
static double At(const std::vector<FSaid>& L,const std::string& W){for (const auto& S:L) if (S.What==W) return S.At;return -1;}
static int Times(const std::vector<FSaid>& L,const std::string& W){int N=0;for (const auto& S:L) N+=S.What==W;return N;}

int main()
{
	const FPlayer Slow{"the order of b19, unhurried",.5,5,22,24,26,30,45,45,52,62};
	const FPlayer Quick{"the order of b19, quick: the belt on the first evening",.5,3,13,14.5,15.5,18,1e9,27,31,40};
	const FPlayer Late{"the order of b19, the house only after dark",.5,8,38,40,42,46,60,58,66,75};
	for (const auto& P:{Slow,Quick,Late})
	{
		printf("%s\n",P.Name);
		const auto L=Play(P);double Gap=0,Half=0,Was=0;int Words=0;
		for (const auto& S:L) {printf("    %5.1f  %s\n",S.At,S.What.c_str());if (S.At<=P.Haul+1) {Gap=std::max(Gap,S.At-Was);if (Was<30) Half=std::max(Half,S.At-Was);Was=S.At;Words++;}}
		printf("    longest silence %.1f min, in the first half hour %.1f; %d words up to the first ore\n",Gap,Half,Words);
		Expect(Gap<=15,"never more than 15 minutes without them");
		Expect(Half<=12,"in the first half hour never more than 12");
		Expect(Words>=10,"ten words or more up to the first ore");
		Expect(At(L,"rest")>=P.Power&&At(L,"rest")-P.Power<=1,"the rest of her call within a minute of the first current");
		Expect(At(L,"Rauf")>At(L,"rest")&&At(L,"Rauf")>=P.Haul&&At(L,"Rauf")-P.Haul<=1,"then Rauf, within a minute of the first ore");
		bool bOnce=true;for (const char* W:{"rest","Rauf","smoke","promise","handle","search","hangar","glass","table","last"}) bOnce&=Times(L,W)<=1;
		Expect(bOnce,"nothing twice");
	}
	printf("others\n");
	FPlayer Old=Quick;Old.bShort=false;
	{const auto L=Play(Old);Expect(At(L,"smoke")<0&&At(L,"rest")<0&&At(L,"Rauf")<0&&At(L,"promise")<0,"a world from before hears none of it");Expect(At(L,"hangar")<0&&At(L,"search")>=18&&At(L,"search")<18.5,"and its search begins with the Copper Age as before");}
	Expect(At(Play(Quick),"free")>0&&At(Play(Quick),"search")<0,"whoever has the belt first is told by the ore, not a second time in the morning");
	{FPlayer P=Slow;P.Page=33;const auto L=Play(P);Expect(At(L,"rest")<0&&At(L,"Rauf")>0,"her page read first: the snow is not told again, Rauf is still heard");}
	{FPlayer P=Slow;P.Page=7;const auto L=Play(P);Expect(At(L,"glass")<0&&At(L,"table")<0&&At(L,"last")<0,"whoever reads a page of theirs early hears no more of the old recordings");}
	{FPlayer P=Slow;P.bTalks=false;const auto L=Play(P);Expect(At(L,"smoke")<0&&At(L,"handle")<0&&At(L,"promise")<0&&At(L,"rest")>0&&At(L,"Rauf")>0,"his thoughts off: the news still comes");}
	{FPlayer P=Slow;P.Tower=12;Expect(Times(Play(P),"meet")==1,"at the observatory, once");}
	Expect(!Begins(true,2,true,false,0,false)&&Begins(true,2,false,false,0,false)&&Begins(true,0,true,true,1,false)&&Begins(true,0,false,true,3,false)&&Begins(true,3,true,false,0,false),"the search: a house waits for the morning, nobody waits for ever");

	// Left and loaded again and again, at any second, also in the middle of a word.
	std::mt19937 R(7);int Lost=0,Twice=0,Order=0;
	for (int I=0;I<2000;I++)
	{
		auto Any=[&](double A,double B){return std::uniform_real_distribution<double>(A,B)(R);};
		FPlayer P{"any",Any(.2,2),0,0,0,0,0,0,0,0,0};
		P.Stone=P.Call+Any(1,8);P.House=P.Stone+Any(5,25);P.Fire=P.House+Any(.5,6);P.Pick=P.House+Any(.5,8);P.Copper=P.House+Any(1,10);P.Slept=Any(0,1)<.5?P.House+Any(1,15):1e9;P.Power=P.Copper+Any(1,12);P.Haul=P.Power+Any(.5,12);P.Iron=P.Haul+Any(2,20);
		const auto L=Play(P,int(Any(23,600)),P.Haul+15);
		Lost+=At(L,"rest")<0||At(L,"Rauf")<0||Times(L,"search")+Times(L,"free")<1;Order+=At(L,"Rauf")<At(L,"rest");
		double Was=0;for (const char* W:{"hangar","glass","table","last"}) if (const double M=At(L,W);M>=0) {Order+=M<Was;Was=M;for (const auto& S:L) Order+=S.At<M&&(S.What=="search"||S.What=="free");}
		for (const char* W:{"rest","Rauf","smoke","promise","handle","free","hangar","glass","table","last"}) Twice+=Times(L,W)>1;
	}
	printf("2000 plays, left and loaded every 23 to 600 seconds: lost %d, twice %d, wrong order %d\n",Lost,Twice,Order);
	Expect(!Lost&&!Twice&&!Order,"no news lost, none twice, none out of order");
	printf(Bad?"FRIENDS TEST FAIL %d\n":"FRIENDS TEST PASS\n",Bad);
	return Bad>0;
}

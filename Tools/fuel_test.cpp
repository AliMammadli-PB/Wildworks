// What burns and for how long, tried without the game: the table of FuelRules.h and the way a kiln burns it.
//   g++ -std=c++20 -O2 -ISource/Wildworks Tools/fuel_test.cpp -o /tmp/fuel && /tmp/fuel
#include "FuelRules.h"
#include <cmath>
#include <cstdio>
#include <map>
#include <string>
#include <vector>
using namespace WWBurn;
static int Bad=0;
#define CHECK(X) do {if (!(X)) {++Bad;std::printf("WRONG line %d: %s\n",__LINE__,#X);}} while (0)
static float T(const char* K) {const auto* F=Of(K);return F?F->Open:0;}
struct FOven
{
	std::vector<std::string> Lies;float Left=0,Done=0,Draw=1;int Ore=0,Made=0; // Ore: pieces it is enough for
	// The game goes on in tenths of a second. How long until it is out, or until Most.
	double Run(double Most,float Step=.1f)
	{
		double At=0;
		for (;At<Most&&Ore>0;At+=Step)
		{
			const auto Now=Kiln(Left,Done,Step,KilnLog,Draw,[&]{if (Lies.empty()) return 0.f;const auto* F=Of(Lies.back().c_str());Lies.pop_back();return InKiln(*F);});
			if (Now==EKiln::Out) break;
			if (Now==EKiln::Done) {++Made;--Ore;}
		}
		return At;
	}
};
static FOven Oven(const char* K,int N,int Ore,float Draw=1) {FOven O;O.Lies.assign(N,K);O.Ore=Ore;O.Draw=Draw;return O;}
int main()
{
	// The owner: leaves and fibre flare up, a branch lasts longer, a log more, a dry plank longer than a log, coal longest.
	CHECK(T("Leaf")<T("Fiber")&&T("Fiber")<T("Branch")&&T("Branch")<T("Wood")&&T("Wood")<T("Plank"));
	for (const auto& F:All) CHECK(F.Open>0&&F.Open<=T("Coal")&&Of(F.Item)==&F&&!(F.bQuick&&F.bDear));
	for (const char* K:{"Stone","Clay","Sand","IronOre","CopperOre","Ingot","Copper","Meat","Fish","Roast","Axe","Pick","Water","Plastic","Hide",""}) CHECK(!Of(K));
	for (const char* K:{"Rope","Plank","Oil","Fuel"}) CHECK(Of(K)->bDear);
	CHECK(std::string(All[0].Item)=="Wood"&&std::string(All[1].Item)=="Branch"&&All[2].bQuick&&All[3].bQuick);
	// Nothing is won by making fuel into other fuel: a plank is two logs at the bench, a rope three of fibre, biomass three of leaves.
	CHECK(T("Plank")<2*T("Wood")&&T("Rope")<=3*T("Fiber")&&T("Biomass")<=3*T("Leaf")&&Of("Rope")->Bio<=3*Of("Fiber")->Bio);
	// As before: a log is 300 s on a campfire, 8 s in the kiln, 240 kWs in the wood generator and 720 in the biomass burner; a branch 120 s on a campfire.
	CHECK(T("Wood")==300&&T("Branch")==120&&InKiln(*Of("Wood"))==8&&InBurner(*Of("Wood"))==240&&Of("Wood")->Bio==720&&Of("Biomass")->Bio==1500&&Of("Leaf")->Bio==300);
	// One log melts one piece, to the tenth of a second and however many there are; ten logs ten pieces, and nothing is left over.
	for (int N:{1,2,3,10,200})
	{
		auto O=Oven("Wood",N,N+5);const double At=O.Run(1e6);
		CHECK(O.Made==N&&O.Lies.empty()&&O.Left<=Least&&O.Done<=.01f&&std::fabs(At-8*N)<.11*N+.2);
	}
	{auto O=Oven("Wood",10,3);O.Run(1e6);CHECK(O.Made==3&&O.Lies.size()==7&&O.Left<=Least);} // the ore is out: the logs stay
	// Glass and silicon take a whole coal, copper and iron half of one.
	{auto O=Oven("Coal",4,9,2);O.Run(1e6);CHECK(O.Made==4&&O.Lies.empty());}
	{auto O=Oven("Coal",4,9,1);O.Run(1e6);CHECK(O.Made==8&&O.Lies.empty());}
	{auto O=Oven("Coal",1,1,1);O.Run(1e6);CHECK(O.Made==1&&std::fabs(O.Left-8)<.01f);O.Ore=1;O.Run(1e6);CHECK(O.Made==2&&O.Left<=Least);} // what is left of a piece is there the next time
	// Every fuel melts as much as it is long, neither more nor less, alone and mixed, in steps of any size a frame has.
	for (const auto& F:All)
		for (float Step:{.1f,.05f,.033f})
		{
			auto O=Oven(F.Item,60,100000);O.Run(1e6,Step);
			const double Got=O.Made*double(KilnLog)+O.Done+O.Left,Due=60.*InKiln(F);
			if (std::fabs(Got-Due)>.05*O.Made*Step*10+.05) {++Bad;std::printf("WRONG %s: %g of %g s at %g\n",F.Item,Got,Due,Step);}
		}
	{
		FOven O;O.Ore=1000;double Due=0;
		for (int I=0;I<300;++I) {const auto& F=All[(I*7)%std::size(All)];O.Lies.push_back(F.Item);Due+=InKiln(F);}
		O.Run(1e6);CHECK(O.Lies.empty()&&std::fabs(O.Made*8.+O.Done+O.Left-Due)<.5&&O.Made==int(Due/8+1e-3));
	}
	// Leaves alone run out in the middle of a piece: it waits half melted, and the next handful goes on with it.
	{auto O=Oven("Leaf",5,1);O.Run(1e6);CHECK(O.Made==0&&std::fabs(O.Done-4)<.02f);O.Lies.assign(5,"Leaf");O.Run(1e6);CHECK(O.Made==1&&O.Lies.empty());}
	{auto O=Oven("Leaf",0,1);CHECK(O.Run(10)==0&&O.Made==0&&O.Done==0);}
	std::printf(Bad?"%d WRONG\n":"fuel: %d all right\n",Bad?Bad:int(std::size(All)));
	return Bad!=0;
}

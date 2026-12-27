// Plays whole domino matches on the table with the clock running: every tile ends where it belongs, the robot reaches everything, nothing jumps, nothing hangs.
//   g++ -std=c++20 -O2 -ISource/Wildworks Tools/domino/table_test.cpp Source/Wildworks/Domino{Table,Game}.cpp -o /tmp/dtable && /tmp/dtable
#include "DominoTable.h"
#include <cmath>
#include <cstdio>
using namespace WWDomino;
static int Bad=0;
#define CHECK(X) do {if (!(X)) {++Bad;if (Bad<30) std::printf("WRONG line %d: %s\n",__LINE__,#X);}} while (0)
int main()
{
	double Farthest=0,Fastest=0,FastHand=0,Longest=0,AllTime=0,Below=99;int Turns=0,Ends=0;
	for (int S=1;S<=60;++S)
	{
		FBoard1 B;B.Begin(S%2,uint64_t(S));
		uint64_t D=uint64_t(S);double Time=0;
		for (int I=0;I<200000&&B.M.Winner<0;++I)
		{
			FPose1 Was[Tiles];for (int T=0;T<Tiles;++T) Was[T]=B.Stones[T];
			const V3 W[2]={B.Wrist[0],B.Wrist[1]};
			const double Dt=1/60.;
			if (B.Busy())
			{
				B.Tick(Dt);Time+=Dt;
				for (int T=0;T<Tiles;++T) {Fastest=std::max(Fastest,(B.Stones[T].At-Was[T].At).Long()/Dt);Below=std::min(Below,B.Stones[T].At.Z);}
				for (int H=0;H<2;++H) {FastHand=std::max(FastHand,(B.Wrist[H]-W[H]).Long()/Dt);const auto P=WWArm::Bend(H,B.Wrist[H]);CHECK(!P.bFar);Farthest=std::max(Farthest,(B.Wrist[H]-WWArm::Shoulder(H)).Long());}
				if (!B.Busy()) {Longest=std::max(Longest,Time);AllTime+=Time;++Turns;Time=0;}
				continue;
			}
			// all is still: everything is at home, nothing in anything else
			CHECK(B.Shown[0]==B.M.Score[0]&&B.Shown[1]==B.M.Score[1]);
			CHECK(int(B.Rack[0].size())==Count(B.M.Now.Held[0])&&int(B.Rack[1].size())==Count(B.M.Now.Held[1]));
			for (size_t J=0;J<B.Places.size();++J) CHECK((B.Stones[B.M.Now.Laid[J].Tile].At-FBoard1::Lies(B.Places[J]).At).Long()<.01);
			for (int T=0;T<Tiles;++T) for (int U=T+1;U<Tiles;++U) CHECK((B.Stones[T].At-B.Stones[U].At).Long()>.95);
			FBoard1 C;CHECK(C.Resume(B.M.Write()));
			if (B.M.bEnded) {B.NextHand();continue;}
			FRound& R=B.M.Now;
			// The screen shows a tile at every end it may go to, and he clicks one of them: the middle of none lies under another.
			FPut May[Tiles*Arms];std::vector<FPlace> At;
			const int Many=R.Legal(May);
			for (int J=0;J<Many;++J) {FRound Then=R;std::vector<FPlace> All;Then.Put(May[J]);Layout(Then,FArea(),All);CHECK(int(All.size())==Then.NLaid);At.push_back(All.back());}
			for (int J=0;J<Many;++J) for (int K=0;K<Many;++K) if (J!=K&&May[J].Tile==May[K].Tile) {CHECK(std::fabs(At[J].U-At[K].U)>(At[K].DU?2.5:1.25)||std::fabs(At[J].V-At[K].V)>(At[K].DV?2.5:1.25));++Ends;}
			if (R.Can(R.Turn)) B.Put(Think(B.M,1,++D));
			else if (R.MayDraw()) {int K=0;while (R.Market[K]<0) ++K;B.Draw(K);}
			else B.Pass();
		}
		CHECK(B.M.Winner>=0);
	}
	std::printf("%d movements, %.2f s each, %.2f the longest; the wrist is at most %.1f from its shoulder (101.5 is its reach); fastest tile %.0f cm/s, wrist %.0f; lowest tile %.2f; %d pairs of ends\n",Turns,AllTime/Turns,Longest,Farthest,Fastest,FastHand,Below,Ends);
	std::printf(Bad?"%d WRONG\n":"all right\n",Bad);
	return Bad?1:0;
}

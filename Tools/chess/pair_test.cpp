// Two chess tables at two PCs and the line between them, without the game: whole games, with the pair asking, taking back, giving up and closing at any moment.
//   g++ -std=c++20 -O2 -ISource/Wildworks Tools/chess/pair_test.cpp Source/Wildworks/ChessBrain.cpp -o /tmp/pair && /tmp/pair
#include "ChessBrain.h"
#include "ChessPair.h"
#include <cstdio>
#include <deque>
using namespace WWPair;
static int Bad=0;
#define CHECK(X) do {if (!(X)) {++Bad;if (Bad<30) std::printf("WRONG line %d: %s\n",__LINE__,#X);}} while (0)
static uint64_t Die1=88172645463325252ull;
static int Roll(int N) {Die1^=Die1<<13;Die1^=Die1>>7;Die1^=Die1<<17;return int((Die1>>20)%uint64_t(N));}
struct FSide
{
	FPair P;WWChess::FGame Game;bool bHost=false,bPlays=false;int Ply=0,Misfits=0;
	std::deque<std::vector<uint8_t>> Comes; // still on its way to this side
	void Begin() {Game.Begin();Ply=0;bPlays=true;}
	bool Mine() const {return (Game.Now.Turn==1)==P.bBlack;}
	void Hear() {if (Comes.empty()) return;FWord W;CHECK(W.Unpack(Comes.front().data(),Comes.front().size()));Comes.pop_front();if (P.Hear(W,bHost)==ENews::Begins) Begin();}
	void Take() {std::string N;if (bPlays&&!Mine()&&P.Take(Ply,N)) {const auto M=Game.Now.Find(N);if (M.None()) {++Misfits;P.Close();return;}Game.Do(M);++Ply;}}
	void Move() {if (!bPlays||!P.On()||!Mine()||Game.End()!=WWChess::EEnd::Going) return;const auto L=Game.Now.Legal();auto It=L.begin();for (int I=Roll(int(L.end()-L.begin()));I>0;--I) ++It;const auto M=*It;P.Goes(Ply,WWChess::FBoard::Name(M));Game.Do(M);++Ply;}
};
static void Send(FSide& A,FSide& B) {for (auto& W:A.P.Out) B.Comes.push_back(W.Pack());A.P.Out.clear();}
static void Settle(FSide& A,FSide& B) {for (int I=0;I<90;++I) {Send(A,B);Send(B,A);A.Hear();B.Hear();A.Take();B.Take();}}
int main()
{
	int Whole=0,Plies=0;
	for (int G=0;G<300;++G) // whole games, the line now quick, now slow
	{
		FSide A,B;A.bHost=true;
		const int Way=G%3;
		if (Way==0) {A.P.Call(G&1);Settle(A,B);CHECK(B.P.Stage==FPair::EStage::Invited);B.P.Accept();B.Begin();}
		else if (Way==1) {B.P.Call(G&1);Settle(A,B);A.P.Call(true);A.Begin();CHECK(A.P.On());}
		else {A.P.Call(G&1);B.P.Call(Roll(2));}
		Settle(A,B);
		CHECK(A.P.On()&&B.P.On()&&A.P.bBlack!=B.P.bBlack&&A.bPlays&&B.bPlays);
		if (Way!=1) CHECK(A.P.bBlack==((G&1)!=0));
		for (int I=0;I<400000&&(A.Game.End()==WWChess::EEnd::Going||B.Game.End()==WWChess::EEnd::Going);++I)
			switch (Roll(8)) {case 0:A.Move();break;case 1:B.Move();break;case 2:Send(A,B);break;case 3:Send(B,A);break;case 4:A.Hear();break;case 5:B.Hear();break;case 6:A.Take();break;default:B.Take();}
		CHECK(A.Ply==B.Ply&&!A.Misfits&&!B.Misfits&&A.Game.Told==B.Game.Told&&A.Game.End()==B.Game.End()&&A.Game.End()!=WWChess::EEnd::Going);
		Whole++;Plies+=A.Ply;
	}
	{ // the last move and the end of the game come together: the move is still to be had
		FSide A,B;A.bHost=true;A.P.Call(false);Settle(A,B);B.P.Accept();B.Begin();Settle(A,B);
		A.Move();A.P.Close();Send(A,B);B.Hear();B.Hear();CHECK(!B.P.On()&&B.P.Waits());B.Take();CHECK(B.Ply==1&&!B.P.Waits());
	}
	{ // taken back while the yes is on its way
		FSide A,B;A.bHost=true;A.P.Call(false);Settle(A,B);B.P.Accept();B.Begin();A.P.Withdraw();Settle(A,B);
		CHECK(!A.P.On()&&!B.P.On()&&A.P.Stage==FPair::EStage::None&&B.P.Stage==FPair::EStage::None);
	}
	for (int G=0;G<20000;++G) // anything at any time: both always come to agree on whether they play, and with which pieces
	{
		FSide A,B;A.bHost=true;
		for (int I=0;I<60;++I)
		{
			FSide& X=Roll(2)?A:B;FSide& Y=&X==&A?B:A;
			switch (Roll(12))
			{
			case 0:case 1:{const bool bWas=X.P.On();X.P.Call(Roll(2));if (!bWas&&X.P.On()) X.Begin();break;}
			case 2:X.P.Withdraw();break;
			case 3:X.P.Close();break;
			case 4:X.P.GiveUp();break;
			case 5:X.P.Sits(Roll(2));break;
			case 6:X.Move();break;
			case 7:Send(X,Y);break;
			case 8:case 9:X.Hear();break;
			default:X.Take();
			}
		}
		Settle(A,B);
		CHECK(A.P.On()==B.P.On());
		if (A.P.On()) CHECK(A.P.bBlack!=B.P.bBlack&&A.Ply==B.Ply&&A.Game.Told==B.Game.Told);
		CHECK((A.P.Stage==FPair::EStage::Asked)==(B.P.Stage==FPair::EStage::Invited)&&(B.P.Stage==FPair::EStage::Asked)==(A.P.Stage==FPair::EStage::Invited));
		CHECK(!A.Misfits&&!B.Misfits);
	}
	long Taken=0;
	for (int I=0;I<200000;++I) {std::vector<uint8_t> X(size_t(Roll(16)));for (auto& C:X) C=uint8_t(Roll(256));if (!X.empty()) X[0]=uint8_t(WWParty::ESays::Chess);FWord W;if (W.Unpack(X.data(),X.size())) {++Taken;CHECK(W.What<Whats&&W.Goes.size()<=5);}}
	std::printf("%d whole games, %d moves; %ld of 200000 forged words could be read\n%s\n",Whole,Plies,Taken,Bad?"PAIR: WRONG":"PAIR: PASS");
	return Bad?1:0;
}

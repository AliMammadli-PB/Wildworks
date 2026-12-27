// Plays domino matches without the game: the rules, that the tiles always find a place on the table, that a match comes back from the save, how strong the head is.
//   g++ -std=c++20 -O2 -ISource/Wildworks Tools/domino/domino_test.cpp Source/Wildworks/DominoGame.cpp -o /tmp/domino && /tmp/domino [matches [x: no measuring of strength]]
#include "DominoGame.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <map>
using namespace WWDomino;
static int Bad=0;
#define CHECK(X) do {if (!(X)) {++Bad;if (Bad<30) std::printf("WRONG line %d: %s\n",__LINE__,#X);}} while (0)

static FRound Bare(int Kind) {FRound R;R.Kind=Kind;for (int8_t& T:R.Market) T=-1;return R;}
static void Rules()
{
	CHECK(Tile(0,0)==0&&Tile(6,6)==27&&Low(Tile(5,2))==2&&High(Tile(5,2))==5);
	int All=0;for (int T=0;T<Tiles;++T) All+=Pips(T);
	CHECK(All==168);
	CHECK(Pips(1u)==Lone&&Pips(1u|1u<<Tile(3,5)|1u<<Tile(1,6))==15&&Pips(1u<<Tile(6,6))==12);
	// Telefon: 5-5 alone is 10; 5-5 then 5-0: 10+0; both sides covered: only what lies outside counts, and the double has become the phone
	FRound R=Bare(Phone);
	R.Held[0]=1u<<Tile(5,5)|1u<<Tile(5,1)|1u<<Tile(5,2)|1u<<Tile(3,3);R.Held[1]=1u<<Tile(5,0)|1u<<Tile(5,4)|1u<<Tile(6,6);
	R.Put({int8_t(Tile(5,5)),0});CHECK(R.Sum()==10&&R.Phone1<0);
	R.Put({int8_t(Tile(5,0)),0});CHECK(R.Sum()==10&&R.Phone1<0&&R.Tip[2]<0);
	R.Put({int8_t(Tile(5,1)),1});CHECK(R.Sum()==1&&R.Phone1==0&&R.Tip[2]==5&&R.Tip[3]==5);
	R.Put({int8_t(Tile(5,4)),2});CHECK(R.Sum()==5);
	R.Put({int8_t(Tile(5,2)),3});CHECK(R.Sum()==7);
	// a double further out: it is one as soon as the next one lies behind it, and only the first
	R=Bare(Phone);
	R.Held[0]=1u<<Tile(2,3)|1u<<Tile(3,4)|1u<<Tile(4,4)|1u<<Tile(6,6);R.Held[1]=1u<<Tile(3,3)|1u<<Tile(2,2)|1u<<Tile(2,5)|1u<<Tile(4,6)|1u<<Tile(0,0);
	R.Put({int8_t(Tile(2,3)),0});CHECK(R.Sum()==5);
	R.Put({int8_t(Tile(3,3)),1});CHECK(R.Sum()==8&&R.Phone1<0);
	R.Put({int8_t(Tile(3,4)),1});CHECK(R.Sum()==6&&R.Phone1==1&&R.Tip[2]==3);
	R.Put({int8_t(Tile(2,2)),0});CHECK(R.Sum()==8);
	R.Put({int8_t(Tile(4,4)),1});CHECK(R.Sum()==12);
	R.Put({int8_t(Tile(2,5)),0});CHECK(R.Sum()==13&&R.Phone1==1);
	// 101 has no phone
	R=Bare(Hundred);
	R.Held[0]=1u<<Tile(1,1)|1u<<Tile(1,3)|1u<<Tile(6,6);R.Held[1]=1u<<Tile(1,2)|1u<<Tile(5,6);
	R.Put({int8_t(Tile(1,1)),0});R.Put({int8_t(Tile(1,2)),0});R.Put({int8_t(Tile(1,3)),1});CHECK(R.Phone1<0&&R.Tip[2]<0);
	// what is written: 101 begins with 13 at the least; equal hands lie over; 0-0 alone is 10
	auto Ends=[](int Kind,int S0,int S1,int Carry,uint32_t Loser,uint32_t Mine=0)
	{
		FMatch M;M.Begin(Kind,5);M.Now=Bare(Kind);M.Score[0]=S0;M.Score[1]=S1;M.Carry=Carry;
		M.Now.Held[0]=Mine|1u<<Tile(6,6);M.Now.Held[1]=Loser;
		M.Put({int8_t(Tile(6,6)),0});return M;
	};
	FMatch M=Ends(Hundred,0,0,0,1u<<Tile(5,5));CHECK(M.bEnded&&M.End.bTooFew&&M.Score[0]==0&&M.Winner<0);
	M=Ends(Hundred,0,0,3,1u<<Tile(5,5));CHECK(M.Score[0]==13&&M.Carry==0);
	M=Ends(Hundred,13,0,0,1u);CHECK(M.Score[0]==23);
	M=Ends(Hundred,95,99,0,1u<<Tile(1,5));CHECK(M.Score[0]==101&&M.Winner==0);
	M=Ends(Hundred,0,0,0,1u<<Tile(3,3),1u<<Tile(1,5));CHECK(M.bEnded&&M.End.bFish&&M.End.Winner==-1&&M.Carry==6);
	M=Ends(Phone,100,0,0,1u<<Tile(3,3));CHECK(M.Score[0]==110);
	M=Ends(Phone,300,0,0,1u<<Tile(3,3));CHECK(M.Score[0]==300&&M.End.bNoMore);
	M=Ends(Phone,295,0,0,1u<<Tile(3,3));CHECK(M.Score[0]==305);
	M=Ends(Phone,370,0,0,1u<<Tile(3,3));CHECK(M.Winner==0);
	M=Ends(Phone,295,380,0,1u<<Tile(3,3));CHECK(M.Winner==1); // he is out, but the other has more
	// the first tile
	std::map<int,int> First[2];
	for (int S=1;S<4000;++S) for (int K=0;K<2;++K)
	{
		FRound D;D.Deal(K,uint64_t(S),-1);
		CHECK(D.Left==14&&Count(D.Held[0])==7&&Count(D.Held[1])==7&&!(D.Held[0]&D.Held[1])&&(D.Held[D.Turn]>>D.Must&1u));
		const uint32_t Two=D.Held[0]|D.Held[1];
		if (K&&(Two>>Tile(2,3)&1u)) CHECK(D.Must==Tile(2,3));
		else if (Two>>Tile(1,1)&1u) CHECK(D.Must==Tile(1,1));
		++First[K][D.Must];
	}
	FPut Out[112];FRound D;D.Deal(Hundred,3,-1);CHECK(D.Legal(Out)==1&&Out[0].Tile==D.Must);
}
// Two against two: who sits opposite plays together, everything is dealt, nobody draws.
static void Four()
{
	for (int S=1;S<4000;++S) for (int K=0;K<2;++K)
	{
		FRound D;D.Deal(K,uint64_t(S),-1,4);
		uint32_t All=0;for (int I=0;I<4;++I) {CHECK(Count(D.Held[I])==7&&!(All&D.Held[I]));All|=D.Held[I];}
		CHECK(D.Left==0&&All==(1u<<28)-1&&!D.MayDraw());
		CHECK(D.Must==(K?Tile(2,3):Tile(1,1))&&(D.Held[D.Turn]>>D.Must&1u));
		CHECK(D.Next(0)==1&&D.Next(3)==0);
	}
	auto Table=[](int Kind,int S0,int S1,int Turn)
	{
		FMatch M;M.Begin(Kind,5,4);const int N=M.Now.Seats;M.Now=Bare(Kind);M.Now.Seats=N;M.Now.Turn=Turn;M.Score[0]=S0;M.Score[1]=S1;return M;
	};
	// the third is out: his side writes what both the others hold, not what the one opposite holds
	FMatch M=Table(Hundred,0,0,2);
	M.Now.Held[0]=1u<<Tile(5,5);M.Now.Held[1]=1u<<Tile(4,4)|1u<<Tile(1,0);M.Now.Held[2]=1u<<Tile(6,6);M.Now.Held[3]=1u;
	M.Put({int8_t(Tile(6,6)),0});
	CHECK(M.bEnded&&!M.End.bFish&&M.End.Winner==0&&M.End.Seat==2&&M.End.Pips1[0]==10&&M.End.Pips1[1]==19&&M.Score[0]==19&&M.Score[1]==0);
	M.NextHand();CHECK(M.Now.Turn==2&&M.Now.Seats==4&&M.Now.Must<0);
	// a fish: the lower side, and of it the lighter hand goes on
	M=Table(Hundred,20,20,1);
	M.Now.Held[0]=1u<<Tile(5,5);M.Now.Held[1]=1u<<Tile(6,6)|1u<<Tile(1,2);M.Now.Held[2]=1u<<Tile(3,3);M.Now.Held[3]=1u<<Tile(5,1);
	M.Put({int8_t(Tile(6,6)),0});
	CHECK(M.bEnded&&M.End.bFish&&M.End.Winner==1&&M.End.Seat==1&&M.Score[1]==36&&M.Score[0]==20);
	// equal: it lies over
	M=Table(Hundred,20,20,3);
	M.Now.Held[0]=1u<<Tile(5,1);M.Now.Held[1]=1u<<Tile(1,2);M.Now.Held[2]=1u<<Tile(1,1);M.Now.Held[3]=1u<<Tile(6,6)|1u<<Tile(1,4);
	M.Put({int8_t(Tile(6,6)),0});
	CHECK(M.bEnded&&M.End.Winner<0&&M.Carry==8);M.NextHand();CHECK(M.Now.Turn==3);
	// Telefon: points at once go to the side, ends of 35 win for both of them
	M=Table(Phone,40,60,3);
	M.Now.Held[0]=1u<<Tile(5,1);M.Now.Held[1]=1u<<Tile(1,2);M.Now.Held[2]=1u<<Tile(1,1);M.Now.Held[3]=1u<<Tile(5,5)|1u<<Tile(1,4);
	CHECK(M.Put({int8_t(Tile(5,5)),0})==10&&M.Score[1]==70&&M.Now.Turn==0);
	// whoever cannot goes by
	M=Table(Hundred,0,0,0);
	M.Now.Held[0]=1u<<Tile(5,5)|1u<<Tile(0,1);M.Now.Held[1]=1u<<Tile(1,2);M.Now.Held[2]=1u<<Tile(5,1);M.Now.Held[3]=1u<<Tile(5,4);
	M.Put({int8_t(Tile(5,5)),0});CHECK(M.Now.Turn==1&&M.Now.MustPass()&&!M.Now.MayDraw());M.Pass();CHECK(M.Now.Turn==2&&(M.Now.Lacks[1]>>5&1)&&!M.Now.MustPass());
}
struct FTold {long Hands=0,Moves=0,Crowded=0,Jumped=0,Straight1=0,Fish=0,Equal=0;int Longest=0,Most=0;};
static int Play(int Kind,uint64_t Seed,int L0,int L1,FTold& T,bool bLook,int Seats=2)
{
	FMatch M;M.Begin(Kind,Seed,Seats);
	uint64_t Dice=Seed*77+1;
	std::vector<FPlace> Was,Now;
	for (int I=0;I<20000&&M.Winner<0;++I)
	{
		if (M.bEnded) {++T.Hands;T.Fish+=M.End.bFish;T.Equal+=M.End.Winner<0;M.NextHand();Was.clear();continue;}
		FRound& R=M.Now;
		++T.Moves;
		if (R.Can(R.Turn))
		{
			const FPut P=Think(M,R.Turn&1?L1:L0,++Dice);
			CHECK(!P.None());if (P.None()) return -1;
			M.Put(P);
		}
		else if (R.MayDraw()) {int S=0;while (R.Market[S]<0) ++S;M.Draw(S);}
		else {CHECK(R.MustPass());M.Pass();}
		if (!bLook) continue;
		uint32_t On=0;int N=R.NLaid;
		for (int J=0;J<Seats;++J) {On|=R.Held[J];N+=Count(R.Held[J]);T.Most=std::max(T.Most,Count(R.Held[J]));}
		for (int8_t S:R.Market) if (S>=0) {On|=1u<<S;++N;}
		for (int J=0;J<R.NLaid;++J) On|=1u<<R.Laid[J].Tile;
		CHECK(On==(1u<<28)-1&&N==28);
		T.Longest=std::max(T.Longest,int(R.NLaid));
		if (!Layout(R,FArea(),Now)) ++T.Crowded;
		CHECK(int(Now.size())==R.NLaid);
		for (size_t J=0;J<Was.size()&&J<Now.size();++J) if (std::fabs(Was[J].U-Now[J].U)+std::fabs(Was[J].V-Now[J].V)>.01) {++T.Jumped;break;}
		Was=Now;
		FMatch B;CHECK(B.Read(M.Write()));
		CHECK(B.Write()==M.Write()&&B.Score[0]==M.Score[0]&&B.Score[1]==M.Score[1]&&B.Now.Turn==R.Turn&&B.Now.Seats==Seats&&B.Now.Held[0]==R.Held[0]&&B.Now.Held[3]==R.Held[3]&&B.Winner==M.Winner&&B.bEnded==M.bEnded);
	}
	CHECK(M.Winner>=0);
	++T.Hands;T.Straight1+=M.bStraight;
	return M.Winner;
}
int main(int N,char** A)
{
	Rules();Four();
	FMatch Junk;for (const char* S:{"","x","0 1","1 5 0 0 0 -1 1 ZZ","0 5 0 0 0 -1 1 A","0 5 0 0 0 9 1 .","1 5 0 0 0 -1 1 +z","2 5 0 0 0 4 1 .","4 5 0 0 0 0 1 .","3 5 0 0 0 -1 1 +a","0 5 0 0 0 2 1 ."}) CHECK(!Junk.Read(S));
	const int Many=N>1?std::atoi(A[1]):600;const bool bMatch=N<3;
	for (int Seats=2;Seats<5;Seats+=2) for (int K=0;K<2;++K)
	{
		FTold T;
		for (int I=0;I<Many;++I) Play(K,uint64_t(I+1),I%2,(I/2)%2,T,true,Seats);
		std::printf("%s, %d at the table: %d matches, %.1f hands each, %.1f turns a hand; fish %.1f%%, equal %.1f%%, won with 35: %.1f%%; at most %d on the table, %d in a hand; crowded %ld, jumped %ld of %ld\n",K?"Telefon":"101",Seats,Many,double(T.Hands)/Many,double(T.Moves)/T.Hands,100.*T.Fish/T.Hands,100.*T.Equal/T.Hands,100.*T.Straight1/Many,T.Longest,T.Most,T.Crowded,T.Jumped,T.Moves);
	}
	if (bMatch) for (int Seats=2;Seats<5;Seats+=2) for (int K=0;K<2;++K) for (const auto& P:{std::pair{1,0},std::pair{2,1}})
	{
		FTold T;int Won=0;const int G=P.first==2?100:1000;
		for (int I=0;I<G;++I) {const int W=Play(K,uint64_t(9000+I/2),I%2?P.second:P.first,I%2?P.first:P.second,T,false,Seats);Won+=W==(I%2);}
		std::printf("%s, %d at the table: level %d wins %d of %d against level %d\n",K?"Telefon":"101",Seats,P.first,Won,G,P.second);
	}
	std::printf(Bad?"%d WRONG\n":"all right\n",Bad);
	return Bad?1:0;
}

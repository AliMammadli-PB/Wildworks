// Plays cards without the game: the rules, that no card is ever lost, that every game ends and comes back from the save, that the robot knows only what it may, how strong it is.
//   g++ -std=c++20 -O2 -ISource/Wildworks Tools/cards/card_test.cpp Source/Wildworks/CardGame.cpp -o /tmp/cards && /tmp/cards [games]
#include "CardGame.h"
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
using namespace WWCards;
static int Bad=0;
#define CHECK(X) do {if (!(X)) {++Bad;if (Bad<30) std::printf("WRONG line %d: %s\n",__LINE__,#X);}} while (0)
static double Now1() {return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();}
static bool Same(const FPatience& A,const FPatience& B)
{
	for (int P=0;P<Piles;++P) if (A.Lies[P]!=B.Lies[P]||A.Down[P]!=B.Down[P]) return false;
	return A.Left==B.Left&&A.Open==B.Open&&std::equal(A.Home,A.Home+4,B.Home)&&A.Turns==B.Turns&&A.Done.size()==B.Done.size();
}
static void Names()
{
	for (int C=0;C<52;++C) CHECK(Named(Name(C))==C);
	CHECK(Name(Card(Hearts,8))=="10H"&&Named("1H")<0&&Named("")<0&&Named("QX")<0&&Step(Card(Spades,Ace))==0&&Step(Card(Spades,King))==12);
	int M=0;CHECK(Hear("take",M)&&M==Take&&Hear("done",M)&&M==Pass&&Hear("QS",M)&&M==Card(Spades,Queen)&&!Hear("rubbish",M));
}
// Every move there could be at all, tried from every position: only those of the rules may pass, and each is what it says.
static void PatienceRules()
{
	FPatience P;P.Deal(7);
	CHECK(P.All()==52&&P.Left.size()==24&&P.Open.empty());
	for (int I=0;I<Piles;++I) CHECK(int(P.Lies[I].size())==I+1&&P.Down[I]==I);
	auto Set=[](FPatience& Q){for (auto& L:Q.Lies) L.clear();Q.Left.clear();Q.Open.clear();std::fill(Q.Down,Q.Down+Piles,int8_t(0));};
	Set(P);
	P.Lies[0]={int8_t(Card(Spades,King))};P.Lies[1]={int8_t(Card(Hearts,Queen)),int8_t(Card(Clubs,Jack))};P.Lies[3]={int8_t(Card(Clubs,5)),int8_t(Card(Diamonds,Ace))};P.Down[3]=1;P.Open={int8_t(Card(Hearts,0))};
	CHECK(P.Can({1,0,2})&&!P.Can({1,0,1})&&!P.Can({0,1,1})&&P.Can({0,2,1})&&!P.Can({1,2,2}));
	CHECK(P.Can({3,Home0+Diamonds,1})&&!P.Can({3,Home0+Hearts,1})&&!P.Can({3,2,1})&&!P.Can({3,0,2})&&!P.Can({Waste,Home0+Hearts,1}));
	CHECK(P.Do({3,Home0+Diamonds,1})&&P.Down[3]==0&&P.Top(Home0+Diamonds)==Card(Diamonds,Ace)&&P.Top(3)==Card(Clubs,5));
	CHECK(!P.Can({Home0+Diamonds,3,1})&&!P.Can({Home0+Spades,0,1}));
	FPatience Q;Q.Deal(9);
	for (int I=0;I<24;++I) CHECK(Q.Do({Stock,-1,1}));
	CHECK(Q.Left.empty()&&Q.Open.size()==24);
	const auto Was=Q.Open;CHECK(Q.Do({Stock,-1,1})&&Q.Open.empty()&&Q.Left.size()==24&&Q.Turns==1&&Q.Left.back()==Was.front());
	CHECK(Q.Undo()&&Q.Open==Was&&Q.Turns==0);
}
static void PatienceGames(int Games)
{
	uint64_t Dice=11;int Won=0;long Moves=0;
	for (int G=0;G<Games;++G)
	{
		FPatience P;P.Deal(Mix(Dice)>>16|1);
		for (int N=0,Idle=0;N<500&&Idle<60;++N)
		{
			FMove M;
			if (G&1) // wildly: anything at all is asked for
			{
				M={int8_t(int(Mix(Dice)%15)-1),int8_t(int(Mix(Dice)%15)-1),int8_t(Mix(Dice)%14)};
				if (Mix(Dice)%9==0) M={Stock,-1,1};
				const FPatience Was=P;const bool bCan=P.Can(M);CHECK(P.Do(M)==bCan);if (!bCan) {CHECK(Same(Was,P));Idle=0;}
			}
			else {M=P.Best(&Dice);if (M.None()) break;CHECK(P.Do(M));Idle=M.From==Stock?Idle+1:0;}
			++Moves;CHECK(P.All()==52);
			for (int I=0;I<Piles;++I) CHECK(P.Down[I]>=0&&(P.Lies[I].empty()?P.Down[I]==0:P.Down[I]<int(P.Lies[I].size())));
			for (int I=0;I<Piles;++I) for (size_t K=size_t(P.Down[I])+1;K<P.Lies[I].size();++K) CHECK(Red(P.Lies[I][K])!=Red(P.Lies[I][K-1])&&Step(P.Lies[I][K-1])==Step(P.Lies[I][K])+1);
			if (P.Won()) {++Won;break;}
			if (N%50==7) {FPatience Q=P;const FMove D=Q.Best();if (!D.None()) {CHECK(Q.Do(D));CHECK(Q.Undo());CHECK(Same(P,Q));}}
		}
		FPatience R;CHECK(R.Read(P.Write())&&Same(P,R));
	}
	const double T0=Now1();double Most1=0;
	for (int I=0;I<200;++I)
	{
		const double T1=Now1();const uint64_t S=Winnable(Mix(Dice));Most1=std::max(Most1,Now1()-T1);
		CHECK(S!=0);FPatience P;P.Deal(S);bool bHome=false;uint64_t D=S;
		for (int Go=0;Go<24&&!bHome;++Go) {P.Deal(S);for (int N=0,Idle=0;N<600&&Idle<60;++N) {const FMove M=P.Best(&D);if (M.None()||!P.Do(M)) break;Idle=M.From==Stock?Idle+1:0;if (P.Won()) {bHome=true;break;}}}
		CHECK(bHome);
	}
	FPatience R;CHECK(!R.Read("")&&!R.Read("k1")&&!R.Read("x 5")&&R.Read("k1 5 zz qq 99")&&R.Done.empty()&&R.Read("k1 5 s s ab13 s")&&R.All()==52);
	std::printf("patience: %d games, %ld moves, plain player home in %.0f of 100; a deal that can be won in %.1f ms (at most %.0f)\n",Games,Moves,200.*Won/Games,(Now1()-T0)*1000/200,Most1*1000);
}
static void DurakRules()
{
	const int T=Card(Hearts,4);
	CHECK(Beats(Card(Spades,9),Card(Spades,5),T)&&!Beats(Card(Spades,5),Card(Spades,9),T)&&Beats(Card(Hearts,4),Card(Spades,Ace),T)&&!Beats(Card(Clubs,Ace),Card(Spades,5),T)&&!Beats(Card(Spades,Ace),Card(Hearts,4),T));
	FDurak G;G.Trump=int8_t(T);G.Phase=Attack;G.Attacker=0;G.NDeck=0;G.Room=2;
	G.Held[0]=Bit(Card(Spades,5))|Bit(Card(Clubs,5))|Bit(Card(Diamonds,9));G.Held[1]=Bit(Card(Spades,9))|Bit(Card(Hearts,8));
	CHECK(!G.Do(Pass)&&!G.Do(Take)&&!G.Do(Card(Spades,9))&&G.Do(Card(Spades,5))&&G.Turn()==1&&G.Do(Card(Spades,9)));
	CHECK(G.Turn()==0&&G.See(0).Moves().size()==3); // the other seven, the jack that matches the jack, or nothing more
	FDurak H=G;CHECK(H.Do(Card(Diamonds,9))&&H.Do(Card(Hearts,8))&&H.Phase==Over&&H.Loser==0); // he is out, we are not
	H=G;CHECK(H.Do(Card(Clubs,5))&&H.Do(Take)&&H.Phase==Attack&&H.Attacker==0&&Count(H.Held[1])==4&&H.Known[1]==H.Held[1]-Bit(Card(Hearts,8))); // room for two only
	H=G;CHECK(H.Do(Pass)&&H.Attacker==1&&H.Gone==(Bit(Card(Spades,5))|Bit(Card(Spades,9))));
	// both lay their last: nobody is the fool
	G=FDurak();G.Trump=int8_t(T);G.Phase=Attack;G.Room=1;G.Held[0]=Bit(Card(Spades,5));G.Held[1]=Bit(Card(Spades,9));
	CHECK(G.Do(Card(Spades,5))&&G.Do(Card(Spades,9))&&G.Phase==Over&&G.Loser==-1);
	// while he takes, what matches goes along, up to the room there was
	G=FDurak();G.Trump=int8_t(T);G.Phase=Attack;G.Room=3;G.Held[0]=Bit(Card(Spades,5))|Bit(Card(Clubs,5))|Bit(Card(Diamonds,5))|Bit(Card(Hearts,5));G.Held[1]=Bit(Card(Clubs,9))|Bit(Card(Clubs,10))|Bit(Card(Clubs,7));
	CHECK(G.Do(Card(Spades,5))&&G.Do(Take)&&G.Phase==PileOn&&G.Turn()==0&&G.Do(Card(Clubs,5))&&G.Do(Card(Diamonds,5))&&G.Phase==Attack&&Count(G.Held[1])==6&&Count(G.Held[0])==1);
	// who attacked draws first, so the last card, the trump, is his; then no more may be laid than the next one holds
	G=FDurak();G.Trump=int8_t(T);G.Phase=Attack;G.Attacker=1;G.NDeck=1;G.Deck[0]=int8_t(T);G.Held[1]=Bit(Card(Spades,5))|Bit(Card(Clubs,9));G.Held[0]=Bit(Card(Spades,9))|Bit(Card(Clubs,10))|Bit(Card(Clubs,7));
	CHECK(G.Do(Card(Spades,5))&&G.Do(Card(Spades,9))&&G.Do(Pass)&&G.NDeck==0&&(G.Held[1]&Bit(T))&&(G.Known[1]&Bit(T))&&Count(G.Held[0])==2&&G.Attacker==0&&G.Room==2);
	for (uint64_t S=1;S<500;++S)
	{
		FDurak D;D.Deal(S,-1);CHECK(D.All()==36&&D.NDeck==24&&D.Deck[0]==D.Trump&&Count(D.Held[0])==6&&Count(D.Held[1])==6);
		int Low=99,Who=0;for (int W=0;W<2;++W) for (int C=0;C<52;++C) if ((D.Held[W]&Bit(C))&&Suit(C)==Suit(D.Trump)&&Rank(C)<Low) {Low=Rank(C);Who=W;}
		CHECK(D.Attacker==Who);
	}
}
// Two sides: 0 wild, 1 the thumb, 2 the robot. Returns how many of 100 the first side wins; a draw is half.
static double Durak(int Games,int A,int B,int Tries,double* Longest=nullptr)
{
	uint64_t Dice=uint64_t(5+A*7+B);double Won=0;
	for (int G=0;G<Games;++G)
	{
		FEvening E;E.Begin(Mix(Dice)>>16|1);
		int N=0;
		for (;E.Now.Phase!=Over&&N<600;++N)
		{
			const int Who=E.Now.Turn(),Kind=(Who==(G&1))?A:B;
			const FSeen S=E.Now.See(Who);
			const auto May=S.Moves();CHECK(!May.empty());
			// what is seen says nothing of the other hand but what was taken up openly, and is told and heard without loss
			CHECK((S.Known&~E.Now.Held[1-Who])==0&&S.Mine==E.Now.Held[Who]&&S.Theirs==Count(E.Now.Held[1-Who]));
			FSeen Heard;CHECK(Heard.Read(S.Write())&&Heard.Write()==S.Write()&&Heard.Moves()==May);
			const double T0=Now1();
			const int M=Kind==0?May[Mix(Dice)%May.size()]:Kind==1?Thumb(Heard):Think(Heard,Mix(Dice),Tries);
			if (Longest) *Longest=std::max(*Longest,Now1()-T0);
			CHECK(std::find(May.begin(),May.end(),M)!=May.end());
			if (Kind==0) for (int C=-3;C<53;++C) if (std::find(May.begin(),May.end(),C)==May.end()) {FDurak T=E.Now;CHECK(!T.Do(C)&&T.Held[0]==E.Now.Held[0]&&T.Phase==E.Now.Phase);}
			CHECK(E.Do(M)&&E.Now.All()==36&&E.Now.NTable<=E.Now.Room&&Count(E.Now.Held[0])+Count(E.Now.Held[1])<=36);
			if (N%9==4) {FEvening R;CHECK(R.Read(E.Write())&&R.Write()==E.Write()&&R.Now.Held[0]==E.Now.Held[0]&&R.Now.Turn()==E.Now.Turn());}
		}
		CHECK(E.Now.Phase==Over);
		FEvening R;CHECK(R.Read(E.Write())&&R.Won[0]==E.Won[0]&&R.Won[1]==E.Won[1]&&R.Draws==E.Draws&&E.Won[0]+E.Won[1]+E.Draws==1);
		Won+=E.Now.Loser<0?.5:E.Now.Loser==(G&1)?0:1;
		const int Loser=E.Now.Loser;E.Begin(5);CHECK(Loser<0||E.Now.Attacker==1-Loser);
	}
	return 100*Won/Games;
}
int main(int N,char** V)
{
	const int Games=N>1?std::atoi(V[1]):4000;
	Names();PatienceRules();PatienceGames(Games);DurakRules();
	Durak(Games/2,0,0,0);
	double Long=0;
	const double A=Durak(Games,1,0,0),B=Durak(Games/10,2,1,160,&Long);
	CHECK(A>80&&B>52);
	std::printf("durak: the thumb beats a wild one in %.0f of 100, the robot the thumb in %.0f; a thought at most %.0f ms\n",A,B,Long*1000);
	std::printf(Bad?"%d WRONG\n":"cards: all right\n",Bad);
	return Bad?1:0;
}

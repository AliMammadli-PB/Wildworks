// The domino table whose players sit at different PCs, without the game: who sits where, that nobody is sent what is not theirs to see, that nobody can do what the
// rules or their turn forbid, and that no broken or forged message is taken.
//   g++ -std=c++20 -O2 -ISource/Wildworks Tools/domino/net_test.cpp Source/Wildworks/Domino{Net,Game}.cpp -o /tmp/dnet && /tmp/dnet
#include "DominoNet.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <utility>
using namespace WWDomino;
using namespace WWParty;
static int Bad=0;
#define CHECK(X) do {if (!(X)) {++Bad;if (Bad<30) std::printf("WRONG line %d: %s\n",__LINE__,#X);}} while (0)
static uint64_t Die1=88172645463325252ull;
static int Roll(int N) {Die1^=Die1<<13;Die1^=Die1>>7;Die1^=Die1<<17;return int((Die1>>20)%uint64_t(N));}

// A table that can be: every tile is somewhere, and only once.
static bool Whole(const FSeen& S)
{
	int N=S.R.NLaid+S.R.Left;uint32_t On=0;
	for (int I=0;I<S.R.NLaid;++I) {const int T=S.R.Laid[I].Tile;if (T<0||T>=Tiles||(On>>T&1u)) return false;On|=1u<<T;}
	for (int I=0;I<S.R.Seats;++I) {if (S.Many[I]<0) return false;N+=S.Many[I];if (I!=S.Me&&S.R.Held[I]) return false;}
	return N==Tiles&&!(On&S.R.Held[S.Me])&&Count(S.R.Held[S.Me])==S.Many[S.Me]&&S.R.Turn<S.R.Seats&&S.Me<S.R.Seats;
}
// The tiles this seat cannot see change places among themselves. What it is sent must not change by a single bit.
static FHost Shuffled(const FHost& H,int Me)
{
	FHost X=H;
	FRound& R=X.M.Now;
	std::vector<int> All;
	for (int I=0;I<R.Seats;++I) if (I!=Me) for (int T=0;T<Tiles;++T) if (R.Held[I]>>T&1u) All.push_back(T);
	for (const int8_t T:R.Market) if (T>=0) All.push_back(T);
	for (int I=int(All.size())-1;I>0;--I) std::swap(All[size_t(I)],All[size_t(Roll(I+1))]);
	size_t At=0;
	for (int I=0;I<R.Seats;++I) if (I!=Me) {const int N=Count(R.Held[I]);R.Held[I]=0;for (int K=0;K<N;++K) R.Held[I]|=1u<<All[At++];}
	for (int8_t& T:R.Market) if (T>=0) T=int8_t(All[At++]);
	X.M.Seed^=12345;X.M.Deeds="secret";X.Luck^=999;for (auto& S:X.Seat) S.Key="secret";
	if (R.Must>=0&&R.Turn!=Me) R.Must=(R.Must+1)%Tiles;
	return X;
}
static long Views=0,Bytes=0,Largest=0,Tried=0,Taken=0;
static void Look(const FHost& H)
{
	for (int I=0;I<H.M.Seats;++I)
	{
		const auto B=H.See(I).Pack();
		++Views;Bytes+=long(B.size());Largest=std::max(Largest,long(B.size()));
		CHECK(B.size()<1200); // one frame on the line, unpacked
		FSeen S;CHECK(S.Unpack(B.data(),B.size()));
		CHECK(Whole(S)&&S.Me==I&&S.R.Held[I]==H.M.Now.Held[I]&&S.R.Turn==H.M.Now.Turn&&S.R.Sum()==H.M.Now.Sum()&&S.R.Phone1==H.M.Now.Phone1&&S.R.Left==H.M.Now.Left);
		CHECK(std::memcmp(S.R.Tip,H.M.Now.Tip,sizeof S.R.Tip)==0&&std::memcmp(S.R.Long,H.M.Now.Long,sizeof S.R.Long)==0&&S.Score[1]==H.M.Score[1]&&S.bEnded==H.M.bEnded);
		CHECK(S.Pack()==B);
		std::vector<FPlace> A1,A2;Layout(S.R,FArea(),A1);Layout(H.M.Now,FArea(),A2);CHECK(A1.size()==A2.size()); // both see the same chain
		for (size_t K=0;K<A1.size()&&K<A2.size();++K) CHECK(A1[K].Tile==A2[K].Tile&&A1[K].U==A2[K].U&&A1[K].V==A2[K].V);
		if (!H.M.bEnded) CHECK(Shuffled(H,I).See(I).Pack()==B);
		// broken on the way, or by somebody's hand
		for (int K=0;K<6;++K)
		{
			auto C=B;
			if (K<2) C.resize(size_t(Roll(int(C.size()))));
			else if (K==2) C.push_back(uint8_t(Roll(256)));
			else for (int J=0;J<K-2;++J) C[size_t(Roll(int(C.size())))]=uint8_t(Roll(256));
			FSeen X;++Tried;
			if (X.Unpack(C.data(),C.size())) {++Taken;CHECK(K>2&&Whole(X));std::vector<FPlace> P;Layout(X.R,FArea(),P);X.R.Sum();}
		}
	}
}
// What somebody would do who has only what was sent to them.
static FAct Wish(const FSeen& S)
{
	FAct A;A.Serial=S.Serial;
	FPut All[Tiles*Arms];
	if (const int N=S.R.Legal(All)) {const FPut P=All[Roll(N)];A.Tile=P.Tile;A.Arm=P.Arm;return A;}
	A.What=FAct::Draws;
	do A.Tile=Roll(Tiles); while (S.R.Market[A.Tile]<0);
	return A;
}
static int Play(int Kind,int Seats,int People,uint64_t Seed)
{
	FHost H;H.Luck=Seed;
	for (int P=0;P<People;++P) CHECK(H.Sit(P,"key"+std::to_string(P),"Player-000"+std::to_string(P),P)>=0);
	if (Seats==4&&People==2) CHECK(H.Of(0)==0&&H.Of(1)==2); // two friends are partners
	H.Begin(Kind,Seats,1);
	CHECK(H.Humans()==std::min(People,Seats));
	int Moves=0,Gone=-1;
	for (;Moves<20000&&H.M.Winner<0;++Moves)
	{
		if (Moves%3==0||H.M.bEnded) Look(H);
		if (H.M.bEnded)
		{
			const int Was=H.M.Hands;
			for (int P=0;P<People;++P) if (H.Of(P)>=0) {CHECK(H.M.Hands==Was);FAct N;N.What=FAct::Next;CHECK(H.Act(P,N));CHECK(H.M.Hands>Was||!H.Act(P,N));}
			if (H.M.Hands==Was) H.NextHand(); // nobody is left
			CHECK(H.M.Hands==Was+1&&!H.M.bEnded);
			continue;
		}
		if (People>1&&Roll(60)==0) // somebody's line breaks, or they come back
		{
			if (Gone<0) {Gone=1+Roll(People-1);const int At=H.Of(Gone);H.Rise(Gone);CHECK(At<0||(H.Seat[At].Is==ESeat::Away&&H.Of(Gone)<0));}
			else
			{
				CHECK(H.Sit(77,"somebody else","X",0)<0||People<Seats);
				if (H.Of(77)>=0) {const int At=H.Of(77);H.Seat[At]=FSeat();}
				const std::string Key="key"+std::to_string(Gone);
				int At=-1;for (int I=0;I<Seats;++I) if (H.Seat[I].Is==ESeat::Away&&H.Seat[I].Key==Key) At=I;
				CHECK(H.Sit(Gone+10,Key,"Back",2)==At);if (At>=0) {CHECK(H.Of(Gone+10)==At);H.Seat[At].Peer=Gone;}
				Gone=-1;
			}
			H.bNews=false;
		}
		const int Who=H.M.Now.Turn;
		if (H.Passes()) {CHECK(!H.M.Now.Can(Who));H.Pass();continue;}
		if (H.Robots())
		{
			if (H.M.Now.Can(Who)) H.Lay(Think(H.M,1,uint64_t(Moves)));
			else {int S=0;while (H.M.Now.Market[S]<0) ++S;H.Draw(S);}
			continue;
		}
		FSeen S;const auto B=H.See(Who).Pack();S.Unpack(B.data(),B.size());
		CHECK(S.Mine());
		const FAct A=Wish(S);
		const uint32_t Was=H.Serial;
		// everything that is not his to do
		for (int P=0;P<People;++P) if (P!=H.Seat[Who].Peer) CHECK(!H.Act(P,A));
		CHECK(!H.Act(99,A)&&!H.Act(-1,A));
		FAct Late=A;Late.Serial-=1;CHECK(!H.Act(H.Seat[Who].Peer,Late));
		FAct Soon;Soon.What=FAct::Next;Soon.Serial=Was;CHECK(!H.Act(H.Seat[Who].Peer,Soon));
		FAct Not=A;Not.What=FAct::Lays;for (int T=0;T<Tiles;++T) if (!(H.M.Now.Held[Who]>>T&1u)) {Not.Tile=T;for (Not.Arm=0;Not.Arm<Arms;++Not.Arm) CHECK(!H.Act(H.Seat[Who].Peer,Not));break;}
		if (A.What==FAct::Lays) {FAct Take;Take.What=FAct::Draws;Take.Serial=Was;for (Take.Tile=-1;Take.Tile<=Tiles;++Take.Tile) CHECK(!H.Act(H.Seat[Who].Peer,Take));}
		CHECK(H.Serial==Was);
		const auto Sent=A.Pack();FAct Came;CHECK(Came.Unpack(Sent.data(),Sent.size()));
		CHECK(H.Act(H.Seat[Who].Peer,Came));CHECK(H.Serial==Was+1);
		CHECK(!H.Act(H.Seat[Who].Peer,Came)); // the same word twice
	}
	CHECK(H.M.Winner>=0);
	Look(H);
	const uint32_t Was=H.Serial;H.NextHand();CHECK(H.Serial>Was&&H.M.Winner<0&&H.M.Hands==1&&H.M.Score[0]==0); // another match, the same people
	return Moves;
}
static void Words()
{
	FLobby L;L.Who={{0,"Ali-4821",1,Ready,0},{1,"M\xc4\xb1\xc5\x9f-1234",3,Loading,40},{12,"",0,Busy,0}};
	L.Seat[0]=0;L.Seat[2]=12;L.You=12;L.Play=Pairs;L.Kind=1;L.Level=2;L.Day=700;L.bTable=true;
	const auto B=L.Pack();
	FLobby X;CHECK(X.Unpack(B.data(),B.size())&&X.Who==L.Who&&X.You==12&&X.Play==Pairs&&X.Day==700&&X.bTable&&!X.bInWorld&&!X.bStarts&&X.Seat[1]==-1&&X.Seat[2]==12);
	for (size_t N=0;N<B.size();++N) CHECK(!X.Unpack(B.data(),N));
	auto C=B;C.push_back(0);CHECK(!X.Unpack(C.data(),C.size()));
	C=B;C[1]=5;CHECK(!X.Unpack(C.data(),C.size()));C[1]=0;CHECK(!X.Unpack(C.data(),C.size())); // five in it, or none
	C=B;C[3]=255;CHECK(!X.Unpack(C.data(),C.size())); // a name longer than the message
	for (int I=0;I<200000;++I) {C=B;for (int K=Roll(5);K>=0;--K) C[size_t(Roll(int(C.size())))]=uint8_t(Roll(256));if (FLobby Y;Y.Unpack(C.data(),C.size())) CHECK(!Y.Who.empty()&&Y.Who.size()<=4&&Y.Play<Plays&&Y.Level<3);}
	std::vector<uint8_t> Long(7000,3);CHECK(!X.Unpack(Long.data(),Long.size())&&!X.Unpack(nullptr,0));
	FLobby Wide;Wide.Who={{0,std::string(300,'x'),0,0,0}};const auto W=Wide.Pack();CHECK(X.Unpack(W.data(),W.size())&&X.Who[0].Name.size()==Name1);
	FDare D;D.Kind=1;D.Seats=4;D.Level=2;D.Says=1;auto E=D.Pack();FDare F;CHECK(F.Unpack(E.data(),E.size())&&F.Kind==1&&F.Seats==4&&F.Says==1);
	E[2]=3;CHECK(!F.Unpack(E.data(),E.size()));E[2]=2;E[4]=3;CHECK(!F.Unpack(E.data(),E.size()));
	FAct A;for (const auto& T:{std::vector<uint8_t>{},{uint8_t(ESays::Act)},{uint8_t(ESays::Act),0,28,0,0,0,0,0},{uint8_t(ESays::Act),0,255,0,0,0,0,0},{uint8_t(ESays::Act),3,1,0,0,0,0,0},{uint8_t(ESays::Act),0,1,4,0,0,0,0},{uint8_t(ESays::Table),0,1,0,0,0,0,0}}) CHECK(!A.Unpack(T.data(),T.size()));
}
static void Seats1()
{
	FHost H;
	CHECK(H.Sit(0,"a","A",0)==0&&H.Sit(1,"b","B",0)==2&&H.Sit(11,"c","C",0)==1&&H.Sit(12,"d","D",0)==3&&H.Sit(13,"e","E",0)==-1&&H.Sit(1,"b","B",0)==2);
	H.Begin(Hundred,4,2);H.Rise(11);
	CHECK(H.Seat[1].Is==ESeat::Away&&H.Humans()==3&&H.Sit(20,"e","E",0)==-1); // the place is kept for the one who left
	CHECK(H.Sit(21,"c","C",0)==1&&H.Humans()==4);
	FHost T;T.Sit(0,"a","A",0);T.Begin(Phone,2,0);CHECK(T.Sit(5,"b","B",0)==1&&T.Sit(6,"c","C",0)==-1); // the friend takes the robot's place in the middle of a match
	T.Begin(Phone,2,0);CHECK(T.Of(5)==1);
	FHost W;W.Sit(0,"a","A",0,3);W.Sit(1,"b","B",0,1);CHECK(W.Of(0)==3&&W.Of(1)==1); // the lobby says who plays with whom
}
int main()
{
	Words();Seats1();
	int Moves=0;
	for (int S=1;S<=12;++S) for (int K=0;K<2;++K) {Moves+=Play(K,2,2,uint64_t(S));Moves+=Play(K,2,1,uint64_t(S)+50);for (int P=1;P<=4;++P) Moves+=Play(K,4,P,uint64_t(S)*7+uint64_t(P));}
	std::printf("%d turns, %ld views of %ld bytes at most (%ld on average); %ld broken ones, %ld of them still a table that can be\n",Moves,Views,Largest,Bytes/std::max(1l,Views),Tried,Taken);
	std::printf(Bad?"%d WRONG\n":"all right\n",Bad);
	return Bad?1:0;
}

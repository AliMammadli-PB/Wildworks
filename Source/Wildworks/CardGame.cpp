#include "CardGame.h"
#include <algorithm>
#include <bit>
#include <sstream>

namespace WWCards
{
int Count(uint64_t Cards) {return std::popcount(Cards);}
uint64_t Mix(uint64_t& Seed)
{
	uint64_t Z=(Seed+=0x9E3779B97F4A7C15ull);
	Z=(Z^Z>>30)*0xBF58476D1CE4E5B9ull;Z=(Z^Z>>27)*0x94D049BB133111EBull;
	return Z^Z>>31;
}
static const char* const Ranks[13]={"2","3","4","5","6","7","8","9","10","J","Q","K","A"};
std::string Name(int C) {return C<0||C>51?std::string("-"):std::string(Ranks[Rank(C)])+"SHCD"[Suit(C)];}
int Named(const std::string& Word)
{
	if (Word.size()<2||Word.size()>3) return -1;
	const size_t S=std::string("SHCD").find(Word.back());
	if (S==std::string::npos) return -1;
	for (int R=0;R<13;++R) if (Word.compare(0,Word.size()-1,Ranks[R])==0) return Card(int(S),R);
	return -1;
}
static void Shuffle(int8_t* C,int N,uint64_t Seed) {for (int I=N-1;I>0;--I) std::swap(C[I],C[Mix(Seed)%uint64_t(I+1)]);}

// ---- the patience
void FPatience::Deal(uint64_t Seed1)
{
	*this=FPatience();
	Seed=Seed1?Seed1:1;
	int8_t C[52];
	for (int I=0;I<52;++I) C[I]=int8_t(I);
	Shuffle(C,52,Seed);
	int N=0;
	for (int P=0;P<Piles;++P) {for (int I=0;I<=P;++I) Lies[P].push_back(C[N++]);Down[P]=int8_t(P);}
	Left.assign(C+N,C+52);
}
int FPatience::Top(int Place) const
{
	if (Place>=0&&Place<Piles) return Lies[Place].empty()?-1:Lies[Place].back();
	if (Place==Waste) return Open.empty()?-1:Open.back();
	if (Place>=Home0&&Place<Home0+4) return Home[Place-Home0]?Card(Place-Home0,(Home[Place-Home0]+11)%13):-1;
	return -1;
}
int FPatience::HomeOf(int Place) const
{
	const int C=Place<Home0?Top(Place):-1;
	return C>=0&&Home[Suit(C)]==Step(C)?Home0+Suit(C):-1;
}
bool FPatience::Can(FMove M) const
{
	if (!Live()||M.From<0) return false;
	if (M.From==Stock) return !Left.empty()||!Open.empty();
	if (M.To<0||M.To==M.From||M.To==Waste||M.To>=Stock||M.From>Stock||M.Many<1) return false;
	const bool bPile=M.From<Piles;
	if (M.Many>1&&(!bPile||M.To>=Piles)) return false;
	if (bPile&&M.Many>Run(M.From)) return false;
	const int C=bPile?Lies[M.From][Lies[M.From].size()-size_t(M.Many)]:Top(M.From);
	if (C<0) return false;
	if (M.To>=Home0) return M.From<Home0&&M.To-Home0==Suit(C)&&Home[Suit(C)]==Step(C);
	const int On=Top(M.To);
	return On<0?Step(C)==12:Red(On)!=Red(C)&&Step(On)==Step(C)+1;
}
void FPatience::Make(FMove M)
{
	if (M.From==Stock)
	{
		if (Left.empty()) {Left.assign(Open.rbegin(),Open.rend());Open.clear();++Turns;}
		else {Open.push_back(Left.back());Left.pop_back();}
		return;
	}
	std::vector<int8_t> Hand;
	if (M.From<Piles)
	{
		auto& L=Lies[M.From];
		Hand.assign(L.end()-M.Many,L.end());L.resize(L.size()-size_t(M.Many));
		if (!L.empty()&&int(L.size())==Down[M.From]) --Down[M.From]; // the next one is turned up
	}
	else if (M.From==Waste) {Hand.push_back(Open.back());Open.pop_back();}
	else {Hand.push_back(int8_t(Top(M.From)));--Home[M.From-Home0];}
	if (M.To>=Home0) ++Home[M.To-Home0];
	else Lies[M.To].insert(Lies[M.To].end(),Hand.begin(),Hand.end());
}
bool FPatience::Do(FMove M)
{
	if (!Can(M)) return false;
	if (M.From==Stock) M.To=-1;
	Make(M);Done.push_back(M);
	return true;
}
bool FPatience::Undo()
{
	if (Done.empty()) return false;
	std::vector<FMove> Was;Was.swap(Done);Was.pop_back();
	Deal(Seed); // from the beginning: a few hundred moves are nothing, and nothing can come back wrong
	for (const FMove& M:Was) Make(M);
	Done.swap(Was);
	return true;
}
bool FPatience::Clear() const {return Live()&&!Won()&&std::all_of(Down,Down+Piles,[](int8_t D){return D==0;})&&Left.empty()&&Open.size()<2;}
FMove FPatience::Best(uint64_t* Dice) const
{
	FMove Best1;int Most1=0;
	auto Try=[&](FMove M,int Worth)
	{
		if (Dice) Worth=Worth*4+int(Mix(*Dice)%13);else Worth*=4;
		if (Worth>Most1&&Can(M)) {Most1=Worth;Best1=M;}
	};
	const int Low=1+std::min({Home[0],Home[1],Home[2],Home[3]}); // up to here nobody below needs them
	for (int P=0;P<=Waste;++P)
	{
		const int H=HomeOf(P);if (H<0) continue;
		const bool bTurns=P<Piles&&Run(P)==1&&Down[P]>0;
		Try({int8_t(P),int8_t(H),1},Step(Top(P))<=Low?20:bTurns?16:9);
	}
	for (int To=0;To<Piles;++To)
	{
		for (int P=0;P<Piles;++P) if (P!=To&&Run(P)>0)
		{
			// The whole open run, so that something is turned up; a king without anything under it stays where it is.
			if (Down[P]>0) Try({int8_t(P),int8_t(To),int8_t(Run(P))},12+Down[P]);
			else if (Step(Lies[P][0])!=12) Try({int8_t(P),int8_t(To),int8_t(Run(P))},4);
			// Part of a run, when the card above can then go home.
			for (int N=1;N<Run(P);++N) {const int Up=Lies[P][Lies[P].size()-size_t(N)-1];if (Home[Suit(Up)]==Step(Up)) Try({int8_t(P),int8_t(To),int8_t(N)},6);}
		}
		Try({Waste,int8_t(To),1},10);
	}
	if (!Best1.None()) return Best1;
	// Nothing lies ready: draw, as long as anything in there could still be laid somewhere.
	auto Fits=[&](int C)
	{
		if (Home[Suit(C)]==Step(C)) return true;
		for (int To=0;To<Piles;++To) {const int On=Top(To);if (On<0?Step(C)==12:Red(On)!=Red(C)&&Step(On)==Step(C)+1) return true;}
		return false;
	};
	if (std::any_of(Left.begin(),Left.end(),Fits)||std::any_of(Open.begin(),Open.end(),Fits)) return {Stock,-1,1};
	return {};
}
static const char* const Places="abcdefgwSHCDs";
std::string FPatience::Write() const
{
	if (!Live()) return {};
	std::ostringstream O;O<<"k1 "<<Seed;
	for (const FMove& M:Done)
	{
		O<<' '<<Places[M.From];
		if (M.From!=Stock) {O<<Places[M.To];if (M.Many>1) O<<int(M.Many);}
	}
	return O.str();
}
bool FPatience::Read(const std::string& From)
{
	*this=FPatience();
	std::istringstream In(From);std::string Word;uint64_t S=0;
	if (!(In>>Word>>S)||Word!="k1"||!S) return false;
	Deal(S);
	const std::string All1=Places;
	while (In>>Word)
	{
		FMove M;const size_t A=All1.find(Word[0]);
		if (A==std::string::npos||Word.size()>4) break;
		M.From=int8_t(A);
		if (A!=Stock)
		{
			const size_t B=Word.size()>1?All1.find(Word[1]):std::string::npos;
			if (B==std::string::npos) break;
			M.To=int8_t(B);
			if (Word.size()>2) {int N=0;for (size_t I=2;I<Word.size();++I) {if (Word[I]<'0'||Word[I]>'9') {N=0;break;}N=N*10+Word[I]-'0';}M.Many=int8_t(N);}
		}
		if (!Do(M)) break; // as far as it is true
	}
	return true;
}
int FPatience::All() const
{
	uint64_t Seen=0;int N=0;
	auto Add=[&](int C){Seen|=Bit(C);++N;};
	for (const auto& L:Lies) for (int C:L) Add(C);
	for (int C:Left) Add(C);
	for (int C:Open) Add(C);
	for (int S=0;S<4;++S) for (int R=0;R<Home[S];++R) Add(Card(S,(R+12)%13));
	return N==52?Count(Seen):-N;
}
uint64_t Winnable(uint64_t Seed)
{
	for (int Tries=0;Tries<400;++Tries)
	{
		uint64_t Try=Mix(Seed)>>16;if (!Try) continue;
		uint64_t Dice=Try;
		for (int Go=0;Go<24;++Go)
		{
			FPatience P;P.Deal(Try);
			for (int N=0,Idle=0;N<600&&Idle<60;++N)
			{
				const FMove M=P.Best(&Dice);
				if (M.None()||!P.Do(M)) break;
				Idle=M.From==Stock?Idle+1:0;
				if (P.Won()) return Try;
			}
		}
	}
	return Mix(Seed)>>16|1;
}

// ---- durak
bool Beats(int C,int Under,int Trump) {return Suit(C)==Suit(Under)?Rank(C)>Rank(Under):Suit(C)==Suit(Trump);}
std::string Say(int Move) {return Move==Take?"take":Move==Pass?"done":Name(Move);}
bool Hear(const std::string& Word,int& Move)
{
	if (Word=="take") Move=Take;else if (Word=="done") Move=Pass;else {Move=Named(Word);return Move>=0;}
	return true;
}
static uint64_t SameRanks(const int8_t* Laid,const int8_t* Beat,int N) // the cards that match what lies there
{
	uint64_t M=0;
	auto Add=[&](int C){if (C>=0) for (int S=0;S<4;++S) M|=Bit(Card(S,Rank(C)));};
	for (int I=0;I<N;++I) {Add(Laid[I]);Add(Beat[I]);}
	return M;
}
static bool Allowed(int Move,int Phase,uint64_t Hand,const int8_t* Laid,const int8_t* Beat,int N,int Room,int Trump)
{
	if (Move>=52) return false;
	if (Phase==Defend) return Move==Take||(Move>=0&&(Hand&Bit(Move))&&N>0&&Beats(Move,Laid[N-1],Trump));
	if (Phase==Over||Move==Take) return false;
	if (Move<0) return Move==Pass&&N>0;
	return (Hand&Bit(Move))&&N<Room&&(!N||(SameRanks(Laid,Beat,N)&Bit(Move)));
}
bool FSeen::May(int Move) const {return Turn()==Seat&&Allowed(Move,Phase,Mine,Laid,Beat,NTable,Room,Trump);}
std::vector<int> FSeen::Moves() const
{
	std::vector<int> M;
	for (int C=Take;C<52;++C) if (May(C)) M.push_back(C);
	return M;
}
void FDurak::Deal(uint64_t Seed,int Starter)
{
	*this=FDurak();
	int N=0;
	for (int S=0;S<4;++S) for (int R=Six;R<13;++R) Deck[N++]=int8_t(Card(S,R));
	Shuffle(Deck,36,Seed);
	NDeck=36;Trump=Deck[0];Phase=Attack;Room=Most;
	for (int I=0;I<Most;++I) for (uint64_t& H:Held) H|=Bit(Deck[--NDeck]);
	if (Starter<0)
	{
		Starter=0;
		for (int R=Six;R<13;++R) {const uint64_t T=Bit(Card(Suit(Trump),R));if ((Held[0]|Held[1])&T) {Starter=(Held[1]&T)?1:0;break;}}
	}
	Attacker=int8_t(Starter&1);
}
FSeen FDurak::See(int Seat) const
{
	FSeen S;
	S.Seat=int8_t(Seat);S.Attacker=Attacker;S.Phase=Phase;S.Trump=Trump;S.Room=Room;S.Deck=NDeck;S.NTable=NTable;S.Loser=Loser;
	S.Theirs=int8_t(Count(Held[1-Seat]));S.Mine=Held[Seat];S.Gone=Gone;S.Known=Known[1-Seat];
	for (int I=0;I<NTable;++I) {S.Laid[I]=Laid[I];S.Beat[I]=Beat[I];}
	return S;
}
bool FDurak::Do(int Move)
{
	const int Who=Turn();
	if (Who<0||!Allowed(Move,Phase,Held[Who],Laid,Beat,NTable,Room,Trump)) return false;
	if (Move==Pass) {End(Phase==PileOn);return true;}
	if (Move==Take)
	{
		Phase=PileOn;
		if (NTable>=Room||!Held[Attacker]) End(true);
		return true;
	}
	Held[Who]&=~Bit(Move);Known[Who]&=~Bit(Move);
	if (Phase==Defend)
	{
		Beat[NTable-1]=int8_t(Move);Phase=Attack;
		if (NTable>=Room||!Held[Attacker]) End(false); // nothing more can come
		return true;
	}
	Laid[NTable]=int8_t(Move);Beat[NTable]=-1;++NTable;
	if (Phase==Attack) Phase=Defend;
	else if (NTable>=Room||!Held[Attacker]) End(true);
	return true;
}
void FDurak::End(bool bTaken)
{
	const int Other=1-Attacker;
	uint64_t Table=0;
	for (int I=0;I<NTable;++I) {Table|=Bit(Laid[I]);if (Beat[I]>=0) Table|=Bit(Beat[I]);}
	NTable=0;
	if (bTaken) {Held[Other]|=Table;Known[Other]|=Table;}
	else Gone|=Table;
	for (const int Who:{int(Attacker),Other}) while (NDeck>0&&Count(Held[Who])<Most)
	{
		const int C=Deck[--NDeck];
		Held[Who]|=Bit(C);if (!NDeck) Known[Who]|=Bit(C); // the trump lay open: everybody sees who draws it
	}
	if (!NDeck&&(!Held[0]||!Held[1])) {Phase=Over;Loser=Held[0]?0:Held[1]?1:-1;return;}
	if (!bTaken) Attacker=int8_t(Other);
	Phase=Attack;Room=int8_t(std::min(Most,Count(Held[1-Attacker])));
}
int FDurak::All() const
{
	uint64_t Seen=Held[0]|Held[1]|Gone;int N=Count(Held[0])+Count(Held[1])+Count(Gone);
	for (int I=0;I<NDeck;++I) {Seen|=Bit(Deck[I]);++N;}
	for (int I=0;I<NTable;++I) {Seen|=Bit(Laid[I]);++N;if (Beat[I]>=0) {Seen|=Bit(Beat[I]);++N;}}
	return N==36?Count(Seen):-N;
}
std::string FSeen::Write() const // what may be told to whoever sits there; it is what he sees anyway
{
	std::ostringstream O;
	O<<"s1 "<<int(Seat)<<' '<<int(Attacker)<<' '<<int(Phase)<<' '<<int(Trump)<<' '<<int(Room)<<' '<<int(Deck)<<' '<<int(Theirs)<<' '<<int(Loser)<<' '<<Mine<<' '<<Gone<<' '<<Known<<' '<<int(NTable);
	for (int I=0;I<NTable;++I) O<<' '<<int(Laid[I])<<' '<<int(Beat[I]);
	return O.str();
}
bool FSeen::Read(const std::string& From)
{
	std::istringstream In(From);std::string Word;int V[8]={},N=0;FSeen S;
	if (!(In>>Word)||Word!="s1") return false;
	for (int& X:V) if (!(In>>X)) return false;
	if (!(In>>S.Mine>>S.Gone>>S.Known>>N)||N<0||N>Most) return false;
	if (V[0]<0||V[0]>1||V[1]<0||V[1]>1||V[2]<0||V[2]>Over||V[3]<0||V[3]>51||V[4]<0||V[4]>Most||V[5]<0||V[5]>36||V[6]<0||V[6]>36||V[7]<-1||V[7]>1) return false;
	const uint64_t None=~((uint64_t(1)<<52)-1);
	if ((S.Mine|S.Gone|S.Known)&None) return false;
	S.Seat=int8_t(V[0]);S.Attacker=int8_t(V[1]);S.Phase=int8_t(V[2]);S.Trump=int8_t(V[3]);S.Room=int8_t(V[4]);S.Deck=int8_t(V[5]);S.Theirs=int8_t(V[6]);S.Loser=int8_t(V[7]);S.NTable=int8_t(N);
	for (int I=0;I<N;++I)
	{
		int A=0,B=0;
		if (!(In>>A>>B)||A<0||A>51||B<-1||B>51) return false;
		S.Laid[I]=int8_t(A);S.Beat[I]=int8_t(B);
	}
	if (S.Phase==Defend&&!N) return false;
	*this=S;
	return true;
}

// ---- the robot
static int Worth(int C,int Trump) {return Rank(C)-Six+(Suit(C)==Suit(Trump)?9:0);} // 0 to 17
int Thumb(const FSeen& Me)
{
	const bool bLate=Me.Deck==0;
	int Best=Me.Phase==Defend?Take:Pass,Least=1<<20;
	auto Same=[&](int C){int N=0;for (int S=0;S<4;++S) N+=(Me.Mine&Bit(Card(S,Rank(C))))!=0;return N;};
	if (Me.Phase==Defend)
	{
		const uint64_t There=SameRanks(Me.Laid,Me.Beat,Me.NTable);
		for (int C=0;C<52;++C) if (Me.May(C))
		{
			const int Cost=Worth(C,Me.Trump)*4+((There&Bit(C))?0:3)-(Same(C)>1?1:0); // a new rank on the table gives him more to throw in
			if (Cost<Least) {Least=Cost;Best=C;}
		}
		// A dear trump for next to nothing, while there is still much to draw: better to take the little up.
		if (Best>=0&&!bLate&&Suit(Best)==Suit(Me.Trump)&&Suit(Me.Laid[Me.NTable-1])!=Suit(Me.Trump)&&Rank(Best)>=Jack&&Me.NTable<=2&&Me.Deck>4) return Take;
		return Best;
	}
	for (int C=0;C<52;++C) if (Me.May(C))
	{
		int Cost=Worth(C,Me.Trump)*4;
		if (!Me.NTable) Cost-=(Same(C)-1)*6; // pairs first: the second goes along
		if (Cost<Least) {Least=Cost;Best=C;}
	}
	if (Me.NTable&&Best>=0)
	{
		const int W=Worth(Best,Me.Trump);
		const int Upto=Me.Phase==PileOn?(bLate?8:Me.Deck>6?4:6):bLate?12:Me.Deck>6?5:7; // what he takes up he can use against us
		if (W>Upto&&!(bLate&&Count(Me.Mine)<=1)) return Pass;
	}
	return Best;
}
// A game as it could be, from what one seat sees: what is hidden is shuffled.
static FDurak Imagined(const FSeen& Me,uint64_t& Dice)
{
	FDurak G;
	G.Trump=Me.Trump;G.Attacker=Me.Attacker;G.Phase=Me.Phase;G.Room=Me.Room;G.NTable=Me.NTable;G.Gone=Me.Gone;
	uint64_t Out=Me.Mine|Me.Gone|Me.Known;
	for (int I=0;I<Me.NTable;++I) {G.Laid[I]=Me.Laid[I];G.Beat[I]=Me.Beat[I];Out|=Bit(Me.Laid[I]);if (Me.Beat[I]>=0) Out|=Bit(Me.Beat[I]);}
	if (Me.Deck>0) Out|=Bit(Me.Trump);
	int8_t Rest[36];int N=0;
	for (int S=0;S<4;++S) for (int R=Six;R<13;++R) if (!(Out&Bit(Card(S,R)))) Rest[N++]=int8_t(Card(S,R));
	Shuffle(Rest,N,Mix(Dice));
	const int He=1-Me.Seat;
	G.Held[Me.Seat]=Me.Mine;G.Held[He]=Me.Known;G.Known[He]=Me.Known;
	for (int Need=Me.Theirs-Count(Me.Known);Need>0&&N>0;--Need) G.Held[He]|=Bit(Rest[--N]);
	if (Me.Deck>0) {G.Deck[0]=Me.Trump;G.NDeck=1;while (N>0&&G.NDeck<Me.Deck) G.Deck[G.NDeck++]=Rest[--N];}
	return G;
}
int Think(const FSeen& Me,uint64_t Dice,int Tries)
{
	const std::vector<int> May=Me.Moves();
	if (May.empty()) return Pass;
	if (May.size()==1) return May[0];
	const int First=Thumb(Me);
	std::vector<int> Won(May.size(),0);
	for (int T=0;T<Tries;++T)
	{
		const FDurak Could=Imagined(Me,Dice);
		for (size_t I=0;I<May.size();++I)
		{
			FDurak G=Could;
			if (!G.Do(May[I])) continue;
			for (int N=0;N<400&&G.Phase!=Over;++N) if (!G.Do(Thumb(G.See(G.Turn())))) break;
			Won[I]+=G.Phase!=Over||G.Loser<0?1:G.Loser==Me.Seat?0:2;
		}
	}
	int Best=First,Most1=-1;
	for (size_t I=0;I<May.size();++I)
	{
		const int W=Won[I]+(May[I]==First?Tries/40:0); // equal: as the thumb says
		if (W>Most1) {Most1=W;Best=May[I];}
	}
	return Best;
}

void FEvening::Begin(uint64_t Seed1)
{
	if (Live()&&Now.Phase==Over) Starter=Now.Loser<0?-1:1-Now.Loser; // who won attacks
	Seed=Seed1?Seed1:1;Done.clear();
	Now.Deal(Seed,Starter);
}
bool FEvening::Do(int Move)
{
	if (!Live()||!Now.Do(Move)) return false;
	Done.push_back(int8_t(Move));
	if (Now.Phase==Over) {if (Now.Loser<0) ++Draws;else ++Won[1-Now.Loser];}
	return true;
}
std::string FEvening::Write() const
{
	if (!Live()) return {};
	const bool bOver=Now.Phase==Over; // the count as it was before this game: it is counted again while reading
	std::ostringstream O;
	O<<"d1 "<<Seed<<' '<<Starter<<' '<<Won[0]-(bOver&&Now.Loser==1)<<' '<<Won[1]-(bOver&&Now.Loser==0)<<' '<<Draws-(bOver&&Now.Loser<0);
	for (int M:Done) O<<' '<<Say(M);
	return O.str();
}
bool FEvening::Read(const std::string& From)
{
	*this=FEvening();
	std::istringstream In(From);std::string Word;uint64_t S=0;int St=-1,W0=0,W1=0,D=0;
	if (!(In>>Word>>S>>St>>W0>>W1>>D)||Word!="d1"||!S||St<-1||St>1||W0<0||W1<0||D<0) return false;
	Seed=S;Starter=St;Won[0]=W0;Won[1]=W1;Draws=D;Now.Deal(Seed,Starter);
	int M=0;
	while (In>>Word) if (!Hear(Word,M)||!Do(M)) break;
	return true;
}
}

// The rules of chess and the player: see ChessBrain.h. Bitboards, a table of what was seen already, and a search that looks deeper where something hangs.
#include "ChessBrain.h"
#include <algorithm>
#include <bit>
#include <chrono>
#include <cstdlib>
#include <cstring>

namespace WWChess
{
namespace Inside
{
	typedef uint64_t U64;
	constexpr U64 FileA=0x0101010101010101ull,Rank1=0xFFull;
	constexpr int Mated=30000,MateSeen=29000,Endless=32000,Deepest=64;

	inline U64 One(int Sq) {return 1ull<<Sq;}
	inline int Low(U64 B) {return std::countr_zero(B);}
	inline int Take(U64& B) {const int Sq=std::countr_zero(B);B&=B-1;return Sq;}
	inline int Many(U64 B) {return std::popcount(B);}
	inline int FileOf(int Sq) {return Sq&7;}
	inline int RankOf(int Sq) {return Sq>>3;}
	inline U64 Next(U64& X) {X^=X<<13;X^=X>>7;X^=X<<17;return X;}

	// Everything that is worked out once: who strikes where, and the numbers of the key.
	struct FMagic {U64 Mask=0,Factor=0;int Shift=0;U64* To=nullptr;};
	struct FTables
	{
		U64 Steps[2][64],Leaps[64],Around[64],Between[64][64],Ahead[2][64],Beside[64];
		U64 RookTo[102400],BishopTo[5248];
		FMagic Rooks[64],Bishops[64];
		U64 Keys[16][64],KeyRights[16],KeyGap[8],KeyTurn;
		int Reduce[64][64];

		static U64 Slide(int Sq,U64 Full,bool bStraight,bool bInner)
		{
			static const int Ways[2][4][2]={{{1,1},{1,-1},{-1,1},{-1,-1}},{{1,0},{-1,0},{0,1},{0,-1}}};
			U64 Out=0;
			for (const auto& W:Ways[bStraight?1:0])
			{
				int F=FileOf(Sq)+W[0],R=RankOf(Sq)+W[1];
				for (;F>=0&&F<8&&R>=0&&R<8;F+=W[0],R+=W[1])
				{
					if (bInner&&(F+W[0]<0||F+W[0]>7||R+W[1]<0||R+W[1]>7)) break;
					Out|=One(R*8+F);
					if (Full&One(R*8+F)) break;
				}
			}
			return Out;
		}
		// A factor that sends every way the lines can be blocked to a place of its own is found by trying; the beginning is always the same, so the end is too.
		void Find(FMagic* M,U64* Room,bool bStraight,U64& Luck)
		{
			std::vector<U64> Full(4096),Goes(4096);
			std::vector<int> Used(4096,0);
			int Try=0;
			for (int Sq=0;Sq<64;++Sq)
			{
				FMagic& One1=M[Sq];
				One1.Mask=Slide(Sq,0,bStraight,true);
				const int Bits=Many(One1.Mask),Size=1<<Bits;
				One1.Shift=64-Bits;One1.To=Room;Room+=Size;
				U64 Sub=0;
				for (int I=0;I<Size;++I) {Full[I]=Sub;Goes[I]=Slide(Sq,Sub,bStraight,false);Sub=(Sub-One1.Mask)&One1.Mask;}
				for (bool bFits=false;!bFits;)
				{
					One1.Factor=Next(Luck)&Next(Luck)&Next(Luck);
					if (Many((One1.Mask*One1.Factor)>>56)<6) continue;
					++Try;bFits=true;
					for (int I=0;I<Size&&bFits;++I)
					{
						const int At=int((Full[I]*One1.Factor)>>One1.Shift);
						if (Used[At]!=Try) {Used[At]=Try;One1.To[At]=Goes[I];}
						else if (One1.To[At]!=Goes[I]) bFits=false;
					}
				}
			}
		}
		FTables()
		{
			std::memset(Between,0,sizeof(Between));
			U64 Luck=0x9E3779B97F4A7C15ull;
			for (int Sq=0;Sq<64;++Sq)
			{
				const int F=FileOf(Sq),R=RankOf(Sq);
				auto Put=[&](U64& B,int DF,int DR) {if (F+DF>=0&&F+DF<8&&R+DR>=0&&R+DR<8) B|=One((R+DR)*8+F+DF);};
				Steps[0][Sq]=Steps[1][Sq]=Leaps[Sq]=Around[Sq]=0;
				for (int D:{-1,1}) {Put(Steps[0][Sq],D,1);Put(Steps[1][Sq],D,-1);}
				for (int A:{-1,1}) for (int B:{-2,2}) {Put(Leaps[Sq],A,B);Put(Leaps[Sq],B,A);}
				for (int A=-1;A<2;++A) for (int B=-1;B<2;++B) if (A||B) Put(Around[Sq],A,B);
				Beside[Sq]=(F?FileA<<(F-1):0)|(F<7?FileA<<(F+1):0);
				Ahead[0][Sq]=Ahead[1][Sq]=0;
				for (int R2=R+1;R2<8;++R2) Ahead[0][Sq]|=One(R2*8+F);
				for (int R2=R-1;R2>=0;--R2) Ahead[1][Sq]|=One(R2*8+F);
			}
			Find(Rooks,RookTo,true,Luck);
			Find(Bishops,BishopTo,false,Luck);
			for (int A=0;A<64;++A) for (int B=0;B<64;++B) if (A!=B)
				for (int S=0;S<2;++S) if (Slide(A,0,S!=0,false)&One(B)) Between[A][B]=Slide(A,One(B),S!=0,false)&Slide(B,One(A),S!=0,false);
			for (auto& K:Keys) for (U64& V:K) V=Next(Luck);
			for (U64& V:KeyRights) V=Next(Luck);
			KeyRights[0]=0;
			for (U64& V:KeyGap) V=Next(Luck);
			KeyTurn=Next(Luck);
			// How much less deep a late, quiet move is looked at: grows with both, slowly.
			for (int D=0;D<64;++D) for (int M=0;M<64;++M)
			{
				auto Log=[](int V) {double X=1;int N=0;while (X*1.0905<=V) {X*=1.0905;++N;}return N/8.;}; // of base 2
				Reduce[D][M]=D<3||M<3?0:int(.8+Log(D)*Log(M)/4.6);
			}
		}
	};
	const FTables& T() {static const std::unique_ptr<FTables> Made(new FTables);return *Made;}

	inline U64 Straight(const FTables& X,int Sq,U64 Full) {const FMagic& M=X.Rooks[Sq];return M.To[((Full&M.Mask)*M.Factor)>>M.Shift];}
	inline U64 Slant(const FTables& X,int Sq,U64 Full) {const FMagic& M=X.Bishops[Sq];return M.To[((Full&M.Mask)*M.Factor)>>M.Shift];}
	inline U64 Reach(const FTables& X,int Piece,int Sq,U64 Full)
	{
		switch (Piece)
		{
		case Knight: return X.Leaps[Sq];
		case Bishop: return Slant(X,Sq,Full);
		case Rook: return Straight(X,Sq,Full);
		case Queen: return Slant(X,Sq,Full)|Straight(X,Sq,Full);
		default: return X.Around[Sq];
		}
	}
	U64 Strikers(const FTables& X,const FBoard& B,int Sq,U64 Full) // of both sides
	{
		return (X.Steps[1][Sq]&B.Of[0][Pawn])|(X.Steps[0][Sq]&B.Of[1][Pawn])|(X.Leaps[Sq]&(B.Of[0][Knight]|B.Of[1][Knight]))|(X.Around[Sq]&(B.Of[0][King]|B.Of[1][King]))
			|(Straight(X,Sq,Full)&(B.Of[0][Rook]|B.Of[1][Rook]|B.Of[0][Queen]|B.Of[1][Queen]))|(Slant(X,Sq,Full)&(B.Of[0][Bishop]|B.Of[1][Bishop]|B.Of[0][Queen]|B.Of[1][Queen]));
	}
	U64 KeyOf(const FBoard& B)
	{
		const FTables& X=T();
		U64 K=X.KeyRights[B.Rights]^(B.Turn?X.KeyTurn:0)^(B.Gap>=0?X.KeyGap[B.Gap&7]:0);
		for (int Sq=0;Sq<64;++Sq) if (B.At[Sq]!=Nothing) K^=X.Keys[B.At[Sq]][Sq];
		return K;
	}
	struct FList {FMove M[256];int Num=0;void Add(int A,int B,int Kind) {M[Num++]=FMove(A,B,Kind);}};
	// Every move but for one's own king left hanging, which Fair finds out. bLoud: only what takes or becomes a queen.
	void Moves(const FBoard& B,FList& L,bool bLoud)
	{
		const FTables& X=T();
		const int Us=B.Turn,Them=1-Us,Up=Us?-8:8;
		const U64 Full=B.All[0]|B.All[1],Free=~Full,Goal=bLoud?B.All[Them]:~B.All[Us],Last=Us?Rank1:Rank1<<56,Third=Us?Rank1<<40:Rank1<<16;
		auto Step=[&](int A,int To,int Kind)
		{
			if (One(To)&Last) {L.Add(A,To,ToQueen);if (!bLoud) {L.Add(A,To,ToKnight);L.Add(A,To,ToRook);L.Add(A,To,ToBishop);}}
			else L.Add(A,To,Kind);
		};
		const U64 Pawns=B.Of[Us][Pawn];
		U64 Ones=(Us?Pawns>>8:Pawns<<8)&Free;
		U64 Twos=(Us?(Ones&Third)>>8:(Ones&Third)<<8)&Free;
		if (bLoud) {Ones&=Last;Twos=0;}
		while (Ones) {const int To=Take(Ones);Step(To-Up,To,Plain);}
		while (Twos) {const int To=Take(Twos);L.Add(To-2*Up,To,Leap);}
		for (U64 P=Pawns;P;) {const int A=Take(P);U64 Hits=X.Steps[Us][A]&B.All[Them];while (Hits) Step(A,Take(Hits),Plain);}
		if (B.Gap>=0) for (U64 P=X.Steps[Them][B.Gap]&Pawns;P;) L.Add(Take(P),B.Gap,Passing);
		for (int K=Knight;K<=King;++K) for (U64 P=B.Of[Us][K];P;) {const int A=Take(P);U64 To=Reach(X,K,A,Full)&Goal;while (To) L.Add(A,Take(To),Plain);}
		if (bLoud) return;
		const int Row=Us?56:0,Short=Us?4:1,Long=Us?8:2;
		if ((B.Rights&Short)&&!(Full&(One(Row+5)|One(Row+6)))&&!B.Hit(Row+4,Them)&&!B.Hit(Row+5,Them)) L.Add(Row+4,Row+6,Castle);
		if ((B.Rights&Long)&&!(Full&(One(Row+1)|One(Row+2)|One(Row+3)))&&!B.Hit(Row+4,Them)&&!B.Hit(Row+3,Them)) L.Add(Row+4,Row+2,Castle);
	}
	inline bool Fair(const FBoard& After) {return !After.Hit(Low(After.Of[1-After.Turn][King]),After.Turn);}

	// What a position is worth.
	constexpr int Worth[7]={100,320,335,500,980,20000,0};
	struct FTwo {int M=0,E=0;}; // in the middle of the game, and at its end
	inline void Plus(FTwo& A,int M,int E,int N=1) {A.M+=M*N;A.E+=E*N;}
	struct FPlaces
	{
		FTwo Of[6][64]; // from white's side; for black the board is turned over
		FPlaces()
		{
			for (int Sq=0;Sq<64;++Sq)
			{
				const int F=FileOf(Sq),R=RankOf(Sq);
				const int CF=std::min(F,7-F),CR=std::min(R,7-R),Mid=CF+CR; // 0 in a corner, 6 in the middle
				FTwo* const P[6]={&Of[0][Sq],&Of[1][Sq],&Of[2][Sq],&Of[3][Sq],&Of[4][Sq],&Of[5][Sq]};
				static const int Forth[8]={0,0,2,8,18,34,60,0},Forth2[8]={0,4,6,12,24,46,80,0};
				static const int PawnFile[8]={-6,-2,0,8,8,-2,2,-6};
				*P[Pawn]={84+Forth[R]+PawnFile[F]+(R==3&&CF==3?14:0)+(R==2&&CF==3?6:0)-(R==1&&CF==3?12:0),104+Forth2[R]};
				*P[Knight]={318+Mid*9-32+(R>=3&&R<=5?10:0)-(R==0?12:0),300+Mid*8-28};
				*P[Bishop]={338+Mid*4-12+(R==1&&(F==1||F==6)?14:0)-(R==0?12:0),318+Mid*3-10};
				*P[Rook]={474+CF*4-(R==0&&CF==0?4:0)+(R==6?14:0),536+(R==6?14:R>3?6:0)};
				*P[Queen]={988+Mid*2-(R==0?4:0)-(R>=2&&R<=4?4:0),972+Mid*7-20};
				static const int Safe[8]={22,34,10,-14,-10,-14,34,24};
				*P[King]={(R==0?Safe[F]:R==1?Safe[F]/2-22:-40-R*10),Mid*11-34+(R>=3&&R<=5?6:0)};
			}
		}
	};
	int Weigh(const FBoard& B)
	{
		static const FPlaces Places;
		const FTables& X=T();
		static const int Roam[4][2]={{5,5},{5,5},{3,5},{1,4}},Used[4]={4,7,7,14};
		static const int Harm[4]={22,20,38,76};
		static const int Runs[8]={0,2,4,12,30,62,110,0},Runs2[8]={0,10,16,36,66,118,190,0};
		FTwo Sum[2];
		int Phase=0;
		const U64 Full=B.All[0]|B.All[1];
		U64 PawnHits[2],Struck[2]={0,0};
		for (int S=0;S<2;++S)
		{
			const U64 P=B.Of[S][Pawn];
			PawnHits[S]=S?((P&~FileA)>>9)|((P&~(FileA<<7))>>7):((P&~FileA)<<7)|((P&~(FileA<<7))<<9);
			Struck[S]=PawnHits[S];
		}
		for (int S=0;S<2;++S)
		{
			const int O=1-S,Turned=S?56:0;
			FTwo& V=Sum[S];
			const U64 Mine=B.Of[S][Pawn],Theirs=B.Of[O][Pawn];
			const int K=Low(B.Of[S][King]),K2=Low(B.Of[O][King]);
			for (U64 P=Mine;P;)
			{
				const int Sq=Take(P),R=RankOf(Sq^Turned),F=FileOf(Sq);
				const FTwo& W=Places.Of[Pawn][Sq^Turned];Plus(V,W.M,W.E);
				const U64 Line=FileA<<F,Front=X.Ahead[S][Sq];
				if (Front&Mine) Plus(V,-8,-20);
				U64 Sides=0;
				if (F) Sides|=X.Ahead[S][Sq-1];
				if (F<7) Sides|=X.Ahead[S][Sq+1];
				if (!(X.Beside[Sq]&Mine)) Plus(V,-12,-14);
				else if (X.Steps[O][Sq]&Mine) Plus(V,7,6);
				else if (!(X.Beside[Sq]&Mine&~Sides)) Plus(V,(Line&Theirs)?-6:-12,-8);
				if (!((Front|Sides)&Theirs)&&!(Front&Mine))
				{
					const int Go=Sq+(S?-8:8);
					const int Near=std::max(std::abs(FileOf(K)-F),std::abs(RankOf(K)-RankOf(Go))),Far=std::max(std::abs(FileOf(K2)-F),std::abs(RankOf(K2)-RankOf(Go)));
					Plus(V,Runs[R],Runs2[R]+(R>2?(Far*5-Near*2)*(R-2):0));
					if (R>2&&!(Full&One(Go))) Plus(V,4,(R-2)*7);
					if (X.Steps[O][Sq]&Mine) Plus(V,R*3,R*4);
				}
			}
			int Danger=0,Hunters=0;
			const U64 Ring=X.Around[K2]|One(K2),Safe=~(B.All[S]&(Mine|B.Of[S][King]))&~PawnHits[O];
			for (int Kind=Knight;Kind<=Queen;++Kind) for (U64 P=B.Of[S][Kind];P;)
			{
				const int Sq=Take(P),R=RankOf(Sq^Turned);
				const FTwo& W=Places.Of[Kind][Sq^Turned];Plus(V,W.M,W.E);
				Phase+=Kind==Queen?4:Kind==Rook?2:1;
				U64 See=Full;
				if (Kind==Bishop) See^=B.Of[S][Queen];
				else if (Kind==Rook) See^=B.Of[S][Rook]|B.Of[S][Queen];
				const U64 To=Reach(X,Kind,Sq,See|One(Sq));
				Struck[S]|=To;
				const int N=Many(To&Safe)-Used[Kind-1];
				Plus(V,Roam[Kind-1][0],Roam[Kind-1][1],N);
				if (To&Ring) {++Hunters;Danger+=Harm[Kind-1]+8*Many(To&Ring);}
				if (Kind<=Bishop)
				{
					const U64 Chasers=X.Beside[Sq]&Theirs&(S?One(Sq&56)-1:~(One(Sq|7)|(One(Sq|7)-1))); // pawns that can still drive it off
					if (R>=3&&R<=5&&(One(Sq)&PawnHits[S])&&!Chasers) Plus(V,Kind==Knight?24:12,Kind==Knight?16:8);
					if (One(Sq)&PawnHits[O]) Plus(V,-34,-34);
				}
				else if (One(Sq)&PawnHits[O]) Plus(V,-44,-36);
				if (Kind==Rook)
				{
					const U64 Line=FileA<<FileOf(Sq);
					if (!(Line&Mine)) Plus(V,(Line&Theirs)?12:28,(Line&Theirs)?8:12);
				}
			}
			if (Many(B.Of[S][Bishop])>1) Plus(V,28,46);
			const FTwo& W=Places.Of[King][K^Turned];Plus(V,W.M,W.E);
			// The wall of pawns before one's own king.
			for (int F=std::max(0,FileOf(K)-1);F<=std::min(7,FileOf(K)+1);++F)
			{
				const U64 Wall=Mine&(FileA<<F)&(X.Ahead[S][(K&56)+F]|One((K&56)+F));
				if (!Wall) Plus(V,(Theirs&(FileA<<F))?-16:-26,0);
				else
				{
					const int First=S?63-std::countl_zero(Wall):Low(Wall);
					const int Gap1=std::abs(RankOf(First)-RankOf(K));
					Plus(V,Gap1<=1?8:Gap1==2?2:-8,0);
				}
			}
			if (Hunters>1&&B.Of[S][Queen]) Plus(Sum[S],std::min(Danger*Danger/260,520),Danger/8);
			else if (Hunters>1) Plus(Sum[S],Danger/7,0);
		}
		for (int S=0;S<2;++S)
		{
			const int O=1-S;
			U64 Loose=(B.All[O]&~B.Of[O][Pawn]&~B.Of[O][King])&Struck[S]&~Struck[O];
			Plus(Sum[S],14,16,Many(Loose));
			Plus(Sum[S],4,8,Many(B.Of[O][Pawn]&Struck[S]&~Struck[O]));
		}
		const int Us=B.Turn;
		int Mid=Sum[Us].M-Sum[1-Us].M+12,End=Sum[Us].E-Sum[1-Us].E+6;
		// The one that is ahead wins only if it has something to win with.
		const int Ahead=End>0?Us:1-Us,Behind=1-Ahead;
		int Part=64;
		auto Pieces=[&](int S) {return Many(B.Of[S][Knight]|B.Of[S][Bishop])*3+Many(B.Of[S][Rook])*5+Many(B.Of[S][Queen])*9;};
		if (!B.Of[Ahead][Pawn])
		{
			const int More=Pieces(Ahead)-Pieces(Behind);
			if (Pieces(Ahead)<=3) Part=0;
			else if (!B.Of[Ahead][Rook]&&!B.Of[Ahead][Queen]&&!B.Of[Ahead][Bishop]&&Pieces(Ahead)==6) Part=2;
			else if (More<=3) Part=10;
		}
		else if (Phase==2&&Many(B.Of[0][Bishop])==1&&Many(B.Of[1][Bishop])==1&&(((Low(B.Of[0][Bishop])*9)>>3)&1)!=(((Low(B.Of[1][Bishop])*9)>>3)&1)) Part=34;
		End=End*Part/64;
		// A bare king is driven to the edge, and one's own comes up to it.
		if (!B.Of[Behind][Pawn]&&Pieces(Behind)<=3&&Pieces(Ahead)-Pieces(Behind)>=5)
		{
			const int L=Low(B.Of[Behind][King]),W=Low(B.Of[Ahead][King]);
			const int Edge=6-std::min(FileOf(L),7-FileOf(L))-std::min(RankOf(L),7-RankOf(L));
			int Drive=Edge*18+(14-std::abs(FileOf(L)-FileOf(W))-std::abs(RankOf(L)-RankOf(W)))*9;
			if (Many(B.Of[Ahead][Bishop])==1&&Many(B.Of[Ahead][Knight])==1&&!B.Of[Ahead][Rook]&&!B.Of[Ahead][Queen])
			{
				const bool bLight=(0x55AA55AA55AA55AAull&B.Of[Ahead][Bishop])!=0; // only a corner of the bishop's colour will do
				const int F=bLight?7-FileOf(L):FileOf(L),R=RankOf(L);
				Drive+=std::abs(7-F-R)*24;
			}
			End+=Ahead==Us?Drive:-Drive;
		}
		Phase=std::min(Phase,24);
		int Out=(Mid*Phase+End*(24-Phase))/24;
		if (B.Quiet>20) Out=Out*(120-std::min<int>(B.Quiet,100))/100;
		return Out;
	}
	// What is left when all have taken on one square.
	bool Pays(const FBoard& B,FMove M,int Least)
	{
		if (M.Kind()!=Plain&&M.Kind()!=Leap) return Least<=0;
		const FTables& X=T();
		const int A=M.From(),To=M.To();
		int Have=Worth[B.Piece(To)]-Least;
		if (Have<0) return false;
		Have=Worth[B.Piece(A)]-Have;
		if (Have<=0) return true;
		U64 Full=(B.All[0]|B.All[1])^One(A)^One(To),Who=Strikers(X,B,To,Full);
		const U64 Slants=B.Of[0][Bishop]|B.Of[1][Bishop]|B.Of[0][Queen]|B.Of[1][Queen],Straights=B.Of[0][Rook]|B.Of[1][Rook]|B.Of[0][Queen]|B.Of[1][Queen];
		int S=B.Turn;
		bool bWon=true;
		for (;;)
		{
			S=1-S;Who&=Full;
			const U64 Mine=Who&B.All[S];
			if (!Mine) break;
			bWon=!bWon;
			int K=Pawn;
			while (K<King&&!(Mine&B.Of[S][K])) ++K;
			if (K==King) return (Who&B.All[1-S])?!bWon:bWon;
			Have=Worth[K]-Have;
			if (Have<(bWon?1:0)) break;
			Full^=One(Low(Mine&B.Of[S][K]));
			if (K==Pawn||K==Bishop||K==Queen) Who|=Slant(X,To,Full)&Slants;
			if (K==Rook||K==Queen) Who|=Straight(X,To,Full)&Straights;
		}
		return bWon;
	}
	bool Dead(const FBoard& B) // neither can ever mate
	{
		for (int S=0;S<2;++S) if (B.Of[S][Pawn]|B.Of[S][Rook]|B.Of[S][Queen]) return false;
		const U64 N=B.Of[0][Knight]|B.Of[1][Knight],L=B.Of[0][Bishop]|B.Of[1][Bishop];
		if (Many(N|L)<2) return true;
		return !N&&(!(L&0x55AA55AA55AA55AAull)||!(L&0xAA55AA55AA55AA55ull)); // bishops of one colour only
	}
	struct FEntry {U64 Key=0;uint16_t Move=0;int16_t Score=0;int8_t Depth=-1;uint8_t Kind=0;uint8_t Age=0;uint8_t Spare=0;}; // Kind: 1 exact, 2 at least, 3 at most
	// Openings that everybody knows, as moves from the start. Which one is played is left to chance.
	const char* const Lines[]={
		"e2e4 e7e5 g1f3 b8c6 f1b5 a7a6 b5a4 g8f6 e1g1 f8e7 f1e1 b7b5 a4b3 d7d6 c2c3 e8g8",
		"e2e4 e7e5 g1f3 b8c6 f1b5 g8f6 e1g1 f6e4 d2d4 e4d6 b5c6 d7c6 d4e5 d6f5",
		"e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 c2c3 g8f6 d2d3 d7d6 e1g1 e8g8",
		"e2e4 e7e5 g1f3 b8c6 f1c4 g8f6 d2d3 f8e7 e1g1 e8g8 f1e1 d7d6",
		"e2e4 e7e5 g1f3 b8c6 d2d4 e5d4 f3d4 g8f6 d4c6 b7c6 e4e5 d8e7 d1e2 f6d5",
		"e2e4 e7e5 g1f3 g8f6 f3e5 d7d6 e5f3 f6e4 d2d4 d6d5 f1d3 b8c6 e1g1 f8e7",
		"e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3 a7a6 f1e2 e7e5 d4b3 f8e7",
		"e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3 g7g6 f1e2 f8g7 e1g1 e8g8",
		"e2e4 c7c5 g1f3 b8c6 d2d4 c5d4 f3d4 g8f6 b1c3 d7d6 f1e2 e7e6 e1g1 f8e7",
		"e2e4 c7c5 c2c3 g8f6 e4e5 f6d5 d2d4 c5d4 g1f3 b8c6 c3d4 d7d6",
		"e2e4 e7e6 d2d4 d7d5 b1c3 g8f6 c1g5 f8e7 e4e5 f6d7 g5e7 d8e7",
		"e2e4 e7e6 d2d4 d7d5 e4e5 c7c5 c2c3 b8c6 g1f3 d8b6 a2a3 c5c4",
		"e2e4 c7c6 d2d4 d7d5 b1c3 d5e4 c3e4 c8f5 e4g3 f5g6 h2h4 h7h6 g1f3 b8d7",
		"e2e4 c7c6 d2d4 d7d5 e4e5 c8f5 g1f3 e7e6 f1e2 c6c5",
		"e2e4 d7d5 e4d5 d8d5 b1c3 d5a5 d2d4 g8f6 g1f3 c7c6",
		"d2d4 d7d5 c2c4 e7e6 b1c3 g8f6 c1g5 f8e7 e2e3 e8g8 g1f3 h7h6 g5h4 b7b6",
		"d2d4 d7d5 c2c4 c7c6 g1f3 g8f6 b1c3 d5c4 a2a4 c8f5 e2e3 e7e6 f1c4 f8b4",
		"d2d4 d7d5 c2c4 c7c6 g1f3 g8f6 b1c3 e7e6 e2e3 b8d7 f1d3 d5c4 d3c4 b7b5",
		"d2d4 d7d5 c1f4 g8f6 e2e3 c7c5 c2c3 b8c6 b1d2 e7e6 g1f3 f8d6",
		"d2d4 g8f6 c2c4 e7e6 b1c3 f8b4 e2e3 e8g8 f1d3 d7d5 g1f3 c7c5 e1g1",
		"d2d4 g8f6 c2c4 e7e6 g1f3 b7b6 g2g3 c8b7 f1g2 f8e7 e1g1 e8g8",
		"d2d4 g8f6 c2c4 g7g6 b1c3 f8g7 e2e4 d7d6 g1f3 e8g8 f1e2 e7e5 e1g1 b8c6",
		"d2d4 g8f6 c2c4 g7g6 b1c3 d7d5 c4d5 f6d5 e2e4 d5c3 b2c3 f8g7 g1f3 c7c5",
		"c2c4 e7e5 b1c3 g8f6 g1f3 b8c6 g2g3 d7d5 c4d5 f6d5 f1g2 d5b6",
		"c2c4 g8f6 g1f3 e7e6 g2g3 d7d5 f1g2 f8e7 e1g1 e8g8",
		"g1f3 d7d5 g2g3 g8f6 f1g2 e7e6 e1g1 f8e7 d2d3 e8g8",
	};
	std::vector<FMove> Known(const FBoard& B)
	{
		std::vector<FMove> Out;
		for (const char* L:Lines)
		{
			FBoard P=FBoard::Start();
			for (const char* At=L;;)
			{
				const std::string Word(At,std::strcspn(At," "));
				const FMove M=P.Find(Word);
				if (M.None()) break;
				if (P.Key==B.Key) {Out.push_back(M);break;}
				P.Do(M);
				At+=Word.size();
				if (!*At) break;
				++At;
			}
		}
		return Out;
	}
}
using namespace Inside;

// ---- the board

FBoard FBoard::Start() {FBoard B;B.Read("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1");return B;}
bool FBoard::Read(const std::string& Fen)
{
	FBoard B;
	std::memset(B.At,Nothing,sizeof(B.At));
	static const char Names[]="pnbrqk";
	std::vector<std::string> Part(1);
	for (char Ch:Fen) {if (Ch==' ') {if (!Part.back().empty()) Part.emplace_back();} else Part.back()+=Ch;}
	if (Part.size()<4) return false;
	int F=0,R=7;
	for (char Ch:Part[0])
	{
		if (Ch=='/') {if (F!=8||!R) return false;F=0;--R;continue;}
		if (Ch>='1'&&Ch<='8') {F+=Ch-'0';if (F>8) return false;continue;}
		const bool bBlack=Ch>='a';
		const char* At1=std::strchr(Names,bBlack?Ch:char(Ch+32));
		if (!At1||!*At1||F>7) return false;
		const int K=int(At1-Names),Sq=R*8+F++;
		if (K==Pawn&&(R==0||R==7)) return false;
		B.At[Sq]=uint8_t(K+(bBlack?8:0));B.Of[bBlack][K]|=One(Sq);B.All[bBlack]|=One(Sq);
	}
	if (R||F!=8||Many(B.Of[0][King])!=1||Many(B.Of[1][King])!=1) return false;
	if (Part[1]!="w"&&Part[1]!="b") return false;
	B.Turn=Part[1]=="b";
	for (char Ch:Part[2])
	{
		if (Ch=='K'&&B.At[4]==King&&B.At[7]==Rook) B.Rights|=1;
		if (Ch=='Q'&&B.At[4]==King&&B.At[0]==Rook) B.Rights|=2;
		if (Ch=='k'&&B.At[60]==King+8&&B.At[63]==Rook+8) B.Rights|=4;
		if (Ch=='q'&&B.At[60]==King+8&&B.At[56]==Rook+8) B.Rights|=8;
	}
	if (Part[3].size()==2&&Part[3][0]>='a'&&Part[3][0]<='h'&&Part[3][1]==(B.Turn?'3':'6'))
	{
		const int Sq=(Part[3][1]-'1')*8+Part[3][0]-'a',Over=Sq+(B.Turn?8:-8);
		if (B.At[Sq]==Nothing&&B.At[Over]==(B.Turn?0:8)&&(T().Steps[1-B.Turn][Sq]&B.Of[int(B.Turn)][Pawn])) B.Gap=int8_t(Sq);
	}
	if (Part.size()>4) B.Quiet=uint8_t(std::clamp(std::atoi(Part[4].c_str()),0,150));
	if (Part.size()>5) B.Number=int16_t(std::clamp(std::atoi(Part[5].c_str()),1,9999));
	if (!Fair(B)) return false;
	B.Key=KeyOf(B);
	*this=B;
	return true;
}
std::string FBoard::Write() const
{
	std::string Out;
	for (int R=7;R>=0;--R)
	{
		int Gaps=0;
		for (int F=0;F<8;++F)
		{
			const int P=At[R*8+F];
			if (P==Nothing) {++Gaps;continue;}
			if (Gaps) Out+=char('0'+Gaps);
			Gaps=0;Out+=(P>7?"pnbrqk":"PNBRQK")[P&7];
		}
		if (Gaps) Out+=char('0'+Gaps);
		if (R) Out+='/';
	}
	Out+=Turn?" b ":" w ";
	if (!Rights) Out+='-';
	for (int I=0;I<4;++I) if (Rights&(1<<I)) Out+="KQkq"[I];
	Out+=' ';
	if (Gap<0) Out+='-';
	else {Out+=char('a'+FileOf(Gap));Out+=char('1'+RankOf(Gap));}
	return Out+' '+std::to_string(int(Quiet))+' '+std::to_string(int(Number));
}
bool FBoard::Hit(int Sq,int By) const
{
	const FTables& X=T();
	const U64 Full=All[0]|All[1];
	return (X.Steps[1-By][Sq]&Of[By][Pawn])||(X.Leaps[Sq]&Of[By][Knight])||(X.Around[Sq]&Of[By][King])
		||(Slant(X,Sq,Full)&(Of[By][Bishop]|Of[By][Queen]))||(Straight(X,Sq,Full)&(Of[By][Rook]|Of[By][Queen]));
}
int FBoard::KingAt(int Who) const {return Low(Of[Who][King]);}
void FBoard::Do(FMove M)
{
	const FTables& X=T();
	const int A=M.From(),To=M.To(),Us=Turn,Them=1-Us,Kind=M.Kind();
	auto Off=[&](int Sq,int S,int K) {Of[S][K]^=One(Sq);All[S]^=One(Sq);At[Sq]=Nothing;Key^=X.Keys[K+S*8][Sq];};
	auto On=[&](int Sq,int S,int K) {Of[S][K]^=One(Sq);All[S]^=One(Sq);At[Sq]=uint8_t(K+S*8);Key^=X.Keys[K+S*8][Sq];};
	const int K=Piece(A);
	if (Gap>=0) Key^=X.KeyGap[Gap&7];
	Gap=-1;
	Quiet=uint8_t(std::min(Quiet+1,200));
	if (Kind==Passing) {Off(To+(Us?8:-8),Them,Pawn);}
	else if (At[To]!=Nothing) {Off(To,Them,Piece(To));Quiet=0;}
	Off(A,Us,K);
	On(To,Us,M.Becomes()!=Nothing?M.Becomes():K);
	if (K==Pawn) Quiet=0;
	if (Kind==Castle) {const bool bShort=To>A;Off(bShort?A+3:A-4,Us,Rook);On(bShort?A+1:A-1,Us,Rook);}
	if (Kind==Leap&&(X.Steps[Us][(A+To)/2]&Of[Them][Pawn])) {Gap=int8_t((A+To)/2);Key^=X.KeyGap[Gap&7];} // only where a pawn stands that could use it
	static const uint8_t Keeps[64]={13,15,15,15,12,15,15,14,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,
		15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,15,7,15,15,15,3,15,15,11};
	const uint8_t Was=Rights;
	Rights&=Keeps[A]&Keeps[To];
	Key^=X.KeyRights[Was]^X.KeyRights[Rights]^X.KeyTurn;
	if (Us) ++Number;
	Turn=int8_t(Them);
}
void FBoard::Pass()
{
	const FTables& X=T();
	if (Gap>=0) Key^=X.KeyGap[Gap&7];
	Gap=-1;Key^=X.KeyTurn;Turn=int8_t(1-Turn);
	Quiet=uint8_t(std::min(Quiet+1,200));
}
std::vector<FMove> FBoard::Legal() const
{
	FList L;
	Moves(*this,L,false);
	std::vector<FMove> Out;
	for (int I=0;I<L.Num;++I) {FBoard B=*this;B.Do(L.M[I]);if (Fair(B)) Out.push_back(L.M[I]);}
	return Out;
}
FMove FBoard::Find(const std::string& Text) const
{
	for (FMove M:Legal()) if (Name(M)==Text) return M;
	return FMove();
}
std::string FBoard::Name(FMove M)
{
	std::string Out;
	for (int Sq:{M.From(),M.To()}) {Out+=char('a'+FileOf(Sq));Out+=char('1'+RankOf(Sq));}
	if (M.Becomes()!=Nothing) Out+="pnbrqk"[M.Becomes()];
	return Out;
}
std::string FBoard::Spoken(FMove M) const
{
	std::string Out;
	const int K=Piece(M.From());
	if (M.Kind()==Castle) Out=M.To()>M.From()?"O-O":"O-O-O";
	else
	{
		const bool bTakes=At[M.To()]!=Nothing||M.Kind()==Passing;
		if (K!=Pawn)
		{
			Out+="PNBRQK"[K];
			bool bOther=false,bFile=false,bRank=false;
			for (FMove O:Legal()) if (O.To()==M.To()&&O.From()!=M.From()&&Piece(O.From())==K)
				{bOther=true;bFile|=FileOf(O.From())==FileOf(M.From());bRank|=RankOf(O.From())==RankOf(M.From());}
			if (bOther&&(!bFile||bRank)) Out+=char('a'+FileOf(M.From()));
			if (bOther&&bFile) Out+=char('1'+RankOf(M.From()));
		}
		else if (bTakes) Out+=char('a'+FileOf(M.From()));
		if (bTakes) Out+='x';
		Out+=Name(M).substr(2,2);
		if (M.Becomes()!=Nothing) {Out+='=';Out+="PNBRQK"[M.Becomes()];}
	}
	FBoard After=*this;
	After.Do(M);
	if (After.Check()) Out+=After.Legal().empty()?'#':'+';
	return Out;
}
void FGame::Do(FMove M) {Told.push_back(Now.Spoken(M));Seen.push_back(Now.Key);Made.push_back(M);Now.Do(M);}
std::string FGame::Pgn(const std::string& White,const std::string& Black,const std::string& Day,const std::string& Result) const
{
	std::string Out;
	const auto Head=[&Out](const char* Name,const std::string& Is){Out+=std::string("[")+Name+" \""+Is+"\"]\n";};
	Head("Event","23:16");Head("Site","?");Head("Date",Day);Head("Round","-");Head("White",White);Head("Black",Black);Head("Result",Result);
	Out+="\n";
	size_t Wide=0; // no line is longer than 80
	const auto Word=[&](const std::string& W)
	{
		if (Wide&&Wide+1+W.size()>79) {Out+="\n";Wide=0;}
		if (Wide) {Out+=" ";Wide++;}
		Out+=W;Wide+=W.size();
	};
	for (size_t I=0;I<Told.size();I++) {if (I%2==0) Word(std::to_string(I/2+1)+".");Word(Told[I]);}
	Word(Result);
	return Out+"\n";
}
EEnd FGame::End() const
{
	if (Now.Legal().empty()) return Now.Check()?EEnd::Mate:EEnd::Stalemate;
	if (Dead(Now)) return EEnd::Bare;
	if (Now.Quiet>=100) return EEnd::Fifty;
	return std::count(Seen.begin(),Seen.end(),Now.Key)>=2?EEnd::Threefold:EEnd::Going;
}
int Judge(const FBoard& B) {return Weigh(B);}
bool Gains(const FBoard& B,FMove M,int Least) {return Pays(B,M,Least);}
long long Count(const FBoard& B,int Depth)
{
	if (!Depth) return 1;
	FList L;
	Moves(B,L,false);
	long long Sum=0;
	for (int I=0;I<L.Num;++I) {FBoard After=B;After.Do(L.M[I]);if (Fair(After)) Sum+=Count(After,Depth-1);}
	return Sum;
}

// ---- the search

struct FMind::FInner
{
	const U64 Size; // of what it remembers, 16 bytes each
	struct FPly {FBoard B;FList L;int Rank[256];FMove Killer[2],Tried[64];int Eval=0;FMove By;};
	std::vector<FEntry> Table;
	std::vector<FPly> Plies;
	std::vector<U64> Past;             // keys since the last move that can't be taken back, then those of the line being looked at
	int History[2][64][64];
	FMove Reply[2][64][64];
	long long Nodes=0,Limit=0;
	int Fog=0;U64 Salt=0;uint8_t Age=0;
	bool bOut=false;
	const std::atomic<bool>* Stop=nullptr;
	std::chrono::steady_clock::time_point Until;bool bTimed=false;
	FMove Best,Not;

	void Dig(const FGame& G,int To,FThought& Out);
	explicit FInner(int Bits) : Size(U64(1)<<Bits),Table(size_t(1)<<Bits),Plies(Deepest+8) {Forget();}
	void Forget() {std::memset(History,0,sizeof(History));for (auto& A:Reply) for (auto& B:A) for (auto& M:B) M=FMove();}
	bool Over()
	{
		if (bOut) return true;
		if (Nodes>=Limit||(!(Nodes&255)&&((Stop&&Stop->load(std::memory_order_relaxed))||(bTimed&&std::chrono::steady_clock::now()>Until)))) bOut=true;
		return bOut;
	}
	// The weaker levels see every position through a fog of its own: always the same for the same position, so that the search still hangs together.
	int Eval(const FBoard& B) const
	{
		int V=Weigh(B);
		if (Fog)
		{
			U64 X=B.Key^Salt;Next(X);Next(X);
			V+=int((int64_t(X&1023)+int64_t((X>>20)&1023)-1023)*Fog/1023);
		}
		return std::clamp(V,-20000,20000);
	}
	bool Again(const FBoard& B) const // it has been here before
	{
		const int N=int(Past.size());
		for (int I=N-2,Back=2;I>=0&&Back<=B.Quiet;I-=2,Back+=2) if (Past[I]==B.Key) return true;
		return false;
	}
	static int Stored(int V,int Ply) {return V>MateSeen?V+Ply:V<-MateSeen?V-Ply:V;}
	static int Taken(int V,int Ply) {return V>MateSeen?V-Ply:V<-MateSeen?V+Ply:V;}
	static FMove Pick(FPly& P,int From)
	{
		int B=From;
		for (int I=From+1;I<P.L.Num;++I) if (P.Rank[I]>P.Rank[B]) B=I;
		std::swap(P.Rank[B],P.Rank[From]);std::swap(P.L.M[B],P.L.M[From]);
		return P.L.M[From];
	}
	int Calm(int Ply,int A,int B)
	{
		FPly& P=Plies[Ply];
		++Nodes;
		if (Over()) return 0;
		if (Ply>=Deepest) return Eval(P.B);
		const bool bCheck=P.B.Check();
		int Top=-Mated+Ply;
		if (!bCheck)
		{
			Top=Eval(P.B);
			if (Top>=B) return Top;
			A=std::max(A,Top);
		}
		const FEntry& E=Table[P.B.Key&(Size-1)];
		if (E.Key==P.B.Key)
		{
			const int V=Taken(E.Score,Ply);
			if (E.Kind==1||(E.Kind==2&&V>=B)||(E.Kind==3&&V<=A)) return V;
		}
		P.L.Num=0;
		Moves(P.B,P.L,!bCheck);
		for (int I=0;I<P.L.Num;++I) P.Rank[I]=Worth[P.B.Piece(P.L.M[I].To())]*16-P.B.Piece(P.L.M[I].From())+(P.L.M[I].Kind()==ToQueen?9000:0)+(P.L.M[I].Bits==E.Move&&E.Key==P.B.Key?99999:0);
		const int Base=Top;
		for (int I=0;I<P.L.Num;++I)
		{
			const FMove M=Pick(P,I);
			if (!bCheck)
			{
				if (M.Kind()<ToKnight&&Base+Worth[P.B.Piece(M.To())]+180<A) continue;
				if (!Pays(P.B,M,0)) continue;
			}
			FBoard& N=Plies[Ply+1].B;
			N=P.B;N.Do(M);
			if (!Fair(N)) continue;
			const int V=-Calm(Ply+1,-B,-A);
			if (bOut) return 0;
			if (V>Top) {Top=V;if (V>A) A=V;if (V>=B) break;}
		}
		return Top;
	}
	int& Tale(int Side,FMove M) {return History[Side][M.From()][M.To()];}
	static void Learn(int& H,int By) {H+=By-H*std::abs(By)/8192;}
	int Look(int Ply,int A,int B,int Depth,bool bPass)
	{
		if (Depth<=0) return Calm(Ply,A,B);
		FPly& P=Plies[Ply];
		++Nodes;
		if (Over()) return 0;
		const bool bWide=B-A>1;
		if (Ply)
		{
			if (Dead(P.B)||Again(P.B)) return 0;
			if (P.B.Quiet>=100&&(!P.B.Check()||!P.B.Legal().empty())) return 0;
			if (Ply>=Deepest) return Eval(P.B);
			A=std::max(A,-Mated+Ply);B=std::min(B,Mated-Ply-1);
			if (A>=B) return A;
		}
		const bool bCheck=P.B.Check();
		if (bCheck) ++Depth;
		FEntry& E=Table[P.B.Key&(Size-1)];
		FMove Hint;
		if (E.Key==P.B.Key)
		{
			Hint.Bits=E.Move;
			const int V=Taken(E.Score,Ply);
			if (!bWide&&E.Depth>=Depth&&(E.Kind==1||(E.Kind==2&&V>=B)||(E.Kind==3&&V<=A))) return V;
		}
		else if (Depth>=5) --Depth; // nothing known here: a quicker look first
		const int Us=P.B.Turn;
		P.Eval=bCheck?-Endless:Eval(P.B);
		const bool bRises=!bCheck&&Ply>1&&P.Eval>Plies[Ply-2].Eval;
		if (!bWide&&!bCheck&&std::abs(B)<MateSeen)
		{
			if (Depth<=6&&P.Eval-75*(Depth-(bRises?1:0))>=B) return P.Eval;
			if (Depth<=2&&P.Eval+260*Depth<A) {const int V=Calm(Ply,A,B);if (bOut) return 0;if (V<=A) return V;P.L.Num=0;}
			const bool bPieces=(P.B.All[Us]&~P.B.Of[Us][Pawn]&~P.B.Of[Us][King])!=0;
			if (bPass&&Depth>=3&&P.Eval>=B&&bPieces) // even if it did nothing it would be too good
			{
				FBoard& N=Plies[Ply+1].B;
				N=P.B;N.Pass();P.By=FMove();
				Past.push_back(P.B.Key);
				const int V=-Look(Ply+1,-B,-B+1,Depth-3-Depth/4-std::min((P.Eval-B)/200,2),false);
				Past.pop_back();
				if (bOut) return 0;
				if (V>=B) return V>MateSeen?B:V;
			}
		}
		P.L.Num=0;
		Moves(P.B,P.L,false);
		Plies[Ply+1].Killer[0]=Plies[Ply+1].Killer[1]=FMove();
		const FMove Before=Ply?Plies[Ply-1].By:FMove();
		const FMove Answer=Before.None()?FMove():Reply[Us][Before.From()][Before.To()];
		for (int I=0;I<P.L.Num;++I)
		{
			const FMove M=P.L.M[I];
			const int Took=M.Kind()==Passing?int(Pawn):P.B.Piece(M.To());
			int& R=P.Rank[I];
			if (M==Hint) R=1<<30;
			else if (Took!=Nothing||M.Kind()==ToQueen) R=(Pays(P.B,M,0)?1<<24:-(1<<24))+Worth[Took]*16-P.B.Piece(M.From())*16+(M.Kind()==ToQueen?16000:0);
			else if (M==P.Killer[0]) R=(1<<23)+2;
			else if (M==P.Killer[1]) R=(1<<23)+1;
			else if (M==Answer) R=1<<23;
			else R=Tale(Us,M);
		}
		const int Low1=A;
		int Top=-Endless,Fairs=0,Quiets=0;
		FMove Best1;
		for (int I=0;I<P.L.Num;++I)
		{
			const FMove M=Pick(P,I);
			if (!Ply&&M==Not) continue;
			const bool bLoud=P.B.At[M.To()]!=Nothing||M.Kind()>=Passing;
			if (Ply&&!bCheck&&Fairs&&Top>-MateSeen&&!bWide)
			{
				if (!bLoud&&Depth<=5&&Quiets>=(4+Depth*Depth)/(bRises?1:2)+1) continue;
				if (!bLoud&&Depth<=5&&P.Eval+110+90*Depth<=A) continue;
				if (Depth<=5&&P.Rank[I]<(1<<23)&&!Pays(P.B,M,bLoud?-90*Depth:-50*Depth)) continue;
			}
			FBoard& N=Plies[Ply+1].B;
			N=P.B;N.Do(M);
			if (!Fair(N)) continue;
			++Fairs;
			P.By=M;
			Past.push_back(P.B.Key);
			int V=0;
			int Less=0;
			if (Depth>=3&&Fairs>2+(bWide?1:0)&&!bLoud)
			{
				Less=T().Reduce[std::min(Depth,63)][std::min(Fairs,63)];
				if (bWide) --Less;
				if (!bRises) ++Less;
				if (P.Rank[I]>=(1<<23)) --Less;
				else Less-=P.Rank[I]/4096;
				if (bCheck||N.Check()) --Less;
				Less=std::clamp(Less,0,Depth-2);
			}
			if (Fairs>1)
			{
				V=-Look(Ply+1,-A-1,-A,Depth-1-Less,true);
				if (Less&&V>A&&!bOut) V=-Look(Ply+1,-A-1,-A,Depth-1,true);
			}
			if (Fairs==1||(bWide&&V>A&&(!Ply||V<B))) if (!bOut) V=-Look(Ply+1,-B,-A,Depth-1,true);
			Past.pop_back();
			if (bOut) return 0;
			if (V>Top)
			{
				Top=V;
				if (V>A)
				{
					A=V;Best1=M;
					if (!Ply) Best=M;
				}
				if (V>=B)
				{
					if (!bLoud)
					{
						if (!(M==P.Killer[0])) {P.Killer[1]=P.Killer[0];P.Killer[0]=M;}
						if (!Before.None()) Reply[Us][Before.From()][Before.To()]=M;
						const int By=std::min(Depth*Depth*12,1200);
						Learn(Tale(Us,M),By);
						for (int J=0;J<std::min(Quiets,64);++J) Learn(Tale(Us,P.Tried[J]),-By);
					}
					break;
				}
			}
			if (!bLoud) {if (Quiets<64) P.Tried[Quiets]=M;++Quiets;}
		}
		if (!Fairs) return bCheck?-Mated+Ply:0;
		if (!Ply&&!Not.None()) return Top; // that is not the truth about this position
		if (E.Key!=P.B.Key||Depth>=E.Depth-2||E.Age!=Age||Top>Low1)
		{
			if (!Best1.None()||E.Key!=P.B.Key) E.Move=Best1.Bits;
			E.Key=P.B.Key;E.Score=int16_t(Stored(Top,Ply));E.Depth=int8_t(std::min(Depth,120));E.Age=Age;E.Kind=Top>=B?2:Top>Low1?1:3;
		}
		return Top;
	}
};
FMind::FMind(int Bits) : In(new FInner(Bits)) {}
FMind::~FMind() {}
const FLevel& Level(int I)
{
	static const FLevel Levels[3]={{300,130,14,false},{1500,60,2,true},{1000000,0,0,true,60000}};
	return Levels[std::clamp(I,0,2)];
}
FThought FMind::Think(const FGame& G,const FLevel& L,uint64_t Seed,const std::atomic<bool>* Stop,double Seconds)
{
	FThought Out;
	const std::vector<FMove> Can=G.Now.Legal();
	if (Can.empty()) return Out;
	U64 Luck=Seed*0x2545F4914F6CDD1Dull^G.Now.Key;
	if (!Luck) Luck=1;
	for (int I=0;I<8;++I) Next(Luck);
	Out.Move=Can[size_t(Next(Luck)>>8)%Can.size()];
	if (L.Book) {const std::vector<FMove> K=Known(G.Now);if (!K.empty()) {Out.Move=K[size_t(Next(Luck)>>8)%K.size()];return Out;}}
	if (Can.size()==1) {Out.Move=Can[0];return Out;}
	if (L.Elder>0&&Elder)
	{
		FStudy Seen1;
		const int Its=L.Elder+int((Next(Luck)>>8)%201-100)*(L.Elder/1000); // a tenth more or less: not the same game every time
		if (Elder(G,Its,Stop,FMove(),Seen1)&&!Seen1.Best.None()) {Out.Move=Seen1.Best;Out.Score=Seen1.Score;Out.Depth=Seen1.Depth;Out.Nodes=Its;return Out;}
		if (Stop&&*Stop) return Out;
		Elder=nullptr;
	}
	FInner& I=*In;
	I.Limit=L.Nodes;I.Fog=L.Fog;I.Salt=Seed*0x9E3779B97F4A7C15ull;I.Stop=Stop;I.Not=FMove();
	I.bTimed=Seconds>0;
	if (I.bTimed) I.Until=std::chrono::steady_clock::now()+std::chrono::microseconds((long long)(Seconds*1e6));
	if (L.Fog) for (FEntry& E:I.Table) E=FEntry(); // what was seen through the last move's fog is worth nothing in this one's
	const bool bSlips=L.Slip>0&&int((Next(Luck)>>8)%100)<L.Slip;
	I.Dig(G,bSlips?2:Deepest-4,Out);
	return Out;
}
FStudy FMind::Study(const FGame& G,int Nodes,const std::atomic<bool>* Stop,FMove Not)
{
	FStudy Out;
	FThought Found;
	for (FMove M:G.Now.Legal()) if (!(M==Not)) {Found.Move=M;break;}
	if (Found.Move.None()) {Out.Score=G.Now.Check()?-Mated:0;return Out;}
	if (Elder)
	{
		if (Elder(G,Nodes,Stop,Not,Out)) return Out;
		Elder=nullptr;
	}
	FInner& I=*In;
	I.Limit=Nodes;I.Fog=0;I.Salt=0;I.Stop=Stop;I.bTimed=false;I.Not=Not;
	// Who only plays may call a position that comes back a draw. Who judges may not: only its third time is one.
	FGame Twice=G;
	for (U64& K:Twice.Seen) if (std::count(G.Seen.begin(),G.Seen.end(),K)<2) K=0;
	I.Dig(Twice,Deepest-4,Found);
	I.Not=FMove();
	Out.Best=Found.Move;Out.Score=Found.Score;Out.Depth=Found.Depth;
	// How it goes on stands in what it remembers.
	FBoard B=G.Now;
	std::vector<U64> Been{B.Key};
	for (FMove M=Out.Best;!M.None()&&Out.Line.size()<14;)
	{
		Out.Line.push_back(M);B.Do(M);
		if (std::count(Been.begin(),Been.end(),B.Key)) break;
		Been.push_back(B.Key);
		const FEntry& E=I.Table[B.Key&(I.Size-1)];
		M=FMove();
		if (E.Key==B.Key&&E.Move) for (FMove O:B.Legal()) if (O.Bits==E.Move) M=O;
	}
	return Out;
}
// Deeper and deeper, until it has seen as many positions as it may.
void FMind::FInner::Dig(const FGame& G,int To,FThought& Out)
{
	FInner& I=*this;
	Nodes=0;bOut=false;++Age;Best=Out.Move;
	for (auto& S:I.History) for (auto& A:S) for (int& V:A) V/=4;
	I.Past.assign(G.Seen.end()-std::min<size_t>(G.Seen.size(),G.Now.Quiet),G.Seen.end());
	I.Past.reserve(400);
	for (auto& P:I.Plies) {P.Killer[0]=P.Killer[1]=FMove();}
	I.Plies[0].B=G.Now;
	int Last=0;
	for (int D=1;D<To;++D)
	{
		int Room=D<5?Endless:28,V=0;
		for (;;)
		{
			const int A=std::max(Last-Room,-Endless),B=std::min(Last+Room,Endless);
			V=I.Look(0,A,B,D,false);
			if (I.bOut||(V>A&&V<B)) break;
			Room*=4;
			if (Room>1200) Room=Endless;
		}
		if (!I.Best.None()) Out.Move=I.Best;
		if (I.bOut) break;
		Last=V;Out.Score=V;Out.Depth=D;
		if (V>MateSeen&&Mated-V<=D) break; // mate: no shorter one will be found
		if (V<-MateSeen&&Mated+V<=D) break;
	}
	Out.Nodes=I.Nodes;
}
}

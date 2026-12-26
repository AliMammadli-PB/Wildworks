// See ChessCoach.h.
#include "ChessCoach.h"
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <functional>
#include <thread>
#include <unordered_map>

namespace WWChess
{
namespace Teach
{
	struct FWords {const char* Id;const char* Said[3];};
	const FWords AllWords[]={
#include "ChessWords.inl"
	};
	const FOpening Openings[]={
#ifdef _MSC_VER   // a move's sign written as three octal digits may have a digit after it: that is meant, and three is the most C++ reads
#pragma warning(push)
#pragma warning(disable: 4125)
#endif
#include "ChessBook.inl"
#ifdef _MSC_VER
#pragma warning(pop)
#endif
	};
	const std::unordered_map<std::string,const FWords*>& ById()
	{
		static const auto Made=[]{std::unordered_map<std::string,const FWords*> M;for (const FWords& W:AllWords) M[W.Id]=&W;return M;}();
		return Made;
	}
	// Every position of the book: the opening that ends there, or -1 on the way to one.
	const std::unordered_map<uint64_t,int>& Shelf()
	{
		static const auto Made=[]
		{
			std::unordered_map<uint64_t,int> M;
			M.reserve(12000);
			int No=0;
			for (const FOpening& O:Openings)
			{
				FBoard B=FBoard::Start();
				for (const char* C=O.Moves;C[0]&&C[1];C+=2)
				{
					for (const FMove L:B.Legal()) if (L.From()==C[0]-'0'&&L.To()==C[1]-'0') {B.Do(L);break;}
					M.emplace(B.Key,-1);
				}
				M[B.Key]=No++;
			}
			return M;
		}();
		return Made;
	}

	constexpr int Price[7]={100,300,300,500,900,0,0};
	constexpr uint64_t BitOf(int Sq) {return 1ull<<Sq;}
	int Tally(uint64_t B) {int N=0;for (;B;B&=B-1) ++N;return N;}
	int Up(int Who,int Sq) {return Who?7-(Sq>>3):Sq>>3;} // its rank, as that side counts
	int Taken(const FBoard& B,FMove M) {return M.Kind()==Passing?int(Pawn):B.Piece(M.To());}
	int Sum(const FBoard& B,int Who,bool bPawns=true) {int N=0;for (int K=bPawns?0:1;K<King;++K) N+=Price[K]*Tally(B.Of[Who][K]);return N;}
	int Ahead(const FBoard& B,int Who) {return Sum(B,Who)-Sum(B,1-Who);}
	bool Ending(const FBoard& B) {return Sum(B,0,false)+Sum(B,1,false)<=2600;}
	FBoard Made(FBoard B,FMove M) {B.Do(M);return B;}
	bool Mates(const FBoard& B,FMove M) {const FBoard A=Made(B,M);return A.Check()&&A.Legal().empty();}
	bool Has(const FBoard& B,FMove M) {for (const FMove L:B.Legal()) if (L==M) return true;return false;}
	// The squares a piece strikes, and with Through also what stands behind the first thing in its way.
	uint64_t Strikes(const FBoard& B,int Sq,int* Behind=nullptr)
	{
		const int K=B.Piece(Sq),Who=B.Side(Sq),F=Sq&7,R=Sq>>3;
		uint64_t Out=0;
		if (Who<0) return 0;
		auto Add=[&](int DF,int DR){const int A=F+DF,C=R+DR;if (A>=0&&A<8&&C>=0&&C<8) Out|=BitOf(C*8+A);};
		if (K==Pawn) {Add(-1,Who?-1:1);Add(1,Who?-1:1);}
		else if (K==Knight) {for (int A:{-1,1}) for (int C:{-2,2}) {Add(A,C);Add(C,A);}}
		else if (K==King) {for (int A=-1;A<2;++A) for (int C=-1;C<2;++C) if (A||C) Add(A,C);}
		else
		{
			int N=0;
			for (int A=-1;A<2;++A) for (int C=-1;C<2;++C)
			{
				if ((!A&&!C)||(K==Bishop&&(!A||!C))||(K==Rook&&A&&C)) continue;
				int First=-1;
				for (int X=F+A,Y=R+C;X>=0&&X<8&&Y>=0&&Y<8;X+=A,Y+=C)
				{
					const int At=Y*8+X;
					if (First<0) Out|=BitOf(At);
					if (B.Side(At)<0) continue;
					if (First<0) {First=At;continue;}
					if (Behind) {Behind[N++]=First;Behind[N++]=At;}
					break;
				}
			}
			if (Behind) Behind[N]=-1;
		}
		return Out;
	}
	bool Lined(const FBoard& B,int Sq) {const int K=B.Piece(Sq);return K==Bishop||K==Rook||K==Queen;}
	// A piece of Who's that a line piece holds before its king, and that may not simply take it. The square, or -1.
	int Pinned(const FBoard& B,int Who)
	{
		for (int Sq=0;Sq<64;++Sq) if (B.Side(Sq)==1-Who&&Lined(B,Sq))
		{
			int Behind[17];
			Strikes(B,Sq,Behind);
			for (int I=0;Behind[I]>=0;I+=2) if (B.Side(Behind[I])==Who&&B.Piece(Behind[I])!=Pawn&&B.Piece(Behind[I])!=King&&B.Piece(Behind[I+1])==King&&B.Side(Behind[I+1])==Who&&!(Strikes(B,Behind[I])&BitOf(Sq))) return Behind[I];
		}
		return -1;
	}
	// The best that the other side could win by taking, if it were its move: by which move, and what.
	struct FHang {FMove By;int Worth=0;};
	FHang Hangs(FBoard B,int Who,int Only=-1)
	{
		FHang Out;
		if (B.Turn==Who) {if (B.Check()) return Out;B.Pass();}
		for (const FMove M:B.Legal())
		{
			const int K=Taken(B,M);
			if (K==Nothing||(Only>=0&&M.To()!=Only)) continue;
			for (const int Least:{900,500,300,200,100}) if (Least<=Price[K]&&Least>Out.Worth&&(M.Kind()==Passing?Least==100:M.Becomes()==Nothing?Gains(B,M,Least-20):true)) {Out.By=M;Out.Worth=Least;break;}
		}
		return Out;
	}
	// The piece on that square strikes two at once that are worth more than itself or stand unprotected.
	bool Forks(const FBoard& B,int Sq)
	{
		const int Who=B.Side(Sq),K=B.Piece(Sq);
		if (Who<0||K==King) return false;
		int N=0;
		const uint64_t S=Strikes(B,Sq);
		for (int T=0;T<64;++T) if ((S&BitOf(T))&&B.Side(T)==1-Who)
		{
			const int V=B.Piece(T);
			if (V==King||(V!=Pawn&&(Price[V]>Price[K]+50||!B.Hit(T,1-Who)))) ++N;
		}
		return N>1&&(!B.Hit(Sq,1-Who)||B.Hit(Sq,Who));
	}
	// How the material stands for Who when a line has been played as far as it is told, and nothing is being taken any more.
	int Settles(FBoard B,const std::vector<FMove>& Line,int Who,size_t Far=8,FBoard* Rest=nullptr)
	{
		int Out=Ahead(B,Who);
		if (Rest) *Rest=B;
		for (size_t I=0;I<Line.size()&&I<Far+2;++I)
		{
			B.Do(Line[I]);
			const bool bGoesOn=I+1<Line.size()&&Taken(B,Line[I+1])!=Nothing;
			if (!bGoesOn&&(I+1<Line.size()||!Hangs(B,1-B.Turn).Worth)) {Out=Ahead(B,Who);if (Rest) *Rest=B;if (I+1>=Far) break;}
		}
		return Out;
	}
	bool Passed(const FBoard& B,int Sq)
	{
		const int Who=B.Side(Sq),F=Sq&7;
		for (int S=0;S<64;++S) if (std::abs((S&7)-F)<=1&&Up(Who,S)>Up(Who,Sq)&&B.Side(S)==1-Who&&B.Piece(S)==Pawn) return false;
		return true;
	}
	int Runner(const FBoard& B,int Who) {int Best=0;for (int S=0;S<64;++S) if (B.Side(S)==Who&&B.Piece(S)==Pawn&&Passed(B,S)) Best=std::max(Best,Up(Who,S));return Best;}
	int AtHome(const FBoard& B,int Who) {int N=0;for (int F:{1,2,5,6}) {const int Sq=(Who?56:0)+F;if (B.Side(Sq)==Who&&B.Piece(Sq)==(F==1||F==6?Knight:Bishop)) ++N;}return N;}
	std::string By(const char* What,int K) {return std::string(What)+char('0'+K);}
	bool Known(const std::string& Id) {return ById().count(Id)>0;}

	// What was wrong with a move that gave something away.
	std::string Wrong(const FReview& R,int I,int Was,int Now) // both scores for the mover
	{
		const FStep& S=R.Steps[size_t(I)];
		const FBoard& B=S.Before;
		const int Me=B.Turn,K=B.Piece(S.Move.From());
		const FBoard A=Made(B,S.Move);
		if (Was>29000&&Now<29000) return "nomate";
		if (Now<-29000&&Was>-29000)
		{
			// Shut in on its own rank by its own men?
			FBoard E=A;
			for (const FMove M:S.After) E.Do(M);
			const int At=E.KingAt(Me);
			if (E.Turn==Me&&E.Check()&&E.Legal().empty()&&Up(Me,At)==0)
			{
				int Own=0,Ways=0;
				for (int F=std::max(0,(At&7)-1);F<=std::min(7,(At&7)+1);++F) {const int Sq=(Me?48:8)+F;++Ways;if (E.Side(Sq)==Me) ++Own;}
				const int L=S.After.empty()?-1:S.After.back().To();
				if (Own>=Ways-1&&L>=0&&(L>>3)==(At>>3)&&(E.Piece(L)==Rook||E.Piece(L)==Queen)) return "backrank";
			}
			return "mated";
		}
		const FMove An=S.After.empty()?FMove():S.After.front();
		const int Lost=Ahead(B,Me)-Settles(A,S.After,Me);
		const int Could=Settles(B,S.Line,Me)-Ahead(B,Me);
		if (!An.None()&&Lost>=100&&Lost+Could>=100)
		{
			const FBoard C=Made(A,An);
			const int V=Taken(A,An),At=An.Kind()==Passing?-1:An.To();
			if (V!=Nothing&&V!=King&&At>=0&&Gains(A,An,80))
			{
				if (V==Pawn) return "left0";
				if (At==S.Move.To()) {if (Taken(B,S.Move)==Nothing) return Hangs(B,Me,S.Move.From()).Worth?By("save",V):By("put",V);}
				else if (Hangs(B,Me,At).Worth) return By("save",V);
				else return By("left",V);
			}
			if (V==Nothing&&Forks(C,An.To())) return "forked";
			if (V==Nothing) for (int Sq=0;Sq<64;++Sq) if (Sq!=An.To()&&C.Side(Sq)==1-Me&&Lined(C,Sq))
			{
				const uint64_t New=Strikes(C,Sq)&~Strikes(A,Sq);
				for (int T=0;T<64;++T) if ((New&BitOf(T))&&C.Side(T)==Me&&(C.Piece(T)==King||Price[C.Piece(T)]>Price[C.Piece(Sq)]||(C.Piece(T)!=Pawn&&!C.Hit(T,Me)))) return "opened";
			}
			if (const int P=Pinned(C,Me);P>=0&&P!=Pinned(B,Me)) return "pinned";
			// Something hangs, only not taken at once.
			if (const FHang H=Hangs(A,Me);H.Worth>=200)
			{
				const int W=A.Piece(H.By.To());
				if (W>Pawn&&W<King) return H.By.To()==S.Move.To()?(Taken(B,S.Move)==Nothing?By("put",W):"later"):Hangs(B,Me,H.By.To()).Worth?By("save",W):By("left",W);
			}
			if (Lost>=200) return "later";
		}
		if (!S.Best.None())
		{
			const int V=Taken(B,S.Best);
			if (V!=Nothing&&S.Best.Kind()!=Passing&&V!=King&&Gains(B,S.Best,Price[V]-20)&&!B.Hit(S.Best.To(),1-Me)) return By("free",V);
			if (Could>=100&&Forks(Made(B,S.Best),S.Best.To())) return "nofork";
			if (V!=Nothing&&V!=King&&Could>=100&&Gains(B,S.Best,80)&&Price[V]>=Price[B.Piece(S.Best.From())]) return By("free",V);
		}
		// Nothing is lost at once: it is the position that has suffered.
		const int Castles=Me?12:3;
		if ((B.Rights&Castles)&&!(A.Rights&Castles)&&S.Move.Kind()!=Castle&&!Ending(B)&&(K==King||K==Rook)) return "norook";
		if (K==Pawn&&!Ending(B)&&B.Of[1-Me][Queen])
		{
			const int At=B.KingAt(Me),F=S.Move.From()&7;
			if (Up(Me,At)==0&&((At&7)>4||(At&7)<3)&&std::abs(F-(At&7))<=1&&Up(Me,S.Move.From())<3&&(F>4||F<3)) return "bare";
		}
		if (I<20)
		{
			if (K==Queen&&AtHome(B,Me)>=2&&Up(Me,S.Move.From())==0) return "early";
			if (K!=Pawn&&K!=King&&Taken(B,S.Move)==Nothing&&AtHome(B,Me)>=2&&!Hangs(B,Me,S.Move.From()).Worth)
				for (int J=I-2;J>=0;J-=2) if (R.Steps[size_t(J)].Move.To()==S.Move.From()) return "twice";
		}
		if (K==Knight&&((S.Move.To()&7)==0||(S.Move.To()&7)==7)) return "rim";
		if (Runner(A,1-Me)>=4&&Runner(A,1-Me)>Runner(B,1-Me)) return "runs";
		if (Taken(B,S.Move)!=Nothing&&Ahead(B,Me)<=-200) return "swaps";
		return "drift";
	}
	// Work that is cut into N parts, and which of the threads takes which: each has a head of its own.
	void Share(int N,int Threads,void (*Calm)(),const std::function<void(int,int)>& Do)
	{
		std::vector<std::thread> All;
		for (int T=1;T<Threads;++T) All.emplace_back([&,T]{if (Calm) Calm();Do(T,N);});
		Do(0,N);
		for (std::thread& T:All) T.join();
	}
	bool Joined(const FBoard& B,int Who,int File) {for (int S=0;S<64;++S) if (std::abs((S&7)-File)==1&&B.Side(S)==Who&&B.Piece(S)==Pawn) return true;return false;}
	int Shield(const FBoard& B,int Who) // pawns that still stand before its king
	{
		const int At=B.KingAt(Who);
		int N=0;
		for (int S=0;S<64;++S) if (B.Side(S)==Who&&B.Piece(S)==Pawn&&std::abs((S&7)-(At&7))<=1&&Up(Who,S)>Up(Who,At)&&Up(Who,S)<=Up(Who,At)+2) ++N;
		return N;
	}
	// What to aim at from here on. Name of a sentence.
	std::string Plan(const FBoard& B,int Me,int Score,int Ply) // Ply: how far the game is
	{
		const int He=1-Me,Mine=B.KingAt(Me),His=B.KingAt(He),Lead=Ahead(B,Me);
		const auto Has1=[&](int Who,int K){return Tally(B.Of[Who][K]);};
		if (Score>29000||Score<-29000||B.Legal().empty()) return "";
		if (Ending(B))
		{
			for (int S=0;S<64;++S) if (B.Side(S)==Me&&B.Piece(S)==Pawn&&Up(Me,S)>=3&&Passed(B,S)) return Has1(Me,Rook)?"plan_rookpass":"plan_pass";
			if (Runner(B,He)>=4) return "plan_stop";
			if (Lead>=200) return "plan_trade";
			return "plan_king";
		}
		if (Lead>=250&&Score>=150) return "plan_trade";
		if (Lead<=-250&&Score<=-150) return "plan_hold";
		if (Ply<24&&AtHome(B,Me)>=2) return "plan_out";
		if ((B.Rights&(Me?12:3))&&Up(Me,Mine)==0) return "plan_castle";
		const bool bFar=std::abs((Mine&7)-(His&7))>=4;
		if (bFar&&Has1(He,Queen)&&Has1(Me,Queen)) return "plan_storm";
		if (Has1(Me,Queen)&&Shield(B,He)<=1&&Has1(Me,Rook)+Has1(Me,Knight)+Has1(Me,Bishop)>=2) return "plan_attack";
		if (Has1(He,Queen)&&Shield(B,Me)<=1) return "plan_guard";
		for (int S=0;S<64;++S) if (B.Side(S)==Me&&B.Piece(S)==Pawn&&Up(Me,S)>=4&&Passed(B,S)) return "plan_pass";
		for (int S=0;S<64;++S) if (B.Side(S)==He&&B.Piece(S)==Pawn&&!Joined(B,He,S&7)&&Up(He,S)<5) return "plan_weak";
		if (Has1(Me,Rook)) for (int F=0;F<8;++F)
		{
			bool bOpen=true,bThere=false;
			for (int S=F;S<64;S+=8) {if (B.Piece(S)==Pawn&&B.Side(S)>=0) bOpen=false;if (B.Side(S)==Me&&B.Piece(S)==Rook) bThere=true;}
			if (bOpen) return bThere?"plan_seventh":"plan_file";
		}
		if (Has1(Me,Bishop)>1&&Has1(He,Bishop)<2) return "plan_bishops";
		int Left[2]={0,0};
		for (int S=0;S<64;++S) if (B.Side(S)>=0&&B.Piece(S)==Pawn&&(S&7)<3) ++Left[B.Side(S)];
		if (Left[Me]>Left[He]&&(Mine&7)>4) return "plan_wing";
		return "plan_centre";
	}
	double Middle(const std::vector<double>& V) {double N=0;for (double X:V) N+=X;return V.empty()?0:N/double(V.size());}
}
using namespace Teach;

const FOpening& Opening(int I) {return Openings[I];}
double Chances(int Score) {return 50+50*(2/(1+std::exp(-.00368208*std::clamp(Score,-1000,1000)))-1);}
FGame FReview::Game(int I) const
{
	FGame G;
	G.Begin();G.Now=Start;
	for (int J=0;J<I&&J<int(Steps.size());++J) {G.Seen.push_back(G.Now.Key);G.Now.Do(Steps[size_t(J)].Move);}
	return G;
}
static void Put(FReview& R,FMove M)
{
	FStep S;
	S.Before=R.At(int(R.Steps.size()));S.Move=M;S.Told=S.Before.Spoken(M);
	R.Steps.push_back(S);
}
void Take(const FGame& G,FReview& Out)
{
	Out.Steps.clear();Out.Start=FBoard::Start();Out.bDone=false;
	for (const std::string& T:G.Told) for (const FMove M:Out.At(int(Out.Steps.size())).Legal()) if (Out.At(int(Out.Steps.size())).Spoken(M)==T) {Put(Out,M);break;}
}
// A move as people write it: "Nf3", "Nbxd2+", "e8=Q#", "0-0-0", also with more said than is needed.
static FMove Understand(const FBoard& B,std::string W)
{
	std::string S;
	for (char C:W) if (C!='+'&&C!='#'&&C!='!'&&C!='?'&&C!='x'&&C!=':'&&C!='='&&C!='-') S+=C=='0'?'O':C;
	const std::vector<FMove> All=B.Legal();
	if (S=="OO"||S=="OOO") {for (const FMove M:All) if (M.Kind()==Castle&&(M.To()>M.From())==(S.size()==2)) return M;return FMove();}
	const std::string Names="PNBRQK";
	int K=Pawn,To=Nothing;
	if (!S.empty()&&Names.find(S[0])!=std::string::npos) {K=int(Names.find(S[0]));S.erase(0,1);}
	if (!S.empty()&&Names.find(S.back())!=std::string::npos) {To=int(Names.find(S.back()));S.pop_back();}
	if (S.size()<2||S[S.size()-2]<'a'||S[S.size()-2]>'h'||S.back()<'1'||S.back()>'8') return FMove();
	const int Sq=(S.back()-'1')*8+S[S.size()-2]-'a';
	S.resize(S.size()-2);
	FMove Out;
	for (const FMove M:All)
	{
		if (M.To()!=Sq||B.Piece(M.From())!=K||M.Becomes()!=To) continue;
		bool bFits=true;
		for (char C:S) if (C>='a'&&C<='h'?(M.From()&7)!=C-'a':C>='1'&&C<='8'?(M.From()>>3)!=C-'1':true) bFits=false;
		if (!bFits) continue;
		if (!Out.None()) return FMove(); // it could be either
		Out=M;
	}
	return Out;
}
bool ReadPgn(const std::string& Text,FReview& Out)
{
	Out=FReview();
	size_t I=0;
	if (Text.compare(0,3,"\xEF\xBB\xBF")==0) I=3;
	int Deep=0;
	for (;I<Text.size();)
	{
		const char C=Text[I];
		if (C=='{') {I=Text.find('}',I);if (I==std::string::npos) break;++I;}
		else if (C==';'||(C=='%'&&(!I||Text[I-1]=='\n'))) {I=Text.find('\n',I);if (I==std::string::npos) break;}
		else if (C=='(') {++Deep;++I;}
		else if (C==')') {Deep=std::max(0,Deep-1);++I;}
		else if (C=='['&&!Deep)
		{
			if (!Out.Steps.empty()) break; // the next game begins
			const size_t A=Text.find('"',I),End=Text.find('\n',I);
			if (A==std::string::npos||A>End) {if (End==std::string::npos) break;I=End;continue;}
			std::string V;
			size_t Z=A+1;
			for (;Z<Text.size()&&Text[Z]!='"'&&Text[Z]!='\n';++Z) {if (Text[Z]=='\\'&&Z+1<Text.size()) ++Z;V+=Text[Z];}
			const std::string Head=Text.substr(I+1,Text.find_first_of(" \t",I)-I-1);
			if (Head=="White") Out.White=V;
			else if (Head=="Black") Out.Black=V;
			else if (Head=="Date"||(Head=="UTCDate"&&Out.Day.empty())) Out.Day=V;
			else if (Head=="Result") Out.Result=V;
			else if (Head=="FEN") {FBoard B;if (!B.Read(V)) return false;Out.Start=B;}
			I=Text.find(']',Z);
			if (I==std::string::npos) break;
			++I;
		}
		else if (std::string(" \t\r\n.").find(C)!=std::string::npos) ++I;
		else
		{
			const size_t From=I;
			while (I<Text.size()&&std::string(" \t\r\n(){};[]").find(Text[I])==std::string::npos&&!(Text[I]=='.'&&I>From&&Text[I-1]>='0'&&Text[I-1]<='9')) ++I;
			if (I==From) {++I;continue;}
			const std::string W=Text.substr(From,I-From);
			if (Deep||W[0]=='$') continue;
			if (W=="1-0"||W=="0-1"||W=="1/2-1/2"||W=="*") {Out.Result=W;break;}
			if (W.find_first_not_of("0123456789")==std::string::npos) continue;
			const FMove M=Understand(Out.At(int(Out.Steps.size())),W);
			if (M.None()) {if (W[0]=='!'||W[0]=='?') continue;break;}
			Put(Out,M);
		}
	}
	return !Out.Steps.empty();
}

const char* Reason(const FReview& R,int I,FMove M,const std::vector<FMove>& Line,int Score)
{
	const FStep& S=R.Steps[size_t(I)];
	const FBoard& B=S.Before;
	const FBoard A=Made(B,M);
	const int Me=B.Turn,K=B.Piece(M.From()),V=Taken(B,M);
	if (Mates(B,M)) return "matenow";
	if (Score>29000) return "gmate";
	if (M.Kind()==Castle) return "gcastle";
	const int Won=Settles(B,Line,Me)-Ahead(B,Me);
	if (V!=Nothing&&I>0&&R.Steps[size_t(I)-1].Move.To()==M.To()&&Taken(R.Steps[size_t(I)-1].Before,R.Steps[size_t(I)-1].Move)!=Nothing) return "gback";
	if (Won>=80&&V!=Nothing&&Gains(B,M,80)) return "gtake";
	if (Won>=80&&Forks(A,M.To())) return "gfork";
	if (Won>=200&&Score>=Ahead(B,Me)+Won/2) return "gtake"; // only if nothing else is given for it
	const FHang Was=Hangs(B,Me),Is=Hangs(A,Me);
	if (Was.Worth>=200&&Is.Worth<Was.Worth) return Was.By.To()==M.From()?"gsave":"gstop";
	if (V!=Nothing&&K!=Pawn&&Price[V]>=Price[K]-50&&Ahead(B,Me)>=200) return "gswap";
	if (const int P=Pinned(A,1-Me);P>=0&&P!=Pinned(B,1-Me)) return "gpin";
	if (K==Pawn&&Passed(B,M.From())&&Up(Me,M.To())>=4) return "grun";
	if (I<24&&(K==Knight||K==Bishop)&&Up(Me,M.From())==0) return "gout";
	if (A.Check()) return "gcheck";
	const uint64_t S1=Strikes(A,M.To());
	for (int T=0;T<64;++T) if ((S1&BitOf(T))&&A.Side(T)==1-Me&&A.Piece(T)!=King&&A.Piece(T)!=Pawn&&(Price[A.Piece(T)]>Price[K]||!A.Hit(T,1-Me))&&(!A.Hit(M.To(),1-Me)||A.Hit(M.To(),Me))) return "gchase";
	if (K==Pawn&&(M.To()&7)>1&&(M.To()&7)<6&&Up(Me,M.To())>=2&&Up(Me,M.To())<=4&&I<30) return (M.To()&7)==3||(M.To()&7)==4?"gcentre":"";
	if (V!=Nothing) return "";
	if (K==Rook)
	{
		bool bOpen=true;
		for (int Sq=M.To()&7;Sq<64;Sq+=8) if (B.Side(Sq)==Me&&B.Piece(Sq)==Pawn) bOpen=false;
		if (bOpen&&(M.To()&7)!=(M.From()&7)) return "gline";
	}
	if (K==King) return Ending(B)?"gking":"";
	return K!=Pawn&&Tally(S1)>Tally(Strikes(B,M.From()))+1?"gactive":"";
}

void Judge(FReview& R,int I,const FStudy& Was,const FStudy& Is)
{
	FStep& S=R.Steps[size_t(I)];
	const FBoard A=Made(S.Before,S.Move);
	const int Me=S.Before.Turn;
	S.Score=Me?Is.Score:-Is.Score;S.Win=Chances(S.Score);
	if (A.Legal().empty()) S.Win=A.Check()?(Me?0:100):50;
	S.Best=Was.Best;S.Line=Was.Line;S.After=Is.Line;
	const double Before1=Chances(Was.Score),After1=Me?100-S.Win:S.Win;
	S.Loss=S.Move==S.Best?0:std::max(0.,Before1-After1);
	// The openings, as long as the moves are known ones.
	const auto& Books=Shelf();
	S.Book=-1;
	if (I>0?R.Steps[size_t(I)-1].Book!=-1:R.Start.Key==FBoard::Start().Key) if (const auto F=Books.find(A.Key);F!=Books.end()) S.Book=F->second>=0?F->second:I>0?R.Steps[size_t(I)-1].Book:-2; // -2: on the way to one
	S.For.clear();S.Does.clear();S.Why.clear();
	if (!S.Best.None()) S.For=Reason(R,I,S.Best,S.Line,Was.Score);
	const size_t Can=S.Before.Legal().size();
	EGrade& G=S.Grade;
	if (Can==1) G=EGrade::Forced;
	else if (S.Move==S.Best||S.Loss<.5) G=EGrade::Best;
	else if (S.Loss<2) G=EGrade::Fine;
	else if (S.Loss<5) G=EGrade::Good;
	else if (S.Loss<10) G=EGrade::Slip;
	else if (S.Loss<20) G=EGrade::Error;
	else G=EGrade::Blunder;
	// A mate that was let go, or walked into, is seen in the chances only while they were not clear anyway.
	if (Was.Score>29000&&Is.Score>-29000&&G<EGrade::Slip&&After1<99&&Can>1) G=EGrade::Slip;
	if (S.Book!=-1&&S.Loss<10) G=EGrade::Book;
	// The other side had just erred, and this gives it back.
	if (G>=EGrade::Error&&I>0&&R.Steps[size_t(I)-1].Loss>=10&&After1>=100-(I>1?(Me?100-R.Steps[size_t(I)-2].Win:R.Steps[size_t(I)-2].Win):50)-60&&After1>=35&&Before1>=60) G=EGrade::Missed;
	if (S.Move==S.Best) S.Does=S.For;
	else if (G<EGrade::Slip) {std::vector<FMove> L{S.Move};L.insert(L.end(),S.After.begin(),S.After.end());S.Does=Reason(R,I,S.Move,L,-Is.Score);}
	if (G>=EGrade::Slip) S.Why=Wrong(R,I,Was.Score,-Is.Score);
}
// Was it more than just the best move? It takes one more look, at what would have been without it. False: there is nothing to ask.
static bool Shines(const FReview& R,int I,bool& bOffer,bool& bPlain)
{
	const FStep& S=R.Steps[size_t(I)];
	const int Me=S.Before.Turn;
	const double After1=Me?100-S.Win:S.Win;
	if (S.Grade!=EGrade::Best||!(S.Move==S.Best)||After1<40) return false;
	// Something is offered that may be taken.
	const int Got=Taken(S.Before,S.Move)==Nothing?0:Price[Taken(S.Before,S.Move)];
	const FBoard A=Made(S.Before,S.Move);
	const FHang H=Hangs(A,Me);
	bOffer=H.Worth>=200&&H.By.Kind()!=Passing&&A.Piece(H.By.To())!=Pawn&&H.Worth-Got>=200&&After1>=50;
	bPlain=S.For=="gsave"||S.For=="gback"||S.For=="gtake"||(Got&&(Gains(S.Before,S.Move,80)||(I>0&&R.Steps[size_t(I)-1].Move.To()==S.Move.To()))); // to take what lies there, or to take back, is no feat
	return bOffer||(!bPlain&&!S.Before.Check());
}
static void Crown(FStep& S,double Was,double Next1,bool bOffer,bool bPlain) // both for the mover: with the move, and with the best of the others
{
	if (bOffer&&Next1<90) S.Grade=EGrade::Brilliant;
	else if (!bPlain&&Was-Next1>=12&&Next1<85) S.Grade=EGrade::Great;
}
// A line that ends early, because the head had forgotten the rest, is thought through to its end.
static void Finish(FMind& Mind,FGame G,std::vector<FMove>& L,int Nodes,const std::atomic<bool>* Stop)
{
	constexpr size_t Long=12;
	for (const FMove M:L) G.Do(M);
	while (!L.empty()&&L.size()<Long&&G.End()==EEnd::Going&&!(Stop&&*Stop))
	{
		const FStudy More=Mind.Study(G,Nodes,Stop);
		if (More.Line.empty()) return;
		for (const FMove M:More.Line) if (L.size()<Long) {L.push_back(M);G.Do(M);}
	}
}
static void Finish(FMind& Mind,const FReview& R,int I,FStep& S,int Nodes,const std::atomic<bool>* Stop)
{
	if (S.Grade<EGrade::Good&&S.Grade!=EGrade::Brilliant) return;
	if (!(S.Best==S.Move)) Finish(Mind,R.Game(I),S.Line,Nodes,Stop);
	Finish(Mind,R.Game(I+1),S.After,Nodes,Stop);
}
bool Review(FReview& R,int Nodes,const std::atomic<bool>* Stop,std::atomic<int>* Done,int Threads,const FElder& Elder,void (*Calm)())
{
	const int N=int(R.Steps.size());
	Threads=Elder?1:std::clamp(Threads,1,8);
	std::vector<std::unique_ptr<FMind>> Minds;
	for (int T=0;T<Threads;++T) Minds.push_back(std::make_unique<FMind>(21));
	Minds[0]->Elder=Elder;
	std::vector<FStudy> At(size_t(N)+1);
	const auto Quits=[&]{return Stop&&*Stop;};
	// Each takes a stretch of the game, from its end back: what comes later is remembered when its turn comes to be judged.
	Share(N+1,Threads,Calm,[&](int T,int All){for (int I=All*(T+1)/Threads-1;I>=All*T/Threads&&!Quits();--I) {At[size_t(I)]=Minds[size_t(T)]->Study(R.Game(I),Nodes,Stop);if (Done) ++*Done;}});
	if (Quits()) return false;
	const int First=R.Start.Turn?-At[0].Score:At[0].Score;
	R.First=Chances(First);
	for (int I=0;I<N;++I) Judge(R,I,At[size_t(I)],At[size_t(I)+1]);
	std::atomic<int> Next{0};
	Share(N,Threads,Calm,[&](int T,int All)
	{
		for (int I;(I=Next++)<All&&!Quits();)
		{
			FMind& Mind=*Minds[size_t(T)];
			FStep& S=R.Steps[size_t(I)];
			bool bOffer=false,bPlain=false;
			if (Shines(R,I,bOffer,bPlain))
			{
				const FStudy Other=Mind.Study(R.Game(I),Nodes/3,Stop,S.Best);
				if (!Quits()) Crown(S,Chances(At[size_t(I)].Score),Chances(Other.Score),bOffer,bPlain);
			}
			Finish(Mind,R,I,S,Nodes/6,Stop);
		}
	});
	if (Quits()) return false;
	int Name=-1;
	for (int I=0;I<N;++I)
	{
		FStep& S=R.Steps[size_t(I)];
		if (S.Book>=0) Name=S.Book;
		R.Counts[S.Before.Turn][int(S.Grade)]++;
	}
	R.Book=Name;
	// How exact each has played, as Lichess counts it: moves in a stormy part of the game weigh more. https://lichess.org/page/accuracy
	std::vector<double> Wins{R.First};
	for (const FStep& S:R.Steps) Wins.push_back(S.Win);
	const int Wide=std::clamp(N/10,2,8);
	for (int Who=0;Who<2;++Who)
	{
		double Sum1=0,Weight=0,Turned=0;
		int Num1=0;
		for (int I=0;I<N;++I) if (R.Steps[size_t(I)].Before.Turn==Who)
		{
			const int From=std::clamp(I+2-Wide,0,std::max(0,N+1-Wide));
			const std::vector<double> Part(Wins.begin()+From,Wins.begin()+std::min(N+1,From+Wide));
			const double Mid=Middle(Part);
			double Off=0;
			for (double X:Part) Off+=(X-Mid)*(X-Mid);
			const double Heavy=std::clamp(std::sqrt(Off/double(Part.size())),.5,12.);
			const double Exact1=std::clamp(103.1668*std::exp(-.04354*R.Steps[size_t(I)].Loss)-3.1669,0.,100.);
			Sum1+=Exact1*Heavy;Weight+=Heavy;Turned+=1/std::max(Exact1,1.);++Num1;
		}
		R.Exact[Who]=Num1?(Sum1/Weight+Num1/Turned)/2:0;
	}
	R.bDone=true;
	return true;
}

bool Try(FReview& R,FMove M,FMind& Mind,int Nodes,const std::atomic<bool>* Stop,FStudy& Is)
{
	const int I=int(R.Steps.size());
	const FStudy Was=Mind.Study(R.Game(I),Nodes,Stop);
	Put(R,M);
	Is=Mind.Study(R.Game(I+1),Nodes,Stop);
	if (Stop&&*Stop) return false;
	Judge(R,I,Was,Is);
	bool bOffer=false,bPlain=false;
	if (Shines(R,I,bOffer,bPlain)) {const FStudy Other=Mind.Study(R.Game(I),Nodes/3,Stop,M);Crown(R.Steps.back(),Chances(Was.Score),Chances(Other.Score),bOffer,bPlain);}
	FStep S=R.Steps.back();
	Finish(Mind,R,I,S,Nodes/6,Stop);
	R.Steps.back()=S;
	return !(Stop&&*Stop);
}
FScene Scene(const FReview& R,int I,const std::string& Sign)
{
	FScene Out;
	if (I<0||I>=int(R.Steps.size())||Sign.size()<3||Sign[0]!='#') return Out;
	const FStep& S=R.Steps[size_t(I)];
	const bool bAfter=Sign[1]=='a';
	const std::vector<FMove>& L=bAfter?S.After:S.Line;
	Out.bShown=true;Out.Board=bAfter?Made(S.Before,S.Move):S.Before;
	for (int N=std::atoi(Sign.c_str()+2),J=0;J<N&&J<int(L.size());++J) {Out.Last=L[size_t(J)];Out.Board.Do(Out.Last);}
	return Out;
}

// ---- what is said
void Say(FSpeech& Out,const FBoard& B,FMove M)
{
	if (M.None()) return;
	if (M.Kind()==Castle) {Out.push_back(M.To()>M.From()?"short":"long");return;}
	Out.push_back(By(Taken(B,M)==Nothing?"p":"x",B.Piece(M.From())));
	Out.push_back(std::string{char('a'+(M.To()&7)),char('1'+(M.To()>>3))});
	if (M.Becomes()!=Nothing) Out.push_back(By("p",M.Becomes()));
}
// A line is played on the board and named move by move, until it has come to rest.
// Me: whose material is counted; it does not stop before what the line wins or loses has happened.
static FBoard Play(FSpeech& Out,FBoard B,const std::vector<FMove>& L,int Me,char Which,const char* Reply)
{
	const size_t Least=Which=='a'?3:6,Most=Which=='a'?10:12;
	const int Ends=Settles(B,L,Me,12);
	for (size_t I=0;I<L.size()&&I<Most;++I)
	{
		if (I>=Least&&Taken(B,L[I])==Nothing&&!B.Check()&&Ahead(B,Me)==Ends) break;
		if (I==1&&Reply) Out.push_back(Reply);
		Out.push_back(std::string("#")+Which+std::to_string(I+1));
		Say(Out,B,L[I]);
		B.Do(L[I]);
	}
	return B;
}
// What Who has less of when the line is over, by name; nothing when it was a trade of unlike pieces that has no simple name.
static std::string Told(const char* What,const FBoard& B,const std::vector<FMove>& L,int Who)
{
	FBoard Rest;
	const int Much=Ahead(B,Who)-Settles(B,L,Who,12,&Rest);
	if (Much<80) return "";
	int Less[King+1]={};
	for (int Sq=0;Sq<64;++Sq)
	{
		if (B.Side(Sq)>=0) Less[B.Piece(Sq)]+=B.Side(Sq)==Who?1:-1;
		if (Rest.Side(Sq)>=0) Less[Rest.Piece(Sq)]-=Rest.Side(Sq)==Who?1:-1;
	}
	const int Light=Less[Knight]+Less[Bishop];
	const int K=Less[Queen]>0?4:Less[Rook]>0?3:Light>0?1:Less[Pawn]>0?0:-1,Its[5]={100,330,0,500,950};
	return K>=0&&std::abs(Much-Its[K])<=(K?170:120)?By(What,K):"";
}
static const char* Stands(int Score) {return Score>=300?"up3":Score>=120?"up2":Score>=40?"up1":Score>-40?"even":Score>-120?"down1":Score>-300?"down2":"down3";}
FSpeech Speech(const FReview& R,int I,int Me,bool bRobot)
{
	FSpeech Out;
	if (I<0||I>=int(R.Steps.size())) return Out;
	const FStep& S=R.Steps[size_t(I)];
	const auto Add=[&](const std::string& Id){if (!Id.empty()) Out.push_back(Id);};
	const auto Either=[&](const char* Id,int Num1){Out.push_back(By(Id,1+int((S.Before.Key>>9)%uint64_t(Num1))));}; // not always in the same words, but always the same to the same move
	const FBoard A=Made(S.Before,S.Move);
	const FStep* Last=I>0?&R.Steps[size_t(I)-1]:nullptr;
	const bool bMate=A.Legal().empty()&&A.Check(),bLeaves=S.Book==-1&&Last&&Last->Book!=-1;
	const int Sc=Me?-S.Score:S.Score; // how it stands for him
	const auto Name=[&](int J){for (;J>=0;--J) if (R.Steps[size_t(J)].Book>=0) return Openings[R.Steps[size_t(J)].Book].Family;return -1;};
	// An opening gets its name when it is reached, and what it is about.
	if (S.Book>=0) if (const int F=Openings[S.Book].Family;F>=0&&F!=Name(I-1)) {Add("opening");Add("open"+std::to_string(F));if (Known("idea"+std::to_string(F))) Add("idea"+std::to_string(F));return Out;}
	const auto Aim=[&](const FBoard& B,int Score) // what to do now; not the same twice in a row
	{
		const std::string P=Plan(B,Me,Score,I);
		if (P.empty()) return;
		for (int J=I-1;J>=0&&J>=I-4;--J) if (Plan(Made(R.Steps[size_t(J)].Before,R.Steps[size_t(J)].Move),Me,Me?-R.Steps[size_t(J)].Score:R.Steps[size_t(J)].Score,J)==P&&S.Grade<EGrade::Slip) {if (Out.empty()) Add(Stands(Score));return;}
		Add(P);
	};
	const auto Warn=[&](int Who,const char* What) // a piece of Who's stands to be taken
	{
		if (A.Check()&&A.Turn==Who) return false;
		const FHang H=Hangs(A,Who);
		const int K=H.Worth>=200&&H.By.Kind()!=Passing?A.Piece(H.By.To()):int(Pawn);
		if (K==Pawn||K>Queen) return false;
		Add(By(What,K));
		return true;
	};
	// The line that is better, to its end, what it brings, and the plan after it.
	const auto Shows=[&](const FStep& X)
	{
		const FBoard End=Play(Out,X.Before,X.Line,Me,'b',"reply");
		const int Won=Settles(X.Before,X.Line,Me,12)-Ahead(X.Before,Me);
		if (End.Legal().empty()&&End.Check()) {Add("matenow");return;}
		if (Known(X.For)&&X.For!="matenow") Add(X.For);
		if (X.For!="gtake"||Won>=250) Add(Told("won",X.Before,X.Line,1-Me));
		Aim(End,Won);
	};
	if (S.Before.Turn!=Me)
	{
		const std::string Who=bRobot?"my":"his";
		if (bMate) {Add("matenow");return Out;}
		if (bLeaves) Add("left_book");
		switch (S.Grade)
		{
		case EGrade::Slip: if (!bRobot) Add("hisslip");break;
		case EGrade::Missed: case EGrade::Error: case EGrade::Blunder:
			Add(Who+(S.Grade==EGrade::Blunder?"blunder":"error"));
			if (!S.After.empty())
			{
				Add("use");
				const FBoard End=Play(Out,A,S.After,Me,'a',"reply");
				if (End.Legal().empty()&&End.Check()) {Add("matenow");Add("#.");return Out;}
				Add(Told("won",A,S.After,1-Me));
				Aim(End,Sc);Add("#.");
			}
			return Out;
		default:
			if (S.Grade==EGrade::Great||S.Grade==EGrade::Brilliant) Add(Who+"best");
			for (const char* Its:{"gmate","gfork","gcastle","gout","gcentre","gline","gactive","grun","gsave","gcheck","gking"}) if (S.Does==Its) Add(S.Does); // the others speak to the one who moves
			break;
		}
		if (!Warn(Me,"wat")&&!Warn(1-Me,"thr")) {if (S.Book==-1) Aim(A,Sc);else if (Out.empty()) Add("book1");}
		return Out;
	}
	if (bMate) {Add("matenow");Either("best",3);return Out;}
	const auto Good1=[&]
	{
		const FHang H=A.Check()?FHang():Hangs(A,1-Me);
		if (!S.Does.empty()&&!(S.Does=="gchase"&&H.Worth>=200)) Add(S.Does); // it is said more exactly in a moment
		if (!Warn(1-Me,"thr")) Aim(A,Sc);
	};
	switch (S.Grade)
	{
	case EGrade::Book: if (!S.Does.empty()) Add(S.Does);else Add("book1");return Out;
	case EGrade::Forced: Add("forced");Aim(A,Sc);return Out;
	case EGrade::Brilliant: Add("brilliant");Add("use");Play(Out,A,S.After,Me,'a',"reply");Add("#.");Aim(A,Sc);return Out;
	case EGrade::Great: Add("great");Good1();return Out;
	case EGrade::Best: Either("best",3);Good1();return Out;
	case EGrade::Fine: Add("fine1");Good1();return Out;
	case EGrade::Good: Add("fine2");break;
	case EGrade::Slip: if (bLeaves) Add("left_book");Either("slip",2);break;
	case EGrade::Missed: Add("missed");break;
	case EGrade::Error: Either("error",2);break;
	case EGrade::Blunder: Either("blunder",2);break;
	default: return Out;
	}
	Add(S.Why);
	const int Lost=Ahead(S.Before,Me)-Settles(A,S.After,Me,12);
	const bool bShows=S.Why=="mated"||S.Why=="backrank"||S.Why=="forked"||S.Why=="opened"||S.Why=="pinned"||S.Why=="later"||S.Why.compare(0,3,"put")==0||S.Why.compare(0,4,"left")==0||S.Why.compare(0,4,"save")==0||(S.Grade>=EGrade::Error&&Lost>=80);
	if (bShows&&!S.After.empty())
	{
		Add("answers");
		const FBoard End=Play(Out,A,S.After,Me,'a',nullptr);
		std::vector<FMove> Whole{S.Move};
		Whole.insert(Whole.end(),S.After.begin(),S.After.end());
		if (End.Legal().empty()&&End.Check()) Add("matenow");
		else Add(Told("lost",S.Before,Whole,Me));
	}
	if (!S.Best.None()&&!(S.Best==S.Move))
	{
		Add("#b0");
		if (S.Grade==EGrade::Good) Add("better1");
		else Either("better",3);
		Shows(S);
		Add("#.");
	}
	return Out;
}
FSpeech Greeting(const FReview& R,int Me)
{
	FSpeech Out{"ready",R.Exact[Me]>=88?"high":R.Exact[Me]>=72?"middle":"low"};
	if (R.Book>=0) if (const int F=Openings[R.Book].Family;F>=0)
	{
		Out.push_back("opening");Out.push_back("open"+std::to_string(F));
		if (Known("idea"+std::to_string(F))) Out.push_back("idea"+std::to_string(F));
	}
	return Out;
}
FSpeech Farewell(const FReview& R,int Me)
{
	FSpeech Out;
	double Part[3]={0,0,0},Tips[6]={};
	static const char* const Names1[6]={"tip_loose","tip_threat","tip_look","tip_open","tip_king","tip_end"};
	for (size_t I=0;I<R.Steps.size();++I)
	{
		const FStep& S=R.Steps[I];
		if (S.Before.Turn!=Me||S.Grade<EGrade::Slip) continue;
		const int P=Ending(S.Before)?2:I<20?0:1;
		Part[P]+=S.Loss;
		const std::string& W=S.Why;
		const auto Is=[&](std::initializer_list<const char*> L){for (const char* X:L) if (W.compare(0,std::string(X).size(),X)==0) return true;return false;};
		Tips[Is({"put","left","save"})?0:Is({"forked","mated","later","opened","pinned"})?1:Is({"free","nomate","nofork"})?2:Is({"norook","early","twice","rim"})?3:Is({"bare","backrank"})?4:P==2?5:P==0?3:1]+=S.Loss;
	}
	const bool bClean=R.Counts[Me][int(EGrade::Missed)]+R.Counts[Me][int(EGrade::Error)]+R.Counts[Me][int(EGrade::Blunder)]==0;
	if (bClean) Out.push_back("clean");
	else
	{
		const int P=int(std::max_element(Part,Part+3)-Part);
		Out.push_back(P==0?"most_open":P==1?"most_mid":"most_end");
		Out.push_back(Names1[std::max_element(Tips,Tips+6)-Tips]);
	}
	Out.push_back("done");
	return Out;
}
std::string Words(const FSpeech& S,int Language)
{
	std::string Out;
	const auto Move1=[&](size_t I){return I<S.size()&&((S[I].size()==2&&(S[I][0]=='p'||S[I][0]=='x')&&S[I][1]<'6')||S[I]=="short"||S[I]=="long");}; // a piece's name, or castling
	for (size_t I=0;I<S.size();++I)
	{
		const auto F=ById().find(S[I]);
		if (F==ById().end()) continue; // also what only the board is told
		std::string W=F->second->Said[Language];
		const bool bHead=Move1(I),bSquare=S[I].size()==2&&!bHead,bBecame=bHead&&I>0&&S[I-1].size()==2&&!Move1(I-1)&&S[I-1][0]!='#';
		if (!Out.empty()) Out+=" ";
		if (bHead&&(Out.size()<2||Out[Out.size()-2]=='.')&&!W.empty())
		{
			if (W[0]>='a'&&W[0]<='z') W[0]=char(W[0]-32);
			else if (W.compare(0,2,"\305\237")==0) W[1]='\236'; // the letter that the king begins with
		}
		Out+=W;
		if (!bSquare&&!bBecame&&S[I]!="short"&&S[I]!="long") continue;
		if (bSquare&&Move1(I+1)) Out+=","; // it becomes a queen
		else Out+=I+1<S.size()&&S[I+1][0]=='#'&&Move1(I+2)?",":"."; // the line goes on
	}
	return Out;
}
}

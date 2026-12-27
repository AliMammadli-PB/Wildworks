// See DominoGame.h.
#include "DominoGame.h"
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <sstream>

namespace WWDomino
{
namespace
{
	struct FDie // small and quick
	{
		uint64_t S;
		explicit FDie(uint64_t Seed):S(Seed*0x9E3779B97F4A7C15ull+0x632BE59BD9B4E019ull) {Next();Next();}
		uint64_t Next() {S^=S<<13;S^=S>>7;S^=S<<17;return S*0x2545F4914F6CDD1Dull;}
		int Of(int N) {return int((Next()>>33)%uint64_t(N));}
		double Unit() {return double(Next()>>11)/9007199254740992.;}
	};
	struct FNames
	{
		int8_t Lo[Tiles],Hi[Tiles],At[7][7];
		uint32_t With[7]={0,0,0,0,0,0,0}; // all tiles that carry this number
		FNames() {int N=0;for (int H=0;H<7;++H) for (int L=0;L<=H;++L,++N) {Lo[N]=int8_t(L);Hi[N]=int8_t(H);At[L][H]=At[H][L]=int8_t(N);With[L]|=1u<<N;With[H]|=1u<<N;}}
	};
	const FNames& Its() {static const FNames N;return N;}
	int Lowest(uint32_t M) {int N=0;while (!(M&1u)) {M>>=1;++N;}return N;}
	int UpToFive(int N) {return (N+4)/5*5;}
}
int Low(int T) {return Its().Lo[T];}
int High(int T) {return Its().Hi[T];}
int Tile(int A,int B) {return Its().At[A][B];}
int Count(uint32_t Hand) {int N=0;for (;Hand;Hand&=Hand-1) ++N;return N;}
int Pips(uint32_t Hand)
{
	if (Hand==1u) return Lone;
	int N=0;
	for (;Hand;Hand&=Hand-1) N+=Pips(Lowest(Hand));
	return N;
}

// ---- a hand
void FRound::Deal(int Kind1,uint64_t Seed,int Starter,int Seats1)
{
	*this=FRound();
	Kind=Kind1;Seats=Seats1;
	FDie D(Seed);
	int All[Tiles];
	for (int I=0;I<Tiles;++I) All[I]=I;
	for (int I=Tiles-1;I>0;--I) std::swap(All[I],All[D.Of(I+1)]);
	for (int I=0;I<Tiles;++I) Market[I]=-1;
	for (int Who=0;Who<Seats;++Who) for (int I=0;I<Each;++I) Held[Who]|=1u<<All[Who*Each+I];
	for (int I=Seats*Each;I<Tiles;++I) Market[Left++]=int8_t(All[I]);
	if (Starter>=0) {Turn=Starter;return;}
	// The first hand: 101 by the lowest double from 1-1 up, 0-0 the last of them; Telefon by 2-3, then the same. Without any: the lightest tile.
	std::vector<int> Order;
	if (Kind==Phone) Order.push_back(Tile(2,3));
	for (int N=1;N<=7;++N) Order.push_back(Tile(N%7,N%7));
	for (int Sum1=1;Sum1<12;++Sum1) for (int T=0;T<Tiles;++T) if (!Twin(T)&&Pips(T)==Sum1) Order.push_back(T);
	for (const int T:Order) for (int Who=0;Who<Seats;++Who) if (Held[Who]>>T&1u) {Must=T;Turn=Who;return;}
}
int FRound::Sum() const
{
	if (!NLaid) return 0;
	const int First=Laid[0].Tile;
	if (NLaid==1) return Pips(First);
	int N=0;
	for (int A=0;A<Arms;++A)
	{
		if (Tip[A]<0||(A>1&&!Long[A])) continue; // the phone's sides count only when something lies there
		N+=Tip[A]*(Twin(Long[A]?TipTile[A]:First)?2:1);
	}
	return N;
}
bool FRound::Fits(int T,int Arm) const {return Tip[Arm]>=0&&(Low(T)==Tip[Arm]||High(T)==Tip[Arm]);}
int FRound::Legal(FPut* Out) const
{
	int N=0;
	for (uint32_t H=Held[Turn];H;H&=H-1)
	{
		const int T=Lowest(H);
		if (!NLaid) {if (Must<0||Must==T) Out[N++]={int8_t(T),0};continue;}
		for (int A=0;A<Arms;++A) if (Fits(T,A)) Out[N++]={int8_t(T),int8_t(A)};
	}
	return N;
}
bool FRound::Can(int Who) const
{
	if (!NLaid) return Held[Who]!=0;
	uint32_t Good=0;
	for (int A=0;A<Arms;++A) if (Tip[A]>=0) Good|=Its().With[Tip[A]];
	return (Held[Who]&Good)!=0;
}
bool FRound::Dead() const
{
	if (!NLaid) return false;
	uint32_t Good=0,All=0;
	for (int I=0;I<Seats;++I) All|=Held[I];
	for (int A=0;A<Arms;++A) if (Tip[A]>=0) Good|=Its().With[Tip[A]];
	if (All&Good) return false;
	if (Left<=Stays()) return true; // nobody can lay or draw
	for (const int8_t T:Market) if (T>=0&&(Good>>T&1u)) return false;
	return true;
}
void FRound::Put(FPut P)
{
	const int T=P.Tile;
	Held[Turn]&=~(1u<<T);
	Last=int8_t(Turn);Must=-1;
	if (!NLaid)
	{
		Laid[NLaid++]={P.Tile,-1,int8_t(High(T)),int8_t(Turn)};
		Tip[0]=int8_t(Low(T));Tip[1]=int8_t(High(T));
	}
	else
	{
		const int A=P.Arm,Was=Long[A]?TipTile[A]:A<2?int(Laid[0].Tile):-1;
		const bool bFirst=!Long[A];
		const int Out1=Low(T)==Tip[A]?High(T):Low(T);
		// A double with a tile on either side becomes the phone, the first one only: from its two other sides it goes on.
		if (Kind==Phone&&Phone1<0&&Was>=0&&Twin(Was)&&(!bFirst||Long[1-A]))
			for (int I=0;I<NLaid;++I) if (Laid[I].Tile==Was) {Phone1=int8_t(I);Tip[2]=Tip[3]=int8_t(Low(Was));}
		Laid[NLaid++]={P.Tile,P.Arm,int8_t(Out1),int8_t(Turn)};
		Tip[A]=int8_t(Out1);TipTile[A]=P.Tile;++Long[A];
	}
	Turn=Next(Turn);
}
int FRound::Draw(int Slot)
{
	const int T=Market[Slot];
	Market[Slot]=-1;--Left;
	Held[Turn]|=1u<<T;
	uint8_t No=0;
	for (int A=0;A<Arms;++A) if (Tip[A]>=0) No|=uint8_t(1u<<Tip[A]);
	Lacks[Turn]=No; // it had none of these; only the last one drawn can have one, and that one is laid at once
	return T;
}
void FRound::Pass()
{
	for (int A=0;A<Arms;++A) if (Tip[A]>=0) Lacks[Turn]|=uint8_t(1u<<Tip[A]);
	Turn=Next(Turn);
}

// ---- a match
void FMatch::Begin(int Kind1,uint64_t Seed1,int Seats1)
{
	*this=FMatch();
	Kind=Kind1;Seats=Seats1;Seed=Seed1;Hands=1;
	Now.Deal(Kind,Seed,-1,Seats);
	Notes.emplace_back();
}
void FMatch::NextHand()
{
	if (!bEnded||Winner>=0) return;
	Starter=End.Seat>=0?End.Seat:int(Now.Last);
	Was[0]=Score[0];Was[1]=Score[1];WasCarry=Carry;
	Seed=Seed*6364136223846793005ull+1442695040888963407ull;
	++Hands;bEnded=false;End=FEnd();Deeds.clear();
	Now.Deal(Kind,Seed,Starter,Seats);
	Notes.emplace_back();
}
int FMatch::Put(FPut P)
{
	const int Who=Now.Turn,Its=Who&1;
	Deeds+=char('A'+P.Tile>'Z'?'a'+P.Tile-26:'A'+P.Tile);Deeds+=char('0'+P.Arm);
	Now.Put(P);
	int Got=0;
	if (Kind==Phone)
	{
		const int S=Now.Sum();
		if (S>0&&S%5==0) Got=S;
		Score[Its]+=Got;Notes.back().Gain[Its]+=Got;
		if (S==Straight) {bEnded=bStraight=true;Winner=End.Winner=Its;End.Seat=Who;for (int I=0;I<Seats;++I) End.Pips1[I&1]+=Pips(Now.Held[I]);return Got;}
	}
	if (Now.Over()) Settle();
	return Got;
}
int FMatch::Draw(int Slot)
{
	Deeds+='+';Deeds+=char('a'+Slot);
	const int T=Now.Draw(Slot);
	if (Now.Over()) Settle();
	return T;
}
void FMatch::Pass() {Deeds+="--";Now.Pass();}
void FMatch::Settle()
{
	bEnded=true;
	End=FEnd();
	int Of[Seats4]={0,0,0,0},Out=-1;
	for (int I=0;I<Seats;++I) {Of[I]=Now.Held[I]?Pips(Now.Held[I]):0;End.Pips1[I&1]+=Of[I];if (!Now.Held[I]) Out=I;}
	End.bFish=Out<0;
	End.Winner=Out>=0?Out&1:End.Pips1[0]<End.Pips1[1]?0:End.Pips1[1]<End.Pips1[0]?1:-1;
	End.Seat=Out;
	if (Out<0&&End.Winner>=0) for (int I=End.Winner;I<Seats;I+=2) if (End.Seat<0||Of[I]<Of[End.Seat]) End.Seat=I; // of a fish the one with the lighter hand goes on
	const int W=End.Winner;
	if (Kind==Hundred)
	{
		if (W<0) {Carry+=End.Pips1[0];return;} // it lies there for the winner of the next hand
		const int Gain=End.Pips1[1-W]+Carry;
		Carry=0;
		if (!Score[W]&&Gain<Least) {End.bTooFew=true;return;}
		End.Gain=Gain;
	}
	else if (W>=0)
	{
		if (Score[W]>=NoMore) End.bNoMore=true;
		else End.Gain=UpToFive(End.Pips1[1-W]);
	}
	if (W>=0) {Score[W]+=End.Gain;Notes.back().Gain[W]+=End.Gain;}
	const int Most=std::max(Score[0],Score[1]);
	if (Most>=Goal[Kind]&&Score[0]!=Score[1]) Winner=Score[0]>Score[1]?0:1;
}
// "kind seed was0 was1 carry starter hands deeds"; the notes of earlier hands follow. Kind is two higher with four at the table
std::string FMatch::Write() const
{
	std::ostringstream Out;
	Out<<Kind+(Seats==Seats4?2:0)<<' '<<Seed<<' '<<Was[0]<<' '<<Was[1]<<' '<<WasCarry<<' '<<Starter<<' '<<Hands<<' '<<(Deeds.empty()?".":Deeds);
	for (size_t I=Notes.size()>13?Notes.size()-13:0;I+1<Notes.size();++I) Out<<' '<<Notes[I].Gain[0]<<' '<<Notes[I].Gain[1];
	return Out.str();
}
bool FMatch::Read(const std::string& From)
{
	std::istringstream In(From);
	FMatch M;
	std::string Did;
	if (!(In>>M.Kind>>M.Seed>>M.Was[0]>>M.Was[1]>>M.WasCarry>>M.Starter>>M.Hands>>Did)) return false;
	if (M.Kind<0||M.Kind>3) return false;
	if (M.Kind>1) {M.Kind-=2;M.Seats=Seats4;}
	if (M.Starter<-1||M.Starter>=M.Seats||M.Was[0]<0||M.Was[1]<0||M.WasCarry<0||M.Was[0]>9999||M.Was[1]>9999||M.WasCarry>9999) return false;
	FNote N;
	while (In>>N.Gain[0]>>N.Gain[1]) M.Notes.push_back(N);
	M.Notes.emplace_back();
	M.Score[0]=M.Was[0];M.Score[1]=M.Was[1];M.Carry=M.WasCarry;
	M.Now.Deal(M.Kind,M.Seed,M.Starter,M.Seats);
	if (Did!=".")
	{
		if (Did.size()%2) return false;
		for (size_t I=0;I<Did.size();I+=2)
		{
			const char A=Did[I],B=Did[I+1];
			if (M.bEnded) return false;
			if (A=='+')
			{
				const int Slot=B-'a';
				if (Slot<0||Slot>=Tiles||M.Now.Market[Slot]<0||!M.Now.MayDraw()) return false;
				M.Draw(Slot);
			}
			else if (A=='-') {if (!M.Now.MustPass()) return false;M.Pass();}
			else
			{
				const FPut P={int8_t(A>='a'?A-'a'+26:A-'A'),int8_t(B-'0')};
				FPut Can1[Tiles*Arms];
				const int Many=M.Now.Legal(Can1);
				bool bGood=false;
				for (int J=0;J<Many;++J) if (Can1[J].Tile==P.Tile&&Can1[J].Arm==P.Arm) bGood=true;
				if (!bGood) return false;
				M.Put(P);
			}
		}
	}
	*this=M;
	return true;
}

// ---- where they lie
namespace
{
	struct FBox1 {double U0,V0,U1,V1;};
	struct FTip {double U,V;int DU,DV;double Half;int Of;}; // the middle of the open edge, the way out, half as wide as the edge; which tile it belongs to
	struct FTry {FPlace P;FBox1 B;FTip T;};
	bool Touch(const FBox1& A,const FBox1& B,double By) {return A.U0<B.U1+By&&B.U0<A.U1+By&&A.V0<B.V1+By&&B.V0<A.V1+By;}
	struct FFloor
	{
		FArea In;
		std::vector<FBox1> All;
		bool Free(const FBox1& B,int Of) const
		{
			if (B.U0<In.U0||B.U1>In.U1||B.V0<In.V0||B.V1>In.V1) return false;
			for (size_t I=0;I<All.size();++I) if (Touch(B,All[I],int(I)==Of?-.02:.45)) return false;
			return true;
		}
		// Way 0: straight on; 1 and -1: round a corner to the left or right of the way out.
		static FTry Lay(const FTip& T,bool bTwin,int Way)
		{
			FTry O;
			const double L=Long1/2,W=Wide1/2;
			if (!Way)
			{
				const double On=(bTwin?W:L)+Gap;
				O.P.U=T.U+T.DU*On;O.P.V=T.V+T.DV*On;
				O.P.DU=bTwin?-T.DV:T.DU;O.P.DV=bTwin?T.DU:T.DV;
				O.T={O.P.U+T.DU*(bTwin?W:L),O.P.V+T.DV*(bTwin?W:L),T.DU,T.DV,bTwin?L:W,0};
			}
			else
			{
				const int EU=-T.DV*Way,EV=T.DU*Way;
				if (bTwin) // it lies along the old way, beside the outer half of the last one
				{
					const double Back=-W,Off=T.Half+W+Gap;
					O.P.U=T.U+T.DU*Back+EU*Off;O.P.V=T.V+T.DV*Back+EV*Off;O.P.DU=T.DU;O.P.DV=T.DV;
					O.T={O.P.U+EU*W,O.P.V+EV*W,EU,EV,L,0};
				}
				else // its inner half lies at the edge, the rest goes round the corner
				{
					const double On=W+Gap;
					O.P.U=T.U+T.DU*On+EU*W;O.P.V=T.V+T.DV*On+EV*W;O.P.DU=EU;O.P.DV=EV;
					O.T={O.P.U+EU*L,O.P.V+EV*L,EU,EV,W,0};
				}
			}
			const bool bAlongU=O.P.DU!=0;
			const double HU=bAlongU?L:W,HV=bAlongU?W:L;
			O.B={O.P.U-HU,O.P.V-HV,O.P.U+HU,O.P.V+HV};
			return O;
		}
		int Room(const FTip& T,int Deep) // how many more would find a place after this one
		{
			if (!Deep) return 0;
			bool bTwin=false; // a double needs more room across: there must be some for one at every step
			for (const int Way:{0,1,-1}) if (!bTwin&&Free(Lay(T,true,Way).B,T.Of)) bTwin=true;
			if (!bTwin) return 0;
			int Best=0;
			for (const int Way:{0,1,-1})
			{
				FTry O=Lay(T,false,Way);
				if (!Free(O.B,T.Of)) continue;
				O.T.Of=int(All.size());
				All.push_back(O.B);
				Best=std::max(Best,1+Room(O.T,Deep-1));
				All.pop_back();
				if (Best==Deep) break;
			}
			return Best;
		}
	};
	// Turns: which way the chain bends where it must. 0 the usual way; the others are tried only where that leads into a corner.
	bool LayAll(const FRound& R,const FArea& In,int Turns,std::vector<FPlace>& Out)
	{
		Out.clear();
		if (!R.NLaid) return true;
		FFloor F{In,{}};
		FDie D(uint64_t(Turns)+1);
		FTip Tip[Arms]={};
		const double L=Long1/2,W=Wide1/2;
		const double MU=(In.U0+In.U1)/2+(Turns>7?D.Of(41)-20:0),MV=(In.V0+In.V1)/2+(Turns>7?D.Of(17)-8:0);
		{
			const int T=R.Laid[0].Tile;
			const bool bTwin=Twin(T);
			FPlace P;P.Tile=T;P.U=MU;P.V=MV;P.DU=bTwin?0:1;P.DV=bTwin?1:0;
			Out.push_back(P);
			const double HU=bTwin?W:L,HV=bTwin?L:W;
			F.All.push_back({MU-HU,MV-HV,MU+HU,MV+HV});
			Tip[0]={MU-HU,MV,-1,0,HV,0};Tip[1]={MU+HU,MV,1,0,HV,0};
		}
		int Made=R.NLaid; // with this tile there was a phone
		if (R.Phone1>=0) for (int I=1,Side[2]={0,0};I<R.NLaid;++I)
		{
			const int A=R.Laid[I].Arm;
			if (R.Phone1?I>R.Phone1&&A==R.Laid[R.Phone1].Arm:A<2&&++Side[A]&&Side[1-A]) {Made=I;break;}
		}
		for (int I=1;I<R.NLaid;++I)
		{
			const FLaid& One=R.Laid[I];
			if (One.Arm>1&&Tip[2].Half==0) // the two ends of the double
			{
				const FPlace& P=Out[size_t(R.Phone1)];
				const int S=P.DV?P.DV:P.DU; // 2 is away from the player, or to the right where the arm had turned
				Tip[2]={P.U+P.DU*S*L,P.V+P.DV*S*L,P.DU*S,P.DV*S,W,R.Phone1};
				Tip[3]={P.U-P.DU*S*L,P.V-P.DV*S*L,-P.DU*S,-P.DV*S,W,R.Phone1};
			}
			FTip& T=Tip[One.Arm];
			const bool bTwin=Twin(One.Tile);
			// The left arm bends away from the player, the right one towards him, the two of the phone the same way round: each has a quarter of the table.
			const int First=Turns>7?(D.Of(2)?1:-1):(Turns&1)?1:(Turns&2)&&One.Arm==1?1:-1,Deep=Turns&4?7:4;
			FTry Best;int Most=-1;
			// Until there is a phone the chain keeps off the edges: wherever that comes to lie, it needs room on three sides more.
			const bool bYet=R.Kind==Phone&&I<=Made;
			for (int Near=bYet?1:0;Near>=0&&Most<Deep;--Near)
			{
				F.In=In;
				if (Near) {F.In.U0+=14;F.In.U1-=14;F.In.V0+=6;F.In.V1-=6;}
				for (const int Way:{0,First,-First})
				{
					FTry O=FFloor::Lay(T,bTwin,Way);
					if (!F.Free(O.B,T.Of)) continue;
					O.T.Of=int(F.All.size());
					F.All.push_back(O.B);
					const int Can1=F.Room(O.T,Deep);
					F.All.pop_back();
					if (Can1>Most) {Most=Can1;Best=O;}
					if (Can1==Deep) break;
				}
			}
			if (Most<0) return false;
			Best.P.Tile=One.Tile;
			Best.P.bLowFirst=bTwin||High(One.Tile)==One.Outer;
			Out.push_back(Best.P);F.All.push_back(Best.B);
			T=Best.T;
		}
		return true;
	}
}
bool Layout(const FRound& R,const FArea& In,std::vector<FPlace>& Out)
{
	for (int Turns=0;Turns<400;++Turns) if (LayAll(R,In,Turns,Out)) return true; // the first way nearly always; where it fails the tiles move over, as people do it
	const FArea More={In.U0-60,In.U1+60,In.V0-60,In.V1+60};
	LayAll(R,More,0,Out);
	return false;
}

// ---- the head
namespace
{
	// What one would lay without much thought: points at once, then heavy ones and doubles, and numbers of which more is left in the hand.
	double Likes(const FRound& R,FPut P)
	{
		const int T=P.Tile;
		const uint32_t Rest=R.Held[R.Turn]&~(1u<<T);
		double V=Pips(T)*(R.Kind==Hundred?.55:.22)+(Twin(T)?1.6:0);
		if (!Rest) V+=60;
		FRound After=R;
		After.Put(P);
		uint32_t Good=0;
		for (int A=0;A<Arms;++A) if (After.Tip[A]>=0) Good|=Its().With[After.Tip[A]];
		V+=1.3*std::min(4,Count(Rest&Good));
		for (int A=0;A<Arms;++A) if (After.Tip[A]>=0)
			for (int I=R.Next(R.Turn);I!=R.Turn;I=R.Next(I)) if (R.Lacks[I]>>After.Tip[A]&1) V+=(I^R.Turn)&1?1.5:-1.2; // hard for them, and not for the one opposite
		if (R.Kind==Phone) {const int S=After.Sum();if (S%5==0) V+=S==Straight?1000:S*1.1;}
		return V;
	}
	FPut Quick(const FRound& R,FDie& D,double Fog)
	{
		FPut All[Tiles*Arms];
		const int N=R.Legal(All);
		FPut Best;double Most=-1e9;
		for (int I=0;I<N;++I) {const double V=Likes(R,All[I])+D.Unit()*Fog;if (V>Most) {Most=V;Best=All[I];}}
		return Best;
	}
	int AnySlot(const FRound& R,FDie& D)
	{
		int K=D.Of(R.Left);
		for (int I=0;I<Tiles;++I) if (R.Market[I]>=0&&!K--) return I;
		return -1;
	}
	// The others' tiles and the market are dealt anew, so that they agree with what has been seen.
	void Guess(FRound& R,int Me,FDie& D)
	{
		uint32_t Seen=R.Held[Me];
		for (int I=0;I<R.NLaid;++I) Seen|=1u<<R.Laid[I].Tile;
		int All[Tiles],N=0;
		for (int T=0;T<Tiles;++T) if (!(Seen>>T&1u)) All[N++]=T;
		for (int I=N-1;I>0;--I) std::swap(All[I],All[D.Of(I+1)]);
		int Order[Seats4],Many=0; // whoever is known to lack the most is dealt to first
		for (int Who=R.Next(Me);Who!=Me;Who=R.Next(Who)) Order[Many++]=Who;
		std::stable_sort(Order,Order+Many,[&](int A,int B){return Count(R.Lacks[A])>Count(R.Lacks[B]);});
		for (int K=0;K<Many;++K)
		{
			const int Who=Order[K],His=Count(R.Held[Who]);
			uint32_t Not=0,Hand=0;
			for (int V=0;V<7;++V) if (R.Lacks[Who]>>V&1) Not|=Its().With[V];
			int Got=0;
			for (int Pass1=0;Pass1<2;++Pass1) for (int I=0;I<N&&Got<His;++I)
				if (All[I]>=0&&(Pass1||!(Not>>All[I]&1u))) {Hand|=1u<<All[I];All[I]=-1;++Got;}
			R.Held[Who]=Hand;
		}
		int Next=0;
		for (int8_t& T:R.Market) if (T>=0) {while (Next<N&&All[Next]<0) ++Next;if (Next<N) T=int8_t(All[Next++]);}
	}
	// Plays the hand out; what it brings to the side Me, in points, the match in mind.
	double PlayOut(FMatch& M,int Me,FDie& D)
	{
		const int Was=M.Score[Me]-M.Score[1-Me];
		for (int I=0;I<120&&!M.bEnded;++I)
		{
			FRound& R=M.Now;
			if (R.Can(R.Turn)) {const FPut P=Quick(R,D,3.);M.Deeds.clear();M.Put(P);}
			else if (R.Left>R.Stays()) {M.Deeds.clear();M.Draw(AnySlot(R,D));}
			else M.Pass();
		}
		double V=M.Score[Me]-M.Score[1-Me]-Was;
		if (M.Kind==Hundred&&M.End.Winner>=0&&!M.End.Gain) V+=M.End.Winner==Me?3:-3; // nothing written, but he opens the next hand
		if (M.Winner>=0) V+=(M.Winner==Me?1:-1)*(M.Kind==Phone?90:40);
		return V;
	}
}
FPut Think(const FMatch& M,int Level,uint64_t Seed,const std::atomic<bool>* Stop)
{
	FDie D(Seed);
	const FRound& R=M.Now;
	FPut All[Tiles*Arms];
	const int N=R.Legal(All),Me=R.Turn&1;
	if (!N) return FPut();
	if (N==1) return All[0];
	if (Level<=0) return D.Of(100)<30?All[D.Of(N)]:Quick(R,D,9.);
	if (Level==1) return Quick(R,D,.5);
	const int Rounds=N*400>6000?6000/N:400;
	std::vector<double> Sum(size_t(N),0.);
	FMatch Bare=M;
	Bare.Notes.assign(1,FMatch::FNote());Bare.Deeds.clear();
	for (int I=0;I<Rounds;++I)
	{
		if (Stop&&*Stop) return FPut();
		FMatch Dealt=Bare;
		Guess(Dealt.Now,R.Turn,D);
		const uint64_t Same=D.Next(); // each move is tried on the same deal with the same luck
		for (int J=0;J<N;++J)
		{
			FMatch Try=Dealt;
			FDie E(Same);
			const int Got=Try.Put(All[J]);
			const double V=Try.bEnded?double(Try.Score[Me]-Try.Score[1-Me]-(Dealt.Score[Me]-Dealt.Score[1-Me]))+(Try.Winner>=0?(Try.Winner==Me?1:-1)*(M.Kind==Phone?90:40):0):Got+PlayOut(Try,Me,E);
			Sum[size_t(J)]+=V;
		}
	}
	int Best=0;
	for (int J=1;J<N;++J) if (Sum[size_t(J)]>Sum[size_t(Best)]) Best=J;
	return All[Best];
}
}

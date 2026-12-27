// See DominoNet.h.
#include "DominoNet.h"

namespace WWDomino
{
using namespace WWParty;
// ---- over the line
std::vector<uint8_t> FAct::Pack() const {return FOut(ESays::Act).U8(What).U8(Tile).U8(Arm).U32(Serial).B;}
bool FAct::Unpack(const uint8_t* From,size_t Size)
{
	FIn I(From,Size);
	FAct A;
	A.What=I.Up(3);A.Tile=I.S8();A.Arm=I.Up(Arms);A.Serial=I.U32();
	if (I.What()!=ESays::Act||!I.Good()||(A.What!=Next&&(A.Tile<0||A.Tile>=Tiles))) return false;
	*this=A;
	return true;
}
std::vector<uint8_t> FSeen::Pack() const
{
	FOut O(ESays::Table);
	O.U8(R.Seats).U8(Me).U8(R.Kind).U8(Level).U8(R.Turn).U8(R.Must).U32(Serial).U8(int(Did)).U8(DidBy).U8(Got);
	O.U16(Score[0]).U16(Score[1]).U16(Carry).U16(Hands).U8(Winner).U8((bEnded?1:0)|(bStraight?2:0));
	uint32_t Lies=0;
	for (int I=0;I<Tiles;++I) if (R.Market[I]>=0) Lies|=1u<<I;
	O.U32(R.Held[Me]).U32(Lies).U8(R.NLaid);
	for (int I=0;I<R.NLaid;++I) O.U8(R.Laid[I].Tile).U8(I?R.Laid[I].Arm:0).U8(R.Laid[I].By);
	for (int I=0;I<R.Seats;++I) O.U8(Many[I]).U8(int(Seat[I].Is)).U8(Seat[I].bReady).U8(Seat[I].Coat).Text(Seat[I].Name);
	if (bEnded)
	{
		for (int I=0;I<R.Seats;++I) O.U32(Open[I]);
		O.U8(End.Winner).U8(End.Seat).U16(End.Gain).U16(End.Pips1[0]).U16(End.Pips1[1]).U8((End.bFish?1:0)|(End.bTooFew?2:0)|(End.bNoMore?4:0));
	}
	const size_t First=Notes.size()>14?Notes.size()-14:0;
	O.U8(int(Notes.size()-First));
	for (size_t I=First;I<Notes.size();++I) O.U16(Notes[I].Gain[0]).U16(Notes[I].Gain[1]);
	return O.B;
}
bool FSeen::Unpack(const uint8_t* From,size_t Size)
{
	FIn I(From,Size);
	FSeen S;
	FRound& Q=S.R;
	auto Not=[&](bool bWrong){if (bWrong) I.bBad=true;};
	auto Points=[&]{const int V=I.U16();Not(V>2000);return V;};
	auto Side=[&]{const int V=I.S8();Not(V<-1||V>1);return V;};
	Q.Seats=I.U8();Not(Q.Seats!=2&&Q.Seats!=Seats4);
	if (I.bBad||I.What()!=ESays::Table) return false;
	S.Me=I.Up(Q.Seats);Q.Kind=I.Up(2);S.Level=I.Up(3);
	const int Turn=I.Up(Q.Seats),Must=I.S8();Not(Must<-1||Must>=Tiles);
	S.Serial=I.U32();S.Did=EDid(I.Up(5));S.DidBy=I.Up(Q.Seats);S.Got=I.U8();
	S.Score[0]=Points();S.Score[1]=Points();S.Carry=Points();S.Hands=I.U16();S.Winner=Side();
	const int Bits=I.Up(4);
	S.bEnded=(Bits&1)!=0;S.bStraight=(Bits&2)!=0;
	const uint32_t Hand=I.U32(),Lies=I.U32();
	Not(Hand>>Tiles||Lies>>Tiles||(S.Winner>=0&&!S.bEnded));
	// The chain is laid anew, tile by tile, as the rules have it: one that could not have been laid spoils it all.
	uint32_t Seen=Hand;
	const int Laid=I.Up(Tiles+1);
	for (int K=0;K<Laid&&!I.bBad;++K)
	{
		const FPut P={int8_t(I.Up(Tiles)),int8_t(I.Up(Arms))};
		Q.Turn=I.Up(Q.Seats);
		Not((Seen>>P.Tile&1u)||(K&&!Q.Fits(P.Tile,P.Arm)));
		if (I.bBad) return false;
		Seen|=1u<<P.Tile;
		Q.Put(P);
	}
	for (int K=0;K<Tiles;++K) {Q.Market[K]=(Lies>>K&1u)?0:-1;Q.Left=int8_t(Q.Left+int(Lies>>K&1u));}
	int All=Laid+Q.Left;
	for (int K=0;K<Q.Seats;++K)
	{
		S.Many[K]=I.Up(Tiles+1);All+=S.Many[K];
		auto& Its=S.Seat[K];
		Its.Is=ESeat(I.Up(3));Its.bReady=I.Up(2)!=0;Its.Coat=I.U8();Its.Name=I.Text();
	}
	Not(All!=Tiles||S.Many[S.Me]!=Count(Hand));
	Q.Held[S.Me]=Hand;Q.Turn=Turn;Q.Must=Must;
	if (S.bEnded)
	{
		uint32_t Had=Seen&~Hand;
		for (int K=0;K<Q.Seats;++K) {S.Open[K]=I.U32();Not(S.Open[K]>>Tiles||(S.Open[K]&Had)||Count(S.Open[K])!=S.Many[K]);Had|=S.Open[K];}
		S.End.Winner=Side();S.End.Seat=I.S8();Not(S.End.Seat<-1||S.End.Seat>=Q.Seats);
		S.End.Gain=Points();S.End.Pips1[0]=Points();S.End.Pips1[1]=Points();
		const int How=I.Up(8);
		S.End.bFish=(How&1)!=0;S.End.bTooFew=(How&2)!=0;S.End.bNoMore=(How&4)!=0;
	}
	const int Rows=I.Up(15);
	for (int K=0;K<Rows;++K) {FMatch::FNote N;N.Gain[0]=Points();N.Gain[1]=Points();S.Notes.push_back(N);}
	if (!I.Good()) return false;
	*this=S;
	return true;
}

// ---- the one who keeps the match
void FHost::Happened(EDid What,int Who,int Points)
{
	++Serial;bNews=true;Did=What;DidBy=Who;Got=Points;
	if (M.bEnded) for (auto& S:Seat) S.bReady=false;
}
void FHost::Begin(int Kind,int Seats,int Level1)
{
	Luck=Luck*6364136223846793005ull+1442695040888963407ull;
	Level=Level1;bOn=true;
	M.Begin(Kind,Luck,Seats);
	for (int I=Seats;I<Seats4;++I) if (Seat[I].Is==ESeat::Human&&Seat[1].Is!=ESeat::Human) Seat[1]=Seat[I]; // two seats are left of four: he moves up
	for (int I=Seats;I<Seats4;++I) Seat[I]=FSeat();
	for (auto& S:Seat) S.bReady=false;
	Happened(EDid::Dealt,M.Now.Turn,0);
}
int FHost::Of(int Peer) const {for (int I=0;I<Seats4;++I) if (Seat[I].Is==ESeat::Human&&Seat[I].Peer==Peer) return I;return -1;}
int FHost::Humans() const {int N=0;for (const auto& S:Seat) N+=S.Is==ESeat::Human;return N;}
int FHost::Sit(int Peer,const std::string& Key,const std::string& Name,int Coat,int Where)
{
	const int Seats=bOn?M.Seats:Seats4;
	int At=Of(Peer);
	if (At>=0) return At;
	for (int I=0;I<Seats&&At<0;++I) if (Seat[I].Is==ESeat::Away&&Seat[I].Key==Key) At=I;
	if (At<0&&Where>=0&&Where<Seats&&Seat[Where].Is==ESeat::Robot) At=Where;
	const int Order[]={0,Seats==2?1:2,1,3}; // the second one to come sits opposite the first: they play together
	for (int I=0;I<Seats&&At<0;++I) if (Seat[Order[I]].Is==ESeat::Robot) At=Order[I];
	if (At<0) return -1;
	Seat[At]={ESeat::Human,Peer,Key,Name,Coat,false};
	bNews=true;
	return At;
}
void FHost::Rise(int Peer)
{
	const int At=Of(Peer);
	if (At<0) return;
	Seat[At].Is=ESeat::Away;Seat[At].Peer=-1;Seat[At].bReady=false;
	bNews=true;
}
bool FHost::Act(int Peer,const FAct& A)
{
	const int Who=Of(Peer);
	if (!bOn||Who<0||Who>=M.Seats) return false;
	if (A.What==FAct::Next)
	{
		if (!M.bEnded||Seat[Who].bReady) return false;
		Seat[Who].bReady=true;bNews=true;
		for (const auto& S:Seat) if (S.Is==ESeat::Human&&!S.bReady) return true;
		NextHand();
		return true;
	}
	if (A.Serial!=Serial||M.bEnded||M.Now.Turn!=Who) return false;
	if (A.What==FAct::Draws)
	{
		if (A.Tile<0||A.Tile>=Tiles||M.Now.Market[A.Tile]<0||!M.Now.MayDraw()) return false;
		Draw(A.Tile);
		return true;
	}
	FPut All[Tiles*Arms];
	const int N=M.Now.Legal(All);
	for (int I=0;I<N;++I) if (All[I].Tile==A.Tile&&All[I].Arm==A.Arm) {Lay(All[I]);return true;}
	return false;
}
void FHost::Pass()
{
	const int Who=M.Now.Turn;
	if (!Passes()) return;
	M.Pass();Happened(EDid::Passed,Who,0);
}
void FHost::Lay(FPut P)
{
	const int Who=M.Now.Turn;
	const int Points=M.Put(P);
	Happened(EDid::Put,Who,Points);
}
void FHost::Draw(int Slot)
{
	const int Who=M.Now.Turn;
	M.Draw(Slot);Happened(EDid::Drew,Who,0);
}
void FHost::NextHand()
{
	if (!bOn||!M.bEnded) return;
	if (M.Winner>=0) {Begin(M.Kind,M.Seats,Level);return;}
	M.NextHand();
	for (auto& S:Seat) S.bReady=false;
	Happened(EDid::Dealt,M.Now.Turn,0);
}
FSeen FHost::See(int Who) const
{
	FSeen S;
	const FRound& Q=M.Now;
	S.Me=Who;S.R=Q;
	for (int I=0;I<Seats4;++I)
	{
		S.Many[I]=I<Q.Seats?Count(Q.Held[I]):0;
		if (I!=Who) S.R.Held[I]=0;
		S.R.Lacks[I]=0;
		if (M.bEnded) S.Open[I]=I<Q.Seats?Q.Held[I]:0;
		S.Seat[I].Is=Seat[I].Is;S.Seat[I].Name=Seat[I].Name;S.Seat[I].Coat=Seat[I].Coat;S.Seat[I].bReady=Seat[I].bReady;
	}
	for (int8_t& T:S.R.Market) if (T>=0) T=0;
	if (Q.Turn!=Who) S.R.Must=-1; // that one of the others has just this tile is theirs to know
	S.Level=Level;S.Score[0]=M.Score[0];S.Score[1]=M.Score[1];S.Carry=M.Carry;S.Hands=M.Hands;S.Winner=M.Winner;
	S.bEnded=M.bEnded;S.bStraight=M.bStraight;S.End=M.End;S.Notes=M.Notes;
	if (S.Notes.size()>14) S.Notes.erase(S.Notes.begin(),S.Notes.end()-14);
	S.Serial=Serial;S.Did=Did;S.DidBy=DidBy;S.Got=Got;
	return S;
}
}

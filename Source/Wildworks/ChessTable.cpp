// See ChessTable.h.
#include "ChessTable.h"
#include <sstream>

namespace WWArm
{
using namespace WWChess;

double FTable::Grip(int Kind) {static const double At[6]={4.3,4.7,6.1,5.,7.5,7.8};return At[std::clamp(Kind,0,5)];}
double FTable::Tall(int Kind) {static const double At[6]={5.4,6.9,8.2,6.,9.2,10.};return At[std::clamp(Kind,0,5)];}
// How far a finger stands out when it lies against the piece: its hinge is 2.1 from the middle, its pad .65 from there when it hangs straight, 7.1 below.
static double Closed(int Kind) {static const double Half[6]={.94,.72,.93,1.30,.98,1.02};return std::asin((Half[std::clamp(Kind,0,5)]-.65)/7.1);}
static constexpr double Wide=.30;

int FTable::ManOn(int Sq) const {for (size_t I=0;I<Men.size();++I) if (Men[I].Square==Sq) return int(I);return -1;}
int FTable::Slots(bool bByRobot) const {int N=0;for (const FMan& M:Men) if (M.Square<0&&RobotTook(M)==bByRobot) ++N;return N;}
void FTable::Place()
{
	for (FMan& M:Men) {M.At=Home(M);M.Lies=0;}
	Glides.clear();Holds=Falls=-1;Until=0;
	for (int H=0;H<2;++H) {Next[H].clear();Now[H]=FNow();Wrist[H]=Rest(H);Open[H]=.12;}
}
void FTable::Begin(bool bPlayerBlack)
{
	bBlack=bPlayerBlack;
	Game.Begin();Moves.clear();Men.clear();Heard.clear();
	for (int Sq=0;Sq<64;++Sq) if (Game.Now.Side(Sq)>=0) {FMan M;M.Kind=Game.Now.Piece(Sq);M.Side=Game.Now.Side(Sq);M.Square=Sq;Men.push_back(M);}
	Place();
}
bool FTable::Resume(bool bPlayerBlack,const std::string& Played1)
{
	Begin(bPlayerBlack);
	std::istringstream In(Played1);
	std::string Word;
	while (In>>Word)
	{
		const FMove M=Game.Now.Find(Word);
		if (M.None()) {Begin(bPlayerBlack);return false;}
		Move(M);Finish();
	}
	Heard.clear();
	return true;
}
std::string FTable::Played() const
{
	std::string Out;
	for (FMove M:Moves) {if (!Out.empty()) Out+=' ';Out+=FBoard::Name(M);}
	return Out;
}
void FTable::Back()
{
	if (Moves.empty()) return;
	const size_t N=Mine()&&Moves.size()>1?2:1;
	std::string Less;
	for (size_t I=0;I+N<Moves.size();++I) {if (I) Less+=' ';Less+=FBoard::Name(Moves[I]);}
	Resume(bBlack,Less);
}
// The right hand takes one piece from its place to another. Hand1: where the wrist is before, and after.
void FTable::Fetch(int Man,const V3& From,const V3& To,V3& Hand1,int Turns)
{
	const int K=Men[Man].Kind;
	const V3 Up{0,0,Pad+Grip(K)};
	Next[1].push_back({From+Up,Lasts(Hand1,From+Up),Wide,0,Man,-1});
	Next[1].push_back({From+Up,.24,Closed(K),1,Man,-1});
	Next[1].push_back({To+Up,Lasts(From,To),Closed(K),0,Man,-1});
	Next[1].push_back({To+Up,.20,Wide,2,Man,Turns});
	Hand1=To+Up;
}
void FTable::Move(FMove M)
{
	Finish();
	const FBoard& B=Game.Now;
	const bool bRobot=!Mine();
	const int A=M.From(),To=M.To(),Us=B.Turn;
	const int Gone=ManOn(M.Kind()==Passing?To+(Us?8:-8):To),Mover=ManOn(A);
	const int Turns=M.Becomes()==Nothing?-1:M.Becomes();
	int Rook1=-1,RookTo=-1;
	if (M.Kind()==Castle) {Rook1=ManOn(To>A?A+3:A-4);RookTo=To>A?A+1:A-1;}
	V3 Hand1=Wrist[1];
	if (Gone>=0)
	{
		FMan& G=Men[Gone];
		const V3 From=G.At;
		G.Slot=Slots(RobotTook(G));G.Square=-1;
		if (bRobot) Fetch(Gone,From,Home(G),Hand1,-1);
		else Glides.push_back({Gone,From,Home(G),0,.75,-1,.30,ESaid::Take});
	}
	Men[Mover].Square=To;
	if (bRobot) Fetch(Mover,Men[Mover].At,Home(Men[Mover]),Hand1,Turns);
	else Glides.push_back({Mover,Men[Mover].At,Home(Men[Mover]),0,.55,Turns,0,ESaid::Put});
	if (Rook1>=0)
	{
		Men[Rook1].Square=RookTo;
		if (bRobot) Fetch(Rook1,Men[Rook1].At,Home(Men[Rook1]),Hand1,-1);
		else Glides.push_back({Rook1,Men[Rook1].At,Home(Men[Rook1]),0,.55,-1,.5,ESaid::Put});
	}
	Game.Do(M);Moves.push_back(M);
	if (!bRobot) return;
	// The other hand strikes the clock while the right one goes back to the table's edge.
	Next[1].push_back({Rest(1),Lasts(Hand1,Rest(1)),.12,0,-1,-1});
	const V3 Over1=Button()+V3{0,0,Tip+5},On=Button()+V3{0,0,Tip-.6};
	double All=0;
	for (const FStep& S1:Next[1]) All+=S1.For;
	Until=std::max(0.,All-Lasts(Hand1,Rest(1))-.45);
	Next[0].push_back({Over1,.70,0,0,-1,-1});
	Next[0].push_back({On,.13,0,3,-1,-1});
	Next[0].push_back({Over1,.20,0,0,-1,-1});
	Next[0].push_back({Rest(0),.80,.12,0,-1,-1});
}
void FTable::LayDown(int Side) {for (size_t I=0;I<Men.size();++I) if (Men[I].Kind==King&&Men[I].Side==Side) Falls=int(I);}
void FTable::Tick(double Dt)
{
	Until=std::max(0.,Until-Dt);
	for (int H=0;H<2;++H)
	{
		double Left=Dt;
		while (Left>0)
		{
			FNow& N=Now[H];
			if (!N.bOn)
			{
				if (Next[H].empty()||(!H&&Until>0)) break;
				N.Step=Next[H].front();Next[H].pop_front();
				N.From=Wrist[H];N.Was=Open[H];N.At=0;N.bOn=true;
				if (H) Gaze=N.Step.To-V3{0,0,Pad};
			}
			const double Go=std::min(Left,N.Step.For-N.At);
			N.At+=Go;Left-=Go;
			const double T=N.Step.For>0?N.At/N.Step.For:1;
			if (H) Wrist[H]=Carry(N.From,N.Step.To,T,Top+Pad+Over);
			else Wrist[H]=Mix(N.From,N.Step.To,Ease(T))+V3{0,0,(N.From-N.Step.To).Long()>12?6*4*Ease(T)*(1-Ease(T)):0.};
			Open[H]=N.Was+(N.Step.Open-N.Was)*Ease(T*(N.Step.Does||N.Step.For<.5?1.:1.6));
			if (Holds>=0&&H) Men[Holds].At=Wrist[1]-V3{0,0,Pad+Grip(Men[Holds].Kind)};
			if (N.At<N.Step.For-1e-9) break;
			N.bOn=false;Wrist[H]=N.Step.To;Open[H]=N.Step.Open;
			if (N.Step.Does==1) {Holds=N.Step.Man;Heard.push_back({ESaid::Lift,Men[Holds].At});}
			else if (N.Step.Does==2)
			{
				FMan& M=Men[N.Step.Man];
				Holds=-1;M.At=Home(M);
				if (N.Step.Turns>=0) M.Kind=N.Step.Turns;
				Heard.push_back({M.Square<0?ESaid::Take:ESaid::Put,M.At});
			}
			else if (N.Step.Does==3) Heard.push_back({ESaid::Clock,Button()});
		}
	}
	for (size_t I=0;I<Glides.size();)
	{
		FGlide& G=Glides[I];
		const double Go=std::max(0.,Dt-G.Wait);
		G.Wait=std::max(0.,G.Wait-Dt);
		G.At+=Go;
		const double T=std::clamp(G.At/G.For,0.,1.),E=Ease(T);
		FMan& M=Men[G.Man];
		// A knight, a castling rook and what is taken go over the heads of the others; the rest is only just off the wood.
		const bool bOver=M.Kind==Knight||M.Kind==Rook||G.Ends==ESaid::Take;
		M.At=Mix(G.From,G.To,E);
		if (T<1) M.At.Z+=(bOver?13.:2.2)*std::min(1.,4*E*(1-E)*1.4);
		if (T<1) {++I;continue;}
		M.At=G.To;
		if (G.Turns>=0) M.Kind=G.Turns;
		Heard.push_back({G.Ends,M.At});
		Glides.erase(Glides.begin()+int(I));
	}
	if (Falls>=0)
	{
		double& L=Men[Falls].Lies;
		const bool bStood=L<1;
		L=std::min(1.,L+Dt*(.4+3.2*L));
		if (bStood&&L>=1) Heard.push_back({ESaid::Fall,Men[Falls].At});
	}
}
void FTable::Finish()
{
	const size_t Said=Heard.size();
	for (int I=0;Busy()&&I<400;++I) Tick(.25);
	Heard.resize(std::min(Heard.size(),Said));
	Until=0;
}
}

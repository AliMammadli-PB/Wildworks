// See DominoTable.h.
#include "DominoTable.h"
#include <algorithm>
#include <cmath>

namespace WWDomino
{
namespace
{
	double Near1(double A,double B) {return B+std::remainder(A-B,360.);} // the same way as A, by the shorter turn from B
	bool Same(const FPose1& A,const FPose1& B) {return (A.At-B.At).Long()<.01&&std::fabs(std::remainder(A.Yaw-B.Yaw,360.))<.1&&std::fabs(A.Pitch-B.Pitch)<.1;}
	FPose1 Between(const FPose1& A,const FPose1& B,double T) {return {WWArm::Mix(A.At,B.At,T),A.Yaw+(Near1(B.Yaw,A.Yaw)-A.Yaw)*T,A.Pitch+(B.Pitch-A.Pitch)*T};}
	double Askew(int T,int By) {return ((T*By)%13-6)/6.;} // no two are set down alike
	constexpr double Wide2=.30,Shut=.0845;                // the fingers: open, and on a tile's two long edges
	constexpr double Drop=1.05;                           // so far over the wood it is let go: the finger ends stay above its neighbours
	V3 Hold(const FPose1& P,double Over=0) {return {P.At.X,P.At.Y,std::max(P.At.Z,Desk+Over+Thick/2)+Finger+WWArm::Pad};}
}
FPose1 FBoard1::Market(int Slot) {return {{(Slot%7-3)*4.1+.12*Askew(Slot,5),-50.6+(Slot/7)*5.7+.15*Askew(Slot,7),Desk+Thick/2},90+2.2*Askew(Slot,11),180};}
FPose1 FBoard1::Lies(const FPlace& P)
{
	const int S=P.bLowFirst?1:-1; // the model's lower number is at its -X end
	return {{P.V,P.U,Desk+Thick/2},std::atan2(double(P.DU*S),double(P.DV*S))*57.29577951308232,0};
}
FPose1 FBoard1::Home(int T) const
{
	for (int I=0;I<M.Now.NLaid&&I<int(Places.size());++I) if (M.Now.Laid[I].Tile==T) return Lies(Places[size_t(I)]);
	for (int I=0;I<Tiles;++I) if (M.Now.Market[I]==T) return Market(I);
	for (int Who=0;Who<2;++Who)
	{
		const auto It=std::find(Rack[Who].begin(),Rack[Who].end(),T);
		if (It==Rack[Who].end()) continue;
		const double N=double(Rack[Who].size()),Step1=std::min(Who?4.4:3.3,(Who?57.:66.)/N),Y=(double(It-Rack[Who].begin())-(N-1)/2)*Step1;
		if (M.bEnded) return {{Who?33.:-33.,Y,Desk+Thick/2+(Step1<2.6?double((It-Rack[Who].begin())%2)*Thick:0.)},0,0}; // laid open
		return Who?FPose1{{33,Y,Desk+Long1/2},180,90}:FPose1{{-33,Y,Desk+Long1/2},0,90};
	}
	return Stones[T];
}
void FBoard1::Racks()
{
	for (int Who=0;Who<2;++Who)
	{
		auto& R=Rack[Who];
		R.erase(std::remove_if(R.begin(),R.end(),[&](int T){return !(M.Now.Held[Who]>>T&1u);}),R.end());
		for (int T=0;T<Tiles;++T) if ((M.Now.Held[Who]>>T&1u)&&std::find(R.begin(),R.end(),T)==R.end()) R.push_back(T);
	}
	if (int(Places.size())!=M.Now.NLaid) Layout(M.Now,FArea(),Places);
}
void FBoard1::Arrange(double For,double Wait)
{
	for (int T=0;T<Tiles;++T)
	{
		if (T==ByHand) continue;
		const FPose1 H=Home(T);
		if (Same(H,Goal[T])) continue;
		Goal[T]=H;
		const bool bStands=H.Pitch==90&&std::fabs(H.At.X)>30&&std::fabs(Stones[T].Pitch-90)<1;
		Ways[T].push_back({H,For,Wait,bStands?0.:3.5,-1});
	}
}
void FBoard1::Tell(int Who,int Points)
{
	Shown[0]=M.Score[0];Shown[1]=M.Score[1];
	if (Points>0) Got={Who,Points,0};
}
// All go to the middle face down, are stirred, and are dealt from there.
void FBoard1::Deal()
{
	Finish();
	Rack[0].clear();Rack[1].clear();Places.clear();Racks();
	Shown[0]=M.Score[0];Shown[1]=M.Score[1];Got=FGot();
	for (int T=0;T<Tiles;++T)
	{
		const auto Spot=[&](int By){const int K=(T*By+By*3)%Tiles;return FPose1{{(K/7-1.5)*6.2+Askew(K,5)*.8,(K%7-3)*6.2+Askew(K,9)*.8+4,Desk+Thick/2},double((K*47*By)%360),180};};
		Ways[T].push_back({Spot(5),.45,.012*T,4.5,T%6?-1:int(EHear::Put)});
		for (const int By:{11,17,23}) Ways[T].push_back({Spot(By),.34,0,0,T%9?-1:int(EHear::Mix)});
		Goal[T]=Home(T);
		int Order=0;
		for (int Who=0;Who<2;++Who) for (size_t I=0;I<Rack[Who].size();++I) if (Rack[Who][I]==T) Order=int(I)*2+Who+1;
		Ways[T].push_back({Goal[T],.42,Order?.10+.075*Order:.05,Order?6.:1.5,Order?int(EHear::Rack):-1});
	}
}
void FBoard1::Begin(int Kind,uint64_t Seed) {M.Begin(Kind,Seed);Deal();}
void FBoard1::NextHand() {M.NextHand();Deal();}
bool FBoard1::Resume(const std::string& From)
{
	FMatch Was;
	if (!Was.Read(From)||Was.Seats!=2) return false; // four play on the flat table only (DominoNet.h)
	Finish();
	M=Was;
	Rack[0].clear();Rack[1].clear();Places.clear();Racks();
	Layout(M.Now,FArea(),Places);
	for (int T=0;T<Tiles;++T) {Ways[T].clear();Since[T]=0;Stones[T]=Goal[T]=Home(T);}
	Shown[0]=M.Score[0];Shown[1]=M.Score[1];Got=FGot();Heard.clear();
	return true;
}
void FBoard1::Put(FPut P)
{
	Finish();
	const int Who=M.Now.Turn,T=P.Tile;
	const int Points=M.Put(P);
	Racks();
	if (!Who)
	{
		Goal[T]=Home(T);
		Ways[T].push_back({Goal[T],.42,0,7,int(EHear::Put)});
		Tell(0,Points);
		Arrange(.35,M.bEnded?.7:.25);
		return;
	}
	Waits=Points;
	Fetch(T,Home(T));
}
void FBoard1::Draw(int Slot)
{
	Finish();
	const int Who=M.Now.Turn,T=M.Draw(Slot);
	Racks();
	if (!Who)
	{
		Goal[T]=Home(T);
		Ways[T].push_back({Goal[T],.42,0,7,int(EHear::Rack)});
		Tell(0,0);
		Arrange(.35,M.bEnded?.7:0);
		return;
	}
	Waits=0;ByHand=T;
	Arrange(.3);
	Fetch(T,Home(T));
}
// The hand on the tile's side of the table takes it by its long edges, turns it on the way and lets it go a hair over the wood.
void FBoard1::Fetch(int T,const FPose1& To)
{
	const FPose1 From=Stones[T];
	const auto Worst=[&](int Right){const V3 S=WWArm::Shoulder(Right),Up{0,0,WWArm::Pad+11};return std::max((From.At+Up-S).Long(),(To.At+Up-S).Long());};
	const int H=Worst(1)<=Worst(0)?1:0; // the hand that has the shorter reach to both ends of the way
	ByHand=T;Goal[T]=To;
	double Turn=From.Yaw+90;
	while (Turn-Turned[H]>90) Turn-=180;
	while (Turn-Turned[H]<-90) Turn+=180;
	const double More=Near1(To.Yaw,From.Yaw)-From.Yaw;
	const double Quick=M.Now.Can(1)||M.bEnded||M.Now.Turn==0?1.:.7; // he goes on drawing: it does not take its time over each
	FPose1 Off=To;Off.At=Hold(To,Drop)-V3{0,0,WWArm::Pad+Finger};
	const V3 A=Hold(From),B=Hold(To,Drop);
	Next[H].push_back({A,WWArm::Lasts(Wrist[H],A)*Quick,Wide2,Turn,0,T,{}});
	Next[H].push_back({A,.20,Shut,Turn,1,T,{}});
	Next[H].push_back({B,WWArm::Lasts(From.At,To.At)*Quick,Shut,Turn+More,0,T,Off});
	Next[H].push_back({B,.14,Wide2,Turn+More,2,T,{}});
	const double Back=std::remainder(Turn+More-(H?45:-45),180.);
	Next[H].push_back({Idle(H),WWArm::Lasts(B,Idle(H))*Quick,.12,Turn+More-Back,0,-1,{}});
}
bool FBoard1::Busy() const
{
	if (Hands()||Held>=0) return true;
	for (const auto& W:Ways) if (!W.empty()) return true;
	return false;
}
void FBoard1::Tick(double Dt)
{
	Got.Age+=Dt;
	for (int H=0;H<2;++H)
	{
		double Left1=Dt;
		while (Left1>0)
		{
			FNow& N=Now[H];
			if (!N.bOn)
			{
				if (Next[H].empty()) break;
				N.Step=Next[H].front();Next[H].pop_front();
				N.From=Wrist[H];N.Was=Open[H];N.WasTurn=Turned[H];N.At=0;N.bOn=true;
				if (Held>=0) N.Held=Stones[Held];
				if (N.Step.Stone>=0) Gaze=N.Step.To-V3{0,0,WWArm::Pad};
			}
			const double Go=std::min(Left1,N.Step.For-N.At);
			N.At+=Go;Left1-=Go;
			const double T=N.Step.For>0?N.At/N.Step.For:1;
			Wrist[H]=WWArm::Carry(N.From,N.Step.To,T,Desk+WWArm::Pad+11);
			Open[H]=N.Was+(N.Step.Open-N.Was)*WWArm::Ease(T);
			const double Round1=WWArm::Ease((T-.12)/.70);
			Turned[H]=N.WasTurn+(N.Step.Turn-N.WasTurn)*Round1;
			const bool bCarries=Held>=0&&N.Step.Stone==Held&&N.Step.Does==0;
			if (bCarries) {Stones[Held]=Between(N.Held,N.Step.As,Round1);Stones[Held].At=Wrist[H]-V3{0,0,WWArm::Pad+Finger};}
			if (N.At<N.Step.For-1e-9) break;
			N.bOn=false;Wrist[H]=N.Step.To;Open[H]=N.Step.Open;Turned[H]=N.Step.Turn;
			if (N.Step.Does==1)
			{
				Held=N.Step.Stone;
				Stones[Held].At=Wrist[H]-V3{0,0,WWArm::Pad+Finger};
				Heard.push_back({EHear::Lift,Stones[Held].At});
			}
			else if (N.Step.Does==2)
			{
				const int S=N.Step.Stone;
				Held=ByHand=-1;
				Ways[S].push_back({Goal[S],.07,0,0,int(Goal[S].Pitch==0?EHear::Put:EHear::Rack)});
				Tell(1,Waits);Waits=0;
				Arrange(.35,M.bEnded?.6:.15);
			}
		}
	}
	for (int T=0;T<Tiles;++T)
	{
		double Left1=Dt;
		while (Left1>0&&!Ways[T].empty()&&T!=Held)
		{
			FWay& W=Ways[T].front();
			if (Since[T]<=0) From1[T]=Stones[T];
			const double All=W.Wait+W.For,Go=std::min(Left1,All-Since[T]);
			Since[T]+=std::max(Go,1e-9);Left1-=Go;
			const double K=W.For>0?std::clamp((Since[T]-W.Wait)/W.For,0.,1.):1.,E=W.For<.1?K*K:WWArm::Ease(K);
			Stones[T]=Between(From1[T],W.To,E);
			Stones[T].At.Z+=W.Lift*4*E*(1-E);
			if (Since[T]<All-1e-9) break;
			Stones[T]=W.To;
			if (W.Says>=0) Heard.push_back({EHear(W.Says),W.To.At});
			Ways[T].pop_front();Since[T]=0;
		}
	}
}
void FBoard1::Finish()
{
	const size_t Said=Heard.size();
	const double Age=Got.Age;
	for (int I=0;Busy()&&I<600;++I) Tick(.2);
	Got.Age=Age;
	Heard.resize(std::min(Heard.size(),Said));
}
}

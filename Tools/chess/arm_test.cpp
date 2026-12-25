// Tries every way the robot's hand can be asked to go: does it reach, do its arms keep clear of the pieces, of its head and of the room, is the movement smooth.
// g++ -std=c++20 -O2 -ISource/Wildworks Tools/chess/arm_test.cpp -o /tmp/arm && /tmp/arm
#include "ChessArm.h"
#include <cstdio>
#include <vector>
using namespace WWArm;
static double Near(const V3& P,const V3& A,const V3& B) {const V3 D=B-A;const double T=std::clamp((P-A).Dot(D)/D.Dot(D),0.,1.);return (P-(A+D*T)).Long();}
int main()
{
	std::vector<V3> Places;
	for (int Sq=0;Sq<64;++Sq) Places.push_back(Square(Sq,false)+V3{0,0,Pad+3});
	const size_t Squares=Places.size();
	for (int N=0;N<16;++N) Places.push_back(Taken(N,true)+V3{0,0,Pad+3});
	const V3 Out1=Rest(1);
	Places.push_back(Out1);
	double Reach=0,Head=1e9,Low=1e9,Aside=0,Fast=0,Back=0,High=0,Turn=0;int Bad=0;
	for (size_t A=0;A<Places.size();++A) for (size_t B=0;B<Places.size();++B)
	{
		if (A==B||(A>=Squares&&B>=Squares&&A<Places.size()-1&&B<Places.size()-1)) continue;
		const double For=Lasts(Places[A],Places[B]);
		V3 Was,Elbow;
		for (int I=0;I<=120;++I)
		{
			const V3 P=Carry(Places[A],Places[B],I/120.,Top+Pad+Over);
			const FPose Q=Bend(1,P);
			if (Q.bFar) ++Bad;
			Reach=std::max(Reach,(P-Shoulder(1)).Long());
			for (int J=0;J<=10;++J) for (int K=0;K<2;++K)
			{
				const V3 C=K?Mix(Shoulder(1),Q.Elbow,J/10.):Mix(Q.Elbow,Q.Wrist,J/10.);
				if (!K||J>2) {if (Near(V3{C.X-64,C.Y,C.Z-137},{0,0,2},{0,0,24})<Head) Head=Near(V3{C.X-64,C.Y,C.Z-137},{0,0,2},{0,0,24});}
				Low=std::min(Low,C.Z);Aside=std::max(Aside,std::abs(C.Y));Back=std::max(Back,C.X);High=std::max(High,C.Z);
			}
			if (I)
			{
				Fast=std::max(Fast,(P-Was).Long()/(For/120));
				Turn=std::max(Turn,(Q.Elbow-Elbow).Long()/(For/120));
			}
			Was=P;Elbow=Q.Elbow;
		}
	}
	std::printf("reach %.1f of %.1f, out of reach %d; arm to the head's middle %.1f; lowest of the arm %.1f, highest %.1f, widest %.1f, furthest back %.1f; wrist at most %.0f cm/s, elbow %.0f\n",Reach,Upper+Fore,Bad,Head,Low,High,Aside,Back,Fast,Turn);
	for (const V3& P:{Rest(1),Rest(0),Button()+V3{0,0,Tip}}) {const int R=P.Y<0;const FPose Q=Bend(R,P);std::printf("rest: elbow %.0f %.0f %.0f far %d\n",Q.Elbow.X,Q.Elbow.Y,Q.Elbow.Z,Q.bFar);}
	const bool bOk=!Bad&&Head>15&&Low>90&&Aside<130&&Back<130&&High<235&&Fast<260;
	std::puts(bOk?"arm ok":"arm BAD");
	return !bOk;
}

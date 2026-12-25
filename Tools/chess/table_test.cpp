// Plays whole games on the table as the game does, a frame at a time: every piece must end where the rules say, nothing may jump, and the hands must reach.
// g++ -std=c++20 -O2 -ISource/Wildworks Tools/chess/table_test.cpp Source/Wildworks/ChessTable.cpp Source/Wildworks/ChessBrain.cpp -o /tmp/table && /tmp/table
#include "ChessTable.h"
#include <cstdio>
#include <map>
#include <random>
using namespace WWArm;
using namespace WWChess;
static int Bad=0;
static void Expect(bool b,const char* What) {if (!b&&++Bad<20) std::printf("WRONG: %s\n",What);}
static void Right(const FTable& T)
{
	for (int Sq=0;Sq<64;++Sq)
	{
		const int M=T.ManOn(Sq);
		Expect((M<0)==(T.Game.Now.Side(Sq)<0),"a piece where none should be, or none where one should");
		if (M<0) continue;
		Expect(T.Men[M].Kind==T.Game.Now.Piece(Sq)&&T.Men[M].Side==T.Game.Now.Side(Sq),"another piece");
		Expect((T.Men[M].At-Square(Sq,T.bBlack)).Long()<1e-6,"it stands beside its square");
	}
	for (size_t A=0;A<T.Men.size();++A) for (size_t B=A+1;B<T.Men.size();++B) Expect((T.Men[A].At-T.Men[B].At).Long()>4,"two in one place");
}
int main()
{
	std::mt19937 Luck(5);
	double Far=0,Longest=0,Fast=0,Gap=1e9;
	std::map<int,int> Kinds;std::map<int,int> Ends;
	for (int G=0;G<120;++G)
	{
		FTable T;
		T.Begin(G&1);
		while (T.Game.End()==EEnd::Going)
		{
			auto L=T.Game.Now.Legal();
			FMove M=L[Luck()%L.size()];
			for (FMove X:L) if (X.Kind()>=Castle&&Luck()%3==0) M=X;
			if (Luck()%4) for (FMove X:L) if (X.Becomes()!=Nothing||T.Game.Now.Side(X.To())>=0) M=X;
			++Kinds[M.Kind()];
			const bool bRobot=!T.Mine();
			T.Move(M);
			std::vector<FMan> Was=T.Men;V3 W0=T.Wrist[0],W1=T.Wrist[1];
			double Took=0;
			const double Dt=G<20?1/60.:1/30.;
			while (T.Busy()&&Took<30)
			{
				T.Tick(Dt);Took+=Dt;
				for (size_t I=0;I<Was.size();++I) Fast=std::max(Fast,(T.Men[I].At-Was[I].At).Long()/Dt);
				Expect((T.Wrist[0]-W0).Long()/Dt<260&&(T.Wrist[1]-W1).Long()/Dt<260,"a hand jumps");
				for (int H=0;H<2;++H) Expect(!Bend(H,T.Wrist[H]).bFar,"out of reach");
				if (T.Held()>=0&&G<20) for (size_t I=0;I<T.Men.size();++I) if (int(I)!=T.Held())
				{ // the foot of what is carried over the heads of those that stand
					const V3 D=T.Men[I].At-T.Men[T.Held()].At;
					if (std::hypot(D.X,D.Y)<2.2) Gap=std::min(Gap,-D.Z-FTable::Tall(T.Men[I].Kind));
				}
				Was=T.Men;W0=T.Wrist[0];W1=T.Wrist[1];
			}
			Expect(Took<30,"it never ends");
			if (bRobot) Longest=std::max(Longest,Took);else Far=std::max(Far,Took);
			Right(T);
		}
		++Ends[int(T.Game.End())];
		FTable Again;
		Expect(Again.Resume(T.bBlack,T.Played())&&Again.Game.Now.Write()==T.Game.Now.Write(),"what was saved is another game");
		Right(Again);
		const size_t N=T.Moves.size();
		T.Back();Expect(T.Moves.size()<N,"nothing was taken back");Right(T);
	}
	FTable T;Expect(!T.Resume(false,"e2e4 e7e4")&&T.Moves.empty(),"nonsense was taken for a game");
	std::printf("robot's longest move %.1f s, player's %.2f s; fastest piece %.0f cm/s; carried at least %.1f over the others\nmoves of each kind:",Longest,Far,Fast,Gap);
	for (auto [K,N]:Kinds) std::printf(" %d:%d",K,N);
	std::printf("\nends:");for (auto [K,N]:Ends) std::printf(" %d:%d",K,N);
	std::puts(Bad?"\ntable BAD":"\ntable ok");
	return Bad!=0;
}

// The chess engine by itself, without Unreal: counts out the rules (perft), and speaks UCI, so that it can be matched against other programs (match.py).
// g++ -std=c++20 -O2 -ISource/Wildworks Tools/chess/chess_test.cpp Source/Wildworks/ChessBrain.cpp Source/Wildworks/ChessMaster.cpp -o /tmp/chess
// MASTER=<a UCI program> in the environment: that one thinks at the strong level, as Caissa does in the game. Not on Windows.
#include "wire.h"
#include <cstdlib>
#include <memory>
#include "ChessBrain.h"
#include <chrono>
#include <cstdio>
#include <iostream>
#include <sstream>
using namespace WWChess;

static int Rules()
{
	struct FCase {const char* Fen;int Depth;long long Is;};
	// Known counts: https://www.chessprogramming.org/Perft_Results
	const FCase Cases[]={
		{"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",5,4865609},
		{"r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",4,4085603},
		{"8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",6,11030083},
		{"r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1",5,15833292},
		{"rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8",4,2103487},
		{"r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10",4,3894594}};
	int Bad=0;
	for (const auto& C:Cases)
	{
		FBoard B;
		const bool bRead=B.Read(C.Fen);
		const long long N=bRead?Count(B,C.Depth):-1;
		std::printf("%s depth %d: %lld %s\n",C.Fen,C.Depth,N,N==C.Is?"ok":"WRONG");
		if (N!=C.Is||B.Write()!=C.Fen) ++Bad;
	}
	std::printf(Bad?"%d wrong\n":"rules ok\n",Bad);
	return Bad;
}
int main(int Num,char** Args)
{
	if (Num>1&&std::string(Args[1])=="rules") return Rules();
	FMind Mind;
#ifndef _WIN32
	if (const char* File=std::getenv("MASTER")) // that one plays at the strong level, as Caissa does in the game
	{
		auto Its=std::make_shared<FMaster>(std::make_unique<FTestWire>(File),1,true);
		if (!Its->Ready()) {std::cerr<<"it does not start: "<<File<<std::endl;return 1;}
		Mind.Elder=[Its](const FGame& Of,int Nodes,const std::atomic<bool>* Stop,FMove Not,FStudy& Out){return Its->Study(Of,Nodes,Stop,Not,Out);};
	}
#endif
	FGame G;
	G.Begin();
	FLevel L=Level(2);
	uint64_t Seed=std::chrono::steady_clock::now().time_since_epoch().count();
	std::string Row;
	while (std::getline(std::cin,Row))
	{
		std::istringstream In(Row);
		std::string W;
		In>>W;
		if (W=="uci") std::cout<<"id name Wildworks robot\nid author Wildworks\noption name Level type spin default 2 min 0 max 2\noption name Nodes type spin default 0 min 0 max 100000000\noption name Elder type spin default 0 min 0 max 100000000\noption name Fog type spin default 0 min 0 max 2000\noption name Slip type spin default 0 min 0 max 100\noption name Book type check default true\nuciok"<<std::endl;
		else if (W=="isready") std::cout<<"readyok"<<std::endl;
		else if (W=="setoption")
		{
			std::string N,K,V;
			In>>N>>K>>N>>V;
			if (K=="Level") L=Level(std::atoi(V.c_str()));
			if (K=="Nodes"&&V!="0") L.Nodes=std::atoi(V.c_str());
			if (K=="Elder"&&V!="0") L.Elder=std::atoi(V.c_str());
			if (K=="Fog") L.Fog=std::atoi(V.c_str());
			if (K=="Slip") L.Slip=std::atoi(V.c_str());
			if (K=="Book") L.Book=V=="true";
		}
		else if (W=="position")
		{
			G.Begin();
			In>>W;
			if (W=="fen") {std::string Fen;while (In>>W&&W!="moves") Fen+=(Fen.empty()?"":" ")+W;G.Now.Read(Fen);}
			else In>>W;
			while (In>>W) {const FMove M=G.Now.Find(W);if (M.None()) {if (W!="moves") std::cerr<<"not legal: "<<W<<std::endl;continue;}G.Do(M);}
		}
		else if (W=="go")
		{
			const FThought T=Mind.Think(G,L,++Seed,nullptr);
			std::cout<<"info depth "<<T.Depth<<" score cp "<<T.Score<<" nodes "<<T.Nodes<<"\nbestmove "<<FBoard::Name(T.Move)<<std::endl;
		}
		else if (W=="quit") break;
	}
	return 0;
}

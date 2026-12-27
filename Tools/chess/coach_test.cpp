// The coach by itself, without Unreal: reads a PGN file, goes through the game and prints what it thinks and what the robot would say.
// g++ -std=c++20 -O2 -ISource/Wildworks Tools/chess/coach_test.cpp Source/Wildworks/ChessCoach.cpp Source/Wildworks/ChessBrain.cpp Source/Wildworks/ChessMaster.cpp -o /tmp/coach
// /tmp/coach game.pgn [positions to look at for each move] [language 0-2] [-t: one line for each move, for coach_match.py]
// MASTER=<a UCI program> in the environment: that one thinks, as Caissa does in the game (Tools/chess/caissa.sh). Not on Windows.
#include "ChessCoach.h"
#include "ChessMaster.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <sstream>
#include "wire.h"
using namespace WWChess;
int main(int Num,char** Arg)
{
	if (Num<2) return 1;
	std::ifstream In(Arg[1],std::ios::binary);
	std::stringstream All;
	All<<In.rdbuf();
	FReview R;
	if (!ReadPgn(All.str(),R)) {std::puts("no game");return 1;}
	const int Nodes=Num>2?std::atoi(Arg[2]):250000,Language=Num>3?std::atoi(Arg[3]):0;
	const bool bTable=Num>4&&!std::strcmp(Arg[4],"-t");
	const auto From=std::chrono::steady_clock::now();
	FElder Elder;
#ifndef _WIN32
	if (const char* File=std::getenv("MASTER"))
	{
		auto Its=std::make_shared<FMaster>(std::make_unique<FTestWire>(File),bTable?1:4);
		std::fprintf(stderr,"master %s\n",Its->Ready()?"ready":"silent");
		Elder=[Its](const FGame& G,int Num1,const std::atomic<bool>* Stop,FMove Not,FStudy& Out){return Its->Study(G,Num1,Stop,Not,Out);};
	}
#endif
	Review(R,Nodes,nullptr,nullptr,bTable?1:4,Elder);
	const double Took=std::chrono::duration<double>(std::chrono::steady_clock::now()-From).count();
	static const char* const Names[]={"-","book","forced","brilliant","great","best","fine","good","slip","missed","error","blunder"};
	const bool bRobot=R.White.compare(0,5,"Robot")==0||R.Black.compare(0,5,"Robot")==0;
	const int Me=R.White.compare(0,5,"Robot")==0?1:0;
	if (!bTable) std::printf("%s - %s %s, %d moves, %.1f s, exact %.1f %.1f, %s\n%s\n",R.White.c_str(),R.Black.c_str(),R.Result.c_str(),int(R.Steps.size()),Took,R.Exact[0],R.Exact[1],R.Book>=0?Opening(R.Book).Az:"",Words(Greeting(R,Me),Language).c_str());
	for (int I=0;I<int(R.Steps.size());++I)
	{
		const FStep& S=R.Steps[size_t(I)];
		if (bTable) std::printf("%d %s %s %d %.1f %s %s %s\n",I,FBoard::Name(S.Move).c_str(),FBoard::Name(S.Best).c_str(),S.Score,S.Loss,Names[int(S.Grade)],S.Why.empty()?"-":S.Why.c_str(),S.For.empty()?"-":S.For.c_str());
		else std::printf("%3d%s %-7s %-9s %6d %5.1f  %-6s %s\n",I/2+1,I&1?"...":".  ",S.Told.c_str(),Names[int(S.Grade)],S.Score,S.Loss,S.Best==S.Move?"":S.Before.Spoken(S.Best).c_str(),Words(Speech(R,I,Me,bRobot),Language).c_str());
	}
	if (!bTable) std::puts(Words(Farewell(R,Me),Language).c_str());
	return 0;
}

#include "ChessMaster.h"
#include <chrono>
#include <cstdlib>
#include <sstream>

namespace WWChess
{
static constexpr double Starts=10; // seconds: a virus scanner may want to read it first. While it thinks, three of silence are the end
FMaster::FMaster(std::unique_ptr<FWire> To,int Threads,bool bWhole) : Wire(std::move(To)),Crew(Threads),bAll(bWhole)
{
	if (!Wire||!Wire->Send("uci")||!Until("uciok",Starts)) return;
	bReady=Wire->Send("setoption name Threads value "+std::to_string(Threads))&&Wire->Send("setoption name Hash value 64")&&Wire->Send("isready")&&Until("readyok",Starts);
}
bool FMaster::Line(std::string& Out,double Seconds,const std::atomic<bool>* Stop)
{
	const auto End=std::chrono::steady_clock::now()+std::chrono::milliseconds((long long)(Seconds*1000));
	for (;;)
	{
		if (const size_t At=Kept.find('\n');At!=std::string::npos)
		{
			Out=Kept.substr(0,At);Kept.erase(0,At+1);
			if (!Out.empty()&&Out.back()=='\r') Out.pop_back();
			return true;
		}
		const size_t Had=Kept.size();
		if (!Wire->Read(Kept)) return false;
		if (Kept.size()>Had) continue;
		if (Stop&&*Stop&&!bTold) {bTold=true;if (!Wire->Send("stop")) return false;}
		if (std::chrono::steady_clock::now()>End) return false;
		Wire->Rest();
	}
}
bool FMaster::Until(const char* Word,double Seconds)
{
	std::string L;
	while (Line(L,Seconds)) if (L==Word) return true;
	return false;
}
bool FMaster::Study(const FGame& G,int Nodes,const std::atomic<bool>* Stop,FMove Not,FStudy& Out)
{
	if (!bReady) return false;
	FStudy Found;
	if (!Ask(G,Nodes,Stop,Not,Found)) return false;
	// Near a mate, or with one move to choose from, its threads can be done before the first of them has told what they found (Caissa 2.0). Alone it always tells.
	if (Crew>1&&Found.Depth<8&&!(Stop&&*Stop))
	{
		bReady=Wire->Send("setoption name Threads value 1");
		if (!Ask(G,Nodes,Stop,Not,Found)) return false;
		bReady=Wire->Send("setoption name Threads value "+std::to_string(Crew));
	}
	Out=Found;
	return true;
}
bool FMaster::Ask(const FGame& G,int Nodes,const std::atomic<bool>* Stop,FMove Not,FStudy& Out)
{
	if (!bReady) return false;
	std::string Only;
	if (!Not.None())
	{
		Only=" searchmoves";
		for (const FMove M:G.Now.Legal()) if (!(M==Not)) Only+=" "+FBoard::Name(M);
	}
	bTold=false;
	std::string Where="fen "+G.Now.Write();
	if (bAll)
	{
		FBoard B=FBoard::Start();
		std::string Went="startpos moves";
		for (const FMove M:G.Made) {Went+=" "+FBoard::Name(M);B.Do(M);}
		if (!G.Made.empty()&&B.Key==G.Now.Key) Where=Went;
	}
	bReady=Wire->Send("position "+Where)&&Wire->Send("go nodes "+std::to_string(Nodes)+Only);
	FStudy Found;
	std::string L;
	while (bReady)
	{
		if (!Line(L,3,Stop)) {bReady=false;break;}
		std::istringstream In(L);
		std::string W;
		In>>W;
		const auto Its=[](const FBoard& B,const std::string& Name){for (const FMove M:B.Legal()) if (FBoard::Name(M)==Name) return M;return FMove();};
		if (W=="bestmove")
		{
			In>>W;
			const FMove M=Its(G.Now,W);
			if (M.None()) {bReady=false;break;}
			if (Found.Line.empty()||!(Found.Line[0]==M)) Found.Line={M};
			Found.Best=M;Out=Found;
			return true;
		}
		if (W!="info"||L.find(" pv ")==std::string::npos||L.find("bound")!=std::string::npos) continue;
		while (In>>W)
		{
			if (W=="depth") In>>Found.Depth;
			else if (W=="score")
			{
				int N=0;
				In>>W>>N;
				Found.Score=W=="mate"?(N>0?30001-2*N:-30000-2*N):N<-28000?-28000:N>28000?28000:N; // over 29000 is mate, as with our own
			}
			else if (W=="pv")
			{
				FBoard B=G.Now;
				Found.Line.clear();
				while (In>>W&&Found.Line.size()<14)
				{
					const FMove M=Its(B,W);
					if (M.None()) break;
					Found.Line.push_back(M);B.Do(M);
				}
			}
		}
	}
	return false;
}
}

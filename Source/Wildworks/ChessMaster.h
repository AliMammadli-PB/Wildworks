// A stronger head than our own for the analysis (docs/CHESS.md): another program that is started beside the game and asked over its standard input and output, in
// UCI, the language that chess programs share. Which program, and how it is started, is not known here; this is only the talk, so that Tools/chess can try it.
#pragma once
#include "ChessBrain.h"

namespace WWChess
{
	struct FWire // to the other program
	{
		virtual ~FWire()=default;              // it is ended with it
		virtual bool Send(const std::string& Line)=0;
		virtual bool Read(std::string& More)=0; // adds what has come, without waiting; false: the program is gone
		virtual void Rest()=0;                 // a few thousandths of a second
	};
	class FMaster
	{
	public:
		FMaster(std::unique_ptr<FWire> To,int Threads,bool bWhole=false); // bWhole: it plays, and hears the whole game, so that it knows what has stood before
		bool Ready() const {return bReady;}
		// As FMind::Study. False: it does not answer any more, and Out is as it was.
		bool Study(const FGame& G,int Nodes,const std::atomic<bool>* Stop,FMove Not,FStudy& Out);
	private:
		bool Ask(const FGame& G,int Nodes,const std::atomic<bool>* Stop,FMove Not,FStudy& Out);
		bool Line(std::string& Out,double Seconds,const std::atomic<bool>* Stop=nullptr); // the next line it says
		bool Until(const char* Word,double Seconds);
		std::unique_ptr<FWire> Wire;
		std::string Kept;
		int Crew=1;
		bool bAll=false,bReady=false,bTold=false; // bTold: it was told to stop
	};
}

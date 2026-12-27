// Another UCI program beside a test, as GenesisMaster.cpp starts it in the game. Not on Windows.
#pragma once
#include "ChessMaster.h"
#ifndef _WIN32
#include <csignal>
#include <fcntl.h>
#include <sys/wait.h>
#include <unistd.h>
struct FTestWire : WWChess::FWire
{
	int To=-1,From=-1,Pid=-1;
	explicit FTestWire(const char* File)
	{
		int A[2],B[2];
		if (pipe(A)||pipe(B)) return;
		Pid=fork();
		if (!Pid) {dup2(A[0],0);dup2(B[1],1);for (int F:{A[0],A[1],B[0],B[1]}) close(F);execl(File,File,nullptr);_exit(1);}
		close(A[0]);close(B[1]);To=A[1];From=B[0];
		fcntl(From,F_SETFL,O_NONBLOCK);signal(SIGPIPE,SIG_IGN);
	}
	~FTestWire() override {if (Pid>0) {kill(Pid,SIGKILL);waitpid(Pid,nullptr,0);}close(To);close(From);}
	bool Send(const std::string& Line) override {const std::string All=Line+"\n";return write(To,All.data(),All.size())==ssize_t(All.size());}
	bool Read(std::string& More) override {char Got[4096];const ssize_t N=read(From,Got,sizeof(Got));if (N>0) More.append(Got,size_t(N));return N!=0;}
	void Rest() override {usleep(1000);}
};
#endif

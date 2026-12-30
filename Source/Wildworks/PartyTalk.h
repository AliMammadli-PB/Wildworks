// What the games in one lobby say to each other besides the world itself (GenesisCoop.h has that): who is here, what is to be played, the domino table.
// Standard library only, so that Tools/domino/net_test.cpp can hold all of it against broken and forged messages. What comes in is not trusted: a reader that
// runs over its end, or meets a number that cannot be, says so in bBad, and nothing of such a message is taken.
#pragma once
#include <algorithm>
#include <cstdint>
#include <string>
#include <vector>

namespace WWParty
{
	constexpr int Most=4;           // so many are in a lobby
	constexpr size_t Name1=64;      // the bytes of the longest name: sixteen letters
	constexpr size_t Longest=6000;  // no message is longer: Server/line.py takes no more either
	enum class ESays : uint8_t
	{
		Hello=1, // guest: who I am. Only over the switchboard's room; on the line of two, FGXCoop has asked already
		No,      // host: not you, or no longer
		Lobby,   // host: who is here and what will be played
		Here,    // guest: what I am at
		Over1,   // host: come over to the line of two, a world begins
		Table,   // host: the table as this one may see it
		Act,     // guest: what I do at the table
		Sit,     // guest: I come to the table, or come back
		Rise,    // guest: I leave it; host: it is cleared away
		Dare,    // either: shall we play dominoes, in the world
		Voice,   // either
		Chess    // either: a game of chess between the two in one world (ChessPair.h)
	};
	struct FOut
	{
		std::vector<uint8_t> B;
		explicit FOut(ESays What) {B.push_back(uint8_t(What));}
		FOut& U8(int V) {B.push_back(uint8_t(V));return *this;}
		FOut& U16(int V) {return U8(V&255).U8(V>>8&255);}
		FOut& U32(uint32_t V) {return U16(int(V&65535)).U16(int(V>>16));}
		FOut& Text(const std::string& V,size_t Many=Name1) {const size_t N=std::min(V.size(),std::min(Many,size_t(255)));U8(int(N));B.insert(B.end(),V.begin(),V.begin()+std::ptrdiff_t(N));return *this;}
	};
	struct FIn
	{
		const uint8_t* P;size_t N,At=1; // the first byte says what it is
		bool bBad=false;
		FIn(const uint8_t* From,size_t Size):P(From),N(Size) {if (!N||N>Longest) {bBad=true;N=0;}}
		ESays What() const {return N?ESays(P[0]):ESays(0);}
		int U8() {if (At>=N) {bBad=true;return 0;}return P[At++];}
		int U16() {const int A=U8();return A|U8()<<8;}
		uint32_t U32() {const uint32_t A=uint32_t(U16());return A|uint32_t(U16())<<16;}
		int S8() {const int V=U8();return V>127?V-256:V;}
		int Up(int Under) {const int V=U8();if (V>=Under) {bBad=true;return 0;}return V;} // a number under this one
		std::string Text(size_t Many=Name1)
		{
			const size_t L=size_t(U8());
			if (L>Many||L>N-std::min(N,At)) {bBad=true;return {};}
			std::string V(reinterpret_cast<const char*>(P)+At,L);At+=L;
			return V;
		}
		bool Good() const {return !bBad&&At==N;} // read to its end, and not over it
	};

	enum EPlay : int {World=0,Again=1,Duo=2,Pairs=3,Plays}; // a new world, one that has been played together, dominoes for two, for four
	enum EAt : int {Ready=0,Loading=1,Busy=2,Ats};          // Busy: they are in a world of their own while they wait
	struct FWho
	{
		int Peer=0;          // 0: the host; 1: on the line of two; more: in the switchboard's room
		std::string Name;
		int Coat=0,At=Ready,Load=0; // Load: how much of the loading is done, in hundredths
		bool operator==(const FWho& B) const {return Peer==B.Peer&&Name==B.Name&&Coat==B.Coat&&At==B.At&&Load==B.Load;}
	};
	struct FLobby
	{
		std::vector<FWho> Who;                   // the host first
		int Seat[Most]={-1,-1,-1,-1};            // for four at the table: which peer sits where, -1 a robot. Opposite seats play together
		int You=0,Play=World,Kind=0,Level=1,Day=0; // Kind: 101 or Telefon; Level: of the robots; Day: of the world that is to go on
		bool bTable=false,bInWorld=false,bStarts=false; // a table is up; the host stands in a world already; it has been started
		std::vector<uint8_t> Pack() const
		{
			FOut O(ESays::Lobby);
			O.U8(int(Who.size()));
			for (const auto& W:Who) O.U8(W.Peer).Text(W.Name).U8(W.Coat).U8(W.At).U8(W.Load);
			for (const int S:Seat) O.U8(S);
			return O.U8(You).U8(Play).U8(Kind).U8(Level).U16(Day).U8((bTable?1:0)|(bInWorld?2:0)|(bStarts?4:0)).B;
		}
		bool Unpack(const uint8_t* From,size_t Size)
		{
			FIn I(From,Size);
			FLobby L;
			const int N=I.Up(Most+1);
			for (int K=0;K<N;++K) {FWho W;W.Peer=I.Up(100);W.Name=I.Text();W.Coat=I.U8();W.At=I.Up(Ats);W.Load=I.Up(101);L.Who.push_back(W);}
			for (int& S:L.Seat) {S=I.S8();if (S<-1) I.bBad=true;}
			L.You=I.Up(100);L.Play=I.Up(Plays);L.Kind=I.Up(2);L.Level=I.Up(3);L.Day=I.U16();
			const int Bits=I.Up(8);
			L.bTable=(Bits&1)!=0;L.bInWorld=(Bits&2)!=0;L.bStarts=(Bits&4)!=0;
			if (I.What()!=ESays::Lobby||!I.Good()||!N||L.Who[0].Peer) return false;
			*this=L;
			return true;
		}
	};
	struct FDare // shall we play: in a world the two are in
	{
		int Kind=0,Seats=2,Level=1,Says=0; // Says: 0 asks, 1 yes, 2 no
		std::vector<uint8_t> Pack() const {return FOut(ESays::Dare).U8(Kind).U8(Seats).U8(Level).U8(Says).B;}
		bool Unpack(const uint8_t* From,size_t Size)
		{
			FIn I(From,Size);
			FDare D;
			D.Kind=I.Up(2);D.Seats=I.Up(5);D.Level=I.Up(3);D.Says=I.Up(3);
			if (I.What()!=ESays::Dare||!I.Good()||(D.Seats!=2&&D.Seats!=4)) return false;
			*this=D;
			return true;
		}
	};
}

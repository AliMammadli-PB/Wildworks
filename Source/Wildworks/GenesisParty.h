#pragma once
// Friends who are together outside of a world: the lobby (who is here, what will be played) and the domino table whose players sit at different PCs.
// One of them is the host: their game keeps the list, deals the tiles and checks every move (DominoNet.h). The others are told what they may see.
// The second one is on the line that two share a world over (FGXCoop); the third and fourth come through the switchboard's room (Server/line.py), if it has one.
// Like FGXCoop there is one for the whole run of the game. How it looks: GenesisLobby.cpp and GenesisFelt.cpp.
#include "CoreMinimal.h"
#include "DominoNet.h"
#include "PartyTalk.h"
#include "ChessPair.h"

class UGenesisSession;

class FGXParty
{
public:
	static FGXParty& Get();
	struct FMate
	{
		int32 Peer=1;              // 1: on the line of two; 10 and more: in the switchboard's room, under this number less 10
		FString Name,Key;          // as the switchboard knows them; Key: how they are known again
		int32 Coat=0,At=0,Load=0;
		bool bIn=false;            // they have said who they are, and are let in
		double Heard=0;
	};
	TArray<FMate> Mates;           // by the host: who is here besides him
	WWParty::FLobby Is;            // the lobby as everybody in it sees it; what is chosen in it is also remembered while one is alone
	int32 Slot=0;                  // by the host: the saved game that is to go on

	bool Host() const;             // the lobby is ours
	bool Guest() const;            // we are in somebody else's
	bool In() const {return Host()||Guest();}
	int32 Holds() const;           // so many the present choice and the switchboard allow, the host among them
	static FString NameOf(const std::string& Said); // as it is shown; what comes from the other side is cleaned
	void Tick(float Dt);
	void Hear(int32 Peer,const uint8* Data,int32 Size);
	void Over();                   // it is all over: the line has been let go of

	// ---- the lobby
	void Invite(const FString& Name);
	double InvitedFor(const FString& Name) const; // seconds the invitation still holds, 0: there is none
	TMap<FString,double> Asked;    // friends who have been invited, and when
	TSet<FString> ToCall;          // of them those whom the switchboard has not been told of yet
	void Send(int32 Peer);         // that one away
	void Change(int32 A,int32 B);  // two seats of the four are exchanged
	void Start();                  // what has been chosen begins
	bool Goes() const {return GoAt>0;} // it waits until the friend has come over to the line
	void Begin();                  // the world does
	void Knock(int32 Peer,bool bYes); // who came with the code, and not as a friend, is asked for
	bool Knows(const FString& Key) const {return Let.Contains(Key);}
	const FMate* Knocks() const {return Mates.FindByPredicate([](const FMate& X){return !X.bIn&&!X.Key.IsEmpty();});}

	// ---- the table
	bool bShown=false;             // its page is up
	bool bSeen=false;              // there is a table, and we sit at it
	bool bOffer=false;             // it was laid while we were at something else: we are asked to sit down (GenesisLobby.cpp)
	bool Up() const {return bShown&&bSeen;}
	WWDomino::FSeen Seen;          // as we see it
	bool Laid() const;             // there is one, whether we sit at it or not
	void Lay(int32 Kind,int32 Seats,int32 Level); // by the host
	void Act(WWDomino::FAct A);
	void Sit();                    // to the table, or back to it
	void Rise();                   // a robot plays on for us
	void Clear();                  // by the host: the table is cleared away for all
	int32 Went=0;                  // goes up when a hand is dealt or a table laid: the page looks at it

	// ---- in a world of two: one asks the other to the table
	WWParty::FDare Dared;          // what was asked last
	double DareAt=0,MyDareAt=0;    // when they asked us, when we asked them; 0: nobody has
	void Dare(int32 Kind,int32 Seats,int32 Level);
	void DareSays(bool bYes);
	void Dares(const WWParty::FDare& D); // the other one has said something about it
	WWPair::FPair Pair;            // their game of chess (GenesisChess.cpp shows it)
	void Chess(const WWPair::FWord& W); // the other one has said something about that
	void ChessOut();               // what we have to say about it goes out

	// ---- voices
	bool Talks() const;            // there is somebody to hear us, outside of a world
	void Say(TArray<uint8>& Piece);
	FString Speaker() const;       // whose voice is heard now

private:
	WWDomino::FHost Its;
	TSharedPtr<struct FGXPartyMind,ESPMode::ThreadSafe> Mind;
	float Waited=0,Least=1;
	uint32 WaitsAt=0;
	std::vector<uint8> Told1;
	double ToldAt=0,HereAt=0,GoAt=0,VoiceAt=0;
	int32 VoiceBy=-1;
	int32 Sleeps=-1;               // the seat of somebody who lets the others wait: a robot moves for them until they stir
	TSet<FString> Let;             // who has been let into this lobby once: they come back without asking
	bool bAway=false,bHello=false; // bAway: we have left the table, what is still on its way is not looked at
	void Tell(int32 Peer,const std::vector<uint8>& What);
	void TellAll(const std::vector<uint8>& What,int32 But=-1);
	void Hosts(float Dt);
	void Lobby();
	void Table(float Dt);
	void Look();                   // everybody is sent the table anew
	void Seat(int32 Peer);
	void Gone(int32 Peer);
	void Note(const FString& Text,bool bSound=true);
	FMate* Of(int32 Peer) {return Mates.FindByPredicate([&](const FMate& X){return X.Peer==Peer;});}
};

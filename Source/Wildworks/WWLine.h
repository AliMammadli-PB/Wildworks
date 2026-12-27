#pragma once

#include "CoreMinimal.h"

class IWebSocket;
class FWWWire;
class FJsonObject;

/**
 * The way to our own switchboard (Server/line.py): names, friends, and a code for a world whose address cannot be reached from outside.
 * Opened when it is first needed, and by itself at the start for one who has taken a name. Without it the game goes on working, and friends in the same house find each other.
 */
class FWWLine
{
public:
	static FWWLine& Get();
	struct FFriend { FString Name; bool bOn = false, bOpen = false; FString At; }; // At: "lobby", "world", "table", or nothing

	bool Up() const { return bKnown; }
	/** Calls the switchboard if it is not on the line. */
	void Want();
	void Hello(); // who we are, and under what name
	void Tell(const TCHAR* Word, const TCHAR* Field = nullptr, const FString& Value = FString());
	/** Our world can be joined, or no longer: kept, and told again after the line was broken. */
	void Open(bool bYes);
	void Join(const FString& CodeOrName);
	/** What our friends may see us at: "lobby", "world", "table", or nothing. */
	void Place(const TCHAR* At);
	/** For more than two (Server/line.py, "room"): so many may come into our open world's lobby besides the one on the line. bMany: the switchboard is new enough to know of it. */
	bool bMany = false;
	void Places(int32 Many);
	struct FIn { int32 N = 0; FString Name; bool bFriend = false; };
	TArray<FIn> Room;  // who has come in there; N is their number
	FString RoomOf;    // or: whose lobby we have entered
	void Pass(int32 N, const uint8* Data, int32 Size); // to number N of our lobby, 0 to all of it; or to its host
	struct FPiece { int32 N = 0; TArray<uint8> Data; };
	TArray<FPiece> Inbox; // what they said, in the order it came: whoever reads it empties it
	void Send(int32 N); // that one away
	void Quit();        // out of the lobby we have entered
	static bool IsCode(const FString& Text);

	FString Code, Ip, Name, Said, Note; // Said: why it did not work; Note: what a friend has done. In the player's language
	double Quiet() const { return FPlatformTime::Seconds() - Tried; } // since it was last called
	TArray<FFriend> Friends;
	TArray<FString> Asks;
	struct FCall { FString Name; double At = 0; };
	TArray<FCall> Calls; // friends who have invited us into their room; an invitation holds for three minutes
	TArray<FString> Nays; // who has just said that they are not coming: whoever reads it empties it
	int32 Stamp = 0; // goes up when the menu has something else to show
	/** Linked: what the two games say goes over this. Lost when either hangs up. */
	TSharedPtr<FWWWire> Wire;
	FString Partner;
	bool bFriend = false;
	bool bReach = false; // our world's own door answers from outside

private:
	TSharedPtr<IWebSocket> Socket;
	bool bKnown = false, bOpen = false;
	double Tried = -99;
	FString Joining, Asked, At1;
	int32 Most = 0, Tries = 0;
	void Say(const TSharedRef<FJsonObject>& Words);
	void Heard(const FString& Text);
	void Gone();
	void Changed() { Stamp++; }
};

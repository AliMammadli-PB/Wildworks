#pragma once

#include "CoreMinimal.h"

class IWebSocket;
class FWWWire;
class FJsonObject;

/**
 * The way to our own switchboard (Server/line.py): names, friends, and a code for a world whose address cannot be reached from outside.
 * Opened when it is first needed, and by itself at the start for one who has taken a name. Without it the game and joining by IP go on working.
 */
class FWWLine
{
public:
	static FWWLine& Get();
	struct FFriend { FString Name; bool bOn = false, bOpen = false; };

	bool Up() const { return bKnown; }
	/** Calls the switchboard if it is not on the line. */
	void Want();
	void Hello(); // who we are, and under what name
	void Tell(const TCHAR* Word, const TCHAR* Field = nullptr, const FString& Value = FString());
	/** Our world can be joined, or no longer: kept, and told again after the line was broken. */
	void Open(bool bYes);
	void Join(const FString& CodeOrName);
	static bool IsCode(const FString& Text);

	FString Code, Ip, Name, Said, Note; // Said: why it did not work; Note: what a friend has done. In the player's language
	double Quiet() const { return FPlatformTime::Seconds() - Tried; } // since it was last called
	TArray<FFriend> Friends;
	TArray<FString> Asks;
	struct FCall { FString Name; double At = 0; };
	TArray<FCall> Calls; // friends who have invited us into their room; an invitation holds for three minutes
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
	FString Joining;
	void Heard(const FString& Text);
	void Gone();
	void Changed() { Stamp++; }
};

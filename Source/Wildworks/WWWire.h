#pragma once

#include "CoreMinimal.h"

class FSocket;

/**
 * A line between two games: whole messages, in the order they were sent, none lost. Straight from one PC to the other (TCP).
 * One side listens and takes one caller, the other calls. Nothing happens by itself: Pump once a frame.
 */
class FWWWire
{
public:
	static constexpr int32 Port = 7787;
	enum class EState : uint8 { Waiting, Open, Lost };

	~FWWWire() { Close(); }
	/** Waits for a caller. Null when the port is taken. */
	static TSharedPtr<FWWWire> Listen(int32 At = Port);
	/** Calls "192.168.1.5" or "192.168.1.5:7787". Null when that is no address. */
	static TSharedPtr<FWWWire> Call(const FString& Where);
	/** This PC's address in its own network, or empty. */
	static FString Home();

	void Pump();
	void Send(const TArray<uint8>& Message);
	/** The next message that has come in whole. */
	bool Take(TArray<uint8>& Message);
	EState State() const { return Now; }
	bool Linked() const { return Line && Now == EState::Open; }
	/** Seconds since the other side was last heard. */
	double Silence() const { return FPlatformTime::Seconds() - Heard; }
	/** The largest message that is taken; anything longer ends the line. Small until the caller has been let in. */
	int32 Most = 4096;
	/** Hangs up; a listener goes on waiting for the next caller. */
	void Drop();
	void Close();

private:
	FSocket* Door = nullptr;
	FSocket* Line = nullptr;
	EState Now = EState::Waiting;
	double Heard = 0;
	TArray<uint8> In, Out;
	int32 InAt = 0, OutAt = 0;
	bool bOver = false; // the other side has hung up: what it said before that is still to be taken
	void Began(FSocket* With);
};

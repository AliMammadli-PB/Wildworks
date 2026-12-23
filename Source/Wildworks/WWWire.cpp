#include "WWWire.h"
#include "Common/TcpSocketBuilder.h"
#include "Interfaces/IPv4/IPv4Address.h"
#include "Interfaces/IPv4/IPv4Endpoint.h"
#include "IPAddress.h"
#include "Sockets.h"
#include "SocketSubsystem.h"

static ISocketSubsystem* WWNet() { return ISocketSubsystem::Get(PLATFORM_SOCKETSUBSYSTEM); }

static void WWEnd(FSocket*& Socket)
{
	if (!Socket) return;
	Socket->Close();
	WWNet()->DestroySocket(Socket);
	Socket = nullptr;
}

TSharedPtr<FWWWire> FWWWire::Listen(int32 At)
{
	FSocket* Door = FTcpSocketBuilder(TEXT("WWDoor")).AsReusable().AsNonBlocking().BoundToEndpoint(FIPv4Endpoint(FIPv4Address::Any, At)).Listening(1).Build();
	if (!Door) return nullptr;
	TSharedPtr<FWWWire> Wire = MakeShared<FWWWire>();
	Wire->Door = Door;
	return Wire;
}

TSharedPtr<FWWWire> FWWWire::Call(const FString& Where)
{
	FString Host = Where.TrimStartAndEnd(), Gate;
	int32 To = Port;
	if (FString Left; Host.Split(TEXT(":"), &Left, &Gate)) { Host = Left; To = FCString::Atoi(*Gate); }
	FIPv4Address Ip;
	if (!FIPv4Address::Parse(Host, Ip) || To <= 0 || To > 65535) return nullptr;
	FSocket* Line = FTcpSocketBuilder(TEXT("WWCall")).AsNonBlocking().Build();
	if (!Line) return nullptr;
	if (!Line->Connect(*FIPv4Endpoint(Ip, To).ToInternetAddr())) { WWEnd(Line); return nullptr; }
	TSharedPtr<FWWWire> Wire = MakeShared<FWWWire>();
	Wire->Began(Line);
	Wire->Now = EState::Waiting;
	return Wire;
}

TSharedPtr<FWWWire> FWWWire::Far(TFunction<void(const uint8*, int32)> Sends, TFunction<void()> Ends)
{
	TSharedPtr<FWWWire> Wire = MakeShared<FWWWire>();
	Wire->Put = MoveTemp(Sends); Wire->End = MoveTemp(Ends);
	Wire->Heard = FPlatformTime::Seconds();
	Wire->Now = EState::Open;
	return Wire;
}

FString FWWWire::Home()
{
	bool bAll = false;
	const TSharedPtr<FInternetAddr> Mine = WWNet() ? TSharedPtr<FInternetAddr>(WWNet()->GetLocalHostAddr(*GLog, bAll)) : nullptr;
	return Mine.IsValid() && Mine->IsValid() ? Mine->ToString(false) : FString();
}

void FWWWire::Began(FSocket* With)
{
	Line = With;
	Line->SetNonBlocking(true);
	Line->SetNoDelay(true); // a step or a blow is told at once, not when a packet is full
	int32 Got = 0;
	Line->SetSendBufferSize(1 << 18, Got); Line->SetReceiveBufferSize(1 << 18, Got);
	In.Reset(); Out.Reset(); InAt = OutAt = 0;
	bOver = false;
	Heard = FPlatformTime::Seconds();
	Now = EState::Open;
}

void FWWWire::Pump()
{
	if (Put)
	{
		for (; OutAt < Out.Num(); OutAt += 60000) Put(Out.GetData() + OutAt, FMath::Min(Out.Num() - OutAt, 60000));
		Out.Reset(); OutAt = 0;
		return;
	}
	bool bPending = false;
	if (Door && Door->HasPendingConnection(bPending) && bPending)
		if (FSocket* Caller = Door->Accept(TEXT("WWCaller")))
		{
			if (Line) WWEnd(Caller); // two at most
			else Began(Caller);
		}
	if (!Line) return;
	// A call goes through a moment after it was made; from then on the line can be written to.
	if (Now == EState::Waiting && Line->Wait(ESocketWaitConditions::WaitForWrite, FTimespan::Zero()) && Line->GetConnectionState() == SCS_Connected) Now = EState::Open;
	if (Now == EState::Waiting)
	{
		if (Silence() > 12) Drop();
		return;
	}
	while (OutAt < Out.Num())
	{
		int32 Sent = 0;
		if (!Line->Send(Out.GetData() + OutAt, FMath::Min(Out.Num() - OutAt, 1 << 16), Sent) || Sent <= 0)
		{
			const ESocketErrors Why = WWNet()->GetLastErrorCode();
			if (Why != SE_EWOULDBLOCK && Why != SE_NO_ERROR && Why != SE_TRY_AGAIN) { bOver = true; Out.Reset(); OutAt = 0; }
			break;
		}
		OutAt += Sent;
	}
	if (OutAt == Out.Num()) { Out.Reset(); OutAt = 0; }
	else if (OutAt > 1 << 20) { Out.RemoveAt(0, OutAt); OutAt = 0; }
	uint8 Part[1 << 14];
	for (int32 I = 0; I < 256; I++)
	{
		if (bOver || !Line->Wait(ESocketWaitConditions::WaitForRead, FTimespan::Zero())) break;
		int32 Read = 0;
		if (!Line->Recv(Part, sizeof(Part), Read) || Read <= 0) // there was something to read, and it was nothing: hung up
		{
			const ESocketErrors Why = WWNet()->GetLastErrorCode();
			bOver = Why != SE_EWOULDBLOCK && Why != SE_TRY_AGAIN;
			break;
		}
		In.Append(Part, Read);
		Heard = FPlatformTime::Seconds();
	}
}

void FWWWire::Send(const TArray<uint8>& Message)
{
	if (!Line && !Put) return;
	const uint32 Size = Message.Num();
	Out.Append(reinterpret_cast<const uint8*>(&Size), sizeof(Size)); // every PC the game runs on writes the low byte first
	Out.Append(Message);
}

bool FWWWire::Take(TArray<uint8>& Message)
{
	uint32 Size = 0;
	if (In.Num() - InAt < int32(sizeof(Size))) { if (bOver) Drop(); return false; }
	FMemory::Memcpy(&Size, In.GetData() + InAt, sizeof(Size));
	if (Size > uint32(Most)) { Drop(); return false; }
	if (In.Num() - InAt - int32(sizeof(Size)) < int32(Size)) { if (bOver) Drop(); return false; }
	Message.Reset();
	Message.Append(In.GetData() + InAt + sizeof(Size), Size);
	InAt += sizeof(Size) + Size;
	if (InAt == In.Num()) { In.Reset(); InAt = 0; }
	else if (InAt > 1 << 20) { In.RemoveAt(0, InAt); InAt = 0; }
	return true;
}

void FWWWire::Drop()
{
	WWEnd(Line);
	if (Put) { Put = nullptr; if (!bOver) End(); }
	In.Reset(); Out.Reset(); InAt = OutAt = 0;
	Now = Door ? EState::Waiting : EState::Lost;
}

void FWWWire::Close()
{
	WWEnd(Line); WWEnd(Door);
	if (Put) { Put = nullptr; if (!bOver) End(); }
	Now = EState::Lost;
}

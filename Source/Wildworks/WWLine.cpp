#include "WWLine.h"
#include "WWDiary.h"
#include "WWSettings.h"
#include "WWText.h"
#include "WWWire.h"
#include "Containers/Ticker.h"
#include "Dom/JsonObject.h"
#include "IWebSocket.h"
#include "Misc/Base64.h"
#include "Misc/CoreDelegates.h"
#include "Modules/ModuleManager.h"
#include "Policies/CondensedJsonPrintPolicy.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "WebSocketsModule.h"

FWWLine& FWWLine::Get() { static FWWLine Only; return Only; }

bool FWWLine::IsCode(const FString& Text)
{
	int32 N = 0;
	for (const TCHAR T : Text) { if (FChar::IsAlnum(T) && T < 128) N++; else if (T != '-' && T != ' ') return false; }
	return N == 6 && Text.Contains(TEXT("-"));
}

void FWWLine::Want()
{
	if (Socket || FPlatformTime::Seconds() - Tried < 3) return;
	Tried = FPlatformTime::Seconds();
	FString Where = TEXT("wss://playmint.tr/game/line");
	FParse::Value(FCommandLine::Get(), TEXT("gxline="), Where); // dev: a switchboard on this PC
	static bool bWatched = false;
	if (!bWatched) { bWatched = true; FCoreDelegates::OnPreExit.AddLambda([] { if (Get().Socket) Get().Socket->Close(); Get().Socket.Reset(); }); }
	Socket = FModuleManager::LoadModuleChecked<FWebSocketsModule>(TEXT("WebSockets")).CreateWebSocket(Where, FString(TEXT("wildworks")));
	Socket->OnConnected().AddLambda([] { WWNote(TEXT("switchboard: connected")); Get().Hello(); });
	Socket->OnMessage().AddLambda([](const FString& Text) { Get().Heard(Text); });
	Socket->OnBinaryMessage().AddLambda([](const void* Data, SIZE_T Size, bool) { if (Get().Wire) Get().Wire->Feed(static_cast<const uint8*>(Data), int32(Size)); });
	Socket->OnConnectionError().AddLambda([](const FString& Why)
	{
		UE_LOG(LogTemp, Display, TEXT("WW line: %s"), *Why);
		WWNote(TEXT("switchboard: no connection (%s)"), *Why);
		Get().Said = WWT(TEXT("Our server does not answer. Friends in the same house are found without it"));
		Get().Gone();
	});
	Socket->OnClosed().AddLambda([](int32 Status, const FString&, bool bClean) { WWNote(TEXT("switchboard: closed, %d%s"), Status, bClean ? TEXT("") : TEXT(", broken off")); Get().Gone(); });
	Socket->Connect();
}

void FWWLine::Gone()
{
	if (Wire) Wire->Over();
	Wire.Reset();
	// The socket is in the middle of telling us: it goes a moment later.
	if (TSharedPtr<IWebSocket> Old = MoveTemp(Socket)) FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Old](float) { return false; }));
	Socket.Reset();
	bKnown = bReach = bMany = false; Room.Reset(); RoomOf.Reset(); Inbox.Reset(); Asked.Reset(); Code.Reset(); Friends.Reset(); Asks.Reset(); Calls.Reset(); Joining.Reset();
	Changed();
}

void FWWLine::Tell(const TCHAR* Word, const TCHAR* Field, const FString& Value)
{
	TSharedRef<FJsonObject> Said1 = MakeShared<FJsonObject>();
	Said1->SetStringField(TEXT("t"), Word);
	if (Field) Said1->SetStringField(Field, Value);
	Say(Said1);
}
void FWWLine::Say(const TSharedRef<FJsonObject>& Words)
{
	if (!Socket || !Socket->IsConnected()) return;
	FString Text;
	FJsonSerializer::Serialize(Words, TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Text));
	Socket->Send(Text);
}
void FWWLine::Place(const TCHAR* At)
{
	if (At1 == At) return;
	At1 = At;
	if (bMany) Tell(TEXT("at"), TEXT("at"), At1);
}
void FWWLine::Places(int32 Many)
{
	if (Most == Many) return;
	Most = Many;
	if (!Many) Room.Reset(); // they are told by the switchboard
	if (!bMany || Code.IsEmpty()) return; // it is said when the world has its code
	TSharedRef<FJsonObject> Words = MakeShared<FJsonObject>();
	Words->SetStringField(TEXT("t"), TEXT("room"));
	Words->SetNumberField(TEXT("most"), Most);
	Say(Words);
}
void FWWLine::Pass(int32 N, const uint8* Data, int32 Size)
{
	if (!bMany || Size <= 0 || Size > 6000) return;
	TSharedRef<FJsonObject> Words = MakeShared<FJsonObject>();
	Words->SetStringField(TEXT("t"), TEXT("p"));
	Words->SetNumberField(TEXT("n"), N);
	Words->SetStringField(TEXT("d"), FBase64::Encode(Data, uint32(Size)));
	Say(Words);
}
void FWWLine::Send(int32 N)
{
	Room.RemoveAll([N](const FIn& X) { return X.N == N; });
	TSharedRef<FJsonObject> Words = MakeShared<FJsonObject>();
	Words->SetStringField(TEXT("t"), TEXT("out"));
	Words->SetNumberField(TEXT("n"), N);
	Say(Words);
}
void FWWLine::Quit()
{
	Asked.Reset(); Joining.Reset();
	if (RoomOf.IsEmpty()) return;
	RoomOf.Reset(); Inbox.Reset();
	Tell(TEXT("leave"));
}

void FWWLine::Hello()
{
	auto* Mine = UWWUserSettings::Get();
	TSharedRef<FJsonObject> Said1 = MakeShared<FJsonObject>();
	Said1->SetStringField(TEXT("t"), TEXT("hi"));
	Said1->SetStringField(TEXT("key"), Mine->PersonKey());
	Said1->SetStringField(TEXT("name"), Mine->Nickname.Len() >= 3 ? Mine->Nickname : FString()); // shorter ones are seen by the friend in the world, but are nobody's own
	if (Socket && Socket->IsConnected()) Say(Said1);
	else Want();
}

void FWWLine::Open(bool bYes)
{
	bOpen = bYes;
	if (!bYes) { Code.Reset(); bReach = false; Room.Reset(); Most = 0; Tell(TEXT("shut")); Changed(); }
	else if (bKnown) Tell(TEXT("open"));
	else Want();
}

void FWWLine::Join(const FString& CodeOrName)
{
	Said.Reset();
	Joining = CodeOrName;
	if (!bKnown) { Want(); return; }
	Asked = Joining;
	Tell(TEXT("join"), IsCode(Joining) ? TEXT("code") : TEXT("name"), Joining);
	Joining.Reset();
}

void FWWLine::Heard(const FString& Text)
{
	TSharedPtr<FJsonObject> M;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<TCHAR>::Create(Text), M) || !M) return;
	const FString Word = M->GetStringField(TEXT("t"));
	FString Who;
	M->TryGetStringField(TEXT("name"), Who);
	if (Word == TEXT("you"))
	{
		Name = Who; Ip = M->GetStringField(TEXT("ip"));
		TArray<FString> Before;
		for (const auto& F : Friends) Before.Add(F.Name);
		Friends.Reset(); Asks.Reset();
		const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
		if (M->TryGetArrayField(TEXT("friends"), List)) for (const auto& V : *List)
			if (const auto& F = V->AsObject())
			{
				auto& New = Friends.Add_GetRef({ F->GetStringField(TEXT("name")), F->GetBoolField(TEXT("on")), F->GetBoolField(TEXT("open")) });
				F->TryGetStringField(TEXT("at"), New.At); // an older switchboard does not say it
			}
		int32 Holds = 0;
		bMany = M->TryGetNumberField(TEXT("room"), Holds) && Holds >= 4;
		if (M->TryGetArrayField(TEXT("asks"), List)) for (const auto& V : *List) Asks.Add(V->AsString());
		const bool bFirst = !bKnown;
		Tries = 0;
		bKnown = true;
		if (!bFirst) for (const auto& F : Friends) if (!Before.Contains(F.Name)) Note = WWF(TEXT("{0} is your friend now"), UWWUserSettings::Shown(F.Name));
		if (bFirst && bMany && !At1.IsEmpty()) Tell(TEXT("at"), TEXT("at"), At1);
		if (bFirst && bOpen) Tell(TEXT("open"));
		if (!Joining.IsEmpty()) Join(FString(Joining));
	}
	else if (Word == TEXT("code")) { Code = M->GetStringField(TEXT("code")); bReach = false; M->TryGetBoolField(TEXT("reach"), bReach); UE_LOG(LogTemp, Display, TEXT("WW line: our world is %s"), *Code); const int32 Many = Most; Most = 0; if (Many) Places(Many); }
	else if (Word == TEXT("in")) { RoomOf = Who.IsEmpty() ? WWT(TEXT("Friend")) : Who; Inbox.Reset(); Asked.Reset(); }
	else if (Word == TEXT("out")) RoomOf.Reset();
	else if (Word == TEXT("came"))
	{
		FIn One; One.Name = Who;
		if (!M->TryGetNumberField(TEXT("n"), One.N) || !Most) return;
		M->TryGetBoolField(TEXT("friend"), One.bFriend);
		Room.RemoveAll([&](const FIn& X) { return X.N == One.N; });
		Inbox.RemoveAll([&](const FPiece& X) { return X.N == One.N; });
		Room.Add(One);
	}
	else if (Word == TEXT("left")) { int32 N = 0; M->TryGetNumberField(TEXT("n"), N); Room.RemoveAll([&](const FIn& X) { return X.N == N; }); }
	else if (Word == TEXT("p"))
	{
		FPiece One; FString Packed;
		if (Inbox.Num() < 512 && M->TryGetNumberField(TEXT("n"), One.N) && M->TryGetStringField(TEXT("d"), Packed) && Packed.Len() <= 8192 && FBase64::Decode(Packed, One.Data)) Inbox.Add(MoveTemp(One));
		return; // nothing for the menu in it
	}
	else if (Word == TEXT("taken"))
	{
		// The name with that number is somebody's already: another number is tried, without a word.
		auto* Mine = UWWUserSettings::Get();
		if (FString Bare; Tries < 12 && UWWUserSettings::Tagged(Mine->Nickname, &Bare)) { ++Tries; Mine->Nickname = Bare + TEXT("-") + UWWUserSettings::NewTag(); Mine->SaveSettings(); Hello(); }
		else { Tries = 0; Said = WWT(TEXT("Somebody else has that name")); }
	}
	else if (Word == TEXT("line"))
	{
		Partner = Who; bFriend = false; Asked.Reset();
		M->TryGetBoolField(TEXT("friend"), bFriend);
		Wire = FWWWire::Far([](const uint8* Data, int32 Size) { if (Get().Socket) Get().Socket->Send(Data, Size, true); }, [] { Get().Wire.Reset(); Get().Tell(TEXT("drop")); });
	}
	else if (Word == TEXT("gone")) { if (Wire) Wire->Over(); Wire.Reset(); }
	else if (Word == TEXT("asked")) Note = WWF(TEXT("{0} wants to be friends"), UWWUserSettings::Shown(Who));
	else if (Word == TEXT("called"))
	{
		Calls.RemoveAll([&](const FCall& X) { return X.Name == Who; });
		Calls.Add({ Who, FPlatformTime::Seconds() });
	}
	else if (Word == TEXT("nay")) { WWNote(TEXT("co-op: the invitation was declined")); Note = WWF(TEXT("{0} cannot come just now"), UWWUserSettings::Shown(Who)); Nays.Add(Who); }
	else if (Word == TEXT("no"))
	{
		const FString Why = M->GetStringField(TEXT("why"));
		WWNote(TEXT("switchboard says no: %s"), *Why);
		if (Why == TEXT("full") && bMany && !Asked.IsEmpty()) // the line is for two: the lobby may have more places
		{
			const FString Where = MoveTemp(Asked); Asked.Reset();
			Tell(TEXT("enter"), IsCode(Where) ? TEXT("code") : TEXT("name"), Where);
			return;
		}
		if (Why == TEXT("full")) Said = WWT(TEXT("Two are in that world already"));
		else if (Why == TEXT("busy")) Said = WWT(TEXT("Too many tries. Wait a minute"));
		else if ((Why == TEXT("who") || Why == TEXT("name")) && !Asked.IsEmpty()) Note = Why == TEXT("who") ? WWT(TEXT("Nobody has that name")) : WWT(TEXT("A name has 3 to 16 letters or digits")); // about a friend, not about the world that is being joined
		else if (Why == TEXT("who")) Said = WWT(TEXT("Nobody has that name"));
		else if (Why == TEXT("name")) Said = WWT(TEXT("A name has 3 to 16 letters or digits"));
		else Said = WWT(TEXT("There is no open world with that code or name"));
	}
	Changed();
}

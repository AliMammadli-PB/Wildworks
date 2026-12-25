#include "WWLine.h"
#include "WWDiary.h"
#include "WWSettings.h"
#include "WWText.h"
#include "WWWire.h"
#include "Containers/Ticker.h"
#include "Dom/JsonObject.h"
#include "IWebSocket.h"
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
		Get().Said = WWT(TEXT("Our server does not answer. Joining by IP works"));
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
	bKnown = bReach = false; Code.Reset(); Friends.Reset(); Asks.Reset(); Calls.Reset(); Joining.Reset();
	Changed();
}

void FWWLine::Tell(const TCHAR* Word, const TCHAR* Field, const FString& Value)
{
	if (!Socket || !Socket->IsConnected()) return;
	TSharedRef<FJsonObject> Said1 = MakeShared<FJsonObject>();
	Said1->SetStringField(TEXT("t"), Word);
	if (Field) Said1->SetStringField(Field, Value);
	FString Text;
	FJsonSerializer::Serialize(Said1, TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Text));
	Socket->Send(Text);
}

void FWWLine::Hello()
{
	auto* Mine = UWWUserSettings::Get();
	TSharedRef<FJsonObject> Said1 = MakeShared<FJsonObject>();
	Said1->SetStringField(TEXT("t"), TEXT("hi"));
	Said1->SetStringField(TEXT("key"), Mine->PersonKey());
	Said1->SetStringField(TEXT("name"), Mine->Nickname.Len() >= 3 ? Mine->Nickname : FString()); // shorter ones are seen by the friend in the world, but are nobody's own
	FString Text;
	FJsonSerializer::Serialize(Said1, TJsonWriterFactory<TCHAR, TCondensedJsonPrintPolicy<TCHAR>>::Create(&Text));
	if (Socket && Socket->IsConnected()) Socket->Send(Text);
	else Want();
}

void FWWLine::Open(bool bYes)
{
	bOpen = bYes;
	if (!bYes) { Code.Reset(); bReach = false; Tell(TEXT("shut")); Changed(); }
	else if (bKnown) Tell(TEXT("open"));
	else Want();
}

void FWWLine::Join(const FString& CodeOrName)
{
	Said.Reset();
	Joining = CodeOrName;
	if (!bKnown) { Want(); return; }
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
			if (const auto& F = V->AsObject()) Friends.Add({ F->GetStringField(TEXT("name")), F->GetBoolField(TEXT("on")), F->GetBoolField(TEXT("open")) });
		if (M->TryGetArrayField(TEXT("asks"), List)) for (const auto& V : *List) Asks.Add(V->AsString());
		const bool bFirst = !bKnown;
		bKnown = true;
		if (!bFirst) for (const auto& F : Friends) if (!Before.Contains(F.Name)) Note = WWF(TEXT("{0} is your friend now"), F.Name);
		if (bFirst && bOpen) Tell(TEXT("open"));
		if (!Joining.IsEmpty()) Join(FString(Joining));
	}
	else if (Word == TEXT("code")) { Code = M->GetStringField(TEXT("code")); bReach = false; M->TryGetBoolField(TEXT("reach"), bReach); UE_LOG(LogTemp, Display, TEXT("WW line: our world is %s"), *Code); }
	else if (Word == TEXT("taken")) Said = WWT(TEXT("Somebody else has that name"));
	else if (Word == TEXT("line"))
	{
		Partner = Who; bFriend = false;
		M->TryGetBoolField(TEXT("friend"), bFriend);
		Wire = FWWWire::Far([](const uint8* Data, int32 Size) { if (Get().Socket) Get().Socket->Send(Data, Size, true); }, [] { Get().Wire.Reset(); Get().Tell(TEXT("drop")); });
	}
	else if (Word == TEXT("gone")) { if (Wire) Wire->Over(); Wire.Reset(); }
	else if (Word == TEXT("asked")) Note = WWF(TEXT("{0} wants to be friends"), Who);
	else if (Word == TEXT("called"))
	{
		Calls.RemoveAll([&](const FCall& X) { return X.Name == Who; });
		Calls.Add({ Who, FPlatformTime::Seconds() });
		Note = WWF(TEXT("{0} invites you to their room"), Who);
	}
	else if (Word == TEXT("nay")) { WWNote(TEXT("co-op: the invitation was declined")); Note = WWF(TEXT("{0} cannot come just now"), Who); }
	else if (Word == TEXT("no"))
	{
		const FString Why = M->GetStringField(TEXT("why"));
		WWNote(TEXT("switchboard says no: %s"), *Why);
		if (Why == TEXT("full")) Said = WWT(TEXT("Two are in that world already"));
		else if (Why == TEXT("busy")) Said = WWT(TEXT("Too many tries. Wait a minute"));
		else if (Why == TEXT("who")) Said = WWT(TEXT("Nobody has that name"));
		else if (Why == TEXT("name")) Said = WWT(TEXT("A name has 3 to 16 letters or digits"));
		else Said = WWT(TEXT("There is no open world with that code or name"));
	}
	Changed();
}

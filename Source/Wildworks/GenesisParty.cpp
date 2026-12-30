// See GenesisParty.h.
#include "GenesisParty.h"
#include "GenesisCoop.h"
#include "GenesisLobby.h"
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWLine.h"
#include "WWSettings.h"
#include "WWTalk.h"
#include "WWText.h"
#include "WWVersion.h"
#include "Async/Async.h"
#include "Components/AudioComponent.h"
#include <atomic>
#define GX(A,E,T) GXPartySays(TEXT(A),TEXT(E),TEXT(T))
static FString GXPartySays(const TCHAR* Az,const TCHAR* En,const TCHAR* Turkish) {const int32 L=UWWUserSettings::Get()->Language;return L==1?Az:L==2?Turkish:En;}
// One thought of a robot, away from the game's thread, as at the table in the cellar.
struct FGXPartyMind
{
	std::atomic<bool> bStop{false},bDone{false};
	WWDomino::FPut Found;
};
static std::string GXPlain(const FString& V) {return std::string(TCHAR_TO_UTF8(*V));}
FString FGXParty::NameOf(const std::string& Said) {return UWWUserSettings::Shown(UWWUserSettings::Clean(FString(UTF8_TO_TCHAR(Said.c_str()))));}

FGXParty& FGXParty::Get() {static FGXParty Only;return Only;}
bool FGXParty::Host() const {return FGXCoop::Get().Open();}
bool FGXParty::Guest() const {const auto& Co=FGXCoop::Get();return Co.Guest()&&(Co.InRoom()||Co.Two()||!FWWLine::Get().RoomOf.IsEmpty());}
int32 FGXParty::Holds() const {return Is.Play!=WWParty::Pairs?2:FWWLine::Get().bMany?WWParty::Most:2;}
bool FGXParty::Laid() const {return Host()?Its.bOn:Is.bTable;}
void FGXParty::Note(const FString& Text,bool bSound)
{
	using namespace WWParty;
	auto* G=FGXCoop::Get().Here.Get();
	if (!G) return;
	G->Feedback(Text);G->ToastTime=6;
	G->Lobby->Tell(Text);
	if (bSound) G->C->Sound(G->C->UiSelect,1.f);
}

// ---- who says what to whom
void FGXParty::Tell(int32 Peer,const std::vector<uint8>& What)
{
	using namespace WWParty;
	if (What.empty()||What.size()>Longest) return;
	auto& Far=FWWLine::Get();
	if (Host()) {if (Peer>=10) Far.Pass(Peer-10,What.data(),int32(What.size()));else if (Peer==1) FGXCoop::Get().Party(What.data(),int32(What.size()));}
	else if (!Far.RoomOf.IsEmpty()) Far.Pass(0,What.data(),int32(What.size()));
	else FGXCoop::Get().Party(What.data(),int32(What.size()));
}
void FGXParty::TellAll(const std::vector<uint8>& What,int32 But) {for (const auto& X:Mates) if (X.bIn&&X.Peer!=But) Tell(X.Peer,What);}
void FGXParty::Hear(int32 Peer,const uint8* Data,int32 Size)
{
	using namespace WWParty;
	FIn In1(Data,size_t(FMath::Max(0,Size)));
	const auto Its1=In1.What();
	auto* Set=UWWUserSettings::Get();
	auto& Co=FGXCoop::Get();
	if (Its1==ESays::Voice)
	{
		// One at a time, so that two voices do not chop each other up: whoever has begun is heard until they have been quiet for half a second.
		const double Now=FPlatformTime::Seconds();
		int32 By=In1.Up(100);
		if (In1.bBad||Size<4) return;
		if (Host()) {const auto* X=Of(Peer);if (!X||!X->bIn) return;By=Peer;}
		if (VoiceBy!=By&&Now-VoiceAt<.5) return;
		VoiceBy=By;VoiceAt=Now;
		if (Host()) {FOut Out(ESays::Voice);Out.U8(By);Out.B.insert(Out.B.end(),Data+2,Data+Size);TellAll(Out.B,Peer);}
		if (auto* G=Co.Here.Get();G&&Set->TalkMode!=2)
		{
			TArray<uint8> Piece(Data+2,Size-2);
			G->MateVoice=FWWTalk::Get().Hear(G->C,G->MateVoice,Piece,Set->FriendVolume,0,0);
		}
		return;
	}
	if (Host())
	{
		auto* X=Of(Peer);
		if (!X) return;
		X->Heard=FPlatformTime::Seconds();
		if (Its1==ESays::Hello)
		{
			if (Peer<10||X->bIn) return;
			const int32 Speech=In1.U16();
			const std::string Version=In1.Text(),Key=In1.Text(),Name=In1.Text();
			const int32 Coat=In1.U8();
			if (!In1.Good()||Key.empty()) return;
			if (Speech!=FGXCoop::Speech||FString(UTF8_TO_TCHAR(Version.c_str()))!=WW_VERSION) {Tell(Peer,FOut(ESays::No).U8(1).Text(GXPlain(WW_VERSION)).B);FWWLine::Get().Send(Peer-10);Gone(Peer);return;}
			X->Key=FString(UTF8_TO_TCHAR(Key.c_str()));X->Name=UWWUserSettings::Clean(FString(UTF8_TO_TCHAR(Name.c_str())));X->Coat=Coat;
			const auto* From=FWWLine::Get().Room.FindByPredicate([&](const FWWLine::FIn& Y){return Y.N==Peer-10;});
			if ((From&&From->bFriend)||Knows(X->Key)) Knock(Peer,true); // a friend from the list does not knock
			return;
		}
		if (!X->bIn) return;
		if (Its1==ESays::Here) {const int32 At=In1.Up(Ats),Load=In1.Up(101);if (In1.Good()) {X->At=At;X->Load=Load;}}
		else if (Its1==ESays::Act) {WWDomino::FAct A;if (A.Unpack(Data,size_t(Size))&&Its.Act(Peer,A)&&Its.Of(Peer)==Sleeps) Sleeps=-1;}
		else if (Its1==ESays::Sit) Seat(Peer);
		else if (Its1==ESays::Rise) Its.Rise(Peer);
		else if (Its1==ESays::Dare&&Co.Two()) {FDare D;if (D.Unpack(Data,size_t(Size))) Dares(D);}
		else if (Its1==ESays::Chess&&Co.Two()&&Peer==1) {WWPair::FWord W;if (W.Unpack(Data,size_t(Size))) Chess(W);}
		return;
	}
	if (!Guest()) return;
	switch (Its1)
	{
	case ESays::No:
	{
		const int32 Why=In1.Up(6);
		const std::string Version=In1.Text();
		if (!In1.Good()) return;
		if (Why==4) {Note(GX("Masada boş yer yoxdur","There is no free seat at the table","Masada boş yer yok"),false);return;}
		if (Co.Two()||Co.InRoom()) return; // over the line of two FGXCoop says that itself
		Co.Leave(Why==1?WWF(TEXT("Your friend's game is {0}, yours is {1}"),FString(UTF8_TO_TCHAR(Version.c_str())),FString(WW_VERSION)):Why==3?GX("Dünya iki nəfərlikdir, oyun başladı","A world is for two, and it has begun","Dünya iki kişilik, oyun başladı"):WWT(TEXT("The friend said no")));
		return;
	}
	case ESays::Lobby:
	{
		FLobby Now;
		if (!Now.Unpack(Data,size_t(Size))) return;
		const bool bFirst=Is.Who.empty()||!Is.You;
		Is=Now;
		if (!Is.bTable) bSeen=bShown=bAway=bOffer=false;
		if (bFirst&&!Co.Two()) if (auto* G=Co.Here.Get()) {G->C->Sound(G->C->UiSelect,1.f);if (G->Title&&!G->bLobby) G->OpenLobby(true);}
		return;
	}
	case ESays::Over1: // a world begins, and the line of two is free
		if (!FWWLine::Get().RoomOf.IsEmpty()) Co.Call(FString(Co.Called));
		return;
	case ESays::Table:
	{
		if (bAway) return;
		WWDomino::FSeen Now;
		if (!Now.Unpack(Data,size_t(Size))) return;
		const bool bNew=!bSeen;
		if (Now.Did==WWDomino::EDid::Dealt&&(bNew||Now.Serial!=Seen.Serial)) Went++;
		Seen=Now;bSeen=true;MyDareAt=0;
		if (const auto* G=Co.Here.Get();bNew) {bShown=G&&(G->Title||G->C->bMenu||Co.Two());bOffer=!bShown;} // in a world of their own nobody is torn out of what they do
		return;
	}
	case ESays::Rise:
		if (bSeen) Note(GX("Masa yığışdırıldı","The table has been cleared away","Masa toplandı"),false);
		bSeen=bShown=bAway=bOffer=false;Is.bTable=false;
		return;
	case ESays::Dare: {FDare D;if (Co.Two()&&D.Unpack(Data,size_t(Size))) Dares(D);return;}
	case ESays::Chess: {WWPair::FWord W;if (Co.Two()&&W.Unpack(Data,size_t(Size))) Chess(W);return;}
	default: return;
	}
}

// ---- the lobby
void FGXParty::Invite(const FString& Name)
{
	using namespace WWParty;
	auto& Co=FGXCoop::Get();
	if (!Co.Open()) {if (Co.Role!=FGXCoop::ERole::Alone) return;Co.Switch();}
	if (!Co.Open()) return;
	Asked.Add(Name,FPlatformTime::Seconds());
	ToCall.Add(Name); // Tick: the switchboard may not know our world yet, and would drop it without a word
}
double FGXParty::InvitedFor(const FString& Name) const
{
	using namespace WWParty;
	const double* At=Asked.Find(Name);
	return At?FMath::Max(0.,180-(FPlatformTime::Seconds()-*At)):0;
}
void FGXParty::Send(int32 Peer)
{
	using namespace WWParty;
	if (!Host()) return;
	if (Peer==1) {FGXCoop::Get().Answer(false);return;}
	Tell(Peer,FOut(ESays::No).U8(2).Text("").B);
	FWWLine::Get().Send(Peer-10);Gone(Peer);
}
void FGXParty::Knock(int32 Peer,bool bYes)
{
	using namespace WWParty;
	auto* X=Of(Peer);
	if (!X||X->bIn) return;
	if (!bYes) {Send(Peer);return;}
	X->bIn=true;Asked.Remove(X->Name);Let.Add(X->Key);
	Told1.clear();
	if (const auto* G=FGXCoop::Get().Here.Get();G&&G->Title) Note(WWF(TEXT("{0} is in the lobby"),UWWUserSettings::Shown(X->Name)));
	if (Its.bOn) for (const auto& Y:Its.Seat) if (Y.Is==WWDomino::ESeat::Away&&Y.Key==GXPlain(X->Key)) {Seat(Peer);break;} // back at the table they fell from
}
void FGXParty::Change(int32 A,int32 B) {if (Host()&&A>=0&&B>=0&&A<WWParty::Most&&B<WWParty::Most) Swap(Is.Seat[A],Is.Seat[B]);}
void FGXParty::Gone(int32 Peer)
{
	using namespace WWParty;
	Its.Rise(Peer);
	Mates.RemoveAll([&](const FMate& X){return X.Peer==Peer;});
	for (int& X:Is.Seat) if (X==Peer) X=-1;
}
void FGXParty::Start()
{
	using namespace WWParty;
	if (Is.Play==Duo||Is.Play==Pairs) {if (Host()) Lay(Is.Kind,Is.Play==Duo?2:4,Is.Level);return;}
	auto& Co=FGXCoop::Get();
	const auto* Second=Mates.FindByPredicate([](const FMate& X){return X.bIn&&X.Peer>=10;});
	if (Host()&&!Co.InRoom()&&Second) {Tell(Second->Peer,FOut(ESays::Over1).B);GoAt=FPlatformTime::Seconds()+10;return;} // the world goes over the line of two: they come over to it first
	Begin();
}
void FGXParty::Begin()
{
	using namespace WWParty;
	GoAt=0;
	auto& Co=FGXCoop::Get();
	auto* G=Co.Here.Get();
	if (!G) return;
	Clear();
	for (const auto& X:TArray<FMate>(Mates)) if (X.Peer>=10) {Tell(X.Peer,FOut(ESays::No).U8(3).Text("").B);FWWLine::Get().Send(X.Peer-10);Gone(X.Peer);}
	if (Co.InRoom()) Co.Begin();
	if (!G->Title) return;
	const bool bAgain=Is.Play==Again&&G->Kept.IsValidIndex(Slot-1)&&G->Kept[Slot-1].bWhole;
	G->OpenLobby(false);
	if (bAgain) G->Play(0,false,Slot);
	else {G->Title=2;G->TitleRow=0;}
}
// By the host, a few times a second: who is here is what the two lines say. Everybody is told when something has changed, and every two seconds.
void FGXParty::Lobby()
{
	using namespace WWParty;
	auto& Co=FGXCoop::Get();
	auto& Far=FWWLine::Get();
	const auto* G=Co.Here.Get();
	const double Now=FPlatformTime::Seconds();
	const bool bWorld=G?!G->Title:Co.bStarting;
	Far.Places(bWorld||Co.bStarting?0:WWParty::Most-1);
	const bool bOne=Co.InRoom()||Co.Stage>=FGXCoop::EStage::Loading;
	auto* One=Of(1);
	if (!bOne&&One) Gone(1);
	else if (bOne)
	{
		if (!One) {auto& X=Mates.AddDefaulted_GetRef();X.Peer=1;X.Name=Co.FriendId;X.Key=Co.Key;Asked.Remove(X.Name);Knock(1,true);One=Of(1);}
		if (One) {One->Coat=Co.Jacket;One->Heard=Now;if (Co.TheyLoad>=0) {One->At=Loading;One->Load=FMath::Clamp(FMath::RoundToInt32(Co.TheyLoad*100),0,100);}else if (One->At==Loading) One->At=Ready;}
	}
	for (const auto& X:TArray<FMate>(Mates)) if (X.Peer>=10&&(Now-X.Heard>60||!Far.Room.ContainsByPredicate([&](const FWWLine::FIn& Y){return Y.N==X.Peer-10;})))
	{
		if (X.bIn) Note(WWF(TEXT("{0} has left"),UWWUserSettings::Shown(X.Name)),false);
		if (Now-X.Heard>60) Far.Send(X.Peer-10);
		Gone(X.Peer);
	}
	for (const auto& Y:Far.Room) if (!Of(Y.N+10)) {auto& X=Mates.AddDefaulted_GetRef();X.Peer=Y.N+10;X.Name=Y.Name;X.Heard=Now;}

	// Everybody has a seat; the first one to come sits opposite the host, so they play together.
	auto Seated=[&](int32 Peer){for (const int X:Is.Seat) if (X==Peer) return true;return false;};
	for (int& X:Is.Seat) if (X>0&&(!Of(X)||!Of(X)->bIn)) X=-1;
	if (!Seated(0)) for (int& X:Is.Seat) if (X<0) {X=0;break;}
	int32 Mine=0;while (Is.Seat[Mine]!=0&&Mine<3) Mine++;
	for (const auto& X:Mates) if (X.bIn&&!Seated(X.Peer)) for (const int32 At:{(Mine+2)%4,(Mine+1)%4,(Mine+3)%4}) if (Is.Seat[At]<0) {Is.Seat[At]=X.Peer;break;}

	Is.Who.clear();Is.You=0;
	const auto* Set=UWWUserSettings::Get();
	FWho Me;Me.Name=GXPlain(Set->Nick());Me.Coat=FMath::Clamp(Set->Jacket,0,5);
	if (Co.bStarting||(Co.Stage==FGXCoop::EStage::Loading)) {Me.At=Loading;Me.Load=G&&!G->Title?FMath::Clamp(FMath::RoundToInt32(G->LoadShown*100),0,100):0;}
	Is.Who.push_back(Me);
	for (const auto& X:Mates) if (X.bIn) {FWho W;W.Peer=X.Peer;W.Name=GXPlain(X.Name);W.Coat=FMath::Clamp(X.Coat,0,5);W.At=X.At;W.Load=X.Load;Is.Who.push_back(W);}
	Is.bTable=Its.bOn;Is.bInWorld=bWorld;Is.bStarts=Co.bStarting||Goes();
	Is.Day=G&&Is.Play==Again&&G->Kept.IsValidIndex(Slot-1)?FMath::Clamp(FMath::FloorToInt32((G->Kept[Slot-1].Time/180+8)/24)+1,0,65535):0;
	if (auto Now1=Is.Pack();Now1!=Told1||Now-ToldAt>2)
	{
		ToldAt=Now;
		for (const auto& X:Mates) if (X.bIn) {Is.You=X.Peer;Tell(X.Peer,Is.Pack());}
		Is.You=0;Told1=MoveTemp(Now1);
	}
}
void FGXParty::Tick(float Dt)
{
	using namespace WWParty;
	auto& Co=FGXCoop::Get();
	auto& Far=FWWLine::Get();
	auto* G=Co.Here.Get();
	const double Now=FPlatformTime::Seconds();
	if (!Co.Two()) Pair=WWPair::FPair(); // it is played by the two in one world
	else ChessOut();
	if (!ToCall.IsEmpty()&&Far.Up()&&!Far.Code.IsEmpty())
	{
		for (const FString& Who:ToCall) if (Asked.Contains(Who)) {Asked[Who]=Now;Far.Tell(TEXT("call"),TEXT("name"),Who);}
		ToCall.Reset();
	}
	for (const FString& Who:Far.Nays) Asked.Remove(Who);
	Far.Nays.Reset();
	for (auto It=Asked.CreateIterator();It;++It) if (Now-It.Value()>180) It.RemoveCurrent();
	if (DareAt>0&&(Now-DareAt>45||!Co.Two())) DareAt=0;
	if (MyDareAt>0&&(Now-MyDareAt>45||!Co.Two())) MyDareAt=0;
	Far.Place(bSeen?TEXT("table"):In()&&(!G||G->Title)?TEXT("lobby"):G&&!G->Title?TEXT("world"):TEXT(""));
	if (Host()) Hosts(Dt);
	else if (Guest())
	{
		if (!Far.RoomOf.IsEmpty()&&!bHello)
		{
			bHello=true;
			auto* Set=UWWUserSettings::Get();
			Tell(0,FOut(ESays::Hello).U16(FGXCoop::Speech).Text(GXPlain(WW_VERSION)).Text(GXPlain(Set->PersonId())).Text(GXPlain(Set->Nick())).U8(FMath::Clamp(Set->Jacket,0,5)).B);
		}
		if (Now-HereAt>3)
		{
			HereAt=Now;
			Tell(0,FOut(ESays::Here).U8(G&&!G->Title&&!G->bGuest?Busy:Ready).U8(0).B);
		}
		// What the host of the room says comes by itself; from the line of two FGXCoop hands it on.
		auto Come=MoveTemp(Far.Inbox);Far.Inbox.Reset();
		for (const auto& X:Come) {if (Far.RoomOf.IsEmpty()) break;Hear(0,X.Data.GetData(),X.Data.Num());}
	}
	else if (!Is.Who.empty()||bSeen||bHello) Over();
}
void FGXParty::Hosts(float Dt)
{
	using namespace WWParty;
	Lobby();
	auto& Far=FWWLine::Get();
	auto Come=MoveTemp(Far.Inbox);Far.Inbox.Reset();
	for (const auto& X:Come) Hear(X.N+10,X.Data.GetData(),X.Data.Num());
	if (GoAt>0&&(FGXCoop::Get().InRoom()||FPlatformTime::Seconds()>GoAt)) Begin();
	Table(Dt);
}
void FGXParty::Over()
{
	using namespace WWParty;
	if (Mind) Mind->bStop=true;
	Mind.Reset();
	Its=WWDomino::FHost();
	Mates.Reset();Asked.Reset();ToCall.Reset();Let.Reset();Told1.clear();Sleeps=-1;
	Is.Who.clear();Is.You=0;Is.bTable=Is.bInWorld=Is.bStarts=false;
	for (int& X:Is.Seat) X=-1;
	bSeen=bShown=bAway=bHello=bOffer=false;
	GoAt=DareAt=MyDareAt=0;VoiceBy=-1;
	FWWLine::Get().Inbox.Reset();
}

// ---- the table
void FGXParty::Lay(int32 Kind,int32 Seats,int32 Level)
{
	using namespace WWParty;
	if (!Host()) return;
	if (Its.bOn) Clear();
	auto* Set=UWWUserSettings::Get();
	Its=WWDomino::FHost();
	Its.Luck=uint64(FPlatformTime::Cycles64())*2654435761ull^uint64(FMath::Rand32());
	auto Put=[&](int32 Peer,int32 Where)
	{
		if (Peer==0) Its.Sit(0,"host",GXPlain(Set->Nick()),FMath::Clamp(Set->Jacket,0,5),Where);
		else if (const auto* X=Of(Peer);X&&X->bIn) Its.Sit(Peer,GXPlain(X->Key),GXPlain(X->Name),FMath::Clamp(X->Coat,0,5),Where);
	};
	if (Seats==2)
	{
		Put(0,0);
		if (const auto* X=Mates.FindByPredicate([](const FMate& Y){return Y.bIn;})) Put(X->Peer,1);
	}
	else for (int32 I=0;I<WWParty::Most;I++) if (Is.Seat[I]>=0) Put(Is.Seat[I],I);
	Its.Begin(FMath::Clamp(Kind,0,1),Seats,FMath::Clamp(Level,0,2));
	Waited=0;WaitsAt=0;Sleeps=-1;
	MyDareAt=DareAt=0;
	WWNote(TEXT("dominoes for %d are laid, %d of them people"),Seats,Its.Humans());
	Look();
	bShown=bSeen;
}
void FGXParty::Look()
{
	using namespace WWParty;
	Its.bNews=false;
	for (int32 I=0;I<Its.M.Seats;I++)
	{
		const auto& X=Its.Seat[I];
		if (X.Is!=WWDomino::ESeat::Human) continue;
		if (X.Peer>0) {Tell(X.Peer,Its.See(I).Pack());continue;}
		const auto Now=Its.See(I);
		if (Now.Did==WWDomino::EDid::Dealt&&(!bSeen||Now.Serial!=Seen.Serial)) Went++;
		Seen=Now;bSeen=true;
	}
}
void FGXParty::Act(WWDomino::FAct A)
{
	using namespace WWParty;
	if (!bSeen) return;
	A.Serial=Seen.Serial;
	if (!Host()) {Tell(0,A.Pack());return;}
	if (Its.Act(0,A)&&Its.Of(0)==Sleeps) Sleeps=-1;
	if (Its.bNews) Look();
}
void FGXParty::Seat(int32 Peer)
{
	using namespace WWParty;
	if (!Its.bOn) return;
	const auto* X=Of(Peer);
	auto* Set=UWWUserSettings::Get();
	const int32 At=Peer?X&&X->bIn?Its.Sit(Peer,GXPlain(X->Key),GXPlain(X->Name),FMath::Clamp(X->Coat,0,5)):-1:Its.Sit(0,"host",GXPlain(Set->Nick()),FMath::Clamp(Set->Jacket,0,5));
	if (At<0&&Peer) Tell(Peer,FOut(ESays::No).U8(4).Text("").B);
	if (At<0&&!Peer) Note(GX("Masada boş yer yoxdur","There is no free seat at the table","Masada boş yer yok"),false);
	Look();
	if (!Peer&&At>=0) bShown=true;
}
void FGXParty::Sit()
{
	using namespace WWParty;
	bOffer=false;
	if (!Laid()&&!bSeen) return;
	if (bSeen) {bShown=true;return;}
	if (Host()) Seat(0);
	else {bAway=false;Tell(0,FOut(ESays::Sit).B);}
}
void FGXParty::Rise()
{
	using namespace WWParty;
	bShown=bOffer=false;
	if (!bSeen) return;
	bSeen=false;
	if (Host())
	{
		Its.Rise(0);
		if (!Its.Humans()) Clear(); // nobody sits there any more
	}
	else {bAway=true;Tell(0,FOut(ESays::Rise).B);}
}
void FGXParty::Clear()
{
	using namespace WWParty;
	if (!Host()) return;
	if (Mind) Mind->bStop=true;
	Mind.Reset();
	const bool bWas=Its.bOn;
	Its=WWDomino::FHost();
	bSeen=bShown=bOffer=false;
	if (bWas) TellAll(FOut(ESays::Rise).B);
}
void FGXParty::Table(float Dt)
{
	using namespace WWParty;
	if (!Its.bOn) return;
	if (WaitsAt!=Its.Serial) {WaitsAt=Its.Serial;Waited=0;if (Mind) Mind->bStop=true;Mind.Reset();}
	auto& M=Its.M;
	if (!Its.Humans()) {if (Its.bNews) Its.bNews=false;return;} // it waits for somebody to come back
	Waited+=FMath::Min(Dt,.25f);
	if (M.bEnded)
	{
		bool bAny=false;
		int32 Slow=0;
		for (const auto& X:Its.Seat) if (X.Is==WWDomino::ESeat::Human) {bAny|=X.bReady;Slow+=!X.bReady;}
		if (!bAny) Waited=0;
		if (bAny&&(!Slow||Waited>45)) Its.NextHand(); // who is slow is not waited for longer than this
	}
	else if (Its.Passes()) {if (Waited>=1.6f) Its.Pass();}
	else if (const bool bLate=!Its.Robots()&&Waited>(Sleeps==M.Now.Turn?4:90);Its.Robots()||bLate) // a robot's move, or that of somebody who has gone from the keyboard
	{
		if (bLate) Sleeps=M.Now.Turn;
		if (M.Now.MayDraw())
		{
			TArray<int32> There;
			for (int32 I=0;I<WWDomino::Tiles;I++) if (M.Now.Market[I]>=0) There.Add(I);
			if (There.Num()&&(bLate||Waited>=.7f)) Its.Draw(There[FMath::RandRange(0,There.Num()-1)]);
		}
		else if (!Mind)
		{
			Mind=MakeShared<FGXPartyMind,ESPMode::ThreadSafe>();
			Least=bLate?0:FMath::FRandRange(.9f,1.9f);
			AsyncTask(ENamedThreads::AnyBackgroundThreadNormalTask,[Its1=Mind,Match1=M,Level1=Its.Level,Seed=uint64(FPlatformTime::Cycles64())]
			{
				Its1->Found=WWDomino::Think(Match1,Level1,Seed,&Its1->bStop);
				Its1->bDone=true;
			});
		}
		else if (Mind->bDone&&Waited>=Least) {const auto Found=Mind->Found;Mind.Reset();if (!Found.None()) Its.Lay(Found);}
	}
	if (Its.bNews) Look();
}

// ---- in a world of two
void FGXParty::Dare(int32 Kind,int32 Seats,int32 Level)
{
	using namespace WWParty;
	if (!FGXCoop::Get().Two()) return;
	Dared.Kind=Kind;Dared.Seats=Seats;Dared.Level=Level;Dared.Says=0;
	MyDareAt=FPlatformTime::Seconds();
	Tell(1,Dared.Pack());
	Note(WWF(TEXT("{0} is asked to the table"),FGXCoop::Get().Friend),false);
}
void FGXParty::DareSays(bool bYes)
{
	using namespace WWParty;
	if (DareAt<=0) return;
	DareAt=0;
	FDare D=Dared;D.Says=bYes?1:2;
	bAway=false;
	if (bYes&&Host()) Lay(D.Kind,D.Seats,D.Level);
	else Tell(Host()?1:0,D.Pack());
}
void FGXParty::Dares(const WWParty::FDare& D)
{
	using namespace WWParty;
	auto* G=FGXCoop::Get().Here.Get();
	if (!G) return;
	if (!D.Says)
	{
		if (bSeen) return;
		if (MyDareAt>0&&Host()&&D.Kind==Dared.Kind&&D.Seats==Dared.Seats) {Lay(D.Kind,D.Seats,D.Level);return;} // both have asked at once
		Dared=D;DareAt=FPlatformTime::Seconds();
		return;
	}
	if (MyDareAt<=0) return;
	MyDareAt=0;
	if (D.Says==2) Note(WWF(TEXT("{0} cannot play just now"),FGXCoop::Get().Friend),false);
	else if (Host()) Lay(Dared.Kind,Dared.Seats,Dared.Level);
}

// Chess: what is said about it. The table itself looks at Pair and does the rest.
void FGXParty::ChessOut()
{
	for (const auto& W:Pair.Out) Tell(Host()?1:0,W.Pack());
	Pair.Out.clear();
}
void FGXParty::Chess(const WWPair::FWord& W)
{
	const FString& Friend=FGXCoop::Get().Friend;
	switch (Pair.Hear(W,Host()))
	{
	case WWPair::ENews::Asked:Note(FString::Format(*GX("{0} səni şahmata çağırır. Evin zirzəmisindəki şahmat masasına otur","{0} asks you to a game of chess. Sit down at the chess table in the cellar of the house","{0} seni satranca çağırıyor. Evin bodrumundaki satranç masasına otur"),{Friend}));break;
	case WWPair::ENews::TakenBack:Note(FString::Format(*GX("{0} şahmat dəvətini geri götürdü","{0} has taken back the invitation to chess","{0} satranç davetini geri aldı"),{Friend}),false);break;
	case WWPair::ENews::Ended:Note(FString::Format(*GX("{0} şahmat oyununu bağladı","{0} has closed the game of chess","{0} satranç oyununu kapattı"),{Friend}),false);break;
	default:break;
	}
	ChessOut();
}

// ---- voices
bool FGXParty::Talks() const
{
	using namespace WWParty;
	if (FGXCoop::Get().Two()) return false; // there one is heard from where one stands
	return Host()?Mates.ContainsByPredicate([](const FMate& X){return X.bIn;}):Guest();
}
void FGXParty::Say(TArray<uint8>& Piece)
{
	using namespace WWParty;
	if (Piece.IsEmpty()||Piece.Num()>1500) return;
	FOut Out(ESays::Voice);Out.U8(0);
	Out.B.insert(Out.B.end(),Piece.GetData(),Piece.GetData()+Piece.Num());
	if (!Host()) {Tell(0,Out.B);return;}
	if (VoiceBy>0&&FPlatformTime::Seconds()-VoiceAt<.5) return; // somebody else is speaking
	TellAll(Out.B);
}
FString FGXParty::Speaker() const
{
	using namespace WWParty;
	if (VoiceBy<0||FPlatformTime::Seconds()-VoiceAt>.5) return FString();
	for (const auto& X:Is.Who) if (X.Peer==VoiceBy) return NameOf(X.Name);
	return FString();
}
#undef GX

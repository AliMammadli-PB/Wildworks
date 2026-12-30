// One game of Tools/two: a title screen and a world without a picture, driven by lines on stdin (two.py), telling what goes on by lines on stdout.
#include "net.h"
#define private public // the noise below is put on the line by hand
#include "game.h"
#undef private
#include "GenesisCoop.h"
#include "GenesisParty.h"
#include "WWLine.h"
#include "WWVersion.h"
#include <clocale>
#include <csignal>
#include <iostream>
#include <sstream>
bool GCable=true;int64 GWsOut=0,GWsIn=0;
static std::string GTook; // the last move of the friend at the chess board
static FString GVer=TEXT("0.9.8 b20");
const TCHAR* WWVer() {return *GVer;}
void WWSays(const char* Kind,const FString& Text) {printf("%s %.2f %s\n",Kind,FPlatformTime::Seconds()-1000,WWU8(Text).c_str());fflush(stdout);}
void UWWUserSettings::SaveSettings() {WWSays("back",FString::Printf(TEXT("to=%s name=%s"),*BackTo,*BackName));}

static bool GPaused=false;                // the engine's own pause: the session is not ticked
static FString GNext;static bool GTravels=false;
static float GStall=.3f,GPicture=.5f;     // loading: so long nothing at all runs, and so long the loading picture stands
static UGenesisSave* GSlot[4]={};         // the saved games
static std::vector<std::string> GVoices;
static UGenesisSession* G=nullptr;static AWWCharacter* C=nullptr;
static double GPlacedAt=0;static bool GPlays=false;

void UGenesisSave::Connect() {Index.Reset();for (int32 I=0;I<Units.Num();I++) Index.Add(Units[I].Id,I);}
const FGenesisDef* UGenesisSave::Def(FName K) const {static FGenesisDef One;return K.IsNone()||K=="Nonsense"?nullptr:&One;}
void UGameplayStatics::SetGamePaused(const UObject*,bool bOn) {if (bOn!=GPaused) WWSays("paused",bOn?TEXT("1"):TEXT("0"));GPaused=bOn;}
void UGameplayStatics::OpenLevel(const UObject*,FName Map,bool,const FString& Options) {GNext=Map.ToString()+TEXT("?")+Options;GTravels=true;}
static void Whole(FArchive& Ar,UGenesisSave& S) // stands for the engine's own writing of a save
{
	FGXPerson P=S.Person();P.Key=TEXT("-");
	Ar<<S.Time<<S.NextId<<S.Era<<S.Units<<S.Links<<S.Trucks<<S.Cut<<S.CutWhere<<S.CutAt<<S.Pruned<<S.Wounds<<S.Collected<<S.Found<<S.Milestones<<S.Made<<S.Auto<<S.Core<<S.Walked<<S.Drops<<S.Lifted<<S.LiftedAt<<S.Awakened<<S.Chess<<S.Domino<<S.Boat<<S.BoatAt<<P;
	if (Ar.IsLoading()) S.Be(P);
}
bool UGameplayStatics::SaveGameToMemory(UGenesisSave* S,TArray<uint8>& Out) {FMemoryWriter Ar(Out);Whole(Ar,*S);return true;}
USaveGame* UGameplayStatics::LoadGameFromMemory(const TArray<uint8>& From) {auto* S=new UGenesisSave;FMemoryReader Ar(From);Whole(Ar,*S);if (Ar.IsError()) {delete S;return nullptr;}S->Connect();return S;}

void UGenesisSession::Feedback(const FString& Text) {Toast=Text;WWSays("toast",Text);}
void UGenesisSession::Self(const char* What) {WWSays("self",FString(WWWide(What)));}
void UGenesisSession::OpenLobby(bool bOpen) {if (bLobby!=bOpen) WWSays("lobby",bOpen?TEXT("1"):TEXT("0"));bLobby=bOpen;if (bOpen) {if (Title) FGXCoop::Get().bStarting=false;FGXCoop::Get().Watch();FWWLine::Get().Want();}}
void UGenesisSession::Play(int32,bool Fresh,int32 N,bool) {UGameplayStatics::OpenLevel(C,TEXT("/Game/Maps/Island"),true,FString::Printf(TEXT("gxplay?gxslot=%d%s"),N,Fresh?TEXT("?gxfresh"):TEXT("")));}
void UGenesisSession::SkipNight() {S->Time+=4000;WWSays("night",FString());}
FGXStand UGenesisSession::Standing() const {FGXStand T;T.At=C->Loc;T.Yaw=float(C->View.Yaw);T.Held=S->Held;T.Bits=uint16((C->bMenu?FGXStand::Busy:0)|(bHurt?FGXStand::Hurt:0));return T;}

FWWTalk& FWWTalk::Get() {static FWWTalk One;return One;}
void FWWTalk::Listen(bool bWanted,float,TFunctionRef<void(TArray<uint8>&)> Out) {static double Next=0;if (!bWanted||FPlatformTime::Seconds()<Next) return;Next=FPlatformTime::Seconds()+.04;TArray<uint8> P;for (int I=0;I<120;I++) P.Add(uint8(I*7));Out(P);}
UAudioComponent* FWWTalk::Hear(UObject*,UAudioComponent* From,const TArray<uint8>& Piece,float,float,float) {bool bSame=Piece.Num()==120;for (int I=0;bSame&&I<120;I++) bSame=Piece[I]==uint8(I*7);WWSays("voice",bSame?TEXT("whole"):TEXT("BROKEN"));return From;}
void FWWTalk::Close() {}

static void Begins(const FString& Url) // a map has been loaded (UGenesisSession's start)
{
	auto& Co=FGXCoop::Get();
	const auto Has=[&](const TCHAR* What){return Url.Contains(What);};
	C=new AWWCharacter;G=new UGenesisSession;G->C=C;GPaused=false;
	C->PC.bTalkKey=false;
	Co.Here=G;
	Co.Watch();
	if (Has(TEXT("gxguest")))
	{
		G->bGuest=G->NoSave=true;
		G->S=static_cast<UGenesisSave*>(UGameplayStatics::LoadGameFromMemory(Co.World));
		if (!G->S) {Co.Leave(TEXT("The friend's world could not be read"));return;}
	}
	else if (Has(TEXT("gxplay")))
	{
		const size_t P=Url.S.find(L"gxslot=");G->SlotNo=P==std::wstring::npos?1:Url[int32(P)+7]-'0';
		if (Has(TEXT("gxfresh"))||!GSlot[G->SlotNo]) {GSlot[G->SlotNo]=new UGenesisSave;GSlot[G->SlotNo]->Walked.SetNum(64);GSlot[G->SlotNo]->NextId=1;}
		G->S=GSlot[G->SlotNo];G->S->Connect();
	}
	else {G->Title=1;G->S=new UGenesisSave;G->bPlaced=G->bReady=true;for (int32 I=1;I<4;I++) G->Kept.Add({GSlot[I]!=nullptr,GSlot[I]?GSlot[I]->Time:0});}
	for (int32 I=0;I<G->S->Units.Num();I++) G->Bodies.AddDefaulted_GetRef();
	C->Pack.Stacks=G->S->Bag;C->Loc=G->S->Location;
	GPlacedAt=FPlatformTime::Seconds()+GPicture;
	WWSays("map",Url);
}
static void Ends() {if (G->S&&!G->Title&&!G->bGuest) {G->S->Bag=C->Pack.Stacks;G->S->Location=C->Loc;}FGXCoop::Get().Closing(G);G=nullptr;C=nullptr;} // what it was is left lying: nobody may look at it any more
static void State()
{
	auto& Co=FGXCoop::Get();auto& Pa=FGXParty::Get();auto& L=FWWLine::Get();
	auto Q=[](const FString& S){return FJsonSerializer::Quoted(S);};
	std::wostringstream O;
	const auto* S=G?G->S:nullptr;
	O<<L"{\"role\":"<<int(Co.Role)<<L",\"stage\":"<<int(Co.Stage)<<L",\"room\":"<<(Co.InRoom()?1:0)<<L",\"asks\":"<<(Co.Asks()?1:0)<<L",\"two\":"<<(Co.Two()?1:0)<<L",\"friend\":"<<Q(Co.Friend)<<L",\"says\":"<<Q(Co.Says())<<L",\"theyload\":"<<Co.TheyLoad
		<<L",\"title\":"<<(G?G->Title:-1)<<L",\"placed\":"<<(G&&G->bPlaced?1:0)<<L",\"guest\":"<<(G&&G->bGuest?1:0)<<L",\"menu\":"<<(C&&C->bMenu?1:0)<<L",\"paused\":"<<(GPaused?1:0)<<L",\"lobby\":"<<(G&&G->bLobby?1:0)<<L",\"break\":"<<(Co.bBreak?1:0);
	O<<L",\"up\":"<<(L.Up()?1:0)<<L",\"name\":"<<Q(L.Name)<<L",\"code\":"<<Q(L.Code)<<L",\"reach\":"<<(L.bReach?1:0)<<L",\"said\":"<<Q(L.Said)<<L",\"roomof\":"<<Q(L.RoomOf)<<L",\"back\":"<<Q(UWWUserSettings::Get()->BackTo);
	O<<L",\"friends\":{";bool b=false;for (const auto& F:L.Friends) {O<<(b?L",":L"")<<Q(F.Name)<<L":\""<<(F.bOn?L"on":L"off")<<(F.bOpen?L" open ":L" ")<<F.At.S<<L"\"";b=true;}
	O<<L"},\"asked\":[";b=false;for (const auto& F:L.Asks) {O<<(b?L",":L"")<<Q(F);b=true;}
	O<<L"],\"calls\":[";b=false;for (const auto& F:L.Calls) {O<<(b?L",":L"")<<Q(F.Name);b=true;}
	O<<L"],\"near\":[";b=false;for (const auto& F:FWWNear::Get().Games) {O<<(b?L",":L"")<<Q(F.Name+TEXT(" ")+F.Where);b=true;}
	O<<L"],\"who\":[";b=false;for (const auto& W:Pa.Is.Who) {O<<(b?L",":L"")<<Q(FGXParty::NameOf(W.Name));b=true;}
	O<<L"],\"knocks\":"<<(Pa.Knocks()?Pa.Knocks()->Peer:0)<<L",\"laid\":"<<(Pa.Laid()?1:0)<<L",\"seen\":"<<(Pa.bSeen?1:0)<<L",\"shown\":"<<(Pa.bShown?1:0)<<L",\"serial\":"<<(Pa.bSeen?int(Pa.Seen.Serial):-1)<<L",\"dared\":"<<(Pa.DareAt>0?1:0)<<L",\"chess\":"<<int(Pa.Pair.Stage)<<L",\"black\":"<<(Pa.Pair.bBlack?1:0)<<L",\"yields\":"<<(Pa.Pair.bYielded?1:0)<<L",\"waits\":"<<(Pa.Pair.Waits()?1:0)<<L",\"took\":\""<<GTook.c_str()<<L"\"";
	if (S)
	{
		int32 Things=0;double Prog=0;for (const auto& U:S->Units) {for (const auto& T:U.Input) Things+=T.Count;for (const auto& T:U.Output) Things+=T.Count;Prog+=U.Progress;}
		O<<L",\"time\":"<<S->Time<<L",\"units\":"<<S->Units.Num()<<L",\"things\":"<<Things<<L",\"links\":"<<S->Links.Num()<<L",\"cut\":"<<S->Cut.Num()<<L",\"drops\":"<<S->Drops.Num()<<L",\"marks\":"<<S->Milestones.Num()<<L",\"guests\":"<<S->Guests.Num();
		O<<L",\"bag\":{";b=false;for (const auto& T:C->Pack.Stacks) {O<<(b?L",":L"")<<Q(T.Item.ToString())<<L":"<<T.Count;b=true;}
		O<<L"},\"they\":["<<Co.They.At.X<<L","<<Co.They.At.Y<<L"],\"theyat\":"<<(Co.TheyAt>0?FPlatformTime::Seconds()-Co.TheyAt:-1);
	}
	O<<L",\"wsout\":"<<GWsOut<<L",\"wsin\":"<<GWsIn<<L"}";
	WWSays("state",O.str());
}
static void Do(const std::string& Line)
{
	std::istringstream I(Line);std::string W;I>>W;std::string Rest;std::getline(I>>std::ws,Rest);
	const FString R(WWWide(Rest));
	auto& Co=FGXCoop::Get();auto& Pa=FGXParty::Get();auto& L=FWWLine::Get();
	auto* Set=UWWUserSettings::Get();
	const int N=atoi(Rest.c_str());
	if (W=="state") State();
	else if (W=="name") {Set->Nickname=R;L.Said.Reset();if (L.Up()) L.Hello();else L.Want();}
	else if (W=="ask"||W=="yes"||W=="no"||W=="end"||W=="nay"||W=="block") {if (W=="nay") L.Calls.RemoveAll([&](const auto& X){return X.Name==R;});L.Tell(*WWWide(W).c_str()?WWWide(W).c_str():L"",TEXT("name"),R);}
	else if (W=="invite") Pa.Invite(R);
	else if (W=="switch") Co.Switch();
	else if (W=="enter") {L.Calls.RemoveAll([&](const auto& X){return X.Name==R;});Co.Call(R);} // FGXLobby::Enter
	else if (W=="answer") Co.Answer(N);
	else if (W=="knock") {if (const auto* X=Pa.Knocks()) Pa.Knock(X->Peer,N);}
	else if (W=="leave") Co.Leave();
	else if (W=="start") {Pa.Is.Play=N;Pa.Start();}
	else if (W=="pickback") G->OpenLobby(true);
	else if (W=="slot") Pa.Slot=N;
	else if (W=="lobby") G->OpenLobby(N);
	else if (W=="menu") // GenesisPlay.cpp, Escape
	{
		C->bMenu=N;UGameplayStatics::SetGamePaused(C,FGXCoop::Get().Two()?FGXCoop::Get().bBreak:N!=0);
	}
	else if (W=="film") {G->bFilm=N;UGameplayStatics::SetGamePaused(C,N);} // FilmHush
	else if (W=="title") {if (Co.Guest()) Co.Leave();else UGameplayStatics::OpenLevel(C,TEXT("/Game/Maps/AnimQA"),true,FString());}
	else if (W=="play") G->Play(0,true,N);
	else if (W=="resume") G->Play(0,false,N);
	else if (W=="build") {FGXUnit U;U.Id=G->S->NextId++;U.Kind="Chest";U.Pos=C->Loc;G->S->Units.Add(U);G->Bodies.AddDefaulted_GetRef();G->S->Connect();}
	else if (W=="many") {for (int K=0;K<N;K++) {FGXUnit U;U.Id=G->S->NextId++;U.Kind="Smelter";U.Pos=FVector(K*317.3,FMath::RandRange(-90000,90000)*.37,K%97);U.Yaw=float(K%360);U.Progress=FMath::FRandRange(0,1);U.Input.Add({"IronOre",FMath::RandRange(1,99)});G->S->Units.Add(U);G->Bodies.AddDefaulted_GetRef();if (K) {FGXLink E;E.From=U.Id-1;E.To=U.Id;E.Kind="Belt";E.Length=300;for (int J=0;J<4;J++) E.Load.Add({"IronOre",FMath::FRandRange(0,300)});G->S->Links.Add(E);}}G->S->Connect();}
	else if (W=="put") {std::istringstream P(Rest);int32 At=0,Of=0;P>>At>>Of;WWStacks::Add(G->S->Units[At].Input,"Wood",Of);}
	else if (W=="take") {auto& In=G->S->Units[N].Input;const int32 Had=WWStacks::Count(In,"Wood");WWStacks::Add(In,"Wood",-Had);C->Pack.Add("Wood",Had);}
	else if (W=="remove") G->DropUnit(N);
	else if (W=="fell") G->Fell(FVector(N*1000,5,5),FVector(1,2,3));
	else if (W=="mark") G->S->Milestones.AddUnique(FName(R));
	else if (W=="walk") {C->Loc=FVector(N,N*2,50);}
	else if (W=="line") {C->Typed=R;Co.Write();}
	else if (W=="point") Co.Point(FVector(N,1,1));
	else if (W=="night") {if (Co.Night()) G->SkipNight();}
	else if (W=="break") Co.Break(N);
	else if (W=="agree") {if (Co.Agree("Core",N)) G->Picked("Core",N);}
	else if (W=="raise") Co.Raise();
	else if (W=="talk") {C->PC.bTalkKey=N;}
	else if (W=="near") {} // main
	else if (W=="lay") {std::istringstream P(Rest);int32 K=0,S1=2;P>>K>>S1;Pa.Lay(K,S1,0);}
	else if (W=="dare") Pa.Dare(0,2,0);
	else if (W=="daresays") Pa.DareSays(N);
	else if (W=="chess") {if (N==1) Pa.Pair.Call(false);else if (N==2) Pa.Pair.Withdraw();else if (N==3) Pa.Pair.GiveUp();else if (N==4) Pa.Pair.Close();}
	else if (W=="moves") {std::istringstream P(Rest);int32 Ply=0;std::string M;P>>Ply>>M;Pa.Pair.Goes(Ply,M);}
	else if (W=="takes") {std::string M;if (Pa.Pair.Take(N,M)) GTook=M;}
	else if (W=="rise") Pa.Rise();
	else if (W=="sit") Pa.Sit();
	else if (W=="plays") GPlays=N!=0; // sits at the table and does the first thing that may be done, whenever it is the turn
	else if (W=="noise") // so many messages that are not whole, or not true
	{
		auto& Luck=FMath::Luck();
		for (int32 K=0;K<N&&Co.Wire;K++)
		{
			TArray<uint8> Out;
			FMemoryWriter Ar(Out);
			const int32 Kind=K%6;
			uint8 First=uint8(Kind==0?FGXCoop::EWord::News:Kind==1?FGXCoop::EWord::Truth:Kind==2?FGXCoop::EWord::Stand:Kind==3?FGXCoop::EWord::Me:FGXCoop::EWord::Owe);
			if (Kind==5) First=uint8(FMath::RandRange(0,24));
			while (Kind==5&&(First==uint8(FGXCoop::EWord::Bye)||First==uint8(FGXCoop::EWord::No)||First==uint8(FGXCoop::EWord::Break))) First=uint8(FMath::RandRange(0,24));
			Ar<<First;
			if (Kind==0) {FGXWorld Was;Was.Take(*G->S);for (int32 J=FMath::Min(3,Was.Units.Num());J>0;J--) Was.Units.RemoveAt(FMath::RandRange(0,Was.Units.Num()-1));Was.Links.Reset();Was.Cut.Reset();auto News=FGXNews::Between(Was,*G->S);News.Number=K+100000;News.Talk(Ar);}
			else if (Kind==1) {FGXTruth T;T.Units=G->S->Units;T.Links=G->S->Links;T.bSums=true;T.Talk(Ar);}
			else if (Kind==2) {auto T=G->Standing();T.Talk(Ar);}
			else if (Kind==3) {auto P=G->S->Person();Ar<<P;}
			else for (int32 J=FMath::RandRange(0,200);J>0;J--) Out.Add(uint8(Luck()));
			if (K%7) for (int32 J=FMath::RandRange(1,3);J>0&&Out.Num()>1;J--) Out[FMath::RandRange(1,Out.Num()-1)]=uint8(Luck());
			if (K%11==0) Out.SetNum(FMath::RandRange(1,Out.Num()));
			Co.Wire->Send(Out);
		}
		WWSays("noise",FString());
	}
	else if (W=="cable") GCable=N!=0;
	else if (W=="stall") GStall=float(atof(Rest.c_str()));
	else if (W=="picture") GPicture=float(atof(Rest.c_str()));
	else if (W=="freeze") std::this_thread::sleep_for(std::chrono::milliseconds(int(atof(Rest.c_str())*1000)));
	else if (W=="version") GVer=R;
	else if (W=="quit") {FCoreDelegates::OnPreExit.Broadcast();for (int K=0;K<20;K++) {IWebSocket::PumpAll();std::this_thread::sleep_for(std::chrono::milliseconds(5));}exit(0);}
	else {WWSays("what",R);exit(9);}
}
static void Plays()
{
	auto& Pa=FGXParty::Get();
	static uint32 Did=0;static double At=0;
	if (!GPlays||!Pa.bSeen||(Pa.Seen.Serial==Did&&FPlatformTime::Seconds()-At<1)) return;
	const auto& Se=Pa.Seen;
	WWDomino::FAct A;
	if (Se.bEnded) A.What=WWDomino::FAct::Next;
	else if (Se.Draws()) {A.What=WWDomino::FAct::Draws;for (int I=0;I<WWDomino::Tiles&&A.Tile<0;I++) if (Se.R.Market[I]>=0) A.Tile=I;}
	else if (Se.Mine()) {WWDomino::FPut May[28*4];if (!Se.R.Legal(May)) return;A.Tile=May[0].Tile;A.Arm=May[0].Arm;}
	else return;
	Did=Se.Serial;At=FPlatformTime::Seconds();
	Pa.Act(A);
}
int main(int Argc,char** Argv)
{
	setlocale(LC_ALL,"C.UTF-8");signal(SIGPIPE,SIG_IGN);
	std::string All;for (int I=1;I<Argc;I++) All+=std::string(" ")+Argv[I];
	FCommandLine::Line=FString(WWWide(All));
	FParse::Value(FCommandLine::Get(),TEXT("key="),UWWUserSettings::Get()->CoopKey);
	fcntl(0,F_SETFL,fcntl(0,F_GETFL)|O_NONBLOCK);
	Begins(TEXT("/Game/Maps/AnimQA"));
	std::string In;double Was=FPlatformTime::Seconds();bool bNear=false;
	for (;;)
	{
		std::this_thread::sleep_for(std::chrono::milliseconds(8));
		char B[4096];ssize_t N;
		while ((N=read(0,B,sizeof B))>0) In.append(B,size_t(N));
		if (N==0) return 0;
		for (size_t P;(P=In.find('\n'))!=std::string::npos;) {const std::string Line=In.substr(0,P);In.erase(0,P+1);if (Line.rfind("near ",0)==0) bNear=Line[5]=='1';Do(Line);}
		const double Now=FPlatformTime::Seconds();const float Dt=float(FMath::Min(Now-Was,.25));Was=Now;
		IWebSocket::PumpAll();
		FTSTicker::GetCoreTicker().Tick(Dt);
		Plays();
		if (bNear) FWWNear::Get().Look();
		if (GTravels) {GTravels=false;Ends();std::this_thread::sleep_for(std::chrono::milliseconds(int(GStall*1000)));Begins(FString(GNext));continue;}
		if (!G||!G->S) continue;
		if (!G->bPlaced) {G->LoadShown=float(FMath::Clamp(1-(GPlacedAt-Now)/FMath::Max(.01f,GPicture),0.,1.));if (Now>=GPlacedAt) {G->bPlaced=G->bReady=true;WWSays("placed",FString());}continue;}
		if (G->Title==2) {G->Play(0,true,1);continue;} // the page where a new world is picked: the first place
		if (GPaused||G->Title) continue;
		if (!C->bMenu||FGXCoop::Get().Two()) // GenesisPlay.cpp, Tick
		{
			auto& Co=FGXCoop::Get();
			G->S->Time+=Dt;G->Acc+=Dt;
			while (G->Acc>=.1f) {G->Acc-=.1f;Co.Gather();for (auto& U:G->S->Units) U.Progress=float(FMath::Fmod(U.Progress+.01,1));Co.Settle();}
		}
	}
}

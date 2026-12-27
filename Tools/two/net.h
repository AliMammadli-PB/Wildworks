// The engine's sockets, JSON and WebSocket client for Tools/two (see ue.h). The lines are real ones: TCP and UDP of this machine.
#pragma once
#include "ue.h"
#include <arpa/inet.h>
#include <cerrno>
#include <fcntl.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <sys/socket.h>
#include <unistd.h>
extern bool GCable; // false: the cable is out. Nothing goes out and nothing comes in, and nobody is told
extern int64 GWsOut,GWsIn;

enum ESocketErrors {SE_NO_ERROR,SE_EWOULDBLOCK,SE_TRY_AGAIN,SE_OTHER};
enum ESocketConnectionState {SCS_NotConnected,SCS_Connected,SCS_ConnectionError};
namespace ESocketWaitConditions {enum Type {WaitForRead,WaitForWrite};}
class FInternetAddr {public:sockaddr_in A{};FInternetAddr() {A.sin_family=AF_INET;}bool IsValid() const {return true;}FString ToString(bool bPort) const {char B[64];inet_ntop(AF_INET,&A.sin_addr,B,64);const FString S(WWWide(B));return bPort?FString::Printf(TEXT("%s:%d"),*S,ntohs(A.sin_port)):S;}};
struct FIPv4Address {uint32 V=0;static const FIPv4Address Any;FIPv4Address(uint32 X=0):V(X) {}FIPv4Address(uint8 A,uint8 B,uint8 C,uint8 D):V(uint32(A)<<24|uint32(B)<<16|uint32(C)<<8|D) {}static bool Parse(const FString& S,FIPv4Address& Out) {in_addr A;if (inet_pton(AF_INET,TCHAR_TO_UTF8(S),&A)!=1) return false;Out.V=ntohl(A.s_addr);return true;}};
inline const FIPv4Address FIPv4Address::Any;
struct FIPv4Endpoint {FIPv4Address Ip;int32 Port;FIPv4Endpoint(FIPv4Address A,int32 P):Ip(A),Port(P) {}TSharedRef<FInternetAddr> ToInternetAddr() const {auto T=MakeShared<FInternetAddr>();T->A.sin_addr.s_addr=htonl(Ip.V==0xffffffff?0x7fffffff:Ip.V);T->A.sin_port=htons(uint16(Port));return T;}}; // a call to the whole network stays on this machine
class FSocket
{
public:
	int F;bool bCalls=false;static inline ESocketErrors Why=SE_NO_ERROR;
	explicit FSocket(int X):F(X) {}
	static ESocketErrors Of(int E) {return !E?SE_NO_ERROR:E==EWOULDBLOCK||E==EAGAIN||E==EINPROGRESS?SE_EWOULDBLOCK:SE_OTHER;}
	bool Took(ssize_t N,int32& Out) {Why=N<0?Of(errno):SE_NO_ERROR;Out=int32(N);return N>=0;}
	bool Close() {if (F>=0) close(F);F=-1;return true;}
	void SetNonBlocking(bool) {fcntl(F,F_SETFL,fcntl(F,F_GETFL)|O_NONBLOCK);}
	void SetNoDelay(bool) {int One=1;setsockopt(F,IPPROTO_TCP,TCP_NODELAY,&One,sizeof One);}
	void SetSendBufferSize(int32 N,int32& Got) {Got=N;setsockopt(F,SOL_SOCKET,SO_SNDBUF,&N,sizeof N);}
	void SetReceiveBufferSize(int32 N,int32& Got) {Got=N;setsockopt(F,SOL_SOCKET,SO_RCVBUF,&N,sizeof N);}
	bool Connect(const FInternetAddr& To) {const int R=connect(F,reinterpret_cast<const sockaddr*>(&To.A),sizeof To.A);Why=R<0?Of(errno):SE_NO_ERROR;return Why!=SE_OTHER;}
	bool Ready(short What) {if (!GCable) return false;pollfd P{F,What,0};return poll(&P,1,0)>0;}
	bool Wait(ESocketWaitConditions::Type What,FTimespan) {return Ready(What==ESocketWaitConditions::WaitForRead?POLLIN:POLLOUT);}
	ESocketConnectionState GetConnectionState() const {int E=0;socklen_t L=sizeof E;getsockopt(F,SOL_SOCKET,SO_ERROR,&E,&L);sockaddr_in A;L=sizeof A;return E?SCS_ConnectionError:getpeername(F,reinterpret_cast<sockaddr*>(&A),&L)?SCS_NotConnected:SCS_Connected;}
	bool HasPendingConnection(bool& bIs) {bIs=Ready(POLLIN);return true;}
	FSocket* Accept(const TCHAR*) {const int N=accept(F,nullptr,nullptr);return N<0?nullptr:new FSocket(N);}
	bool Send(const uint8* P,int32 N,int32& Sent) {if (!GCable) {Why=SE_EWOULDBLOCK;Sent=0;return false;}return Took(send(F,P,size_t(N),MSG_NOSIGNAL),Sent);}
	bool Recv(uint8* P,int32 N,int32& Read) {const bool bOk=Took(recv(F,P,size_t(N),0),Read);return bOk&&Read>0;}
	bool HasPendingData(uint32& N) {N=Ready(POLLIN);return N>0;}
	bool SendTo(const uint8* P,int32 N,int32& Sent,const FInternetAddr& To) {return Took(sendto(F,P,size_t(N),0,reinterpret_cast<const sockaddr*>(&To.A),sizeof To.A),Sent);}
	bool RecvFrom(uint8* P,int32 N,int32& Read,FInternetAddr& From) {socklen_t L=sizeof From.A;return Took(recvfrom(F,P,size_t(N),0,reinterpret_cast<sockaddr*>(&From.A),&L),Read);}
};
struct FGLog {};inline FGLog* GLog=nullptr;
struct ISocketSubsystem
{
	static ISocketSubsystem* Get(int) {static ISocketSubsystem One;return &One;}
	void DestroySocket(FSocket* S) {delete S;}
	ESocketErrors GetLastErrorCode() const {return FSocket::Why;}
	TSharedRef<FInternetAddr> CreateInternetAddr() {return MakeShared<FInternetAddr>();}
	TSharedRef<FInternetAddr> GetLocalHostAddr(FGLog&,bool&) {return FIPv4Endpoint(FIPv4Address(127,0,0,1),0).ToInternetAddr();}
};
template<int Kind> struct TBuilds
{
	int F,Back=0;bool bBad=false;
	explicit TBuilds(const TCHAR*):F(socket(AF_INET,Kind|SOCK_CLOEXEC,0)) {}
	TBuilds& AsReusable() {int One=1;setsockopt(F,SOL_SOCKET,SO_REUSEADDR,&One,sizeof One);return *this;}
	TBuilds& AsNonBlocking() {fcntl(F,F_SETFL,O_NONBLOCK);return *this;}
	TBuilds& WithBroadcast() {int One=1;setsockopt(F,SOL_SOCKET,SO_BROADCAST,&One,sizeof One);return *this;}
	TBuilds& BoundToEndpoint(const FIPv4Endpoint& E) {const auto A=E.ToInternetAddr();bBad|=bind(F,reinterpret_cast<const sockaddr*>(&A->A),sizeof A->A)<0;return *this;}
	TBuilds& Listening(int32 N) {Back=N;return *this;}
	FSocket* Build() {if (!bBad&&Back) bBad=listen(F,Back)<0;if (bBad) {close(F);return nullptr;}return new FSocket(F);}
};
typedef TBuilds<SOCK_STREAM> FTcpSocketBuilder;typedef TBuilds<SOCK_DGRAM> FUdpSocketBuilder;

// ---- JSON
class FJsonObject;
struct FJsonValue
{
	enum {Null,Bool,Number,Text,Array,Object} Is=Null;
	bool B=false;double N=0;FString S;TArray<TSharedPtr<FJsonValue>> A;TSharedPtr<FJsonObject> O;
	FString AsString() const {return S;}
	TSharedPtr<FJsonObject> AsObject() const {return O;}
};
class FJsonObject
{
public:
	std::map<std::wstring,TSharedPtr<FJsonValue>> F;
	const FJsonValue* At(const TCHAR* K,int Is) const {const auto I=F.find(K);return I==F.end()||I->second->Is!=Is?nullptr:I->second.get();}
	FJsonValue& Put(const TCHAR* K) {return *(F[K]=MakeShared<FJsonValue>());}
	void SetStringField(const TCHAR* K,const FString& V) {auto& X=Put(K);X.Is=FJsonValue::Text;X.S=V;}
	void SetNumberField(const TCHAR* K,double V) {auto& X=Put(K);X.Is=FJsonValue::Number;X.N=V;}
	bool TryGetStringField(const TCHAR* K,FString& V) const {const auto* X=At(K,FJsonValue::Text);if (X) V=X->S;return X;}
	bool TryGetBoolField(const TCHAR* K,bool& V) const {const auto* X=At(K,FJsonValue::Bool);if (X) V=X->B;return X;}
	bool TryGetNumberField(const TCHAR* K,int32& V) const {const auto* X=At(K,FJsonValue::Number);if (X) V=int32(X->N);return X;}
	bool TryGetArrayField(const TCHAR* K,const TArray<TSharedPtr<FJsonValue>>*& V) const {const auto* X=At(K,FJsonValue::Array);if (X) V=&X->A;return X;}
	FString GetStringField(const TCHAR* K) const {FString V;TryGetStringField(K,V);return V;}
	bool GetBoolField(const TCHAR* K) const {bool V=false;TryGetBoolField(K,V);return V;}
};
template<class T> struct TCondensedJsonPrintPolicy {};
struct FJsonOut {FString* To;};struct FJsonIn {const FString* From;};
template<class T,class P=int> struct TJsonWriterFactory {static FJsonOut Create(FString* To) {return {To};}};
template<class T> struct TJsonReaderFactory {static FJsonIn Create(const FString& From) {return {&From};}};
struct FJsonSerializer
{
	static std::wstring Quoted(const FString& S) {std::wstring O=L"\"";for (const TCHAR C:S) {if (C=='"'||C=='\\') {O+=L'\\';O+=C;}else if (C<32) {wchar_t B[8];swprintf(B,8,L"\\u%04x",unsigned(C));O+=B;}else O+=C;}return O+L"\"";}
	static void Serialize(const TSharedRef<FJsonObject>& W,FJsonOut Out)
	{
		std::wstring O=L"{";
		for (const auto& [K,V]:W->F) {if (O.size()>1) O+=L",";O+=Quoted(K)+L":"+(V->Is==FJsonValue::Number?std::to_wstring(int64(V->N)):Quoted(V->S));}
		Out.To->S=O+L"}";
	}
	struct FEye
	{
		const std::wstring& S;size_t P=0;bool bBad=false;
		TCHAR Peek() {while (P<S.size()&&iswspace(wint_t(S[P]))) P++;return P<S.size()?S[P]:0;}
		bool Eat(TCHAR C) {if (Peek()!=C) return false;P++;return true;}
		FString Word()
		{
			std::wstring O;
			if (!Eat('"')) {bBad=true;return O;}
			while (P<S.size()&&S[P]!='"')
			{
				TCHAR C=S[P++];
				if (C=='\\'&&P<S.size())
				{
					C=S[P++];
					if (C=='u') {uint32 V=uint32(wcstoul(S.substr(P,4).c_str(),nullptr,16));P+=4;if (V>=0xd800&&V<0xdc00&&S.compare(P,2,L"\\u")==0) {V=0x10000+((V-0xd800)<<10)+uint32(wcstoul(S.substr(P+2,4).c_str(),nullptr,16))-0xdc00;P+=6;}C=TCHAR(V);}
					else if (C=='n') C='\n';
				}
				O+=C;
			}
			P++;
			return O;
		}
		TSharedPtr<FJsonValue> Any()
		{
			auto V=MakeShared<FJsonValue>();
			const TCHAR C=Peek();
			if (C=='"') {V->Is=FJsonValue::Text;V->S=Word();}
			else if (C=='{') {V->Is=FJsonValue::Object;V->O=Thing();}
			else if (C=='[') {P++;V->Is=FJsonValue::Array;if (!Eat(']')) do V->A.Add(Any());while (!bBad&&Eat(','));if (V->A.Num()&&!Eat(']')) bBad=true;}
			else if (C=='t'||C=='f') {V->Is=FJsonValue::Bool;V->B=C=='t';P+=C=='t'?4:5;}
			else if (C=='n') P+=4;
			else if (C=='-'||iswdigit(wint_t(C))) {wchar_t* E;V->Is=FJsonValue::Number;V->N=wcstod(S.c_str()+P,&E);P=size_t(E-S.c_str());}
			else bBad=true;
			return V;
		}
		TSharedPtr<FJsonObject> Thing()
		{
			auto O=MakeShared<FJsonObject>();
			if (!Eat('{')) {bBad=true;return O;}
			if (Eat('}')) return O;
			do {const FString K=Word();if (!Eat(':')) bBad=true;if (bBad) return O;O->F[K.S]=Any();} while (!bBad&&Eat(','));
			if (!Eat('}')) bBad=true;
			return O;
		}
	};
	static bool Deserialize(FJsonIn In,TSharedPtr<FJsonObject>& Out) {FEye E{In.From->S};Out=E.Thing();return !E.bBad;}
};

// ---- a WebSocket, spoken to from the game's loop like the engine's. ws://a.b.c.d:port/path alone
class IWebSocket
{
	std::string Where;int F=-1;bool bUp=false,bDead=false;std::string In,Out;std::string Whole;int Kind=0;
	TMulticast<> Up;TMulticast<const FString&> Fail;TMulticast<int32,const FString&,bool> Shut;TMulticast<const FString&> Text1;TMulticast<const void*,SIZE_T,bool> Bin;
	void Frame(int Op,const void* P,size_t N) {std::string H(1,char(128|Op));if (N<126) H+=char(128|N);else if (N<65536) {H+=char(254);H+=char(N>>8);H+=char(N);}else {H+=char(255);for (int I=7;I>=0;I--) H+=char(uint64(N)>>(8*I));}const uint32 M=FMath::Rand32();char K[4];memcpy(K,&M,4);H.append(K,4);const size_t At=H.size();H.append(static_cast<const char*>(P),N);for (size_t I=0;I<N;I++) H[At+I]=char(H[At+I]^K[I&3]);Out+=H;GWsOut+=int64(N);}
	void Die(bool bClean,const TCHAR* Why) {if (bDead) return;bDead=true;if (F>=0) close(F);F=-1;const bool bWas=bUp;bUp=false;if (bWas) Shut.Broadcast(bClean?1000:1006,Why,bClean);else Fail.Broadcast(Why);}
public:
	static inline std::vector<std::weak_ptr<IWebSocket>> All;
	explicit IWebSocket(const FString& To):Where(WWU8(To)) {}
	~IWebSocket() {if (F>=0) close(F);}
	auto& OnConnected() {return Up;}
	auto& OnConnectionError() {return Fail;}
	auto& OnClosed() {return Shut;}
	auto& OnMessage() {return Text1;}
	auto& OnBinaryMessage() {return Bin;}
	bool IsConnected() const {return bUp;}
	void Connect()
	{
		char Host[64]={};int Port=0;char Path[200]="/";
		sscanf(Where.c_str(),"ws://%63[^:]:%d%199s",Host,&Port,Path);
		sockaddr_in A{};A.sin_family=AF_INET;A.sin_port=htons(uint16(Port));inet_pton(AF_INET,Host,&A.sin_addr);
		F=socket(AF_INET,SOCK_STREAM|SOCK_CLOEXEC|SOCK_NONBLOCK,0);
		connect(F,reinterpret_cast<sockaddr*>(&A),sizeof A);
		Out=std::string("GET ")+Path+" HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: wildworks\r\n\r\n";
	}
	void Close(int32=1000,const FString& =FString()) {if (bUp) {Frame(8,"",0);Pump();}}
	void Send(const FString& S) {const std::string U=WWU8(S);Frame(1,U.data(),U.size());}
	void Send(const void* P,SIZE_T N,bool bBinary) {Frame(bBinary?2:1,P,N);}
	void Pump()
	{
		if (bDead||F<0||!GCable) return;
		while (!Out.empty()) {const ssize_t N=send(F,Out.data(),Out.size(),MSG_NOSIGNAL);if (N<=0) {if (errno!=EAGAIN&&errno!=EINPROGRESS&&errno!=ENOTCONN) {Die(false,TEXT("send"));return;}break;}Out.erase(0,size_t(N));}
		char B[1<<16];bool bGone=false;
		for (;;) {const ssize_t N=recv(F,B,sizeof B,0);if (N>0) {In.append(B,size_t(N));continue;}if (N==0||(errno!=EAGAIN&&errno!=EINPROGRESS&&errno!=ENOTCONN)) bGone=true;break;}
		if (!bUp) {const size_t P=In.find("\r\n\r\n");if (P!=std::string::npos) {if (In.compare(9,3,"101")) {Die(false,TEXT("refused"));return;}In.erase(0,P+4);bUp=true;Up.Broadcast();}}
		while (bUp&&In.size()>=2)
		{
			const uint8 A=uint8(In[0]);uint64 N=uint8(In[1])&127;size_t At=2;
			if (N==126) {if (In.size()<4) break;N=uint64(uint8(In[2]))<<8|uint8(In[3]);At=4;}
			else if (N==127) {if (In.size()<10) break;N=0;for (int I=0;I<8;I++) N=N<<8|uint8(In[size_t(2+I)]);At=10;}
			if (In.size()<At+N) break;
			const std::string D=In.substr(At,N);In.erase(0,At+N);GWsIn+=int64(N);
			const int Op=A&15;
			if (Op==9) {Frame(10,D.data(),D.size());continue;}
			if (Op==8) {Die(true,TEXT("closed"));return;}
			if (Op==10) continue;
			if (Op) {Kind=Op;Whole.clear();}
			Whole+=D;
			if (!(A&128)) continue;
			if (Kind==1) Text1.Broadcast(FString(WWWide(Whole)));else Bin.Broadcast(Whole.data(),Whole.size(),true);
			if (bDead) return;
		}
		if (bGone) Die(false,TEXT("gone"));
	}
	static void PumpAll() {auto Now=All;for (auto& W:Now) if (auto P=W.lock()) P->Pump();All.erase(std::remove_if(All.begin(),All.end(),[](auto& W){return W.expired();}),All.end());}
};
struct FWebSocketsModule {TSharedRef<IWebSocket> CreateWebSocket(const FString& To,const FString&) {auto P=MakeShared<IWebSocket>(To);IWebSocket::All.push_back(P);return P;}};
struct FModuleManager {template<class T> static T& LoadModuleChecked(const TCHAR*) {static T One;return One;}};

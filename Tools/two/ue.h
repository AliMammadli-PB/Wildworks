// As much of the engine as the co-op code touches, on the standard library alone: Tools/two/build.py compiles the game's own files against it, so that two programs
// can meet over a real line without the game being opened. Nothing of this goes into the game.
#pragma once
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cwchar>
#include <cwctype>
#include <functional>
#include <map>
#include <memory>
#include <random>
#include <string>
#include <thread>
#include <type_traits>
#include <vector>
#include <zlib.h>

typedef int8_t int8;typedef uint8_t uint8;typedef int16_t int16;typedef uint16_t uint16;typedef int32_t int32;typedef uint32_t uint32;typedef long long int64;typedef unsigned long long uint64;
typedef wchar_t TCHAR;typedef char ANSICHAR;typedef size_t SIZE_T;
#define TEXT(X) L##X
#define INDEX_NONE -1
#define UE_PI 3.14159265358979323846
#define PI UE_PI
#define WILDWORKS_API
#define UCLASS(...)
#define USTRUCT(...)
#define UENUM(...)
#define UPROPERTY(...)
#define UFUNCTION(...)
#define GENERATED_BODY()
#define PLATFORM_SOCKETSUBSYSTEM 0
enum {NAME_None=0,NAME_Zlib=1};
enum EForceInit {ForceInit};

template<class T> std::remove_reference_t<T>&& MoveTemp(T&& V) {return static_cast<std::remove_reference_t<T>&&>(V);}
template<class T> T&& Forward(std::remove_reference_t<T>& V) {return static_cast<T&&>(V);}
template<class T> void Swap(T& A,T& B) {std::swap(A,B);}

template<class K,class V> struct TPair {K Key{};V Value{};bool operator==(const TPair& B) const {return Key==B.Key&&Value==B.Value;}};

template<class T> class TArray
{
	std::vector<T> V;
public:
	TArray() {}
	TArray(std::initializer_list<T> L):V(L) {}
	TArray(const T* P,int32 N):V(P,P+N) {}
	int32 Num() const {return int32(V.size());}
	bool IsEmpty() const {return V.empty();}
	bool IsValidIndex(int32 I) const {return I>=0&&I<Num();}
	T& operator[](int32 I) {if (!IsValidIndex(I)) {fprintf(stderr,"TArray: %d of %d\n",I,Num());abort();}return V[size_t(I)];}
	const T& operator[](int32 I) const {return const_cast<TArray&>(*this)[I];}
	T* GetData() {return V.data();}
	const T* GetData() const {return V.data();}
	auto begin() {return V.begin();}
	auto end() {return V.end();}
	auto begin() const {return V.begin();}
	auto end() const {return V.end();}
	T& Last() {return (*this)[Num()-1];}
	int32 Add(const T& X) {V.push_back(X);return Num()-1;}
	int32 Add(T&& X) {V.push_back(std::move(X));return Num()-1;}
	T& Add_GetRef(const T& X) {V.push_back(X);return V.back();}
	T& AddDefaulted_GetRef() {V.emplace_back();return V.back();}
	int32 AddUnique(const T& X) {const int32 I=Find(X);return I>=0?I:Add(X);}
	void Append(const TArray& B) {V.insert(V.end(),B.V.begin(),B.V.end());}
	void Append(const T* P,int32 N) {V.insert(V.end(),P,P+N);}
	void RemoveAt(int32 I,int32 N=1) {(*this)[I];V.erase(V.begin()+I,V.begin()+I+N);}
	template<class F> int32 RemoveAll(F Is) {const int32 Was=Num();V.erase(std::remove_if(V.begin(),V.end(),Is),V.end());return Was-Num();}
	int32 RemoveSingle(const T& X) {const int32 I=Find(X);if (I<0) return 0;RemoveAt(I);return 1;}
	int32 Find(const T& X) const {for (int32 I=0;I<Num();I++) if (V[size_t(I)]==X) return I;return -1;}
	bool Contains(const T& X) const {return Find(X)>=0;}
	template<class F> int32 IndexOfByPredicate(F Is) const {for (int32 I=0;I<Num();I++) if (Is(V[size_t(I)])) return I;return -1;}
	template<class F> T* FindByPredicate(F Is) {const int32 I=IndexOfByPredicate(Is);return I<0?nullptr:&V[size_t(I)];}
	template<class F> const T* FindByPredicate(F Is) const {const int32 I=IndexOfByPredicate(Is);return I<0?nullptr:&V[size_t(I)];}
	template<class F> bool ContainsByPredicate(F Is) const {return IndexOfByPredicate(Is)>=0;}
	template<class F> TArray FilterByPredicate(F Is) const {TArray O;for (const T& X:V) if (Is(X)) O.Add(X);return O;}
	void SetNum(int32 N) {V.resize(size_t(N));}
	void SetNumUninitialized(int32 N) {V.resize(size_t(N));}
	void Reset(int32=0) {V.clear();}
	void Empty(int32=0) {std::vector<T>().swap(V);}
	bool operator==(const TArray& B) const {return V==B.V;}
};
template<class T> class TSet
{
	TArray<T> V;
public:
	TSet() {}
	explicit TSet(const TArray<T>& From) {for (const T& X:From) V.Add(X);}
	bool Contains(const T& X) const {return V.Contains(X);}
	void Add(const T& X,bool* bHad=nullptr) {const bool bOld=V.Contains(X);if (bHad) *bHad=bOld;if (!bOld) V.Add(X);}
	void Reset() {V.Reset();}
	bool IsEmpty() const {return V.IsEmpty();}
	int32 Num() const {return V.Num();}
	auto begin() const {return V.begin();}
	auto end() const {return V.end();}
};
template<class K,class T> class TMap
{
	TArray<TPair<K,T>> V;
public:
	T* Find(const K& Key) {auto* P=V.FindByPredicate([&](const TPair<K,T>& X){return X.Key==Key;});return P?&P->Value:nullptr;}
	const T* Find(const K& Key) const {return const_cast<TMap*>(this)->Find(Key);}
	T& FindOrAdd(const K& Key) {if (T* P=Find(Key)) return *P;auto& X=V.AddDefaulted_GetRef();X.Key=Key;return X.Value;}
	T& Add(const K& Key,const T& Value) {return FindOrAdd(Key)=Value;}
	T& operator[](const K& Key) {T* P=Find(Key);if (!P) abort();return *P;}
	bool Contains(const K& Key) const {return Find(Key)!=nullptr;}
	int32 Remove(const K& Key) {return V.RemoveAll([&](const TPair<K,T>& X){return X.Key==Key;});}
	void Reset() {V.Reset();}
	bool IsEmpty() const {return V.IsEmpty();}
	int32 Num() const {return V.Num();}
	auto begin() const {return V.begin();}
	auto end() const {return V.end();}
	struct FIt {TArray<TPair<K,T>>& V;int32 I=0;explicit operator bool() const {return I<V.Num();}FIt& operator++() {++I;return *this;}K& Key() {return V[I].Key;}T& Value() {return V[I].Value;}void RemoveCurrent() {V.RemoveAt(I);--I;}};
	FIt CreateIterator() {return FIt{V};}
};

// ---- words
inline std::string WWU8(const std::wstring& S)
{
	std::string O;
	for (const wchar_t W:S)
	{
		const uint32 C=uint32(W);
		if (C<128) O+=char(C);
		else if (C<2048) {O+=char(192|C>>6);O+=char(128|(C&63));}
		else if (C<65536) {O+=char(224|C>>12);O+=char(128|(C>>6&63));O+=char(128|(C&63));}
		else {O+=char(240|C>>18);O+=char(128|(C>>12&63));O+=char(128|(C>>6&63));O+=char(128|(C&63));}
	}
	return O;
}
inline std::wstring WWWide(const std::string& S)
{
	std::wstring O;
	for (size_t I=0;I<S.size();)
	{
		const uint8 A=uint8(S[I]);
		const int N=A<128?0:A>=240?3:A>=224?2:A>=192?1:-1;
		if (N<0||I+size_t(N)>=S.size()) {O+=L'?';I++;continue;}
		uint32 C=N==0?A:A&(63>>N);
		bool bBad=false;
		for (int J=1;J<=N;J++) {const uint8 B=uint8(S[I+size_t(J)]);if ((B&192)!=128) bBad=true;C=C<<6|(B&63);}
		if (bBad) {O+=L'?';I++;continue;}
		O+=wchar_t(C);I+=size_t(N)+1;
	}
	return O;
}
#define TCHAR_TO_UTF8(X) (WWU8(X).c_str())
#define UTF8_TO_TCHAR(X) (WWWide(X).c_str())
namespace ESearchCase {enum Type {CaseSensitive,IgnoreCase};}
struct FChar {static bool IsAlnum(TCHAR C) {return iswalnum(wint_t(C))!=0;}};
struct FStringFormatArg;
typedef std::vector<FStringFormatArg> FStringFormatOrderedArguments;
class FString
{
public:
	std::wstring S;
	FString() {}
	FString(const TCHAR* P):S(P?P:L"") {}
	FString(const std::wstring& P):S(P) {}
	bool IsEmpty() const {return S.empty();}
	void Reset() {S.clear();}
	int32 Len() const {return int32(S.size());}
	const TCHAR* operator*() const {return S.c_str();}
	TCHAR operator[](int32 I) const {return S.at(size_t(I));}
	auto begin() const {return S.begin();}
	auto end() const {return S.end();}
	FString Left(int32 N) const {return S.substr(0,size_t(std::max(0,N)));}
	FString Mid(int32 N) const {return N>=Len()?std::wstring():S.substr(size_t(N));}
	std::wstring Low() const {std::wstring O=S;for (auto& C:O) C=wchar_t(towlower(wint_t(C)));return O;}
	bool operator==(const FString& B) const {return Low()==B.Low();} // like the engine's: capitals make no difference
	bool operator!=(const FString& B) const {return !(*this==B);}
	bool Equals(const FString& B,ESearchCase::Type How=ESearchCase::CaseSensitive) const {return How==ESearchCase::IgnoreCase?*this==B:S==B.S;}
	FString& operator+=(TCHAR C) {S+=C;return *this;}
	FString& operator+=(const FString& B) {S+=B.S;return *this;}
	bool Contains(const FString& B) const {return Low().find(B.Low())!=std::wstring::npos;}
	bool StartsWith(const FString& B) const {return Low().compare(0,B.S.size(),B.Low())==0;}
	FString Replace(const TCHAR* A,const TCHAR* B) const {std::wstring O=S;const std::wstring X=A,Y=B;for (size_t P=0;(P=O.find(X,P))!=std::wstring::npos;P+=Y.size()) O.replace(P,X.size(),Y);return O;}
	FString TrimStartAndEnd() const {size_t A=0,B=S.size();while (A<B&&iswspace(wint_t(S[A]))) A++;while (B>A&&iswspace(wint_t(S[B-1]))) B--;return S.substr(A,B-A);}
	bool Split(const FString& By,FString* L,FString* R) const {const size_t P=S.find(By.S);if (P==std::wstring::npos) return false;const std::wstring All=S;if (L) L->S=All.substr(0,P);if (R) R->S=All.substr(P+By.S.size());return true;}
	static FString Format(const TCHAR* Text,const FStringFormatOrderedArguments& Args);
	template<class... A> static FString Printf(const TCHAR* Text,A... Args)
	{
		static_assert((...&&(std::is_arithmetic_v<A>||std::is_pointer_v<A>||std::is_enum_v<A>)));
		std::wstring F=Text;
		for (size_t P=0;(P=F.find(L"%s",P))!=std::wstring::npos;P+=3) F.replace(P,2,L"%ls");
		std::vector<wchar_t> Out(4096);
		if (swprintf(Out.data(),Out.size(),F.c_str(),Args...)<0) {fprintf(stderr,"Printf: %ls\n",Text);abort();}
		return FString(Out.data());
	}
};
inline FString operator+(const FString& A,const FString& B) {return A.S+B.S;}
struct FStringFormatArg {std::wstring S;FStringFormatArg(const FString& V):S(V.S) {}FStringFormatArg(const TCHAR* V):S(V) {}FStringFormatArg(int32 V):S(std::to_wstring(V)) {}};
inline FString FString::Format(const TCHAR* Text,const FStringFormatOrderedArguments& Args)
{
	std::wstring O;
	for (const TCHAR* P=Text;*P;P++) if (*P=='{'&&P[1]>='0'&&P[1]<='9'&&P[2]=='}'&&size_t(P[1]-'0')<Args.size()) {O+=Args[size_t(P[1]-'0')].S;P+=2;}else O+=*P;
	return O;
}
inline std::string WWU8(const FString& S) {return WWU8(S.S);}
inline std::string WWU8(const TCHAR* S) {return WWU8(std::wstring(S));}
class FTCHARToUTF8 {std::string S;public:explicit FTCHARToUTF8(const TCHAR* P):S(WWU8(std::wstring(P))) {}const ANSICHAR* Get() const {return S.c_str();}int32 Length() const {return int32(S.size());}};
class FName
{
	std::wstring S;
public:
	FName() {}
	FName(int) {}
	FName(const char* P):S(WWWide(P)) {}
	FName(const TCHAR* P):S(P) {}
	explicit FName(const FString& P):S(P.S) {}
	bool IsNone() const {return S.empty()||S==L"None";}
	FString ToString() const {return S.empty()?FString(L"None"):FString(S);}
	bool operator==(const FName& B) const {return S==B.S||(IsNone()&&B.IsNone());}
	bool operator==(const char* B) const {return *this==FName(B);}
};
struct FCString {static int32 Atoi(const TCHAR* P) {return int32(wcstol(P,nullptr,10));}};

// ---- numbers
struct FMath
{
	template<class A,class B> static auto Min(A X,B Y) {using T=std::common_type_t<A,B>;return T(X)<T(Y)?T(X):T(Y);}
	template<class A,class B> static auto Max(A X,B Y) {using T=std::common_type_t<A,B>;return T(X)>T(Y)?T(X):T(Y);}
	template<class A,class B,class C> static auto Clamp(A X,B Lo,C Hi) {return Max(Min(X,Hi),Lo);}
	template<class T> static T Abs(T X) {return X<0?-X:X;}
	static bool IsFinite(double V) {return std::isfinite(V);}
	static int32 RoundToInt(double V) {return int32(std::floor(V+.5));}
	static int32 RoundToInt32(double V) {return RoundToInt(V);}
	static int32 FloorToInt32(double V) {return int32(std::floor(V));}
	static double Fmod(double A,double B) {return std::fmod(A,B);}
	static double Frac(double A) {return A-std::floor(A);}
	static double Sin(double A) {return std::sin(A);}
	static double Cos(double A) {return std::cos(A);}
	static std::mt19937& Luck() {static std::mt19937 One{std::random_device{}()};return One;}
	static int32 RandRange(int32 A,int32 B) {return std::uniform_int_distribution<int32>(A,B)(Luck());}
	static float FRandRange(float A,float B) {return std::uniform_real_distribution<float>(A,B)(Luck());}
	static uint32 Rand32() {return uint32(Luck()());}
	static float SmoothStep(float A,float B,float X) {const float T=Clamp((X-A)/(B-A),0.f,1.f);return T*T*(3-2*T);}
	template<class P> static float GetMappedRangeValueClamped(const P& In,const P& Out,float X) {const float T=Clamp((X-In.X)/(In.Y-In.X),0.f,1.f);return Out.X+(Out.Y-Out.X)*T;}
};
struct FVector2f {float X=0,Y=0;FVector2f(float A=0,float B=0):X(A),Y(B) {}};
struct FRotator;
struct FVector
{
	double X=0,Y=0,Z=0;
	FVector() {}
	FVector(double A,double B,double C):X(A),Y(B),Z(C) {}
	explicit FVector(const struct FVector4& V);
	static const FVector ZeroVector;
	FVector operator+(const FVector& B) const {return {X+B.X,Y+B.Y,Z+B.Z};}
	FVector operator-(const FVector& B) const {return {X-B.X,Y-B.Y,Z-B.Z};}
	FVector operator*(double K) const {return {X*K,Y*K,Z*K};}
	double operator|(const FVector& B) const {return X*B.X+Y*B.Y+Z*B.Z;}
	bool operator==(const FVector& B) const {return X==B.X&&Y==B.Y&&Z==B.Z;}
	bool IsZero() const {return *this==FVector();}
	bool Equals(const FVector& B,double Off) const {return std::abs(X-B.X)<=Off&&std::abs(Y-B.Y)<=Off&&std::abs(Z-B.Z)<=Off;}
	double Size() const {return std::sqrt(*this|*this);}
	FVector GetSafeNormal() const {const double L=Size();return L>1e-8?*this*(1/L):FVector();}
	static double DistSquared2D(const FVector& A,const FVector& B) {const double P=A.X-B.X,Q=A.Y-B.Y;return P*P+Q*Q;}
	static double Dist2D(const FVector& A,const FVector& B) {return std::sqrt(DistSquared2D(A,B));}
	static double DistSquared(const FVector& A,const FVector& B) {return (A-B)|(A-B);}
};
inline const FVector FVector::ZeroVector;
struct FVector4 {double X=0,Y=0,Z=0,W=0;FVector4() {}FVector4(double A,double B,double C,double D):X(A),Y(B),Z(C),W(D) {}bool operator==(const FVector4& B) const {return X==B.X&&Y==B.Y&&Z==B.Z&&W==B.W;}};
inline FVector::FVector(const FVector4& V):X(V.X),Y(V.Y),Z(V.Z) {}
struct FRotator {double Pitch=0,Yaw=0,Roll=0;FRotator() {}FRotator(double A,double B,double C):Pitch(A),Yaw(B),Roll(C) {}static const FRotator ZeroRotator;FVector Vector() const {const double P=Pitch*UE_PI/180,Y=Yaw*UE_PI/180;return {std::cos(P)*std::cos(Y),std::cos(P)*std::sin(Y),std::sin(P)};}};
inline const FRotator FRotator::ZeroRotator;
struct FIntPoint {int32 X=0,Y=0;};
struct FQuat {static const FQuat Identity;};
inline const FQuat FQuat::Identity;

// ---- functions and pointers
template<class T> struct TFunction;
template<class R,class... A> struct TFunction<R(A...)>:std::function<R(A...)> {using std::function<R(A...)>::function;using std::function<R(A...)>::operator=;TFunction() {}};
template<class T> struct TFunctionRef;
template<class R,class... A> struct TFunctionRef<R(A...)> {std::function<R(A...)> F;template<class X> TFunctionRef(X&& Is):F(std::ref(Is)) {}R operator()(A... Args) const {return F(std::forward<A>(Args)...);}};
namespace ESPMode {constexpr int NotThreadSafe=0,ThreadSafe=1;}
template<class T,int M=1> struct TSharedPtr:std::shared_ptr<T> {using std::shared_ptr<T>::shared_ptr;TSharedPtr() {}TSharedPtr(std::shared_ptr<T> P):std::shared_ptr<T>(P) {}bool IsValid() const {return this->get()!=nullptr;}void Reset() {this->reset();}T* Get() const {return this->get();}};
template<class T,int M=1> using TSharedRef=TSharedPtr<T,M>;
template<class T,int M=1,class... A> TSharedPtr<T,M> MakeShared(A&&... Args) {return TSharedPtr<T,M>(std::make_shared<T>(std::forward<A>(Args)...));}
template<class T> struct TObjectPtr {T* P=nullptr;TObjectPtr() {}TObjectPtr(T* Q):P(Q) {}operator T*() const {return P;}T* operator->() const {return P;}T* Get() const {return P;}};
template<class T> struct TWeakObjectPtr {T* P=nullptr;TWeakObjectPtr() {}TWeakObjectPtr(T* Q):P(Q) {}T* Get() const {return P;}bool IsValid() const {return P!=nullptr;}void Reset() {P=nullptr;}T* operator->() const {return P;}explicit operator bool() const {return P!=nullptr;}};
struct FTickerDelegate {std::function<bool(float)> F;template<class X> static FTickerDelegate CreateLambda(X Is) {return {Is};}};
struct FTSTicker
{
	std::vector<std::function<bool(float)>> All;
	static FTSTicker& GetCoreTicker() {static FTSTicker One;return One;}
	void AddTicker(const FTickerDelegate& D,float=0) {All.push_back(D.F);}
	void Tick(float Dt) {auto Now=std::move(All);All.clear();for (auto& F:Now) if (F(Dt)) All.push_back(F);}
};
template<class... A> struct TMulticast {std::vector<std::function<void(A...)>> All;template<class X> void AddLambda(X Is) {All.push_back(Is);}void Broadcast(A... Args) {auto Now=All;for (auto& F:Now) F(Args...);}};
struct FCoreDelegates {static inline TMulticast<> OnPreExit;};
namespace ENamedThreads {enum Type {AnyBackgroundThreadNormalTask};}
template<class F> void AsyncTask(ENamedThreads::Type,F Does) {std::thread(Does).detach();}

// ---- the machine
struct FPlatformTime
{
	static double Seconds() {static const auto Began=std::chrono::steady_clock::now();return 1000+std::chrono::duration<double>(std::chrono::steady_clock::now()-Began).count();}
	static uint64 Cycles64() {return uint64(std::chrono::steady_clock::now().time_since_epoch().count());}
};
struct FDateTime {static FDateTime UtcNow() {return {};}int64 ToUnixTimestamp() const {return int64(time(nullptr));}};
struct FTimespan {static FTimespan Zero() {return {};}};
struct FMemory {static void Memcpy(void* A,const void* B,size_t N) {memcpy(A,B,N);}static int32 Memcmp(const void* A,const void* B,size_t N) {return memcmp(A,B,N);}};
struct FCommandLine {static inline FString Line;static const TCHAR* Get() {return *Line;}};
struct FParse
{
	static bool Param(const TCHAR* Line,const TCHAR* What) {return (std::wstring(Line)+L" ").find(L"-"+std::wstring(What)+L" ")!=std::wstring::npos;}
	static bool Value(const TCHAR* Line,const TCHAR* What,FString& Out) {const std::wstring All=Line;const size_t P=All.find(L"-"+std::wstring(What));if (P==std::wstring::npos) return false;const size_t A=P+1+wcslen(What);Out.S=All.substr(A,All.find(L' ',A)-A);return true;}
};
void WWSays(const char* Kind,const FString& Text); // main.cpp: a line to whoever drives this program
#define UE_LOG(Category,Level,Format,...) WWSays("log",FString::Printf(Format,##__VA_ARGS__))
struct FPaths {static FString ProjectSavedDir() {return TEXT("Saved");}};
inline FString operator/(const FString& A,const FString& B) {return A+TEXT("/")+B;}
enum {COPY_OK=0};
struct IFileManager {static IFileManager& Get() {static IFileManager One;return One;}uint32 Copy(const TCHAR*,const TCHAR*) {return COPY_OK;}};
struct FCompression
{
	static int32 CompressMemoryBound(FName,int32 N) {return int32(compressBound(uLong(N)));}
	static bool CompressMemory(FName,void* Out,int32& Size,const void* In,int32 N) {uLongf L=uLongf(Size);const bool bOk=compress(static_cast<Bytef*>(Out),&L,static_cast<const Bytef*>(In),uLong(N))==Z_OK;Size=int32(L);return bOk;}
	static bool UncompressMemory(FName,void* Out,int32 Full,const void* In,int32 N) {uLongf L=uLongf(Full);return uncompress(static_cast<Bytef*>(Out),&L,static_cast<const Bytef*>(In),uLong(N))==Z_OK&&L==uLongf(Full);}
};
struct FBase64
{
	static FString Encode(const uint8* P,uint32 N)
	{
		static const char* A="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
		std::wstring O;
		for (uint32 I=0;I<N;I+=3) {const uint32 V=uint32(P[I])<<16|(I+1<N?uint32(P[I+1])<<8:0)|(I+2<N?P[I+2]:0);O+=wchar_t(A[V>>18]);O+=wchar_t(A[V>>12&63]);O+=I+1<N?wchar_t(A[V>>6&63]):L'=';O+=I+2<N?wchar_t(A[V&63]):L'=';}
		return O;
	}
	static bool Decode(const FString& Text,TArray<uint8>& Out)
	{
		static const std::string A="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
		Out.Reset();
		if (Text.Len()%4) return false;
		uint32 V=0;int32 Bits=0;
		for (const TCHAR C:Text) {if (C=='=') break;const size_t I=C<128?A.find(char(C)):std::string::npos;if (I==std::string::npos) return false;V=V<<6|uint32(I);if ((Bits+=6)>=8) {Bits-=8;Out.Add(uint8(V>>Bits));}}
		return true;
	}
};

// ---- what goes into bytes
class FArchive
{
protected:
	bool bLoads=false,bError=false;
	int64 ArMaxSerializeSize=0;
public:
	virtual ~FArchive() {}
	virtual void Serialize(void* P,int64 N)=0;
	virtual int64 Tell() {return 0;}
	virtual int64 TotalSize() {return 0;}
	virtual void Seek(int64) {}
	bool IsLoading() const {return bLoads;}
	bool IsError() const {return bError;}
	void SetError() {bError=true;}
	int64 Longest() const {return ArMaxSerializeSize;}
};
class FMemoryReader:public FArchive
{
	const TArray<uint8>& B;int64 At=0;
public:
	explicit FMemoryReader(const TArray<uint8>& From):B(From) {bLoads=true;}
	void Serialize(void* P,int64 N) override {if (!N||bError) return;if (At+N>B.Num()) {bError=true;return;}memcpy(P,B.GetData()+At,size_t(N));At+=N;}
	int64 Tell() override {return At;}
	int64 TotalSize() override {return B.Num();}
	void Seek(int64 To) override {At=To;}
};
class FMemoryWriter:public FArchive
{
	TArray<uint8>& B;
public:
	explicit FMemoryWriter(TArray<uint8>& To):B(To) {}
	void Serialize(void* P,int64 N) override {B.Append(static_cast<const uint8*>(P),int32(N));}
	int64 Tell() override {return B.Num();}
	int64 TotalSize() override {return B.Num();}
};
template<class T> std::enable_if_t<std::is_arithmetic_v<T>&&!std::is_same_v<T,bool>,FArchive&> operator<<(FArchive& Ar,T& V) {Ar.Serialize(&V,sizeof(T));return Ar;}
inline FArchive& operator<<(FArchive& Ar,bool& V) {uint32 W=V;Ar.Serialize(&W,4);if (Ar.IsLoading()) {if (W>1) Ar.SetError();V=W!=0;}return Ar;} // four bytes in the engine, too
inline FArchive& operator<<(FArchive& Ar,FString& V)
{
	std::u16string T;
	if (!Ar.IsLoading()) for (const TCHAR C:V) T+=C>0xffff?u'?':char16_t(C);
	int32 N=Ar.IsLoading()?0:T.empty()?0:-int32(T.size())-1;
	Ar<<N;
	if (!Ar.IsLoading()) {if (N) Ar.Serialize(T.data(),int64(T.size()+1)*2);return Ar;}
	V.Reset();
	const int64 Count=N<0?-int64(N):N;
	if (Ar.IsError()||(Ar.Longest()&&Count>Ar.Longest())) {Ar.SetError();return Ar;}
	if (N<0) {T.resize(size_t(Count));Ar.Serialize(T.data(),Count*2);if (Ar.IsError()) return Ar;for (size_t I=0;I+1<T.size();I++) V+=TCHAR(T[I]);}
	else if (N>0) {std::string A(size_t(Count),0);Ar.Serialize(A.data(),Count);if (Ar.IsError()) return Ar;for (size_t I=0;I+1<A.size();I++) V+=TCHAR(uint8(A[I]));}
	return Ar;
}
inline FArchive& operator<<(FArchive& Ar,FName& V) {FString S=V.ToString();Ar<<S;if (Ar.IsLoading()) V=FName(S);return Ar;}
inline FArchive& operator<<(FArchive& Ar,FVector& V) {return Ar<<V.X<<V.Y<<V.Z;}
inline FArchive& operator<<(FArchive& Ar,FVector4& V) {return Ar<<V.X<<V.Y<<V.Z<<V.W;}
inline FArchive& operator<<(FArchive& Ar,FRotator& V) {return Ar<<V.Pitch<<V.Yaw<<V.Roll;}
template<class K,class V> FArchive& operator<<(FArchive& Ar,TPair<K,V>& P) {return Ar<<P.Key<<P.Value;}
template<class T> FArchive& operator<<(FArchive& Ar,TArray<T>& All)
{
	int32 N=All.Num();Ar<<N;
	if (Ar.IsLoading()) {All.Reset();if (Ar.IsError()||N<0||(Ar.Longest()&&int64(N)>Ar.Longest())) {Ar.SetError();return Ar;}All.SetNum(N);}
	if constexpr (std::is_same_v<T,uint8>) Ar.Serialize(All.GetData(),N);
	else for (T& X:All) {Ar<<X;if (Ar.IsError()) break;}
	return Ar;
}

// ---- the things of a world, as far as anybody asks for them
struct UObject {virtual ~UObject() {}struct UWorld* GetWorld() const;};
struct FHitResult {};
enum ECollisionChannel {ECC_Pawn};
struct FCollisionQueryParams {FCollisionQueryParams(FName,bool,const void*) {}};
struct FCollisionShape {static FCollisionShape MakeCapsule(float,float) {return {};}};
struct UWorld:UObject
{
	bool LineTraceTestByChannel(FVector,FVector,ECollisionChannel,const FCollisionQueryParams&) const {return false;}
	bool OverlapBlockingTestByChannel(FVector,FQuat,ECollisionChannel,const FCollisionShape&,const FCollisionQueryParams&) const {return false;}
	bool LineTraceSingleByChannel(FHitResult&,FVector,FVector,ECollisionChannel,const FCollisionQueryParams&) const {return true;}
};
inline UWorld* UObject::GetWorld() const {static UWorld One;return &One;}
struct AActor:UObject {FVector Loc;FVector GetActorLocation() const {return Loc;}void SetActorLocation(FVector V) {Loc=V;}void Destroy() {}};
struct UDataAsset:UObject {};
struct USaveGame:UObject {};
struct UActorComponent:UObject {};
struct USoundBase;
struct FBoxSphere {struct FBox {double ComputeSquaredDistanceToPoint(const FVector&) const {return 1e9;}};FBox GetBox() const {return {};}};
struct UPrimitiveComponent:UActorComponent {FBoxSphere Bounds;};
struct UInstancedStaticMeshComponent:UPrimitiveComponent {};
struct UHierarchicalInstancedStaticMeshComponent:UInstancedStaticMeshComponent {};
struct UAudioComponent:UActorComponent {};
struct UTexture2D;
struct FKey {};
struct APlayerController:UObject {bool bTalkKey=false;bool IsInputKeyDown(const FKey&) const {return bTalkKey;}};
template<class T> T* Cast(APlayerController* P) {return P;}
template<class T> bool IsValid(const T& P) {return P!=nullptr;}
template<class T> struct TActorIterator {explicit TActorIterator(const UWorld*) {}explicit operator bool() const {return false;}TActorIterator& operator++() {return *this;}T* operator*() const {return nullptr;}T* operator->() const {return nullptr;}};
struct UGameplayStatics
{
	static void SetGamePaused(const UObject* C,bool bOn);
	static void OpenLevel(const UObject* C,FName Map,bool,const FString& Options);
	static bool SaveGameToMemory(class UGenesisSave* S,TArray<uint8>& Out);
	static USaveGame* LoadGameFromMemory(const TArray<uint8>& From);
};

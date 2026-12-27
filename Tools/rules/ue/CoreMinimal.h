// As much of Unreal's core as Source/Wildworks/GenesisWorld and GenesisFuel use, out of the standard library, so that the rules of the factory (UGenesisSave::Test)
// run without the engine: Tools/quick.py rules. Same names, same meaning; nothing here goes into the game.
#pragma once
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <functional>
#include <initializer_list>
#include <map>
#include <memory>
#include <string>
#include <string_view>
#include <type_traits>
#include <unordered_map>
#include <utility>
#include <vector>

using int32=std::int32_t; using uint32=std::uint32_t; using int64=std::int64_t; using uint64=std::uint64_t; using uint8=std::uint8_t; using TCHAR=char;
#define TEXT(X) X
#define UCLASS(...)
#define USTRUCT(...)
#define UPROPERTY(...)
#define UFUNCTION(...)
#define GENERATED_BODY()
#define WILDWORKS_API
#define check(X) do {if (!(X)) {std::fprintf(stderr,"check failed: %s, %s:%d\n",#X,__FILE__,__LINE__);std::abort();}} while (0)
inline constexpr int32 MAX_int32=2147483647;
inline constexpr int32 INDEX_NONE=-1;
inline constexpr double UE_PI=3.14159265358979323846;
#define PI 3.1415926535897932f
enum EForceInit {ForceInit};

inline int GWrong=0; // what the log called an error
#define UE_LOG(Category,Kind,...) ww_log(#Kind,__VA_ARGS__)
template<class... T> void ww_log(const char* Kind,const char* Words,T... V)
{
	const bool bError=std::string_view(Kind)=="Error"; GWrong+=bError;
	if (bError) std::printf("WRONG ");
	if constexpr (sizeof...(V)==0) std::printf("%s",Words); else std::printf(Words,V...);
	std::printf("\n");
}

struct FMath
{
	template<class A,class B> static constexpr auto Min(A X,B Y) {using T=std::common_type_t<A,B>;return T(X)<T(Y)?T(X):T(Y);}
	template<class A,class B> static constexpr auto Max(A X,B Y) {using T=std::common_type_t<A,B>;return T(X)>T(Y)?T(X):T(Y);}
	template<class A,class B,class C> static constexpr auto Clamp(A X,B L,C H) {using T=std::common_type_t<A,B,C>;return T(X)<T(L)?T(L):T(X)>T(H)?T(H):T(X);}
	template<class A,class B,class C> static constexpr auto Min3(A X,B Y,C Z) {return Min(Min(X,Y),Z);}
	template<class T> static T Abs(T X) {return X<0?-X:X;}
	template<class T,class U> static T Lerp(T A,T B,U F) {return T(A+(B-A)*F);}
	static float Lerp(float A,float B,float F) {return A+(B-A)*F;}
	template<class A,class B,class C> static bool IsWithin(A X,B L,C H) {return X>=L&&X<H;}
	template<class A,class B> static bool IsNearlyEqual(A X,B Y,double Off=1e-8) {return std::abs(double(X)-double(Y))<=Off;}
	template<class T> static auto Sqrt(T X) {return std::sqrt(X);}
	template<class T> static auto Sin(T X) {return std::sin(X);}
	template<class T> static auto Cos(T X) {return std::cos(X);}
	template<class A,class B> static auto Fmod(A X,B Y) {return std::fmod(X,Y);}
	static int32 RoundToInt32(double X) {return int32(std::floor(X+.5));}
	static int32 RoundToInt(double X) {return RoundToInt32(X);}
	static int32 FloorToInt32(double X) {return int32(std::floor(X));}
	static int32 CeilToInt32(double X) {return int32(std::ceil(X));}
	static double CeilToDouble(double X) {return std::ceil(X);}
	static float FindDeltaAngleDegrees(float A,float B) {float D=B-A;while (D>180) D-=360;while (D<-180) D+=360;return D;}
};
struct FCrc {};

// ---- lists
template<class T> class TArray
{
	std::vector<T> V;
public:
	TArray()=default;
	TArray(std::initializer_list<T> In):V(In) {}
	template<class U> requires (!std::is_same_v<U,T>&&std::is_convertible_v<const U&,T>) TArray(std::initializer_list<U> In) {for (const auto& X:In) V.push_back(T(X));}
	int32 Num() const {return int32(V.size());}
	bool IsEmpty() const {return V.empty();}
	bool IsValidIndex(int32 I) const {return I>=0&&I<Num();}
	T& operator[](int32 I) {check(IsValidIndex(I));return V[I];}
	const T& operator[](int32 I) const {check(IsValidIndex(I));return V[I];}
	int32 Add(const T& X) {T Own=X;V.push_back(std::move(Own));return Num()-1;}
	T& Add_GetRef(const T& X) {Add(X);return V.back();}
	T& AddDefaulted_GetRef() {V.emplace_back();return V.back();}
	template<class... A> int32 Emplace(A&&... X) {V.emplace_back(std::forward<A>(X)...);return Num()-1;}
	void Swap(int32 A,int32 B) {std::swap(V[A],V[B]);}
	int32 AddUnique(const T& X) {const int32 I=Find(X);return I>=0?I:Add(X);}
	void Append(const TArray& In) {const auto Own=In.V;V.insert(V.end(),Own.begin(),Own.end());}
	int32 Find(const T& X) const {for (int32 I=0;I<Num();I++) if (V[I]==X) return I;return -1;}
	template<class U> bool Contains(const U& X) const {for (const auto& Y:V) if (Y==X) return true;return false;}
	template<class P> bool ContainsByPredicate(P F) const {return std::any_of(V.begin(),V.end(),F);}
	template<class P> T* FindByPredicate(P F) {for (auto& X:V) if (F(X)) return &X;return nullptr;}
	template<class P> const T* FindByPredicate(P F) const {for (const auto& X:V) if (F(X)) return &X;return nullptr;}
	template<class P> int32 IndexOfByPredicate(P F) const {for (int32 I=0;I<Num();I++) if (F(V[I])) return I;return -1;}
	template<class P> int32 RemoveAll(P F) {const int32 Was=Num();V.erase(std::remove_if(V.begin(),V.end(),F),V.end());return Was-Num();}
	void RemoveAt(int32 I) {check(IsValidIndex(I));V.erase(V.begin()+I);}
	int32 Remove(const T& X) {return RemoveAll([&](const T& Y){return Y==X;});}
	void Insert(const T& X,int32 I) {V.insert(V.begin()+I,X);}
	void Reset() {V.clear();}
	void Empty() {V.clear();}
	void SetNum(int32 N) {V.resize(N);}
	void SetNumZeroed(int32 N) {V.resize(N,T());}
	void Init(const T& X,int32 N) {V.assign(N,X);}
	T Pop() {check(!V.empty());T X=std::move(V.back());V.pop_back();return X;}
	T& Last(int32 Back=0) {check(Num()>Back);return V[V.size()-1-Back];}
	const T& Last(int32 Back=0) const {check(Num()>Back);return V[V.size()-1-Back];}
	template<class P> void Sort(P F) {std::sort(V.begin(),V.end(),F);}
	template<class P> void StableSort(P F) {std::stable_sort(V.begin(),V.end(),F);}
	T* GetData() {return V.data();}
	const T* GetData() const {return V.data();}
	auto begin() {return V.begin();} auto end() {return V.end();}
	auto begin() const {return V.begin();} auto end() const {return V.end();}
	bool operator==(const TArray& B) const {return V==B.V;}
};
namespace Algo {template<class T> void Reverse(TArray<T>& A) {std::reverse(A.begin(),A.end());}}
template<class T> void Swap(T& A,T& B) {std::swap(A,B);}
template<class T> std::remove_reference_t<T>&& MoveTemp(T&& X) {return static_cast<std::remove_reference_t<T>&&>(X);}

template<class K,class U> class TMap
{
	std::map<K,U> M;
public:
	U& Add(const K& Key,const U& X=U()) {return M[Key]=X;}
	const U* Find(const K& Key) const {const auto I=M.find(Key);return I==M.end()?nullptr:&I->second;}
	U* Find(const K& Key) {const auto I=M.find(Key);return I==M.end()?nullptr:&I->second;}
	U& FindOrAdd(const K& Key,const U& X=U()) {return M.try_emplace(Key,X).first->second;}
	U& FindChecked(const K& Key) {U* X=Find(Key);check(X);return *X;}
	U FindRef(const K& Key) const {const U* X=Find(Key);return X?*X:U();}
	bool Contains(const K& Key) const {return M.count(Key)>0;}
	U& operator[](const K& Key) {return FindChecked(Key);}
	const U& operator[](const K& Key) const {const U* X=Find(Key);check(X);return *X;}
	int32 Num() const {return int32(M.size());}
	int32 Remove(const K& Key) {return int32(M.erase(Key));}
	void Reset() {M.clear();}
	void Empty() {M.clear();}
	struct FPair {const K& Key;const U& Value;};
	struct FAt {typename std::map<K,U>::const_iterator I;FPair operator*() const {return {I->first,I->second};}void operator++() {++I;}bool operator!=(const FAt& B) const {return I!=B.I;}};
	FAt begin() const {return {M.begin()};}
	FAt end() const {return {M.end()};}
};
template<class K> class TSet
{
	std::map<K,bool> M;
public:
	TSet()=default;
	TSet(std::initializer_list<const char*> In) {for (const char* X:In) Add(K(X));}
	void Add(const K& Key,bool* bWas=nullptr) {const bool bNew=M.emplace(Key,true).second;if (bWas) *bWas=!bNew;}
	bool Contains(const K& Key) const {return M.count(Key)>0;}
	int32 Remove(const K& Key) {return int32(M.erase(Key));}
	int32 Num() const {return int32(M.size());}
	void Reset() {M.clear();}
};
template<class A,class B> struct TPair {A Key;B Value;TPair(const A& X,const B& Y):Key(X),Value(Y) {}};
template<class F> using TFunctionRef=std::function<F>;
template<class F> using TFunction=std::function<F>;
template<class T> using TObjectPtr=T*;

// ---- words
class FString
{
	std::string S;
public:
	FString()=default;
	FString(const char* In):S(In?In:"") {}
	FString(std::string In):S(std::move(In)) {}
	const char* operator*() const {return S.c_str();}
	bool IsEmpty() const {return S.empty();}
	int32 Len() const {return int32(S.size());}
	FString Replace(const char* What,const FString& With) const {std::string Out=S;const size_t Long=std::strlen(What);for (size_t I=Out.find(What);I!=std::string::npos;I=Out.find(What,I+With.S.size())) Out.replace(I,Long,With.S);return FString(Out);}
	bool Contains(const FString& B) const {return S.find(B.S)!=std::string::npos;}
	FString ToLower() const {std::string Out=S;for (char& C:Out) C=char(std::tolower(static_cast<unsigned char>(C)));return Out;}
	FString& operator+=(const FString& B) {S+=B.S;return *this;}
	friend FString operator+(const FString& A,const FString& B) {return FString(A.S+B.S);}
	bool operator==(const FString& B) const {return S==B.S;}
	static FString FromInt(int32 N) {return FString(std::to_string(N));}
	template<class... T> static FString Printf(const char* Words,T... V) {const int N=std::snprintf(nullptr,0,Words,V...);std::string Out(size_t(N)+1,0);std::snprintf(Out.data(),Out.size(),Words,V...);Out.resize(size_t(N));return FString(Out);}
	template<class T> static FString JoinBy(const TArray<T>& In,const char* Between,std::function<FString(const T&)> F) {FString Out;for (const auto& X:In) {if (!Out.IsEmpty()) Out+=Between;Out+=F(X);}return Out;}
};
class FName // a number in a table; big and small letters are the same, as in the engine
{
	int32 N=0;
	static std::vector<std::string>& Table() {static std::vector<std::string> T{"None"};return T;}
	static int32 Of(const char* In)
	{
		static std::unordered_map<std::string,int32> Known{{"none",0},{"",0}};
		std::string Low=In?In:"";
		for (char& C:Low) C=char(std::tolower(static_cast<unsigned char>(C)));
		if (const auto I=Known.find(Low);I!=Known.end()) return I->second;
		Table().push_back(In);
		return Known[Low]=int32(Table().size())-1;
	}
public:
	FName()=default;
	FName(const char* In):N(Of(In)) {}
	explicit FName(const FString& In):N(Of(*In)) {}
	bool IsNone() const {return N==0;}
	FString ToString() const {return FString(Table()[size_t(N)]);}
	friend bool operator==(FName A,FName B) {return A.N==B.N;}
	friend bool operator<(FName A,FName B) {return A.N<B.N;}
	bool LexicalLess(FName B) const {return Table()[size_t(N)]<Table()[size_t(B.N)];}
};
inline const FName NAME_None;

// ---- places
struct FRotator;
struct FVector
{
	double X=0,Y=0,Z=0;
	static const FVector ZeroVector;
	FVector()=default;
	FVector(double A,double B,double C):X(A),Y(B),Z(C) {}
	explicit FVector(const struct FVector4& V);
	explicit FVector(EForceInit) {}
	FVector operator+(const FVector& B) const {return {X+B.X,Y+B.Y,Z+B.Z};}
	FVector operator-(const FVector& B) const {return {X-B.X,Y-B.Y,Z-B.Z};}
	FVector operator*(double F) const {return {X*F,Y*F,Z*F};}
	double operator|(const FVector& B) const {return X*B.X+Y*B.Y+Z*B.Z;}
	bool operator==(const FVector& B) const {return X==B.X&&Y==B.Y&&Z==B.Z;}
	double SizeSquared2D() const {return X*X+Y*Y;}
	double Size() const {return std::sqrt(*this|*this);}
	bool ContainsNaN() const {return !std::isfinite(X)||!std::isfinite(Y)||!std::isfinite(Z);}
	bool IsZero() const {return X==0&&Y==0&&Z==0;}
	FVector GetAbs() const {return {std::abs(X),std::abs(Y),std::abs(Z)};}
	FString ToCompactString() const {return FString::Printf("V(X=%.2f, Y=%.2f, Z=%.2f)",X,Y,Z);}
	FRotator Rotation() const;
	static double Dist(const FVector& A,const FVector& B) {return (A-B).Size();}
	static double DistSquared(const FVector& A,const FVector& B) {return (A-B)|(A-B);}
	static double DistSquared2D(const FVector& A,const FVector& B) {return (A-B).SizeSquared2D();}
	static double Dist2D(const FVector& A,const FVector& B) {return std::sqrt(DistSquared2D(A,B));}
};
inline const FVector FVector::ZeroVector;
struct FVector4
{
	double X=0,Y=0,Z=0,W=0;
	FVector4()=default;
	FVector4(double A,double B,double C,double D):X(A),Y(B),Z(C),W(D) {}
	FVector4(const FVector& V,double D):X(V.X),Y(V.Y),Z(V.Z),W(D) {}
};
inline FVector::FVector(const FVector4& V):X(V.X),Y(V.Y),Z(V.Z) {}
struct FRotator
{
	double Pitch=0,Yaw=0,Roll=0;
	static const FRotator ZeroRotator;
	FRotator()=default;
	FRotator(double P,double Y,double R):Pitch(P),Yaw(Y),Roll(R) {}
	bool ContainsNaN() const {return !std::isfinite(Pitch)||!std::isfinite(Yaw)||!std::isfinite(Roll);}
	static double NormalizeAxis(double A) {A=std::fmod(A,360.);if (A<0) A+=360;return A>180?A-360:A;}
	FVector Vector() const {const double P=Pitch*UE_PI/180,Y=Yaw*UE_PI/180;return {std::cos(P)*std::cos(Y),std::cos(P)*std::sin(Y),std::sin(P)};}
	FVector RotateVector(const FVector& V) const {check(Pitch==0&&Roll==0);const double Y=Yaw*UE_PI/180,C=std::cos(Y),S=std::sin(Y);return {V.X*C-V.Y*S,V.X*S+V.Y*C,V.Z};} // a turn about the upright is all the rules ask for
	struct FQuat Quaternion() const;
};
struct FQuat {FRotator R;FVector UnrotateVector(const FVector& V) const {return FRotator(0,-R.Yaw,0).RotateVector(V);}};
inline FQuat FRotator::Quaternion() const {return {*this};}
inline const FRotator FRotator::ZeroRotator;
inline FRotator FVector::Rotation() const {return {std::atan2(Z,std::sqrt(X*X+Y*Y))*180/UE_PI,std::atan2(Y,X)*180/UE_PI,0};}
struct FIntPoint {int32 X=0,Y=0;FIntPoint()=default;FIntPoint(int32 A,int32 B):X(A),Y(B) {}};
struct FPlatformTime {static double Seconds() {return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();}};

// ---- objects: made and never thrown away, a test does not live long
class UObject {public: virtual ~UObject()=default;};
class UDataAsset:public UObject {};
class USaveGame:public UObject {};
class AActor:public UObject {public: class USceneComponent* RootComponent=nullptr;template<class T> T* CreateDefaultSubobject(const char*) {return new T;}};
struct FLifetimeProperty {};
class UActorComponent:public UObject
{
public:
	using Super=UActorComponent;
	struct FOwner {bool HasAuthority() const {return true;}};
	FOwner* GetOwner() const {static FOwner One;return &One;}
	void SetIsReplicatedByDefault(bool) {}
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>&) const {}
};
class USceneComponent:public UObject {};
template<class T> T* NewObject() {return new T;}
template<class T,class U> T* Cast(U* X) {return dynamic_cast<T*>(X);}

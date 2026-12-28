// Two in one world: what the two sides say to each other, and how it is put into the game (GenesisCoop.h tells how it works).
#include "GenesisCoop.h"
#include "GenesisLobby.h"
#include "GenesisParty.h"
#include "GenesisSession.h"
#include "GenesisTables.h"
#include "GenesisCards.h"
#include "WWAnimal.h"
#include "WWCharacter.h"
#include "WWDiary.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "WWIsland.h"
#include "WWLine.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "WWTalk.h"
#include "WWText.h"
#include "WWVersion.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/StaticMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Compression.h"
#include "Misc/CoreDelegates.h"
#include "Misc/Paths.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"
#include "UnrealClient.h"
#include <limits>
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
// The line is not a part of the session: it asks the settings for the language itself.
static FString Tr(const TCHAR* Az,const TCHAR* En,const TCHAR* Turkish) {const int32 L=UWWUserSettings::Get()->Language;return L==1?Az:L==2?Turkish:En;}

// ---- the words
// A place that is no number, or lies beyond any map, would go from one message into the save, the physics and the picture. The message it stands in counts as
// broken: whoever reads it asks for IsError() and does not take it.
static bool GXFit(double V) {return FMath::IsFinite(V)&&FMath::Abs(V)<1e8;}
static bool GXFit(const FVector& V) {return GXFit(V.X)&&GXFit(V.Y)&&GXFit(V.Z);}
static bool GXFit(const FVector4& V) {return GXFit(FVector(V))&&GXFit(V.W);}
static bool GXFit(const FRotator& V) {return GXFit(V.Pitch)&&GXFit(V.Yaw)&&GXFit(V.Roll);}
template<class T> static bool GXFit(const TArray<T>& All) {return !All.ContainsByPredicate([](const T& V){return !GXFit(V);});}
static FArchive& GXMust(FArchive& Ar,bool bFit) {if (Ar.IsLoading()&&!bFit) Ar.SetError();return Ar;}
// A list says first how long it is, and the engine makes room for that many before it reads on (Array.h). It cannot be longer than what is left of the message.
// Each: the fewest bytes that one of them takes.
template<class T> static FArchive& GXList(FArchive& Ar,TArray<T>& All,int32 Each)
{
	if (Ar.IsLoading())
	{
		const int64 From=Ar.Tell();
		int32 N=0;
		if (Ar.IsError()||Ar.TotalSize()-From<4) {Ar.SetError();return Ar;}
		Ar<<N;
		if (Ar.IsError()||N<0||int64(N)*Each>Ar.TotalSize()-From-4) {Ar.SetError();return Ar;}
		Ar.Seek(From);
	}
	return Ar<<All;
}
FArchive& operator<<(FArchive& Ar,FWWStack& T) {return Ar<<T.Item<<T.Count;}
FArchive& operator<<(FArchive& Ar,FGXUnit& U)
{
	Ar<<U.Id<<U.Kind<<U.Pos<<U.Yaw<<U.Input<<U.Output<<U.Parent<<U.Fuel<<U.Progress<<U.Ore<<U.Recipe<<U.Mark<<U.Route<<U.Rich<<U.Clean;
	Ar<<U.Over<<U.Doors;
	uint8 Bits=(U.Open?1:0)|(U.Tripped?2:0)|(U.Light?4:0)|(U.Big?8:0)|(U.Held?16:0);
	Ar<<Bits;
	U.Open=(Bits&1)!=0;U.Tripped=(Bits&2)!=0;U.Light=(Bits&4)!=0;U.Big=(Bits&8)!=0;U.Held=(Bits&16)!=0;
	return GXMust(Ar,GXFit(U.Pos)&&GXFit(U.Yaw)&&GXFit(U.Fuel)&&GXFit(U.Progress)&&GXFit(U.Rich)&&GXFit(U.Clean)&&GXFit(U.Over));
}
static FArchive& operator<<(FArchive& Ar,FGXCargo& G) {return Ar<<G.Item<<G.At;}
FArchive& operator<<(FArchive& Ar,FGXLink& L)
{
	Ar<<L.From<<L.To<<L.Kind<<L.Travel<<L.Load<<L.Length<<L.Wait<<L.Fluid<<L.Fill<<L.Draw<<L.Drip<<L.Out<<L.In<<L.Via<<L.Turn<<L.Forms;
	return GXMust(Ar,GXFit(L.Via)&&GXFit(L.Turn)&&GXFit(L.Travel)&&GXFit(L.Length)&&GXFit(L.Wait)&&GXFit(L.Fill)&&GXFit(L.Draw)&&GXFit(L.Drip)&&!L.Load.ContainsByPredicate([](const FGXCargo& G){return !GXFit(G.At);}));
}
static FArchive& operator<<(FArchive& Ar,FGXSite& P) {return Ar<<P.U<<P.Given;}
static FArchive& operator<<(FArchive& Ar,FGXNews::FGiven& G) {return Ar<<G.Id<<G.More;}
static FArchive& operator<<(FArchive& Ar,FGXHalt& H) {return Ar<<H.Id<<H.At;}
FArchive& operator<<(FArchive& Ar,FGXTruck& T)
{
	Ar<<T.Pos<<T.Yaw<<T.Load<<T.Way<<T.Halts<<T.Next<<T.Travel<<T.Idle<<T.Go;
	uint8 Bits=(T.Knows?1:0)|(T.Runs?2:0)|(T.Stands?4:0);
	Ar<<Bits;
	T.Knows=(Bits&1)!=0;T.Runs=(Bits&2)!=0;T.Stands=(Bits&4)!=0;
	return GXMust(Ar,GXFit(T.Pos)&&GXFit(T.Yaw)&&GXFit(T.Way)&&GXFit(T.Travel)&&GXFit(T.Idle)&&GXFit(T.Go));
}
FArchive& operator<<(FArchive& Ar,FGXWound& W) {Ar<<W.Tree<<W.Places<<W.Blows<<W.Leans;return GXMust(Ar,GXFit(W.Tree)&&GXFit(W.Places)&&GXFit(W.Leans));}
static FArchive& operator<<(FArchive& Ar,FGXNews::FRig& R) {return Ar<<R.I<<R.bWay<<R.Is;}
static FArchive& operator<<(FArchive& Ar,FGXNews::FFelled& F) {Ar<<F.At<<F.Where<<F.When;return GXMust(Ar,GXFit(F.At)&&GXFit(F.Where)&&GXFit(F.When));}
static FArchive& operator<<(FArchive& Ar,FGXNews::FUnit& U)
{
	Ar<<U.Id<<U.What<<U.In<<U.Out<<U.Is.Recipe<<U.Is.Open<<U.Is.Tripped<<U.Is.Mark<<U.Is.Light<<U.Is.Fuel<<U.Is.Clean<<U.Is.Doors;
	return GXMust(Ar,GXFit(U.Is.Fuel)&&GXFit(U.Is.Clean));
}
static FArchive& operator<<(FArchive& Ar,FGXWorld::FTale& T)
{
	Ar<<T.Path<<T.Recording<<T.Gifts<<T.CampNote<<T.BoatAt<<T.Boat<<T.BoatYaw<<T.HouseAt<<T.SearchAt<<T.Chess<<T.Domino;
	return GXMust(Ar,GXFit(T.CampNote)&&GXFit(T.BoatAt)&&GXFit(T.BoatYaw)&&GXFit(T.HouseAt)&&GXFit(T.SearchAt));
}
void FGXNews::Talk(FArchive& Ar)
{
	Ar<<Number<<Built<<Dropped<<Gone<<Lifted<<Units<<Laid<<Cut<<bTrucks<<bTale<<Trucks<<Rigs<<Felled<<Grown<<Pruned<<Wounds<<Collected<<Back<<Found<<Milestones<<Made<<Core<<Walked<<Loose<<LaidBack<<Marks<<Planned<<Unplanned<<Given;
	if (bTale) Ar<<Tale;
	GXMust(Ar,GXFit(Grown)&&GXFit(Pruned));
}
void FGXTruth::Talk(FArchive& Ar) {Ar<<Heard<<Time<<Air<<Auto<<Units<<Links<<Trucks<<bSums<<Era<<EraAt<<OrderDone<<OrderFrom;GXMust(Ar,GXFit(Time)&&GXFit(Air)&&GXFit(EraAt));}

// ---- what has changed
FGXWorld::FTale FGXWorld::TaleOf(const UGenesisSave& S)
{
	FTale T;
	T.Path=S.Path;T.Recording=S.Recording;T.Gifts=S.Gifts;T.CampNote=S.CampNote;T.BoatAt=S.BoatAt;T.Boat=S.Boat;T.BoatYaw=S.BoatYaw;
	T.HouseAt=S.HouseAt;T.SearchAt=S.SearchAt;T.Chess=S.Chess;T.Domino=S.Domino;
	return T;
}
TArray<FName> FGXWorld::MarksOf(const UGenesisSave& S)
{
	return S.Seen.FilterByPredicate([](FName K){return K=="FireLit"||K.ToString().StartsWith(TEXT("Goal."));});
}
void FGXWorld::Take(const UGenesisSave& S)
{
	Units=S.Units;Drops=S.Drops;Links=S.Links;Trucks=S.Trucks;
	Cut=S.Cut;CutWhere=S.CutWhere;CutAt=S.CutAt;Pruned=S.Pruned;Wounds=S.Wounds;
	Collected=S.Collected;Found=S.Found;Milestones=S.Milestones;Made=S.Made;Core=S.Core;Walked=S.Walked;
	Sites=S.Sites;Loose=S.Lifted;Marks=MarksOf(S);
	Tale=TaleOf(S);
}
bool operator==(const FWWStack& A,const FWWStack& B) {return A.Item==B.Item&&A.Count==B.Count;}
static bool operator==(const FGXHalt& A,const FGXHalt& B) {return A.Id==B.Id&&A.At==B.At;}
static bool GXSameWay(const FGXTruck& A,const FGXTruck& B) {return A.Way.Num()==B.Way.Num()&&A.Knows==B.Knows;}
static bool operator==(const FGXTruck& A,const FGXTruck& B)
{
	return A.Pos==B.Pos&&A.Yaw==B.Yaw&&A.Knows==B.Knows&&A.Runs==B.Runs&&A.Stands==B.Stands&&A.Next==B.Next&&A.Load==B.Load&&A.Halts==B.Halts&&GXSameWay(A,B);
}
static bool operator==(const FGXWound& A,const FGXWound& B) {return A.Tree==B.Tree&&A.Blows==B.Blows&&A.Places.Num()==B.Places.Num()&&A.Leans==B.Leans;}
// How many more or fewer there are of each thing.
static TArray<FWWStack> GXMore(const TArray<FWWStack>& Was,const TArray<FWWStack>& Now)
{
	TArray<FWWStack> Out;
	if (Was==Now) return Out;
	for (const auto& T:Now)
		if (!Out.ContainsByPredicate([&](const FWWStack& X){return X.Item==T.Item;}))
			if (const int32 N=WWStacks::Count(Now,T.Item)-WWStacks::Count(Was,T.Item)) Out.Add({T.Item,N});
	for (const auto& T:Was)
		if (!WWStacks::Count(Now,T.Item)&&!Out.ContainsByPredicate([&](const FWWStack& X){return X.Item==T.Item;}))
			if (const int32 N=WWStacks::Count(Was,T.Item)) Out.Add({T.Item,-N});
	return Out;
}
template<class T> static void GXCame(const TArray<T>& Was,const TArray<T>& Now,TArray<T>& Came,TArray<T>* Went=nullptr)
{
	if (Was==Now) return;
	const TSet<T> Old(Was);
	for (const T& X:Now) if (!Old.Contains(X)) Came.Add(X);
	if (!Went) return;
	const TSet<T> New(Now);
	for (const T& X:Was) if (!New.Contains(X)) Went->Add(X);
}
FGXNews FGXNews::Between(const FGXWorld& Was,const UGenesisSave& S)
{
	FGXNews N;
	// What is built goes to the end of its list and what is taken down leaves it, so both lists are gone through side by side.
	int32 J=0;
	for (const auto& W:Was.Units)
	{
		if (!S.Units.IsValidIndex(J)||S.Units[J].Id!=W.Id) {N.Gone.Add(W.Id);continue;}
		const auto& U=S.Units[J++];
		FUnit X;
		X.What=uint8((U.Recipe!=W.Recipe?Recipe:0)|(U.Open!=W.Open?Open:0)|(U.Tripped!=W.Tripped?Trip:0)|(U.Mark!=W.Mark||U.Light!=W.Light?Better:0)|(U.Fuel!=W.Fuel?Burns:0)|(U.Clean!=W.Clean?Filter:0)|(U.Doors!=W.Doors?Leaves:0));
		X.In=GXMore(W.Input,U.Input);X.Out=GXMore(W.Output,U.Output);
		if (!X.What&&X.In.IsEmpty()&&X.Out.IsEmpty()) continue;
		X.Id=U.Id;X.Is=U;X.Is.Input.Reset();X.Is.Output.Reset();
		N.Units.Add(MoveTemp(X));
	}
	for (;J<S.Units.Num();J++) N.Built.Add(S.Units[J]);
	J=0;
	for (const auto& W:Was.Links)
	{
		if (S.Links.IsValidIndex(J)&&S.Links[J].From==W.From&&S.Links[J].To==W.To&&S.Links[J].Kind==W.Kind&&S.Links[J].Via==W.Via&&S.Links[J].Turn==W.Turn&&S.Links[J].Forms==W.Forms) {J++;continue;}
		FGXLink Ends;Ends.From=W.From;Ends.To=W.To;Ends.Kind=W.Kind;
		N.Cut.Add(Ends);
	}
	for (;J<S.Links.Num();J++) N.Laid.Add(S.Links[J]);
	J=0;
	for (const auto& W:Was.Sites)
	{
		if (!S.Sites.IsValidIndex(J)||S.Sites[J].U.Id!=W.U.Id) {N.Unplanned.Add(W.U.Id);continue;}
		const auto& P=S.Sites[J++];
		if (auto More=GXMore(W.Given,P.Given);!More.IsEmpty()) N.Given.Add({P.U.Id,MoveTemp(More)});
	}
	for (;J<S.Sites.Num();J++) N.Planned.Add(S.Sites[J]);
	J=0;
	for (const auto& W:Was.Drops)
	{
		if (!S.Drops.IsValidIndex(J)||S.Drops[J].Id!=W.Id) {N.Lifted.Add(W.Id);continue;}
		if (const auto& D=S.Drops[J++];!(D.Output==W.Output)) {N.Lifted.Add(W.Id);N.Dropped.Add(D);} // a bag that was partly emptied
	}
	for (;J<S.Drops.Num();J++) N.Dropped.Add(S.Drops[J]);
	if (Was.Trucks.Num()!=S.Trucks.Num()) {N.bTrucks=true;N.Trucks=S.Trucks;}
	else for (int32 I=0;I<S.Trucks.Num();I++)
	{
		if (S.Trucks[I]==Was.Trucks[I]) continue;
		auto& R=N.Rigs.AddDefaulted_GetRef();
		R.I=I;R.bWay=!GXSameWay(S.Trucks[I],Was.Trucks[I]);R.Is=S.Trucks[I];
		if (!R.bWay) R.Is.Way.Reset();
	}
	if (!(Was.Cut==S.Cut))
	{
		const TSet<FVector> Old(Was.Cut),New(S.Cut);
		for (int32 I=0;I<S.Cut.Num();I++) if (!Old.Contains(S.Cut[I])) N.Felled.Add({S.Cut[I],S.CutWhere.IsValidIndex(I)?S.CutWhere[I]:FVector::ZeroVector,S.CutAt.IsValidIndex(I)?S.CutAt[I]:S.Time});
		for (const FVector& P:Was.Cut) if (!New.Contains(P)) N.Grown.Add(P);
	}
	if (!(Was.Wounds==S.Wounds)) for (const auto& W:S.Wounds) if (!Was.Wounds.ContainsByPredicate([&](const FGXWound& X){return X==W;})) N.Wounds.Add(W);
	GXCame(Was.Pruned,S.Pruned,N.Pruned);
	GXCame(Was.Collected,S.Collected,N.Collected,&N.Back);
	GXCame(Was.Found,S.Found,N.Found);
	GXCame(Was.Milestones,S.Milestones,N.Milestones);
	GXCame(Was.Loose,S.Lifted,N.Loose,&N.LaidBack);
	GXCame(Was.Marks,FGXWorld::MarksOf(S),N.Marks);
	N.Made=GXMore(Was.Made,S.Made);N.Core=GXMore(Was.Core,S.Core);
	if (!(Was.Walked==S.Walked))
		for (int32 I=0;I<S.Walked.Num();I++) if (S.Walked[I]!=(Was.Walked.IsValidIndex(I)?Was.Walked[I]:0)) N.Walked.Add({I,S.Walked[I]});
	N.Tale=FGXWorld::TaleOf(S);N.bTale=!(N.Tale==Was.Tale);
	return N;
}
bool FGXNews::Empty() const
{
	return Built.IsEmpty()&&Dropped.IsEmpty()&&Gone.IsEmpty()&&Lifted.IsEmpty()&&Units.IsEmpty()&&Laid.IsEmpty()&&Cut.IsEmpty()&&!bTrucks&&Rigs.IsEmpty()&&!bTale&&Felled.IsEmpty()&&Grown.IsEmpty()&&Pruned.IsEmpty()
		&&Wounds.IsEmpty()&&Collected.IsEmpty()&&Back.IsEmpty()&&Found.IsEmpty()&&Milestones.IsEmpty()&&Made.IsEmpty()&&Core.IsEmpty()&&Walked.IsEmpty()
		&&Loose.IsEmpty()&&LaidBack.IsEmpty()&&Marks.IsEmpty()&&Planned.IsEmpty()&&Unplanned.IsEmpty()&&Given.IsEmpty();
}

// ---- the person and the world
FGXPerson UGenesisSave::Person() const
{
	FGXPerson P;
	P.Location=Location;P.View=View;P.Bag=Bag;P.Held=Held;P.Fed=Fed;P.Food=Food;P.Warmth=Warmth;P.Strong=Strong;P.Seek=Seek;P.Notes=Notes;P.Heard=Heard;
	P.HomeBed=HomeBed;P.LastFire=LastFire;P.SavedAt=SavedAt;P.SavedView=SavedView;P.SavedTime=SavedTime;P.Down=Down;
	P.Era=Era;P.Goals=Milestones.Num();P.Places=Found.Num();
	return P;
}
void UGenesisSave::Be(const FGXPerson& P)
{
	Location=P.Location;View=P.View;Bag=P.Bag;Held=P.Held;Fed=P.Fed;Food=P.Food;Warmth=P.Warmth;Strong=P.Strong;Seek=P.Seek;Notes=P.Notes;Heard=P.Heard;
	HomeBed=P.HomeBed;LastFire=P.LastFire;SavedAt=P.SavedAt;SavedView=P.SavedView;SavedTime=P.SavedTime;Down=P.Down;
}
FArchive& operator<<(FArchive& Ar,FGXPerson& P)
{
	Ar<<P.Key<<P.Name<<P.Location<<P.View;GXList(Ar,P.Bag,8);
	Ar<<P.Held<<P.Fed<<P.Food<<P.Warmth<<P.Strong<<P.Seek;GXList(Ar,P.Notes,4);
	Ar<<P.Heard<<P.HomeBed<<P.LastFire<<P.SavedAt<<P.SavedView<<P.SavedTime<<P.Down<<P.Era<<P.Goals<<P.Places;
	return GXMust(Ar,GXFit(P.Location)&&GXFit(P.View)&&GXFit(P.SavedAt)&&GXFit(P.SavedView)&&GXFit(P.Fed)&&GXFit(P.Food)&&GXFit(P.Warmth)&&GXFit(P.Strong)&&GXFit(P.SavedTime));
}
void FGXStand::Talk(FArchive& Ar) {Ar<<At<<Go<<Yaw<<Pitch<<Bits<<Held<<Doing<<Done<<Long;GXMust(Ar,GXFit(At)&&GXFit(Go)&&GXFit(Yaw)&&GXFit(Pitch)&&GXFit(Done)&&GXFit(Long));}

// The save as the friend is to load it: the same world, with their own person in it.
TArray<uint8> UGenesisSession::WorldFor(const FString& Who,const FString& Called)
{
	TArray<uint8> Out;
	S->Bag=C->Inventory->GetStacks();S->Location=C->GetActorLocation();S->View=C->GetControlRotation();
	const FGXPerson Host=S->Person();
	FGXPerson They;
	if (const auto* Old=S->Guests.FindByPredicate([&](const FGXPerson& P){return P.Key==Who;})) They=*Old;
	else
	{
		// The first time: beside the bed or the fire of the one who lives here, with what an old world can spare.
		They.Key=Who;They.Name=Called;
		FVector Beside=SafePlace();
		const FVector Host1=Beside;
		const float Half=C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(),Wide=C->GetCapsuleComponent()->GetScaledCapsuleRadius();
		FCollisionQueryParams Q(NAME_None,false,C);
		for (int32 I=0;I<8;I++) // on the same floor, and with no wall between
		{
			const FVector P=Host1+FRotator(0,90+45.f*I,0).Vector()*110+FVector(0,0,12);
			FHitResult Under;
			if (C->GetWorld()->LineTraceTestByChannel(Host1,P,ECC_Pawn,Q)||C->GetWorld()->OverlapBlockingTestByChannel(P,FQuat::Identity,ECC_Pawn,FCollisionShape::MakeCapsule(Wide,Half),Q)) continue;
			if (!C->GetWorld()->LineTraceSingleByChannel(Under,P,P-FVector(0,0,Half+70),ECC_Pawn,Q)) continue;
			Beside=P;break;
		}
		They.Location=They.SavedAt=Beside;They.SavedTime=S->Time;
		They.Heard=S->Heard;They.Notes=S->Notes;
		if (S->Era>0) {They.Bag.Add({"Axe",1});They.Bag.Add({"Pick",1});They.Bag.Add({"Lantern",1});They.Bag.Add({"Roast",3});}
		S->Guests.Add(They);
	}
	int32 Top=S->NextId;
	for (const auto& U:S->Units) Top=FMath::Max(Top,U.Id+1);
	for (const auto& D:S->Drops) Top=FMath::Max(Top,D.Id+1);
	for (const auto& P:S->Sites) Top=FMath::Max(Top,P.U.Id+1);
	const int32 Next=S->NextId;const bool Woke=S->Awakened;
	auto Others=MoveTemp(S->Guests);S->Guests.Reset();
	S->Be(They);S->NextId=Top+100000;S->Awakened=true; // what the friend builds is numbered far from what is built here
	UGameplayStatics::SaveGameToMemory(S,Out);
	S->Be(Host);S->NextId=Next;S->Awakened=Woke;S->Guests=MoveTemp(Others);
	return Out;
}

bool UGenesisSession::MateDrives(FVector Seat) const
{
	const auto& Co=FGXCoop::Get();
	return Co.Two()&&(Co.They.Bits&FGXStand::Drives)&&FVector::DistSquared2D(Co.They.At,Seat)<450.*450;
}
// ---- choices for good (FGXCoop::Agree)
void UGenesisSession::Picked(FName What,int32 Way)
{
	if (What=="Core") Choose(Way);
	else if (What=="Boat") {bShore=bSure=false;Depart(!Way);}
	else TakeGift(Way);
}
FString UGenesisSession::PickSays(FName What,int32 Way) const
{
	const FString& Who=FGXCoop::Get().Friend;
	FString Line1;
	if (What=="Boat") Line1=Way?GX("{0} qalmaq istəyir. Qayıq səni gözləyir","{0} wants to stay. The boat waits for you","{0} kalmak istiyor. Tekne seni bekliyor"):GX("{0} getməyə hazırdır. Qayıq səni gözləyir","{0} is ready to leave. The boat waits for you","{0} gitmeye hazır. Tekne seni bekliyor");
	else if (What=="Core") Line1=Way==0?GX("{0} seçdi: GENESIS özü aparsın. Kompüter evində sən də seç","{0} picked: GENESIS leads by itself. Choose too, at the computer house","{0} seçti: GENESIS kendisi yönetsin. Bilgisayar evinde sen de seç")
		:GX("{0} seçdi: GENESIS bizə tabe olsun. Rəsədxanada sən də seç","{0} picked: GENESIS obeys us. Choose too, at the observatory","{0} seçti: GENESIS bize bağlı kalsın. Gözlemevinde sen de seç");
	else
	{
		const int32 I=FMath::Clamp(S->OpenGift(),0,3);
		const auto& Gift1=GiftText(I,Way);
		Line1=TEXT("{0}: ")+Tr(Gift1[0],Gift1[1],Gift1[2])+TEXT("?   ")+GX("Zavod pəncərəsində sən də seç","Choose too, in the factory window","Fabrika penceresinde sen de seç");
	}
	return FString::Format(*Line1,FStringFormatOrderedArguments{FStringFormatArg(Who)});
}

// ---- what the other one did, put into this world
void UGenesisSession::DropUnit(int32 I)
{
	if (!S->Units.IsValidIndex(I)) return;
	for (const auto& A:{Bodies[I].Body,Bodies[I].Part,Bodies[I].Light}) if (A.IsValid()) A->Destroy();
	Bodies.RemoveAt(I);S->Units.RemoveAt(I);
	S->Connect();
}
static float GXFilled(const FGXSite& P,const FGenesisDef* D)
{
	int32 In=0,Of=0;
	for (const auto& T:P.Given) In+=T.Count;
	if (D) for (const auto& T:D->Cost) Of+=T.Count;
	return float(In)/FMath::Max(1,Of);
}
static AWWResourceNode* GXNodeAt(const UObject* World,FVector P)
{
	for (TActorIterator<AWWResourceNode> A(World->GetWorld());A;++A) if (UGenesisSave::SameTree(P,A->GetActorLocation())) return *A;
	return nullptr;
}
void UGenesisSession::PruneAt(FVector P)
{
	Unbend();
	const FVector Way=(P-FGXCoop::Get().They.At).GetSafeNormal2D();
	for (const auto& Weak:Thicket) if (auto* Painted=Weak.Get();Painted&&Painted->Bounds.GetBox().ComputeSquaredDistanceToPoint(P)<100)
		for (int32 I:Painted->GetInstancesOverlappingSphere(P,40,true))
			if (FTransform T;Painted->GetInstanceTransform(I,T,true)&&T.GetLocation().Equals(P,2)&&T.GetScale3D().GetAbsMax()>.005) {Topple(Painted,T,Painted,I,nullptr,Way);return;}
	for (const auto& Weak:Young) if (auto* A=Weak.Get();A&&A->GetActorLocation().Equals(P,2)) {Topple(A->GetStaticMeshComponent(),A->GetActorTransform(),nullptr,-1,A,Way);return;}
	S->Pruned.Add(P);
}
// Owe: what the other side has in the pack and may not have, because the last of it had been taken here a moment before. Only the host reckons it.
void UGenesisSession::Learn(FGXNews& N,TArray<FWWStack>& Owe)
{
	const auto& Co=FGXCoop::Get();
	const int32 AimId=Target()?Target()->Id:0;
	auto Find=[&](int32 Id){return S->Units.IndexOfByPredicate([&](const FGXUnit& U){return U.Id==Id;});};
	auto Twice=[&](int32 Id){if (const auto* Had=Co.Buried.Find(Id);Had&&!bGuest) Owe.Append(*Had);};
	auto Put=[&](TArray<FWWStack>& In,const FWWStack& T)
	{
		const int32 Short=FMath::Max(0,-(WWStacks::Count(In,T.Item)+T.Count));
		WWStacks::Add(In,T.Item,T.Count+Short);
		if (Short&&!bGuest) Owe.Add({T.Item,Short});
	};
	auto Tally1=[](TArray<FWWStack>& In,const TArray<FWWStack>& More){for (const auto& T:More) WWStacks::Add(In,T.Item,FMath::Max(T.Count,-WWStacks::Count(In,T.Item)));};
	auto LiftUp=[&](int32 Id)
	{
		for (int32 I=Items.Num()-1;I>=0;I--) if (Items[I].Id==Id) {if (Items[I].Model.IsValid()) Items[I].Model->Destroy();Items.RemoveAt(I);}
	};
	auto Same=[](const FGXLink& A,const FGXLink& B){return A.From==B.From&&A.To==B.To&&A.Kind==B.Kind;};

	auto Gone=[&](int32 J){if (S->Links.IsValidIndex(J)) {VanishLink(J);DropLink(J);}};
	for (const auto& L:N.Cut) Gone(S->Links.IndexOfByPredicate([&](const FGXLink& X){return Same(X,L);}));
	for (int32 Id:N.Gone)
	{
		const int32 I=Find(Id);
		if (I<0) {Twice(Id);continue;}
		for (int32 J=S->Links.Num()-1;J>=0;J--) if (S->Links[J].From==Id||S->Links[J].To==Id) Gone(J);
		Vanish(I);DropUnit(I);
	}
	auto PlanOf=[&](int32 Id){return S->Sites.IndexOfByPredicate([&](const FGXSite& P){return P.U.Id==Id;});};
	for (int32 Id:N.Unplanned)
	{
		const int32 I=PlanOf(Id);
		if (I<0) {if (Find(Id)<0&&!N.Built.ContainsByPredicate([&](const FGXUnit& U){return U.Id==Id;})) Twice(Id);continue;}
		if (SiteBodies.IsValidIndex(I)) {if (SiteBodies[I].IsValid()) SiteBodies[I]->Destroy();SiteBodies.RemoveAt(I);}
		S->Sites.RemoveAt(I);
	}
	for (const auto& P:N.Planned)
	{
		if (P.U.Id<=0||PlanOf(P.U.Id)>=0||Find(P.U.Id)>=0||!S->Def(P.U.Kind)) continue;
		S->Sites.Add(P);SpawnSite(P);
	}
	for (const auto& X:N.Given)
	{
		const int32 I=PlanOf(X.Id);
		if (I<0) // finished or given up here in the same moment: what was put in goes back
		{
			if (!bGuest) for (const auto& T:X.More) if (T.Count>0) Owe.Add({T.Item,-T.Count});
			continue;
		}
		for (const auto& T:X.More) WWStacks::Add(S->Sites[I].Given,T.Item,T.Count);
		if (SiteBodies.IsValidIndex(I)) HoloTint(SiteBodies[I].Get(),GXC::HoloPlan,GXFilled(S->Sites[I],S->Def(S->Sites[I].U.Kind)));
	}
	if (!N.Unplanned.IsEmpty()||!N.Planned.IsEmpty()) Plot=UndoPlot=FaultPlot=-1;
	for (const auto& U:N.Built)
	{
		if (U.Id<=0||Find(U.Id)>=0||!S->Def(U.Kind)) continue; // with such a one the save could not be read any more (Validate)
		S->Units.Add(U);SpawnUnit(S->Units.Last());
		Tidy(U.Kind,Bodies.Last().Body.Get());
		if (U.Kind=="PlayerHouse") ClearWood(HouseMiddle(U),HouseWide(U.Big));
		Appear(S->Units.Num()-1);TrimAt=-1;
	}
	S->Connect();
	for (const auto& L:N.Laid)
	{
		if (L.From==L.To||Find(L.From)<0||Find(L.To)<0||!S->Def(L.Kind)) continue;
		S->Links.Add(L);S->Connect();SpawnLink(S->Links.Last());
	}
	for (const auto& X:N.Units)
	{
		const int32 I=Find(X.Id);
		if (I<0) // taken down here, and all that was in it with it
		{
			for (const auto* Took:{&X.In,&X.Out}) for (const auto& T:*Took) if (T.Count<0&&!bGuest) Owe.Add({T.Item,-T.Count});
			continue;
		}
		auto& U=S->Units[I];
		for (const auto& T:X.In) Put(U.Input,T);
		for (const auto& T:X.Out) Put(U.Output,T);
		if (X.What&FGXNews::Recipe) U.Recipe=X.Is.Recipe;
		if (X.What&FGXNews::Open) U.Open=X.Is.Open;
		if (X.What&FGXNews::Trip) U.Tripped=X.Is.Tripped;
		if (X.What&FGXNews::Better) {U.Mark=X.Is.Mark;U.Light=X.Is.Light;}
		if (X.What&FGXNews::Burns) U.Fuel=X.Is.Fuel;
		if (X.What&FGXNews::Filter) U.Clean=X.Is.Clean;
		if (X.What&FGXNews::Leaves) U.Doors=X.Is.Doors;
	}
	if (N.bTrucks)
	{
		const bool Mine=S->Trucks.IsValidIndex(Driving);
		const FGXTruck Own=Mine?S->Trucks[Driving]:FGXTruck();
		S->Trucks=N.Trucks;Driving=-1;
		if (Mine)
		{
			for (int32 I=0;I<S->Trucks.Num();I++) if (Driving<0||FVector::DistSquared(S->Trucks[I].Pos,Own.Pos)<FVector::DistSquared(S->Trucks[Driving].Pos,Own.Pos)) Driving=I;
			if (Driving>=0&&!bRides) S->Trucks[Driving]=Own;
		}
		Garage();
	}
	for (auto& R:N.Rigs)
	{
		if (!S->Trucks.IsValidIndex(R.I)||Steers(R.I)) continue;
		auto& T=S->Trucks[R.I];
		if (!R.bWay) R.Is.Way=MoveTemp(T.Way);
		T=MoveTemp(R.Is);
	}
	for (int32 Id:N.Lifted)
	{
		if (!S->Drops.RemoveAll([&](const FGXUnit& D){return D.Id==Id;})) Twice(-Id);
		LiftUp(-Id);
	}
	for (const auto& D:N.Dropped)
	{
		if (S->Drops.ContainsByPredicate([&](const FGXUnit& X){return X.Id==D.Id;})) continue;
		S->Drops.Add(D);AddPickup(D.Kind,D.Pos,1,-D.Id,FMath::Frac(D.Pos.X*.01)*360);
	}
	for (int32 Id:N.Collected) {S->Collected.AddUnique(Id);LiftUp(Id);}
	for (int32 Id:N.Back) S->Collected.RemoveSingle(Id);
	if (!N.Loose.IsEmpty())
	{
		for (int32 Id:N.Loose) if (!S->Lifted.Contains(Id)) {S->Lifted.Add(Id);S->LiftedAt.Add(S->Time);LiftUp(Id);}
		// They were taken by hand, so they lay near the friend. What lies in no loaded part of the map is hidden when that part comes (Sweep).
		for (const auto& Weak:Forage) if (auto* Heap=Weak.Get();Heap&&Heap->Bounds.GetBox().ComputeSquaredDistanceToPoint(Co.They.At)<1200.*1200) Sweep(Heap);
	}
	for (int32 Id:N.LaidBack)
	{
		const int32 I=S->Lifted.Find(Id);
		if (I<0) continue;
		PutBack(Id);S->Lifted.RemoveAt(I);
		if (S->LiftedAt.IsValidIndex(I)) S->LiftedAt.RemoveAt(I);
	}
	for (FName K:N.Marks) S->Seen.AddUnique(K);
	for (const auto& F:N.Felled)
	{
		if (S->Cut.ContainsByPredicate([&](const FVector& P){return UGenesisSave::SameTree(P,F.At);})) continue;
		Fell(F.At,F.Where);S->CutAt.Last()=F.When;
		S->Wounds.RemoveAll([&](const FGXWound& W){return UGenesisSave::SameTree(W.Tree,F.At);});
		if (auto* A=GXNodeAt(C,F.At);!A) Lend(F.At,60,1);
		else if (!A->bSpent) // out of hearing: it lies there already
		{
			A->StayFelled(F.Where);
			if (!A->OwnStump()) A->SetActorEnableCollision(false);
		}
	}
	for (const FVector& P:N.Grown)
	{
		const int32 I=S->Cut.IndexOfByPredicate([&](const FVector& X){return UGenesisSave::SameTree(X,P);});
		if (I<0) continue;
		S->Cut.RemoveAt(I);
		if (S->CutAt.IsValidIndex(I)) S->CutAt.RemoveAt(I);
		if (S->CutWhere.IsValidIndex(I)) S->CutWhere.RemoveAt(I);
		if (auto* A=GXNodeAt(C,P);A&&A->bSpent) A->Regrow();
	}
	for (const auto& W:N.Wounds)
	{
		if (auto* Old=S->Wounds.FindByPredicate([&](const FGXWound& X){return UGenesisSave::SameTree(X.Tree,W.Tree);})) *Old=W;
		else S->Wounds.Add(W);
		if (auto* A=GXNodeAt(C,W.Tree);A&&!A->bSpent&&!A->Marked()) Scar(A);
	}
	for (const FVector& P:N.Pruned) if (!S->Pruned.ContainsByPredicate([&](const FVector& X){return X.Equals(P,2);})) PruneAt(P);
	for (int32 I:N.Found) S->Found.AddUnique(I);
	const bool Ended=!S->Milestones.Contains("Genesis")&&N.Milestones.Contains("Genesis");
	for (FName K:N.Milestones) S->Milestones.AddUnique(K);
	if (Ended) Awaken(false);
	Tally1(S->Made,N.Made);Tally1(S->Core,N.Core);
	for (const auto& X:N.Walked) if (S->Walked.IsValidIndex(X.Key)) {S->Walked[X.Key]|=X.Value;bMapStale=true;}
	if (N.bTale)
	{
		const auto& T=N.Tale;
		S->Path=T.Path;S->Recording|=T.Recording;S->Gifts=T.Gifts;S->CampNote=T.CampNote;
		auto First=[](float Ours,float Theirs){return Ours<0?Theirs:Theirs<0?Ours:FMath::Min(Ours,Theirs);};
		S->HouseAt=First(S->HouseAt,T.HouseAt);S->SearchAt=First(S->SearchAt,T.SearchAt);
		if (!Tables->bChess) S->Chess=T.Chess; // whoever sits at the board has the game
		if (!Tables->bDomino) S->Domino=T.Domino;
		if (!Aboard||bRides)
		{
			const bool Other=S->Boat!=T.Boat;
			S->Boat=T.Boat;S->BoatAt=T.BoatAt;S->BoatYaw=T.BoatYaw;
			if (Other) Moor();
		}
	}
	Unit=AimId?Find(AimId):-1;Link=Pickup=-1;
}
// The guest's machines run by themselves between two words of the host: here they are set to how the host's stand.
void UGenesisSession::Right(FGXTruth& T)
{
	const auto& Co=FGXCoop::Get();
	const float Behind=T.Time-S->Time;
	S->Time+=FMath::Abs(Behind)>.5f?Behind:Behind*.2f;
	S->Air=T.Air;
	auto Later=[&](int32 Id){const int32* At1=Co.Touched.Find(Id);return At1&&*At1>T.Heard;}; // the host has not heard yet what was done to it here
	bool Changed=false;
	for (auto& X:T.Units)
	{
		const int32* I=S->Index.Find(X.Id);
		if (!I||!S->Units.IsValidIndex(*I)||Later(X.Id)) continue;
		auto& U=S->Units[*I];
		Changed|=U.Open!=X.Open||U.Tripped!=X.Tripped||U.Mark!=X.Mark||U.Recipe!=X.Recipe;
		U.Input=MoveTemp(X.Input);U.Output=MoveTemp(X.Output);
		U.Recipe=X.Recipe;U.Open=X.Open;U.Tripped=X.Tripped;U.Mark=X.Mark;U.Light=X.Light;U.Fuel=X.Fuel;U.Clean=X.Clean;U.Ore=X.Ore;U.Rich=X.Rich;U.Route=X.Route;U.Over=X.Over;U.Doors=X.Doors;U.Held=X.Held;
		if (U.Kind!="Door") U.Progress=X.Progress; // a leaf swings by itself
	}
	for (auto& X:T.Links)
		if (auto* L=S->Links.FindByPredicate([&](const FGXLink& B){return B.From==X.From&&B.To==X.To&&B.Kind==X.Kind;}))
		{
			for (auto& G:X.Load) if (const auto* Same=L->Load.FindByPredicate([&](const FGXCargo& Old){return Old.Item==G.Item&&FMath::Abs(Old.At-G.At)<UGenesisSave::BeltGap/2;})) G.Body=Same->Body; // the same thing goes on in the same body
			L->Load=MoveTemp(X.Load);L->Travel=X.Travel;L->Wait=X.Wait;L->Fluid=X.Fluid;L->Fill=X.Fill;L->Draw=X.Draw;L->Drip=X.Drip;
		}
	if (T.bSums)
	{
		S->Auto=MoveTemp(T.Auto);S->OrderDone=T.OrderDone;S->OrderFrom=T.OrderFrom;
		if (T.Trucks.Num()==S->Trucks.Num())
			for (int32 I=0;I<T.Trucks.Num();I++)
			{
				if (Steers(I)||Later(-1-I)) continue;
				T.Trucks[I].Way=MoveTemp(S->Trucks[I].Way);S->Trucks[I]=MoveTemp(T.Trucks[I]);
			}
		if (T.Era!=S->Era)
		{
			S->Era=S->Chapter=T.Era;S->EraAt=T.EraAt;
			Sort();EraShow=9;Craft=0;
			C->Sound(C->UiSelect,1.f);C->Sound(C->ForgeSounds,.9f);
		}
	}
	if (Changed) S->Connect();
}
// A blow of the friend's, on the same trunk in the same place: the cut opens here too, and the tree goes over by itself with the last one.
void UGenesisSession::Replay(FVector Tree,FVector At,FVector From)
{
	if (FVector::DistSquared2D(Tree,C->GetActorLocation())>14000.*14000) return; // too far to see or to hear: the news of its end is enough
	auto* A=GXNodeAt(C,Tree);
	if (!A) {Lend(Tree,60,1);A=GXNodeAt(C,Tree);}
	if (!A||A->bSpent) return;
	A->RegrowSeconds=0;
	auto* Hands=NewObject<UWWInventoryComponent>(A); // what it gives is the friend's, not ours
	A->Hit(Hands,A->RequiredTool,From,At);
	const double Tall=A->Mesh->Bounds.BoxExtent.Z*2;
	if (A->HitsRemaining()==1&&A->FallSeconds>0&&FVector::DistSquared2D(Tree,C->GetActorLocation())<Tall*Tall
		&&FMath::Abs(FRotator::NormalizeAxis((C->GetActorLocation()-Tree).Rotation().Yaw-A->FallYaw))<40) Danger("Tree",true);
}
FGXStand UGenesisSession::Standing() const
{
	FGXStand T;
	const FRotator View=C->GetControlRotation();
	T.At=C->GetActorLocation()-FVector(0,0,C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()+(C->bSwim?C->Drawn:0)); // over a shallow bed he lies in the water
	T.Go=C->GetVelocity();T.Yaw=float(View.Yaw);T.Pitch=float(View.GetNormalized().Pitch);
	T.Held=S->Held;
	if (Action>0&&ActionLength>0) {T.Doing=Pending;T.Long=ActionLength;T.Done=ActionLength-Action;}
	const bool Falls=C->GetCharacterMovement()->IsFalling()&&!C->bSwim;
	T.Bits=uint16((C->bDuck||S->bRests||Parlour->Sits()?FGXStand::Duck:0)|(C->bSwim?FGXStand::Swim:0)|(Falls?FGXStand::Air:0)|(bLantern?FGXStand::Lamp:0)|(Dead>0||Sleep>0?FGXStand::Lies:0)|(Faint>0?FGXStand::Hurt:0)|(IsModal()?FGXStand::Busy:0)|((Driving>=0||Aboard)&&!bRides?FGXStand::Drives:0)|(C->bSwim&&C->bUnder?FGXStand::Under:0)|(C->Haul>0||C->Scaling>0?FGXStand::Climbs:0));
	return T;
}

// ---- the line
struct FGXReader : FMemoryReader // nothing in a message can be longer than the message
{
	explicit FGXReader(const TArray<uint8>& From):FMemoryReader(From) {ArMaxSerializeSize=From.Num();}
};
static constexpr int32 GXMagic=0x43575757,GXSpeech=FGXCoop::Speech;
static const TCHAR* GXTitleMap=TEXT("/Game/Maps/AnimQA");
static const TCHAR* GXMode1=TEXT("game=/Script/Wildworks.WWGameMode");

FGXCoop& FGXCoop::Get() {static FGXCoop Only;return Only;}
void FGXCoop::Named(const FString& Name) {FriendId=UWWUserSettings::Clean(Name);Friend=UWWUserSettings::Shown(FriendId);}
void FGXCoop::Party(const uint8* Data,int32 Size)
{
	if (InRoom()||Two()) Tell(EWord::Party,[&](FArchive& Ar){TArray<uint8> Piece(Data,Size);Ar<<Piece;});
}
void FGXCoop::Keep(bool bHere)
{
	auto* Set=UWWUserSettings::Get();
	const int64 Now=FDateTime::UtcNow().ToUnixTimestamp();
	if (!bHere) {if (Set->BackTo.IsEmpty()) return;Set->BackTo.Reset();Set->BackName.Reset();Set->BackAt=0;}
	else {KeptAt=FPlatformTime::Seconds();Set->BackTo=Called;Set->BackName=Friend.IsEmpty()?UWWUserSettings::Shown(FWWLine::Get().RoomOf):Friend;Set->BackAt=Now;}
	Set->SaveSettings();
}
void FGXCoop::Together(float Dt)
{
	auto* G=Here.Get();
	if (!Open()||!Two()||!G||!G->S) return;
	if (auto* P=G->S->Guests.FindByPredicate([&](const FGXPerson& X){return X.Key==Key;})) {P->Together+=FMath::Min(Dt,1.f);P->Seen=FDateTime::UtcNow().ToUnixTimestamp();}
}
void FGXCoop::Watch()
{
	if (bWatching) return;
	bWatching=true;
	// The core's own clock: the line is kept while the game stands still in its menu.
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([](float Dt){return Get().Tick(Dt);}));
	FCoreDelegates::OnPreExit.AddLambda([]{Get().Here.Reset();Get().Leave();FWWTalk::Get().Close();});
}
FString FGXCoop::Address() const {if (const auto& Far=FWWLine::Get();Far.bReach) return Far.Ip;const FString Home=FWWWire::Home();return Home.IsEmpty()?FString(TEXT("-")):Home;}
float FGXCoop::AsksFor() const {return float(60-(FPlatformTime::Seconds()-Since));}
FString FGXCoop::Says() const
{
	const FString Far=TheyLoad>0?FString::Printf(TEXT("  %d %%"),FMath::RoundToInt(TheyLoad*100)):FString();
	if (const auto& Line1=FWWLine::Get();Guest()&&!Line1.RoomOf.IsEmpty()) return WWF(TEXT("You are in {0}'s lobby. They start the game"),UWWUserSettings::Shown(Line1.RoomOf));
	switch (Stage)
	{
	case EStage::In: return WWF(TEXT("{0} is here"),Friend);
	case EStage::Loading: return Guest()?WWT(TEXT("Loading the friend's world")):WWF(TEXT("{0} is loading the world"),Friend)+Far;
	case EStage::Asking:
		if (Guest()) return !bAdmitted?WWT(TEXT("Waiting for an answer")):TheyLoad>=0?WWF(TEXT("{0} is opening the game"),Friend)+Far:WWF(TEXT("You are in {0}'s lobby. They start the game"),Friend);
		return !bAdmitted?WWF(TEXT("{0} wants to join"),Friend):bStarting?WWT(TEXT("The game is being opened")):WWF(TEXT("{0} is in the lobby. You start the game"),Friend);
	case EStage::Calling: if (Guest()) return WWT(TEXT("Connecting"));break;
	default: break;
	}
	return !Told.IsEmpty()?Told:Open()?WWT(TEXT("Waiting for a friend")):FString(TEXT("-"));
}
void FGXCoop::Switch()
{
	if (Role!=ERole::Alone) {Leave();return;}
	auto* G=Here.Get();
	Told.Reset();
	if (!G||(!G->bPlaced&&!G->Title)) {Told=WWT(TEXT("Open a world first"));return;}
	Wire=FWWWire::Listen();
	if (!Wire) WWNote(TEXT("co-op: port %d is taken, friends come by the switchboard alone"),FWWWire::Port);
	Role=ERole::Host;Go(EStage::Idle);Watch();
	FWWLine::Get().Open(true);
	if (!G->Title) {G->Feedback(GX("Dünyan dostlara açıqdır. Windows icazə istəsə, icazə ver","Your world is open to friends. If Windows asks, allow it","Dünyan arkadaşlara açık. Windows izin isterse izin ver"));G->ToastTime=8;}
}
void FGXCoop::Call(const FString& Where)
{
	const FString To=Where;
	Leave();
	Called=To;bEntered=false;
	Wire=FWWWire::Call(To);
	bFar=!Wire;
	if (Wire) Wire->Most=1<<28;
	else if (To.Contains(TEXT("."))) {Told=WWT(TEXT("Nobody has that name"));return;}
	else FWWLine::Get().Join(To);
	Role=ERole::Guest;Go(EStage::Calling);Watch();
}
void FGXCoop::Tell(EWord Word,TFunctionRef<void(FArchive&)> Fill)
{
	if (!Wire) return;
	TArray<uint8> Out;
	FMemoryWriter Ar(Out);
	uint8 First=uint8(Word);
	Ar<<First;Fill(Ar);
	if (Out.Num()>1200) // long ones are packed: the word with its top bit set, how long it was, and the rest
	{
		int32 Full=Out.Num()-1;auto Size=FCompression::CompressMemoryBound(NAME_Zlib,Full);
		TArray<uint8> Small;Small.SetNumUninitialized(int32(Size)+5);
		Small[0]=First|128;FMemory::Memcpy(&Small[1],&Full,4);
		if (FCompression::CompressMemory(NAME_Zlib,&Small[5],Size,Out.GetData()+1,Full)) {Small.SetNum(int32(Size)+5);Out=MoveTemp(Small);}
	}
	Sent+=Out.Num();
	Wire->Send(Out);
}
void FGXCoop::Refuse(int32 Why)
{
	WWNote(TEXT("co-op: refused, reason %d (1 another version, 2 the host said no, 3 not now)"),Why);
	Tell(EWord::No,[&](FArchive& Ar){FString Ours=WW_VERSION;Ar<<Why<<Ours;});
	Shut=FPlatformTime::Seconds()+1.5;
	Go(EStage::Idle);
}
void FGXCoop::Answer(bool bYes)
{
	if (!Open()||Stage!=EStage::Asking) return;
	if (!bYes) {Told.Reset();Refuse(2);}
	else if (!bAdmitted) Admit();
	else Begin();
}
void FGXCoop::Admit()
{
	bAdmitted=true;Go(EStage::Asking);Told.Reset();
	SayRoom();
	if (auto* G=Here.Get();G&&!G->Title) {Begin();G->Feedback(WWF(TEXT("{0} is loading the world"),Friend));G->ToastTime=8;G->C->Sound(G->C->UiSelect,1.f);} // into a world that is there one comes at once; on the title they wait in the lobby (FGXParty)
}
void FGXCoop::Begin()
{
	if (!Open()||!InRoom()||bStarting) return;
	bStarting=true;
	WWNote(TEXT("co-op: the host starts the game"));
	SayRoom();
}
void FGXCoop::SayRoom()
{
	const auto* G=Here.Get();
	RoomAt=FPlatformTime::Seconds();
	Tell(EWord::Room,[&](FArchive& Ar)
	{
		FString Name=UWWUserSettings::Get()->Nick();
		int32 Coat=UWWUserSettings::Get()->Jacket;
		float Share=bStarting||Stage==EStage::Loading?(G&&!G->Title?FMath::Clamp(G->LoadShown,0.f,1.f):0.f):-1.f;
		Ar<<Name<<Coat<<Share;
	});
}
void FGXCoop::Hand(UGenesisSession& Ours)
{
	auto* G=&Ours;
	// Before a world is shared for the first time one copy of its save is put aside.
	if (G->S->Guests.IsEmpty()&&!G->NoSave)
	{
		G->Save(true);
		const FString Saves=FPaths::ProjectSavedDir()/TEXT("SaveGames")/UGenesisSession::SlotFile(G->Slot,G->SlotNo);
		const bool bKept=IFileManager::Get().Copy(*(Saves+TEXT("_alone.sav")),*(Saves+TEXT(".sav")))==COPY_OK;
		WWNote(TEXT("co-op: a copy of the save from before is %s"),bKept?TEXT("put aside"):TEXT("NOT there"));
	}
	Wire->Most=1<<26;
	Mine=Heard=UnitAt=LinkAt=0;Buried.Reset();bMyNight=bTheirNight=false;
	Tell(EWord::World,[&](FArchive& Ar)
	{
		const auto* Old=G->S->Guests.FindByPredicate([&](const FGXPerson& P){return P.Key==Key;});
		bFirst=!Old;Away.Reset();
		if (Old&&Old->Era>=0) Away={G->S->Era-Old->Era,G->S->Milestones.Num()-Old->Goals,G->S->Found.Num()-Old->Places};
		TArray<uint8> Blob=G->WorldFor(Key,Friend);
		WWNote(TEXT("co-op: the world is handed over, %d KB, %d units"),Blob.Num()/1024,G->S->Units.Num());
		FString Name=UWWUserSettings::Get()->Nick();
		int32 Coat=UWWUserSettings::Get()->Jacket;
		Ar<<Name<<Blob<<bFirst<<Away<<Coat;
	});
	Shadow.Take(*G->S);
	UGameplayStatics::SetGamePaused(G->C,false); // from here on the world does not stop for a menu
	Told.Reset();Go(EStage::Loading);
}
void FGXCoop::Leave(const FString& Why)
{
	auto* G=Here.Get();
	const bool bAway=Guest()&&G&&G->bGuest;
	if (Wire&&Wire->Linked())
	{
		if (Guest()&&Stage==EStage::In) Me();
		Tell(EWord::Bye,[](FArchive&){});
		Wire->Pump();
	}
	Hang();
	if (Guest()&&Why.IsEmpty()) Keep(false);
	FGXParty::Get().Over();
	FWWLine::Get().Quit();bEntered=false;
	if (Open()) FWWLine::Get().Open(false);
	Door.Reset();Wire.Reset();
	Role=ERole::Alone;Go(EStage::Idle);
	World.Empty();Touched.Reset();Buried.Reset();
	Told=Why;Shut=0;bFar=false;
	if (bAway) UWWUserSettings::Calm([Who=TWeakObjectPtr<AWWCharacter>(G->C)] {if (Who.IsValid()) UGameplayStatics::OpenLevel(Who.Get(),FName(GXTitleMap),true,GXMode1);}); // made-up frames end before the map does
}
void FGXCoop::Closing(const UGenesisSession* G)
{
	if (G&&G->Lobby) G->Lobby->EdgeShut(); // a name half typed: the next map wants the keys
	if (Here.Get()!=G) return;
	if (Open()&&G->Title) {Here.Reset();return;} // the room was made on the title screen, and goes along into the world
	if (Open()||(Guest()&&Stage==EStage::In))
	{
		if (Guest()) Me();
		Here.Reset(); // the next map is on its way already
		Leave();
	}
	Here.Reset();
}
void FGXCoop::Me()
{
	auto* G=Here.Get();
	if (!Guest()||Stage!=EStage::In||!G||!G->S||!IsValid(G->C->Inventory)) return;
	bMeStale=false;MeIn=10;
	G->S->Bag=G->C->Inventory->GetStacks();
	G->S->Location=G->S->Down?G->SafePlace():G->C->bSwim&&!G->C->Stood.IsZero()?G->C->Stood:G->C->GetActorLocation();
	G->S->View=G->C->GetControlRotation();
	FGXPerson P=G->S->Person();
	Tell(EWord::Me,[&](FArchive& Ar){Ar<<P;});
}
bool FGXCoop::Night()
{
	if (!Two()) return true;
	bMyNight=true;
	Tell(EWord::Night,[](FArchive&){});
	const bool bNow=bTheirNight&&!Guest();
	if (bNow) bMyNight=bTheirNight=false;
	return bNow;
}
void FGXCoop::Blow(FVector Tree,FVector At,FVector From)
{
	if (Stage>=EStage::Loading) Tell(EWord::Blow,[&](FArchive& Ar){Ar<<Tree<<At<<From;});
}
void FGXCoop::Gather()
{
	auto* G=Here.Get();
	if (Stage<EStage::Loading||!G||!G->S||(Guest()&&Stage!=EStage::In)) return;
	FGXNews N=FGXNews::Between(Shadow,*G->S);
	if (N.Empty()) return;
	N.Number=++Mine;
	if (Guest())
	{
		for (const auto& U:N.Units) Touched.Add(U.Id,Mine);
		for (const auto& R:N.Rigs) Touched.Add(-1-R.I,Mine);
		bMeStale=true;
	}
	Tell(EWord::News,[&](FArchive& Ar){N.Talk(Ar);});
	Shadow.Take(*G->S);
}
void FGXCoop::Settle()
{
	auto* G=Here.Get();
	if (Stage>=EStage::Loading&&G&&G->S&&(Open()||Stage==EStage::In))
	{
		const auto Tale=Shadow.Tale; // the machines have no hand in it, and a boat that drifts slowly is still to be told of
		Shadow.Take(*G->S);Shadow.Tale=Tale;
	}
}
void FGXCoop::Truth(UGenesisSession& G,bool bSums)
{
	FGXTruth T;
	const auto& S=*G.S;
	T.Heard=Heard;T.Time=S.Time;T.Air=S.Air;T.bSums=bSums;
	for (int32 I=FMath::Min(40,S.Units.Num());I>0;I--) T.Units.Add(S.Units[UnitAt=(UnitAt+1)%S.Units.Num()]);
	for (int32 I=FMath::Min(40,S.Links.Num());I>0;I--) {T.Links.Add(S.Links[LinkAt=(LinkAt+1)%S.Links.Num()]);T.Links.Last().Lie(FGXLay());} // how it is led is known
	if (bSums)
	{
		T.Auto=S.Auto;T.Era=S.Era;T.EraAt=S.EraAt;T.OrderDone=S.OrderDone;T.OrderFrom=S.OrderFrom;T.Trucks=S.Trucks;
		for (auto& R:T.Trucks) R.Way.Reset();
	}
	Tell(EWord::Truth,[&](FArchive& Ar){T.Talk(Ar);});
}
void FGXCoop::HearDoor(EWord Word,FArchive& Ar,UGenesisSession* G) // who comes, who goes, and the world that is handed over
{
	switch (Word)
	{
	case EWord::Hello:
	{
		if (!Open()||Stage!=EStage::Calling) return;
		int32 Magic=0,Spoken=0;FString Theirs,Who,Name;
		Ar<<Magic<<Spoken;
		if (Ar.IsError()||Magic!=GXMagic) {Hang();return;}
		if (Spoken!=GXSpeech) {Refuse(1);return;}
		Ar<<Theirs<<Who<<Name<<Jacket;
		if (Ar.IsError()||Who.IsEmpty()) {Hang();return;}
		Key=Who.Left(64);Named(Name);
		if (Theirs!=WW_VERSION) {Refuse(1);Told=WWF(TEXT("{0} has another version of the game"),Friend);return;}
		if (!G||(!G->Title&&(!G->bPlaced||!G->Alive()))) {Refuse(3);return;}
		Go(EStage::Asking);
		G->C->Sound(G->C->UiSelect,1.f);
		if (const bool bDev=FParse::Param(FCommandLine::Get(),TEXT("gxcoopopen"));bDev||(bFar&&FWWLine::Get().bFriend)||FGXParty::Get().Knows(Key)||FParse::Param(FCommandLine::Get(),TEXT("gxcooproom"))) // a friend from the list does not knock; dev: nobody sits at the door
		{
			Admit();
			if (bDev) Begin();
		}
		return;
	}
	case EWord::No:
	{
		int32 Why=0;FString Theirs;
		Ar<<Why<<Theirs;
		if (Guest()) Leave(Why==1?WWF(TEXT("Your friend's game is {0}, yours is {1}"),Theirs,FString(WW_VERSION)):Why==2?WWT(TEXT("The friend said no")):WWT(TEXT("The friend cannot let anyone in just now")));
		return;
	}
	case EWord::Room:
	{
		FString Name;int32 Coat=0;float Share=-1;
		Ar<<Name<<Coat<<Share;
		if (Ar.IsError()||!FMath::IsFinite(Share)) return;
		TheyLoad=FMath::Min(Share,1.f);
		if (!Guest()||Stage!=EStage::Asking||bAdmitted) return;
		bAdmitted=true;Named(Name);Jacket=Coat;
		Go(EStage::Asking);Keep(true); // his lobby comes up by itself (FGXParty)
		return;
	}
	case EWord::World:
		if (!Guest()||Stage!=EStage::Asking||!G) return;
		Ar<<Friend<<World<<bFirst<<Away<<Jacket;
		if (Ar.IsError()||World.IsEmpty()) {Leave(WWT(TEXT("The line broke")));return;}
		Named(FString(Friend));
		Mine=Heard=0;Touched.Reset();bMyNight=bTheirNight=false;
		Go(EStage::Loading);
		UWWUserSettings::Calm([this,Who=TWeakObjectPtr<AWWCharacter>(G->C)]
		{
			if (Who.IsValid()&&Guest()&&Stage==EStage::Loading) UGameplayStatics::OpenLevel(Who.Get(),FName(TEXT("/Game/Maps/Island")),true,FString(GXMode1)+TEXT("?gxplay?gxguest"));
		});
		return;
	case EWord::Ready:
		if (!Open()||Stage!=EStage::Loading) return;
		Go(EStage::In);TheyAt=0;SumsIn=TruthIn=0;
		Stop(bBreak); // the host may have opened the menu while the friend was loading: from here on it does not hold the world
		if (G)
		{
			G->Feedback(bFirst?FString::Format(*GX("Gecə rifdə bir qayıq parçalandı. {0} sağdır.","A boat broke up on the reef in the night. {0} is alive.","Gece kayalıklarda bir tekne parçalandı. {0} hayatta."),FStringFormatOrderedArguments{FStringFormatArg(Friend)}):WWF(TEXT("{0} is here"),Friend));
			G->ToastTime=8;G->C->Sound(G->C->UiSelect,1.f);
			G->Self("friend.in"); // Əli is the host: the guest is somebody else
		}
		return;
	case EWord::Bye:
		if (Guest()) Keep(false);
		if (Guest()) Leave(WWT(TEXT("The world was closed. Everything is kept on your friend's PC")));
		else Hang();
		return;
	default:return;
	}
}
void FGXCoop::HearWorld(EWord Word,FArchive& Ar,UGenesisSession* G) // what has changed in the world
{
	const bool bIn=Stage==EStage::In&&G&&G->S;
	switch (Word)
	{
	case EWord::News:
	{
		if (!bIn) return;
		FGXNews N;N.Talk(Ar);
		if (Ar.IsError()) return;
		Gather();
		TArray<FWWStack> Owe;
		G->Learn(N,Owe);
		Heard=N.Number;
		Settle();
		if (!Owe.IsEmpty()) Tell(EWord::Owe,[&](FArchive& To){To<<Owe;});
		return;
	}
	case EWord::Truth:
	{
		if (!bIn||!Guest()) return;
		FGXTruth T;T.Talk(Ar);
		if (Ar.IsError()) return;
		Gather();
		if (T.Time-G->S->Time>3600&&bMyNight) {bMyNight=bTheirNight=false;G->Feedback(WWT(TEXT("Good morning")));}
		G->Right(T);
		Settle();
		return;
	}
	case EWord::Me:
	{
		if (!Open()||!G||!G->S||Stage<EStage::Loading) return;
		FGXPerson P;Ar<<P;
		if (Ar.IsError()) return;
		P.Key=Key;P.Name=FriendId;
		if (auto* Old=G->S->Guests.FindByPredicate([&](const FGXPerson& X){return X.Key==Key;})) {P.Seen=Old->Seen;P.Together=Old->Together;*Old=MoveTemp(P);} // these two the host reckons
		else G->S->Guests.Add(MoveTemp(P));
		return;
	}
	case EWord::Owe:
	{
		if (!bIn||!Guest()) return;
		TArray<FWWStack> Owe;GXList(Ar,Owe,8);
		if (!Ar.IsError()) for (const auto& T:Owe) if (T.Count<0) G->Stow(T.Item,-T.Count);else G->C->Inventory->Add(T.Item,-FMath::Min(T.Count,G->C->Inventory->CountOf(T.Item)));
		return;
	}
	case EWord::Night:
		if (!bIn) return;
		bTheirNight=true;
		if (!bMyNight) G->Feedback(WWF(TEXT("{0} has lain down. Lie down too, and the night will pass"),Friend));
		else if (Open()) {bMyNight=bTheirNight=false;G->SkipNight();G->Feedback(WWT(TEXT("Good morning")));}
		return;
	case EWord::Pick:
	{
		FName What;int32 Way=0;Ar<<What<<Way;
		if (!bIn||Ar.IsError()||Way<0||Way>1) return;
		if (MyPick==What&&MyWay==Way) {MyPick=TheirPick=NAME_None;bAgreed=true;G->Picked(What,Way);bAgreed=false;return;}
		TheirPick=What;TheirWay=Way;
		G->Feedback(G->PickSays(What,Way));G->ToastTime=12;
		G->C->Sound(G->C->UiSelect,1.f);
		return;
	}
	case EWord::Kill: // the guest asks, the host answers with the same word
	{
		int32 Tag=0,Meat=0,Hide=0;Ar<<Tag<<Meat<<Hide;
		if (!bIn||Ar.IsError()||Meat<0||Meat>40||Hide<0||Hide>40) return;
		if (Guest()) {G->Carve(Meat,Hide);return;}
		bool bOld=false;Paid.Add(Tag,&bOld);
		if (!bOld) Tell(EWord::Kill,[&](FArchive& Back){Back<<Tag<<Meat<<Hide;});
		return;
	}
	case EWord::Raise:
		if (bIn) G->Raised();
		return;
	case EWord::Beasts:
	{
		int32 N=0;Ar<<N;
		if (!bIn||Ar.IsError()||N<0||N>64) return;
		TSet<int32> Told1;
		for (int32 I=0;I<N&&!Ar.IsError();I++) {int32 Tag=0;Ar<<Tag;Told1.Add(Tag);AWWAnimal::Hear(*G,Ar,Tag);}
		for (const auto& B:G->Beasts) if (B.IsValid()&&B->bEcho&&!B->bDead&&!Told1.Contains(B->Tag)) B->Destroy(); // out of sight, or gone
		return;
	}
	case EWord::Lead:
	{
		int32 Tag=0;bool bYours=false;Ar<<Tag<<bYours;
		if (bIn&&!Ar.IsError()) for (const auto& B:G->Beasts) if (B.IsValid()&&B->Tag==Tag) B->Lead(bYours);
		return;
	}
	case EWord::Blow:
	{
		FVector Tree,At,From;
		Ar<<Tree<<At<<From;
		if (bIn&&!Ar.IsError()&&GXFit(Tree)&&GXFit(At)&&GXFit(From)) G->Replay(Tree,At,From);
		return;
	}
	default:return;
	}
}
void FGXCoop::HearFriend(EWord Word,FArchive& Ar,UGenesisSession* G) // where the friend is, and what they say and show
{
	const bool bIn=Stage==EStage::In&&G&&G->S;
	switch (Word)
	{
	case EWord::Stand:
	{
		FGXStand Now;Now.Talk(Ar);
		if (!bIn||Ar.IsError()) return;
		They=Now;TheyAt=FPlatformTime::Seconds();
		return;
	}
	case EWord::Voice:
	{
		if (!bIn||UWWUserSettings::Get()->TalkMode==2) return;
		TArray<uint8> Piece;GXList(Ar,Piece,1);
		if (Ar.IsError()) return;
		const FVector Way=They.At+FVector(0,0,160)-G->C->Camera->GetComponentLocation();
		const float Off=float(Way.Size()/100),Far=FMath::SmoothStep(24.f,36.f,Off); // metres
		G->MateVoice=FWWTalk::Get().Hear(G->C,G->MateVoice,Piece,UWWUserSettings::Get()->FriendVolume*FMath::GetMappedRangeValueClamped(FVector2f(2,36),FVector2f(1,.35f),Off),
			float(Way.GetSafeNormal()|G->C->Camera->GetRightVector())*FMath::Min(1.f,Off/2),Far);
		return;
	}
	case EWord::Line:
	{
		FString Text;Ar<<Text;
		if (!bIn||Ar.IsError()) return;
		G->Feedback(Friend+TEXT(": ")+Text.Left(160).Replace(TEXT("\n"),TEXT(" ")));G->ToastTime=9;
		G->C->Sound(G->C->UiSelect,.7f);
		return;
	}
	case EWord::Point:
	{
		FVector At;Ar<<At;
		if (!bIn||Ar.IsError()||!GXFit(At)) return;
		Marked[1]=At;MarkedAt[1]=FPlatformTime::Seconds();
		G->C->Sound(G->C->UiMove,.9f);
		return;
	}
	case EWord::Break:
	{
		bool bOn=false;Ar<<bOn;
		if (!bIn||Ar.IsError()) return;
		BreakBy=Friend;Stop(bOn);
		return;
	}
	case EWord::Party:
	{
		if (!InRoom()&&!Two()) return;
		TArray<uint8> Piece;GXList(Ar,Piece,1);
		if (!Ar.IsError()) FGXParty::Get().Hear(Open()?1:0,Piece.GetData(),Piece.Num());
		return;
	}
	default:return;
	}
}
void FGXCoop::Hear(TArray<uint8>& Message)
{
	if (Message.IsEmpty()) return;
	const uint8 First=Message[0]&127;
	if (Message[0]&128)
	{
		int32 Full=0;
		if (Message.Num()<6) return;
		FMemory::Memcpy(&Full,&Message[1],4);
		if (Full<0||Full>(Open()?1<<26:1<<29)||(Open()&&Stage<EStage::Loading)) return; // a stranger does not get to unpack anything here
		TArray<uint8> Out;Out.SetNumUninitialized(Full+1);
		if (!FCompression::UncompressMemory(NAME_Zlib,Out.GetData()+1,Full,&Message[5],Message.Num()-5)) return;
		Message=MoveTemp(Out);
	}
	Got+=Message.Num();
	FGXReader Ar(Message);
	Ar.Seek(1);
	auto* G=Here.Get();
	const EWord Word=EWord(First);
	HearDoor(Word,Ar,G);HearWorld(Word,Ar,G);HearFriend(Word,Ar,G); // each knows its own words
}
void FGXCoop::Talk()
{
	auto* G=Here.Get();
	auto& Ear=FWWTalk::Get();
	auto* Set=UWWUserSettings::Get();
	if (Ear.bTest&&(!G||!(G->C->bMenu||G->bLobby))) Ear.bTest=false;
	if (Ear.bTest) {Ear.Listen(true,2*Set->TalkVolume,[&](TArray<uint8>& Piece){G->MateVoice=Ear.Hear(G->C,G->MateVoice,Piece,1,0,0);});return;}
	const bool bParty=FGXParty::Get().Talks(); // in the lobby and at its table
	const auto* PC=G&&(Two()||bParty)&&Set->TalkMode<2?Cast<APlayerController>(G->C->GetController()):nullptr;
	const bool bKey=PC&&!G->C->bReporting&&PC->IsInputKeyDown(WWKey("Talk"));
	if (bKey&&!Set->bTalkTold)
	{
		Set->bTalkTold=true;Set->SaveSettings();
		G->Feedback(WWT(TEXT("The microphone is open only while you hold the key. Nothing is recorded or kept")));G->ToastTime=8;
	}
	Ear.Listen(PC&&(bKey||Set->TalkMode==1),2*Set->TalkVolume,[&](TArray<uint8>& Piece)
	{
		if (Set->TalkMode!=0&&!Ear.Speaks()) return;
		if (bParty) FGXParty::Get().Say(Piece);
		else Tell(EWord::Voice,[&](FArchive& Ar){Ar<<Piece;});
	});
}
void FGXCoop::Claim(AWWAnimal& A)
{
	A.Lead(true);
	int32 Tag=A.Tag;bool bYours=false;
	Tell(EWord::Lead,[&](FArchive& Ar){Ar<<Tag<<bYours;});
}
bool FGXCoop::Kill(AWWAnimal& A,int32 Meat,int32 Hide)
{
	if (!Two()||!A.Tag) return true;
	if (!Guest()) {bool bOld=false;Paid.Add(A.Tag,&bOld);return !bOld;}
	int32 Tag=A.Tag;
	Tell(EWord::Kill,[&](FArchive& Ar){Ar<<Tag<<Meat<<Hide;});
	return false;
}
void FGXCoop::Herd(UGenesisSession& G,float Dt)
{
	const FVector Us=G.C->GetActorLocation();
	const double Reach=16000; // farther from the friend than this, a beast is none of theirs
	if ((GiveIn-=Dt)<=0) // whoever is clearly nearer leads it, so that it shies from them and comes for them without waiting for the line
	{
		GiveIn=1;
		for (const auto& B:G.Beasts)
			if (B.IsValid()&&B->Tag&&!B->bEcho&&!B->bTame&&B->Calm()&&FPlatformTime::Seconds()-B->Since>4&&FVector::Dist2D(B->GetActorLocation(),They.At)*1.6+300<FVector::Dist2D(B->GetActorLocation(),Us))
			{
				B->Lead(false);
				int32 Tag=B->Tag;bool bYours=true;
				Tell(EWord::Lead,[&](FArchive& Ar){Ar<<Tag<<bYours;});
			}
	}
	if ((HerdIn-=Dt)>0) return;
	HerdIn=.1f;
	TArray<AWWAnimal*> Ours;
	for (const auto& B:G.Beasts) if (B.IsValid()&&!B->bEcho&&!B->bTame&&B->Fresh()&&Ours.Num()<64&&FVector::Dist2D(B->GetActorLocation(),They.At)<Reach) Ours.Add(B.Get());
	Tell(EWord::Beasts,[&](FArchive& Ar)
	{
		int32 N=Ours.Num();Ar<<N;
		for (auto* A:Ours) {if (!A->Tag) A->Tag=++Tags*2+(Guest()?1:0);Ar<<A->Tag;A->Talk(Ar);}
	});
}
bool FGXCoop::Agree(FName What,int32 Way)
{
	if (bAgreed||!Two()) return true;
	Tell(EWord::Pick,[&](FArchive& Ar){Ar<<What<<Way;});
	if (TheirPick==What&&TheirWay==Way) {MyPick=TheirPick=NAME_None;return true;}
	const bool bAgain=MyPick==What&&MyWay==Way;
	MyPick=What;MyWay=Way;
	if (auto* G=Here.Get();G&&!bAgain)
	{
		G->Feedback(TheirPick==What?WWF(TEXT("{0} has picked the other one. It is settled when both pick the same"),Friend):WWF(TEXT("Picked. It is settled when {0} picks the same"),Friend));
		G->ToastTime=8;
	}
	return false;
}
void FGXCoop::Point(FVector At)
{
	if (!Two()) return;
	Marked[0]=At;MarkedAt[0]=FPlatformTime::Seconds();
	Tell(EWord::Point,[&](FArchive& Ar){Ar<<At;});
}
void FGXCoop::Raise() {Tell(EWord::Raise,[](FArchive&){});}
void FGXCoop::Stop(bool bOn)
{
	bBreak=bOn;
	if (auto* G=Here.Get()) UGameplayStatics::SetGamePaused(G->C,bOn||G->bFilm||(G->C->bMenu&&!Two())); // a film holds the world by itself (FilmHush)
}
void FGXCoop::Break(bool bOn)
{
	if (!Two()) return;
	BreakBy=UWWUserSettings::Shown(UWWUserSettings::Get()->Nick());
	Stop(bOn);
	Tell(EWord::Break,[&](FArchive& Ar){Ar<<bOn;});
}
void FGXCoop::Write()
{
	if (auto* G=Here.Get();G&&Two()) G->C->OpenBox(WWF(TEXT("A line to {0}, then Enter"),Friend),FString(),[](const FString& Text)
	{
		FString Line=Text.TrimStartAndEnd().Left(160);
		if (Get().Two()&&!Line.IsEmpty()) Get().Tell(EWord::Line,[&](FArchive& Ar){Ar<<Line;});
	});
}
void FGXCoop::Go(EStage To)
{
	if (Stage==EStage::In&&To!=EStage::In&&Here.IsValid()) // the friend is gone: what their PC led goes on under this one, in the same stride
	{
		for (const auto& B:Here->Beasts) if (B.IsValid()) {B->Tag=0;if (B->bEcho) B->Lead(true);}
		Paid.Reset();
	}
	const bool bWent=Stage==EStage::In&&To!=EStage::In&&(bBreak||(Here.IsValid()&&!Here->bGuest)); // the host is alone again: a menu that is up holds the world as before
	static const TCHAR* const Steps[]={TEXT("nobody"),TEXT("calling"),TEXT("asking"),TEXT("loading"),TEXT("together")};
	if (Role!=ERole::Alone||Stage!=EStage::Idle)
		WWNote(TEXT("co-op, %s: %s -> %s%s after %.1f s, over %s; %lld KB out, %lld KB in"),Guest()?TEXT("guest"):Open()?TEXT("host"):TEXT("over"),Steps[int32(Stage)],Steps[int32(To)],To==EStage::Asking&&bAdmitted?TEXT(" (in the room)"):TEXT(""),
			FPlatformTime::Seconds()-Since,bFar?TEXT("the switchboard"):TEXT("the network"),Sent/1024,Got/1024);
	if (To!=EStage::Asking) {bAdmitted=bStarting=false;TheyLoad=-1;}
	if (To<=EStage::Calling) Sent=Got=0;
	Stage=To;Since=FPlatformTime::Seconds();
	if (bWent) Stop(false);
	if (To!=EStage::In) MyPick=TheirPick=NAME_None;
}
void FGXCoop::Hang()
{
	if (!Wire) return;
	if (!bFar) {if (Open()) Wire->Drop();else {Wire->Close();Wire.Reset();}return;}
	Wire->Close();
	Wire=MoveTemp(Door);Door.Reset();bFar=false;
}
bool FGXCoop::Tick(float Dt)
{
	auto Age=[&]{return FPlatformTime::Seconds()-Since;};
	auto Hush=[&]{return FMath::Min(Wire->Silence(),Age());}; // what was silent while a world was being loaded is no broken line: it counts from the step that began now
	const double Clock1=FPlatformTime::Seconds();
	if (Clock1-TickAt>3) Grace=Clock1+15;
	TickAt=Clock1;
	const bool bWaited=Clock1>Grace; // long enough for a silence to mean something
	auto& Far=FWWLine::Get();
	if (!Far.Note.IsEmpty()&&Here.IsValid()) {Here->Feedback(Far.Note+TEXT(". ")+(Here->Title?GX("Dostlar","Friends","Arkadaşlar"):GX("ESC, Dostlar","ESC, Friends","ESC, Arkadaşlar")));Here->Lobby->Tell(Far.Note);Here->ToastTime=8;Far.Note.Reset();}
	if (!Far.Up()&&Far.Quiet()>60&&(Open()||UWWUserSettings::Get()->Nickname.Len()>2)) Far.Want(); // who has a name is on the line: friends see it
	if (Guest()&&bFar&&!Wire) // the switchboard is asked for that world
	{
		if (Far.Wire) {Wire=Far.Wire;Wire->Most=1<<28;bEntered=false;}
		else if (!Far.RoomOf.IsEmpty()) {if (!bEntered) {bEntered=true;Keep(true);}} // the third or fourth in a lobby: FGXParty speaks there
		else if (bEntered) {if (Far.Up()) Keep(false);Leave(WWT(TEXT("The lobby was closed")));}
		else if (!Far.Said.IsEmpty()) {Leave(Far.Said);Far.Said.Reset();}
		else if (Age()>15) Leave(WWT(TEXT("Our server does not answer. Friends in the same house are found without it")));
	}
	if (Open()&&!bFar&&Far.Wire)
	{
		if (Shut>0) {Shut=0;Hang();} // the one who was refused goes now, or the hanging up would hit the friend
		if (Stage==EStage::Calling) {WWNote(TEXT("co-op: somebody at the door says nothing, the friend goes first"));Hang();Go(EStage::Idle);}
		if (Stage!=EStage::Idle) {const auto Late=MoveTemp(Far.Wire);Far.Wire.Reset();Late->Close();} // somebody has come in by the address already
		else {Door=MoveTemp(Wire);Wire=Far.Wire;bFar=true;}
	}
	FGXParty::Get().Tick(Dt);
	Together(Dt);
	Talk();
	FWWNear::Get().Answer(Open()&&Stage==EStage::Idle,UWWUserSettings::Get()->Nick());
	if (!Wire) return true;
	Wire->Pump();
	auto* G=Here.Get();
	const bool bUp=G&&G->bReady&&G->bPlaced&&!G->bGetsReady&&!G->Title;
	if (Wire->Linked()&&(InRoom()||(Guest()&&Stage==EStage::Loading))&&Clock1-RoomAt>2) SayRoom();
	if (Stage==EStage::In&&Clock1-NoteAt>120) {NoteAt=Clock1;WWNote(TEXT("co-op goes on: %lld KB out, %lld KB in, the friend was heard %.1f s ago"),Sent/1024,Got/1024,Wire->Silence());}
	if (Guest())
	{
		if (Wire->State()==FWWWire::EState::Lost||(Stage==EStage::In&&bWaited&&Hush()>20)||(InRoom()&&bWaited&&Hush()>420)) // in the room the host may be loading, and says nothing meanwhile
		{
			Leave(Stage==EStage::Calling?WWT(TEXT("Your friend does not answer")):WWT(TEXT("The line broke. Everything is kept on your friend's PC")));
			return true;
		}
		if (Stage==EStage::Calling&&Wire->Linked())
		{
			Tell(EWord::Hello,[](FArchive& Ar)
			{
				int32 Magic=GXMagic,Speech=GXSpeech;
				FString Ours=WW_VERSION,Who=UWWUserSettings::Get()->PersonId(),Name=UWWUserSettings::Get()->Nick();
				int32 Coat=UWWUserSettings::Get()->Jacket;
				Ar<<Magic<<Speech<<Ours<<Who<<Name<<Coat;
			});
			Go(EStage::Asking);
		}
		if (Stage==EStage::Loading)
		{
			if (!bUp||!G->bGuest) return true; // what comes in waits until the world stands
			World.Empty();
			Go(EStage::In);TheyAt=0;Settle();Keep(true);
			if (Away.Num()==3&&(Away[0]>0||Away[1]>0||Away[2]>0))
			{
				FString Text=GX("Sən yox ikən:","While you were away:","Sen yokken:");
				if (Away[0]>0) Text+=GX("   yeni dövr","   a new era","   yeni çağ");
				if (Away[1]>0) Text+=FString::Printf(TEXT("   %s %d"),*GX("yeni nailiyyət","goals reached","yeni başarı"),Away[1]);
				if (Away[2]>0) Text+=FString::Printf(TEXT("   %s %d"),*GX("tapılan yer","places found","bulunan yer"),Away[2]);
				G->Feedback(Text);G->ToastTime=12;
			}
			if (bFirst) {G->Feedback(GX("Üç paraşüt, dörd dost. Sənə dedilər ki, radionun yanında qal. Sən qayığa mindin.","Three parachutes, four friends. They told you to stay by the radio. You took a boat.","Üç paraşüt, dört dost. Sana telsizin başında kal dediler. Sen tekneye bindin."));G->ToastTime=9;}
			Tell(EWord::Ready,[](FArchive&){});
		}
	}
	else
	{
		if (Shut>0) {if (FPlatformTime::Seconds()>Shut) {Shut=0;Hang();}return true;}
		if (!Wire->Linked()&&(bFar||Stage!=EStage::Idle))
		{
			if (Stage>=EStage::Loading||InRoom())
			{
				Told=WWF(TEXT("{0} has left"),Friend);
				if (G) {G->Feedback(Told);G->Self("friend.out");}
			}
			bMyNight=bTheirNight=false;
			Go(EStage::Idle);
			if (bFar) Hang();
			return true;
		}
		if (Stage==EStage::Idle&&Wire->Linked()) {Wire->Most=4096;Go(EStage::Calling);}
		if ((Stage==EStage::Calling&&Age()>8)||(Stage==EStage::Loading&&bWaited&&(Wire->Silence()>300||Age()>1500))||(InRoom()&&bWaited&&Hush()>90)||(Stage==EStage::In&&bWaited&&Hush()>20)) {Hang();return true;} // a slow PC loads for minutes, and says how far it is; one in the lobby may be opening a world of their own meanwhile, and says nothing then
		if (Asks()&&AsksFor()<=0) Answer(false);
		if (InRoom()&&!bStarting&&bUp) Begin(); // the world has been opened some other way than from the lobby
		if (InRoom()&&bStarting&&bUp&&G->Intro<=0&&!G->bFilm&&G->Alive()) Hand(*G);
	}
	TArray<uint8> Message;
	while (Wire&&Wire->Take(Message)) Hear(Message);
	if (!Wire||Stage!=EStage::In||!bUp) return true;
	G=Here.Get();
	if (!G) return true;
	if ((StandIn-=Dt)<=0)
	{
		StandIn=.05f;
		FGXStand Now=G->Standing();
		Tell(EWord::Stand,[&](FArchive& Ar){Now.Talk(Ar);});
	}
	if (TheyAt>0) Herd(*G,Dt);
	if (Guest()&&bFirst&&FPlatformTime::Seconds()-Since>9.5)
	{
		bFirst=false;
		G->Feedback(FString::Format(*GX("Rif qayığı parçaladı, su səni sahilə çıxardı, {0} tapdı.","The reef broke it, the tide brought you in, and {0} found you.","Kayalıklar tekneyi parçaladı, dalga seni kıyıya çıkardı, {0} buldu."),FStringFormatOrderedArguments{FStringFormatArg(Friend)}));G->ToastTime=9;
	}
	if (Open()&&(TruthIn-=Dt)<=0)
	{
		TruthIn=.2f;
		const bool bSums=(SumsIn-=.2f)<=0;
		if (bSums) SumsIn=1;
		Truth(*G,bSums);
	}
	if (Guest()&&Clock1-KeptAt>300) Keep(true); // when it was, for the page that offers to go back
	if (Guest()&&((MeIn-=Dt)<=0||(bMeStale&&MeIn<9))) Me();
	if ((bMyNight||bTheirNight)&&!G->BedTime()) bMyNight=bTheirNight=false;
	return true;
}

// ---- on the screen
void UGenesisSession::DrawCoop(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	auto& Co=FGXCoop::Get();
	FGXPaint P1(H,W,K);
	if (Co.Open()&&(Co.Stage==FGXCoop::EStage::Loading||Co.bStarting)) H.Text(Co.Says(),48,502,Muted,1.f);
	if (!Co.Two()) return;
	if (Co.bBreak)
	{
		H.DrawRect(Ink,(W/2-380)*K,120*K,760*K,96*K);
		H.Middle(GX("FASİLƏ","A BREAK","MOLA")+TEXT("   ")+Co.BreakBy,W/2,134,Copper,1.3f);
		H.Middle(GX("Davam etmək üçün: ESC, Dostlar, Fasilə","To go on: ESC, Friends, Break","Devam etmek için: ESC, Arkadaşlar, Mola"),W/2,178,Muted,.95f);
	}
	const auto& Ear=FWWTalk::Get();
	const FString Key1=WWKeySays("Talk");
	if (Ear.Heard()) {H.DrawRect(Copper,34*K,500*K,4*K,26*K);GXName(P1,Co.Friend,48,514,20,Text);}
	if (Ear.On()) {H.DrawRect(Ear.Speaks()?Copper:Muted,34*K,534*K,4*K,26*K);H.Text(GX("Danışırsan","You are talking","Konuşuyorsun"),48,536,Text,.95f);}
	else if (Ear.bDeaf) H.Text(GX("Mikrofon tapılmadı. Enter ilə yaz","No microphone found. Write with Enter","Mikrofon bulunamadı. Enter ile yaz"),48,536,Muted,.95f);
	else if (Co.Fresh()&&UWWUserSettings::Get()->TalkMode==0) H.Text(Key1+GX("   Danış       Enter   Yaz","   Talk       Enter   Write","   Konuş       Enter   Yaz"),48,536,Muted,.95f);
	if (auto* Eyes=Cast<APlayerController>(C->GetController()))
		for (int32 I=0;I<2;I++)
		{
			const double Old=FPlatformTime::Seconds()-Co.MarkedAt[I];
			FVector2D Q;
			if (Old>20||!Eyes->ProjectWorldLocationToScreen(Co.Marked[I],Q)) continue;
			FLinearColor Tint=I?Copper:Muted;Tint.A*=float(FMath::Clamp((20-Old)/2,0.,1.));
			H.DrawRect(Tint,float(Q.X)-3*K,float(Q.Y)-3*K,6*K,6*K);
			H.Middle(FString::Printf(TEXT("%s%d m"),*(I?Co.Friend+TEXT("   "):FString()),int32(FVector::Dist(Co.Marked[I],C->GetActorLocation())/100)),float(Q.X/K),float(Q.Y/K)-34,Tint,.9f);
		}
	if (!Mate.IsValid()) return;
	auto* PC=Cast<APlayerController>(C->GetController());
	const FVector Head=Mate->GetActorLocation()+FVector(0,0,205);
	const double Far=FVector::Dist(Head,C->Camera->GetComponentLocation());
	FVector2D P;
	const bool bHurts=(Co.They.Bits&FGXStand::Hurt)!=0;
	if (ByFallen())
	{
		H.Middle(FString::Printf(TEXT("%s   %s"),*WWKeySays("Take"),*GX("Basılı tut: ayağa qaldır","Hold: help them up","Basılı tut: ayağa kaldır")),W/2,700,Text,1.2f);
		H.DrawRect(Line,(W/2-150)*K,744*K,300*K,6*K);
		H.DrawRect(Copper,(W/2-150)*K,744*K,300*K*FMath::Clamp(Lifting/4,0.f,1.f),6*K);
	}
	if (!PC||(Far>4000&&!bHurts)||!PC->ProjectWorldLocationToScreen(Head,P)) return;
	if (bHurts) {H.Middle(FString::Printf(TEXT("%s   %d m"),*Co.Friend,int32(Far/100)),float(P.X/K),float(P.Y/K)-26,Red,1.05f);return;}
	FLinearColor Tint=Text;Tint.A*=float(FMath::Clamp((4000-Far)/800,0.,1.));
	GXName(P1,Co.Friend,P.X/K,P.Y/K-14,19,Tint,nullptr,1);
}

// ---- dev
// -gxcoopopen lets a friend in without asking, -gxcoopjoin=127.0.0.1 joins from the title screen: two games on one PC, each with a -saveddirsuffix of
// its own (Tools/coop.ps1). Both then say every three seconds how their world stands, and with -gxcoopplay one of them does a little of everything.
// -gxcooproom: the whole way a player takes. The room is opened on the title screen, the friend comes in, and five seconds later a new game is started for both.
void FGXCoop::DevRoom()
{
	static const bool bRoom=FParse::Param(FCommandLine::Get(),TEXT("gxcooproom"));
	auto* G=Here.Get();
	if (!bRoom||!G||!G->bPlaced||G->Title!=1) return;
	static bool bOpened=false;
	if (!bOpened) {bOpened=true;Switch();UE_LOG(LogTemp,Display,TEXT("GENESIS COOP open: %d at %s"),Open(),*Address());}
	if (!InRoom()||bStarting||FPlatformTime::Seconds()-Since<5) return;
	UE_LOG(LogTemp,Display,TEXT("GENESIS COOP room: the friend is in it, the game is started"));
	Begin();G->Play(0,true,FMath::Max(1,G->FreeSlot()));
}
void UGenesisSession::CoopPlay(float Dt)
{
	const FWWStep Timed1(TEXT("the friend's world"));
	static const bool bOpen=FParse::Param(FCommandLine::Get(),TEXT("gxcoopopen")),bPlay=FParse::Param(FCommandLine::Get(),TEXT("gxcoopplay"));
	static const bool bHost=bOpen||FParse::Param(FCommandLine::Get(),TEXT("gxcooproom")),bSay=bHost||bPlay||FCString::Strifind(FCommandLine::Get(),TEXT("-gxcoopjoin="));
	if (!bSay||!bPlaced||Title) return;
	auto& Co=FGXCoop::Get();
	static bool bOpened=false;
	if (bOpen&&!bOpened) {bOpened=true;Co.Switch();UE_LOG(LogTemp,Display,TEXT("GENESIS COOP open: %d at %s"),Co.Open(),*Co.Address());}
	if (!Co.Two()) return;
	static float Clock=0,SayIn=0;
	const float Was=Clock;Clock+=Dt;
	if ((SayIn-=Dt)<=0)
	{
		SayIn=3;
		int32 Things=0;double Far=0;
		for (const auto& U:S->Units) {for (const auto& T:U.Input) Things+=T.Count;for (const auto& T:U.Output) Things+=T.Count;}
		if (Mate.IsValid()) Far=FVector::Dist2D(Mate->GetActorLocation(),C->GetActorLocation())/100;
		int32 LedHere=0,Shown=0;
		for (const auto& B:Beasts) if (B.IsValid()) (B->bEcho?Shown:LedHere)++;
		UE_LOG(LogTemp,Display,TEXT("GENESIS COOP beasts of the %s: %d led here, %d shown for the friend"),bGuest?TEXT("guest"):TEXT("host"),LedHere,Shown);
		UE_LOG(LogTemp,Display,TEXT("GENESIS COOP %s: at %.1f s, time %.1f, %d units with %d things, %d links, %d drops, %d cut, %d wounds, %d young trees, %d collected, %d milestones, era %d; the friend is %s, %.1f m off"),
			bGuest?TEXT("guest"):TEXT("host"),Clock,S->Time,S->Units.Num(),Things,S->Links.Num(),S->Drops.Num(),S->Cut.Num(),S->Wounds.Num(),S->Pruned.Num(),S->Collected.Num(),S->Milestones.Num(),S->Era,Mate.IsValid()?TEXT("seen"):TEXT("not seen"),Far);
	}
	// The host's part of the test: it goes to the friend who has fallen and helps them up.
	static float Lies=0;
	if (bHost&&(Co.They.Bits&FGXStand::Hurt))
	{
		if (Lies==0) C->SetActorLocation(Co.They.At+FVector(120,0,110));
		if ((Lies+=Dt)>2) {UE_LOG(LogTemp,Display,TEXT("GENESIS COOP host: the friend lies, within reach %d"),ByFallen());Co.Raise();Lies=.001f;}
	}
	if (!bPlay) return;
	auto At=[&](float When){return Was<When&&Clock>=When;};
	static int32 Chest=0;
	static TWeakObjectPtr<AWWResourceNode> Tree;
	if (At(4)) {AddUnit("Chest",Land(C->GetActorLocation()+FVector(260,0,0)),0);Chest=S->Units.Last().Id;}
	auto* Mine=S->Units.FindByPredicate([&](const FGXUnit& U){return U.Id==Chest;});
	if (At(6)&&Mine) WWStacks::Add(Mine->Input,"Wood",30);
	if (At(9)&&Mine) WWStacks::Add(Mine->Input,"Wood",-12);
	if (At(10))
		for (TActorIterator<AWWResourceNode> A(C->GetWorld());A;++A)
			if (A->Item=="Wood"&&!A->bSpent&&A->Hits<=6&&(!Tree.IsValid()||FVector::DistSquared(A->GetActorLocation(),C->GetActorLocation())<FVector::DistSquared(Tree->GetActorLocation(),C->GetActorLocation()))) Tree=*A;
	for (int32 I=0;I<12;I++) if (At(11+I*.9f)&&Tree.IsValid()&&!Tree->bSpent)
	{
		const FVector Foot=Tree->GetActorLocation(),From=Foot+FVector(150,0,90),Bark=Foot+FVector(Tree->TrunkRadius*Tree->GetActorScale3D().X,0,95);
		C->SetActorLocation(From);C->GetController()->SetControlRotation(FRotator(-5,180,0));
		S->Held="Axe";Pending="Chop";Action=ActionLength=.8f;
		Co.Blow(Foot,Bark,From);
		Tree->Hit(C->Inventory,EWWTool::Axe,From,Bark);
		if (Tree->bSpent) Fell(Foot,Tree->CutPlace());
	}
	if (Clock>23&&Clock<30) {C->GetController()->SetControlRotation(FRotator(0,Clock*50,0));C->AddMovementInput(C->GetActorForwardVector());}
	if (At(31)) {Selected=0;DropItem();}
	if (At(34)&&Chest) {Unit=S->Units.IndexOfByPredicate([&](const FGXUnit& U){return U.Id==Chest;});Remove();}
	if (At(37)&&Mate.IsValid()) C->SetActorLocation(Mate->GetActorLocation()+FVector(260,0,100));
	if (Clock>37&&Mate.IsValid()) C->GetController()->SetControlRotation((Mate->GetActorLocation()+FVector(0,0,110)-C->Camera->GetComponentLocation()).Rotation());
	if (At(40)) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir()/TEXT("Coop.png"),false,false);
	if (At(42)) Co.Point(C->GetActorLocation());
	if (At(43)) {C->Hurt(500);UE_LOG(LogTemp,Display,TEXT("GENESIS COOP guest: lies %d, dead %d"),Faint>0,Dead>0);}
	static bool bUp1=false;
	if (Clock>43.5f&&!bUp1&&Alive()) {bUp1=true;UE_LOG(LogTemp,Display,TEXT("GENESIS COOP guest: helped up after %.1f s with %.0f health and %d things"),Clock-43,C->Health,C->Inventory->GetStacks().Num());}
	if (At(54)) UE_LOG(LogTemp,Display,TEXT("GENESIS COOP played"));
}
// -gxcooptest: what one of the two has done, told, heard and done over again leaves both with the same world.
void UGenesisSession::CoopTest()
{
	int32 Fail=0;
	auto Expect=[&](bool bGood,const FString& What){Fail+=!bGood;UE_LOG(LogTemp,Display,TEXT("GENESIS COOP %s: %s"),bGood?TEXT("ok"):TEXT("FAIL"),*What);};
	auto Copy=[&]
	{
		TArray<uint8> Data;UGameplayStatics::SaveGameToMemory(S,Data);
		auto* Twin=Cast<UGenesisSave>(UGameplayStatics::LoadGameFromMemory(Data));
		if (Twin) {Twin->Catalog=S->Catalog;if (!Twin->Validate()) Twin=nullptr;}
		return Twin;
	};
	auto Say=[](FGXNews& N) // over the line and back
	{
		TArray<uint8> Data;FMemoryWriter To(Data);N.Talk(To);
		FGXNews Out;FMemoryReader From(Data);Out.Talk(From);
		return Out;
	};
	// Something to begin with, in this world.
	const FVector By=Land(Origin+FVector(3000,-600,0));
	AddUnit("Chest",By,0);const int32 Box1=S->Units.Last().Id;
	AddUnit("Miner",By+FVector(600,0,0),0);const int32 Dig=S->Units.Last().Id;
	AddUnit("Chest",By+FVector(1200,0,0),0);const int32 Box2=S->Units.Last().Id;
	AddLink(Dig,Box2,"Belt");
	WWStacks::Add(S->Units.FindByPredicate([&](const FGXUnit& U){return U.Id==Box1;})->Input,"Wood",20);
	FGXWorld Then;Then.Take(*S);
	auto* Far=Copy();
	Expect(Far!=nullptr,TEXT("the world can be handed over"));
	if (!Far) return;
	Expect(FGXNews::Between(Then,*Far).Empty(),TEXT("and is the same on the other side"));
	// The other one plays.
	auto There=[&](int32 Id){return Far->Units.FindByPredicate([&](const FGXUnit& U){return U.Id==Id;});};
	WWStacks::Add(There(Box1)->Input,"Wood",-5);WWStacks::Add(There(Box1)->Input,"Stone",7);
	There(Dig)->Mark=2;There(Dig)->Fuel=33;
	FGXUnit New;New.Id=Far->NextId+100000;New.Kind="Pole";New.Pos=By+FVector(0,500,0);Far->Units.Add(New);
	FGXLink Wire1;Wire1.From=New.Id;Wire1.To=Dig;Wire1.Kind="Wire";Far->Links.Add(Wire1);
	Far->Links.RemoveAt(Far->Links.Num()-2);
	Far->Units.RemoveAll([&](const FGXUnit& U){return U.Id==Box2;});
	FGXUnit Bag;Bag.Id=New.Id+1;Bag.Kind="Bag";Bag.Pos=By+FVector(0,-300,0);Bag.Output.Add({"Wood",3});Far->Drops.Add(Bag);
	AWWResourceNode* Tree=nullptr;
	for (TActorIterator<AWWResourceNode> A(C->GetWorld());A&&!Tree;++A) if (A->Item=="Wood"&&!A->bSpent) Tree=*A;
	if (Tree) {Far->Cut.Add(Tree->GetActorLocation());Far->CutAt.Add(Far->Time);Far->CutWhere.SetNum(Far->Cut.Num());}
	Far->Collected.Add(987654);Far->Milestones.Add("CoopTry");Far->Found.Add(77);Far->Pruned.Add(By+FVector(50,900,0));
	WWStacks::Add(Far->Made,"Wood",11);
	FGXTruck Truck;Truck.Pos=By+FVector(0,1500,40);Truck.Load.Add({"Coal",9});Far->Trucks.Add(Truck);
	Far->CampNote=By;
	There(Dig)->Doors=5;There(Dig)->Over=7;Far->Lifted.Add(4242);Far->LiftedAt.Add(Far->Time);Far->HouseAt=12;
	FGXSite Plan;Plan.U.Id=New.Id+5;Plan.U.Kind="Chest";Plan.U.Pos=By+FVector(0,2100,0);Plan.Given.Add({"Wood",2});Far->Sites.Add(Plan);
	FGXNews News=FGXNews::Between(Then,*Far),Heard1=Say(News);
	TArray<FWWStack> Owe;
	Learn(Heard1,Owe);
	FGXWorld After;After.Take(*Far);
	FGXNews Left=FGXNews::Between(After,*S);
	Expect(Left.Empty()&&Owe.IsEmpty(),FString::Printf(TEXT("told and heard, both worlds are the same (still apart: %d units, %d gone, %d built, %d links laid, %d cut, %d drops, %d trees, %d young, %d collected, %d marks, trucks %d %d, tale %d)"),
		Left.Units.Num(),Left.Gone.Num(),Left.Built.Num(),Left.Laid.Num(),Left.Cut.Num(),Left.Dropped.Num()+Left.Lifted.Num(),Left.Felled.Num()+Left.Grown.Num(),Left.Pruned.Num(),Left.Collected.Num(),Left.Milestones.Num(),Left.bTrucks,Left.Rigs.Num(),Left.bTale));
	Expect(Bodies.Num()==S->Units.Num()&&Lines.Num()==S->Links.Num(),TEXT("everything has its model, and no model is left over"));
	Expect(!Tree||Tree->bSpent,TEXT("the tree the friend felled is down"));
	Expect(Items.ContainsByPredicate([&](const FGXPickup& I){return I.Id==-Bag.Id;}),TEXT("the friend's bag lies there"));
	Expect(S->Sites.Num()==Far->Sites.Num()&&SiteBodies.Num()==S->Sites.Num(),TEXT("what the friend has planned is seen here"));
	// More is put into the plan, and then it is built: it stands under the number it had.
	Then.Take(*S);Far=Copy();
	WWStacks::Add(Far->Sites.Last().Given,"Wood",3);
	{FGXNews More=FGXNews::Between(Then,*Far);More=Say(More);Owe.Reset();Learn(More,Owe);}
	Expect(WWStacks::Count(S->Sites.Last().Given,"Wood")==5,TEXT("both can put into one plan"));
	Then.Take(*S);Far=Copy();
	{
		const FGXUnit Done=Far->Sites.Last().U;
		Far->Sites.Pop();Far->Units.Add(Done);
		FGXNews More=FGXNews::Between(Then,*Far);More=Say(More);Learn(More,Owe);
		Expect(!S->Sites.ContainsByPredicate([&](const FGXSite& X){return X.U.Id==Done.Id;})&&S->Units.ContainsByPredicate([&](const FGXUnit& U){return U.Id==Done.Id;})&&SiteBodies.Num()==S->Sites.Num(),TEXT("a plan that is finished becomes the building"));
	}
	// Two hands in one chest: the last fifteen pieces of wood are taken twice.
	Then.Take(*S);Far=Copy();
	WWStacks::Add(There(Box1)->Input,"Wood",-15);
	FGXNews Second=FGXNews::Between(Then,*Far);
	WWStacks::Add(S->Units.FindByPredicate([&](const FGXUnit& U){return U.Id==Box1;})->Input,"Wood",-10);
	Owe.Reset();Learn(Second,Owe);
	Expect(WWStacks::Count(S->Units.FindByPredicate([&](const FGXUnit& U){return U.Id==Box1;})->Input,"Wood")==0&&Owe.Num()==1&&Owe[0].Item=="Wood"&&Owe[0].Count==10,TEXT("what two take at once is had by one"));
	// Set right by the host.
	FGXTruth Truth;Truth.Time=S->Time+3;Truth.Air=70;Truth.Units.Add(S->Units[0]);
	Truth.Units[0].Input.Reset();Truth.Units[0].Input.Add({"Clay",4});
	{TArray<uint8> Data;FMemoryWriter To(Data);Truth.Talk(To);FMemoryReader From(Data);FGXTruth In;In.Talk(From);Right(In);}
	Expect(WWStacks::Count(S->Units[0].Input,"Clay")==4&&S->Air==70,TEXT("the host's word stands"));
	// A place that is no place spoils the message it stands in, and only that one.
	{
		auto Whole=[](auto Word){TArray<uint8> Data;FMemoryWriter To(Data);Word.Talk(To);FMemoryReader From(Data);decltype(Word) In;In.Talk(From);return !From.IsError();};
		const double None=std::numeric_limits<double>::quiet_NaN();
		FGXStand On;On.At=By;On.Go=FVector(300,0,0);FGXStand Lost=On,Off=On;Lost.At.X=None;Off.At.Z=1e12;
		FGXNews Fine=FGXNews::Between(Then,*Far),Bad=Fine;Bad.Built.Add(S->Units[0]);Bad.Built.Last().Pos.Y=None;
		FGXNews Bent=Fine;Bent.Laid.AddDefaulted_GetRef().Via.Add(FVector(None,0,0));
		Expect(Whole(On)&&!Whole(Lost)&&!Whole(Off),TEXT("a friend who stands nowhere is not heard"));
		Expect(Whole(Fine)&&!Whole(Bad)&&!Whole(Bent)&&Whole(Truth),TEXT("nor news of a building or a belt that stands nowhere"));
	}
	// A list that says it is longer than its message is not made room for.
	{
		TArray<uint8> Data;FMemoryWriter To(Data);int32 N=200000000;uint8 One=1;To<<N;for (int32 I=0;I<20;I++) To<<One;
		TArray<uint8> Huge,Short,Told;TArray<FWWStack> Stacks;
		FMemoryReader First(Data);GXList(First,Huge,1);
		FMemoryReader Next1(Data);GXList(Next1,Stacks,8);
		FMemoryWriter Fine(Told);TArray<uint8> Three={1,2,3};Fine<<Three;
		FMemoryReader Third(Told);GXList(Third,Short,1);
		Expect(First.IsError()&&Huge.Max()==0&&Next1.IsError()&&Stacks.Max()==0&&!Third.IsError()&&Short==Three,TEXT("a list longer than its message is not made room for"));
	}
	// A friend's person is kept apart from the player's own.
	C->Inventory->SetStacks({});C->Inventory->Add("Axe",1);
	if (auto& Ahead=S->Sites.AddDefaulted_GetRef();true) {Ahead.U.Kind="Pole";Ahead.U.Id=S->NextId+500000;}
	const int32 Highest=S->Sites.Last().U.Id;
	auto* Guest1=Cast<UGenesisSave>(UGameplayStatics::LoadGameFromMemory(WorldFor(TEXT("try"),TEXT("Kenan"))));
	Expect(Guest1&&Guest1->NextId>S->NextId+99999&&Guest1->Guests.IsEmpty()&&S->Guests.Num()>0&&S->Bag.Num()==1&&Guest1->Units.Num()==S->Units.Num(),TEXT("the friend comes as a person of their own"));
	Expect(Guest1&&Guest1->NextId>Highest,TEXT("and numbers nothing like a plan that is already there"));
	S->Sites.Pop();
	// The line itself, to this same PC.
	auto Door=FWWWire::Listen(7790);auto Call=FWWWire::Call(TEXT("127.0.0.1:7790"));
	TArray<uint8> Long,Got;Long.SetNumUninitialized(3000000);
	for (int32 I=0;I<Long.Num();I++) Long[I]=uint8(I*7+I/251);
	bool bWhole=false;
	if (Door&&Call)
	{
		Door->Most=1<<24;
		for (int32 I=0;I<400&&!bWhole;I++)
		{
			Door->Pump();Call->Pump();
			if (I==0) {Call->Send({1,2,3});Call->Send(Long);}
			while (Door->Take(Got)) bWhole=Got==Long;
			FPlatformProcess::Sleep(.005f);
		}
		Call.Reset();
		for (int32 I=0;I<100&&Door->Linked();I++) {Door->Pump();Door->Take(Got);FPlatformProcess::Sleep(.005f);}
	}
	Expect(bWhole,TEXT("three million bytes come over the line whole"));
	Expect(Door&&!Door->Linked(),TEXT("and it is known when the other one hangs up"));
	UE_LOG(LogTemp,Display,TEXT("GENESIS COOP TEST %s"),Fail?TEXT("FAIL"):TEXT("PASS"));
}
#undef GX

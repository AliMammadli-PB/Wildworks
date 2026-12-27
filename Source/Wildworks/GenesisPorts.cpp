// Where a belt, a pipe or a wire can go. While one of them is in the hand the gates and sockets near by are drawn on the screen, over whatever
// stands before them, an arrow out of the machine and an arrow into it, and the aim takes the nearest that fits. Nothing is drawn or looked for otherwise.
#include "GenesisSession.h"
#include "GenesisPaint.h"
#include "Algo/Reverse.h"
#include "GenesisPen.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWResourceNode.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace GXPortLook
{
	constexpr double Seen=1500,SeenWire=3500; // cm from the eye
	constexpr int32 Most=40;
	const FLinearColor Path=GXC::Hex(0xF4E9D8),In=GXC::Hex(0x5FB4E0),Wire=GXC::Hex(0xF2CF4A),White=GXC::Hex(0xF2F5F4);
	// In the letters of the menu, once they are there (GenesisPaint.h). At: the middle of its upper edge.
	static void Word(AWWHUD& H,float W,float K,const FString& V,FVector2D At,const FLinearColor& Tint,float Size)
	{
#if __has_include("GenesisPaint.h")
		FGXPaint(H,W,K).Write(V,At.X,At.Y+11,24*Size,Tint,TEXT("SemiBold"),1);
#else
		H.Text(V,At.X-V.Len()*4.6f*Size,At.Y,Tint,Size);
#endif
	}
	static uint64 Key(int32 Id,bool bOut,int32 N) {return (uint64(uint32(Id))<<8)|(uint64(bOut)<<4)|uint64(N&15);}
}

void UGenesisSession::FindPorts(FVector Eye)
{
	Ports.Reset();PortHot=-1;
	const bool bWire=Building=="Wire",bPipe=Building=="Pipe";
	if (!bWire&&!UGenesisSave::Laid(Building)) return;
	const int32* Begun=StartId?S->Index.Find(StartId):nullptr;
	const FGXUnit* From=Begun&&S->Units.IsValidIndex(*Begun)?&S->Units[*Begun]:nullptr;
	// What is taken, looked up once and not once for every machine.
	TMap<int32,int32> Wired;
	TSet<uint64> Taken;
	TSet<int32> Tied; // what this very thing joins to the first end already
	for (const auto& L:S->Links)
	{
		if (L.Kind=="Wire") {Wired.FindOrAdd(L.From)++;Wired.FindOrAdd(L.To)++;}
		else if (UGenesisSave::Laid(L.Kind)) {Taken.Add(GXPortLook::Key(L.From,true,L.Out));Taken.Add(GXPortLook::Key(L.To,false,L.In));}
		if (From&&L.Kind==Building&&(L.From==StartId||L.To==StartId)) Tied.Add(L.From==StartId?L.To:L.From);
	}
	const bool bStartOut=From&&!bWire&&FreeGate(*From,true,bPipe)>=0,bStartIn=From&&!bWire&&FreeGate(*From,false,bPipe)>=0;
	const double Reach1=bWire?GXPortLook::SeenWire:GXPortLook::Seen;
	for (int32 I=0;I<S->Units.Num();I++)
	{
		const auto& U=S->Units[I];
		if (FVector::DistSquared(U.Pos,Eye)>Reach1*Reach1) continue;
		const float KW=S->Def(U.Kind)->Power;
		const bool bFirst=From==&U;
		if (bWire)
		{
			if (KW==0&&!UGenesisSave::Grid(U.Kind)) continue;
			const bool bOpen=Wired.FindRef(U.Id)<UGenesisSave::Sockets(U.Kind);
			Ports.Add({I,true,0,Socket(U),FVector::UpVector,bOpen,bOpen&&!bFirst&&!Tied.Contains(U.Id)&&(!From||FVector::Dist(From->Pos,U.Pos)<=WireMost(From->Kind,U.Kind))});
			continue;
		}
		if (KW==0&&!UGenesisSave::Crate(U.Kind)&&U.Kind!="Tank"&&!UGenesisSave::Loose(U.Kind)) continue;
		if (UGenesisSave::Loose(U.Kind)&&!S->Links.ContainsByPredicate([&](const FGXLink& L){return L.Kind==Building&&(L.From==U.Id||L.To==U.Id);})) continue; // only the like goes on
		// Which way it would run between the first end and this one: as it was begun, else the other way round.
		int32 Wants=-1; // the gate wanted here: 1 out, 0 in, -1 none
		if (From&&!bFirst&&!Tied.Contains(U.Id)&&FVector::Dist(BeltPosts.IsEmpty()?From->Pos:BeltPosts.Last(),U.Pos)<=2500)
		{
			const bool bOn=bStartOut&&S->Sends(*From,U,bPipe),bBack=bStartIn&&S->Sends(U,*From,bPipe);
			Wants=bBack&&(!bOn||!StartOut)?1:bOn?0:-1;
		}
		for (const bool bOut:{true,false})
		{
			if (!(bOut?S->Gives(U,bPipe):S->Takes(U,bPipe))) continue;
			for (int32 N:Doors(U,bOut,bPipe))
			{
				FVector Way;
				const FVector At=Gate(U,bOut,N,Way);
				const bool bOpen=!Taken.Contains(GXPortLook::Key(U.Id,bOut,N));
				Ports.Add({I,bOut,N,At,Way,bOpen,bOpen&&(!From||Wants==int32(bOut))});
			}
		}
	}
	if (Ports.Num()<=GXPortLook::Most) return;
	Ports.Sort([&](const FGXPort& A,const FGXPort& B){return FVector::DistSquared(A.Pos,Eye)<FVector::DistSquared(B.Pos,Eye);});
	Ports.SetNum(GXPortLook::Most);
}
// Which of them is meant. One right under the crosshair, whatever stands before it; else one of the machine that is looked at; else the one
// nearest to the line of sight, and once the first end is chosen the aim may be a good deal wider.
void UGenesisSession::AimPort(FVector Eye,FVector Way)
{
	if (!StartId||!UGenesisSave::Laid(Building)) {BeltPosts.Reset();BeltTurns.Reset();BeltForms.Reset();}
	FindPorts(Eye);
	AimBend(Eye);
	const auto* On=Target();
	const bool bKnown=On&&On->Id!=StartId&&Ports.ContainsByPredicate([&](const FGXPort& P){return P.At==Unit;});
	int32 Best=-1,Here=-1;
	double Least=1e9,LeastHere=1e9;
	for (int32 I=0;I<Ports.Num();I++)
	{
		const auto& P=Ports[I];
		if (!P.Fits) continue;
		const FVector V=P.Pos-Eye;
		const double Along=V|Way,Off=(V-Way*Along).Size()/FMath::Max(Along,120.);
		if (P.At==Unit&&Off<LeastHere) {LeastHere=Off;Here=I;}
		if (Along>20&&Off<Least) {Least=Off;Best=I;}
	}
	if (Least<.03) PortHot=Best;
	else if (Here>=0) PortHot=Here;
	else if (!bKnown&&Best>=0&&Least<(!StartId?.12:bBend&&FVector::Dist(Ports[Best].Pos,Eye)>FVector::Dist(BendAt,Eye)+300?.06:.24)) PortHot=Best; // a machine that is looked at and does not fit keeps the click, and says why
	if (PortHot>=0) {Unit=Ports[PortHot].At;bBend=false;}
	Lead(Eye);
}
// The way from the end that was chosen: to the port that is aimed at, to the post a click would set, or else, unsure, to the nearest that fits.
void UGenesisSession::Lead(FVector Eye)
{
	Led=FGXLed();
	const int32* Begun=StartId?S->Index.Find(StartId):nullptr;
	if (!Begun||!S->Units.IsValidIndex(*Begun)) return;
	const auto& From=S->Units[*Begun];
	const FGXPort* Goal=Ports.IsValidIndex(PortHot)?&Ports[PortHot]:nullptr;
	Led.bSure=Goal||bBend;
	if (!Led.bSure)
	{
		double Least=1e18;
		for (const auto& P:Ports) if (P.Fits) if (const double D=FVector::DistSquared(P.Pos,Eye);D<Least) {Least=D;Goal=&P;}
		if (!Goal) return;
	}
	Led.bOk=true;Led.bWire=Building=="Wire";
	const bool bPipe=Building=="Pipe";
	Led.bOut=!Led.bWire&&(Goal?!Goal->Out:StartOut&&S->Gives(From,bPipe)); // does it leave the first end?
	Led.FirstWay=FVector::UpVector;
	Led.First=Led.bWire?Socket(From):Gate(From,Led.bOut,FMath::Max(0,FreeGate(From,Led.bOut,bPipe,Led.bOut==StartOut?StartGate:-1)),Led.FirstWay);
	const FVector End=Goal?Goal->Pos:BendAt;
	FVector EndWay=Goal?Goal->Way:FRotator(0,BendTurn+(Led.bOut?0:180),0).Vector();
	if (!Led.bWire)
	{
		Led.Lay=FGXLay(BeltPosts);Led.Lay.Turn=BeltTurns;Led.Lay.Forms=BeltForms;Led.Lay.Forms.Add(BeltForm);
		if (bBend&&bBendEnd) {Led.Lay=Led.Lay.Part(0,BeltPosts.Num()-1);}
	}
	if (Led.bWire||Led.bOut) {Led.A=Led.First;Led.WayA=Led.FirstWay;Led.B=End;Led.WayB=EndWay;}
	else {Led.A=End;Led.WayA=EndWay;Led.B=Led.First;Led.WayB=Led.FirstWay;Led.Lay.Flip();}
	if (Led.bWire) {Led.A=Hook(From);if (Goal) WireEnds(From,S->Units[Goal->At],Led.A,Led.B);}
	Led.Line=Route(Led.A,Led.WayA,Led.B,Led.WayB,Led.bWire,Led.Lay);
	if (!UGenesisSave::Laid(Building)) return;
	Led.Longs=Lengths(Led.A,Led.WayA,Led.B,Led.WayB,Led.Lay);
	if (!Led.bOut) Algo::Reverse(Led.Longs);
	if (Led.bSure) Led.Met=Unfit(Led.A,Led.WayA,Led.B,Led.WayB,Led.Lay,From.Id,Goal?S->Units[Goal->At].Id:0,&Led.MetBy);
}
// Where the length that is being led begins, the first end or the last post, and the way it is led on from there.
bool UGenesisSession::LeadFrom(const FGXUnit& From,FVector& At,FVector& Way) const
{
	const bool bPipe=Building=="Pipe",bOut=StartOut&&S->Gives(From,bPipe);
	At=Gate(From,bOut,FMath::Max(0,FreeGate(From,bOut,bPipe,StartGate)),Way);
	if (!bOut) Way=-Way;
	if (BeltPosts.IsEmpty()) return false;
	At=BeltPosts.Last();
	if (BeltTurns.Num()==BeltPosts.Num()) Way=FRotator(0,BeltTurns.Last(),0).Vector();
	return true;
}
// The ground or a deck that is looked at while a belt is being led: a post would stand there.
void UGenesisSession::AimBend(FVector Eye)
{
	bBend=bBendEnd=false;
	if (!StartId||!UGenesisSave::Laid(Building)||!Focus.IsValid()||Cast<AWWResourceNode>(Focus.Get())||Pickup>=0) return;
	if (const auto* On=Target();On&&On->Kind!="Platform"&&On->Kind!="Ramp"&&On->Kind!="Base"&&On->Kind!="Floor") return;
	if (FVector::DistSquared(Aim,Eye)>1100.*1100) return;
	const int32* Begun=S->Index.Find(StartId);
	if (!Begun) return;
	bBend=true;BendAt=Aim+FVector(0,0,62+BeltUp);
	FVector From,Way;
	const bool bPost=LeadFrom(S->Units[*Begun],From,Way);
	// The foot of the last post is looked at: the belt may end on it.
	bBendEnd=bPost&&BeltTurns.Num()==BeltPosts.Num()&&UGenesisSave::IsBelt(Building)&&S->Def("BeltEnd")&&FVector::Dist2D(Aim,From)<70&&FMath::Abs(From.Z-Aim.Z)<700;
	if (bBendEnd) {BendAt=From;BendTurn=BeltTurns.Last();return;}
	Snap(From,Way,BeltForm,BendAt,BendTurn);
	if (const double Down=Under(FVector(BendAt.X,BendAt.Y,Aim.Z+150));Down>=0&&Down<600) BendAt.Z=Aim.Z+150-Down+62+BeltUp; // the ground there, and not where he looks
}

// What a thing that carries power could be wired to from where it stands or is held: by the same distances, sockets and rocks that a click on the wire asks for.
void UGenesisSession::FindReach(const FGXUnit& Of)
{
	const double Now=C->GetWorld()->GetTimeSeconds();
	if (ReachKind==Of.Kind&&Now>=ReachAt&&Now-ReachAt<(FVector::DistSquared(ReachOf,Of.Pos)<9?.5:.08)) return; // rays into the rocks and the ground, not in every frame
	const double Rim=WireMost(Of.Kind,Of.Kind);
	if (ReachKind!=Of.Kind||ReachRim.IsEmpty()||FVector::DistSquared(ReachOf,Of.Pos)>=9)
	{
		ReachRim.SetNum(48);
		for (int32 I=0;I<ReachRim.Num();I++)
		{
			const double Z=Land(Of.Pos+FRotator(0,I*360./ReachRim.Num(),0).Vector()*Rim).Z;
			ReachRim[I]=FMath::Abs(Z-Of.Pos.Z)<Rim?Z:Of.Pos.Z; // off the edge of the island
		}
	}
	ReachKind=Of.Kind;ReachOf=Of.Pos;ReachAt=Now;
	InReach.Reset();
	const auto* D=S->Def(Of.Kind);
	if (!D||(D->Power==0&&!UGenesisSave::Grid(Of.Kind))) return;
	TMap<int32,int32> Wired;
	TSet<int32> Tied;
	for (const auto& L:S->Links) if (L.Kind=="Wire")
	{
		Wired.FindOrAdd(L.From)++;Wired.FindOrAdd(L.To)++;
		if (Of.Id&&(L.From==Of.Id||L.To==Of.Id)) Tied.Add(L.From==Of.Id?L.To:L.From);
	}
	for (int32 I=0;I<S->Units.Num();I++)
	{
		const auto& U=S->Units[I];
		const double Most=WireMost(Of.Kind,U.Kind),Long=FVector::Dist(Of.Pos,U.Pos);
		if (Long>Most*1.6||U.Id==Of.Id||Tied.Contains(U.Id)||(S->Def(U.Kind)->Power==0&&!UGenesisSave::Grid(U.Kind))) continue;
		InReach.Add({I,Long,Most,Long>Most?EGXWired::Far:Wired.FindRef(U.Id)>=UGenesisSave::Sockets(U.Kind)?EGXWired::Full:EGXWired::Fits});
	}
	InReach.Sort([](const FGXReached& A,const FGXReached& B){return A.Long<B.Long;});
	// Eight that are near enough, and of those that are not the first two, to see how much is missing.
	int32 Near=0,Beyond=0;
	InReach.RemoveAll([&](const FGXReached& X){return X.How==EGXWired::Far?++Beyond>2:++Near>8;});
	for (auto& X:InReach) if (X.How==EGXWired::Fits)
	{
		FVector From1,To1;
		WireEnds(Of,S->Units[X.At],From1,To1);
		if (X.Met=WireMeets(From1,To1);!X.Met.IsEmpty()) X.How=EGXWired::Barred;
	}
}
// The same in one line, for the bar at the foot of the screen.
FString UGenesisSession::ReachSays() const
{
	const FGXReached *First=nullptr,*Beyond=nullptr;
	int32 N=0;
	for (const auto& X:InReach)
	{
		if (!S->Units.IsValidIndex(X.At)) continue;
		if (X.How==EGXWired::Fits) {N++;if (!First) First=&X;}
		else if (!Beyond||(Beyond->How==EGXWired::Far&&X.How!=EGXWired::Far)) Beyond=&X;
	}
	auto Long=[](const FGXReached& X){return FString::Printf(TEXT("%d / %.0f m"),FMath::CeilToInt32(X.Long/100),X.Most/100);};
	if (First) return GX("Kabel çatır: ","Cable reaches: ","Kablo yetişir: ")+FString::Printf(TEXT("%d"),N)+GX("   Ən yaxını: ","   Nearest: ","   En yakını: ")+Name(S->Units[First->At].Kind)+TEXT("  ")+Long(*First);
	if (!Beyond) return GX("Yaxında elektrik yoxdur","No power near by","Yakında elektrik yok");
	const FString Its=Name(S->Units[Beyond->At].Kind);
	return Beyond->How==EGXWired::Far?GX("Kabel çatmır: ","Too far for a cable: ","Kablo yetişmez: ")+Its+TEXT("  ")+Long(*Beyond)
		:Beyond->How==EGXWired::Full?GX("Boş yuva yoxdur: ","No free socket: ","Boş priz yok: ")+Its
		:GX("Kabelin yolu bağlıdır: ","The cable's way is barred: ","Kablonun yolu kapalı: ")+Beyond->Met;
}
// What DrawPorts shows, one picture at a time: outputs and inputs, sockets, how far a cable goes, and the way of what is being led.
struct FGXPortSigns
{
	using FGXPort=UGenesisSession::FGXPort;
	using EGXWired=UGenesisSession::EGXWired;
	UGenesisSession& Game;
	AWWHUD& H;
	const float W,K;
	AWWCharacter* const C;
	UGenesisSave* const S;
	const FVector Eye=C->Camera->GetComponentLocation();
	const float Beat=.5f+.5f*FMath::Sin(C->GetWorld()->GetTimeSeconds()*5);
	FGXPen Pen{H.Canvas->Canvas,K,{}};
	const bool bWire;
	const FGXPort* Hot=nullptr; // the one a click would take
	const FGXUnit* From=nullptr; // the machine it was begun at
	int32 Barring=-1; // the one that is in the way
	const FGXPort* Closest=nullptr;
	double Near1=1e18;
	bool bOnScreen=false;
	FGXPortSigns(UGenesisSession& Of,AWWHUD& On,float Wide,float Scale):Game(Of),H(On),W(Wide),K(Scale),C(Of.C),S(Of.S),bWire(Of.Building=="Wire") {}
	FString Tr(const TCHAR* Az,const TCHAR* En,const TCHAR* Turk) const {return Game.Tr(Az,En,Turk);}
	bool Flat(const FVector& P,FVector2D& Out) const {const FVector V=H.Project(P);Out=FVector2D(V.X/K,V.Y/K);return V.Z>0;}
	// On a dark ground, or it is lost against what is behind it.
	void Say(const FString& V,FVector2D At,const FLinearColor& Tint,float Size)
	{
		const float Long=FGXPaint(H,W,K).Long(V,24*Size,TEXT("SemiBold"))+18,High=30*Size;
		Pen.Flush();
		H.DrawRect(FGXPen::Faint(GXC::Ink,.8f),(At.X-Long/2)*K,(At.Y+11-High/2)*K,Long*K,High*K);
		GXPortLook::Word(H,W,K,V,At,Tint,Size);
	}
	// Four corners in the world, where all of them are before the eye.
	void Face(const FVector& A,const FVector& B,const FVector& D,const FVector& E,const FLinearColor& V)
	{
		FVector2D P[4];
		if (Flat(A,P[0])&&Flat(B,P[1])&&Flat(D,P[2])&&Flat(E,P[3])) Pen.Quad(P[0],P[1],P[2],P[3],V,V);
	}
	// Out: the arrow stands before the gate and points away. In: it points at the gate, and a bar across it marks the mouth.
	void Arrow(const FVector& At,const FVector& Way,bool bOut,const FLinearColor& V,double Size)
	{
		const FVector Side=FVector::CrossProduct(FVector::UpVector,Way).GetSafeNormal();
		const FVector Tail=bOut?At+Way*8*Size:At-Way*70*Size,Neck=Tail+Way*32*Size,Tip=Tail+Way*62*Size;
		Face(Tail-Side*9*Size,Tail+Side*9*Size,Neck+Side*9*Size,Neck-Side*9*Size,V);
		FVector2D P[3];
		if (Flat(Neck-Side*25*Size,P[0])&&Flat(Neck+Side*25*Size,P[1])&&Flat(Tip,P[2])) Pen.Tri(P[0],P[1],P[2],V,V,V);
		if (!bOut) Face(At-Side*32*Size-Way*5*Size,At+Side*32*Size-Way*5*Size,At+Side*32*Size,At-Side*32*Size,V);
	}
	void Spark(FVector2D At,double R,const FLinearColor& V)
	{
		Pen.Ring(At,R,FMath::Max(1.6,R*.16),V);
		const FVector2D A=At+FVector2D(.16,-.6)*R,B=At+FVector2D(-.28,.08)*R,D=At+FVector2D(.28,-.06)*R,E=At+FVector2D(-.14,.6)*R;
		const double Fat=FMath::Max(1.6,R*.17);
		Pen.Line(A,B,Fat,V,V);Pen.Line(B,D,Fat,V,V);Pen.Line(D,E,Fat,V,V);
	}
	// A sign that always faces the eye, since an arrow that lies flat is a thin line from the side. Out: a full disc. In: an open ring with a bar the arrow runs against.
	void Sign(FVector2D At,const FVector& Pos,const FVector& Way,bool bOut,const FLinearColor& V,double R)
	{
		FVector2D Ahead;
		FVector2D Go=Flat(Pos+Way*(bOut?30:-30),Ahead)?Ahead-At:FVector2D(0,bOut?1:-1);
		Go=Go.Size()<1?FVector2D(0,bOut?1:-1):Go.GetSafeNormal();
		const FVector2D Side(-Go.Y,Go.X);
		const FLinearColor Dark=FGXPen::Faint(GXC::Ink,V.A),Mark=bOut?Dark:V;
		Pen.Disc(At,R,bOut?V:FGXPen::Faint(GXC::Ink,.75f*V.A));
		Pen.Ring(At,bOut?R+2:R,bOut?2:FMath::Max(2.,R*.17),bOut?Dark:V);
		const double Push=bOut?0:-.12*R;
		Pen.Line(At+Go*(Push-.52*R),At+Go*(Push+.1*R),FMath::Max(2.,R*.24),Mark,Mark);
		Pen.Tri(At+Go*(Push+.58*R),At+Go*Push+Side*.42*R,At+Go*Push-Side*.42*R,Mark,Mark,Mark);
		if (!bOut) Pen.Line(At+Go*.58*R+Side*.42*R,At+Go*.58*R-Side*.42*R,FMath::Max(2.,R*.17),Mark,Mark);
	}
	double Grown1(const FVector& At) const {return FMath::Clamp(FVector::Dist(At,Eye)/650,1.,2.2);} // far ones are drawn larger than they are, or they could not be told apart
	// How far a cable goes from here: the edge of it on the ground, and a line to all that it would come to. Over everything, as if seen through the hills.
	void Around(const FGXUnit& Of,bool bAll)
	{
		const double Rim=Game.WireMost(Of.Kind,Of.Kind);
		const FLinearColor Edge=FGXPen::Faint(GXC::HoloFits,.55f);
		for (int32 I=0;I<Game.ReachRim.Num();I++)
		{
			auto Point=[&](int32 N){N%=Game.ReachRim.Num();FVector At=Of.Pos+FRotator(0,N*360./Game.ReachRim.Num(),0).Vector()*Rim;At.Z=Game.ReachRim[N]+12;return At;};
			FVector2D A,B;
			if (Flat(Point(I),A)&&Flat(FMath::Lerp(Point(I),Point(I+1),.62),B)) Pen.Line(A,B,2.2,Edge,Edge);
		}
		TArray<FVector2D,TInlineAllocator<12>> Said;
		for (const auto& X:Game.InReach)
		{
			if (!S->Units.IsValidIndex(X.At)||(!bAll&&X.How==EGXWired::Fits)) continue; // with the wire in the hand those have their sign already
			const auto& U=S->Units[X.At];
			const FLinearColor Tint=X.How==EGXWired::Fits?GXC::HoloFits:X.How==EGXWired::Full?GXC::Muted:GXC::HoloBad,V=FGXPen::Faint(Tint,X.How==EGXWired::Fits?.95f:.7f);
			FVector From1,To1;
			Game.WireEnds(Of,U,From1,To1);
			const auto Way=Game.Route(From1,FVector::UpVector,To1,FVector::UpVector,true);
			// Whole where it would hang; in pieces where it would not.
			for (int32 I=1;I<Way.Num();I++)
			{
				const int32 Cuts=X.How==EGXWired::Fits?1:FMath::Clamp(FMath::CeilToInt32(FVector::Dist(Way[I-1],Way[I])/160),1,40);
				for (int32 N=0;N<Cuts;N++)
				{
					FVector2D A,B;
					if (Flat(FMath::Lerp(Way[I-1],Way[I],double(N)/Cuts),A)&&Flat(FMath::Lerp(Way[I-1],Way[I],(N+(Cuts>1?.55:1.))/Cuts),B)) Pen.Line(A,B,X.How==EGXWired::Fits?3.:2.,V,V);
				}
			}
			FVector2D At;
			if (!Flat(Game.Hook(U),At)) continue;
			Spark(At,X.How==EGXWired::Fits?14:11,Tint);
			if (Said.ContainsByPredicate([&](const FVector2D& Q){return FMath::Abs(Q.X-At.X)<150&&FMath::Abs(Q.Y-At.Y)<32;})) continue;
			Said.Add(At);
			Say(X.How==EGXWired::Full?GX("Yuva yoxdur","No socket free","Priz yok"):X.How==EGXWired::Barred?X.Met
				:X.How==EGXWired::Fits?FString::Printf(TEXT("%d m"),FMath::CeilToInt32(X.Long/100)):FString::Printf(TEXT("%d / %.0f m"),FMath::CeilToInt32(X.Long/100),X.Most/100),At-FVector2D(0,46),Tint,.86f);
		}
		Pen.Flush();
	}
	void Edges(int32 Which,const FLinearColor& V,double Fat)
	{
		if (!Game.Bodies.IsValidIndex(Which)||!Game.Bodies[Which].Body.IsValid()) return;
		if (const auto* M=Game.Bodies[Which].Body->GetStaticMeshComponent();M&&M->GetStaticMesh())
		{
			const FBox Box1=M->GetStaticMesh()->GetBoundingBox();
			const FTransform Where=M->GetComponentTransform();
			FVector2D P[8];bool bAll=true;
			for (int32 I=0;I<8;I++) bAll&=Flat(Where.TransformPosition(FVector(I&1?Box1.Max.X:Box1.Min.X,I&2?Box1.Max.Y:Box1.Min.Y,I&4?Box1.Max.Z:FMath::Max(Box1.Min.Z,0.))),P[I]);
			if (bAll) for (int32 I=0;I<8;I++) for (int32 Bit:{1,2,4}) if (!(I&Bit)) Pen.Line(P[I],P[I|Bit],Fat,V,V);
		}
	}
	void Draw()
	{
		const bool bPlacing=Game.Preview.IsValid()&&!Game.Preview->IsHidden();
		if (Game.Ports.IsEmpty()&&!bPlacing&&!Game.bBend&&!(Game.Building=="Wire"&&Game.StartId)) return;
		if (bPlacing) {Placed();return;}
		Hot=Game.Ports.IsValidIndex(Game.PortHot)?&Game.Ports[Game.PortHot]:nullptr;
		const int32* Begun=Game.StartId?S->Index.Find(Game.StartId):nullptr;
		From=Begun&&S->Units.IsValidIndex(*Begun)?&S->Units[*Begun]:nullptr;
		if (bWire&&From) {Game.FindReach(*From);Around(*From,false);}
		// The box round the machine that would be taken: which one it is, when it stands behind another. And in red round the one that is in the way.
		const int32* Stops=Game.Led.bOk&&Game.Led.MetBy?S->Index.Find(Game.Led.MetBy):nullptr;
		Barring=Stops?*Stops:-1;
		if (Hot) Edges(Hot->At,FGXPen::Faint(GXPortLook::White,.32f),1.3);
		if (Barring>=0) Edges(Barring,FGXPen::Faint(GXC::HoloBad,.95f),2.4);
		Nearest();
		if (From&&Game.Led.bOk) Path();
		Signs();
		if (!bOnScreen&&Closest&&!Game.bBend) Elsewhere();
		Pen.Flush();
		if (Hot&&S->Units.IsValidIndex(Hot->At))
		{
			FVector2D At;
			// The word alone: whose it is and how far, the bar below says.
			if (Flat(Hot->Pos,At)) Say(bWire?GX("Yuva","Socket","Priz"):Hot->Out?GX("Çıxış","Output","Çıkış"):GX("Giriş","Input","Giriş"),At-FVector2D(0,64),GXPortLook::White,.92f);
		}
	}
	void Placed() // a machine about to be set down shows its own, so that it can be turned to the others first
	{
		const auto* D=S->Def(Game.Building);
		if (!D) return;
		FGXUnit New;
		New.Kind=Game.Building;New.Pos=Game.Placement;New.Yaw=Game.Yaw;New.Big=Game.Shape(Game.Building)!=Game.Building;
		if (D->Power!=0||UGenesisSave::Crate(Game.Building)||Game.Building=="Tank")
			for (const bool bPipe:{false,true}) for (const bool bOut:{true,false})
				if (!(bPipe&&UGenesisSave::Store(Game.Building))&&(bOut?S->Gives(New,bPipe):S->Takes(New,bPipe))) for (int32 N:Game.Doors(New,bOut,bPipe))
				{
					FVector Way;
					const FVector At=Game.Gate(New,bOut,N,Way);
					Arrow(At,Way,bOut,FGXPen::Faint(bOut?GXC::Copper:GXPortLook::In,.85f),1);
				}
		if (D->Power!=0||UGenesisSave::Grid(Game.Building))
		{
			Game.FindReach(New);Around(New,true);
			if (FVector2D P;Flat(Game.Hook(New),P)) Spark(P,11,GXPortLook::Wire);
		}
		Pen.Flush();
	}
	void Nearest()
	{
		for (const auto& P:Game.Ports) if (P.Fits)
		{
			FVector2D At;
			bOnScreen|=Flat(P.Pos,At)&&At.X>0&&At.X<W&&At.Y>0&&At.Y<1080;
			if (const double D=FVector::DistSquared(P.Pos,Eye);D<Near1) {Near1=D;Closest=&P;}
		}
	}
	// The way it would take. The belt itself stands there as a preview (LayGhost); the line shows it through what is before it.
	void Path()
	{
		const FLinearColor Tint=bWire?GXPortLook::Path:Game.Led.Met.IsEmpty()?GXC::HoloFits:GXC::HoloBad,V=FGXPen::Faint(Tint,!Game.Led.bSure?.3f:bWire?.95f:.5f);
		// Its posts, and the one a click would set.
		auto Upright=[&](const FVector& Top,double Down)
		{
			FVector2D A,B;
			if (Flat(Top,A)&&Flat(Top-FVector(0,0,Down),B)) {Pen.Line(A,B,2,V,V);Pen.Disc(A,4,Tint);Pen.Disc(B,3,Tint);}
		};
		for (const FVector& P:Game.BeltPosts) Upright(P,FMath::Max(0.,Game.Under(P)));
		if (Game.bBend)
		{
			Upright(Game.BendAt,62+Game.BeltUp);
			if (FVector2D P;Game.bBendEnd&&Flat(Game.BendAt,P)) Say(GX("Burada bitir","End it here","Burada bitir"),P-FVector2D(0,46),GXPortLook::White,.92f);
		}
		if (bWire||!Game.Led.bSure) for (int32 I=1;I<Game.Led.Line.Num();I++) {FVector2D A,B;if (Flat(Game.Led.Line[I-1],A)&&Flat(Game.Led.Line[I],B)) Pen.Line(A,B,Game.Led.bSure?3.:2.,V,V);}
		else
		{
			// Small arrows that move slowly the way the goods will.
			constexpr double Apart=90;
			double Next=FMath::Fmod(C->GetWorld()->GetTimeSeconds()*55.,Apart);
			const FLinearColor Lit=FGXPen::Faint(Tint,.9f);
			for (int32 I=1;I<Game.Led.Line.Num();I++)
			{
				const FVector A=Game.Led.Line[I-1],Off=Game.Led.Line[I]-A;
				const double Long=Off.Size();
				if (Long<.01) continue;
				const FVector Go=Off/Long,Across=FMath::Abs(Go.Z)>.9?Game.Led.WayB:FVector::CrossProduct(FVector::UpVector,Go).GetSafeNormal();
				for (;Next<Long;Next+=Apart)
				{
					const FVector Tip=A+Go*(Next+9)+FVector(0,0,3);
					if (FVector::DistSquared(Tip,Eye)>2200.*2200) continue;
					for (const double Side:{-1.,1.}) Face(Tip,Tip-Go*7,Tip-Go*20+Across*Side*13,Tip-Go*13+Across*Side*13,Lit);
				}
				Next-=Long;
			}
		}
		// The end that was chosen first keeps the colour of what it is.
		FVector2D P;
		if (Flat(Game.Led.First,P)) {if (bWire) Spark(P,14,GXPortLook::Wire);else Sign(P,Game.Led.First,Game.Led.FirstWay,Game.Led.bOut,Game.Led.bOut?GXC::Copper:GXPortLook::In,18);}
	}
	void Signs()
	{
		// Signs in full only at the machine that is aimed at and at the two nearest; the others are dots, or they would run together.
		int32 Full1[2]={-1,-1};
		{
			double Off[2]={1e18,1e18};
			for (const auto& P:Game.Ports)
			{
				if (!P.Open||(From&&!P.Fits)||(Hot&&P.At==Hot->At)||P.At==Barring) continue;
				const double D=FVector::DistSquared(S->Units[P.At].Pos,Eye);
				if (P.At==Full1[0]||P.At==Full1[1]) continue;
				if (D<Off[0]) {Off[1]=Off[0];Full1[1]=Full1[0];Off[0]=D;Full1[0]=P.At;}
				else if (D<Off[1]) {Off[1]=D;Full1[1]=P.At;}
			}
		}
		TArray<FVector2D,TInlineAllocator<16>> Drawn;
		if (FVector2D At;Hot&&Flat(Hot->Pos,At)) Drawn.Add(At); // nothing may cover the one a click would take
		for (const auto& P:Game.Ports)
		{
			if (From&&S->Units.IsValidIndex(P.At)&&S->Units[P.At].Id==Game.StartId) continue;
			if (From&&!P.Fits&&P.Open) continue; // it has nothing to do with what was begun
			if (P.At==Barring) continue; // nor is that one aimed at
			FVector2D At;
			if (!Flat(P.Pos,At)) continue;
			const bool bHot=&P==Hot;
			const FLinearColor Own=bWire?GXPortLook::Wire:P.Out?GXC::Copper:GXPortLook::In;
			const FLinearColor V=!P.Open?FGXPen::Faint(GXC::Muted,.5f):FGXPen::Faint(Own,bHot?1.f:.75f+.2f*Beat);
			const double Far=FVector::Dist(P.Pos,Eye),Size=Grown1(P.Pos)*(bHot?1.25:1);
			const double R=FMath::Clamp(11000/FMath::Max(Far,1.),13.,21.)*(bHot?1.25:1);
			const bool bFull=P.Open&&(bHot||(((Hot&&P.At==Hot->At)||P.At==Full1[0]||P.At==Full1[1])&&!Drawn.ContainsByPredicate([&](const FVector2D& Q){return (Q-At).Size()<R*2.1+(Hot?6:0);})));
			if (bFull)
			{
				Drawn.Add(At);
				if (bWire) Spark(At,R,V);
				else {if (bHot) Arrow(P.Pos,P.Way,P.Out,FGXPen::Faint(V,.6f),Size);Sign(At,P.Pos,P.Way,P.Out,V,R);}
			}
			else if (!P.Open||P.Out||bWire) Pen.Disc(At,P.Open?6:4,V);
			else Pen.Ring(At,6.5,2.2,V);
			if (bHot) Pen.Ring(At,29+3*Beat,2.4,GXPortLook::White);
		}
	}
	// All that fit are out of sight: a mark at the edge of the view tells where to turn.
	void Elsewhere()
	{
		const FVector V=C->Camera->GetComponentRotation().UnrotateVector(Closest->Pos-Eye);
		const double A=FMath::Atan2(-V.Z,V.Y);
		const FVector2D At=FVector2D(W/2,540)+FVector2D(FMath::Cos(A)*FMath::Min(W/2-120.,760.),FMath::Sin(A)*330);
		const FLinearColor Tint=bWire?GXPortLook::Wire:Closest->Out?GXC::Copper:GXPortLook::In;
		Pen.Tri(FGXPen::Round(At,20,A),FGXPen::Round(At,16,A+2.3),FGXPen::Round(At,16,A-2.3),Tint,Tint,Tint);
		Pen.Flush();
		Say(FString::Printf(TEXT("%d m"),FMath::RoundToInt32(FMath::Sqrt(Near1)/100)),At+FVector2D(0,24),Tint,.8f);
	}
};
void UGenesisSession::DrawPorts(AWWHUD& H,float W,float K) {FGXPortSigns(*this,H,W,K).Draw();}
void UGenesisSession::DrawFull(AWWHUD& H,float K)
{
	const FVector Eye=C->Camera->GetComponentLocation();
	for (int32 I:S->Machines)
	{
		if (!S->Units.IsValidIndex(I)) continue;
		const auto& U=S->Units[I];
		if (!UGenesisSave::Store(U.Kind)||FVector::DistSquared(U.Pos,Eye)>1500.*1500||!S->Full(U,NAME_None)) continue;
		const FVector P=H.Project(U.Pos+FVector(0,0,U.Kind=="Container"?275:165));
		if (P.Z<=0) continue;
		const FString Word=GX("Dolu","Full","Dolu")+FString::Printf(TEXT("   %d"),UGenesisSave::Capacity(U.Kind));
		const float X=P.X/K,Y=P.Y/K,Wide=FGXPaint(H,H.Canvas->ClipX/K,K).Long(Word,20,TEXT("SemiBold"))+28;
		H.DrawRect(GXC::Ink,(X-Wide/2)*K,(Y-17)*K,Wide*K,34*K);
		H.DrawRect(GXC::Red,(X-Wide/2)*K,(Y-17)*K,3*K,34*K);
		FGXPaint(H,H.Canvas->ClipX/K,K).Write(Word,X-Wide/2+16,Y,20,GXC::Red,TEXT("SemiBold"));
	}
}
// dev: part of -gxeratest. A miner, a smelter and a chest in a row, found by the aim from the side where their gates are hidden.
void UGenesisSession::PortTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS PORTS ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS PORTS FAIL: %s"),What);}};
	const FVector WasAim=Aim;
	const FName Was=Building;const int32 WasStart=StartId,WasUnit=Unit,WasGate=StartGate;const bool bWasOut=StartOut;
	const auto Pack=C->Inventory->GetStacks();
	const FVector WasPlace=Placement;const float WasYaw=Yaw;
	const FVector Home=Land(C->GetActorLocation()+FVector(-600,2600,0));
	const int32 Row=S->Units.Num(),Tied=S->Links.Num();
	AddUnit("Miner",Home,0);AddUnit("Smelter",Home+FVector(700,0,0),0);AddUnit("Chest",Home+FVector(1400,0,0),0);AddUnit("Windmill",Home+FVector(0,900,0),0);
	S->Units[Row].Ore="IronOre";
	auto Id=[&](int32 I){return S->Units[Row+I].Id;};
	auto Look1=[&](FVector Eye,FVector At){Unit=-1;AimPort(Eye,(At-Eye).GetSafeNormal());return PortHot>=0?&Ports[PortHot]:nullptr;};
	FVector Way;
	Building="Belt";StartId=0;StartGate=-1;StartOut=true;
	const FGXPort* P=Look1(Home+FVector(-500,0,170),Gate(S->Units[Row],true,0,Way));
	Expect(P&&P->At==Row&&P->Out,TEXT("the mouth of a miner is found through the miner"));
	Expect(!Ports.ContainsByPredicate([&](const FGXPort& X){return X.At==Row&&!X.Out;})&&!Ports.ContainsByPredicate([&](const FGXPort& X){return X.At==Row+3;}),TEXT("a miner has no input, a turbine no belt"));
	StartId=Id(0);StartGate=0;
	P=Look1(Home+FVector(350,-400,170),Gate(S->Units[Row+1],false,1,Way));
	Expect(P&&P->At==Row+1&&!P->Out&&P->N==1,TEXT("the input that is aimed at, of the three of a smelter"));
	Expect(!Ports.ContainsByPredicate([](const FGXPort& X){return X.Fits&&X.Out;}),TEXT("a belt from a miner ends only in inputs"));
	AddLink(Id(0),Id(1),"Belt",0,1);
	Expect(S->Links.Last().In==1&&Lines.Last().Path.Num()>2&&Lines.Last().Path[0].X<Gate(S->Units[Row],true,0,Way).X-1,TEXT("it lies in that input, and begins inside the mouth"));
	{
		FVector WayA,WayB;
		const FVector P0=Gate(S->Units[Row],true,0,WayA),P1=Gate(S->Units[Row+2],false,0,WayB);
		Expect(!InTheWay(Route(P0,WayA,P1,WayB,false),Id(0),Id(2)).IsEmpty(),TEXT("a belt through the smelter is told so"));
	}
	// Begun at the chest, it still runs from the smelter to the chest.
	StartId=Id(2);StartOut=true;StartGate=-1;
	P=Look1(Home+FVector(1050,-400,170),Gate(S->Units[Row+1],true,0,Way));
	Expect(P&&P->At==Row+2-1&&!P->Out,TEXT("a chest gives to a smelter when it was begun at its output"));
	StartOut=false;StartGate=0;
	P=Look1(Home+FVector(1050,-400,170),Gate(S->Units[Row+1],true,0,Way));
	Expect(P&&P->At==Row+1&&P->Out,TEXT("and takes from it when it was begun at its input"));
	Expect(!S->Sends(S->Units[Row+2],S->Units[Row],false)&&S->Sends(S->Units[Row],S->Units[Row+2],false),TEXT("from miner to chest and never back"));
	// A belt of an older save that was laid the wrong way round is turned.
	S->Links.AddDefaulted();
	{auto& L=S->Links.Last();L.From=Id(2);L.To=Id(0);L.Kind="Belt";S->Links[Tied].From=Id(3);S->Mend();Expect(L.From==Id(0)&&L.To==Id(2),TEXT("a belt from chest to miner is turned round"));S->Links[Tied].From=Id(0);}
	S->Links.Pop();S->Connect();
	// Led over two posts, the second one high, into the one mouth of a container.
	AddUnit("Container",Home+FVector(2400,-900,0),0);
	{
		const auto& Box1=S->Units[Row+4];
		Expect(Doors(Box1,false,false).Num()==1&&Doors(Box1,true,false).Num()==1&&UGenesisSave::Capacity("Container")>UGenesisSave::ChestRoom,TEXT("a container has one way in and one out, and holds more"));
		const TArray<FVector> Over={Home+FVector(1100,-500,62),Home+FVector(1700,-900,262)};
		AddLink(Id(1),Id(4),"Belt",-1,-1,Over);
		const auto& Path=Lines.Last().Path;
		double Off[2]={1e9,1e9},Sharp=1;
		for (int32 I=0;I<Path.Num();I++)
		{
			for (int32 J:{0,1}) Off[J]=FMath::Min(Off[J],FVector::Dist(Path[I],Over[J]));
			if (I>1) {const FVector A=Path[I-1]-Path[I-2],B=Path[I]-Path[I-1];if (A.SizeSquared()>1&&B.SizeSquared()>1) Sharp=FMath::Min(Sharp,A.GetSafeNormal()|B.GetSafeNormal());}
		}
		Expect(Off[0]<1&&Off[1]<1,TEXT("a belt runs over its posts"));
		Expect(Sharp>.86,TEXT("in one bow, without a corner"));
		Expect(Path.Last().X>Home.X+2400-197&&Path.Last().X<Home.X+2400-150,TEXT("and ends inside the container"));
	}
	// How a belt turns by itself.
	{
		FVector To(400,60,0);float Turned=0;
		Snap(FVector::ZeroVector,FVector(1,0,0),1,To,Turned);
		Expect(FMath::Abs(To.Y)<.01&&FMath::Abs(Turned)<.01,TEXT("nearly straight on is straight on"));
		To=FVector(600,-300,0);Snap(FVector::ZeroVector,FVector(1,0,0),1,To,Turned);
		Expect(FMath::Abs(Turned+45)<.01&&FMath::Abs(To.Y+300)<.01,TEXT("a post aside is met at 45 degrees, where it was wanted"));
		To=FVector(600,-300,0);Snap(FVector::ZeroVector,FVector(1,0,0),2,To,Turned);
		Expect(FMath::Abs(Turned+90)<.01,TEXT("or at 90, where only that is asked for"));
		To=FVector(300,500,0);Snap(FVector::ZeroVector,FVector(1,0,0),1,To,Turned);
		Expect(FMath::Abs(Turned-90)<.01,TEXT("and far aside at 90"));
		for (const int32 Form:{1,2}) for (const FVector& End:{FVector(1200,500,62),FVector(900,900,262),FVector(-300,700,62),FVector(500,-160,62)}) for (const float Face:{0.f,90.f,180.f,-45.f})
		{
			FGXLay Lay;Lay.Forms={Form};
			const FVector WayB=FRotator(0,Face,0).Vector();
			const auto Line=Route(FVector(0,0,62),FVector(1,0,0),End,WayB,false,Lay);
			double Sharp=1,Rough=0;
			for (int32 I=2;I<Line.Num();I++)
			{
				const FVector A=Line[I-1]-Line[I-2],B=Line[I]-Line[I-1];
				if (A.SizeSquared2D()<1||B.SizeSquared2D()<1) continue;
				Sharp=FMath::Min(Sharp,A.GetSafeNormal2D()|B.GetSafeNormal2D());
				if (FMath::Abs(B.Z)>1) Rough=FMath::Max(Rough,1-(A.GetSafeNormal2D()|B.GetSafeNormal2D()));
			}
			if (FVector::Dist(Line[0],FVector(0,0,62))<1&&FVector::Dist(Line.Last(),End)<1&&Sharp>.98&&Rough<.0001) continue;
			UE_LOG(LogTemp,Error,TEXT("GENESIS PORTS FAIL: form %d to %s facing %.0f: sharp %.3f, turns on a slope %.4f"),Form,*End.ToCompactString(),Face,Sharp,Rough);
		}
	}
	// It ends in the open, is carried on from there, and is one belt then. A splitter goes into the middle of it.
	if (S->Def("BeltEnd"))
	{
		AddUnit("Miner",Home+FVector(0,-3000,0),0);AddUnit("Chest",Home+FVector(1600,-3000,0),0);
		const int32 From=S->Units[Row+5].Id,Box1=S->Units[Row+6].Id,Belts=S->Links.Num();
		S->Units[Row+5].Ore="IronOre";
		AddUnit("BeltEnd",Home+FVector(800,-3000,0),0);
		const int32 End=S->Units.Last().Id;
		FGXLay Lay;Lay.Forms={1};
		Join(From,End,"Belt",0,0,Lay);
		Expect(S->Links.Num()==Belts+1&&S->Gives(S->Units[S->Index[End]],false)&&!S->Takes(S->Units[S->Index[End]],false),TEXT("a belt ends in the open and can be carried on"));
		Expect(S->Sends(S->Units[S->Index[End]],S->Units[S->Index[Box1]],false)&&!S->Sends(S->Units[S->Index[End]],S->Units[S->Index[From]],false),TEXT("to the chest, and not back to its own miner"));
		S->Links.Last().Load={{"IronOre",300.f}};
		Join(End,Box1,"Belt",0,0,Lay);
		Expect(S->Links.Num()==Belts+1&&!S->Index.Contains(End)&&S->Links.Last().From==From&&S->Links.Last().To==Box1&&S->Links.Last().Via.Num()==1&&S->Links.Last().Forms.Num()==2&&S->Links.Last().Load.Num()==1,TEXT("the two are one belt over the post, and the ore is still on it"));
		{
			auto& V=Lines.Last();
			const FVector Foot=Home+FVector(1100,-3000,62);
			FHitResult Under1;
			const bool bHolds=C->GetWorld()->SweepSingleByChannel(Under1,Foot+FVector(0,0,150),Foot-FVector(0,0,40),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(30),FCollisionQueryParams(NAME_None,false,C));
			const float Was1=V.Pace;
			V.Pace=220;const FVector Shift=Carried(Under1.GetComponent(),Foot,.5f);
			V.Pace=0;const FVector Rest1=Carried(Under1.GetComponent(),Foot,.5f);
			V.Pace=Was1;
			Expect(bHolds&&FMath::Abs(Under1.ImpactPoint.Z-Foot.Z)<1&&Shift.Equals(FVector(110,0,0),1)&&Rest1.IsZero(),TEXT("one stands on a belt, and it takes them along while it runs"));
		}
		C->Inventory->Add("Plate",20);C->Inventory->Add("Plank",20);
		const FVector Eye1=Home+FVector(1100,-3300,250);
		Building="Splitter";
		const bool bFound=AimCut(Eye1,(Home+FVector(1100,-3000,62)-Eye1).GetSafeNormal(),1000);
		Expect(bFound&&FVector::Dist(Placement,Home+FVector(1100,-3000,0))<15&&FMath::Abs(Yaw)<1,TEXT("a splitter finds the belt that is looked at"));
		if (bFound&&PlaceCut())
		{
			const auto &One=S->Links[S->Links.Num()-2],&Two=S->Links.Last();
			Expect(S->Links.Num()==Belts+2&&One.From==From&&Two.To==Box1&&One.To==Two.From&&One.Via.Num()==1&&Two.Via.IsEmpty()&&One.Load.Num()==1&&FMath::Abs(One.Length+Two.Length+136-1492)<40,TEXT("and cuts it in two, with the ore on the right one"));
		}
		while (S->Units.Num()>Row+5) {Unit=S->Units.Num()-1;Remove();}
		Pending=NAME_None;Action=0;
	}
	Building="Belt";StartId=Id(0);StartOut=true;StartGate=0;Focus=Bodies[Row].Body.Get();Pickup=-1;Unit=-1;Aim=Home+FVector(500,-600,0);BeltUp=100;
	AimBend(Home+FVector(200,-300,170));
	Expect(bBend&&FMath::Abs(BendAt.Z-Aim.Z-162)<1,TEXT("a post is offered on the ground, as high as the wheel says"));
	P=Look1(Home+FVector(200,-300,170),Home+FVector(-2000,-2600,0)); // every end that fits is behind him: this closed the game in 0.9.3 b7
	Expect(!P&&bBend&&Led.bSure,TEXT("and also where no end that fits lies ahead"));
	BeltUp=0;bBend=false;
	Building="Wire";StartId=0;
	P=Look1(Home+FVector(-300,-300,170),Socket(S->Units[Row]));
	Expect(P&&P->At==Row,TEXT("the socket of a miner is found through the miner"));
	StartId=Id(0);
	P=Look1(Home+FVector(-300,300,170),Socket(S->Units[Row+3]));
	Expect(P&&P->At==Row+3,TEXT("and then that of the turbine"));
	{
		// What a pole in the hand would reach: a free one, one too far, and one with every socket taken.
		const int32 At0=S->Units.Num();
		const FVector There=Home+FVector(30000,0,0);
		AddUnit("Pole",There+FVector(1400,0,0),0);AddUnit("Pole",There+FVector(0,3400,0),0);AddUnit("Switch",There+FVector(-900,0,0),0);
		AddUnit("Lamp",There+FVector(-1000,300,0),0);AddUnit("Lamp",There+FVector(-1000,-300,0),0);
		AddLink(S->Units[At0+2].Id,S->Units[At0+3].Id,"Wire");AddLink(S->Units[At0+2].Id,S->Units[At0+4].Id,"Wire");
		FGXUnit Held;Held.Kind="Pole";Held.Pos=There;
		ReachAt=-1;FindReach(Held);
		auto Its=[&](int32 N){return InReach.FindByPredicate([&](const FGXReached& X){return X.At==At0+N;});};
		Expect(Its(0)&&(Its(0)->How==EGXWired::Fits||Its(0)->How==EGXWired::Barred)&&FMath::Abs(Its(0)->Long-1400)<1,TEXT("a pole in the hand is told what its cable reaches"));
		Expect(Its(1)&&Its(1)->How==EGXWired::Far&&Its(1)->Most==3000,TEXT("and what is four metres too far"));
		Expect(Its(2)&&Its(2)->How==EGXWired::Full,TEXT("and where no socket is free"));
		Held.Kind="Tower";ReachAt=-1;FindReach(Held);
		Expect(Its(1)&&Its(1)->How==EGXWired::Far,TEXT("a tower's cable to a pole is no longer than a pole's"));
		ReachAt=-1;InReach.Reset();
		while (S->Units.Num()>At0) {Unit=S->Units.Num()-1;Remove();}
	}
	{
		FGXLink L;L.Kind="Belt";L.Length=300;
		const bool bEmpty=UGenesisSave::Moves(L);
		L.Load={{"Stone",300.f},{"Stone",190.f}};const bool bQueue=UGenesisSave::Moves(L);
		L.Load[1].At=100;
		Expect(bEmpty&&!bQueue&&UGenesisSave::Moves(L),TEXT("the rubber stands when all on it queues"));
	}
	Building=NAME_None;StartId=0;
	while (S->Units.Num()>Row) {Unit=S->Units.Num()-1;Remove();}
	Expect(S->Links.Num()==Tied&&Lines.Num()==Tied,TEXT("all taken down again"));
	WreckTest();
	C->Inventory->SetStacks(Pack);
	Building=Was;StartId=WasStart;Unit=WasUnit;StartGate=WasGate;StartOut=bWasOut;Ports.Reset();PortHot=-1;Aim=WasAim;Focus=nullptr;Placement=WasPlace;Yaw=WasYaw;CutLink=-1;
#endif
}
#undef GX

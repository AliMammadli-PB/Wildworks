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
	const FLinearColor In=GXC::Hex(0x5FB4E0),Wire=GXC::Hex(0xF2CF4A),White=GXC::Hex(0xF2F5F4);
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
			const double Long1=From&&From->Kind=="Tower"&&U.Kind=="Tower"?10000:3000;
			Ports.Add({I,true,0,Socket(U),FVector::UpVector,bOpen,bOpen&&!bFirst&&!Tied.Contains(U.Id)&&(!From||FVector::Dist(From->Pos,U.Pos)<=Long1)});
			continue;
		}
		if (KW==0&&!UGenesisSave::Crate(U.Kind)&&U.Kind!="Tank") continue;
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
	if (!StartId||!UGenesisSave::Laid(Building)) BeltPosts.Reset();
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
	else if (!bKnown&&Least<(!StartId?.12:bBend&&FVector::Dist(Ports[Best].Pos,Eye)>FVector::Dist(BendAt,Eye)+300?.06:.24)) PortHot=Best; // a machine that is looked at and does not fit keeps the click, and says why
	if (PortHot>=0) {Unit=Ports[PortHot].At;bBend=false;}
}
// The ground or a deck that is looked at while a belt is being led: a post would stand there.
void UGenesisSession::AimBend(FVector Eye)
{
	bBend=false;
	if (!StartId||!UGenesisSave::Laid(Building)||!Focus.IsValid()||Cast<AWWResourceNode>(Focus.Get())||Pickup>=0) return;
	if (const auto* On=Target();On&&On->Kind!="Platform"&&On->Kind!="Ramp"&&On->Kind!="Base"&&On->Kind!="Floor") return;
	if (FVector::DistSquared(Aim,Eye)>1100.*1100) return;
	bBend=true;BendAt=Aim+FVector(0,0,62+BeltUp);
}

void UGenesisSession::DrawPorts(AWWHUD& H,float W,float K)
{
	const bool bPlacing=Preview.IsValid()&&!Preview->IsHidden();
	if (Ports.IsEmpty()&&!bPlacing&&!bBend) return;
	const FVector Eye=C->Camera->GetComponentLocation();
	const float Beat=.5f+.5f*FMath::Sin(C->GetWorld()->GetTimeSeconds()*5);
	FGXPen Pen{H.Canvas->Canvas,K,{}};
	auto Flat=[&](const FVector& P,FVector2D& Out){const FVector V=H.Project(P);Out=FVector2D(V.X/K,V.Y/K);return V.Z>0;};
	auto Say=[&](const FString& V,FVector2D At,const FLinearColor& Tint,float Size){H.Text(V,At.X-V.Len()*4.6f*Size,At.Y,Tint,Size);};
	// Four corners in the world, where all of them are before the eye.
	auto Face=[&](const FVector& A,const FVector& B,const FVector& D,const FVector& E,const FLinearColor& V)
	{
		FVector2D P[4];
		if (Flat(A,P[0])&&Flat(B,P[1])&&Flat(D,P[2])&&Flat(E,P[3])) Pen.Quad(P[0],P[1],P[2],P[3],V,V);
	};
	// Out: the arrow stands before the gate and points away. In: it points at the gate, and a bar across it marks the mouth.
	auto Arrow=[&](const FVector& At,const FVector& Way,bool bOut,const FLinearColor& V,double Size)
	{
		const FVector Side=FVector::CrossProduct(FVector::UpVector,Way).GetSafeNormal();
		const FVector Tail=bOut?At+Way*8*Size:At-Way*70*Size,Neck=Tail+Way*32*Size,Tip=Tail+Way*62*Size;
		Face(Tail-Side*9*Size,Tail+Side*9*Size,Neck+Side*9*Size,Neck-Side*9*Size,V);
		FVector2D P[3];
		if (Flat(Neck-Side*25*Size,P[0])&&Flat(Neck+Side*25*Size,P[1])&&Flat(Tip,P[2])) Pen.Tri(P[0],P[1],P[2],V,V,V);
		if (!bOut) Face(At-Side*32*Size-Way*5*Size,At+Side*32*Size-Way*5*Size,At+Side*32*Size,At-Side*32*Size,V);
	};
	auto Spark=[&](FVector2D At,double R,const FLinearColor& V)
	{
		Pen.Ring(At,R,FMath::Max(1.6,R*.16),V);
		const FVector2D A=At+FVector2D(.16,-.6)*R,B=At+FVector2D(-.28,.08)*R,D=At+FVector2D(.28,-.06)*R,E=At+FVector2D(-.14,.6)*R;
		const double Fat=FMath::Max(1.6,R*.17);
		Pen.Line(A,B,Fat,V,V);Pen.Line(B,D,Fat,V,V);Pen.Line(D,E,Fat,V,V);
	};
	// A sign that always faces the eye, since an arrow that lies flat is a thin line from the side. Out: a full disc. In: an open ring with a bar the arrow runs against.
	auto Sign=[&](FVector2D At,const FVector& Pos,const FVector& Way,bool bOut,const FLinearColor& V,double R)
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
	};
	auto Grown1=[&](const FVector& At){return FMath::Clamp(FVector::Dist(At,Eye)/650,1.,2.2);}; // far ones are drawn larger than they are, or they could not be told apart

	// A machine about to be set down shows its own, so that it can be turned to the others first.
	if (bPlacing)
	{
		const auto* D=S->Def(Building);
		if (!D) return;
		FGXUnit New;
		New.Kind=Building;New.Pos=Placement;New.Yaw=Yaw;New.Big=Building=="Miner"&&Shape(Building)!=Building;
		if (D->Power!=0||UGenesisSave::Crate(Building)||Building=="Tank")
			for (const bool bPipe:{false,true}) for (const bool bOut:{true,false})
				if (!(bPipe&&UGenesisSave::Store(Building))&&(bOut?S->Gives(New,bPipe):S->Takes(New,bPipe))) for (int32 N:Doors(New,bOut,bPipe))
				{
					FVector Way;
					const FVector At=Gate(New,bOut,N,Way);
					Arrow(At,Way,bOut,FGXPen::Faint(bOut?GXC::Copper:GXPortLook::In,.85f),1);
				}
		FVector2D P;
		if ((D->Power!=0||UGenesisSave::Grid(Building))&&Flat(Socket(New),P)) Spark(P,11,GXPortLook::Wire);
		Pen.Flush();
		return;
	}

	const bool bWire=Building=="Wire";
	const auto* Hot=Ports.IsValidIndex(PortHot)?&Ports[PortHot]:nullptr;
	const int32* Begun=StartId?S->Index.Find(StartId):nullptr;
	const FGXUnit* From=Begun&&S->Units.IsValidIndex(*Begun)?&S->Units[*Begun]:nullptr;

	// The box round the machine that would be taken: which one it is, when it stands behind another.
	if (Hot&&Bodies.IsValidIndex(Hot->At)&&Bodies[Hot->At].Body.IsValid())
		if (const auto* M=Bodies[Hot->At].Body->GetStaticMeshComponent();M&&M->GetStaticMesh())
		{
			const FBox Box1=M->GetStaticMesh()->GetBoundingBox();
			const FTransform Where=M->GetComponentTransform();
			FVector2D P[8];bool bAll=true;
			for (int32 I=0;I<8;I++) bAll&=Flat(Where.TransformPosition(FVector(I&1?Box1.Max.X:Box1.Min.X,I&2?Box1.Max.Y:Box1.Min.Y,I&4?Box1.Max.Z:FMath::Max(Box1.Min.Z,0.))),P[I]);
			const FLinearColor V=FGXPen::Faint(GXPortLook::White,.32f);
			if (bAll) for (int32 I=0;I<8;I++) for (int32 Bit:{1,2,4}) if (!(I&Bit)) Pen.Line(P[I],P[I|Bit],1.3,V,V);
		}

	// The way it would take: to the one that is aimed at, or faintly to the nearest that fits.
	const FGXPort* Goal=Hot;
	bool bOnScreen=false;
	double Near1=1e18;
	const FGXPort* Closest=nullptr;
	for (const auto& P:Ports) if (P.Fits)
	{
		FVector2D At;
		bOnScreen|=Flat(P.Pos,At)&&At.X>0&&At.X<W&&At.Y>0&&At.Y<1080;
		if (const double D=FVector::DistSquared(P.Pos,Eye);D<Near1) {Near1=D;Closest=&P;}
	}
	if (!Goal&&!bBend) Goal=Closest;
	if (From&&(Goal||bBend))
	{
		const bool bOut=!bWire&&(Goal?!Goal->Out:StartOut&&S->Gives(*From,Building=="Pipe")); // does it leave the first end?
		const int32 N=bWire?0:FMath::Max(0,FreeGate(*From,bOut,Building=="Pipe",bOut==StartOut?StartGate:-1));
		FVector Way0=FVector::UpVector;
		const FVector At0=bWire?Socket(*From):Gate(*From,bOut,N,Way0);
		TArray<FVector> Via=BeltPosts;
		if (!bWire&&!bOut) Algo::Reverse(Via);
		const FVector End=Goal?Goal->Pos:BendAt,Before=BeltPosts.IsEmpty()?At0:BeltPosts.Last();
		const FVector EndWay=Goal?Goal->Way:(bOut?End-Before:Before-End).GetSafeNormal2D();
		const TArray<FVector> Line1=bWire||bOut?Route(At0,Way0,End,EndWay,bWire,Via):Route(End,EndWay,At0,Way0,false,Via);
		const FString Met=(Hot||bBend)&&!bWire&&UGenesisSave::Laid(Building)?InTheWay(Line1,From->Id,Goal?S->Units[Goal->At].Id:0):FString();
		if (!Met.IsEmpty()) Say(GX("Yolun üstündədir: ","In the way: ","Yolun üstünde: ")+Met,FVector2D(W/2,600),GXC::Red,1.f);
		const FLinearColor V=FGXPen::Faint(Met.IsEmpty()?GXC::Green:GXC::Red,Hot||bBend?.9f:.28f);
		// Its posts, and the one a click would set.
		auto Upright=[&](const FVector& Top,double Down,const FLinearColor& Tint)
		{
			FVector2D A,B;
			if (Flat(Top,A)&&Flat(Top-FVector(0,0,Down),B)) {Pen.Line(A,B,3,Tint,Tint);Pen.Disc(A,5,Tint);Pen.Disc(B,3,Tint);}
		};
		for (const FVector& P:BeltPosts) Upright(P,FMath::Max(0.,Under(P)),GXC::Green);
		if (!Goal) Upright(BendAt,62+BeltUp,GXPortLook::White);
		for (int32 I=1;I<Line1.Num();I++) {FVector2D A,B;if (Flat(Line1[I-1],A)&&Flat(Line1[I],B)) Pen.Line(A,B,Hot||bBend?3.4:2,V,V);}
		// The end that was chosen first.
		FVector2D P;
		if (Flat(At0,P)) {if (bWire) Spark(P,12,GXC::Green);else {Arrow(At0,Way0,bOut,GXC::Green,Grown1(At0));Pen.Disc(P,4,GXC::Green);}}
	}

	for (const auto& P:Ports)
	{
		if (From&&S->Units.IsValidIndex(P.At)&&S->Units[P.At].Id==StartId) continue;
		if (From&&!P.Fits&&P.Open) continue; // it has nothing to do with what was begun
		FVector2D At;
		if (!Flat(P.Pos,At)) continue;
		const bool bHot=&P==Hot;
		const FLinearColor Own=bWire?GXPortLook::Wire:P.Out?GXC::Copper:GXPortLook::In;
		const FLinearColor V=!P.Open?FGXPen::Faint(GXC::Muted,.5f):FGXPen::Faint(Own,bHot?1.f:.62f+.25f*Beat);
		const double Far=FVector::Dist(P.Pos,Eye),Size=Grown1(P.Pos)*(bHot?1.25:1);
		if (bWire) Spark(At,FMath::Clamp(11000/FMath::Max(Far,1.),12.,20.)*(bHot?1.35:1),V);
		else if (!P.Open) Pen.Disc(At,5,V);
		else {Arrow(P.Pos,P.Way,P.Out,FGXPen::Faint(V,.6f),Size);Sign(At,P.Pos,P.Way,P.Out,V,FMath::Clamp(11000/FMath::Max(Far,1.),13.,21.)*(bHot?1.25:1));}
		if (bHot) Pen.Ring(At,29+3*Beat,2.4,GXPortLook::White);
	}

	// All that fit are out of sight: a mark at the edge of the view tells where to turn.
	if (!bOnScreen&&Closest&&!bBend)
	{
		const FVector V=C->Camera->GetComponentRotation().UnrotateVector(Closest->Pos-Eye);
		const double A=FMath::Atan2(-V.Z,V.Y);
		const FVector2D At=FVector2D(W/2,540)+FVector2D(FMath::Cos(A)*FMath::Min(W/2-120.,760.),FMath::Sin(A)*330);
		const FLinearColor Tint=bWire?GXPortLook::Wire:Closest->Out?GXC::Copper:GXPortLook::In;
		Pen.Tri(FGXPen::Round(At,20,A),FGXPen::Round(At,16,A+2.3),FGXPen::Round(At,16,A-2.3),Tint,Tint,Tint);
		Pen.Flush();
		Say(FString::Printf(TEXT("%d m"),FMath::RoundToInt32(FMath::Sqrt(Near1)/100)),At+FVector2D(0,24),Tint,.8f);
	}
	Pen.Flush();
	if (Hot&&S->Units.IsValidIndex(Hot->At))
	{
		FVector2D At;
		const auto& U=S->Units[Hot->At];
		if (Flat(Hot->Pos,At))
		{
			const FString What=bWire?GX("YUVA","SOCKET","PRİZ"):Hot->Out?GX("ÇIXIŞ","OUTPUT","ÇIKIŞ"):GX("GİRİŞ","INPUT","GİRİŞ");
			Say(What+TEXT("   ")+Name(U.Kind),At-FVector2D(0,64),GXPortLook::White,.92f);
			if (From) Say(FString::Printf(TEXT("%.0f m"),FVector::Dist(From->Pos,U.Pos)/100),At+FVector2D(0,38),GXC::Muted,.8f);
		}
	}
}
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
	Building="Belt";StartId=Id(0);StartOut=true;StartGate=0;Focus=Bodies[Row].Body.Get();Pickup=-1;Unit=-1;Aim=Home+FVector(500,-600,0);BeltUp=100;
	AimBend(Home+FVector(200,-300,170));
	Expect(bBend&&FMath::Abs(BendAt.Z-Aim.Z-162)<1,TEXT("a post is offered on the ground, as high as the wheel says"));
	BeltUp=0;bBend=false;
	Building="Wire";StartId=0;
	P=Look1(Home+FVector(-300,-300,170),Socket(S->Units[Row]));
	Expect(P&&P->At==Row,TEXT("the socket of a miner is found through the miner"));
	StartId=Id(0);
	P=Look1(Home+FVector(-300,300,170),Socket(S->Units[Row+3]));
	Expect(P&&P->At==Row+3,TEXT("and then that of the turbine"));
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
	C->Inventory->SetStacks(Pack);
	Building=Was;StartId=WasStart;Unit=WasUnit;StartGate=WasGate;StartOut=bWasOut;Ports.Reset();PortHot=-1;Aim=WasAim;Focus=nullptr;
#endif
}
#undef GX

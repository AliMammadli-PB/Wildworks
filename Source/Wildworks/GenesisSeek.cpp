// The compass along the top of the screen, and the ring that asks what to look for. Design: Dizayner's design/axtaris-paneli/spec.md.
// The compass key held: a sign for every kind of thing around, by its bearing. The seek key held: a ring of all that is known, chosen with
// the mouse while the view holds still; the middle is everything. Afterwards the compass and a mark in the world show only what was chosen.
#include "GenesisSession.h"
#include "GenesisCoop.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWIsland.h"
#include "WWSettings.h"
#include "WWStream.h"
#include "WWText.h"
#include "CanvasItem.h"
#include "CanvasTypes.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture2D.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace
{
	using GXC::Hex;
	const FLinearColor SeekDark=Hex(0x101A22,.85f),SeekInk=Hex(0x0C151C,.90f),SeekCopper=Hex(0xEE8A4C),SeekFar=Hex(0xA9B8C0),SeekWarm=Hex(0xFFC39A),SeekWhite=Hex(0xF2F5F4);
	FLinearColor Dimmed(FLinearColor V,float A) {V.A*=A;return V;}

	/** Shapes with soft edges, in the HUD's own units. They are drawn when Flush is called: before a picture or a word that lies on them. */
	struct FGXPen
	{
		FCanvas* On;
		float K;
		TArray<FCanvasUVTri> All;
		void Tri(FVector2D A,FVector2D B,FVector2D D,const FLinearColor& Ca,const FLinearColor& Cb,const FLinearColor& Cd)
		{
			auto& T=All.AddDefaulted_GetRef();
			T.V0_Pos=A*K;T.V1_Pos=B*K;T.V2_Pos=D*K;T.V0_Color=Ca;T.V1_Color=Cb;T.V2_Color=Cd;
			T.V0_UV=T.V1_UV=T.V2_UV=FVector2D(.5,.5);
		}
		void Quad(FVector2D A,FVector2D B,FVector2D D,FVector2D E,const FLinearColor& Cab,const FLinearColor& Cde) {Tri(A,B,D,Cab,Cab,Cde);Tri(A,D,E,Cab,Cde,Cde);}
		static FVector2D Round(FVector2D At,double R,double A) {return At+FVector2D(FMath::Cos(A),FMath::Sin(A))*R;}
		/** From R0 to R1 and from A0 to A1 (radians, clockwise from the right), Gap off both sides. */
		void Arc(FVector2D At,double R0,double R1,double A0,double A1,const FLinearColor& V,double Gap=0)
		{
			const double Soft=1.1/K;
			const FLinearColor None=Dimmed(V,0);
			const int32 N=FMath::Max(2,FMath::CeilToInt32((A1-A0)*FMath::Sqrt(R1*K)*.9));
			const bool bWhole=A1-A0>2*PI-.001;
			auto P=[&](double R,int32 I){const double In=bWhole||R<1?0:Gap/R;return Round(At,R,FMath::Lerp(A0+In,A1-In,double(I)/N));};
			for (int32 I=0;I<N;I++)
			{
				if (R0<=0) Tri(At,P(R1,I),P(R1,I+1),V,V,V);
				else {Quad(P(R0,I),P(R0,I+1),P(R1,I+1),P(R1,I),V,V);Quad(P(R0,I),P(R0,I+1),P(R0-Soft,I+1),P(R0-Soft,I),V,None);}
				Quad(P(R1,I),P(R1,I+1),P(R1+Soft,I+1),P(R1+Soft,I),V,None);
			}
			if (bWhole||R0<=0) return;
			for (int32 I:{0,N})
			{
				const FVector2D A=P(R0,I),B=P(R1,I),Away=FVector2D((B-A).Y,-(B-A).X).GetSafeNormal()*(I?-Soft:Soft);
				Quad(A,B,B+Away,A+Away,V,None);
			}
		}
		void Disc(FVector2D At,double R,const FLinearColor& V) {Arc(At,0,R,0,2*PI,V);}
		void Ring(FVector2D At,double R,double Wide,const FLinearColor& V) {Arc(At,R-Wide,R,0,2*PI,V);}
		void Line(FVector2D A,FVector2D B,double Wide,const FLinearColor& Ca,const FLinearColor& Cb)
		{
			const FVector2D S=FVector2D((B-A).Y,-(B-A).X).GetSafeNormal(),In=S*(Wide/2),Out=S*(Wide/2+1/K);
			auto Side=[&](FVector2D O,FVector2D I0,const FLinearColor& X,const FLinearColor& Y){Tri(A+I0,B+I0,B+O,X,Y,Dimmed(Y,0));Tri(A+I0,B+O,A+O,X,Dimmed(Y,0),Dimmed(X,0));};
			Tri(A-In,B-In,B+In,Ca,Cb,Cb);Tri(A-In,B+In,A+In,Ca,Cb,Ca);Side(Out,In,Ca,Cb);Side(-Out,-In,Ca,Cb);
		}
		void Flush()
		{
			if (All.IsEmpty()) return;
			FCanvasTriangleItem Item(All,GWhiteTexture);
			Item.BlendMode=SE_BLEND_Translucent;
			On->DrawItem(Item);
			All.Reset();
		}
	};
}

// ---- what there is to find
FLinearColor UGenesisSession::SeekTint(FName Kind) const
{
	const FString N=Kind.ToString();
	return N=="CopperOre"?Hex(0x3FB98C):N=="IronOre"?Hex(0xC9603A):N=="Coal"?Hex(0x8B95A0):N=="Clay"?Hex(0xD08455):N=="Stone"?Hex(0xB9B4A6):N=="Oil"?Hex(0x9A7BE0):N=="Quartz"?Hex(0xD9C7F0)
		:N=="Water"||N=="Stream"?Hex(0x5FB4E0):N=="Station"||N=="Signal"?Hex(0xF0A45A):N=="Side1"||N=="FirRing"?Hex(0x86B46A):N=="Truck"||N=="Boat"?Hex(0xE9C46A):N=="Mark"||N=="Bag"||N=="Berry"?Hex(0xFF6A55):Hex(0xE6DCCB);
}
TArray<UGenesisSession::FGXSpot> UGenesisSession::Spots() const
{
	TArray<FGXSpot> Out;
	const FVector Me=C->GetActorLocation();
	auto Put=[&](FName Kind,const FString& Label,FVector At,FName Sign,int32 Group,bool bRich=false){Out.Add({Kind,Label,At,Sign,Group,bRich});};
	for (const auto& D:Deposits) if (D.Key.IsNone()||S->Seen.Contains(D.Key)) Put(D.Item,DepositName(D.Item),D.Pos,NAME_None,0,D.Rich>1);
	if (const FVector* Near=NearClay()) Put("Clay",DepositName("Clay"),*Near,NAME_None,0); // by the water, as long as any is left there
	if (Station.IsValid()) Put("Station",Name("Station"),Station->GetActorLocation(),"Station",1);
	if (const auto* Isle=AWWIsland::Of(C)) for (int32 N=0;N<Isle->PlaceAt.Num();N++) if (const FName K=Isle->PlaceKind[N];S->Seen.Contains(K))
		Put(K,PlaceName(K),Isle->PlaceAt[N],K=="Peak"?"Peak":K=="LakeHouse"||K=="ReedHuts"||K=="IceStation"||K=="FilterHouse"?"House":K=="FirRing"?"Wood":K=="Plane"?"Plane":K=="Wreck"?"Boat":"Place",1);
	for (int32 N=0;N<S->Places.Num();N++) if (S->Places[N].Radius>0&&!S->Found.Contains(N)&&S->Signals(N)) Put("Signal",GX("Naməlum siqnal","Unknown signal","Bilinmeyen sinyal"),S->Places[N].Pos,"Signal",1); // what has been found needs no pointer
	for (int32 I=0;I<4;I++) if (!Marks[I].IsZero()&&(S->Sides&(1<<I))) Put(*FString::Printf(TEXT("Side%d"),I),SideName(I),Marks[I],I==1?"Wood":"Place",1);
	if (!Mud.IsEmpty()) Put("Water",GX("Su","Water","Su"),FVector(Mud[0]),"Water",1);
	if (const auto* Brook=AWWStream::Of(C,Me)) {double Across;const int32 I=Brook->Near(Me,Across);if (I>=0&&Across>500) Put("Stream",GX("Dərə","Stream","Dere"),FVector(Brook->Path[I]),"Stream",1);}
	if (FVector Bush;WantsBerries(Bush)) Put("Berry",Name("Berry"),Bush,NAME_None,1);
	for (const auto& Laid:NotesLaid) if (const auto* A=Laid.Get();A&&!S->Notes.Contains(A->Tags[1])&&FVector::DistSquared2D(A->GetActorLocation(),Me)<4500.*4500&&InMine(A->GetActorLocation())==InMine(Me))
	{
		const bool bChart=A->Tags[1]=="chart";
		Put(bChart?"Chart":"Note",bChart?GX("Xəritə","A chart","Harita"):GX("Qeyd","A note","Not"),A->GetActorLocation(),bChart?"Chart":"Note",1);
	}
	if (Mate.IsValid()) Put("Mate",FGXCoop::Get().Friend,Mate->GetActorLocation(),"Friends",2);
	if (Friends.IsValid()) Put("Friends",GX("Nigar və Rauf","Nigar and Rauf","Nigar ve Rauf"),Friends->GetActorLocation(),"Friends",2);
	if (Vessel.IsValid()&&!Aboard) Put("Boat",Name(S->Boat),Vessel->GetActorLocation(),"Boat",2);
	for (int32 N=0;N<S->Trucks.Num();N++) if (N!=Driving) Put("Truck",Name("Truck"),S->Trucks[N].Pos,"Truck",2);
	for (const auto& D:S->Drops) if (D.Kind=="Bag")
	{
		const FString Who=WhoseBag(D);
		Put("Bag",Who.IsEmpty()?GX("Çantan","Your bag","Çantan"):GX("Çanta: ","The bag of ","Çanta: ")+Who,D.Pos,"Bag",2);
	}
	for (const FVector& Pin:S->Pins) Put("Mark",GX("Sənin nişanın","Your mark","Senin işaretin"),Pin,"Mark",2);
	return Out;
}
double UGenesisSession::SeekEach() const {return 360./FMath::Max(SeekRing.Num(),6);} // few things: no sector wider than sixty degrees
bool UGenesisSession::Seeking() const {return bSeek&&FApp::GetCurrentTime()-SeekSeen<.15;}
// The mouse while the ring is open: it points, and the view stands still. In degrees the view would have turned, up is up.
void UGenesisSession::SeekPoint(FVector2D Turned)
{
	SeekAim+=FVector2D(Turned.X,-Turned.Y)*13;
	if (SeekAim.Size()>140) SeekAim=SeekAim.GetSafeNormal()*140;
	const FName Was=S->Seek;
	if (SeekAim.Size()<45||SeekRing.IsEmpty()) S->Seek=NAME_None;
	else
	{
		const double Each=SeekEach(),At=FMath::RadiansToDegrees(FMath::Atan2(SeekAim.X,-SeekAim.Y)); // 0 is up, clockwise
		const int32 Now=SeekRing.IndexOfByKey(Was),Next=FMath::Clamp(FMath::RoundToInt32((At<-Each/2?At+360:At)/Each),0,1000);
		if (Now<0||FMath::Abs(FMath::FindDeltaAngleDegrees(Now*Each,At))>Each/2+3) S->Seek=SeekRing.IsValidIndex(Next)?SeekRing[Next]:Now>=0?Was:NAME_None; // a little past the border, so that it doesn't flicker there
	}
	if (S->Seek!=Was) C->Sound(C->UiMove,.35f);
}

void UGenesisSession::DrawSeek(AWWHUD& H,float W,float K,bool bHeld)
{
	const FVector Me=C->GetActorLocation();
	const float Facing=C->GetControlRotation().Yaw,Dt=C->GetWorld()->GetDeltaSeconds();
	auto* Own=Cast<APlayerController>(C->GetController());
	FGXPen Pen{H.Canvas->Canvas,K,{}};
	// Px: the height of the letters' line as the design counts it. Align: 0 from X on, 1 round X, 2 up to X. Y is the middle of the line.
	auto Face=[&](float Px,bool bBold){return FSlateFontInfo(GEngine->GetLargeFont(),FMath::Max(8,FMath::RoundToInt32(Px*K*.75f)),bBold?"Bold":"Regular");};
	auto Long=[&](const FString& V,float Px,bool bBold){return float(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(V,Face(Px,bBold)).X)/K;};
	auto Write=[&](FString V,float X,float Y,float Px,const FLinearColor& Tint,int32 Align=1,bool bBold=false)
	{
		V=V.Replace(TEXT("\x018F"),TEXT("\x04D8"),ESearchCase::CaseSensitive); // the font has no capital schwa of ours, but its Cyrillic twin
		const FSlateFontInfo F=Face(Px,bBold);
		const FVector2D Box1=FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(V,F);
		FCanvasTextItem Item(FVector2D(FMath::RoundToDouble(X*K-Box1.X*Align*.5),FMath::RoundToDouble(Y*K-Box1.Y*.5)),FText::FromString(V),F,Tint);
		Item.EnableShadow(FLinearColor(0,0,0,.8f*Tint.A),FVector2D(1.5*K,1.5*K));
		H.Canvas->DrawItem(Item);
	};
	auto Sign=[&](const FGXSpot& P,FVector2D At,float Size,float A)
	{
		if (P.Sign.IsNone()) {Icon(H,P.Kind,At.X,At.Y,Size*.62f,K);return;}
		const FString File=FString::Printf(TEXT("Glyph_%s"),*P.Sign.ToString());
		if (!Icons.Contains(*File)) Icons.Add(*File,LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Genesis/UI/%s.%s"),*File,*File)));
		if (UTexture2D* Look=Icons[*File]) {const float Z=Size*.56f;H.DrawTexture(Look,(At.X-Z/2)*K,(At.Y-Z/2)*K,Z*K,Z*K,0,0,1,1,Dimmed(SeekWhite,A));}
	};
	auto Badge=[&](const FGXSpot& P,FVector2D At,float Size,float A)
	{
		Pen.Disc(At,Size/2,Dimmed(SeekDark,A));Pen.Ring(At,Size/2,2,Dimmed(SeekTint(P.Kind),A));Pen.Flush();
		Sign(P,At,Size,A);
	};
	auto Metres=[&](const FVector& At){return FString::Printf(TEXT("%d m"),FMath::RoundToInt32(FVector::Dist2D(At,Me)/100));};
	auto Turn=[&](const FVector& At){return FMath::FindDeltaAngleDegrees(Facing,float((At-Me).Rotation().Yaw));};

	TArray<FGXSpot> All=Spots();
	All.Sort([&](const FGXSpot& A,const FGXSpot& B){return FVector::DistSquared2D(A.At,Me)<FVector::DistSquared2D(B.At,Me);});

	// ---- the ring
	static const bool bShown=FParse::Param(FCommandLine::Get(),TEXT("gxseek")); // dev: the ring as if its key were held
	const bool bDown=(bShown||(Own&&Own->IsInputKeyDown(WWKey("Seek"))&&FSlateApplication::Get().IsActive()))&&!C->bBuild&&!IsModal()&&MapUp<=0&&NoteUp<=0;
	if (bDown&&!Seeking())
	{
		// The order is always the same, so that the hand learns it: beds, water, the camp, wood, other places, what is the player's own.
		SeekRing.Reset();SeekHeld=0;SeekAim=FVector2D::ZeroVector;
		for (const auto& P:All) SeekRing.AddUnique(P.Kind); // from the nearest on
		auto Group=[&](FName Kind){return All.FindByPredicate([&](const FGXSpot& P){return P.Kind==Kind;})->Group;};
		for (int32 I=SeekRing.Num()-1;I>=0&&SeekRing.Num()>14;I--) if (Group(SeekRing[I])==1&&SeekRing[I]!=S->Seek&&SeekRing[I]!="Water"&&SeekRing[I]!="Stream") SeekRing.RemoveAt(I); // no room for all: the farthest places are left out
		if (SeekRing.Num()>14) SeekRing.SetNum(14);
		static const FName First[]={"CopperOre","IronOre","Clay","Coal","Oil","Stone"},After[]={"Water","Stream","Station","Side1","FirRing"},Last[]={"Mate","Boat","Truck","Friends","Bag","Mark"};
		auto Place=[&](FName Kind)
		{
			for (int32 I=0;I<UE_ARRAY_COUNT(First);I++) if (First[I]==Kind) return I;
			for (int32 I=0;I<UE_ARRAY_COUNT(After);I++) if (After[I]==Kind) return 20+I;
			for (int32 I=0;I<UE_ARRAY_COUNT(Last);I++) if (Last[I]==Kind) return 40+I;
			return Group(Kind)==0?10:30;
		};
		SeekRing.Sort([&](const FName& A,const FName& B){const int32 X=Place(A),Z=Place(B);return X!=Z?X<Z:A.LexicalLess(B);});
		if (const int32 I=SeekRing.IndexOfByKey(S->Seek);I>=0) SeekAim=FGXPen::Round(FVector2D::ZeroVector,100,FMath::DegreesToRadians(SeekEach()*I)-PI/2); // a short tap changes nothing
		C->Sound(C->UiSelect,.3f);
	}
	bSeek=bDown;
	if (bDown) {SeekSeen=FApp::GetCurrentTime();SeekHeld+=Dt;S->Seen.AddUnique("SeekRing");}
	const FGXSpot* Goal=S->Seek.IsNone()?nullptr:All.FindByPredicate([&](const FGXSpot& P){return P.Kind==S->Seek;}); // the nearest of its kind

	// ---- the compass
	const float Half=bHeld?560:Goal?330:200,Y=bHeld?58:40,Room=65;
	{
		const FLinearColor Dark=Hex(0x0A1218,bHeld?.72f:.42f);
		const double Low=bHeld?230:150;
		for (int32 I=0;I<8;I++) {const float A=FMath::Square(1-I/8.f),B=FMath::Square(1-(I+1)/8.f);Pen.Quad({0,Low*I/8},{W,Low*I/8},{W,Low*(I+1)/8},{0,Low*(I+1)/8},Dimmed(Dark,A),Dimmed(Dark,B));}
	}
	const FLinearColor Thin=Hex(0xE8EEEC,.8f);
	auto Dim=[&](float X){return FMath::SmoothStep(0.f,.28f,1-FMath::Abs(X-W/2)/Half);};
	for (int32 I=0;I<12;I++) {const float A=W/2-Half+Half*I/6,B=A+Half/6;Pen.Line({A,Y},{B,Y},2,Dimmed(Thin,Dim(A)),Dimmed(Thin,Dim(B)));}
	for (int32 D=FMath::CeilToInt32((Facing-Room)/5)*5;D<=Facing+Room;D+=5)
	{
		const float X=W/2+(D-Facing)/Room*Half;
		if (bHeld||Goal||D%15==0) Pen.Line({X,Y},{X,Y-(D%15?4.:9.)},1.4,Dimmed(Thin,Dim(X)),Dimmed(Thin,Dim(X)));
	}
	Pen.Tri({W/2-7,Y+3},{W/2+7,Y+3},{W/2,Y+12},SeekWhite,SeekWhite,SeekWhite);
	Pen.Flush();
	const FString Ways[]={GX("Şq","E","D"),GX("C","S","G"),GX("Q","W","B"),GX("Ş","N","K")}; // east first, as the yaw counts; the map has north up, which is -Y
	for (int32 I=0;I<4;I++) if (const float T=FMath::FindDeltaAngleDegrees(Facing,90.f*I);FMath::Abs(T)<Room-3) Write(Ways[I],W/2+T/Room*Half,Y-25,19,I==3?SeekCopper:SeekWhite,1,true);
	auto Named=[&](const FString& What,const FVector& At,float X,float Yn,float A) // the name, and the distance in copper after it, together round X
	{
		const FString Far=Metres(At);
		const float L=Long(What,22,true),R=Long(Far,22,true),X0=FMath::Clamp(X-(L+R+8)/2,W/2-Half,W/2+Half-(L+R+8));
		Write(What,X0,Yn,22,Dimmed(SeekWhite,A),0,true);Write(Far,X0+L+8,Yn,22,Dimmed(SeekWarm,A),0,true);
	};
	if (bHeld)
	{
		if (const float From=FMath::FindDeltaAngleDegrees(Facing,float((-WindWay()).Rotation().Yaw));FMath::Abs(From)<Room-4) Write(GX("külək","wind","rüzgâr"),W/2+From/Room*Half,Y-10,13,SeekFar); // where it comes from
		// One sign for the things of one kind that lie together; of two that would lie over each other the nearer stays, and the other is a dot.
		struct FHeap{const FGXSpot* P;float T;int32 N;bool bRich;};
		TArray<FHeap> Heaps;
		for (const auto& P:All)
		{
			const float T=Turn(P.At);
			if (FMath::Abs(T)>Room) continue;
			if (auto* Same=Heaps.FindByPredicate([&](const FHeap& X){return X.P->Kind==P.Kind&&FMath::Abs(X.T-T)<12;})) {Same->N++;Same->bRich|=P.Rich;}
			else Heaps.Add({&P,T,1,P.Rich});
		}
		int32 Best=-1;
		TArray<int32> Stand;
		for (int32 I=0;I<Heaps.Num();I++)
		{
			const float X=Heaps[I].T/Room*Half;
			if (Stand.Num()<11&&!Stand.ContainsByPredicate([&](int32 J){return FMath::Abs(Heaps[J].T/Room*Half-X)<56;}))
			{
				Stand.Add(I);
				const bool Mine=Heaps[I].P->Kind==S->Seek,Other=Best>=0&&Heaps[Best].P->Kind==S->Seek;
				if (FMath::Abs(Heaps[I].T)<8&&!Other&&(Best<0||Mine||FMath::Abs(Heaps[I].T)<FMath::Abs(Heaps[Best].T))) Best=I;
			}
			else Pen.Disc({W/2+X,Y},3.5,SeekTint(Heaps[I].P->Kind));
		}
		Pen.Flush();
		for (int32 I:Stand)
		{
			const FHeap& P=Heaps[I];
			const float X=W/2+P.T/Room*Half,A=FMath::GetMappedRangeValueClamped(FVector2f(30000,90000),FVector2f(1,.72f),float(FVector::Dist2D(P.P->At,Me)));
			const float Size=I==Best?FMath::Lerp(66.f,46.f,FMath::Clamp((FMath::Abs(P.T)-5)/3,0.f,1.f)):46;
			Badge(*P.P,{X,Y+51},Size,A);
			if (P.N>1)
			{
				const FVector2D At(X+Size*.5,Y+51-Size*.38);
				Pen.Disc(At,10,Dimmed(P.bRich?SeekCopper:SeekWhite,A));Pen.Flush();
				Write(FString::FromInt(P.N),At.X,At.Y,14,Hex(0x101A22),1,true);
			}
			if (I==Best) Named(P.P->Label,P.P->At,X,Y+103,1);
			else Write(Metres(P.P->At),X,Y+88,18,Dimmed(SeekWhite,A));
		}
	}
	else if (Goal)
	{
		const float T=Turn(Goal->At);
		if (FMath::Abs(T)<Room) {const float X=W/2+T/Room*Half;Badge(*Goal,{X,Y+36},44,1);Named(Goal->Label,Goal->At,X,Y+76,1);}
		else
		{
			const float Way1=T<0?-1:1,X=W/2+Way1*(Half+26);
			Pen.Tri({X+Way1*13,Y},{X-Way1*5,Y-11.},{X-Way1*5,Y+11.},SeekCopper,SeekCopper,SeekCopper);
			Badge(*Goal,{X-Way1*30,Y+36},44,1);Named(Goal->Label,Goal->At,X-Way1*30,Y+76,1);
		}
	}
	else
	{
		for (const auto& P:All) if (const float T=Turn(P.At);FMath::Abs(T)<Room-3&&FVector::DistSquared2D(P.At,Me)<80000.*80000) Pen.Disc({W/2+T/Room*Half,Y},3.5,Dimmed(SeekTint(P.Kind),.9f));
		Pen.Flush();
		const bool bKnown=S->Seen.Contains("Compass"),bRing=S->Seen.Contains("SeekRing");
		if (!bKnown||!bRing) Write(!bKnown?WWKeyName(WWKey("Page"))+GX("   saxla: pusula","   hold: compass","   basılı tut: pusula"):WWKeyName(WWKey("Seek"))+GX("   saxla: nə axtarırsan","   hold: what to look for","   basılı tut: ne arıyorsun"),W/2+Half+16,Y,16,SeekWhite,0);
	}

	// ---- the mark over the place itself
	if (Goal&&!C->bBuild)
	{
		const float Far=float(FVector::Dist(Goal->At,Me));
		if (const FVector P=H.Project(Goal->At+FVector(0,0,170));P.Z>0&&Far>2500)
		{
			const float A=FMath::Clamp((Far-2500)/1000,0.f,1.f);
			const FVector2D At(P.X/K,P.Y/K);
			const FLinearColor V=Dimmed(SeekTint(Goal->Kind),A);
			for (int32 I=0;I<4;I++) Pen.Line(FGXPen::Round(At,9,PI/2*I),FGXPen::Round(At,9,PI/2*(I+1)),2.4,V,V);
			Pen.Flush();
			Write(Metres(Goal->At),At.X,At.Y+23,16,Dimmed(SeekWhite,A));
		}
	}

	if (!bDown) return;
	// ---- the ring itself
	const float Come=FMath::SmoothStep(0.f,.11f,SeekHeld);
	const FVector2D Mid(W/2,560);
	const int32 N=SeekRing.Num(),Chosen=SeekRing.IndexOfByKey(S->Seek);
	const double Inner=178,Outer=318*(.94+.06*Come),Each=FMath::DegreesToRadians(SeekEach());
	for (int32 I=0;I<8;I++) for (int32 J=0;J<48;J++) // a soft shade, so that it reads over snow too
	{
		const FLinearColor Near=Hex(0x05090C,.63f*Come*FMath::Square(1-I/8.f)),Far=Dimmed(Near,FMath::Square((7-I)/(8.f-I)));
		Pen.Quad(FGXPen::Round(Mid,60*I,2*PI*J/48),FGXPen::Round(Mid,60*I,2*PI*(J+1)/48),FGXPen::Round(Mid,60*(I+1),2*PI*(J+1)/48),FGXPen::Round(Mid,60*(I+1),2*PI*J/48),Near,Far);
	}
	for (int32 I=0;I<N;I++)
	{
		const double A=Each*I-PI/2;
		if (I==Chosen) {Pen.Arc(Mid,Inner-3,Outer+18.5,A-Each/2,A+Each/2,Dimmed(SeekCopper,Come),1.5);Pen.Arc(Mid,Inner,Outer+16,A-Each/2,A+Each/2,Dimmed(Hex(0x6B3F28),Come),4);}
		else {Pen.Arc(Mid,Inner,Outer,A-Each/2,A+Each/2,Dimmed(Hex(0x0C151C,.84f),Come),3);Pen.Arc(Mid,Outer-1.2,Outer,A-Each/2,A+Each/2,Dimmed(Hex(0xFFFFFF,.11f),Come),3);}
	}
	Pen.Disc(Mid,164,Dimmed(Hex(0x0C151C,.88f),Come));
	if (Chosen>=0)
	{
		const double A=Each*Chosen-PI/2;
		Pen.Tri(FGXPen::Round(Mid,172,A),FGXPen::Round(Mid,156,A-.068),FGXPen::Round(Mid,156,A+.068),SeekCopper,SeekCopper,SeekCopper);
	}
	Pen.Flush();
	for (int32 I=0;I<N;I++) if (const auto* P=All.FindByPredicate([&](const FGXSpot& X){return X.Kind==SeekRing[I];}))
	{
		const FVector2D At=FGXPen::Round(Mid,I==Chosen?256:248,Each*I-PI/2)-FVector2D(0,10);
		Badge(*P,At,I==Chosen?66:54,Come);
		Write(Metres(P->At),At.X,At.Y+(I==Chosen?46:40),17,Dimmed(I==Chosen?SeekWarm:SeekWhite,Come),1,I==Chosen);
	}
	Write(GX("Nə axtarırsan?","What are you looking for?","Ne arıyorsun?"),Mid.X,Mid.Y-83,17,Dimmed(SeekFar,Come));
	if (Goal)
	{
		int32 Many=0,Rich=0;
		for (const auto& P:All) if (P.Kind==S->Seek) {Many++;Rich+=P.Rich;}
		const float L=Long(Goal->Label,36,true);
		Write(Goal->Label,Mid.X,Mid.Y-33,L>290?FMath::Max(20.f,36*290/L):36,Dimmed(SeekWhite,Come),1,true);
		Write(Metres(Goal->At),Mid.X,Mid.Y+12,28,Dimmed(SeekWarm,Come));
		if (Goal->Group==0) Write(FString::Printf(TEXT("%s: %d"),*GX("Bildiyin yataqlar","Beds you know","Bildiğin yataklar"),Many)+(Rich?FString::Printf(TEXT(",  %s: %d"),*GX("zəngin","rich","zengin"),Rich):FString()),Mid.X,Mid.Y+58,16,Dimmed(SeekFar,Come));
		Write(GX("Ortada: hamısı","Middle: everything","Ortada: hepsi"),Mid.X,Mid.Y+100,15,Dimmed(SeekFar,.8f*Come));
	}
	else
	{
		Write(GX("Hamısı","Everything","Hepsi"),Mid.X,Mid.Y-20,36,Dimmed(SeekWhite,Come),1,true);
		if (!N) Write(GX("Hələ heç nə tapmamısan","You have found nothing yet","Henüz bir şey bulmadın"),Mid.X,Mid.Y+30,16,Dimmed(SeekFar,Come));
	}
	// The keys, each in its own frame, and what they do.
	const FString Keys[]={GX("Siçan","Mouse","Fare"),WWKeyName(WWKey("Seek"))},Say[]={GX("istiqamət seç","point the way","yön seç"),GX("burax: axtar","let go: seek","bırak: ara")};
	float Total=0;
	for (int32 I=0;I<2;I++) Total+=Long(Keys[I],16,false)+20+8+Long(Say[I],16,false)+(I?0:20);
	float X=Mid.X-Total/2;
	for (int32 I=0;I<2;I++)
	{
		const float Kw=Long(Keys[I],16,false)+20,Sw=Long(Say[I],16,false);
		const FVector2D A(X,912),B(X+Kw,912),D(X+Kw,936),E(X,936);
		Pen.Quad(A,B,D,E,Dimmed(SeekInk,.8f*Come),Dimmed(SeekInk,.8f*Come));
		const FLinearColor Rim=Dimmed(SeekFar,.8f*Come);
		Pen.Line(A,B,1.2,Rim,Rim);Pen.Line(B,D,1.2,Rim,Rim);Pen.Line(D,E,1.2,Rim,Rim);Pen.Line(E,A,1.2,Rim,Rim);Pen.Flush();
		Write(Keys[I],X+Kw/2,924,16,Dimmed(SeekWhite,Come));Write(Say[I],X+Kw+8,924,16,Dimmed(SeekWhite,Come),0);
		X+=Kw+8+Sw+20;
	}
}
#undef GX

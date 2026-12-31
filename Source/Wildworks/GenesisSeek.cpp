// The compass along the top of the screen, and the ring that asks what to look for. Design: Dizayner's design/axtaris-paneli/spec.md.
// The compass key held: a sign for every kind of thing around, by its bearing. The seek key held: a ring of all that is known, chosen with
// the mouse while the view holds still; the middle is everything. Afterwards the compass and a mark in the world show only what was chosen.
#include "GenesisSession.h"
#include "GenesisPaint.h"
#include "WWAnimal.h"
#include "GenesisCoop.h"
#include "GenesisLearn.h"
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
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture2D.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

namespace
{
	using GXC::Hex;
	const FLinearColor SeekDark=Hex(0x0B1114,.86f),SeekCopper=GXC::Copper,SeekFar=GXC::Smoky,SeekWhite=GXC::Text,SeekRim=Hex(0x5B6D72);
	FLinearColor Dimmed(FLinearColor V,float A) {V.A*=A;return V;}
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
	// Not everything at once: a thing is shown from the age that has a use for it. The map keeps all that has been found. Plan: design/erken-oyun/plan.md.
	const int32 Age=S->Age();
	// Beds are learned at the board (GenesisLearn.cpp, Finds): each age begins with its own.
	const bool bPick=Age>1||WWStacks::Count(S->Made,"Pick")>0,bAxe=Age>0||WWStacks::Count(S->Made,"Axe")>0;
	auto Ripe=[&](FName K){return K=="Clay"?bPick:K=="Stone"?Age>=2:Lore->Finds(K);};
	if (Age<2) // what the first tools and the house are made of, the nearest of each on the ground
		for (FName K:{FName("Fiber"),FName("Stone"),FName("Branch")})
		{
			const FGXPickup* Near=nullptr;double Off=1e18;
			for (const auto& I:Items) if ((I.Kind==K||(K=="Fiber"&&I.Kind=="Leaf"))&&I.Id>0&&I.Model.IsValid()) if (const double Far=FVector::DistSquared2D(I.Model->GetActorLocation(),Me);Far<Off) {Off=Far;Near=&I;}
			if (Near) Put(K,Name(K),Near->Model->GetActorLocation(),NAME_None,1);
		}
	auto Met=[&](const FGXDeposit& D){return D.Key.IsNone()||D.Item=="Salt"||S->Seen.Contains(D.Key);};
	for (const auto& D:Deposits) if (Ripe(D.Item)&&Met(D)) Put(D.Item,DepositName(D.Item),D.Pos,NAME_None,0,D.Rich>1);
	for (FName K:{FName("CopperOre"),FName("IronOre"),FName("Coal"),FName("Sand"),FName("Sulfur"),FName("Oil"),FName("Quartz"),FName("Titanium")}) // learned, and none of its beds met yet: the nearest is shown
	{
		if (!Ripe(K)||Deposits.ContainsByPredicate([&](const FGXDeposit& D){return D.Item==K&&Met(D);})) continue;
		const FGXDeposit* Next=nullptr;
		for (const auto& D:Deposits) if (D.Item==K&&(!Next||FVector::DistSquared2D(D.Pos,Me)<FVector::DistSquared2D(Next->Pos,Me))) Next=&D;
		if (Next) Put(K,DepositName(K),Next->Pos,NAME_None,0,Next->Rich>1);
	}
	if (const FVector* Near=bPick?NearClay():nullptr) Put("Clay",DepositName("Clay"),*Near,NAME_None,0); // by the water, as long as any is left there
	if (Station.IsValid()&&(Age>=5||S->Recording)) Put("Station",Name("Station"),Station->GetActorLocation(),"Station",1);
	if (const auto* Isle=AWWIsland::Of(C)) for (int32 N=0;N<Isle->PlaceAt.Num();N++) if (const FName K=Isle->PlaceKind[N];S->Seen.Contains(K))
		Put(K,PlaceName(K),Isle->PlaceAt[N],K=="Peak"?"Peak":K=="LakeHouse"||K=="ReedHuts"||K=="IceStation"||K=="FilterHouse"?"House":K=="FirRing"?"Wood":K=="Plane"?"Plane":K=="Wreck"?"Boat":"Place",1);
	for (int32 N=0;N<S->Places.Num();N++) if (S->Places[N].Radius>0&&!S->Found.Contains(N)&&S->Signals(N)) Put("Signal",GX("Naməlum siqnal","Unknown signal","Bilinmeyen sinyal"),S->Places[N].Pos,"Signal",1); // what has been found needs no pointer
	for (int32 I=0;I<4;I++) if (!Marks[I].IsZero()&&(S->Sides&(1<<I))) Put(*FString::Printf(TEXT("Side%d"),I),SideName(I),Marks[I],I==1?"Wood":"Place",1);
	if (!Mud.IsEmpty()&&Age>=4) Put("Water",GX("Su","Water","Su"),FVector(Mud[0]),"Water",1);
	if (const auto* Brook=bPick?AWWStream::Of(C,Me):nullptr) {double Across;const int32 I=Brook->Near(Me,Across);if (I>=0&&Across>500) Put("Stream",GX("Dərə","Stream","Dere"),FVector(Brook->Path[I]),"Stream",1);}
	if (FVector Bush;WantsBerries(Bush)) Put("Berry",Name("Berry"),Bush,NAME_None,1);
	const AWWAnimal* Game=nullptr; // what can be hunted: the nearest of them, as far as one would see or hear it
	double Off=40000.*40000;
	for (const auto& Weak:Beasts) if (const auto* A=Weak.Get();A&&!A->bDead&&A->Meat()>0&&A->Kind!=EWWAnimal::Wolf) if (const double Far=FVector::DistSquared2D(A->GetActorLocation(),Me);Far<Off) {Off=Far;Game=A;}
	if (Game&&bAxe) Put("Meat",GX("Ov heyvanı","Game to hunt","Av hayvanı"),Game->GetActorLocation(),NAME_None,1);
	for (const auto& Laid:NotesLaid) if (const auto* A=Laid.Get();A&&!S->Notes.Contains(A->Tags[1])&&FVector::DistSquared2D(A->GetActorLocation(),Me)<4500.*4500&&InMine(A->GetActorLocation())==InMine(Me))
	{
		const bool bChart=A->Tags[1]=="chart";
		Put(bChart?"Chart":"Note",bChart?GX("Xəritə","A chart","Harita"):GX("Qeyd","A note","Not"),A->GetActorLocation(),bChart?"Chart":"Note",1);
	}
	// Where he lives: his house; without one near, a bed, or the door of a house of single pieces, as older saves have them.
	for (const FName K:{FName("PlayerHouse"),FName("Bed"),FName("Door")}) for (const auto& U:S->Units) if (U.Kind==K)
	{
		const FVector At=K=="PlayerHouse"?HouseMiddle(U):U.Pos;
		if (K!="PlayerHouse"&&Out.ContainsByPredicate([&](const FGXSpot& P){return P.Kind=="Home"&&FVector::DistSquared2D(P.At,At)<1500.*1500;})) continue;
		Put("Home",Name("PlayerHouse"),At,"House",2);
	}
	for (const auto& P:S->Sites) if (P.U.Kind=="PlayerHouse") Put("Home",GX("Evinin planı","The plan of your house","Evinin planı"),HouseMiddle(P.U),"House",2); // to find it again with the next load
	if (Mate.IsValid()) Put("Mate",FGXCoop::Get().Friend,Mate->GetActorLocation(),"Friends",2);
	if (Friends.IsValid()) Put("Friends",GX("Nigar və Cavidan","Nigar and Javidan","Nigar ve Cavidan"),Friends->GetActorLocation(),"Friends",2);
	if (Vessel.IsValid()&&!Aboard) Put("Boat",Name(S->Boat),Vessel->GetActorLocation(),"Boat",2);
	for (int32 N=0;N<S->Trucks.Num();N++) if (N!=Driving) Put("Truck",Name("Truck"),S->Trucks[N].Pos,"Truck",2);
	for (const auto& D:S->Drops) if (D.Kind=="Bag")
	{
		const FString Who=WhoseBag(D);
		if (D.Light) {Put("Heap",GX("Çantaya sığmayan yük","What did not fit","Çantaya sığmayan yük"),D.Pos,"Bag",2);continue;} // the bag he fell with is not to be looked for among these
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

// What DrawSeek shows, one picture at a time: the compass, the marks over the places, and the ring to choose from.
struct FGXFinder
{
	using FGXSpot=UGenesisSession::FGXSpot;
	UGenesisSession& Game;
	AWWHUD& H;
	const float W,K;
	const bool bHeld;
	AWWCharacter* const C;
	UGenesisSave* const S;
	const FVector Me=C->GetActorLocation();
	const float Facing=C->GetControlRotation().Yaw,Dt=C->GetWorld()->GetDeltaSeconds();
	FGXPen Pen{H.Canvas->Canvas,K,{}};
	FGXPaint Paint;
	TArray<FGXSpot> All; // from the nearest on
	const FGXSpot* Goal=nullptr; // the nearest of the kind that is sought
	bool bDown=false; // the key of the ring
	float Half=0,Y=0; // of the compass
	static constexpr float Room=65;
	FGXFinder(UGenesisSession& Of,AWWHUD& On,float Wide,float Scale,bool bHolds):Game(Of),H(On),W(Wide),K(Scale),bHeld(bHolds),C(Of.C),S(Of.S),Paint(On,Wide,Scale) {}
	FString Tr(const TCHAR* Az,const TCHAR* En,const TCHAR* Turk) const {return Game.Tr(Az,En,Turk);}
	// Px: the height of the letters' line as the design counts it. Align: 0 from X on, 1 round X, 2 up to X. Yw is the middle of the line.
	// Names and numbers in the letters of the menus, which are narrow and so a little larger; the rest in the plain ones.
	float Long(const FString& V,float Px,bool bBold){return bBold?Paint.Long(V,Px*1.2f,TEXT("SemiBold")):Paint.Long(V,Px);}
	void Write(FString V,float X,float Yw,float Px,const FLinearColor& Tint,int32 Align=1,bool bBold=false)
	{
		V=FGXPaint::Fit(V,bBold?TEXT("SemiBold"):nullptr);
		const FSlateFontInfo F=bBold?Paint.Face(Px*1.2f,TEXT("SemiBold")):Paint.Face(Px,nullptr);
		const FVector2D Box1(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(V,F));
		FCanvasTextItem Item(FVector2D(FMath::RoundToDouble(X*K-Box1.X*Align*.5),FMath::RoundToDouble(Yw*K-Box1.Y*.5)),FText::FromString(V),F,Tint);
		Item.EnableShadow(FLinearColor(0,0,0,.8f*Tint.A),FVector2D(1.5*K,1.5*K));
		H.Canvas->DrawItem(Item);
		WWWrote(V,Item.Position,Box1);
	}
	void Sign(const FGXSpot& P,FVector2D At,float Size,float A)
	{
		if (P.Sign.IsNone()) {Game.Icon(H,P.Kind,At.X,At.Y,Size*.62f,K);return;}
		const FString File=FString::Printf(TEXT("Glyph_%s"),*P.Sign.ToString());
		if (!Game.Icons.Contains(*File)) Game.Icons.Add(*File,LoadObject<UTexture2D>(nullptr,*FString::Printf(TEXT("/Game/Genesis/UI/%s.%s"),*File,*File)));
		if (UTexture2D* Look=Game.Icons[*File]) {const float Z=Size*.56f;H.DrawTexture(Look,(At.X-Z/2)*K,(At.Y-Z/2)*K,Z*K,Z*K,0,0,1,1,Dimmed(SeekWhite,A));}
	}
	void Badge(const FGXSpot& P,FVector2D At,float Size,float A)
	{
		Pen.Disc(At,Size/2,Dimmed(SeekDark,A));if (P.Kind==S->Seek) Pen.Ring(At,Size/2,3,Dimmed(SeekCopper,A));else Pen.Ring(At,Size/2,1.5,Dimmed(SeekRim,A));Pen.Flush();
		Sign(P,At,Size,A);
	}
	FString Metres(const FVector& At) const {return FString::Printf(TEXT("%d m"),FMath::RoundToInt32(FVector::Dist2D(At,Me)/100));}
	float Turn(const FVector& At) const {return FMath::FindDeltaAngleDegrees(Facing,float((At-Me).Rotation().Yaw));}
	float Dim(float X) const {return FMath::SmoothStep(0.f,.28f,1-FMath::Abs(X-W/2)/Half);}
	void Under(float X0,float X1,float Yn,float High){Pen.Quad({X0,Yn-High/2},{X1,Yn-High/2},{X1,Yn+High/2},{X0,Yn+High/2},Hex(0x0B1114,.72f),Hex(0x0B1114,.72f));Pen.Flush();} // so that words read on a bright sky
	void Named(const FString& What,const FVector& At,float X,float Yn,float A) // the name, and the distance in copper after it, together round X
	{
		const FString Far=Metres(At);
		const float L=Long(What,22,true),R=Long(Far,22,true),X0=FMath::Clamp(X-(L+R+8)/2,W/2-Half,W/2+Half-(L+R+8));
		Under(X0-9,X0+L+R+17,Yn,32);
		Write(What,X0,Yn,22,Dimmed(SeekWhite,A),0,true);Write(Far,X0+L+8,Yn,22,Dimmed(SeekCopper,A),0,true);
	}
	void Draw()
	{
		All=Game.Spots();
		All.Sort([&](const FGXSpot& A,const FGXSpot& B){return FVector::DistSquared2D(A.At,Me)<FVector::DistSquared2D(B.At,Me);});
		auto* Own=Cast<APlayerController>(C->GetController());
		static const bool bShown=FParse::Param(FCommandLine::Get(),TEXT("gxseek")); // dev: the ring as if its key were held
		bDown=(bShown||(Own&&Own->IsInputKeyDown(WWKey("Seek"))&&(FSlateApplication::Get().IsActive()||WWByFile())))&&!C->bBuild&&!Game.IsModal()&&Game.MapUp<=0&&Game.NoteUp<=0;
		if (bDown&&!Game.Seeking()) OpenRing();
		Game.bSeek=bDown;
		if (bDown) {Game.SeekSeen=FApp::GetCurrentTime();Game.SeekHeld+=Dt;S->Seen.AddUnique("SeekRing");}
		Goal=S->Seek.IsNone()?nullptr:All.FindByPredicate([&](const FGXSpot& P){return P.Kind==S->Seek;}); // the nearest of its kind
		Half=bHeld?560:Goal?330:200;Y=bHeld?58:40;
		Strip();
		if (bHeld) Crowd();
		else if (Goal) Sought();
		else Alone();
		HouseSign();
		GoalSign();
		if (bDown) Wheel();
	}
	void OpenRing()
	{
		// The order is always the same, so that the hand learns it: beds, water, the camp, wood, other places, what is the player's own.
		Game.SeekRing.Reset();Game.SeekHeld=0;Game.SeekAim=FVector2D::ZeroVector;
		for (const auto& P:All) Game.SeekRing.AddUnique(P.Kind); // from the nearest on
		auto Group=[&](FName Kind){return All.FindByPredicate([&](const FGXSpot& P){return P.Kind==Kind;})->Group;};
		for (int32 I=Game.SeekRing.Num()-1;I>=0&&Game.SeekRing.Num()>14;I--) if (Group(Game.SeekRing[I])==1&&Game.SeekRing[I]!=S->Seek&&Game.SeekRing[I]!="Water"&&Game.SeekRing[I]!="Stream") Game.SeekRing.RemoveAt(I); // no room for all: the farthest places are left out
		for (int32 I=Game.SeekRing.Num()-1;I>=0&&Game.SeekRing.Num()>14;I--) if (Group(Game.SeekRing[I])!=2&&Game.SeekRing[I]!=S->Seek) Game.SeekRing.RemoveAt(I); // but never what is his own: his bag lay two kilometres off and was not in the ring
		static const FName First[]={"Fiber","Branch","CopperOre","IronOre","Clay","Coal","Oil","Stone"},After[]={"Water","Stream","Station","Side1","FirRing"},Last[]={"Mate","Home","Boat","Truck","Friends","Bag","Mark"};
		auto Place=[&](FName Kind)
		{
			for (int32 I=0;I<UE_ARRAY_COUNT(First);I++) if (First[I]==Kind) return I;
			for (int32 I=0;I<UE_ARRAY_COUNT(After);I++) if (After[I]==Kind) return 20+I;
			for (int32 I=0;I<UE_ARRAY_COUNT(Last);I++) if (Last[I]==Kind) return 40+I;
			return Group(Kind)==0?10:30;
		};
		Game.SeekRing.Sort([&](const FName& A,const FName& B){const int32 X=Place(A),Z=Place(B);return X!=Z?X<Z:A.LexicalLess(B);});
		if (const int32 I=Game.SeekRing.IndexOfByKey(S->Seek);I>=0) Game.SeekAim=FGXPen::Round(FVector2D::ZeroVector,100,FMath::DegreesToRadians(Game.SeekEach()*I)-PI/2); // a short tap changes nothing
		C->Sound(C->UiSelect,.3f);
	}
	void Strip() // the line, the ticks, the four letters
	{
		{
			const FLinearColor Dark=Hex(0x0A1218,bHeld?.72f:.42f);
			const double Low=bHeld?230:150;
			for (int32 I=0;I<8;I++) {const float A=FMath::Square(1-I/8.f),B=FMath::Square(1-(I+1)/8.f);Pen.Quad({0,Low*I/8},{W,Low*I/8},{W,Low*(I+1)/8},{0,Low*(I+1)/8},Dimmed(Dark,A),Dimmed(Dark,B));}
		}
		const FLinearColor Thin=Hex(0xE8EEEC,.8f);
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
	}
	struct FHeap{const FGXSpot* P;float T;int32 N;bool bRich;};
	void Crowd() // all that lies ahead, while the key is held
	{
		if (const float From=FMath::FindDeltaAngleDegrees(Facing,float((-Game.WindWay()).Rotation().Yaw));FMath::Abs(From)<Room-4) Write(GX("külək","wind","rüzgâr"),W/2+From/Room*Half,Y-46,16,SeekFar); // where it comes from
		// One sign for the things of one kind that lie together; of two that would lie over each other the nearer stays, and the other is a dot.
		TArray<FHeap> Heaps;
		for (const auto& P:All)
		{
			const float T=Turn(P.At);
			if (FMath::Abs(T)>Room) continue;
			if (auto* Same=Heaps.FindByPredicate([&](const FHeap& X){return X.P->Kind==P.Kind&&FMath::Abs(X.T-T)<12;})) {Same->N++;Same->bRich|=P.Rich;}
			else Heaps.Add({&P,T,1,P.Rich});
		}
		// What he looks for, and the bag he fell with, never go under in a crowd of nearer things.
		auto First=[&](const FHeap& X){return X.P->Kind==S->Seek?2:X.P->Kind=="Bag"?1:0;};
		Heaps.StableSort([&](const FHeap& A,const FHeap& B){return First(A)>First(B);});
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
			else Pen.Disc({W/2+X,Y},3.5,Heaps[I].P->Kind==S->Seek?SeekCopper:Dimmed(SeekWhite,.7f));
		}
		Pen.Flush();
		Signs(Heaps,Stand,Best);
	}
	void Signs(const TArray<FHeap>& Heaps,const TArray<int32>& Stand,int32 Best)
	{
		// Only the one in the middle is named. Of the others the distance is told where the name leaves room for it.
		float Name0=0,Name1=0;
		if (Best>=0)
		{
			const FHeap& P=Heaps[Best];
			const float L1=Long(P.P->Label,22,true)+8+Long(Metres(P.P->At),22,true),X0=FMath::Clamp(W/2+P.T/Room*Half-L1/2,W/2-Half,W/2+Half-L1);
			Name0=X0-12;Name1=X0+L1+12;
		}
		for (int32 I:Stand)
		{
			const FHeap& P=Heaps[I];
			const float X=W/2+P.T/Room*Half,A=FMath::GetMappedRangeValueClamped(FVector2f(30000,90000),FVector2f(1,.72f),float(FVector::Dist2D(P.P->At,Me)));
			const float Size=I==Best?FMath::Lerp(66.f,46.f,FMath::Clamp((FMath::Abs(P.T)-5)/3,0.f,1.f)):46;
			Badge(*P.P,{X,Y+51},Size,A);
			if (P.N>1)
			{
				const FVector2D At(X+Size*.5,Y+51-Size*.38);
				Pen.Disc(At,10,Dimmed(SeekWhite,A));Pen.Flush();
				Paint.Write(FString::FromInt(P.N),At.X,At.Y,17,GXC::OnEmber,TEXT("SemiBold"),1);
			}
			if (I==Best) Named(P.P->Label,P.P->At,X,Y+103,1);
			else if (const float Its=Long(Metres(P.P->At),18,false)/2;Best<0||X+Its<Name0||X-Its>Name1) {Under(X-Its-6,X+Its+6,Y+89,24);Write(Metres(P.P->At),X,Y+89,18,SeekWhite);}
		}
	}
	void Sought() // the one thing that is looked for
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
	void Alone() // nothing is looked for
	{
		for (const auto& P:All) if (const float T=Turn(P.At);FMath::Abs(T)<Room-3&&FVector::DistSquared2D(P.At,Me)<80000.*80000) Pen.Disc({W/2+T/Room*Half,Y},3.5,Dimmed(SeekWhite,.7f));
		Pen.Flush();
		const bool bKnown=S->Seen.Contains("Compass"),bRing=S->Seen.Contains("SeekRing");
		if (!bKnown||!bRing) Write(!bKnown?WWKeySays("Page")+GX("   saxla: pusula","   hold: compass","   basılı tut: pusula"):WWKeySays("Seek")+GX("   saxla: nə axtarırsan","   hold: what to look for","   basılı tut: ne arıyorsun"),W/2+Half+16,Y,16,SeekWhite,0);
	}
	bool Free(const FVector2D& At) const {return (At.X<W-430||At.Y>Game.GoalsLow+40)&&(FMath::Abs(At.X-W/2)>Half+30||At.Y>150);} // a mark in the world goes neither over the goals in the corner nor over the compass
	void HouseSign()
	{
		// His house is always there to be found: its sign on the compass, and over the roof from forty metres on.
		const FGXSpot* Home=S->Seek=="Home"?nullptr:All.FindByPredicate([](const FGXSpot& P){return P.Kind=="Home";}); // the nearest; looked for, it has the mark below
		if (Home&&!bHeld)
		{
			const float T=Turn(Home->At),G=Goal?Turn(Goal->At):0; // above the name of what is sought, which begins at Y+60
			if (FMath::Abs(T)<Room-3) {if (!Goal||FMath::Abs(FMath::FindDeltaAngleDegrees(G,T))/Room*Half>90) Badge(*Home,{W/2+T/Room*Half,Y+30},34,1);}
			else // which way to turn, further out where what is sought lies to the same side
			{
				const float Way1=T<0?-1:1,X=W/2+Way1*(Half+(Goal&&FMath::Abs(G)>=Room&&G*T>0?110:20));
				Badge(*Home,{X-Way1*26,Y+30},34,1);
				Pen.Tri({X+Way1*9,Y+30.},{X-Way1*4,Y+22.},{X-Way1*4,Y+38.},SeekWhite,SeekWhite,SeekWhite);Pen.Flush();
			}
		}
		if (Home&&!C->bBuild)
		{
			const float Far=float(FVector::Dist(Home->At,Me));
			const auto* Whole=S->Units.FindByPredicate([&](const FGXUnit& U){return U.Kind=="PlayerHouse"&&FVector::DistSquared2D(Game.HouseMiddle(U),Home->At)<100;});
			const double Rise=Whole?Game.HouseRidge(Whole->Big)+190:450; // over the ridge, however high the house is
			if (const FVector P=H.Project(Home->At+FVector(0,0,Rise));P.Z>0&&Far>4000&&Free({P.X/K,P.Y/K}))
			{
				const FVector2D At(P.X/K,P.Y/K);
				const float A=.9f*FMath::Clamp((Far-4000)/1000,0.f,1.f)*FMath::Clamp(float((At-FVector2D(W/2,540)).Size()-50)/110,.15f,1.f); // faint where he aims
				Badge(*Home,At,36,A);
				const float Its=Long(Metres(Home->At),16,false)/2;Pen.Quad({At.X-Its-6,At.Y+22},{At.X+Its+6,At.Y+22},{At.X+Its+6,At.Y+44},{At.X-Its-6,At.Y+44},Hex(0x0B1114,.72f*A),Hex(0x0B1114,.72f*A));Pen.Flush();
				Write(Metres(Home->At),At.X,At.Y+33,16,Dimmed(SeekWhite,A));
			}
		}
	}
	void GoalSign()
	{
		// ---- the mark over the place itself
		if (Goal&&!C->bBuild)
		{
			const float Far=float(FVector::Dist(Goal->At,Me));
			if (const FVector P=H.Project(Goal->At+FVector(0,0,170));P.Z>0&&Far>2500&&Free({P.X/K,P.Y/K}))
			{
				const float A=FMath::Clamp((Far-2500)/1000,0.f,1.f);
				const FVector2D At(P.X/K,P.Y/K);
				const FLinearColor V=Dimmed(SeekCopper,A);
				for (int32 I=0;I<4;I++) Pen.Line(FGXPen::Round(At,9,PI/2*I),FGXPen::Round(At,9,PI/2*(I+1)),2.4,V,V);
				Pen.Flush();
				const float Its=Long(Metres(Goal->At),16,false)/2;Pen.Quad({At.X-Its-6,At.Y+12},{At.X+Its+6,At.Y+12},{At.X+Its+6,At.Y+34},{At.X-Its-6,At.Y+34},Hex(0x0B1114,.72f*A),Hex(0x0B1114,.72f*A));Pen.Flush();
				Write(Metres(Goal->At),At.X,At.Y+23,16,Dimmed(SeekWhite,A));
			}
		}
	}
	void Wheel()
	{
		const float Come=FMath::SmoothStep(0.f,.11f,Game.SeekHeld);
		const FVector2D Mid(W/2,560);
		const int32 N=Game.SeekRing.Num(),Chosen=Game.SeekRing.IndexOfByKey(S->Seek);
		const double Inner=178,Outer=318*(.94+.06*Come),Each=FMath::DegreesToRadians(Game.SeekEach());
		for (int32 I=0;I<8;I++) for (int32 J=0;J<48;J++) // a soft shade, so that it reads over snow too
		{
			const FLinearColor Near=Hex(0x05090C,.63f*Come*FMath::Square(1-I/8.f)),Far=Dimmed(Near,FMath::Square((7-I)/(8.f-I)));
			Pen.Quad(FGXPen::Round(Mid,60*I,2*PI*J/48),FGXPen::Round(Mid,60*I,2*PI*(J+1)/48),FGXPen::Round(Mid,60*(I+1),2*PI*(J+1)/48),FGXPen::Round(Mid,60*(I+1),2*PI*J/48),Near,Far);
		}
		for (int32 I=0;I<N;I++)
		{
			const double A=Each*I-PI/2;
			if (I==Chosen) {Pen.Arc(Mid,Inner,Outer+10,A-Each/2,A+Each/2,Dimmed(Hex(0x24333A,.96f),Come),3);Pen.Arc(Mid,Outer+10,Outer+16,A-Each/2,A+Each/2,Dimmed(SeekCopper,Come),3);}
			else {Pen.Arc(Mid,Inner,Outer,A-Each/2,A+Each/2,Dimmed(Hex(0x0B1114,.84f),Come),3);Pen.Arc(Mid,Outer-1.2,Outer,A-Each/2,A+Each/2,Dimmed(Hex(0xFFFFFF,.11f),Come),3);}
		}
		Pen.Disc(Mid,164,Dimmed(Hex(0x0B1114,.88f),Come));
		if (Chosen>=0)
		{
			const double A=Each*Chosen-PI/2;
			Pen.Tri(FGXPen::Round(Mid,172,A),FGXPen::Round(Mid,156,A-.068),FGXPen::Round(Mid,156,A+.068),SeekCopper,SeekCopper,SeekCopper);
		}
		Pen.Flush();
		for (int32 I=0;I<N;I++) if (const auto* P=All.FindByPredicate([&](const FGXSpot& X){return X.Kind==Game.SeekRing[I];}))
		{
			const FVector2D At=FGXPen::Round(Mid,I==Chosen?256:248,Each*I-PI/2)-FVector2D(0,10);
			Badge(*P,At,I==Chosen?66:54,Come);
			Write(Metres(P->At),At.X,At.Y+(I==Chosen?46:40),17,Dimmed(I==Chosen?SeekCopper:SeekWhite,Come),1,I==Chosen);
		}
		WheelSays(Mid,Come,N);
	}
	void WheelSays(const FVector2D& Mid,float Come,int32 N)
	{
		Write(GX("Nə axtarırsan?","What are you looking for?","Ne arıyorsun?"),Mid.X,Mid.Y-83,17,Dimmed(SeekFar,Come));
		if (Goal)
		{
			int32 Many=0,Rich=0;
			for (const auto& P:All) if (P.Kind==S->Seek) {Many++;Rich+=P.Rich;}
			const float L=Long(Goal->Label,36,true);
			Write(Goal->Label,Mid.X,Mid.Y-33,L>290?FMath::Max(20.f,36*290/L):36,Dimmed(SeekWhite,Come),1,true);
			Write(Metres(Goal->At),Mid.X,Mid.Y+12,28,Dimmed(SeekCopper,Come));
			if (Goal->Group==0) Write(FString::Printf(TEXT("%s: %d"),*GX("Bildiyin yataqlar","Beds you know","Bildiğin yataklar"),Many)+(Rich?FString::Printf(TEXT(",  %s: %d"),*GX("zəngin","rich","zengin"),Rich):FString()),Mid.X,Mid.Y+58,16,Dimmed(SeekFar,Come));
			Write(GX("Ortada: hamısı","Middle: everything","Ortada: hepsi"),Mid.X,Mid.Y+100,16,Dimmed(SeekFar,.8f*Come));
		}
		else
		{
			Write(GX("Hamısı","Everything","Hepsi"),Mid.X,Mid.Y-20,36,Dimmed(SeekWhite,Come),1,true);
			if (!N) Write(GX("Hələ heç nə tapmamısan","You have found nothing yet","Henüz bir şey bulmadın"),Mid.X,Mid.Y+30,16,Dimmed(SeekFar,Come));
		}
		// The keys, each in its own frame, and what they do.
		FGXPaint Foot(H,W,K);
		const FString Keys[]={GX("Siçan","Mouse","Fare"),WWKeySays("Seek")},Say[]={GX("istiqamət seç","point the way","yön seç"),GX("burax: axtar","let go: seek","bırak: ara")};
		float Total=30;
		for (int32 I=0;I<2;I++) {Foot.bDry=true;Total+=Foot.Cap(Keys[I],0,0)+10+Foot.Long(Say[I],18);}
		Foot.bDry=false;
		float X=Mid.X-Total/2;
		for (int32 I=0;I<2;I++) {X+=Foot.Cap(Keys[I],X,924)+10;X+=Foot.Write(Say[I],X,924,18,Dimmed(SeekWhite,Come))+30;}
	}
};
void UGenesisSession::DrawSeek(AWWHUD& H,float W,float K,bool bHeld) {FGXFinder(*this,H,W,K,bHeld).Draw();}
#undef GX

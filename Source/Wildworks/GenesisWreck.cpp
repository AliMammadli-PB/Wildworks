// Taking down from afar, as Satisfactory does it: a key opens it, what the crosshair is on up to a hundred metres away turns red, the bar says
// what comes back, and the button held takes it down. With the key for running a click marks things, and all that is marked goes at once.
// Every one goes through Remove() and EraseLink(), the same as close by.
#include "GenesisSession.h"
#include "GenesisPaint.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "WWSettings.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

static bool GXSameDoom(const UGenesisSession::FGXDoomed& A,const UGenesisSession::FGXDoomed& B)
{
	return A.Kind==B.Kind&&A.Id==B.Id&&A.bPlan==B.bPlan&&A.bLink==B.bLink&&A.From==B.From&&A.To==B.To&&A.Out==B.Out&&A.In==B.In;
}
static UGenesisSession::FGXDoomed GXDoomedLink(const FGXLink& L)
{
	UGenesisSession::FGXDoomed X;
	X.bLink=true;X.Kind=L.Kind;X.From=L.From;X.To=L.To;X.Out=L.Out;X.In=L.In;
	return X;
}
int32 UGenesisSession::WreckAt(const FGXDoomed& X) const
{
	if (X.Kind.IsNone()) return -1;
	if (X.bLink) return S->Links.IndexOfByPredicate([&](const FGXLink& L){return GXSameDoom(GXDoomedLink(L),X);});
	if (X.bPlan) return S->Sites.IndexOfByPredicate([&](const FGXSite& P){return P.U.Id==X.Id;});
	const int32* Its=S->Index.Find(X.Id);
	return Its&&S->Units.IsValidIndex(*Its)?*Its:-1;
}
void UGenesisSession::StopWreck()
{
	if (WreckAim.Shell.IsValid()) WreckAim.Shell->Destroy();
	for (auto& X:Doomed) if (X.Shell.IsValid()) X.Shell->Destroy();
	WreckAim=FGXDoomed();Doomed.Reset();Wrecking=0;bWreck=false;
}
// True: the key was meant for this. The button itself is read in WreckTick, for a tool in the hand asks for it again in every frame.
bool UGenesisSession::WreckKey(int32 Key)
{
	if (!bWreck)
	{
		if (Key!=6||IsModal()||C->bBuild||C->bSwim||Aboard||Driving>=0||Action>0||bMap||bNote||Frozen()) return false;
		bWreck=true;Undoing=0;
		C->Sound(C->UiSelect,.5f);
		return true;
	}
	if (Key==6||Key==10||Key==15) {StopWreck();C->Sound(C->UiBack,.35f);return true;}
	if (Key==13||Key==14||Key==21) return false; // to save, the frame rate, the lamp
	if (Key==16||Key==17||Key==22||Key==24||Key==25||Key==26) {StopWreck();return false;} // the pack, building and the like take its place
	return true;
}
// What the crosshair is on: a building, a plan or a line, whichever is the nearest.
UGenesisSession::FGXDoomed UGenesisSession::AimWreck()
{
	FGXDoomed X;
	const FVector Eye=C->Camera->GetComponentLocation(),Way=C->Camera->GetForwardVector();
	FHitResult H;
	FCollisionQueryParams Q;Q.AddIgnoredActor(C);Q.bTraceComplex=true;
	const bool bHit=C->GetWorld()->LineTraceSingleByChannel(H,Eye,Eye+Way*WreckReach,ECC_Visibility,Q);
	const AActor* On=bHit?H.GetActor():nullptr;
	const int32 Its=On?Bodies.IndexOfByPredicate([&](const FGXVisual& V){return V.Body.Get()==On||V.Light.Get()==On||V.Part.Get()==On;}):-1;
	double Far=bHit?double(H.Distance)+8:WreckReach;
	FVector Spot,Side;
	if (const int32 I=FindSite(Eye,Way,Far,Spot,Side);I>=0) {X.bPlan=true;X.Id=S->Sites[I].U.Id;X.Kind=S->Sites[I].U.Kind;return X;}
	if (S->Units.IsValidIndex(Its)&&!UGenesisSave::Loose(S->Units[Its].Kind)) {X.Id=S->Units[Its].Id;X.Kind=S->Units[Its].Kind;return X;}
	Link=-1;FindLink(Eye,Way,float(Far+12));
	const int32 Line=Link;
	Link=-1;
	if (S->Links.IsValidIndex(Line)) return GXDoomedLink(S->Links[Line]);
	return X;
}
// A red skin round it, a hair larger than itself. A line has none: DrawWreck draws along it.
void UGenesisSession::Redden(FGXDoomed& X)
{
	const int32 I=WreckAt(X);
	if (I<0||X.bLink||X.Shell.IsValid()) return;
	const auto& U=X.bPlan?S->Sites[I].U:S->Units[I];
	auto* Its=X.bPlan?(SiteBodies.IsValidIndex(I)?SiteBodies[I].Get():nullptr):(Bodies.IsValidIndex(I)?Bodies[I].Body.Get():nullptr);
	if (!Its||!Its->GetStaticMeshComponent()->GetStaticMesh()) return;
	auto* A=Spawn(Shape(U.Kind,U.Big),U.Pos,U.Yaw,false);
	A->GetStaticMeshComponent()->SetStaticMesh(Its->GetStaticMeshComponent()->GetStaticMesh());
	FTransform At=Its->GetActorTransform();
	At.SetScale3D(At.GetScale3D()*1.006);
	A->SetActorTransform(At);
	Holo(A);HoloTint(A,GXC::HoloBad);
	X.Shell=A;
}
// All that the pack gets when it goes: the same as Remove(), EraseLink() and PlotDrop() give.
TArray<FWWStack> UGenesisSession::WreckGives(const FGXDoomed& X) const
{
	TArray<FWWStack> All;
	const int32 I=WreckAt(X);
	if (I<0) return All;
	auto Put=[&](const TArray<FWWStack>& V){for (const auto& T:V) if (T.Count>0) WWStacks::Add(All,T.Item,T.Count);};
	auto Line=[&](const FGXLink& L)
	{
		for (const auto& T:S->Def(L.Kind)->Cost) WWStacks::Add(All,T.Item,T.Count*(1+L.Via.Num()));
		for (const auto& T:L.Load) WWStacks::Add(All,T.Item,1);
	};
	if (X.bLink) {Line(S->Links[I]);return All;}
	if (X.bPlan) {Put(S->Sites[I].Given);return All;}
	const auto& U=S->Units[I];
	Put(S->Def(U.Kind)->Cost);
	if (!UGenesisSave::Valve(U.Kind)) {Put(U.Input);Put(U.Output);}
	for (int32 N=2;N<=U.Mark;N++) Put(UGenesisSave::MarkCost(N,U.Light));
	for (const auto& L:S->Links) if (L.From==U.Id||L.To==U.Id) Line(L);
	return All;
}
// What the held key takes down, in the order of Remove(). What says no for another reason, and what asks for itself (a truck, a boat), is left to it.
bool UGenesisSession::TakesBack()
{
	FGXDoomed X;
	if (S->Sites.IsValidIndex(Plot)) {X.bPlan=true;X.Id=S->Sites[Plot].U.Id;X.Kind=S->Sites[Plot].U.Kind;}
	else if (const auto* U=Target())
	{
		const auto* Air=S->Links.FindByPredicate([&](const FGXLink& L){return L.Kind=="Air"&&L.From==U->Id;});
		if (Air) X=GXDoomedLink(*Air);
		else {X.Id=U->Id;X.Kind=U->Kind;}
	}
	else if (S->Links.IsValidIndex(Link)) X=GXDoomedLink(S->Links[Link]);
	else return true;
	return (!X.bLink&&Bears(X.Id))||FitsAll(WreckGives(X));
}
// Takes down what is marked and what is looked at. What still carries something waits until that is gone, and what the pack has no room for stays. Returns how many went.
int32 UGenesisSession::WreckNow()
{
	TArray<FGXDoomed> All=Doomed;
	if (!WreckAim.Kind.IsNone()&&!All.ContainsByPredicate([&](const FGXDoomed& X){return GXSameDoom(X,WreckAim);})) All.Add(WreckAim);
	int32 Gone=0;
	bool bCarries=false,bFull=false;
	for (bool bOn=true;bOn;)
	{
		bOn=bCarries=bFull=false;
		for (int32 N=All.Num()-1;N>=0;N--)
		{
			const FGXDoomed X=All[N];
			const int32 I=WreckAt(X);
			if (I<0) {if (X.bLink) Gone++;All.RemoveAt(N);continue;} // a line that went with its machine
			if (!X.bLink&&Bears(X.Id)) {bCarries=true;continue;}
			if (!TooMuch(WreckGives(X)).Item.IsNone()) {bFull=true;continue;}
			if (X.Shell.IsValid()) X.Shell->Destroy();
			const int32 Lines0=S->Links.Num();
			Unit=Plot=Link=-1;
			if (X.bLink) EraseLink(I);
			else if (X.bPlan) PlotDrop(I);
			else {Unit=I;Remove();}
			Unit=Plot=Link=-1;
			if (WreckAt(X)<0) {Gone++;All.RemoveAt(N);bOn=true;}
			else bOn|=S->Links.Num()<Lines0; // a port gives back its drone first
		}
	}
	const FString Under1=GX("Üstündə başqa şey duranlar qaldı: əvvəl onları sök","What carries something else still stands: take that down first","Üstünde başka şey duranlar kaldı: önce onları sök");
	FString Says=Gone>0?GX("Söküldü: ","Taken down: ","Söküldü: ")+FString::FromInt(Gone):FString();
	if (bFull) {Self("full");Says+=(Says.IsEmpty()?TEXT(""):TEXT("   "))+GX("Çantaya sığmayan sökülmədi","What the pack has no room for still stands","Çantaya sığmayan sökülmedi");}
	if (bCarries) Says+=(Says.IsEmpty()?TEXT(""):TEXT("   "))+Under1;
	if (!Says.IsEmpty()) {Feedback(Says);if (bCarries||bFull) ToastTime=6;}
	return Gone;
}
void UGenesisSession::WreckTick(float Dt)
{
	if (!bWreck) return;
	auto* PC=Cast<APlayerController>(C->GetController());
	if (!PC||IsModal()||C->bBuild||C->bSwim||Aboard||Driving>=0||bMap||bNote||Frozen()||Planning()) {StopWreck();return;}
	for (int32 I=Doomed.Num()-1;I>=0;I--) if (WreckAt(Doomed[I])<0) {if (Doomed[I].Shell.IsValid()) Doomed[I].Shell->Destroy();Doomed.RemoveAt(I);}
	const FGXDoomed Now=AimWreck();
	if (!GXSameDoom(Now,WreckAim)||(WreckAim.Shell.IsValid()&&WreckAt(WreckAim)<0))
	{
		if (WreckAim.Shell.IsValid()) WreckAim.Shell->Destroy();
		WreckAim=Now;Wrecking=0;
	}
	const int32 Marked=Doomed.IndexOfByPredicate([&](const FGXDoomed& X){return GXSameDoom(X,WreckAim);});
	if (!WreckAim.Kind.IsNone()&&Marked<0) Redden(WreckAim);
	else if (WreckAim.Shell.IsValid()) WreckAim.Shell->Destroy(); // its mark has a skin of its own
	const FKey Hit=WWKey("Strike");
	if (PC->WasInputKeyJustPressed(Hit))
	{
		if (PC->IsInputKeyDown(WWKey("Run")))
		{
			if (Marked>=0) {if (Doomed[Marked].Shell.IsValid()) Doomed[Marked].Shell->Destroy();Doomed.RemoveAt(Marked);C->Sound(C->UiBack,.3f);}
			else if (WreckAim.Kind.IsNone()) {}
			else if (Doomed.Num()>=WreckMost) Feedback(GX("Bir dəfəyə ən çoxu ","At most ","Bir seferde en çok ")+FString::FromInt(WreckMost));
			else {FGXDoomed X=WreckAim;X.Shell.Reset();Redden(X);Doomed.Add(X);C->Sound(C->UiMove,.4f);}
			Wrecking=0;
			return;
		}
		if (!WreckAim.Kind.IsNone()||Doomed.Num()) Wrecking=.001f;
	}
	if (Wrecking<=0) return;
	if (!PC->IsInputKeyDown(Hit)) {Wrecking=0;return;}
	if ((Wrecking+=Dt)<(Doomed.Num()?1.f:UndoHold)) return; // several are a second's thought
	Wrecking=0;
	WreckNow();
}

void UGenesisSession::DrawWreck(AWWHUD& H,float W,float K)
{
	FGXPaint P(H,W,K);
	auto Flat=[&](const FVector& At,FVector2D& Out){const FVector V=H.Project(At);Out=FVector2D(V.X/K,V.Y/K);return V.Z>0;};
	const FVector Eye=C->Camera->GetComponentLocation();
	double Off=0;
	// The edges of the box round it, over all that stands before it; along a line, the line.
	auto Mark=[&](const FGXDoomed& X,bool bAimed)
	{
		const int32 I=WreckAt(X);
		if (I<0) return;
		const FLinearColor V=FGXPen::Faint(GXC::HoloBad,bAimed?.95f:.6f);
		const double Fat=bAimed?2.4:1.6;
		if (X.bLink)
		{
			const auto& L=S->Links[I];
			TArray<FVector> Way;
			if (Lines.IsValidIndex(I)) Way=Lines[I].Path;
			if (Way.Num()<2&&S->Units.IsValidIndex(L.A)&&S->Units.IsValidIndex(L.B)) {FVector From1,To1;WireEnds(S->Units[L.A],S->Units[L.B],From1,To1);Way=Route(From1,FVector::UpVector,To1,FVector::UpVector,true);}
			double Near=1e18;
			for (int32 N=0;N<Way.Num();N++)
			{
				Near=FMath::Min(Near,FVector::Dist(Way[N],Eye));
				FVector2D A,B;
				if (N&&Flat(Way[N-1],A)&&Flat(Way[N],B)) P.Pen.Line(A,B,Fat*2,V,V);
			}
			if (bAimed) Off=Near;
			return;
		}
		const auto& U=X.bPlan?S->Sites[I].U:S->Units[I];
		if (bAimed) Off=FVector::Dist(U.Pos,Eye);
		const auto* Shell=X.Shell.Get();
		if (!Shell||!Shell->GetStaticMeshComponent()->GetStaticMesh()) return;
		const FBox Room=Shell->GetStaticMeshComponent()->GetStaticMesh()->GetBoundingBox();
		const FTransform Where=Shell->GetActorTransform();
		FVector2D Q[8];bool bAll=true;
		for (int32 N=0;N<8;N++) bAll&=Flat(Where.TransformPosition(FVector(N&1?Room.Max.X:Room.Min.X,N&2?Room.Max.Y:Room.Min.Y,N&4?Room.Max.Z:Room.Min.Z)),Q[N]);
		if (bAll) for (int32 N=0;N<8;N++) for (int32 Bit:{1,2,4}) if (!(N&Bit)) P.Pen.Line(Q[N],Q[N|Bit],Fat,V,V);
	};
	const bool bMarked=Doomed.ContainsByPredicate([&](const FGXDoomed& X){return GXSameDoom(X,WreckAim);});
	for (const auto& X:Doomed) Mark(X,GXSameDoom(X,WreckAim));
	if (!bMarked) Mark(WreckAim,true);
	P.Pen.Flush();

	// The bar at the foot of the screen: what goes, and what comes back.
	TArray<FWWStack> Back;
	for (const auto& X:Doomed) for (const auto& T:WreckGives(X)) WWStacks::Add(Back,T.Item,T.Count);
	const bool bAim=WreckAt(WreckAim)>=0;
	if (bAim&&!bMarked) for (const auto& T:WreckGives(WreckAim)) WWStacks::Add(Back,T.Item,T.Count);
	const bool bBears=bAim&&!WreckAim.bLink&&Bears(WreckAim.Id);
	const FString Headline=bAim?Name(WreckAim.Kind):GX("Sökmə","Take down","Sökme");
	FString State=!bAim?GX("Sökmək istədiyin şeyə bax, 100 m-ə qədər","Look at what is to go, up to 100 m away","Sökmek istediğin şeye bak, 100 m'ye kadar")
		:FString::Printf(TEXT("%.0f m"),Off/100)+(WreckAim.bPlan?GX("   Plan","   A plan","   Plan"):FString())+(bBears?GX("   Üstündə başqa şey durur","   It carries something else","   Üstünde başka şey duruyor"):FString());
	if (Doomed.Num()) State+=GX("   Seçilib: ","   Marked: ","   Seçildi: ")+FString::Printf(TEXT("%d / %d"),Doomed.Num(),WreckMost);
	const TCHAR* const Bold=TEXT("SemiBold");
	const FString Runs=WWKeySays("Run"),Shuts=WWKeySays("Pocket"),Strikes=WWKeySays("Strike");
	const bool bMouse=WWKey("Strike")==EKeys::LeftMouseButton;
	struct FHint {TArray<FString> Caps;bool bHit;FString Say;}; // bHit: the button after the keys
	const FHint Hints1[]={{{},true,Doomed.Num()?GX("Basılı saxla: hamısını sök","Hold: take all down","Basılı tut: hepsini sök"):GX("Basılı saxla: sök","Hold: take down","Basılı tut: sök")},
		{{Runs},true,bMarked?GX("Seçimdən çıxar","Unmark","Seçimden çıkar"):GX("Bir neçəsini seç","Mark several","Birkaçını seç")},{{Shuts},false,GX("Bağla","Close","Kapat")}};
	auto CapLong=[&](const FString& V){return FMath::Max(32.f,P.Long(V,19.2f,Bold)+18);};
	float Row=-34;
	for (const auto& X:Hints1) {Row+=38+P.Long(X.Say,19);for (const auto& V:X.Caps) Row+=CapLong(V)+6;if (X.bHit) Row+=(bMouse?24:CapLong(Strikes))+6;}
	const float Head=FMath::Max(P.Long(Headline,34,Bold),P.Long(State,19));
	const int32 Shown1=FMath::Min(Back.Num(),FMath::Max(0,int32((W-96-Head-90)/112))),Rest=Back.Num()-Shown1;
	const float Tiles=Shown1*112+(Rest>0?50:0);
	const float Wide=FMath::Min(W-96,52+FMath::Max(Head+(Tiles>0?Tiles+30:0),Row)),High=146,Left=(W-Wide)/2,Top=Left<510?700:1015-High;
	if (Left>=510) {BarAt=GFrameCounter;BarTop=Top;}
	P.Box(Left,Top,Wide,High,GXC::Panel);P.Box(Left,Top,4,High,GXC::HoloBad);
	P.Write(Headline,Left+26,Top+34,34,GXC::Text,Bold);
	P.Write(State,Left+26,Top+66,19,bBears?GXC::HoloBad:GXC::Smoky);
	float X0=Left+Wide-26-Tiles;
	for (int32 I=0;I<Shown1;I++,X0+=112)
	{
		P.Box(X0,Top+22,48,48,GXC::Hair);
		Icon(H,Back[I].Item,X0+24,Top+46,44,K);
		P.Write(FString::Printf(TEXT("+%d"),Back[I].Count),X0+56,Top+46,22,GXC::Text,Bold);
	}
	if (Rest>0) P.Write(FString::Printf(TEXT("... %d"),Rest),X0,Top+46,20,GXC::Smoky);
	P.Box(Left+4,Top+90,Wide-4,1,GXC::Dim);
	float X1=Left+(Wide-Row)/2;
	for (const auto& X:Hints1)
	{
		for (const auto& V:X.Caps) X1+=P.Cap(V,X1,Top+118)+6;
		if (X.bHit) X1+=(bMouse?P.Mouse(X1,Top+118,false):P.Cap(Strikes,X1,Top+118))+6;
		X1+=38+P.Write(X.Say,X1+4,Top+118,19,GXC::Smoky);
	}
	if (Wrecking>0) P.Box(Left,Top+High-3,Wide*FMath::Min(1.f,Wrecking/(Doomed.Num()?1.f:UndoHold)),3,GXC::HoloBad);
}

// dev: the end of PortTest, part of -gxeratest. What is taken down from afar gives back all that is in it, and what carries waits.
void UGenesisSession::WreckTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS WRECK ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS WRECK FAIL: %s"),What);}};
	const FVector There=Land(C->GetActorLocation()+FVector(4000,3000,0));
	if (There.Z<-1000000||!S->Def("Chest")||!S->Def("Base")||!S->Def("Wall")) return;
	const int32 Stood=S->Units.Num(),Ran=S->Links.Num(),Drawn=S->Sites.Num();
	auto Mark=[&](int32 I){FGXDoomed X;X.Id=S->Units[I].Id;X.Kind=S->Units[I].Kind;return X;};
	// Everything that the pack and the bags on the ground hold.
	auto Owned=[&](FName Item){int32 N=C->Inventory->CountOf(Item);for (const auto& D:S->Drops) N+=WWStacks::Count(D.Output,Item);return N;};
	const auto Lay0=S->Drops;
	C->Inventory->SetStacks({});
	AddUnit("Chest",There,0);S->Units.Last().Input={{"Stone",SlotMost*PackRoom()},{"IronOre",500}};
	AddUnit("Chest",There+FVector(600,0,0),0);S->Units.Last().Input={{"Stone",20},{"Coal",30}};
	const int32 Stones=Owned("Stone"),Ores=Owned("IronOre"),Coals=Owned("Coal");
	Doomed={Mark(Stood),Mark(Stood+1)};WreckAim=FGXDoomed();
	const int32 Lists0=WWStacks::Count(WreckGives(Doomed[0]),"Stone");
	const int32 Gone=WreckNow();
	Expect(Lists0>=SlotMost*PackRoom()&&Gone==1&&S->Units.Num()==Stood+1&&WWStacks::Count(S->Units[Stood].Input,"Stone")==SlotMost*PackRoom(),TEXT("of two marked chests the one stays that holds more than the pack"));
	Expect(Owned("Stone")>=Stones+20&&Owned("Coal")>=Coals+30&&S->Drops.Num()==Lay0.Num(),TEXT("and of the other nothing is lost and nothing lies on the ground"));
	S->Units[Stood].Input={{"IronOre",40}};C->Inventory->SetStacks({});
	Doomed={Mark(Stood)};WreckAim=FGXDoomed();
	Expect(WreckNow()==1&&S->Units.Num()==Stood&&Owned("IronOre")>=Ores+40,TEXT("emptied, it goes as well"));
	// A wall stands on its foundation.
	AddUnit("Base",There,0);
	const int32 Under1=S->Units.Last().Id;
	AddUnit("Wall",There+FVector(0,0,20),0,Under1);
	Doomed.Reset();WreckAim=Mark(Stood);
	Expect(WreckNow()==0&&S->Units.Num()==Stood+2,TEXT("a foundation stays while a wall stands on it"));
	Doomed={Mark(Stood),Mark(Stood+1)};
	Expect(WreckNow()==2&&S->Units.Num()==Stood,TEXT("marked with its wall, both go"));
	// A plan that is half paid.
	AddSite("Chest",There,0,0);
	S->Sites.Last().Given={{"Wood",3}};
	const int32 Woods0=Owned("Wood");
	Doomed.Reset();WreckAim=FGXDoomed();WreckAim.bPlan=true;WreckAim.Id=S->Sites.Last().U.Id;WreckAim.Kind="Chest";
	Expect(WreckNow()==1&&S->Sites.Num()==Drawn&&Owned("Wood")==Woods0+3,TEXT("a plan gives back what was laid in"));
	// One wire of two poles.
	AddUnit("Pole",There,0);AddUnit("Pole",There+FVector(900,0,0),0);
	AddLink(S->Units[Stood].Id,S->Units[Stood+1].Id,"Wire");
	Doomed.Reset();WreckAim=GXDoomedLink(S->Links.Last());
	Expect(WreckNow()==1&&S->Links.Num()==Ran&&S->Units.Num()==Stood+2,TEXT("a wire goes and its poles stay"));
	while (S->Units.Num()>Stood) {Unit=S->Units.Num()-1;Remove();}
	StopWreck();
	for (int32 I=Items.Num()-1;I>=0;I--) // the bags this has left
		if (Items[I].Id<0&&!Lay0.ContainsByPredicate([&](const FGXUnit& U){return U.Id==-Items[I].Id;})) {if (Items[I].Model.IsValid()) Items[I].Model->Destroy();Items.RemoveAt(I);}
	S->Drops=Lay0;
	Unit=Plot=Link=-1;
#endif
}
#undef GX

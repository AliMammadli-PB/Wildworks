// Plans: what the player sets down without having all the materials. It stands there as a drawing, tells what it still needs,
// takes it piece by piece, and is the real building as soon as the last piece is in.
#include "GenesisSession.h"
#include "GenesisPen.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "WWSettings.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture.h"
#include "Materials/MaterialInstanceDynamic.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))

static int32 GXSum(const TArray<FWWStack>& V) {int32 N=0;for (const auto& T:V) N+=T.Count;return N;}
static float GXShare(const FGXSite& P,const FGenesisDef* D) {return D?float(GXSum(P.Given))/FMath::Max(1,GXSum(D->Cost)):0;}

// ---- the drawing
// Every part of the thing in one see-through skin that keeps the light and dark of the part's own picture (Tools/hologram.py).
void UGenesisSession::Holo(AStaticMeshActor* A)
{
	if (!A) return;
	auto* Root=A->GetStaticMeshComponent();
	// What a building gets beside its body when it stands belongs to its drawing too.
	struct FExtra {FName Of,Has;FVector At;float Turn;};
	static const FExtra Extras[]={{"Door","DoorFrame",FVector::ZeroVector,0},{"Windmill","Rotor",FVector(62,0,742),0},{"OilRig","Beam",FVector(0,0,252),0},{"Forester","Grab",FVector(-46,34,197),-67},{"MinerBig","MinerHead",FVector(-20,0,0),0},{"MinerBig","MinerAuger",FVector(-20,0,0),0},{"MinerBig","MinerWheel",FVector(101,-57,96),0}};
	for (const auto& X:Extras) if (Root->GetStaticMesh()&&Root->GetStaticMesh()==Model(X.Of))
	{
		auto* More=NewObject<UStaticMeshComponent>(A);
		More->SetMobility(EComponentMobility::Movable);
		More->SetupAttachment(Root);
		More->SetStaticMesh(Model(X.Has));
		More->SetRelativeLocationAndRotation(X.At,FRotator(0,X.Turn,0));
		More->SetCollisionProfileName("NoCollision");
		More->RegisterComponent();
		A->AddInstanceComponent(More);
	}
	auto* Skin=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Hologram.M_Hologram"),nullptr,LOAD_NoWarn|LOAD_Quiet);
	if (!Skin) Skin=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/M_Preview.M_Preview")); // not made yet
	A->ForEachComponent<UStaticMeshComponent>(false,[&](UStaticMeshComponent* M)
	{
		for (int32 I=0;I<M->GetNumMaterials();I++)
		{
			UTexture* Picture=nullptr;
			if (const auto* Worn=M->GetMaterial(I)) for (const FName Param:{FName("BaseColorTexture"),FName("BaseColor"),FName("Color"),FName("Diffuse")}) if (Worn->GetTextureParameterValue(FHashedMaterialParameterInfo(Param),Picture)&&Picture) break;
			if (Picture&&Picture->VirtualTextureStreaming) Picture=nullptr; // the skin reads only plain ones
			auto* MID=UMaterialInstanceDynamic::Create(Skin,M);
			if (Picture) MID->SetTextureParameterValue("Picture",Picture);
			MID->SetScalarParameterValue("Pictured",Picture?1.f:0.f);
			M->SetMaterial(I,MID);
		}
		M->SetCastShadow(false);
		M->SetRenderCustomDepth(true); // by it the skin finds its nearest layer and the edges
	});
}
void UGenesisSession::HoloTint(AStaticMeshActor* A,FLinearColor V,float Done) const
{
	if (!A) return;
	const FBox Whole=A->GetComponentsBoundingBox(true);
	A->ForEachComponent<UStaticMeshComponent>(false,[&](UStaticMeshComponent* M)
	{
		for (int32 I=0;I<M->GetNumMaterials();I++) if (auto* MID=Cast<UMaterialInstanceDynamic>(M->GetMaterial(I)))
		{
			MID->SetVectorParameterValue("Color",V);
			MID->SetScalarParameterValue("Done",Done);
			MID->SetScalarParameterValue("Foot",float(Whole.Min.Z));
			MID->SetScalarParameterValue("Tall",float(FMath::Max(1.,Whole.GetSize().Z)));
		}
	});
}

// ---- where they stand
void UGenesisSession::AddSite(FName K,FVector Where,float Heading,int32 Parent)
{
	auto& P=S->Sites.AddDefaulted_GetRef();
	P.U.Id=S->NextId++;P.U.Kind=K;P.U.Pos=Where;P.U.Yaw=Heading;P.U.Parent=Parent;P.U.Big=K=="Miner"&&Shape(K)!=K;
	SpawnSite(P);
}
void UGenesisSession::SpawnSite(const FGXSite& P)
{
	auto* A=Spawn(Shape(P.U.Kind,P.U.Big),P.U.Pos,P.U.Yaw,false);
	Holo(A);
	HoloTint(A,GXC::HoloPlan,GXShare(P,S->Def(P.U.Kind)));
	A->ForEachComponent<UStaticMeshComponent>(false,[](UStaticMeshComponent* M){M->SetCullDistance(12000);});
	SiteBodies.Add(A);
}
const FGXUnit* UGenesisSession::PieceOf(int32 Id) const
{
	if (const int32* At=S->Index.Find(Id);At&&S->Units.IsValidIndex(*At)) return &S->Units[*At];
	const auto* P=Id>0?S->Sites.FindByPredicate([&](const FGXSite& X){return X.U.Id==Id;}):nullptr;
	return P?&P->U:nullptr;
}
bool UGenesisSession::Bears(int32 Id) const
{
	bool bAny=false;
	EachPiece([&](const FGXUnit& U){bAny|=U.Parent==Id;});
	return bAny;
}
// The nearest plan the look goes through, by its box: a plan has no body. One he stands in is not looked at.
int32 UGenesisSession::FindSite(FVector Eye,FVector Way,double Far,FVector& On,FVector& Out) const
{
	int32 Best=-1;
	double Near=Far;
	for (int32 I=0;I<S->Sites.Num();I++)
	{
		const auto& U=S->Sites[I].U;
		const auto* Mesh=Models.Find(U.Big?Shown(U.Kind):U.Kind);
		if (!Mesh||!*Mesh||FVector::DistSquared(U.Pos,Eye)>FMath::Square(Far+2500)) continue;
		const FBoxSphereBounds B=(*Mesh)->GetBounds();
		const FQuat R=FRotator(0,U.Yaw,0).Quaternion();
		const FVector P=R.UnrotateVector(Eye-U.Pos)-B.Origin,D=R.UnrotateVector(Way);
		double From=-1e9,To=1e9;
		int32 Face=0;
		for (int32 A=0;A<3;A++)
		{
			const double Half=FMath::Max(1.,B.BoxExtent[A]);
			if (FMath::Abs(D[A])<1e-6) {if (FMath::Abs(P[A])>Half) To=-1e9;continue;}
			const double T0=(-FMath::Sign(D[A])*Half-P[A])/D[A],T1=(FMath::Sign(D[A])*Half-P[A])/D[A];
			if (T0>From) {From=T0;Face=A;}
			To=FMath::Min(To,T1);
		}
		if (From<=0||From>To||From>=Near) continue;
		Near=From;Best=I;
		On=Eye+Way*From;
		FVector N(0);
		N[Face]=-FMath::Sign(D[Face]);
		Out=R.RotateVector(N);
	}
	return Best;
}
void UGenesisSession::DraftOrNot()
{
	const auto& D=*S->Def(Building);
	bDraft=Valid&&(!CanMake(D)||S->Sites.ContainsByPredicate([&](const FGXSite& P){return P.U.Id==Support;}));
	if (!CanDraft(D)) Valid=bDraft=false;
}

// ---- filling one
bool UGenesisSession::PlotFeed(bool bSay,bool bQuiet)
{
	if (!S->Sites.IsValidIndex(Plot)) return false;
	auto& P=S->Sites[Plot];
	const auto* D=S->Def(P.U.Kind);
	if (!D) return false;
	if (P.U.Parent>0&&S->Sites.ContainsByPredicate([&](const FGXSite& X){return X.U.Id==P.U.Parent;}))
	{
		if (bSay) Feedback(GX("Əvvəlcə bunun altındakı planı tamamla","First finish the plan it stands on","Önce altındaki planı tamamla"));
		return false;
	}
	FGenesisDef Lack;
	Lack.Item=D->Item;
	FName Next;
	int32 Left=0;
	for (const auto& T:D->Cost) if (const int32 Need=S->Lacks(P,T.Item);Need>0)
	{
		FWWStack Short;Short.Item=T.Item;Short.Count=Need;
		Lack.Cost.Add(Short);Left+=Need;
		if (Next.IsNone()&&Has(T.Item)>0) Next=T.Item;
	}
	if (Left>0&&Next.IsNone())
	{
		if (bSay) Feedback(WhyNot(Lack));
		return false;
	}
	if (Left<=1)
	{
		// The last piece gives it a body: nobody may stand where it will be.
		const FQuat R=FRotator(0,P.U.Yaw,0).Quaternion();
		FVector Middle;
		const FVector Half=RoomOf(P.U.Kind,P.U.Pos,R,Middle);
		const auto* Me=C->GetCapsuleComponent();
		const FVector Off=R.UnrotateVector(Me->GetComponentLocation()-Middle).GetAbs()-Half;
		if (Off.X<Me->GetScaledCapsuleRadius()&&Off.Y<Me->GetScaledCapsuleRadius()&&Off.Z<Me->GetScaledCapsuleHalfHeight())
		{
			if (bSay||!bQuiet) Feedback(GX("Bir az kənara çəkil: sən onun yerində durursan","Step aside: you stand where it goes","Biraz kenara çekil: onun yerinde duruyorsun"));
			return false;
		}
	}
	if (Left>0)
	{
		FWWStack One;One.Item=Next;One.Count=1;
		Pay({One});
		WWStacks::Add(P.Given,Next,1);
		if (!bQuiet) C->Sound(C->PickSounds,.5f);
	}
	if (S->Filled(P)) PlotDone(Plot);
	else if (SiteBodies.IsValidIndex(Plot)) HoloTint(SiteBodies[Plot].Get(),GXC::HoloPlan,GXShare(P,D));
	return true;
}
void UGenesisSession::PlotDone(int32 I)
{
	const FGXUnit U=S->Sites[I].U;
	if (SiteBodies[I].IsValid()) SiteBodies[I]->Destroy();
	SiteBodies.RemoveAt(I);S->Sites.RemoveAt(I);
	Plot=-1;
	AddUnit(U.Kind,U.Pos,U.Yaw,U.Parent,U.Id,U.Big);
	TrimAt=-1;
	AfterBuilt();
	if (Action<=0) {Action=ActionLength=.42f;Pending="Build";}
	Feedback(Name(U.Kind)+GX("   quruldu","   is built","   kuruldu"));
}
void UGenesisSession::PlotDrop(int32 I)
{
	if (Bears(S->Sites[I].U.Id)) {Feedback(GX("Əvvəlcə bunun üstündə duranları sök","First take down what stands on it","Önce bunun üstünde duranları sök"));return;}
	const auto Back=S->Sites[I].Given;
	if (SiteBodies[I].IsValid()) SiteBodies[I]->Destroy();
	SiteBodies.RemoveAt(I);S->Sites.RemoveAt(I);
	Plot=-1;
	for (const auto& T:Back) Stow(T.Item,T.Count);
}
// E held on a plan: a piece at once, and after a moment one after another.
void UGenesisSession::PlotTick(float Dt,bool bHeld)
{
	if (!bHeld||C->bBuild||IsModal()||Frozen()) {PlotHeld=0;return;}
	if (PlotHeld<=0) return;
	PlotHeld+=Dt;
	if (PlotHeld<PlotWait+PlotEach) return;
	PlotHeld-=PlotEach;
	PlotFeed(false);
}

// ---- on the screen
// The numbers over the plans near by, so that he sees from afar which one still waits.
void UGenesisSession::DrawSites(AWWHUD& H,float W,float K)
{
	FGXSheet Sheet{H.Canvas,K};
	const FVector Eye=C->Camera->GetComponentLocation();
	for (int32 I=0;I<S->Sites.Num();I++)
	{
		const auto& P=S->Sites[I];
		const auto* D=S->Def(P.U.Kind);
		const double Away=FVector::Dist(P.U.Pos,Eye);
		if (I==Plot||!D||Away>2500||!SiteBodies.IsValidIndex(I)||!SiteBodies[I].IsValid()) continue;
		const FBox Whole=SiteBodies[I]->GetComponentsBoundingBox(true);
		const FVector At=H.Project(FVector(Whole.GetCenter().X,Whole.GetCenter().Y,FMath::Min(Whole.Max.Z+25,Eye.Z+160)));
		const float X=At.X/K,Y=At.Y/K,A=FMath::Clamp(float(2500-Away)/600,0.f,1.f);
		if (At.Z<=0||X<60||X>W-60||Y<90||Y>640) continue;
		const FString Said=FString::Printf(TEXT("%d / %d"),GXSum(P.Given),GXSum(D->Cost));
		const float Wide=Sheet.Long(Said,17,true)+22;
		Sheet.Box(X-Wide/2,Y-14,Wide,28,FGXPen::Faint(FGXSheet::Ink(),.85f*A));
		Sheet.Box(X-Wide/2,Y+12,Wide*GXShare(P,D),2,FGXPen::Faint(GXC::HoloPlan,A));
		Sheet.Word(Said,X,Y-1,17,FGXPen::Faint(GXC::Text,A),1,true);
	}
}
// What is being placed, or the plan looked at: its name and how it stands with it, what it takes and what there is of that, and the keys.
void UGenesisSession::DrawBuildBar(AWWHUD& H,float W,float K)
{
	struct FCell {FName Item;int32 Have,Need;FString More;};
	const bool bPlan=!C->bBuild;
	if (bPlan?!S->Sites.IsValidIndex(Plot):Building.IsNone()) return;
	const FName Of=bPlan?S->Sites[Plot].U.Kind:Building;
	const auto* D=S->Def(Of);
	if (!D) return;
	const bool bLink=D->Group=="Link",bLaid=UGenesisSave::Laid(Of);
	const FString LeftM=FGXSheet::Click(),WheelM=FGXSheet::Wheel(),Turns=WWKeyName(WWKey("Turn")),Strikes=WWKey("Strike")==EKeys::LeftMouseButton?LeftM:WWKeyName(WWKey("Strike"));
	FString State;
	FLinearColor Mark=GXC::Copper;
	TArray<FCell> Cells;
	TArray<FGXHint> Keys;
	if (bPlan)
	{
		const auto& P=S->Sites[Plot];
		Mark=GXC::HoloPlan;
		bool bCan=false;
		for (const auto& T:D->Cost)
		{
			const int32 Need=S->Lacks(P,T.Item),Own=Has(T.Item);
			bCan|=Need>0&&Own>0;
			Cells.Add({T.Item,T.Count-Need,T.Count,Need>0?FString::Printf(TEXT("%s %d"),*GX("səndə","you have","sende"),Own):FString()});
		}
		State=bCan?GX("Plan: materialları əlavə et","A plan: add the materials","Plan: malzemeleri ekle"):GX("Plan: material çatmır","A plan: materials are missing","Plan: malzeme eksik");
		if (bCan)
		{
			Keys.Add({{WWKeyName(WWKey("Take"))},GX("Bir-bir əlavə et","Add one","Tek tek ekle")});
			Keys.Add({{Strikes},GX("Hamısını əlavə et","Add all","Hepsini ekle")});
		}
		Keys.Add({{WWKeyName(WWKey("Undo"))},GX("Sök","Take down","Sök")});
	}
	else
	{
		const int32 Times=bLaid?1+BeltPosts.Num():1;
		for (const auto& T:D->Cost) Cells.Add({T.Item,Has(T.Item),T.Count*Times,FString()});
		if (bLink)
		{
			State=Of=="Wire"?StartId?GX("İkinci yuvanı seç","Select the second socket","İkinci prizi seç"):GX("Yuva seç","Select a socket","Priz seç")
				:!StartId?GX("Çıxış və ya giriş seç","Select an output or an input","Çıkış veya giriş seç")
				:StartOut?bLaid?GX("Giriş seç və ya yerə dirək qoy","Select an input, or set a post on the ground","Giriş seç veya yere direk koy"):GX("Giriş seç","Select an input","Giriş seç")
				:bLaid?GX("Çıxış seç və ya yerə dirək qoy","Select an output, or set a post on the ground","Çıkış seç veya yere direk koy"):GX("Çıxış seç","Select an output","Çıkış seç");
			Keys.Add({{Strikes},GX("Seç","Select","Seç")});
			if (bLaid&&StartId) Keys.Add({{WheelM},GX("Hündürlük","Height","Yükseklik")+FString::Printf(TEXT("  %.1f m"),(62+BeltUp)/100.f)});
			if (bLaid&&!BeltPosts.IsEmpty()) Keys.Add({{Turns},GX("Dirəyi geri al","Take the post back","Direği geri al")});
		}
		else
		{
			const bool bShown=Preview.IsValid()&&!Preview->IsHidden();
			Mark=!bShown?GXC::Muted:!Valid?GXC::HoloBad:bDraft?GXC::HoloPlan:GXC::HoloFits;
			State=!bShown?GX("Yer seç","Choose a place","Yer seç"):!Valid?WhyNotHere():bDraft?GX("Plan kimi qoyulur, materialı sonra əlavə edərsən","Goes down as a plan, add the materials later","Plan olarak konur, malzemeyi sonra eklersin"):GX("Qurula bilər","It fits here","Kurulabilir");
			if (Valid) Keys.Add({{Strikes},bDraft?GX("Planı qoy","Set the plan","Planı koy"):GX("Qur","Build","Kur")});
			Keys.Add({{WheelM,Turns},GX("Döndər","Turn","Döndür")});
			const FString Runs=WWKeyName(WWKey("Run"));
			if (Of=="Platform") Keys.Add({{Runs,WheelM},GX("Hündürlük","Height","Yükseklik")+(Raise>0?FString::Printf(TEXT("  +%d m"),Raise/100):FString())});
			if (Of=="RoofSlope"||Of=="RoofPeak") Keys.Add({{Runs,WheelM},GX("Bir və ya iki tərəfə","One fall or two","Tek veya çift eğim")});
		}
	}

	FGXSheet Sheet{H.Canvas,K};
	const float Pad=26,Tile=46,Between=26;
	const FString Headline=Name(Of);
	const float Head=FMath::Max(Sheet.Long(Headline,30,true),Sheet.Long(State,18,false));
	float Tiles=0,Row=0;
	auto CellWide=[&](const FCell& X)
	{
		const float Num=Sheet.Long(FString::Printf(TEXT("%d / %d"),X.Have,X.Need),21,true)+(X.More.IsEmpty()?0:9+Sheet.Long(X.More,15,false));
		return Tile+10+FMath::Max(Num,Sheet.Long(Name(X.Item),15,false));
	};
	for (const auto& X:Cells) Tiles+=Between+CellWide(X);
	for (const auto& X:Keys) Row+=Sheet.HintLong(X)+(Row>0?34:0);
	const bool bTiles=Head+Tiles+20+2*Pad<=W-96; // a long reason needs the room
	const float Wide=FMath::Min(W-96,2*Pad+FMath::Max(Head+(bTiles&&!Cells.IsEmpty()?Tiles+20:0),Row)),High=142,Left=(W-Wide)/2,Top=700;
	Sheet.Panel(Left,Top,Wide,High,Mark);
	Sheet.Word(Headline,Left+Pad,Top+33,30,GXC::Text,0,true);
	Sheet.Word(State,Left+Pad,Top+62,18,Mark,0,false);
	if (bTiles)
	{
		float X0=Left+Wide-Pad-Tiles+Between;
		if (!Cells.IsEmpty()) Sheet.Box(X0-Between/2-10,Top+20,1,54,FGXSheet::Hair());
		for (const auto& X:Cells)
		{
			const bool bEnough=X.Have>=X.Need;
			Sheet.Box(X0,Top+24,Tile,Tile,FGXSheet::Cell());
			Icon(H,X.Item,X0+Tile/2,Top+24+Tile/2,Tile-6,K);
			if (bPlan) Sheet.Box(X0,Top+24+Tile-3,Tile*float(X.Have)/FMath::Max(1,X.Need),3,bEnough?GXC::HoloFits:GXC::HoloPlan);
			const FString Num=FString::Printf(TEXT("%d / %d"),X.Have,X.Need);
			Sheet.Word(Num,X0+Tile+10,Top+37,21,bEnough?GXC::HoloFits:bPlan?GXC::Text:GXC::HoloBad,0,true);
			if (!X.More.IsEmpty()) Sheet.Word(X.More,X0+Tile+19+Sheet.Long(Num,21,true),Top+38,15,GXC::Muted,0,false);
			Sheet.Word(Name(X.Item),X0+Tile+10,Top+60,15,GXC::Muted,0,false);
			X0+=CellWide(X)+Between;
		}
	}
	Sheet.Box(Left+4,Top+88,Wide-4,1,FGXSheet::Hair());
	float X1=Left+(Wide-Row)/2;
	for (const auto& X:Keys) X1+=Sheet.Hint(X,X1,Top+115)+34;
	if (Undoing>0) Sheet.Box(Left,Top+High-3,Wide*FMath::Min(1.f,Undoing/UndoHold),3,GXC::HoloBad); // held long enough, it comes down
}

void UGenesisSession::PlotTest()
{
#if !UE_BUILD_SHIPPING
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS SITES ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS SITES FAIL: %s"),What);}};
	const auto Bag=C->Inventory->GetStacks();
	const float Reach1=ChestReach;
	const int32 Had=S->Units.Num(),Drawn=S->Sites.Num(),WasUnit=Unit,WasPlot=Plot;
	const FVector Home=Land(C->GetActorLocation()+FVector(2600,1400,0));
	const auto* D=S->Def("Chest");
	if (!D||Home.Z<-1000000) return;
	ChestReach=0;StoresAt=0;C->Inventory->SetStacks({});
	AddSite("Chest",Home,15,0);
	Plot=S->Sites.Num()-1;
	const int32 Id=S->Sites[Plot].U.Id,All=GXSum(D->Cost);
	Expect(S->Sites.Num()==Drawn+1&&SiteBodies.Num()==S->Sites.Num()&&S->Units.Num()==Had,TEXT("a plan stands without a single material, and is no building"));
	Expect(!PlotFeed(false)&&S->Sites[Plot].Given.IsEmpty(),TEXT("nothing in the pack, nothing added"));
	FVector On,Out;
	const FVector From=Home+FVector(-600,0,150);
	Expect(FindSite(From,(Home+FVector(0,0,40)-From).GetSafeNormal(),1050,On,Out)==Plot&&FVector::Dist(On,Home)<200,TEXT("it is found by looking at it"));
	Expect(FindSite(From,FVector(-1,0,0),1050,On,Out)<0,TEXT("and not by looking away"));
	Expect(PlotAt("Chest",Home+FVector(20,0,0),40,0)==Plot&&PlotAt("Chest",Home+FVector(700,0,0),0,0)<0&&PlotAt("Chest",Home,0,Id)<0,TEXT("its place is taken, the one beside it is free"));
	C->Inventory->SetStacks(D->Cost);
	Expect(PlotFeed(false)&&GXSum(S->Sites[Plot].Given)==1&&GXSum(C->Inventory->GetStacks())==All-1,TEXT("one piece at a time"));
	PlotDrop(Plot);
	Expect(S->Sites.Num()==Drawn&&SiteBodies.Num()==Drawn&&GXSum(C->Inventory->GetStacks())==All,TEXT("taken down, it gives back what was in it"));
	AddSite("Chest",Home,15,0);
	Plot=S->Sites.Num()-1;
	const int32 Next=S->Sites[Plot].U.Id;
	int32 Steps=0;
	while (Steps<200&&PlotFeed(false,true)) Steps++;
	const int32* At=S->Index.Find(Next);
	Expect(Steps==All&&S->Sites.Num()==Drawn&&S->Units.Num()==Had+1&&Bodies.Num()==S->Units.Num()&&At&&S->Units[*At].Kind=="Chest"&&C->Inventory->GetStacks().IsEmpty(),TEXT("the last piece makes it the real thing, under the same number"));
	if (At) {Unit=*At;Remove();}
	Expect(S->Units.Num()==Had,TEXT("which comes down like any other"));
	// A wall planned on a planned floor waits for the floor.
	AddSite("Base",Home+FVector(0,0,40),0,0);
	const int32 Low1=S->Sites.Last().U.Id;
	AddSite("Wall",Home+FVector(150,0,40),0,Low1);
	C->Inventory->SetStacks(S->Def("Wall")->Cost);
	Plot=S->Sites.Num()-1;
	Expect(PieceOf(Low1)&&Bears(Low1)&&!PlotFeed(false),TEXT("what stands on a plan waits for it"));
	Plot=S->Sites.Num()-2;PlotDrop(Plot);
	Expect(S->Sites.Num()==Drawn+2,TEXT("a plan that bears another is not taken away under it"));
	PlotDrop(S->Sites.Num()-1);PlotDrop(S->Sites.Num()-1);
	Expect(S->Sites.Num()==Drawn&&SiteBodies.Num()==Drawn,TEXT("and all of it is gone again"));
	Plot=WasPlot;Unit=WasUnit;ChestReach=Reach1;StoresAt=0;ToastTime=0;Action=0;Pending=NAME_None;
	C->Inventory->SetStacks(Bag);
#endif
}
#undef GX

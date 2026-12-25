// Plans: what the player sets down without having all the materials. It stands there as a drawing, tells what it still needs,
// takes it piece by piece, and is the real building as soon as the last piece is in.
#include "GenesisSession.h"
#include "GenesisCoop.h"
#include "GenesisPaint.h"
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
	static const FExtra Extras[]={{"Door","DoorFrame",FVector::ZeroVector,0},{"PlayerHouse","PlayerHouseDoor",FVector(243,47.5,0),0},{"PlayerHouse","PlayerHousePanes",FVector::ZeroVector,0},{"BigHouse","BigHousePanes",FVector::ZeroVector,0},{"Windmill","Rotor",FVector(62,0,742),0},{"OilRig","Beam",FVector(0,0,252),0},{"Forester","Grab",FVector(-46,34,197),-67},{"MinerBig","MinerHead",FVector(-20,0,0),0},{"MinerBig","MinerAuger",FVector(-20,0,0),0},{"MinerBig","MinerWheel",FVector(101,-57,96),0},
		{"PressBig","PressRam",FVector(0,0,162),0},{"PressBig","PressGuard",FVector(0,96,208),0},{"SmelterBig","SmelterGate",FVector(135,0,62),0}, // as in DressWorks
		{"FuelGenBig","FuelGenFanA",FVector(-186,-62,349),0},{"FuelGenBig","FuelGenFanB",FVector(-52,-62,349),0},{"FuelGenBig","FuelGenWheel",FVector(194,-40,110),0},{"FuelGenBig","FuelGenFlap",FVector(312,-58,453),0},
		{"CoalGenBig","CoalGenFan",FVector(244,-90,302),0},{"CoalGenBig","CoalGenWheel",FVector(192,-34,124),0},{"BioGenBig","BioGenFan",FVector(296,-6,312),0},{"BioGenBig","BioGenWheel",FVector(220,-26,92),0},{"FusionBig","FusionFan",FVector(322,-60,402),0},
		{"BatteryBig","BatteryFan",FVector(-72,-10,238),0},{"BatterySBig","BatterySFanA",FVector(-150,-13,274),0},{"BatterySBig","BatterySFanB",FVector(150,-13,274),0}};
	auto Add=[&](FName Look,const FVector& At,float Heading)
	{
		auto* More=NewObject<UStaticMeshComponent>(A);
		More->SetMobility(EComponentMobility::Movable);
		More->SetupAttachment(Root);
		More->SetStaticMesh(Model(Look));
		More->SetRelativeLocationAndRotation(At,FRotator(0,Heading,0));
		More->SetCollisionProfileName("NoCollision");
		More->RegisterComponent();
		A->AddInstanceComponent(More);
	};
	for (const auto& X:Extras) if (Root->GetStaticMesh()&&Root->GetStaticMesh()==Model(X.Of)) Add(X.Has,X.At,X.Turn);
	if (Root->GetStaticMesh()&&Root->GetStaticMesh()==Model("BigHouse")) HouseLeaves([&](FName Look,const FVector& At,float Turn){if (Model(Look)) Add(Look,At,Turn);});
	for (const auto& P:Pieces()) if (!P.At.IsZero()&&Root->GetStaticMesh()&&Root->GetStaticMesh()==Model(Large(P.Of)->Look)) Add(P.Look,P.At,0);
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
		M->bDisallowNanite=true;M->MarkRenderStateDirty(); // Nanite draws nothing see-through: the big house's plan stood there in the engine's grey chequers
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
	P.U.Id=S->NextId++;P.U.Kind=K;P.U.Pos=Where;P.U.Yaw=Heading;P.U.Parent=Parent;P.U.Big=Shape(K)!=K;
	SpawnSite(P);
}
void UGenesisSession::SpawnSite(const FGXSite& P)
{
	auto* A=Spawn(Shape(P.U.Kind,P.U.Big),P.U.Pos,P.U.Yaw,false);
	if (LampHangs(P.U)) Relamp(A,true);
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
	auto Over=S->Sites[I].Given; // what it no longer costs: a price may have come down since it was planned
	for (const auto& T:S->Def(U.Kind)->Cost) WWStacks::Add(Over,T.Item,-FMath::Min(T.Count,WWStacks::Count(Over,T.Item)));
	if (SiteBodies[I].IsValid()) SiteBodies[I]->Destroy();
	SiteBodies.RemoveAt(I);S->Sites.RemoveAt(I);
	Plot=-1;
	AddUnit(U.Kind,U.Pos,U.Yaw,U.Parent,U.Id,U.Big);
	TrimAt=-1;
	AfterBuilt();
	for (const auto& T:Over) Stow(T.Item,T.Count);
	if (Action<=0) {Action=ActionLength=.42f;Pending="Build";}
	Feedback(Name(U.Kind)+GX("   quruldu","   is built","   kuruldu"));
}
void UGenesisSession::PlotDrop(int32 I)
{
	if (Bears(S->Sites[I].U.Id)) {Feedback(GX("Əvvəlcə bunun üstündə duranları sök","First take down what stands on it","Önce bunun üstünde duranları sök"));return;}
	const auto Back=S->Sites[I].Given;
	if (auto& Co=FGXCoop::Get();Co.Two()&&!bGuest) Co.Buried.Add(S->Sites[I].U.Id,Back); // the friend may be taking it away in the same moment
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
	FGXPaint Paint(H,W,K);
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
		const float Wide=Paint.Long(Said,20,TEXT("SemiBold"))+22;
		Paint.Box(X-Wide/2,Y-15,Wide,30,FGXPen::Faint(GXC::Panel,.85f*A));
		Paint.Box(X-Wide/2,Y+13,Wide*GXShare(P,D),2,FGXPen::Faint(GXC::HoloPlan,A));
		Paint.Write(Said,X,Y-1,20,FGXPen::Faint(GXC::Text,A),TEXT("SemiBold"),1);
	}
}
// What is being placed, or the plan looked at: its name and how it stands with it, what it takes and what there is of that, and the keys.
void UGenesisSession::DrawBuildBar(AWWHUD& H,float W,float K)
{
	struct FCell {FName Item;int32 Have,Need;FString More;};
	struct FHint {TArray<FString> Caps;FString Say;}; // keys that do one thing, and what they do
	const bool bPlan=!C->bBuild;
	if (bPlan?!S->Sites.IsValidIndex(Plot):Building.IsNone()) return;
	const FName Of=bPlan?S->Sites[Plot].U.Kind:Building;
	const auto* D=S->Def(Of);
	if (!D) return;
	const bool bLink=D->Group=="Link",bLaid=UGenesisSave::Laid(Of);
	const FString LeftM=TEXT("<click>"),WheelM=TEXT("<wheel>"),Turns=WWKeyName(WWKey("Turn")),Strikes=WWKey("Strike")==EKeys::LeftMouseButton?LeftM:WWKeyName(WWKey("Strike"));
	FString State;
	FLinearColor Mark=GXC::Copper;
	TArray<FCell> Cells;
	TArray<FHint> Keys;
	if (bPlan)
	{
		const auto& P=S->Sites[Plot];
		Mark=GXC::HoloPlan;
		bool bCan=S->Filled(P); // its price came down: one press and it stands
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
			// What is aimed at, how far it is and what speaks against it.
			if (StartId&&Led.bOk&&Led.bSure)
			{
				const auto* At=Ports.IsValidIndex(PortHot)&&S->Units.IsValidIndex(Ports[PortHot].At)?&S->Units[Ports[PortHot].At]:nullptr;
				const int32* Begun=S->Index.Find(StartId);
				const bool bHigh=At&&Begun&&At->Kind=="Tower"&&S->Units[*Begun].Kind=="Tower";
				const double Long=!Led.Longs.IsEmpty()?Led.Longs.Last():At&&Begun?FVector::Dist(S->Units[*Begun].Pos,At->Pos):FVector::Dist(Led.A,Led.B),Most=bLaid?BeltMost:bHigh?10000:3000;
				State=!Led.Met.IsEmpty()?Led.Met:(At?Name(At->Kind):bBendEnd?GX("Konveyer burada bitir","The belt ends here","Bant burada bitiyor"):GX("Dirək","A post","Direk"))+FString::Printf(TEXT("   %.0f / %.0f m"),Long/100,Most/100);
				Mark=Led.Met.IsEmpty()?GXC::HoloFits:GXC::HoloBad;
			}
			else if (!StartId&&Ports.IsValidIndex(PortHot)&&S->Units.IsValidIndex(Ports[PortHot].At)) State=Name(S->Units[Ports[PortHot].At].Kind)+TEXT("   ")+(Of=="Wire"?GX("Yuva","Socket","Priz"):Ports[PortHot].Out?GX("Çıxış","Output","Çıkış"):GX("Giriş","Input","Giriş"));
			Keys.Add({{Strikes},GX("Seç","Select","Seç")});
			if (bLaid&&StartId) Keys.Add({{WheelM},GX("Hündürlük","Height","Yükseklik")+FString::Printf(TEXT("  %.1f m"),(62+BeltUp)/100.f)});
			if (bLaid&&StartId) Keys.Add({{WWKeyName(WWKey("Run")),WheelM},GX("Dönmə","Turns","Dönüş")+TEXT("  ")+(BeltForm==1?GX("45° və 90°","45° and 90°","45° ve 90°"):BeltForm==2?GX("yalnız 90°","90° only","yalnızca 90°"):GX("sərbəst","free","serbest"))});
			if (bLaid&&!BeltPosts.IsEmpty()) Keys.Add({{Turns},GX("Dirəyi geri al","Take the post back","Direği geri al")});
		}
		else
		{
			const bool bShown=Preview.IsValid()&&!Preview->IsHidden();
			Mark=!bShown?GXC::Muted:!Valid?GXC::HoloBad:bDraft?GXC::HoloPlan:GXC::HoloFits;
			State=!bShown?GX("Yer seç","Choose a place","Yer seç"):!Valid?WhyNotHere():bDraft?GX("Plan kimi qoyulur, materialı sonra əlavə edərsən","Goes down as a plan, add the materials later","Plan olarak konur, malzemeyi sonra eklersin"):GX("Qurula bilər","It fits here","Kurulabilir");
			if (bShown&&Valid&&(D->Power!=0||UGenesisSave::Grid(Of))) State+=TEXT("     ")+ReachSays();
			if (Valid) Keys.Add({{Strikes},bDraft?GX("Planı qoy","Set the plan","Planı koy"):GX("Qur","Build","Kur")});
			Keys.Add({{WheelM,Turns},GX("Döndər","Turn","Döndür")});
			const FString Runs=WWKeyName(WWKey("Run"));
			if (Of=="Platform") Keys.Add({{Runs,WheelM},GX("Hündürlük","Height","Yükseklik")+(Raise>0?FString::Printf(TEXT("  +%d m"),Raise/100):FString())});
			if (Of=="RoofSlope"||Of=="RoofPeak") Keys.Add({{Runs,WheelM},GX("Bir və ya iki tərəfə","One fall or two","Tek veya çift eğim")});
		}
	}

	FGXPaint Paint(H,W,K);
	const float Pad=26,Apart=34,Px=19,Small=17; // nothing smaller than 16
	float Tile=48,Between=28,Digit=25;
	bool bTight=false; // a house of seven things: closer together, and what he has of it stands under the number instead of the name
	const TCHAR* const Bold=TEXT("SemiBold");
	const FString Headline=Name(Of);
	const float Head=FMath::Max(Paint.Long(Headline,34,Bold),Paint.Long(State,Px));
	auto CapLong=[&](const FString& V){return V==LeftM||V==WheelM?24.f:FMath::Max(32.f,Paint.Long(V,19.2f,Bold)+18);};
	auto HintLong=[&](const FHint& X){float L=4+Paint.Long(X.Say,Px);for (const auto& V:X.Caps) L+=CapLong(V)+6;return L;};
	auto NumOf=[](const FCell& X){return FString::Printf(TEXT("%d / %d"),X.Have,X.Need);};
	auto CellWide=[&](const FCell& X)
	{
		if (bTight) return Tile+9+FMath::Max(Paint.Long(NumOf(X),Digit,Bold),Paint.Long(X.More.IsEmpty()?Name(X.Item):X.More,Small));
		return Tile+11+FMath::Max(Paint.Long(NumOf(X),Digit,Bold)+(X.More.IsEmpty()?0:9+Paint.Long(X.More,Small)),Paint.Long(Name(X.Item),Small));
	};
	float Tiles=0,Row=0;
	for (const auto& X:Cells) Tiles+=Between+CellWide(X);
	if (Head+Tiles+20+2*Pad>W-96)
	{
		bTight=true;Tile=44;Between=18;Digit=21;Tiles=0;
		for (const auto& X:Cells) Tiles+=Between+CellWide(X);
	}
	for (const auto& X:Keys) Row+=HintLong(X)+(Row>0?Apart:0);
	const bool bTiles=Head+Tiles+20+2*Pad<=W-96; // a long reason needs the room
	const float Wide=FMath::Min(W-96,2*Pad+FMath::Max(Head+(bTiles&&!Cells.IsEmpty()?Tiles+20:0),Row)),High=146,Left=(W-Wide)/2;
	// At the foot of the screen, off the view; on a narrow screen a wide one goes over his health and tool, not on them. What is said meanwhile stands above it (Lift).
	const float Top=Left<510?700:1015-High;
	if (Left>=510) BarAt=GFrameCounter;
	Paint.Box(Left,Top,Wide,High,GXC::Panel);Paint.Box(Left,Top,4,High,Mark);
	Paint.Write(Headline,Left+Pad,Top+34,34,GXC::Text,Bold);
	Paint.Write(State,Left+Pad,Top+66,Px,Mark);
	if (bTiles)
	{
		float X0=Left+Wide-Pad-Tiles+Between;
		if (!Cells.IsEmpty()) Paint.Box(X0-Between/2-10,Top+20,1,58,GXC::Dim);
		for (const auto& X:Cells)
		{
			const bool bEnough=X.Have>=X.Need;
			const FString Num=NumOf(X);
			Paint.Box(X0,Top+25,Tile,Tile,GXC::Hair);
			Icon(H,X.Item,X0+Tile/2,Top+25+Tile/2,Tile-4,K);
			if (bPlan) Paint.Box(X0,Top+25+Tile-3,Tile*float(X.Have)/FMath::Max(1,X.Need),3,bEnough?GXC::HoloFits:GXC::HoloPlan);
			const float X2=X0+Tile+(bTight?9:11);
			Paint.Write(Num,X2,Top+37,Digit,bEnough?GXC::HoloFits:bPlan?GXC::Text:GXC::HoloPlan,Bold); // too few is no "no": it goes down as a plan
			if (!X.More.IsEmpty()&&!bTight) Paint.Write(X.More,X2+9+Paint.Long(Num,Digit,Bold),Top+38,Small,GXC::Smoky);
			Paint.Write(bTight&&!X.More.IsEmpty()?X.More:Name(X.Item),X2,Top+64,Small,GXC::Smoky);
			X0+=CellWide(X)+Between;
		}
	}
	Paint.Box(Left+4,Top+90,Wide-4,1,GXC::Dim);
	float X1=Left+(Wide-Row)/2;
	for (const auto& X:Keys)
	{
		for (const auto& V:X.Caps) X1+=(V==LeftM||V==WheelM?Paint.Mouse(X1,Top+118,V==WheelM):Paint.Cap(V,X1,Top+118))+6;
		X1+=4+Paint.Write(X.Say,X1+4,Top+118,Px,GXC::Smoky)+Apart;
	}
	if (Undoing>0) Paint.Box(Left,Top+High-3,Wide*FMath::Min(1.f,Undoing/UndoHold),3,GXC::HoloBad); // held long enough, it comes down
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
	const FString Met=InTheWay({Home+FVector(-110,0,25),Home+FVector(0,0,25),Home+FVector(110,0,25)},0,0);
	Expect(Met.Contains(Name("Chest")),TEXT("no belt is led through it"));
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
	// More in it than it costs, as after a price that came down: the rest comes back.
	C->Inventory->SetStacks({});
	AddSite("Chest",Home,15,0);
	Plot=S->Sites.Num()-1;
	S->Sites[Plot].Given=D->Cost;WWStacks::Add(S->Sites[Plot].Given,"Stone",3);
	const int32 Third=S->Sites[Plot].U.Id;
	const bool bStands=PlotFeed(false,true);
	Expect(bStands&&S->Index.Contains(Third)&&C->Inventory->CountOf("Stone")==3&&GXSum(C->Inventory->GetStacks())==3,TEXT("what it does not cost comes back when it stands"));
	if (const int32* Made=S->Index.Find(Third)) {Unit=*Made;Remove();}
	// A plan that cannot be read any more gives back what was in it.
	auto* Old=NewObject<UGenesisSave>(C.Get());
	Old->Catalog=S->Catalog;Old->NextId=5;
	auto& Bad=Old->Sites.AddDefaulted_GetRef();
	Bad.U.Id=9;Bad.U.Kind="Chest";Bad.Given=D->Cost;
	Expect(Old->Validate()&&Old->Sites.IsEmpty()&&GXSum(Old->Bag)==All,TEXT("a plan that is thrown away when a game is loaded gives its materials back"));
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

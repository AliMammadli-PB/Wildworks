// The paper map: a sheet in both hands, north up. It is a thing in the world and lit by its light, so at night it asks for the
// lantern. The land on it (Tools/island_map.py) comes out where the player has been; what is written on it is drawn here.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWIsland.h"
#include "WWSettings.h"
#include "WWStation.h"
#include "Camera/CameraComponent.h"
#include "CanvasItem.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/TextureRenderTarget2D.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Kismet/KismetRenderingLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "RenderUtils.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
FLinearColor DepositTint(FName Item);

static constexpr int32 GXCells=252;         // of sixteen metres, along each side of the island's square
static constexpr double GXHalf=201600;      // cm from its middle to its edge
static constexpr float GXPageW=2048,GXPageH=1536,GXLand=1536; // pixels of the sheet, and of the square of land at its left
static constexpr float GXSheet=60;          // cm across, 45 high

bool UGenesisSession::HasMap() const {return S&&Slot==TEXT("Genesis_FirVale")&&AWWIsland::Of(C)!=nullptr;}
// Once a second: what can be seen from here is drawn. Less in a wood, more from the high ground.
void UGenesisSession::MapWalk(const FVector* Scout)
{
	if (!HasMap()) return;
	if (S->Walked.Num()!=GXCells*GXCells/8) {S->Walked.Init(0,GXCells*GXCells/8);bMapStale=true;}
	const FVector Me=Scout?*Scout:C->GetActorLocation();
	const int32 On=GroundAt(Me);
	const double Far=Scout?FMath::Clamp((Me.Z-ScoutPad.Z)*2,6000.,20000.):AWWIsland::InVale(Me)||On==1?6500:On>=6?17000:On==2?8500:12000,Cell=2*GXHalf/GXCells;
	const int32 X0=FMath::Max(0,int32((Me.X-Far+GXHalf)/Cell)),X1=FMath::Min(GXCells-1,int32((Me.X+Far+GXHalf)/Cell));
	const int32 Y0=FMath::Max(0,int32((Me.Y-Far+GXHalf)/Cell)),Y1=FMath::Min(GXCells-1,int32((Me.Y+Far+GXHalf)/Cell));
	bool Out=false;
	for (int32 Y=Y0;Y<=Y1;Y++) for (int32 X=X0;X<=X1;X++)
	{
		const FVector2D Mid((X+.5)*Cell-GXHalf,(Y+.5)*Cell-GXHalf);
		if (FVector2D::DistSquared(Mid,FVector2D(Me))>Far*Far) continue;
		uint8& Eight=S->Walked[(Y*GXCells+X)/8];
		const uint8 Bit=1<<((Y*GXCells+X)&7);
		if (!(Eight&Bit)) {Eight|=Bit;bMapStale=true;Out=true;}
	}
	if (Out&&!Scout&&!AWWIsland::InVale(Me)&&On>=0&&!S->Seen.Contains("MapSaid"))
	{
		S->Seen.Add("MapSaid");
		Feedback(WWKeySays("Map")+GX("   Xəritə. Gəzdiyin yerlər kağıza çəkilir","   Map. Where you walk is drawn on the paper","   Harita. Gezdiğin yerler kâğıda çizilir"));ToastTime=7;
	}
}
// What the keys do while the sheet is up. False: the key means what it always does.
bool UGenesisSession::MapKey(int32 Key)
{
	if (Key==25)
	{
		if (!bMap&&(IsModal()||C->bBuild||Planning()||C->bSwim||Action>0)) return true;
		if (!HasMap()) return true;
		bNote=false;
		bMap=!bMap;MapDraw=0;MapWalk();
		C->Sound(C->PickSounds,.35f);
		return true;
	}
	if (!bMap) return false;
	if (Key==11||Key==12) {MapZoom=FMath::Clamp(MapZoom+(Key==11?.34f:-.34f),0.f,1.f);return true;}
	if (Key==20||Key==10) // a cross where the player stands; or the nearest one is rubbed out
	{
		const FVector Me=C->GetActorLocation();
		int32 Near=INDEX_NONE;
		for (int32 I=0;I<S->Pins.Num();I++) if (Near<0||FVector::DistSquared2D(S->Pins[I],Me)<FVector::DistSquared2D(S->Pins[Near],Me)) Near=I;
		if (Key==10) {if (Near>=0) S->Pins.RemoveAt(Near);else bMap=false;}
		else if ((Near<0||FVector::Dist2D(S->Pins[Near],Me)>1500)&&S->Pins.Num()<60) S->Pins.Add(Me);
		MapDraw=0;C->Sound(C->UiMove,.35f);
		return true;
	}
	if (Key==15||Key==16||Key==17||Key==19||Key==22||Key==24) bMap=false; // it is put away for anything that needs the hands or the screen
	return false;
}
void UGenesisSession::MapTick(float Dt)
{
	if (bMap&&(Frozen()||C->bSwim||IsModal()||C->bBuild)) bMap=false;
	MapUp=FMath::FInterpConstantTo(MapUp,bMap?1.f:0.f,Dt,2.8f);
	if (MapUp<=0) {if (MapSheet&&MapSheet->IsVisible()) MapSheet->SetVisibility(false);return;}
	if (!MapSheet)
	{
		auto* Shape=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Genesis/UI/SM_PaperMap.SM_PaperMap"));
		auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Genesis/UI/M_PaperMap.M_PaperMap"));
		if (!Shape||!Base) {UE_LOG(LogTemp,Error,TEXT("GENESIS map: no sheet, run Tools/map_import.py"));bMap=false;MapUp=0;return;}
		MapSheet=NewObject<UStaticMeshComponent>(C);
		MapSheet->SetupAttachment(C->Camera);
		MapSheet->SetStaticMesh(Shape);
		MapSheet->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		MapSheet->SetCastShadow(false);
		MapSheet->bReceivesDecals=false;
		MapSheet->RegisterComponent();
		MapInk=UKismetRenderingLibrary::CreateRenderTarget2D(C,int32(GXPageW),int32(GXPageH),RTF_RGBA8_SRGB,FLinearColor::White);
		MapWalked=UTexture2D::CreateTransient(GXCells,GXCells,PF_B8G8R8A8);
		MapWalked->Filter=TF_Bilinear;MapWalked->AddressX=MapWalked->AddressY=TA_Clamp;MapWalked->NeverStream=true;
		MapWalked->UpdateResource();
		auto* Skin=MapSheet->CreateDynamicMaterialInstance(0,Base);
		Skin->SetTextureParameterValue("Ink",MapInk);
		Skin->SetTextureParameterValue("Walked",MapWalked);
		bMapStale=true;
	}
	if (!MapSheet->IsVisible()) MapSheet->SetVisibility(true);
	ByDay(MapSheet);
	if (bMapStale&&MapWalked&&S->Walked.Num()==GXCells*GXCells/8)
	{
		bMapStale=false;
		auto* Pixels=new uint8[GXCells*GXCells*4];
		for (int32 I=0;I<GXCells*GXCells;I++) FMemory::Memset(Pixels+4*I,S->Walked[I/8]&(1<<(I&7))?255:0,4);
		auto* Whole=new FUpdateTextureRegion2D(0,0,0,0,GXCells,GXCells);
		MapWalked->UpdateTextureRegions(0,1,Whole,GXCells*4,4,Pixels,[](uint8* Data,const FUpdateTextureRegion2D* Area){delete[] Data;delete Area;});
	}
	if ((MapDraw-=Dt)<=0)
	{
		MapDraw=.1f;DrawMap();
		if (auto* Skin=Cast<UMaterialInstanceDynamic>(MapSheet->GetMaterial(0))) Skin->SetScalarParameterValue("Chart",S->Notes.Contains("chart")?1:0); // Rauf's sketch of the coast
	}
	// It comes up from below, tilted towards the eyes. Held near, the place where the player stands is before them.
	const float Up=FMath::SmoothStep(0.f,1.f,MapUp);
	MapNear=FMath::FInterpTo(MapNear,MapZoom,Dt,6);
	const FQuat Tilt=FRotationMatrix::MakeFromXZ(FVector(.26,0,.965),FVector(-.965,0,.26)).ToQuat();
	const FVector2D Mine=OnPage(C->GetActorLocation())/FVector2D(GXPageW,GXPageH);
	const float Close1=FMath::SmoothStep(0.f,1.f,MapNear);
	FVector At(FMath::Lerp(47.f,27.f,Close1),0,FMath::Lerp(2.5f,-1.f,Close1)-52*(1-Up));
	At-=Tilt.RotateVector(FVector((.5-Mine.Y)*GXSheet*GXPageH/GXPageW,(Mine.X-.5)*GXSheet,0))*Close1*.9;
	At+=FVector(0,-C->Sway.X*.35f,C->Sway.Y*.35f+.35f*FMath::Sin(S->Time*2.1f)-.5f*FMath::Abs(FMath::Cos(C->Stride))*FMath::Min(1.f,float(C->GetVelocity().Size2D())/400));
	MapSheet->SetRelativeTransform(FTransform(FRotator(0,0,.7f*FMath::Sin(S->Time*.9f)).Quaternion()*Tilt,At,FVector::OneVector));
}
// Paper is read by the light of the sky: in the sun itself the shadows of every twig above lay over the writing. By night the sun's channel is
// the lantern's and the fire's as well, and then it is lit by those.
void UGenesisSession::ByDay(UPrimitiveComponent* Sheet) const
{
	const bool Sky=Hour()>6.4f&&Hour()<18.6f;
	if (Sheet->LightingChannels.bChannel0==Sky) Sheet->SetLightingChannels(!Sky,Sky,false);
}
FVector2D UGenesisSession::OnPage(FVector P) const {return FVector2D((P.X+GXHalf)*GXLand/(2*GXHalf),(P.Y+GXHalf)*GXLand/(2*GXHalf));}

// What is written on it: ink on white, which the sheet's material multiplies onto the paper.
void UGenesisSession::DrawMap()
{
	if (!MapInk) return;
	UKismetRenderingLibrary::ClearRenderTarget2D(C,MapInk,FLinearColor::White);
	UCanvas* Page1=nullptr;
	FVector2D Size;
	FDrawToRenderTargetContext Pass;
	UKismetRenderingLibrary::BeginDrawCanvasToRenderTarget(C,MapInk,Page1,Size,Pass);
	if (!Page1) return;
	const FLinearColor Dark(.045f,.03f,.022f),Red(.42f,.028f,.02f),Blue(.05f,.12f,.2f);
	auto Say=[&](const FString& Words,FVector2D At,float Points,FLinearColor Tint,bool Middle=false)
	{
		const FSlateFontInfo Face(GEngine->GetLargeFont(),Points,"Regular");
		FCanvasTextItem Item(At,FText::FromString(WWDrawn(Words)),Face,Tint);
		Item.bCentreX=Middle;Item.BlendMode=SE_BLEND_Translucent;
		Page1->DrawItem(Item);
	};
	// A name beside its sign: under it, over it, at the right or at the left, wherever no other name stands; the first ones written keep their place.
	TArray<FBox2D> Written;
	auto Mark1=[&](const FString& Words,FVector2D At,double Off,FLinearColor Tint)
	{
		const FSlateFontInfo Face(GEngine->GetLargeFont(),15,"Regular");
		const FVector2D Its(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Words,Face));
		const FVector2D Tries[]={{-Its.X/2,Off},{-Its.X/2,-Off-Its.Y},{Off+3,-Its.Y/2},{-Off-3-Its.X,-Its.Y/2}};
		for (const FVector2D& Try:Tries)
		{
			const FBox2D B(At+Try-FVector2D(3,0),At+Try+Its+FVector2D(3,0));
			if (B.Min.X<4||B.Max.X>GXLand-4||Written.ContainsByPredicate([&](const FBox2D& Old){return Old.Intersect(B);})) continue;
			Written.Add(B);Say(Words,B.Min+FVector2D(3,0),15,Tint);
			return;
		}
	};
	auto Line1=[&](FVector2D From,FVector2D To,float Wide,FLinearColor Tint){FCanvasLineItem L(From,To);L.LineThickness=Wide;L.SetColor(Tint);Page1->DrawItem(L);};
	auto Dot=[&](FVector2D At,float R,FLinearColor Tint,int32 Sides=12){FCanvasNGonItem N(At,FVector2D(R,R),Sides,Tint);Page1->DrawItem(N);};
	auto Walked=[&](FVector P){const int32 X=int32((P.X+GXHalf)/(2*GXHalf)*GXCells),Y=int32((P.Y+GXHalf)/(2*GXHalf)*GXCells);const int32 I=Y*GXCells+X;return X>=0&&Y>=0&&X<GXCells&&Y<GXCells&&S->Walked.IsValidIndex(I/8)&&(S->Walked[I/8]&(1<<(I&7)));};
	// What the player has built: every piece a small dark square, so a factory shows its plan.
	for (const auto& U:S->Units) {const FVector2D P=OnPage(U.Pos);FCanvasTileItem T(P-FVector2D(1.6,1.6),FVector2D(3.2,3.2),Dark);T.BlendMode=SE_BLEND_Translucent;Page1->DrawItem(T);}
	for (const auto& L:S->Links) if (const auto* A=S->Index.Find(L.From),*B=S->Index.Find(L.To);A&&B&&S->Units.IsValidIndex(*A)&&S->Units.IsValidIndex(*B)&&FVector::DistSquared2D(S->Units[*A].Pos,S->Units[*B].Pos)>1200.*1200) Line1(OnPage(S->Units[*A].Pos),OnPage(S->Units[*B].Pos),1.2f,Dark);
	for (const auto& U:S->Units) if (U.Held) {const FVector2D P=OnPage(U.Pos);Dot(P,8,Dark,4);Dot(P,5.6f,Red,4);} // what GENESIS has stopped
	// Beds of ore that have been seen, each in its colour; the names stand in the margin.
	TArray<FName> Kinds1;
	for (const auto& D:Deposits)
	{
		if (!D.Key.IsNone()&&!S->Seen.Contains(D.Key)) continue;
		if (D.Key.IsNone()&&!Walked(D.Pos)) continue;
		const FVector2D P=OnPage(D.Pos);
		Dot(P,D.Rich>1?10:7.5f,Dark,4);Dot(P,D.Rich>1?7.6f:5.2f,DepositTint(D.Item)*.55f,4);
		Kinds1.AddUnique(D.Item);
	}
	// Places: a ring and the name. The observatory comes first, the story needs its name.
	if (Station.IsValid()&&Walked(Station->GetActorLocation())) {const FVector2D P=OnPage(Station->GetActorLocation());Dot(P,9,Blue,3);Mark1(Name("Station"),P,10,Blue);}
	if (const auto* Isle=AWWIsland::Of(C)) for (int32 N=0;N<Isle->PlaceAt.Num();N++)
	{
		const FName K=Isle->PlaceKind[N];
		if (!S->Seen.Contains(K)||PlaceName(K).IsEmpty()) continue;
		const FVector2D P=OnPage(Isle->PlaceAt[N]);
		Dot(P,7,Dark);Dot(P,4.2f,FLinearColor(.75f,.62f,.4f));
		Mark1(PlaceName(K),P,9,Dark);
	}
	for (const auto& U:S->Units) if (U.Kind=="PlayerHouse") {const FVector2D P=OnPage(HouseMiddle(U));Dot(P,8,Dark,4);Dot(P,5.6f,Red,4);Mark1(Name("PlayerHouse"),P,10,Dark);} // his house, with its name
	for (const auto& U:S->Units) if (U.Kind=="Bed"&&!S->Units.ContainsByPredicate([&](const FGXUnit& O){return O.Kind=="PlayerHouse"&&FVector::DistSquared2D(HouseMiddle(O),U.Pos)<1500.*1500;})) // where one sleeps: a small house
	{
		const FVector2D P=OnPage(U.Pos)-FVector2D(0,14);
		for (int32 I=0;I<4;I++) {static const FVector2D Of[5]={{-7,0},{-7,10},{7,10},{7,0},{-7,0}};Line1(P+Of[I],P+Of[I+1],2.4f,Dark);}
		Line1(P+FVector2D(-10,2),P+FVector2D(0,-8),2.4f,Dark);Line1(P+FVector2D(10,2),P+FVector2D(0,-8),2.4f,Dark);
	}
	for (const FVector& Pin:S->Pins) {const FVector2D P=OnPage(Pin);Line1(P-FVector2D(8,8),P+FVector2D(8,8),3.4f,Red);Line1(P+FVector2D(-8,8),P+FVector2D(8,-8),3.4f,Red);}
	for (const auto& D:S->Drops) if (D.Kind=="Bag"&&!D.Light) // what he, or his friend, fell with: a small sack and whose it is
	{
		const FVector2D P=OnPage(D.Pos);
		const FString Who=WhoseBag(D);
		Dot(P+FVector2D(0,2),9,Dark,4);Dot(P+FVector2D(0,2),6.4f,Red,4);Line1(P+FVector2D(-5,-9),P+FVector2D(5,-9),3.4f,Dark);
		Mark1(Who.IsEmpty()?GX("Çantan","Your bag","Çantan"):GX("Çanta: ","The bag of ","Çanta: ")+Who,P,11,Red);
	}
	for (const FVector& Shot:S->Shots) // a picture from the air: what the lens saw, as a small open fan
	{
		const FVector2D P=OnPage(FVector(Shot.X,Shot.Y,0));
		const FVector A1=FRotator(0,Shot.Z-32,0).Vector(),B1=FRotator(0,Shot.Z+32,0).Vector();
		const FVector2D L1=P+FVector2D(A1.X,A1.Y)*20,R1=P+FVector2D(B1.X,B1.Y)*20;
		Line1(P,L1,2.4f,Blue);Line1(P,R1,2.4f,Blue);Line1(L1,R1,2.4f,Blue);Dot(P,4,Blue);
	}
	// The player: an arrow the way they look.
	{
		const FVector2D P=OnPage(C->GetActorLocation());
		const FVector Way=FRotator(0,C->GetControlRotation().Yaw,0).Vector();
		const FVector2D Go(Way.X,Way.Y),Side(-Way.Y,Way.X);
		FCanvasTriangleItem Head(P+Go*17,P-Go*9+Side*9,P-Go*9-Side*9,GWhiteTexture);Head.SetColor(Red);Page1->DrawItem(Head);
	}
	// The margin: which way is north, how far a finger's width is, what the colours mean, what the keys do.
	const float X=GXLand+40;
	const FVector2D North(GXPageW-150,190);
	Line1(North+FVector2D(0,80),North-FVector2D(0,70),3,Dark);Line1(North+FVector2D(-34,20),North+FVector2D(34,20),2,Dark);
	{FCanvasTriangleItem Head(North-FVector2D(0,104),North+FVector2D(-14,-58),North+FVector2D(14,-58),GWhiteTexture);Head.SetColor(Dark);Page1->DrawItem(Head);}
	Say(GX("Ş","N","K"),North-FVector2D(0,150),26,Dark,true);
	Say(GX("Ada","The island","Ada"),FVector2D(X,96),40,Dark);
	const float Five=50000*GXLand/float(2*GXHalf); // 500 m
	Line1({X,300},{X+Five,300},3,Dark);Line1({X,290},{X,310},3,Dark);Line1({X+Five,290},{X+Five,310},3,Dark);Line1({X+Five/2,294},{X+Five/2,306},2,Dark);
	Say(TEXT("0"),{X-4,312},15,Dark);Say(TEXT("500 m"),{X+Five-26,312},15,Dark);
	float Y=400;
	for (FName K:Kinds1) {Dot({X+10,Y+13},9,Dark,4);Dot({X+10,Y+13},6.4f,DepositTint(K)*.55f,4);Say(DepositName(K),{X+34,Y},18,Dark);Y+=36;}
	if (!S->Pins.IsEmpty()) {Line1({X+3,Y+6},{X+17,Y+20},3.4f,Red);Line1({X+3,Y+20},{X+17,Y+6},3.4f,Red);Say(GX("Sənin nişanın","Your mark","Senin işaretin"),{X+34,Y},18,Dark);}
	const FString Keys[]={WWKeySays("Strike")+GX("   Bura nişan qoy","   Mark this place","   Burayı işaretle"),TEXT("RMB")+GX("   Yaxın nişanı sil","   Rub out the nearest mark","   Yakındaki işareti sil"),GX("Təkər   Yaxınlaşdır","Wheel   Closer","Teker   Yakınlaştır"),WWKeySays("Map")+GX("   Qatla","   Fold it","   Katla")};
	Y=GXPageH-250;
	for (const auto& K:Keys) {Say(K,{X,Y},17,Dark*1.6f);Y+=34;}
	UKismetRenderingLibrary::EndDrawCanvasToRenderTarget(C,Pass);
}
#undef GX

#include "GenesisBuilder.h"
#include "GenesisCoop.h"
#include "GenesisLearn.h"
#include "GenesisWare.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "WWPad.h"
#include "WWSettings.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#define GX(A,E,T) Home.Tr(TEXT(A),TEXT(E),TEXT(T))

namespace WWBuilder
{
	static const TCHAR* const Bold=TEXT("SemiBold");
	constexpr int32 UndoTimes=3; // so often, ever, the word for taking down stands under a thing by itself

	// The window with the shelves. What Hit says: a tile, 10 and up a shelf, 99 close.
	struct FLay
	{
		float Left,Top,Scale;
		explicit FLay(float W)
		{
			Scale=FMath::Min(1.f,(W-64)/1540);
			Left=(W-1540*Scale)/2;Top=540-408*Scale;
		}
		static float OffsetX(int32 Count) {return Count<4?(4-Count)*167.f:0.f;}
		static float OffsetY(int32 Count) {return Count<=4?175.f:0.f;}
		int32 Hit(float X,float Y,int32 Count) const
		{
			X=(X-Left)/Scale;Y=(Y-Top)/Scale;
			if (X<0||X>=1540||Y<0||Y>=816||(X>=1450&&Y<83)) return 99;
			if (X>=18&&X<144&&Y>=22&&Y<798&&int32(Y-22)%97<88) return 10+int32(Y-22)/97;
			X-=OffsetX(Count);Y-=OffsetY(Count);
			if (X<184||Y<102) return -1;
			const int32 Col=int32(X-184)/334,Row=int32(Y-102)/350,Index=Row*4+Col;
			return Col<4&&Row<2&&Index<Count&&int32(X-184)%334<318&&int32(Y-102)%350<334?Index:-1;
		}
	};
	// The window that has only the house in it: all of it is one button, but for the cross.
	struct FHouseLay
	{
		static constexpr float Wide=1180,High=640;
		float Left,Top,Scale;
		explicit FHouseLay(float W)
		{
			Scale=FMath::Min(1.f,(W-64)/Wide);
			Left=(W-Wide*Scale)/2;Top=540-High/2*Scale;
		}
		int32 Hit(float X,float Y) const
		{
			X=(X-Left)/Scale;Y=(Y-Top)/Scale;
			return X<0||X>=Wide||Y<0||Y>=High||(X>=Wide-84&&Y<84)?99:0;
		}
	};
	static void Tick(FGXPaint& P,double X,double Y,double R,const FLinearColor& V)
	{
		P.Pen.Line(FVector2D(X-R,Y),FVector2D(X-R*.25,Y+R*.7),R*.36,V,V);P.Pen.Line(FVector2D(X-R*.25,Y+R*.7),FVector2D(X+R,Y-R*.7),R*.36,V,V);P.Pen.Flush();
	}
	static void Cross(FGXPaint& P,double X,double Y,double R,const FLinearColor& V)
	{
		P.Pen.Line(FVector2D(X-R,Y-R),FVector2D(X+R,Y+R),2.5,V,V);P.Pen.Line(FVector2D(X-R,Y+R),FVector2D(X+R,Y-R),2.5,V,V);P.Pen.Flush();
	}
}

// ---- the list that B opens
bool FGXBuilder::HouseOnly() const
{
	for (const auto& List:Home.Shelves) for (const int32 I:List)
		if (const auto& D=S->Catalog->Entries[I];D.Item!="PlayerHouse"&&!Home.Shut(D)) return false;
	return true;
}
FString FGXBuilder::WhyShut(FName K) const
{
	if (K=="PlayerHouse") return GX("Əvvəl balta düzəlt və odun kəs","First make an axe and cut wood","Önce balta yap ve odun kes");
	if (HouseOnly()) return GX("Əvvəl evini tik","Build your house first","Önce evini kur");
	if (!S->Units.ContainsByPredicate([](const FGXUnit& U){return U.Kind=="PlayerHouse";})) return GX("Evini yenidən tik: öyrənmə lövhəsi oradadır","Build your house again: the learning board is there","Evini yeniden kur: öğrenme panosu orada");
	const auto* T=FGXLearn::Opener(K);
	return GX("Evdəki lövhədə öyrən","Learn it at the board in the house","Evdeki panoda öğren")+(T&&T->Az?TEXT(": ")+Home.Tr(T->Az,T->En,T->Turk):FString());
}
FName FGXBuilder::Pointed() const
{
	if (!C->bBuild||!Home.Building.IsNone()||Home.BuildHover<0) return NAME_None;
	if (HouseOnly()) return Home.BuildHover==0?FName("PlayerHouse"):NAME_None;
	const auto& List=Home.Shelves[Home.Shelf];
	return List.IsValidIndex(Home.BuildHover)?S->Catalog->Entries[List[Home.BuildHover]].Item:NAME_None;
}
void FGXBuilder::MenuClick(float X,float Y,float W)
{
	using namespace WWBuilder;
	const bool bHouse=HouseOnly();
	const int32 Hit=bHouse?FHouseLay(W).Hit(X,Y):FLay(W).Hit(X,Y,Home.Shelves[Home.Shelf].Num());
	if (Hit==99) {Home.Command(17);return;}
	if (!bHouse&&Hit>=10&&Hit<10+UGenesisSession::ShelfCount) {Home.Shelf=Hit-10;C->Sound(C->UiSelect,.4f);return;}
	Home.BuildHover=Hit;
	const FName K=Pointed();
	const auto* D=K.IsNone()?nullptr:S->Def(K);
	if (!D) return;
	if (!Home.CanDraft(*D))
	{
		Home.Feedback(WhyShut(K));
		C->Sound(C->UiBack,.5f);
		return;
	}
	C->Sound(C->UiSelect,.45f);
	Home.Select(K);
}
void FGXBuilder::DrawMenu(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	using namespace WWBuilder;
	if (HouseOnly()) {DrawHouse(H,W,K);return;}
	const FLay L(W);
	const auto& Entries=Home.Shelves[Home.Shelf];
	const float Z=L.Scale;
	float MX=0,MY=0;
	int32 Hit=-1;
	if (const auto* PC=Cast<APlayerController>(C->GetController());PC&&WWMouse(PC,MX,MY)) Hit=L.Hit(MX/K,MY/K,Entries.Num());
	if (Hit>=0&&Hit!=99&&Hit!=Home.BuildHover) C->Sound(C->UiMove,.2f);
	Home.BuildHover=Hit;
	FGXWare Ware(H,W,K,[this](FName Of){return Home.Pictured(Of);});
	FGXPaint& P=Ware.P;
	auto Slab=[&](float X,float Y,float A,float B,const FLinearColor& Tint){P.Box(L.Left+X*Z,L.Top+Y*Z,A*Z,B*Z,Tint);};
	auto Say=[&](const FString& V,float X,float Y,float Px,const FLinearColor& Tint,const TCHAR* Weight=nullptr,int32 Align=0,float Most=1e4){return P.Squeeze(V,L.Left+X*Z,L.Top+Y*Z,Px*Z,Most*Z,Tint,Weight,Align)/Z;};
	// As it will stand there; the old sheet only for what has no picture of its own.
	static const TArray<FName> Art={"Bench","Chest","Kiln","Base","Wall","Window","Door","Floor","Roof","Stairs","Bio","Pole","Wire","Miner","Smelter","Press","Belt","Splitter","Merger","CoalGen","Pump","Pipe","OilRig","Refinery","FuelGen"};
	auto Draw1=[&](FName K1,float X,float Y,float Size)
	{
		const int32 Id=Art.IndexOfByKey(K1);
		if (Id<0||Home.Pictured(K1)) {Home.Icon(H,K1,L.Left+X*Z,L.Top+Y*Z,Size*.95f*Z,K);return;}
		if (auto* Atlas=Home.SiteKit[Id/16].Get()) H.DrawTexture(Atlas,(L.Left+(X-Size/2)*Z)*K,(L.Top+(Y-Size/2)*Z)*K,Size*Z*K,Size*Z*K,(Id%4)*.25f+.001f,((Id%16)/4)*.25f+.001f,.248f,.248f);
	};
	P.Box(0,0,W,1080,Hex(0x061015,.4f));
	Slab(0,0,1540,816,Hex(0x0B1114,.955f));
	static const FName Face[UGenesisSession::ShelfCount]={"Campfire","Base","Platform","Windmill","Pole","Smelter","Belt","Pump"};
	for (int32 I=0;I<UGenesisSession::ShelfCount;I++)
	{
		const float Y=22+97*I;
		const bool bNow=I==Home.Shelf;
		Slab(18,Y,126,88,bNow?GXC::Glow:Hit==10+I?FLinearColor(1,1,1,.13f):GXC::Hair);
		if (bNow) Slab(18,Y,4,88,Copper);
		if (Home.Shelves[I].IsEmpty()) continue;
		Draw1(Face[I],81,Y+44,bNow?80:70);
		if (!Home.Shelves[I].ContainsByPredicate([&](int32 At){return !Home.Shut(S->Catalog->Entries[At]);})) Slab(22,Y+4,118,80,Hex(0x0B1114,.62f)); // nothing on it is open yet
	}
	if (Entries.IsEmpty()) Say(GX("Bu bölmə sonrakı dövrlərdə açılır","This shelf opens in a later era","Bu bölüm sonraki çağlarda açılır"),844,400,24,Smoky,nullptr,1);
	const float Titled=Say(GX("Tikinti","Build","Yapı"),186,42,44,Text,TEXT("Bold"));
	Say(Home.Sources(),186+Titled+24,46,18,Smoky);
	{
		// How a thing comes to stand on a number.
		const FString How=WWPad::Used()?GX("üstünə gəl və bas: qısa yola düşür","point and press: a shortcut","üstüne gel ve bas: kısayol olur"):GX("üstünə gəl və bas: oyunda birbaşa ələ gəlir","point and press: in play it comes straight to hand","üstüne gel ve bas: oyunda doğrudan ele gelir");
		const float Right=L.Left+1436*Z,Y=L.Top+46*Z;
		P.Write(How,Right,Y,18*Z,Smoky,nullptr,2);
		P.Cap(WWPad::Used()?TEXT("R3"):TEXT("1 - 9"),Right-P.Long(How,18*Z)-10*Z,Y,true,28*Z);
	}
	Slab(184,81,1320,1,Dim);
	Cross(P,L.Left+1486*Z,L.Top+42*Z,9*Z,Hit==99?Text:Smoky);
	for (int32 I=0;I<Entries.Num();I++)
	{
		const auto& D=S->Catalog->Entries[Entries[I]];
		const float X=184+L.OffsetX(Entries.Num())+334*(I%4),Y=102+L.OffsetY(Entries.Num())+350*(I/4);
		const bool bOn=Hit==I;
		if (Home.Shut(D))
		{
			// Known by name, and by what has to be done for it.
			Slab(X,Y,318,334,FLinearColor(1,1,1,bOn?.06f:.02f));Slab(X,Y,318,3,Dim);
			Draw1(D.Item,X+159,Y+110,164);
			Slab(X+2,Y+4,314,328,Hex(0x0B1114,.66f));
			Ware.Sign("PackSignLock",L.Left+(X+159)*Z,L.Top+(Y+110)*Z,92*Z);
			Say(Home.Name(D.Item),X+159,Y+222,26,Smoky,Bold,1,288);
			const auto* T=FGXLearn::Opener(D.Item);
			Say(GX("Evdəki lövhədə öyrən","Learn it at the board in the house","Evdeki panoda öğren"),X+159,Y+260,18,Smoky,nullptr,1,294);
			if (T&&T->Az) Say(Home.Tr(T->Az,T->En,T->Turk),X+159,Y+290,21,bOn?Copper:Text,Bold,1,294); // under this name it hangs there
			continue;
		}
		const bool bCan=Home.CanMake(D);
		Slab(X,Y,318,334,bOn?GXC::Glow:FLinearColor(1,1,1,.045f));
		Slab(X,Y,318,3,bOn?Copper:Dim);
		if (bOn) Slab(X,Y,4,334,Copper);
		Slab(X+14,Y+331,290,3,bCan?Green:Red);
		Draw1(D.Item,X+159,Y+100,bOn?186:172);
		if (const int32 N=Bound(D.Item);N>=0) P.Cap(FString::FromInt(N+1),L.Left+(X+14)*Z,L.Top+(Y+28)*Z,false,30*Z);
		if (D.Power) Say(FString::Printf(TEXT("%+.0f kW"),D.Power),X+304,Y+28,20,D.Power>0?Green:Smoky,Bold,2);
		const FString Does=D.Item=="Bench"?GX("Alət və hissələr burada düzəlir","Tools and parts are made here","Alet ve parçalar burada yapılır"):D.Item=="Kiln"?GX("Filiz burada külçəyə əriyir","Ore is smelted into ingots here","Cevher burada külçe olur"):D.Item=="Torch"?GX("Divardan asılır, budaqla yanır","Hangs on a wall, burns branches","Duvara asılır, dalla yanar"):D.Item=="ClayLamp"?GX("Masaya qoyulur və ya tavandan asılır","On a table or from the ceiling","Masaya konur ya da tavana asılır"):FString();
		Say(Home.Name(D.Item),X+16,Y+(Does.IsEmpty()?214:197),26,bCan||bOn?FLinearColor::White:Hex(0xC3CECD),Bold,0,288);
		if (!Does.IsEmpty()) Say(Does,X+16,Y+222,18,Smoky,nullptr,0,288);
		Slab(X+14,Y+242,290,1,Dim);
		const float Pitch=FMath::Min(96.f,300.f/FMath::Max(1,D.Cost.Num()));
		int32 J=0;
		for (const auto& Need:D.Cost)
		{
			const int32 Have=Home.Has(Need.Item);
			const FLinearColor& Tint=Have>=Need.Count?Green:Red;
			const FString Says=FString::Printf(TEXT("%d/%d"),Have,Need.Count);
			if (D.Cost.Num()>5) // the house takes seven things: two rows of four, the number beside its picture
			{
				const float CellX=X+16+73*(J%4),CellY=Y+266+41*(J/4);
				J++;
				Home.Icon(H,Need.Item,L.Left+(CellX+14)*Z,L.Top+CellY*Z,30*Z,K);
				Say(Says,CellX+31,CellY,18,Tint,Bold,0,41);
				continue;
			}
			const float CX=X+159+Pitch*(J++-.5f*(D.Cost.Num()-1));
			Home.Icon(H,Need.Item,L.Left+CX*Z,L.Top+(Y+274)*Z,48*Z,K);
			Say(Says,CX,Y+311,22,Tint,Bold,1,Pitch-4);
		}
	}
	Home.DrawToast(H,K);
}
// The first thing he builds has the window to itself: what it is, what it takes, one button, and what comes after it.
void FGXBuilder::DrawHouse(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	using namespace WWBuilder;
	const auto* D=S->Def("PlayerHouse");
	if (!D) return;
	const FHouseLay L(W);
	const float Z=L.Scale;
	float MX=0,MY=0;
	int32 Hit=-1;
	if (const auto* PC=Cast<APlayerController>(C->GetController());PC&&WWMouse(PC,MX,MY)) Hit=L.Hit(MX/K,MY/K);
	if (Hit==0&&Home.BuildHover!=0) C->Sound(C->UiMove,.2f);
	Home.BuildHover=Hit;
	const bool bOpen=Home.CanDraft(*D),bOn=Hit==0;
	FGXWare Ware(H,W,K,[this](FName Of){return Home.Pictured(Of);});
	FGXPaint& P=Ware.P;
	auto Slab=[&](float X,float Y,float A,float B,const FLinearColor& Tint){P.Box(L.Left+X*Z,L.Top+Y*Z,A*Z,B*Z,Tint);};
	auto Say=[&](const FString& V,float X,float Y,float Px,const FLinearColor& Tint,const TCHAR* Weight=nullptr,int32 Align=0,float Most=1e4){return P.Squeeze(V,L.Left+X*Z,L.Top+Y*Z,Px*Z,Most*Z,Tint,Weight,Align)/Z;};
	auto Pic=[&](FName Of,float X,float Y,float Size){Home.Icon(H,Of,L.Left+X*Z,L.Top+Y*Z,Size*Z,K);};
	P.Box(0,0,W,1080,Hex(0x061015,.4f));
	Slab(0,0,L.Wide,L.High,Hex(0x0B1114,.955f));
	Slab(24,24,520,592,bOn&&bOpen?GXC::Glow:FLinearColor(1,1,1,.035f));
	Slab(24,24,4,592,Copper);
	Pic("PlayerHouse",286,320,bOn&&bOpen?506:490);
	if (const int32 N=Bound("PlayerHouse");N>=0) P.Cap(FString::FromInt(N+1),L.Left+44*Z,L.Top+58*Z,false,34*Z);
	constexpr float X0=584,Wide=572;
	Say(Home.Name("PlayerHouse"),X0,62,56,Text,TEXT("Bold"));
	Cross(P,L.Left+(L.Wide-42)*Z,L.Top+44*Z,9*Z,Hit==99?Text:Smoky);
	Say(GX("Soyuqdan və gecədən qoruyan öz evin","A home of your own, against the cold and the night","Soğuktan ve geceden koruyan kendi evin"),X0,112,20,Smoky,nullptr,0,Wide);
	Slab(X0,140,Wide,1,Dim);
	const auto Cell=[&](FName Of,int32 Have,int32 Need,float X,float Y)
	{
		const bool bAll=Have>=Need;
		Slab(X,Y-25,50,50,Hair);Pic(Of,X+25,Y,46);
		const float Long1=Say(FString::Printf(TEXT("%d / %d"),FMath::Min(Have,9999),Need),X+62,Y-10,24,bAll?Green:Text,Bold);
		if (bAll) Tick(P,L.Left+(X+62+Long1+18)*Z,L.Top+(Y-10)*Z,7*Z,Green);
		Say(Home.Name(Of),X+62,Y+14,17,Smoky,nullptr,0,Wide/2-72);
	};
	for (int32 I=0;I<D->Cost.Num()&&I<8;I++) Cell(D->Cost[I].Item,Home.Has(D->Cost[I].Item),D->Cost[I].Count,X0+Wide/2*(I%2),182+62*(I/2));
	if (bOpen)
	{
		Ware.Button(NAME_None,GX("Yerini seç","Choose its place","Yerini seç"),L.Left+X0*Z,L.Top+424*Z,Wide*Z,68*Z,bOn,FGXWare::ELook::Main,26*Z);
		const bool bPlanned=S->Sites.ContainsByPredicate([](const FGXSite& One){return One.U.Kind=="PlayerHouse";});
		Say(bPlanned?GX("Evinin planı artıq durur: çatmayanı ora gətir","The plan of your house stands already: bring there what is missing","Evinin planı zaten duruyor: eksikleri oraya getir")
			:GX("Material çatmasa da olar: plan qoyulur, qalanını sonra gətirirsən","You need not have it all: it goes down as a plan, bring the rest later","Malzeme eksik olsa da olur: plan konur, kalanını sonra getirirsin"),X0,518,18,Smoky,nullptr,0,Wide);
	}
	else
	{
		// Before the axe there is nothing to build it of.
		Slab(X0,424,Wide,104,Hair);
		Say(GX("Əvvəl bunlar","These first","Önce bunlar"),X0+18,446,20,Copper,Bold);
		float X=X0+18;
		for (const auto& G:UGenesisSession::Eras()[S->Era].Goals)
		{
			const int32 Have=Home.Reached(G);
			Pic(G.Item,X+22,494,44);
			X+=52;
			X+=Say(FString::Printf(TEXT("%d / %d"),Have,G.Count),X,494,22,Have>=G.Count?Green:Text,Bold)+10;
			if (Have>=G.Count) {Tick(P,L.Left+(X+8)*Z,L.Top+494*Z,7*Z,Green);X+=24;}
			X+=22;
		}
	}
	Slab(X0,552,Wide,1,Dim);
	Ware.Sign("PackSignLock",L.Left+(X0+16)*Z,L.Top+586*Z,36*Z);
	Say(GX("Qalan hər şey ev tikiləndən sonra açılır","The rest opens when the house stands","Kalan her şey ev kurulunca açılır"),X0+44,586,20,Text,nullptr,0,Wide-44);
	Home.DrawToast(H,K);
}

// ---- the keys 1 to 9
FName FGXBuilder::On(int32 N) const
{
	const auto& Q=UWWUserSettings::Get()->QuickKeys;
	return Q.IsValidIndex(N)&&N<Keys?Q[N]:NAME_None;
}
int32 FGXBuilder::Bound(FName K) const
{
	const int32 N=K.IsNone()?INDEX_NONE:UWWUserSettings::Get()->QuickKeys.IndexOfByKey(K);
	return N<Keys?N:-1;
}
bool FGXBuilder::Opens(FName K) const
{
	if (K.IsNone()) return false;
	if (Handy(K)) return C->Inventory->CountOf(K)>0;
	const auto* D=S->Def(K);
	return D&&(D->Group=="Build"||D->Group=="Link")&&Home.CanDraft(*D);
}
FString FGXBuilder::Digit(int32 N) const
{
	return (Opens(On(N))?WWKeySays("Run")+TEXT(" + "):FString())+FString::FromInt(N+1);
}
void FGXBuilder::Put(int32 N,FName K)
{
	auto* Set=UWWUserSettings::Get();
	auto& Q=Set->QuickKeys;
	Q.SetNum(Keys);
	const FString Its=FString::FromInt(N+1);
	if (Q[N]==K)
	{
		Q[N]=NAME_None;
		Home.Feedback(GX("{0} düyməsi boşdur","Key {0} is free","{0} tuşu boş").Replace(TEXT("{0}"),*Its));
		C->Sound(C->UiBack,.5f);
	}
	else
	{
		for (FName& One:Q) if (One==K) One=NAME_None; // it stands on one key
		Q[N]=K;
		Home.Feedback(GX("{0} düyməsi: ","Key {0}: ","{0} tuşu: ").Replace(TEXT("{0}"),*Its)+Home.Name(K));
		C->Sound(C->UiSelect,.55f);
	}
	Set->SaveSettings();
}
void FGXBuilder::PutNext()
{
	const FName K=Pointed();
	if (K.IsNone()) return;
	if (!Opens(K)) {Home.Feedback(WhyShut(K));C->Sound(C->UiBack,.5f);return;}
	if (const int32 N=Bound(K);N>=0) {Put(N,K);return;}
	for (int32 N=0;N<Keys;N++) if (On(N).IsNone()) {Put(N,K);return;}
	Home.Feedback(GX("1-dən 9-a qədər hamısı tutulub","All of 1 to 9 are taken","1'den 9'a hepsi dolu"));
	C->Sound(C->UiBack,.5f);
}
bool FGXBuilder::Number(int32 N)
{
	if (N<0||N>=Keys||!Home.bReady||Home.bFilm||Home.Intro>0||Home.Sleep>0||Home.Title||C->bMenu||Home.bPhoto||!Home.Alive()||Home.bLedger||Home.bAsk||Home.Seated()||Home.Learning()) return false;
	if (FGXCoop::Get().Knocks()&&N<2) return false; // that is an answer at the door
	if (C->bBuild&&Home.Building.IsNone())
	{
		if (const FName K=Pointed();!K.IsNone())
		{
			if (Opens(K)) Put(N,K);
			else {Home.Feedback(WhyShut(K));C->Sound(C->UiBack,.5f);}
		}
		else if (Opens(On(N))) Take(On(N));
		else if (const auto& List=Home.Shelves[Home.Shelf];!HouseOnly()&&List.IsValidIndex(N)&&Opens(S->Catalog->Entries[List[N]].Item)) Take(S->Catalog->Entries[List[N]].Item); // the Nth of the shelf, as ever
		else {Home.Feedback(GX("Əvvəl bir şeyin üstünə gəl","Point at a thing first","Önce bir şeyin üstüne gel"));C->Sound(C->UiBack,.4f);}
		return true;
	}
	if (C->bPack)
	{
		if (Home.ChestOpen||Home.ShowSuit||!Handy(PackHot)) return false;
		Put(N,PackHot);
		return true;
	}
	if (Home.IsModal()||!Opens(On(N))) return false;
	// The machine in front of him has uses of its own for the first five: with the key for running held the number goes to it.
	const auto* PC=Cast<APlayerController>(C->GetController());
	if (const auto* U=Home.Target();U&&!C->bBuild&&N<5&&U->Kind!="Kiln"&&U->Kind!="Bench"&&U->Kind!="Bed"&&U->Kind!="PlayerHouse"&&PC&&PC->IsInputKeyDown(WWKey("Run"))) return false;
	Take(On(N));
	return true;
}
void FGXBuilder::Take(FName K)
{
	Last=Bound(K);
	const FName Now=Home.Building=="RoofPeak"?FName("RoofSlope"):Home.Building; // the wheel makes the one of the other
	if (C->bBuild&&!Now.IsNone()&&(Now==K||Home.Building==K)) {Home.Command(15);C->Sound(C->UiBack,.35f);return;} // the same key again puts it away
	if (Handy(K))
	{
		if (C->bBuild) Home.Command(15);
		if (C->bBuild||Home.Action>0||Home.bEating) return;
		if (K=="Lantern") Home.Lantern();
		else if (K!="Axe"&&K!="Pick") Home.Eat(K);
		else if (!C->bSwim)
		{
			S->Held=S->Held==K?FName():K;Home.Equip=.32f;
			Home.Clatter(TEXT("tool_touch"),4,nullptr,0,C->GetActorLocation()+FVector(0,0,30),.4f,1.1f,false);
		}
		return;
	}
	if (!C->bBuild) Home.Command(17); // it says so itself when his hands are not free
	if (!C->bBuild) return;
	Home.Select(K);
	C->Sound(C->UiSelect,.45f);
}
void FGXBuilder::Step(int32 Way)
{
	for (int32 I=1;I<=Keys;I++)
	{
		const int32 N=Last<0&&Way>0?I-1:((FMath::Max(Last,0)+Way*I)%Keys+Keys)%Keys;
		const FName K=On(N);
		if (!Opens(K)||K=="Lantern"||UGenesisSession::MealOf(K)) continue; // nobody eats by leafing through
		Take(K);Last=N;
		return;
	}
}
void FGXBuilder::DrawBelt(AWWHUD& H,float W,float K,float Foot)
{
	using namespace GXC;
	struct FCell {FName Item;FString Key;bool bNow;int32 Many;};
	static const FName Belt[]={NAME_None,"Axe","Pick"};
	TArray<FCell> Cells;
	const bool bBuilds=C->bBuild&&!Home.Building.IsNone();
	auto Now=[&](FName Item){return Item=="Lantern"?Home.bLantern:Item=="Axe"||Item=="Pick"||Item.IsNone()?!bBuilds&&S->Held==Item:bBuilds&&(Home.Building==Item||(Item=="RoofSlope"&&Home.Building=="RoofPeak"));};
	for (int32 N=0;N<Keys;N++)
	{
		if (const FName Item=On(N);Opens(Item)) Cells.Add({Item,FString::FromInt(N+1),Now(Item),UGenesisSession::MealOf(Item)?C->Inventory->CountOf(Item):0});
		else if (N<UE_ARRAY_COUNT(Belt)&&(!N||C->Inventory->CountOf(Belt[N])>0)&&(!N||Bound(Belt[N])<0)) Cells.Add({Belt[N],FString::FromInt(N+1),Now(Belt[N]),0});
	}
	// A tool whose number has gone to something else, and the lantern, come with keys of their own.
	for (const FName Item:{FName("Axe"),FName("Pick"),FName("Lantern")})
		if (C->Inventory->CountOf(Item)>0&&!Cells.ContainsByPredicate([&](const FCell& X){return X.Item==Item;})) Cells.Add({Item,WWKeySays(Item=="Lantern"?"Lamp":"Tool"),Now(Item),0});
	FGXPaint P(H,W,K);
	const float Pitch=FMath::Min(68.f,478.f/FMath::Max(1,Cells.Num())),Size=Pitch-4,Z=Size/64,Y=Foot-Size; // never wider than his health below it
	for (int32 I=0;I<Cells.Num();I++)
	{
		const auto& X=Cells[I];
		const float At=36+I*Pitch;
		P.Box(At,Y,Size,Size,GXC::Panel);
		if (X.bNow) {P.Box(At,Y,Size,Size,GXC::Glow);P.Box(At,Y+Size-4,Size,4,Copper);}
		if (!X.Item.IsNone()) Home.Icon(H,X.Item,At+34*Z,Y+(X.Item=="Axe"?32:34)*Z,(X.Item=="Axe"?58:48)*Z,K); // the axe is a thin stick in its picture
		P.Squeeze(X.Key,At+5,Y+11,18,Size-8,X.bNow?Copper:Muted,WWBuilder::Bold);
		if (X.Many>0) P.Write(FString::FromInt(X.Many),At+Size-5,Y+Size-11,16,Text,WWBuilder::Bold,2);
	}
}

// ---- what the plan still needs
// The one he looks at, the one he stands by, the one that is his goal, the nearest: in that order. Off: how far it is to its walls, cm.
int32 FGXBuilder::PlanAt(bool& bNear,double& Off)
{
	const FVector Me=C->GetActorLocation();
	const auto* Goal=Home.NextGoal();
	int32 Best=-1,Want=-1;
	double Least=1e18,WantOff=1e18;
	bNear=false;Off=0;
	for (int32 I=0;I<S->Sites.Num();I++)
	{
		const auto& U=S->Sites[I].U;
		if (I==Home.Plot) {bNear=true;NearId=U.Id;return I;}
		FVector2D Way(U.Pos-Me);
		if (const auto* Mesh=Home.Models.Find(U.Big?Home.Shown(U.Kind):U.Kind);Mesh&&*Mesh)
		{
			const FBoxSphereBounds B=(*Mesh)->GetBounds();
			const FVector In=FRotator(0,U.Yaw,0).UnrotateVector(Me-U.Pos)-B.Origin;
			Way=FVector2D(FMath::Max(0.,FMath::Abs(In.X)-B.BoxExtent.X),FMath::Max(0.,FMath::Abs(In.Y)-B.BoxExtent.Y));
		}
		const double Far=Way.Size();
		if (Far<Least) {Least=Far;Best=I;}
		if (Goal&&Goal->Item==U.Kind&&Far<WantOff) {WantOff=Far;Want=I;}
	}
	if (Best<0) return -1;
	if (Least<(S->Sites[Best].U.Id==NearId?750:500)) {bNear=true;Off=Least;NearId=S->Sites[Best].U.Id;return Best;} // so it does not go to and fro at the edge
	NearId=0;
	Off=Want>=0?WantOff:Least;
	return Want>=0?Want:Best;
}
void FGXBuilder::DrawPlan(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	using namespace WWBuilder;
	if (S->Sites.IsEmpty()||C->bBuild||!Home.Alive()||Home.Seated()||Home.Planning()||Home.bWreck||Home.MapUp>0||Home.NoteUp>0||Home.bAsk||Home.Finale>0||Home.Sleep>0) return;
	const auto* PC=Cast<APlayerController>(C->GetController());
	bool bNear=false;
	double Off=0;
	const int32 At=PlanAt(bNear,Off);
	const auto* D=At<0?nullptr:S->Def(S->Sites[At].U.Kind);
	if (!D) return;
	const auto& Site=S->Sites[At];
	const bool bAimed=At==Home.Plot;
	struct FNeed {FName Item;int32 In,Own,Need;}; // lies in it; he has of what is missing; it takes
	TArray<FNeed> Open;
	TArray<FName> Done;
	int32 Whole=0,Lies=0;
	bool bAdds=false,bAll=true; // something can be put in now; with what he has it would stand
	for (const auto& T:D->Cost)
	{
		const int32 Short=S->Lacks(Site,T.Item),Own=FMath::Min(Short,Home.Has(T.Item));
		Whole+=T.Count;Lies+=T.Count-Short;
		if (Short<=0) {Done.Add(T.Item);continue;}
		Open.Add({T.Item,T.Count-Short,Own,T.Count});
		bAdds|=Own>0;bAll&=Own>=Short;
	}
	// What all of them together still ask for: with more than one plan that is what he goes out for.
	const int32 Rest=S->Sites.Num()-1;
	const auto Sum=Home.PlansLack();
	bool bEvery=Rest>0;
	for (const auto& T:Sum) bEvery&=Home.Has(T.Item)>=T.Count;
	FGXPaint P(H,W,K);
	const float Letters=UWWUserSettings::Get()->Letters(),Foot=1040;
	const float Edge=S->Food<25?600:S->Strong>0?670:522; // beside his health the key for eating stands, or how long the strength of a meal lasts
	const float Most=FMath::Max(W-2*Edge,FMath::Min(900.f,W-Edge-22)); // between that and the edge, round the middle where it leaves room enough
	auto LeftOf=[&](float Wide){return FMath::Clamp((W-Wide)/2,Edge,FMath::Max(Edge,W-22-Wide));};
	auto Frame=[&](float Left,float Wide,float High)
	{
		P.Box(Left,Foot-High,Wide,High,GXC::Panel);P.Box(Left,Foot-High,4,High,GXC::HoloPlan);
		Home.BarAt=GFrameCounter;Home.BarTop=Foot-High; // what is said meanwhile stands above it
	};
	const FString Called=Home.Name(Site.U.Kind);
	const FString More=Rest>0?FString::Printf(TEXT("+%d "),Rest)+Home.Tr(TEXT("plan"),Rest>1?TEXT("plans"):TEXT("plan"),TEXT("plan")):FString();
	auto NumOf=[&](const FNeed& N){return FString::FromInt(N.In+N.Own)+(bNear?TEXT(" / "):TEXT("/"))+FString::FromInt(N.Need);}; // what he carries for it counts

	if (!bNear||(PC&&PC->IsInputKeyDown(WWKey("Page")))) // while he holds the compass its own words stand where the large one reaches
	{
		// One line: what is still to be gathered. What he has enough of is ticked, what lies in it already is gone.
		struct FBit {FName Pic;FString Says;FLinearColor Tint;const TCHAR* Weight;float Px;bool bTick;float Wide;};
		TArray<FBit> Bits;
		if (Rest>0)
		{
			Bits.Add({NAME_None,FString::Printf(TEXT("%d "),Rest+1)+GX("plan birlikdə","plans together","plan birlikte"),Text,Bold,22,false,0});
			if (bEvery) Bits.Add({NAME_None,GX("hər şey var, planlara qayıt","you have it all, go back to the plans","her şey tamam, planlara dön"),Green,nullptr,18,false,0});
			else for (const auto& T:Sum) {const int32 Own=Home.Has(T.Item);Bits.Add({T.Item,Own>=T.Count?FString():FString::Printf(TEXT("%d/%d"),Own,T.Count),Text,Bold,21,Own>=T.Count,0});}
		}
		else
		{
		Bits.Add({Site.U.Kind,Called+(Off>3000?FString::Printf(TEXT("  %d m"),FMath::RoundToInt32(Off/100)):FString()),Text,Bold,22,false,0});
		if (bAll) Bits.Add({NAME_None,GX("hər şey var, plana qayıt","you have it all, go back to the plan","her şey tamam, plana dön"),Green,nullptr,18,false,0});
		else for (const auto& N:Open) Bits.Add({N.Item,N.In+N.Own>=N.Need?FString():NumOf(N),Text,Bold,21,N.In+N.Own>=N.Need,0});
		}
		TArray<int32> Ends; // where each row ends
		float Wide=0,Z=Letters;
		for (;;Z-=.05f)
		{
			Ends.Reset();Wide=0;
			float X=0;
			for (int32 I=0;I<Bits.Num();I++)
			{
				auto& B=Bits[I];
				B.Wide=(B.Pic.IsNone()?0:34*Z)+(B.bTick?20*Z:P.Long(B.Says,B.Px*Z,B.Weight));
				if (X>0&&X+18*Z+B.Wide>Most-40) {Ends.Add(I);X=0;}
				X+=(X>0?18*Z:0)+B.Wide;
				Wide=FMath::Max(Wide,X);
			}
			Ends.Add(Bits.Num());
			if (Ends.Num()<=(Letters>1.05f?2:1)||Z<=.86f) break; // large letters may take a second row, small ones only come closer together
		}
		const float Row=38*Z,High=Ends.Num()*Row+10,Left=LeftOf(Wide+40);
		Frame(Left,Wide+40,High);
		int32 I=0;
		for (int32 R=0;R<Ends.Num();R++)
		{
			const float Y=Foot-High+5+Row*(R+.5f);
			float X=Left+22;
			for (;I<Ends[R];I++)
			{
				const auto& B=Bits[I];
				float X1=X;
				if (!B.Pic.IsNone()) {Home.Icon(H,B.Pic,X1+14*Z,Y,30*Z,K);X1+=34*Z;}
				if (B.bTick) Tick(P,X1+9*Z,Y,7*Z,Green);
				else P.Write(B.Says,X1,Y,B.Px*Z,B.Tint,B.Weight);
				X+=B.Wide+18*Z;
			}
		}
		return;
	}

	// Beside it: a cell for each thing that is missing, small pictures of what is in already, and the keys as soon as he looks at it.
	const FString LeftM=TEXT("<click>"),Strikes=WWKey("Strike")==EKeys::LeftMouseButton&&!WWPad::Used()?LeftM:WWKeySays("Strike");
	struct FHint {FString Cap,Says;};
	TArray<FHint> Hints;
	const bool bFull=Open.IsEmpty(); // its price came down: one press and it stands
	if (bAimed&&(bAdds||bFull))
	{
		if (!bFull) Hints.Add({WWKeySays("Take"),GX("Bir-bir əlavə et","Add one","Tek tek ekle")});
		Hints.Add({Strikes,bFull?GX("Qur","Build","Kur"):GX("Hamısını əlavə et","Add all","Hepsini ekle")});
	}
	if (bAimed&&SaysUndo(-int64(Site.U.Id))) Hints.Add({WWKeySays("Undo"),GX("Basılı saxla: sök","Hold: take down","Basılı tut: sök")});
	const FString State=FString::Printf(TEXT("%s   %d %%"),*GX("Plan","A plan","Plan"),100*Lies/FMath::Max(1,Whole))
		+(bFull?FString():!bAdds?GX("   material çatmır","   materials are missing","   malzeme eksik"):bAimed?FString():GX("   əlavə etmək üçün plana bax","   look at the plan to add","   eklemek için plana bak"));
	auto OwnOf=[&](const FNeed& N){return N.Own>0?GX("səndə ","you have ","sende ")+FString::FromInt(N.Own):FString();};
	auto NameOf=[&](const FNeed& N){const int32 All=WWStacks::Count(Sum,N.Item);return Home.Name(N.Item)+(Rest>0&&All>N.Need-N.In?GX("   cəmi ","   in all ","   toplam ")+FString::FromInt(All):FString());}; // the other plans ask for it too
	for (float Z=Letters;;Z-=.05f)
	{
		const float Pad=24*Z,Pic=46*Z,Gap=26*Z,NumPx=24*Z,Px=17*Z,CapHigh=30*Z;
		float Cell=0,Row=0;
		for (const auto& N:Open) Cell=FMath::Max(Cell,Pic+10*Z+FMath::Max(P.Long(NumOf(N),NumPx,Bold),P.Long(NameOf(N),Px)+(N.Own>0?10*Z+P.Long(OwnOf(N),Px):0)));
		int32 Cols=Cell>0?FMath::Clamp(int32((Most-2*Pad+Gap)/(Cell+Gap)),1,Open.Num()):0;
		const int32 Rows=Cols?FMath::DivideAndRoundUp(Open.Num(),Cols):0;
		if (Rows>1) Cols=FMath::DivideAndRoundUp(Open.Num(),Rows); // rows of the same length
		auto CapLong=[&](const FString& V){return V==LeftM?CapHigh*.75f:FMath::Max(CapHigh,P.Long(V,CapHigh*.6f,Bold)+18);};
		for (const auto& X:Hints) Row+=(Row>0?30*Z:0)+CapLong(X.Cap)+9*Z+P.Long(X.Says,18*Z);
		const float Ticked=Done.IsEmpty()?0:24*Z+Done.Num()*40*Z,Others=More.IsEmpty()?0:24*Z+P.Long(More,Px);
		const float Head=Pic+12*Z+FMath::Max(P.Long(Called,30*Z,Bold),P.Long(State,Px))+Ticked+Others;
		const float Wide=2*Pad+FMath::Max3(Cols*(Cell+Gap)-Gap,Head,Row),High=66*Z+Rows*60*Z+(Hints.IsEmpty()?10*Z:52*Z);
		if ((Wide>Most||High>242)&&Z>.86f) continue; // higher, and what is said over it would run into the notice above that
		const float Left=LeftOf(FMath::Min(Wide,Most)),Top=Foot-High,Right=Left+Wide-Pad;
		Frame(Left,Wide,High);
		Home.Icon(H,Site.U.Kind,Left+Pad+Pic/2,Top+34*Z,Pic,K);
		P.Write(Called,Left+Pad+Pic+12*Z,Top+24*Z,30*Z,Text,Bold);
		P.Write(State,Left+Pad+Pic+12*Z,Top+49*Z,Px,bAdds||bFull?HoloPlan:Smoky);
		float X=Right;
		if (!More.IsEmpty()) X-=P.Write(More,X,Top+34*Z,Px,Smoky,nullptr,2)+24*Z;
		for (int32 I=Done.Num()-1;I>=0;I--,X-=40*Z)
		{
			Home.Icon(H,Done[I],X-17*Z,Top+32*Z,30*Z,K);
			Tick(P,X-8*Z,Top+44*Z,6*Z,Green);
		}
		for (int32 I=0;I<Open.Num();I++)
		{
			const auto& N=Open[I];
			const bool bEnough=N.In+N.Own>=N.Need;
			const float X0=Left+Pad+(I%Cols)*(Cell+Gap),Y0=Top+(66+60*(I/Cols))*Z,X1=X0+Pic+10*Z;
			P.Box(X0,Y0,Pic,Pic,Hair);
			Home.Icon(H,N.Item,X0+Pic/2,Y0+Pic/2-2*Z,Pic-6*Z,K);
			// The full part lies in it, the pale one is in his pack.
			P.Box(X0,Y0+Pic-4*Z,Pic,4*Z,Dim);
			P.Box(X0,Y0+Pic-4*Z,Pic*N.In/FMath::Max(1,N.Need),4*Z,HoloPlan);
			P.Box(X0+Pic*N.In/FMath::Max(1,N.Need),Y0+Pic-4*Z,Pic*N.Own/FMath::Max(1,N.Need),4*Z,FGXPen::Faint(Green,.75f));
			P.Write(NumOf(N),X1,Y0+13*Z,NumPx,bEnough?Green:Text,Bold);
			const float Long1=P.Write(NameOf(N),X1,Y0+36*Z,Px,Smoky);
			if (N.Own>0) P.Write(OwnOf(N),X1+Long1+10*Z,Y0+36*Z,Px,Green);
		}
		if (!Hints.IsEmpty())
		{
			const float Y=Foot-24*Z;
			P.Box(Left+4,Foot-48*Z,Wide-4,1,Dim);
			X=Left+(Wide-Row)/2;
			for (const auto& One:Hints)
			{
				X+=(One.Cap==LeftM?P.Mouse(X,Y,false,CapHigh):P.Cap(One.Cap,X,Y,false,CapHigh))+9*Z;
				X+=P.Write(One.Says,X,Y,18*Z,Smoky)+30*Z;
			}
		}
		if (bAimed&&Home.Undoing>0) P.Box(Left,Foot-3,Wide*FMath::Min(1.f,Home.Undoing/UGenesisSession::UndoHold),3,HoloBad); // held long enough, it comes down
		break;
	}
}

// ---- the word for taking down
bool FGXBuilder::SaysUndo(int64 Of)
{
	const double Now=FPlatformTime::Seconds();
	auto* Set=UWWUserSettings::Get();
	if (Of!=LookAt||Now-LookFrom>600) {LookAt=Of;LookFrom=Now;bLookSays=Set->UndoTold<WWBuilder::UndoTimes;bLookTold=false;}
	if (bLookSays&&!bLookTold&&Now-LookFrom>1.5) {bLookTold=true;Set->UndoTold++;Set->SaveSettings();} // long enough to have been read
	return bLookSays||Home.Undoing>0;
}
FString FGXBuilder::Worded(const FString& Line)
{
	const FString Word=GX("     X   Sök","     X   Take down","     X   Sök");
	if (!Line.Contains(Word,ESearchCase::CaseSensitive)) return Line;
	if (SaysUndo(int64(Home.Unit+1)*1000000+Home.Link+1)) return Line;
	// The bare names of the parts of a house are no better: they would stand there wherever he looks at home.
	static const TSet<FName> Plain={"PlayerHouse","Base","Wall","Window","Door","Floor","Roof","RoofSlope","RoofPeak","Stairs","Platform","Ramp"};
	const FString Left=Line.Replace(*Word,TEXT(""),ESearchCase::CaseSensitive);
	const auto* U=Home.Target();
	return U&&Plain.Contains(U->Kind)&&Left==Home.Name(U->Kind)?FString():Left;
}
#if !UE_BUILD_SHIPPING
void FGXBuilder::Test()
{
	auto Expect=[&](bool Good,const TCHAR* What){if (Good) {UE_LOG(LogTemp,Display,TEXT("GENESIS BUILDER ok: %s"),What);} else {UE_LOG(LogTemp,Error,TEXT("GENESIS BUILDER FAIL: %s"),What);}};
	auto* Set=UWWUserSettings::Get();
	const auto Were=Set->QuickKeys;
	const int32 Told=Set->UndoTold;
	Set->QuickKeys.Reset();
	Put(0,"Wire");Put(4,"Chest");
	Expect(Bound("Wire")==0&&Bound("Chest")==4&&On(1).IsNone(),TEXT("two things on two keys"));
	Put(2,"Wire");
	Expect(Bound("Wire")==2&&On(0).IsNone(),TEXT("a thing stands on one key"));
	Put(2,"Wire");
	Expect(Bound("Wire")<0&&On(2).IsNone()&&Bound("Chest")==4,TEXT("the same key again frees it"));
	Expect(Bound(NAME_None)<0&&On(-1).IsNone()&&On(Keys).IsNone()&&!Opens(NAME_None),TEXT("nothing is not a thing"));
	Expect(Digit(0)==TEXT("1")&&Digit(4).EndsWith(TEXT("5"))&&(Digit(4).Len()>1)==Opens("Chest"),TEXT("a machine keeps its own keys"));
	const FString Word=GX("     X   Sök","     X   Take down","     X   Sök"),Line=TEXT("A   E   B");
	LookAt=-9;Set->UndoTold=0;
	const bool bFirst=Worded(Line+Word)==Line+Word;
	LookAt=-9;Set->UndoTold=WWBuilder::UndoTimes;
	Expect(bFirst&&Worded(Line+Word)==Line&&Worded(Line)==Line,TEXT("the word for taking down is said at first, and later no more"));
	Expect(!Home.CanDraft(*S->Def("Chest"))==(Home.Shut(*S->Def("Chest"))||S->Def("Chest")->Era>S->Age()),TEXT("what is shut cannot be set down"));
	LookAt=0;
	Set->QuickKeys=Were;Set->UndoTold=Told;Set->SaveSettings();
}
#endif
#undef GX

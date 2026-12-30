// The road from the Mesolithic to artificial intelligence. Every era has a few goals; when all are met the next era begins
// and what it discovers appears in the craft window and on the shelves (FGenesisDef::Era, Tools/genesis_catalog.py).
// Goals with Auto count only what machines made: each age is finished by making its new thing without hands.
// From the second age on the next one is asked for at the board in his house as well, and what may be built is learned there (GenesisLearn.cpp).
#include "GenesisPaint.h"
#include "GenesisLearn.h"
#include "GenesisSignal.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWSettings.h"
#include "Components/AudioComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture2D.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
#define SAY(A,E,T) TEXT(A),TEXT(E),TEXT(T)

const TArray<UGenesisSession::FGXEra>& UGenesisSession::Eras()
{
	static const TArray<FGXEra> List={
		{SAY("Mezolit dövrü","Mesolithic","Mezolitik Çağ"),{
			{"Rope",1,false,SAY("Yerdəki girdə yarpaqlı bitkiləri E ilə yığ, lif onlardadır. Tab: çantada ip hazırla","Pick the round-leaved plants with E, they hold the fibre. Tab: make rope in the pack","Yerdeki yuvarlak yapraklı bitkileri E ile topla, lif onlarda. Tab: çantada ip yap")},
			{"Axe",1,false,SAY("Daş və budaq topla, Tab ilə balta hazırla","Gather stone and branches, make an axe with Tab","Taş ve dal topla, Tab ile balta yap")},
			{"Wood",8,false,SAY("Baltanı götür (2) və ağaca vur","Take the axe (2) and strike a tree","Baltayı al (2) ve ağaca vur")}}},
		{SAY("Neolit dövrü","Neolithic","Neolitik Çağ"),{
			{"PlayerHouse",1,false,SAY("B: öz evini tik. Planı qoy, bir yük gətir, plana klik et, sonra qalanı üçün qayıt","B: build your own house. Set the plan, bring a load, click the plan, then go back for the rest","B: kendi evini kur. Planı koy, bir yük getir, plana tıkla, sonra kalanı için dön")},
			{"Bench",1,false,SAY("B: iş masası qur. Külüng, kabel, lövhə və maşın hissələri yalnız onun yanında düzəlir (E)","B: build a workbench. Pickaxe, cable, plates and machine parts are made only there (E)","B: tezgah kur. Kazma, kablo, levha ve makine parçaları yalnız orada yapılır (E)")},
			{"Pick",1,false,SAY("İş masasında E ilə külüng düzəlt. Filizi o çıxarır","Make a pickaxe at the workbench with E. It breaks ore out of the rock","Tezgahta E ile kazma yap. Cevheri o çıkarır")},
			{"Bed",1,false,SAY("Çarpayı qur. Gecə E ilə səhərə qədər yat","Build a bed. At night E sleeps until morning","Yatak kur. Gece E ile sabaha kadar uyu")},
			{"Kiln",1,false,SAY("Daş və gildən soba tik (B). Gili dərənin qırağında külünglə qaz","Build a kiln of stone and clay (B). Dig the clay by the stream with a pickaxe","Taş ve kilden ocak kur (B). Kili dere kenarında kazmayla kaz")}}},
		{SAY("Mis dövrü","Copper Age","Bakır Çağı"),{
			{"CopperOre",12,false,SAY("Mis yatağına get, kompas göstərir. Kənardakı kiçik yaşıl daşları külünglə sındır, böyüklər sınmır","Go to the copper bed, the compass shows it. Break the small green stones at its edge with the pickaxe, the big ones do not break","Bakır yatağına git, pusula gösterir. Kenardaki küçük yeşil taşları kazmayla kır, büyükler kırılmaz")},
			{"Copper",18,false,SAY("Filizi sobada ərit (E): 2 filiz və 1 odundan 1 külçə çıxır. Generator, kabel və mədən üçün","Melt the ore in the kiln (E): 2 ore and 1 log make 1 ingot. For the generator, cable and miner","Cevheri ocakta erit (E): 2 cevher ve 1 odundan 1 külçe çıkar. Jeneratör, kablo ve maden için")},
			{"Cable",5,false,SAY("İş masasında E ilə misdən kabel düzəlt: ikisi generatora, ikisi mədənə, biri xəttə","Make copper cable at the workbench with E: two for the generator, two for the miner, one for the line","Tezgahta E ile bakırdan kablo yap: ikisi jeneratöre, ikisi madene, biri hatta")},
			{"Burner",1,false,SAY("Odun generatoru qur, içinə E ilə odun at: ilk elektrik","Build a wood generator and feed it logs with E: the first electricity","Odun jeneratörü kur, içine E ile odun at: ilk elektrik")},
			{"Miner",1,false,SAY("Mədəni mis yatağının üstündə qur, xətlə generatora qoş","Place a miner on the copper bed and wire it to the generator","Madeni bakır yatağına kur, hatla jeneratöre bağla")},
			{"Chest",1,false,SAY("Sandıq qur: mədənin filizi ora yığılacaq","Build a chest: the miner's ore will gather in it","Sandık kur: madenin cevheri orada birikecek")},
			{"CopperOre",60,true,SAY("Mədəndən sandığa konveyer çək, filiz özü yığılsın","Run a belt from the miner to a chest and let it fill","Madenden sandığa bant çek, cevher kendi biriksin")},
			{"Windmill",1,false,SAY("Külək generatoru qur: odun daşımadan elektrik","Build a wind turbine: electricity without carrying wood","Rüzgâr türbini kur: odun taşımadan elektrik")}}},
		{SAY("Dəmir dövrü","Iron Age","Demir Çağı"),{
			{"Ingot",14,false,SAY("Dəmir filizini qaz, E ilə sobaya filiz və odun qoy: dişli, əritmə sobası və pres üçün","Mine iron ore, put ore and wood into the kiln with E: for gears, the smelter and the press","Demir cevheri kaz, E ile ocağa cevher ve odun koy: dişli, dökümcü ve pres için")},
			{"Gear",2,false,SAY("İş masasında külçədən lövhə, lövhədən dişli düzəlt","At the workbench turn ingots into plates and plates into gears","Tezgahta külçeden levha, levhadan dişli yap")},
			{"Smelter",1,false,SAY("Əritmə sobası qur. Güc çatmırsa, 12 m aralı daha bir generator","Build a smelter. Short of power, add a turbine 12 m away","Dökümcü kur. Güç yetmezse 12 m öteye bir türbin daha")},
			{"Press",1,false,SAY("Pres külçəni özü lövhə edir","A press turns ingots into plates by itself","Pres külçeyi kendisi levha yapar")},
			{"Plate",150,true,SAY("Zəncir: mədən, əritmə sobası, pres, sandıq","The chain: miner, smelter, press, chest","Zincir: maden, dökümcü, pres, sandık")},
			{"Battery",1,false,SAY("Batareya qur: artıq güc onu doldurur, çatmayanda qaytarır. Duz cənubdakı laqunun kənarındadır","Build a battery: spare power fills it, and it gives it back when power runs short. Salt lies by the lagoon in the south","Batarya kur: fazla güç onu doldurur, yetmeyince geri verir. Tuz güneydeki lagünün kıyısında"),"Windmill",3}}},
		{SAY("Sənaye inqilabı","Industrial Revolution","Sanayi Devrimi"),{
			{"Coal",200,true,SAY("Kömür yatağında mədən qur","Place a miner on the coal bed","Kömür yatağına maden kur")},
			{"Pump",1,false,SAY("Palçıqlı çökəklikdə və ya dərənin kənarında su nasosu qur","Place a pump in the muddy hollow or beside the stream","Çamurlu çukura ya da derenin kenarına su pompası kur")},
			{"CoalGen",1,false,SAY("Kömür generatoruna kömür konveyerlə, su boru ilə gəlir","The coal plant takes coal by belt and water by pipe","Santrale kömür bantla, su boruyla gelir"),"Bio",3},
			{"Concrete",8,false,SAY("İş masasında daşdan beton hazırla","Make concrete from stone at the workbench","Tezgahta taştan beton yap")},
			{"Platform",4,false,SAY("Havada düz meydança qur. Təkər: hündürlük","Build a level deck above the ground. Wheel: height","Havada düz zemin kur. Teker: yükseklik")}}},
		{SAY("Elektrik dövrü","Electric Age","Elektrik Çağı"),{
			{"Assembler",1,false,SAY("Yığım maşını hissələri birləşdirir. 5: resept","An assembler puts parts together. 5: recipe","Montaj makinesi parçaları birleştirir. 5: tarif")},
			{"Gear",120,true,SAY("Yığım maşınına lövhə ver: dişli özü hazırlanır","Feed an assembler plates: gears make themselves","Montaj makinesine levha ver: dişli kendi yapılır")},
			{"Cable",200,true,SAY("Mis külçə verilən yığım maşını kabel hazırlayır","An assembler fed with copper makes cable","Bakır verilen montaj makinesi kablo yapar")},
			{"Motor",60,true,SAY("Dişli və kabeldən mühərrik yığ","Assemble motors from gears and cable","Dişli ve kablodan motor yap")},
			{"Station",1,false,SAY("Kompüter evinə get, E ilə cihazlara bax","Go to the computer house and look at its instruments with E","Bilgisayar evine git, E ile cihazlara bak")}}},
		{SAY("Neft dövrü","Oil Age","Petrol Çağı"),{
			{"OilRig",1,false,SAY("Neft gölməçəsinin yanında quyu qur. C: yeri. Neftsiz yol: iki emal, kömür","Place a well by the oil seep. C: where. Without oil: two refineries on coal","Petrol sızıntısının yanına kuyu kur. C: yeri. Petrolsüz: iki rafineri, kömür"),"Refinery",2},
			{"Refinery",1,false,SAY("Neft borusunu neft emalına çək","Pipe the oil to a refinery","Petrol borusunu rafineriye çek")},
			{"Plastic",200,true,SAY("Neft emalında 5 ilə plastik reseptini seç","Choose the plastic recipe at a refinery with 5","Rafineride 5 ile plastik tarifini seç")},
			{"FuelGen",1,false,SAY("İkinci emaldan yanacaqla güclü generator işlət","Run a strong generator on a second refinery's fuel","İkinci rafinerinin yakıtıyla güçlü jeneratör çalıştır"),"CoalGen",4}}},
		{SAY("Kompüter dövrü","Computer Age","Bilgisayar Çağı"),{
			{"Silicon",200,true,SAY("Əritmə sobasına daş və kömür ver: silisium","Feed a smelter stone and coal: silicon","Dökümcüye taş ve kömür ver: silisyum")},
			{"Circuit",200,true,SAY("Silisium, kabel və plastikdən mikrosxem yığ","Assemble circuits from silicon, cable and plastic","Silisyum, kablo ve plastikten mikroçip yap")},
			{"Computer",40,true,SAY("Mikrosxem, plastik və lövhədən kompüter yığ","Assemble computers from circuits, plastic and plates","Mikroçip, plastik ve levhadan bilgisayar yap")}}},
		{SAY("Süni intellekt dövrü","Age of Artificial Intelligence","Yapay Zekâ Çağı"),{
			{"NeuralChip",80,true,SAY("Mikrosxem və silisiumdan neyron çipi yığ","Assemble neural chips from circuits and silicon","Mikroçip ve silisyumdan nöral çip yap")},
			{"Server",1,false,SAY("Server qur: neyron çipləri ilə model öyrədir","Build a server rack: it trains a model on neural chips","Sunucu kur: nöral çiplerle model eğitir")},
			{"Model",15,true,SAY("Serverə çip və 40 kW güc ver, model öyrənsin","Give the server chips and 40 kW and let it learn","Sunucuya çip ve 40 kW güç ver, model öğrensin")},
			{"Genesis",1,false,SAY("Kompüter evinə hissələri ver, dirəklə 200 kW çək (külək sayılmır), GENESIS-i oyat","Bring the parts, wire the computer house 200 kW (wind does not count), wake GENESIS","Bilgisayar evine parçaları ver, 200 kW çek (rüzgâr sayılmaz), GENESIS'i uyandır")}}}};
	return List;
}
int32 UGenesisSession::Reached(const FGXGoal& G) const
{
	if (G.Item=="Station") return S->Recording;
	if (G.Item=="Genesis") return S->Milestones.Contains("Genesis");
	if (Lore->Owns(G)) return Lore->Reached(G);
	const auto Of=[&](FName K){return WWStacks::Count(S->Made,K);};
	if (G.Item=="Campfire"&&S->LastFire<=0&&!S->Seen.Contains("FireLit")) return 0; // a heap of cold branches is no fire
	if (G.Item=="PlayerHouse"&&S->HouseAt>=0) return G.Count; // whoever met the goal of the house by its older rule is past it
	const bool bMill=Of("Windmill")>0; // it came first once: whoever has one is past the ore, the bars, the cable and the wood generator that lead to it now
	if (bMill&&!G.Auto&&(G.Item=="CopperOre"||G.Item=="Copper"||G.Item=="Cable"||G.Item=="Burner")) return G.Count;
	if (G.Item=="CopperOre"&&!G.Auto&&Of("Copper")>0) return G.Count; // who has bars has found the ore
	// Fewer were asked for before build 10: met then is met now.
	if (!G.Auto&&((G.Item=="Copper"&&S->Seen.Contains("Goal.2.Copper"))||(G.Item=="Cable"&&S->Seen.Contains("Goal.2.Cable"))||(G.Item=="Ingot"&&S->Seen.Contains("Goal.3.Ingot")))) return G.Count;
	if (G.Item=="Ingot"&&!G.Auto&&(Of("Smelter")>0||Of("Press")>0)) return G.Count; // seven, and fourteen are needed
	if (G.Item=="Chest"&&G.Count==1&&WWStacks::Count(S->Auto,"CopperOre")>=60) return G.Count;
	if (G.Item=="Battery") if (const int32 Small=Of("BatteryH");Small>0) // the first may be either; where more are asked for, three small ones are one
		if (const int32 All=Of("Battery")+(G.Count==1?Small:Small/3);All>=G.Count) return G.Count;
	const auto& Done=G.Auto?S->Auto:S->Made;
	// The first ore must come in by itself: dug and carried off by hand it stops one short, until a belt runs into a chest.
	if (G.Auto&&G.Item=="CopperOre"&&!NoSave&&S->Age()==2&&!S->Links.ContainsByPredicate([&](const FGXLink& L){const int32* At=S->Index.Find(L.To);return UGenesisSave::IsBelt(L.Kind)&&At&&UGenesisSave::Crate(S->Units[*At].Kind);}))
		return FMath::Min(G.Count-1,WWStacks::Count(Done,G.Item));
	return FMath::Min(G.Count,FMath::Max(WWStacks::Count(Done,G.Item),G.Or.IsNone()?0:G.Count*WWStacks::Count(Done,G.Or)/G.OrCount));
}
const UGenesisSession::FGXGoal* UGenesisSession::NextGoal() const
{
	return S->Ample()?nullptr:Lore->Leads(Lore->Own()); // the age's own, or what has to be learned for it first
}
void UGenesisSession::Sort()
{
	Recipes.Reset();
	for (auto& List:Shelves) List.Reset();
	static const TMap<FName,int32> Where=[]{
		TMap<FName,int32> M;
		const TArray<FName> Sets[ShelfCount]={{"Campfire","SaltRack","Trap","FishTrap","Bench","Chest","Kiln","Bed"},{"PlayerHouse","Base","Wall","Window","Door","Floor","Roof","RoofSlope"},{"Platform","Ramp","Stairs","CableTower","Ropeway","TruckStop","DronePort","Air"},
			{"Burner","Solar","Windmill","Bio","CoalGen","BatteryH","Battery","BatteryS"},{"Radio","Antenna","Reader","Wire","Pole","ClayLamp","Socket","Switch","Tower","Lamp","Torch"},
			{"Miner","Forester","Smelter","Press","Assembler","Refinery","Server","Synth"},{"Belt","Belt2","Belt3","Splitter","Sorter","Merger","Container"},{"Pump","Pipe","Tank","Booster","OilRig","FuelGen","Greenhouse","Fusion"}};
		for (int32 I=0;I<ShelfCount;I++) for (FName K:Sets[I]) M.Add(K,I);
		return M;}();
	for (int32 I=0;I<S->Catalog->Entries.Num();I++)
	{
		const auto& D=S->Catalog->Entries[I];
		if (D.Era>S->Age()||S->Kept(D.Item)||OneIsSet(D.Item)) continue;
		if (D.Group=="Craft") Recipes.Add(I);
		if (const int32* At=Where.Find(D.Item);At&&(D.Group=="Build"||D.Group=="Link")) Shelves[*At].Add(I);
	}
	// A shelf holds eight. While something of the story is still to be set down, the torch steps back for it.
	for (auto& List:Shelves) while (List.Num()>8) {const int32 Off=List.IndexOfByPredicate([&](int32 I){return S->Catalog->Entries[I].Item=="Torch";});List.RemoveAt(Off<0?List.Num()-1:Off);}
	// The newest discoveries first.
	Recipes.StableSort([&](int32 A,int32 B){return S->Catalog->Entries[A].Era>S->Catalog->Entries[B].Era;});
}
void UGenesisSession::Discover()
{
	bool Grew=false;
	while (S->Era<UGenesisSave::LastEra&&(S->Ample()||Lore->AgeDone())) {S->Era++;S->EraAt[S->Era]=S->Time;Grew=true;}
	S->Chapter=S->Era;
	if (!Grew) return;
	Sort();
	EraShow=9;Craft=0;
	C->Sound(C->UiSelect,1.f);C->Sound(C->ForgeSounds,.9f);
	UE_LOG(LogTemp,Display,TEXT("GENESIS era %d"),S->Era);
	Jot(FString::Printf(TEXT("era,%d"),S->Era+1));
	Save();
}
void UGenesisSession::Cycle()
{
	auto* U=Target();
	if (U&&U->Kind=="Sorter")
	{
		// All things pass, then one thing after another of what machines have made so far.
		int32 At1=S->Auto.IndexOfByPredicate([&](const FWWStack& T){return T.Item==U->Recipe;});
		while (S->Auto.IsValidIndex(++At1)&&UGenesisSave::Liquid(S->Auto[At1].Item)) {}
		U->Recipe=S->Auto.IsValidIndex(At1)?S->Auto[At1].Item:NAME_None;
		C->Sound(C->UiMove,.5f);
		return;
	}
	if (U&&U->Kind=="TruckStop")
	{
		U->Open=!U->Open;
		C->Sound(C->UiMove,.5f);
		Feedback(U->Open?Tr(TEXT("Yük maşını burada boşalır"),TEXT("A truck is emptied here"),TEXT("Kamyon burada boşaltılır")):Tr(TEXT("Yük maşını burada dolur"),TEXT("A truck is loaded here"),TEXT("Kamyon burada yüklenir")));
		return;
	}
	const auto* List=U?S->Makes.Find(U->Kind):nullptr;
	if (!List) return;
	TArray<int32> Known;
	for (int32 I:*List) if (S->Knows(S->Catalog->Entries[I])) Known.Add(I);
	if (Known.Num()<2) return;
	const auto* Now=S->Recipe(*U);
	const int32 At=Known.IndexOfByPredicate([&](int32 I){return &S->Catalog->Entries[I]==Now;});
	auto Held1=U->Input;Held1.Append(U->Output);
	if (!FitsAll(Held1)) return; // it goes on making what it made
	for (const auto& T:Held1) Stow(T.Item,T.Count); // like what is taken down, it always comes back
	U->Input.Reset();U->Output.Reset();U->Progress=0;
	U->Recipe=S->Catalog->Entries[Known[(At+1)%Known.Num()]].Item;
	// A pipe cannot carry the new thing if it is solid, nor a belt if it flows.
	const int32 Id=U->Id;const bool Wet2=UGenesisSave::Liquid(S->Product(*U));const FName Made=U->Recipe;
	for (int32 I=S->Links.Num()-1;I>=0;I--) if (S->Links[I].From==Id&&S->Links[I].Kind!="Wire"&&(S->Links[I].Kind=="Pipe")!=Wet2) EraseLink(I);
	Feedback(Name(Made));C->Sound(C->UiMove,.5f);
}
namespace
{
	// The shade in the corner that the letters are read on, over snow too: as dark under all of the words, and gone where they end. No box.
	void GXShade(FGXPaint& P,float W,float Low,double Wide)
	{
		constexpr int32 Nx=10,Ny=10;
		const double High=Low+70;
		auto At=[&](int32 I,int32 J){return FVector2D(W-Wide*I/Nx,High*J/Ny);};
		auto Darkness=[&](int32 I,int32 J){return GXC::Hex(0x080D10,.62f*(1-FMath::SmoothStep(.6f,1.f,float(I)/Nx))*(1-FMath::SmoothStep(float(Low/High)-.05f,1.f,float(J)/Ny)));};
		for (int32 I=0;I<Nx;I++) for (int32 J=0;J<Ny;J++)
		{
			P.Pen.Tri(At(I,J),At(I+1,J),At(I+1,J+1),Darkness(I,J),Darkness(I+1,J),Darkness(I+1,J+1));
			P.Pen.Tri(At(I,J),At(I+1,J+1),At(I,J+1),Darkness(I,J),Darkness(I+1,J+1),Darkness(I,J+1));
		}
		P.Pen.Flush();
	}
	// Words from L to R, in as many lines as they take. A key in them ("5: recipe", or before a wide gap: "N   Hold") is drawn as the key, and as the one the player has put it on. Returns the middle of the next line.
	double GXFlow(FGXPaint& P,const FString& Said,double L,double R,double Y,float Px,const FLinearColor& Tint)
	{
		TArray<FString> Words;
		Said.ParseIntoArray(Words,TEXT(" "));
		double X=L;
		for (int32 I=0;I<Words.Num();I++)
		{
			const FString& Word=Words[I];
			FString Key;
			if (I==0&&Said.StartsWith(Word+TEXT("   "))&&WWKeys().ContainsByPredicate([&](const FWWKey& One){return WWKeySays(One.Id)==Word;})) Key=Word;
			else if (Word.EndsWith(TEXT(":")))
			{
				const FString Bare=Word.LeftChop(1);
				if (Bare.Len()==1&&FChar::IsDigit(Bare[0])) Key=Bare;
				else if (const FWWKey* Its=WWKeys().FindByPredicate([&](const FWWKey& One){return WWKeyName(One.Default)==Bare;})) Key=WWKeySays(Its->Id);
			}
			const float Cap=Px*1.44f,Wide=Key.IsEmpty()?P.Long(Word,Px):FMath::Max(Cap,P.Long(Key,Cap*.6f,TEXT("SemiBold"))+18);
			if (X>L&&X+Wide>R) {X=L;Y+=Px*1.5f;}
			if (Key.IsEmpty()) P.Write(Word,X,Y,Px,Tint);else if (Tint.A>.5f) P.Cap(Key,X,Y,false,Cap);
			X+=Wide+(Key.IsEmpty()?Px*.28f:8);
		}
		return Y+Px*1.5f;
	}
	constexpr float HintLong=14; // seconds a hint stands there to be read
}
// What to do now, at the upper right: one thing, its name and how far it is. How to go about it stands under it only until it has been read, and comes back for whoever is stuck
// (StillGlow). While the story asks for something that cannot wait, that stands there alone. Everything else is there while the compass key is held (DrawAllGoals).
void UGenesisSession::DrawGoals(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	const float Dt=C->GetWorld()->GetDeltaSeconds();
	const bool bTalks=Voice>0; // one listens or reads: a hint waits until it is quiet
	if (bAllGoals||(S->Ample()&&HintFor<HintLong)) {if (!bAllGoals&&!bTalks) HintFor+=Dt;DrawAllGoals(H,W,K,bAllGoals?150:0);return;}
	FGXPaint P(H,W,K);
	const float L=W-396,R=W-36,HourNow=ClockHour();
	const FLinearColor Soft1=Hex(0xD3DCDA);
	GXShade(P,W,FMath::Max(70.f,GoalsLow),S->Ample()?200:560);
	P.Write(FString::Printf(TEXT("%02d:%02d"),int32(HourNow),int32(HourNow*60)%60),R,47,22,Text,TEXT("SemiBold"),2);
	GoalsLow=70;
	if (S->Ample()) return;
	const bool Ended=S->Milestones.Contains("Genesis");
	const FString Tale=Signal->Goal();
	double Y=88;
	if (!Tale.IsEmpty()&&(Ended||Signal->Presses()))
	{
		const double From=Y-16;
		Y=GXFlow(P,Tale,L,R,Y,21,Text);
		P.Box(L-16,From,3,Y-From-16,Copper);
		GoalsLow=Y-12;
		return;
	}
	const auto* Now=Ended?nullptr:NextGoal();
	FString Says,Count;
	float Part=0;
	bool bMet=false,bHinted=false;
	if (Now)
	{
		bMet=GoalMet&&C->GetWorld()->GetTimeSeconds()<GoalMetTill;
		const FGXGoal& G=bMet?*GoalMet:*Now;
		const int32 Need=FMath::Max(1,G.Count),Have=bMet?Need:FMath::Min(Reached(G),Need),Built=bMet?-1:Gathered(G); // what is built once fills with what it is built of
		Says=(bMet?GX("Hazır: ","Done: ","Tamam: "):FString())+(Lore->Owns(G)&&!bMet?Lore->Titled(G):G.Item=="Genesis"?FString(TEXT("GENESIS")):Name(G.Item));
		Count=Built>=0?FString::Printf(TEXT("%d %%"),Built):Need>1?FString::Printf(TEXT("%d / %d"),Have,Need):FString();
		Part=Built>=0?Built/100.f:float(Have)/Need;
	}
	else if (Ended) for (int32 I=0;I<3&&Says.IsEmpty();I++) if (const FGXGoal G=Order(I);Filled(I)<G.Count)
	{
		Says=Name(G.Item);Count=FString::Printf(TEXT("%d / %d"),Filled(I),G.Count);Part=float(Filled(I))/FMath::Max(1,G.Count);
	}
	if (!Says.IsEmpty())
	{
		const float Glows=bMet?0:StillGlow();
		if (Glows>0) {P.Box(L-16,68,R-L+28,52,FGXPen::Faint(Copper,.3f*Glows));HintFor=FMath::Min(HintFor,HintLong-8);}
		const FLinearColor Tone1=bMet?Green:Text;
		const float Its=Count.IsEmpty()?0:P.Write(Count,R,Y,26,Tone1,TEXT("SemiBold"),2)+16;
		P.Squeeze(Says,L,Y,26,R-L-Its,Tone1,TEXT("SemiBold"));
		P.Box(L,Y+22,R-L,4,Dim);P.Box(L,Y+22,(R-L)*FMath::Clamp(Part,0.f,1.f),4,bMet?Green:Copper);
		Y+=50;
	}
	if (Now&&!bMet)
	{
		if (HintOf!=Now) {HintOf=Now;HintFor=0;}
		if (HintFor<HintLong&&!bTalks)
		{
			FLinearColor Tint=Soft1;Tint.A*=FMath::Min(1.f,(HintLong-HintFor)/.8f);
			Y=GXFlow(P,Tr(Now->Az,Now->En,Now->Turk),L,R,Y,18,Tint);
			HintFor+=Dt;
			bHinted=true;
		}
		else if (HintFor>=HintLong&&!S->Seen.Contains("Tasks")) // where the rest has gone, until he has looked once
		{
			const float Its=P.Cap(WWKeySays("Page"),L,Y,false,26);
			P.Write(GX("saxla: bütün tapşırıqlar","hold: all the tasks","basılı tut: bütün görevler"),L+Its+10,Y,18,Soft1);
			Y+=30;
		}
		// A line that has stood still for a minute is a fault, not advice: that stays.
		if (Now->Auto&&Reached(*Now)<Now->Count&&FlowPast.Num()>=12&&WWStacks::Count(S->Auto,Now->Item)>0&&!FlowPast.ContainsByPredicate([&](const auto& Slice){const auto *A=Slice.Find(Now->Item),*B=Slice.Find(Now->Or);return (A&&A->X>0)||(B&&B->X>0);}))
			{P.Write(GX("Xətt dayanıb","The line has stopped","Hat durdu"),L,Y,18,Copper);Y+=28;}
	}
	// The step of the story, in one short line: the evening comes whether he thinks of it or not. What is only good to know comes after the hint, and goes once it has been read.
	const FString News=Tale.IsEmpty()?EndGoal():Tale,Line1=News.IsEmpty()&&!Ended?FriendsGoal():News;
	if (Line1!=HintEnd) {HintEnd=Line1;HintEndFor=0;}
	if (!Line1.IsEmpty()&&(!Tale.IsEmpty()||(HintEndFor<HintLong&&!bTalks&&!bHinted)))
	{
		HintEndFor+=Dt;
		Y+=4;
		const double From=Y-13;
		Y=GXFlow(P,Line1,L,R,Y,18,Soft1);
		P.Box(L-16,From,3,Y-From-14,Copper);
	}
	if (S->OpenGift()>=0)
	{
		Y+=6;
		const float Its=P.Cap(WWKeySays("Ledger"),R,Y,true,26);
		P.Write(GX("Hədiyyə","A gift","Hediye"),R-Its-10,Y,18,Copper,nullptr,2);
		Y+=30;
	}
	GoalsLow=Y-10;
}
// All of it, while the compass key is held: the age, the goal with its hint and what it takes, the others of this age, what the story waits for, the side goal. Top: how far down it begins, below the compass.
void UGenesisSession::DrawAllGoals(AWWHUD& H,float W,float K,float Top)
{
	using namespace GXC;
	FGXPaint P(H,W,K);
	const auto& E=Eras()[S->Era];
	const float L=W-456,R=W-36,HourNow=ClockHour();
	const auto* Now=NextGoal();
	const auto* Beside=NextSide();
	const bool Ended=S->Milestones.Contains("Genesis");
	const bool Gift=S->OpenGift()>=0; // it stands in the side goal's line until it is taken
	const FString Told2=Signal->Goal(),Near=Told2.IsEmpty()?EndGoal():Told2,End=Near.IsEmpty()&&!Ended?FriendsGoal():Near; // of the story's end: over the orders after GENESIS, in lines of its own before it
	const bool bEnd=!Ended&&!End.IsEmpty();

	const FLinearColor Soft1=Hex(0xD3DCDA);
	struct FShown {FName Pic;FString Says;int32 Have,Need;};
	TArray<FShown> All;
	int32 First=INDEX_NONE; // the one that stands large
	const bool bShoreward=Ended&&!End.IsEmpty()&&!EndSeen(); // they are waiting: the lighthouse stands large, the orders small
	if (bShoreward) {First=0;All.Add({"Lamp",PlaceName("LampRock"),0,1});}
	if (Ended) for (int32 I=0;I<3;I++)
	{
		const FGXGoal Order1=Order(I);
		All.Add({Order1.Item,Name(Order1.Item),FMath::Min(Filled(I),Order1.Count),Order1.Count});
		if (First<0&&All.Last().Have<All.Last().Need) First=All.Num()-1;
	}
	else
	{
		if (Now&&Lore->Owns(*Now)) {First=0;All.Add({Lore->Pic(Now->Item),Lore->Titled(*Now),0,1});} // the board, or what is to be learned there
		for (const auto& G:E.Goals)
		{
			if (&G==Now) First=All.Num();
			All.Add({G.Item=="Genesis"?FName("Station"):G.Item,G.Item=="Genesis"?FString(TEXT("GENESIS")):Name(G.Item)+(G.Or.IsNone()?FString():FString::Printf(TEXT(" / %d %s"),G.OrCount,*Name(G.Or))),FMath::Min(Reached(G),G.Count),G.Count});
		}
	}

	GXShade(P,W,Top>0?GoalsLow:FMath::Max(120.f,GoalsLow),S->Ample()?620:640);
	P.Write(FString::Printf(TEXT("%02d:%02d"),int32(HourNow),int32(HourNow*60)%60),R,Top+47,22,Text,TEXT("SemiBold"),2);
	if (S->Ample()) // nothing is asked of whoever plays it so
	{
		P.Squeeze(GX("Yaradıcı rejim","Creative mode","Yaratıcı mod"),L,Top+47,30,340,Text,TEXT("SemiBold"));
		double Low=Top+88;
		for (const TPair<FString,FString>& Row:{TPair<FString,FString>(WWKeySays("Build"),GX("İstədiyini qur, material bitmir","Build what you like, materials never run out","İstediğini kur, malzeme bitmez")),
			TPair<FString,FString>(WWKeySays("Pack"),GX("Çanta: hər şey içindədir","The pack: everything is in it","Çanta: her şey içinde"))})
		{
			P.Cap(Row.Key,L,Low,false,26);
			P.Squeeze(Row.Value,L+FMath::Max(26.f,P.Long(Row.Key,15.6f,TEXT("SemiBold"))+18)+10,Low,18,R-L-80,Soft1);
			Low+=34;
		}
		GoalsLow=Low;
		return;
	}
	P.Squeeze(FString::Printf(TEXT("%s, %d / %d"),*Tr(E.Az,E.En,E.Turk),S->Era+1,UGenesisSave::LastEra+1),L,Top+47,22,340,Soft1,TEXT("SemiBold"));
	const int32 Ages=UGenesisSave::LastEra+1;
	const float Each=(R-L+4)/Ages;
	for (int32 I=0;I<Ages;I++) P.Box(L+I*Each,Top+68,Each-4,4,I<S->Era||Ended?Copper:I==S->Era?FGXPen::Faint(Copper,.4f):Dim);

	double Y=Top+92;
	if (All.IsValidIndex(First))
	{
		FShown G=All[First];
		const bool bMet=GoalMet&&!Ended&&C->GetWorld()->GetTimeSeconds()<GoalMetTill;
		if (bMet) G={Lore->Pic(GoalMet->Item),GX("Hazır: ","Done: ","Tamam: ")+Name(GoalMet->Item),GoalMet->Count,GoalMet->Count};
		const int32 Part=bMet||Ended||!Now?-1:Gathered(*Now); // what is built once fills with what it is built of
		const FLinearColor Tone1=bMet?Green:Text;
		if (const float Glows=Ended||bMet?0.f:StillGlow();Glows>0) {P.Box(L-12,Top+86,R-L+24,76,FGXPen::Faint(Copper,.3f*Glows));P.Box(L-12,Top+86,4,76,FGXPen::Faint(Copper,Glows));}
		Icon(H,G.Pic,L+34,Top+124,72,K);
		const FString Count=Part>=0?FString::Printf(TEXT("%d %%"),Part):FString::Printf(TEXT("%d / %d"),G.Have,G.Need);
		P.Write(Count,R,Top+106,34,Tone1,TEXT("SemiBold"),2);
		P.Squeeze(G.Says,L+84,Top+106,34,R-L-84-P.Long(Count,34,TEXT("SemiBold"))-18,Tone1,TEXT("SemiBold"));
		P.Box(L+84,Top+136,R-L-84,6,Dim);
		P.Box(L+84,Top+136,(R-L-84)*(Part>=0?Part/100.f:float(G.Have)/FMath::Max(1,G.Need)),6,bMet?Green:Copper);
		Y=Top+182;
	}
	// How to go about it. A key in it ("5: recipe") is drawn as the key, and as the one the player has put it on.
	const FString Way=Ended&&!End.IsEmpty()?End:Now&&!Ended?Tr(Now->Az,Now->En,Now->Turk):GX("GENESIS sifariş verir. Hər sifariş maşınları 5 % sürətləndirir, 50 %-ə qədər","GENESIS sends orders. Each one makes all machines 5 % faster, up to 50 %","GENESIS sipariş veriyor. Her sipariş makineleri %5 hızlandırır, %50'ye kadar");
	Y=GXFlow(P,Way,L,R,Y,18,Soft1);
	if (Now&&!Ended&&Now->Auto) for (const FString& One:P.Lines(GX("Yalnız maşınla düzələn sayılır, əl işi yox.","Only what machines make counts, not what you make by hand.","Yalnızca makineyle yapılan sayılır, el işi değil."),18,R-L)) {P.Write(One,L,Y,18,Copper);Y+=28;} // in two lines on a small screen
	// How fast it comes, from the last minute.
	if (Now&&!Ended&&Now->Auto&&Reached(*Now)<Now->Count)
	{
		int32 Came=0,Other=0;
		for (const auto& Slice:FlowPast) {if (const auto* Its=Slice.Find(Now->Item)) Came+=Its->X;if (const auto* Else=Slice.Find(Now->Or)) Other+=Else->X;}
		if (Came>0&&FlowPast.Num()>=6)
		{
			const float Pace=Came*12.f/FlowPast.Num();
			P.Squeeze(GX("Dəqiqədə ","Per minute: ","Dakikada ")+FString::Printf(TEXT("%d"),FMath::Max(1,FMath::RoundToInt32(Pace)))+GX(", təxminən ",", about ",", yaklaşık ")+FString::Printf(TEXT("%d"),FMath::CeilToInt32((Now->Count-Reached(*Now))/Pace))+GX(" dəqiqə qalıb"," minutes left"," dakika kaldı"),L,Y,18,R-L,Soft1);
			Y+=28;
		}
		else if (Came<=0&&Other<=0&&FlowPast.Num()>=12&&WWStacks::Count(S->Auto,Now->Item)>0) {P.Write(GX("Xətt dayanıb","The line has stopped","Hat durdu"),L,Y,18,Copper);Y+=28;}
	}
	// What it takes and what of it is at hand.
	if (Now&&!Ended) if (const auto Takes=Needs(*Now);!Takes.IsEmpty())
	{
		double X=L;
		const FString Head=GX("Lazım:","Needed:","Gerekli:");
		P.Write(Head,L,Y,18,Soft1,TEXT("SemiBold"));
		X=L+P.Long(Head,18,TEXT("SemiBold"))+8;
		for (int32 I=0;I<Takes.Num();I++)
		{
			const auto& T=Takes[I];
			const FString Says=T.Says+FString::Printf(TEXT(" %d/%d"),FMath::Min(T.Have,T.Need),T.Need)+(I+1<Takes.Num()?TEXT(","):TEXT(""));
			const float Wide=P.Long(Says,18);
			if (X>L&&X+Wide>R) {X=L;Y+=26;}
			P.Write(Says,X,Y,18,T.Have>=T.Need?Green:Soft1);
			X+=Wide+8;
		}
		Y+=28;
	}

	// The others, in the order they are asked for.
	Y-=8;
	if (const int32 Others=All.Num()-(First>=0))
	{
		double X=L;
		const float Step=(R-L+6)/FMath::Max(5,Others);
		for (int32 I=0;I<All.Num();I++)
		{
			if (I==First) continue;
			const bool Done=All[I].Have>=All[I].Need;
			const FBox2D B(FVector2D(X,Y),FVector2D(X+Step-6,Y+80));
			P.Box(B,Hex(0x0B1114,Done?.35f:.65f));
			Icon(H,All[I].Pic,B.GetCenter().X,Y+31,FMath::Min(46.f,Step-14),K);
			if (Done) P.Box(B,Hex(0x0B1114,.5f));
			P.Squeeze(Done?GX("Hazır","Done","Tamam"):FString::Printf(TEXT("%d/%d"),All[I].Have,All[I].Need),B.GetCenter().X,Y+66,18,Step-10,Done?Green:Soft1,TEXT("SemiBold"),1);
			X+=Step;
		}
		Y+=80;
	}
	if (bEnd) // what the story waits for, whole, above the side goal
	{
		const auto Rows=P.Lines(End,18,R-L-4);
		Y+=14;
		P.Box(L-10,Y,R-L+20,Rows.Num()*25+11,Hex(0x0B1114,.72f));
		for (const FString& One:Rows) {P.Write(One,L,Y+18,18,Soft1);Y+=25;}
		Y+=5;
	}
	if (Beside||Gift)
	{
		Y+=30;
		const FString Key=WWKeySays("Ledger");
		const float Left=R-P.Cap(Key,R,Y,true,28)-12;
		FString Says=Gift?GX("Hədiyyə gözləyir, birini seç","A gift is waiting, choose one","Hediye bekliyor, birini seç"):Tr(Beside->Az,Beside->En,Beside->Turk);
		if (!Gift) Says+=FString::Printf(TEXT("   %d / %d"),Reached(*Beside),Beside->Count);
		const float Its=FMath::Min(Left-L,P.Long(Says,18)+4);
		P.Box(Left-Its-12,Y-18,R-Left+Its+18,36,Hex(0x0B1114,.72f)); // the corner's shade no longer reaches here
		P.Squeeze(Says,Left,Y,18,Left-L,Gift?Copper:Soft1,nullptr,2);
		P.Cap(Key,R,Y,true,28);
		Y+=18;
	}
	GoalsLow=Y;
}
// A new era: its name and what it lets the player make, across the top, out of the way of the view.
void UGenesisSession::DrawEra(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	const float A=FMath::Clamp(FMath::Min(9-EraShow,EraShow)*1.6f,0.f,1.f);
	auto Fade=[&](FLinearColor Tint){Tint.A*=A;return Tint;};
	auto Box=[&](float X,float Y,float P,float Q,FLinearColor Tint){H.DrawRect(Fade(Tint),X*K,Y*K,P*K,Q*K);};
	const auto& E=Eras()[S->Era];
	TArray<FName> New;
	for (const auto& D:S->Catalog->Entries) if (D.Era==S->Era&&D.Group!="Raw"&&D.Group!="Alt"&&!FGXSignal::Single(D.Item)&&New.Num()<9) New.Add(D.Item);
	const float Wide=FMath::Max(560.f,New.Num()*92.f+60),X=(W-Wide)/2;
	FGXPaint Pen1(H,W,K);
	Box(X,150,Wide,216,Panel);
	Pen1.Write(FString::Printf(TEXT("%s, %d / %d"),*GX("Yeni dövr","New era","Yeni çağ"),S->Era+1,UGenesisSave::LastEra+1),X+30,180,22,Fade(Copper),TEXT("SemiBold"));
	Pen1.Write(Tr(E.Az,E.En,E.Turk),X+30,216,46,Fade(Text),TEXT("Bold"));
	Pen1.Squeeze(S->Era>1?GX("Bunlar evindəki lövhədə öyrənilir","These are learned at the board in your house","Bunlar evindeki panoda öğrenilir"):GX("Kəşflər","Discoveries","Keşifler"),X+30,256,18,Wide-60,Fade(Smoky));
	if (A>.6f) for (int32 I=0;I<New.Num();I++) Icon(H,New[I],X+72+92*I,312,72,K);
}
// The first time into one of the four sides of the valley: its name, for a moment.
void UGenesisSession::DrawSide(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	FLinearColor Tint=Text;Tint.A*=FMath::Clamp(FMath::Min(6-SideShow,SideShow)*1.2f,0.f,1.f);
	const FString Called=SideName(SideAt);
	FGXPaint(H,W,K).Write(Called,W/2,230,64,Tint,TEXT("Bold"),1);
}
void UGenesisSession::Meet(int32 E)
{
	for (const auto& G:Eras()[E].Goals)
	{
		if (G.Item=="Station") S->Recording=true;
		else WWStacks::Add(G.Auto?S->Auto:S->Made,G.Item,G.Count);
	}
	Lore->Pass(E);
}
// For the tester, in the packaged game too: -gxskip -gxera=4 begins a new game in that era, by the camp, with the goals of the ones before it met
// and chests that hold what they make. It saves like any other; where there is a save already the switch does nothing. One more than the last
// era: GENESIS has just answered, and what the lighthouse needs is in the bag, so that the end can be played.
void UGenesisSession::Grown(int32 N)
{
	const bool bAnswered=N>UGenesisSave::LastEra;
	N=FMath::Min(N,UGenesisSave::LastEra);
	S->Time=FMath::Max(S->Time,1.f);
	for (int32 E=0;E<N;E++) {Meet(E);S->EraAt[E+1]=S->Time;}
	S->Era=S->Chapter=S->Heard=N;
	Sort();EraShow=9;
	for (FName K:{FName("Axe"),FName("Pick"),FName("Lantern"),FName("Coat")}) C->Inventory->Add(K,1);
	C->Inventory->Add("Roast",6);
	if (bAnswered)
	{
		Meet(N);S->Milestones.AddUnique("Genesis");S->Path=1;
		C->Inventory->Add("Glass",4);C->Inventory->Add("Motor",1);C->Inventory->Add("Cable",10); // WWEnd::Parts
	}
	// Two hundred of each thing that something known by now is made of. What lies in the ground only if an era before this one has dug it.
	TArray<FWWStack> Goods;
	for (const auto& D:S->Catalog->Entries)
	{
		const bool Raw=D.Group=="Raw";
		if ((!Raw&&D.Group!="Craft"&&D.Group!="Part")||D.Era>=N||!D.Gives.IsNone()||UGenesisSave::Liquid(D.Item)) continue;
		if (S->Catalog->Entries.ContainsByPredicate([&](const FGenesisDef& For){return For.Era<(Raw?N:N+1)&&WWStacks::Count(For.Cost,D.Item)>0;})) Goods.Add({D.Item,200});
	}
	FCollisionQueryParams Q;Q.AddIgnoredActor(C);
	int32 Put=0;
	for (int32 I=0;I<64&&Put<Goods.Num();I++)
	{
		const float Way=I*22.5f;
		const FVector At=Land(C->Camp+FRotator(0,Way,0).RotateVector(FVector(700+250*(I/16),0,0)));
		if (!Level(At,Way,"Chest",22)||C->GetWorld()->OverlapBlockingTestByChannel(At+FVector(0,0,75),FQuat::Identity,ECC_Pawn,FCollisionShape::MakeSphere(60),Q)) continue;
		AddUnit("Chest",At,Way);
		for (int32 K=0;K<2&&Put<Goods.Num();K++) S->Units.Last().Input.Add(Goods[Put++]);
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS begun in era %d: %d of %d kinds of goods in chests"),N,Put,Goods.Num());
}
// dev: -genesis -gxtest -gxskip -gxkit -gxeratest: the eras, the shelves, decks, wires, belts and lifts through the lines the keys use.
void UGenesisSession::EraTest()
{
#if !UE_BUILD_SHIPPING
	int32 Fail=0;
	auto Expect=[&](bool Good,const TCHAR* What){UE_LOG(LogTemp,Display,TEXT("GENESIS ERA %s: %s"),Good?TEXT("ok"):TEXT("FAIL"),What);Fail+=!Good;};
	auto Work=[&](float Seconds){for (int32 I=0;I<int32(Seconds*10);I++) S->Simulate(.1f);};
	for (const auto& D:S->Catalog->Entries) if (D.Item!="Wire"&&!UGenesisSave::IsBelt(D.Item)&&D.Gives.IsNone()&&!Model(D.Item)) {Fail++;UE_LOG(LogTemp,Error,TEXT("GENESIS ERA no model for %s"),*D.Item.ToString());}
	for (FName K:{FName("Column"),FName("BeltSeg"),FName("BeltLeg"),FName("LiftSeg"),FName("PipeSeg"),FName("PipeLeg"),FName("PipeRise"),FName("WireSeg"),FName("Plug"),FName("Rotor"),FName("Drill"),FName("Beam"),FName("Grab"),FName("Footing")}) Expect(Model(K)!=nullptr,*FString::Printf(TEXT("model %s"),*K.ToString()));
	Expect(Eras().Num()==UGenesisSave::LastEra+1,TEXT("nine eras"));
	for (int32 E=0;E<Eras().Num();E++) for (const auto& G:Eras()[E].Goals)
		if (G.Item!="Genesis") if (const auto* D=S->Def(G.Item);!D||D->Era>E||(G.Auto&&G.Item!="Coal"&&G.Item!="CopperOre"&&D->Machine.IsNone())) {Fail++;UE_LOG(LogTemp,Error,TEXT("GENESIS ERA goal %s of era %d cannot be met"),*G.Item.ToString(),E);}
	// Walk the whole road: meeting the goals of each era opens the next, and nothing opens early.
	const auto Made=S->Made,Auto=S->Auto;const auto Began=S->EraAt;
	S->Milestones.RemoveAll([](FName K){return K.ToString().StartsWith(TEXT("learn."));}); // learned again on the way, and left so for what comes after
	S->Made.Reset();S->Auto.Reset();S->Milestones.Remove("Genesis");S->Era=0;S->Recording=false;if(!S->Seen.Contains("FireLit"))S->Seen.Add("FireLit");Sort(); // the camp test comes here with the game won
	Expect(!Recipes.ContainsByPredicate([&](int32 I){return S->Catalog->Entries[I].Item=="Computer";}),TEXT("no computer in the Mesolithic"));
	{
		const auto& House1=*Eras()[1].Goals.FindByPredicate([](const FGXGoal& G){return G.Item=="PlayerHouse";});
		const auto& Bars=*Eras()[2].Goals.FindByPredicate([](const FGXGoal& G){return G.Item=="Copper";});
		const float Stood=S->HouseAt;S->HouseAt=-1;
		WWStacks::Add(S->Made,"Base",1);WWStacks::Add(S->Made,"Wall",3);WWStacks::Add(S->Made,"Door",1);WWStacks::Add(S->Made,"Roof",1);WWStacks::Add(S->Made,"Trap",3);
		Expect(Reached(House1)==0,TEXT("neither a hut of parts nor three traps are his house"));
		Expect(Needs(House1).Num()==S->Def("PlayerHouse")->Cost.Num(),TEXT("the goal of the house names each of its materials"));
		{
			const int32 Rope1=Needs(House1).IndexOfByPredicate([&](const FGXNeed& N){return N.Says==Name("Rope");}),Held1=Rope1>=0?Needs(House1)[Rope1].Have:0;
			auto& Plan1=S->Sites.AddDefaulted_GetRef();Plan1.U.Kind="PlayerHouse";WWStacks::Add(Plan1.Given,"Rope",3);
			Expect(Rope1>=0&&Needs(House1)[Rope1].Have==Held1+3,TEXT("what lies in its plan is not missing"));
			const auto Rope2=Needs(House1);int32 Has2=0,All2=0;
			for (const auto& N:Rope2) {Has2+=FMath::Min(N.Have,N.Need);All2+=N.Need;}
			Expect(Gathered(House1)==100*Has2/All2&&Gathered(Bars)<0,TEXT("the house fills with what it is built of, the bars are counted"));
			S->Sites.Pop();
		}
		// All of the age but the house: the next one stays shut. With it, it opens. A save that met the goal by its older rule goes on.
		const int32 Age1=S->Era;S->Era=1;S->Made.Reset();Meet(1);S->Did("PlayerHouse",-1);
		Expect(NextGoal()==&House1,TEXT("no new age without his house"));
		{
			const auto* Held2=StillGoal;const int32 Era2=StillEra;const FString Toast2=Toast;const float Time2=ToastTime;
			StillGoal=nullptr;
			Expect(Toward("Rope")&&ToastSum.Contains(TEXT(" / "))&&!Toward("Computer"),TEXT("rope for the house is counted beside the line, a computer is not"));
			Feedback(TEXT("-"));Expect(ToastSum.IsEmpty(),TEXT("the next line begins without the sum"));
			StillGoal=Held2;StillEra=Era2;Toast=Toast2;ToastTime=Time2;
		}
		S->HouseAt=100;Expect(!Lore->Own(),TEXT("whoever had met the goal of the house before is not sent back"));
		S->HouseAt=-1;S->Did("PlayerHouse");Expect(!Lore->Own()&&Lore->AgeDone(),TEXT("with it the age is done"));
		S->Milestones.Remove("learn.Age2");Expect(!Lore->AgeDone(),TEXT("but not before the great step at the board"));
		S->Era=Age1;S->HouseAt=Stood;S->Made.Reset();
		const auto Takes=Needs(Bars);WWStacks::Add(S->Made,"Copper",4);const auto Later=Needs(Bars);
		Expect(Takes.Num()>0&&Later.Num()==Takes.Num()&&Later[0].Need<Takes[0].Need,TEXT("the bars name their ore, and less of it once some are made"));
		WWStacks::Add(S->Made,"Windmill",1);Expect(Reached(Bars)==Bars.Count&&Needs(Bars).IsEmpty(),TEXT("whoever has a turbine is past the bars"));
		const auto& Fire1=*Eras()[2].Goals.FindByPredicate([](const FGXGoal& G){return G.Item=="Burner";});
		Expect(Reached(Fire1)==Fire1.Count,TEXT("and past the wood generator that comes before it now"));
		S->Made.Reset();
		Expect(!Eras()[0].Goals.ContainsByPredicate([](const FGXGoal& G){return G.Item=="Campfire";})&&Eras()[1].Goals[0].Item=="PlayerHouse",TEXT("the house comes first, not a fire on the ground"));
		for (FName K:{FName("Burner"),FName("Solar"),FName("Windmill"),FName("Pole"),FName("Miner"),FName("Battery")}) if (const auto* D=S->Def(K)) Expect(!WWStacks::Count(D->Cost,"Wood")&&!WWStacks::Count(D->Cost,"Plank"),*FString::Printf(TEXT("no wood in %s"),*K.ToString()));
		// The ring opens with the ages.
		auto Shows=[&](FName K){return Spots().ContainsByPredicate([&](const FGXSpot& P){return P.Kind==K;});};
		auto Lies=[&](FName K){return Deposits.ContainsByPredicate([&](const FGXDeposit& D){return D.Item==K;});};
		const int32 Age2=S->Era;const auto Knew=S->Milestones;
		S->Milestones.RemoveAll([](FName K){return K.ToString().StartsWith(TEXT("learn."));});
		S->Era=0;Expect(!Shows("CopperOre")&&!Shows("IronOre")&&!Shows("Clay")&&!Shows("Oil")&&!Shows("Station"),TEXT("at first the ring shows neither metal nor clay nor the observatory"));
		S->Era=2;Expect(!Shows("CopperOre"),TEXT("copper not before its bed is learned"));
		S->Milestones.Add("learn.CopperBed");Expect(Shows("CopperOre")==Lies("CopperOre")&&!Shows("IronOre"),TEXT("then copper in the Copper Age, iron not yet"));
		S->Era=3;S->Milestones.Add("learn.IronBed");Expect(Shows("IronOre")==Lies("IronOre")&&!Shows("Oil"),TEXT("iron in the Iron Age, oil not yet"));
		S->Era=Age2;S->Milestones=Knew;
	}
	for (int32 E=0;E<UGenesisSave::LastEra;E++)
	{
		Discover();
		if (S->Era!=E) {Fail++;UE_LOG(LogTemp,Error,TEXT("GENESIS ERA %d opened early"),S->Era);}
		Meet(E);
		Discover();
		if (S->Era!=E+1) {Fail++;UE_LOG(LogTemp,Error,TEXT("GENESIS ERA %d did not open"),E+1);}
	}
	Fail+=Lore->Test();
	// Hands, workbench, kiln: every recipe stands in one list and in no other.
	{
		const FName At=CraftAt;const bool bCan=OnlyCan;OnlyCan=false;
		TArray<int32> Listed;bool bTwice=false;
		for (FName Where:{FName(),FName("Bench"),FName("Kiln")}) {CraftAt=Where;for (int32 I:CraftList()) {bTwice|=Listed.Contains(I);Listed.Add(I);}}
		CraftAt=At;OnlyCan=bCan;
		Expect(!bTwice&&Listed.Num()==Recipes.Num()&&Listed.Num()>0,TEXT("every recipe is in the list of one place"));
	}
	int32 Shown=0;
	for (const auto& List:Shelves) {Shown+=List.Num();if (List.Num()>8) {Fail++;UE_LOG(LogTemp,Error,TEXT("GENESIS ERA a shelf holds %d"),List.Num());}}
	int32 Things=0;
	for (const auto& D:S->Catalog->Entries) Things+=(D.Group=="Build"||D.Group=="Link")&&D.Era<=S->Age()&&D.Item!="RoofPeak"; // that one is the wheel on the sloping roof
	Expect(Shown==Things,TEXT("everything that can be built is on a shelf"));
	if (Slot==TEXT("Genesis_FirVale"))
	{
		Expect(S->Beds.Num()==5,TEXT("copper near by and four wide beds further out"));
		for (const auto& B:S->Beds)
		{
			int32 Room=0;
			for (double X=-B.Radius;X<=B.Radius;X+=300) for (double Y=-B.Radius;Y<=B.Radius;Y+=300)
				if (X*X+Y*Y<B.Radius*B.Radius) Room+=Level(Land(B.Pos+FVector(X,Y,0)),0,"Miner",13);
			UE_LOG(LogTemp,Display,TEXT("GENESIS ERA bed of %s: %d places for a miner"),*B.Item.ToString(),Room);
			Expect(Room>=(B.Radius>1000?12:4),TEXT("a bed has room for its miners"));
		}
	}
	if (Slot==TEXT("Genesis_FirVale")&&Model("LodeClay")) LodeTest();
	HouseTest();
	Expect(S->EraAt.Num()==UGenesisSave::LastEra+2&&S->EraAt[UGenesisSave::LastEra]>=S->EraAt[1]&&S->EraAt[1]>0,TEXT("each era knows when it began"));
	{
		// A game begun in the Oil Age: its first goal is open, and the chests by the camp hold what it asks for and nothing of the ages to come.
		const auto Bag=C->Inventory->GetStacks();const int32 Before=S->Units.Num(),Old=Unit,Told=S->Heard;
		S->Made.Reset();S->Auto.Reset();S->Era=0;
		Grown(6);
		TArray<FWWStack> Held;
		for (int32 I=Before;I<S->Units.Num();I++) Held.Append(S->Units[I].Input);
		Expect(S->Era==6&&Lore->Own()==&Eras()[6].Goals[0]&&MayBuild("Assembler")&&C->Inventory->CountOf("Axe")==WWStacks::Count(Bag,"Axe")+1,TEXT("a game can begin in a later era"));
		Expect(WWStacks::Count(Held,"Plate")>=200&&WWStacks::Count(Held,"Motor")>=200&&!WWStacks::Count(Held,"Circuit")&&!WWStacks::Count(Held,"Oil"),TEXT("with the goods of the ones before it"));
		while (S->Units.Num()>Before) {Unit=S->Units.Num()-1;Remove();}
		C->Inventory->SetStacks(Bag);Unit=Old;S->Heard=Told;S->Era=UGenesisSave::LastEra;Sort();
	}
	S->Made=Made;S->Auto=Auto;S->EraAt=Began;EraShow=0;

	// A chain on two levels: miner on the ground, chest on a deck, a belt with a lift between them; wires by poles.
	const FVector Home=Land(C->GetActorLocation()+FVector(-600,-1400,0));
	const int32 First=S->Units.Num(),Lifts=S->Links.Num();
	AddUnit("Windmill",Home+FVector(-900,0,0),0);AddUnit("Pole",Home+FVector(-500,300,0),0);AddUnit("Miner",Home,0);
	AddUnit("Platform",Home+FVector(1200,0,500),0);AddUnit("Chest",Home+FVector(1200,0,500),0);
	auto Id=[&](int32 I){return S->Units[First+I].Id;};
	AddLink(Id(0),Id(1),"Wire");AddLink(Id(1),Id(2),"Wire");AddLink(Id(2),Id(4),"Belt");
	S->Units[First+2].Ore="CopperOre";
	const auto& Belt=S->Links[Lifts+2];
	UE_LOG(LogTemp,Display,TEXT("GENESIS ERA belt with a lift is %.0f cm long, %d points"),Belt.Length,Lines[Lifts+2].Path.Num());
	Expect(Belt.Length>1300&&Belt.Length<2400&&Lines[Lifts+2].Path.Num()>10,TEXT("belt climbs by a lift"));
	Expect(Under(Home+FVector(1200,0,440))>200,TEXT("deck stands clear of the ground"));
	Work(40);
	Expect(S->Units[First+2].Live&&WWStacks::Count(S->Units[First+4].Input,"CopperOre")>5,TEXT("ore reaches the deck by itself"));
	Expect(Belt.Load.Num()>=2,TEXT("many things ride one belt"));
	Ride(.01f);
	Expect(Riders.Num()>=2&&Riders[0].Body.IsValid()&&!Riders[0].Body->IsHidden(),TEXT("and are seen on it"));
	if (Belt.Load.Num()>=2)
	{
		const int32 Its=Belt.Load[1].Body;
		for (int32 I=0;I<200&&Belt.Load.Num()&&Belt.Load[0].Body!=Its;I++) {S->Simulate(.1f);Ride(.1f);}
		Expect(Its>=0&&Belt.Load.Num()&&Belt.Load[0].Body==Its&&Riders[Its].Seen==RideNow,TEXT("a thing on a belt keeps its own body when the one before it goes in"));
	}
	{
		// The pack, the marks, the faster belt laid over the old one, the side goals, the orders and the messages.
		const auto Bag=C->Inventory->GetStacks();const bool Was=bEndless;const int32 Old=Unit;
		auto Clear=[&]{C->Inventory->SetStacks({});};
		bEndless=false;Clear();
		const int32 Holds=PackRoom()*SlotMost;
		TArray<FWWStack> Heap={{"Stone",Holds+70}};
		Unload(Heap);
		Expect(C->Inventory->CountOf("Stone")==Holds&&WWStacks::Count(Heap,"Stone")==70&&PackUsed()==PackRoom()&&!Fits(1,"Stone"),TEXT("one thing may fill every slot, and then no more goes in"));
		Heap.Reset();for (FName Item:{FName("Clay"),FName("Coal"),FName("Leaf"),FName("Fiber"),FName("Branch"),FName("IronOre"),FName("CopperOre"),FName("Sand")}) Heap.Add({Item,Holds/8+SlotMost});
		C->Inventory->SetStacks({});
		Unload(Heap);
		Expect(PackUsed()==PackRoom()&&!Heap.IsEmpty()&&RoomFor("Plate")==0&&!Fits(1,"Plate"),TEXT("it is full when no slot is free"));
		C->Inventory->SetStacks({{"Stone",Holds-SlotMost},{"Leaf",12}});
		Expect(PackUsed()==PackRoom()&&RoomFor("Leaf")==SlotMost-12&&RoomFor("Plate")==0&&RoomFor("Stone")==0,TEXT("a slot that is not full takes more of its own"));
		C->Inventory->SetStacks({{"Stone",Holds}});
		{
			// What is given to a full pack is in it all the same: nothing is lost, and nothing lies on the ground.
			const auto Lay0=S->Drops;const int32 Lain=Items.Num();
			Stow("Plate",30);Stow("Gear",5);
			Expect(Carried()==Holds+35&&PackUsed()==PackRoom()+2&&S->Drops.Num()==Lay0.Num()&&Items.Num()==Lain&&C->Inventory->CountOf("Plate")==30&&C->Inventory->CountOf("Gear")==5,TEXT("what is given to a full pack does not fall"));
			C->Inventory->SetStacks({{"Stone",Holds-2*SlotMost-5}});
			Expect(FitsAll({{"Wood",6},{"Branch",40},{"Stone",5}})&&!FitsAll({{"Wood",6},{"Branch",41}})&&TooMuch({{"Wood",6},{"Branch",41}}).Item=="Branch"&&Carried()==Holds-2*SlotMost-5,TEXT("and it is known beforehand what does not go in"));
			// A heap put down is one thing, and is taken up again as far as there is room.
			const auto Full=C->Inventory->GetStacks();
			C->Inventory->SetStacks({{"Stone",40},{"Clay",7},{"Coal",3}});
			MovePack(0,2);Expect(C->Inventory->GetStacks()[2].Item=="Stone"&&C->Inventory->GetStacks()[0].Item=="Coal",TEXT("two things change places"));
			MovePack(0,9);Expect(C->Inventory->GetStacks().Num()==3&&C->Inventory->GetStacks()[2].Item=="Coal",TEXT("and an empty cell takes the last place"));
			MovePack(1,0);Selected=0;DropItem(MAX_int32);
			const bool bHeap=S->Drops.Last().Kind=="Stone"&&Items.Last().Count==40;
			Expect(bHeap&&C->Inventory->CountOf("Stone")==0,TEXT("all of it is put down in one heap"));
			if (bHeap)
			{
				C->Inventory->SetStacks({{"Stone",Holds-15}});
				auto Take=[&]{Contact=Items.Last().Model.Get();Pending="Grab";Perform();Pending=NAME_None;Contact.Reset();};
				Take();Expect(C->Inventory->CountOf("Stone")==Holds&&Items.Last().Count==25&&S->Drops.Last().Output[0].Count==25,TEXT("as much as goes in is taken from a heap"));
				C->Inventory->SetStacks({});Take();Expect(C->Inventory->CountOf("Stone")==25&&S->Drops.Num()==Lay0.Num(),TEXT("and then the rest"));
			}
			C->Inventory->SetStacks({{"Stone",40}});Selected=0;PackMuch=2;PackTrash=NAME_None;
			TrashItem();const bool bAsked=C->Inventory->CountOf("Stone")==40;TrashItem();
			Expect(bAsked&&C->Inventory->CountOf("Stone")==20,TEXT("a thing is destroyed at the second click"));
			Selected=-1;PackMuch=0;PackTrash=NAME_None;
			while (Items.Num()>Lain) {if (Items.Last().Model.IsValid()) Items.Last().Model->Destroy();Items.Pop();}
			S->Drops=Lay0;C->Inventory->SetStacks(Full);
		}
		C->Inventory->SetStacks({{"Stone",Holds+5}});Tales(0);Expect(bHeavy,TEXT("too much is too heavy to run with"));
		Clear();Tales(0);Expect(!bHeavy&&Holds>=1200,TEXT("and light again"));
		for (FName Item:{FName("Gear"),FName("Plate"),FName("Motor"),FName("Circuit"),FName("Plastic")}) C->Inventory->Add(Item,20);
		Unit=First+2;Action=0;
		Option(3);Option(3);Option(3);
		Expect(S->Units[First+2].Mark==3&&C->Inventory->CountOf("Motor")==18,TEXT("a machine goes to its third mark and no further"));
		{
			// Planks in a chest 20 m off build another chest; the same at 40 m do not. Bag first, and nothing is paid for twice.
			AddUnit("Chest",C->GetActorLocation()+FVector(2000,0,0),0);
			const int32 Box=S->Units.Num()-1;
			const auto& Chest=*S->Def("Chest");const FName Plank=Chest.Cost[0].Item;const int32 Need=Chest.Cost[0].Count;
			auto Fresh=[&](double Far){S->Units[Box].Pos=C->GetActorLocation()+FVector(Far,0,0);S->Units[Box].Input={{Plank,Need+1}};StoresAt=0;};
			auto Inside=[&]{return WWStacks::Count(S->Units[Box].Input,Plank);};
			const auto Pack=C->Inventory->GetStacks();
			TMap<int32,TArray<FWWStack>> Aside; // what the camp's own chests hold
			for (int32 I=0;I<Box;I++) if (S->Units[I].Kind=="Chest") {Aside.Add(I,S->Units[I].Input);S->Units[I].Input.Reset();}
			Clear();Fresh(4000);Expect(!CanMake(Chest),TEXT("a chest 40 m off is too far to build from"));
			Fresh(2000);Expect(CanMake(Chest)&&Inside()==Need+1&&CanMake(Chest,true)&&Inside()==1&&!CanMake(Chest),TEXT("a chest 20 m off pays, once"));
			Fresh(2000);C->Inventory->Add(Plank,2);
			Expect(CanMake(Chest,true)&&C->Inventory->CountOf(Plank)==0&&Inside()==3,TEXT("the pack pays first"));
			for (auto& P:Aside) S->Units[P.Key].Input=P.Value;
			S->Units[Box].Input.Reset();S->Did("Chest");Unit=Box;Remove();
			C->Inventory->SetStacks(Pack);StoresAt=0;
		}
		{
			// The gifts wait in the factory window, one after the other, and the keys 1 and 2 take them.
			const auto Taken=S->Gifts;const bool Window=bLedger;S->Gifts.Reset();
			const int32 Room=PackRoom();
			bLedger=true;Option(1);Expect(S->Gift(0)==2&&PackRoom()==Room&&S->OpenGift()==1,TEXT("the second gift of the Copper Age"));
			S->Gifts[0]=0;Option(0);Expect(S->Gift(0)==1&&PackRoom()==Room+5,TEXT("or the first: a wider pack"));
			Option(0);Option(0);Option(1);Expect(S->OpenGift()==-1&&S->Gift(3)==2,TEXT("and then none is left"));
			S->Gifts=Taken;bLedger=Window;StoresAt=0;Hush();
			Expect(S->Signals(4)&&S->SignalFrom[0]==2,TEXT("signals open by era"));
		}
		const int32 Links=S->Links.Num();
		{const FName Held0=Building;const int32 KeptStart=StartId;const bool Built=C->bBuild;
		C->bBuild=true;Building="Belt3";StartId=Id(2);
		const int32 At3=S->Links.IndexOfByPredicate([&](const FGXLink& L){return L.Kind=="Belt"&&L.From==Id(2);});
		if (At3>=0) {EraseLink(At3);AddLink(Id(2),Id(4),"Belt3");}
		Building=Held0;StartId=KeptStart;C->bBuild=Built;}
		Expect(S->Links.Num()==Links&&S->Links.Last().Kind=="Belt3"&&Lines.Num()==Links,TEXT("an express belt in the old one's place"));
		const bool Ended=S->Milestones.Contains("Genesis");S->Milestones.AddUnique("Genesis");
		const auto Done=S->OrderDone,From=S->OrderFrom;const auto Machined=S->Auto;
		for (int32 I=0;I<3;I++) S->OrderFrom[I]=WWStacks::Count(S->Auto,Order(I).Item);
		const float Pace=S->Boost();
		WWStacks::Add(S->Auto,Order(1).Item,Order(1).Count);Orders();Orders();
		Expect(S->OrderDone[1]==Done[1]+1&&S->OrderDone[0]==Done[0]&&S->Boost()>Pace&&Filled(1)==0,TEXT("an order is filled once and speeds the machines up"));
		S->OrderDone=Done;S->OrderFrom=From;S->Auto=Machined;if (!Ended) S->Milestones.Remove("Genesis");
		Speak(3);
		Expect(Speech==3&&Voice>0&&!Speakers.IsEmpty(),TEXT("a radio message speaks"));
		Hush();
		Unit=Old;C->Inventory->SetStacks(Bag);bEndless=Was;
	}
	{
		// The creative game, from an empty pack in the first age.
		const auto Bag=C->Inventory->GetStacks();const auto Miles=S->Milestones;const bool Was=bEndless;const float Whole=C->Health;
		const int32 Way=S->Mode,Age1=S->Era,Page1=S->Chapter,Told1=S->Heard;
		S->Milestones.Reset();S->Mode=3;S->Era=0;bEndless=false;C->Inventory->SetStacks({});
		Provide();
		FString Shut;int32 Ways1=0;
		for (const auto& D:S->Catalog->Entries) if (D.Group=="Build"||D.Group=="Link") {Ways1++;if (!S->Knows(D)||!CanMake(D,true)) Shut+=D.Item.ToString()+TEXT(" ");}
		Expect(Ways1>50&&Shut.IsEmpty(),*FString::Printf(TEXT("a creative game: %d things can be built at once, not: %s"),Ways1,*Shut));
		Expect(C->Inventory->CountOf("Plate")==EndlessMost&&C->Inventory->CountOf("Computer")==EndlessMost&&C->Inventory->CountOf("Axe")==1&&RoomFor("Stone")>0,TEXT("and the pack is as full as before"));
		C->Hurt(500,FVector::ZeroVector,FVector::ZeroVector,"Fall");
		Expect(C->Health==Whole&&S->Need()==0&&!NextGoal()&&S->OpenGift()<0,TEXT("nothing hurts, no hunger, and nothing is asked"));
		S->Milestones=Miles;S->Mode=Way;S->Era=Age1;S->Chapter=Page1;S->Heard=Told1;bEndless=Was;C->Inventory->SetStacks(Bag);Sort();
	}
	WildTest();
	ColdTest();
	IsleTest();
	LooseTest();
	MineTest();
	LifeTest();
	RoadTest();
	NotesTest();
	FriendsTest();
	SeaTest();
	EndTest();
	ThingTest();
	FilterTest();
	BridgeTest();
	AfterTest();
	ScoutTest();
	DeathTest();
	PlanTest();
	PlotTest();
	ChestTest();
	PortTest();
	UE_LOG(LogTemp,Display,TEXT("GENESIS ERA TEST %s (%d failed)"),Fail?TEXT("FAIL"):TEXT("PASS"),Fail);
#endif
}
#undef SAY
#undef GX

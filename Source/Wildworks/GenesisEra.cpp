// The road from the Mesolithic to artificial intelligence. Every era has a few goals; when all are met the next era begins
// and what it discovers appears in the craft window and on the shelves (FGenesisDef::Era, Tools/genesis_catalog.py).
// Goals with Auto count only what machines made: each age is finished by making its new thing without hands.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWHUD.h"
#include "WWInventoryComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/Texture2D.h"
#define GX(A,E,T) Tr(TEXT(A),TEXT(E),TEXT(T))
#define SAY(A,E,T) TEXT(A),TEXT(E),TEXT(T)

const TArray<UGenesisSession::FGXEra>& UGenesisSession::Eras()
{
	static const TArray<FGXEra> List={
		{SAY("Mezolit dövrü","Mesolithic","Mezolitik Çağ"),{
			{"Rope",1,false,SAY("E ilə yerdən lif topla. Tab: çantada ip hazırla","Gather fibre with E. Tab: make rope in the pack","E ile lif topla. Tab: çantada ip yap")},
			{"Axe",1,false,SAY("Daş və budaq topla, Tab ilə balta hazırla","Gather stone and branches, make an axe with Tab","Taş ve dal topla, Tab ile balta yap")},
			{"Wood",8,false,SAY("Baltanı götür (2) və ağaca vur","Take the axe (2) and strike a tree","Baltayı al (2) ve ağaca vur")},
			{"Campfire",1,false,SAY("B: tikinti. Tonqal qur və odun at","B: build. Place a campfire and feed it","B: yapı. Kamp ateşi kur ve odun at")}}},
		{SAY("Neolit dövrü","Neolithic","Neolitik Çağ"),{
			{"Bench",1,false,SAY("B: iş masası qur","B: build a workbench","B: tezgah kur")},
			{"Pick",1,false,SAY("Külüng filiz qazmaq üçündür","A pickaxe breaks ore out of the rock","Kazma, kayadan cevher çıkarır")},
			{"Roof",1,false,SAY("Ev tik: bünövrə, divar, qapı, dam","Build a house: foundation, walls, door, roof","Ev kur: temel, duvar, kapı, çatı")},
			{"Bed",1,false,SAY("Çarpayı qur. Gecə E ilə səhərə qədər yat","Build a bed. At night E sleeps until morning","Yatak kur. Gece E ile sabaha kadar uyu")},
			{"Kiln",1,false,SAY("Gil və daşdan soba tik","Build a kiln of clay and stone","Kil ve taştan ocak kur")}}},
		{SAY("Mis dövrü","Copper Age","Bakır Çağı"),{
			{"Copper",4,false,SAY("Mis filizini qaz, sobanın yanında ərit. C: yataqların yeri","Mine copper ore, smelt it by the kiln. C: where the beds are","Bakır cevheri kaz, ocağın yanında erit. C: yatakların yeri")},
			{"Cable",2,false,SAY("İş masasının yanında misdən kabel hazırla","Make copper cable at the workbench","Tezgahta bakırdan kablo yap")},
			{"Windmill",1,false,SAY("Külək generatoru qur: ilk elektrik","Build a wind turbine: the first electricity","Rüzgâr türbini kur: ilk elektrik")},
			{"Miner",1,false,SAY("Mədəni mis yatağının üstündə qur, xətlə generatora qoş","Place a miner on the copper bed and wire it to the turbine","Madeni bakır yatağına kur, hatla türbine bağla")},
			{"CopperOre",20,true,SAY("Mədəndən sandığa konveyer çək, filiz özü yığılsın","Run a belt from the miner to a chest and let it fill","Madenden sandığa bant çek, cevher kendi biriksin")}}},
		{SAY("Dəmir dövrü","Iron Age","Demir Çağı"),{
			{"Ingot",4,false,SAY("Dəmir filizini qaz və sobanın yanında ərit","Mine iron ore and smelt it by the kiln","Demir cevheri kaz ve ocağın yanında erit")},
			{"Gear",2,false,SAY("Külçədən lövhə, lövhədən dişli hazırla","Turn ingots into plates and plates into gears","Külçeden levha, levhadan dişli yap")},
			{"Smelter",1,false,SAY("Əritmə sobası qur. Güc çatmırsa, daha bir generator","Build a smelter. Short of power, add a turbine","Dökümcü kur. Güç yetmezse bir türbin daha")},
			{"Press",1,false,SAY("Pres külçəni özü lövhə edir","A press turns ingots into plates by itself","Pres külçeyi kendisi levha yapar")},
			{"Plate",20,true,SAY("Zəncir: mədən, əritmə sobası, pres, sandıq","The chain: miner, smelter, press, chest","Zincir: maden, dökümcü, pres, sandık")}}},
		{SAY("Sənaye inqilabı","Industrial Revolution","Sanayi Devrimi"),{
			{"Coal",20,true,SAY("Kömür yatağında mədən qur","Place a miner on the coal bed","Kömür yatağına maden kur")},
			{"Pump",1,false,SAY("Palçıqlı çökəklikdə su nasosu qur","Place a pump in the muddy hollow","Çamurlu çukura su pompası kur")},
			{"CoalGen",1,false,SAY("Kömür generatoruna kömür konveyerlə, su boru ilə gəlir","The coal plant takes coal by belt and water by pipe","Santrale kömür bantla, su boruyla gelir")},
			{"Concrete",8,false,SAY("İş masasında daşdan beton hazırla","Make concrete from stone at the workbench","Tezgahta taştan beton yap")},
			{"Platform",4,false,SAY("Havada düz meydança qur. Təkər: hündürlük","Build a level deck above the ground. Wheel: height","Havada düz zemin kur. Teker: yükseklik")}}},
		{SAY("Elektrik dövrü","Electric Age","Elektrik Çağı"),{
			{"Assembler",1,false,SAY("Yığım maşını hissələri birləşdirir. 5: resept","An assembler puts parts together. 5: recipe","Montaj makinesi parçaları birleştirir. 5: tarif")},
			{"Gear",20,true,SAY("Yığım maşınına lövhə ver: dişli özü hazırlanır","Feed an assembler plates: gears make themselves","Montaj makinesine levha ver: dişli kendi yapılır")},
			{"Cable",20,true,SAY("Mis külçə verilən yığım maşını kabel hazırlayır","An assembler fed with copper makes cable","Bakır verilen montaj makinesi kablo yapar")},
			{"Battery",1,false,SAY("Batareya artıq gücü saxlayır, çatmayanda verir","A battery keeps spare power and gives it back","Batarya fazla gücü saklar, gerekince verir")},
			{"Motor",10,true,SAY("Dişli və kabeldən mühərrik yığ","Assemble motors from gears and cable","Dişli ve kablodan motor yap")},
			{"Station",1,false,SAY("Stansiyanın qeydini dinlə","Play the observatory's recording","İstasyonun kaydını dinle")}}},
		{SAY("Neft dövrü","Oil Age","Petrol Çağı"),{
			{"OilRig",1,false,SAY("Neft gölməçəsinin yanında quyu qur. C: yeri","Place a well by the oil seep. C: where","Petrol sızıntısının yanına kuyu kur. C: yeri")},
			{"Refinery",1,false,SAY("Neft borusunu neft emalına çək","Pipe the oil to a refinery","Petrol borusunu rafineriye çek")},
			{"Plastic",20,true,SAY("Neft emalında 5 ilə plastik reseptini seç","Choose the plastic recipe at a refinery with 5","Rafineride 5 ile plastik tarifini seç")},
			{"FuelGen",1,false,SAY("İkinci emaldan yanacaqla güclü generator işlət","Run a strong generator on a second refinery's fuel","İkinci rafinerinin yakıtıyla güçlü jeneratör çalıştır")}}},
		{SAY("Kompüter dövrü","Computer Age","Bilgisayar Çağı"),{
			{"Silicon",20,true,SAY("Əritmə sobasına daş və kömür ver: silisium","Feed a smelter stone and coal: silicon","Dökümcüye taş ve kömür ver: silisyum")},
			{"Circuit",20,true,SAY("Silisium, kabel və plastikdən mikrosxem yığ","Assemble circuits from silicon, cable and plastic","Silisyum, kablo ve plastikten mikroçip yap")},
			{"Computer",5,true,SAY("Mikrosxem, plastik və lövhədən kompüter yığ","Assemble computers from circuits, plastic and plates","Mikroçip, plastik ve levhadan bilgisayar yap")}}},
		{SAY("Süni intellekt dövrü","Age of Artificial Intelligence","Yapay Zekâ Çağı"),{
			{"NeuralChip",20,true,SAY("Mikrosxem və silisiumdan neyron çipi yığ","Assemble neural chips from circuits and silicon","Mikroçip ve silisyumdan nöral çip yap")},
			{"Server",1,false,SAY("Server qur: neyron çipləri ilə model öyrədir","Build a server rack: it trains a model on neural chips","Sunucu kur: nöral çiplerle model eğitir")},
			{"Model",5,true,SAY("Serverə çip və 40 kW güc ver, model öyrənsin","Give the server chips and 40 kW and let it learn","Sunucuya çip ve 40 kW güç ver, model öğrensin")},
			{"Genesis",1,false,SAY("Stansiyaya hissələri ver, dirəklə 100 kW çək, GENESIS-i oyat","Bring the parts to the observatory, wire it 100 kW, wake GENESIS","İstasyona parçaları ver, 100 kW çek, GENESIS'i uyandır")}}}};
	return List;
}
int32 UGenesisSession::Reached(const FGXGoal& G) const
{
	if (G.Item=="Station") return S->Recording;
	if (G.Item=="Genesis") return S->Milestones.Contains("Genesis");
	return FMath::Min(G.Count,WWStacks::Count(G.Auto?S->Auto:S->Made,G.Item));
}
const UGenesisSession::FGXGoal* UGenesisSession::NextGoal() const
{
	for (const auto& G:Eras()[S->Era].Goals) if (Reached(G)<G.Count) return &G;
	return nullptr;
}
void UGenesisSession::Sort()
{
	Recipes.Reset();
	for (auto& List:Shelves) List.Reset();
	static const TMap<FName,int32> Where=[]{
		TMap<FName,int32> M;
		const TArray<FName> Sets[ShelfCount]={{"Campfire","Bench","Chest","Kiln","Bed"},{"Base","Wall","Window","Door","Floor","Roof","Stairs"},{"Platform","Ramp"},
			{"Windmill","Bio","CoalGen","FuelGen","Battery"},{"Pole","Wire","Socket","Switch","Tower","Lamp"},
			{"Miner","Smelter","Press","Assembler","Pump","OilRig","Refinery","Server"},{"Belt","Pipe","Splitter","Merger"}};
		for (int32 I=0;I<ShelfCount;I++) for (FName K:Sets[I]) M.Add(K,I);
		return M;}();
	for (int32 I=0;I<S->Catalog->Entries.Num();I++)
	{
		const auto& D=S->Catalog->Entries[I];
		if (D.Era>S->Era) continue;
		if (D.Group=="Craft") Recipes.Add(I);
		if (const int32* At=Where.Find(D.Item);At&&(D.Group=="Build"||D.Group=="Link")) Shelves[*At].Add(I);
	}
	// The newest discoveries first.
	Recipes.StableSort([&](int32 A,int32 B){return S->Catalog->Entries[A].Era>S->Catalog->Entries[B].Era;});
}
void UGenesisSession::Discover()
{
	bool Grew=false;
	while (S->Era<UGenesisSave::LastEra&&!NextGoal()) {S->Era++;Grew=true;}
	S->Chapter=S->Era;
	if (!Grew) return;
	Sort();
	EraShow=9;Craft=0;
	C->Sound(C->UiSelect,1.f);C->Sound(C->ForgeSounds,.9f);
	UE_LOG(LogTemp,Display,TEXT("GENESIS era %d"),S->Era);
	Save();
}
void UGenesisSession::Cycle()
{
	auto* U=Target();
	const auto* List=U?S->Makes.Find(U->Kind):nullptr;
	if (!List) return;
	TArray<int32> Known;
	for (int32 I:*List) if (S->Catalog->Entries[I].Era<=S->Era) Known.Add(I);
	if (Known.Num()<2) return;
	const auto* Now=S->Recipe(*U);
	const int32 At=Known.IndexOfByPredicate([&](int32 I){return &S->Catalog->Entries[I]==Now;});
	for (const auto* Bag:{&U->Input,&U->Output}) for (const auto& T:*Bag) C->Inventory->Add(T.Item,T.Count);
	U->Input.Reset();U->Output.Reset();U->Progress=0;
	U->Recipe=S->Catalog->Entries[Known[(At+1)%Known.Num()]].Item;
	// A pipe cannot carry the new thing if it is solid, nor a belt if it flows.
	const int32 Id=U->Id;const bool Wet2=UGenesisSave::Liquid(U->Recipe);const FName Made=U->Recipe;
	for (int32 I=S->Links.Num()-1;I>=0;I--) if (S->Links[I].From==Id&&S->Links[I].Kind!="Wire"&&(S->Links[I].Kind=="Pipe")!=Wet2) EraseLink(I);
	Feedback(Name(Made));C->Sound(C->UiMove,.5f);
}
void UGenesisSession::DrawGoals(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	auto Box=[&](float X,float Y,float A,float B,FLinearColor Tint){H.DrawRect(Tint,X*K,Y*K,A*K,B*K);};
	const auto& E=Eras()[S->Era];
	const float X=W-566,HourNow=Hour();
	const auto* Now=NextGoal();
	const float Tall=48+34*E.Goals.Num()+(Now?66:40);
	Box(X,36,530,Tall,Ink);Box(X,36,530,36,Soft);
	H.Text(FString::Printf(TEXT("%d / %d   %s"),S->Era+1,UGenesisSave::LastEra+1,*Tr(E.Az,E.En,E.Turk)),X+16,42,Copper,.96f);
	H.Text(FString::Printf(TEXT("%02d:%02d"),int(HourNow),int(HourNow*60)%60),X+445,40,Text,1.04f);
	float Y=80;
	for (const auto& G:E.Goals)
	{
		const int32 Have=Reached(G);
		const bool Done=Have>=G.Count,On=&G==Now;
		if (On) Box(X+4,Y-2,522,32,Hot);
		if (On) Box(X+4,Y-2,3,32,Copper);
		if (G.Item!="Station"&&G.Item!="Genesis") Icon(H,G.Item,X+34,Y+14,30,K);
		H.Text(G.Item=="Genesis"?FString(TEXT("GENESIS")):Name(G.Item),X+62,Y+4,Done?Muted:Text,.92f);
		if (G.Auto) H.Text(GX("maşınla","by machine","makineyle"),X+300,Y+5,Done?Muted:Copper,.82f);
		H.Text(Done?GX("Hazır","Done","Tamam"):FString::Printf(TEXT("%d / %d"),Have,G.Count),X+438,Y+4,Done?Green:Text,.92f);
		Y+=34;
	}
	Box(X+12,Y+2,506,1,Line);
	const FString Way=Now?Tr(Now->Az,Now->En,Now->Turk):GX("GENESIS işləyir. Zavodu genişləndir","GENESIS runs. Expand your factory","GENESIS çalışıyor. Fabrikayı büyüt");
	// Two lines at most, broken at a word.
	int32 Cut=Way.Len();
	if (Cut>58) {Cut=58;while (Cut>20&&Way[Cut]!=' ') Cut--;}
	H.Text(Way.Left(Cut),X+16,Y+10,Text,.84f);
	if (Cut<Way.Len()) H.Text(Way.Mid(Cut+1),X+16,Y+32,Text,.84f);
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
	for (const auto& D:S->Catalog->Entries) if (D.Era==S->Era&&D.Group!="Raw"&&New.Num()<9) New.Add(D.Item);
	const float Wide=FMath::Max(560.f,New.Num()*92.f+60),X=(W-Wide)/2;
	Box(X,150,Wide,216,Ink);Box(X,150,Wide,4,Copper);
	H.Text(FString::Printf(TEXT("%s   %d / %d"),*GX("YENI DÖVR","NEW ERA","YENI ÇAĞ"),S->Era+1,UGenesisSave::LastEra+1),X+30,170,Fade(Copper),.9f);
	H.Text(Tr(E.Az,E.En,E.Turk),X+30,196,Fade(Text),1.9f);
	H.Text(GX("Kəşflər","Discoveries","Keşifler"),X+30,244,Fade(Muted),.86f);
	if (A>.6f) for (int32 I=0;I<New.Num();I++) Icon(H,New[I],X+72+92*I,312,72,K);
}
// The grid the thing looked at belongs to: what is made, used and stored, and the last minute of it.
void UGenesisSession::DrawPower(AWWHUD& H,float W,float K)
{
	using namespace GXC;
	const auto* U=Target();
	if (!U||!S->Grids.IsValidIndex(U->Circuit)) return;
	auto Box=[&](float X,float Y,float A,float B,FLinearColor Tint){H.DrawRect(Tint,X*K,Y*K,A*K,B*K);};
	const auto& G=S->Grids[U->Circuit];
	const float X=W-566,Y=702;
	Box(X,Y,530,212,Ink);Box(X,Y,530,34,Soft);
	H.Text(GX("Elektrik şəbəkəsi","Power grid","Elektrik şebekesi"),X+16,Y+6,Copper,.9f);
	H.Text(U->Tripped?GX("Qoruyucu atıb","Fuse blown","Sigorta attı"):U->Live?GX("İşləyir","On","Açık"):GX("Güc yoxdur","No power","Güç yok"),X+360,Y+6,U->Live?Green:Red,.9f);
	H.Text(FString::Printf(TEXT("%s   %.0f kW"),*GX("İstehsal","Production","Üretim"),G.Supply),X+16,Y+44,Text,.86f);
	H.Text(FString::Printf(TEXT("%s   %.0f kW"),*GX("Sərfiyyat","Consumption","Tüketim"),G.Demand),X+270,Y+44,G.Demand>G.Supply?Red:Text,.86f);
	if (G.Cells) H.Text(FString::Printf(TEXT("%s   %.0f %%"),*GX("Batareya","Battery","Batarya"),100*G.Stored/(G.Cells*UGenesisSave::BatterySize)),X+16,Y+68,Text,.86f);
	H.Text(FString::Printf(TEXT("%s   %d / %d"),*GX("Yuva","Sockets","Priz"),S->Wires(U->Id),UGenesisSave::Sockets(U->Kind)),X+270,Y+68,Muted,.86f);
	Box(X+16,Y+96,498,100,Hex(0x081014));
	if (const auto* Past=Meter.Find(U->Circuit))
	{
		float Most=10;
		for (const auto& P:*Past) Most=FMath::Max3(Most,P.X,P.Y);
		for (int32 I=0;I<Past->Num();I++)
		{
			const auto& P=(*Past)[I];
			const float At=X+16+I*8.3f;
			Box(At,Y+196-96*P.X/Most,7.3f,96*P.X/Most,P.X>P.Y?Red:Copper);
			Box(At,Y+195-96*P.Y/Most,8.3f,2,Green);
		}
	}
}
// dev: -genesis -gxtest -gxskip -gxkit -gxeratest: the eras, the shelves, decks, wires, belts and lifts through the lines the keys use.
void UGenesisSession::EraTest()
{
#if !UE_BUILD_SHIPPING
	int32 Fail=0;
	auto Expect=[&](bool Good,const TCHAR* What){UE_LOG(LogTemp,Display,TEXT("GENESIS ERA %s: %s"),Good?TEXT("ok"):TEXT("FAIL"),What);Fail+=!Good;};
	auto Work=[&](float Seconds){for (int32 I=0;I<int32(Seconds*10);I++) S->Simulate(.1f);};
	for (const auto& D:S->Catalog->Entries) if (D.Item!="Wire"&&D.Item!="Belt"&&!Model(D.Item)) {Fail++;UE_LOG(LogTemp,Error,TEXT("GENESIS ERA no model for %s"),*D.Item.ToString());}
	for (FName K:{FName("Column"),FName("BeltSeg"),FName("BeltLeg"),FName("LiftSeg"),FName("PipeSeg"),FName("PipeLeg"),FName("PipeRise"),FName("WireSeg"),FName("Plug"),FName("Rotor"),FName("Drill"),FName("Beam")}) Expect(Model(K)!=nullptr,*FString::Printf(TEXT("model %s"),*K.ToString()));
	Expect(Eras().Num()==UGenesisSave::LastEra+1,TEXT("nine eras"));
	for (int32 E=0;E<Eras().Num();E++) for (const auto& G:Eras()[E].Goals)
		if (G.Item!="Genesis") if (const auto* D=S->Def(G.Item);!D||D->Era>E||(G.Auto&&G.Item!="Coal"&&G.Item!="CopperOre"&&D->Machine.IsNone())) {Fail++;UE_LOG(LogTemp,Error,TEXT("GENESIS ERA goal %s of era %d cannot be met"),*G.Item.ToString(),E);}
	// Walk the whole road: meeting the goals of each era opens the next, and nothing opens early.
	const auto Made=S->Made,Auto=S->Auto;
	S->Made.Reset();S->Auto.Reset();S->Era=0;S->Recording=false;Sort();
	Expect(!Recipes.ContainsByPredicate([&](int32 I){return S->Catalog->Entries[I].Item=="Computer";}),TEXT("no computer in the Mesolithic"));
	for (int32 E=0;E<UGenesisSave::LastEra;E++)
	{
		Discover();
		if (S->Era!=E) {Fail++;UE_LOG(LogTemp,Error,TEXT("GENESIS ERA %d opened early"),S->Era);}
		for (const auto& G:Eras()[E].Goals) {if (G.Item=="Station") S->Recording=true;else WWStacks::Add(G.Auto?S->Auto:S->Made,G.Item,G.Count);}
		Discover();
		if (S->Era!=E+1) {Fail++;UE_LOG(LogTemp,Error,TEXT("GENESIS ERA %d did not open"),E+1);}
	}
	int32 Shown=0;
	for (const auto& List:Shelves) {Shown+=List.Num();if (List.Num()>8) {Fail++;UE_LOG(LogTemp,Error,TEXT("GENESIS ERA a shelf holds %d"),List.Num());}}
	int32 Things=0;
	for (const auto& D:S->Catalog->Entries) Things+=D.Group=="Build"||D.Group=="Link";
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
	S->Made=Made;S->Auto=Auto;EraShow=0;

	// A chain on two levels: miner on the ground, chest on a deck, a belt with a lift between them; wires by poles.
	const FVector Home=Land(C->GetActorLocation()+FVector(-600,-1400,0));
	const int32 First=S->Units.Num(),Lifts=S->Links.Num();
	AddUnit("Windmill",Home+FVector(-900,0,0),0);AddUnit("Pole",Home+FVector(-500,300,0),0);AddUnit("Miner",Home,0);
	AddUnit("Platform",Home+FVector(1200,0,400),0);AddUnit("Chest",Home+FVector(1200,0,400),0);
	auto Id=[&](int32 I){return S->Units[First+I].Id;};
	AddLink(Id(0),Id(1),"Wire");AddLink(Id(1),Id(2),"Wire");AddLink(Id(2),Id(4),"Belt");
	S->Units[First+2].Ore="CopperOre";
	const auto& Belt=S->Links[Lifts+2];
	UE_LOG(LogTemp,Display,TEXT("GENESIS ERA belt with a lift is %.0f cm long, %d points"),Belt.Length,Lines[Lifts+2].Path.Num());
	Expect(Belt.Length>1300&&Belt.Length<2400&&Lines[Lifts+2].Path.Num()>10,TEXT("belt climbs by a lift"));
	Expect(Under(Home+FVector(1200,0,340))>200,TEXT("deck stands clear of the ground"));
	Work(40);
	Expect(S->Units[First+2].Live&&WWStacks::Count(S->Units[First+4].Input,"CopperOre")>5,TEXT("ore reaches the deck by itself"));
	Expect(Belt.Load.Num()>=2,TEXT("many things ride one belt"));
	Ride(.01f);
	Expect(Riders.Num()>=2&&Riders[0].IsValid()&&!Riders[0]->IsHidden(),TEXT("and are seen on it"));
	UE_LOG(LogTemp,Display,TEXT("GENESIS ERA TEST %s (%d failed)"),Fail?TEXT("FAIL"):TEXT("PASS"),Fail);
#endif
}
#undef SAY
#undef GX

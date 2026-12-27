// The rules of the factory without the engine: UGenesisSave::Test as -gxtest runs it in the game, over the same catalogue. Tools/rules/rules.py builds and starts it.
// What the save keeps and forgets is copied by hand below; that the real file does the same is for the game's own test.
#include "GenesisWorld.h"
#include "Kismet/GameplayStatics.h"
#include "WWDiary.h"
#include <fstream>
#include <random>
#include <sstream>

FWWStep::FWWStep(const TCHAR*) {} // nobody looks at the clock here
FWWStep::~FWWStep() {}
USaveGame* WWCopy(USaveGame* From)
{
	auto* S=new UGenesisSave(*static_cast<UGenesisSave*>(From));
	S->Catalog=nullptr;S->Lookup.Reset();S->Makes.Reset();S->Index.Reset();S->Routes.Reset();S->Machines.Reset();S->Grids.Reset();S->Flow.Reset();
	S->AirRate=0;S->ReinFor=60;S->JustHeld=0;S->Helpless=false;
	for (auto& U:S->Units) {U.Rained=U.Live=U.Busy=U.Ready=false;U.Idle=99;U.Gone=U.Sent=0;U.Calm=1;U.Demand=U.Supply=U.Stored=0;U.Circuit=-1;}
	for (auto& L:S->Links) {L.Rate=L.Rise=0;L.Weak=false;L.A=L.B=-1;}
	for (auto& T:S->Trucks) {T.Beat=T.Go=0;T.Blocked=false;}
	return S;
}
static TArray<FWWStack> Stacks(const std::string& In)
{
	TArray<FWWStack> Out;
	std::istringstream Words(In);
	for (std::string One;Words>>One;) {const size_t Star=One.find('*');Out.Add({FName(One.substr(Star+1).c_str()),std::stoi(One.substr(0,Star))});}
	return Out;
}
// Factories put together at random, some of them senseless: whatever happens in them, a thing is only made and used by what the statistics know (Flow), nothing gets lost or
// doubled on a belt, in a pipe, on a rope or over a save, and nothing is overfull.
static int32 Jumble(UGenesisCatalog* Book,int32 Seed) // how many things were made in it
{
	std::mt19937 Any(Seed);
	auto Roll=[&](int32 Most){return int32(Any()%uint32(FMath::Max(1,Most)));};
	auto* S=NewObject<UGenesisSave>();
	S->Catalog=Book;S->Era=UGenesisSave::LastEra;S->Validate();
	TArray<FName> Kinds,Things;
	for (const auto& D:Book->Entries)
	{
		if (D.Power!=0||UGenesisSave::Store(D.Item)||UGenesisSave::Valve(D.Item)||UGenesisSave::Packs(D.Item)>0||D.Item=="Switch") Kinds.Add(D.Item);
		if (D.Group=="Raw"||D.Group=="Part") Things.Add(D.Item);
	}
	const int32 Size=6+Roll(20);
	for (int32 I=0;I<Size;I++)
	{
		auto& U=S->Units.AddDefaulted_GetRef();
		U.Kind=I==0?FName("Fusion"):Kinds[Roll(Kinds.Num())];U.Id=S->NextId++;U.Pos=FVector(Roll(9000),Roll(9000),Roll(3)*600);U.Mark=1+Roll(3);
		if (const auto* List=S->Makes.Find(U.Kind);List&&Roll(3)) U.Recipe=Book->Entries[(*List)[Roll(List->Num())]].Item;
		if (UGenesisSave::Crate(U.Kind)||UGenesisSave::Store(U.Kind)) for (int32 J=Roll(6);J>=0;J--) WWStacks::Add(U.Input,Things[Roll(Things.Num())],1+Roll(60));
		else if (U.Kind=="Tank") {TArray<FName> Wet;for (FName K:Things) if (UGenesisSave::Liquid(K)) Wet.Add(K);if (Wet.Num()) U.Input.Add({Wet[Roll(Wet.Num())],1+Roll(200)});}
		else {if (const auto* R=S->Recipe(U)) for (const auto& F:R->Feed) if (Roll(4)) WWStacks::Add(U.Input,F.Item,Roll(30)+1);}
		if (U.Kind=="Fusion") WWStacks::Add(U.Input,"Water",20);
		if (UGenesisSave::Packs(U.Kind)) U.Fuel=Roll(100);
	}
	auto Tie=[&](int32 A,int32 B,FName K,float Long){auto& L=S->Links.AddDefaulted_GetRef();L.From=S->Units[A].Id;L.To=S->Units[B].Id;L.Kind=K;L.Length=Long;L.Out=Roll(3);};
	for (int32 I=1;I<Size;I++) if (Roll(8)) Tie(Roll(I),I,"Wire",0);
	for (int32 I=0;I<2*Size;I++)
	{
		const int32 A=Roll(Size),B=Roll(Size);
		if (A==B) continue;
		const FName Ka=S->Units[A].Kind,Kb=S->Units[B].Kind;
		if (Ka==Kb&&(Ka=="DronePort"||Ka=="CableTower")) Tie(A,B,Ka=="DronePort"?"Air":"Ropeway",3000+Roll(9000));
		else Tie(A,B,Roll(3)?FName(Roll(3)==0?"Belt":Roll(2)?"Belt2":"Belt3"):FName("Pipe"),200+Roll(4000));
	}
	if (!S->Validate()) {std::printf("WRONG jumble %d is not taken\n",Seed);GWrong++;return 0;}
	S->Connect();
	auto Sum=[&](TMap<FName,int32>& Out)
	{
		for (const auto& U:S->Units) {for (const auto& T:U.Input) Out.FindOrAdd(T.Item,0)+=T.Count;for (const auto& T:U.Output) Out.FindOrAdd(T.Item,0)+=T.Count;}
		for (const auto& L:S->Links) {for (const auto& T:L.Load) Out.FindOrAdd(T.Item,0)++;if (L.Fill>0) Out.FindOrAdd(L.Fluid,0)+=FMath::RoundToInt32(L.Fill);}
	};
	TMap<FName,int32> Had,Has;
	TMap<FName,FIntPoint> Told;
	Sum(Had);
	for (int32 Tenth=0;Tenth<1800;Tenth++)
	{
		if (Tenth%300==299) // saved and loaded in the middle of it all, a machine better, a switch thrown
		{
			for (const auto& F:S->Flow) {auto& One=Told.FindOrAdd(F.Key,FIntPoint(0,0));One.X+=F.Value.X;One.Y+=F.Value.Y;}
			auto* Next=static_cast<UGenesisSave*>(WWCopy(S));Next->Catalog=Book;Next->Validate();S=Next;
			auto& U=S->Units[Roll(S->Units.Num())];U.Mark=1+Roll(3);if (U.Kind=="Switch") U.Open=!U.Open;
			S->Connect();
		}
		S->Simulate(.1f);
		for (const auto& G:S->Grids) if (G.Demand>G.Most+.01f||G.Demand<0) {std::printf("WRONG jumble %d: a grid asks for %f of %f\n",Seed,G.Demand,G.Most);GWrong++;return 0;}
		for (const auto& L:S->Links) for (int32 I=1;I<L.Load.Num();I++) if (UGenesisSave::IsBelt(L.Kind)&&(L.Load[I].At>L.Load[I-1].At+.01f)) {std::printf("WRONG jumble %d: things on a belt have changed places\n",Seed);GWrong++;return 0;}
	}
	for (const auto& F:S->Flow) {auto& One=Told.FindOrAdd(F.Key,FIntPoint(0,0));One.X+=F.Value.X;One.Y+=F.Value.Y;}
	Sum(Has);
	int32 Made=0;
	for (const auto& T:Told) {Had.FindOrAdd(T.Key,0)+=T.Value.X-T.Value.Y;Made+=T.Value.X;}
	for (const auto& T:Has) if (Had.FindOrAdd(T.Key,0)!=T.Value) {std::printf("WRONG jumble %d: %s should be %d and is %d\n",Seed,*T.Key.ToString(),Had.FindOrAdd(T.Key,0),T.Value);GWrong++;}
	for (const auto& T:Had) if (!Has.Contains(T.Key)&&T.Value!=0) {std::printf("WRONG jumble %d: %d of %s are gone\n",Seed,T.Value,*T.Key.ToString());GWrong++;}
	return Made;
}
int main(int N,char** V)
{
	std::ifstream File(N>1?V[1]:"catalog.txt");
	auto* Book=NewObject<UGenesisCatalog>();
	for (std::string Line;std::getline(File,Line);)
	{
		std::vector<std::string> C(1);
		for (char One:Line) if (One=='\t') C.emplace_back();else C.back()+=One;
		if (C.size()!=15) {std::printf("WRONG a line of the catalogue: %s\n",Line.c_str());return 1;}
		FGenesisDef D;
		D.Item=FName(C[0].c_str());D.Title=C[1];D.English=C[2];D.Turkish=C[3];D.Group=FName(C[4].c_str());D.Cost=Stacks(C[5]);D.Requires=FName(C[6].c_str());
		D.Power=std::stof(C[7]);D.Seconds=std::stof(C[8]);D.Era=std::stoi(C[9]);D.Machine=FName(C[10].c_str());D.Feed=Stacks(C[11]);D.Time=std::stof(C[12]);D.Gives=FName(C[13].c_str());D.Page=std::stoi(C[14]);
		Book->Entries.Add(D);
	}
	std::printf("%d things in the catalogue\n",Book->Entries.Num());
	auto* S=NewObject<UGenesisSave>();
	S->Catalog=Book;
	if (!S->Validate()) {std::printf("WRONG the catalogue lacks something\n");return 1;}
	S->Test();
	const int32 Many=N>2?std::stoi(V[2]):60;
	int32 Made=0;
	for (int32 I=1;I<=Many;I++) Made+=Jumble(Book,I);
	std::printf("%d factories put together at random, three minutes each: %d things made in them\n",Many,Made);
	std::printf(GWrong?"%d WRONG\n":"the rules hold\n",GWrong);
	return GWrong>0;
}

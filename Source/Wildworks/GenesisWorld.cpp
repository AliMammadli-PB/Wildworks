#include "GenesisWorld.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
AGenesisGrove::AGenesisGrove()
{
	Plants=CreateDefaultSubobject<UHierarchicalInstancedStaticMeshComponent>("Plants");
	RootComponent=Plants;
	Plants->SetMobility(EComponentMobility::Static);
	Plants->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Plants->SetGenerateOverlapEvents(false);
	Plants->SetCastShadow(false);
}

const FGenesisDef* UGenesisSave::Def(FName K) const
{
	const int32* I=Lookup.Find(K);
	return I ? &Catalog->Entries[*I] : nullptr;
}

bool UGenesisSave::Validate()
{
	if (!Catalog || Version!=1 || Location.ContainsNaN() || Camp.ContainsNaN() || View.ContainsNaN()) return false;
	Lookup.Reset();
	for (int32 I=0;I<Catalog->Entries.Num();++I) Lookup.Add(Catalog->Entries[I].Item,I);
	TSet<int32> IDs;
	for (auto& U:Units)
	{
		if (!Def(U.Kind) || U.Pos.ContainsNaN() || IDs.Contains(U.Id) || U.Id<=0 || U.Id>=NextId) return false;
		IDs.Add(U.Id);
	}
	for (auto& L:Links)
		if (!IDs.Contains(L.From) || !IDs.Contains(L.To) || !Def(L.Kind) || L.From==L.To) return false;
	// Saves from before things grew back: their clock starts now.
	while (CutAt.Num()<Cut.Num()) CutAt.Add(Time);
	CutAt.SetNum(Cut.Num());
	return Def("Bio") && Def("Miner") && Def("Belt");
}

// Rebuild indices only on topology changes. Save files contain stable IDs, never array offsets.
void UGenesisSave::Connect()
{
	Index.Reset(); Routes.Reset(); Machines.Reset(); Grids.Reset();
	Routes.SetNum(Units.Num());
	TArray<int32> Roots;
	for (int32 I=0;I<Units.Num();I++)
	{
		Index.Add(Units[I].Id,I);
		Roots.Add(I);
		Units[I].Live=false;
		if (Def(Units[I].Kind)->Power || Units[I].Kind=="Pole") Machines.Add(I);
	}
	auto Root=[&](int32 I){while(Roots[I]!=I){ Roots[I]=Roots[Roots[I]]; I=Roots[I]; } return I;};
	for (int32 I=0;I<Links.Num();I++)
	{
		auto& L=Links[I];
		L.A=Index.FindChecked(L.From); L.B=Index.FindChecked(L.To);
		if (L.Kind=="Wire") Roots[Root(L.A)]=Root(L.B);
		else Routes[L.A].Add(I);
	}
	Grids.SetNum(Units.Num());
	for (int32 I=0;I<Units.Num();I++)
	{
		auto& U=Units[I];
		U.Circuit=Root(I);
		U.Route=U.Route%FMath::Max(1,Routes[I].Num());
	}
}

static FName GXFeed(FName K)
{
	if (K=="Smelter") return "IronOre";
	if (K=="Press") return "Ingot";
	if (K=="Refinery") return "Oil";
	return NAME_None;
}
bool UGenesisSave::Accepts(const FGXUnit& U,FName K) const
{
	if (K.IsNone()) return false;
	if (U.Kind=="Bio") return K=="Leaf"||K=="Wood"||K=="Biomass";
	if (U.Kind=="CoalGen") return K=="Coal"||K=="Water";
	if (U.Kind=="FuelGen") return K=="Fuel";
	if (U.Kind=="Campfire") return K=="Branch"||K=="Wood";
	return U.Kind=="Chest"||U.Kind=="Splitter"||U.Kind=="Merger"||GXFeed(U.Kind)==K;
}

static int32 Amount(const TArray<FWWStack>& Stacks)
{
	int32 N=0;
	for (const auto& S:Stacks) N+=S.Count;
	return N;
}
static float Charge(FGXUnit& U,bool Consume)
{
	auto Has=[&](FName K){return WWStacks::Count(U.Input,K)>0;};
	auto Use=[&](FName K,float Energy){if (Consume) WWStacks::Add(U.Input,K,-1);return Energy;};
	if (U.Kind=="Bio")
	{
		if (Has("Biomass")) return Use("Biomass",1500);
		if (Has("Wood")) return Use("Wood",720);
		if (Has("Leaf")) return Use("Leaf",300);
	}
	if (U.Kind=="CoalGen" && Has("Water") && Has("Coal"))
	{
		Use("Water",0); return Use("Coal",2250);
	}
	if (U.Kind=="FuelGen" && Has("Fuel")) return Use("Fuel",4350);
	return 0;
}
void UGenesisSave::Simulate(float Step)
{
	using namespace WWStacks;
	for (auto& Grid:Grids) Grid={};
	for (int32 I:Machines)
	{
		auto& U=Units[I];
		auto& G=Grids[U.Circuit];
		const float KW=Def(U.Kind)->Power;
		G.Tripped|=U.Tripped;
		if (KW<0) G.Demand-=KW*(U.Upgrade?1.5f:1.f);
		if (KW>0 && (U.Fuel>=KW*Step || Charge(U,false)>0)) G.Supply+=KW;
	}
	for (auto& L:Links)
		if (L.Kind!="Wire") Grids[Units[L.A].Circuit].Demand+=1;
	for (int32 I:Machines)
	{
		auto& U=Units[I];
		const auto& G=Grids[U.Circuit];
		const auto& D=*Def(U.Kind);
		U.Tripped=G.Tripped || (G.Supply>0 && G.Demand>G.Supply);
		U.Live=!U.Tripped && G.Supply>0;
		U.Demand=G.Demand; U.Supply=G.Supply;
		if (!U.Live) continue;
		if (D.Power>0)
		{
			if (U.Fuel<D.Power*Step && !Charge(U,false)) { U.Live=false; continue; }
			const float Draw=Step*D.Power*G.Demand/G.Supply;
			if (U.Fuel<Draw) U.Fuel+=Charge(U,true);
			U.Fuel-=Draw;
			continue;
		}
		if (!D.Seconds || Amount(U.Output)>=16) continue;
		const bool Relay=U.Kind=="Splitter"||U.Kind=="Merger";
		if (Relay && U.Input.IsEmpty()) continue;
		const FName Need=Relay?U.Input[0].Item:GXFeed(U.Kind);
		if (!Need.IsNone() && !Count(U.Input,Need)) continue;
		U.Progress+=Step*(U.Upgrade?1.5f:1.f);
		if (U.Progress+0.00001f<D.Seconds) continue;
		U.Progress=FMath::Max(0.f,U.Progress-D.Seconds);
		if (!Need.IsNone()) Add(U.Input,Need,-1);
		FName Result=Need;
		if (U.Kind=="Miner") Result=U.Mined();
		if (U.Kind=="Smelter") Result="Ingot";
		if (U.Kind=="Press") Result="Plate";
		if (U.Kind=="Pump") Result="Water";
		if (U.Kind=="OilRig") Result="Oil";
		if (U.Kind=="Refinery") Result="Fuel";
		Add(U.Output,Result,1);
		if (U.Kind=="Press") Milestones.AddUnique("Automatic");
	}
	for (auto& U:Units)
	{
		if (U.Kind!="Campfire") continue;
		if (U.Fuel<=0)
			for (FName K:{FName("Branch"),FName("Wood")})
				if (Add(U.Input,K,-1)) { U.Fuel+=BurnSeconds(K); break; }
		U.Fuel=FMath::Max(0.f,U.Fuel-Step);
		U.Live=U.Fuel>0;
	}
	// Cargo is owned by exactly one buffer or one link. Backpressure holds it at the far port.
	for (auto& L:Links)
	{
		if (L.Kind=="Wire" || L.Cargo.IsNone() || !Units[L.A].Live) continue;
		L.Travel=FMath::Min(1.f,L.Travel+Step*220.f/FMath::Max(L.Length,1.f));
		auto& B=Units[L.B];
		if (L.Travel>=1 && Amount(B.Input)<(B.Kind=="Chest"?200:32) && Accepts(B,L.Cargo))
		{
			Add(B.Input,L.Cargo,1);
			if (B.Kind=="Chest" && L.Cargo=="Plate") Milestones.AddUnique("Delivered");
			L.Travel=0; L.Cargo=NAME_None;
		}
	}
	for (int32 I:Machines)
	{
		auto& A=Units[I];
		if (!A.Live || A.Output.IsEmpty()) continue;
		const auto& Ports=Routes[I];
		for (int32 J=0;J<Ports.Num();J++)
		{
			const int32 Next=(A.Route+J)%Ports.Num();
			auto& L=Links[Ports[Next]];
			const FName K=A.Output[0].Item;
			const bool Liquid=K=="Water"||K=="Oil"||K=="Fuel";
			if ((L.Kind=="Pipe")!=Liquid || !L.Cargo.IsNone() || !Accepts(Units[L.B],K)) continue;
			if (Amount(Units[L.B].Input)>=(Units[L.B].Kind=="Chest"?200:32)) continue;
			L.Cargo=K;
			Add(A.Output,K,-1);
			A.Route=(Next+1)%Ports.Num();
			break;
		}
	}
}

#include "Kismet/GameplayStatics.h"
void UGenesisSave::Test()
{
	int Fail=0;
	auto Expect=[&](bool Check,const TCHAR* Why){if(!Check){++Fail;UE_LOG(LogTemp,Error,TEXT("GENESIS TEST %s"),Why);}};
	auto* Sim=NewObject<UGenesisSave>();
	Sim->Catalog=Catalog;
	auto AddChain=[&](){
		const int Base=Sim->NextId;
		for(const char* K:{"Bio","Miner","Smelter","Press","Chest"})
		{
			auto& U=Sim->Units.AddDefaulted_GetRef();
			U.Kind=FName(K); U.Id=Sim->NextId++;
		}
		for(int I=1;I<=3;I++)
		{
			auto& Wire=Sim->Links.AddDefaulted_GetRef();
			Wire.From=Base; Wire.To=Base+I; Wire.Kind="Wire";
			auto& Belt=Sim->Links.AddDefaulted_GetRef();
			Belt.From=Base+I;Belt.To=Base+I+1;Belt.Kind="Belt";Belt.Length=300;
		}
	};
	AddChain();
	Expect(Sim->Validate(),TEXT("catalog"));
	Sim->Connect();
	auto& Gen=Sim->Units[0];
	auto& Chest=Sim->Units[4];
	for(int I=0;I<70;I++) Sim->Simulate(.1);
	Expect(!Sim->Units[1].Live&&Sim->Units[1].Progress==0,TEXT("no power"));
	Gen.Input.Add({"Leaf",10});
	for(int I=0;I<24;I++)Sim->Simulate(.1);
	Expect(Sim->Links[1].Cargo=="IronOre",TEXT("in flight"));
	Gen.Fuel=0;Gen.Input.Reset();
	float At=Sim->Links[1].Travel;
	Sim->Simulate(.1);
	Expect(Sim->Links[1].Travel==At,TEXT("blackout"));
	TArray<uint8> Bytes;
	UGameplayStatics::SaveGameToMemory(Sim,Bytes);
	auto* Read=Cast<UGenesisSave>(UGameplayStatics::LoadGameFromMemory(Bytes));
	Expect(Read && Read->Links.Num()==6 && Read->Links[1].Travel==At && Read->Links[1].Cargo=="IronOre",TEXT("round trip"));
	Gen.Input.Add({"Wood",40});
	Chest.Input.Add({"Stone",200});
	for(int I=0;I<430;I++)Sim->Simulate(.1);
	Expect(WWStacks::Count(Sim->Units[3].Output,"Plate")>0&&Amount(Chest.Input)==200,TEXT("backpressure"));
	FGXUnit Fire; Fire.Kind="Campfire"; Fire.Id=Sim->NextId++; Fire.Input.Add({"Branch",1});
	Sim->Units.Add(Fire); Sim->Connect();
	Sim->Simulate(.1);
	Expect(Sim->Units.Last().Live&&Sim->Units.Last().Input.IsEmpty(),TEXT("fire lit"));
	for(int I=0;I<int(BurnSeconds("Branch")*10)+5;I++)Sim->Simulate(.1);
	Expect(!Sim->Units.Last().Live,TEXT("fire out"));
	Sim->Units.Pop(); Sim->Connect();
	int Before=Amount(Sim->Units[3].Output);
	Chest.Input.Reset();
	for(int I=0;I<25;I++)Sim->Simulate(.1);
	Expect(Amount(Chest.Input)>0&&Amount(Sim->Units[3].Output)<=Before,TEXT("unblock"));
	for (auto& U:Sim->Units) U.Upgrade=true;
	Sim->Simulate(.1);
	Expect(Gen.Tripped && !Gen.Live,TEXT("overload"));
	for(int Count:{100,1000})
	{
		while(Sim->Units.Num()<Count)AddChain();
		Sim->Connect();
		for(auto& U:Sim->Units)if(U.Kind=="Bio")U.Fuel=6000;
		double Start=FPlatformTime::Seconds();
		for(int I=0;I<300;I++)Sim->Simulate(.1f);
		UE_LOG(LogTemp,Display,TEXT("GENESIS %d units %.3f ms per step"),Count,(FPlatformTime::Seconds()-Start)*1000/300);
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS TEST %s"),Fail?TEXT("FAIL"):TEXT("PASS"));
}

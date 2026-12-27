#include "GenesisWorld.h"
#include "WWDiary.h"
#include "GenesisFuel.h"
#include "Algo/Reverse.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Kismet/GameplayStatics.h"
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
	if (!Catalog || Version<1 || Version>Newest || Location.ContainsNaN() || Camp.ContainsNaN() || View.ContainsNaN()) return false;
	Lookup.Reset();
	Makes.Reset();
	for (int32 I=0;I<Catalog->Entries.Num();++I)
	{
		const auto& D=Catalog->Entries[I];
		Lookup.Add(D.Item,I);
		if (!D.Machine.IsNone()) Makes.FindOrAdd(D.Machine).Add(I);
	}
	Lost=0;LeftOut.Reset();
	auto Keep=[&](FName K,int32 Count){if (Count>0&&Def(K)&&!Liquid(K)) WWStacks::Add(Bag,K,Count);};
	TSet<int32> IDs;
	for (int32 I=0;I<Units.Num();) // one thing that makes no sense is no reason to lose a game either
	{
		const auto& U=Units[I];
		if (bool bTwice=false;Def(U.Kind)&&!U.Pos.ContainsNaN()&&U.Id>0&&(IDs.Add(U.Id,&bTwice),!bTwice)) {I++;continue;}
		Lost++;LeftOut.Add(FString::Printf(TEXT("%s number %d at %s"),*U.Kind.ToString(),U.Id,*U.Pos.ToCompactString()));
		for (const auto* In:{&U.Input,&U.Output}) for (const auto& T:*In) Keep(T.Item,T.Count);
		Units.RemoveAt(I);
	}
	IDs.Reset();
	for (auto& U:Units)
	{
		IDs.Add(U.Id);
		NextId=FMath::Max(NextId,U.Id+1); // what a friend has built is numbered far ahead (WorldFor)
		if (U.Upgrade) {U.Mark=FMath::Max(U.Mark,2);U.Upgrade=false;}
		U.Mark=FMath::Clamp(U.Mark,1,3);
	}
	for (const auto& P:Sites) if (P.U.Id<MAX_int32/2) NextId=FMath::Max(NextId,P.U.Id+1); // a friend's plan is numbered far ahead too
	for (int32 I=Sites.Num()-1;I>=0;I--) // a plan that makes no sense is no reason to lose a game
	{
		const auto& P=Sites[I].U;
		if (!Def(P.Kind)||P.Pos.ContainsNaN()||P.Id<=0||P.Id>=NextId||IDs.Contains(P.Id))
		{
			LeftOut.Add(FString::Printf(TEXT("plan of %s number %d"),*P.Kind.ToString(),P.Id)); // not in Lost: all of it comes back
			for (const auto& T:Sites[I].Given) if (T.Count>0) WWStacks::Add(Bag,T.Item,T.Count); // what was put into it is not lost with it
			Sites.RemoveAt(I);
		}
		else IDs.Add(P.Id);
	}
	for (const auto& P:Sites) IDs.Remove(P.U.Id); // no belt may end at one
	for (const auto& D:Drops) NextId=FMath::Max(NextId,D.Id+1);
	Links.RemoveAll([&](const FGXLink& L)
	{
		if (IDs.Contains(L.From)&&IDs.Contains(L.To)&&Def(L.Kind)&&L.From!=L.To) return false;
		Lost++;LeftOut.Add(FString::Printf(TEXT("%s from %d to %d"),*L.Kind.ToString(),L.From,L.To));
		for (const auto& G:L.Load) Keep(G.Item,1);
		return true;
	});
	// Saves from before things grew back: their clock starts now.
	while (CutAt.Num()<Cut.Num()) CutAt.Add(Time);
	CutAt.SetNum(Cut.Num());
	while (LiftedAt.Num()<Lifted.Num()) LiftedAt.Add(Time);
	LiftedAt.SetNum(Lifted.Num());
	Collected.RemoveAll([](int32 Id){return IsLoose(Id);}); // up to 0.9.3 these were kept for good, under other numbers
	Migrate();
	Mend();
	return Def("Bio") && Def("Miner") && Def("Belt");
}

int32 UGenesisSave::Lacks(const FGXSite& P,FName K) const
{
	const auto* D=Def(P.U.Kind);
	return D?FMath::Max(0,WWStacks::Count(D->Cost,K)-WWStacks::Count(P.Given,K)):0;
}
bool UGenesisSave::Filled(const FGXSite& P) const
{
	const auto* D=Def(P.U.Kind);
	return D&&!D->Cost.ContainsByPredicate([&](const FWWStack& T){return Lacks(P,T.Item)>0;});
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
		if (Def(Units[I].Kind)->Power || Grid(Units[I].Kind) || Store(Units[I].Kind) || Valve(Units[I].Kind)) Machines.Add(I);
	}
	auto Root=[&](int32 I){while(Roots[I]!=I){ Roots[I]=Roots[Roots[I]]; I=Roots[I]; } return I;};
	for (int32 I=0;I<Links.Num();I++)
	{
		auto& L=Links[I];
		L.A=Index.FindChecked(L.From); L.B=Index.FindChecked(L.To);
		if (!L.Cargo.IsNone()) {L.Load.Add({L.Cargo,L.Travel*L.Length});L.Cargo=NAME_None;}
		if (L.Kind=="Pipe" && !L.Load.IsEmpty()) {L.Fluid=L.Load[0].Item;L.Fill=L.Load.Num();L.Load.Reset();} // saves from when a pipe was a belt
		const auto Off=[&](int32 U){return Units[U].Kind=="Switch"&&Units[U].Open;}; // an open switch breaks the line
		L.Rise=Units[L.B].Pos.Z-Units[L.A].Pos.Z;
		if (L.Kind=="Wire") {if (!Off(L.A)&&!Off(L.B)) Roots[Root(L.A)]=Root(L.B);}
		else if (!Flies(L.Kind)) Routes[L.A].Add(I);
	}
	Grids.SetNum(Units.Num());
	for (int32 I=0;I<Units.Num();I++)
	{
		auto& U=Units[I];
		U.Circuit=Root(I);
		U.Route=FMath::Max(0,U.Route)%FMath::Max(1,Routes[I].Num());
		if (U.Kind=="Trap")
		{
			U.Calm=1;
			for (const auto& W:Units) if (Def(W.Kind)->Power!=0&&FVector::DistSquared2D(W.Pos,U.Pos)<3000*3000) {U.Calm=.2f;break;}
		}
		if (U.Kind=="FishTrap") // the same fish cannot swim into two of them
		{
			int32 Others=0;
			for (const auto& W:Units) Others+=W.Kind=="FishTrap"&&W.Id!=U.Id&&FVector::DistSquared2D(W.Pos,U.Pos)<1400*1400;
			U.Calm=1.f/(1+Others);
		}
		if (U.Kind=="Solar") // the sun does not come through a roof
		{
			U.Calm=1;
			for (const auto& W:Units)
			{
				const FVector Off=W.Pos-U.Pos,In=FRotator(0,-W.Yaw,0).RotateVector(Off);
				if (W.Kind=="PlayerHouse"?Off.Z>-250&&FMath::Abs(In.X)<(W.Big?400:235)&&FMath::Abs(In.Y)<(W.Big?530:315)
					:(W.Kind=="Roof"||W.Kind=="Floor"||W.Kind=="RoofSlope"||W.Kind=="RoofPeak"||W.Kind=="Platform")&&Off.Z>150&&Off.Z<900&&Off.SizeSquared2D()<180*180) {U.Calm=0;break;}
			}
		}
		if (U.Kind!="Windmill") continue;
		// Turbines closer than 12 m stand in each other's wind.
		int32 Near=0;
		for (const auto& W:Units) Near+=W.Kind=="Windmill"&&W.Id!=U.Id&&FVector::DistSquared2D(W.Pos,U.Pos)<1200*1200;
		U.Calm=FMath::Max(.5f,1-.15f*Near);
	}
}
float UGenesisSave::Speed(const FGXLink& L)
{
	if (L.Kind=="Belt2") return 440;
	if (L.Kind=="Belt3") return 880;
	return 220;
}
// A machine pushes its liquid 20 m up, a tank only as high as it is full, a booster 40 m; all in cm over the sea.
double UGenesisSave::Head(const FGXUnit& U,bool Lift) const
{
	if (U.Kind=="Tank") return U.Pos.Z+100+500.*WWStacks::Count(U.Input,U.Input.IsEmpty()?FName():U.Input[0].Item)/TankRoom;
	return U.Pos.Z+(!Lift?0:U.Kind=="Booster"?4000:2000);
}
// The fuller a pipe, the faster it gives and the slower it takes, so in the end as much leaves it as comes in. How hard the
// liquid is pushed hangs on how much higher it stands at one end than at the other. Between two tanks it runs either way.
void UGenesisSave::Pour(FGXLink& L,float Step)
{
	using namespace WWStacks;
	auto *A=&Units[L.A],*B=&Units[L.B];
	if (A->Kind=="Tank" && B->Kind=="Tank" && Head(*B,true)>Head(*A,true)) Swap(A,B);
	const double Push=Head(*A,true)-Head(*B,false);
	L.Weak=Push<=0;
	const float Room=Volume(L),Most=PipeMost*FMath::Clamp(Push/1000,0.,1.)/(1+L.Length/6000);
	int32 Gone=0;
	if (L.Fill>=1)
	{
		L.Drip=FMath::Min(L.Drip+Most*Step*FMath::Min(1.f,L.Fill/Room),3.f);
		while (L.Drip>=1 && L.Fill>=1 && Accepts(*B,L.Fluid) && !Full(*B,L.Fluid)) {Add(B->Input,L.Fluid,1);L.Fill-=1;L.Drip-=1;Gone++;}
	}
	else L.Fluid=NAME_None;
	L.Rate=FMath::Lerp(L.Rate,60*Gone/Step,FMath::Min(1.f,Step*.15f));
	if (!A->Live || L.Weak) return;
	auto& From=Store(A->Kind)||A->Kind=="Tank"?A->Input:A->Output;
	const auto* Take=From.FindByPredicate([&](const FWWStack& T){return Liquid(T.Item)&&(L.Fluid.IsNone()||L.Fluid==T.Item)&&Accepts(*B,T.Item);});
	if (!Take) {L.Draw=0;return;}
	const FName K=Take->Item;
	L.Draw=FMath::Min(L.Draw+Most*Step*(1-FMath::Min(1.f,L.Fill/Room)),3.f);
	while (L.Draw>=1 && L.Fill+1<=Room && Add(From,K,-1)) {L.Fluid=K;L.Fill+=1;L.Draw-=1;}
}
TArray<FWWStack> UGenesisSave::MarkCost(int32 Mark,bool Light)
{
	if (Mark==3&&Light) return {{"Motor",1},{"Circuit",1},{"Titanium",4}};
	if (Mark==2) return {{"Gear",2},{"Plate",2}};
	if (Mark==3) return {{"Motor",2},{"Circuit",2}};
	return {};
}

void UGenesisSave::Migrate()
{
	Era=FMath::Clamp(Era,0,LastEra);
	EraAt.SetNumZeroed(LastEra+2);
	OrderDone.SetNumZeroed(3);OrderFrom.SetNumZeroed(3);
	if (!Heard&&Era>0) Heard=Era+1; // a save from before the messages: they can be played again, but do not all speak at once
	if (!Path&&Milestones.Contains("Genesis")) Path=1;
	if (Era>0||!Made.IsEmpty()||Milestones.IsEmpty()) return;
	const auto Has=[&](const char* K){return Milestones.Contains(FName(K));};
	for (FName K:Milestones) Did(K,50);
	for (FName K:{FName("Wood"),FName("Rope"),FName("Campfire"),FName("Bed"),FName("Copper"),FName("Windmill")}) Did(K,50);
	if (Has("Automatic")) for (FName K:{FName("IronOre"),FName("Ingot"),FName("Plate"),FName("CopperOre"),FName("Coal")}) WWStacks::Add(Auto,K,100);
	Era=Has("FuelGen")?7:Has("CoalGen")?5:Has("Automatic")?4:Has("Ingot")?3:Has("Roof")||Has("Kiln")?2:Has("Axe")?1:0;
	if (!Heard&&Era>0) Heard=Era+1; // as above, for those whose era has only just been found out
}
const FGenesisDef* UGenesisSave::Recipe(const FGXUnit& U) const
{
	const auto* List=Makes.Find(U.Kind);
	if (!List) return nullptr;
	for (int32 I:*List) if (Catalog->Entries[I].Item==U.Recipe) return &Catalog->Entries[I];
	for (int32 I:*List) if (!Kept(Catalog->Entries[I].Item)) return &Catalog->Entries[I];
	return &Catalog->Entries[(*List)[0]];
}
FName UGenesisSave::Product(const FGXUnit& U) const
{
	if (U.Kind=="Miner") return U.Mined();
	const auto* R=Recipe(U);
	return !R?NAME_None:R->Gives.IsNone()?R->Item:R->Gives;
}
const FGenesisDef* UGenesisSave::Learns(const FGXUnit& U,FName K) const
{
	const auto* List=Makes.Find(U.Kind);
	if (!List||!U.Recipe.IsNone()||!U.Input.IsEmpty()||!U.Output.IsEmpty()) return nullptr;
	for (int32 I:*List)
	{
		const auto& D=Catalog->Entries[I];
		if (Knows(D) && WWStacks::Count(D.Feed,K)) return &D;
	}
	return nullptr;
}
bool UGenesisSave::Adopt(FGXUnit& U,FName K)
{
	const auto* D=Learns(U,K);
	if (D) U.Recipe=D->Item;
	return D!=nullptr;
}
void FGXLay::Flip()
{
	Algo::Reverse(Via);Algo::Reverse(Turn);Algo::Reverse(Forms);
	for (float& W:Turn) W=FRotator::NormalizeAxis(W+180);
}
void FGXLay::Follow(const FVector& Post,float Way,const FGXLay& Next)
{
	// One of the old kind gets the numbers it did without.
	auto Full1=[](FGXLay V)
	{
		while (V.Forms.Num()<=V.Via.Num()) V.Forms.Add(0);
		for (int32 I=V.Turn.Num();I<V.Via.Num();I++) V.Turn.Add(float((V.Via[FMath::Min(I+1,V.Via.Num()-1)]-V.Via[FMath::Max(I-1,0)]).Rotation().Yaw));
		return V;
	};
	*this=Full1(*this);
	const FGXLay V=Full1(Next);
	Via.Add(Post);Turn.Add(Way);
	Via.Append(V.Via);Turn.Append(V.Turn);Forms.Append(V.Forms);
}
FGXLay FGXLay::Part(int32 From,int32 To) const
{
	FGXLay V;
	for (int32 I=From;I<To;I++) {V.Via.Add(Via[I]);if (Turn.IsValidIndex(I)) V.Turn.Add(Turn[I]);}
	for (int32 I=From;I<=To;I++) if (Forms.IsValidIndex(I)) V.Forms.Add(Forms[I]);
	return V;
}
const FGXUnit* UGenesisSave::Past(const FGXUnit& U) const
{
	if (!Loose(U.Kind)) return &U;
	const auto* L=Links.FindByPredicate([&](const FGXLink& X){return X.From==U.Id||X.To==U.Id;});
	return L?Units.FindByPredicate([&](const FGXUnit& X){return X.Id==(L->From==U.Id?L->To:L->From);}):nullptr;
}
bool UGenesisSave::Gives(const FGXUnit& U,bool Pipe) const
{
	if (Loose(U.Kind)) return !Pipe&&Links.ContainsByPredicate([&](const FGXLink& L){return L.To==U.Id;});
	if (Valve(U.Kind)) return Pipe;
	if (Relay(U.Kind)) return !Pipe;
	if (Store(U.Kind)) return !Pipe||U.Input.ContainsByPredicate([](const FWWStack& T){return Liquid(T.Item);});
	const FName K=Product(U);
	return !K.IsNone()&&Def(U.Kind)->Power!=0&&Liquid(K)==Pipe;
}
bool UGenesisSave::Takes(const FGXUnit& U,bool Pipe) const
{
	if (Loose(U.Kind)) return !Pipe&&Links.ContainsByPredicate([&](const FGXLink& L){return L.From==U.Id;});
	if (Valve(U.Kind)) return Pipe;
	if (Relay(U.Kind)) return !Pipe;
	if (Store(U.Kind)||U.Kind=="CoalGen") return true;
	if (U.Kind=="Bio") return !Pipe;
	if (U.Kind=="Burner") return false; // logs go in by hand only
	if (!Pipe&&Smoky(U.Kind)) if (const auto* Net=Def("Filter");Net&&Knows(*Net)) return true;
	if (U.Kind=="FuelGen"||U.Kind=="Fusion") return Pipe;
	if (Def(U.Kind)->Power==0) return false;
	const auto Eats=[&](const FGenesisDef& D){return D.Feed.ContainsByPredicate([&](const FWWStack& T){return Liquid(T.Item)==Pipe;});};
	if (const auto* R=Recipe(U);R&&Eats(*R)) return true;
	const auto* List=Makes.Find(U.Kind);
	return List&&U.Recipe.IsNone()&&U.Input.IsEmpty()&&U.Output.IsEmpty()&&List->ContainsByPredicate([&](int32 I){return Knows(Catalog->Entries[I])&&Eats(Catalog->Entries[I]);});
}
bool UGenesisSave::Sends(const FGXUnit& A,const FGXUnit& B,bool Pipe) const
{
	if (A.Id==B.Id||!Gives(A,Pipe)||!Takes(B,Pipe)) return false;
	if (Loose(A.Kind)||Loose(B.Kind)) // what matters is what the whole line would join
	{
		const auto *First=Past(A),*Last=Past(B);
		if (!First||!Last||First->Id==Last->Id||First->Id==B.Id) return false;
		if (Loose(First->Kind)||Loose(Last->Kind)||Valve(First->Kind)||Relay(First->Kind)||Store(First->Kind)) return true;
		const FName K=Product(*First);
		return Accepts(*Last,K)||Learns(*Last,K);
	}
	if (Valve(A.Kind)||Relay(A.Kind)||Store(A.Kind)) return true; // whatever is in it
	const FName K=Product(A);
	return Accepts(B,K)||Learns(B,K);
}
bool UGenesisSave::Moves(const FGXLink& L)
{
	if (L.Load.IsEmpty()) return true;
	float End=FMath::Max(L.Length,1.f);
	for (const auto& Item:L.Load) {if (Item.At<End-1) return true;End=Item.At-BeltGap;}
	return false;
}
void UGenesisSave::Mend()
{
	for (auto& L:Links)
	{
		if (!Laid(L.Kind)) continue;
		const auto *A=Units.FindByPredicate([&](const FGXUnit& U){return U.Id==L.From;}),*B=Units.FindByPredicate([&](const FGXUnit& U){return U.Id==L.To;});
		const bool Pipe=L.Kind=="Pipe";
		if (!A||!B||!Store(A->Kind)||!L.Load.IsEmpty()||Takes(*B,Pipe)||!Sends(*B,*A,Pipe)) continue;
		int32 Out=0,In=0;
		const int32 Most=A->Kind=="Container"?1:3;
		while (Out<2&&Links.ContainsByPredicate([&](const FGXLink& M){return &M!=&L&&Laid(M.Kind)&&M.From==B->Id&&M.Out==Out;})) Out++;
		if (Out>0) continue; // the one door of the machine is in use already
		while (In<Most&&Links.ContainsByPredicate([&](const FGXLink& M){return &M!=&L&&Laid(M.Kind)&&M.To==A->Id&&M.In==In;})) In++;
		if (In>=Most) continue;
		Swap(L.From,L.To);L.Out=Out;L.In=In;
		FGXLay Way=L.Lay();
		Way.Flip();L.Lie(Way);
	}
}
bool UGenesisSave::Accepts(const FGXUnit& U,FName K) const
{
	if (K.IsNone()) return false;
	if (U.Kind=="Bio") return WWFuel::Bio(K)>0;
	if (U.Kind=="Burner") return WWFuel::Burns(K);
	if (K=="Filter"&&Smoky(U.Kind)) return true;
	if (U.Kind=="CoalGen") return K=="Coal"||K=="Water";
	if (U.Kind=="FuelGen") return K=="Fuel";
	if (U.Kind=="Fusion") return K=="Water";
	if (Valve(U.Kind)) return Liquid(K)&&(U.Input.IsEmpty()||U.Input[0].Item==K)&&(U.Output.IsEmpty()||U.Output[0].Item==K); // two liquids never mix
	if (U.Kind=="SaltRack") return K=="Meat"||K=="Fish"||K=="Salt";
	if (U.Kind=="Campfire") return WWFuel::Burns(K)||K=="Meat"||K=="Fish";
	if (Store(U.Kind)||Relay(U.Kind)) return true;
	const auto* R=Recipe(U);
	return R&&WWStacks::Count(R->Feed,K)>0;
}

static int32 Amount(const TArray<FWWStack>& Stacks)
{
	int32 N=0;
	for (const auto& S:Stacks) N+=S.Count;
	return N;
}
bool UGenesisSave::Full(const FGXUnit& U,FName K) const
{
	if (Store(U.Kind)) return Amount(U.Input)>=Capacity(U.Kind);
	if (U.Kind=="Tank") return Amount(U.Input)>=TankRoom;
	if (K=="Filter"&&Smoky(U.Kind)) return WWStacks::Count(U.Input,K)>=8;
	if (U.Kind=="CoalGen") return WWStacks::Count(U.Input,K)>=16; // or the coal, there first, leaves no room for the water
	if (U.Kind=="Burner") return WWFuel::Lies(U.Input)>=BurnerRoom*BurnSeconds("Wood")-1; // a sack of leaves is soon burnt
	if (U.Kind=="Sorter") return WWStacks::Count(U.Input,K)>=4; // a thing with nowhere to go must not stop the others
	if (U.Kind=="Campfire"&&(K=="Meat"||K=="Fish")&&WWStacks::Count(U.Input,"Meat")+WWStacks::Count(U.Input,"Fish")>=CookMost) return true; // the rest is for the wood
	// Each part of a recipe has its own room, so that one part arriving fast cannot shut the others out.
	if (const auto* R=Recipe(U)) return WWStacks::Count(U.Input,K)>=FMath::Max(8,4*WWStacks::Count(R->Feed,K));
	return Amount(U.Input)>=32;
}
static float Charge(FGXUnit& U,TMap<FName,FIntPoint>* Used=nullptr) // Used: burn it, and write it down there
{
	auto Has=[&](FName K){return WWStacks::Count(U.Input,K)>0;};
	auto Use=[&](FName K,float Energy){if (Used) {WWStacks::Add(U.Input,K,-1);Used->FindOrAdd(K,FIntPoint(0,0)).Y++;}return Energy;};
	if (U.Kind=="Bio"||U.Kind=="Burner") // with one miner a log lasts 48 seconds in the wood generator, and full it burns for sixteen minutes
		for (FName K:WWFuel::Order()) if (const float Gives=U.Kind=="Bio"?WWFuel::Bio(K):WWFuel::Burner(K);Gives>0&&Has(K)) return Use(K,Gives);
	if (U.Kind=="CoalGen" && Has("Water") && Has("Coal"))
	{
		Use("Water",0); return Use("Coal",750); // six of each a minute at full load: a miner and a pump feed five
	}
	if (U.Kind=="FuelGen" && Has("Fuel")) return Use("Fuel",1450);
	if (U.Kind=="Fusion" && Has("Water")) return Use("Water",1200); // of 600 kW: half a unit a second
	return 0;
}
FVector4 FGXTruck::Spot(float T) const
{
	const int32 I=FMath::Clamp(int32(T),0,FMath::Max(0,Way.Num()-2));
	if (Way.Num()<2) return FVector4(Pos,Yaw);
	const float F=FMath::Clamp(T-I,0.f,1.f);
	return FVector4(FMath::Lerp(FVector(Way[I]),FVector(Way[I+1]),F),Way[I].W+F*FMath::FindDeltaAngleDegrees(float(Way[I].W),float(Way[I+1].W)));
}
// A truck goes round the way it was shown. At a stop it takes on what is there, or gives what it has, and leaves when it is full or empty or when
// nothing has moved for a while.
void UGenesisSave::Haul(FGXTruck& T,float Step)
{
	using namespace WWStacks;
	if (!T.Runs||!T.Knows||T.Halts.Num()<3||T.Way.Num()<4) {T.Go=0;return;}
	const int32 Last=T.Halts.Num()-1;
	T.Next=FMath::Clamp(T.Next,1,Last);
	T.Travel=FMath::Clamp(T.Travel,0.f,float(T.Way.Num()-1));
	if (T.Stands)
	{
		T.Go=0;
		bool Off=true; // the stop may be gone
		if (const int32* At=Index.Find(T.Halts[T.Next].Id))
		{
			auto& U=Units[*At];
			if (!U.Live) return;
			T.Idle+=Step;
			for (T.Beat=FMath::Min(T.Beat+8*Step,8.f);T.Beat>=1;T.Beat-=1)
			{
				const FWWStack* Take=U.Open?(Full(U,NAME_None)||T.Load.IsEmpty()?nullptr:&T.Load.Last()):Amount(T.Load)<TruckRoom?U.Input.FindByPredicate([](const FWWStack& In){return !Liquid(In.Item);}):nullptr;
				if (!Take) break;
				const FName K=Take->Item;
				Add(U.Open?T.Load:U.Input,K,-1);
				Add(U.Open?U.Input:T.Load,K,1);
				T.Idle=0;
			}
			U.Busy=T.Idle<1;
			Off=T.Idle>20||(U.Open?T.Load.IsEmpty():Amount(T.Load)>=TruckRoom);
		}
		if (!Off) return;
		T.Stands=false;T.Idle=0;
		if (T.Next<Last) T.Next++;
		else {T.Next=1;T.Travel=0;}
		return;
	}
	if (T.Blocked) {T.Go=0;return;}
	const float End=FMath::Clamp(T.Halts[T.Next].At,0.f,float(T.Way.Num()-1)); // a stop beyond the end of the way would never be reached
	auto Long=[&](int32 I){return FMath::Max(1.,FVector::Dist(FVector(T.Way[I]),FVector(T.Way[I+1])));};
	double Left=0; // cm to the stop, as far as it matters for the brakes
	for (int32 I=int32(T.Travel);I<End&&I+1<T.Way.Num()&&Left<2500;I++) Left+=Long(I)*(I<T.Travel?1-(T.Travel-I):1.);
	// Slower in a bend, and slowest where it was backed up.
	const int32 Here=FMath::Min(int32(T.Travel),T.Way.Num()-2),Far=FMath::Min(Here+2,T.Way.Num()-1);
	const FVector Along=FVector(T.Way[Here+1])-FVector(T.Way[Here]);
	const bool Back=(Along|FRotator(0,T.Way[Here].W,0).Vector())<0;
	const float Bend=FMath::Abs(FMath::FindDeltaAngleDegrees(float(T.Way[Here].W),float(T.Way[Far].W)));
	const float Cap=FMath::Min(Back?260.f:TruckPace/(1+Bend/28),FMath::Sqrt(2*260*float(Left))+60);
	T.Go=FMath::Min(T.Go+240*Step,FMath::Max(Cap,T.Go-520*Step));
	for (double Way1=T.Go*Step;Way1>0&&T.Travel<End;)
	{
		const int32 I=FMath::Min(int32(T.Travel),T.Way.Num()-2);
		const double Rest=(I+1-T.Travel)*Long(I);
		if (Way1<Rest) {T.Travel+=float(Way1/Long(I));Way1=0;}
		else {T.Travel=I+1;Way1-=Rest;}
	}
	const FVector4 Now=T.Spot(T.Travel);
	T.Pos=FVector(Now);T.Yaw=FRotator::NormalizeAxis(Now.W);
	if (T.Travel>=End-.001f) {T.Travel=End;T.Stands=true;T.Go=T.Beat=T.Idle=0;}
}
// A drone, or a cabin on its rope, goes with a full load as soon as there is one, or with what there is after a short wait, and comes back empty.
// Travel is how far along the way there and back it is, in cm; Load is what it carries.
void UGenesisSave::Fly(FGXLink& L,float Step)
{
	auto& A=Units[L.A];
	auto& B=Units[L.B];
	if (!A.Live || !B.Live) return; // it hangs over the way until both ports have power
	const float Pace=FlySpeed(L.Kind);
	const int32 Room=FlyLoad(L.Kind);
	const float Far=FMath::Max(L.Length,1.f);
	if (L.Travel<=0 && L.Load.Num()<Room)
	{
		L.Wait=L.Load.IsEmpty()?0:L.Wait+Step;
		// It is loaded a thing at a time, the kind there is most of first.
		const FWWStack* Most=nullptr;
		for (const auto& T:A.Input) if (!Liquid(T.Item) && (!Most||T.Count>Most->Count)) Most=&T;
		if (Most) {const FName K=Most->Item;L.Load.Add({K,0.f});WWStacks::Add(A.Input,K,-1);}
		if (L.Load.Num()<Room && (L.Load.IsEmpty() || L.Wait<30)) return;
	}
	L.Wait=0;
	if (L.Travel<Far) {L.Travel=FMath::Min(Far,L.Travel+Pace*Step);return;}
	if (!L.Load.IsEmpty())
	{
		const FName K=L.Load.Last().Item;
		if (!Full(B,K)) {WWStacks::Add(B.Input,K,1);L.Load.Pop();}
		return;
	}
	L.Travel+=Pace*Step;
	if (L.Travel>=2*Far) L.Travel=0;
}

// What a chimney takes from the air in a minute of such work, given Work: seconds at full load. A filter in it holds all of that back.
float UGenesisSave::Fume(FGXUnit& U,float Work)
{
	if (!Smoky(U.Kind)) return 0;
	if (U.Clean<=0 && WWStacks::Add(U.Input,"Filter",-1)) {U.Clean+=FilterSeconds*(Milestones.Contains("FilterKey")?2:1);Flow.FindOrAdd(FName("Filter"),FIntPoint(0,0)).Y++;}
	if (U.Clean>0) {U.Clean-=Work;return 0;}
	return Work*(U.Kind=="CoalGen"?.3f:.2f);
}
// Free, GENESIS stops machines that smoke without a filter while the air is dangerous: one a minute, never more than half of them, no maker of fuel, and no
// generator the grid cannot do without. It gives each back when the air is better, or at once when a filter is put in.
void UGenesisSave::Rein(float Step)
{
	if (Path!=1||!Milestones.Contains("Reins")) return;
	auto Filtered=[](const FGXUnit& U){return U.Clean>0||WWStacks::Count(U.Input,"Filter")>0;};
	int32 Stopped=0,Smoking=0;
	for (int32 I:Machines)
	{
		auto& U=Units[I];
		if (!Smoky(U.Kind)) continue;
		if (U.Held&&(Air>=ReinBack||Filtered(U))) U.Held=false;
		Stopped+=U.Held;Smoking+=!U.Held&&U.Busy&&!Filtered(U);
	}
	if (Air>=ReinBack) {Helpless=false;AirSaid&=~4;}
	if ((ReinFor+=Step)<60||Air>=ReinFrom) return;
	FGXUnit* Next=nullptr;
	int32 Best=0;
	for (int32 I:Machines)
	{
		auto& U=Units[I];
		if (!Smoky(U.Kind)||U.Held||!U.Busy||Filtered(U)) continue;
		const auto& G=Grids[U.Circuit];
		const int32 Worth=U.Kind=="Refinery"?Product(U)=="Fuel"?0:3:G.Firm-Def(U.Kind)->Power<G.Most?0:U.Kind=="CoalGen"?2:1;
		if (Worth>Best) {Best=Worth;Next=&U;}
	}
	Helpless=!Next&&Stopped==0&&Smoking>0;
	ReinFor=50; // it looks again in ten seconds
	if (Next&&2*(Stopped+1)<=Smoking+Stopped) {Next->Held=true;JustHeld=Next->Id;ReinFor=0;}
}
// Whether there is anything for it to do: what it needs lies in it, and what it makes has somewhere to go. Power is not asked about: it is by this that a
// machine asks for power. What only gives light always has.
bool UGenesisSave::Works(const FGXUnit& U) const
{
	const auto& D=*Def(U.Kind);
	if (!D.Seconds) return D.Power<0&&!Store(U.Kind);
	if (U.Kind=="Sorter") return U.Input.ContainsByPredicate([&](const FWWStack& T){return WWStacks::Count(U.Output,T.Item)<4;});
	if (Amount(U.Output)>=(U.Kind=="Booster"?4:16)) return false;
	if (Relay(U.Kind)) return !U.Input.IsEmpty();
	if (const auto* R=Recipe(U)) for (const auto& F:R->Feed) if (WWStacks::Count(U.Input,F.Item)<F.Count) return false;
	return true;
}
void UGenesisSave::Simulate(float Step)
{
	const FWWStep Timed1(TEXT("the factory's reckoning"));
	using namespace WWStacks;
	float Foul=0;
	for (auto& G:Grids) G={};
	for (int32 I:Machines) Units[I].Ready=Works(Units[I]);
	// The ports of a drone or a cable way have something to do while there is a load to send or one is on its way, a truck stop while a truck stands at it.
	for (const auto& L:Links)
		if (Flies(L.Kind) && (L.Travel>0 || !L.Load.IsEmpty() || Units[L.A].Input.ContainsByPredicate([](const FWWStack& T){return !Liquid(T.Item);}))) Units[L.A].Ready=Units[L.B].Ready=true;
	for (const auto& T:Trucks)
		if (T.Runs && T.Stands && T.Halts.IsValidIndex(T.Next)) if (const int32* At=Index.Find(T.Halts[T.Next].Id)) Units[*At].Ready=true;
	const float Less=Thrift(),Lasts=Gift(2)==2?1/.75f:1; // how much further a unit of fuel goes
	for (int32 I:Machines)
	{
		auto& U=Units[I];
		auto& G=Grids[U.Circuit];
		const float KW=Def(U.Kind)->Power;
		G.Tripped|=U.Tripped; G.Makers+=KW>0;
		if (const int32 N=Packs(U.Kind)) {G.Stored+=U.Fuel; G.Room+=N*BatterySize-U.Fuel; G.Cells+=N;}
		if (U.Held) continue;
		U.Idle=U.Ready?0:U.Idle+Step;
		if (KW<0) {const float Draws=-KW*U.Rate()*Less;G.Most+=Draws;if (U.Idle<RunsOut) G.Demand+=Draws;}
		if (bCut&&KW>0) continue; // 23:16: only what the batteries hold
		if (U.Kind=="Windmill") G.Supply+=KW*Gale(U);
		else if (U.Kind=="Solar") G.Supply+=KW*Sun()*U.Calm; // like the wind it is not to be relied on
		else if (KW>0 && (U.Fuel>=KW*Step || Charge(U)>0)) {G.Supply+=KW;G.Firm+=KW;}
	}
	for (auto& L:Links)
		if (Laid(L.Kind) && !Crate(Units[L.A].Kind) && Units[L.A].Kind!="Tank") {auto& G=Grids[Units[L.A].Circuit];G.Most+=1;G.Demand+=!L.Load.IsEmpty()||L.Fill>0;}
	// More is asked for than when it was stopped: a generator comes back before the lights go.
	if (!bCut) for (int32 I:Machines) if (auto& U=Units[I];U.Held&&Def(U.Kind)->Power>0) if (auto& G=Grids[U.Circuit];G.Firm<G.Most)
	{
		U.Held=false;
		if (const float KW=Def(U.Kind)->Power;U.Fuel>=KW*Step||Charge(U)>0) {G.Supply+=KW;G.Firm+=KW;}
	}
	for (int32 I:Machines)
	{
		auto& U=Units[I];
		const auto& G=Grids[U.Circuit];
		const auto& D=*Def(U.Kind);
		U.Demand=G.Demand; U.Supply=G.Supply; U.Stored=G.Stored; U.Busy=false;
		if (U.Held) {U.Live=false; U.Tripped=G.Tripped; continue;}
		if (Crate(U.Kind)||U.Kind=="Tank") {U.Live=true; U.Tripped=false; continue;} // what leaves it runs by its own weight
		// Batteries cover what the generators cannot, for as long as they last; then the fuse goes.
		const float Lack=G.Demand-G.Supply;
		const float Help=G.Cells&&G.Stored>FMath::Max(0.f,Lack)*Step?G.Cells*BatteryRate:0.f;
		U.Tripped=G.Tripped || (G.Supply>0 && Lack>Help);
		U.Live=!U.Tripped && G.Supply+Help>0 && Lack<=Help;
		if (const float Most=Packs(U.Kind)*BatterySize;Most>0 && !U.Tripped)
		{
			// Every battery takes or gives in proportion to its own room or charge, so none is left behind.
			if (Lack>0 && Help>=Lack) U.Fuel=FMath::Max(0.f,U.Fuel-Lack*Step*U.Fuel/G.Stored);
			else if (Lack<0 && G.Room>0) U.Fuel=FMath::Min(Most,U.Fuel+FMath::Min(-Lack,G.Cells*BatteryRate)*Step*(Most-U.Fuel)/G.Room);
			continue;
		}
		if (!U.Live) continue;
		if (bCut&&D.Power>0) {U.Live=false;continue;}
		if (U.Kind=="Windmill") {U.Busy=true;continue;}
		if (U.Kind=="Solar") {U.Busy=Sun()*U.Calm>0;continue;}
		if (D.Power>0)
		{
			if (U.Fuel<D.Power*Step && Charge(U)<=0) { U.Live=false; continue; }
			const float Draw=Step*D.Power*FMath::Min(1.f,(G.Demand+(G.Room>0?FMath::Min(G.Cells*BatteryRate,FMath::Max(0.f,-Lack)):0.f))/G.Supply);
			if (U.Fuel<Draw) U.Fuel+=Lasts*Charge(U,&Flow);
			U.Fuel-=Draw; U.Busy=Draw>0;
			Foul+=Fume(U,Draw/D.Power);
			continue;
		}
		if (!D.Seconds || !U.Ready) continue;
		const bool Pass=Relay(U.Kind);
		// What a sorter lets through next: the first thing that is not already queueing behind a full belt.
		const FWWStack* Turn=Pass?U.Input.FindByPredicate([&](const FWWStack& T){return U.Kind!="Sorter"||Count(U.Output,T.Item)<4;}):nullptr;
		if (Pass && !Turn) continue;
		const FGenesisDef* R=Pass?nullptr:Recipe(U);
		const float Length=R&&R->Time>0?R->Time:D.Seconds;
		U.Busy=!Pass;
		Foul+=Fume(U,Step);
		U.Progress+=Step*Pace(U)*U.Rich;
		if (U.Progress+0.00001f<Length) continue;
		U.Progress=FMath::Max(0.f,U.Progress-Length);
		const FName Result=Pass?Turn->Item:Product(U);
		if (Pass) Add(U.Input,Result,-1);
		if (R) for (const auto& F:R->Feed) {Add(U.Input,F.Item,-F.Count);Flow.FindOrAdd(F.Item,FIntPoint(0,0)).Y+=F.Count;}
		if (Result.IsNone()) continue;
		Add(U.Output,Result,1);
		if (!Pass) {Add(Auto,Result,1);Flow.FindOrAdd(Result,FIntPoint(0,0)).X++;}
		if (U.Kind=="Press") Milestones.AddUnique("Automatic");
		if (Result=="Seed") Air+=.5f; // planted as soon as it is made
	}
	AirRate=.3f-Foul/Step;
	Air=FMath::Clamp(Air+AirRate*Step/60,15.f,100.f);
	Rein(Step);
	for (auto& U:Units)
	{
		if (U.Kind=="Trap" && Amount(U.Output)<2)
		{
			U.Progress+=Step*U.Calm;
			if (U.Progress>=TrapSeconds) {U.Progress=0;Add(U.Output,"Meat",1);}
		}
		if (U.Kind=="FishTrap" && Amount(U.Output)<3)
		{
			U.Progress+=Step*U.Calm;
			if (U.Progress>=FishSeconds) {U.Progress=0;Add(U.Output,"Fish",1);}
		}
		if (U.Kind=="SaltRack") // salt and wind: no fire, but it takes its time
		{
			const FName Wet1=Count(U.Input,"Meat")?FName("Meat"):Count(U.Input,"Fish")?FName("Fish"):FName();
			if (Wet1.IsNone() || !Count(U.Input,"Salt") || Amount(U.Output)>=12) {U.Progress=0;continue;}
			U.Progress+=Step;
			if (U.Progress>=DrySeconds) {U.Progress=0;Add(U.Input,Wet1,-1);Add(U.Input,"Salt",-1);Add(U.Output,"DriedMeat",2);Did("DriedMeat",2);}
			continue;
		}
		if (U.Kind=="Kiln") {TendKiln(U,Step);continue;}
		if (Lights(U.Kind)) {U.Live=!U.Open&&U.Fuel>0;if (U.Live) U.Fuel=FMath::Max(0.f,U.Fuel-Step);continue;}
		if (U.Kind!="Campfire") continue;
		if (U.Fuel<=0)
			for (FName K:WWFuel::Order())
				if (Add(U.Input,K,-1)) { U.Fuel+=BurnSeconds(K); break; }
		U.Fuel=FMath::Max(0.f,U.Fuel-(U.Rained?2:1)*Step);
		U.Live=U.Fuel>0;
		if (U.Live&&!Seen.Contains("FireLit")) Seen.Add("FireLit");
		const FName Raw=Count(U.Input,"Meat")?FName("Meat"):Count(U.Input,"Fish")?FName("Fish"):FName();
		// Food that is done and forgotten burns, but late, and nothing of it is lost: it only fills less. While something is still raw,
		// somebody is busy at the fire and nothing burns; once the fire is out, nothing burns either.
		const FName Good=Count(U.Output,"Roast")?FName("Roast"):Count(U.Output,"FishRoast")?FName("FishRoast"):FName();
		if (Good.IsNone()) U.Over=0;
		else if (U.Live&&Raw.IsNone()&&(U.Over+=Step)>=CharSeconds)
		{
			U.Over-=CharNext;
			Add(U.Output,Good,-1);Add(U.Output,Good=="Roast"?FName("Burnt"):FName("FishBurnt"),1);
		}
		if (!U.Live || Raw.IsNone()) {U.Progress=0;continue;}
		U.Progress+=Step;
		if (U.Progress>=CookSeconds) {U.Progress=0;Add(U.Input,Raw,-1);Add(U.Output,Raw=="Meat"?FName("Roast"):FName("FishRoast"),1);Did("Roast");}
	}
	for (auto& T:Trucks) Haul(T,Step);
	// Cargo is owned by exactly one buffer or one link. Things ride one behind the other and queue at the far port.
	for (auto& L:Links)
	{
		if (Flies(L.Kind)) {Fly(L,Step);continue;}
		if (L.Kind=="Pipe") {Pour(L,Step);continue;}
		if (L.Load.IsEmpty() || !Units[L.A].Live) continue;
		// What reaches the end goes in before the rest move up: stopping it at the edge first held up all that came behind it,
		// and the faster belts carried far less than they say.
		const float Go=Step*Speed(L);
		auto& B=Units[L.B];
		const FName K=L.Load[0].Item;
		if (L.Load[0].At+Go>=L.Length && Accepts(B,K) && !Full(B,K))
		{
			Add(B.Input,K,1);
			if (Crate(B.Kind) && K=="Plate") Milestones.AddUnique("Delivered");
			L.Load.RemoveAt(0);
		}
		float End=FMath::Max(L.Length,1.f);
		for (auto& Item:L.Load)
		{
			Item.At=FMath::Max(Item.At,FMath::Min(End,Item.At+Go));
			End=Item.At-BeltGap;
		}
	}
	for (int32 I:Machines)
	{
		auto& A=Units[I];
		const auto& Ports=Routes[I];
		auto& From=Store(A.Kind)?A.Input:A.Output; // belts only: a pipe fills itself
		if (!A.Live || From.IsEmpty() || Ports.IsEmpty()) continue;
		for (int32 J=0;J<Ports.Num();J++)
		{
			const int32 Next=(A.Route+J)%Ports.Num();
			auto& L=Links[Ports[Next]];
			if (L.Kind=="Pipe" || (!L.Load.IsEmpty() && L.Load.Last().At<BeltGap)) continue;
			// A chest gives whatever the far end can use; a machine gives what it made.
			// Of several it sends what is shortest there, counting what is already on the way, or one part would fill the belt
			// while the machine waits for the other.
			const FWWStack* Take=nullptr;
			int32 Least=MAX_int32;
			for (const auto& T:From)
			{
				if (Liquid(T.Item) || !Accepts(Units[L.B],T.Item) || !Burnt(A,Units[L.B],T.Item)) continue;
				if (A.Kind=="Sorter" && !A.Recipe.IsNone() && (L.Out==0)!=(T.Item==A.Recipe)) continue; // the chosen thing goes out in front, all else at the sides
				int32 There=WWStacks::Count(Units[L.B].Input,T.Item);
				for (const auto& On:L.Load) There+=On.Item==T.Item;
				if (There<Least) { Least=There; Take=&T; }
			}
			if (!Take) continue;
			const FName K=Take->Item;
			L.Load.Add({K,L.Load.IsEmpty()?0.f:FMath::Clamp(L.Load.Last().At-BeltGap,0.f,Step*Speed(L))}); // no gap grows wider than it has to
			Add(From,K,-1);
			A.Gone++;A.Sent=L.Out;
			A.Route=(Next+1)%Ports.Num();
			break;
		}
	}
}

static int32 GXFails=0; // of the self test
static void GXExpect(bool Check,const TCHAR* Why) {if(!Check){++GXFails;UE_LOG(LogTemp,Error,TEXT("GENESIS TEST %s"),Why);}}
// Gives whatever makes something (or only those of one kind) what it needs for the next piece, and takes away what it has made: then it never stands idle.
static void GXToil(UGenesisSave* In,FName Only=NAME_None)
{
	for(auto& U:In->Units)if(const auto* R=Only.IsNone()||U.Kind==Only?In->Recipe(U):nullptr)
	{
		U.Output.Reset();
		for(const auto& F:R->Feed)if(const int32 Has=WWStacks::Count(U.Input,F.Item);Has<F.Count)WWStacks::Add(U.Input,F.Item,F.Count-Has);
	}
}
static void GXTie(UGenesisSave* In,int A,int B)
{
	auto& L=In->Links.AddDefaulted_GetRef();L.From=In->Units[A].Id;L.To=In->Units[B].Id;L.Kind="Wire";
}
// Plans keep what was given for them, a torn save loses only what is broken, and a truck stops at the end of its way.
void UGenesisSave::TestTorn()
{
	{
		auto* Plans=NewObject<UGenesisSave>();
		Plans->Catalog=Catalog;Plans->NextId=5;
		auto& Far=Plans->Sites.AddDefaulted_GetRef();Far.U.Kind="Pole";Far.U.Id=100007;Far.Given.Add({"Wood",3});
		auto& Bad=Plans->Sites.AddDefaulted_GetRef();Bad.U.Kind="Nothing";Bad.U.Id=100008;Bad.Given.Add({"Wood",2});
		GXExpect(Plans->Validate()&&Plans->Sites.Num()==1&&Plans->Sites[0].U.Id==100007&&Plans->NextId>100007&&WWStacks::Count(Plans->Bag,"Wood")==2,TEXT("a friend's plan outlives the loading, one that makes no sense gives back what was in it"));
	}
	{
		auto* Torn=NewObject<UGenesisSave>();
		Torn->Catalog=Catalog;
		for(const char* K:{"Pole","Pole","Nothing","Pole"}){auto& U=Torn->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Torn->NextId++;}
		Torn->Units[2].Input.Add({"Wood",4});Torn->Units[3].Id=Torn->Units[0].Id;
		for(int I:{0,1,2}){auto& L=Torn->Links.AddDefaulted_GetRef();L.Kind="Wire";L.From=Torn->Units[0].Id;L.To=Torn->Units[I].Id;}
		GXExpect(Torn->Validate()&&Torn->Units.Num()==2&&Torn->Links.Num()==1&&Torn->Lost==4&&Torn->LeftOut.Num()==4&&WWStacks::Count(Torn->Bag,"Wood")==4,TEXT("a game with one broken thing in it opens without that thing"));
		auto* Road=NewObject<UGenesisSave>();
		Road->Catalog=Catalog;
		auto& T=Road->Trucks.AddDefaulted_GetRef();
		T.Knows=T.Runs=true;T.Next=1;T.Travel=-3;for(int I=0;I<5;I++)T.Way.Add(FVector4(I*300.,0,0,0));
		for(float At:{0.f,900.f,0.f})T.Halts.AddDefaulted_GetRef().At=At;
		Road->Validate();Road->Connect();
		for(int I=0;I<600&&!T.Stands;I++)Road->Haul(T,.1f);
		GXExpect(T.Stands&&T.Travel<=4,TEXT("a truck whose stop lies beyond its way comes to rest at the end of it"));
	}
}
// A kiln: one piece after another, coal like wood, and a save in the middle of it.
void UGenesisSave::TestKiln(UGenesisSave* Sim)
{
	FGXUnit Oven;Oven.Kind="Kiln";Oven.Id=Sim->NextId++;Oven.Input={{"CopperOre",4},{"Wood",3},{"IronOre",2}}; // two of copper, one of iron
	Sim->Units.Add(Oven);Sim->Connect();
	GXExpect(Sim->InKiln(Sim->Units.Last())==3,TEXT("three pieces in the kiln"));
	for(int I=0;I<int(SmeltSeconds*10)+2;I++)Sim->Simulate(.1f);
	GXExpect(Sim->Units.Last().Live&&Amount(Sim->Units.Last().Output)==1&&Sim->InKiln(Sim->Units.Last())==2,TEXT("one is done, the kiln burns on"));
	for(int I=0;I<int(SmeltSeconds*20)+4;I++)Sim->Simulate(.1f);
	const auto& Done=Sim->Units.Last();
	GXExpect(!Done.Live&&Done.Input.IsEmpty()&&WWStacks::Count(Done.Output,"Copper")==2&&WWStacks::Count(Done.Output,"Ingot")==1&&WWStacks::Count(Sim->Made,"Copper")>=2,TEXT("all three are done, the kiln is out"));
	// Two pieces, one log and one coal: the coal takes over when the wood has run out, and a save and a load in between change nothing.
	Sim->Units.Last().Input={{"IronOre",4},{"Wood",1},{"Coal",1}};Sim->Units.Last().Output.Reset();
	GXExpect(Sim->InKiln(Sim->Units.Last())==2,TEXT("coal burns in the kiln like wood"));
	for(int I=0;I<int(SmeltSeconds*5);I++)Sim->Simulate(.1f);
	TArray<uint8> Halfway;UGameplayStatics::SaveGameToMemory(Sim,Halfway);
	auto* Again=Cast<UGenesisSave>(UGameplayStatics::LoadGameFromMemory(Halfway));
	if (Again)
	{
		Again->Catalog=Sim->Catalog;Again->Validate();Again->Connect();
		for(int I=0;I<int(SmeltSeconds*20)+4;I++)Again->Simulate(.1f);
	}
	const auto* Back=Again?Again->Units.FindByPredicate([](const FGXUnit& U){return U.Kind=="Kiln";}):nullptr;
	GXExpect(Back&&!Back->Live&&Back->Input.IsEmpty()&&WWStacks::Count(Back->Output,"Ingot")==2,TEXT("a kiln saved while it burns goes on after loading"));
	Sim->Units.Pop();Sim->Connect();
}
// Sorter, drones, trap and fire.
void UGenesisSave::TestSorter()
{
	// A sorter sends the chosen thing out in front and the rest at the side, and one full side does not hold up the other.
	// Two drone ports carry it on, 600 m away, and nothing is lost on the way.
	auto* Way=NewObject<UGenesisSave>();
	Way->Catalog=Catalog; Way->Era=LastEra;
	for(const char* K:{"CoalGen","Chest","Sorter","DronePort","Chest","DronePort","Trap","Campfire"}){auto& U=Way->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Way->NextId++;U.Pos=FVector(U.Id*9000.,0,0);}
	auto Tie=[&](int A,int B,const char* K,int Gate,float Long){auto& L=Way->Links.AddDefaulted_GetRef();L.From=Way->Units[A].Id;L.To=Way->Units[B].Id;L.Kind=FName(K);L.Out=Gate;L.Length=Long;};
	Tie(0,2,"Wire",0,0);Tie(0,3,"Wire",0,0);Tie(0,5,"Wire",0,0);
	Tie(1,2,"Belt",0,300);Tie(2,3,"Belt",0,300);Tie(2,4,"Belt",1,300);Tie(3,5,"Air",0,60000);
	auto& U=Way->Units;
	U[0].Input={{"Coal",16},{"Water",16}};
	U[1].Input={{"IronOre",60},{"Coal",60}};
	U[2].Recipe="Coal";
	U[4].Input={{"Stone",ChestRoom}};
	U[6].Progress=TrapSeconds-1;U[6].Pos=U[5].Pos+FVector(1000,0,0);
	U[7].Input={{"Wood",1},{"Meat",1}};
	Way->Validate();Way->Connect();
	GXExpect(U[6].Calm<1,TEXT("machines frighten the game"));
	U[6].Calm=1;
	auto Sum=[&](FName K){int N=0;for(const auto& X:U)N+=WWStacks::Count(X.Input,K)+WWStacks::Count(X.Output,K);for(const auto& L:Way->Links)for(const auto& T:L.Load)N+=T.Item==K;return N;};
	for(int I=0;I<1500;I++)Way->Simulate(.1f);
	GXExpect(WWStacks::Count(U[4].Input,"Coal")==0&&WWStacks::Count(U[3].Input,"IronOre")==0&&WWStacks::Count(U[5].Input,"IronOre")==0,TEXT("sorted"));
	GXExpect(WWStacks::Count(U[5].Input,"Coal")>0,TEXT("a drone delivers"));
	GXExpect(Sum("IronOre")==60&&Sum("Coal")>=60,TEXT("nothing lost on the way"));
	GXExpect(WWStacks::Count(U[6].Output,"Meat")==1&&WWStacks::Count(U[7].Output,"Roast")==1,TEXT("trap and roast"));
}
// Fish and what is left over the flames.
void UGenesisSave::TestFood()
{
	{
		// Two fish baskets close together share the fish; what they catch is roasted like meat.
		auto* Bay=NewObject<UGenesisSave>();
		Bay->Catalog=Catalog;
		for(const char* K:{"FishTrap","FishTrap","FishTrap","Campfire"}){auto& U=Bay->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Bay->NextId++;U.Pos=FVector(U.Id<3?U.Id*600.:U.Id*9000.,0,0);}
		Bay->Units[3].Input={{"Wood",4},{"Fish",2}};
		Bay->Validate();Bay->Connect();
		for(int I=0;I<2100;I++)Bay->Simulate(.1f);
		GXExpect(WWStacks::Count(Bay->Units[0].Output,"Fish")==0&&WWStacks::Count(Bay->Units[1].Output,"Fish")==0&&WWStacks::Count(Bay->Units[2].Output,"Fish")==1,TEXT("a basket catches a fish, two side by side half as many"));
		GXExpect(WWStacks::Count(Bay->Units[3].Output,"FishRoast")==2&&WWStacks::Count(Bay->Units[3].Input,"Fish")==0,TEXT("fish is roasted"));
	}
	{
		// What is left over the flames: good for three minutes after the last piece is done, then one burns after the other. None is lost.
		auto* Hearth=NewObject<UGenesisSave>();
		Hearth->Catalog=Catalog;
		auto& Pit=Hearth->Units.AddDefaulted_GetRef();
		Pit.Kind="Campfire";Pit.Id=Hearth->NextId++;Pit.Input={{"Wood",2},{"Meat",2},{"Fish",1}};
		Hearth->Validate();Hearth->Connect();
		auto Cook=[&](float Seconds){for(int I=0;I<int(Seconds*10);I++)Hearth->Simulate(.1f);};
		auto Has=[&](FName K){return WWStacks::Count(Hearth->Units[0].Output,K);};
		Cook(3*CookSeconds+CharSeconds-5);
		GXExpect(Has("Roast")==2&&Has("FishRoast")==1&&Has("Burnt")==0,TEXT("nothing burns within three minutes"));
		Cook(10);
		GXExpect(Has("Roast")==1&&Has("Burnt")==1&&Has("FishRoast")==1,TEXT("then the first piece burns"));
		Hearth->Units[0].Input.Add({"Meat",1});Cook(CookSeconds-2);
		GXExpect(Has("Burnt")==1,TEXT("nothing burns while something is raw"));
		Cook(60);
		GXExpect(Has("Roast")+Has("FishRoast")==0&&Has("Burnt")==3&&Has("FishBurnt")==1,TEXT("in the end all of it is burnt and none is lost"));
		Hearth->Units[0].Output.Reset();Cook(1);
		GXExpect(Hearth->Units[0].Over==0,TEXT("an empty fire counts from the start"));
		Hearth->Units[0].Input.Reset();Hearth->Units[0].Output={{"Roast",1}};Hearth->Units[0].Fuel=30;Cook(CharSeconds+40);
		GXExpect(Has("Roast")==1,TEXT("nothing burns over a dead fire"));
		FGXUnit Pile;Pile.Kind="Campfire";Pile.Input={{"Meat",CookMost-1},{"Fish",1}};
		GXExpect(Hearth->Full(Pile,"Meat")&&Hearth->Full(Pile,"Fish")&&!Hearth->Full(Pile,"Wood"),TEXT("meat leaves room for the wood"));
	}
}
// Salt, glass houses, big batteries, and double power.
void UGenesisSave::TestDry()
{
	// What the dry land and the lagoon give: meat that keeps, fibre from under glass, and a battery that holds three times as much.
	auto* Dry=NewObject<UGenesisSave>();
	Dry->Catalog=Catalog; Dry->Era=LastEra;
	for(const char* K:{"CoalGen","Greenhouse","BatteryS","SaltRack"}){auto& U=Dry->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Dry->NextId++;U.Pos=FVector(U.Id*2000.,0,0);}
	for(int I=1;I<3;I++){auto& L=Dry->Links.AddDefaulted_GetRef();L.From=Dry->Units[0].Id;L.To=Dry->Units[I].Id;L.Kind="Wire";}
	Dry->Units[1].Recipe="GreenFiber";Dry->Units[1].Input={{"Water",6}};
	Dry->Units[3].Input={{"Meat",3},{"Fish",1},{"Salt",3}};
	Dry->Validate();Dry->Connect();
	for(int I=0;I<9000;I++){Dry->Units[0].Input={{"Coal",16},{"Water",16}};Dry->Simulate(.1f);}
	GXExpect(WWStacks::Count(Dry->Units[3].Output,"DriedMeat")==6&&WWStacks::Count(Dry->Units[3].Input,"Fish")==1,TEXT("three pieces and three of salt dry, the fourth waits"));
	GXExpect(WWStacks::Count(Dry->Units[1].Output,"Fiber")==6,TEXT("fibre grows under glass"));
	GXExpect(FMath::IsWithin(Dry->Units[2].Fuel,2.9f*Packs("Battery")*BatterySize,3.01f*Packs("Battery")*BatterySize),TEXT("a sulfur battery holds three times as much"));
	Dry->PowerX=2;const float Whole=Dry->Thrift();Dry->PowerX=1;
	GXExpect(FMath::IsWithin(Whole,1.99f*Dry->Thrift(),2.01f*Dry->Thrift()),TEXT("double power is double power"));
}
// A cable way and a truck.
void UGenesisSave::TestWays()
{
	{
		// A cable way carries ore half a kilometre over a ridge, and what it has brought goes on over the next one.
		auto* Peak=NewObject<UGenesisSave>();
		Peak->Catalog=Catalog; Peak->Era=LastEra;
		for(const char* K:{"CoalGen","CableTower","CableTower","CableTower"}){auto& U=Peak->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Peak->NextId++;U.Pos=FVector(U.Id*50000.,0,0);}
		for(int I=1;I<4;I++){auto& L=Peak->Links.AddDefaulted_GetRef();L.From=Peak->Units[0].Id;L.To=Peak->Units[I].Id;L.Kind="Wire";}
		for(int I=1;I<3;I++){auto& L=Peak->Links.AddDefaulted_GetRef();L.From=Peak->Units[I].Id;L.To=Peak->Units[I+1].Id;L.Kind="Ropeway";L.Length=50000;}
		Peak->Units[0].Input={{"Coal",16},{"Water",16}};
		Peak->Units[1].Input={{"IronOre",200}};
		Peak->Validate();Peak->Connect();
		int32 Last=0;
		for(int I=0;I<9000&&Last<200;I++){Peak->Units[0].Input={{"Coal",16},{"Water",16}};Peak->Simulate(.1f);Last=WWStacks::Count(Peak->Units[3].Input,"IronOre");}
		GXExpect(Last==200&&WWStacks::Count(Peak->Units[1].Input,"IronOre")==0,TEXT("ore goes over two ridges by rope"));
	}
	{
		// A truck was driven from one stop to another and back once: it goes on by itself, and nothing is lost on the way.
		auto* Road=NewObject<UGenesisSave>();
		Road->Catalog=Catalog; Road->Era=LastEra;
		for(const char* K:{"CoalGen","TruckStop","TruckStop"}){auto& U=Road->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Road->NextId++;U.Pos=FVector(U.Id*20000.,0,0);}
		for(int I=1;I<3;I++){auto& L=Road->Links.AddDefaulted_GetRef();L.From=Road->Units[0].Id;L.To=Road->Units[I].Id;L.Kind="Wire";}
		Road->Units[1].Input={{"IronOre",300}};Road->Units[2].Open=true;
		auto& T=Road->Trucks.AddDefaulted_GetRef();
		for(int I=0;I<=80;I++) T.Way.Add(FVector4(40000+500.*FMath::Min(I,80-I),I>40?800:0,0,I>40?180:0));
		T.Halts.SetNum(3);T.Halts[0].Id=T.Halts[2].Id=Road->Units[1].Id;T.Halts[1].Id=Road->Units[2].Id;T.Halts[1].At=40;T.Halts[2].At=80;
		T.Next=2;T.Travel=80;T.Stands=T.Knows=T.Runs=true;
		Road->Validate();Road->Connect();
		bool Whole=true;int32 Came=0;float Took=0;
		for(int I=0;I<6000&&Came<300;I++)
		{
			Road->Units[0].Input={{"Coal",16},{"Water",16}};Road->Simulate(.1f);
			Came=WWStacks::Count(Road->Units[2].Input,"IronOre");Took=Road->Trucks[0].Go>0?Took+.1f:Took;
			Whole&=Came+WWStacks::Count(Road->Units[1].Input,"IronOre")+WWStacks::Count(Road->Trucks[0].Load,"IronOre")==300;
		}
		GXExpect(Whole&&Came==300,TEXT("a truck that knows the way brings all of it"));
		GXExpect(FMath::IsWithin(Took,70.f,220.f),TEXT("three lengths of 200 m at a truck's pace"));
	}
}
// An assembler of two parts.
void UGenesisSave::TestParts()
{
	// An assembler takes two parts and neither crowds the other out.
	auto* Shop=NewObject<UGenesisSave>();
	Shop->Catalog=Catalog; Shop->Era=LastEra;
	auto Put=[&](const char* K,double X){auto& U=Shop->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Shop->NextId++;U.Pos=FVector(X,0,0);};
	Put("Windmill",0);Put("Assembler",600);Put("Assembler",9000);
	GXTie(Shop,0,1);
	GXExpect(Shop->Validate(),TEXT("eras catalog"));
	Shop->Connect();
	auto& Hand=Shop->Units[1];
	Hand.Recipe="Motor";Hand.Input.Add({"Cable",8});
	GXExpect(Shop->Full(Hand,"Cable")&&!Shop->Full(Hand,"Gear")&&!Shop->Accepts(Hand,"Leaf"),TEXT("room for each part"));
	for(int I=0;I<100;I++)Shop->Simulate(.1f);
	GXExpect(Hand.Output.IsEmpty()&&Hand.Live&&!Shop->Units[2].Live,TEXT("waits for the second part"));
	Hand.Input.Add({"Gear",2});
	for(int I=0;I<120;I++)Shop->Simulate(.1f);
	GXExpect(WWStacks::Count(Hand.Output,"Motor")==2&&WWStacks::Count(Hand.Input,"Cable")==4&&WWStacks::Count(Shop->Auto,"Motor")==2,TEXT("two parts, one motor"));
	GXExpect(Shop->Adopt(Shop->Units[2],"Copper")&&Shop->Units[2].Recipe=="Cable",TEXT("takes up a recipe"));
}
// Coal and water, and wood without the axe.
void UGenesisSave::TestWater()
{
	{
		// The belt is laid before the pipe: a plant already full of coal must still take its water.
		auto* Coal=NewObject<UGenesisSave>();
		Coal->Catalog=Catalog; Coal->Era=LastEra;
		for(const char* K:{"CoalGen","Tank","Lamp"}){auto& U=Coal->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Coal->NextId++;}
		Coal->Units[0].Input={{"Coal",32}};Coal->Units[1].Input={{"Water",50}};
		GXTie(Coal,0,2);GXTie(Coal,1,0);Coal->Links[1].Kind="Pipe";Coal->Links[1].Length=600;
		Coal->Validate();Coal->Connect();
		for(int I=0;I<200;I++)Coal->Simulate(.1f);
		GXExpect(Coal->Units[2].Live,TEXT("water finds room beside the coal"));
	}
	{
		// Wood without the axe: a forester, a press that the wood teaches to make planks, a chest. An old press goes on making plates.
		auto* Mill=NewObject<UGenesisSave>();
		Mill->Catalog=Catalog; Mill->Era=4;
		for(const char* K:{"CoalGen","Forester","Press","Chest","Press"}){auto& U=Mill->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Mill->NextId++;}
		Mill->Units[0].Input={{"Coal",16},{"Water",16}};
		for(int I:{1,2,4})GXTie(Mill,0,I);
		for(int I:{1,2}){GXTie(Mill,I,I+1);Mill->Links.Last().Kind="Belt";Mill->Links.Last().Length=300;}
		GXExpect(Mill->Validate()&&Mill->Adopt(Mill->Units[2],"Wood"),TEXT("wood teaches a press"));Mill->Connect();
		for(int I=0;I<1200;I++)Mill->Simulate(.1f);
		UE_LOG(LogTemp,Display,TEXT("GENESIS a forester gives %d planks in two minutes"),WWStacks::Count(Mill->Units[3].Input,"Plank"));
		GXExpect(WWStacks::Count(Mill->Units[3].Input,"Plank")>=26&&WWStacks::Count(Mill->Units[3].Input,"Plank")<=30,TEXT("planks fill the chest by themselves"));
		GXExpect(Mill->Product(Mill->Units[4])=="Plate",TEXT("an old press still makes plates"));
	}
}
// Smoke, filters, and a free GENESIS that stops what is not needed.
void UGenesisSave::TestAir()
{
	{
		// Four coal plants at full load for twenty minutes: without filters the air goes down, with them it comes back.
		for(int Filters:{0,1})
		{
			auto* Smoke=NewObject<UGenesisSave>();
			Smoke->Catalog=Catalog; Smoke->Era=LastEra;
			for(int I=0;I<4;I++){auto& U=Smoke->Units.AddDefaulted_GetRef();U.Kind="CoalGen";U.Id=Smoke->NextId++;}
			for(int I=0;I<9;I++){auto& U=Smoke->Units.AddDefaulted_GetRef();U.Kind=I<7?"Server":"Assembler";U.Id=Smoke->NextId++;}
			for(int I=1;I<13;I++)GXTie(Smoke,0,I);
			Smoke->Validate();Smoke->Connect();
			for(int I=0;I<12000;I++)
			{
				if(I%600==0)for(int J=0;J<4;J++){Smoke->Units[J].Input={{"Coal",16},{"Water",16}};if(Filters)Smoke->Units[J].Input.Add({"Filter",1});}
				GXToil(Smoke);Smoke->Simulate(.1f);
			}
			UE_LOG(LogTemp,Display,TEXT("GENESIS air after twenty minutes %s: %.1f, %+.2f a minute"),Filters?TEXT("with filters"):TEXT("of plain smoke"),Smoke->Air,Smoke->AirRate);
			GXExpect(Filters?FMath::Abs(Smoke->Air-66)<.5f:FMath::Abs(Smoke->Air-42)<1,TEXT("smoke spoils the air, filters give it back"));
		}
	}
	{
		// A free GENESIS and foul air: four coal plants, of which the machines need one and a half. Two are stopped, a minute apart; a filter brings one back, more
		// machines bring back what they need, and better air the rest. In the other hand, and with a grid that needs all four, nothing is stopped.
		for(int Case:{0,1,2})
		{
			auto* Smoke=NewObject<UGenesisSave>();
			Smoke->Catalog=Catalog; Smoke->Era=LastEra;Smoke->Path=Case==1?2:1;Smoke->Milestones={"Genesis","Reins"};Smoke->Air=20;
			for(int I=0;I<4;I++){auto& U=Smoke->Units.AddDefaulted_GetRef();U.Kind="CoalGen";U.Id=Smoke->NextId++;}
			const float One=Def("CoalGen")->Power,Each=-Def("Press")->Power;
			const int Few=FMath::FloorToInt32(1.5f*One/Each/Smoke->Thrift()),Many=FMath::FloorToInt32(3.6f*One/Each/Smoke->Thrift());
			for(int I=0;I<(Case==2?Many:Few);I++){auto& U=Smoke->Units.AddDefaulted_GetRef();U.Kind="Press";U.Id=Smoke->NextId++;}
			for(int I=1;I<Smoke->Units.Num();I++)GXTie(Smoke,0,I);
			Smoke->Validate();Smoke->Connect();
			auto Run=[&](int Seconds){for(int I=0;I<Seconds*10;I++){if(I%600==0)for(int J=0;J<4;J++){auto& In=Smoke->Units[J].Input;const bool Clean1=WWStacks::Count(In,"Filter")>0;In={{"Coal",16},{"Water",16}};if(Clean1)In.Add({"Filter",1});}Smoke->Air=FMath::Min(Smoke->Air,24.f);GXToil(Smoke);Smoke->Simulate(.1f);}};
			auto Held1=[&]{int N=0;for(const auto& U:Smoke->Units)N+=U.Held;return N;};
			Run(30);const int First=Held1();Run(400);
			if(Case){GXExpect(Held1()==0&&Smoke->Helpless==(Case==2),Case==1?TEXT("under the hand nothing is stopped"):TEXT("nor when the lights would go out"));continue;}
			GXExpect(First==1&&Held1()==2&&Smoke->Units[4].Live&&!Smoke->Units[4].Tripped,TEXT("a free GENESIS stops half of the smoking machines and keeps the light"));
			for(int J=0;J<4;J++)if(Smoke->Units[J].Held){Smoke->Units[J].Input.Add({"Filter",1});break;}
			Smoke->Simulate(.1f);GXExpect(Held1()==1,TEXT("a filter brings one back"));
			for(int I=0;I<Many-Few;I++){auto& U=Smoke->Units.AddDefaulted_GetRef();U.Kind="Press";U.Id=Smoke->NextId++;GXTie(Smoke,0,Smoke->Units.Num()-1);}
			Smoke->Validate();Smoke->Connect();Smoke->Simulate(.1f);
			GXExpect(Held1()==0&&Smoke->Units[4].Live,TEXT("and so does more to do"));
			Smoke->Units[0].Held=true;Smoke->Units[0].Input.RemoveAll([](const FWWStack& T){return T.Item=="Filter";});Smoke->Units[0].Clean=0;Smoke->Air=36;Smoke->Simulate(.1f);GXExpect(Held1()==0,TEXT("and better air"));
		}
	}
}
// The gifts of the ages.
void UGenesisSave::TestGifts()
{
	// The gifts of the ages, each by the number it changes: a miner, an assembler and a full generator for 20 s, a turbine by itself.
	auto Run=[&](int Which,int Way)
	{
		auto* Try=NewObject<UGenesisSave>();
		Try->Catalog=Catalog; Try->Era=LastEra; Try->Gifts.SetNumZeroed(4);
		if(Way)Try->Gifts[Which]=Way;
		for(const char* K:{"FuelGen","Miner","Assembler","Windmill"}){auto& U=Try->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Try->NextId++;U.Pos=FVector(U.Id*3000.,0,0);}
		Try->Units[0].Input={{"Fuel",9}};Try->Units[2].Recipe="Gear";Try->Units[2].Input={{"Plate",60}};
		GXTie(Try,0,1);GXTie(Try,0,2);
		Try->Validate();Try->Connect();
		for(int I=0;I<202;I++)Try->Simulate(.1f);
		return Try;
	};
	auto* Plain=Run(0,0);
	auto Wins=[&](UGenesisSave* A,int I,float By){return FMath::Abs(WWStacks::Count(A->Units[I].Output,A->Product(A->Units[I]))-By*WWStacks::Count(Plain->Units[I].Output,Plain->Product(Plain->Units[I])))<1.01f&&WWStacks::Count(A->Units[I].Output,A->Product(A->Units[I]))>WWStacks::Count(Plain->Units[I].Output,Plain->Product(Plain->Units[I]));};
	GXExpect(Plain->OpenGift()==0&&Run(0,1)->OpenGift()==1,TEXT("a gift waits until it is taken"));
	GXExpect(Wins(Run(1,1),1,1.2f)&&!Wins(Run(1,1),2,1.2f),TEXT("miners a fifth faster"));
	GXExpect(FMath::Abs(Run(1,2)->Units[3].Supply/Plain->Units[3].Supply-1.25f)<.01f,TEXT("turbines a quarter stronger"));
	GXExpect(FMath::Abs(Run(2,1)->Units[0].Demand/Plain->Units[0].Demand-.85f)<.01f,TEXT("machines draw less"));
	GXExpect(FMath::Abs(Run(2,2)->Units[0].Fuel-Plain->Units[0].Fuel-1450/3.f)<5,TEXT("generators burn a quarter less"));
	GXExpect(Wins(Run(3,1),2,1.2f)&&!Wins(Run(3,1),1,1.2f),TEXT("assemblers a fifth faster"));
}
// Idle machines draw nothing, and the fuse goes when too many begin.
void UGenesisSave::TestRest()
{
	// What stands idle asks for no power. One coal plant of 75 kW, three servers of 40 and an assembler that hands on by belt.
	auto* Rest=NewObject<UGenesisSave>();
	Rest->Catalog=Catalog; Rest->Era=LastEra;
	for(const char* K:{"CoalGen","Assembler","Chest","Server","Server","Server","DronePort","DronePort"}){auto& U=Rest->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Rest->NextId++;U.Pos=FVector(U.Id*900.,0,0);}
	for(int I:{1,3,4,5,6,7})GXTie(Rest,0,I);
	GXTie(Rest,1,2);Rest->Links.Last().Kind="Belt";Rest->Links.Last().Length=300;
	GXTie(Rest,6,7);Rest->Links.Last().Kind="Air";Rest->Links.Last().Length=20000;
	Rest->Units[1].Recipe="Gear";
	auto& U=Rest->Units;
	U[0].Input={{"Coal",16},{"Water",16}};
	Rest->Validate();Rest->Connect();
	auto Run=[&](float Seconds){for(int I=0;I<int(Seconds*10);I++)Rest->Simulate(.1f);};
	auto Net1=[&]{return Rest->Grids[U[0].Circuit];};
	const float Less=Rest->Thrift(),Gear=-Def("Assembler")->Power*Less,Port=-Def("DronePort")->Power*Less,Mind=-Def("Server")->Power*Less;
	Run(5);const float Fuel=U[0].Fuel;const int32 Coals=WWStacks::Count(U[0].Input,"Coal");Run(60);
	GXExpect(Net1().Demand==0&&FMath::IsNearlyEqual(Net1().Most,Gear+3*Mind+2*Port+1,.1f),TEXT("idle machines, an empty belt and drones at home ask for nothing, and what they would take together is known"));
	GXExpect(U[0].Fuel==Fuel&&WWStacks::Count(U[0].Input,"Coal")==Coals&&U[0].Live&&!U[0].Busy&&U[1].Live&&!U[1].Busy&&U[3].Live,TEXT("so the generator burns nothing, and all of them stand ready"));
	U[1].Input={{"Plate",60}};Run(.1f);
	GXExpect(FMath::IsNearlyEqual(Net1().Demand,Gear,.1f)&&U[1].Busy,TEXT("with plates it asks at once, and works"));
	Run(20);
	GXExpect(FMath::IsWithin(Net1().Demand,Gear-.1f,Gear+1.1f)&&WWStacks::Count(U[2].Input,"Gear")>0,TEXT("the belt that carries asks for its own"));
	U[1].Input.Reset();Run(1);
	const bool Still=Net1().Demand>=Gear-.1f;Run(30);
	GXExpect(Still&&Net1().Demand==0,TEXT("when nothing is left it asks for three seconds more, then no longer"));
	U[6].Input={{"Gear",3}};Run(.2f);
	GXExpect(FMath::IsNearlyEqual(Net1().Demand,2*Port,.1f),TEXT("both ports ask for power when there is something to fly"));
	U[6].Input.Reset();Rest->Links.Last().Load.Reset();Rest->Links.Last().Travel=0;Run(5);
	// More machines than the plant can carry at once: nothing goes while they rest, the fuse goes when all begin, and it does not come back by itself.
	if(const auto* R=Rest->Recipe(U[3]))U[3].Input=R->Feed;
	Run(1);const bool Alone=U[3].Live&&U[3].Busy&&!U[3].Tripped;
	for(int I:{3,4,5})if(const auto* R=Rest->Recipe(U[I]))U[I].Input=R->Feed;
	Run(.2f);
	GXExpect(Alone&&U[3].Tripped&&!U[4].Live&&Net1().Demand>Net1().Supply,TEXT("the fuse goes when more begin than the plant can carry, not before"));
}
// One miner and one pump for five coal plants.
void UGenesisSave::TestPlants()
{
	for(int Plants:{5,8})
	{
		// One miner and one pump feed five coal plants at full load, and not eight. They stand on a grid of their own.
		auto* Coal=NewObject<UGenesisSave>();
		Coal->Catalog=Catalog; Coal->Era=LastEra;
		auto Set=[&](const char* K){auto& U=Coal->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Coal->NextId++;U.Pos=FVector(U.Id*900.,0,0);};
		Set("Fusion");Set("Miner");Set("Pump");Set("Switch");
		Coal->Units[0].Input={{"Water",32}};Coal->Units[0].Fuel=100000;Coal->Units[1].Ore="Coal";Coal->Units[3].Open=true;
		GXTie(Coal,0,1);GXTie(Coal,0,2);
		for(int I=0;I<Plants;I++)
		{
			Set("CoalGen");
			GXTie(Coal,3,4+I);
			for(int Way:{1,2}){GXTie(Coal,Way,4+I);auto& L=Coal->Links.Last();L.Kind=Way==1?"Belt":"Pipe";L.Length=600;}
		}
		for(int I=0;I<Plants*75/40;I++){Set("Server");GXTie(Coal,3,4+Plants+I);}
		Coal->Validate();Coal->Connect();
		for(int I=0;I<6000;I++)Coal->Simulate(.1f);
		Coal->Units[3].Open=false;Coal->Connect();
		int Lived=0;
		for(;Lived<18000&&(Lived<2||Coal->Units.Last().Live);Lived++){GXToil(Coal,"Server");Coal->Simulate(.1f);}
		UE_LOG(LogTemp,Display,TEXT("GENESIS %d coal plants on one miner and one pump: %d s"),Plants,Lived/10);
		GXExpect((Lived==18000)==(Plants==5),TEXT("a miner and a pump feed five coal plants, not eight"));
	}
}
// Switch, battery and fuse, and machines that pass the power on.
void UGenesisSave::TestBattery()
{
	// Switch and battery: wind 12 kW, two assemblers 20 kW behind a switch, one full battery.
	auto* Net=NewObject<UGenesisSave>();
	Net->Catalog=Catalog; Net->Era=LastEra;
	for(const char* K:{"Windmill","Pole","Battery","Switch","Assembler","Assembler"}){auto& U=Net->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Net->NextId++;}
	GXTie(Net,0,1);GXTie(Net,1,2);GXTie(Net,1,3);GXTie(Net,3,4);GXTie(Net,1,5);
	Net->Units[2].Fuel=100;Net->Units[3].Open=true;
	Net->Validate();Net->Connect();
	for(int I=0;I<100;I++){GXToil(Net);Net->Simulate(.1f);}
	GXExpect(Net->Units[5].Live&&!Net->Units[4].Live&&Net->Units[2].Fuel>115,TEXT("open switch cuts, battery charges"));
	Net->Units[3].Open=false;Net->Connect();
	for(int I=0;I<50;I++){GXToil(Net);Net->Simulate(.1f);}
	GXExpect(Net->Units[4].Live&&Net->Units[5].Live&&Net->Units[2].Fuel<100,TEXT("battery covers the lack"));
	for(int I=0;I<400;I++){GXToil(Net);Net->Simulate(.1f);}
	GXExpect(Net->Units[4].Tripped&&!Net->Units[5].Live,TEXT("flat battery, fuse goes"));
	{
		// More is asked for than the battery can give, and no generator: nothing runs, so nothing is taken out of it either.
		auto* Weak=NewObject<UGenesisSave>();
		Weak->Catalog=Catalog;Weak->Era=LastEra;
		for(const char* K:{"Battery","Pole","Assembler","Assembler","Assembler","Assembler","Assembler","Assembler","Assembler","Assembler"}){auto& U=Weak->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Weak->NextId++;}
		for(int I:{0,2,3,4,5,6,7,8,9})GXTie(Weak,1,I);
		Weak->Units[0].Fuel=1000;Weak->Validate();Weak->Connect();
		for(int I=0;I<100;I++){GXToil(Weak);Weak->Simulate(.1f);}
		GXExpect(!Weak->Units[2].Live&&Weak->Units[0].Fuel==1000,TEXT("a battery that is too weak keeps its charge"));
	}
	GXExpect(Net->Wires(Net->Units[1].Id)==4&&Sockets("Pole")==4,TEXT("wires counted"));
	// Without a pole: the wind generator feeds the first machine, that one the next.
	auto* Row=NewObject<UGenesisSave>();
	Row->Catalog=Catalog; Row->Era=LastEra;
	for(const char* K:{"Windmill","Press","Pump"}){auto& U=Row->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Row->NextId++;U.Pos=FVector(U.Id*500.,0,0);}
	GXTie(Row,0,1);GXTie(Row,1,2);
	Row->Validate();Row->Connect();
	for(int I=0;I<20;I++)Row->Simulate(.1f);
	GXExpect(Sockets("Press")==2&&Row->Units[1].Live&&Row->Units[2].Live,TEXT("a machine passes the power on"));
}
// An old save finds its era, and everything can be reached in its era.
void UGenesisSave::TestEras()
{
	auto* Old=NewObject<UGenesisSave>();
	Old->Milestones={"Rope","Axe","Bench","Pick","Kiln","Ingot"};Old->Migrate();
	GXExpect(Old->Era==3&&WWStacks::Count(Old->Made,"Axe")>0,TEXT("old save finds its era"));
	// Everything the last era needs can be traced back to something a bed, a plant or a pump gives.
	TSet<FName> Have;
	for(const auto& D:Catalog->Entries)if(D.Group=="Raw"&&(D.Machine.IsNone()||D.Feed.IsEmpty()))Have.Add(D.Item);
	for(const auto& D:Catalog->Entries)if((D.Group=="Build"||D.Group=="Alt")&&D.Cost.IsEmpty()&&D.Machine.IsNone())Have.Add(D.Item); // costs nothing: the story gives it, or the game sets it
	for(int32 E=0;E<=LastEra+1;E++)for(int32 Pass=0;Pass<9;Pass++)for(const auto& D:Catalog->Entries)
	{
		if(D.Era>E||Have.Contains(D.Item))continue;
		auto All=[&](const TArray<FWWStack>& V){for(const auto& F:V)if(!Have.Contains(F.Item)&&!(E<2&&(F.Item=="Copper"||F.Item=="Cable")))return false;return !V.IsEmpty();}; // before the age of copper there is what lies in the plane's bag
		if(((D.Group!="Raw"&&D.Group!="Part")&&All(D.Cost)&&(D.Requires.IsNone()||Have.Contains(D.Requires)))||(!D.Machine.IsNone()&&Have.Contains(D.Machine)&&All(D.Feed)))Have.Add(D.Item);
		else if(Pass==8&&!Loose(D.Item)){++GXFails;UE_LOG(LogTemp,Error,TEXT("GENESIS TEST %s cannot be reached in era %d"),*D.Item.ToString(),E);}
	}
}
// What belts and pipes carry, and how wind generators stand in each other's way.
void UGenesisSave::TestBelts()
{
	// How much each kind of belt really carries in a minute, and what height does to a pipe.
	for(const char* K:{"Belt","Belt2","Belt3"})
	{
		auto* Line=NewObject<UGenesisSave>();
		Line->Catalog=Catalog;
		for(int I=0;I<2;I++){auto& U=Line->Units.AddDefaulted_GetRef();U.Kind="Chest";U.Id=Line->NextId++;}
		auto& L=Line->Links.AddDefaulted_GetRef();L.From=1;L.To=2;L.Kind=FName(K);L.Length=900;
		if(!Line->Validate()){++GXFails;UE_LOG(LogTemp,Error,TEXT("GENESIS TEST no %s in the catalog"),*FString(K));continue;}
		Line->Connect();
		for(int I=0;I<900;I++){Line->Units[0].Input.Reset();Line->Units[0].Input.Add({"Stone",50});Line->Units[1].Input.Reset();if(I==300)Line->OrderFrom[0]=0;Line->Simulate(.1f);if(I>=300)Line->OrderFrom[0]+=Amount(Line->Units[1].Input);}
		UE_LOG(LogTemp,Display,TEXT("GENESIS %s carries %d a minute of %.0f"),*FString(K),Line->OrderFrom[0],PerMinute(L));
		GXExpect(FMath::Abs(Line->OrderFrom[0]-PerMinute(L))<=PerMinute(L)*.06f,TEXT("a belt carries what it says"));
	}
	{
		// Water: a pump gives half a unit a second through a pipe that settles nearly empty; nothing climbs 24 m without a
		// booster; two tanks come to stand at one level; and not a unit is lost.
		auto* Wet=NewObject<UGenesisSave>();
		Wet->Catalog=Catalog;Wet->Era=LastEra;
		auto Put1=[&](const char* K,double Z){auto& U=Wet->Units.AddDefaulted_GetRef();U.Kind=FName(K);U.Id=Wet->NextId++;U.Pos=FVector(U.Id*900.,0,Z);};
		auto Lay=[&](int A,int B,const char* K="Pipe"){auto& L=Wet->Links.AddDefaulted_GetRef();L.From=Wet->Units[A].Id;L.To=Wet->Units[B].Id;L.Kind=FName(K);L.Length=1500;};
		Put1("FuelGen",0);Put1("Pump",0);Put1("Tank",0);Put1("Pump",0);Put1("Tank",2400);Put1("Booster",0);Put1("Tank",2400);Put1("Pump",0);Put1("Tank",0);Put1("Tank",0);
		for(int I:{1,3,5,7})Lay(0,I,"Wire");
		Lay(1,2);Lay(3,4);Lay(7,5);Lay(5,6);Lay(9,8);
		auto& U=Wet->Units;
		U[0].Input={{"Fuel",32}};U[8].Input={{"Oil",300}};
		GXExpect(Wet->Validate(),TEXT("the kinds of the water test"));Wet->Connect();
		for(int I=0;I<2400;I++)Wet->Simulate(.1f);
		auto Holds=[&](int I){return Amount(U[I].Input);};
		UE_LOG(LogTemp,Display,TEXT("GENESIS water: level %d, high %d, boosted %d, pipe %.1f of %.0f at %.0f a minute, tanks %d and %d"),Holds(2),Holds(4),Holds(6),Wet->Links[4].Fill,Volume(Wet->Links[4]),Wet->Links[4].Rate,Holds(8),Holds(9));
		GXExpect(Holds(2)>=100&&Holds(2)<=121,TEXT("a pipe carries what the pump gives"));
		GXExpect(Holds(4)==0&&Wet->Links[5].Weak,TEXT("water does not climb 24 m by itself"));
		GXExpect(Holds(6)>=80,TEXT("a booster lifts it"));
		GXExpect(FMath::Abs(Holds(8)-Holds(9))<=70&&Holds(9)>100,TEXT("two tanks come to one level"));
		GXExpect(Holds(8)+Holds(9)+FMath::RoundToInt(Wet->Links[8].Fill)==300,TEXT("nothing leaks"));
		GXExpect(!Wet->Accepts(U[8],"Water")&&Wet->Accepts(U[8],"Oil"),TEXT("two liquids do not mix"));
	}
	auto* Farm=NewObject<UGenesisSave>();
	Farm->Catalog=Catalog;
	for(int I=0;I<3;I++){auto& U=Farm->Units.AddDefaulted_GetRef();U.Kind="Windmill";U.Id=Farm->NextId++;U.Pos=FVector(I<2?I*600:9000,0,0);}
	Farm->Units[0].Upgrade=true;
	Farm->Validate();Farm->Connect();Farm->Simulate(.1f);
	GXExpect(Farm->Units[0].Calm<1&&Farm->Units[2].Calm==1&&Farm->Units[0].Supply<12&&Farm->Grids[Farm->Units[2].Circuit].Firm==0,TEXT("turbines shade each other, wind is never firm"));
	GXExpect(Farm->Grids[Farm->Units[2].Circuit].Makers==1,TEXT("a grid knows its generators"));
	GXExpect(Farm->Units[0].Mark==2&&!Farm->Units[0].Upgrade,TEXT("an old second mark is kept"));
}
void UGenesisSave::Test()
{
	GXFails=0;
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
	GXExpect(Sim->Validate(),TEXT("catalog"));
	TestTorn();
	Sim->Connect();
	auto& Gen=Sim->Units[0];
	auto& Chest=Sim->Units[4];
	for(int I=0;I<70;I++) Sim->Simulate(.1f);
	GXExpect(!Sim->Units[1].Live&&Sim->Units[1].Progress==0,TEXT("no power"));
	Gen.Input.Add({"Leaf",10});
	for(int I=0;I<24;I++)Sim->Simulate(.1f);
	GXExpect(Sim->Links[1].Load.Num()==1&&Sim->Links[1].Load[0].Item=="IronOre",TEXT("in flight"));
	if(Sim->Links[1].Load.IsEmpty()){UE_LOG(LogTemp,Display,TEXT("GENESIS TEST FAIL"));return;}
	Gen.Fuel=0;Gen.Input.Reset();
	float At=Sim->Links[1].Load[0].At;
	Sim->Simulate(.1f);
	GXExpect(Sim->Links[1].Load[0].At==At,TEXT("blackout"));
	TArray<uint8> Bytes;
	UGameplayStatics::SaveGameToMemory(Sim,Bytes);
	auto* Read=Cast<UGenesisSave>(UGameplayStatics::LoadGameFromMemory(Bytes));
	GXExpect(Read && Read->Links.Num()==6 && Read->Links[1].Load.Num()==1 && Read->Links[1].Load[0].At==At && Read->Links[1].Load[0].Item=="IronOre",TEXT("round trip"));
	Gen.Input.Add({"Wood",40});
	Chest.Input.Add({"Stone",ChestRoom});
	for(int I=0;I<430;I++)Sim->Simulate(.1f);
	GXExpect(WWStacks::Count(Sim->Units[3].Output,"Plate")>0&&Amount(Chest.Input)==ChestRoom&&Sim->Links[5].Load.Num()==3,TEXT("backpressure, belt full"));
	FGXUnit Fire; Fire.Kind="Campfire"; Fire.Id=Sim->NextId++; Fire.Input.Add({"Branch",1});
	Sim->Units.Add(Fire); Sim->Connect();
	Sim->Simulate(.1f);
	GXExpect(Sim->Units.Last().Live&&Sim->Units.Last().Input.IsEmpty(),TEXT("fire lit"));
	for(int I=0;I<int(BurnSeconds("Branch")*10)+5;I++)Sim->Simulate(.1f);
	GXExpect(!Sim->Units.Last().Live,TEXT("fire out"));
	Sim->Units.Last().Input.Add({"Branch",1});Sim->Units.Last().Rained=true;
	for(int I=0;I<int(BurnSeconds("Branch")*4);I++)Sim->Simulate(.1f);
	const bool bBurns=Sim->Units.Last().Live;
	for(int I=0;I<int(BurnSeconds("Branch"))+5;I++)Sim->Simulate(.1f);
	GXExpect(bBurns&&!Sim->Units.Last().Live,TEXT("hard rain does not put a fire out, it burns down twice as fast"));
	Sim->Units.Pop(); Sim->Connect();
	TestKiln(Sim);
	int Before=Amount(Sim->Units[3].Output);
	Chest.Input.Reset();
	for(int I=0;I<25;I++)Sim->Simulate(.1f);
	GXExpect(Amount(Chest.Input)>0&&Amount(Sim->Units[3].Output)<=Before,TEXT("unblock"));
	TestSorter();
	TestFood();
	TestDry();
	TestWays();
	TestParts();
	TestWater();
	TestAir();
	TestGifts();
	TestRest();
	TestPlants();
	TestBattery();
	TestEras();
	for (auto& U:Sim->Units) U.Mark=3;
	GXToil(Sim);Sim->Simulate(.1f);
	GXExpect(Gen.Tripped && !Gen.Live,TEXT("overload"));
	TestBelts();
	for(int Count:{100,1000})
	{
		while(Sim->Units.Num()<Count)AddChain();
		Sim->Connect();
		for(auto& U:Sim->Units)if(U.Kind=="Bio")U.Fuel=6000;
		double Start=FPlatformTime::Seconds();
		for(int I=0;I<300;I++)Sim->Simulate(.1f);
		UE_LOG(LogTemp,Display,TEXT("GENESIS %d units %.3f ms per step"),Count,(FPlatformTime::Seconds()-Start)*1000/300);
	}
	UE_LOG(LogTemp,Display,TEXT("GENESIS TEST %s"),GXFails?TEXT("FAIL"):TEXT("PASS"));
}

// Whatever the player does with his goods, in whatever order: nothing is lost, nothing doubled, nothing holds more than it may. The functions are the game's own (pack.py).
#include "session.h"
#include "WWDiary.h"
#include <fstream>
#include <random>
#include <sstream>
#define private public
#include "cut.inl"
#undef private

FWWStep::FWWStep(const TCHAR*) {}
FWWStep::~FWWStep() {}
USaveGame* WWCopy(USaveGame* From) {return From;} // nothing is saved here
using FSum=std::map<FName,int32>;
static TArray<FWWStack> Stacks(const std::string& In)
{
	TArray<FWWStack> Out;
	std::istringstream Words(In);
	for (std::string One;Words>>One;) {const size_t Star=One.find('*');Out.Add({FName(One.substr(Star+1).c_str()),std::stoi(One.substr(0,Star))});}
	return Out;
}
static bool operator==(const FWWStack& A,const FWWStack& B) {return A.Item==B.Item&&A.Count==B.Count;}
static void Into(FSum& Out,const TArray<FWWStack>& In) {for (const auto& T:In) Out[T.Item]+=T.Count;}
static FSum All(const UGenesisSession& G)
{
	FSum Out;
	Into(Out,G.C->Inventory->GetStacks());
	for (const auto& U:G.S->Units) {Into(Out,U.Input);Into(Out,U.Output);}
	for (const auto& U:G.S->Drops) Into(Out,U.Output);
	return Out;
}
static FString Told(const FSum& Was,const FSum& Is) // what is different
{
	FString Out;
	FSum Both=Was;Both.insert(Is.begin(),Is.end());
	for (const auto& [K,N]:Both) {const int32 A=Was.count(K)?Was.at(K):0,B=Is.count(K)?Is.at(K):0;if (A!=B) Out+=K.ToString()+FString::Printf(" %d -> %d  ",A,B);}
	return Out;
}
static UGenesisSession* World(UGenesisCatalog* Book,int32 Era)
{
	auto* G=new UGenesisSession;
	G->S=NewObject<UGenesisSave>();G->S->Catalog=Book;G->S->Era=Era;G->S->Validate();G->S->Connect();
	G->Stove=new FGXStove(*G);
	return G;
}
// The slots a pack takes, counted here a second time: forty of one thing to a slot.
static int32 Laid(const TArray<FWWStack>& Of) {int32 N=0;for (const auto& T:Of) N+=(T.Count+39)/40;return N;}
static int32 Hand(UGenesisCatalog* Book,int32 Seed) // how many of its deeds changed something
{
	std::mt19937 Any(Seed);
	auto Roll=[&](int32 Most){return int32(Any()%uint32(FMath::Max(1,Most)));};
	auto* G=World(Book,Roll(UGenesisSave::LastEra+1));
	auto &S=G->S;auto* C=G->C;
	TArray<FName> Things;
	for (const auto& D:Book->Entries) if (D.Group=="Raw"||D.Group=="Part"||D.Group=="Craft") Things.Add(D.Item);
	const TArray<FName> Common={"Wood","Branch","Leaf","Fiber","Coal","CopperOre","IronOre","Sand","Stone","Rope","Ingot","Copper","Meat","Fish","Berry","Roast"};
	auto Thing=[&]{return Roll(3)?Common[Roll(Common.Num())]:Things[Roll(Things.Num())];};
	for (const char* K:{"Chest","Kiln","Bench","Campfire","Smelter","Chest","Container","Burner","Bio"}) if (S->Def(K)) G->AddUnit(K,FVector(Roll(700)-350,Roll(700)-350,0),0);
	for (auto& U:S->Units) if (UGenesisSave::Crate(U.Kind)) for (int32 I=Roll(9);I>0;I--) {int32 Lie=0;for (const auto& X:U.Input) Lie+=X.Count;if (const int32 Goes=FMath::Min(1+Roll(120),UGenesisSave::Capacity(U.Kind)-Lie);Goes>0) WWStacks::Add(U.Input,Thing(),Goes);}
	for (int32 I=0;I<8;I++) {const FName K=Thing();if (const int32 N=FMath::Min(G->RoomFor(K),1+Roll(90));N>0) C->Inventory->Add(K,N);}
	C->Inventory->Add("Axe",1);if (Roll(2)) S->Held="Axe";
	TArray<int32> Windows;
	for (const auto& U:S->Units) if (UGenesisSave::Crate(U.Kind)||UGenesisSession::Melting(U.Kind)) Windows.Add(U.Id);
	int32 Deeds=0;
	for (int32 T=0;T<400;T++)
	{
		GFrameCounter++;
		if (!Roll(12)) C->At=FVector(Roll(1400)-700,Roll(1400)-700,0);
		if (!Roll(3)) {G->ClosePackMenu();G->ChestOpen=Roll(4)?Windows[Roll(Windows.Num())]:0;C->bPack=G->ChestOpen!=0;}
		if (!Roll(9)) {G->Action=0;G->Pending=NAME_None;}
		S->Food=float(Roll(100));C->Health=float(20+Roll(80));
		const FSum Was=All(*G);
		const auto Bag=C->Inventory->GetStacks();
		const int32 Bore=G->PackUsed(),What=Roll(19);
		int32 Given=0; // what nobody asked for goes in even where there is no room
		FSum Due=Was; // what there has to be afterwards
		FString Did;
		const auto* Open=G->ChestHere();
		bool bExact=true;
		if (What<4&&Open) {const FName K=Roll(4)||Open->Input.IsEmpty()?Thing():Open->Input[Roll(Open->Input.Num())].Item;const int32 N=(Roll(2)?1:-1)*(Roll(5)?1+Roll(90):MAX_int32);G->ChestMove(K,N);Did=FString::Printf("moves %d %s, %s",N,*K.ToString(),*Open->Kind.ToString());}
		else if (What==4&&Open) {const bool bIn=Roll(2)!=0;G->ChestAll(bIn);Did=bIn?"lays all in":"takes all";}
		else if (What==5&&Open&&UGenesisSession::Melting(Open->Kind)) {const auto L=G->KilnChoices(*Open);if (L.Num()) {const int32 I=L[Roll(L.Num())];G->KilnPick(I);Did="chooses "+Book->Entries[I].Item.ToString();}}
		else if (What==6&&Open) {const int32 I=Roll(9);if (Roll(3)) G->Stove->Click(I,Roll(2)!=0);else if (Roll(3)) G->Stove->Wheel(I,Roll(2)!=0);else G->Stove->TakeBack();Did="feeds the kiln";}
		else if (What<10)
		{
			const bool bChest=Open&&Roll(2);
			const auto& From=bChest?(Open->Output.Num()&&Roll(2)?Open->Output:Open->Input):C->Inventory->GetStacks();
			if (From.IsEmpty()) continue;
			const FName K=From[Roll(From.Num())].Item;
			G->OpenPackMenu(K,bChest,FVector2D(),1+Roll(200),!Roll(6));
			const auto Rows=G->PackMenuRows();
			const int32 Row=Rows[Roll(Rows.Num())],N=G->PackMenuN;
			const auto* Dish=UGenesisSession::MealOf(K);
			Did=FString::Printf("menu %d on %d %s",Row,N,*K.ToString());
			G->PackMenuDo(Row);
			if (Row==MenuDestroy) Due[K]-=N;
			else if (Row==MenuEat) {const int32 Left=C->Inventory->CountOf(K),Had=WWStacks::Count(Bag,K);if (Had-Left<0||Had-Left>(Dish->Health<0?1:N)) {UE_LOG(LogTemp,Error,"%s: %d were there, %d are left",*Did,Had,Left);}Due[K]-=Had-Left;}
			if (Row!=MenuBin&&!G->PackMenu.IsNone()) {UE_LOG(LogTemp,Error,"%s: the menu is still open",*Did);}
		}
		else if (What==10&&Bag.Num()) {const int32 A=Roll(Bag.Num()),B=Roll(Bag.Num()+3);G->MovePack(A,B);Did=FString::Printf("moves cell %d to %d",A,B);if (C->Inventory->GetStacks().Num()!=Bag.Num()) {UE_LOG(LogTemp,Error,"%s: another number of cells",*Did);}}
		else if (What<13)
		{
			const auto& D=Book->Entries[Roll(Book->Entries.Num())];
			if (D.Group!="Craft"||!S->Knows(D)) continue; // no other stands in the window
			const bool bCan=G->CanMake(D),bKiln=D.Requires=="Kiln"&&G->KilnHere(),bRests=G->Action<=0;
			const auto Price=G->Stove->Price(D);
			const FString Asks=G->WhyNot(D);
			G->Make(D);Did="makes "+D.Item.ToString();
			if (bCan!=Asks.IsEmpty()) {UE_LOG(LogTemp,Error,"%s: it can be made: %d, and what is said is \"%s\"",*Did,int(bCan),*Asks);}
			if (bCan&&bRests&&!bKiln&&All(*G)!=Was) {for (const auto& P:Price) Due[P.Item]-=P.Count;Due[D.Item]++;}
		}
		else if (What==13) {TArray<FGXUnit*> Fires;for (auto& U:S->Units) if (FGXStove::Feeds(U.Kind)) Fires.Add(&U);if (Fires.IsEmpty()) continue;auto& U=*Fires[Roll(Fires.Num())];const bool bReady=G->Stove->Ready(U),bRaw=C->Inventory->CountOf("Meat")+C->Inventory->CountOf("Fish")>0;const int32 Went=G->Stove->Quick(U);Did=FString::Printf("feeds %s, %d went",*U.Kind.ToString(),Went);if (bReady!=(Went>0)&&!(U.Kind=="Campfire"&&bRaw)) {UE_LOG(LogTemp,Error,"%s: and it was said to be ready: %d",*Did,int(bReady));}if (!Went) G->Stove->Tell(U);}
		else if (What==14) {for (auto& U:S->Units) if (U.Output.Num()&&!Roll(3)) {G->Unload(U.Output);Did="unloads "+U.Kind.ToString();}}
		else if (What==15&&S->Drops.Num()) {const int32 I=Roll(S->Drops.Num());G->Unload(S->Drops[I].Output);if (S->Drops[I].Output.IsEmpty()) S->Drops.RemoveAt(I);Did="takes a heap up";}
		else if (What==17) // a tree, a truck, a machine that is taken down: all of it goes in or nothing
		{
			TArray<FWWStack> Gives;for (int32 I=1+Roll(4);I>0;I--) Gives.Add({Thing(),1+Roll(60)});
			TArray<FWWStack> After=Bag;for (const auto& T1:Gives) WWStacks::Add(After,T1.Item,T1.Count);
			const int32 Sum=Laid(After);
			const bool bGoes=Sum<=G->PackRoom()||Sum<=Bore;
			const bool bSays=G->FitsAll(Gives);Did="is given what fits";
			if (bSays!=bGoes) {UE_LOG(LogTemp,Error,"%d slots in use, %d with it: it fits %d, he says %d",Bore,Sum,int(bGoes),int(bSays));}
			if (bSays) for (const auto& T1:Gives) {G->Stow(T1.Item,T1.Count);Due[T1.Item]+=T1.Count;}
		}
		else if (What==18&&!Roll(4)) {const FName K=Thing();Given=1+Roll(30);G->Stow(K,Given);Due[K]+=Given;Did=FString::Printf("is given %d %s, room or not",Given,*K.ToString());}
		else {for (int32 I=Roll(600);I>0;I--) S->Simulate(.1f);Did="waits";bExact=false;}
		if (Did.IsEmpty()) continue;
		const FSum Is=All(*G);
		Deeds+=Is!=Was||!std::equal(Bag.begin(),Bag.end(),C->Inventory->GetStacks().begin(),C->Inventory->GetStacks().end());
		auto Wrong=[&](const FString& Why){UE_LOG(LogTemp,Error,"hand %d, deed %d (%s): %s",Seed,T,*Did,*Why);};
		if (bExact) if (const FString Off=Told(Due,Is);!Off.IsEmpty()) Wrong(Off);
		if (G->PackUsed()>FMath::Max(G->PackRoom(),Bore+(Given+39)/40)) Wrong(FString::Printf("%d slots in use of %d",G->PackUsed(),G->PackRoom()));
		{
			// What the window shows is what he has: no slot with more than forty, none empty, and nothing missing.
			TArray<FWWStack> Shown;const auto& Now=C->Inventory->GetStacks();const auto Slots=G->PackSlots();
			for (const auto& X:Slots) {if (X.Count<1||(X.Count>40&&!G->bEndless)||!Now.IsValidIndex(X.Stack)) {Wrong("a slot that cannot be");break;}WWStacks::Add(Shown,Now[X.Stack].Item,X.Count);}
			for (const auto& X:Now) if (WWStacks::Count(Shown,X.Item)!=X.Count) Wrong("the slots do not show all of it");
			if (!G->bEndless&&(Slots.Num()!=Laid(Now)||G->PackUsed()!=Laid(Now))) Wrong("the slots are counted wrong");
		}
		if (!S->Held.IsNone()&&C->Inventory->CountOf(S->Held)<=0) Wrong("the hand holds what he does not have");
		auto Whole=[&](const TArray<FWWStack>& In,const FString& Where){for (int32 I=0;I<In.Num();I++) {if (In[I].Count<=0||In[I].Item.IsNone()) Wrong(Where+": an empty stack");for (int32 J=0;J<I;J++) if (In[I].Item==In[J].Item) Wrong(Where+": the same thing twice");}};
		Whole(C->Inventory->GetStacks(),"pack");
		for (const auto& U:S->Units)
		{
			Whole(U.Input,U.Kind.ToString());Whole(U.Output,U.Kind.ToString());
			int32 N=0;for (const auto& X:U.Input) N+=X.Count;
			if (UGenesisSave::Crate(U.Kind)&&N>UGenesisSave::Capacity(U.Kind)) Wrong("a chest is overfull");
			if (U.Kind=="Kiln")
			{
				int32 Ores=0;for (const auto& X:U.Input) if (G->KilnRole(X.Item)==0) {Ores++;if (X.Count>UGenesisSave::SmeltMost*G->KilnMakes(X.Item)->Cost[0].Count) Wrong("too much ore in the kiln");}else if (G->KilnRole(X.Item)<0) Wrong("what is that in the kiln: "+X.Item.ToString());
				if (Ores>1) Wrong("two ores in the kiln");
			}
			if (U.Kind=="Smelter") for (const auto& X:U.Input) if (X.Count>40||!G->KilnUses(U,X.Item)) Wrong("what is that in the smelter: "+X.Item.ToString());
		}
		if (GWrong>12) return Deeds;
	}
	return Deeds;
}
int main(int N,char** V)
{
	auto* Book=NewObject<UGenesisCatalog>();
	std::ifstream File(V[1]);
	for (std::string Line;std::getline(File,Line);)
	{
		std::vector<std::string> C(1);
		for (char One:Line) if (One=='\t') C.emplace_back();else C.back()+=One;
		FGenesisDef D;
		D.Item=FName(C[0].c_str());D.Title=C[1];D.English=C[2];D.Turkish=C[3];D.Group=FName(C[4].c_str());D.Cost=Stacks(C[5]);D.Requires=FName(C[6].c_str());
		D.Power=std::stof(C[7]);D.Seconds=std::stof(C[8]);D.Era=std::stoi(C[9]);D.Machine=FName(C[10].c_str());D.Feed=Stacks(C[11]);D.Time=std::stof(C[12]);D.Gives=FName(C[13].c_str());D.Page=std::stoi(C[14]);
		Book->Entries.Add(D);
	}
	const int32 First=N>3?std::stoi(V[3]):1;
	if (World(Book,3)->KilnTest()) {std::printf("WRONG the kiln's own test\n");GWrong++;}
	const int32 Many=N>2?std::stoi(V[2]):150;
	int32 Deeds=0;
	for (int32 I=First;I<First+Many&&GWrong<=12;I++) Deeds+=Hand(Book,I);
	std::printf("%d hands, 400 deeds each, %d of them moved something\n",Many,Deeds);
	std::printf(GWrong?"%d WRONG\n":"nothing is lost, doubled or overfull\n",GWrong);
	return GWrong>0;
}

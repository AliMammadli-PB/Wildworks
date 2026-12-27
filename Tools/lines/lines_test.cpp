// A builder who knows no better: sets, plans, feeds, joins, ends, cuts and takes down whatever is at hand, in any order. The functions are the game's own (lines.py).
#include "site.h"
#include "WWDiary.h"
#include <fstream>
#include <random>
#include <sstream>
static int32 GXSum(const TArray<FWWStack>& In) {int32 N=0;for (const auto& T:In) N+=T.Count;return N;}
static float GXShare(const FGXSite& P,const FGenesisDef* D) {return D?float(GXSum(P.Given))/FMath::Max(1,GXSum(D->Cost)):0;}
#include "cut.inl"

FWWStep::FWWStep(const TCHAR*) {}
FWWStep::~FWWStep() {}
USaveGame* WWCopy(USaveGame* From) {return From;} // nothing is saved here
using FSum=std::map<FName,int32>;
static bool operator==(const FWWStack& A,const FWWStack& B) {return A.Item==B.Item&&A.Count==B.Count;}
static TArray<FWWStack> Stacks(const std::string& In)
{
	TArray<FWWStack> Out;
	std::istringstream Words(In);
	for (std::string One;Words>>One;) {const size_t Star=One.find('*');Out.Add({FName(One.substr(Star+1).c_str()),std::stoi(One.substr(0,Star))});}
	return Out;
}
static void Into(FSum& Out,const TArray<FWWStack>& In,int32 Times=1) {for (const auto& T:In) Out[T.Item]+=T.Count*Times;}
// All there is: what lies loose, and what stands and runs at the price it gives back.
static FSum All(const UGenesisSession& G)
{
	FSum Out;
	const auto& S=*G.S;
	Into(Out,G.C->Inventory->GetStacks());
	for (const auto& U:S.Units) {Into(Out,U.Input);Into(Out,U.Output);Into(Out,S.Def(U.Kind)?S.Def(U.Kind)->Cost:TArray<FWWStack>());}
	for (const auto& U:S.Drops) Into(Out,U.Output);
	for (const auto& P:S.Sites) Into(Out,P.Given);
	for (const auto& L:S.Links) {Into(Out,S.Def(L.Kind)->Cost,1+L.Via.Num());for (const auto& X:L.Load) Out[X.Item]++;}
	return Out;
}
static FString Told(const FSum& Was,const FSum& Is)
{
	FString Out;
	FSum Both=Was;Both.insert(Is.begin(),Is.end());
	for (const auto& [K,N]:Both) {const int32 A=Was.count(K)?Was.at(K):0,B=Is.count(K)?Is.at(K):0;if (A!=B) Out+=K.ToString()+FString::Printf(" %d -> %d  ",A,B);}
	return Out;
}
// Everything a refused click may not touch, in words.
static FString Look(const UGenesisSession& G)
{
	FString Out;
	const auto& S=*G.S;
	auto List=[&](const TArray<FWWStack>& In){for (const auto& T:In) Out+=FString::Printf("%d ",T.Count)+T.Item.ToString()+",";};
	List(G.C->Inventory->GetStacks());
	for (const auto& U:S.Units) {Out+=FString::Printf("|%d ",U.Id)+U.Kind.ToString()+"="+U.Recipe.ToString()+":";List(U.Input);Out+=">";List(U.Output);}
	for (const auto& P:S.Sites) {Out+=FString::Printf("|plan %d ",P.U.Id);List(P.Given);}
	for (const auto& L:S.Links) Out+=FString::Printf("|%d-%d %d/%d v%d l%d ",L.From,L.To,L.Out,L.In,L.Via.Num(),L.Load.Num())+L.Kind.ToString();
	Out+=FString::Printf("|drops %d",S.Drops.Num());
	return Out;
}
static int32 Builder(UGenesisCatalog* Book,int32 Seed,TMap<FName,int32>& Deeds)
{
	std::mt19937 Any(Seed);
	auto Roll=[&](int32 Most){return int32(Any()%uint32(FMath::Max(1,Most)));};
	auto* G=new UGenesisSession;
	auto* C=G->C;
	auto& S=G->S;S=NewObject<UGenesisSave>();S->Catalog=Book;S->Era=UGenesisSave::LastEra;S->Validate();S->Connect();
	const TArray<FName> Kinds={"Chest","Miner","Smelter","Press","Assembler","Splitter","Merger","Sorter","Pole","Container","Platform","Floor","Base","Tank","Pump","CoalGen","CableTower","DronePort","Refinery","Synth","Lamp","Bench","Booster","TruckStop"};
	const TArray<FName> Lines={"Belt","Belt","Belt","Belt2","Belt3","Pipe","Wire","Ropeway","Air"};
	const TArray<FName> Goods={"IronOre","CopperOre","Ingot","Copper","Plate","Wood","Coal","Water"};
	int32 Done=0;
	bool bPoor=false;
	// What a builder needs is brought to him, so that he is rich nearly always.
	auto Bring=[&](const TArray<FWWStack>& Cost,int32 Times){for (const auto& T:Cost) if (const int32 Short=T.Count*Times-G->Has(T.Item);Short>0) G->Stow(T.Item,Short);};
	for (int32 T=0;T<300;T++)
	{
		GFrameCounter++;
		if (!Roll(6)) C->At=FVector(Roll(6000)-3000,Roll(6000)-3000,0);
		bPoor=!Roll(6);
		G->bMet=!Roll(5);G->Room=Roll(5)?100:10;G->Toast="";G->Said=0;
		const int32 What=Roll(13);
		FString Did;
		FSum Was;
		FString Before;
		bool bLink=false;
		auto Mark=[&]{Was=All(*G);Before=Look(*G);G->Toast="";}; // what was said on the way there is not said of this click
		if (What<3) // sets something, or its plan
		{
			G->Building=Kinds[Roll(Kinds.Num())];
			const auto* D=S->Def(G->Building);
			if (!D) {UE_LOG(LogTemp,Error,"%s is in no catalogue",*G->Building.ToString());return 0;}
			if (!bPoor&&Roll(3)) Bring(D->Cost,1);
			G->Placement=FVector(Roll(8000)-4000,Roll(8000)-4000,0);G->Yaw=float(90*Roll(4));G->Support=0;G->Valid=Roll(8)!=0;G->Plot=-1;G->Unit=-1;G->CutLink=-1;
			if (!Roll(4)) {TArray<int32> Low;G->EachPiece([&](const FGXUnit& U){if (U.Kind=="Platform") Low.Add(U.Id);});if (Low.Num()) G->Support=Low[Roll(Low.Num())];}
			G->DraftOrNot();
			Mark();
			const int32 Stood=S->Units.Num()+S->Sites.Num();
			G->Place();Did=(G->bDraft?"plans ":"sets ")+G->Building.ToString();
			if (S->Units.Num()+S->Sites.Num()!=Stood+(G->Valid?1:0)) {UE_LOG(LogTemp,Error,"%s: %d stood, now %d",*Did,Stood,S->Units.Num()+S->Sites.Num());}
			if (!G->Valid&&Look(*G)!=Before) {UE_LOG(LogTemp,Error,"%s: it did not fit, and something is another",*Did);}
		}
		else if (What<4&&S->Sites.Num()) // a piece into a plan
		{
			G->Plot=Roll(S->Sites.Num());G->Unit=-1;
			const auto* D=S->Def(S->Sites[G->Plot].U.Kind);
			if (!bPoor) Bring(D->Cost,1);
			Mark();
			int32 Went=0;
			for (int32 I=Roll(60);I>=0&&G->PlotFeed(Roll(2)!=0,true);I--) Went++;
			Did=FString::Printf("feeds a plan of %s, %d pieces",*D->Item.ToString(),Went);
		}
		else if (What<8&&S->Units.Num()>1) // leads a line, with posts, to another or to an end in the open
		{
			bLink=true;
			G->Building=Lines[Roll(Lines.Num())];
			const auto& D=*S->Def(G->Building);
			const bool bLaid=UGenesisSave::Laid(G->Building);
			G->Unlead();G->Plot=-1;G->CutLink=-1;G->Ports.Reset();G->PortHot=-1;G->bBend=G->bBendEnd=false;
			auto Aim=[&](int32 I)
			{
				G->Unit=I;G->Ports.Reset();G->PortHot=-1;
				if (bLaid&&Roll(2)) {const bool bOut=Roll(2)!=0;const auto Ways=G->Doors(S->Units[I],bOut,G->Building=="Pipe");if (Ways.Num()) {G->Ports.Add({I,bOut,Ways[Roll(Ways.Num())],S->Units[I].Pos,FVector(1,0,0),true,true});G->PortHot=0;}}
			};
			const bool bRope=G->Building=="Ropeway"||G->Building=="Air";
			TArray<int32> Of;for (int32 I=0;I<S->Units.Num();I++) if (!bRope||S->Units[I].Kind==(G->Building=="Air"?"DronePort":"CableTower")||!Roll(9)) Of.Add(I);
			if (Of.Num()<2) continue;
			const int32 First=Of[Roll(Of.Num())];
			const int32 FirstId=S->Units[First].Id;
			Aim(First);G->Place();
			if (G->StartId!=FirstId) {if (G->StartId) {UE_LOG(LogTemp,Error,"it begins at another thing");}continue;}
			const int32 Posts=bLaid&&Roll(3)?Roll(4):0;
			for (int32 I=0;I<Posts;I++)
			{
				G->bBend=true;G->bBendEnd=false;G->PortHot=-1;G->BendAt=S->Units[First].Pos+FVector(300*(I+1),Roll(300),62);G->BendTurn=float(Roll(360)-180);G->BeltForm=Roll(3);
				G->Led=UGenesisSession::FGXLed();G->Led.Longs={300};
				G->Place();
			}
			if (G->BeltPosts.Num()!=Posts) {UE_LOG(LogTemp,Error,"%d posts were set, there are %d",Posts,G->BeltPosts.Num());}
			if (!bPoor) Bring(D.Cost,2+Posts);
			if (Posts&&UGenesisSave::IsBelt(G->Building)&&!Roll(3)) // it ends on its last post
			{
				G->bBendEnd=true;G->Led=UGenesisSession::FGXLed();G->Led.bOk=true;G->Led.bOut=G->StartOut;G->Led.Longs={300};if (G->bMet) G->Led.Met="in the way";
				FGXLay Lay;for (int32 I=0;I+1<Posts;I++) {Lay.Via.Add(G->BeltPosts[I]);Lay.Turn.Add(G->BeltTurns[I]);}Lay.Forms=G->BeltForms;
				if (!G->StartOut) Lay.Flip();
				G->Led.Lay=Lay;
				Mark();
				G->Place();Did="ends "+G->Building.ToString()+" in the open";
			}
			else
			{
				G->bBend=false;
				Aim(Of[Roll(Of.Num())]);
				const FString To=S->Units[G->Unit].Kind.ToString();
				Mark();
				G->Place();Did="leads "+G->Building.ToString()+" from "+(S->Index.Contains(FirstId)?S->Units[S->Index[FirstId]].Kind.ToString():FString("gone"))+" to "+To;
			}
		}
		else if (What==8&&S->Links.Num()) // a splitter into a belt
		{
			const int32 I=Roll(S->Links.Num());
			if (!UGenesisSave::IsBelt(S->Links[I].Kind)||S->Links[I].Length<300) continue;
			G->Building=Roll(2)?"Splitter":"Merger";G->CutLink=I;G->CutAt=150+Roll(int32(S->Links[I].Length)-299);G->Valid=true;G->bDraft=false;G->Plot=-1;G->Unit=-1;
			{const auto& V=G->Lines[I];int32 J=1;while (J+1<V.Path.Num()&&V.Along[J]<G->CutAt) J++;G->Placement=V.Path[J-1]+(V.Path[J]-V.Path[J-1])*((G->CutAt-V.Along[J-1])/FMath::Max(1.f,V.Along[J]-V.Along[J-1]));}
			if (!bPoor) {Bring(S->Def(G->Building)->Cost,1);Bring(S->Def(S->Links[I].Kind)->Cost,3);}
			Mark();
			G->Place();Did="cuts a belt";
			G->CutLink=-1;
		}
		else if (What<11) // takes down
		{
			G->Plot=G->Unit=G->Link=-1;
			const int32 Of=Roll(3);
			if (Of==0&&S->Sites.Num()) {G->Plot=Roll(S->Sites.Num());Did="takes a plan away";}
			else if (Of==1&&S->Links.Num()) {G->Link=Roll(S->Links.Num());Did="takes "+S->Links[G->Link].Kind.ToString()+" down";}
			else if (S->Units.Num()&&!Roll(2)) {G->Unit=Roll(S->Units.Num());Did="takes "+S->Units[G->Unit].Kind.ToString()+" down";}
			else continue;
			Mark();
			const bool bValve=G->Unit>=0&&UGenesisSave::Valve(S->Units[G->Unit].Kind);
			if (bValve) {auto& U=S->Units[G->Unit];Into(Was,U.Input,-1);Into(Was,U.Output,-1);if (G->Bears(U.Id)) {Into(Was,U.Input);Into(Was,U.Output);}}
			const int32 Bore=G->PackUsed();const FString Stands=Look(*G);
			if (Roll(2)) G->Remove();
			else if (!G->TakesBack()) {Did+=", and there is no room for it";if (Look(*G)!=Stands||G->PackUsed()!=Bore) {UE_LOG(LogTemp,Error,"%s: something is another",*Did);}}
			else {G->Remove();if (G->PackUsed()>FMath::Max(Bore,G->PackRoom())) {UE_LOG(LogTemp,Error,"%s: the pack holds %d of %d",*Did,G->PackUsed(),G->PackRoom());}}
		}
		else if (What==11) // several at once, from afar
		{
			G->Doomed.Reset();G->WreckAim={};
			for (int32 I=1+Roll(12);I>0;I--)
			{
				UGenesisSession::FGXDoomed X;const int32 Of=Roll(3);
				if (Of==0&&S->Sites.Num()) {const auto& P=S->Sites[Roll(S->Sites.Num())];X.bPlan=true;X.Id=P.U.Id;X.Kind=P.U.Kind;}
				else if (Of==1&&S->Links.Num()) X=GXDoomedLink(S->Links[Roll(S->Links.Num())]);
				else if (S->Units.Num()) {const auto& U=S->Units[Roll(S->Units.Num())];if (UGenesisSave::Valve(U.Kind)||UGenesisSave::Loose(U.Kind)) continue;X.Id=U.Id;X.Kind=U.Kind;}
				if (!X.Kind.IsNone()&&!G->Doomed.ContainsByPredicate([&](const UGenesisSession::FGXDoomed& Y){return GXSameDoom(X,Y);})) G->Doomed.Add(X);
			}
			if (G->Doomed.IsEmpty()) continue;
			Mark();
			const int32 Bore=G->PackUsed(),Stood=S->Units.Num()+S->Sites.Num()+S->Links.Num(),Gone=G->WreckNow();
			Did=FString::Printf("wrecks %d of %d",Gone,G->Doomed.Num());
			if (G->PackUsed()>FMath::Max(Bore,G->PackRoom())) {UE_LOG(LogTemp,Error,"%s: the pack holds %d of %d",*Did,G->PackUsed(),G->PackRoom());}
			if (!Gone&&Stood!=S->Units.Num()+S->Sites.Num()+S->Links.Num()) {UE_LOG(LogTemp,Error,"%s, and yet something went",*Did);}
		}
		else // the factory runs, and things get onto the belts
		{
			for (auto& L:S->Links) if (UGenesisSave::IsBelt(L.Kind)&&L.Length>100&&Roll(2)) {FGXCargo X;X.Item=Goods[Roll(6)];X.At=L.Load.IsEmpty()?float(Roll(int32(L.Length))):FMath::Max(0.f,L.Load.Last().At-40-Roll(100));L.Load.Add(X);}
			for (auto& U:S->Units) if (UGenesisSave::Crate(U.Kind)&&!Roll(4)) {if (GXSum(U.Input)<100) WWStacks::Add(U.Input,Goods[Roll(7)],1+Roll(20));}
			for (int32 I=Roll(40);I>0;I--) S->Simulate(.1f);
			for (int32 I=C->Inventory->GetStacks().Num()-1;I>=0;I--) if (Roll(3)) {const auto X=C->Inventory->GetStacks()[I];C->Inventory->Add(X.Item,-X.Count);}
			S->Drops.Reset();
			continue;
		}
		if (Did.IsEmpty()) continue;
		Done++;
		Deeds.FindOrAdd(FName(Did.IsEmpty()?"":std::string(*Did).substr(0,std::string(*Did).find(' ')).c_str()))++;
		auto Wrong=[&](const FString& Why){UE_LOG(LogTemp,Error,"builder %d, deed %d (%s; said \"%s\"): %s",Seed,T,*Did,*G->Toast,*Why);};
		if (const FString Off=Told(Was,All(*G));!Off.IsEmpty()) Wrong(Off);
		if (bLink&&G->Toast.Len()&&!G->Toast.Contains("ends here")&&Look(*G)!=Before) Wrong("refused, and something is another:\n"+Before+"\n"+Look(*G));
		if (bLink&&!G->Toast.Len()&&Look(*G)==Before) {if (G->StartId) Wrong("nothing was done and nothing was said");}
		if (G->Bodies.Num()!=S->Units.Num()||G->Lines.Num()!=S->Links.Num()||G->SiteBodies.Num()!=S->Sites.Num()) Wrong("not every thing has its one body");
		for (int32 I=0;I<S->Units.Num();I++) if (G->Bodies[I].Body->bGone) Wrong("it stands, and its body is gone");
		for (const auto& U:S->Units)
		{
			if (UGenesisSave::Loose(U.Kind)) {int32 N=0;for (const auto& L:S->Links) N+=(L.From==U.Id)+(L.To==U.Id);if (N!=1) Wrong(FString::Printf("an open end with %d belts",N));}
			if (U.Parent>0&&!G->PieceOf(U.Parent)) Wrong(U.Kind.ToString()+" stands on nothing");
		}
		for (const auto& P:S->Sites) if (P.U.Parent>0&&!G->PieceOf(P.U.Parent)) Wrong("a plan stands on nothing");
		for (int32 I=0;I<S->Links.Num();I++)
		{
			const auto& L=S->Links[I];
			if (!S->Index.Contains(L.From)||!S->Index.Contains(L.To)||L.From==L.To) {Wrong("a line without its two ends");continue;}
			if (L.Kind=="Wire") continue;
			if (UGenesisSave::Laid(L.Kind)) for (int32 J=0;J<I;J++) {const auto& M=S->Links[J];if (UGenesisSave::Laid(M.Kind)&&((M.From==L.From&&M.Out==L.Out)||(M.To==L.To&&M.In==L.In))) Wrong("two lines on one gate of "+S->Units[S->Index[M.From==L.From&&M.Out==L.Out?L.From:L.To]].Kind.ToString());}
			for (int32 J=0;J<L.Load.Num();J++) if (L.Load[J].At<-.5f||L.Load[J].At>L.Length+.5f) Wrong(FString::Printf("a thing rides at %.0f of %.0f",L.Load[J].At,L.Length));
		}
		if (GWrong>12) return Done;
	}
	return Done;
}
// The big house gives back many slots of things. It stays while there is no room for all of them; a chest with more than a pack holds stays always.
static void House(UGenesisCatalog* Book)
{
	for (int32 Era=1;Era<4;Era++) for (int32 Way=0;Way<2;Way++) for (bool bPlan:{false,true})
	{
		auto* G=new UGenesisSession;auto& S=G->S;auto* Bag=G->C->Inventory;
		S=NewObject<UGenesisSave>();S->Catalog=Book;S->Era=Era;S->Validate();S->Connect();
		auto Expect=[&](bool bGood,const char* What){if (!bGood) {UE_LOG(LogTemp,Error,"the house, age %d, %s, %s: %s (said \"%s\")",Era,bPlan?"a full plan":"built",Way?"from afar":"by the key",What,*G->Toast);}};
		auto Stand=[&](FName K)
		{
			if (!bPlan) {G->AddUnit(K,FVector(),0,0,0,true);return;}
			G->AddSite(K,FVector(),0,0);S->Sites.Last().Given=S->Def(K)->Cost;
		};
		auto Left=[&]{return S->Units.Num()+S->Sites.Num();};
		auto Try=[&]
		{
			G->Unit=G->Plot=G->Link=-1;G->Toast="";G->Doomed.Reset();G->WreckAim={};
			if (Way) {auto& X=G->WreckAim;X.bPlan=bPlan;X.Kind=bPlan?S->Sites[0].U.Kind:S->Units[0].Kind;X.Id=bPlan?S->Sites[0].U.Id:S->Units[0].Id;G->WreckNow();}
			else {(bPlan?G->Plot:G->Unit)=0;if (G->TakesBack()) G->Remove();}
		};
		int32 Price=0;for (const auto& T:S->Def("PlayerHouse")->Cost) Price+=T.Count;
		const int32 Room=G->PackRoom(),Takes=UGenesisSession::SlotsOf(S->Def("PlayerHouse")->Cost),Most=(Room-Takes)*40;
		Expect(Takes<Room,"an empty pack has room for it");
		Stand("PlayerHouse");
		Bag->SetStacks({{"Clay",Most+1}});
		const auto Was=All(*G);
		Try();Expect(Left()==1&&G->Carried()==Most+1&&Told(Was,All(*G)).IsEmpty(),"one slot too few: it stays");
		Bag->SetStacks({{"Clay",Most}});
		Try();Expect(Left()==0&&G->Carried()==Price+Most&&G->PackUsed()==Room&&S->Drops.IsEmpty(),"just enough slots: it goes, and all of it is there");
		if (bPlan) continue;
		Bag->SetStacks({});Stand("Chest");S->Units[0].Input={{"Stone",Room*40+1}};
		Try();Expect(Left()==1&&G->Carried()==0&&G->Toast.Contains("room"),"a chest with more than a pack stays");
	}
}
// What all the plans together still ask for, with what lies in them already taken off.
static void Plans(UGenesisCatalog* Book)
{
	auto* G=new UGenesisSession;auto& S=G->S;
	S=NewObject<UGenesisSave>();S->Catalog=Book;S->Era=3;S->Validate();S->Connect();
	auto Expect=[&](bool bGood,const char* What){if (!bGood) {UE_LOG(LogTemp,Error,"the plans: %s",What);}};
	Expect(G->PlansLack().IsEmpty(),"none, nothing is asked");
	TArray<FWWStack> Due;
	for (const char* K:{"Bench","PlayerHouse","PlayerHouse","Chest"})
	{
		G->AddSite(K,FVector(),0,0);
		for (const auto& T:S->Def(K)->Cost) WWStacks::Add(Due,T.Item,T.Count);
		auto Same=[&]{const auto Is=G->PlansLack();bool bSame=Is.Num()==Due.Num();for (const auto& T:Due) bSame&=WWStacks::Count(Is,T.Item)==T.Count;return bSame;};
		Expect(Same(),"the sum of all that stand");
		S->Sites.Last().Given.Reset();const FWWStack One=S->Def(K)->Cost[0];
		WWStacks::Add(S->Sites.Last().Given,One.Item,One.Count);WWStacks::Add(Due,One.Item,-One.Count);
		Expect(Same(),"without what lies in them already");
	}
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
	House(Book);
	Plans(Book);
	const int32 Many=N>2?std::stoi(V[2]):150,First=N>3?std::stoi(V[3]):1;
	TMap<FName,int32> Deeds;
	int32 Done=0;
	for (int32 I=First;I<First+Many&&GWrong<=12;I++) Done+=Builder(Book,I,Deeds);
	std::printf("%d builders, %d deeds:",Many,Done);
	for (const auto& X:Deeds) std::printf(" %s %d",*X.Key.ToString(),X.Value);
	std::printf(GWrong?"\n%d WRONG\n":"\nnothing is lost or doubled, and what is refused changes nothing\n",GWrong);
	return GWrong>0;
}

// Two tests for the sake of the numbers they write down; neither does anything unless it is asked for.
//   -gxclaytest   six blows of the pickaxe on every bank of clay, and what hangs in the air under its edges
//   -gxscene=1..9  a moment of building laid out for a picture
//   -gxsoundtest  the loudness of game and background to nought and back: does every loop go on?
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "Components/AudioComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Sound/SoundBase.h"
#include "UObject/UObjectIterator.h"

void UGenesisSession::DevClayAndSound()
{
#if !UE_BUILD_SHIPPING
	static bool bClay=FParse::Param(FCommandLine::Get(),TEXT("gxclaytest"));
	static const bool bSound=FParse::Param(FCommandLine::Get(),TEXT("gxsoundtest"));
	const double T=C->GetWorld()->GetTimeSeconds();
	if (bClay&&NoSave&&T>10)
	{
		bClay=false;
		int32 Fail=0,N=0;
		FCollisionQueryParams Bare1(NAME_None,true,C);
		for (const auto& B:ClayBanks) if (B.IsValid()) Bare1.AddIgnoredActor(B.Get());
		for (const auto& I:Items) if (I.Model.IsValid()) Bare1.AddIgnoredActor(I.Model.Get());
		for (const auto& Weak:ClayBanks) if (auto* B=Weak.Get())
		{
			const FVector P=B->GetActorLocation();
			FCollisionQueryParams Q(NAME_None,true);
			double High=-1e9;int32 Open=0,Rims=0;
			for (int32 A=0;A<24;A++)
			{
				const FVector Way=FRotator(0,15.f*A,0).Vector();
				for (double R=420;R>20;R-=4)
				{
					FHitResult Rim,Floor,Wall;
					const FVector At=P+Way*R;
					if (!B->Mesh->LineTraceComponent(Rim,At+FVector(0,0,400),At-FVector(0,0,400),Q)) continue;
					Rims++;
					if (!C->GetWorld()->LineTraceSingleByChannel(Floor,At+FVector(0,0,400),At-FVector(0,0,900),ECC_WorldStatic,Bare1)) break;
					const double Up=Rim.ImpactPoint.Z-Floor.ImpactPoint.Z;
					High=FMath::Max(High,Up);
					// Seen from outside, two centimetres over the ground: is there clay, or can one look under it?
					const FVector Low(At.X,At.Y,Floor.ImpactPoint.Z+2);
					if (Up>4&&!B->Mesh->LineTraceComponent(Wall,Low+Way*30,Low-Way*40,Q)) Open++;
					break;
				}
			}
			const int32 Had=C->Inventory->CountOf("Clay");int32 Blows=0;
			while (!B->bSpent&&Blows<20) {if (!B->Hit(C->Inventory,EWWTool::Pickaxe,P+FVector(200,0,150),P)) break;Blows++;}
			const int32 Got=C->Inventory->CountOf("Clay")-Had;
			const bool bGood=Blows==6&&Got==12&&Open==0;Fail+=!bGood;
			UE_LOG(LogTemp,Display,TEXT("GENESIS CLAY %s: bank %d at %s, size %.2f, %d blows, %d clay, its edge at most %.0f cm over the ground, open under it on %d of %d sides"),bGood?TEXT("ok"):TEXT("FAIL"),N++,*P.ToCompactString(),B->GetActorScale3D().X,Blows,Got,High,Open,Rims);
		}
		UE_LOG(LogTemp,Display,TEXT("GENESIS CLAY TEST %s: %d banks, %d wrong"),Fail||!N?TEXT("FAIL"):TEXT("PASS"),N,Fail);
	}
	// -gxscene=N: a moment of building laid out to be photographed, never saved.
	static int32 Scene=[]{int32 V=0;FParse::Value(FCommandLine::Get(),TEXT("gxscene="),V);return V;}();
	if (Scene&&NoSave&&T>6)
	{
		const int32 N=Scene;Scene=0;
		const FVector Here=C->GetActorLocation();
		auto Stand=[&](FVector At,FVector To)
		{
			At=Land(At);C->SetActorLocation(At+FVector(0,0,105));
			if (auto* PC=C->GetController()) PC->SetControlRotation((To-At-FVector(0,0,165)).Rotation());
		};
		auto Put=[&](FName K,double X,double Y,float Turn=0){AddUnit(K,Land(Here+FVector(X,Y,0)),Turn);return S->Units.Num()-1;};
		auto Hand=[&](FName K){C->bBuild=true;Select(K);};
		if (N==1) // plans, with an empty pack
		{
			bEndless=false;C->Inventory->SetStacks({{"Stone",3}});
			AddSite("Bench",Land(Here+FVector(520,-330,0)),20,0);AddSite("Chest",Land(Here+FVector(430,320,0)),-15,0);
			S->Era=UGenesisSave::LastEra;Sort();
			Stand(Here,Land(Here+FVector(560,0,0)));Hand("Kiln");
		}
		if (N==2||N==3) // a belt in the hand: over a post into a container, or straight through a smelter
		{
			S->Era=UGenesisSave::LastEra;Sort();
			const int32 Mine=Put("Miner",0,0);S->Units[Mine].Ore="IronOre";const int32 Id=S->Units[Mine].Id;
			const int32 End=N==2?Put("Container",1000,750,90):Put("Chest",1150,0);
			if (N==3) Put("Smelter",600,0);
			FVector Way;const FVector Mouth=Gate(S->Units[End],false,0,Way);
			Hand("Belt");StartId=Id;StartGate=0;StartOut=true;
			if (N==2) {BeltPosts.Add(Land(Here+FVector(620,0,0))+FVector(0,0,62));BeltTurns.Add(45);BeltForms.Add(0);}
			Stand(N==2?Mouth+Way.GetSafeNormal2D()*620+FVector(-260,0,0):Here+FVector(780,-620,0),Mouth);
			UE_LOG(LogTemp,Display,TEXT("GENESIS SCENE mouth %s, its way %s"),*Mouth.ToCompactString(),*Way.ToCompactString());
		}
		if (N==4||N==5) // the kiln's window, lit and cold
		{
			S->Era=FMath::Max(S->Era,3);Sort();
			const int32 At=Put("Kiln",330,0,180),Id=S->Units[At].Id;
			S->Units[At].Input={{"CopperOre",24}};if (N==4) S->Units[At].Input.Add({"Wood",12});
			S->Units[At].Output={{"CopperIngot",3}};
			C->Inventory->SetStacks({{"CopperOre",40},{"IronOre",12},{"Wood",30},{"Coal",18}});
			S->Connect();for (int32 I=0;I<30;I++) S->Simulate(.1f);
			Stand(Here,Land(Here+FVector(330,0,0))+FVector(0,0,60));OpenChest(Id);
		}
		if (N==6||N==7) // the bed of rock nearest to where he was stood, bare or with the big miner on it
		{
			const FGXLode* Bed=nullptr;
			for (const auto& L:Lodes) if (!Bed||FVector::Dist2D(L.Seat,Here)<FVector::Dist2D(Bed->Seat,Here)) Bed=&L;
			if (Bed)
			{
				const FVector Seat=Bed->Seat;const FName Item=Bed->Item;
				if (N==7) {AddUnit("Miner",Seat,0,0,0,true);S->Units.Last().Ore=Item;const int32 Mine=S->Units.Last().Id;AddUnit("Windmill",Land(Seat+FVector(-200,1500,0)),0);AddLink(S->Units.Last().Id,Mine,"Wire");}
				Stand(Seat+FVector(N==7?820:560,N==7?-820:-560,0),Seat+FVector(0,0,N==7?150:0));
				UE_LOG(LogTemp,Display,TEXT("GENESIS SCENE bed of %s at %s"),*Item.ToString(),*Seat.ToCompactString());
			}
		}
		if (N==8) // a floor, with the grass round it
		{
			const FVector At=Land(Here+FVector(450,0,0))+FVector(0,0,30);
			AddUnit("Base",At,0);AddUnit("Base",At+FVector(300,0,0),0);
			Stand(Here,At+FVector(120,0,0));
		}
		if (N==9) // a fire on the nearest shrub
		{
			FVector Best=FVector::ZeroVector;double Near1=1e12;
			for (const auto& Weak:Thicket) if (auto* M=Weak.Get()) for (int32 I=0;I<M->GetInstanceCount();I++)
			{
				FTransform At;M->GetInstanceTransform(I,At,true);
				if (const double D2=FVector::DistSquared2D(At.GetLocation(),Here);D2<Near1) {Near1=D2;Best=At.GetLocation();}
			}
			UE_LOG(LogTemp,Display,TEXT("GENESIS SCENE shrub at %s, %.0f cm away"),*Best.ToCompactString(),FMath::Sqrt(Near1));
			if (Near1<1e11) {AddUnit("Campfire",Land(Best),0);S->Units.Last().Input.Add({"Wood",8});Stand(Best+FVector(-300,-120,0),Land(Best)+FVector(0,0,30));}
		}
	}
	if (!bSound||!NoSave) return;
	static int32 Step=0;static TSet<FString> Before;
	static float Was[2]={1,1};
	auto* Set=UWWUserSettings::Get();
	auto Playing=[&](const TCHAR* When)
	{
		TSet<FString> Out;
		for (TObjectIterator<UAudioComponent> A;A;++A)
			if (A->GetWorld()==C->GetWorld()&&A->IsPlaying()&&A->Sound&&A->Sound->IsLooping()) {Out.Add(A->GetName()+TEXT(" ")+A->Sound->GetName());UE_LOG(LogTemp,Display,TEXT("GENESIS SOUND %s: %s at %.4f"),When,*A->Sound->GetName(),A->VolumeMultiplier);}
		return Out;
	};
	FApp::SetVolumeMultiplier(0); // nobody has to hear it
	if (Step==0&&T>8)
	{
		int32 Bad=0;
		for (const TCHAR* Bar:{TEXT("Volume"),TEXT("Game sounds"),TEXT("Background: nature"),TEXT("Music"),TEXT("Voices: radio, friends"),TEXT("Ali's voice")})
		{
			const auto* Row=WWSettingRows().FindByPredicate([Bar](const FWWSettingRow& R){return R.Label==Bar;});
			if (!Row||!Row->Set) {Bad++;continue;}
			const float Had=Row->Get();
			for (float F:{0.f,.5f,1.f}) {Row->Set(F);Bad+=!FMath::IsNearlyEqual(Row->Get(),F,.03f);}
			Row->Set(Had);
		}
		UE_LOG(LogTemp,Display,TEXT("GENESIS SOUND bars %s: %d wrong"),Bad?TEXT("FAIL"):TEXT("ok"),Bad);
		Step=1;AddUnit("Campfire",Land(C->GetActorLocation()+FVector(300,0,0)),0);S->Units.Last().Input.Add({"Wood",20});
	}
	else if (Step==1&&T>18) {Step=2;Before=Playing(TEXT("before"));Was[0]=Set->EffectVolume;Was[1]=Set->NatureVolume;Set->EffectVolume=Set->NatureVolume=0;Set->Loud();}
	else if (Step==2&&T>24) {Step=3;Playing(TEXT("at nought"));Set->EffectVolume=Was[0];Set->NatureVolume=Was[1];Set->Loud();}
	else if (Step==3&&T>30)
	{
		Step=4;const auto After=Playing(TEXT("after"));int32 Lost=0;
		for (const FString& One:Before) if (!After.Contains(One)) {Lost++;UE_LOG(LogTemp,Display,TEXT("GENESIS SOUND FAIL: %s did not come back"),*One);}
		UE_LOG(LogTemp,Display,TEXT("GENESIS SOUND TEST %s: %d loops before, %d after, %d lost"),Lost||Before.IsEmpty()?TEXT("FAIL"):TEXT("PASS"),Before.Num(),After.Num(),Lost);
	}
#endif
}

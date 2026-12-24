// Two tests for the sake of the numbers they write down; neither does anything unless it is asked for.
//   -gxclaytest   six blows of the pickaxe on every bank of clay, and what hangs in the air under its edges
//   -gxsoundtest  the loudness of game and background to nought and back: does every loop go on?
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWInventoryComponent.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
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

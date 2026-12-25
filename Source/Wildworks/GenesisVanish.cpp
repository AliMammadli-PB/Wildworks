// What he takes down does not blink out, and what he builds does not blink in. Taken down, a thing turns dark and is eaten away from the top to
// the foot, with an edge of glowing copper where it goes, sparks, dust at its foot and a knock. Built, a line of the same light runs up it once.
// The materials keep the time by themselves (M_Undone and M_Made, Tools/air_fx.py): after the first moment it costs no work here.
#include "GenesisSession.h"
#include "WWCharacter.h"
#include "WWResourceNode.h"
#include "WWSettings.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "TimerManager.h"

namespace WWVanish
{
	constexpr float Lasts=.6f;
	constexpr int32 Together=12,Loud=5; // so many come apart at one time, the rest just go; so many of them with sparks, dust and a knock
	constexpr double Far=12000,Near=6000;
	TArray<double> Going; // when each of those that are on their way began

	FBox Reach1(AActor* A)
	{
		FBox Whole(ForceInit);
		if (A) A->ForEachComponent<UStaticMeshComponent>(false,[&](UStaticMeshComponent* M){if (M->IsVisible()&&M->GetStaticMesh()) Whole+=M->Bounds.GetBox();});
		return Whole;
	}
	UMaterialInstanceDynamic* Skin(const TCHAR* Path,UObject* Owner,const FBox& Whole,double Now)
	{
		auto* Base=LoadObject<UMaterialInterface>(nullptr,Path,nullptr,LOAD_NoWarn|LOAD_Quiet);
		if (!Base) return nullptr; // Tools/air_fx.py has not run yet
		auto* M=UMaterialInstanceDynamic::Create(Base,Owner);
		M->SetScalarParameterValue("Born",float(Now));
		M->SetScalarParameterValue("Life",Lasts);
		M->SetScalarParameterValue("Foot",float(Whole.Min.Z));
		M->SetScalarParameterValue("Tall",FMath::Max(20.f,float(Whole.GetSize().Z)));
		return M;
	}
}

// Takes the actors over and destroys them, at once or when they have come apart. True if there was something to see.
bool UGenesisSession::Dissolve(TArrayView<AActor* const> Parts,bool bWood)
{
	using namespace WWVanish;
	UWorld* World=C?C->GetWorld():nullptr;
	FBox Whole(ForceInit);
	for (AActor* A:Parts) if (IsValid(A)) Whole+=Reach1(A);
	const double Now1=World?World->GetTimeSeconds():0;
	Going.RemoveAll([&](double T){return Now1<T||Now1>T+Lasts;}); // a new game begins at nought again
	const bool bShown=World&&Whole.IsValid&&Going.Num()<Together&&FVector::DistSquared(Whole.GetCenter(),C->GetActorLocation())<Far*Far;
	auto* Dark=bShown?Skin(TEXT("/Game/Genesis/M_Undone.M_Undone"),C,Whole,Now1):nullptr; // one for all its parts: they go as one body
	for (AActor* A:Parts)
	{
		if (!IsValid(A)) continue;
		A->SetActorEnableCollision(false); // out of the way at once: what is built next stands here
		if (!Dark) {A->Destroy();continue;}
		A->ForEachComponent<USceneComponent>(false,[&](USceneComponent* Part)
		{
			if (auto* M=Cast<UStaticMeshComponent>(Part)) {for (int32 I=0;I<M->GetNumMaterials();I++) M->SetMaterial(I,Dark);}
			else if (auto* Hums=Cast<UAudioComponent>(Part)) Hums->FadeOut(.2f,0);
			else Part->SetVisibility(false); // its light, and the stain under it
		});
		A->SetLifeSpan(Lasts);
	}
	if (!bShown) return false;
	Going.Add(Now1);
	if (Going.Num()>Loud) return true;
	const FVector Mid=Whole.GetCenter(),Half=Whole.GetExtent();
	const float Broad=FMath::Clamp(float(FMath::Min(Half.X,Half.Y)),12.f,220.f);
	Clatter(bWood?TEXT("impact_wood_medium"):TEXT("impact_generic_light"),bWood?5:3,TEXT("impact_wood_heavy"),5,Mid,.75f,bWood?.95f:.8f,true);
	if (UWWUserSettings::Get()->GetVisualEffectQuality()>0&&FVector::DistSquared(Mid,C->GetActorLocation())<Near*Near)
		WWPuff(C,FVector(Mid.X,Mid.Y,Whole.Min.Z+10),FLinearColor(.3f,.26f,.21f,.13f),FMath::Clamp(Broad/75,.4f,2.2f),3);
	Shed(Mid,Broad*.8f,10,bWood?FLinearColor(.4f,.27f,.15f):FLinearColor(.05f,.05f,.055f),4);
	Shed(Mid,Broad*.7f,12,FLinearColor(1,.5f,.2f),2);
	return true;
}
void UGenesisSession::Vanish(int32 Which)
{
	if (!S->Units.IsValidIndex(Which)||!Bodies.IsValidIndex(Which)) return;
	const auto* D=S->Def(S->Units[Which].Kind);
	const bool bWood=D&&D->Cost.ContainsByPredicate([](const auto& T){return T.Item=="Wood"||T.Item=="Plank"||T.Item=="Branch";});
	auto& V=Bodies[Which];
	AActor* const Parts[]={V.Body.Get(),V.Part.Get(),V.Light.Get()};
	Dissolve(Parts,bWood);
	V.Body.Reset();V.Part.Reset();V.Light.Reset();
}
void UGenesisSession::VanishLink(int32 Which)
{
	if (!Lines.IsValidIndex(Which)) return;
	auto& V=Lines[Which];
	AActor* const Parts[]={V.Body.Get(),V.Part.Get(),V.Light.Get()};
	Dissolve(Parts,false);
	V.Body.Reset();V.Part.Reset();V.Light.Reset();
}
void UGenesisSession::Appear(int32 Which)
{
	using namespace WWVanish;
	UWorld* World=C?C->GetWorld():nullptr;
	if (!World||!Bodies.IsValidIndex(Which)||!Bodies[Which].Body.IsValid()) return;
	AStaticMeshActor* A=Bodies[Which].Body.Get();
	const FBox Whole=Reach1(A);
	if (!Whole.IsValid) return;
	auto* Runs1=Skin(TEXT("/Game/Genesis/M_Made.M_Made"),A,Whole,World->GetTimeSeconds());
	if (!Runs1) return;
	A->ForEachComponent<UStaticMeshComponent>(false,[&](UStaticMeshComponent* M){M->SetOverlayMaterial(Runs1);}); // over its own look, which stays as it is
	FTimerHandle Over;
	World->GetTimerManager().SetTimer(Over,FTimerDelegate::CreateWeakLambda(A,[A,Runs1]
	{
		A->ForEachComponent<UStaticMeshComponent>(false,[&](UStaticMeshComponent* M){if (M->GetOverlayMaterial()==Runs1) M->SetOverlayMaterial(nullptr);});
	}),Lasts+.05f,false);
}

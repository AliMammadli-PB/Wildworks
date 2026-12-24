#include "WWSound.h"
#include "Misc/App.h"

#include "AudioMixerBlueprintLibrary.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Sound/ReverbEffect.h"
#include "Sound/SoundAttenuation.h"
#include "TimerManager.h"
#include "UObject/Package.h"
#include "UObject/StrongObjectPtr.h"

USoundAttenuation* WWReach(EWWReach Reach)
{
	struct FWay { float Full, Fade, Dull, Round; bool bBlocked; }; // full strength up to here, silent this much further, the highest note left at the end, no side of its own closer than this, dulled by what stands between
	static const FWay Ways[] = { { 170.f, 3500.f, 2600.f, 260.f, false }, { 220.f, 14000.f, 1500.f, 90.f, false }, { 900.f, 32000.f, 700.f, 200.f, true }, { 320.f, 5200.f, 1400.f, 420.f, true }, { 170.f, 3600.f, 1100.f, 200.f, false } };
	static TStrongObjectPtr<USoundAttenuation> Made[int32(EWWReach::Count)];
	auto& Mine = Made[int32(Reach)];
	if (Mine) return Mine.Get();
	const FWay& Way = Ways[int32(Reach)];
	Mine.Reset(NewObject<USoundAttenuation>(GetTransientPackage()));
	FSoundAttenuationSettings& S = Mine->Attenuation;
	S.bAttenuate = S.bSpatialize = true;
	S.SpatializationAlgorithm = ESoundSpatializationAlgorithm::SPATIALIZATION_HRTF; // both ears, where the project has a plugin for it; else left and right
	S.AttenuationShape = EAttenuationShape::Sphere;
	S.AttenuationShapeExtents = FVector(Way.Full);
	S.FalloffDistance = Way.Fade;
	S.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
	S.dBAttenuationAtMax = -52.f;
	// At arm's length a sound has no one side: it opens out instead of jumping from ear to ear as the head turns.
	S.NonSpatializedRadiusStart = Way.Round;
	S.NonSpatializedRadiusEnd = Way.Round * .2f;
	// Air and leaves take the high notes first.
	S.bAttenuateWithLPF = true;
	S.LPFRadiusMin = Way.Full * 2.f;
	S.LPFRadiusMax = Way.Full + Way.Fade;
	S.LPFFrequencyAtMin = 20000.f;
	S.LPFFrequencyAtMax = Way.Dull;
	S.bEnableOcclusion = Way.bBlocked;
	S.OcclusionTraceChannel = ECC_Visibility;
	S.OcclusionLowPassFilterFrequency = 3200.f;
	S.OcclusionVolumeAttenuation = .72f;
	S.OcclusionInterpolationTime = .35f;
	S.bUseComplexCollisionForOcclusion = false;
	S.bEnableReverbSend = true;
	S.ReverbSendMethod = EReverbSendMethod::Linear;
	S.ReverbWetLevelMin = Reach == EWWReach::Step ? .06f : .14f;
	S.ReverbWetLevelMax = .6f;
	S.ReverbDistanceMin = Way.Full;
	S.ReverbDistanceMax = FMath::Min(Way.Fade, 9000.f);
	return Mine.Get();
}

void WWSay(const UObject* World, USoundBase* Sound, FVector At, EWWReach Reach, float Volume, float Pitch, USceneComponent* On)
{
	UWorld* W = World ? World->GetWorld() : nullptr;
	if (!Sound || !W) return;
	const APlayerCameraManager* Ear = UGameplayStatics::GetPlayerCameraManager(W, 0);
	const float Late = Ear ? FVector::Dist(Ear->GetCameraLocation(), At) / 34300.f : 0.f;
	auto Go = [W, Sound = TWeakObjectPtr<USoundBase>(Sound), At, Reach, Volume, Pitch, On = TWeakObjectPtr<USceneComponent>(On)]
	{
		if (!Sound.IsValid()) return;
		if (On.IsValid()) UGameplayStatics::SpawnSoundAttached(Sound.Get(), On.Get(), NAME_None, At, EAttachLocation::KeepWorldPosition, false, Volume * WWFx, Pitch, 0.f, WWReach(Reach));
		else UGameplayStatics::SpawnSoundAtLocation(W, Sound.Get(), At, FRotator::ZeroRotator, Volume * WWFx, Pitch, 0.f, WWReach(Reach));
	};
	if (Late < .025f) { Go(); return; }
	FTimerHandle T;
	W->GetTimerManager().SetTimer(T, FTimerDelegate::CreateWeakLambda(W, Go), Late, false);
}

void WWRoom(const UObject* World, bool bRoof)
{
	static TStrongObjectPtr<UReverbEffect> Made[2];
	if (!World || !World->GetWorld()) return;
	auto& Mine = Made[bRoof];
	if (!Mine)
	{
		Mine.Reset(NewObject<UReverbEffect>(GetTransientPackage()));
		UReverbEffect& R = *Mine;
		// Among trunks the first answer comes from some twelve metres off, thin and without high notes, and is gone in a second and a half.
		R.Density = bRoof ? .9f : .35f;
		R.Diffusion = bRoof ? .8f : .55f;
		R.Gain = .3f;
		R.GainHF = bRoof ? .7f : .4f;
		R.DecayTime = bRoof ? .55f : 1.5f;
		R.DecayHFRatio = bRoof ? .7f : .45f;
		R.ReflectionsGain = bRoof ? .35f : .12f;
		R.ReflectionsDelay = bRoof ? .012f : .07f;
		R.LateGain = bRoof ? .9f : .7f;
		R.LateDelay = bRoof ? .015f : .09f;
		R.AirAbsorptionGainHF = .98f;
	}
	UGameplayStatics::DeactivateReverbEffect(World, "Place");
	UGameplayStatics::ActivateReverbEffect(World, Mine.Get(), "Place", 0.f, .55f, 1.5f);
}

void WWListen(const UObject* World)
{
	FString Ask;
	UWorld* W = World ? World->GetWorld() : nullptr;
	if (!W || !FParse::Value(FCommandLine::Get(), TEXT("wwlisten="), Ask, false)) return;
	TArray<FString> Part;
	Ask.ParseIntoArray(Part, TEXT(","));
	if (Part.Num() < 3) return;
	const float From = FMath::Max(.1f, FCString::Atof(*Part[0])), Long = FCString::Atof(*Part[1]);
	const FString Name = Part[2];
	FApp::SetUnfocusedVolumeMultiplier(1.f); // a game with no window in front is silent otherwise
	FTimerHandle A, B;
	W->GetTimerManager().SetTimer(A, FTimerDelegate::CreateWeakLambda(W, [W, Long] { UAudioMixerBlueprintLibrary::StartRecordingOutput(W, Long); }), From, false);
	W->GetTimerManager().SetTimer(B, FTimerDelegate::CreateWeakLambda(W, [W, Name]
	{
		UAudioMixerBlueprintLibrary::StopRecordingOutput(W, EAudioRecordingExportType::WavFile, Name, FString());
		UE_LOG(LogTemp, Display, TEXT("WW listened: %s"), *Name);
	}), From + Long, false);
}

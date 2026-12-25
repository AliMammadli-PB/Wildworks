#include "WWTalk.h"
#include "Components/AudioComponent.h"
#include "HAL/IConsoleManager.h"
#include "Interfaces/VoiceCapture.h"
#include "Interfaces/VoiceCodec.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundWaveProcedural.h"
#include "VoiceModule.h"

static constexpr int32 WWVoiceRate = 16000;

FWWTalk& FWWTalk::Get() { static FWWTalk Only; return Only; }

void FWWTalk::Listen(bool bWanted, float Gain, TFunctionRef<void(TArray<uint8>&)> Out)
{
	const double Now = FPlatformTime::Seconds();
	if (bWanted) Until = Now + .25; // the end of the last word is still said
	if (Now >= Until)
	{
		if (bOn) { Mic->Stop(); bOn = false; Rest.Reset(); }
		if (Now > Until + 5) bDeaf = false; // one may have been plugged in since
		return;
	}
	if (bDeaf) return;
	if (!bOn)
	{
		auto& Voice = FVoiceModule::Get();
		if (!Mic && Voice.IsVoiceEnabled())
		{
			// The key says when somebody speaks, so the engine's own guess stays out of the way.
			for (const TCHAR* Name : { TEXT("voice.MicNoiseGateThreshold"), TEXT("voice.SilenceDetectionThreshold") })
				if (auto* Var = IConsoleManager::Get().FindConsoleVariable(Name)) Var->Set(.005f);
			Mic = Voice.CreateVoiceCapture(FString(), WWVoiceRate, 1);
		}
		if (!Packs && Mic) Packs = Voice.CreateVoiceEncoder(WWVoiceRate, 1, EAudioEncodeHint::VoiceEncode_Voice);
		bOn = Mic && Packs && Mic->Start();
		if (!bOn) { bDeaf = true; Mic.Reset(); return; }
		Packs->Reset();
	}
	uint32 Has = 0;
	if (Mic->GetCaptureState(Has) == EVoiceCaptureState::Ok && Has > 0)
	{
		const int32 Was = Rest.Num();
		uint32 Got = 0;
		Rest.AddUninitialized(Has);
		if (Mic->GetVoiceData(Rest.GetData() + Was, Has, Got) != EVoiceCaptureState::Ok) Got = 0;
		Rest.SetNum(Was + int32(Got & ~1u));
		auto* Sample = reinterpret_cast<int16*>(Rest.GetData() + Was);
		int32 Peak = 0;
		for (uint32 I = 0; I < Got / 2; I++)
		{
			Sample[I] = int16(FMath::Clamp(Sample[I] * Gain, -32000.f, 32000.f));
			Peak = FMath::Max(Peak, FMath::Abs(int32(Sample[I])));
		}
		if (Peak > 900) SpokeAt = Now;
	}
	if (Rest.Num() < WWVoiceRate * 2 / 25) return;
	TArray<uint8> Piece;
	Piece.SetNumUninitialized(8192);
	uint32 Size = Piece.Num();
	const int32 Left = FMath::Clamp(Packs->Encode(Rest.GetData(), Rest.Num(), Piece.GetData(), Size), 0, Rest.Num()); // what does not fill a frame waits for the next piece
	Rest.RemoveAt(0, Rest.Num() - Left);
	if (!Size) return;
	Piece.SetNum(int32(Size));
	Out(Piece);
}

UAudioComponent* FWWTalk::Hear(UObject* World, UAudioComponent* From, const TArray<uint8>& Piece, float Loud, float Side, float Far)
{
	if (!Opens) Opens = FVoiceModule::Get().CreateVoiceDecoder(WWVoiceRate, 1);
	if (!Opens || Piece.IsEmpty() || Piece.Num() > 8192) return From;
	TArray<int16> Said;
	Said.SetNumUninitialized(WWVoiceRate); // a second at most
	uint32 Size = Said.Num() * 2;
	Opens->Decode(Piece.GetData(), Piece.Num(), reinterpret_cast<uint8*>(Said.GetData()), Size);
	const int32 N = FMath::Min(int32(Size / 2), Said.Num());
	if (!N) return From;
	auto* Wave = From ? Cast<USoundWaveProcedural>(From->Sound) : nullptr;
	if (!Wave)
	{
		Wave = NewObject<USoundWaveProcedural>();
		Wave->SetSampleRate(WWVoiceRate);
		Wave->NumChannels = 2;
		Wave->Duration = INDEFINITELY_LOOPING_DURATION;
		Wave->SoundGroup = SOUNDGROUP_Voice;
		From = UGameplayStatics::CreateSound2D(World, Wave, 1.f, 1.f, 0.f, nullptr, false, false);
		if (!From) return nullptr;
		From->bIsUISound = true; // heard while the menu is open too
	}
	if (!From->IsPlaying()) From->Play();

	// Near, it comes from where the friend stands. Far off it comes out of the receiver: a narrow band, a little overdriven, with a breath of noise.
	const float Turn = FMath::Clamp(Side, -1.f, 1.f) * .45f;
	const float ToLeft = Loud * (1 - Far) * FMath::Sqrt(.5f - Turn), ToRight = Loud * (1 - Far) * FMath::Sqrt(.5f + Turn);
	TArray<int16> Two;
	Two.SetNumUninitialized(N * 2);
	for (int32 I = 0; I < N; I++)
	{
		const float A = float(I + 1) / N, X = Said[I] / 32768.f; // from how the last piece ended to how this one is heard: no step between them
		Low += .118f * (X - Low);
		High += .69f * (X - Low - High);
		const float Away = FMath::Lerp(WasFar, Far, A), Speaker = Away * (.42f * FMath::Tanh(3.2f * High) + .006f * FMath::FRandRange(-1.f, 1.f));
		Two[I * 2] = int16(FMath::Clamp(X * FMath::Lerp(WasLeft, ToLeft, A) * 1.4f + Speaker, -1.f, 1.f) * 32000);
		Two[I * 2 + 1] = int16(FMath::Clamp(X * FMath::Lerp(WasRight, ToRight, A) * 1.4f + Speaker, -1.f, 1.f) * 32000);
	}
	WasLeft = ToLeft; WasRight = ToRight; WasFar = Far;

	const int32 Waits = Wave->GetAvailableAudioByteCount(), Second = WWVoiceRate * 4;
	if (Waits > Second * 6 / 10) Wave->ResetAudio(); // the line stood still and gave it all at once: go on from now
	if (!Waits)
	{
		TArray<uint8> Still; // a head start, so that a late piece is not heard as a gap
		Still.SetNumZeroed(Second * 7 / 100 / 4 * 4);
		Wave->QueueAudio(Still.GetData(), Still.Num());
	}
	Wave->QueueAudio(reinterpret_cast<const uint8*>(Two.GetData()), Two.Num() * 2);
	HeardAt = FPlatformTime::Seconds();
	return From;
}

void FWWTalk::Close()
{
	if (Mic) { if (bOn) Mic->Stop(); Mic->Shutdown(); }
	if (Packs) Packs->Destroy();
	if (Opens) Opens->Destroy();
	Mic.Reset(); Packs.Reset(); Opens.Reset(); Rest.Reset();
	bOn = bTest = false;
}

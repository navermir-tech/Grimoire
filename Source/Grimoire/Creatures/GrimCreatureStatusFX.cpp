// 혼란(세이렌 노래 — Q302)의 각 기기 겉모습 · 소리 · 비틀거림 입력. 설계 docs/systems/creatures 「혼란」.
// 임시: 머리 감싸기 애니메이션 대신 몸 숙임 · 흔들림 + 머리 위 점, 웅웅거림은 합성음(make_creature_sounds.py).

#include "Creatures/GrimCreatureStatusFX.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureEffects.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureTags.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/SkinnedMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"
#include "Sound/AudioSettings.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundClass.h"
#include "Sound/SoundMix.h"

namespace GrimCreatureStatusFXLocal // 유니티 빌드에서 다른 파일의 도우미와 부딪히지 않게
{
	const TCHAR* Role(const UWorld* World)
	{
		if (!World)
		{
			return TEXT("?");
		}
		switch (World->GetNetMode())
		{
		case NM_Client: return TEXT("Client");
		case NM_ListenServer: return TEXT("Host");
		case NM_DedicatedServer: return TEXT("Server");
		default: return TEXT("Standalone");
		}
	}

	/** GAS 가 효과 시작 시각에 쓰는 것과 같은 시계(게임 상태가 있으면 서버 월드 초) */
	double ServerNow(const UWorld* World)
	{
		if (!World)
		{
			return 0.0;
		}
		const AGameStateBase* GameState = World->GetGameState();
		return GameState ? GameState->GetServerWorldTimeSeconds() : World->GetTimeSeconds();
	}

	UAbilitySystemComponent* FindASC(const APawn* Pawn)
	{
		return Pawn ? UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(Pawn) : nullptr;
	}
}

bool UGrimCreatureStatusFXSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	return World && World->IsGameWorld() && !IsRunningDedicatedServer() && Super::ShouldCreateSubsystem(Outer);
}

void UGrimCreatureStatusFXSubsystem::Deinitialize()
{
	for (FConfusedFX& FX : Active)
	{
		StopFX(FX);
	}
	Active.Reset();
	SetLocalMuffle(false);
	Super::Deinitialize();
}

TStatId UGrimCreatureStatusFXSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UGrimCreatureStatusFXSubsystem, STATGROUP_Tickables);
}

bool UGrimCreatureStatusFXSubsystem::GetConfusion(const UAbilitySystemComponent* ASC, double ServerNow, FGrimConfusionInfo& Out)
{
	if (!ASC || !ASC->HasMatchingGameplayTag(GrimCreatureTags::Status_Confused))
	{
		return false;
	}
	FGameplayEffectQuery Query;
	Query.EffectDefinition = UGrimCreatureConfuseEffect::StaticClass();
	const FActiveGameplayEffect* Best = nullptr;
	float BestEnd = -1.f;
	for (const FActiveGameplayEffectHandle& Handle : ASC->GetActiveEffects(Query))
	{
		const FActiveGameplayEffect* Effect = ASC->GetActiveGameplayEffect(Handle);
		if (!Effect)
		{
			continue;
		}
		const float End = Effect->StartServerWorldTime + Effect->GetDuration();
		if (!Best || End > BestEnd)
		{
			Best = Effect;
			BestEnd = End;
		}
	}
	if (!Best)
	{
		return false;
	}
	// 씨드 = 효과 레벨(복제됨), 세기 · 주기 = 공통 설정(ini — 어느 기기나 같다)
	const FGrimCreatureBehaviorTuning& Behavior = UGrimCreatureSettings::Get()->Behavior;
	Out.Seed = FMath::RoundToInt(Best->Spec.GetLevel());
	Out.Stagger = FMath::Clamp(Behavior.ConfuseStaggerInput, 0.f, 1.f);
	Out.Period = FMath::Max(0.1f, Behavior.ConfuseStaggerPeriod);
	Out.Elapsed = FMath::Max(0.f, static_cast<float>(ServerNow - Best->StartServerWorldTime));
	Out.Input = GrimCreatureMath::CalcStaggerInput(Out.Seed, Out.Elapsed, Out.Period);
	return true;
}

void UGrimCreatureStatusFXSubsystem::Tick(float DeltaTime)
{
	UWorld* World = GetWorld();
	if (!World || !World->IsGameWorld())
	{
		return;
	}
	const AGameStateBase* GameState = World->GetGameState();
	const double Now = World->GetTimeSeconds();

	// 혼란에 걸린 플레이어 폰 모으기(이 기기에 보이는 모두 — 태그는 Mixed 복제로 모두가 받는다)
	TArray<APawn*, TInlineAllocator<8>> Confused;
	if (GameState)
	{
		for (const APlayerState* PlayerState : GameState->PlayerArray)
		{
			APawn* Pawn = PlayerState ? PlayerState->GetPawn() : nullptr;
			const UAbilitySystemComponent* ASC = GrimCreatureStatusFXLocal::FindASC(Pawn);
			if (ASC && ASC->HasMatchingGameplayTag(GrimCreatureTags::Status_Confused))
			{
				Confused.Add(Pawn);
			}
		}
	}

	// 끝난 것 · 사라진 폰 정리
	for (int32 i = Active.Num() - 1; i >= 0; --i)
	{
		APawn* Pawn = Active[i].Pawn.Get();
		if (!Pawn || !Confused.Contains(Pawn))
		{
			StopFX(Active[i]);
			Active.RemoveAtSwap(i);
		}
	}
	// 새로 걸린 것
	for (APawn* Pawn : Confused)
	{
		if (!Active.ContainsByPredicate([Pawn](const FConfusedFX& FX) { return FX.Pawn.Get() == Pawn; }))
		{
			FConfusedFX& FX = Active.AddDefaulted_GetRef();
			FX.Pawn = Pawn;
			FX.StartTime = Now;
			StartFX(Pawn, FX);
		}
	}
	for (FConfusedFX& FX : Active)
	{
		TickFX(FX, Now);
	}

	// 걸린 본인(로컬 조종): 먹먹함 · 웅웅거림 · 비틀거림 입력
	APlayerController* LocalPC = World->GetFirstPlayerController();
	APawn* LocalPawn = LocalPC && LocalPC->IsLocalController() ? LocalPC->GetPawn() : nullptr;
	FGrimConfusionInfo Info;
	const bool bLocalConfused = LocalPawn && GetConfusion(GrimCreatureStatusFXLocal::FindASC(LocalPawn), GrimCreatureStatusFXLocal::ServerNow(World), Info);
	SetLocalMuffle(bLocalConfused);
	if (bLocalConfused)
	{
		if (Info.Seed != LastLoggedSeed)
		{
			LastLoggedSeed = Info.Seed;
			UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 혼란 시작 %s 씨드=%d 경과 %.2f초 흔들림 %.2f"), GrimCreatureStatusFXLocal::Role(World), *LocalPawn->GetName(), Info.Seed, Info.Elapsed, Info.Stagger);
		}
		LastStaggerInput = Info.Input * Info.Stagger;
		if (!LastStaggerInput.IsNearlyZero())
		{
			// 소유 기기가 더하는 입력 — 이동 예측이 서버로 보내 같은 결과(서버가 밀지 않는다)
			LocalPawn->AddMovementInput(FVector(LastStaggerInput.X, LastStaggerInput.Y, 0.f), 1.f);
		}
	}
	else if (LastLoggedSeed != -1)
	{
		UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 혼란 끝 씨드=%d"), GrimCreatureStatusFXLocal::Role(World), LastLoggedSeed);
		LastLoggedSeed = -1;
		LastStaggerInput = FVector2D::ZeroVector;
	}
}

void UGrimCreatureStatusFXSubsystem::StartFX(APawn* Pawn, FConfusedFX& FX)
{
	FX.VisualSeed = static_cast<int32>(GetTypeHash(Pawn->GetFName()) & 0xffff);
	// 임시 머리 감싸기: 몸(캐릭터 메시)을 숙이고 흔든다 — 애니메이션이 생기면 몽타주로 바꾼다.
	if (const ACharacter* Character = Cast<ACharacter>(Pawn))
	{
		FX.Body = Character->GetMesh();
	}
	if (USceneComponent* Body = FX.Body.Get())
	{
		FX.BodyBaseRotation = Body->GetRelativeRotation();
	}
	if (!FApp::CanEverRender())
	{
		return;
	}
	const FGrimCreatureBehaviorTuning& Behavior = UGrimCreatureSettings::Get()->Behavior;
	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	UMaterialInterface* ShapeMaterial = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	USceneComponent* Root = Pawn->GetRootComponent();
	if (!Sphere || !Root)
	{
		return;
	}
	for (int32 i = 0; i < FMath::Clamp(Behavior.ConfuseDots, 0, 8); ++i)
	{
		UStaticMeshComponent* Dot = NewObject<UStaticMeshComponent>(Pawn);
		Dot->SetupAttachment(Root);
		Dot->SetStaticMesh(Sphere);
		Dot->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Dot->SetGenerateOverlapEvents(false);
		Dot->SetCastShadow(false);
		Dot->SetCanEverAffectNavigation(false);
		Dot->SetRelativeScale3D(FVector(0.09f));
		Dot->RegisterComponent();
		if (UMaterialInstanceDynamic* Material = UMaterialInstanceDynamic::Create(ShapeMaterial ? ShapeMaterial : Dot->GetMaterial(0), Dot))
		{
			Material->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.35f, 0.95f, 0.85f));
			Dot->SetMaterial(0, Material);
		}
		FX.Dots.Add(Dot);
	}
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 혼란 겉모습 시작 %s 점 %d 몸 %s"), GrimCreatureStatusFXLocal::Role(GetWorld()), *Pawn->GetName(), FX.Dots.Num(),
		FX.Body.IsValid() ? *FX.Body->GetName() : TEXT("-"));
}

void UGrimCreatureStatusFXSubsystem::StopFX(FConfusedFX& FX)
{
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 혼란 겉모습 끝 %s"), GrimCreatureStatusFXLocal::Role(GetWorld()), FX.Pawn.IsValid() ? *FX.Pawn->GetName() : TEXT("-"));
	if (USceneComponent* Body = FX.Body.Get())
	{
		Body->SetRelativeRotation(FX.BodyBaseRotation);
	}
	for (const TWeakObjectPtr<UStaticMeshComponent>& Weak : FX.Dots)
	{
		if (UStaticMeshComponent* Dot = Weak.Get())
		{
			Dot->DestroyComponent();
		}
	}
	FX.Dots.Reset();
}

void UGrimCreatureStatusFXSubsystem::TickFX(FConfusedFX& FX, double Now)
{
	const FGrimCreatureBehaviorTuning& Behavior = UGrimCreatureSettings::Get()->Behavior;
	const float Elapsed = static_cast<float>(Now - FX.StartTime);
	const float Phase = (FX.VisualSeed % 97) * 0.21f;
	if (USceneComponent* Body = FX.Body.Get())
	{
		// 부모(캡슐) 공간에서 앞으로 숙이고(머리를 감싸 웅크림) 좌우로 흔든다.
		const float Bow = Behavior.ConfuseBowDegrees * FMath::Min(1.f, Elapsed * 4.f);
		const float Sway = Behavior.ConfuseSwayDegrees * FMath::Sin(UE_TWO_PI * Elapsed / 0.9f + Phase);
		const FQuat Delta = FRotator(-Bow, 0.f, Sway).Quaternion();
		Body->SetRelativeRotation(Delta * FX.BodyBaseRotation.Quaternion());
	}
	const APawn* Pawn = FX.Pawn.Get();
	const UCapsuleComponent* Capsule = Pawn ? Cast<UCapsuleComponent>(Pawn->GetRootComponent()) : nullptr;
	// 점은 머리 뼈 위를 돈다(몸을 숙이면 같이 내려온다). 머리 뼈가 없으면 캡슐 꼭대기 위.
	FVector Center = Pawn ? Pawn->GetActorLocation() + FVector(0.f, 0.f, (Capsule ? Capsule->GetScaledCapsuleHalfHeight() : 90.f) + 12.f) : FVector::ZeroVector;
	if (const USkinnedMeshComponent* Skinned = Cast<USkinnedMeshComponent>(FX.Body.Get()))
	{
		static const FName HeadBone(TEXT("head"));
		if (Skinned->GetBoneIndex(HeadBone) != INDEX_NONE)
		{
			Center = Skinned->GetBoneLocation(HeadBone) + FVector(0.f, 0.f, 30.f);
		}
	}
	const int32 Count = FX.Dots.Num();
	for (int32 i = 0; i < Count; ++i)
	{
		if (UStaticMeshComponent* Dot = FX.Dots[i].Get())
		{
			const float Angle = Elapsed * 4.f + UE_TWO_PI * i / FMath::Max(1, Count) + Phase;
			// 머리(모자)보다 넓게 돈다 — 안쪽이면 머리에 가려 보이지 않는다
			Dot->SetWorldLocation(Center + FVector(FMath::Cos(Angle) * 30.f, FMath::Sin(Angle) * 30.f, 3.f * FMath::Sin(Angle * 2.f)));
		}
	}
}

USoundMix* UGrimCreatureStatusFXSubsystem::GetMuffleMix()
{
	if (MuffleMix)
	{
		return MuffleMix;
	}
	const FGrimCreatureBehaviorTuning& Behavior = UGrimCreatureSettings::Get()->Behavior;
	MuffleMix = NewObject<USoundMix>(this, TEXT("GrimConfuseMuffle"), RF_Transient);
	MuffleMix->FadeInTime = 0.25f;
	MuffleMix->FadeOutTime = 0.6f;
	MuffleMix->Duration = -1.f;
	TArray<USoundClass*, TInlineAllocator<2>> Classes;
	if (USoundClass* Master = LoadObject<USoundClass>(nullptr, TEXT("/Engine/EngineSounds/Master.Master")))
	{
		Classes.Add(Master);
	}
	if (USoundClass* Default = GetDefault<UAudioSettings>()->GetDefaultSoundClass())
	{
		Classes.AddUnique(Default);
	}
	for (USoundClass* SoundClass : Classes)
	{
		FSoundClassAdjuster Adjuster;
		Adjuster.SoundClassObject = SoundClass;
		Adjuster.VolumeAdjuster = Behavior.ConfuseVolumeScale;
		Adjuster.PitchAdjuster = 1.f;
		Adjuster.LowPassFilterFrequency = Behavior.ConfuseLowPassHz;
		Adjuster.bApplyToChildren = true;
		Adjuster.VoiceCenterChannelVolumeAdjuster = 1.f;
		MuffleMix->SoundClassEffects.Add(Adjuster);
	}
	return MuffleMix;
}

void UGrimCreatureStatusFXSubsystem::SetLocalMuffle(bool bOn)
{
	UWorld* World = GetWorld();
	if (!World || bOn == bMixPushed)
	{
		return;
	}
	bMixPushed = bOn;
	if (bOn)
	{
		UGameplayStatics::PushSoundMixModifier(World, GetMuffleMix());
		const TSoftObjectPtr<USoundBase>& HumSound = UGrimCreatureSettings::Get()->Behavior.ConfuseHumSound;
		if (!HumSound.IsNull())
		{
			if (USoundBase* Loaded = HumSound.LoadSynchronous())
			{
				Hum = UGameplayStatics::SpawnSound2D(World, Loaded, 0.8f, 1.f, 0.f, nullptr, false, true);
			}
		}
	}
	else
	{
		if (MuffleMix)
		{
			UGameplayStatics::PopSoundMixModifier(World, MuffleMix);
		}
		if (Hum)
		{
			Hum->Stop();
			Hum = nullptr;
		}
	}
}

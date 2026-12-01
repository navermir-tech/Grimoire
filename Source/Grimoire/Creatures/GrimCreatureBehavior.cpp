// 종 행동 — 맨드레이크(묻힘 · 비명) · 세이렌(공중 유영 · 홀림 노래 · 울음). 스펙 docs/spec/creature-behaviors, 설계 docs/systems/creatures 「종 행동」.
// AGrimCreature 의 멤버 구현을 GrimCreature.cpp 에서 떼어 둔 파일이다.

#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureEffects.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSoundRing.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimCreatureTags.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Creatures/GrimEcosystemSubsystem.h"
#include "Core/GrimAbilitySystemComponent.h"
#include "Core/GrimElementalTypes.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PhysicsVolume.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"
#include "TimerManager.h"

namespace GrimCreatureBehaviorLocal // 유니티 빌드에서 다른 파일의 도우미와 부딪히지 않게
{
	enum ESoundKind : int32
	{
		Scream = 0,
		Song = 1,
		CryKind = 2,
	};

	const TCHAR* Role(const AActor* Actor)
	{
		if (!Actor || !Actor->GetWorld())
		{
			return TEXT("?");
		}
		switch (Actor->GetWorld()->GetNetMode())
		{
		case NM_Client: return TEXT("Client");
		case NM_ListenServer: return TEXT("Host");
		case NM_DedicatedServer: return TEXT("Server");
		default: return TEXT("Server");
		}
	}

	/** 방범 · 노래가 붙잡는 「침입자」 — 야생이고 공격적 종이거나 화난 생물(Q304) */
	bool IsHostileWild(const AGrimCreature* Other)
	{
		if (!Other || Other->IsDead() || Other->GetInstance().IsTamed() || !Other->GetSpecies())
		{
			return false;
		}
		const UGrimCreatureTamingComponent* Taming = Other->GetTaming();
		return Other->GetSpecies()->Temperament == EGrimCreatureTemperament::Aggressive || (Taming && Taming->IsEnraged());
	}
}

bool AGrimCreature::IsHoverSpecies() const
{
	return Species && Species->Hover.bEnabled;
}

void AGrimCreature::InitBehaviorServer()
{
	if (!Species)
	{
		return;
	}
	if (Species->Hover.bEnabled)
	{
		if (UCharacterMovementComponent* Move = GetCharacterMovement())
		{
			// 물 밖에서는 떠서 헤엄치듯(Flying) — 높이는 TickHoverServer 가 지킨다. 멈추면 바로 서게 감속을 준다.
			Move->BrakingDecelerationFlying = 1200.f;
			Move->MaxFlySpeed = Move->MaxWalkSpeed;
			Move->SetMovementMode(MOVE_Flying);
		}
	}
	// 야생 맨드레이크는 묻힌 채 나타난다(접혔다 펼쳐도 다시 묻힘).
	if (Species->Burrow.bEnabled && !Instance.IsTamed())
	{
		SetAIState(EGrimCreatureAIState::Buried);
	}
	UpdateBehaviorTick();
}

void AGrimCreature::UpdateBehaviorTick()
{
	if (!Species)
	{
		return;
	}
	const bool bLocalVisual = GetNetMode() != NM_DedicatedServer;
	const bool bNeed = Species->Hover.bEnabled
		|| (Species->Song.bEnabled && bLocalVisual)
		|| (bLocalVisual && EmergeVisualStart >= 0.0);
	SetActorTickEnabled(bNeed && !Death.bDead);
}

void AGrimCreature::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Species || Death.bDead)
	{
		SetActorTickEnabled(false);
		return;
	}
	if (HasAuthority() && Species->Hover.bEnabled)
	{
		TickHoverServer(DeltaSeconds);
	}
	if (GetNetMode() != NM_DedicatedServer)
	{
		TickBehaviorVisual(DeltaSeconds);
		TickLurePull();
	}
}

// ───────────────────────── 맨드레이크 — 묻힘 · 비명 ─────────────────────────

bool AGrimCreature::IsEmergingServer() const
{
	return GetWorld() && EmergeEndTime > GetWorld()->GetTimeSeconds();
}

void AGrimCreature::WakeFromBurrow(AActor* By)
{
	if (!HasAuthority() || !IsBuried() || Death.bDead || !Species)
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	const float EmergeSeconds = FMath::Max(0.f, Species->Burrow.EmergeSeconds);
	EmergeEndTime = Now + EmergeSeconds;
	if (By)
	{
		Provoke(By);
	}
	SetAIState(EGrimCreatureAIState::Emerging);
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 깨어남 %s seed=%d 깨운 이=%s"), GrimCreatureBehaviorLocal::Role(this),
		*Instance.SpeciesId.ToString(), Instance.Seed, By ? *By->GetName() : TEXT("-"));
	// 나오는 순간 비명(Q210).
	ScreamNow();
	if (EmergeSeconds > 0.f)
	{
		GetWorldTimerManager().SetTimer(EmergeTimer, this, &AGrimCreature::FinishEmerge, EmergeSeconds, false);
	}
	else
	{
		FinishEmerge();
	}
}

void AGrimCreature::FinishEmerge()
{
	EmergeEndTime = -1.0;
	if (AIState == EGrimCreatureAIState::Emerging)
	{
		// 다음 판단에서 겁 많은 종은 깨운 이에게서 달아난다.
		SetAIState(EGrimCreatureAIState::Idle);
	}
}

void AGrimCreature::ScreamNow()
{
	if (!Species)
	{
		return;
	}
	const FGrimCreatureBurrowTuning& Burrow = Species->Burrow;
	const int32 Players = ApplySoundToPlayers(UGrimCreatureStunEffect::StaticClass(), Burrow.ScreamRadius, Burrow.StunSeconds, 1.f, 0.f);
	const int32 Creatures = Burrow.bStunCreatures ? StunCreaturesAround(Burrow.ScreamRadius, Burrow.StunSeconds, false) : 0;
	LastSoundHits = Players + Creatures;
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 비명 %s seed=%d 반경 %.0fcm 기절 %.1f초 — 플레이어 %d · 생물 %d"), GrimCreatureBehaviorLocal::Role(this),
		*Instance.SpeciesId.ToString(), Instance.Seed, Burrow.ScreamRadius, Burrow.StunSeconds, Players, Creatures);
}

void AGrimCreature::Rebury()
{
	if (!HasAuthority() || !Species || !Species->Burrow.bEnabled || Instance.IsTamed() || Death.bDead || IsBuried())
	{
		return;
	}
	ClearProvoker();
	SetAIState(EGrimCreatureAIState::Buried);
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 다시 묻힘 %s seed=%d"), GrimCreatureBehaviorLocal::Role(this), *Instance.SpeciesId.ToString(), Instance.Seed);
}

// ───────────────────────── 기절 · 붙잡힘 ─────────────────────────

void AGrimCreature::StunCreature(float Seconds)
{
	if (!HasAuthority() || Death.bDead || Seconds <= 0.f)
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	StunnedUntil = FMath::Max(StunnedUntil, Now + Seconds);
	if (IsSingingServer())
	{
		CancelSong();
	}
	SetAIState(EGrimCreatureAIState::Stunned);
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 기절 %s seed=%d %.1f초"), GrimCreatureBehaviorLocal::Role(this), *Instance.SpeciesId.ToString(), Instance.Seed, Seconds);
}

bool AGrimCreature::IsStunnedServer() const
{
	return GetWorld() && StunnedUntil > GetWorld()->GetTimeSeconds();
}

int32 AGrimCreature::ApplySoundToPlayers(TSubclassOf<UGameplayEffect> EffectClass, float Radius, float Seconds, float WetScale, float MoveScale)
{
	UWorld* World = GetWorld();
	if (!World || !AbilitySystem || !EffectClass || Radius <= 0.f || Seconds <= 0.f)
	{
		return 0;
	}
	const FGrimCreatureBehaviorTuning& Behavior = UGrimCreatureSettings::Get()->Behavior;
	const FVector Me = GetActorLocation();
	int32 Count = 0;
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		APawn* PlayerPawn = It->Get() ? It->Get()->GetPawn() : nullptr;
		UAbilitySystemComponent* TargetASC = PlayerPawn ? UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(PlayerPawn) : nullptr;
		if (!TargetASC)
		{
			continue;
		}
		const bool bEarsCovered = Behavior.EarsCoveredTag.IsValid() && TargetASC->HasMatchingGameplayTag(Behavior.EarsCoveredTag);
		const float Distance = FVector::Dist(Me, PlayerPawn->GetActorLocation());
		if (!GrimCreatureMath::IsAffectedBySound(Distance, Radius, bEarsCovered))
		{
			continue;
		}
		const bool bWet = Behavior.WetStateTag.IsValid() && UGrimElementalStatics::GetStateIntensity(PlayerPawn, Behavior.WetStateTag) > 0.f;
		const float Duration = GrimCreatureMath::CalcLureSeconds(Seconds, bWet, WetScale);
		FGameplayEffectContextHandle Context = AbilitySystem->MakeEffectContext();
		Context.AddInstigator(this, this);
		Context.AddSourceObject(this);
		const FGameplayEffectSpecHandle Spec = AbilitySystem->MakeOutgoingSpec(EffectClass, 1.f, Context);
		if (!Spec.IsValid())
		{
			continue;
		}
		Spec.Data->SetSetByCallerMagnitude(GrimCreatureEffects::DurationName, Duration);
		Spec.Data->SetSetByCallerMagnitude(GrimCreatureEffects::MoveScaleName, MoveScale);
		AbilitySystem->ApplyGameplayEffectSpecToTarget(*Spec.Data.Get(), TargetASC);
		++Count;
		UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 소리 %s → %s %.1f초%s"), GrimCreatureBehaviorLocal::Role(this), *EffectClass->GetName(),
			*PlayerPawn->GetName(), Duration, bWet ? TEXT(" (젖음)") : TEXT(""));
	}
	return Count;
}

int32 AGrimCreature::StunCreaturesAround(float Radius, float Seconds, bool bOnlyHostile)
{
	const UGrimEcosystemSubsystem* Ecosystem = GetWorld() ? GetWorld()->GetSubsystem<UGrimEcosystemSubsystem>() : nullptr;
	if (!Ecosystem || Radius <= 0.f || Seconds <= 0.f)
	{
		return 0;
	}
	const FVector Me = GetActorLocation();
	TArray<AGrimCreature*> Targets;
	for (const TWeakObjectPtr<AGrimCreature>& Weak : Ecosystem->GetCreatures())
	{
		AGrimCreature* Other = Weak.Get();
		if (!Other || Other == this || Other->IsDead() || FVector::Dist(Me, Other->GetActorLocation()) > Radius)
		{
			continue;
		}
		if (bOnlyHostile && !GrimCreatureBehaviorLocal::IsHostileWild(Other))
		{
			continue;
		}
		Targets.Add(Other);
	}
	// 기절이 다른 생물 목록을 건드릴 수 있어 모은 뒤 건다.
	for (AGrimCreature* Other : Targets)
	{
		Other->StunCreature(Seconds);
	}
	return Targets.Num();
}

// ───────────────────────── 세이렌 — 노래 · 울음 ─────────────────────────

bool AGrimCreature::IsSingingServer() const
{
	return GetWorld() && SongEndTime > GetWorld()->GetTimeSeconds();
}

bool AGrimCreature::IsSongReady() const
{
	return Species && Species->Song.bEnabled && !Death.bDead && GetWorld() && GetWorld()->GetTimeSeconds() >= SongCooldownUntil && !IsSingingServer();
}

bool AGrimCreature::StartSong(bool bGuard)
{
	if (!HasAuthority() || !IsSongReady() || IsStunnedServer())
	{
		return false;
	}
	const FGrimCreatureSongTuning& Song = Species->Song;
	const double Now = GetWorld()->GetTimeSeconds();
	bSongGuard = bGuard;
	SongEndTime = Now + Song.SingSeconds;
	// 쿨다운은 시작부터 센다(끊겨도 다시 바로 부르지 못한다).
	SongCooldownUntil = Now + Song.Cooldown;
	SetAIState(EGrimCreatureAIState::Sing);
	GetWorldTimerManager().SetTimer(SongTimer, this, &AGrimCreature::FinishSong, Song.SingSeconds, false);
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 노래 시작 %s seed=%d %s %.1f초"), GrimCreatureBehaviorLocal::Role(this),
		*Instance.SpeciesId.ToString(), Instance.Seed, bGuard ? TEXT("방범") : TEXT("이끌림"), Song.SingSeconds);
	return true;
}

void AGrimCreature::FinishSong()
{
	if (!Species || SongEndTime < 0.0 || Death.bDead)
	{
		return;
	}
	SongEndTime = -1.0;
	const FGrimCreatureSongTuning& Song = Species->Song;
	if (bSongGuard)
	{
		LastSoundHits = StunCreaturesAround(Song.Radius, Song.HoldCreatureSeconds, true);
	}
	else
	{
		LastSoundHits = ApplySoundToPlayers(UGrimCreatureLureEffect::StaticClass(), Song.Radius, Song.LureSeconds, Song.WetLureScale, Song.LureMoveScale);
	}
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 노래 끝 %s seed=%d %s — 걸림 %d"), GrimCreatureBehaviorLocal::Role(this),
		*Instance.SpeciesId.ToString(), Instance.Seed, bSongGuard ? TEXT("붙잡힘(생물)") : TEXT("이끌림(플레이어)"), LastSoundHits);
	if (AIState == EGrimCreatureAIState::Sing)
	{
		SetAIState(EGrimCreatureAIState::Idle);
	}
}

void AGrimCreature::CancelSong()
{
	if (SongEndTime < 0.0)
	{
		return;
	}
	GetWorldTimerManager().ClearTimer(SongTimer);
	SongEndTime = -1.0;
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 노래 끊김 %s seed=%d"), GrimCreatureBehaviorLocal::Role(this), *Instance.SpeciesId.ToString(), Instance.Seed);
	if (AIState == EGrimCreatureAIState::Sing)
	{
		SetAIState(EGrimCreatureAIState::Idle);
	}
}

void AGrimCreature::Cry()
{
	if (!HasAuthority() || Death.bDead)
	{
		return;
	}
	++CryCount;
	ForceNetUpdate();
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 울음 %s seed=%d (%d)"), GrimCreatureBehaviorLocal::Role(this), *Instance.SpeciesId.ToString(), Instance.Seed, CryCount);
	if (GetNetMode() != NM_DedicatedServer)
	{
		LastSeenCryCount = CryCount;
		PlaySoundFX(GrimCreatureBehaviorLocal::CryKind);
	}
}

void AGrimCreature::OnRep_CryCount()
{
	if (CryCount != LastSeenCryCount)
	{
		LastSeenCryCount = CryCount;
		UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 울음 받음 %s seed=%d (%d)"), GrimCreatureBehaviorLocal::Role(this), *Instance.SpeciesId.ToString(), Instance.Seed, CryCount);
		PlaySoundFX(GrimCreatureBehaviorLocal::CryKind);
	}
}

// ───────────────────────── 공중 유영(서버 높이) ─────────────────────────

void AGrimCreature::TickHoverServer(float DeltaSeconds)
{
	UCharacterMovementComponent* Move = GetCharacterMovement();
	UWorld* World = GetWorld();
	if (!Move || !World || DeltaSeconds <= 0.f)
	{
		return;
	}
	// 물속 · 수면은 보통 헤엄, 물 밖은 떠서(Flying).
	const APhysicsVolume* Volume = Move->GetPhysicsVolume();
	if (Volume && Volume->bWaterVolume)
	{
		if (Move->MovementMode != MOVE_Swimming)
		{
			Move->SetMovementMode(MOVE_Swimming);
		}
		return;
	}
	if (Move->MovementMode != MOVE_Flying)
	{
		Move->SetMovementMode(MOVE_Flying);
	}
	const FGrimCreatureHoverTuning& Hover = Species->Hover;
	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float Size = FMath::Max(0.1f, Instance.SizeScale);
	const FVector Start = GetActorLocation();
	const FVector End = Start - FVector(0.f, 0.f, HalfHeight + Hover.Height * Size + 800.f);
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(GrimCreatureHover), false, this);
	float VerticalSpeed = -250.f; // 바닥이 멀면 천천히 내려온다(낭떠러지 위)
	if (World->LineTraceSingleByObjectType(Hit, Start, End, FCollisionObjectQueryParams(ECC_WorldStatic), Params))
	{
		VerticalSpeed = GrimCreatureMath::CalcHoverVerticalSpeed(Start.Z, Hit.ImpactPoint.Z, Hover.Height * Size, HalfHeight, Hover.CorrectionRate, 400.f);
	}
	Move->Velocity.Z = 0.f;
	const float DeltaZ = VerticalSpeed * DeltaSeconds;
	if (!FMath::IsNearlyZero(DeltaZ, 0.05f))
	{
		FHitResult MoveHit;
		Move->SafeMoveUpdatedComponent(FVector(0.f, 0.f, DeltaZ), GetActorQuat(), true, MoveHit);
	}
}

// ───────────────────────── 겉모습(각 기기) ─────────────────────────

void AGrimCreature::TickBehaviorVisual(float DeltaSeconds)
{
	UWorld* World = GetWorld();
	if (!World || !BodyRoot)
	{
		return;
	}
	const double Now = World->GetTimeSeconds();

	// 튀어나옴: 묻힌 깊이에서 원래 자리로.
	if (EmergeVisualStart >= 0.0)
	{
		const float Seconds = FMath::Max(0.05f, Species->Burrow.EmergeSeconds);
		const float Alpha = FMath::Clamp(static_cast<float>((Now - EmergeVisualStart) / Seconds), 0.f, 1.f);
		BodyRoot->SetRelativeLocation(PoseRelativeLocation - FVector(0.f, 0.f, BuriedSinkDepth * (1.f - Alpha)));
		if (Alpha >= 1.f)
		{
			EmergeVisualStart = -1.0;
			UpdateBehaviorTick();
		}
	}

	// 공중 유영: 천천히 떠오르내리고, 몸 뒤쪽 부위가 옆으로 물결친다(꼬리).
	if (Species->Hover.bEnabled)
	{
		const FGrimCreatureHoverTuning& Hover = Species->Hover;
		const float Phase = static_cast<float>(Now) + (Instance.Seed % 97) * 0.13f;
		const float Bob = Hover.BobAmplitude * FMath::Sin(UE_TWO_PI * Phase / FMath::Max(0.1f, Hover.BobPeriod));
		BodyRoot->SetRelativeLocation(PoseRelativeLocation + FVector(0.f, 0.f, Bob));
		for (int32 i = 0; i < BodyPartMeshes.Num() && i < BodyPartBaseLocations.Num(); ++i)
		{
			if (UStaticMeshComponent* PartMesh = BodyPartMeshes[i])
			{
				const FVector& Base = BodyPartBaseLocations[i];
				const float Offset = GrimCreatureMath::CalcTailWaveOffset(-Base.X, Phase, Hover.TailWaveAmplitude, Hover.TailWavePeriod, Hover.TailWaveLength, TailLength);
				PartMesh->SetRelativeLocation(Base + FVector(0.f, Offset, 0.f));
			}
		}
	}

	// 노래 중: 소리 고리를 0.9초마다.
	if (AIState == EGrimCreatureAIState::Sing && Now >= NextSongRingTime)
	{
		// 노래 소리는 첫 고리에서 한 번(소리 길이 = 노래 길이), 고리는 되풀이.
		const bool bFirst = NextSongRingTime <= 0.0;
		NextSongRingTime = Now + 0.9;
		PlaySoundFX(GrimCreatureBehaviorLocal::Song, bFirst);
	}
}

void AGrimCreature::TickLurePull()
{
	if (!Species || !Species->Song.bEnabled)
	{
		return;
	}
	UWorld* World = GetWorld();
	for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
	{
		APlayerController* PC = It->Get();
		if (!PC || !PC->IsLocalController())
		{
			continue;
		}
		APawn* PlayerPawn = PC->GetPawn();
		UAbilitySystemComponent* ASC = PlayerPawn ? UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(PlayerPawn) : nullptr;
		if (!ASC || !ASC->HasMatchingGameplayTag(GrimCreatureTags::Status_Lured))
		{
			continue;
		}
		// 이 세이렌이 건 이끌림인가(효과 원인) — 소유 기기가 끌려가는 입력을 더한다(이동 예측 그대로라 끊기지 않는다).
		FGameplayEffectQuery Query;
		Query.EffectDefinition = UGrimCreatureLureEffect::StaticClass();
		bool bMine = false;
		for (const FActiveGameplayEffectHandle& Handle : ASC->GetActiveEffects(Query))
		{
			const FActiveGameplayEffect* Active = ASC->GetActiveGameplayEffect(Handle);
			if (Active && Active->Spec.GetEffectContext().GetSourceObject() == this)
			{
				bMine = true;
				break;
			}
		}
		const FVector ToMe = (GetActorLocation() - PlayerPawn->GetActorLocation()) * FVector(1.f, 1.f, 0.f);
		if (bMine && ToMe.SizeSquared() > FMath::Square(150.f))
		{
			PlayerPawn->AddMovementInput(ToMe.GetSafeNormal(), Species->Song.LurePullInput);
		}
	}
}

void AGrimCreature::HandleLocalStateFX(EGrimCreatureAIState OldState, EGrimCreatureAIState NewState)
{
	LastFXState = NewState;
	if (GetNetMode() == NM_DedicatedServer || OldState == NewState || !Species)
	{
		return;
	}
	if (NewState == EGrimCreatureAIState::Emerging)
	{
		PlaySoundFX(GrimCreatureBehaviorLocal::Scream);
		EmergeVisualStart = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
		if (BodyRoot)
		{
			BodyRoot->SetRelativeLocation(PoseRelativeLocation - FVector(0.f, 0.f, BuriedSinkDepth));
		}
		UpdateBehaviorTick();
	}
	else if (NewState == EGrimCreatureAIState::Sing)
	{
		NextSongRingTime = 0.0;
	}
	if (OldState == EGrimCreatureAIState::Emerging && NewState != EGrimCreatureAIState::Emerging && EmergeVisualStart >= 0.0)
	{
		// 튀어나오기가 끝나기 전에 상태가 바뀌어도(도망) 몸은 끝까지 올라온다 — 틱이 마저 한다.
	}
}

void AGrimCreature::PlaySoundFX(int32 Kind, bool bWithSound) const
{
	UWorld* World = GetWorld();
	if (!World || !Species || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	const FGrimCreatureBehaviorTuning& Behavior = UGrimCreatureSettings::Get()->Behavior;
	float Radius = 600.f;
	FLinearColor Color(0.75f, 0.9f, 1.f);
	const TSoftObjectPtr<USoundBase>* Sound = &Behavior.CrySound;
	switch (Kind)
	{
	case GrimCreatureBehaviorLocal::Scream:
		Radius = Species->Burrow.ScreamRadius;
		Color = FLinearColor(0.85f, 1.f, 0.35f);
		Sound = &Behavior.ScreamSound;
		break;
	case GrimCreatureBehaviorLocal::Song:
		Radius = Species->Song.Radius;
		Color = FLinearColor(0.25f, 0.95f, 0.85f);
		Sound = &Behavior.SongSound;
		break;
	default:
		break;
	}
	const FVector Ground = GetActorLocation() - FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	AGrimCreatureSoundRing::Spawn(World, Ground, Radius, Color, Behavior.SoundRingSeconds, Behavior.SoundRingDots);
	if (bWithSound && !Sound->IsNull())
	{
		if (USoundBase* Loaded = Sound->LoadSynchronous())
		{
			UGameplayStatics::PlaySoundAtLocation(World, Loaded, GetActorLocation());
		}
	}
}

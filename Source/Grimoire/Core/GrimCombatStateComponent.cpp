#include "Core/GrimCombatStateComponent.h"
#include "Core/GrimCombatSettings.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Creatures/GrimEcosystemSubsystem.h"
#include "Factions/Hunters/GrimHunter.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "Grimoire.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemInterface.h"
#include "GameplayEffectExtension.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "TimerManager.h"

namespace GrimCombatTags
{
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(State_InCombat, "State.InCombat", "전투 중(Q338) — 상대가 있는 피해를 주고받은 뒤 조용한 시간이 지나고 둘레에 위협이 없어질 때까지");
}

UGrimCombatStateComponent::UGrimCombatStateComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(false); // 상태는 ASC 의 루스 태그로 간다(플레이어만 복제)
}

UGrimCombatStateComponent* UGrimCombatStateComponent::FindFor(const AActor* Actor)
{
	if (!Actor)
	{
		return nullptr;
	}
	if (UGrimCombatStateComponent* Found = Actor->FindComponentByClass<UGrimCombatStateComponent>())
	{
		return Found;
	}
	if (const APawn* Pawn = Cast<APawn>(Actor))
	{
		if (const APlayerState* PlayerState = Pawn->GetPlayerState())
		{
			return PlayerState->FindComponentByClass<UGrimCombatStateComponent>();
		}
	}
	return nullptr;
}

AActor* UGrimCombatStateComponent::ResolveBody(AActor* Actor)
{
	if (!Actor)
	{
		return nullptr;
	}
	if (const APlayerState* PlayerState = Cast<APlayerState>(Actor))
	{
		return PlayerState->GetPawn();
	}
	if (Cast<APawn>(Actor))
	{
		return Actor;
	}
	// 투사체 · 장판 같은 것: 그것을 낸 폰
	if (APawn* InstigatorPawn = Actor->GetInstigator())
	{
		return InstigatorPawn;
	}
	return Actor->GetOwner() && Actor->GetOwner() != Actor ? ResolveBody(Actor->GetOwner()) : nullptr;
}

void UGrimCombatStateComponent::NotifyCombatBetween(AActor* A, AActor* B)
{
	AActor* BodyA = ResolveBody(A);
	AActor* BodyB = ResolveBody(B);
	if (!BodyA || !BodyB || BodyA == BodyB)
	{
		return;
	}
	if (UGrimCombatStateComponent* CombatA = FindFor(BodyA))
	{
		CombatA->NotifyCombatActivity(BodyB);
	}
	if (UGrimCombatStateComponent* CombatB = FindFor(BodyB))
	{
		CombatB->NotifyCombatActivity(BodyA);
	}
}

UAbilitySystemComponent* UGrimCombatStateComponent::GetASC() const
{
	const IAbilitySystemInterface* Interface = Cast<IAbilitySystemInterface>(GetOwner());
	return Interface ? Interface->GetAbilitySystemComponent() : nullptr;
}

AActor* UGrimCombatStateComponent::GetBody() const
{
	if (const APlayerState* PlayerState = Cast<APlayerState>(GetOwner()))
	{
		return PlayerState->GetPawn();
	}
	return GetOwner();
}

bool UGrimCombatStateComponent::IsPlayerOwned() const
{
	return Cast<APlayerState>(GetOwner()) != nullptr;
}

double UGrimCombatStateComponent::NowSeconds() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetTimeSeconds() : 0.0;
}

void UGrimCombatStateComponent::BeginPlay()
{
	Super::BeginPlay();
	if (GetOwner() && GetOwner()->HasAuthority())
	{
		if (UAbilitySystemComponent* ASC = GetASC())
		{
			HealthHandle = ASC->GetGameplayAttributeValueChangeDelegate(UGrimVitalAttributeSet::GetHealthAttribute()).AddUObject(this, &UGrimCombatStateComponent::HandleHealthChanged);
		}
	}
}

void UGrimCombatStateComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (UAbilitySystemComponent* ASC = GetASC(); ASC && HealthHandle.IsValid())
	{
		ASC->GetGameplayAttributeValueChangeDelegate(UGrimVitalAttributeSet::GetHealthAttribute()).Remove(HealthHandle);
	}
	if (const UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(EvaluateTimer);
	}
	Super::EndPlay(EndPlayReason);
}

void UGrimCombatStateComponent::HandleHealthChanged(const FOnAttributeChangeData& Data)
{
	// 상대가 있는 피해만 싸움이다(Q338) — 불 · 추위 · 배고픔은 상대가 없다(효과의 주인이 없거나 자기).
	if (Data.NewValue >= Data.OldValue || !Data.GEModData)
	{
		return;
	}
	const FGameplayEffectContextHandle& Context = Data.GEModData->EffectSpec.GetEffectContext();
	AActor* Opponent = ResolveBody(Context.GetEffectCauser());
	if (!Opponent || Opponent == GetBody())
	{
		Opponent = ResolveBody(Context.GetOriginalInstigator());
	}
	if (Opponent && Opponent != GetBody())
	{
		NotifyCombatBetween(GetBody(), Opponent);
	}
}

void UGrimCombatStateComponent::NotifyCombatActivity(AActor* Opponent)
{
	if (!GetOwner() || !GetOwner()->HasAuthority())
	{
		return;
	}
	const double Now = NowSeconds();
	LastCombatTime = Now;
	if (Opponent)
	{
		LastOpponent = Opponent;
	}
	bPendingEnd = false;
	if (!bInCombat)
	{
		SetInCombat(true, Now);
	}
}

void UGrimCombatStateComponent::SetInCombat(bool bNew, double Now)
{
	bInCombat = bNew;
	CombatEndedTime = bNew ? -1.0 : Now;
	if (UAbilitySystemComponent* ASC = GetASC())
	{
		// 플레이어는 클라이언트도 알아야 한다(화면 · 잠 버튼) — 바뀔 때만 태그 하나. 생물은 서버만 본다.
		ASC->SetLooseGameplayTagCount(GrimCombatTags::State_InCombat, bNew ? 1 : 0,
			IsPlayerOwned() ? EGameplayTagReplicationState::TagOnly : EGameplayTagReplicationState::None);
	}
	if (UWorld* World = GetWorld())
	{
		if (bNew)
		{
			World->GetTimerManager().SetTimer(EvaluateTimer, this, &UGrimCombatStateComponent::Evaluate, UGrimCombatSettings::Get()->EvaluateInterval, true);
		}
		else
		{
			World->GetTimerManager().ClearTimer(EvaluateTimer);
		}
	}
	UE_LOG(LogGrimoire, Display, TEXT("[Server] 전투 %s: %s%s"), bNew ? TEXT("시작") : TEXT("끝"), *GetNameSafe(GetOwner()),
		bNew && LastOpponent.IsValid() ? *FString::Printf(TEXT(" — 상대 %s"), *GetNameSafe(LastOpponent.Get())) : TEXT(""));
	OnCombatStateChanged.Broadcast(this, bNew);
}

void UGrimCombatStateComponent::Evaluate()
{
	EvaluateAt(NowSeconds());
}

void UGrimCombatStateComponent::EvaluateAt(double Now)
{
	if (!bInCombat)
	{
		return;
	}
	const bool bStill = FGrimCombatMath::StepCombatState(bInCombat, IsCombatOverAt(Now), bPendingEnd);
	if (!bStill)
	{
		SetInCombat(false, Now);
	}
}

float UGrimCombatStateComponent::GetSecondsSinceCombatEnded() const
{
	return bInCombat || CombatEndedTime < 0.0 ? -1.f : static_cast<float>(NowSeconds() - CombatEndedTime);
}

void UGrimCombatStateComponent::SetTuningOverrides(float InQuietSeconds, float InClearRadius)
{
	QuietOverride = InQuietSeconds;
	RadiusOverride = InClearRadius;
}

float UGrimCombatStateComponent::GetQuietSeconds() const
{
	return FGrimCombatMath::ResolveTuning(QuietOverride, UGrimCombatSettings::Get()->QuietSeconds);
}

float UGrimCombatStateComponent::GetClearRadius() const
{
	return FGrimCombatMath::ResolveTuning(RadiusOverride, UGrimCombatSettings::Get()->ClearRadius);
}

bool UGrimCombatStateComponent::IsCombatOverAt(double Now) const
{
	const float SinceCombat = LastCombatTime < 0.0 ? -1.f : static_cast<float>(Now - LastCombatTime);
	float ThreatDistance = -1.f;
	FindNearestThreat(GetClearRadius(), ThreatDistance);
	return FGrimCombatMath::IsCombatOver(SinceCombat, GetQuietSeconds(), ThreatDistance, GetClearRadius());
}

AActor* UGrimCombatStateComponent::FindNearestThreat(float Radius, float& OutDistance) const
{
	OutDistance = -1.f;
	const AActor* Body = GetBody();
	const UWorld* World = GetWorld();
	if (!Body || !World)
	{
		return nullptr;
	}
	const FVector Me = Body->GetActorLocation();
	AActor* Best = nullptr;
	auto Consider = [&](AActor* Other)
	{
		if (!Other || Other == Body)
		{
			return;
		}
		const float Distance = static_cast<float>(FVector::Dist(Me, Other->GetActorLocation()));
		if (Distance <= Radius && (OutDistance < 0.f || Distance < OutDistance))
		{
			OutDistance = Distance;
			Best = Other;
		}
	};
	auto IsHostileCreature = [](const AGrimCreature* Other)
	{
		if (!Other || Other->IsDead() || Other->GetInstance().IsTamed() || !Other->GetSpecies())
		{
			return false;
		}
		const UGrimCreatureTamingComponent* OtherTaming = Other->GetTaming();
		return Other->GetSpecies()->Temperament == EGrimCreatureTemperament::Aggressive || (OtherTaming && OtherTaming->IsEnraged());
	};
	const UGrimEcosystemSubsystem* Ecosystem = World->GetSubsystem<UGrimEcosystemSubsystem>();

	if (const AGrimCreature* Creature = Cast<AGrimCreature>(Body))
	{
		// 생물(Q301 · Q312 그대로): 나를 노린 상대(화나게 한 이) · 플레이어 · 적대 생물(야생 공격적 종 · 화난 생물)
		Consider(Creature->GetProvoker());
		for (FConstPlayerControllerIterator It = World->GetPlayerControllerIterator(); It; ++It)
		{
			Consider(It->Get() ? It->Get()->GetPawn() : nullptr);
		}
		if (Ecosystem)
		{
			for (const TWeakObjectPtr<AGrimCreature>& Weak : Ecosystem->GetCreatures())
			{
				AGrimCreature* Other = Weak.Get();
				if (IsHostileCreature(Other))
				{
					Consider(Other);
				}
			}
		}
		return Best;
	}

	// 플레이어(Q338): 나를 노린 생물 · 야생 공격적 종 · 화난 생물 · 사냥꾼(늘 적대, 쓰러지지 않은). 겁 많은 종 · 길들인 생물 · 다른 플레이어(PvP 없음)는 위협이 아니다.
	for (TActorIterator<AGrimHunter> It(World); It; ++It)
	{
		if (!It->IsDown() && !It->IsActorBeingDestroyed())
		{
			Consider(*It);
		}
	}
	if (Ecosystem)
	{
		for (const TWeakObjectPtr<AGrimCreature>& Weak : Ecosystem->GetCreatures())
		{
			AGrimCreature* Other = Weak.Get();
			if (!Other || Other->IsDead() || Other->GetInstance().IsTamed())
			{
				continue;
			}
			if (Other->GetProvoker() == Body || IsHostileCreature(Other))
			{
				Consider(Other);
			}
		}
	}
	return Best;
}

FString UGrimCombatStateComponent::DescribeCombat() const
{
	float Distance = -1.f;
	const AActor* Threat = FindNearestThreat(GetClearRadius(), Distance);
	if (Threat)
	{
		FString Name = Threat->GetName();
		if (const AGrimCreature* Creature = Cast<AGrimCreature>(Threat); Creature && Creature->GetSpecies())
		{
			Name = Creature->GetSpecies()->DisplayName.ToString();
		}
		return FString::Printf(TEXT("가까이에 %s(%.0f m)"), *Name, Distance / 100.f);
	}
	const float Left = LastCombatTime < 0.0 ? 0.f : FMath::Max(0.f, GetQuietSeconds() - static_cast<float>(NowSeconds() - LastCombatTime));
	return FString::Printf(TEXT("방금 싸웠다 — 조용히 %.0f초 더"), FMath::CeilToFloat(Left));
}

float UGrimCombatStateComponent::GetRecoveryScale() const
{
	return GetRecoveryScaleAt(NowSeconds());
}

float UGrimCombatStateComponent::GetRecoveryScaleAt(double Now) const
{
	const UGrimCombatSettings* Settings = UGrimCombatSettings::Get();
	const float SinceEnded = bInCombat || CombatEndedTime < 0.0 ? -1.f : static_cast<float>(Now - CombatEndedTime);
	return FGrimCombatMath::GetRecoveryScale(bInCombat, SinceEnded, Settings->PostCombatRecoverySeconds, Settings->PostCombatRecoveryScale);
}

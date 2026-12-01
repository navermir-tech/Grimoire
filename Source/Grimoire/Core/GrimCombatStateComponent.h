#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "NativeGameplayTags.h"
#include "GrimCombatStateComponent.generated.h"

class UAbilitySystemComponent;
struct FOnAttributeChangeData;

namespace GrimCombatTags
{
	/** 전투 중(Q338) — 플레이어는 PlayerState ASC 의 복제 루스 태그, 생물은 서버 전용 루스 태그 */
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_InCombat);
}

DECLARE_MULTICAST_DELEGATE_TwoParams(FGrimOnCombatStateChanged, class UGrimCombatStateComponent* /*Combat*/, bool /*bInCombat*/);

/**
 * 공용 전투 상태(Q338 · Q339 확정 2026-12-01) — 플레이어(PlayerState)와 생물(AGrimCreature)이 같이 쓴다. 서버 권위.
 *  - 「싸움」: 상대가 있는 피해를 주고받음(이 컴포넌트가 자기 ASC 의 HP 감소를 보고 양쪽에 알림) · 생물이 공격을 냄 · 생물이 화남.
 *    불 · 추위 · 배고픔처럼 상대가 없는 피해는 싸움이 아니다.
 *  - 「끝」: FGrimCombatMath::IsCombatOver — 조용한 시간 + 둘레 위협 없음. 전투 중에만 EvaluateInterval 마다 보고, 「끝」이 두 번 이어 나와야 끝난다.
 *  - 결과: 태그 State.InCombat · OnCombatStateChanged. 쓰는 곳은 태그나 IsInCombat 만 본다(잠 거부 · 전투 뒤 회복 · 맨드레이크 다시 묻힘).
 * 수치는 UGrimCombatSettings(ini), 생물은 종 데이터가 덮어쓴다. 설계: docs/systems/combat-state.md
 */
UCLASS(ClassGroup = (Grimoire), meta = (BlueprintSpawnableComponent))
class GRIMOIRE_API UGrimCombatStateComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UGrimCombatStateComponent();

	/** 이 액터의 전투 상태 — 액터 자신, 폰이면 그 PlayerState 의 것 */
	static UGrimCombatStateComponent* FindFor(const AActor* Actor);

	/** 피해 · 효과의 주인(PlayerState · 폰 · 투사체)을 「몸」 액터(폰 · 생물)로 */
	static AActor* ResolveBody(AActor* Actor);

	/** 서버: 둘이 싸웠다 — 양쪽 전투 상태에 알린다(같은 몸이거나 하나가 없으면 아무 일 없음) */
	static void NotifyCombatBetween(AActor* A, AActor* B);

	/** 서버: 싸움이 있었다(Opponent 는 없어도 된다 — 시험 · 콘솔) */
	void NotifyCombatActivity(AActor* Opponent);

	bool IsInCombat() const { return bInCombat; }

	/** 마지막 싸움 시각(월드 초, 싸운 적 없으면 < 0) */
	double GetLastCombatTime() const { return LastCombatTime; }

	/** 전투가 끝난 지 몇 초(전투 중이거나 끝난 적 없으면 < 0) */
	float GetSecondsSinceCombatEnded() const;

	/** 종 덮어쓰기(0 = 공용 값) */
	void SetTuningOverrides(float InQuietSeconds, float InClearRadius);
	float GetQuietSeconds() const;
	float GetClearRadius() const;

	/** 지금 「전투가 끝났다」의 조건을 채우나(태그와 상관없이 바로 — 맨드레이크 다시 묻힘이 쓴다) */
	bool IsCombatOverNow() const { return IsCombatOverAt(NowSeconds()); }
	bool IsCombatOverAt(double Now) const;

	/** 반경 안 가장 가까운 위협(없으면 nullptr · OutDistance < 0). 생물: 나를 노린 상대 · 플레이어 · 적대 생물, 플레이어: 나를 노린 생물 · 공격적 종 · 화난 생물 */
	AActor* FindNearestThreat(float Radius, float& OutDistance) const;

	/** 잠 거부 알림 글(Q339 ①): 「가까이에 검은 개(9 m)」 또는 「방금 싸웠다 — 조용히 n초 더」 */
	FString DescribeCombat() const;

	/** HP · 마나 자연 회복 배율(Q339 ②) */
	float GetRecoveryScale() const;
	float GetRecoveryScaleAt(double Now) const;

	/** 판정 한 번(타이머가 부른다 — 시험은 시각을 넣어 부른다) */
	void EvaluateAt(double Now);

	FGrimOnCombatStateChanged OnCombatStateChanged;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	UAbilitySystemComponent* GetASC() const;
	/** 위치 · 위협 판단의 기준(플레이어 = 폰, 생물 = 자기) */
	AActor* GetBody() const;
	bool IsPlayerOwned() const;
	double NowSeconds() const;
	void HandleHealthChanged(const FOnAttributeChangeData& Data);
	void SetInCombat(bool bNew, double Now);
	void Evaluate();

	bool bInCombat = false;
	bool bPendingEnd = false;
	double LastCombatTime = -1.0;
	double CombatEndedTime = -1.0;
	float QuietOverride = 0.f;
	float RadiusOverride = 0.f;
	TWeakObjectPtr<AActor> LastOpponent;
	FTimerHandle EvaluateTimer;
	FDelegateHandle HealthHandle;
};

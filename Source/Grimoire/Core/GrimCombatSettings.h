#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GrimCombatSettings.generated.h"

/**
 * 공용 전투 상태(Q338 · Q339 확정 2026-12-01) — 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimCombatSettings].
 * 「전투가 끝났다」 = QuietSeconds 동안 상대가 있는 피해를 주고받지 않았고 + ClearRadius 안에 위협이 없다(Q312 — 맨드레이크에서 가져옴).
 * 생물 종 데이터(UGrimCreatureSpecies::CombatQuietSeconds · CombatClearRadius)가 0 보다 크면 그 종만 덮어쓴다.
 * 설계: docs/systems/combat-state.md
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Combat State"))
class GRIMOIRE_API UGrimCombatSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimCombatSettings* Get() { return GetDefault<UGrimCombatSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/** 전투 끝 조건 ①: 이만큼 맞지도 때리지도 않았다 */
	UPROPERTY(Config, EditAnywhere, Category = "Combat", meta = (ClampMin = "0", Units = "s"))
	float QuietSeconds = 10.f;

	/** 전투 끝 조건 ②: 이 반경 안에 위협이 없다 */
	UPROPERTY(Config, EditAnywhere, Category = "Combat", meta = (ClampMin = "0", Units = "cm"))
	float ClearRadius = 1200.f;

	/** 전투 중일 때 「끝났나」를 보는 간격(서버). 평소(싸운 적 없음 · 끝남)에는 보지 않는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Combat", meta = (ClampMin = "0.1", Units = "s"))
	float EvaluateInterval = 1.f;

	/** 전투가 끝난 뒤 이만큼 HP · 마나 자연 회복이 빨라진다(Q339 ② — 「싸운 뒤 쉬는 맛」). 0 이하면 전투 밖이면 늘 */
	UPROPERTY(Config, EditAnywhere, Category = "Recovery", meta = (Units = "s"))
	float PostCombatRecoverySeconds = 60.f;

	/** 그동안 자연 회복 배율(Q339 ② — ×1.5). 전투 중엔 늘 1 */
	UPROPERTY(Config, EditAnywhere, Category = "Recovery", meta = (ClampMin = "1"))
	float PostCombatRecoveryScale = 1.5f;
};

/** 전투 상태 순수 계산 — 액터를 모른다(자동화 테스트 Grimoire.Combat.Math) */
struct GRIMOIRE_API FGrimCombatMath
{
	/**
	 * 전투가 끝났나: 맞거나 때린 지 QuietSeconds 이상(SecondsSinceCombat < 0 = 싸운 적 없음 — 조용함으로 친다)이고,
	 * ClearRadius 안에 위협이 없다(NearestThreatDistance < 0 = 둘레에 아무도 없음).
	 */
	static bool IsCombatOver(float SecondsSinceCombat, float QuietSeconds, float NearestThreatDistance, float ClearRadius);

	/** 종 덮어쓰기: Override > 0 이면 그것, 아니면 공용 값 */
	static float ResolveTuning(float Override, float Default);

	/**
	 * 판정 한 번(흔들림 막기): 전투 중에 「끝」이 두 번 이어 나와야 끝난다(bPendingEnd 가 첫 번을 기억).
	 * 돌려주는 값 = 판정 뒤 전투 중인가.
	 */
	static bool StepCombatState(bool bInCombat, bool bOverNow, bool& bPendingEnd);

	/**
	 * 자연 회복 배율(Q339 ②): 전투 중이면 1, 끝난 지 WindowSeconds 안이면 Scale(SecondsSinceEnded < 0 = 끝난 적 없음 → 1).
	 * WindowSeconds <= 0 이면 전투 밖이면 늘 Scale.
	 */
	static float GetRecoveryScale(bool bInCombat, float SecondsSinceEnded, float WindowSeconds, float Scale);
};

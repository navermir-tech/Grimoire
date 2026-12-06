#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "Creatures/Boss/GrimBossTypes.h"
#include "GrimBossSettings.generated.h"

/** 보스 설정. 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimBossSettings]. 보스마다의 값은 Bosses.csv. */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Boss"))
class GRIMOIRE_API UGrimBossSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimBossSettings* Get() { return GetDefault<UGrimBossSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Grimoire"); }

	/** 보스 표(Content 아래 경로) */
	UPROPERTY(Config, EditAnywhere, Category = "Boss")
	FString BossesCSV = TEXT("Grimoire/Data/Bosses.csv");

	/** 깨어난 보스가 이 거리(cm) 안이면 체력 막대를 띄운다 */
	UPROPERTY(Config, EditAnywhere, Category = "Boss", meta = (ClampMin = "100"))
	float BarRadius = 4500.f;

	/** 공격 빛(빛줄기 · 고리 · 빛기둥) 재질 — 더하기 · 빛남(파라미터 Color · Glow · Opacity) */
	UPROPERTY(Config, EditAnywhere, Category = "Boss")
	FSoftObjectPath AttackFXMaterial = FSoftObjectPath(TEXT("/Game/Grimoire/MagicFX/Materials/M_GrimFX_Glow.M_GrimFX_Glow"));

	/** 뿔 빛 재질 파라미터(MI_Unicorn) — 세기 · 색 */
	UPROPERTY(Config, EditAnywhere, Category = "Boss")
	FName GlowStrengthParameter = TEXT("GlowStrength");

	UPROPERTY(Config, EditAnywhere, Category = "Boss")
	FName GlowTintParameter = TEXT("GlowTint");

	/** 뿔 뼈 이름(리깅 몸) */
	UPROPERTY(Config, EditAnywhere, Category = "Boss")
	FName HornBone = TEXT("horn");

	// ── 공격 예고(땅의 붉은 표시) — docs/systems/ruin-guardian 「예고」. 재질은 Scripts/World/make_boss_telegraph.py ──

	/** 예고 재질(반투명 · 무광 — 파라미터는 스크립트의 INPUTS) */
	UPROPERTY(Config, EditAnywhere, Category = "Telegraph")
	FSoftObjectPath TelegraphMaterial = FSoftObjectPath(TEXT("/Game/Grimoire/Creatures/Boss/M_GrimBoss_Telegraph.M_GrimBoss_Telegraph"));

	/** 예고 색(붉은색 — 사용자 2026-12-06 Q437) */
	UPROPERTY(Config, EditAnywhere, Category = "Telegraph")
	FLinearColor TelegraphColor = FLinearColor(1.f, 0.05f, 0.03f);

	/** 빛남 세기(무광 재질의 색 × 이 값 — 어두운 방에서 보이게) */
	UPROPERTY(Config, EditAnywhere, Category = "Telegraph", meta = (ClampMin = "0"))
	float TelegraphGlow = 1.6f;

	/** 투명도: 아직 안 찬 안쪽 · 찬 안쪽 · 가장자리 띠(와 채움 앞줄) · 바깥 어두운 테 */
	UPROPERTY(Config, EditAnywhere, Category = "Telegraph", meta = (ClampMin = "0", ClampMax = "1"))
	float TelegraphAreaOpacity = 0.18f;

	UPROPERTY(Config, EditAnywhere, Category = "Telegraph", meta = (ClampMin = "0", ClampMax = "1"))
	float TelegraphFillOpacity = 0.42f;

	UPROPERTY(Config, EditAnywhere, Category = "Telegraph", meta = (ClampMin = "0", ClampMax = "1"))
	float TelegraphEdgeOpacity = 0.9f;

	UPROPERTY(Config, EditAnywhere, Category = "Telegraph", meta = (ClampMin = "0", ClampMax = "1"))
	float TelegraphOutlineOpacity = 0.55f;

	/** 두께(cm): 가장자리 띠 · 바깥 어두운 테 · 채움 앞줄(반) */
	UPROPERTY(Config, EditAnywhere, Category = "Telegraph", meta = (ClampMin = "0"))
	float TelegraphEdgeCm = 20.f;

	UPROPERTY(Config, EditAnywhere, Category = "Telegraph", meta = (ClampMin = "0"))
	float TelegraphOutlineCm = 12.f;

	UPROPERTY(Config, EditAnywhere, Category = "Telegraph", meta = (ClampMin = "0"))
	float TelegraphFrontCm = 10.f;

	/** 땅에서 띄우는 높이(cm) — 바닥과 겹쳐 깜박이지 않게 */
	UPROPERTY(Config, EditAnywhere, Category = "Telegraph", meta = (ClampMin = "0"))
	float TelegraphLift = 4.f;

	/** 엔진 기본 판의 UV 방향 맞추기(그림으로 확인: 채움이 돌진 쪽으로 차오르고 부채꼴이 보스 앞을 덮는지) */
	UPROPERTY(Config, EditAnywhere, Category = "Telegraph")
	bool bTelegraphSwapUV = false;

	UPROPERTY(Config, EditAnywhere, Category = "Telegraph")
	bool bTelegraphFlipU = false;

	/** 예고 동안 뿔 빛 색을 예고 색 쪽으로 섞는 정도(0 = 기본 색 그대로, 1 = 예고 색) */
	UPROPERTY(Config, EditAnywhere, Category = "Telegraph", meta = (ClampMin = "0", ClampMax = "1"))
	float HornWindupTintBlend = 0.85f;

	/** 보스 한 줄(없으면 nullptr). 표는 처음 부를 때 한 번 읽는다 */
	const FGrimBossRow* FindBoss(FName BossId) const;

	/** 표 전체(읽기 문제는 로그) */
	const TMap<FName, FGrimBossRow>& GetBosses() const;

	/** 표를 다시 읽는다(콘솔 · 시험) */
	void ReloadTable() const;

private:
	mutable TMap<FName, FGrimBossRow> Rows;
	mutable bool bLoaded = false;
};

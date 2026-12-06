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

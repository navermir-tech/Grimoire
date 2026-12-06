#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GameplayTagContainer.h"
#include "GrimMagicFXSettings.generated.h"

class UGrimSpellVisualSet;
class AGrimGrimoireBook;
class UMaterialInterface;
class UFXSystemAsset;

/**
 * 연출 · 동작(MagicFX) 설정 — 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimMagicFXSettings].
 * 프로젝트 설정 > Game > Grimoire Magic FX 에서도 고칠 수 있다.
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Magic FX"))
class GRIMOIRE_API UGrimMagicFXSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimMagicFXSettings* Get() { return GetDefault<UGrimMagicFXSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/**
	 * 마법 정의에 VisualSet 이 없을 때 속성(Element.*)으로 고르는 기본 연출 묶음. 정확한 태그가 없으면 부모 태그로 거슬러 찾는다
	 * (Element.Water.Ice → Element.Water, Element.Dark.Shadow → Element.Dark — Q113).
	 */
	UPROPERTY(Config, EditAnywhere, Category = "VisualSet", meta = (Categories = "Element"))
	TMap<FGameplayTag, TSoftObjectPtr<UGrimSpellVisualSet>> DefaultVisualSets;

	/**
	 * 볼트 · 포물선 마법(파크툼 등)은 이것을 먼저 본다(같은 거슬러 찾기). 볼트 빛 언어(NS_Bolt_*)에 속성색만 바꾼 묶음 —
	 * 물줄기 · 미풍 묶음(줄기 · 부채꼴 몸통)이 볼트에 붙지 않게(Q87 · Q113).
	 */
	UPROPERTY(Config, EditAnywhere, Category = "VisualSet", meta = (Categories = "Element"))
	TMap<FGameplayTag, TSoftObjectPtr<UGrimSpellVisualSet>> DefaultBoltVisualSets;

	/** 속성도 모를 때(무속성 묶음 — 모르는 것이 불로 보이지 않게, Q113) */
	UPROPERTY(Config, EditAnywhere, Category = "VisualSet")
	TSoftObjectPtr<UGrimSpellVisualSet> FallbackVisualSet;

	/** 색 펄스 · 줄기 구슬 머티리얼(파라미터 Color · Glow · Opacity · RimMix) */
	UPROPERTY(Config, EditAnywhere, Category = "Material")
	TSoftObjectPtr<UMaterialInterface> GlowMaterial;

	/** 그리모어 책 몸 · 책장 머티리얼(파라미터 Color · EmissiveColor · Glow). 없으면 엔진 BasicShapeMaterial */
	UPROPERTY(Config, EditAnywhere, Category = "Material")
	TSoftObjectPtr<UMaterialInterface> BookMaterial;

	/** 플레이어가 드는 그리모어 클래스. 비우면 AGrimGrimoireBook */
	UPROPERTY(Config, EditAnywhere, Category = "Grimoire")
	TSoftClassPtr<AGrimGrimoireBook> GrimoireBookClass;

	/** 출신마다 같은 그리모리의 생김새 · 허리 자리(Content 기준 경로) */
	UPROPERTY(Config, EditAnywhere, Category = "Grimoire")
	FString GrimoiresCSV = TEXT("Grimoire/Data/Appearance/Grimoires.csv");

	/** 누르고 실제 발사까지의 시간을 정의에서 읽는 필드 이름(갈래 A). 섬광 · 소리를 그만큼 늦춘다. 없으면 0 */
	UPROPERTY(Config, EditAnywhere, Category = "Cast")
	FName CastWindupProperty = TEXT("CastWindup");

	/** 줄기를 그릴 때 마법 정의에서 읽는 필드 이름(갈래 A 의 UGrimSpellDefinition). 없으면 VisualSet 기본값 */
	UPROPERTY(Config, EditAnywhere, Category = "Stream")
	FName StreamLaunchSpeedProperty = TEXT("StreamLaunchSpeed");

	UPROPERTY(Config, EditAnywhere, Category = "Stream")
	FName StreamGravityScaleProperty = TEXT("StreamGravityScale");

	/** 원뿔 파동 크기를 정의에서 읽는 필드 이름. 없으면 아래 기본값 */
	UPROPERTY(Config, EditAnywhere, Category = "Cone")
	FName ConeRangeProperty = TEXT("ConeRange");

	UPROPERTY(Config, EditAnywhere, Category = "Cone")
	FName ConeHalfAngleProperty = TEXT("ConeHalfAngle");

	UPROPERTY(Config, EditAnywhere, Category = "Cone", meta = (Units = "cm"))
	float DefaultConeRange = 600.f;

	UPROPERTY(Config, EditAnywhere, Category = "Cone", meta = (Units = "deg"))
	float DefaultConeHalfAngle = 30.f;

	/** 서클을 정의에서 읽는 필드 이름(UGrimSpellDefinition::Circle, int) */
	UPROPERTY(Config, EditAnywhere, Category = "Circle")
	FName CircleProperty = TEXT("Circle");

	/**
	 * 서클 사다리(Q298 「볼트 전체」, 잠정 확정 2026-12-02): 서클마다 연출 크기 배율 — 1 서클 = 1. 큐 처리기 · 투사체가 연출 묶음의
	 * 배율(MuzzleFlashScale · ImpactScale)에 곱해 Niagara 컴포넌트 배율로 넘기고, 속성 볼트(NS_BoltEl_*)는 크기 · 터짐 속도 · 자리를
	 * Engine.Owner.Scale 로 곱한다. 칸 = 서클 − 1, 넘으면 마지막 칸. 볼트 머리 55 · 70 · 90 · 110 · 135 · 160 · 190 · 220 cm ÷ 55.
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Circle")
	TArray<float> CircleVisualScale = { 1.f, 1.27f, 1.64f, 2.f, 2.45f, 2.9f, 3.45f, 4.f };

	/** Beam(풀멘 번개) 빛줄기가 완드 끝에서 맞은 곳까지 자라는 속도(cm/초) — 그리는 시간 = 길이 ÷ 이 값, BeamMinDrawTime 아래로는 안 줄인다 */
	UPROPERTY(Config, EditAnywhere, Category = "Beam", meta = (ClampMin = "1", Units = "cm/s"))
	float BeamDrawSpeed = 40000.f;

	UPROPERTY(Config, EditAnywhere, Category = "Beam", meta = (ClampMin = "0", Units = "s"))
	float BeamMinDrawTime = 0.03f;

	/** 저주 표지(GameplayCue.Magic.Curse — UGrimCueNotify_Curse): 걸린 동안 대상 몸에 붙여 둘 Niagara. 비우면 표지 없음 */
	UPROPERTY(Config, EditAnywhere, Category = "Curse")
	TSoftObjectPtr<UFXSystemAsset> CurseMarkFX;

	/** 저주 표지 색(어둠 보라 — 적의 공격 예고에 쓰는 붉은색과 헷갈리지 않게) */
	UPROPERTY(Config, EditAnywhere, Category = "Curse")
	FLinearColor CurseMarkColor = FLinearColor(0.42f, 0.31f, 0.63f, 1.f);

	/** 정의의 서클에 맞는 연출 배율(정의 · 필드가 없으면 1) */
	static float GetCircleVisualScale(const UObject* Definition);
};

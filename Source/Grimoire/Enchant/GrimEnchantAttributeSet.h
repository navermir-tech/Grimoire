#pragma once

#include "CoreMinimal.h"
#include "AttributeSet.h"
#include "AbilitySystemComponent.h"
#include "Core/GrimAttributeMacros.h"
#include "GrimEnchantAttributeSet.generated.h"

/**
 * 인챈트 어트리뷰트(갈래 E — docs/systems/enchant). 주는 피해 · 받는 피해 % 만 여기 둔다 — 나머지(최대 HP · 마나 · 체온 저항 …)는 이미 있는 어트리뷰트에 건다.
 * 장비 컴포넌트가 서버에서 PlayerState 의 ASC 에 붙이고(UGrimEnchantEffects::EnsureAttributeSet), 장비 GE 하나(UGrimEnchantEffect)가 값을 넣는다.
 * 읽는 곳은 피해 계산 한 곳(UGrimDamageExecution) — 서버만 읽으므로 복제하지 않는다. 생물 · 사냥꾼에는 이 세트가 없다(0 으로 본다).
 * 값은 % 그대로(불 증폭 Ⅰ = 8, 보호 Ⅰ = −3).
 */
UCLASS()
class GRIMOIRE_API UGrimEnchantAttributeSet : public UAttributeSet
{
	GENERATED_BODY()

public:
	/** 능력치 키(Fire.Power · DamageTaken …) → 이 세트의 어트리뷰트. 이 세트에 없는 키면 빈 어트리뷰트 */
	static FGameplayAttribute FindStatAttribute(FName Stat);

	/** 속성 키(Fire …)의 위력 · 받는 피해 어트리뷰트(없으면 빈 것) */
	static FGameplayAttribute GetPowerAttributeFor(FName ElementKey);
	static FGameplayAttribute GetTakenAttributeFor(FName ElementKey);

	/** 이 세트의 모든 어트리뷰트와 그 능력치 키(GE 를 만들 때) */
	static const TArray<TPair<FName, FGameplayAttribute>>& GetAllStats();

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Power")
	FGameplayAttributeData WaterPower;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, WaterPower)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Power")
	FGameplayAttributeData IcePower;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, IcePower)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Power")
	FGameplayAttributeData FirePower;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, FirePower)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Power")
	FGameplayAttributeData WindPower;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, WindPower)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Power")
	FGameplayAttributeData EarthPower;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, EarthPower)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Power")
	FGameplayAttributeData PlantPower;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, PlantPower)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Power")
	FGameplayAttributeData HolyPower;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, HolyPower)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Power")
	FGameplayAttributeData LightPower;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, LightPower)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Power")
	FGameplayAttributeData HexPower;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, HexPower)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Power")
	FGameplayAttributeData ShadowPower;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, ShadowPower)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Power")
	FGameplayAttributeData ArcanePower;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, ArcanePower)

	/** 모든 마법 위력 %(만물 증폭) */
	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Power")
	FGameplayAttributeData SpellPower;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, SpellPower)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Taken")
	FGameplayAttributeData WaterTaken;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, WaterTaken)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Taken")
	FGameplayAttributeData IceTaken;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, IceTaken)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Taken")
	FGameplayAttributeData FireTaken;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, FireTaken)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Taken")
	FGameplayAttributeData WindTaken;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, WindTaken)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Taken")
	FGameplayAttributeData EarthTaken;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, EarthTaken)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Taken")
	FGameplayAttributeData PlantTaken;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, PlantTaken)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Taken")
	FGameplayAttributeData HolyTaken;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, HolyTaken)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Taken")
	FGameplayAttributeData LightTaken;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, LightTaken)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Taken")
	FGameplayAttributeData HexTaken;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, HexTaken)

	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Taken")
	FGameplayAttributeData ShadowTaken;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, ShadowTaken)

	/** 받는 모든 피해 %(보호) */
	UPROPERTY(BlueprintReadOnly, Category = "Enchant|Taken")
	FGameplayAttributeData AllTaken;
	GRIM_ATTRIBUTE_ACCESSORS(UGrimEnchantAttributeSet, AllTaken)
};

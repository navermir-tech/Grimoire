#pragma once

#include "CoreMinimal.h"
#include "GameplayEffect.h"
#include "ActiveGameplayEffectHandle.h"
#include "Enchant/GrimEnchantMath.h"
#include "GrimEnchantEffects.generated.h"

class UAbilitySystemComponent;

/**
 * 인챈트 효과(무한) — 입은 장비의 인챈트 합(GrimEnchantMath::SumPlayerStats)을 능력치마다 SetByCaller(「Enchant.<키>」)로 건다.
 * 장비가 바뀌면 떼고 다시 건다(UGrimEquipmentComponent::RefreshEffects). GE 에는 숫자가 없다.
 *  - 주는 · 받는 피해 % → UGrimEnchantAttributeSet(피해 계산 한 곳이 곱한다)
 *  - 최대 HP · HP 회복(÷100) · 추위 · 더위 · 질병 저항 · 최대 마나 → 이미 있는 어트리뷰트에 더하기
 *  - 마나 소모 → ManaCostScale 에 곱하기(1 + %/100 — 출처끼리 곱한다)
 */
UCLASS()
class GRIMOIRE_API UGrimEnchantEffect : public UGameplayEffect
{
	GENERATED_BODY()

public:
	UGrimEnchantEffect();
};

/** 마나 샘(무한 · 1초마다) — Mana += 기본 마나 회복 × 마나 샘 %. 주기는 구조라 여기(UGrimGE_ManaRegen 과 같은 1초) */
UCLASS()
class GRIMOIRE_API UGrimEnchantManaSpringEffect : public UGameplayEffect
{
	GENERATED_BODY()

public:
	UGrimEnchantManaSpringEffect();

	static const FName MagnitudeName;
};

namespace GrimEnchantEffects
{
	/** 그 능력치 키의 SetByCaller 이름(Enchant.<키>) */
	GRIMOIRE_API FName MagnitudeName(FName Stat);

	/** GE 가 거는 능력치 키 · 그 어트리뷰트 · 곱하기인가 · 값 배율(테스트 · 덤프) */
	struct FBinding
	{
		FName Stat;
		FGameplayAttribute Attribute;
		bool bMultiply = false;
		float Scale = 1.f;
	};
	GRIMOIRE_API const TArray<FBinding>& GetBindings();

	/** 서버: ASC 에 인챈트 어트리뷰트 세트가 없으면 붙인다 */
	GRIMOIRE_API void EnsureAttributeSet(UAbilitySystemComponent* ASC);

	/** 서버: 두 GE 를 떼고 합으로 다시 건다(합이 비면 걸지 않는다) */
	GRIMOIRE_API void Refresh(UAbilitySystemComponent* ASC, const FGrimEnchantTotals& Totals, FActiveGameplayEffectHandle& InOutMain, FActiveGameplayEffectHandle& InOutManaSpring);
}

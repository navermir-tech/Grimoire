#pragma once

#include "CoreMinimal.h"
#include "Enchant/GrimEnchantMath.h"
#include "Items/GrimItemTypes.h"

class AActor;
class UAbilitySystemComponent;
class UGrimEquipmentComponent;
struct FGrimEquipmentDefinition;

/** 각인대에 올린 장비 하나를 본 것(화면 · 서버가 같은 식으로 만든다) */
struct GRIMOIRE_API FGrimEnchantSlotView
{
	EGrimEquipSlot Slot = EGrimEquipSlot::Wand;
	FGrimItemInstance Item;
	const FGrimEquipmentDefinition* Gear = nullptr;
	TArray<FGrimEnchantRef> Existing;
	int32 EnchantSlots = 0;
	int32 FreeSlots = 0;
	/** 후보가 나올 수 있는 가장 높은 단계(장비 · 서클 · 단계 표) */
	int32 MaxLevel = 0;
	int32 Circle = 1;
	uint32 Seed = 0;
	TArray<FGrimEnchantCandidate> Candidates;
	/** 장비 쪽에서 막힌 까닭(Ok 이면 후보가 있다) */
	EGrimEnchantBlock Block = EGrimEnchantBlock::Ok;
};

/** 후보 하나를 새기는 값 */
struct GRIMOIRE_API FGrimEnchantCost
{
	/** 각인석 · 속성 재료(가방 재료와 같은 꼴 — 「#묶음」 가능) */
	TArray<FGrimRecipeInput> Inputs;
	float Mana = 0.f;
	FName StoneItem;
	int32 StoneCount = 0;
};

/**
 * 각인대 판정(서버) · 보기(화면). 서버만 굴리고 새기며, 화면은 복제된 장비 · 씨앗으로 같은 후보를 계산해 보여 준다 —
 * 그래서 「새기기」 요청은 고른 인챈트 ID 를 함께 보내고, 서버의 후보와 다르면 거절한다(CandidateChanged).
 */
namespace GrimEnchantService
{
	/** 그 칸의 장비 · 후보(서버 · 소유 클라이언트). PlayerSeedOverride 가 0 이 아니면 플레이어 씨앗 대신 쓴다(콘솔 Grim.Enchant.Want 가 씨앗을 찾을 때) */
	GRIMOIRE_API FGrimEnchantSlotView BuildView(const UGrimEquipmentComponent& Equipment, EGrimEquipSlot Slot, int32 Circle, int32 PlayerSeedOverride = 0);

	/** 그 인챈트 · 단계를 새기는 값(단계 표 OreCost · MaterialCount · ManaCost + 설정의 각인석 · 속성 재료) */
	GRIMOIRE_API FGrimEnchantCost GetCost(const FGrimEnchantRef& Ref);

	/** 값을 낼 수 있나(가방 · 마나). 모자란 첫 까닭 */
	GRIMOIRE_API EGrimEnchantBlock CheckCost(const FGrimEnchantCost& Cost, const TArray<FGrimItemInstance>& BagSlots, float Mana);

	/** 플레이어(PlayerState 의 폰)가 각인대 곁인가 */
	GRIMOIRE_API bool IsNearTable(const AActor* PlayerState, const AActor* Table);

	/** 그 장비 주인의 서클(1 이상) */
	GRIMOIRE_API int32 GetCircleOf(const UGrimEquipmentComponent& Equipment);

	/**
	 * 서버: 후보 CandidateIndex 를 새긴다. ExpectedId 가 비지 않았으면 서버 후보와 같아야 한다.
	 * 막히면 그 까닭을 돌려주고 아무것도 바꾸지 않는다. 되면 각인석 · 재료 · 마나를 내고 인챈트(+ 숨은 덤)를 붙이고 씨앗을 바꾼다.
	 */
	GRIMOIRE_API EGrimEnchantBlock Enchant(UGrimEquipmentComponent& Equipment, const AActor* Table, EGrimEquipSlot Slot, int32 CandidateIndex, FName ExpectedId,
		bool bCheckReach, FGrimEnchantCandidate& OutApplied);

	/** 결과 알림 한 줄 — 되면 「불 증폭 Ⅰ 을(를) 새겼다」(덤이 붙으면 함께) */
	GRIMOIRE_API FText ResultText(EGrimEnchantBlock Block, const FGrimEnchantCandidate& Applied);

	/** 장비 하나의 인챈트 글 — 「불 증폭 Ⅰ · 견고 Ⅰ」, 없으면 빈 글 */
	GRIMOIRE_API FString DescribeItemEnchants(const FGrimItemInstance& Item);
}

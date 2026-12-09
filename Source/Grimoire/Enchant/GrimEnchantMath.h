#pragma once

#include "CoreMinimal.h"
#include "Enchant/GrimEnchantTypes.h"

/** 각인대가 막는 까닭(서버 판정 · 화면 한 줄). 막히면 아무것도 줄지 않는다 */
enum class EGrimEnchantBlock : uint8
{
	Ok,
	/** 그 칸에 장비가 없다 */
	NoItem,
	/** 장비 표에 칸이 없다(EnchantSlots 0) */
	NotEnchantable,
	/** 다 닳은 장비 */
	Broken,
	/** 칸이 다 찼다 */
	SlotsFull,
	/** 붙일 수 있는 인챈트가 없다 */
	NoCandidate,
	/** 화면이 본 후보와 서버의 후보가 다르다(그새 장비 · 씨앗이 바뀜) */
	CandidateChanged,
	NotEnoughStone,
	NotEnoughMaterial,
	NotEnoughMana,
	TooFar,
};

/** 각인대 후보 하나 — 보이는 인챈트 하나와, 빈칸이 남으면 함께 붙는 숨은 덤 */
struct GRIMOIRE_API FGrimEnchantCandidate
{
	FGrimEnchantRef Visible;
	TArray<FGrimEnchantRef> Bonus;
};

/** 후보 굴림에 드는 것 */
struct GRIMOIRE_API FGrimEnchantRollInput
{
	EGrimEquipSlot Slot = EGrimEquipSlot::Wand;
	/** 이미 붙은 인챈트 */
	TArray<FGrimEnchantRef> Existing;
	/** 장비 표 EnchantSlots */
	int32 EnchantSlots = 0;
	/** min(장비 최고 단계, 서클 상한, 단계 표의 장비 등급 문턱) — GetRollMaxLevel */
	int32 MaxLevel = 1;
	uint32 Seed = 0;
	int32 CandidateCount = 3;
	float BonusChance = 0.3f;
};

/** 플레이어 능력치 합(능력치 키 → 값, 상한을 자른 뒤) */
struct GRIMOIRE_API FGrimEnchantTotals
{
	TMap<FName, float> Stats;

	float Get(FName Stat) const { const float* Found = Stats.Find(Stat); return Found ? *Found : 0.f; }
	bool IsEmpty() const { return Stats.IsEmpty(); }
};

/**
 * 인챈트 순수 계산(세계 없이 — 테스트 Grimoire.Enchant.* 가 바로 부른다). 수치는 모두 표 · ini 에서 들어온다.
 */
namespace GrimEnchantMath
{
	/** 후보 굴림 씨앗 = 플레이어 각인 씨앗 + 장비 ID + 칸 + 붙은 수. 같은 장비를 다시 올려도 같고, 각인하면(씨앗 · 붙은 수가 바뀌어) 달라진다(Q23) */
	GRIMOIRE_API uint32 MakeRollSeed(int32 PlayerSeed, FName ItemId, EGrimEquipSlot Slot, int32 ExistingCount);

	/** 각인한 뒤의 다음 플레이어 씨앗 */
	GRIMOIRE_API int32 NextPlayerSeed(int32 PlayerSeed);

	/** 후보가 나올 수 있는 가장 높은 단계 = min(장비 최고 단계, 서클 상한, 단계 표 줄 수), 단계 표의 MinGearTier 를 못 넘는 단계는 뺀다. 0 이면 후보 없음 */
	GRIMOIRE_API int32 GetRollMaxLevel(const FGrimEnchantDatabase& Database, int32 GearMaxLevel, int32 GearTier, int32 CircleMaxTier);

	/** 빈칸 수 */
	GRIMOIRE_API int32 GetFreeSlots(int32 EnchantSlots, const TArray<FGrimEnchantRef>& Existing);

	/** 이 장비(부위 · 붙은 것)에 각인대가 그 인챈트를 낼 수 있나: 켠 줄 · 각인대 굴림 · 부위 · 같은 이름 없음 · 묶음 겹침 없음 */
	GRIMOIRE_API bool IsEligible(const FGrimEnchantDefinition& Def, EGrimEquipSlot Slot, const TArray<FGrimEnchantRef>& Existing, const FGrimEnchantDatabase& Database);

	/** 묶음 때문에 후보에서 빠진 인챈트(화면의 회색 줄 — Q54). 묶음(ExclusiveGroup) → 빠진 인챈트 ID 들. 붙은 인챈트는 묶음마다 하나뿐이라 화면은 묶음으로 그 인챈트를 찾는다 */
	GRIMOIRE_API TArray<TPair<FName, TArray<FName>>> GetGroupExclusions(const FGrimEnchantDatabase& Database, EGrimEquipSlot Slot, const TArray<FGrimEnchantRef>& Existing);

	/** 한 장비 안에 같은 이름 · 같은 묶음이 둘 이상 있나(쌓기 규칙 1 · 2) */
	GRIMOIRE_API bool HasConflict(const FGrimEnchantDatabase& Database, const TArray<FGrimEnchantRef>& Enchants);

	/**
	 * 후보를 굴린다: 가중치(RollWeight)로 겹치지 않게 CandidateCount 개. 단계는 첫째 Ⅰ · 둘째 Ⅱ · 셋째 = 허용되는 가장 높은 단계(그 인챈트의 최고 단계까지).
	 * 빈칸이 둘 이상이면 남는 빈칸마다 BonusChance 로 숨은 덤(보이는 것 이하 단계, 같은 이름 · 묶음 피함). 칸이 다 찼거나 MaxLevel 0 이면 빈 배열.
	 */
	GRIMOIRE_API TArray<FGrimEnchantCandidate> RollCandidates(const FGrimEnchantDatabase& Database, const FGrimEnchantRollInput& Input);

	/** 입은 장비들의 인챈트 → 플레이어 능력치 합. 인챈트 ID 마다 합을 StackCap(절댓값)에서 자른 뒤 그 줄의 능력치 키들에 나눠 준다. Item 범위 · 끈 줄은 뺀다 */
	GRIMOIRE_API FGrimEnchantTotals SumPlayerStats(const FGrimEnchantDatabase& Database, const TArray<TArray<FGrimEnchantRef>>& PerItem);

	/** 주는 피해 배율 = 1 + (그 속성 위력 % + 모든 마법 위력 %) / 100. 음수가 되지 않는다 */
	GRIMOIRE_API float GetOutgoingScale(float ElementPowerPercent, float SpellPowerPercent);

	/** 받는 피해 배율 = (1 + 그 속성 %/100) × (1 + 모든 피해 %/100), 바닥 1 − MaxReduction(인챈트로 줄이는 몫의 전체 상한) */
	GRIMOIRE_API float GetIncomingScale(float ElementTakenPercent, float AllTakenPercent, float MaxReduction);

	/** 그 장비가 닳는 양 배율(견고 — Item 범위 DurabilityWear %). 0 아래로 안 감 */
	GRIMOIRE_API float GetItemWearScale(const FGrimEnchantDatabase& Database, const TArray<FGrimEnchantRef>& Enchants);

	/** 값 글 — 「8」 · 「0.5」(부호 없이) */
	GRIMOIRE_API FString FormatValue(float Value);

	/** 설명의 「n」 자리에 값을 넣는다 — 「불 속성 마법 위력 +n%」 → 「… +8%」 */
	GRIMOIRE_API FString FillDescription(const FString& Description, float Value);

	/** 한 줄 — 「불 증폭 Ⅰ — 불 속성 마법 위력 +8% 〔증폭 묶음 — 하나만〕」(묶음 이름이 비면 꼬리표 없음) */
	GRIMOIRE_API FString Describe(const FGrimEnchantDatabase& Database, const FGrimEnchantRef& Ref, const FString& GroupDisplayName);

	/** 짧게 — 「불 증폭 Ⅰ」 */
	GRIMOIRE_API FString ShortName(const FGrimEnchantDatabase& Database, const FGrimEnchantRef& Ref);

	/** 막힌 까닭 한 줄 */
	GRIMOIRE_API FText BlockText(EGrimEnchantBlock Block);
}

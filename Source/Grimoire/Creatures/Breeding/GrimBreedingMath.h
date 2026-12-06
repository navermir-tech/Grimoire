#pragma once

#include "CoreMinimal.h"
#include "Creatures/GrimCreatureTypes.h"
#include "GrimBreedingMath.generated.h"

struct FGrimBreedingTuning;
struct FGrimCreatureRollTuning;

/** 번식장의 한 쌍을 막는 까닭(먼저 걸린 하나 — 화면이 이 차례로 보여 준다) */
UENUM(BlueprintType)
enum class EGrimBreedingBlock : uint8
{
	Ok,
	/** 한쪽 또는 둘 다 고르지 않았다 */
	Missing,
	/** 종이 다르다 */
	DifferentSpecies,
	/** 같은 성별 */
	SameSex,
	/** 충성도가 모자란다(MinLoyalty 아래) */
	LowLoyalty,
	/** 주인이 다르거나 길들이지 않았다 */
	NotOwner,
	/** 같은 개체를 둘 다 골랐다 */
	SameCreature
};

/** 번식장 상태 */
UENUM(BlueprintType)
enum class EGrimBreedingState : uint8
{
	/** 비었다 */
	Empty,
	/** 시간이 가는 중 */
	Breeding,
	/** 부모 한쪽이 없거나 조건이 깨졌다 — 시간이 멈춘다(까닭은 PauseBlock · bParentMissing) */
	Paused,
	/** 새끼가 났는데 주인의 보관함에 자리가 없다(또는 주인이 접속해 있지 않다) — 번식장이 데리고 기다린다 */
	Waiting
};

/** 번식장에 넣은 부모 한 마리(판정에 쓰는 것만) */
struct FGrimBreedingParentView
{
	FGrimCreatureInstance Instance;
	/** 풀어놓은 생물로 찾았다 */
	bool bFound = false;
};

/**
 * 번식 순수 계산(R15 — docs/systems/creatures 「번식」). 액터 · 월드를 모른다(테스트가 직접 부른다).
 * 함정: 새끼의 몸은 이 기록의 색 · 크기로 만든다. 씨앗으로 다시 굴리면(RollInstance) 물려받은 색이 바뀐다 — 씨앗은 개체를 가리키는 이름일 뿐이다.
 */
namespace GrimBreedingMath
{
	/** 이 둘을 넣을 수 있나 — 종 → 성별 → 충성도 → 주인 차례로 처음 걸린 것. RequesterId 가 비면 주인 검사를 건너뛴다(서버 내부) */
	GRIMOIRE_API EGrimBreedingBlock CheckPair(const FGrimCreatureInstance& A, const FGrimCreatureInstance& B, float MinLoyalty, const FString& RequesterId);

	/** 막는 까닭 글(화면 · 알림) */
	GRIMOIRE_API FText BlockText(EGrimBreedingBlock Block, float MinLoyalty);

	/** 걸리는 시간(초) — 전설이면 배율 */
	GRIMOIRE_API float GetBreedSeconds(EGrimCreatureSizeClass SizeClass, const FGrimBreedingTuning& Tuning);

	/** 남은 시간 「mm:ss」(1시간 넘으면 「h:mm:ss」) */
	GRIMOIRE_API FString FormatRemaining(float Seconds);

	/** 돌연변이 확률 — 기본 + 돌연변이 부모 한 마리마다 더함(0 ~ 1) */
	GRIMOIRE_API float GetMutantChance(const FGrimCreatureInstance& Mother, const FGrimCreatureInstance& Father, const FGrimBreedingTuning& Tuning);

	/** 크기 · 거대에서 뺀 「바탕 능력치」(StatScale ÷ 거대 배율) — 거대 부모의 능력치가 보통 새끼에게 그대로 넘어가지 않게 */
	GRIMOIRE_API float GetBaseStat(const FGrimCreatureInstance& Instance, const FGrimCreatureRollTuning& Roll);

	/**
	 * 새끼 기록 하나를 만든다(서버). 굴리는 차례: 성별 → 영역마다 부모 색 → 거대 → 크기 → 능력치 → 돌연변이 → 성격 → 씨앗.
	 *  - 색: 영역마다 어미 · 아비 가운데 한쪽 색을 그대로(팔레트 번호 · 흔들린 색 · 돌연변이 표시까지). 한쪽에 그 영역이 없으면 다른 쪽.
	 *  - 성별 반반(MaleChance), 크기 = 부모 평균 ± SizeSpread(보통 · 거대 범위로 자름), 능력치 = 부모 하나 또는 그 사이(바탕 능력치 × 거대 배율).
	 *  - 돌연변이: GetMutantChance 로 굴려 걸리면 영역 하나를 MutantPalette 색으로 바꾼다. 물려받은 돌연변이 색이 있어도 돌연변이다.
	 *  - 주인 · 충성도(ChildLoyalty) · 세대(부모 가운데 큰 값 + 1) · 어미 · 아비 씨앗을 적는다. 씨앗은 0 이 아닌 난수 — 겹치지 않게 하는 것은 부르는 쪽(PickFreshSeed).
	 * MutantPalette 가 비거나 영역이 없으면 돌연변이 색을 넣지 못한다(물려받은 것만).
	 */
	GRIMOIRE_API FGrimCreatureInstance MakeChild(const FGrimCreatureInstance& Mother, const FGrimCreatureInstance& Father, FRandomStream& Rng,
		const FGrimBreedingTuning& Tuning, const FGrimCreatureRollTuning& Roll, const TArray<FLinearColor>& MutantPalette, const TArray<bool>& RegionJitter);

	/** 이미 쓰는 씨앗(같은 종)과 겹치지 않는 0 이 아닌 씨앗. Wanted 가 비어 있으면 그대로 */
	GRIMOIRE_API int32 PickFreshSeed(int32 Wanted, const TSet<int32>& Taken, FRandomStream& Rng);

	/** 남은 시간 → 진행(0 ~ 1) */
	GRIMOIRE_API float GetProgress(float Elapsed, float Total);

	/** 색 영역 한 줄(덤프 · 두 쪽 견주기): 「번호:팔레트[m]#RRGGBB」 */
	GRIMOIRE_API FString DescribeColors(const FGrimCreatureInstance& Instance);
}

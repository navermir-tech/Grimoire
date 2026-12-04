#pragma once

#include "CoreMinimal.h"
#include "Creatures/GrimCreatureTypes.h"

class UGrimCreatureSpecies;
struct FGrimCreatureRollTuning;
struct FGrimCreatureAITuning;

/** AI 가 한 번 판단할 때 보는 것(서버가 모아 넣는다 — 순수 계산은 이것만 본다) */
struct FGrimCreatureSenses
{
	float HealthRatio = 1.f;
	bool bBurning = false;
	bool bActiveTime = true;
	/** 플레이어 · 포식자가 알아채는 거리 안에 있다 */
	bool bThreatNear = false;
	/** 공격적 종이 덤빌 거리 안에 플레이어가 있다 */
	bool bHostileInAggroRange = false;
	/** 최근 누군가에게 맞았고 그 상대가 아직 있다 */
	bool bProvoked = false;
	/** 사냥할 먹이가 보인다 */
	bool bPreyNear = false;
	/** 피하는 불빛이 가깝다(bAvoidsLight 종만 의미) */
	bool bLightNear = false;
	/** 계약에 저항해 화났다(Creature.State.Enraged — 갈래 T) — 겁 많은 종도 덤빈다 */
	bool bEnraged = false;

	// ── 종 행동(docs/spec/creature-behaviors) ──
	/** 땅에 묻혀 있다(맨드레이크) — 깨우는 것은 피해 처리가 한다 */
	bool bBuried = false;
	/** 비명 · 노래에 기절 · 붙잡힘 */
	bool bStunned = false;
	/** 노래하는 중 */
	bool bSinging = false;
	/** 싸울 상대(때린 이 · 가까운 플레이어)가 켜진 불빛 안이다(빛 피하는 종만 의미) */
	bool bFightTargetInLight = false;
	/** 쫓을 먹이가 켜진 불빛 안이다 */
	bool bPreyInLight = false;
	/** 플레이어가 경고 거리(Watch.WarnRadius) 안이다(경계 종만 의미) */
	bool bWarnNear = false;
};

/** 종의 기질(종 정의에서) */
struct FGrimCreatureTemperamentInfo
{
	EGrimCreatureTemperament Temperament = EGrimCreatureTemperament::Timid;
	EGrimCreatureDiet Diet = EGrimCreatureDiet::Herbivore;
	float FleeHealthRatio = 0.25f;
	bool bAvoidsLight = false;
	bool bCanAttack = true;
	/** 경고 울음 · 거리 두기를 하는 종(Watch.WarnRadius > 0) */
	bool bWarns = false;
};

/** 생물 순수 계산 — 개체 굴림 · 전리품 · 활동 시간 · AI 판단 · 개체군. 액터 · 월드를 모른다(테스트가 직접 부른다). */
namespace GrimCreatureMath
{
	/** 개체 하나를 굴린다. 같은 종 + 같은 씨앗 = 같은 결과. */
	GRIMOIRE_API FGrimCreatureInstance RollInstance(const UGrimCreatureSpecies& Species, int32 Seed, const FGrimCreatureRollTuning& Tuning);

	/** 색조 ±HueDeg · 채도 ±Sat · 밝기 ±Val 흔들림 */
	GRIMOIRE_API FLinearColor JitterColor(const FLinearColor& Base, FRandomStream& Rng, float HueDeg, float Sat, float Val);

	/** 크기 → 능력치 배율 */
	GRIMOIRE_API float CalcStatScale(float SizeScale, bool bGiant, const FGrimCreatureRollTuning& Tuning);

	/** 이 성별에 붙는 부위인가 */
	GRIMOIRE_API bool IsPartForSex(EGrimCreatureSexFilter Filter, EGrimCreatureSex Sex);

	/** 진짜 메시 몸 털 색조 곱(Q254) — 개체 색 ÷ 기준색(선형, 채널마다), 세기로 1 쪽으로 당기고 [Min, Max] 로 자른다 */
	GRIMOIRE_API FLinearColor CalcMeshBodyTint(const FLinearColor& InstanceColor, const FLinearColor& Reference, float Strength, float Min, float Max);

	/** 진짜 메시 몸 마스크 안 색상 돌림(Q254) — 개체 색 색상 − 기준색 색상, 바퀴(-0.5 ~ 0.5) */
	GRIMOIRE_API float CalcMeshHueShift(const FLinearColor& InstanceColor, const FLinearColor& Reference);

	/** 리깅 몸 걷기 재생 속도(Q253) — 멈춤(IdleSpeed 아래)이면 0, 아니면 속도 ÷ (WalkAnimSpeed × 크기)를 [MinRate, MaxRate] 로 */
	GRIMOIRE_API float CalcWalkPlayRate(float Speed, float WalkAnimSpeed, float SizeScale, float IdleSpeed, float MinRate, float MaxRate);

	/** 리깅 몸 걸음(Q340) — 0 멈춤 · 1 걷기 · 2 달리기(달리기 애님이 있고 RunMinSpeed 이상) */
	GRIMOIRE_API int32 CalcRigGait(float Speed, float IdleSpeed, float RunMinSpeed, bool bHasRunAnim);

	/**
	 * 리깅 몸 나는 동작(단일 노드) — 0 없음(땅 규칙 그대로) · 1 날갯짓 · 2 활공 · 3 이륙(한 번) · 4 착지(한 번).
	 * 네 칸(bHas…)이 다 비면 언제나 0. Prev 는 직전 값(-1 = 처음 — 처음부터 공중이면 이륙 없이 바로 날갯짓), bOneShotDone 은 이륙 · 착지 클립이 끝났는지,
	 * DescendSpeed 는 아래로 내려오는 속도(위로 오르면 음수).
	 */
	GRIMOIRE_API int32 CalcRigFlightMode(int32 Prev, bool bAirborne, float DescendSpeed, float GlideDescendSpeed, bool bOneShotDone,
		bool bHasFlap, bool bHasGlide, bool bHasTakeoff, bool bHasLand);

	/**
	 * 로컬 리깅 몸(UGrimCreatureLocalBody) 오브젝트 경로 — <뿌리>/<종 id>/DA_<종 id>_LocalBody.DA_<종 id>_LocalBody.
	 * 뿌리가 비었거나 /로 시작하지 않거나 종 id 가 없으면 빈 문자열(덮어쓰기 끔)
	 */
	GRIMOIRE_API FString MakeLocalRigBodyPath(const FString& Root, FName SpeciesId);

	/**
	 * 리깅 몸의 땅 붙이기용 상자 — 메시의 가져온 경계(쉰 자세)를 컴포넌트 자리로만 옮긴 것.
	 * 컴포넌트의 Bounds(고정 경계)는 뿌리 뼈가 움직인 만큼 따라 움직여, 뿌리 뼈를 올리는 동작 중에 재면 그만큼 몸을 묻는다 — 뿌리 뼈 이동을 빼고 잰다.
	 */
	GRIMOIRE_API FBox CalcRestBodyBox(const FBoxSphereBounds& RestBounds, const FTransform& ComponentToWorld);

	/** 성별에 맞는 팔레트(덮어쓰기가 비면 기본) */
	GRIMOIRE_API const TArray<FLinearColor>& GetPaletteForSex(const FGrimCreatureColorRegion& Region, EGrimCreatureSex Sex);

	GRIMOIRE_API TArray<FGrimCreatureLootDrop> RollLoot(const TArray<FGrimCreatureLootEntry>& Table, bool bGiant, float GiantMultiplier, FRandomStream& Rng);

	/** 지금 활동 시간인가 */
	GRIMOIRE_API bool IsActiveTime(EGrimCreatureActivity Activity, bool bNight, float Hours, float DuskStartHour, float DuskEndHour);

	/**
	 * AI 판단(우선순위): 불붙음 → 도망 / 빛 피함 → 도망 / 체력 낮음 + 위협 → 도망 / 겁 많음 + 위협 · 맞음 → 도망 /
	 * 맞음 → 싸움 / 공격적 + 가까움 + 활동 시간 → 싸움 / 활동 시간 밖 → 잠 / 육식 + 먹이 → 사냥 / 그 밖 → Idle(한가함).
	 */
	GRIMOIRE_API EGrimCreatureAIState Decide(const FGrimCreatureSenses& Senses, const FGrimCreatureTemperamentInfo& Info);

	// ── 종 행동(docs/spec/creature-behaviors — Q203 · Q210 · Q211) ──

	/** 불빛 가장자리에서 서성일 자리: 빛 가운데에서 내 쪽으로(빛을 가로지르지 않게 — 내가 가운데면 표적 쪽) 반경 + 여유만큼. 높이는 Me 그대로 */
	GRIMOIRE_API FVector CalcLightEdgePoint(const FVector& LightCenter, const FVector& Target, const FVector& Me, float LightRadius, float Margin);

	/** 이 점이 켜진 불빛 반경 안인가(2D 거리) */
	GRIMOIRE_API bool IsInsideLight(const FVector& Point, const FVector& LightCenter, float LightRadius);

	/** 소리 상태 시간(기절 · 혼란 — 젖었으면 배율, Q302) */
	GRIMOIRE_API float CalcSoundSeconds(float BaseSeconds, bool bWet, float WetScale);

	/**
	 * 혼란 비틀거림 입력(Q302): 씨드 · 효과가 걸린 뒤 초 → 크기 0.35~1 의 2D 방향. 같은 씨드 · 같은 초면 어느 기기에서나 같다.
	 * 방향은 주기마다 한 바퀴 남짓 돌며 출렁이고, 세기는 휘청 · 멈칫을 오간다.
	 */
	GRIMOIRE_API FVector2D CalcStaggerInput(int32 Seed, float Elapsed, float Period);

	/**
	 * 전투가 끝났나(Q301 · Q312 제안): 맞거나 때린 지 QuietSeconds 이상 지났고, ClearRadius 안에 나를 노린 상대 · 플레이어 · 적대 생물이 없다.
	 * SecondsSinceCombat < 0 = 싸운 적 없음. NearestThreatDistance < 0 = 둘레에 아무도 없음.
	 */
	GRIMOIRE_API bool IsCombatOver(float SecondsSinceCombat, float QuietSeconds, float NearestThreatDistance, float ClearRadius);

	/** 노래를 시작하나 — 노래 종 · 쿨다운 끝 · 싸움 중 · 상대가 시작 거리 안 */
	GRIMOIRE_API bool ShouldStartSong(bool bSongEnabled, bool bCooldownReady, EGrimCreatureAIState Decided, float TargetDistance, float TriggerRange);

	/** 소리(비명 · 노래)에 걸리나 — 반경 안 · 귀 막음 없음 */
	GRIMOIRE_API bool IsAffectedBySound(float Distance, float Radius, bool bEarsCovered);

	/** 다시 묻히나 — 묻힘 종 · 야생 · 전투가 끝난 뒤 이만큼 지남(0 = 안 묻힘, Q301) */
	GRIMOIRE_API bool ShouldRebury(bool bBurrowEnabled, bool bTamed, float CalmSeconds, float ReburyCalmSeconds);

	/** 비 온 뒤인가 — 지금 비 양이 문턱 이상이거나, 마지막 비 뒤 AfterRainSeconds 안(LastRainTime < 0 = 비 온 적 없음) */
	GRIMOIRE_API bool IsAfterRain(float RainAmount, float RainMinAmount, double Now, double LastRainTime, float AfterRainSeconds);

	/** 비에 따른 서식 구역 상한 — 비 온 뒤면 그대로, 아니면 상한 × DryCapScale(반올림, 상한 > 0 이면 최소 1) */
	GRIMOIRE_API int32 CalcEffectiveCap(int32 Cap, float DryCapScale, bool bAfterRain);

	/** 공중 유영 높이 맞추기: 목표 높이(바닥 + 뜨는 높이 + 캡슐 반높이)로 가는 위아래 속도(±MaxSpeed) */
	GRIMOIRE_API float CalcHoverVerticalSpeed(float CurrentZ, float GroundZ, float HoverHeight, float CapsuleHalfHeight, float CorrectionRate, float MaxSpeed);

	/** 꼬리 물결(겉모습): 몸 가운데에서 뒤로 BackDistance 떨어진 부위의 옆 흔들림(cm). 앞쪽(BackDistance ≤ 0)은 0 */
	GRIMOIRE_API float CalcTailWaveOffset(float BackDistance, float TimeSeconds, float Amplitude, float Period, float WaveLength, float TailLength);

	/** 일 적성 태그를 화면 글로(Creature.Work.Handiwork.Farming → 「손재주(농사)」, Creature.Work.Guard → 「방범」) */
	GRIMOIRE_API FString DescribeWorkTags(const FGameplayTagContainer& WorkTags);

	/** 한가할 때 활동 하나(가만히 · 배회 · 풀 뜯기). Roll = 0~1 난수. 풀 뜯기는 초식만. */
	GRIMOIRE_API EGrimCreatureAIState PickCalmActivity(float Roll, EGrimCreatureDiet Diet, const FVector& Weights);

	/**
	 * 개체군 회복: 현재 < 상한이면 타이머를 Dt 만큼 진행하고, RegrowSeconds 마다 하나씩 늘 몫을 돌려준다(상한까지).
	 * 상한이면 타이머를 0 으로 둔다.
	 */
	GRIMOIRE_API int32 StepRegrow(int32 Current, int32 Cap, float& InOutTimer, float Dt, float RegrowSeconds);

	/** 접힌 기록을 펼치나 — 가장 가까운 플레이어 거리 · 반경 · 활동 시간 · 숨는 종 · 전역 상한 */
	GRIMOIRE_API bool ShouldUnfold(float NearestPlayerDistance, float SpawnRadius, bool bActiveTime, bool bHideOutsideActiveTime, int32 TotalActive, int32 MaxActive);

	/** 펼친 액터를 접나 */
	GRIMOIRE_API bool ShouldFold(float NearestPlayerDistance, float DespawnRadius, bool bActiveTime, bool bHideOutsideActiveTime);

	/** 무리 크기 하나를 굴린다(최소~최대, 남은 수를 넘지 않음) */
	GRIMOIRE_API int32 RollHerdSize(int32 Min, int32 Max, int32 Remaining, FRandomStream& Rng);
}

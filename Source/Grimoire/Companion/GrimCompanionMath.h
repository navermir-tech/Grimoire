#pragma once

#include "CoreMinimal.h"
#include "GameplayTagContainer.h"
#include "Companion/GrimCompanionTypes.h"

struct FGrimGemewFollowTuning;
struct FGrimGemewMoodTuning;

/** 따라오기 판단 입력(서버가 세계에서 모은다) */
struct FGrimGemewFollowInput
{
	/** 젬냥 → 주인 수평 거리(cm) */
	float Distance2D = 0.f;
	/** 주인 발 높이 − 젬냥 발 높이(cm, + 면 주인이 위) */
	float HeightDiff = 0.f;
	/** 주인이 떨어지는 중인 시간(초, 땅이면 0) */
	float OwnerFallingSeconds = 0.f;
	/** 주인 또는 젬냥이 물 볼륨 안 */
	bool bWater = false;
	/** 걸어서 앞으로 못 나간 시간(초) */
	float BlockedSeconds = 0.f;
	/** 지금 움직이는 중(멈춤 ↔ 걷기 사이 머뭇거림 막기 — 움직이는 중이면 StopDistance 까지 간다) */
	bool bMoving = false;

	// ── 날아 따라가기(Escort) ──
	/** 목표가 주인 곁 자리인가(선물 자리면 주인 움직임은 보지 않는다) */
	bool bTargetIsOwner = false;
	/** 주인이 「움직이는 중」으로 이어진 시간(초, 멈춰 있으면 0) · 그동안 옮긴 거리(cm) */
	float OwnerMovingSeconds = 0.f;
	float OwnerTravel = 0.f;
	/** 주인이 「멈춤」으로 이어진 시간(초, 움직이면 0) */
	float OwnerStillSeconds = 0.f;
	/** 지금 날아 따라가는 중 · 그 시간(초) / 땅에 있은 시간(초) */
	bool bEscorting = false;
	float EscortSeconds = 0.f;
	float GroundSeconds = 1e6f;
	/** 머리 위가 낮다(실내) */
	bool bLowCeiling = false;
	/** 주인이 싸우는 중 */
	bool bCombat = false;
	/** 물건을 물고 있다(돌아오는 중) */
	bool bCarrying = false;
};

/**
 * 젬냥 순수 계산 — 액터 · 월드를 모른다(자동화 테스트 Grimoire.Companion.*).
 * 생물 AI 와 같은 방식: 서버 상태 기계가 세계를 모아 이 함수들에 묻는다.
 */
namespace GrimCompanionMath
{
	/** 따라오기: 멈춤 · 걷기 · 트롯 · 갤럽 · 날기 · 날아 따라가기 · 물 위 · 활공 · 옮김 */
	GRIMOIRE_API EGrimGemewMove DecideFollowMove(const FGrimGemewFollowInput& In, const FGrimGemewFollowTuning& Tuning);

	/** 땅 걸음: 목표 자리까지 남은 거리(멈춤 거리 밖) → 걷기 · 트롯 · 갤럽 */
	GRIMOIRE_API EGrimGemewMove PickGroundGait(float Remaining, const FGrimGemewFollowTuning& Tuning);

	/** 같은 간격 프레임 값(누적)을 시각으로 읽기(끝은 잘라냄) */
	GRIMOIRE_API float SampleFrames(const TArray<float>& Frames, float Seconds, float Time);

	/** 되풀이 위상(0 ~ 1)이 Before → Now 로 가며 Target 을 지났나(한 바퀴 넘김 포함) */
	GRIMOIRE_API bool CrossedPhase(float Before, float Now, float Target);

	/** 위상 출처(시간 ↔ 애님)가 바뀐 프레임의 앞 위상 — 건너뛰었으면 Now 를 돌려 그 사이를 지난 것으로 세지 않는다 */
	GRIMOIRE_API float PhaseBefore(float Before, float Now, bool bSourceChanged);

	/** 땅 걸음의 이동 속도(MaxWalkSpeed — 속도 사다리) */
	GRIMOIRE_API float GroundGaitSpeed(EGrimGemewMove Move, bool bCarrying, const FGrimGemewFollowTuning& Tuning);

	/** 날아 따라가기 속도: 주인 속도 + 남은 거리 따라잡기, EscortMinSpeed ~ FlyMaxSpeed */
	GRIMOIRE_API float CalcEscortSpeed(float OwnerSpeed, float Distance2D, const FGrimGemewFollowTuning& Tuning);

	/** 걸음 애님(0 걷기 · 1 트롯 · 2 갤럽) — 지금 걸음에서 문턱 머뭇거림. 트롯 애님이 없으면 0 · 2 만 */
	GRIMOIRE_API int32 PickGaitAnim(float Speed, int32 Current, float TrotMinSpeed, float RunMinSpeed, float Hysteresis, bool bHasTrot);

	/** 날기가 필요한 이동인가(태그 Companion.Ability.Fly) */
	GRIMOIRE_API bool IsFlyingMove(EGrimGemewMove Move);

	/** 주인 둘레의 따라 설 자리(주인 위치 · 바라보는 방향 Yaw, 젬냥이 지금 주인 오른쪽(+)인지 왼쪽인지 — 옆을 바꾸지 않게) */
	GRIMOIRE_API FVector CalcFollowSpot(const FVector& OwnerFeet, float OwnerYaw, const FVector2D& Offset, bool bRightSide);

	// ── 말 ──

	/** 이 종류의 말을 지금 해도 되나 — 싸움 중엔 위험 알리기만, 대화 · 컷신 중엔 말하지 않는다(위험 포함 — 몸짓 · 결정 빛은 따로 한다) */
	GRIMOIRE_API bool CanSpeak(EGrimGemewLineKind Kind, bool bOwnerInCombat, bool bSpeechBlocked);

	/** 갈래 쉬는 시간이 끝났나(LastTime < 0 = 말한 적 없음) */
	GRIMOIRE_API bool IsBranchReady(double LastTime, float CooldownSeconds, double Now);

	/**
	 * 갈래의 줄 하나(행 이름). 기분이 맞는 줄(Mood 비었거나 같음) 중에서, 바로 앞 변형(LastVariant)은 둘 이상일 때 빼고, Roll(0~1)로.
	 * 기분이 맞는 줄이 없으면 기분 없는 줄. 없으면 NAME_None.
	 */
	GRIMOIRE_API FName PickLine(const TArray<TPair<FName, const FGrimGemewLineRow*>>& Rows, FName Branch, EGrimGemewMood Mood, int32 LastVariant, float Roll);

	// ── 선물 ──

	struct FGiftChoice
	{
		FName Item;
		int32 Count = 0;
		/** 채집점 것인가(아니면 선물 표) */
		bool bFromHarvest = false;
	};

	/**
	 * 선물 고르기: 채집점이 준 아이템(없으면 NAME_None) 무게 HarvestWeight + 선물 표의 드문 것 · (배고프면 HungryScale 배) 먹을 것 ·
	 * (채집점이 없을 때만) 대신할 것. Roll · CountRoll 은 0~1. 아무것도 없으면 Item = NAME_None.
	 */
	GRIMOIRE_API FGiftChoice ChooseGift(FName HarvestItem, int32 HarvestCountMin, int32 HarvestCountMax, float HarvestWeight,
		const TArray<const FGrimGemewGiftRow*>& Rows, bool bOwnerHungry, float HungryScale, float Roll, float CountRoll);

	// ── 기분 · 유대(충성도 사건 방식 — 표만 따로) ──

	/** 사건 하나를 센다. 쉬는 시간 · 하루 횟수 안이면 기분 · 유대 · 감정을 바꾸고 true */
	GRIMOIRE_API bool ApplyMoodEvent(FGrimGemewMoodState& State, FName EventId, const FGrimGemewMoodEventRow& Row, double Now, int32 GameDay);

	/** 주기 한 번: 감정 세기가 줄고 기분 값이 쉬는 값 쪽으로 조금 */
	GRIMOIRE_API void TickMood(FGrimGemewMoodState& State, float DeltaSeconds, const FGrimGemewMoodTuning& Tuning);

	/** 지금 보일 감정: 사건 감정(세기 > 0) > 졸림(밤 · 할 일 없음) > 바탕(기분 값 — 서운함 · 평온 · 기쁨) */
	GRIMOIRE_API EGrimGemewMood ResolveMood(const FGrimGemewMoodState& State, bool bSleepyTime, const FGrimGemewMoodTuning& Tuning);

	/** 게임 시가 졸린 시간인가(밤을 넘는 구간도) */
	GRIMOIRE_API bool IsSleepyHour(float Hour, float FromHour, float ToHour);

	/** 이름 ↔ 감정(표 · 콘솔). 모르는 이름이면 false */
	GRIMOIRE_API bool ParseMood(FName Name, EGrimGemewMood& OutMood);
	GRIMOIRE_API FName MoodName(EGrimGemewMood Mood);
	GRIMOIRE_API FGameplayTag MoodTag(EGrimGemewMood Mood);

	// ── 쓰다듬기 ──

	enum class EPetReaction : uint8
	{
		/** 주인 — 좋아함(오늘 PetsPerDay 번까지) */
		Accept,
		/** 주인 — 너무 자주(연출만: 「그만. 털 망가져.」) */
		TooMuch,
		/** 남 — 피함(계약 후에는 파티 친구 허락 — 묶음 2) */
		Dodge
	};
	GRIMOIRE_API EPetReaction DecidePet(bool bIsOwner, int32 PetsToday, int32 PetsPerDay);

	// ── 이름 ──

	/** 이름 다듬기: 앞뒤 공백 · 줄바꿈 · 제어 문자 빼고 MaxLength 글자까지. 비면 빈 문자열(= 「젬냥」) */
	GRIMOIRE_API FString SanitizeName(const FString& Raw, int32 MaxLength);

	// ── 첫 만남(튜토리얼 단계 사건) ──

	enum class EMeetStep : uint8 { None, Appear, StartFollow };
	/** 퀘스트 단계 시작 사건 → 만남 단계 */
	GRIMOIRE_API EMeetStep MeetStepFor(FName QuestId, int32 Step, FName MeetQuestId, int32 AppearStep, int32 FollowStep);

	/** 몸 상태 → 이름(덤프 · 로그) */
	GRIMOIRE_API const TCHAR* StateName(EGrimGemewState State);
	GRIMOIRE_API const TCHAR* FlyName(EGrimGemewFly Fly);
	GRIMOIRE_API const TCHAR* MoveName(EGrimGemewMove Move);
}

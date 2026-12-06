#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "GameplayTagContainer.h"
#include "Core/GrimAttackGuard.h"
#include "GrimBossTypes.generated.h"

GRIMOIRE_API DECLARE_LOG_CATEGORY_EXTERN(LogGrimBoss, Log, All);

/** 보스 상태(복제) — docs/systems/ruin-guardian 「상태」 */
UENUM()
enum class EGrimBossPhase : uint8
{
	Asleep,
	Waking,
	Ready,
	Attack,
	Tired,
	Dead
};

/** 공격이 맞히는 꼴 */
UENUM()
enum class EGrimBossAttackKind : uint8
{
	/** 뿔에서 빛줄기를 부채꼴로 쓴다(멀리) */
	Beam,
	/** 뿔을 낮추고 곧게 달린다(가까이) */
	Charge,
	/** 앞발로 찍어 노린 자리에 빛기둥(넓게) */
	Stomp
};

/** 공격 하나 — Bosses.csv 의 Attacks 칸(줄 순서 = 고르는 차례) */
USTRUCT()
struct GRIMOIRE_API FGrimBossAttack
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Boss")
	FName Name;

	UPROPERTY(EditAnywhere, Category = "Boss")
	EGrimBossAttackKind Kind = EGrimBossAttackKind::Beam;

	/** 동작 이름(AnimPrefix 뒤에 붙인다) — 예고 · 한 번 동작 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	FName Anim;

	/** 예고 뒤 되풀이 동작(돌진 중). 비우면 Anim 하나 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	FName LoopAnim;

	/** 시작에서 맞기 시작까지(초) — 몸짓 · 빛이 이만큼 먼저 보인다(0.8 이상) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float WindupSeconds = 1.f;

	/** 맞는 동안(초). 돌진은 가장 긴 달리기 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float ActiveSeconds = 0.5f;

	/** 공격 전체(초) — 끝나면 지침 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float TotalSeconds = 2.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float Damage = 10.f;

	/** 빛줄기 · 돌진 거리(cm) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float Range = 2000.f;

	/** 빛줄기 반폭(도) · 돌진 · 구르기 맞는 반지름(cm) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float Width = 6.f;

	/** 받는 법(Q444) — 수호자의 큰 공격은 막을 수 없다, 피해야 한다. 표에 적지 않으면 Dodge */
	UPROPERTY(EditAnywhere, Category = "Boss")
	EGrimAttackGuard Guard = EGrimAttackGuard::Dodge;

	/** 빛줄기가 쓰는 반각(도 — 오른 +Sweep → 왼 −Sweep) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float Sweep = 28.f;

	/** 돌진 속도(cm/s) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float Speed = 1200.f;

	/** 맞은 사람을 미는 속도(cm/s, 0 = 안 민다) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float Knockback = 0.f;

	/** 노린 사람이 이 거리 안(cm)일 때만 고른다 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float MinRange = 0.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float MaxRange = 100000.f;

	/** 체력 반 아래(성남)부터만 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	bool bEnragedOnly = false;

	/** 몇 번째 공격마다 한 번(0 = 늘) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	int32 Every = 0;

	UPROPERTY(EditAnywhere, Category = "Boss")
	FGameplayTag Element;
};

/** 사람 수 → 체력 배율의 한 점 */
USTRUCT()
struct GRIMOIRE_API FGrimBossHealthPoint
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Boss")
	int32 Players = 1;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float Scale = 1.f;
};

/** Content/Grimoire/Data/Bosses.csv 한 줄 — 보스 하나. 값은 모두 제안(사용자 확인 전) */
USTRUCT()
struct GRIMOIRE_API FGrimBossRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Boss")
	FString Note;

	/** 막대에 쓰는 이름 · 칭호 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	FText DisplayName;

	UPROPERTY(EditAnywhere, Category = "Boss")
	FText Title;

	/** 생물 종(같은 종 — Q420) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	FName Species;

	/** 이 보스가 나오는 던전(Dungeons.csv 행) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	TArray<FName> Dungeons;

	/** 던전 자리(입구 아래) 원점에서 보스가 잠드는 방 가운데 바닥까지(cm) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	FVector HomeOffset = FVector::ZeroVector;

	/** 잠든 보스가 보는 방향 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float HomeYaw = 180.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float BaseHealth = 1500.f;

	/** 사람 수 배율 점(사이는 곧게) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	TArray<FGrimBossHealthPoint> HealthScale;

	/** 방 가운데에서 이 거리(cm) 안에 사람이 오면 깨어난다 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float WakeRadius = 900.f;

	/** 방 반지름(cm) — 이 안에 선 사람이 없으면 되돌아간다 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float ArenaRadius = 1800.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float ResetSeconds = 6.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float WakeSeconds = 2.f;

	/** 공격 뒤 서 있는 시간 = 약한 곳이 드러나는 시간(초) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float TiredSeconds = 2.5f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float WeakSpotMultiplier = 2.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float EnrageHealthRatio = 0.5f;

	/** 준비에서 다음 공격까지(초) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float ReadySeconds = 1.f;

	/** 서서 도는 빠르기(도/초) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float TurnRate = 150.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float WalkSpeed = 147.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	TArray<FGrimBossAttack> Attacks;

	/** 동작 에셋 경로 앞부분(+ 이름) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	FString AnimPrefix;

	/** 보상 상자(Chests.csv 행)와 집 자리에서의 자리(보스가 보는 쪽 기준 — X 앞 · Y 오른쪽) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	FName ChestId;

	UPROPERTY(EditAnywhere, Category = "Boss")
	FVector ChestOffset = FVector(-900.0, 0.0, 0.0);

	/** 뿔의 맞는 공 반지름(cm)과, 뼈가 없을 때(그리지 않는 서버) 몸 가운데에서의 어림 자리 — 고개 든 때 · 지친 때 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float HornRadius = 55.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	FVector HornOffset = FVector(200.0, 0.0, 240.0);

	UPROPERTY(EditAnywhere, Category = "Boss")
	FVector HornTiredOffset = FVector(230.0, 0.0, 40.0);

	/** horn 뼈 자리에서 뿔 가운데까지(뼈 공간 cm) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	FVector HornBoneOffset = FVector::ZeroVector;

	/** 뿔 빛(MI_Unicorn 의 기본 값에 곱함 — Q435 답 전이라 기본 값은 그대로) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float SleepGlowScale = 1.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float WindupGlowScale = 2.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float EnragedGlowScale = 1.6f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float TiredGlowScale = 3.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	FLinearColor TiredTint = FLinearColor(0.55f, 0.8f, 1.f);

	/** 공격 빛(빛줄기 · 고리 · 빛기둥) 색 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	FLinearColor AttackColor = FLinearColor(1.f, 0.85f, 0.5f);

	/** R 의 방이 오기 전: 둥근 임시 방을 스폰한다 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	bool bTempArena = true;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float ArenaHeight = 1400.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	int32 PillarCount = 6;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float PillarRing = 1150.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	float PillarRadius = 100.f;

	/** 임시 방 빛 — 점광원 하나의 세기(cd)와 수 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float ArenaLightIntensity = 40.f;

	UPROPERTY(EditAnywhere, Category = "Boss")
	int32 ArenaLightCount = 4;

	/** 임시 방의 자동 노출 하한(EV100). −50 아래(−99)면 묶지 않고 엔진 자동 노출에 맡긴다(Q437 라 — 지금 값). 묶을 때는 유적 첫 방의 DgnLook 하한 −1 과 견준다 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float ArenaMinExposure = -1.f;

	/** 임시 방의 자동 노출 상한(EV100). −50 아래(−99)거나 하한보다 낮으면 묶지 않는다. 하한과 같으면 노출이 고정된다 */
	UPROPERTY(EditAnywhere, Category = "Boss")
	float ArenaMaxExposure = -99.f;

	/** 임시 방으로 건너가는 빛의 문 — 던전 원점에서의 자리(R 의 방에 잇기 전까지. 지금 유적은 양초 문 뒤 막다른 칸) */
	UPROPERTY(EditAnywhere, Category = "Boss")
	FVector GateOffset = FVector(750.0, 0.0, 0.0);
};

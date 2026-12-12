#pragma once

#include "CoreMinimal.h"
#include "GameplayTagContainer.h"
#include "NativeGameplayTags.h"
#include "GrimHunterTypes.generated.h"

GRIMOIRE_API DECLARE_LOG_CATEGORY_EXTERN(LogGrimHunters, Log, All);

namespace GrimHunterTags
{
	/** 방어막을 편 대상 — 사냥꾼 투사체가 막힌다. 방어 마법 스쿠툼(M7)이 생기면 펴는 동안 붙인다. 지금은 Grim.Hunters.Shield 가 붙인다 */
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Shielded);
	/** 사냥꾼 볼트 정의(DA_HunterSpell_*)의 SpellTag · CooldownTag — Scripts/Factions/make_hunter_spells.py 가 쓴다 */
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Spell_Hunter_Fire);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Spell_Hunter_Wind);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Spell_Hunter_Dark);
	GRIMOIRE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Cooldown_Spell_Hunter);
}

/** 사냥꾼 종류(Hunters.csv 의 Role) — docs/systems/hunters 「세 종류」 */
UENUM(BlueprintType)
enum class EGrimHunterRole : uint8
{
	/** 추적자 — 멀리서 불 · 바람, 생물을 안 노림 */
	Tracker,
	/** 도살자 — 가까이서 세게, 느림, 가까운 생물을 먼저 침 */
	Butcher,
	/** 대장 — 어둠 마법, 체력 반에서 폭주, 부하 둘을 부름 */
	Officer
};

/** 생각의 상태 — 순찰 → 알아챔 → 싸움 → 돌아가기. 쓰러짐은 끝 */
UENUM(BlueprintType)
enum class EGrimHunterState : uint8
{
	Patrol,
	Alert,
	Fight,
	Return,
	Down
};

/** 이번 생각에서 걷는 방식 */
UENUM(BlueprintType)
enum class EGrimHunterMove : uint8
{
	Hold,
	Wander,
	Approach,
	Retreat,
	Strafe,
	GoHome
};

/** 생물을 노리나 */
UENUM(BlueprintType)
enum class EGrimHunterCreaturePolicy : uint8
{
	/** 안 노림 — 나를 친 생물에게만 되갚는다 */
	Ignore,
	/** 보이는 가장 가까운 생물을 플레이어보다 먼저 */
	NearestFirst
};

/** 말풍선 줄(표의 Line* 칸) */
UENUM(BlueprintType)
enum class EGrimHunterLine : uint8
{
	None,
	Alert,
	Lost,
	Enrage,
	Down
};

/** 투사체가 무엇에 맞았나 */
enum class EGrimHunterHit : uint8
{
	/** 마법 투사체 그대로(피해 · 자극 · 터짐) */
	Normal,
	/** 다른 사냥꾼 — 지나간다 */
	PassThrough,
	/** 방어막 — 피해 0 · 자극 없음, 터짐 큐만 */
	Blocked
};

/** Hunters.csv 한 줄 — 사냥꾼 한 종류. 수치는 모두 제안(잠정) */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimHunterDef
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FName Id;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FString DisplayName;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") EGrimHunterRole Role = EGrimHunterRole::Tracker;

	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float MaxHealth = 60.f;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float WalkSpeed = 200.f;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float RunSpeed = 400.f;

	/** 보는 거리 · 각(전체 각, 도). HearRadius 안은 각과 상관없이 알아챈다 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float SightRadius = 2500.f;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float SightAngle = 120.f;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float HearRadius = 600.f;
	/** 마지막으로 본 뒤 이만큼이면 놓친다 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float LoseSightSeconds = 6.f;
	/** 집(스폰 자리)에서 이만큼 넘게 멀어지면 돌아간다 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float LeashRadius = 4000.f;
	/** 순찰 때 집 둘레를 걷는 반경 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float PatrolRadius = 600.f;

	/** 싸울 때 지키는 거리 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float KeepMin = 1200.f;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float KeepMax = 2000.f;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float AttackRange = 2500.f;

	/** 쓰는 마법(정의 경로 또는 짧은 이름 — UGrimHunterSettings::SpellFolder · SpellAssetPrefix). 여럿이면 차례로 번갈아 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") TArray<FString> Spells;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float Damage = 8.f;
	/** 완드 빛 — 쏘기 전에 보이는 시간 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float CastWindup = 0.8f;
	/** 쏜 뒤 다음 시전까지 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float CastCooldown = 2.5f;
	/**
	 * 감전 · 기절(UGrimHunterSettings::StunTags)이 풀린 뒤 이 초 동안은 다시 걸려도 예고를 끊지 않고 시전도 막지 않는다(걸음은 마법 쪽이 멈춘다).
	 * 0 = 없음. 대장은 임시 6 초(메인 12-11) — 풀멘을 예고에 맞춰 쓰면 공격 대부분을 지울 수 있어서. 풀멘을 쓰는 봇이 생기면 잰다
	 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float ShockImmuneSeconds = 0.f;

	UPROPERTY(BlueprintReadOnly, Category = "Hunter") EGrimHunterCreaturePolicy Creatures = EGrimHunterCreaturePolicy::Ignore;

	/** 0 = 폭주 없음. 체력 비율이 이 아래로 처음 내려가면 한 번 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float EnrageHealthRatio = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float EnrageCooldownScale = 1.f;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float EnrageDamageScale = 1.f;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float EnrageWindupScale = 1.f;

	/** 처음 싸움에 들어갈 때 부르는 부하 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FName MinionKind;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") int32 MinionCount = 0;
	/** 혼자일 때(게임의 사람 수 < UGrimDungeonSettings.PartyPlayers) 부르는 부하 수(Q456 「혼자면 적 수를 줄임」). -1 = MinionCount 그대로 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") int32 MinionCountSolo = -1;
	/** 부하를 부르는 체력 비율 — 싸우는 중 체력이 이 아래로 내려가면 한 번 부른다. 1 = 싸움에 들어가자마자(예전 동작).
	 *  12-11 별빛 신전 노치트 판 12: 혼자 3서클이 대장 + 부하에게 49 초에 쓰러짐 → 대장 0.5(처음엔 하나만 상대) */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float MinionHealthRatio = 1.f;
	/** 부하가 있을 수 있나 — 여럿 칸이나 혼자 칸 어느 하나라도 1 이상(혼자만 부르는 DgnOfficer: 0 · 1) */
	bool HasMinions() const
	{
		return (MinionCount > 0 || MinionCountSolo > 0) && !MinionKind.IsNone();
	}
	/** 지금 부하를 부를 때인가 — 부하가 있고, 아직 안 불렀고, 체력이 문턱 이하. 몇을 부를지는 사람 수로 MinionCountFor 가 정한다(0 이면 안 나옴)
	 *  12-12 사슬 69: 예전엔 MinionCount > 0 만 봐 「혼자 1 · 여럿 0」 인 DgnOfficer 가 혼자일 때도 부르지 않았다 */
	bool WantsMinions(bool bMinionsCalled, float HealthRatio) const
	{
		return HasMinions() && !bMinionsCalled && HealthRatio <= MinionHealthRatio;
	}

	/** 사람 수에 맞춘 부하 수 — 혼자(Players < PartyPlayers)면 MinionCountSolo(있으면) */
	int32 MinionCountFor(int32 Players, int32 PartyPlayers) const
	{
		return Players < PartyPlayers && MinionCountSolo >= 0 ? MinionCountSolo : MinionCount;
	}

	/** 몸의 속성(맞을 때 상성 — 비우면 없음). 예: Element.Dark */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FName BodyElement;

	/** 겉모습: 외형 규칙(NpcAppearanceRules.csv) · 옷 색(AppearancePalettes.csv 의 Cloth) · 고리 수 · 안감 속성 이름 · 완드 빛 색 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FName AppearanceRule;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FName ClothPrimary;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FName ClothSecondary;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") int32 Circle = 3;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FString WandElement;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FLinearColor GlowColor = FLinearColor(0.9f, 0.35f, 0.15f);

	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FString LineAlert;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FString LineLost;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FString LineEnrage;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FString LineDown;

	/** HunterLoot.csv 의 줄 */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FName Loot;

	const FString& GetLine(EGrimHunterLine Line) const;
};

/** 소지품 한 칸 — 「아이템:개수(1-2):확률」 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimHunterLootEntry
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FName Item;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") int32 Min = 1;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") int32 Max = 1;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float Chance = 1.f;
};

/** HunterLoot.csv 한 줄 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimHunterLootRow
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FName Id;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") int32 SolMin = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") int32 SolMax = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float SolChance = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") TArray<FGrimHunterLootEntry> Belongings;
	/** 책 아이템 ID 후보(하나를 고른다) */
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") TArray<FName> Skillbooks;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") float SkillbookChance = 0.f;
};

USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimHunterLootDrop
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Hunter") FName Item;
	UPROPERTY(BlueprintReadOnly, Category = "Hunter") int32 Count = 0;
};

/** 두 표를 읽은 것 */
struct GRIMOIRE_API FGrimHunterCatalog
{
	TMap<FName, FGrimHunterDef> Hunters;
	TMap<FName, FGrimHunterLootRow> Loot;

	const FGrimHunterDef* FindHunter(FName Id) const { return Hunters.Find(Id); }
	const FGrimHunterLootRow* FindLoot(FName Id) const { return Loot.Find(Id); }
};

/** 생각 한 번의 입력 — 액터가 모은다 */
struct GRIMOIRE_API FGrimHunterSenses
{
	/** 이 사냥꾼이 속한 잠기는 싸움 방(EnemyTag)이 잠겨 있다 — 놓침 · 줄로 집에 돌아가지 않는다(12-11 신전 E1, QA-DGN-063) */
	bool bArenaLocked = false;
	EGrimHunterState State = EGrimHunterState::Patrol;
	/** 지금 상태에 머문 시간 */
	float StateSeconds = 0.f;

	bool bHasTarget = false;
	bool bTargetVisible = false;
	float TargetDistance = 0.f;
	/** 마지막으로 본 뒤(−1 = 본 적 없음) */
	float SecondsSinceSeen = -1.f;
	/** 최근에 맞았다(맞힌 이를 기억하는 동안) */
	bool bProvoked = false;

	float HomeDistance = 0.f;
	float HealthRatio = 1.f;
	bool bEnraged = false;
	bool bMinionsCalled = false;

	/** 쉬는 시간이 끝났고 지금 시전 중이 아니다 */
	bool bCastReady = false;
	bool bCasting = false;
	/** 나나 대상이 전투 금지 구역(Zone.NoCombat) */
	bool bCombatBlocked = false;

	/** 돌아가다 갇혔다(ReturnStuckSeconds 동안 집에 못 가까워짐) — 집에 닿거나 옮겨질 때까지 붙는다 */
	bool bStranded = false;
	/** 가장 가까운 플레이어까지(−1 = 없음) */
	float NearestPlayerDistance = -1.f;
};

/** 생각 한 번의 결과 */
struct GRIMOIRE_API FGrimHunterDecision
{
	EGrimHunterState State = EGrimHunterState::Patrol;
	EGrimHunterMove Move = EGrimHunterMove::Hold;
	bool bCast = false;
	bool bEnrage = false;
	bool bCallMinions = false;
	/** 갇혀 집에 못 가니 집 자리로 옮긴다(서버) */
	bool bWarpHome = false;
	EGrimHunterLine Line = EGrimHunterLine::None;
};

/** 돌아감에서 집에 가까워지는지 본다(GrimHunterMath::UpdateReturnWatch) */
struct GRIMOIRE_API FGrimHunterReturnWatch
{
	/** 지금까지 가장 가까웠던 집 거리(−1 = 아직 안 봄) */
	float BestDistance = -1.f;
	/** 그 거리를 처음 찍은 때 */
	double Since = 0.0;

	void Reset() { BestDistance = -1.f; Since = 0.0; }
};

/** 대상 후보 하나(보는 거리 안에 있는 것만 넣는다) */
struct GRIMOIRE_API FGrimHunterCandidate
{
	bool bCreature = false;
	float Distance = 0.f;
	bool bVisible = false;
	/** 나를 친 이(기억하는 동안) */
	bool bProvoker = false;
	/** 지금 노리는 대상 */
	bool bCurrent = false;
};

/** 순수 계산 — 액터를 모른다(자동화 테스트 Grimoire.Hunters.*) */
namespace GrimHunterMath
{
	/** 생각 한 번. AlertSeconds = 알아챔에 머무는 시간, HomeArriveRadius = 집에 왔다고 보는 거리,
	 *  LeashReengageMargin = 줄 밖으로 나가 돌아가는 사냥꾼이 다시 싸우려면 줄보다 이만큼 더 안쪽이어야 한다(줄 끝에서 싸움 ↔ 돌아감이 오가지 않게) */
	GRIMOIRE_API FGrimHunterDecision Decide(const FGrimHunterDef& Def, const FGrimHunterSenses& Senses, float AlertSeconds, float HomeArriveRadius, float LeashReengageMargin = 0.f,
		float StrandedWarpClearRadius = 0.f);

	/** 돌아감 한 번 살핌: 집 거리가 지금까지 가장 가까운 것보다 ProgressDistance 넘게 줄면 다시 세고, StuckSeconds 동안 못 줄면 참(갇힘). StuckSeconds ≤ 0 이면 늘 거짓 */
	GRIMOIRE_API bool UpdateReturnWatch(FGrimHunterReturnWatch& Watch, float HomeDistance, double Now, float StuckSeconds, float ProgressDistance);

	/** 대상 고르기: 나를 친 이 → 지금 대상 → 종류의 규칙(생물 먼저 / 플레이어만). 없으면 INDEX_NONE */
	GRIMOIRE_API int32 ChooseTarget(EGrimHunterCreaturePolicy Policy, const TArray<FGrimHunterCandidate>& Candidates);

	/** 보이나: 거리 · 각(싸움 중이면 각을 안 봄) · 가리는 것(bLineClear) */
	GRIMOIRE_API bool CanSee(const FGrimHunterDef& Def, float Distance, float AngleDegrees, bool bLineClear, bool bIgnoreAngle);

	/** 투사체가 맞은 것의 분류 */
	GRIMOIRE_API EGrimHunterHit ClassifyHit(bool bTargetIsHunter, bool bTargetShielded);

	/** 시전 수치(폭주 반영) */
	GRIMOIRE_API float GetWindup(const FGrimHunterDef& Def, bool bEnraged);
	GRIMOIRE_API float GetCooldown(const FGrimHunterDef& Def, bool bEnraged);
	GRIMOIRE_API float GetDamage(const FGrimHunterDef& Def, bool bEnraged);

	/** 「Grain:1-2:0.5|Salt:1:0.4」 → 칸들. 못 읽은 칸은 OutProblems 에 */
	GRIMOIRE_API TArray<FGrimHunterLootEntry> ParseBelongings(const FString& Text, TArray<FString>* OutProblems = nullptr);

	/** 굴림 한 번. IsKnownItem 이 거짓인 이름은 빼고(로그는 부르는 쪽), 빠진 이름은 OutSkipped 에 */
	GRIMOIRE_API TArray<FGrimHunterLootDrop> RollLoot(const FGrimHunterLootRow& Row, FRandomStream& Rng, FName SolItem, TFunctionRef<bool(FName)> IsKnownItem, TArray<FName>* OutSkipped = nullptr);

	GRIMOIRE_API bool ParseHuntersCSV(const FString& CSV, TMap<FName, FGrimHunterDef>& Out, TArray<FString>& OutProblems);
	GRIMOIRE_API bool ParseLootCSV(const FString& CSV, TMap<FName, FGrimHunterLootRow>& Out, TArray<FString>& OutProblems);

	GRIMOIRE_API const TCHAR* StateName(EGrimHunterState State);
	GRIMOIRE_API const TCHAR* MoveName(EGrimHunterMove Move);
}

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "Base/GrimBaseTypes.h"
#include "GrimEnchantTypes.generated.h"

GRIMOIRE_API DECLARE_LOG_CATEGORY_EXTERN(LogGrimEnchant, Log, All);

/** 인챈트가 무엇에 붙나(Enchants.csv 의 Scope) */
UENUM(BlueprintType)
enum class EGrimEnchantScope : uint8
{
	/** 플레이어 능력치에 더한다(장비 GE 하나 — UGrimEnchantEffect) */
	Player,
	/** 그 장비에만(견고 — 닳는 양) */
	Item,
};

/**
 * 인챈트 표(Content/Grimoire/Data/Enchants.csv) 한 행. 행 이름 = 인챈트 ID(`Amplify.Fire` …). 스펙: docs/spec/enchants.
 * 단계값 · 상한은 빈칸이 있어(자가 회복 · 견고) 글로 읽어 숫자로 바꾼다.
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimEnchantRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString DisplayName;

	/** 설명 — 「n」 자리에 그 단계의 값이 들어간다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString Description;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString Category;

	/** 각인 마법 · 소재 속성(Water · Fire · Arcane …) — 재료를 고를 때 쓴다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FName Element;

	/** 붙는 부위, `|` 로 여럿(EGrimEquipSlot 이름) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString Slots;

	/** 함께 못 하는 묶음(한 장비에 하나만). 비면 묶음 없음 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FName ExclusiveGroup;

	/** 능력치 키, `|` 로 여럿(Fire.Power · DamageTaken · MaxHealth …) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString Stat;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString Unit;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	float BaseValue = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	int32 MaxLevel = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString Tier1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString Tier2;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString Tier3;

	/** 여러 장비에 붙은 같은 인챈트 합의 상한(절댓값). 비면 상한 없음 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString StackCap;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	EGrimEnchantScope Scope = EGrimEnchantScope::Player;

	/** 각인대 무작위 가중치(클수록 흔함) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant", meta = (ClampMin = "0"))
	float RollWeight = 1.f;

	/** 거짓이면 각인서 전용(각인대 후보에 안 나옴) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	bool bTableRoll = true;

	/** 켜고 끄기(오픈 베타 — 52줄 가운데 효과 코드가 있는 32줄만 켠다). 끈 줄은 후보에도 효과에도 안 쓴다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	bool bEnabled = false;
};

/** 인챈트 단계 표(Content/Grimoire/Data/EnchantLevels.csv) 한 행. 행 이름 = 단계 번호(1 · 2 · 3). 단계 수는 이 표의 줄 수다. */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimEnchantLevelRow : public FTableRowBase
{
	GENERATED_BODY()

	/** 단계 글자(Ⅰ · Ⅱ · Ⅲ) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString DisplayName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	float ValueScale = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	int32 PowerPoints = 1;

	/** 각인석 수 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant", meta = (ClampMin = "0"))
	int32 OreCost = 1;

	/** 속성 재료 수 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant", meta = (ClampMin = "0"))
	int32 MaterialCount = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FName MaterialGrade;

	/** 각인할 때 드는 마나 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant", meta = (ClampMin = "0"))
	float ManaCost = 0.f;

	/** 이 단계가 후보에 나오는 장비 등급 하한(서클 상한은 Circles.csv 의 MaxEnchantTier 한 곳) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant", meta = (ClampMin = "1"))
	int32 MinGearTier = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString Note;
};

/** 장비에 붙은 인챈트 하나(인챈트 ID + 단계). 아이템의 Enchantments 에는 「Amplify.Fire:1」 꼴의 이름으로 저장한다. */
struct GRIMOIRE_API FGrimEnchantRef
{
	FName Id;
	int32 Level = 1;

	FGrimEnchantRef() = default;
	FGrimEnchantRef(FName InId, int32 InLevel) : Id(InId), Level(InLevel) {}

	bool IsValid() const { return !Id.IsNone() && Level > 0; }
	bool operator==(const FGrimEnchantRef& Other) const { return Id == Other.Id && Level == Other.Level; }

	/** 「Id:단계」 */
	FName Encode() const;

	/** 「Id:단계」 또는 「Id」(단계 1)를 읽는다. 빈 이름이면 false */
	static bool Parse(FName Encoded, FGrimEnchantRef& Out);

	/** 아이템의 이름 배열 → 인챈트(못 읽은 것은 버린다) */
	static TArray<FGrimEnchantRef> ParseAll(const TArray<FName>& Encoded);
};

/** 읽은 인챈트 하나 */
struct GRIMOIRE_API FGrimEnchantDefinition
{
	FName Id;
	FGrimEnchantRow Row;
	/** 단계별 값(1 단계 = [0]) */
	TArray<float> Values;
	/** 상한(절댓값) — bHasCap 이 거짓이면 없음 */
	float StackCap = 0.f;
	bool bHasCap = false;
	/** EGrimEquipSlot 비트 */
	uint32 SlotMask = 0;
	TArray<FName> Stats;

	bool CanGoOn(EGrimEquipSlot Slot) const { return (SlotMask & (1u << static_cast<uint32>(Slot))) != 0; }
	bool CanRollOnTable() const { return Row.bEnabled && Row.bTableRoll && Row.RollWeight > 0.f; }
	int32 GetMaxLevel() const { return Values.Num(); }
	/** 그 단계의 값(범위 밖은 가장 가까운 단계) */
	float GetValue(int32 Level) const;
	FText GetDisplayName() const;
};

/** 읽은 단계 하나 */
struct GRIMOIRE_API FGrimEnchantLevel
{
	int32 Level = 1;
	FGrimEnchantLevelRow Row;
};

/** 인챈트 · 단계 표를 묶은 것(표 검사도 여기서 — Grimoire.Enchant.Table) */
struct GRIMOIRE_API FGrimEnchantDatabase
{
	TMap<FName, FGrimEnchantDefinition> Enchants;
	/** 표 순서(무작위가 늘 같은 순서로 돌게) */
	TArray<FName> Order;
	/** 단계 1 부터 차례로 */
	TArray<FGrimEnchantLevel> Levels;

	const FGrimEnchantDefinition* Find(FName Id) const { return Enchants.Find(Id); }
	const FGrimEnchantLevel* FindLevel(int32 Level) const { return Levels.IsValidIndex(Level - 1) ? &Levels[Level - 1] : nullptr; }
	int32 GetLevelCount() const { return Levels.Num(); }
	/** 단계 글자(표에 없으면 숫자) */
	FString GetLevelText(int32 Level) const;

	/** 켠 줄 수 */
	int32 CountEnabled() const;

	/** CSV 두 개로 만든다. 문제(모르는 부위 · 능력치 · 단계 수 어긋남 …)는 OutProblems. 문제가 없으면 true */
	static bool BuildFromCSV(const FString& EnchantsCSV, const FString& LevelsCSV, FGrimEnchantDatabase& Out, TArray<FString>& OutProblems);
};

/**
 * 능력치 키(Enchants.csv 의 Stat). 효과 코드가 있는 키만 「지원」 — 켠 줄(bEnabled)의 키가 지원 밖이면 표 문제로 본다.
 *  - <속성>.Power · SpellPower — 주는 피해 %(피해 계산 한 곳, UGrimDamageExecution)
 *  - <속성>.DamageTaken · DamageTaken — 받는 피해 %(같은 곳)
 *  - MaxHealth · HealthRegen · ColdResist · HeatResist · DiseaseResist · MaxMana · ManaCost · ManaRegen — 이미 있는 능력치에 GE
 *  - DurabilityWear — 그 장비가 닳는 양 %(UGrimEquipmentComponent::Wear)
 */
namespace GrimEnchantStats
{
	/** 속성 키 11(10속성 + Arcane = 무속성) — 위력 키는 모두, 받는 피해 키는 Arcane 을 뺀 10 */
	GRIMOIRE_API const TArray<FName>& GetElementKeys();

	GRIMOIRE_API FName PowerKey(FName Element);
	GRIMOIRE_API FName TakenKey(FName Element);

	GRIMOIRE_API extern const FName SpellPower;
	GRIMOIRE_API extern const FName DamageTaken;
	GRIMOIRE_API extern const FName MaxHealth;
	GRIMOIRE_API extern const FName HealthRegen;
	GRIMOIRE_API extern const FName ColdResist;
	GRIMOIRE_API extern const FName HeatResist;
	GRIMOIRE_API extern const FName DiseaseResist;
	GRIMOIRE_API extern const FName MaxMana;
	GRIMOIRE_API extern const FName ManaCost;
	GRIMOIRE_API extern const FName ManaRegen;
	GRIMOIRE_API extern const FName DurabilityWear;
	/** 「순수 증폭」의 둘째 키. 기본 공격은 무속성 마법이라 Arcane.Power 가 이미 맡는다 — 두 번 곱하지 않게 효과 없이 받아 준다 */
	GRIMOIRE_API extern const FName BasicAttackPower;

	GRIMOIRE_API bool IsSupported(FName Stat);
}

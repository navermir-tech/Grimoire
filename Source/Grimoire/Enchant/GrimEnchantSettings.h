#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GameplayTagContainer.h"
#include "Enchant/GrimEnchantTypes.h"
#include "GrimEnchantSettings.generated.h"

/**
 * 공격 속성 태그 이름 → 인챈트 속성 키(Fire …). 정확히 같은 이름만 맞춘다(물 Element.Water 와 얼음 Element.Water.Ice 가 섞이지 않게).
 * 태그가 아니라 이름으로 든다 — 얼음 · 흑마법 · 빛(Radiance)처럼 아직 등록되지 않은 태그도 미리 적어 둘 수 있고, 태그가 생기면 그대로 맞는다.
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimEnchantElementKey
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FName Tag;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FName Key;
};

/** 인챈트 속성 → 각인 재료(아이템 ID 또는 「#묶음」). 개수는 단계 표 MaterialCount */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimEnchantMaterial
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FName Element;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString Item;
};

/** 묶음 이름(Enchants.csv 의 ExclusiveGroup → 화면 글 — Q54 「묶음 꼬리표」) */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimEnchantGroupName
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FName Group;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enchant")
	FString DisplayName;
};

/**
 * 인챈트 · 각인대 설정(갈래 E — docs/systems/enchant). 정본은 Config/DefaultGame.ini [/Script/Grimoire.GrimEnchantSettings].
 * 인챈트 줄 · 단계는 Content/Grimoire/Data 의 Enchants.csv · EnchantLevels.csv, 칸 수 · 최고 단계는 Equipment.csv, 서클 상한은 Circles.csv.
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Enchant"))
class GRIMOIRE_API UGrimEnchantSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimEnchantSettings* Get() { return GetDefault<UGrimEnchantSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Grimoire"); }

	/** 표 두 개를 한 번 읽어 둔다(문제는 로그 Error) */
	static const FGrimEnchantDatabase& GetDatabase();

	/** 다시 읽게 한다(콘솔 Grim.Enchant.Reload) */
	static void ReloadData();

	/** 그 공격 속성 태그의 인챈트 속성 키. 태그가 없거나 모르면 Arcane(무속성) */
	FName GetElementKey(const FGameplayTag& AttackElement) const;
	/** 같은 일을 태그 이름으로(등록 전 태그도 — 테스트 · 표 검사용) */
	FName GetElementKeyByName(FName AttackElementName) const;

	/** 그 인챈트 속성의 각인 재료(아이템 ID 또는 #묶음) */
	FString GetMaterialFor(FName Element) const;

	/** 묶음 화면 이름(없으면 그 이름 그대로) */
	FString GetGroupDisplayName(FName Group) const;

	UPROPERTY(Config, EditAnywhere, Category = "Data")
	FString EnchantsCSV = TEXT("Grimoire/Data/Enchants.csv");

	UPROPERTY(Config, EditAnywhere, Category = "Data")
	FString LevelsCSV = TEXT("Grimoire/Data/EnchantLevels.csv");

	/** 각인석 아이템 ID(Items.csv) — 개수는 단계 표 OreCost */
	UPROPERTY(Config, EditAnywhere, Category = "Cost")
	FName StoneItem = TEXT("EnchantStone");

	/** 속성별 재료가 없을 때 쓰는 재료 */
	UPROPERTY(Config, EditAnywhere, Category = "Cost")
	FString DefaultMaterial = TEXT("Managrass");

	UPROPERTY(Config, EditAnywhere, Category = "Cost")
	TArray<FGrimEnchantMaterial> ElementMaterials;

	UPROPERTY(Config, EditAnywhere, Category = "Effect")
	TArray<FGrimEnchantElementKey> ElementKeys;

	/** 인챈트가 줄이는 받는 피해의 전체 상한(보호 · 속성 저항을 곱한 뒤 — 스펙 「전체 상한」 50 %) */
	UPROPERTY(Config, EditAnywhere, Category = "Effect", meta = (ClampMin = "0", ClampMax = "1"))
	float MaxDamageReduction = 0.5f;

	/** 각인대 후보 수(스펙 3) */
	UPROPERTY(Config, EditAnywhere, Category = "Table", meta = (ClampMin = "1"))
	int32 CandidateCount = 3;

	/** 숨은 덤: 빈칸이 더 있으면 빈칸마다 이 확률로 하나 더 붙는다(스펙 30 %) */
	UPROPERTY(Config, EditAnywhere, Category = "Table", meta = (ClampMin = "0", ClampMax = "1"))
	float BonusEnchantChance = 0.3f;

	/** 각인대 곁 판정: 시설을 여는 거리 + 이만큼(화면을 연 채 조금 물러나도 되게) */
	UPROPERTY(Config, EditAnywhere, Category = "Table", meta = (ClampMin = "0", Units = "cm"))
	float ReachExtra = 200.f;

	UPROPERTY(Config, EditAnywhere, Category = "Table")
	TArray<FGrimEnchantGroupName> GroupNames;
};

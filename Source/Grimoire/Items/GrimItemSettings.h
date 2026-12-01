#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "InputCoreTypes.h"
#include "Items/GrimItemTypes.h"
#include "GrimItemSettings.generated.h"

/**
 * 아이템 · 가방 · 요리 설정 — 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimItemSettings].
 * 아이템 · 요리 표는 Content/Grimoire/Data 의 CSV(런타임에 읽는다 — 퀘스트 표와 같은 방식).
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Items"))
class GRIMOIRE_API UGrimItemSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimItemSettings* Get() { return GetDefault<UGrimItemSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/** 표 두 개를 한 번 읽어 둔다. 문제는 로그(Error)에 남기고 읽은 만큼 쓴다. */
	static const FGrimItemDatabase& GetDatabase();

	/** 다시 읽게 한다(콘솔 Grim.Items.Reload) */
	static void ReloadData();

	/** Content 기준 경로의 파일을 읽는다 */
	static bool LoadContentFile(const FString& RelativePath, FString& OutText);

	/** 옛 아이템 ID → 지금 ID(ItemIdRedirects). 없으면 그대로 — 세이브 읽기(FGrimItemInstance::Serialize)가 부른다 */
	static FName ResolveItemId(FName ItemId);

	// ───── 표 (Content 폴더 기준) ─────

	UPROPERTY(Config, EditAnywhere, Category = "Tables")
	FString ItemsCSV = TEXT("Grimoire/Data/Items.csv");

	UPROPERTY(Config, EditAnywhere, Category = "Tables")
	FString RecipesCSV = TEXT("Grimoire/Data/Recipes.csv");

	/**
	 * 이름을 바꾼 아이템의 옛 ID → 새 ID. 세이브(가방 · 장비 · 상자 · 냄비 · 바닥 아이템)를 읽을 때 바꿔 끼운다.
	 * 예: 스킬북 아이템을 스킬북 목록 이름으로 맞춤(2026-12-01) — Skillbook_CreatureStorage → Skillbook_Custodia.
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Tables")
	TMap<FName, FName> ItemIdRedirects;

	// ───── 가방 ─────

	/** 플레이어 가방 칸 수(고정 — 늘리기 · 무게 제한은 M4) */
	UPROPERTY(Config, EditAnywhere, Category = "Inventory", meta = (ClampMin = "1", ClampMax = "200"))
	int32 PlayerSlotCount = 24;

	/**
	 * 소지품 화면의 탭 클래스(UGrimInventoryTab 하위, 「가방」 탭 다음에 GetOrder 순으로). 데이터로 등록 — 갈래마다 한 줄씩 더한다.
	 * 코드로는 UGrimInventoryWidget::RegisterTabClass.
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Inventory", meta = (MetaClass = "/Script/Grimoire.GrimInventoryTab"))
	TArray<FSoftClassPath> InventoryTabClasses;

	/** 가방 화면 키. 호그와트 레거시 PC 배치: 소지품(Inventory) = L, 장비(Gear) = I — 장비 화면(M4)에 I 를 남긴다 */
	UPROPERTY(Config, EditAnywhere, Category = "Input")
	FKey BagKey = EKeys::L;

	/** 줍기 · 냄비에 넣기 키 — 침대 · NPC 와 같이 「다가가 F」(마법 상호작용의 예외) */
	UPROPERTY(Config, EditAnywhere, Category = "Input")
	FKey InteractKey = EKeys::F;

	// ───── 줍기 · 버리기 ─────

	/** 다가가 F 로 주울 수 있는 거리(폰 위치 기준) */
	UPROPERTY(Config, EditAnywhere, Category = "Pickup", meta = (ClampMin = "0", Units = "cm"))
	float PickupRadius = 220.f;

	/** 서버가 줍기 · 넣기 요청을 받을 때 거리 여유(클라이언트 위치 오차) */
	UPROPERTY(Config, EditAnywhere, Category = "Pickup", meta = (ClampMin = "0", Units = "cm"))
	float ServerReachSlack = 150.f;

	/** 가까이 가면 저절로 줍기(Q151 — 서버 UGrimItemSubsystem 의 거리 검사). 끄면 F 로만 */
	UPROPERTY(Config, EditAnywhere, Category = "Pickup")
	bool bAutoPickup = true;

	/** 저절로 줍는 거리(폰 위치 기준) */
	UPROPERTY(Config, EditAnywhere, Category = "Pickup", meta = (ClampMin = "0", Units = "cm"))
	float AutoPickupRadius = 200.f;

	/** 막 떨어진 것은 이만큼 뒤부터 줍는다(떨어지는 모습을 보게) */
	UPROPERTY(Config, EditAnywhere, Category = "Pickup", meta = (ClampMin = "0", Units = "s"))
	float AutoPickupDelay = 0.6f;

	/** 서버가 저절로 줍기를 보는 간격 */
	UPROPERTY(Config, EditAnywhere, Category = "Pickup", meta = (ClampMin = "0.05", Units = "s"))
	float AutoPickupInterval = 0.25f;

	/** 공격 채집으로 떨어진 것은 친 사람이, 생물 전리품은 마지막 일격(길들인 생물이면 그 주인)이 이 시간 동안 먼저 줍는다(멀티 — Q280). 0 = 우선권 없음 */
	UPROPERTY(Config, EditAnywhere, Category = "Pickup", meta = (ClampMin = "0", Units = "s"))
	float OwnerPriorityWindow = 10.f;

	/** 버린 사람이 이 시간 동안은 저절로 줍지 않는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Pickup", meta = (ClampMin = "0", Units = "s"))
	float DropAutoPickupDelay = 3.f;

	/** 게임 중 땅에 생긴 픽업(전리품 · 공격 채집 · 버린 것 · 요리 결과)은 아무도 안 주우면 이 게임 일수 뒤 사라진다(Q284 — 1 = 48분). 맵에 놓은 픽업은 그대로. 0 = 사라지지 않음 */
	UPROPERTY(Config, EditAnywhere, Category = "Pickup", meta = (ClampMin = "0"))
	float PickupLifetimeGameDays = 1.f;

	/** 사라질 때가 된 픽업을 서버가 보는 간격(초) — 픽업 수만큼 날짜 비교 한 번 */
	UPROPERTY(Config, EditAnywhere, Category = "Pickup", meta = (ClampMin = "0.5", Units = "s"))
	float PickupExpireCheckInterval = 5.f;

	/** 버리면 폰 앞 이 거리에 떨어진다 */
	UPROPERTY(Config, EditAnywhere, Category = "Pickup", meta = (ClampMin = "0", Units = "cm"))
	float DropDistance = 120.f;

	// ───── 요리 (R16) ─────

	/** 바닥의 날고기가 이 반경 안의 불(State.Burning — 모닥불 · 아궁이, 양초 · 폰 제외)로 익는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Cooking", meta = (ClampMin = "0", Units = "cm"))
	float CookHeatRadius = 170.f;

	/** 열을 보는 간격(서버 타이머) */
	UPROPERTY(Config, EditAnywhere, Category = "Cooking", meta = (ClampMin = "0.05", Units = "s"))
	float CookCheckInterval = 0.5f;

	/** 불 세기 1 을 넘는 만큼 빨라진다(세기 3 = 1 + 2 × 이 값 배) — 바람으로 키운 불은 요리가 빠르다 */
	UPROPERTY(Config, EditAnywhere, Category = "Cooking", meta = (ClampMin = "0"))
	float ExtraCookRatePerIntensity = 0.5f;

	/** 불 마법이 직접 닿으면 이 시간 동안 그 세기로 달궈진다 */
	UPROPERTY(Config, EditAnywhere, Category = "Cooking", meta = (ClampMin = "0", Units = "s"))
	float DirectFireHeatSeconds = 4.f;

	/** 이 세기보다 약한 불 자극은 달구지 못한다 */
	UPROPERTY(Config, EditAnywhere, Category = "Cooking", meta = (ClampMin = "0"))
	float DirectFireMinIntensity = 0.3f;

	/** 냄비에 다가가 F 로 재료를 넣을 수 있는 거리 */
	UPROPERTY(Config, EditAnywhere, Category = "Cooking", meta = (ClampMin = "0", Units = "cm"))
	float PotInteractRadius = 260.f;

	/** 냄비 아래 불을 찾는 반경(냄비 위치 기준) — 연금 솥도 같은 값 */
	UPROPERTY(Config, EditAnywhere, Category = "Cooking", meta = (ClampMin = "0", Units = "cm"))
	float PotHeatRadius = 150.f;

	// ───── 연금 솥 (Q231 — AGrimCauldron) ─────

	/** 솥이 이 세기 이상 젖으면(물 마법 · 물 자극 → State.Wet) 물이 찬다 */
	UPROPERTY(Config, EditAnywhere, Category = "Cauldron", meta = (ClampMin = "0.01"))
	float CauldronFillMinWet = 1.f;

	/** 한 번 채운 물로 달이는 횟수(다 쓰면 다시 채운다) */
	UPROPERTY(Config, EditAnywhere, Category = "Cauldron", meta = (ClampMin = "1", ClampMax = "20"))
	int32 CauldronBrewsPerFill = 1;

	// ───── 화면 ─────

	/** 「얻음 · 먹음」 알림 한 줄이 떠 있는 초 */
	UPROPERTY(Config, EditAnywhere, Category = "UI", meta = (ClampMin = "0", Units = "s"))
	float NoticeSeconds = 3.f;

	/** 가방 칸을 이 시간 안에 두 번 누르면 더블클릭(바로 사용). 기본값은 Windows 기본 더블클릭 시간 */
	UPROPERTY(Config, EditAnywhere, Category = "UI", meta = (ClampMin = "0.05", Units = "s"))
	float SlotDoubleClickSeconds = 0.5f;

	/** 묶음(#Meat) 의 화면 이름 — 냄비 안내 「고기 1/1」. 없으면 묶음 ID 그대로 */
	UPROPERTY(Config, EditAnywhere, Category = "UI")
	TMap<FName, FString> GroupDisplayNames;

	/** 묶음 화면 이름(없으면 ID) */
	static FString GetGroupDisplayName(FName Group);
};

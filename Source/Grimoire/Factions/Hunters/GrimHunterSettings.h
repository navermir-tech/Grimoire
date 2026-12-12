#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GameplayTagContainer.h"
#include "Core/GrimAttackGuard.h"
#include "Factions/Hunters/GrimHunterTypes.h"
#include "GrimHunterSettings.generated.h"

class UGrimSpellDefinition;
class UNiagaraSystem;

/**
 * 사냥꾼(M6 갈래 H) — 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimHunterSettings].
 * 종류별 수치는 Content/Grimoire/Data/Hunters.csv, 전리품은 HunterLoot.csv. 설계: docs/systems/hunters.md
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Hunters"))
class GRIMOIRE_API UGrimHunterSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimHunterSettings* Get() { return GetDefault<UGrimHunterSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/** 두 표(처음 한 번 읽는다 — Reload 로 다시) */
	static const FGrimHunterCatalog& GetCatalog();
	static void ReloadCatalog();

	/** 짧은 이름(Fire) 또는 경로를 마법 정의로. 못 찾으면 nullptr(로그는 한 번) */
	const UGrimSpellDefinition* ResolveSpell(const FString& NameOrPath) const;

	/** Content 아래 상대 경로 */
	UPROPERTY(Config, EditAnywhere, Category = "Data")
	FString HuntersCSV = TEXT("Grimoire/Data/Hunters.csv");

	UPROPERTY(Config, EditAnywhere, Category = "Data")
	FString HunterLootCSV = TEXT("Grimoire/Data/HunterLoot.csv");

	/** 표의 짧은 마법 이름 → 정의 경로: <SpellFolder>/<SpellAssetPrefix><이름>.<SpellAssetPrefix><이름> */
	UPROPERTY(Config, EditAnywhere, Category = "Data")
	FString SpellFolder = TEXT("/Game/Grimoire/Magic/Spells/Hunter");

	UPROPERTY(Config, EditAnywhere, Category = "Data")
	FString SpellAssetPrefix = TEXT("DA_HunterSpell_");

	/** 솔 아이템 ID */
	UPROPERTY(Config, EditAnywhere, Category = "Data")
	FName SolItem = TEXT("Solidus");

	/** 생각 간격(서버) */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (ClampMin = "0.05", Units = "s"))
	float ThinkInterval = 0.25f;

	/** 알아챔에 머무는 시간(말풍선을 보고 몸을 돌리는 틈) */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (ClampMin = "0", Units = "s"))
	float AlertSeconds = 0.6f;

	/** 집에 왔다고 보는 거리 */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (ClampMin = "0", Units = "cm"))
	float HomeArriveRadius = 150.f;

	/** 줄(LeashRadius) 밖으로 나가 돌아가는 사냥꾼은 줄보다 이만큼 더 안쪽에 와야 맞아도 다시 싸운다(줄 끝에서 싸움 ↔ 돌아감이 오가지 않게) */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (ClampMin = "0", Units = "cm"))
	float LeashReengageMargin = 800.f;

	/**
	 * 돌아가다 갇힘: 돌아감(Return)에서 이 시간 동안 집에 ReturnProgressDistance 만큼도 가까워지지 못하면 「갇힘」.
	 * 12-12 갈래 Q C3 일곱째 판 — 유적 입구 마루에서 미끄럼 비탈로 쫓아 내려간 셋이 250 초 동안 싸우지도 돌아가지도 못했다. 0 이면 안 본다
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (ClampMin = "0", Units = "s"))
	float ReturnStuckSeconds = 15.f;

	/** 돌아가다 갇힘: 이만큼 집에 가까워지면 다시 센다 */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (ClampMin = "0", Units = "cm"))
	float ReturnProgressDistance = 300.f;

	/**
	 * 갇힌 사냥꾼은 가장 가까운 플레이어가 이보다 멀 때만 집 자리로 옮겨 순찰로 돌아간다(보는 앞에서 사라지지 않게).
	 * 그 안에 플레이어가 있는 동안은 맞으면 줄과 상관없이 다시 싸우고, 싸우다 줄을 넘어도 돌아가지 않는다
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (ClampMin = "0", Units = "cm"))
	float StrandedWarpClearRadius = 3000.f;

	/** 나를 친 이를 기억하는 시간 */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (ClampMin = "0", Units = "s"))
	float ProvokedMemorySeconds = 10.f;

	/** 순찰 때 한 자리에서 쉬는 시간(이 사이에서 고름) */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (Units = "s"))
	FVector2D PatrolPauseSeconds = FVector2D(2.f, 5.f);

	/** 옆걸음 · 물러서기 속도(걷기 속도에 곱함) */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (ClampMin = "0"))
	float StrafeSpeedScale = 0.6f;

	/** 옆걸음 방향을 바꾸는 간격 */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (Units = "s"))
	FVector2D StrafeSwitchSeconds = FVector2D(1.5f, 3.f);

	/** 이만큼 움직이려 했는데 거의 안 움직였으면 막힌 것 — 잠깐 옆으로 비킨다 */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (ClampMin = "0", Units = "s"))
	float StuckSeconds = 1.0f;

	/** 부하를 세우는 거리(대장 둘레) */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (ClampMin = "0", Units = "cm"))
	float MinionSpawnRadius = 250.f;

	/**
	 * 부하 자리를 대장에서 선 검사했는데 벽에 막혀 이보다 가까워지면 그 자리를 버리고 대장 곁(옆 캡슐 하나)에 세운다.
	 * 12-10 신전 E1: 벽 검사 없이 대장 「뒤」에 세워 잠긴 방 벽 너머에 선 부하가 방을 안 열리게 했다(QA-DGN-059)
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (ClampMin = "0", Units = "cm"))
	float MinionMinDistance = 90.f;

	/** 부른 부하가 대장에게서 물려받는 태그의 머리(잠기는 싸움 방 LockRoom_* — 방이 부하도 세고 밖이면 불러들인다). 비우면 안 물려받는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Think")
	FString MinionInheritTagPrefix = TEXT("LockRoom_");

	/** 눈 높이(캡슐 가운데에서) · 대상 가슴 */
	UPROPERTY(Config, EditAnywhere, Category = "Think", meta = (Units = "cm"))
	float EyeHeight = 60.f;

	/** 방어막 — 대상 ASC 에 이 태그 중 하나가 있으면 사냥꾼 투사체가 막힌다(스쿠툼 자리, M7) */
	UPROPERTY(Config, EditAnywhere, Category = "Combat")
	FGameplayTagContainer BlockingTags;

	/** 쓰러지고 사라질 때까지(연출 1.2초 안 — Q405). 이 뒤 전리품이 떨어진다 */
	UPROPERTY(Config, EditAnywhere, Category = "Down", meta = (ClampMin = "0.1", Units = "s"))
	float VanishSeconds = 1.2f;

	/** 사라진 뒤 액터를 지우기까지(연출이 끝나게) */
	UPROPERTY(Config, EditAnywhere, Category = "Down", meta = (ClampMin = "0", Units = "s"))
	float DestroyDelay = 0.6f;

	/** 연출 단계 끝(비율, VanishSeconds 에 곱함): 무릎 · 말려듦 */
	UPROPERTY(Config, EditAnywhere, Category = "Down", meta = (ClampMin = "0", ClampMax = "1"))
	float KneelEnd = 0.3f;

	UPROPERTY(Config, EditAnywhere, Category = "Down", meta = (ClampMin = "0", ClampMax = "1"))
	float CurlEnd = 0.75f;

	/** 무릎 꿇을 때 몸이 가라앉는 깊이 */
	UPROPERTY(Config, EditAnywhere, Category = "Down", meta = (Units = "cm"))
	float KneelDrop = 45.f;

	/** 말려들 때 도는 양(도) */
	UPROPERTY(Config, EditAnywhere, Category = "Down")
	float CurlSpinDegrees = 540.f;

	/** 사라진 자리의 어두운 불티 */
	UPROPERTY(Config, EditAnywhere, Category = "Down")
	TSoftObjectPtr<UNiagaraSystem> VanishEmbers;

	/** 말려들 때 안으로 접히는 어두운 껍질 빛 색 */
	UPROPERTY(Config, EditAnywhere, Category = "Down")
	FLinearColor VanishColor = FLinearColor(0.35f, 0.12f, 0.55f);

	/** 완드 빛(시전 전) — 시작 · 끝 지름, 빛 세기 */
	UPROPERTY(Config, EditAnywhere, Category = "Cast", meta = (Units = "cm"))
	float WandGlowStartSize = 3.f;

	UPROPERTY(Config, EditAnywhere, Category = "Cast", meta = (Units = "cm"))
	float WandGlowEndSize = 16.f;

	UPROPERTY(Config, EditAnywhere, Category = "Cast", meta = (ClampMin = "0"))
	float WandGlowLight = 2500.f;

	/** 볼트의 받는 법(Q444) — 노리는 사람 머리 위 예고 고리의 색 · 겹. 나중에 방어막이 이 값을 본다 */
	UPROPERTY(Config, EditAnywhere, Category = "Cast")
	EGrimAttackGuard BoltGuard = EGrimAttackGuard::Blockable;

	/**
	 * 「움직이지 못하는 상태」 태그 — 이 가운데 하나라도 붙으면 사냥꾼은 예고 중이던 시전을 끊고(재사용 대기는 그대로) 새 시전을 하지 않는다.
	 * 감전(풀멘이 젖은 대상에 — UGrimGE_Shock)과 맨드레이크 기절(UGrimCreatureStunEffect)이 실제로 붙이는 태그. 걸음은 마법 쪽이 멈춘다.
	 * 풀린 뒤 줄별 ShockImmuneSeconds 동안은 다시 걸려도 따르지 않는다(Hunters.csv)
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Cast")
	TArray<FName> StunTags;

	/** 완드를 쥔 뼈. 완드 끝 = 그 뼈 자리 + 몸 방향 기준 WandTipOffset(X 앞 · Y 오른쪽 · Z 위) */
	UPROPERTY(Config, EditAnywhere, Category = "Cast")
	FName WandBone = TEXT("hand_r");

	UPROPERTY(Config, EditAnywhere, Category = "Cast", meta = (Units = "cm"))
	FVector WandTipOffset = FVector(25.f, 0.f, 5.f);

	/** 말풍선이 떠 있는 시간 · 머리 위 높이 */
	UPROPERTY(Config, EditAnywhere, Category = "Speech", meta = (ClampMin = "0", Units = "s"))
	float SpeechSeconds = 3.f;

	UPROPERTY(Config, EditAnywhere, Category = "Speech", meta = (Units = "cm"))
	float SpeechHeight = 120.f;

	// ── 야영지(M6 갈래 Q — docs/systems/hunters#camps) ──

	/** 야영지 표(Content 아래 상대 경로) */
	UPROPERTY(Config, EditAnywhere, Category = "Camp")
	FString CampsCSV = TEXT("Grimoire/Data/HunterCamps.csv");

	/** 서버가 야영지를 살피는 간격 */
	UPROPERTY(Config, EditAnywhere, Category = "Camp", meta = (ClampMin = "0.1", Units = "s"))
	float CampUpdateInterval = 1.f;

	/** 이 거리 안에 서 있는 사람이 오면 편다 · 모두 이보다 멀면 접는다(표의 줄이 0 일 때) */
	UPROPERTY(Config, EditAnywhere, Category = "Camp", meta = (Units = "cm"))
	float CampUnfoldRadius = 7000.f;

	UPROPERTY(Config, EditAnywhere, Category = "Camp", meta = (Units = "cm"))
	float CampFoldRadius = 9000.f;

	/** 야영지 사냥꾼 · 퀘스트 표지에 붙는 태그 머리(뒤에 야영지 이름). 표지 하나는 태그 그대로 — 퀘스트 위치 목표가 찾는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Camp")
	FString CampTagPrefix = TEXT("HunterCamp_");

	/** 야영지를 다 잡았을 때의 퀘스트 이벤트 머리(뒤에 야영지 이름) */
	UPROPERTY(Config, EditAnywhere, Category = "Camp")
	FString CampClearedEventPrefix = TEXT("HunterCamp.Cleared.");

	/** 사냥꾼이 쓰러졌을 때의 퀘스트 이벤트 머리(뒤에 Hunters.csv 줄 — Tracker · Butcher · Officer) */
	UPROPERTY(Config, EditAnywhere, Category = "Camp")
	FString DefeatedEventPrefix = TEXT("Hunter.Defeated.");

	/** 쓰러진 사냥꾼(또는 다 잡힌 야영지 가운데)에서 이 거리 안의 사람 모두에게 퀘스트 이벤트 — 참가자가 잡아도 함께 있는 사람의 목표가 오른다 */
	UPROPERTY(Config, EditAnywhere, Category = "Camp", meta = (Units = "cm"))
	float QuestShareRadius = 6000.f;

	/** 다 잡힌 야영지를 그 야영지의 퀘스트 목표를 기다리는 사람이 펴는 거리 안에 오면 바로 다시 나오게(퀘스트가 하루 막히지 않게) */
	UPROPERTY(Config, EditAnywhere, Category = "Camp")
	bool bCampRespawnForQuest = true;

	/** 야영지 꾸밈(천막 · 모닥불 · 연기 · 불빛) 표 — 크기별 놓을 것. 각 컴퓨터가 자기 화면용으로 띄운다(복제 안 함) */
	UPROPERTY(Config, EditAnywhere, Category = "Camp|Dressing")
	FString CampDressingCSV = TEXT("Grimoire/Data/HunterCampDressing.csv");

	/** 이 컴퓨터의 사람이 이 거리(평면) 안이면 꾸밈을 띄운다 — 길에서 연기 · 불빛이 보이게 펴는 거리보다 멀리 */
	UPROPERTY(Config, EditAnywhere, Category = "Camp|Dressing", meta = (Units = "cm"))
	float CampDressingShowRadius = 25000.f;

	/** 띄운 꾸밈을 이 거리 밖이면 걷는다(띄우는 거리와의 사이는 깜박임 막기) */
	UPROPERTY(Config, EditAnywhere, Category = "Camp|Dressing", meta = (Units = "cm"))
	float CampDressingHideRadius = 30000.f;
};

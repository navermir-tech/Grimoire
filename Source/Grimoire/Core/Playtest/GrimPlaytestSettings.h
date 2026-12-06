#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GrimPlaytestSettings.generated.h"

/**
 * 자동 플레이어의 실력 단계 하나 — docs/dev/playtest 「실력 단계」.
 * 사람이 예고를 보고(반응 시간) 피하기로 마음먹는가(확률) · 얼마나 정확히 겨누는가 · 약한 곳을 노리는가.
 */
USTRUCT()
struct FGrimBotTier
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Bot")
	FName Name;

	/** 예고가 보이고 몸이 움직이기 시작하기까지(초) — 평균 · 흔들림(±) */
	UPROPERTY(EditAnywhere, Category = "Bot")
	float ReactionSeconds = 0.4f;

	UPROPERTY(EditAnywhere, Category = "Bot")
	float ReactionJitter = 0.1f;

	/** 예고를 보고 피하려 하는 확률(나머지는 못 보거나 하던 일을 계속한다) */
	UPROPERTY(EditAnywhere, Category = "Bot")
	float DodgeChance = 0.6f;

	/** 겨눔 흔들림(대상 둘레 cm, 시전마다 새로) */
	UPROPERTY(EditAnywhere, Category = "Bot")
	float AimErrorCm = 80.f;

	/** 보스가 지쳤을 때 뿔을 노리는 확률 */
	UPROPERTY(EditAnywhere, Category = "Bot")
	float HornChance = 0.5f;

	/** 피하는 동안에도 주문을 쓰는가(잘하는 사람) */
	UPROPERTY(EditAnywhere, Category = "Bot")
	bool bCastWhileDodging = false;

	/** 피할 길을 고를 때 기둥 뒤 · 부채꼴 밖을 계산하는가(못하면 그냥 옆으로 달린다) */
	UPROPERTY(EditAnywhere, Category = "Bot")
	bool bSmartEscape = false;

	/** 지킬 거리를 벗어나도 이만큼(초)은 버틴다 — 서툰 사람은 늦게 자리를 고친다 */
	UPROPERTY(EditAnywhere, Category = "Bot")
	float RepositionDelay = 0.5f;
};

/** 표준 구성의 주문 하나 — 배워 두고 슬롯에 넣는다 */
USTRUCT()
struct FGrimBotSpell
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Bot")
	FSoftObjectPath Spell;

	/** 1 ~ 4 슬롯(0 = 넣지 않음 — 기본 공격) */
	UPROPERTY(EditAnywhere, Category = "Bot")
	int32 Slot = 0;

	/** 숙련도 경험(배율 전) — 3서클로 오른 사람의 몫(Circles.csv 3서클 자격 B:2) */
	UPROPERTY(EditAnywhere, Category = "Bot")
	float ProficiencyXP = 0.f;
};

/** 재는 판 하나 */
USTRUCT()
struct FGrimBotScenario
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Bot")
	FName Name;

	/** 사냥꾼: 「종류:수|종류:수」(Grim.Hunters.Spawn). 비우면 보스 판 */
	UPROPERTY(EditAnywhere, Category = "Bot")
	FString Hunters;

	/** 보스 판: Bosses.csv 줄 */
	UPROPERTY(EditAnywhere, Category = "Bot")
	FName Boss;

	/** 사냥꾼이 서는 거리(m) */
	UPROPERTY(EditAnywhere, Category = "Bot")
	float SpawnMeters = 15.f;

	/** 이 시간(초)이 지나도 안 끝나면 「시간 끝」 */
	UPROPERTY(EditAnywhere, Category = "Bot")
	float TimeoutSeconds = 300.f;

	/** 이 판에서 적과 지킬 거리 띠(m). 0 이면 설정의 KeepMetersRanged · KeepMetersBoss */
	UPROPERTY(EditAnywhere, Category = "Bot")
	FVector2D KeepMeters = FVector2D::ZeroVector;
};

/** 자동 플레이테스트(개발 빌드). 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimPlaytestSettings] — docs/dev/playtest */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Playtest Bot"))
class GRIMOIRE_API UGrimPlaytestSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimPlaytestSettings* Get() { return GetDefault<UGrimPlaytestSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Grimoire"); }

	/** 표준 3서클 사람: 레벨(HP · 마나) · 서클 */
	UPROPERTY(Config, EditAnywhere, Category = "Standard")
	int32 StandardLevel = 2;

	UPROPERTY(Config, EditAnywhere, Category = "Standard")
	int32 StandardCircle = 3;

	UPROPERTY(Config, EditAnywhere, Category = "Standard")
	TArray<FGrimBotSpell> StandardSpells;

	/** 판마다 되돌리는 생존 값(배고픔 · 체온 · 피로 — 긴 측정에서 굶주림 · 탈진이 끼지 않게) */
	UPROPERTY(Config, EditAnywhere, Category = "Standard")
	float ResetHunger = 100.f;

	UPROPERTY(Config, EditAnywhere, Category = "Standard")
	float ResetBodyTemperature = 37.f;

	UPROPERTY(Config, EditAnywhere, Category = "Standard")
	float ResetFatigue = 0.f;

	/** 판마다 되돌리는 시각(시, 0 ~ 24). 음수면 그대로. 하루가 48분이라 긴 측정에서 밤이 끼면 체온이 내려 회복이 멈추고 숫자가 흔들렸다(12-06) */
	UPROPERTY(Config, EditAnywhere, Category = "Standard", meta = (ClampMax = "24"))
	float ResetHour = 11.f;

	/** 시작 자리를 정한다(켜면 X · Y · 요, 높이는 처음 선 자리). 끄면 플레이어 시작점 — 샌드박스에는 둘이 있어 실행마다 바뀌고,
	 *  사냥꾼은 플레이어 앞에 나오므로 싸우는 땅이 달라진다(12-06: 대장+넷 중간이 시작점에 따라 0 ~ 40 % 와 60 ~ 80 %) */
	UPROPERTY(Config, EditAnywhere, Category = "Standard")
	bool bFixedStart = true;

	UPROPERTY(Config, EditAnywhere, Category = "Standard", meta = (EditCondition = "bFixedStart"))
	float FixedStartX = 0.f;

	UPROPERTY(Config, EditAnywhere, Category = "Standard", meta = (EditCondition = "bFixedStart"))
	float FixedStartY = 300.f;

	UPROPERTY(Config, EditAnywhere, Category = "Standard", meta = (EditCondition = "bFixedStart"))
	float FixedStartYaw = -90.f;

	/** 바깥 싸움(보스 방 밖)에서 시작 자리로부터 이 반지름(m) 밖으로 나가지 않는다. 0 이면 끔.
	 *  물러나며 옆으로 달리다 샌드박스 바닥 끝(±35 m)에서 떨어져 28초 동안 허공에 있었다 — 대장+넷 높은 실력은 10판 중 8 ~ 10판(12-07 영상 · 로그) */
	UPROPERTY(Config, EditAnywhere, Category = "Bot", meta = (Units = "m"))
	float FieldRadiusMeters = 25.f;

	/** 플레이테스트 동안만 시작 자리 둘레에 까는 넓은 평평한 바닥의 반 너비(m). 0 이면 깔지 않는다(맵을 고치지 않는다).
	 *  샌드박스 바닥(±35 m)에 25 m 묶음을 두니 봇이 판마다 가장자리에 44 ~ 273 번 몰려 사람과 다르게 싸웠다(12-07 m7_1p_out) — 시험장 맵은 남의 점검이 함께 쓴다 */
	UPROPERTY(Config, EditAnywhere, Category = "Bot", meta = (Units = "m"))
	float FieldFloorMeters = 0.f;

	UPROPERTY(Config, EditAnywhere, Category = "Bot")
	TArray<FGrimBotTier> Tiers;

	UPROPERTY(Config, EditAnywhere, Category = "Bot")
	TArray<FGrimBotScenario> Scenarios;

	/** 사냥꾼과 지킬 거리(m) — 추적자 · 대장 / 도살자가 이 안이면 물러난다 */
	UPROPERTY(Config, EditAnywhere, Category = "Bot")
	FVector2D KeepMetersRanged = FVector2D(11.0, 17.0);

	UPROPERTY(Config, EditAnywhere, Category = "Bot")
	float ButcherFleeMeters = 7.f;

	/** 보스와 지킬 거리(m) — 돌진 사거리(12 m) 안쪽이 피하기 쉽다 */
	UPROPERTY(Config, EditAnywhere, Category = "Bot")
	FVector2D KeepMetersBoss = FVector2D(6.0, 10.0);

	/** 마나가 이만큼 아래면 기본 공격만(급할 때 쓸 몫) */
	UPROPERTY(Config, EditAnywhere, Category = "Bot")
	float ManaReserve = 10.f;

	/** 판 사이 쉼(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Bot")
	float GapSeconds = 2.f;

	const FGrimBotTier* FindTier(FName Name) const;
	const FGrimBotScenario* FindScenario(FName Name) const;
};

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "GrimCompanionTypes.generated.h"

GRIMOIRE_API DECLARE_LOG_CATEGORY_EXTERN(LogGrimCompanion, Log, All);

/** 젬냥 기분 — 얼굴 · 표정 시트의 여덟 감정(docs/spec/companion #mood). 연출만 바꾼다(Q264). 태그 Companion.Mood.<이름> 와 같은 차례. */
UENUM(BlueprintType)
enum class EGrimGemewMood : uint8
{
	Calm,
	Joy,
	Curious,
	Surprise,
	Sleepy,
	Wary,
	Sulky,
	Affection,
	Count UMETA(Hidden)
};
ENUM_RANGE_BY_COUNT(EGrimGemewMood, EGrimGemewMood::Count);

/** 서버 상태 기계(복제 — 각 기기의 몸 애님 바탕). docs/systems/companion 「상태」 */
UENUM(BlueprintType)
enum class EGrimGemewState : uint8
{
	/** 튜토리얼 첫 밤: 모닥불 곁에 웅크려 있다(따라오지 않음, Q248) */
	FirstNight,
	/** 주인을 따라 걷는다 · 뛴다 · 필요하면 난다(FlyPhase) */
	Follow,
	/** 「기다려」 — 그 자리에서 잔다 */
	Wait,
	/** 선물: 채집점으로 감 → 물기 → 물고 돌아옴 → 내려놓기 */
	GiftGo,
	GiftPick,
	GiftReturn,
	GiftDrop,
	/** 곁잠: 주인이 누운 침대 배 위(연출만) */
	SleepBelly,
	/** 깨서 기지개 켜며 내려옴 */
	WakeUp,
	/** 모닥불 곁 웅크림(연출만) */
	Campfire,
	/** 남이 쓰다듬으려 함 → 피함 */
	Dodge,
	Count UMETA(Hidden)
};

/** 날기 단계(Follow · GiftGo · GiftReturn 에서 — #rig-fly 「언제 나나」) */
UENUM(BlueprintType)
enum class EGrimGemewFly : uint8
{
	None,
	/** 뛰어오르기(1 s) */
	TakeOff,
	/** 앞으로 날기 — 턱 · 사다리 · 절벽 길 */
	Forward,
	/** 떠 있기 — 물 위를 낮게 · 반가움 · 놀람 */
	Hover,
	/** 활공 — 주인이 떨어지거나 활공할 때 */
	Glide,
	/** 내려앉기(1.5 s) */
	Land
};

/** 걷기 출발 · 멈춤 · 제자리 돌기(복제 — 서버가 동작의 루트 곡선대로 액터를 민다, GrimGemewStep.cpp) */
UENUM(BlueprintType)
enum class EGrimGemewStep : uint8
{
	None,
	Start,
	/** 걷기 뒷왼발 디딤에서 멈춤 */
	Stop,
	/** 걷기 뒷오른발 디딤에서 멈춤 */
	StopR,
	TurnL,
	TurnR,
	/** 60° 판(45 ~ 75°) */
	TurnL60,
	TurnR60,
	TurnL30,
	TurnR30,
	/** 앉았다 일어서기 — 걷기 전에 제자리 */
	Rise
};

/** 한 번 하는 몸짓(복제 — 번호가 바뀌면 각 기기가 한 번 튼다) */
UENUM(BlueprintType)
enum class EGrimGemewEmote : uint8
{
	None,
	/** 반가움 — 꼬리 세움 · 잠깐 떠 있음 */
	Greet,
	/** 놀람 — 병솔 꼬리 · 잠깐 떠 있음 */
	Startle,
	/** 알리기 — 귀 쫑긋 · 돌아봄 */
	Alert,
	/** 삐침 — 고개 돌림 · 귀 뒤로 */
	Sulk,
	/** 털 털기(젖음) — 날갯짓 */
	Shake,
	/** 쓰다듬기 받음 — 눈 감고 웃는 입 */
	Purr
};

/** 판단 결과: 따라오기 이동(GrimCompanionMath::DecideFollowMove) */
UENUM()
enum class EGrimGemewMove : uint8
{
	Stay,
	/** 한 발씩 걷기(곁 자리 잡기 · 마지막 몇 발) */
	Walk,
	/** 트롯(다가가기 · 짧은 따라붙기) */
	Trot,
	/** 갤럽 */
	Run,
	/** 걸어서 못 가는 높이 · 막힘 → 날아서 */
	Fly,
	/** 날아 따라가기 — 주인이 움직이는 동안 · 먼 목표(뜨고 내리기 머뭇거림) */
	Escort,
	/** 물 위를 낮게 떠서 */
	HoverWater,
	/** 주인이 떨어지거나 활공 */
	Glide,
	/** 너무 멀다 — 주인 곁으로 옮긴다(보이지 않는 곳에서) */
	Teleport
};

/** 대사 갈래의 종류 — 말해도 되는지(GrimCompanionMath::CanSpeak) */
UENUM(BlueprintType)
enum class EGrimGemewLineKind : uint8
{
	/** 인사 · 선물 · 쓰다듬기 · 젖음 … — 싸움 중엔 안 함 */
	Talk,
	/** 발견 알리기(연초록) — 싸움 중엔 안 함 */
	Discovery,
	/** 위험 알리기(청록) — 늘 한다(싸움 중에도) */
	Danger
};

/** 선물 표의 출처 */
UENUM(BlueprintType)
enum class EGrimGemewGiftSource : uint8
{
	/** 둘레 채집점에서 고른 것에 더하는 드문 것(가끔) */
	Rare,
	/** 주인이 배고플 때 먹을 것 */
	Food,
	/** 둘레에 채집점이 없을 때 */
	Fallback
};

/** 대사 표 한 줄(GemewLines.csv — 행 이름 = 줄 id). 톤 견본(Q330 미결): 녹음 · TTS 방식은 정하지 않는다 — Voice 는 비어 있어도 된다 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimGemewLineRow : public FTableRowBase
{
	GENERATED_BODY()

	/** 상황 갈래(Morning · Gift · DangerCreature …) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	FName Branch;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	EGrimGemewLineKind Kind = EGrimGemewLineKind::Talk;

	/** 갈래 안 변형 번호(같은 갈래에서 바로 앞 변형은 다시 고르지 않는다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	int32 Variant = 0;

	/** 이 기분일 때만(비면 아무 기분) — Calm · Joy · … · Affection */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	FName Mood;

	/** 자막(주인 기기에서만) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	FString Text;

	/** 목소리(사운드 에셋 경로) — Q330 이 정해질 때까지 비어 있다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	FString Voice;

	/** 이 갈래를 다시 말하기까지(초) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line", meta = (ClampMin = "0"))
	float CooldownSeconds = 30.f;
};

/** 선물 표 한 줄(GemewGifts.csv). 채집점 선물은 채집점 표(HarvestNodes.csv)의 Item 을 쓰고, 이 표는 드문 것 · 먹을 것 · 채집점 없을 때 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimGemewGiftRow : public FTableRowBase
{
	GENERATED_BODY()

	/** 아이템(Items.csv) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gift")
	FName Item;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gift")
	EGrimGemewGiftSource Source = EGrimGemewGiftSource::Rare;

	/** 고르는 무게(채집점 하나 = 설정 HarvestGiftWeight 와 같은 눈금) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gift", meta = (ClampMin = "0"))
	float Weight = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gift", meta = (ClampMin = "1"))
	int32 CountMin = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gift", meta = (ClampMin = "1"))
	int32 CountMax = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gift")
	FString Note;
};

/**
 * 기분 · 유대 사건 표 한 줄(GemewMood.csv — 행 이름 = 사건 id). 길들인 생물 충성도의 사건 세기 방식(5 초 주기 · 사건 표 · 0~100)을
 * 표만 따로 두고 다시 쓴다(docs/spec/companion #mood). 돕기 규칙에는 닿지 않는다.
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimGemewMoodEventRow : public FTableRowBase
{
	GENERATED_BODY()

	/** 이 사건이 잠깐 켜는 감정(비면 감정은 그대로) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mood")
	FName Emotion;

	/** 그 감정의 세기(0~1 — 설정 EmotionDecayPerSecond 로 줄어 바탕 감정으로 돌아간다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mood", meta = (ClampMin = "0", ClampMax = "1"))
	float Strength = 0.6f;

	/** 기분 값(0~100) 변화 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mood")
	float MoodDelta = 0.f;

	/** 유대(내리지 않음) 변화 — 0 이하는 무시 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mood", meta = (ClampMin = "0"))
	float BondDelta = 0.f;

	/** 같은 사건을 다시 세기까지(초) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mood", meta = (ClampMin = "0"))
	float CooldownSeconds = 0.f;

	/** 게임 하루에 세는 횟수(0 = 끝없음) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mood", meta = (ClampMin = "0"))
	int32 DailyCap = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Mood")
	FString Note;
};

/** 기분 · 유대 상태(서버 — 순수 계산 GrimCompanionMath 가 다룬다) */
struct GRIMOIRE_API FGrimGemewMoodState
{
	/** 0~100 — 바탕 감정(서운함 · 평온 · 기쁨)을 고른다. 0 이 되어도 떠나지 않는다 */
	float Mood = 60.f;
	/** 쌓이기만 한다 — 계약 이야기 3막 문턱(묶음 2) */
	float Bond = 0.f;
	/** 사건이 잠깐 켠 감정 · 세기(0 이면 바탕 감정) */
	EGrimGemewMood Emotion = EGrimGemewMood::Calm;
	float EmotionStrength = 0.f;
	/** 사건 id → 마지막으로 센 시각(초) · 오늘 센 횟수 */
	TMap<FName, double> LastEventTime;
	TMap<FName, int32> TodayCount;
	int32 CountDay = -1;
};

/** 젬냥 세이브 몫(캐릭터에 묶임 — Player 「Companion.Gemew」) */
USTRUCT()
struct GRIMOIRE_API FGrimGemewRecord
{
	GENERATED_BODY()

	/** 만났나(튜토리얼 20단계 · 콘솔 Grim.Gemew.Meet) */
	UPROPERTY()
	bool bMet = false;

	/** 아침(22단계)이 지나 따라오기 시작했나 */
	UPROPERTY()
	bool bFollowing = false;

	/** 플레이어가 지어 준 이름(비면 「젬냥」) */
	UPROPERTY()
	FString Name;

	UPROPERTY()
	float Mood = 60.f;

	UPROPERTY()
	float Bond = 0.f;

	/** 함께 지낸 날 수 · 마지막으로 센 게임 날 */
	UPROPERTY()
	int32 DaysTogether = 0;

	UPROPERTY()
	int32 LastCountedDay = -1;

	/** 처음 보는 생물 알리기에서 이미 본 종 */
	UPROPERTY()
	TArray<FName> SeenSpecies;

	/** 개체 차이 씨앗(결정 색 조합 — 첫 만남에 정함) */
	UPROPERTY()
	int32 Seed = 0;
};

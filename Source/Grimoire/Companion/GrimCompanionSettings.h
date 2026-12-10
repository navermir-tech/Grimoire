#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "Companion/GrimCompanionTypes.h"
#include "GrimCompanionSettings.generated.h"

class USkeletalMesh;
class UAnimSequence;
class UDataTable;
class UGrimGemewBody;

/** 따라오기 · 날기(#rig-fly 「언제 나나」) */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimGemewFollowTuning
{
	GENERATED_BODY()

	/** 주인에게서 이만큼 멀어지면 따라 걷기 시작(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Follow", meta = (ClampMin = "0"))
	float StartDistance = 300.f;

	/** 이만큼 가까워지면 멈춤 */
	UPROPERTY(Config, EditAnywhere, Category = "Follow", meta = (ClampMin = "0"))
	float StopDistance = 170.f;

	/** 「기다려」 중 주인이 이보다 멀면 혼자 둠 셈을 시작(cm). 걸음 고르기는 WalkRemaining · TrotRemaining(속도 사다리) */
	UPROPERTY(Config, EditAnywhere, Category = "Follow", meta = (ClampMin = "0"))
	float RunDistance = 650.f;

	/** 이보다 멀면(또는 막힌 채 TeleportStuckSeconds) 주인 곁으로 옮긴다 */
	UPROPERTY(Config, EditAnywhere, Category = "Follow", meta = (ClampMin = "0"))
	float TeleportDistance = 4000.f;

	UPROPERTY(Config, EditAnywhere, Category = "Follow", meta = (ClampMin = "0", Units = "s"))
	float TeleportStuckSeconds = 6.f;

	/** 주인 뒤 · 옆 어디에 서나(주인 기준 로컬 cm, X 앞) */
	UPROPERTY(Config, EditAnywhere, Category = "Follow")
	FVector2D FollowOffset = FVector2D(-120.f, 110.f);

	/** 걸어 오를 수 있는 높이(cm) — 넘으면 난다(1 m 넘는 턱 · 사다리 · 절벽 길) */
	UPROPERTY(Config, EditAnywhere, Category = "Fly", meta = (ClampMin = "0"))
	float MaxStepUp = 100.f;

	/** 앞이 막혀 이만큼 못 가면 난다(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Fly", meta = (ClampMin = "0", Units = "s"))
	float BlockedFlySeconds = 0.8f;

	/** 주인이 이만큼 떨어지고 있으면(초) 따라 활공 */
	UPROPERTY(Config, EditAnywhere, Category = "Fly", meta = (ClampMin = "0", Units = "s"))
	float OwnerFallGlideSeconds = 0.45f;

	/** 주인이 이만큼 아래면(cm) 뛰어내리지 않고 활공해 내려간다 */
	UPROPERTY(Config, EditAnywhere, Category = "Fly", meta = (ClampMin = "0"))
	float GlideDownHeight = 250.f;

	/** 날기 · 내려앉기 · 뛰어오르기 시간(동작 길이와 맞춤) */
	UPROPERTY(Config, EditAnywhere, Category = "Fly", meta = (ClampMin = "0", Units = "s"))
	float TakeOffSeconds = 0.6f;

	UPROPERTY(Config, EditAnywhere, Category = "Fly", meta = (ClampMin = "0", Units = "s"))
	float LandSeconds = 0.9f;

	/** 물 위 · 날 때 캡슐 바닥을 이만큼 띄운다(cm, 동작 안 뿌리 높이 45 ~ 60 cm 가 더해 보인다) */
	UPROPERTY(Config, EditAnywhere, Category = "Fly", meta = (ClampMin = "0"))
	float HoverClearance = 25.f;

	/** 반가움 · 놀람에 떠 있는 시간 */
	UPROPERTY(Config, EditAnywhere, Category = "Fly", meta = (ClampMin = "0", Units = "s"))
	float EmoteHoverSeconds = 1.2f;

	/**
	 * 땅 걸음 속도(cm/s) — 젬냥 속도 사다리(Q360 · Q362: 재생 배율 1 근처 · 발 안 밀림). 몸 DataAsset 의 애님 땅 속도와 맞춘다:
	 * 한 발씩 걷기 ≤ 31(애님 22) · 트롯 86 ~ 120(애님 100) · 갤럽 180 ~ 240(애님 204) · 나르기(애님 18).
	 * 플레이어 걷기 500 · 달리기 800 은 발로 못 따라간다 → 주인이 움직이는 동안은 날아서 따라간다(Escort).
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Speed", meta = (ClampMin = "0"))
	float WalkSpeed = 28.f;

	UPROPERTY(Config, EditAnywhere, Category = "Speed", meta = (ClampMin = "0"))
	float TrotSpeed = 105.f;

	/** 갤럽(Run) */
	UPROPERTY(Config, EditAnywhere, Category = "Speed", meta = (ClampMin = "0"))
	float RunSpeed = 200.f;

	/** 물고 나르기(GiftReturn 마지막 몇 발) */
	UPROPERTY(Config, EditAnywhere, Category = "Speed", meta = (ClampMin = "0"))
	float CarrySpeed = 18.f;

	/** 목표 자리까지 남은 거리(멈춤 거리 밖, cm)가 이 안이면 한 발씩 걷기 · 이 안이면 트롯 · 넘으면 갤럽 */
	UPROPERTY(Config, EditAnywhere, Category = "Speed", meta = (ClampMin = "0"))
	float WalkRemaining = 40.f;

	UPROPERTY(Config, EditAnywhere, Category = "Speed", meta = (ClampMin = "0"))
	float TrotRemaining = 350.f;

	/** 걸어 갈 곳이 아닌 데(높이 · 막힘)로 나는 속도 */
	UPROPERTY(Config, EditAnywhere, Category = "Speed", meta = (ClampMin = "0"))
	float FlySpeed = 650.f;

	UPROPERTY(Config, EditAnywhere, Category = "Speed", meta = (ClampMin = "0"))
	float GlideSpeed = 600.f;

	// ── 날아 따라가기(Escort — 주인이 움직이는 동안) ──

	/** 끄면 주인이 움직여도 땅 걸음으로만(갤럽 + 멀면 순간 이동) */
	UPROPERTY(Config, EditAnywhere, Category = "Escort")
	bool bEscortEnabled = true;

	/** 주인 땅 속도가 이보다 빠르면 「움직이는 중」, 이보다 느리면 「멈춤」(cm/s) */
	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0"))
	float OwnerMoveSpeed = 240.f;

	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0"))
	float OwnerStillSpeed = 40.f;

	/** 주인이 이만큼 움직이고(초) 이만큼 옮겨야(cm) 뜬다 — 짧게 몇 걸음은 땅 걸음으로 따라붙는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0", Units = "s"))
	float FlyAfterOwnerMoveSeconds = 0.5f;

	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0"))
	float ShortMoveDistance = 250.f;

	/** 목표가 이보다 멀면(cm) 주인이 서 있어도 날아간다(갤럽으로는 너무 오래) */
	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0"))
	float FlyDistance = 500.f;

	/** 날던 중 목표가 이 안이고 주인이 멈춘 지 LandAfterOwnerStillSeconds 지났으면 내려앉는다(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0"))
	float EscortLandDistance = 250.f;

	/** 주인이 멈춘 뒤 맴도는 시간(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0", Units = "s"))
	float LandAfterOwnerStillSeconds = 1.8f;

	/** 이 초 뒤부터 맴돌며 낮춘다(내려앉기 전에 높이를 줄여 착지가 짧게) */
	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0", Units = "s"))
	float DescendAfterOwnerStillSeconds = 0.9f;

	/** 한 번 뜨면 · 내리면 최소 이만큼(초) — 뜨고 내리기가 잦지 않게(멀거나 막힘 · 턱이면 무시) */
	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0", Units = "s"))
	float MinFlySeconds = 2.5f;

	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0", Units = "s"))
	float MinGroundSeconds = 1.f;

	/** 날아 따라갈 때 높이(캡슐 바닥이 주인 발에서, cm) · 전투 중 높이 */
	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0"))
	float EscortHeight = 70.f;

	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0"))
	float CombatEscortHeight = 130.f;

	/** 나는 속도 = 주인 속도 + 남은 거리 × 이것(1/s) — FlySpeedMin ~ FlyMaxSpeed 로 자른다 */
	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0"))
	float EscortCatchUpPerCm = 1.5f;

	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0"))
	float EscortMinSpeed = 120.f;

	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0"))
	float FlyMaxSpeed = 950.f;

	/** 머리 위 이만큼(cm) 안에 막힘(실내 · 낮은 천장)이면 날아 따라가지 않는다(턱 · 막힘 날기는 그대로) */
	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0"))
	float CeilingCheck = 220.f;

	/** 물고 돌아올 때: 주인 앞 자리까지 이보다 멀면 문 채 날아 오고, 이 안에서 내려 걸어 온다(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Escort", meta = (ClampMin = "0"))
	float CarryFlyDistance = 120.f;
};

/** 선물 물어 오기(Q260 ①) */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimGemewGiftTuning
{
	GENERATED_BODY()

	/** 다음 선물까지(초, 사이에서 굴림) */
	UPROPERTY(Config, EditAnywhere, Category = "Gift", meta = (ClampMin = "1", Units = "s"))
	float IntervalMin = 240.f;

	UPROPERTY(Config, EditAnywhere, Category = "Gift", meta = (ClampMin = "1", Units = "s"))
	float IntervalMax = 420.f;

	/** 주인 둘레 이 반경의 채집점에서 고른다(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Gift", meta = (ClampMin = "0"))
	float SearchRadius = 2500.f;

	/** 채집점 하나를 고르는 무게(선물 표 무게와 같은 눈금) */
	UPROPERTY(Config, EditAnywhere, Category = "Gift", meta = (ClampMin = "0"))
	float HarvestGiftWeight = 80.f;

	/** 주인 배고픔(0~최대)이 이 비율 아래면 먹을 것 쪽으로 */
	UPROPERTY(Config, EditAnywhere, Category = "Gift", meta = (ClampMin = "0", ClampMax = "1"))
	float HungryRatio = 0.35f;

	/** 배고플 때 먹을 것 행 무게 배율 */
	UPROPERTY(Config, EditAnywhere, Category = "Gift", meta = (ClampMin = "0"))
	float HungryFoodScale = 6.f;

	/** 물기 · 내려놓기 시간(동작 FetchPick 1.5 s · FetchDrop 1.5 s) */
	UPROPERTY(Config, EditAnywhere, Category = "Gift", meta = (ClampMin = "0", Units = "s"))
	float PickSeconds = 1.5f;

	UPROPERTY(Config, EditAnywhere, Category = "Gift", meta = (ClampMin = "0", Units = "s"))
	float DropSeconds = 1.5f;

	/** 가다가 이만큼 넘게 걸리면 그만두고 돌아온다 */
	UPROPERTY(Config, EditAnywhere, Category = "Gift", meta = (ClampMin = "1", Units = "s"))
	float GiveUpSeconds = 25.f;

	/** 주인만 줍는 시간 — 그 뒤 사라진다(spec #multiplayer) */
	UPROPERTY(Config, EditAnywhere, Category = "Gift", meta = (ClampMin = "0", Units = "s"))
	float OwnerOnlySeconds = 20.f;

	/** 입 소켓에 문 물건 크기(cm — 가장 긴 변) */
	UPROPERTY(Config, EditAnywhere, Category = "Gift", meta = (ClampMin = "1"))
	float CarrySize = 11.f;
};

/** 알리기(Q260 ② — 목소리) */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimGemewCalloutTuning
{
	GENERATED_BODY()

	/** 둘레를 훑는 주기(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Callout", meta = (ClampMin = "0.1", Units = "s"))
	float ScanSeconds = 1.f;

	/** 채집물 · 숨은 것 · 처음 보는 생물(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Callout", meta = (ClampMin = "0"))
	float DiscoveryRadius = 1400.f;

	/** 적대 생물(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Callout", meta = (ClampMin = "0"))
	float DangerRadius = 2200.f;

	/** 같은 대상을 다시 알리기까지(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Callout", meta = (ClampMin = "0", Units = "s"))
	float SameTargetSeconds = 180.f;

	/** 이 날씨 섞임이 넘으면 위험 날씨(뇌우 · 눈 · 모래폭풍)가 「온다」 */
	UPROPERTY(Config, EditAnywhere, Category = "Callout", meta = (ClampMin = "0", ClampMax = "1"))
	float WeatherWeight = 0.15f;

	/** 알릴 때 그쪽을 바라보는 시간 */
	UPROPERTY(Config, EditAnywhere, Category = "Callout", meta = (ClampMin = "0", Units = "s"))
	float LookSeconds = 3.f;
};

/** 기분 · 유대(연출만 — Q264) */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimGemewMoodTuning
{
	GENERATED_BODY()

	/** 충성도와 같은 주기(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Mood", meta = (ClampMin = "0.5", Units = "s"))
	float TickSeconds = 5.f;

	/** 처음 만났을 때 기분 */
	UPROPERTY(Config, EditAnywhere, Category = "Mood")
	float InitialMood = 55.f;

	/** 사건 감정 세기가 초당 줄어드는 양 */
	UPROPERTY(Config, EditAnywhere, Category = "Mood", meta = (ClampMin = "0"))
	float EmotionDecayPerSecond = 0.04f;

	/** 기분 값이 이 아래면 바탕 감정 = 서운함 */
	UPROPERTY(Config, EditAnywhere, Category = "Mood")
	float SulkyBelow = 25.f;

	/** 이 위면 기쁨 */
	UPROPERTY(Config, EditAnywhere, Category = "Mood")
	float JoyAbove = 85.f;

	/** 기분 값이 초당 이 값 쪽으로 돌아온다(가운데 값) */
	UPROPERTY(Config, EditAnywhere, Category = "Mood")
	float RestMood = 60.f;

	UPROPERTY(Config, EditAnywhere, Category = "Mood", meta = (ClampMin = "0"))
	float RestPerTick = 0.3f;

	/** 이 시각(게임 시)부터 · 까지 할 일 없으면 졸림 */
	UPROPERTY(Config, EditAnywhere, Category = "Mood")
	float SleepyFromHour = 22.f;

	UPROPERTY(Config, EditAnywhere, Category = "Mood")
	float SleepyToHour = 5.f;

	/** 「기다려」로 이만큼 혼자 두면 오래 혼자 둠(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Mood", meta = (ClampMin = "0", Units = "s"))
	float AloneSeconds = 300.f;

	/** 감정별 결정 빛(얼굴 시트 — 평온 연분홍 · 기쁨 금빛 · 호기심 연초록 · 놀람 흰빛 · 졸림 보랏빛 · 경계 청록 · 서운함 푸른 회색 · 애정 분홍) */
	UPROPERTY(Config, EditAnywhere, Category = "Mood")
	TArray<FLinearColor> CrystalColors;

	/**
	 * 결정 빛(발광)에 쓸 때만 — 감정별 채도 배율(색상은 그대로, HSV 의 S × 이것, 1 넘게 = 더 진하게). 얼굴 시트 색은 옅어 밤에 흰빛으로 모인다.
	 * 차례는 감정 차례(평온 · 기쁨 · 호기심 · 놀람 · 졸림 · 경계 · 서운함 · 애정), 비면 1.
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Mood")
	TArray<float> CrystalGlowSaturation;

	/** 결정 빛 감정별 세기 배율(재질 CrystalGlowStrength 에 곱해짐 — 서운함은 어둡게, 놀람은 밝게), 비면 1 */
	UPROPERTY(Config, EditAnywhere, Category = "Mood")
	TArray<float> CrystalGlowIntensity;
};

/** 곁잠 · 모닥불(연출만 — 피곤함 · 체온 효과 없음) */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimGemewRestTuning
{
	GENERATED_BODY()

	/** 주인이 누운 침대를 찾는 거리(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Rest", meta = (ClampMin = "0"))
	float BedSearchRadius = 350.f;

	/** 침대 위 배 자리(침대 로컬 — 매트리스 위 가운데에서 베개 쪽, cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Rest")
	FVector BellyOffset = FVector(0.f, 0.f, 8.f);

	/** 주인이 누운 자세(Q354)면 가슴 뼈에서 이만큼(cm — X 머리 쪽 · Y 옆 · Z 위). 캡슐 반높이는 따로 더한다 */
	UPROPERTY(Config, EditAnywhere, Category = "Rest")
	FVector ChestOffset = FVector(-36.f, 0.f, 0.f);

	/** 배 위에 올라오기 전 뜸(초 — 주인이 눕는 것을 보고) */
	UPROPERTY(Config, EditAnywhere, Category = "Rest", meta = (ClampMin = "0", Units = "s"))
	float ClimbDelay = 1.5f;

	/** 깨서 내려오기(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Rest", meta = (ClampMin = "0", Units = "s"))
	float WakeSeconds = 2.f;

	/** 불붙은 모닥불이 주인에게서 이 안이면(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Rest", meta = (ClampMin = "0"))
	float CampfireRadius = 450.f;

	/** 주인이 이만큼 가만히 있으면 모닥불 곁에 웅크린다(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Rest", meta = (ClampMin = "0", Units = "s"))
	float CampfireIdleSeconds = 4.f;

	/** 모닥불에서 웅크릴 거리(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Rest", meta = (ClampMin = "0"))
	float CampfireDistance = 130.f;
};

/**
 * 젬냥 계약 전 동행 설정(docs/systems/companion) — 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimCompanionSettings].
 * 표 셋(대사 · 선물 · 기분 사건)은 CSV 를 런타임에 읽는다(콘솔 Grim.Gemew.Reload).
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Companion (Gemew)"))
class GRIMOIRE_API UGrimCompanionSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimCompanionSettings* Get() { return GetDefault<UGrimCompanionSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	// ── 표 ──

	UPROPERTY(Config, EditAnywhere, Category = "Data")
	FString LinesCSV = TEXT("Grimoire/Data/GemewLines.csv");

	UPROPERTY(Config, EditAnywhere, Category = "Data")
	FString GiftsCSV = TEXT("Grimoire/Data/GemewGifts.csv");

	UPROPERTY(Config, EditAnywhere, Category = "Data")
	FString MoodCSV = TEXT("Grimoire/Data/GemewMood.csv");

	// ── 몸 ──

	/** 리깅 메시 · 동작 24 · 소켓 · 메시 자리 · 동작 속도 — DataAsset(리깅 · 동작이 다시 들어와도 코드가 경로 · 이름을 모르게) */
	UPROPERTY(Config, EditAnywhere, Category = "Body")
	TSoftObjectPtr<UGrimGemewBody> Body;

	/** Body 를 싣는다(동기 — 처음 한 번, 서브시스템이 미리 비동기로 실어 둔다). 없으면 nullptr */
	static UGrimGemewBody* LoadBody();

	UPROPERTY(Config, EditAnywhere, Category = "Body", meta = (ClampMin = "5"))
	float CapsuleRadius = 22.f;

	UPROPERTY(Config, EditAnywhere, Category = "Body", meta = (ClampMin = "5"))
	float CapsuleHalfHeight = 24.f;

	/** 결정 빛 — 결정 재질의 벡터 파라미터 이름 · 커스텀 프리미티브 데이터 자리(재질이 없으면 아무 일 없음) */
	UPROPERTY(Config, EditAnywhere, Category = "Body")
	FName CrystalColorParameter = TEXT("CrystalGlow");

	/** 머리 위 이름표 높이(cm, 캡슐 바닥에서) */
	UPROPERTY(Config, EditAnywhere, Category = "Body")
	float NameTagHeight = 78.f;

	// ── 행동 ──

	UPROPERTY(Config, EditAnywhere, Category = "Follow")
	FGrimGemewFollowTuning Follow;

	UPROPERTY(Config, EditAnywhere, Category = "Gift")
	FGrimGemewGiftTuning Gift;

	UPROPERTY(Config, EditAnywhere, Category = "Callout")
	FGrimGemewCalloutTuning Callout;

	UPROPERTY(Config, EditAnywhere, Category = "Mood")
	FGrimGemewMoodTuning Mood;

	UPROPERTY(Config, EditAnywhere, Category = "Rest")
	FGrimGemewRestTuning Rest;

	/** 서버 판단 주기(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Follow", meta = (ClampMin = "0.05", Units = "s"))
	float ThinkSeconds = 0.25f;

	/** 하루에 쓰다듬기로 기분이 오르는 횟수 — 넘으면 「그만. 털 망가져.」(연출만) */
	UPROPERTY(Config, EditAnywhere, Category = "Pet", meta = (ClampMin = "0"))
	int32 PetsPerDay = 5;

	/** 쓰다듬기 · 피하기 몸짓 시간(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Pet", meta = (ClampMin = "0", Units = "s"))
	float PetSeconds = 2.f;

	/** F 로 쓰다듬을 수 있는 거리(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Pet", meta = (ClampMin = "0"))
	float PetRadius = 220.f;

	/** 쓰다듬기 F 안내의 우선순위 — 세계 물건(상자 · 문 · 채집물)은 0. 낮으면 그것들이 닿을 때 양보하고,
	 *  다른 안내가 없을 때만 쓰다듬기가 뜬다(FGrimInteractionOffer::Priority) */
	UPROPERTY(Config, EditAnywhere, Category = "Pet")
	int32 PetInteractPriority = -1;

	/** 좋아하는 먹이(먹이 주기 요청 — 기분 FedFavorite) */
	UPROPERTY(Config, EditAnywhere, Category = "Pet")
	TArray<FName> FavoriteFoods;

	/** 이름 길이(글자) */
	UPROPERTY(Config, EditAnywhere, Category = "Pet", meta = (ClampMin = "1"))
	int32 MaxNameLength = 12;

	// ── 조작(Q356 — 주인 기기) ──

	/** F 를 이만큼 누르고 있으면 동행 원형 메뉴(초). 그보다 짧게 떼면 쓰다듬기 */
	UPROPERTY(Config, EditAnywhere, Category = "Controls", meta = (ClampMin = "0.1", Units = "s"))
	float MenuHoldSeconds = 0.4f;

	/** 원형 메뉴: 마우스를 이만큼(픽셀 합) 움직여야 칸이 골라진다 — 그 안이면 가운데(고르지 않음) */
	UPROPERTY(Config, EditAnywhere, Category = "Controls", meta = (ClampMin = "0"))
	float MenuDeadZone = 25.f;

	/** 원형 메뉴 칸이 가운데에서 떨어진 거리(px) */
	UPROPERTY(Config, EditAnywhere, Category = "Controls", meta = (ClampMin = "40"))
	float MenuRadius = 120.f;

	// ── 첫 만남(튜토리얼 — Q248) ──

	UPROPERTY(Config, EditAnywhere, Category = "Meet")
	FName MeetQuestId = TEXT("Tutorial");

	/** 이 단계가 시작되면 모닥불 곁에 나타난다(20 — 모닥불 피우기) */
	UPROPERTY(Config, EditAnywhere, Category = "Meet")
	int32 AppearStep = 20;

	/** 이 단계가 시작되면 깨어 따라오기 시작(22 — 아침) */
	UPROPERTY(Config, EditAnywhere, Category = "Meet")
	int32 FollowStep = 22;

	/** 첫 밤 모닥불 표지 태그(없으면 주인 앞) */
	UPROPERTY(Config, EditAnywhere, Category = "Meet")
	FName CampfireTag = TEXT("Tut_Campfire");

	/** 튜토리얼을 이미 끝낸(또는 튜토리얼이 없는 맵의) 만나지 않은 플레이어 — 다음 잠에서 깬 아침에 만난다(Q352 제안) */
	UPROPERTY(Config, EditAnywhere, Category = "Meet")
	bool bMeetOnWakeIfNoTutorial = true;

	// ── 말 ──

	/** 자막 한 줄이 떠 있는 시간 = 기본 + 글자 × 이 값(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Voice", meta = (ClampMin = "0", Units = "s"))
	float SubtitleBaseSeconds = 1.6f;

	UPROPERTY(Config, EditAnywhere, Category = "Voice", meta = (ClampMin = "0", Units = "s"))
	float SubtitleSecondsPerChar = 0.09f;

	/** 말 없는 소리 자리표시(골골 · 하품 · 「흥」 — 모두에게). 비면 소리 없음(Q330 미결 — 녹음 · 합성 방식 정하지 않음) */
	UPROPERTY(Config, EditAnywhere, Category = "Voice")
	TMap<FName, FSoftObjectPath> NonVerbalSounds;

	/** 남의 기기에서 젬냥이 말할 때 나는 말 없는 소리(Talk) — 같은 젬냥은 이 초에 한 번만(Q330 「다른 사람에게는 가끔 냥냥」) */
	UPROPERTY(Config, EditAnywhere, Category = "Voice", meta = (ClampMin = "0", Units = "s"))
	float OthersTalkSoundSeconds = 20.f;

	/** 몸짓 · 말 없는 소리를 듣는 거리(cm) */
	UPROPERTY(Config, EditAnywhere, Category = "Voice", meta = (ClampMin = "0"))
	float NonVerbalRadius = 1500.f;

	/** 감정 → 결정 빛(설정 표가 비거나 모자라면 기본) */
	FLinearColor GetCrystalColor(EGrimGemewMood InMood) const;

	/** 재질 CrystalGlow 에 칠할 값 — 얼굴 시트 색에서 채도만 올리고(색상 그대로) 세기를 곱한 것 */
	FLinearColor GetCrystalGlow(EGrimGemewMood InMood) const;

	// ── 표 읽기(처음 한 번 · Grim.Gemew.Reload) ──

	static const UDataTable* GetLinesTable();
	static const UDataTable* GetGiftsTable();
	static const UDataTable* GetMoodTable();
	static void ReloadTables();
	/** 표 검사 문제(빈 갈래 · 모르는 아이템 · 모르는 감정) — 자동화 테스트 · 시작 로그 */
	static TArray<FString> ValidateTables();
	/** 테스트: 표를 바꿔 끼운다(nullptr = 그대로) */
	static void SetTablesForTest(UDataTable* Lines, UDataTable* Gifts, UDataTable* Mood);
};

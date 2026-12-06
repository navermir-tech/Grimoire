#pragma once

#include "CoreMinimal.h"
#include "GameplayTagContainer.h"
#include "Engine/DataTable.h"
#include "GrimCreatureTypes.generated.h"

class APlayerState;
class UStaticMesh;
class USkeletalMesh;
class UAnimSequence;

GRIMOIRE_API DECLARE_LOG_CATEGORY_EXTERN(LogGrimCreatures, Log, All);

/** 크기 분류(스펙 「분류」). 튜토리얼 이벤트 Creature.Killed.<분류> 의 이름이기도 하다. */
UENUM(BlueprintType)
enum class EGrimCreatureSizeClass : uint8
{
	Small,
	Medium,
	Large,
	Legendary
};

UENUM(BlueprintType)
enum class EGrimCreatureDiet : uint8
{
	Herbivore,
	Carnivore,
	Manavore
};

/** 성격의 큰 갈래(AI 반응). 개체 성격(Q27)과는 다르다 — 종 전체의 기질. */
UENUM(BlueprintType)
enum class EGrimCreatureTemperament : uint8
{
	/** 겁 많음 — 위협이 보이면 도망 */
	Timid,
	/** 온순 — 맞으면 맞서 싸운다 */
	Docile,
	/** 공격적 — 가까이 오면 먼저 덤빈다 */
	Aggressive
};

/** 활동 시간. 밖이면 잠든다(bHideOutsideActiveTime 이면 사라진다). */
UENUM(BlueprintType)
enum class EGrimCreatureActivity : uint8
{
	Diurnal,
	Nocturnal,
	/** 낮 + 해 질 녘(설정 DuskStartHour~DuskEndHour) */
	DayAndDusk,
	Always
};

UENUM(BlueprintType)
enum class EGrimCreatureSex : uint8
{
	Female,
	Male
};

/** 성별 부위: 이 부위가 어느 성별에 붙나 */
UENUM(BlueprintType)
enum class EGrimCreatureSexFilter : uint8
{
	Any,
	FemaleOnly,
	MaleOnly
};

/** 임시 모델 부위 모양 — 엔진 기본 도형(/Engine/BasicShapes). */
UENUM(BlueprintType)
enum class EGrimCreatureShape : uint8
{
	Cube,
	Sphere,
	Cylinder,
	Cone
};

/** 개체 성격(Q27) — 충성도 배율은 UGrimTamingSettings::Personalities(갈래 T). 값을 더하면 굴림 결과가 바뀐다(RollPersonality 가 수로 고른다). */
UENUM(BlueprintType)
enum class EGrimCreaturePersonality : uint8
{
	None,
	Glutton,
	Workaholic,
	Coward,
	Brawler,
	Sleepyhead
};

/** 물 위 이동(켈피 「물 위 달리기」 자리) */
UENUM(BlueprintType)
enum class EGrimCreatureWaterMovement : uint8
{
	/** 물에 들어가면 보통 헤엄 */
	Swim,
	/** 물 볼륨 위를 달린다(부력으로 수면에 뜬다) */
	RunOnSurface
};

/** AI 상태. 복제된다(연출 · 덤프용). */
UENUM(BlueprintType)
enum class EGrimCreatureAIState : uint8
{
	Idle,
	Wander,
	Graze,
	Flee,
	Fight,
	Sleep,
	Hunt,
	Dead,
	// ── 길들인 생물(갈래 T) ──
	/** 주인을 따라간다 */
	Follow,
	/** 기다리기 명령 — 제자리 */
	Stay,
	/** 누군가 타고 있다(탄 사람 입력으로 움직임) */
	Ridden,
	// ── 종 행동(docs/spec/creature-behaviors) ──
	/** 땅에 묻혀 잎 다발만 보인다(맨드레이크) — 맞으면 Emerging */
	Buried,
	/** 땅 밖으로 튀어나오는 중(비명) */
	Emerging,
	/** 비명 · 노래에 기절 · 붙잡힘 — 제자리 */
	Stunned,
	/** 노래하는 중(세이렌 홀림 노래) — 제자리, 맞으면 끊김 */
	Sing,
	/** 다가가지 않고 거리를 두고 지켜본다 — 불빛 가장자리에서 서성임(검은 개) · 경고 울음(세이렌) */
	Wary
};

/** 묻힘 · 비명(맨드레이크 — docs/spec/creature-behaviors). bEnabled 종은 야생일 때 묻힌 채 나타난다. */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureBurrowTuning
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow")
	bool bEnabled = false;

	/** 묻혔을 때 몸 높이의 몇 할을 땅속에 넣나(나머지 = 잎 다발이 보인다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow", meta = (ClampMin = "0", ClampMax = "1"))
	float SinkRatio = 0.78f;

	/** 맞은 뒤 땅 밖으로 나오는 시간 — 나오는 순간 비명 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow", meta = (ClampMin = "0", Units = "s"))
	float EmergeSeconds = 0.6f;

	/** 비명 반경(Q210 — 4 m) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow", meta = (ClampMin = "0", Units = "cm"))
	float ScreamRadius = 400.f;

	/** 비명 기절 시간(Q210 — 2초) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow", meta = (ClampMin = "0", Units = "s"))
	float StunSeconds = 2.f;

	/** 전투가 끝났다고 본 뒤 이만큼 지나면 다시 묻힌다(0 = 다시 묻히지 않음, Q301). 「전투 끝」은 공용 전투 상태(Q338 — 종 CombatQuietSeconds · CombatClearRadius 로 덮어씀) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow", meta = (ClampMin = "0", Units = "s"))
	float ReburyCalmSeconds = 30.f;

	/** 비명이 생물도 기절시키나(Q300 — 생물 · 마법사 모두. 플레이어는 늘 기절) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Burrow")
	bool bStunCreatures = true;
};

/** 물 밖에서 공중을 헤엄치듯 뜨는 이동(세이렌 — Q211). 서버는 높이만 지키고, 꼬리 물결 · 떠오르내림은 각 기기의 겉모습이다. */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureHoverTuning
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hover")
	bool bEnabled = false;

	/** 땅에서 몸 아래까지 뜨는 높이 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hover", meta = (ClampMin = "0", Units = "cm"))
	float Height = 80.f;

	/** 높이를 맞추는 빠르기(1/초 — 차이 × 이 값 = 위아래 속도) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hover", meta = (ClampMin = "0.1"))
	float CorrectionRate = 4.f;

	/** 떠오르내림(겉모습) 진폭 · 주기 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hover", meta = (ClampMin = "0", Units = "cm"))
	float BobAmplitude = 8.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hover", meta = (ClampMin = "0.1", Units = "s"))
	float BobPeriod = 2.4f;

	/** 꼬리 물결(겉모습): 몸 뒤쪽 부위가 옆으로 흔들리는 진폭(꼬리 끝 기준) · 주기 · 물결 길이 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hover", meta = (ClampMin = "0", Units = "cm"))
	float TailWaveAmplitude = 14.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hover", meta = (ClampMin = "0.1", Units = "s"))
	float TailWavePeriod = 1.3f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Hover", meta = (ClampMin = "1", Units = "cm"))
	float TailWaveLength = 140.f;
};

/** 홀림 노래(세이렌 — Q211 · Q302). 노래가 끝나는 순간 반경 안 플레이어 = 혼란(머리 감싸기 · 먹먹한 소리 · 비틀거림), 생물(방범 대상) = 붙잡힘. */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureSongTuning
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Song")
	bool bEnabled = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Song", meta = (ClampMin = "0", Units = "cm"))
	float Radius = 1000.f;

	/** 노래하는 시간(예고) — 맞으면 끊긴다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Song", meta = (ClampMin = "0.1", Units = "s"))
	float SingSeconds = 3.f;

	/** 플레이어 혼란 시간 · 젖었으면 배율(Q302 — 이끌림의 「젖으면 1.5배」를 그대로 옮김) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Song", meta = (ClampMin = "0", Units = "s"))
	float ConfuseSeconds = 3.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Song", meta = (ClampMin = "1"))
	float WetConfuseScale = 1.5f;

	/** 혼란 중 걸음 속도 배율 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Song", meta = (ClampMin = "0.01", ClampMax = "1"))
	float ConfuseMoveScale = 0.6f;


	/** 생물(방범 침입자) 붙잡힘 시간 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Song", meta = (ClampMin = "0", Units = "s"))
	float HoldCreatureSeconds = 3.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Song", meta = (ClampMin = "0", Units = "s"))
	float Cooldown = 15.f;

	/** 싸움 상대가 이 안이면 노래를 시작한다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Song", meta = (ClampMin = "0", Units = "cm"))
	float TriggerRange = 900.f;
};

/** 경계 · 방범(세이렌 — Q211 · Q304) */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureWatchTuning
{
	GENERATED_BODY()

	/** 야생: 플레이어가 이 안이면 울음으로 경고하고 이만큼 거리를 둔다(0 = 안 함 — 경계 종만) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Watch", meta = (ClampMin = "0", Units = "cm"))
	float WarnRadius = 0.f;

	/** 경고 울음 간격 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Watch", meta = (ClampMin = "0.5", Units = "s"))
	float WarnCryInterval = 6.f;

	/** 길들임: 풀어놓거나 기다리게 하면 지키는 반경(0 = 방범 없음). 집이 거점 안이면 거점 영역(BaseRadius)을 쓰고, 아니면 집 둘레 이 반경(Q304) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Watch", meta = (ClampMin = "0", Units = "cm"))
	float GuardRadius = 0.f;

	/** 주인이 지키는 곳 안에서 맞으면 때린 상대를 이만큼 노린다(Q304 (b)) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Watch", meta = (ClampMin = "0", Units = "s"))
	float OwnerHurtMemorySeconds = 10.f;

	/** 주인에게 「침입자」 알림 간격 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Watch", meta = (ClampMin = "0", Units = "s"))
	float GuardAlertCooldown = 30.f;
};

/** 색 영역 하나(등 · 배 · 무늬 · 뿔 · 눈 …). 팔레트에서 색 하나가 정해진다. */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureColorRegion
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Color")
	FName RegionName;

	/** 기본 팔레트(4~8색) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Color")
	TArray<FLinearColor> BasePalette;

	/** 비어 있지 않으면 수컷은 이 팔레트(수컷 깃은 화려하게) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Color")
	TArray<FLinearColor> MalePalette;

	/** 비어 있지 않으면 암컷은 이 팔레트 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Color")
	TArray<FLinearColor> FemalePalette;

	/** 끄면 흔들림 없이 팔레트 색 그대로(눈처럼 빛나는 영역) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Color")
	bool bJitter = true;
};

/** 모델 부위 하나 — 기본 도형(또는 진짜 메시 CustomMesh) + 색 영역 + 성별 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureBodyPart
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	FName PartName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	EGrimCreatureShape Shape = EGrimCreatureShape::Cube;

	/**
	 * 있으면 기본 도형 대신 이 메시를 부위로 쓴다 — Tripo 로 만든 진짜 몸(docs/art/creature-3d 「게임 안 메시 교체」).
	 * 아직 리깅 전 정적 메시라 다리는 움직이지 않는다(기본 도형 몸과 같다). Scale 은 메시 배율(1 = 블렌더에서 맞춘 실제 크기),
	 * 색 영역은 칠하지 않고 메시 재질(MI_<종>)을 그대로 쓴다.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	TSoftObjectPtr<UStaticMesh> CustomMesh;

	/** 캡슐 가운데 기준(크기 1 일 때, cm) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	FVector Location = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	FRotator Rotation = FRotator::ZeroRotator;

	/** 기본 도형(100cm) 배율 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	FVector Scale = FVector(0.3f);

	/** 색 영역 번호(ColorRegions 의 인덱스) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0", ClampMax = "5"))
	int32 ColorRegion = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	EGrimCreatureSexFilter Sex = EGrimCreatureSexFilter::Any;

	/** 그림자 걸음 중에도 보인다(불씨 같은 눈) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	bool bVisibleWhenHidden = false;
};

/**
 * 리깅 몸(Q253 — docs/art/creature-3d 「게임 안 리깅 몸」). Mesh 가 있으면 BodyParts 를 만들지 않고 이 스켈레탈 메시 하나가 몸이다.
 * 애님은 단일 노드(애님 블루프린트 없음): 움직이면 걷기를 이동 속도에 맞춘 재생 속도로, RunMinSpeed 이상이면 달리기(Q340), 멈추면 IdleAnim
 * (없으면 걷기 첫 프레임에 선다), 죽으면 DeathAnim 을 한 번(없으면 걷기 첫 프레임 + 몸을 옆으로 눕힘).
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureRigBody
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig")
	TSoftObjectPtr<USkeletalMesh> Mesh;

	/**
	 * 암컷 몸(같은 뼈대 — 스켈레톤을 수컷 것과 호환으로 묶어 같은 애님을 씀. 블렌더 blender_morph_shrink.py 가 성별 부위를 줄여 구운 메시). 예: 재칼로프 암컷 뿔 절반(Q342).
	 * 런타임 모프 타깃은 깊이 · 속도 패스가 모프 전 모양으로 그려 작은 뿔이 검고 큰 뿔 자국이 남았다(12-01) — 메시를 따로 둔다
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig")
	TSoftObjectPtr<USkeletalMesh> FemaleMesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig")
	TSoftObjectPtr<UAnimSequence> WalkAnim;

	/** 멈춰 있을 때. 없으면 걷기 첫 프레임에 세운다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig")
	TSoftObjectPtr<UAnimSequence> IdleAnim;

	/** 걷기 애님 1배속일 때 발이 미끄러지지 않는 이동 속도(크기 1) — 재생 속도 = 이동 속도 ÷ (이 값 × 개체 크기) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig", meta = (ClampMin = "1", Units = "cm/s"))
	float WalkAnimSpeed = 150.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig", meta = (ClampMin = "0"))
	float MinPlayRate = 0.6f;

	/** 달리기 애님이 없어 뛸 때도 걷기를 빨리 돌린다 — 너무 빠르면 다리가 떨려 보여 상한을 둔다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig", meta = (ClampMin = "0"))
	float MaxPlayRate = 2.5f;

	/** 이 수평 속도 아래는 멈춘 것으로 본다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig", meta = (ClampMin = "0", Units = "cm/s"))
	float IdleSpeed = 15.f;

	/** 달리기(Q340 — 블렌더 스크립트 공용 동작). 없으면 걷기를 빨리 돌린다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig")
	TSoftObjectPtr<UAnimSequence> RunAnim;

	/** 달리기 1배속에서 발이 안 미끄러지는 속도(크기 1) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig", meta = (ClampMin = "1", Units = "cm/s"))
	float RunAnimSpeed = 500.f;

	/** 이 수평 속도부터 달리기 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig", meta = (ClampMin = "0", Units = "cm/s"))
	float RunMinSpeed = 450.f;

	/** 죽기 — 한 번 재생하고 마지막 프레임에 멈춘다(쓰러져 눕는 동작이 들어 있어 몸을 따로 눕히지 않는다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig")
	TSoftObjectPtr<UAnimSequence> DeathAnim;

	// ── 나는 동작(새 — docs/systems/creatures 「리깅 몸 나는 동작」). 네 칸이 다 비면 땅 규칙만 돈다(넣기 전과 같다) ──

	/** 나는 중(이동 모드 Flying) 되풀이 — 날갯짓 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig|Flight")
	TSoftObjectPtr<UAnimSequence> FlapAnim;

	/** 나는 중 내려올 때(내림 속도 ≥ GlideDescendSpeed) 되풀이 — 활공. 없으면 날갯짓 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig|Flight")
	TSoftObjectPtr<UAnimSequence> GlideAnim;

	/** 땅 → 공중으로 바뀔 때 한 번 — 이륙. 끝나면 날갯짓 · 활공 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig|Flight")
	TSoftObjectPtr<UAnimSequence> TakeoffAnim;

	/** 공중 → 땅으로 바뀔 때 한 번 — 착지. 끝나면 땅 규칙(멈춤 · 걷기 · 달리기) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig|Flight")
	TSoftObjectPtr<UAnimSequence> LandAnim;

	/** 나는 중 아래로 이 속도 이상 내려오면 활공(이 값의 절반 아래로 느려지면 다시 날갯짓) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig|Flight", meta = (ClampMin = "0", Units = "cm/s"))
	float GlideDescendSpeed = 100.f;

	/** 캡슐 가운데 기준 자리(크기 1, cm) — 발은 RefreshPose 가 땅에 붙인다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig")
	FVector Location = FVector::ZeroVector;

	/** 메시 앞이 액터 +X 를 보게(Tripo → 블렌더 정리 메시는 머리가 +Y — Yaw -90) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig")
	FRotator Rotation = FRotator::ZeroRotator;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Rig", meta = (ClampMin = "0.01"))
	float Scale = 1.f;

	bool IsSet() const { return !Mesh.IsNull(); }
	bool HasFlightAnims() const { return !FlapAnim.IsNull() || !GlideAnim.IsNull() || !TakeoffAnim.IsNull() || !LandAnim.IsNull(); }
};

/**
 * 진짜 메시 몸(CustomMesh · 리깅 몸)의 개체 색 · 성별 부위(Q254 — docs/art/creature-3d 「개체 색 · 성별」).
 * 재질 M_GrimCreature 의 커스텀 프리미티브 데이터로 넣는다 — 0~2 털 색조 곱 차이 · 3 마스크 안 색상 돌림 · 4 성별 부풀림(cm).
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureMeshVariation
{
	GENERATED_BODY()

	/** 털 전체(색 마스크 밖) 색조 곱 = 이 영역 개체 색 ÷ 그 영역 기본 팔레트 첫 색. -1 이면 칠하지 않는다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MeshVariation", meta = (ClampMin = "-1", ClampMax = "5"))
	int32 BodyTintRegion = -1;

	/** 색 마스크 안(뿔 · 갈기 · 눈) 색상 돌림 = 이 영역 개체 색의 색상 − 기본 팔레트 첫 색의 색상. -1 이면 돌리지 않는다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MeshVariation", meta = (ClampMin = "-1", ClampMax = "5"))
	int32 MaskHueRegion = -1;

	/** 색조 곱 세기(0 = 끔 · 1 = 비율 그대로) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MeshVariation", meta = (ClampMin = "0", ClampMax = "1"))
	float TintStrength = 1.f;

	/** 색조 곱 채널 하한 · 상한 — 팔레트 밖 돌연변이 색이 텍스처를 날리거나 까맣게 만들지 않게 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MeshVariation", meta = (ClampMin = "0"))
	float TintMin = 0.4f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MeshVariation", meta = (ClampMin = "0"))
	float TintMax = 2.5f;

	/** 성별 부위 부풀림(cm) — 메시 정점 색 R(블렌더 --mask-bones 로 칠한 목털 · 갈기 자리)만큼 법선 방향. 재질 MI 의 UseSexPuff 가 켜진 몸만 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MeshVariation", meta = (Units = "cm"))
	float MaleSexPuff = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MeshVariation", meta = (Units = "cm"))
	float FemaleSexPuff = 0.f;
};

/** 전리품 한 줄 — 아이템 id(갈래 I 의 아이템 표) · 개수 · 확률 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureLootEntry
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot")
	FName ItemId;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot", meta = (ClampMin = "0"))
	int32 MinCount = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot", meta = (ClampMin = "0"))
	int32 MaxCount = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot", meta = (ClampMin = "0", ClampMax = "1"))
	float Chance = 1.f;
};

/** 생물 공격 하나 = 속성 하나(주속성 기술 · 부속성 기술이 따로) */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureAttack
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack")
	FName AttackName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (Categories = "Element"))
	FGameplayTag Element;

	/** 기본 피해(개체 힘 배율 × 상성이 곱해진다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0"))
	float Damage = 5.f;

	/** 대상 캡슐 겉면까지의 거리(cm) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0", Units = "cm"))
	float Range = 150.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0", Units = "s"))
	float Cooldown = 2.f;

	/** 넉백 속도(cm/s, 0 = 없음) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0"))
	float Knockback = 0.f;

	/** 대상에 주는 속성 자극 세기(0 = 자극 없음) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0"))
	float StimulusIntensity = 0.5f;

	/** 여러 공격이 함께 준비됐을 때 고를 가중치 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Attack", meta = (ClampMin = "0"))
	float Weight = 1.f;
};

/** 색 영역 하나의 개체 색 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureRegionColor
{
	GENERATED_BODY()

	/** 팔레트 번호(돌연변이면 변이 팔레트의 번호) */
	UPROPERTY(BlueprintReadOnly, Category = "Color")
	uint8 PaletteIndex = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Color")
	bool bMutant = false;

	/** 흔들림까지 들어간 최종 색 */
	UPROPERTY(BlueprintReadOnly, Category = "Color")
	FLinearColor Color = FLinearColor::White;
};

/**
 * 개체 기록(R23) — 생성 · 부화 때 서버가 굴리고 복제 · 접힌 기록 · (다음 묶음) 세이브가 이것 그대로를 쓴다.
 * 몸(색 · 크기)은 늘 이 기록의 값으로 만든다 — 씨앗으로 다시 굴리지 않는다. 번식장에서 난 새끼의 색은 굴린 것이 아니라 물려받은 것이다(갈래 B).
 * 길들이기(OwnerId · Loyalty · Nickname)는 UGrimCreatureTamingComponent 가 바꾸고 주인 세이브(Creatures.Owned)가 이것 그대로를 쓴다(갈래 T).
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureInstance
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Creature")
	FName SpeciesId;

	/** 굴린 씨앗 — 같은 씨앗 + 같은 종 = 같은 개체. 네트 확인에서 서버 · 클라이언트 개체를 잇는 이름으로도 쓴다 */
	UPROPERTY(BlueprintReadOnly, Category = "Creature")
	int32 Seed = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Creature")
	EGrimCreatureSex Sex = EGrimCreatureSex::Female;

	UPROPERTY(BlueprintReadOnly, Category = "Creature")
	TArray<FGrimCreatureRegionColor> Colors;

	/** 0.9~1.1, 거대 1.3~1.5 */
	UPROPERTY(BlueprintReadOnly, Category = "Creature")
	float SizeScale = 1.f;

	UPROPERTY(BlueprintReadOnly, Category = "Creature")
	bool bGiant = false;

	UPROPERTY(BlueprintReadOnly, Category = "Creature")
	bool bMutant = false;

	UPROPERTY(BlueprintReadOnly, Category = "Creature")
	EGrimCreaturePersonality Personality = EGrimCreaturePersonality::None;

	/** 체력 · 힘 배율(크기 ±5% · 거대 배율) */
	UPROPERTY(BlueprintReadOnly, Category = "Creature")
	float StatScale = 1.f;

	// ── 길들이기(갈래 T) ──

	/** 길들인 주인의 PlayerId(세이브 Player_<PlayerId> 와 같은 값 — FGrimPlayerIdentity). 야생 = 빈 문자열 */
	UPROPERTY(BlueprintReadOnly, Category = "Creature|Taming")
	FString OwnerId;

	/** 0~100, 길들인 직후 50(스펙). 야생은 0 */
	UPROPERTY(BlueprintReadOnly, Category = "Creature|Taming")
	float Loyalty = 0.f;

	UPROPERTY(BlueprintReadOnly, Category = "Creature|Taming")
	FString Nickname;

	// ── 번식(갈래 B — 개체 기록 v2) ──

	/** 세대: 0 = 야생에서 잡음, 번식장에서 나면 부모 가운데 큰 세대 + 1 */
	UPROPERTY(BlueprintReadOnly, Category = "Creature|Breeding")
	int32 Generation = 0;

	/** 어미 · 아비의 씨앗(같은 종). 야생 = 0 */
	UPROPERTY(BlueprintReadOnly, Category = "Creature|Breeding")
	int32 MotherSeed = 0;

	UPROPERTY(BlueprintReadOnly, Category = "Creature|Breeding")
	int32 FatherSeed = 0;

	bool IsValid() const { return !SpeciesId.IsNone(); }
	bool IsTamed() const { return !OwnerId.IsEmpty(); }
};

/** 떨어진 전리품 하나(굴린 결과) */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureLootDrop
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Loot")
	FName ItemId;

	UPROPERTY(BlueprintReadOnly, Category = "Loot")
	int32 Count = 0;
};

/** 죽음 기록 — 복제되어 클라이언트도 같은 전리품 · 죽인 이를 안다 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureDeath
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Creature")
	bool bDead = false;

	UPROPERTY(BlueprintReadOnly, Category = "Creature")
	TArray<FGrimCreatureLootDrop> Drops;

	/** 죽인 플레이어(없으면 다른 생물 · 환경) */
	UPROPERTY(BlueprintReadOnly, Category = "Creature")
	TObjectPtr<APlayerState> KillerPlayer;

	/** 죽인 것의 이름(로그 · 덤프) */
	UPROPERTY(BlueprintReadOnly, Category = "Creature")
	FString KillerName;
};

/** 접힌 개체 — 플레이어가 멀어 액터 없이 남은 기록(위치 · 유전 · 체력) */
USTRUCT()
struct GRIMOIRE_API FGrimFoldedCreature
{
	GENERATED_BODY()

	UPROPERTY()
	FGrimCreatureInstance Instance;

	UPROPERTY()
	FVector Location = FVector::ZeroVector;

	UPROPERTY()
	float HealthRatio = 1.f;

	UPROPERTY()
	int32 HerdId = 0;
};

/** 먹이 관계 표의 한 줄(Content/Grimoire/Data/CreatureEcology.csv). 행 이름은 아무거나. */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureEcologyRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ecology")
	FString Note;

	/** 쫓는 종 id */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ecology")
	FName Predator;

	/** 쫓기는 종 id */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ecology")
	FName Prey;

	/** 클수록 먼저 고른다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ecology")
	int32 Priority = 0;
};

/**
 * 런타임 서식 구역 표의 한 줄(Content/Grimoire/Data/CreatureHabitats.csv) — 맵 파일을 고치지 않고 생물을 놓는다.
 * 서버가 그 맵을 시작할 때 이 줄마다 서식 구역(AGrimHabitatVolume)을 하나 스폰한다. 행 이름 = 구역 이름.
 */
USTRUCT(BlueprintType)
struct GRIMOIRE_API FGrimCreatureHabitatRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat")
	FString Note;

	/** 맵 이름(경로 없이 — 예: L_OpenBeta) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat")
	FString Map;

	/** 종 id(설정 Species 에서 찾는다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat")
	FName Species;

	/** 구역 가운데(월드 cm) — 높이는 바닥 찾기에 쓰는 기준이라 대략이면 된다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat")
	FVector Center = FVector::ZeroVector;

	/** 구역 반크기(cm) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat")
	FVector Extent = FVector(1500.f, 1500.f, 1500.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat")
	int32 MaxCount = 2;

	/** 서식지 태그(; 로 나눔 — 예: Habitat.MoistSoil;Habitat.Field) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat")
	FString Tags;

	/** 0 = 아무렇게 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Habitat")
	int32 Seed = 0;
};

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GameplayTagContainer.h"
#include "Creatures/GrimCreatureFlight.h"
#include "Creatures/GrimCreatureTypes.h"
#include "GrimCreatureSpecies.generated.h"

class UGrimCreatureLocalBody;

/**
 * 생물 종 정의(R35 도감 확장 룰 · R23 개체 차이). 에셋 DA_Creature_<종> — Scripts/Creatures/make_creature_species.py 가 만든다.
 * 모델은 엔진 기본 도형 조합(BodyParts) · 진짜 메시 부위(CustomMesh) · 리깅 몸(RigBody — Q253). 기본 도형은 부위마다 다이내믹 머티리얼 Color,
 * 진짜 메시는 커스텀 프리미티브 데이터(MeshVariation — Q254)로 개체 색을 칠한다.
 */
UCLASS(BlueprintType)
class GRIMOIRE_API UGrimCreatureSpecies : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	virtual FPrimaryAssetId GetPrimaryAssetId() const override { return FPrimaryAssetId(TEXT("CreatureSpecies"), SpeciesId.IsNone() ? GetFName() : SpeciesId); }

	// ── 도감 ──

	/** 종 id — 개체 기록 · 서식 구역 · 먹이 관계 표 · 콘솔이 이 이름을 쓴다(예: Jackalope) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Codex")
	FName SpeciesId;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Codex")
	FText DisplayName;

	/** 바탕이 된 신화 · 민담 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Codex")
	FText Origin;

	/** 주속성 — 전투 역할 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Codex", meta = (Categories = "Element"))
	FGameplayTag PrimaryElement;

	/** 부속성 — 생태 특징(없어도 된다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Codex", meta = (Categories = "Element"))
	FGameplayTag SecondaryElement;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Codex")
	EGrimCreatureSizeClass SizeClass = EGrimCreatureSizeClass::Small;

	/** 고유 능력(Creature.Ability.*) — 하나(R35 「게임 능력을 하나 더한다」) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Codex", meta = (Categories = "Creature.Ability"))
	FGameplayTagContainer AbilityTags;

	// ── 능력치 ──

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats", meta = (ClampMin = "1"))
	float MaxHealth = 30.f;

	/** 공격 피해 배율(개체 StatScale 도 곱해진다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats", meta = (ClampMin = "0"))
	float Power = 1.f;

	/** 걷기(배회) 속도 cm/s */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats", meta = (ClampMin = "0"))
	float WalkSpeed = 200.f;

	/** 달리기(도망 · 사냥 · 싸움) 속도 cm/s */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats", meta = (ClampMin = "0"))
	float RunSpeed = 500.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats")
	EGrimCreatureTemperament Temperament = EGrimCreatureTemperament::Timid;

	/** 플레이어 · 포식자를 알아채는 거리(cm) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats", meta = (ClampMin = "0"))
	float PerceptionRadius = 1200.f;

	/** 공격적 종이 먼저 덤비는 거리(cm) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats", meta = (ClampMin = "0"))
	float AggroRadius = 800.f;

	/** 전투 끝 조건 ① 덮어쓰기(Q338): 이만큼 맞지도 때리지도 않았다. 0 = 공용 [/Script/Grimoire.GrimCombatSettings] QuietSeconds */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0", Units = "s"))
	float CombatQuietSeconds = 0.f;

	/** 전투 끝 조건 ② 덮어쓰기(Q338): 이 반경 안에 위협이 없다. 0 = 공용 ClearRadius */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat", meta = (ClampMin = "0", Units = "cm"))
	float CombatClearRadius = 0.f;

	/** 체력 비율이 이 아래면 도망(0 = 설정값) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats", meta = (ClampMin = "0", ClampMax = "1"))
	float FleeHealthRatio = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats")
	TArray<FGrimCreatureAttack> Attacks;

	// ── 생태 ──

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ecology")
	EGrimCreatureDiet Diet = EGrimCreatureDiet::Herbivore;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ecology")
	EGrimCreatureActivity Activity = EGrimCreatureActivity::Diurnal;

	/** 활동 시간 밖이면 잠들지 않고 사라진다(검은 개 — 밤에만 나온다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ecology")
	bool bHideOutsideActiveTime = false;

	/** 모닥불 · 불빛을 피한다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ecology")
	bool bAvoidsLight = false;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ecology", meta = (ClampMin = "1"))
	int32 HerdSizeMin = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ecology", meta = (ClampMin = "1"))
	int32 HerdSizeMax = 1;

	/** 사는 곳(Habitat.*) — 서식 구역 볼륨이 맞는지 볼 때 · 도감 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ecology", meta = (Categories = "Habitat"))
	FGameplayTagContainer HabitatTags;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ecology")
	EGrimCreatureWaterMovement WaterMovement = EGrimCreatureWaterMovement::Swim;

	/** 사냥 · 죽으면 떨구는 것 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Ecology")
	TArray<FGrimCreatureLootEntry> Loot;

	// ── 개체 차이 ──

	/** 색 영역 2~6개 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Variation")
	TArray<FGrimCreatureColorRegion> ColorRegions;

	/** 돌연변이 색(팔레트 밖, 3~5색) — 돌연변이면 영역 하나가 여기서 나온다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Variation")
	TArray<FLinearColor> MutantPalette;

	/** 수컷 비율(0.5 = 반반) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Variation", meta = (ClampMin = "0", ClampMax = "1"))
	float MaleRatio = 0.5f;

	/** 거대 개체 확률(스펙 제안 2%) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Variation", meta = (ClampMin = "0", ClampMax = "1"))
	float GiantChance = 0.02f;

	// ── 모양(임시 — 기본 도형) ──

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "5"))
	float CapsuleRadius = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "5"))
	float CapsuleHalfHeight = 30.f;

	/** 몸 · 머리 · 다리 · 뿔 · 꼬리 … 성별 부위는 Sex 로 켜고 끈다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	TArray<FGrimCreatureBodyPart> BodyParts;

	/** 리깅 몸(Q253) — 있으면 BodyParts 대신 이 스켈레탈 메시 하나 + 걷기. 그릴 때는 GetRigBody() 를 쓴다(로컬 몸이 있으면 그것) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	FGrimCreatureRigBody RigBody;

	/**
	 * 그릴 리깅 몸 — 이 PC 에 로컬 몸(UGrimCreatureLocalBody, 설정 LocalRigBodyRoot)이 있으면 그것, 없으면 RigBody.
	 * 종마다 처음 한 번 찾고 로그 한 줄을 남긴다. 그리지 않는 프로세스(전용 서버 · -nullrhi)는 찾지 않는다. 게임 스레드에서만 부른다
	 */
	const FGrimCreatureRigBody& GetRigBody() const;

	/** 진짜 메시 몸(CustomMesh · RigBody)의 개체 색 · 성별 부위(Q254) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Variation")
	FGrimCreatureMeshVariation MeshVariation;

	// ── 길들이기 자리(다음 묶음 — 갈래 T) ──

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Taming")
	bool bTameable = true;

	/** 길들이기 요구 서클 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Taming", meta = (ClampMin = "1", ClampMax = "10"))
	int32 TamingCircle = 1;

	/** 잘 듣는 파크툼의 속성(파크툼 + 속성 — 보통 주속성) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Taming", meta = (Categories = "Element"))
	FGameplayTag PreferredPactElement;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Taming")
	bool bMountable = false;

	// ── 종 행동(docs/spec/creature-behaviors — Q203 · Q210 · Q211) ──

	/** 묻힘 · 비명(맨드레이크) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Behavior")
	FGrimCreatureBurrowTuning Burrow;

	/** 물 밖 공중 유영(세이렌) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Behavior")
	FGrimCreatureHoverTuning Hover;

	/** 홀림 노래(세이렌) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Behavior")
	FGrimCreatureSongTuning Song;

	/** 경계 울음 · 방범(세이렌) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Behavior")
	FGrimCreatureWatchTuning Watch;

	/** 나는 종(번개매 — Q382) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Behavior")
	FGrimCreatureFlightTuning Flight;

	/** 일 적성(Creature.Work.*) — 생물 메뉴에 보인다. 작업 보드는 M5 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Behavior", meta = (Categories = "Creature.Work"))
	FGameplayTagContainer WorkTags;

	/** 비가 오지 않을 때 서식 구역 상한에 곱하는 비율(1 = 비와 상관없음 — 맨드레이크 「비 온 뒤 많이」는 1/3) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Behavior", meta = (ClampMin = "0", ClampMax = "1"))
	float DryCapScale = 1.f;

	/** 체력 비율 문턱(0 = 설정 WeakenedHealthRatio) */
	float GetFleeHealthRatio(float Fallback) const { return FleeHealthRatio > 0.f ? FleeHealthRatio : Fallback; }

	const FGrimCreatureAttack* FindAttack(const FGameplayTag& Element) const;

	/** 에디터 파이썬(make_creature_species.py)용: 이름으로 태그 · 태그 묶음. 없는 이름은 빈 태그 */
	UFUNCTION(BlueprintPure, Category = "Grimoire|Creature")
	static FGameplayTag RequestTag(FName TagName);

	UFUNCTION(BlueprintPure, Category = "Grimoire|Creature")
	static FGameplayTagContainer MakeTagContainer(const TArray<FName>& TagNames);

#if WITH_EDITOR
	virtual EDataValidationResult IsDataValid(class FDataValidationContext& Context) const override;
#endif

private:
	/** GetRigBody 가 찾아 둔 로컬 몸(없으면 nullptr) */
	UPROPERTY(Transient)
	TObjectPtr<UGrimCreatureLocalBody> LocalBody;

	bool bLocalBodyResolved = false;
};

/**
 * 로컬 전용 리깅 몸 — 저장소에 올리지 않는 폴더(설정 LocalRigBodyRoot)에 종마다 하나 둔다. 종 데이터의 RigBody 를 통째로(메시 + 동작 한 묶음) 바꿔 그린다.
 * 남의 에셋에서 나온 메시 · 뼈 · 키(갈래별 바탕 에셋 — docs/dev/market-assets)를 커밋하지 않고 이 PC 에서만 보려는 것. 보이는 것만 담는다.
 */
UCLASS(BlueprintType)
class GRIMOIRE_API UGrimCreatureLocalBody : public UDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	FGrimCreatureRigBody RigBody;
};

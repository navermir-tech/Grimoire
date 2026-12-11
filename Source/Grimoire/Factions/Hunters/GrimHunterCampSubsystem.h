#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Core/GrimSaveTypes.h"
#include "Factions/Hunters/GrimHunterCampDressing.h"
#include "Factions/Hunters/GrimHunterCampTypes.h"
#include "GrimHunterCampSubsystem.generated.h"

class AGrimHunter;
class AGrimQuestAnchor;
class AGrimHunterCampDressing;

/** 야영지 하나의 실행 상태(서버) */
struct FGrimHunterCampRuntime
{
	FGrimHunterCampDef Def;
	FGrimHunterCampState State;
	TArray<TWeakObjectPtr<AGrimHunter>> Members;
	TWeakObjectPtr<AGrimQuestAnchor> Anchor;
	/** 펼 때마다 하나씩 — 수 · 자리 굴림의 씨앗에 더한다 */
	int32 Generation = 0;
	/** 땅을 찾은 가운데(못 찾았으면 표의 자리) */
	FVector Ground = FVector::ZeroVector;
	bool bGrounded = false;
	float NearestPlayer = TNumericLimits<float>::Max();
	/** 땅을 찾을 때 잰 기울기 — 가운데와 반지름 고리 여덟 점의 높이 차(도). 음수 = 아직 안 잼 */
	float MaxSlopeDeg = -1.f;
	float MeanSlopeDeg = -1.f;
	/** 이 컴퓨터의 꾸밈(천막 · 모닥불 · 연기 · 불빛) */
	TWeakObjectPtr<AGrimHunterCampDressing> Dressing;
	/** 이 컴퓨터의 사람 가운데 가장 가까운 거리(꾸밈용) */
	float NearestLocal = TNumericLimits<float>::Max();

	FName GetTag() const;
	float GetUnfoldRadius() const;
	float GetFoldRadius() const;
	int32 CountAlive() const;
};

/**
 * 사냥꾼 야영지(M6 갈래 Q — docs/systems/hunters#camps). 서버 월드 서브시스템. HunterCamps.csv 의 이 맵 줄마다
 *  - 각 컴퓨터: 퀘스트 표지(AGrimQuestAnchor, 태그 HunterCamp_<이름>)를 가운데에 — 위치 목표 · 지도 퀘스트 아이콘.
 *  - 서버: CampUpdateInterval 마다 가까운 사람을 보고 편다(사냥꾼 스폰) / 접는다(살아 있는 사냥꾼을 지움) — 생태계와 같은 방식.
 *    다 쓰러지면 「잡힘」(게임 날)을 적고 HunterCamp.Cleared.<이름> 을 곁의 사람에게, RespawnDays 뒤 다시(세이브에 남는다).
 *    대장이 부른 부하는 집이 야영지 안이면 야영지 사람으로 센다.
 */
UCLASS()
class GRIMOIRE_API UGrimHunterCampSubsystem : public UWorldSubsystem, public IGrimSaveParticipant
{
	GENERATED_BODY()

public:
	static UGrimHunterCampSubsystem* Get(const UWorld* World);

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	/** 이 맵의 야영지 표를 읽는다(시작 · Reload). 문제는 로그 */
	void LoadCamps(const FString& MapName);

	/** 정의를 바로 쓴다(이 맵 줄만 — 시험 · LoadCamps). 이미 있던 같은 이름의 상태(폄 · 잡힘)는 잇는다 */
	void SetCamps(const TArray<FGrimHunterCampDef>& Defs, const FString& MapName);

	/** 시험: 게임 날을 이 값으로(음수면 시간 서브시스템) */
	void SetNowDaysOverride(double Days) { NowDaysOverride = Days; }

	/** 서버: 한 번 살핀다(타이머 · 콘솔 · 테스트) */
	void UpdateNow();

	/** 서버: 지금 펴거나 접는다(시험) — 다 잡힘 기록은 그대로 */
	bool ForceUnfold(FName CampId);
	bool ForceFold(FName CampId);

	/** 서버(시험): 붙잡은 야영지는 사람이 멀어도 접지 않는다 — 길 걷기 확인에서 펼친 채 지나가 보려고 */
	void SetHoldUnfolded(FName CampId, bool bHold) { if (bHold) { HeldUnfolded.Add(CampId); } else { HeldUnfolded.Remove(CampId); } }

	/** 이 판에서만 야영지 가운데를 옮긴다(자리 고르기 그림 — 표는 그대로). 펼쳐져 있으면 접고, 땅 · 꾸밈 · 표지를 새 자리로 */
	bool TryMoveCamp(FName CampId, const FVector2D& Center);
	/** 서버: 다 잡힘 기록을 지운다(None = 모두) */
	void ResetCleared(FName CampId = NAME_None);

	const TArray<FGrimHunterCampRuntime>& GetCamps() const { return Camps; }
	const FGrimHunterCampRuntime* FindCamp(FName CampId) const;

	/** 이 컴퓨터: 꾸밈을 한 번 살핀다(타이머 · 콘솔). bForce = 거리와 상관없이 모두 띄움 */
	void UpdateDressing(bool bForceShow = false);

	/** 꾸밈 표 줄 수 */
	int32 GetDressingRowCount() const { return DressingRows.Num(); }

	/** [CampDump] 줄들 */
	TArray<FString> Describe() const;

	/** 지금 게임 날(시간 서브시스템, 없으면 월드 시간 / 20분) */
	double GetNowDays() const;

	// IGrimSaveParticipant — 다 잡힘 기록만(펼친 사냥꾼은 남기지 않는다 — 다시 켜면 접힌 채)
	virtual EGrimSaveScope GetSaveScope() const override { return EGrimSaveScope::World; }
	virtual FName GetSaveId() const override { return TEXT("Hunter.Camps"); }
	virtual int32 GetSaveVersion() const override { return 1; }
	virtual void WriteSaveData(FArchive& Ar) override;
	virtual void ReadSaveData(FArchive& Ar, int32 Version) override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	bool IsServer() const;
	FGrimHunterCampRuntime* FindCampMutable(FName CampId);
	void Unfold(FGrimHunterCampRuntime& Camp);
	void Fold(FGrimHunterCampRuntime& Camp);
	void MarkCleared(FGrimHunterCampRuntime& Camp, AActor* Killer);
	bool FindCampGround(const FVector& Around, FVector& OutGround) const;
	/** 가운데 땅을 찾아 Ground · 표지 · 기울기를 맞춘다 */
	bool GroundCamp(FGrimHunterCampRuntime& Camp);
	void LoadDressing();
	bool IsQuestWaiting(const FGrimHunterCampRuntime& Camp) const;
	void AdoptMinions(FGrimHunterCampRuntime& Camp);
	void HandleHunterDown(AGrimHunter* Hunter, AActor* Killer);

	TArray<FGrimHunterCampRuntime> Camps;
	/** 세이브에서 읽었는데 아직 표에 없는 기록(표가 늦게 읽힐 때) */
	TMap<FName, double> PendingCleared;
	FTimerHandle UpdateTimer;
	FTimerHandle DressingTimer;
	TArray<FGrimHunterCampDressingRow> DressingRows;
	FDelegateHandle HunterDownHandle;
	TArray<FVector> PlayerLocations;
	double NowDaysOverride = -1.0;
	TSet<FName> HeldUnfolded;
};

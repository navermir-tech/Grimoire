#pragma once

#include "CoreMinimal.h"
#include "Base/GrimBaseStations.h"
#include "Creatures/Breeding/GrimBreedingMath.h"
#include "Creatures/GrimTamingTypes.h"
#include "GrimBreedingPen.generated.h"

class AGrimCreature;
class AGrimCreatureBox;
class UGrimCreatureSpecies;

DECLARE_MULTICAST_DELEGATE_OneParam(FGrimBreedingPenChangedNative, class AGrimBreedingPen* /*Pen*/);

/** 번식장 후보 한 마리(풀어놓은 내 생물 — 화면 · 판정) */
struct FGrimBreedingCandidate
{
	TWeakObjectPtr<AGrimCreature> Creature;
	FGrimCreatureInstance Instance;
	/** 다른 번식장에 이미 들어 있다 */
	bool bBusy = false;
};

/**
 * 번식장(R15 · 갈래 B — docs/systems/creatures 「번식」). 거점 시설: F = 소지품 「번식장」 탭.
 *  - 넣기: 이 번식장 둘레(거점 안이면 그 거점, 밖이면 CandidateRadius)의 상자에서 풀어놓은 생물 가운데 암수 한 쌍.
 *    조건: 같은 종 · 다른 성별 · 둘 다 충성도 MinLoyalty 이상 · 둘 다 넣는 사람의 것(GrimBreedingMath::CheckPair). 부모는 그대로 풀어놓은 채 일한다.
 *  - 시간: 실제 BreedSeconds(전설 × LegendaryTimeScale). 서버가 켜져 있는 동안 TickSeconds 마다 센다. 부모가 없어지거나 조건이 깨지면 멈춘다(Paused).
 *  - 새끼: GrimBreedingMath::MakeChild(어미, 아비) — 겹치지 않는 새 씨앗. 주인의 생물 보관함으로 간다. 자리가 없거나 주인이 없으면 번식장이 데리고 기다린다(Waiting).
 *  - 복제: 상태 · 부모 · 시간 · 기다리는 새끼 · 마지막 새끼를 모두에게(화면 · 두 쪽 견주기).
 *  - 세이브: World 「BreedingPen.<이름>」 v1 — 상태 · 종 · 부모 씨앗 · 주인 · 지난 시간 · 걸리는 시간 · 기다리는 새끼(개체 기록 v2) · 낳은 수.
 */
UCLASS()
class GRIMOIRE_API AGrimBreedingPen : public AGrimStationBase
{
	GENERATED_BODY()

public:
	AGrimBreedingPen();

	static const FName TabId;

	// ───── 읽기(서버 · 클라이언트) ─────

	EGrimBreedingState GetState() const { return State; }
	FName GetSpeciesId() const { return SpeciesId; }
	int32 GetMotherSeed() const { return MotherSeed; }
	int32 GetFatherSeed() const { return FatherSeed; }
	const FString& GetOwnerId() const { return OwnerId; }
	float GetElapsedSeconds() const { return ElapsedSeconds; }
	float GetTotalSeconds() const { return TotalSeconds; }
	float GetRemainingSeconds() const { return FMath::Max(0.f, TotalSeconds - ElapsedSeconds); }
	EGrimBreedingBlock GetPauseBlock() const { return PauseBlock; }
	bool IsParentMissing() const { return bParentMissing; }
	const FGrimOwnedCreatureRecord& GetWaitingChild() const { return WaitingChild; }
	const FGrimCreatureInstance& GetLastChild() const { return LastChild; }
	int32 GetChildCount() const { return ChildCount; }
	bool IsUsing(FName InSpeciesId, int32 Seed) const;

	/** 이 번식장이 고르는 생물: 둘레 상자에서 풀어놓은 OwnerFilter 의 생물(비면 모두). 서버 · 클라이언트 */
	TArray<FGrimBreedingCandidate> GatherCandidates(const FString& OwnerFilter) const;

	/** 이 번식장이 보는 곳에서 그 생물(풀어놓은 액터). 없으면 nullptr */
	AGrimCreature* FindParent(FName InSpeciesId, int32 Seed) const;

	/** 화면 한 줄: 상태 · 남은 시간 · 까닭 */
	FText DescribeState() const;

	FGrimBreedingPenChangedNative OnPenChanged;

	// ───── 서버 ─────

	/** 넣고 시작한다. 막히면 그 까닭을 돌려주고 아무것도 바꾸지 않는다 */
	EGrimBreedingBlock StartBreeding(const FString& RequesterId, FName InSpeciesId, int32 InMotherSeed, int32 InFatherSeed);

	/** 그만둔다(기다리는 새끼가 있으면 거부 — 새끼를 잃지 않게). 넣은 사람만 */
	bool CancelBreeding(const FString& RequesterId);

	/** 시간을 그만큼 보낸다(틱 · 콘솔 「시간 당기기」) */
	void AdvanceSeconds(float Seconds);

	/** 기다리는 새끼를 주인의 보관함에 넣어 본다. 넣었으면 true */
	bool TryDeliver();

	// ───── 시설 ─────

	virtual FText GetInteractPrompt(const APawn* Pawn) const override;
	virtual FName GetStationTabId() const override { return TabId; }

	virtual int32 GetSaveVersion() const override { return 1; }
	virtual void WriteSaveData(FArchive& Ar) override;
	virtual void ReadSaveData(FArchive& Ar, int32 Version) override;

	/** 세이브 바이트 → 상태(테스트 · 다시 불러오기). 깨졌으면 false */
	static bool SerializeState(FArchive& Ar, int32 Version, EGrimBreedingState& InOutState, FName& InOutSpecies, int32& InOutMother, int32& InOutFather,
		FString& InOutOwner, float& InOutElapsed, float& InOutTotal, FGrimOwnedCreatureRecord& InOutWaiting, int32& InOutChildCount);

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual const TCHAR* GetSavePrefix() const override { return TEXT("BreedingPen"); }

	UFUNCTION()
	void OnRep_Pen();

	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Straw;

	UPROPERTY(VisibleAnywhere, Category = "Components")
	TObjectPtr<UStaticMeshComponent> Nest;

private:
	void TickPen();
	/** 부모 둘을 찾아 조건을 다시 본다(서버) */
	EGrimBreedingBlock CheckParents(FGrimCreatureInstance& OutMother, FGrimCreatureInstance& OutFather, bool& bOutMissing) const;
	/** 새끼를 만든다(서버) */
	void Hatch(const FGrimCreatureInstance& Mother, const FGrimCreatureInstance& Father);
	/** 이 종에서 이미 쓰는 씨앗(세계 · 상자 · 보관함 · 가진 기록 · 번식장) */
	TSet<int32> GatherTakenSeeds(FName InSpeciesId) const;
	/** 거점 안이면 그 거점 안, 아니면 반경 안인가 */
	bool IsBoxInReach(const AGrimCreatureBox& Box) const;
	void ClearPair();
	void MarkChanged();
	void RefreshNest();

	UPROPERTY(ReplicatedUsing = OnRep_Pen)
	EGrimBreedingState State = EGrimBreedingState::Empty;

	UPROPERTY(ReplicatedUsing = OnRep_Pen)
	FName SpeciesId;

	UPROPERTY(ReplicatedUsing = OnRep_Pen)
	int32 MotherSeed = 0;

	UPROPERTY(ReplicatedUsing = OnRep_Pen)
	int32 FatherSeed = 0;

	UPROPERTY(ReplicatedUsing = OnRep_Pen)
	FString OwnerId;

	UPROPERTY(ReplicatedUsing = OnRep_Pen)
	float ElapsedSeconds = 0.f;

	UPROPERTY(ReplicatedUsing = OnRep_Pen)
	float TotalSeconds = 0.f;

	UPROPERTY(ReplicatedUsing = OnRep_Pen)
	EGrimBreedingBlock PauseBlock = EGrimBreedingBlock::Ok;

	UPROPERTY(ReplicatedUsing = OnRep_Pen)
	bool bParentMissing = false;

	UPROPERTY(ReplicatedUsing = OnRep_Pen)
	FGrimOwnedCreatureRecord WaitingChild;

	/** 마지막으로 난 새끼(보관함에 들어간 뒤에도 — 화면 · 두 쪽 견주기) */
	UPROPERTY(ReplicatedUsing = OnRep_Pen)
	FGrimCreatureInstance LastChild;

	UPROPERTY(ReplicatedUsing = OnRep_Pen)
	int32 ChildCount = 0;

	FTimerHandle PenTimer;
	double LastTickTime = 0.0;
	float DeliverCooldown = 0.f;
};

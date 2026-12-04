#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/GrimSaveTypes.h"
#include "Creatures/Work/GrimWorkTypes.h"
#include "GrimWorkBoard.generated.h"

class AActor;
class AGrimBaseCore;
class AGrimCreature;
class AGrimFarmPlot;
class AGrimStorageChest;
struct FGrimItemInstance;

/** 일꾼이 맡은 일 */
struct FGrimWorkJob
{
	FName WorkId;
	TWeakObjectPtr<AActor> Target;

	bool IsValid() const { return !WorkId.IsNone() && Target.IsValid(); }
};

/**
 * 거점 작업 보드 — 거점 핵에 붙는다. 놀고 있는 일꾼이 물으면(ScanSeconds 마다) 서버가 거점 안을 훑어 일 하나를 맡긴다(예약).
 * 생물마다 끈 일 목록(Off)은 모두에게 복제된다(「일꾼」 탭). 세이브: World 「WorkBoard.<핵 이름>」 v1 — 끈 일 + 마지막으로 낳은 날.
 */
UCLASS()
class GRIMOIRE_API UGrimWorkBoard : public UActorComponent, public IGrimSaveParticipant
{
	GENERATED_BODY()

public:
	UGrimWorkBoard();

	/** 이 생물을 풀어놓은 상자가 든 거점의 보드. 거점 밖이면 nullptr */
	static UGrimWorkBoard* FindFor(const AGrimCreature& Creature);

	/** 이 거점에서 일하는 생물: 이 거점 안의 상자에서 풀어놓았다(서버 · 클라이언트) */
	TArray<AGrimCreature*> GetWorkers() const;

	bool IsOn(const AGrimCreature& Creature, FName WorkId) const;

	// ───── 서버 ─────

	void SetOn(const AGrimCreature& Creature, FName WorkId, bool bOn);

	/** 할 일 하나를 맡는다(예약). 없으면 빈 일 */
	FGrimWorkJob Take(const AGrimCreature& Creature);

	/** 맡은 일을 아직 해야 하나(그사이 비가 왔거나 · 누가 거뒀거나 · 꺼졌으면 false) */
	bool IsStillNeeded(const AGrimCreature& Creature, const FGrimWorkJob& Job) const;

	/** 일을 마친다. 거둔 것은 바로 저장고에 들어간다 — 짐을 나르는 시늉을 할 그 저장고(없으면 nullptr) */
	AActor* Finish(AGrimCreature& Creature, const FGrimWorkJob& Job);

	/** 예약을 푼다 */
	void Release(const AGrimCreature& Creature);

	// ───── 세이브 ─────

	virtual EGrimSaveScope GetSaveScope() const override { return EGrimSaveScope::World; }
	virtual FName GetSaveId() const override;
	virtual void WriteSaveData(FArchive& Ar) override;
	virtual void ReadSaveData(FArchive& Ar, int32 Version) override;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
	const AGrimBaseCore* GetCore() const;
	bool IsNeeded(const FGrimWorkDefinition& Work, const AActor& Target, const AGrimCreature& Creature) const;
	int32 Today() const;
	/** 다 넣을 자리가 있는 가장 가까운 저장고 */
	AGrimStorageChest* FindChest(const FVector& From, TConstArrayView<FGrimItemInstance> Items) const;
	static bool HasRoom(const AGrimStorageChest& Chest, TConstArrayView<FGrimItemInstance> Items);
	/** 이 밭을 거두면 나올 것 */
	static TArray<FGrimItemInstance> GetYield(const AGrimFarmPlot& Plot);
	/** 접속한 사람마다 일꾼 시키기 컴포넌트를 붙인다 */
	void EnsurePlayerComponents();

	UPROPERTY(Replicated)
	TArray<FGrimWorkOff> Off;

	/** 마지막으로 낸 날(목축) — 같은 모양의 열쇠와 날 번호 */
	TArray<TPair<FGrimWorkOff, int32>> Produced;

	TMap<TWeakObjectPtr<const AGrimCreature>, FGrimWorkJob> Taken;
	FTimerHandle PlayerTimer;
};

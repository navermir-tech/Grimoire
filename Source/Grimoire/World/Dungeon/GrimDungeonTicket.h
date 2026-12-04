#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Info.h"
#include "GrimDungeonTicket.generated.h"

class ACharacter;
class ULevelStreamingDynamic;
struct FGrimDungeonRow;

DECLARE_LOG_CATEGORY_EXTERN(LogGrimDungeon, Log, All);

/**
 * 던전에 들어간 사람 한 명의 표 — 그 사람에게만 복제된다(docs/systems/dungeon 「들어가고 나오는 순서」).
 *
 * 서버가 레벨 이름과 자리를 정해 알려 주면 그 사람의 컴퓨터가 **같은 이름으로** 레벨을 띄우고 「준비됨」을 보낸다.
 * 서버는 화면을 어둡게 한 뒤 옮기고, 그 사람 쪽에 바닥이 생길 때까지 움직임을 멈춰 둔다(안 그러면 허공에서 떨어진다).
 * 호스트도 같은 길을 쓴다 — RPC 가 그 자리에서 불린다. 표가 사라지면 그 사람의 레벨도 내려간다.
 */
UCLASS(NotPlaceable, Transient)
class GRIMOIRE_API AGrimDungeonTicket : public AInfo
{
	GENERATED_BODY()

public:
	AGrimDungeonTicket();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Tick(float DeltaSeconds) override;

	// ── 서버 ──

	/** 빈 이름이면 레벨 없이 나가기만 한다 */
	void SetPlace(const FGrimDungeonRow& Row, const FString& InInstanceName);
	/** 입구로 옮기고, 도착하면 표를 없앤다. bNow = 어두워지기를 기다리지 않고 바로(허공에 있을 때) */
	void Leave(bool bNow);
	/** 던전 안에 서 있다 */
	bool IsInside() const { return Step == EStep::Inside; }
	/** 그 사람이 지금 보는 상태를 물어본다 → LastReport */
	void RequestReport();

	FString LastReport;
	int32 LastReportMemoryMB = 0;
	/** 마지막으로 옮기는 데 걸린 시간(초, 어두워지는 시간은 뺌) · 도착한 뒤 떨어진 거리(cm) */
	float LastMoveSeconds = 0.f;
	float LastDrop = 0.f;

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	enum class EStep : uint8 { Loading, FadingOut, Moving, Inside };

	UFUNCTION()
	void HandleLevelShown();
	void SetStep(EStep InStep);
	void Fade(bool bToBlack) const;
	/** 서버: 나가는 중이면 나오는 자리로, 아니면 던전 안으로 */
	void MoveNow();
	/** 서버: 따라오는 생물과 젬냥을 곁으로 — 둘 다 거리를 수평으로만 재서 2 km 위아래를 모른다 */
	void BringCompanions() const;
	ACharacter* GetCharacter() const;
	/** 이 컴퓨터의 해 · 하늘 · 안개를 끄고 켠다(하늘은 복제되지 않아 남의 화면에는 영향이 없다) */
	void SetSkyHidden(bool bHide);

	UFUNCTION(Server, Reliable)
	void ServerLevelReady();
	UFUNCTION(Client, Reliable)
	void ClientMoved(FVector Target, float Yaw, bool bInDungeon);
	UFUNCTION(Server, Reliable)
	void ServerFloorFound();
	UFUNCTION(Server, Reliable)
	void ServerSettled(float Drop, bool bOnGround);
	UFUNCTION(Client, Reliable)
	void ClientRequestReport();
	UFUNCTION(Server, Reliable)
	void ServerReport(const FString& State, int32 MemoryMB);

	UPROPERTY(Replicated)
	FString LevelPackage;
	UPROPERTY(Replicated)
	FString InstanceName;
	UPROPERTY(Replicated)
	FVector Origin = FVector::ZeroVector;

	UPROPERTY(Transient)
	TObjectPtr<ULevelStreamingDynamic> ClientLevel;

	// 서버
	EStep Step = EStep::Loading;
	float StepSeconds = 0.f;
	bool bLevelReady = false;
	bool bLeaving = false;
	FVector Exit = FVector::ZeroVector;
	float ExitYaw = 0.f;

	// 옮겨지는 쪽(그 사람의 컴퓨터)
	bool bSkyHidden = false;
	enum class EArrival : uint8 { None, WaitingFloor, Settling };
	EArrival Arrival = EArrival::None;
	FVector ArrivalTarget = FVector::ZeroVector;
	float ArrivalSeconds = 0.f;
	double LowestZ = 0.0;
};

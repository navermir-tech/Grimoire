#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Core/GrimInteractable.h"
#include "GrimTowerDisc.generated.h"

class UBoxComponent;
class UStaticMeshComponent;

/** 원판이 서는 곳 하나(액터 기준 높이 · 빛 다리 방위) */
USTRUCT(BlueprintType)
struct FGrimTowerDiscStop
{
	GENERATED_BODY()

	/** 원판 윗면 높이(cm, 액터 원점 기준) — 그 층 계단참 높이 */
	UPROPERTY(EditAnywhere, Category = "Disc")
	float Height = 0.f;

	/** 빛 다리 방위(도, 0 = 액터 +X) — bBridge 일 때 */
	UPROPERTY(EditAnywhere, Category = "Disc")
	float BridgeYaw = 0.f;

	/** 계단참으로 빛 다리를 거나(대홀 바닥은 원판이 바닥에 놓여 다리가 없다) */
	UPROPERTY(EditAnywhere, Category = "Disc")
	bool bBridge = false;

	/** 계단참 안쪽 가장자리 반지름(cm) — 0 이면 원판의 LandingRadius. 9 m 회랑처럼 먼 곳은 긴 빛 다리가 걸린다 */
	UPROPERTY(EditAnywhere, Category = "Disc")
	float LandingRadius = 0.f;
};

/** 복제되는 움직임 — 모든 기계가 서버 시각으로 같은 높이를 계산한다 */
USTRUCT()
struct FGrimTowerDiscMove
{
	GENERATED_BODY()

	UPROPERTY()
	int32 From = 0;

	UPROPERTY()
	int32 To = 0;

	/** 출발 서버 시각(초) */
	UPROPERTY()
	double StartTime = 0.0;
};

/** 원판 높이 계산(테스트용 순수 함수) */
struct GRIMOIRE_API FGrimTowerDiscMath
{
	/** From → To 를 Speed(cm/s)로 Elapsed 초 갔을 때 높이. 0 이하 속도는 바로 도착 */
	static float HeightAt(float FromHeight, float ToHeight, double Elapsed, float Speed);

	/** 걸리는 시간(초) */
	static double TravelTime(float FromHeight, float ToHeight, float Speed);

	/** 버튼이 보내는 곳: 위(Direction 1) · 아래(−1) 한 층. 더 갈 곳이 없으면 INDEX_NONE */
	static int32 NextStop(int32 Current, int32 NumStops, int32 Direction);

	/** 원판 위 자리(원판 가운데 기준 cm)에서 누를 수 있는 버튼: 1 위 · −1 아래 · 0 없음. 위 버튼은 +Y, 아래 버튼은 −Y 쪽 */
	static int32 ButtonAt(const FVector2D& Local, float ButtonRadius, float Reach);

	/** 원판 위 안내 글(갈 층) */
	static FString RidePrompt(const TArray<FString>& Floors, int32 Current, int32 Next);

	/** 대홀 바닥 구멍의 덮개가 닫혀 있나 — 원판이 구멍을 지나거나 바로 밑(탄 사람 머리 높이 안)에 있을 때만 연다 */
	static bool IsCoverClosed(float DiscHeight, float CoverHeight);
};

/**
 * 마법탑 우물 안 「떠오르는 원판」(Q347 · docs/art/tower-redesign.md 「구현」 · docs/systems/tower.md) — 1 단계 뼈대: 꾸밈 없이 자리와 움직임만.
 *
 * - 서버 권위: 어디로 갈지는 서버가 정하고(Interact), 출발 시각 · 출발 · 도착 번호만 복제한다. 높이는 각 기계가 서버 시각으로 계산해 원판 메시를 옮긴다
 *   (캐릭터 이동이 움직이는 바닥으로 태워 준다).
 * - F(IGrimInteractable): 원판 위에는 위(▲) · 아래(▼) 버튼이 하나씩 있고, 그 앞에서 누르면 한 층씩 간다(Q387). 모든 층의 계단참 · 대홀 마법진 · 지하 1층 룬 기관에서 「원판 부르기」.
 * - 대홀 바닥에는 원판이 지하 1층으로 내려가는 구멍이 있다. 원판이 없을 때는 덮개가 막는다.
 * - 서 있을 때만 빛 다리(원판 가장자리 → 계단참)가 켜지고, 그 계단참의 우물 쪽 난간 틈을 막던 문(보이지 않는 벽)이 열린다.
 *   움직이는 동안은 원판 둘레 보이지 않는 울타리가 탄 사람을 붙든다.
 * - 콘솔(개발): Grim.Tower.Disc <번호> — 서버에서 그 층으로 보낸다(점검 스크립트용).
 */
UCLASS()
class GRIMOIRE_API AGrimTowerDisc : public AActor, public IGrimInteractable
{
	GENERATED_BODY()

public:
	AGrimTowerDisc();

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	// IGrimInteractable
	virtual bool GetInteractionOffer(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const override;
	virtual bool Interact(APawn* Pawn, int32 Token) override;

	/** 서버: 그 번호로 보낸다. 움직이는 중이거나 같은 곳이면 false */
	bool SendTo(int32 StopIndex);

	/** 지금 서 있는 곳 번호(움직이는 중이면 INDEX_NONE) */
	int32 GetStoppedIndex() const;

	/** 지금 원판 윗면 높이(cm, 액터 기준) */
	float GetCurrentHeight() const;

	const TArray<FGrimTowerDiscStop>& GetStops() const { return Stops; }

	UPROPERTY(EditAnywhere, Category = "Disc")
	TArray<FGrimTowerDiscStop> Stops;

	/** 원판 반지름(cm) — 탄 사람 · 울타리 자리 */
	UPROPERTY(EditAnywhere, Category = "Disc")
	float DiscRadius = 260.f;

	/** 계단참 안쪽 가장자리 반지름(cm) — 문 자리 */
	UPROPERTY(EditAnywhere, Category = "Disc")
	float LandingRadius = 320.f;

	/** 오르내리는 속도(cm/s) — Q347 제안 초당 6 m */
	UPROPERTY(EditAnywhere, Category = "Disc")
	float Speed = 600.f;

	/** 계단참에서 부를 수 있는 거리(cm, 문 자리에서) */
	UPROPERTY(EditAnywhere, Category = "Disc")
	float CallRange = 300.f;

	/** 다리 없는 곳(대홀 · 지하 1층)에서 부를 수 있는 거리(cm, 원판 가장자리에서) */
	UPROPERTY(EditAnywhere, Category = "Disc")
	float FloorCallRange = 150.f;

	/** 처음 서 있는 곳 번호(대홀) */
	UPROPERTY(EditAnywhere, Category = "Disc")
	int32 StartStop = 0;

	/** 덮개가 막는 바닥 구멍이 있는 곳 번호(대홀). 없으면 INDEX_NONE */
	UPROPERTY(EditAnywhere, Category = "Disc")
	int32 CoverStop = INDEX_NONE;

	/** 위 · 아래 버튼 자리(원판 가운데에서 cm)와 누를 수 있는 거리(cm) */
	UPROPERTY(EditAnywhere, Category = "Disc")
	float ButtonRadius = 175.f;

	UPROPERTY(EditAnywhere, Category = "Disc")
	float ButtonReach = 130.f;

	/** 계단참 문 겉모습(가는 난간 문, 로컬 X = 우물 바깥쪽 · Y = 폭) — 원판이 그 층에 없을 때 보이고, 서면 사라진다.
	 *  비면 보이지 않는 벽만(main 12-02 「계단참 원판 틈의 난간 문을 뼈대에」) */
	UPROPERTY(EditAnywhere, Category = "Disc")
	TObjectPtr<UStaticMesh> GateMesh;

private:
	UPROPERTY(VisibleAnywhere, Category = "Disc")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, Category = "Disc")
	TObjectPtr<UStaticMeshComponent> DiscMesh;

	UPROPERTY(VisibleAnywhere, Category = "Disc")
	TObjectPtr<UStaticMeshComponent> BridgeMesh;

	UPROPERTY(VisibleAnywhere, Category = "Disc")
	TObjectPtr<UStaticMeshComponent> CoverMesh;

	UPROPERTY(VisibleAnywhere, Category = "Disc")
	TObjectPtr<UStaticMeshComponent> UpButtonMesh;

	UPROPERTY(VisibleAnywhere, Category = "Disc")
	TObjectPtr<UStaticMeshComponent> DownButtonMesh;

	/** 긴 빛 다리(9 m 회랑)의 양옆 — 빛 난간과 보이지 않는 벽 */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> BridgeRails;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UBoxComponent>> BridgeGuards;

	UPROPERTY(ReplicatedUsing = OnRep_Move)
	FGrimTowerDiscMove Move;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UBoxComponent>> Gates;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UStaticMeshComponent>> GateVisuals;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UBoxComponent>> Fence;

	UFUNCTION()
	void OnRep_Move();

	double Now() const;
	void ApplyState();
	void ApplyCover();
	float LandingRadiusOf(const FGrimTowerDiscStop& Stop) const { return Stop.LandingRadius > 0.f ? Stop.LandingRadius : LandingRadius; }
	/** 긴 빛 다리 위에 사람이 있나(서버) — 있으면 떠나지 않는다 */
	bool IsLongBridgeOccupied(int32 StopIndex) const;
	bool IsRiding(const APawn* Pawn) const;
	int32 NearLanding(const APawn* Pawn, float& OutDist) const;

	int32 AppliedStop = INDEX_NONE - 1;
	static constexpr int32 FenceCount = 12;
	/** 이보다 긴 빛 다리(cm)는 양옆 난간이 있고, 사람이 건너는 동안 원판이 떠나지 않는다 */
	static constexpr float LongBridge = 200.f;
	static constexpr float LongBridgeWidth = 162.f;
};

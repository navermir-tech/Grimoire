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

	/** 원판 위에서 F: 내려다보면(피치 < PitchDown) 아래 층, 아니면 위 층. 꼭대기에선 아래, 맨 아래에선 위. 서 있을 곳이 하나면 INDEX_NONE */
	static int32 NextStop(int32 Current, int32 NumStops, float ViewPitch, float PitchDown = -20.f);
	/** 원판 위 안내 글: 갈 층 + 다른 쪽 층으로 가는 법. Floors = 서는 곳마다 층 이름 */
	static FString RidePrompt(const TArray<FString>& Floors, int32 Current, int32 Next);
};

/**
 * 마법탑 우물 안 「떠오르는 원판」(Q347 · docs/art/tower-redesign.md 「구현」 · docs/systems/tower.md) — 1 단계 뼈대: 꾸밈 없이 자리와 움직임만.
 *
 * - 서버 권위: 어디로 갈지는 서버가 정하고(Interact), 출발 시각 · 출발 · 도착 번호만 복제한다. 높이는 각 기계가 서버 시각으로 계산해 원판 메시를 옮긴다
 *   (캐릭터 이동이 움직이는 바닥으로 태워 준다).
 * - F(IGrimInteractable): 원판 위에 서 있으면 「위 층으로 / 아래 층으로」(내려다보면 아래), 계단참에서는 「원판 부르기」.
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
	bool IsRiding(const APawn* Pawn) const;
	int32 NearLanding(const APawn* Pawn, float& OutDist) const;

	int32 AppliedStop = INDEX_NONE - 1;
	static constexpr int32 FenceCount = 12;
};

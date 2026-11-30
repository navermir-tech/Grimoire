#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/GrimSaveTypes.h"
#include "Engine/NetSerialization.h"
#include "World/GrimMapTypes.h"
#include "GrimMapComponent.generated.h"

class APlayerState;
class UGrimMapComponent;

DECLARE_MULTICAST_DELEGATE_OneParam(FGrimOnMapStateChanged, UGrimMapComponent* /*Map*/);

/** 일행 위치(서버가 낮은 빈도로 — 폰이 복제되지 않는 먼 일행용) */
USTRUCT()
struct GRIMOIRE_API FGrimMapPartyState
{
	GENERATED_BODY()

	UPROPERTY()
	FVector_NetQuantize10 Location = FVector::ZeroVector;

	/** yaw(도) */
	UPROPERTY()
	float Yaw = 0.f;

	UPROPERTY()
	bool bValid = false;

	UPROPERTY()
	bool bDowned = false;
};

/**
 * 한 플레이어의 지도 기록(docs/systems/map-minimap.md). PlayerState 에 붙는다 — 구역 컴포넌트처럼 UGrimMapSubsystem(서버)이 런타임에 붙인다(이름 "GrimMap").
 *  - 가 본 표식(Q168 — 그 자리 80 m 안을 지남): 서버가 정하고 소유 클라이언트에게만 복제, 세이브.
 *  - 핀: 큰 지도에서 찍는다(서버 RPC), 모두에게 복제(일행에게 공유), 세이브.
 *  - 일행 위치: 서버가 PartyUpdateSeconds 마다 — 소유자 빼고 모두에게.
 *  - 세이브: IGrimSaveParticipant(Player, "World.Map").
 */
UCLASS(ClassGroup = (Grimoire), meta = (BlueprintSpawnableComponent))
class GRIMOIRE_API UGrimMapComponent : public UActorComponent, public IGrimSaveParticipant
{
	GENERATED_BODY()

public:
	UGrimMapComponent();

	static const FName ComponentName;

	static UGrimMapComponent* FindForPlayerState(const APlayerState* PlayerState);
	/** 폰 · 컨트롤러 · PlayerState 어느 것이든 */
	static UGrimMapComponent* FindForActor(const AActor* Actor);

	/** 가 본 표식(서버 · 소유 클라이언트) */
	const TArray<FName>& GetRevealed() const { return Revealed; }
	bool IsRevealed(FName Marker) const { return Revealed.Contains(Marker); }

	/** 핀(지도 좌표 m — 모두에게) */
	const TArray<FVector2D>& GetPins() const { return Pins; }

	/** 일행 위치(소유자 아닌 기기 — 서버가 보낸 마지막 값) */
	const FGrimMapPartyState& GetPartyState() const { return PartyState; }

	/** 가 본 표식 · 핀이 바뀌었다 */
	FGrimOnMapStateChanged OnMapStateChanged;

	// ───── 서버 ─────

	/** 폰 자리 둘레(Radius m)의 표식을 가 본 곳에 더한다. 새로 생긴 수 */
	int32 ServerReveal(const FGrimMapData& Data, float Radius);

	/** 표식을 바로 더한다(개발 콘솔 · 나중 이동진 활성화) */
	int32 ServerRevealMarkers(const TArray<FName>& Markers);

	/** 개발 콘솔: 가 본 곳 · 핀을 잊는다 */
	void ServerResetMap();

	/** 일행 위치를 지금 폰 자리로 */
	void ServerUpdatePartyState();

	/** 핀 찍기 · 지우기(가까운 핀이 RemoveRadius m 안이면 지운다) */
	void ServerTogglePin(const FVector2D& Map, float RemoveRadius);

	// ───── 클라이언트 ─────

	/** 큰 지도에서 — 서버에 핀 찍기 · 지우기를 부탁한다 */
	void RequestTogglePin(const FVector2D& Map, float RemoveRadius);

	// IGrimSaveParticipant
	virtual EGrimSaveScope GetSaveScope() const override { return EGrimSaveScope::Player; }
	virtual FName GetSaveId() const override { return TEXT("World.Map"); }
	virtual int32 GetSaveVersion() const override { return 1; }
	virtual void WriteSaveData(FArchive& Ar) override;
	virtual void ReadSaveData(FArchive& Ar, int32 Version) override;

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

private:
	UFUNCTION(Server, Reliable)
	void Server_TogglePin(FVector2D Map, float RemoveRadius);

	UFUNCTION()
	void OnRep_MapState();

	void MarkChanged();

	UPROPERTY(ReplicatedUsing = OnRep_MapState)
	TArray<FName> Revealed;

	UPROPERTY(ReplicatedUsing = OnRep_MapState)
	TArray<FVector2D> Pins;

	UPROPERTY(Replicated)
	FGrimMapPartyState PartyState;
};

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "World/GrimMapTypes.h"
#include "GrimMapSubsystem.generated.h"

class APlayerController;
class APlayerState;
class UGrimMapComponent;

/** 지도에 그릴 움직이는 아이콘 하나(월드 자리) */
struct GRIMOIRE_API FGrimMapIcon
{
	EGrimMapIconKind Kind = EGrimMapIconKind::Npc;
	FVector World = FVector::ZeroVector;
	float Yaw = 0.f;
	FText Label;
	/** A < 0 이면 설정 색 */
	FLinearColor Color = FLinearColor(0.f, 0.f, 0.f, -1.f);
	bool bBlink = false;
};

/**
 * 지도 월드 서브시스템(docs/systems/map-minimap.md).
 *  - 서버: PlayerState 마다 UGrimMapComponent 를 붙이고(구역 컴포넌트처럼 런타임에), 가 본 곳(Q168) · 일행 위치를 주기로 본다.
 *  - 모든 기기: 이 맵의 지도 자료, 실내 판정, 화면에 그릴 아이콘 모으기(그 기기에 복제된 액터만 — 클라이언트 표시일 뿐 서버 상태를 바꾸지 않는다).
 */
UCLASS()
class GRIMOIRE_API UGrimMapSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	/** 이 맵의 지도 자료(없으면 빈 자료) */
	const FGrimMapData& GetMapData() const;

	/** PIE 접두를 뗀 맵 이름 */
	FString GetShortMapName() const;

	/** 발 자리의 실내 · 층 */
	FGrimMapInteriorHit FindInteriorAt(const FVector& FeetWorld) const;

	/** 보는 사람(로컬 컨트롤러) 기준 움직이는 아이콘 — 나 빼고 일행 · NPC · 적 · 생물 · 퀘스트 목표 */
	void GatherIcons(const APlayerController* Viewer, TArray<FGrimMapIcon>& Out) const;

	/** 서버: PlayerState 에 지도 컴포넌트가 없으면 붙인다 */
	UGrimMapComponent* EnsureComponent(APlayerState* PlayerState);

	/** 서버: 모든 플레이어의 가 본 곳을 본다 */
	void RevealNow();

	/** 서버: 일행 위치 갱신 */
	void UpdatePartyNow();

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	bool IsServer() const;
	void GatherQuestTargets(const APlayerController* Viewer, TArray<FGrimMapIcon>& Out) const;

	FTimerHandle RevealTimer;
	FTimerHandle PartyTimer;
	FDelegateHandle ActorSpawnedHandle;

	/** 퀘스트 목표 액터(태그 찾기는 비싸니 단계가 바뀔 때 · 몇 초에 한 번) */
	struct FQuestTargetCache
	{
		FName QuestId;
		int32 Step = INDEX_NONE;
		double BuiltAt = -1000.0;
		TArray<TWeakObjectPtr<AActor>> Actors;
		TArray<FText> Labels;
	};
	mutable FQuestTargetCache QuestCache;
};

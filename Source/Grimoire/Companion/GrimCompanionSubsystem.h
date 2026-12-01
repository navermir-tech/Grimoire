#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Engine/StreamableManager.h"
#include "GrimCompanionSubsystem.generated.h"

class APlayerState;
class UGrimCompanionComponent;

/**
 * 젬냥 동행 세계 몫(docs/systems/companion).
 *  - 서버: PlayerState 가 생기면 UGrimCompanionComponent 를 붙인다(세이브가 읽기 전에 — 퀘스트 컴포넌트와 같은 방식). 표 검사를 시작 로그에.
 *  - 그리는 기기: 젬냥 메시 · 동작 24 를 미리 비동기로 싣는다(만날 때 멈칫하지 않게).
 * 젬냥은 세계 생물 상한(생태계 40)과 따로 플레이어당 한 자리다 — 생태계 서브시스템은 젬냥을 모른다(Q262).
 */
UCLASS()
class GRIMOIRE_API UGrimCompanionSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;

	/** 서버: PlayerState 에 동행 컴포넌트가 없으면 붙인다 */
	UGrimCompanionComponent* EnsureComponent(APlayerState* PlayerState);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	FDelegateHandle ActorSpawnedHandle;
	TSharedPtr<FStreamableHandle> PreloadHandle;
	TSharedPtr<FStreamableHandle> BodyPreloadHandle;
};

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GrimBreedingOrderComponent.generated.h"

class AGrimBreedingPen;
class APlayerState;

/**
 * 플레이어가 번식장에 넣고 그만두는 길(PlayerState 에 붙는다 — 번식장이 붙인다). 판정은 서버:
 * 그 번식장 곁(시설 거리)이어야 하고, 넣는 생물은 이 플레이어의 것이어야 한다. 막히면 까닭을 알림으로 돌려준다.
 */
UCLASS()
class GRIMOIRE_API UGrimBreedingOrderComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UGrimBreedingOrderComponent();

	/** 서버: 없으면 붙인다 */
	static void Ensure(APlayerState* PlayerState);

	static UGrimBreedingOrderComponent* FindFor(const APlayerState* PlayerState);

	/** 이 플레이어의 세이브 PlayerId(생물 주인 id 와 같은 값) */
	FString GetPlayerId() const;

	UFUNCTION(Server, Reliable)
	void ServerStart(AGrimBreedingPen* Pen, FName SpeciesId, int32 SeedA, int32 SeedB);

	UFUNCTION(Server, Reliable)
	void ServerCancel(AGrimBreedingPen* Pen);

	/** 결과 알림(소유 클라이언트 — 화면 한 줄 · 로그) */
	UFUNCTION(Client, Reliable)
	void ClientResult(const FText& Message);

	/** 마지막으로 받은 결과(화면이 보여 준다) */
	const FText& GetLastMessage() const { return LastMessage; }

private:
	bool IsNearPen(const AGrimBreedingPen* Pen) const;
	void Reply(const FText& Message);

	FText LastMessage;
};

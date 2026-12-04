#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GrimWorkOrderComponent.generated.h"

class AGrimCreature;
class APlayerState;

/** 플레이어가 일꾼에게 일을 켜고 끄는 길(PlayerState 에 붙는다 — 거점 작업 보드가 붙인다). 판정은 서버. */
UCLASS()
class GRIMOIRE_API UGrimWorkOrderComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UGrimWorkOrderComponent();

	/** 서버: 없으면 붙인다 */
	static void Ensure(APlayerState* PlayerState);

	/** 이 생물의 이 일을 켜고 끈다(클라이언트 · 서버 어디서나) — 거점 반경 안에 있어야 한다 */
	UFUNCTION(Server, Reliable)
	void ServerSetWork(AGrimCreature* Creature, FName WorkId, bool bOn);
};

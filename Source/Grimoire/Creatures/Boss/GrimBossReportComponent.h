#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GrimBossReportComponent.generated.h"

class APlayerController;

/**
 * 두 컴퓨터 견주기(시험 · 콘솔) — 서버가 플레이어 컨트롤러에 붙여 「네가 보는 보스」를 묻고, 클라이언트가 한 줄(UGrimBossSubsystem::DescribeBoss)로 답한다.
 */
UCLASS(ClassGroup = (Grimoire))
class GRIMOIRE_API UGrimBossReportComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UGrimBossReportComponent();

	/** 서버: 있으면 그것, 없으면 붙인다 */
	static UGrimBossReportComponent* Ensure(APlayerController* Player);

	/** 서버: 묻는다(LastReport 를 비우고) */
	void RequestReport();

	UFUNCTION(Client, Reliable)
	void ClientRequestReport();

	UFUNCTION(Server, Reliable)
	void ServerReport(const FString& Report);

	/** 서버: 마지막 답(빈 것 = 아직) */
	FString LastReport;
};

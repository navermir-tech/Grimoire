#include "Creatures/Boss/GrimBossReportComponent.h"
#include "Creatures/Boss/GrimBossSubsystem.h"
#include "Creatures/Boss/GrimBossTypes.h"
#include "GameFramework/PlayerController.h"

UGrimBossReportComponent::UGrimBossReportComponent()
{
	SetIsReplicatedByDefault(true);
}

UGrimBossReportComponent* UGrimBossReportComponent::Ensure(APlayerController* Player)
{
	if (!Player || !Player->HasAuthority())
	{
		return nullptr;
	}
	if (UGrimBossReportComponent* Found = Player->FindComponentByClass<UGrimBossReportComponent>())
	{
		return Found;
	}
	UGrimBossReportComponent* Report = NewObject<UGrimBossReportComponent>(Player, TEXT("GrimBossReport"));
	Report->SetIsReplicated(true);
	Report->RegisterComponent();
	return Report;
}

void UGrimBossReportComponent::RequestReport()
{
	LastReport.Reset();
	const APlayerController* Player = Cast<APlayerController>(GetOwner());
	if (Player && Player->IsLocalController())
	{
		// 호스트 자신은 서버가 보는 것과 같다
		LastReport = UGrimBossSubsystem::DescribeBoss(GetWorld());
		return;
	}
	ClientRequestReport();
}

void UGrimBossReportComponent::ClientRequestReport_Implementation()
{
	ServerReport(UGrimBossSubsystem::DescribeBoss(GetWorld()));
}

void UGrimBossReportComponent::ServerReport_Implementation(const FString& Report)
{
	LastReport = Report.IsEmpty() ? TEXT("(빈 답)") : Report;
	UE_LOG(LogGrimBoss, Display, TEXT("[Server] 보스 견주기 답 %s {%s}"), *GetNameSafe(GetOwner()), *LastReport);
}

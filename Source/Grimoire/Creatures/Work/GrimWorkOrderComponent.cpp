#include "Creatures/Work/GrimWorkOrderComponent.h"
#include "Creatures/Work/GrimWorkBoard.h"
#include "Creatures/Work/GrimWorkSettings.h"
#include "Creatures/GrimCreature.h"
#include "Base/GrimBaseCore.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerState.h"

UGrimWorkOrderComponent::UGrimWorkOrderComponent()
{
	SetIsReplicatedByDefault(true);
}

void UGrimWorkOrderComponent::Ensure(APlayerState* PlayerState)
{
	if (PlayerState && PlayerState->HasAuthority() && !PlayerState->FindComponentByClass<UGrimWorkOrderComponent>())
	{
		UGrimWorkOrderComponent* Order = NewObject<UGrimWorkOrderComponent>(PlayerState, TEXT("GrimWorkOrder"));
		PlayerState->AddInstanceComponent(Order);
		Order->RegisterComponent();
	}
}

void UGrimWorkOrderComponent::ServerSetWork_Implementation(AGrimCreature* Creature, FName WorkId, bool bOn)
{
	UGrimWorkBoard* Board = Creature ? UGrimWorkBoard::FindFor(*Creature) : nullptr;
	const APlayerState* PlayerState = Cast<APlayerState>(GetOwner());
	const APawn* Pawn = PlayerState ? PlayerState->GetPawn() : nullptr;
	// 임시: 주인이 아니어도 그 거점에 있으면 누구나 시킨다(저장고와 같은 규칙).
	if (Board && Pawn && UGrimWorkSettings::FindWork(WorkId) && CastChecked<AGrimBaseCore>(Board->GetOwner())->IsInside(Pawn->GetActorLocation()))
	{
		Board->SetOn(*Creature, WorkId, bOn);
	}
}

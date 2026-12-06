#include "Creatures/Breeding/GrimBreedingOrderComponent.h"
#include "Creatures/Breeding/GrimBreedingPen.h"
#include "Creatures/Breeding/GrimBreedingSettings.h"
#include "Creatures/GrimCreatureStorageComponent.h"
#include "Creatures/GrimTamerComponent.h"
#include "Base/GrimBaseSettings.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerState.h"

#define LOCTEXT_NAMESPACE "GrimBreedingOrder"

UGrimBreedingOrderComponent::UGrimBreedingOrderComponent()
{
	SetIsReplicatedByDefault(true);
}

void UGrimBreedingOrderComponent::Ensure(APlayerState* PlayerState)
{
	if (PlayerState && PlayerState->HasAuthority() && !FindFor(PlayerState))
	{
		UGrimBreedingOrderComponent* Order = NewObject<UGrimBreedingOrderComponent>(PlayerState, TEXT("GrimBreedingOrder"));
		PlayerState->AddInstanceComponent(Order);
		Order->RegisterComponent();
	}
}

UGrimBreedingOrderComponent* UGrimBreedingOrderComponent::FindFor(const APlayerState* PlayerState)
{
	return PlayerState ? PlayerState->FindComponentByClass<UGrimBreedingOrderComponent>() : nullptr;
}

FString UGrimBreedingOrderComponent::GetPlayerId() const
{
	const UGrimCreatureStorageComponent* Storage = UGrimCreatureStorageComponent::FindForActor(GetOwner());
	const UGrimTamerComponent* Tamer = Storage ? Storage->GetTamer() : nullptr;
	return Tamer ? Tamer->GetPlayerId() : Storage ? Storage->GetOwnerPlayerId() : FString();
}

bool UGrimBreedingOrderComponent::IsNearPen(const AGrimBreedingPen* Pen) const
{
	const APlayerState* PlayerState = Cast<APlayerState>(GetOwner());
	const APawn* Pawn = PlayerState ? PlayerState->GetPawn() : nullptr;
	// 화면을 연 채 조금 물러나도 되게 여유를 둔다(저장고와 같은 시설 거리 + 2 m).
	return Pen && Pawn && FVector::Dist(Pawn->GetActorLocation(), Pen->GetActorLocation()) <= UGrimBaseSettings::Get()->StationOpenRadius + 200.f;
}

void UGrimBreedingOrderComponent::Reply(const FText& Message)
{
	UE_LOG(LogGrimCreatures, Display, TEXT("[Server] 번식장 알림(%s): %s"), *GetPlayerId(), *Message.ToString());
	ClientResult(Message);
}

void UGrimBreedingOrderComponent::ServerStart_Implementation(AGrimBreedingPen* Pen, FName SpeciesId, int32 SeedA, int32 SeedB)
{
	if (!IsNearPen(Pen))
	{
		Reply(LOCTEXT("Far", "번식장이 너무 멀다."));
		return;
	}
	if (Pen->GetState() != EGrimBreedingState::Empty)
	{
		Reply(LOCTEXT("Busy", "번식장이 이미 쓰이고 있다."));
		return;
	}
	const EGrimBreedingBlock Block = Pen->StartBreeding(GetPlayerId(), SpeciesId, SeedA, SeedB);
	Reply(Block == EGrimBreedingBlock::Ok
		? FText::Format(LOCTEXT("Started", "번식을 시작했다 — {0} 뒤에 새끼가 난다."), FText::FromString(GrimBreedingMath::FormatRemaining(Pen->GetTotalSeconds())))
		: GrimBreedingMath::BlockText(Block, UGrimBreedingSettings::Get()->Tuning.MinLoyalty));
}

void UGrimBreedingOrderComponent::ServerCancel_Implementation(AGrimBreedingPen* Pen)
{
	if (!IsNearPen(Pen))
	{
		Reply(LOCTEXT("Far", "번식장이 너무 멀다."));
		return;
	}
	Reply(Pen->CancelBreeding(GetPlayerId()) ? LOCTEXT("Cancelled", "번식을 그만두었다.") : LOCTEXT("CannotCancel", "그만둘 수 없다 — 넣은 사람만, 새끼가 나기 전에만."));
}

void UGrimBreedingOrderComponent::ClientResult_Implementation(const FText& Message)
{
	LastMessage = Message;
	UE_LOG(LogGrimCreatures, Display, TEXT("[%s] 번식장: %s"), GetOwnerRole() == ROLE_Authority ? TEXT("Server") : TEXT("Client"), *Message.ToString());
}

#undef LOCTEXT_NAMESPACE

#include "Core/GrimInteractable.h"
#include "GameFramework/Pawn.h"

void UGrimInteractableSubsystem::Register(UObject* Interactable)
{
	if (Interactable && Interactable->GetClass()->ImplementsInterface(UGrimInteractable::StaticClass()))
	{
		Interactables.AddUnique(Interactable);
	}
}

void UGrimInteractableSubsystem::Unregister(UObject* Interactable)
{
	Interactables.Remove(Interactable);
}

bool UGrimInteractableSubsystem::IsPreferred(const FGrimInteractionOffer& Candidate, const FGrimInteractionOffer& Best)
{
	if (Candidate.Priority != Best.Priority)
	{
		return Candidate.Priority > Best.Priority;
	}
	return Candidate.Distance < Best.Distance;
}

UObject* UGrimInteractableSubsystem::FindBest(const APawn* Pawn, FGrimInteractionOffer& OutOffer) const
{
	if (!Pawn)
	{
		return nullptr;
	}
	UObject* Best = nullptr;
	for (const TWeakObjectPtr<UObject>& Weak : Interactables)
	{
		UObject* Object = Weak.Get();
		const IGrimInteractable* Interactable = Cast<IGrimInteractable>(Object);
		if (!Interactable)
		{
			continue;
		}
		FGrimInteractionOffer Offer;
		if (Interactable->GetInteractionOffer(Pawn, Offer) && (!Best || IsPreferred(Offer, OutOffer)))
		{
			OutOffer = Offer;
			Best = Object;
		}
	}
	return Best;
}

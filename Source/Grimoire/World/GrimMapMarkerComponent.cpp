#include "World/GrimMapMarkerComponent.h"

#include "Engine/World.h"

namespace GrimMapMarkerLocal
{
	TArray<TWeakObjectPtr<UGrimMapMarkerComponent>> GRegistered;
}

UGrimMapMarkerComponent::UGrimMapMarkerComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	SetIsReplicatedByDefault(false);
}

void UGrimMapMarkerComponent::BeginPlay()
{
	Super::BeginPlay();
	GrimMapMarkerLocal::GRegistered.AddUnique(this);
}

void UGrimMapMarkerComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GrimMapMarkerLocal::GRegistered.Remove(this);
	Super::EndPlay(EndPlayReason);
}

void UGrimMapMarkerComponent::GetRegistered(const UWorld* World, TArray<UGrimMapMarkerComponent*>& Out)
{
	GrimMapMarkerLocal::GRegistered.RemoveAll([](const TWeakObjectPtr<UGrimMapMarkerComponent>& Marker) { return !Marker.IsValid(); });
	for (const TWeakObjectPtr<UGrimMapMarkerComponent>& Marker : GrimMapMarkerLocal::GRegistered)
	{
		if (Marker->GetWorld() == World)
		{
			Out.Add(Marker.Get());
		}
	}
}

#include "World/Dungeon/GrimDungeonRewardComponent.h"
#include "GameFramework/PlayerState.h"

UGrimDungeonRewardComponent* UGrimDungeonRewardComponent::Ensure(APlayerState* PlayerState)
{
	if (!PlayerState)
	{
		return nullptr;
	}
	UGrimDungeonRewardComponent* Rewards = PlayerState->FindComponentByClass<UGrimDungeonRewardComponent>();
	if (!Rewards)
	{
		Rewards = NewObject<UGrimDungeonRewardComponent>(PlayerState, TEXT("GrimDungeonRewards"));
		PlayerState->AddInstanceComponent(Rewards);
		Rewards->RegisterComponent();
	}
	return Rewards;
}

void UGrimDungeonRewardComponent::WriteSaveData(FArchive& Ar)
{
	int32 Num = OpenedDays.Num();
	Ar << Num;
	for (const TPair<FName, int32>& Pair : OpenedDays)
	{
		FString Id = Pair.Key.ToString();
		int32 Day = Pair.Value;
		Ar << Id << Day;
	}
}

void UGrimDungeonRewardComponent::ReadSaveData(FArchive& Ar, int32 Version)
{
	int32 Num = 0;
	Ar << Num;
	TMap<FName, int32> Loaded;
	for (int32 Index = 0; Index < Num && !Ar.IsError(); ++Index)
	{
		FString Id;
		int32 Day = 0;
		Ar << Id << Day;
		Loaded.Add(FName(*Id), Day);
	}
	if (!Ar.IsError())
	{
		OpenedDays = MoveTemp(Loaded);
	}
}

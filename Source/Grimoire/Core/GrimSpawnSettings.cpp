#include "Core/GrimSpawnSettings.h"

bool FGrimSpawnMath::ParseRoomNumber(FName Tag, const FString& Prefix, int32& OutNumber)
{
	if (Tag.IsNone() || Prefix.IsEmpty())
	{
		return false;
	}
	const FString Text = Tag.ToString();
	if (Text.Len() <= Prefix.Len() || !Text.StartsWith(Prefix, ESearchCase::IgnoreCase))
	{
		return false;
	}
	const FString Rest = Text.RightChop(Prefix.Len());
	for (const TCHAR Char : Rest)
	{
		if (!FChar::IsDigit(Char))
		{
			return false;
		}
	}
	const int32 Number = FCString::Atoi(*Rest);
	if (Number < 1)
	{
		return false;
	}
	OutNumber = Number;
	return true;
}

int32 FGrimSpawnMath::ChooseTowerRoom(const TArray<FGrimTowerRoomStart>& Rooms, const TArray<FVector>& OtherPawnLocations, float OccupiedRadius)
{
	const float RadiusSq = FMath::Square(FMath::Max(0.f, OccupiedRadius));
	int32 Best = INDEX_NONE;
	int32 BestCount = TNumericLimits<int32>::Max();
	for (int32 Index = 0; Index < Rooms.Num(); ++Index)
	{
		int32 Count = 0;
		for (const FVector& Pawn : OtherPawnLocations)
		{
			if (FVector::DistSquared(Pawn, Rooms[Index].Location) <= RadiusSq)
			{
				++Count;
			}
		}
		if (Best == INDEX_NONE || Count < BestCount || (Count == BestCount && Rooms[Index].Number < Rooms[Best].Number))
		{
			Best = Index;
			BestCount = Count;
		}
	}
	return Best;
}

int32 FGrimSpawnMath::ChooseRespawnRoom(const TArray<FGrimTowerRoomStart>& Rooms, const TArray<int32>& AllowedNumbers, FRandomStream& Random)
{
	TArray<int32, TInlineAllocator<16>> Candidates;
	for (int32 Index = 0; Index < Rooms.Num(); ++Index)
	{
		if (AllowedNumbers.Num() == 0 || AllowedNumbers.Contains(Rooms[Index].Number))
		{
			Candidates.Add(Index);
		}
	}
	return Candidates.Num() > 0 ? Candidates[Random.RandHelper(Candidates.Num())] : INDEX_NONE;
}

int32 FGrimSpawnMath::RoomGroup(int32 Number, int32 GroupSize)
{
	return GroupSize > 0 && Number > 0 ? (Number - 1) / GroupSize : INDEX_NONE;
}

int32 FGrimSpawnMath::ChooseRespawnRoomInGroup(const TArray<FGrimTowerRoomStart>& Rooms, const TArray<int32>& AllowedNumbers, int32 FirstRoomNumber, int32 GroupSize, FRandomStream& Random)
{
	const int32 Group = RoomGroup(FirstRoomNumber, GroupSize);
	if (Group != INDEX_NONE)
	{
		TArray<int32, TInlineAllocator<16>> Candidates;
		for (int32 Index = 0; Index < Rooms.Num(); ++Index)
		{
			if ((AllowedNumbers.Num() == 0 || AllowedNumbers.Contains(Rooms[Index].Number)) && RoomGroup(Rooms[Index].Number, GroupSize) == Group)
			{
				Candidates.Add(Index);
			}
		}
		if (Candidates.Num() > 0)
		{
			return Candidates[Random.RandHelper(Candidates.Num())];
		}
	}
	return ChooseRespawnRoom(Rooms, AllowedNumbers, Random);
}

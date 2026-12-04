#include "World/Dungeon/GrimDungeonMath.h"

FVector FGrimDungeonMath::GetOrigin(EGrimDungeonPlace Place, const FVector& Entrance, double FarDistance, double BelowDistance)
{
	return Place == EGrimDungeonPlace::Far ? Entrance + FVector(FarDistance, 0.0, 0.0) : Entrance - FVector(0.0, 0.0, BelowDistance);
}

bool FGrimDungeonMath::IsInDungeonArea(const FVector& Location, const FVector& Entrance, double FarDistance, double BelowDistance)
{
	const FVector Offset = Location - Entrance;
	return Offset.X > FarDistance * 0.5 || Offset.Z < -BelowDistance * 0.5;
}

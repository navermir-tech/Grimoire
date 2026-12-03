#include "Companion/GrimGemewBody.h"
#include "Animation/AnimSequence.h"
#include "Engine/SkeletalMesh.h"

TArray<FSoftObjectPath> UGrimGemewBody::GetAssetPaths() const
{
	TArray<FSoftObjectPath> Paths;
	if (!Mesh.IsNull())
	{
		Paths.Add(Mesh.ToSoftObjectPath());
	}
	for (const TPair<FName, TSoftObjectPtr<UAnimSequence>>& Pair : Anims)
	{
		if (!Pair.Value.IsNull())
		{
			Paths.Add(Pair.Value.ToSoftObjectPath());
		}
	}
	return Paths;
}

const FGrimGemewRootMotion* UGrimGemewBody::FindRootMotion(EGrimGemewStep Step) const
{
	static const FName Names[] = { NAME_None, TEXT("WalkStart"), TEXT("WalkStop"), TEXT("WalkStopR"), TEXT("TurnL"), TEXT("TurnR"), TEXT("TurnL60"), TEXT("TurnR60"), TEXT("TurnL30"), TEXT("TurnR30"), TEXT("SitUp") };
	const FGrimGemewRootMotion* Found = RootMotion.Find(Names[static_cast<uint8>(Step)]);
	return Found && Found->Seconds > 0.f ? Found : nullptr;
}

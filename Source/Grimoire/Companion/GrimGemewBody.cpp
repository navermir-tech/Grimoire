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

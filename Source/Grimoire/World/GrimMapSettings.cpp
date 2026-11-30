#include "World/GrimMapSettings.h"

#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace GrimMapSettingsLocal
{
	// 값은 포인터로 — 맵이 커져도 이미 돌려준 참조가 살아 있게
	TMap<FString, TUniquePtr<FGrimMapData>> GCache;
}

FString UGrimMapSettings::GetDataDir()
{
	return FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Grimoire/Data/Map"));
}

namespace GrimMapSettingsLocal
{
	void LoadInto(const FString& MapName, FGrimMapData& Data)
	{
		Data = FGrimMapData();
		const FString* File = nullptr;
		for (const TPair<FString, FString>& Pair : UGrimMapSettings::Get()->MapFiles)
		{
			if (Pair.Key.Equals(MapName, ESearchCase::IgnoreCase))
			{
				File = &Pair.Value;
				break;
			}
		}
		if (!File)
		{
			return;
		}
		const FString Path = FPaths::Combine(UGrimMapSettings::GetDataDir(), *File);
		FString Text;
		if (!FFileHelper::LoadFileToString(Text, *Path))
		{
			UE_LOG(LogGrimMap, Error, TEXT("지도 자료 %s 를 열지 못함 — 미니맵 바탕이 없다"), *Path);
			return;
		}
		FString Error;
		if (!FGrimMapMath::ParseJson(Text, Data, Error))
		{
			UE_LOG(LogGrimMap, Error, TEXT("지도 자료 %s: %s"), **File, *Error);
			Data = FGrimMapData();
			return;
		}
		UE_LOG(LogGrimMap, Log, TEXT("지도 자료 %s — 표식 %d · 실내 %d"), **File, Data.Markers.Num(), Data.Interiors.Num());
	}
}

const FGrimMapData& UGrimMapSettings::GetMapData(const FString& MapName)
{
	using namespace GrimMapSettingsLocal;
	if (const TUniquePtr<FGrimMapData>* Cached = GCache.Find(MapName))
	{
		return **Cached;
	}
	FGrimMapData& Data = *GCache.Add(MapName, MakeUnique<FGrimMapData>());
	LoadInto(MapName, Data);
	return Data;
}

void UGrimMapSettings::ReloadData()
{
	// 이미 돌려준 참조가 살아 있게 자리는 두고 내용만 다시 읽는다
	for (TPair<FString, TUniquePtr<FGrimMapData>>& Pair : GrimMapSettingsLocal::GCache)
	{
		GrimMapSettingsLocal::LoadInto(Pair.Key, *Pair.Value);
	}
}

const FGrimMapIconStyle* UGrimMapSettings::FindIconStyle(EGrimMapIconKind Kind) const
{
	return IconStyles.FindByPredicate([Kind](const FGrimMapIconStyle& Style) { return Style.Kind == Kind; });
}

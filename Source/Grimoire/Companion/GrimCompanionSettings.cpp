#include "Companion/GrimCompanionSettings.h"
#include "Companion/GrimCompanionMath.h"
#include "Companion/GrimGemewBody.h"
#include "Dressing/GrimDressingTypes.h"
#include "Items/GrimItemStatics.h"
#include "Engine/DataTable.h"
#include "UObject/StrongObjectPtr.h"

namespace GrimCompanionSettingsLocal
{
	struct FCachedTable
	{
		TStrongObjectPtr<UDataTable> Table;
		bool bTried = false;
	};

	FCachedTable GLines;
	FCachedTable GGifts;
	FCachedTable GMood;

	const UDataTable* GetOrLoad(FCachedTable& Cache, const FString& Path, UScriptStruct* RowStruct, const TCHAR* What)
	{
		if (!Cache.bTried)
		{
			Cache.bTried = true;
			TArray<FString> Problems;
			UDataTable* Table = FGrimDressingData::LoadCSV(Path, RowStruct, Problems);
			for (const FString& Problem : Problems)
			{
				UE_LOG(LogGrimCompanion, Warning, TEXT("젬냥 %s 표 %s: %s"), What, *Path, *Problem);
			}
			if (Table)
			{
				UE_LOG(LogGrimCompanion, Log, TEXT("젬냥 %s 표 %d 행: %s"), What, Table->GetRowMap().Num(), *Path);
			}
			Cache.Table.Reset(Table);
		}
		return Cache.Table.Get();
	}
}

FLinearColor UGrimCompanionSettings::GetCrystalGlow(EGrimGemewMood InMood) const
{
	const int32 Index = static_cast<int32>(InMood);
	const float SatScale = Mood.CrystalGlowSaturation.IsValidIndex(Index) ? Mood.CrystalGlowSaturation[Index] : 1.f;
	const float Intensity = Mood.CrystalGlowIntensity.IsValidIndex(Index) ? Mood.CrystalGlowIntensity[Index] : 1.f;
	FLinearColor Hsv = GetCrystalColor(InMood).LinearRGBToHSV(); // R = 색상 · G = 채도 · B = 명도
	Hsv.G = FMath::Clamp(Hsv.G * SatScale, 0.f, 1.f);
	FLinearColor Glow = Hsv.HSVToLinearRGB() * FMath::Max(0.f, Intensity);
	Glow.A = 1.f;
	return Glow;
}

FLinearColor UGrimCompanionSettings::GetCrystalColor(EGrimGemewMood InMood) const
{
	const int32 Index = static_cast<int32>(InMood);
	if (Mood.CrystalColors.IsValidIndex(Index))
	{
		return Mood.CrystalColors[Index];
	}
	static const FLinearColor Defaults[] = {
		FLinearColor(1.0f, 0.72f, 0.78f), // 평온 연분홍
		FLinearColor(1.0f, 0.78f, 0.25f), // 기쁨 금빛
		FLinearColor(0.62f, 1.0f, 0.55f), // 호기심 연초록
		FLinearColor(0.95f, 0.97f, 1.0f), // 놀람 흰빛
		FLinearColor(0.66f, 0.5f, 1.0f),  // 졸림 보랏빛
		FLinearColor(0.2f, 0.9f, 0.85f),  // 경계 청록
		FLinearColor(0.45f, 0.55f, 0.7f), // 서운함 푸른 회색
		FLinearColor(1.0f, 0.45f, 0.7f)   // 애정 분홍
	};
	return Index >= 0 && Index < UE_ARRAY_COUNT(Defaults) ? Defaults[Index] : FLinearColor::White;
}

UGrimGemewBody* UGrimCompanionSettings::LoadBody()
{
	UGrimGemewBody* BodyAsset = Get()->Body.LoadSynchronous();
	UE_CLOG(!BodyAsset, LogGrimCompanion, Warning, TEXT("젬냥 몸 DataAsset 을 못 실음 %s"), *Get()->Body.ToString());
	return BodyAsset;
}

const UDataTable* UGrimCompanionSettings::GetLinesTable()
{
	return GrimCompanionSettingsLocal::GetOrLoad(GrimCompanionSettingsLocal::GLines, Get()->LinesCSV, FGrimGemewLineRow::StaticStruct(), TEXT("대사"));
}

const UDataTable* UGrimCompanionSettings::GetGiftsTable()
{
	return GrimCompanionSettingsLocal::GetOrLoad(GrimCompanionSettingsLocal::GGifts, Get()->GiftsCSV, FGrimGemewGiftRow::StaticStruct(), TEXT("선물"));
}

const UDataTable* UGrimCompanionSettings::GetMoodTable()
{
	return GrimCompanionSettingsLocal::GetOrLoad(GrimCompanionSettingsLocal::GMood, Get()->MoodCSV, FGrimGemewMoodEventRow::StaticStruct(), TEXT("기분 사건"));
}

void UGrimCompanionSettings::ReloadTables()
{
	using namespace GrimCompanionSettingsLocal;
	for (FCachedTable* Cache : { &GLines, &GGifts, &GMood })
	{
		Cache->Table.Reset();
		Cache->bTried = false;
	}
}

void UGrimCompanionSettings::SetTablesForTest(UDataTable* Lines, UDataTable* Gifts, UDataTable* MoodTable)
{
	using namespace GrimCompanionSettingsLocal;
	if (Lines)
	{
		GLines.Table.Reset(Lines);
		GLines.bTried = true;
	}
	if (Gifts)
	{
		GGifts.Table.Reset(Gifts);
		GGifts.bTried = true;
	}
	if (MoodTable)
	{
		GMood.Table.Reset(MoodTable);
		GMood.bTried = true;
	}
}

TArray<FString> UGrimCompanionSettings::ValidateTables()
{
	TArray<FString> Problems;
	const UDataTable* Lines = GetLinesTable();
	const UDataTable* Gifts = GetGiftsTable();
	const UDataTable* MoodTable = GetMoodTable();
	if (!Lines)
	{
		Problems.Add(TEXT("대사 표가 없다"));
	}
	if (!Gifts)
	{
		Problems.Add(TEXT("선물 표가 없다"));
	}
	if (!MoodTable)
	{
		Problems.Add(TEXT("기분 사건 표가 없다"));
	}
	if (Lines)
	{
		TMap<FName, float> BranchCooldown;
		for (const TPair<FName, uint8*>& Pair : Lines->GetRowMap())
		{
			const FGrimGemewLineRow* Row = reinterpret_cast<const FGrimGemewLineRow*>(Pair.Value);
			EGrimGemewMood Mood;
			if (Row->Branch.IsNone())
			{
				Problems.Add(FString::Printf(TEXT("대사 %s: 갈래가 비었다"), *Pair.Key.ToString()));
			}
			if (Row->Text.IsEmpty())
			{
				Problems.Add(FString::Printf(TEXT("대사 %s: 글이 비었다"), *Pair.Key.ToString()));
			}
			if (!Row->Mood.IsNone() && !GrimCompanionMath::ParseMood(Row->Mood, Mood))
			{
				Problems.Add(FString::Printf(TEXT("대사 %s: 모르는 기분 %s"), *Pair.Key.ToString(), *Row->Mood.ToString()));
			}
			if (const float* Cooldown = BranchCooldown.Find(Row->Branch); Cooldown && !FMath::IsNearlyEqual(*Cooldown, Row->CooldownSeconds))
			{
				Problems.Add(FString::Printf(TEXT("대사 %s: 갈래 %s 의 쉬는 시간이 줄마다 다르다(%.0f ≠ %.0f)"), *Pair.Key.ToString(), *Row->Branch.ToString(), *Cooldown, Row->CooldownSeconds));
			}
			BranchCooldown.Add(Row->Branch, Row->CooldownSeconds);
		}
	}
	if (Gifts)
	{
		for (const TPair<FName, uint8*>& Pair : Gifts->GetRowMap())
		{
			const FGrimGemewGiftRow* Row = reinterpret_cast<const FGrimGemewGiftRow*>(Pair.Value);
			if (!UGrimItemStatics::IsKnownItem(Row->Item))
			{
				Problems.Add(FString::Printf(TEXT("선물 %s: 아이템 표에 없는 %s"), *Pair.Key.ToString(), *Row->Item.ToString()));
			}
			if (Row->CountMax < Row->CountMin)
			{
				Problems.Add(FString::Printf(TEXT("선물 %s: 개수 최대 < 최소"), *Pair.Key.ToString()));
			}
		}
	}
	if (MoodTable)
	{
		for (const TPair<FName, uint8*>& Pair : MoodTable->GetRowMap())
		{
			const FGrimGemewMoodEventRow* Row = reinterpret_cast<const FGrimGemewMoodEventRow*>(Pair.Value);
			EGrimGemewMood Mood;
			if (!Row->Emotion.IsNone() && !GrimCompanionMath::ParseMood(Row->Emotion, Mood))
			{
				Problems.Add(FString::Printf(TEXT("기분 사건 %s: 모르는 감정 %s"), *Pair.Key.ToString(), *Row->Emotion.ToString()));
			}
		}
	}
	return Problems;
}

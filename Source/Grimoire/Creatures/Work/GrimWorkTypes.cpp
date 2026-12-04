#include "Creatures/Work/GrimWorkTypes.h"
#include "Creatures/Work/GrimWorkSettings.h"
#include "Items/GrimItemSettings.h"

DEFINE_LOG_CATEGORY(LogGrimWork);

namespace GrimWorkTags
{
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_Work_Watering, "Creature.Work.Watering", "일 적성: 물 주기 — 거점의 마른 밭에 물을 준다");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Creature_Work_Ranching, "Creature.Work.Ranching", "일 적성: 목축 — 거점에서 하루 한 번 무언가를 낸다(알)");
}

const TArray<FGrimWorkDefinition>& UGrimWorkSettings::GetWorks()
{
	static TArray<FGrimWorkDefinition> Works;
	static bool bLoaded = false;
	if (!bLoaded)
	{
		bLoaded = true;
		FString Text;
		if (!UGrimItemSettings::LoadContentFile(Get()->WorkCSV, Text))
		{
			UE_LOG(LogGrimWork, Error, TEXT("일 표를 열 수 없다: %s"), *Get()->WorkCSV);
			return Works;
		}
		UDataTable* Table = NewObject<UDataTable>();
		Table->RowStruct = FGrimWorkRow::StaticStruct();
		for (const FString& Problem : Table->CreateTableFromCSVString(Text))
		{
			UE_LOG(LogGrimWork, Error, TEXT("일 표: %s"), *Problem);
		}
		Table->ForeachRow<FGrimWorkRow>(TEXT("CreatureWork"), [](const FName& Key, const FGrimWorkRow& Row) { Works.Add({ Key, Row }); });
		Table->MarkAsGarbage();
	}
	return Works;
}

const FGrimWorkDefinition* UGrimWorkSettings::FindWork(FName WorkId)
{
	return GetWorks().FindByPredicate([WorkId](const FGrimWorkDefinition& Work) { return Work.Id == WorkId; });
}

int32 GrimWorkMath::PickOffer(const FVector& From, const FGameplayTagContainer& Aptitudes, FName SpeciesId, int32 Seed, TConstArrayView<FGrimWorkOff> Off, TConstArrayView<FGrimWorkOffer> Offers)
{
	int32 Best = INDEX_NONE;
	double BestDistSq = TNumericLimits<double>::Max();
	for (int32 Index = 0; Index < Offers.Num(); ++Index)
	{
		const FGrimWorkOffer& Offer = Offers[Index];
		const double DistSq = FVector::DistSquared2D(From, Offer.Location);
		if (Offer.bTaken || DistSq >= BestDistSq || !Aptitudes.HasTag(Offer.WorkTag) || Off.Contains(FGrimWorkOff{ SpeciesId, Seed, Offer.WorkId }))
		{
			continue;
		}
		Best = Index;
		BestDistSq = DistSq;
	}
	return Best;
}

float GrimWorkMath::GetWorkSeconds(const FGrimWorkRow& Row, float SpeedScale, bool bMutant)
{
	const float Speed = SpeedScale * (bMutant ? Row.MutantSpeed : 1.f);
	return Speed > 0.f ? Row.Seconds / Speed : -1.f;
}

bool GrimWorkMath::SerializeOff(FArchive& Ar, TArray<FGrimWorkOff>& Off)
{
	int32 Count = Off.Num();
	Ar << Count;
	if (Ar.IsError() || Count < 0 || Count > 10000)
	{
		return false;
	}
	if (Ar.IsLoading())
	{
		Off.SetNum(Count);
	}
	for (FGrimWorkOff& Entry : Off)
	{
		FString Species = Entry.SpeciesId.ToString();
		FString Work = Entry.WorkId.ToString();
		Ar << Species << Entry.Seed << Work;
		Entry.SpeciesId = FName(*Species);
		Entry.WorkId = FName(*Work);
	}
	return !Ar.IsError();
}

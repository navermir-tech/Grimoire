#include "Creatures/Boss/GrimBossSettings.h"
#include "Engine/DataTable.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UObject/Package.h"

const TMap<FName, FGrimBossRow>& UGrimBossSettings::GetBosses() const
{
	if (!bLoaded)
	{
		ReloadTable();
	}
	return Rows;
}

const FGrimBossRow* UGrimBossSettings::FindBoss(FName BossId) const
{
	return GetBosses().Find(BossId);
}

void UGrimBossSettings::ReloadTable() const
{
	bLoaded = true;
	Rows.Reset();
	FString Text;
	const FString Path = FPaths::ProjectContentDir() / BossesCSV;
	if (!FFileHelper::LoadFileToString(Text, *Path))
	{
		UE_LOG(LogGrimBoss, Warning, TEXT("보스 표를 열 수 없다: %s"), *Path);
		return;
	}
	UDataTable* Table = NewObject<UDataTable>(GetTransientPackage());
	Table->RowStruct = FGrimBossRow::StaticStruct();
	for (const FString& Problem : Table->CreateTableFromCSVString(Text))
	{
		UE_LOG(LogGrimBoss, Warning, TEXT("보스 표 %s: %s"), *Path, *Problem);
	}
	Table->ForeachRow<FGrimBossRow>(TEXT("GrimBoss"), [this](const FName& Name, const FGrimBossRow& Row) { Rows.Add(Name, Row); });
	Table->MarkAsGarbage();
	UE_LOG(LogGrimBoss, Log, TEXT("보스 표 %d 줄"), Rows.Num());
}

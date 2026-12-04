#include "MagicFX/GrimGrimoireLooks.h"
#include "MagicFX/GrimMagicFXSettings.h"
#include "Engine/StaticMesh.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace GrimGrimoireLooks
{
	TMap<FName, FGrimGrimoireLookRow> Parse(const FString& CSV, TArray<FString>& OutProblems)
	{
		TMap<FName, FGrimGrimoireLookRow> Out;
		UDataTable* Table = NewObject<UDataTable>(GetTransientPackage());
		Table->RowStruct = FGrimGrimoireLookRow::StaticStruct();
		OutProblems.Append(Table->CreateTableFromCSVString(CSV));
		for (const TPair<FName, uint8*>& Row : Table->GetRowMap())
		{
			Out.Add(Row.Key, *reinterpret_cast<const FGrimGrimoireLookRow*>(Row.Value));
		}
		return Out;
	}

	const TMap<FName, FGrimGrimoireLookRow>& GetAll()
	{
		static const TMap<FName, FGrimGrimoireLookRow> Looks = []()
		{
			const FString& File = UGrimMagicFXSettings::Get()->GrimoiresCSV;
			FString Text;
			TArray<FString> Problems;
			if (!FFileHelper::LoadFileToString(Text, *FPaths::Combine(FPaths::ProjectContentDir(), File)))
			{
				Problems.Add(FString::Printf(TEXT("표를 열 수 없다: %s"), *File));
			}
			TMap<FName, FGrimGrimoireLookRow> Read = Text.IsEmpty() ? TMap<FName, FGrimGrimoireLookRow>() : Parse(Text, Problems);
			for (const FString& Problem : Problems)
			{
				UE_LOG(LogTemp, Error, TEXT("그리모리 표: %s"), *Problem);
			}
			return Read;
		}();
		return Looks;
	}

	const FGrimGrimoireLookRow* Find(FName Origin)
	{
		return GetAll().Find(Origin);
	}
}

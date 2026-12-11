#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 폐허의 돌 상자(M6 갈래 Q): 표(RuinChests.csv) — 오픈 베타 폐허 일곱 · 상자 행이 Chests.csv 에 · 파크툼 이그니스 · 테라가 처음 여는 책(Q400).
#include "World/Ruins/GrimRuinChest.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTypes.h"
#include "Items/GrimItemSettings.h"

namespace GrimRuinChestTestsLocal
{
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	bool HasItem(const TArray<FGrimChestItem>& Items, const TCHAR* ItemId)
	{
		return Items.ContainsByPredicate([ItemId](const FGrimChestItem& Item) { return Item.ItemId == FName(ItemId) && Item.Max >= 1; });
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimRuinChestsDataTest, "Grimoire.Ruins.Chests", GrimRuinChestTestsLocal::WorldFlags)
bool FGrimRuinChestsDataTest::RunTest(const FString& Parameters)
{
	using namespace GrimRuinChestTestsLocal;
	FString CSV;
	if (!TestTrue(TEXT("RuinChests.csv 열림"), UGrimItemSettings::LoadContentFile(UGrimRuinChestSettings::Get()->RuinChestsCSV, CSV)))
	{
		return false;
	}
	TArray<TPair<FName, FGrimRuinChestRow>> Rows;
	TArray<FString> Problems;
	UGrimRuinChestSubsystem::LoadRows(CSV, Rows, Problems);
	for (const FString& Problem : Problems)
	{
		AddError(Problem);
	}
	TSet<FName> ChestIds;
	TSet<FString> Pois;
	int32 OpenBeta = 0;
	for (const TPair<FName, FGrimRuinChestRow>& Pair : Rows)
	{
		const FGrimRuinChestRow& Row = Pair.Value;
		OpenBeta += Row.Map == TEXT("L_OpenBeta") ? 1 : 0;
		TestFalse(FString::Printf(TEXT("%s: 상자 행이 겹치지 않음(같은 행이면 같이 열림)"), *Pair.Key.ToString()), ChestIds.Contains(Row.ChestId));
		ChestIds.Add(Row.ChestId);
		Pois.Add(Row.Poi);
		const FGrimChestRow* Chest = UGrimDungeonSubsystem::FindChest(Row.ChestId);
		if (TestNotNull(FString::Printf(TEXT("%s: Chests.csv 에 %s"), *Pair.Key.ToString(), *Row.ChestId.ToString()), Chest))
		{
			TestTrue(FString::Printf(TEXT("%s: 늘 무엇이 나옴"), *Pair.Key.ToString()), Chest->Items.Num() > 0);
			TestEqual(FString::Printf(TEXT("%s: 사람마다 하루 한 번"), *Pair.Key.ToString()), Chest->ResetDays, 1);
		}
		// 탑(0, 0) 300 m 안에는 두지 않는다 — 탑 흥미지점과 겹치지 않게
		TestTrue(FString::Printf(TEXT("%s: 탑에서 300 m 밖"), *Pair.Key.ToString()), Row.Location.Size2D() > 30000.f);
	}
	TestEqual(TEXT("오픈 베타 폐허 일곱"), OpenBeta, 7);
	TestEqual(TEXT("흥미지점 일곱이 다 다름"), Pois.Num(), 7);
	const FGrimChestRow* Beacon = UGrimDungeonSubsystem::FindChest(TEXT("Ruin_Beacon"));
	const FGrimChestRow* Tree = UGrimDungeonSubsystem::FindChest(TEXT("Ruin_TreeChest"));
	TestTrue(TEXT("비탈의 돌집 터: 처음 열면 파크툼 이그니스(Q400)"), Beacon && HasItem(Beacon->FirstItems, TEXT("Skillbook_Pactum_Ignis")));
	TestTrue(TEXT("고목 곁 돌 상자: 처음 열면 파크툼 테라(Q400)"), Tree && HasItem(Tree->FirstItems, TEXT("Skillbook_Pactum_Terra")));
	return true;
}

#endif

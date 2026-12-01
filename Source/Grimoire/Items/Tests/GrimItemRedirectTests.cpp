#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 스킬북 아이템 ID 맞춤(2026-12-01, 채집물 목록 정리 — docs/spec/items-sources.md): 아이템 표의 스킬북을 스킬북 목록(Skillbooks.csv) 이름으로,
// 옛 세이브의 아이템은 ini ItemIdRedirects 로 읽을 때 새 ID 로.
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemTypes.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemRedirectTest, "Grimoire.Items.IdRedirect", EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)
bool FGrimItemRedirectTest::RunTest(const FString& Parameters)
{
	const FGrimItemDatabase& Database = UGrimItemSettings::GetDatabase();
	const TPair<const TCHAR*, const TCHAR*> Renamed[] = {
		{ TEXT("Skillbook_CreatureStorage"), TEXT("Skillbook_Custodia") },
		{ TEXT("Skillbook_Repair"), TEXT("Skillbook_Restituo") },
	};
	for (const TPair<const TCHAR*, const TCHAR*>& Pair : Renamed)
	{
		const FName OldId(Pair.Key);
		const FName NewId(Pair.Value);
		TestNotNull(FString::Printf(TEXT("표: %s 있음"), Pair.Value), Database.Find(NewId));
		TestNull(FString::Printf(TEXT("표: 옛 %s 없음"), Pair.Key), Database.Find(OldId));
		TestEqual(FString::Printf(TEXT("ini: %s → %s"), Pair.Key, Pair.Value), UGrimItemSettings::ResolveItemId(OldId), NewId);

		// 옛 세이브(옛 ID 로 쓴 칸)를 읽으면 새 ID — 개수 · 내구도는 그대로
		FGrimItemInstance Old(OldId, 2);
		Old.Durability = 37.f;
		TArray<uint8> Bytes;
		{
			FMemoryWriter Writer(Bytes);
			Old.Serialize(Writer);
		}
		FGrimItemInstance Loaded;
		{
			FMemoryReader Reader(Bytes);
			Loaded.Serialize(Reader);
		}
		TestEqual(FString::Printf(TEXT("세이브 읽기: %s → %s"), Pair.Key, Pair.Value), Loaded.ItemId, NewId);
		TestEqual(TEXT("세이브 읽기: 개수 그대로"), Loaded.Count, 2);
		TestEqual(TEXT("세이브 읽기: 내구도 그대로"), Loaded.Durability, 37.f, 1e-4f);
	}
	TestEqual(TEXT("바꾸지 않은 ID 는 그대로"), UGrimItemSettings::ResolveItemId(TEXT("Wand_Basic")), FName(TEXT("Wand_Basic")));
	TestEqual(TEXT("None 은 그대로"), UGrimItemSettings::ResolveItemId(NAME_None), FName(NAME_None));
	return true;
}

#endif

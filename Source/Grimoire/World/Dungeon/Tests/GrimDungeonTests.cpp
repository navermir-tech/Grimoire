#include "Misc/AutomationTest.h"
#include "World/Dungeon/GrimDungeonMath.h"
#include "World/Dungeon/GrimDungeonRewardComponent.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "Items/GrimItemStatics.h"
#include "Misc/PackageName.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonPlaceTest, "Grimoire.Dungeon.Place",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FGrimDungeonPlaceTest::RunTest(const FString& Parameters)
{
	// 던전 안의 것만 세이브에서 빠진다 — 바깥 땅(바다 밑 · 하늘)은 절대 던전이 아니다
	const double Below = GetDefault<UGrimDungeonSettings>()->BelowDistance;
	const FVector Entrance(-50000.0, 30000.0, 8000.0);
	TestTrue(TEXT("던전 안"), FGrimDungeonMath::IsInDungeonDepth(FGrimDungeonMath::GetOrigin(Entrance, Below), Entrance, Below));
	for (const double Z : { -30000.0, 0.0, 100000.0 })
	{
		TestFalse(TEXT("바깥 땅"), FGrimDungeonMath::IsInDungeonDepth(FVector(400000.0, -400000.0, Z), Entrance, Below));
	}
	TestFalse(TEXT("비자마자 내리지 않는다"), FGrimDungeonMath::ShouldClose(0, 29.f, 30.f));
	TestTrue(TEXT("30 초 비면 내린다"), FGrimDungeonMath::ShouldClose(0, 30.f, 30.f));
	TestFalse(TEXT("그 사이 들어오면 안 내린다"), FGrimDungeonMath::ShouldClose(1, 40.f, 30.f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonRewardTest, "Grimoire.Dungeon.Rewards",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FGrimDungeonRewardTest::RunTest(const FString& Parameters)
{
	UGrimDungeonRewardComponent* Rewards = NewObject<UGrimDungeonRewardComponent>();
	TestTrue(TEXT("처음은 열린다"), FGrimDungeonMath::CanOpenChest(Rewards->OpenedDays.Find(TEXT("Ruin")), 5, 1));
	Rewards->OpenedDays.Add(TEXT("Ruin"), 5);

	TArray<uint8> Bytes;
	FMemoryWriter Writer(Bytes);
	Rewards->WriteSaveData(Writer);
	UGrimDungeonRewardComponent* Loaded = NewObject<UGrimDungeonRewardComponent>();
	FMemoryReader Reader(Bytes);
	Loaded->ReadSaveData(Reader, 1);

	// 줄이 남아 있으면 첫 승리의 책은 다시 안 나온다(AGrimChest::Interact)
	const int32* LastDay = Loaded->OpenedDays.Find(TEXT("Ruin"));
	TestTrue(TEXT("연 날이 저장된다"), LastDay && *LastDay == 5);
	TestFalse(TEXT("같은 날은 안 열린다"), FGrimDungeonMath::CanOpenChest(LastDay, 5, 1));
	TestTrue(TEXT("하루 뒤 열린다"), FGrimDungeonMath::CanOpenChest(LastDay, 6, 1));
	TestFalse(TEXT("0 일 = 한 번뿐"), FGrimDungeonMath::CanOpenChest(LastDay, 100, 0));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDungeonTablesTest, "Grimoire.Dungeon.Tables",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FGrimDungeonTablesTest::RunTest(const FString& Parameters)
{
	for (const TPair<FName, FGrimDungeonRow>& Pair : UGrimDungeonSubsystem::LoadDungeons())
	{
		TestTrue(Pair.Key.ToString() + TEXT(": 레벨이 있다"), FPackageName::DoesPackageExist(Pair.Value.Level));
		TestTrue(Pair.Key.ToString() + TEXT(": 나오는 자리가 문 앞이다"), FVector::Dist2D(Pair.Value.Entrance, Pair.Value.Exit) < GetDefault<UGrimDungeonSettings>()->InteractDistance);
	}
	const FGrimChestRow* Chest = UGrimDungeonSubsystem::FindChest(TEXT("OldRuin_Entry"));
	if (TestNotNull(TEXT("상자 표"), Chest))
	{
		TestTrue(TEXT("내용이 있다"), Chest->Items.Num() > 0 && UGrimItemStatics::IsKnownItem(Chest->Items[0].ItemId));
	}
	return true;
}

#endif

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 오픈 베타 책 12권(튜토리얼 다섯 권 밖)이 어디서 나오는지 — 표를 그대로 읽어 센다(docs/spec/skillbooks#openbeta-books).
// 길: 서고지기 상점 · 승급 시험 보상 · 생물 전리품 · 사냥꾼 전리품 · 상자(Chests.csv). 책 아이템이 없으면 어느 길로도 못 준다.
#include "Factions/GrimShopSettings.h"
#include "Factions/Hunters/GrimHunterSettings.h"
#include "Factions/Hunters/GrimHunterTypes.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemTypes.h"
#include "Quest/GrimQuestSettings.h"
#include "Quest/GrimQuestTypes.h"
#include "World/Dungeon/GrimDungeonSettings.h"

namespace GrimSkillbookSourceTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	/** 오픈 베타 12권. bPendingRuinChest = 폐허 상자(Q 갈래)가 아직 없어 길이 없을 수 있는 책 */
	struct FOpenBetaBook
	{
		const TCHAR* Book;
		bool bPendingRuinChest;
	};

	const FOpenBetaBook OpenBetaBooks[] = {
		{ TEXT("Skillbook_Custodia"), false },
		{ TEXT("Skillbook_Restituo"), false },
		{ TEXT("Skillbook_Pactum_Ventus"), false },
		{ TEXT("Skillbook_Lapis"), false },
		{ TEXT("Skillbook_Pactum_Aqua"), false },
		{ TEXT("Skillbook_Cure"), false },
		{ TEXT("Skillbook_Fireball"), false },
		{ TEXT("Skillbook_Fulmen"), false },
		{ TEXT("Skillbook_Pactum_Ignis"), false }, // 폐허 상자 Ruin_Beacon(M6 갈래 Q)
		{ TEXT("Skillbook_Pactum_Terra"), false }, // 폐허 상자 Ruin_TreeChest(M6 갈래 Q)
		{ TEXT("Skillbook_Pactum_Umbra"), false },
		{ TEXT("Skillbook_Macula"), false },
	};
}

using namespace GrimSkillbookSourceTestsLocal;

// 서고지기가 파는 책 = 쿠스토디아 · 레스티투오 · 파크툼 벤투스 · 라피스(네 권 — M6 갈래 C 가 라피스를 넣었다)
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimFactionsLibraryBooksTest, "Grimoire.Factions.LibraryBooks", GrimSkillbookSourceTestsLocal::WorldFlags)
bool FGrimFactionsLibraryBooksTest::RunTest(const FString& Parameters)
{
	GrimTowerShop::ResetCatalog();
	const FGrimItemDatabase& Items = UGrimItemSettings::GetDatabase();
	TArray<FName> Books;
	for (const FGrimShopPrice& Entry : GrimTowerShop::GetCatalog())
	{
		const FGrimItemDefinition* Item = Items.Find(Entry.ItemId);
		if (Item && Item->Row.Kind == EGrimItemKind::Skillbook)
		{
			Books.Add(Entry.ItemId);
		}
	}
	FString Listed;
	for (const FName& Book : Books)
	{
		Listed += Book.ToString() + TEXT(" ");
	}
	TestEqual(*FString::Printf(TEXT("서고는 네 권 (%s)"), *Listed), Books.Num(), 4);
	for (const TCHAR* Expected : { TEXT("Skillbook_Custodia"), TEXT("Skillbook_Restituo"), TEXT("Skillbook_Pactum_Ventus"), TEXT("Skillbook_Lapis") })
	{
		TestTrue(*FString::Printf(TEXT("서고에 %s"), Expected), Books.Contains(FName(Expected)));
	}
	TestEqual(TEXT("라피스 60 솔(1서클 — Q45)"), GrimTowerShop::FindPrice(TEXT("Skillbook_Lapis")), 60);
	TestEqual(TEXT("풀멘은 안 판다(3서클 시험 보상)"), GrimTowerShop::FindPrice(TEXT("Skillbook_Fulmen")), static_cast<int32>(INDEX_NONE));
	TestEqual(TEXT("마쿨라는 안 판다(사냥꾼)"), GrimTowerShop::FindPrice(TEXT("Skillbook_Macula")), static_cast<int32>(INDEX_NONE));
	return true;
}

// 12권 모두 얻을 길이 있다(길 없는 책 0). 폐허 상자 두 권(파크툼 이그니스 · 테라)은 Q 갈래가 상자를 놓을 때까지 경고로만 센다.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMagicSkillbookSourcesTest, "Grimoire.Magic.SkillbookSources", GrimSkillbookSourceTestsLocal::WorldFlags)
bool FGrimMagicSkillbookSourcesTest::RunTest(const FString& Parameters)
{
	GrimTowerShop::ResetCatalog();
	const FGrimItemDatabase& Items = UGrimItemSettings::GetDatabase();
	const FGrimQuestDatabase& Quests = UGrimQuestSettings::GetQuestDatabase();
	const FGrimHunterCatalog& Hunters = UGrimHunterSettings::GetCatalog();

	FString ChestText;
	TestTrue(TEXT("상자 표를 읽음"), UGrimItemSettings::LoadContentFile(GetDefault<UGrimDungeonSettings>()->ChestsCSV, ChestText));

	// 생물 전리품은 종 에셋에 있다(make_creature_species.py) — 에디터에서만 읽는다
	TArray<const UGrimCreatureSpecies*> Species;
	if (GIsEditor)
	{
		for (const TSoftObjectPtr<UGrimCreatureSpecies>& Ref : UGrimCreatureSettings::Get()->Species)
		{
			if (const UGrimCreatureSpecies* Loaded = Ref.LoadSynchronous())
			{
				Species.Add(Loaded);
			}
		}
		TestTrue(TEXT("생물 종 에셋을 읽음"), Species.Num() > 0);
	}

	int32 WithSource = 0;
	int32 Missing = 0;
	int32 Pending = 0;
	for (const FOpenBetaBook& Entry : OpenBetaBooks)
	{
		const FName Book(Entry.Book);
		const FGrimItemDefinition* Item = Items.Find(Book);
		if (!Item)
		{
			// 책 아이템이 없으면 어느 길로도 떨어지지 않는다
			if (Entry.bPendingRuinChest)
			{
				AddWarning(FString::Printf(TEXT("%s: 책 아이템 없음(폐허 상자 — Q 갈래 대기)"), Entry.Book));
				++Pending;
			}
			else
			{
				AddError(FString::Printf(TEXT("%s: 책 아이템이 없다"), Entry.Book));
				++Missing;
			}
			continue;
		}

		TArray<FString> Sources;
		if (GrimTowerShop::FindPrice(Book) != INDEX_NONE)
		{
			Sources.Add(TEXT("서고"));
		}
		for (const FGrimQuestDef& Quest : Quests.Quests)
		{
			if (!Item->Row.TeachesSpell.IsNone() && Quest.RewardSpell == Item->Row.TeachesSpell)
			{
				Sources.Add(FString::Printf(TEXT("퀘스트 %s"), *Quest.Id.ToString()));
			}
		}
		for (const TPair<FName, FGrimHunterLootRow>& Loot : Hunters.Loot)
		{
			if (Loot.Value.SkillbookChance > 0.f && Loot.Value.Skillbooks.Contains(Book))
			{
				Sources.Add(FString::Printf(TEXT("사냥꾼 %s"), *Loot.Key.ToString()));
			}
		}
		if (ChestText.Contains(FString::Printf(TEXT("\"%s\""), Entry.Book)))
		{
			Sources.Add(TEXT("상자"));
		}
		for (const UGrimCreatureSpecies* One : Species)
		{
			if (One->Loot.ContainsByPredicate([Book](const FGrimCreatureLootEntry& Loot) { return Loot.ItemId == Book && Loot.Chance > 0.f; }))
			{
				Sources.Add(FString::Printf(TEXT("생물 %s"), *One->GetName()));
			}
		}

		if (Sources.Num() > 0)
		{
			++WithSource;
			AddInfo(FString::Printf(TEXT("%s ← %s"), Entry.Book, *FString::Join(Sources, TEXT(" · "))));
		}
		else if (Entry.bPendingRuinChest)
		{
			AddWarning(FString::Printf(TEXT("%s: 길 없음(폐허 상자 — Q 갈래 대기)"), Entry.Book));
			++Pending;
		}
		else
		{
			AddError(FString::Printf(TEXT("%s: 얻을 길이 없다"), Entry.Book));
			++Missing;
		}
	}

	TestEqual(TEXT("오픈 베타 책 12권"), static_cast<int32>(UE_ARRAY_COUNT(OpenBetaBooks)), 12);
	TestEqual(TEXT("길 없는 책 0(폐허 상자 대기 제외)"), Missing, 0);
	AddInfo(FString::Printf(TEXT("길 있음 %d · 폐허 상자 대기 %d · 길 없음 %d"), WithSource, Pending, Missing));
	return true;
}

#endif

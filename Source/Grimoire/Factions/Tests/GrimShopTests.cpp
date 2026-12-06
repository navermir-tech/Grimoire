#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 마법탑 상점(Q317 · Q318 · Q335 확정 2026-12-01): 서고지기 목록(스킬북 목록 TowerShop + ini) · 사기 · 팔기(SellSol, 하루 판 수로 값이 내려감) · 장부 세이브.
#include "Factions/GrimFactionTypes.h"
#include "Factions/GrimShopComponent.h"
#include "Factions/GrimShopSettings.h"
#include "Factions/GrimTowerNPC.h"
#include "Core/GrimPlayerState.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemTypes.h"
#include "Quest/GrimQuestTypes.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

namespace GrimShopTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	struct FShopTestWorld
	{
		UWorld* World = nullptr;

		FShopTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimShopTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FShopTestWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}

		AGrimPlayerState* SpawnPlayer() const
		{
			static int32 NextPlayerNumber = 7300;
			AGrimPlayerState* PlayerState = World->SpawnActorDeferred<AGrimPlayerState>(AGrimPlayerState::StaticClass(), FTransform::Identity);
			if (PlayerState)
			{
				PlayerState->SetPlayerId(++NextPlayerNumber);
				PlayerState->FinishSpawning(FTransform::Identity);
			}
			return PlayerState;
		}
	};

	/** 시험 동안만 아이템 표의 팔 값을 바꾼다(채집 세션이 SellSol 을 채우기 전에도 돌게) */
	struct FScopedSellSol
	{
		FGrimItemDefinition* Def = nullptr;
		int32 Old = 0;

		FScopedSellSol(FName ItemId, int32 Value)
		{
			Def = const_cast<FGrimItemDefinition*>(UGrimItemSettings::GetDatabase().Find(ItemId));
			if (Def)
			{
				Old = Def->Row.SellSol;
				Def->Row.SellSol = Value;
			}
		}

		~FScopedSellSol()
		{
			if (Def)
			{
				Def->Row.SellSol = Old;
			}
		}
	};
}

// 순수: 하루 판 수에 따른 값 · 장부 날짜 · 스킬북 목록 읽기
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimShopMathTest, "Grimoire.Shop.Math", GrimShopTestsLocal::PureFlags)
bool FGrimShopMathTest::RunTest(const FString& Parameters)
{
	// 제값 10개, 그 뒤 하나마다 −10 %, 가장 낮게 25 %
	TestEqual(TEXT("첫 개 제값"), FGrimShopMath::GetSellPrice(10, 0, 10, 0.1f, 0.25f), 10);
	TestEqual(TEXT("10번째까지 제값"), FGrimShopMath::GetSellPrice(10, 9, 10, 0.1f, 0.25f), 10);
	TestEqual(TEXT("11번째 90 %"), FGrimShopMath::GetSellPrice(10, 10, 10, 0.1f, 0.25f), 9);
	TestEqual(TEXT("12번째 80 %"), FGrimShopMath::GetSellPrice(10, 11, 10, 0.1f, 0.25f), 8);
	TestEqual(TEXT("많이 팔면 바닥 25 %"), FGrimShopMath::GetSellPrice(10, 100, 10, 0.1f, 0.25f), 3);
	TestEqual(TEXT("싼 물건도 적어도 1 솔"), FGrimShopMath::GetSellPrice(1, 100, 10, 0.1f, 0.25f), 1);
	TestEqual(TEXT("SellSol 0 = 안 산다"), FGrimShopMath::GetSellPrice(0, 0, 10, 0.1f, 0.25f), 0);

	FGrimSalesLedger Ledger;
	Ledger.Roll(3);
	Ledger.SoldToday.Add(TEXT("Herb"), 4);
	TestEqual(TEXT("같은 날 판 수"), Ledger.GetSold(TEXT("Herb"), 3), 4);
	TestEqual(TEXT("다른 날로 물으면 0"), Ledger.GetSold(TEXT("Herb"), 4), 0);
	Ledger.Roll(4);
	TestEqual(TEXT("날짜가 바뀌면 처음으로"), Ledger.SoldToday.Num(), 0);

	// 스킬북 목록: 출처에 TowerShop 이 든 책만, 값 PriceSol
	TArray<FGrimShopPrice> Catalog;
	TArray<FString> Problems;
	const FString CSV = TEXT("Name,SpellId,Sources,PriceSol\nBook_A,A,\"TowerShop|Branch_E\",60\nBook_B,B,Branch_F,150\nBook_C,C,TowerShop,0\n");
	TestTrue(TEXT("목록 읽기"), FGrimShopMath::ParseSkillbookCatalog(CSV, TEXT("TowerShop"), Catalog, Problems));
	TestTrue(TEXT("탑 서고 책 하나"), Catalog.Num() == 1 && Catalog[0].ItemId == FName(TEXT("Book_A")) && Catalog[0].Price == 60);
	TestTrue(TEXT("값 없는 탑 서고 책은 문제로"), Problems.ContainsByPredicate([](const FString& P) { return P.Contains(TEXT("Book_C")); }));
	TestFalse(TEXT("머리 줄이 틀리면 false"), FGrimShopMath::ParseSkillbookCatalog(TEXT("Id,Price\nX,1\n"), TEXT("TowerShop"), Catalog, Problems));
	return true;
}

// 데이터: 서고지기 목록 = 스킬북 목록의 탑 서고 책 + 기본 완드, 마렌은 가르침 · 수리 · 지우기만, 서고지기 대사가 다 있다
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimShopDataTest, "Grimoire.Shop.Data", GrimShopTestsLocal::WorldFlags)
bool FGrimShopDataTest::RunTest(const FString& Parameters)
{
	GrimTowerShop::ResetCatalog();
	const TArray<FGrimShopPrice>& Catalog = GrimTowerShop::GetCatalog();
	auto PriceOf = [](const TCHAR* Id) { return GrimTowerShop::FindPrice(FName(Id)); };
	TestEqual(TEXT("쿠스토디아 120(스킬북 목록 — Q42)"), PriceOf(TEXT("Skillbook_Custodia")), 120);
	TestEqual(TEXT("이그니스는 안 판다(2서클 시험 보상 — Q400)"), PriceOf(TEXT("Skillbook_Fireball")), static_cast<int32>(INDEX_NONE));
	TestEqual(TEXT("파크툼 벤투스 60"), PriceOf(TEXT("Skillbook_Pactum_Ventus")), 60);
	TestEqual(TEXT("라피스 60(서고 넷째 책 — M6 갈래 C)"), PriceOf(TEXT("Skillbook_Lapis")), 60);
	TestEqual(TEXT("파크툼 아쿠아는 안 판다(켈피 전리품 — Q400)"), PriceOf(TEXT("Skillbook_Pactum_Aqua")), static_cast<int32>(INDEX_NONE));
	TestEqual(TEXT("레스티투오 400"), PriceOf(TEXT("Skillbook_Restituo")), 400);
	TestEqual(TEXT("기본 완드 10(ini — Q71)"), PriceOf(TEXT("Wand_Basic")), 10);
	TestEqual(TEXT("탑 서고에 없는 책(파크툼 테라 — 분탑)은 안 판다"), PriceOf(TEXT("Skillbook_Pactum_Terra")), static_cast<int32>(INDEX_NONE));
	TestTrue(TEXT("목록은 싼 것부터"), Catalog.Num() >= 5 && Catalog[0].Price <= Catalog.Last().Price);
	for (const FGrimShopPrice& Entry : Catalog)
	{
		TestNotNull(*FString::Printf(TEXT("목록 %s 은 아이템 표에"), *Entry.ItemId.ToString()), UGrimItemSettings::GetDatabase().Find(Entry.ItemId));
	}

	const FGrimDialogueDatabase& Dialogues = FGrimDialogueDatabase::Get();
	const FGrimNpcDef* Master = Dialogues.FindNpc(TEXT("Master"));
	const FGrimNpcDef* Librarian = Dialogues.FindNpc(TEXT("Librarian"));
	if (!TestNotNull(TEXT("마렌"), Master) || !TestNotNull(TEXT("서고지기"), Librarian))
	{
		return false;
	}
	FName Id;
	TestFalse(TEXT("마렌은 장사하지 않는다(Q317)"), Master->Services.ContainsByPredicate([&Id](FName S) { return GrimTowerServices::ParseBuy(S, Id) || S == GrimTowerServices::Shop; }));
	TestTrue(TEXT("마렌: 시험 · 수리 · 지우기"), Master->Services.Contains(GrimTowerServices::Trial) && Master->Services.Contains(GrimTowerServices::Repair) && Master->Services.Contains(GrimTowerServices::Erase));
	TestTrue(TEXT("서고지기: 상점 창"), Librarian->Services.Contains(GrimTowerServices::Shop));
	const FGrimQuestLog EmptyLog;
	for (const FName Context : GrimDialogueContexts::RequiredForServices(Librarian->Services))
	{
		TestNotNull(*FString::Printf(TEXT("서고지기 대사 %s"), *Context.ToString()), Dialogues.Select(TEXT("Librarian"), Context, EmptyLog));
	}
	TestFalse(TEXT("서고지기는 시험 대사가 필요 없다"), GrimDialogueContexts::RequiredForServices(Librarian->Services).Contains(GrimDialogueContexts::TrialStarted));
	TestTrue(TEXT("Sell:<아이템> 읽기"), GrimTowerServices::ParseSell(TEXT("Sell:Herb"), Id) && Id == FName(TEXT("Herb")));
	TestTrue(TEXT("Shop 은 아는 서비스"), GrimTowerServices::IsKnown(GrimTowerServices::Shop));
	return true;
}

// 서버: 사기 · 팔기 · 하루 판 수 · 안 사는 물건 · 장부 세이브 · NPC 가 받는 요청
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimShopTradeTest, "Grimoire.Shop.Trade", GrimShopTestsLocal::WorldFlags)
bool FGrimShopTradeTest::RunTest(const FString& Parameters)
{
	using namespace GrimShopTestsLocal;
	FShopTestWorld TestWorld;
	AGrimPlayerState* Player = TestWorld.SpawnPlayer();
	UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(Player);
	UGrimShopComponent* Ledger = UGrimShopComponent::FindForActor(Player);
	if (!TestNotNull(TEXT("가방"), Bag) || !TestNotNull(TEXT("장부"), Ledger))
	{
		return false;
	}
	const FName Coin = UGrimShopSettings::Get()->CurrencyItem;
	const FName Book(TEXT("Skillbook_Pactum_Ventus"));
	const FName Herb(TEXT("Herb"));

	// 사기 — 목록 값(60), 솔이 모자라면 못 산다
	TestEqual(TEXT("솔 없음"), GrimTowerShop::TryBuy(Bag, Book), GrimDialogueContexts::BuyNoMoney);
	Bag->AddItem(FGrimItemInstance(Coin, 70), false);
	TestEqual(TEXT("산다"), GrimTowerShop::TryBuy(Bag, Book), GrimDialogueContexts::Buy);
	TestEqual(TEXT("솔 70 − 60"), Bag->CountOf(Coin), 10);

	// 팔기 — 값이 없는 물건은 안 산다
	Bag->AddItem(FGrimItemInstance(Herb, 14), false);
	{
		FScopedSellSol NoSell(Herb, 0);
		TestEqual(TEXT("SellSol 0 → 안 산다"), Ledger->SellOne(Herb), GrimDialogueContexts::SellRefused);
	}
	TestEqual(TEXT("화폐는 안 산다"), Ledger->SellOne(Coin), GrimDialogueContexts::SellRefused);
	TestEqual(TEXT("책 · 장비(표 SellSol 0)는 안 산다"), Ledger->SellOne(Book), GrimDialogueContexts::SellRefused);

	FScopedSellSol HerbPrice(Herb, 4);
	int32 Got = 0;
	{
		FScopedSellSol ApplePrice(TEXT("Apple"), 2);
		TestEqual(TEXT("값은 있지만 가방에 없는 물건"), Ledger->SellOne(TEXT("Apple")), GrimDialogueContexts::SellNone);
	}
	int32 Total = 0;
	for (int32 Index = 0; Index < 12; ++Index)
	{
		TestEqual(*FString::Printf(TEXT("약초 %d번째 팖"), Index + 1), Ledger->SellOne(Herb, &Got), GrimDialogueContexts::Sell);
		Total += Got;
	}
	// 제값 4 × 10 + 11번째 4×0.9 = 3.6 → 4, 12번째 4×0.8 = 3.2 → 3
	TestEqual(TEXT("12개: 10 × 4 + 4 + 3"), Total, 47);
	TestEqual(TEXT("솔 10 + 47"), Bag->CountOf(Coin), 57);
	TestEqual(TEXT("약초 14 − 12"), Bag->CountOf(Herb), 2);
	TestEqual(TEXT("장부: 오늘 약초 12"), Ledger->GetLedger().GetSold(Herb, Ledger->GetCurrentDay()), 12);
	TestEqual(TEXT("다음 하나 값 = 4 × 0.7 → 3"), Ledger->GetSellPriceNow(Herb), 3);
	Bag->RemoveItem(Herb, 2);
	TestEqual(TEXT("다 팔고 나면 가방에 없음"), Ledger->SellOne(Herb), GrimDialogueContexts::SellNone);

	// 장부 세이브 왕복
	TArray<uint8> Bytes;
	{
		FMemoryWriter Writer(Bytes);
		Ledger->WriteSaveData(Writer);
	}
	AGrimPlayerState* Other = TestWorld.SpawnPlayer();
	UGrimShopComponent* OtherLedger = UGrimShopComponent::FindForActor(Other);
	if (TestNotNull(TEXT("다른 장부"), OtherLedger))
	{
		TestEqual(TEXT("다른 사람은 따로 센다"), OtherLedger->GetLedger().GetSold(Herb, Ledger->GetCurrentDay()), 0);
		FMemoryReader Reader(Bytes);
		OtherLedger->ReadSaveData(Reader, OtherLedger->GetSaveVersion());
		TestEqual(TEXT("세이브 뒤: 오늘 약초 12"), OtherLedger->GetLedger().GetSold(Herb, Ledger->GetCurrentDay()), 12);
	}

	// NPC 가 받는 요청: 서고지기는 목록의 Buy · 아무 Sell, 마렌은 둘 다 아니다
	FActorSpawnParameters Params;
	Params.bDeferConstruction = true;
	AGrimTowerNPC* Librarian = TestWorld.World->SpawnActor<AGrimTowerNPC>(AGrimTowerNPC::StaticClass(), FTransform::Identity, Params);
	AGrimTowerNPC* Master = TestWorld.World->SpawnActor<AGrimTowerNPC>(AGrimTowerNPC::StaticClass(), FTransform::Identity, Params);
	if (TestNotNull(TEXT("서고지기"), Librarian) && TestNotNull(TEXT("마렌"), Master))
	{
		Librarian->SetNpcId(TEXT("Librarian"));
		Librarian->FinishSpawning(FTransform::Identity);
		Master->FinishSpawning(FTransform::Identity);
		TestTrue(TEXT("서고지기: 상점 창"), Librarian->OffersService(GrimTowerServices::Shop));
		TestTrue(TEXT("서고지기: 목록의 책 사기"), Librarian->OffersService(TEXT("Buy:Skillbook_Custodia")));
		TestFalse(TEXT("서고지기: 목록에 없는 것 사기"), Librarian->OffersService(TEXT("Buy:Herb")));
		TestTrue(TEXT("서고지기: 팔기"), Librarian->OffersService(TEXT("Sell:Herb")));
		TestFalse(TEXT("마렌: 사기 없음"), Master->OffersService(TEXT("Buy:Wand_Basic")));
		TestFalse(TEXT("마렌: 팔기 없음"), Master->OffersService(TEXT("Sell:Herb")));
		TestTrue(TEXT("마렌: 시험"), Master->OffersService(GrimTowerServices::Trial));
	}
	return true;
}

#endif

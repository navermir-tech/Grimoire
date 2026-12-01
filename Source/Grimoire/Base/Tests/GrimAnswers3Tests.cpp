#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 사용자 답(2026-12-01) Q335 솔이 들어오는 길 · Q336 첫 얻는 곳 · Q337 제작 범주(완드는 만들지 않는다 — 음식 · 옷 · 장신구 · 간식 · 꾸밈 · 거점 기능 도구).
#include "Base/GrimBaseCrafted.h"
#include "Base/GrimBaseSettings.h"
#include "Base/GrimBaseTypes.h"
#include "Base/GrimStructureComponent.h"
#include "Factions/GrimShopSettings.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemTypes.h"
#include "Quest/GrimQuestSettings.h"
#include "Quest/GrimQuestTypes.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"

namespace GrimAnswers3TestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	/** 레시피 재료 · 건축 비용 어디엔가 들어가는가 */
	bool IsUsedSomewhere(const FGrimItemDatabase& Items, const FGrimBaseDatabase& Base, FName ItemId)
	{
		for (const FGrimRecipeDefinition& Recipe : Items.Recipes)
		{
			if (Recipe.Inputs.ContainsByPredicate([ItemId](const FGrimRecipeInput& Input) { return Input.Id == ItemId; }))
			{
				return true;
			}
		}
		for (const TPair<FName, FGrimBuildPieceDefinition>& Pair : Base.Pieces)
		{
			if (Pair.Value.Row.Cost.Contains(ItemId.ToString() + TEXT(":")))
			{
				return true;
			}
		}
		return false;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimAnswers3DataTest, "Grimoire.Answers3.Data", GrimAnswers3TestsLocal::PureFlags)
bool FGrimAnswers3DataTest::RunTest(const FString& Parameters)
{
	using namespace GrimAnswers3TestsLocal;
	const FGrimItemDatabase& Items = UGrimItemSettings::GetDatabase();
	const FGrimBaseDatabase& Base = UGrimBaseSettings::GetDatabase();
	const UGrimShopSettings* Shop = UGrimShopSettings::Get();

	// ── Q335 ③ 팔기 값: 생물 재료 · 채집물만, 책 · 장비 · 화폐는 0, 상점 물건은 살 값의 1/4 이하 ──
	for (const TCHAR* Id : { TEXT("JackalopeFur"), TEXT("JackalopeAntler"), TEXT("KelpieMane"), TEXT("KelpieWaterEssence"), TEXT("BlackDogHide"), TEXT("BlackDogFang"),
		TEXT("MandrakeRoot"), TEXT("MandrakeLeaf"), TEXT("SirenScale"), TEXT("Herb"), TEXT("Salt"), TEXT("Honey"), TEXT("Apple"), TEXT("Wood"), TEXT("Stone") })
	{
		const FGrimItemDefinition* Def = Items.Find(Id);
		TestTrue(FString::Printf(TEXT("팔 수 있다: %s"), Id), Def && Def->Row.SellSol > 0);
	}
	TestEqual(TEXT("솔은 팔지 않는다"), Items.Find(Shop->CurrencyItem) ? Items.Find(Shop->CurrencyItem)->Row.SellSol : -1, 0);
	for (const TPair<FName, FGrimItemDefinition>& Pair : Items.Items)
	{
		const FGrimItemRow& Row = Pair.Value.Row;
		if (Row.Kind == EGrimItemKind::Skillbook || Row.Kind == EGrimItemKind::Equipment)
		{
			TestEqual(FString::Printf(TEXT("책 · 장비는 0: %s"), *Pair.Key.ToString()), Row.SellSol, 0);
		}
		const int32 Price = Shop->FindPrice(Pair.Key);
		if (Price != INDEX_NONE)
		{
			TestTrue(FString::Printf(TEXT("팔기 ≤ 살 값의 1/4: %s"), *Pair.Key.ToString()), Row.SellSol * 4 <= Price);
		}
	}

	// ── Q335 ② 퀘스트 솔 · Q337 완드는 보상 · 상점으로 ──
	const FGrimQuestDatabase& Quests = UGrimQuestSettings::GetQuestDatabase();
	const FGrimQuestDef* Tutorial = Quests.Find(TEXT("Tutorial"));
	const FGrimQuestDef* Trial2 = Quests.Find(TEXT("Trial_Circle2"));
	TestTrue(TEXT("튜토리얼 끝 보상에 솔"), Tutorial && Tutorial->RewardSol > 0);
	TestTrue(TEXT("2서클 시험 보상 = 참나무 완드"), Trial2 && Trial2->RewardItems.ContainsByPredicate([](const TPair<FName, int32>& R) { return R.Key == FName(TEXT("Wand_Oak")); }));
	for (const FGrimQuestDef& Quest : Quests.Quests)
	{
		for (const TPair<FName, int32>& Reward : Quest.RewardItems)
		{
			TestNotNull(FString::Printf(TEXT("퀘스트 %s 보상 %s 이 아이템 표에"), *Quest.Id.ToString(), *Reward.Key.ToString()), Items.Find(Reward.Key));
		}
	}
	TestTrue(TEXT("참나무 완드는 마법탑 상점에서도"), Shop->FindPrice(TEXT("Wand_Oak")) > 0);

	// ── Q337 완드 제작 없음 · 범주 ──
	for (const FGrimRecipeDefinition& Recipe : Items.Recipes)
	{
		const FGrimItemDefinition* Out = Items.Find(Recipe.Row.Output);
		TestFalse(FString::Printf(TEXT("완드는 만들지 않는다: %s"), *Recipe.Id.ToString()), Out && Out->IsInGroup(TEXT("Wand")));
		TestTrue(FString::Printf(TEXT("범주(음식 · 간식 · 물약 · 옷 · 장신구 · 씨앗): %s"), *Recipe.Id.ToString()),
			Out && Out->Row.Kind != EGrimItemKind::Skillbook && Out->Row.Kind != EGrimItemKind::Tool);
	}
	// 쓰임이 없던 재료(Q337) — 이제 레시피나 건축 어디엔가 쓰인다
	for (const TCHAR* Id : { TEXT("JackalopeAntler"), TEXT("KelpieMane"), TEXT("KelpieWaterEssence"), TEXT("MandrakeRoot"), TEXT("MandrakeLeaf"), TEXT("SirenScale"),
		TEXT("WindCotton"), TEXT("Honey"), TEXT("Apple") })
	{
		TestTrue(FString::Printf(TEXT("쓰임이 있다: %s"), Id), IsUsedSomewhere(Items, Base, FName(Id)));
	}
	// 옷 · 장신구는 장비 표에(망토 · 목걸이 칸)
	const FGrimEquipmentDefinition* Cloak = Base.FindEquipment(TEXT("KelpieCloak"));
	const FGrimEquipmentDefinition* Necklace = Base.FindEquipment(TEXT("AntlerNecklace"));
	TestTrue(TEXT("켈피 갈기 망토 = 망토 칸 · 더위 저항"), Cloak && Cloak->Row.Slot == EGrimEquipSlot::Cloak && Cloak->Row.HeatResist > 0);
	TestTrue(TEXT("뿔 목걸이 = 목걸이 칸"), Necklace && Necklace->Row.Slot == EGrimEquipSlot::Necklace);

	// 거점 기능 도구 · 꾸밈 — 시설 클래스가 맞다
	auto ExpectPiece = [this, &Base](const TCHAR* Id, UClass* Expected)
	{
		const FGrimBuildPieceDefinition* Piece = Base.FindPiece(Id);
		UClass* Class = Piece ? LoadClass<AActor>(nullptr, *Piece->Row.SpawnClass) : nullptr;
		TestTrue(FString::Printf(TEXT("건축 %s → %s"), Id, *Expected->GetName()), Class && Class->IsChildOf(Expected));
		TestTrue(FString::Printf(TEXT("건축 %s 는 시설(자유 배치)"), Id), Piece && Piece->Row.Category == EGrimBuildCategory::Station);
	};
	ExpectPiece(TEXT("CookingPot"), AGrimBaseCookingPot::StaticClass());
	ExpectPiece(TEXT("Cauldron"), AGrimBaseCauldron::StaticClass());
	for (const TCHAR* Id : { TEXT("AntlerCandle"), TEXT("KelpieRug"), TEXT("ScaleChime") })
	{
		ExpectPiece(Id, AGrimBaseDecor::StaticClass());
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimAnswers3StationsTest, "Grimoire.Answers3.Stations", GrimAnswers3TestsLocal::WorldFlags)
bool FGrimAnswers3StationsTest::RunTest(const FString& Parameters)
{
	// 지은 냄비 · 솥 · 꾸밈: 구조(내구도 · 철거)가 붙고, 냄비 · 솥은 튜토리얼 것과 같은 조리 시설이다
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimAnswers3TestWorld"));
	FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
	Context.SetCurrentWorld(World);
	World->InitializeActorsForPlay(FURL());
	World->BeginPlay();
	World->GetWorldSettings()->NotifyBeginPlay();

	auto Spawn = [World](UClass* Class, FName PieceId, const FVector& Location) -> AActor*
	{
		const FTransform Transform(Location);
		AActor* Actor = World->SpawnActorDeferred<AActor>(Class, Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		if (UGrimStructureComponent* Structure = Actor ? UGrimStructureComponent::FindOn(Actor) : nullptr)
		{
			Structure->InitializePiece(PieceId);
		}
		if (Actor)
		{
			Actor->FinishSpawning(Transform);
		}
		return Actor;
	};
	AGrimCookingPot* Pot = Cast<AGrimCookingPot>(Spawn(AGrimBaseCookingPot::StaticClass(), TEXT("CookingPot"), FVector(0.f, 0.f, 0.f)));
	AGrimCookingPot* Cauldron = Cast<AGrimCookingPot>(Spawn(AGrimBaseCauldron::StaticClass(), TEXT("Cauldron"), FVector(500.f, 0.f, 0.f)));
	AGrimBaseDecor* Rug = Cast<AGrimBaseDecor>(Spawn(AGrimBaseDecor::StaticClass(), TEXT("KelpieRug"), FVector(1000.f, 0.f, 0.f)));
	if (TestNotNull(TEXT("지은 냄비"), Pot) && TestNotNull(TEXT("지은 솥"), Cauldron) && TestNotNull(TEXT("꾸밈"), Rug))
	{
		TestEqual(TEXT("냄비 = 냄비 레시피(CookingPot)"), Pot->GetStationId(), FName(TEXT("CookingPot")));
		TestEqual(TEXT("솥 = 물약 레시피(Cauldron)"), Cauldron->GetStationId(), FName(TEXT("Cauldron")));
		const UGrimStructureComponent* PotStructure = UGrimStructureComponent::FindOn(Pot);
		TestTrue(TEXT("냄비에 구조(내구도) — 조각 ID CookingPot"), PotStructure && PotStructure->GetPieceId() == FName(TEXT("CookingPot")));
		TestTrue(TEXT("솥에도 구조"), UGrimStructureComponent::FindOn(Cauldron) != nullptr);
		TestFalse(TEXT("꾸밈은 F 로 열지 않는다"), Rug->CanInteract(nullptr));
		const FBox Bounds = Rug->GetComponentsBoundingBox();
		TestTrue(FString::Printf(TEXT("꾸밈 모양 = 표의 상자(깔개 180 × 120 — %s)"), *Bounds.GetSize().ToCompactString()), FMath::IsNearlyEqual(Bounds.GetSize().X, 180.f, 2.f) && Bounds.GetSize().Z < 10.f);
	}

	World->EndPlay(EEndPlayReason::Quit);
	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(false);
	return true;
}

#endif

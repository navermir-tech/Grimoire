#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Core/GrimPlayerState.h"
#include "Environment/GrimTimeOfDaySubsystem.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemTypes.h"
#include "Survival/GrimSurvivalComponent.h"
#include "Survival/GrimSurvivalModel.h"
#include "Survival/GrimSurvivalSettings.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

namespace GrimFatigueDrinkTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	struct FDrinkTestWorld
	{
		UWorld* World = nullptr;

		FDrinkTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimFatigueDrinkTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FDrinkTestWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}
	};

	/** 시간 서브시스템의 누적 일수를 세이브 경로로 바꾼다(서버). */
	void SetTotalDays(UGrimTimeOfDaySubsystem* TimeOfDay, double TotalDays)
	{
		TArray<uint8> Bytes;
		FMemoryWriter Writer(Bytes);
		Writer << TotalDays;
		FMemoryReader Reader(Bytes);
		TimeOfDay->ReadSaveData(Reader, 1);
	}
}

// 하루 기록(순수): 날짜마다 따로 센다, 날짜가 바뀌면 처음으로, 제한 0 = 없음, 세이브 왕복.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDailyUseLogTest, "Grimoire.Survival.Drink.DailyLog", GrimFatigueDrinkTestsLocal::PureFlags)
bool FGrimDailyUseLogTest::RunTest(const FString& Parameters)
{
	const FName Tea(TEXT("WakeTea"));
	const FName Tonic(TEXT("WakeTonic"));
	FGrimDailyUseLog Log;
	TestTrue(TEXT("처음엔 마실 수 있다"), Log.CanUse(Tea, 2, 0));
	TestEqual(TEXT("1잔째"), Log.Record(Tea, 0), 1);
	TestTrue(TEXT("2잔 제한 — 한 잔 더"), Log.CanUse(Tea, 2, 0));
	TestEqual(TEXT("2잔째"), Log.Record(Tea, 0), 2);
	TestFalse(TEXT("3잔째는 막힌다"), Log.CanUse(Tea, 2, 0));
	TestTrue(TEXT("다른 음료는 따로 센다"), Log.CanUse(Tonic, 1, 0));
	TestTrue(TEXT("제한 0 = 없음"), Log.CanUse(Tea, 0, 0));
	TestEqual(TEXT("다음 날엔 0잔"), Log.GetCount(Tea, 1), 0);
	TestTrue(TEXT("다음 날 다시 마실 수 있다"), Log.CanUse(Tea, 2, 1));
	TestEqual(TEXT("다음 날 기록하면 1부터"), Log.Record(Tea, 1), 1);
	TestEqual(TEXT("날짜가 바뀌면 다른 음료 기록도 비운다"), Log.GetCount(Tonic, 1), 0);

	// 세이브 왕복
	FGrimDailyUseLog Saved = Log;
	TArray<uint8> Bytes;
	FMemoryWriter Writer(Bytes);
	Writer << Saved;
	FGrimDailyUseLog Loaded;
	FMemoryReader Reader(Bytes);
	Reader << Loaded;
	TestEqual(TEXT("세이브: 날짜"), Loaded.DayIndex, 1);
	TestEqual(TEXT("세이브: 잔 수"), Loaded.GetCount(Tea, 1), 1);

	// ini: Q164 답 — 깨움차 −25 · 하루 2잔, 각성 강장제 −50 · 하루 1잔, 두 음료가 아이템 표에 있다
	const UGrimSurvivalSettings* Settings = GetDefault<UGrimSurvivalSettings>();
	const FGrimFatigueDrink* TeaDrink = Settings->FindFatigueDrink(Tea);
	const FGrimFatigueDrink* TonicDrink = Settings->FindFatigueDrink(Tonic);
	if (TestNotNull(TEXT("ini: 깨움차"), TeaDrink) && TestNotNull(TEXT("ini: 각성 강장제"), TonicDrink))
	{
		TestEqual(TEXT("깨움차 −25"), TeaDrink->FatigueRestore, 25.f);
		TestEqual(TEXT("깨움차 하루 2잔"), TeaDrink->DailyLimit, 2);
		TestEqual(TEXT("강장제 −50"), TonicDrink->FatigueRestore, 50.f);
		TestEqual(TEXT("강장제 하루 1잔"), TonicDrink->DailyLimit, 1);
	}
	TestNull(TEXT("보통 음식은 음료가 아니다"), Settings->FindFatigueDrink(TEXT("Stew")));
	for (const FGrimFatigueDrink& Drink : Settings->FatigueDrinks)
	{
		const FGrimItemDefinition* Def = UGrimItemSettings::GetDatabase().Find(Drink.ItemId);
		if (TestNotNull(*FString::Printf(TEXT("음료 %s 가 아이템 표에 있다"), *Drink.ItemId.ToString()), Def))
		{
			TestTrue(*FString::Printf(TEXT("음료 %s 는 먹기(음식) 경로"), *Drink.ItemId.ToString()), Def->IsFood());
		}
	}
	// 만드는 길: 깨움콩(밭) → 볶은 깨움콩(불) → 깨움차(냄비) → 각성 강장제(냄비 + 마나초 · 꿀)
	const FGrimItemDatabase& Items = UGrimItemSettings::GetDatabase();
	const FGrimItemDefinition* Bean = Items.Find(TEXT("WakeBean"));
	if (TestNotNull(TEXT("깨움콩"), Bean))
	{
		TestEqual(TEXT("깨움콩은 불에 볶으면 볶은 깨움콩"), Bean->Row.CookResult, FName(TEXT("RoastedWakeBean")));
	}
	auto FindRecipe = [&Items](FName Output)
	{
		return Items.Recipes.FindByPredicate([Output](const FGrimRecipeDefinition& Recipe) { return Recipe.Row.Output == Output; });
	};
	const FGrimRecipeDefinition* TeaRecipe = FindRecipe(Tea);
	const FGrimRecipeDefinition* TonicRecipe = FindRecipe(Tonic);
	if (TestNotNull(TEXT("깨움차 레시피"), TeaRecipe) && TestNotNull(TEXT("강장제 레시피"), TonicRecipe))
	{
		TestEqual(TEXT("깨움차는 냄비"), TeaRecipe->Row.Station, FName(TEXT("CookingPot")));
		TestEqual(TEXT("깨움차 = 볶은 깨움콩 2"), TeaRecipe->Row.Inputs, FString(TEXT("RoastedWakeBean:2")));
		TestEqual(TEXT("강장제는 냄비"), TonicRecipe->Row.Station, FName(TEXT("CookingPot")));
		TestEqual(TEXT("강장제 = 깨움차 1 + 마나초 2 + 꿀 1"), TonicRecipe->Row.Inputs, FString(TEXT("WakeTea:1|Managrass:2|Honey:1")));
	}
	return true;
}

// 가방에서 마시기(서버 경로): 피곤함이 풀리고, 하루 제한에 걸리면 못 마시고(아이템 그대로) 안내, 날짜가 바뀌면 처음으로, 세이브 v3 에 남는다.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimFatigueDrinkUseTest, "Grimoire.Survival.Drink.Use", GrimFatigueDrinkTestsLocal::WorldFlags)
bool FGrimFatigueDrinkUseTest::RunTest(const FString& Parameters)
{
	using namespace GrimFatigueDrinkTestsLocal;
	FDrinkTestWorld TestWorld;
	UWorld* World = TestWorld.World;
	UGrimTimeOfDaySubsystem* TimeOfDay = World->GetSubsystem<UGrimTimeOfDaySubsystem>();
	if (!TestNotNull(TEXT("시간 서브시스템"), TimeOfDay))
	{
		return false;
	}
	SetTotalDays(TimeOfDay, 3.5); // 4일째 정오
	TestEqual(TEXT("날짜 3(4일째)"), TimeOfDay->GetDayIndex(), 3);

	AGrimPlayerState* Player = World->SpawnActor<AGrimPlayerState>();
	if (!TestNotNull(TEXT("플레이어"), Player))
	{
		return false;
	}
	UAbilitySystemComponent* ASC = Player->GetAbilitySystemComponent();
	ASC->InitAbilityActorInfo(Player, Player);
	if (!ASC->GetSet<UGrimVitalAttributeSet>())
	{
		ASC->AddSpawnedAttribute(Player->GetVitalSet());
	}
	UGrimSurvivalComponent* Survival = Player->GetSurvival();
	UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(Player);
	if (!TestNotNull(TEXT("생존"), Survival) || !TestNotNull(TEXT("가방"), Bag))
	{
		return false;
	}
	const FGameplayAttribute FatigueAttr = UGrimVitalAttributeSet::GetFatigueAttribute();
	auto Fatigue = [ASC, &FatigueAttr]() { return ASC->GetNumericAttributeBase(FatigueAttr); };
	auto SetFatigue = [ASC, &FatigueAttr](float Value) { ASC->SetNumericAttributeBase(FatigueAttr, Value); };

	const FName Tea(TEXT("WakeTea"));
	const FName Tonic(TEXT("WakeTonic"));
	Bag->AddItem(FGrimItemInstance(Tea, 5), false);
	Bag->AddItem(FGrimItemInstance(Tonic, 3), false);
	auto SlotOf = [Bag](FName ItemId) { return Bag->GetSlots().IndexOfByPredicate([ItemId](const FGrimItemInstance& Slot) { return Slot.ItemId == ItemId; }); };
	TArray<TPair<EGrimItemNotice, int32>> Notices;
	const FDelegateHandle NoticeHandle = Bag->OnNotice.AddLambda([&Notices](UGrimInventoryComponent*, EGrimItemNotice Notice, FName, int32 Count) { Notices.Add({ Notice, Count }); });

	// 깨움차 −25: 탈진(90) 중에도 마실 수 있다
	SetFatigue(90.f);
	TestEqual(TEXT("1잔: 먹기 결과"), Bag->UseItem(SlotOf(Tea)), EGrimItemUseResult::Eaten);
	TestEqual(TEXT("1잔: 90 → 65"), Fatigue(), 65.f, 1e-3f);
	TestTrue(TEXT("1잔: 「마셨다 1잔째」 알림"), Notices.Num() > 0 && Notices.Last().Key == EGrimItemNotice::Drank && Notices.Last().Value == 1);
	TestEqual(TEXT("1잔: 아이템 하나 줄었다"), Bag->CountOf(Tea), 4);
	TestEqual(TEXT("2잔: 먹기 결과"), Bag->UseItem(SlotOf(Tea)), EGrimItemUseResult::Eaten);
	TestEqual(TEXT("2잔: 65 → 40"), Fatigue(), 40.f, 1e-3f);
	TestEqual(TEXT("오늘 깨움차 2잔"), Survival->GetFatigueDrinkCountToday(Tea), 2);

	// 3잔째: 하루 제한 — 못 마시고 아이템 · 피곤함 그대로, 안내(Count = 제한)
	TestEqual(TEXT("3잔: 못 씀"), Bag->UseItem(SlotOf(Tea)), EGrimItemUseResult::CannotUse);
	TestEqual(TEXT("3잔: 피곤함 그대로"), Fatigue(), 40.f, 1e-3f);
	TestEqual(TEXT("3잔: 아이템 그대로"), Bag->CountOf(Tea), 3);
	TestTrue(TEXT("3잔: 「하루 제한」 알림(2잔)"), Notices.Last().Key == EGrimItemNotice::DailyLimitReached && Notices.Last().Value == 2);

	// 강장제 −50 은 따로 센다 — 0 아래로는 안 내려간다, 하루 1잔
	TestEqual(TEXT("강장제 1잔"), Bag->UseItem(SlotOf(Tonic)), EGrimItemUseResult::Eaten);
	TestEqual(TEXT("강장제: 40 → 0(0 아래로 안 감)"), Fatigue(), 0.f, 1e-3f);
	SetFatigue(70.f);
	TestEqual(TEXT("강장제 2잔째: 못 씀"), Bag->UseItem(SlotOf(Tonic)), EGrimItemUseResult::CannotUse);
	TestEqual(TEXT("강장제 2잔째: 피곤함 그대로"), Fatigue(), 70.f, 1e-3f);
	TestEqual(TEXT("강장제 2잔째: 아이템 그대로"), Bag->CountOf(Tonic), 2);

	// 세이브 v3 왕복: 오늘 기록이 남는다(서버 권위 — 다시 들어와도 제한 그대로)
	TArray<uint8> Bytes;
	{
		FMemoryWriter Writer(Bytes);
		Survival->WriteSaveData(Writer);
	}
	TestEqual(TEXT("세이브 버전 3"), Survival->GetSaveVersion(), 3);
	{
		FMemoryReader Reader(Bytes);
		Survival->ReadSaveData(Reader, 3);
	}
	TestEqual(TEXT("세이브 뒤: 깨움차 2잔 기록"), Survival->GetFatigueDrinkCountToday(Tea), 2);
	TestEqual(TEXT("세이브 뒤: 여전히 못 마신다"), Bag->UseItem(SlotOf(Tea)), EGrimItemUseResult::CannotUse);

	// 게임 날짜가 바뀌면(5일째 새벽) 처음으로
	SetTotalDays(TimeOfDay, 4.1);
	TestEqual(TEXT("날짜 4(5일째)"), TimeOfDay->GetDayIndex(), 4);
	TestEqual(TEXT("다음 날: 깨움차 0잔"), Survival->GetFatigueDrinkCountToday(Tea), 0);
	TestEqual(TEXT("다음 날: 깨움차 다시 마신다"), Bag->UseItem(SlotOf(Tea)), EGrimItemUseResult::Eaten);
	TestEqual(TEXT("다음 날: 70 → 45"), Fatigue(), 45.f, 1e-3f);
	TestEqual(TEXT("다음 날: 강장제도 다시"), Bag->UseItem(SlotOf(Tonic)), EGrimItemUseResult::Eaten);
	TestEqual(TEXT("다음 날: 45 → 0"), Fatigue(), 0.f, 1e-3f);

	// v2 세이브(음료 기록 없음)도 읽는다 — 기록은 비어 있다
	{
		TArray<uint8> V2;
		FMemoryWriter Writer(V2);
		Survival->WriteSaveData(Writer);
		// v3 의 끝(음료 기록)을 떼어 v2 모양으로: 같은 값을 v2 로 읽어도 문제없이 끝난다
		FMemoryReader Reader(V2);
		Survival->ReadSaveData(Reader, 2);
		TestFalse(TEXT("v2 읽기: 오류 없음"), Reader.IsError());
		TestEqual(TEXT("v2 읽기: 음료 기록 없음"), Survival->GetFatigueDrinkCountToday(Tea), 0);
	}

	Bag->OnNotice.Remove(NoticeHandle);
	return true;
}

#endif

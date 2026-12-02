#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 사용자 답 2차(2026-11-30) — 들풀 반지 HP 자연 회복(Q163 · Q287) · 재 거름 · 솜씨앗 · 들꽃잎 쓰임(Q202) · 큰 구역 첫 진입 경험치(Q195).
#include "Base/GrimBaseSettings.h"
#include "Base/GrimBaseStations.h"
#include "Base/GrimBaseTypes.h"
#include "Base/GrimBuilderComponent.h"
#include "Base/GrimEquipmentComponent.h"
#include "Core/GrimPlayerState.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemTypes.h"
#include "Progression/GrimProgressionSettings.h"
#include "Progression/GrimProgressionTags.h"
#include "Survival/GrimSurvivalModel.h"
#include "Survival/GrimSurvivalSettings.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "World/GrimZoneSettings.h"
#include "World/GrimZoneTypes.h"
#include "AbilitySystemComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"

namespace GrimAnswers2TestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	struct FAnswersTestWorld
	{
		UWorld* World = nullptr;

		FAnswersTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimAnswers2TestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FAnswersTestWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}

		/** 플레이어(ASC · 생존 어트리뷰트) + 건축 · 장비 컴포넌트(서브시스템이 붙이지 않았으면 직접) */
		AGrimPlayerState* SpawnPlayer() const
		{
			AGrimPlayerState* Player = World->SpawnActor<AGrimPlayerState>();
			if (!Player)
			{
				return nullptr;
			}
			UAbilitySystemComponent* ASC = Player->GetAbilitySystemComponent();
			ASC->InitAbilityActorInfo(Player, Player);
			if (!ASC->GetSet<UGrimVitalAttributeSet>())
			{
				ASC->AddSpawnedAttribute(Player->GetVitalSet());
			}
			if (!Player->FindComponentByClass<UGrimBuilderComponent>())
			{
				UGrimBuilderComponent* Builder = NewObject<UGrimBuilderComponent>(Player, UGrimBuilderComponent::StaticClass(), UGrimBuilderComponent::ComponentName);
				Player->AddInstanceComponent(Builder);
				Builder->RegisterComponent();
			}
			if (!Player->FindComponentByClass<UGrimEquipmentComponent>())
			{
				UGrimEquipmentComponent* Equipment = NewObject<UGrimEquipmentComponent>(Player, UGrimEquipmentComponent::StaticClass(), UGrimEquipmentComponent::ComponentName);
				Player->AddInstanceComponent(Equipment);
				Equipment->RegisterComponent();
			}
			return Player;
		}
	};

	const FGrimRecipeDefinition* FindRecipe(const FGrimItemDatabase& Items, FName Id)
	{
		return Items.Recipes.FindByPredicate([Id](const FGrimRecipeDefinition& Recipe) { return Recipe.Id == Id; });
	}

	bool HasInput(const FGrimRecipeDefinition* Recipe, FName ItemId)
	{
		return Recipe && Recipe->Inputs.ContainsByPredicate([ItemId](const FGrimRecipeInput& Input) { return Input.Id == ItemId; });
	}

	const FGrimXPSourceRule* FindSource(const FGameplayTag& Tag)
	{
		return UGrimLevelSettings::Get()->Sources.FindByPredicate([&Tag](const FGrimXPSourceRule& Rule) { return Rule.Source == Tag; });
	}

	int32 SlotOf(const UGrimInventoryComponent* Bag, FName ItemId)
	{
		return Bag->GetSlots().IndexOfByPredicate([ItemId](const FGrimItemInstance& Slot) { return Slot.ItemId == ItemId; });
	}
}

// 표: 들풀 반지 · 들꽃차 · 붕대 · 침낭 행과 조리법, 큰 구역 경험치 출처(기후 지역보다 적게)
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimAnswers2DataTest, "Grimoire.Answers2.Data", GrimAnswers2TestsLocal::PureFlags)
bool FGrimAnswers2DataTest::RunTest(const FString& Parameters)
{
	using namespace GrimAnswers2TestsLocal;
	const FGrimItemDatabase& Items = UGrimItemSettings::GetDatabase();
	const FGrimBaseDatabase& Base = UGrimBaseSettings::GetDatabase();

	// Q163: 들풀 반지 = 반지 칸 · HP 자연 회복 +10 %, 작업대 허브 4 · 들꽃잎 2
	const FGrimItemDefinition* Ring = Items.Find(TEXT("WildgrassRing"));
	const FGrimEquipmentDefinition* RingEquip = Base.FindEquipment(TEXT("WildgrassRing"));
	if (TestNotNull(TEXT("들풀 반지 아이템"), Ring) && TestNotNull(TEXT("들풀 반지 장비 행"), RingEquip))
	{
		TestEqual(TEXT("장비 아이템"), Ring->Row.Kind, EGrimItemKind::Equipment);
		TestEqual(TEXT("반지 칸"), RingEquip->Row.Slot, EGrimEquipSlot::Ring);
		TestEqual(TEXT("HP 자연 회복 +10 %"), RingEquip->Row.HealthRegenBonus, 0.1f, 1e-4f);
		TestTrue(TEXT("장신구 기조 5~10 %"), RingEquip->Row.HealthRegenBonus >= 0.05f && RingEquip->Row.HealthRegenBonus <= 0.1f + 1e-4f);
	}
	TestEqual(TEXT("다른 장비는 HP 회복 보너스 없음"), Base.FindEquipment(TEXT("FurHood")) ? Base.FindEquipment(TEXT("FurHood"))->Row.HealthRegenBonus : -1.f, 0.f);
	TestTrue(TEXT("레시피: 들풀 반지 = 허브 · 들꽃잎"), HasInput(FindRecipe(Items, TEXT("WildgrassRing")), TEXT("Herb")) && HasInput(FindRecipe(Items, TEXT("WildgrassRing")), TEXT("WildPetal")));

	// Q202: 솜씨앗 → 붕대 · 침낭, 들꽃잎 → 들꽃차(감기 · 열병 약). 붕대는 Q295(2026-12-02)부터 HP 대신 출혈을 멎게 한다
	const FGrimItemDefinition* Bandage = Items.Find(TEXT("Bandage"));
	if (TestNotNull(TEXT("붕대"), Bandage))
	{
		TestTrue(TEXT("붕대: 쓰는 아이템 · HP 는 채우지 않음(Q295)"), Bandage->IsPotion() && Bandage->Row.HealthRestore == 0.f);
		TestTrue(TEXT("붕대 묶음(출혈 멎음 — Bleeding.StopItemGroup)"), Bandage->IsInGroup(TEXT("Bandage")));
	}
	TestTrue(TEXT("레시피: 붕대 = 솜씨앗"), HasInput(FindRecipe(Items, TEXT("Bandage")), TEXT("WindCotton")));
	TestTrue(TEXT("레시피: 들꽃차 = 들꽃잎"), HasInput(FindRecipe(Items, TEXT("PetalTea")), TEXT("WildPetal")));
	TestNotNull(TEXT("ini: 들꽃차 = 감기 · 열병 약"), GetDefault<UGrimSurvivalSettings>()->FindSicknessRemedy(TEXT("PetalTea")));
	const FGrimBuildPieceDefinition* Bag = Base.FindPiece(TEXT("SleepingBag"));
	const FGrimBuildPieceDefinition* Bed = Base.FindPiece(TEXT("Bed"));
	if (TestNotNull(TEXT("침낭 건축"), Bag) && TestNotNull(TEXT("침대 건축"), Bed))
	{
		TestEqual(TEXT("침낭은 침대와 같은 잠자리 클래스"), Bag->Row.SpawnClass, Bed->Row.SpawnClass);
		TestTrue(TEXT("침낭은 침대보다 약하다"), Bag->Row.MaxHealth < Bed->Row.MaxHealth);
	}
	TestEqual(TEXT("ini: 밭 거름 = 재"), UGrimBaseSettings::Get()->FertilizerItem, FName(TEXT("Ash")));
	TestNotNull(TEXT("재 아이템"), Items.Find(TEXT("Ash")));

	// Q195: 큰 구역 첫 진입 경험치 < 기후 지역 첫 방문
	const FGrimXPSourceRule* Zone = FindSource(GrimProgressionTags::XPSource_ZoneDiscovery);
	const FGrimXPSourceRule* Region = FindSource(GrimProgressionTags::XPSource_RegionDiscovery);
	if (TestNotNull(TEXT("ini: 큰 구역 경험 출처"), Zone) && TestNotNull(TEXT("ini: 기후 지역 경험 출처"), Region))
	{
		TestTrue(TEXT("큰 구역 경험 > 0"), Zone->DefaultXP > 0.f);
		TestTrue(TEXT("기후 지역보다 적게(Q195)"), Zone->DefaultXP < Region->DefaultXP);
	}
	return true;
}

// Q163: 반지를 끼면 HP 자연 회복이 +10 % — 어트리뷰트 · 모델 · 상한
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimAnswers2RingTest, "Grimoire.Answers2.Ring", GrimAnswers2TestsLocal::WorldFlags)
bool FGrimAnswers2RingTest::RunTest(const FString& Parameters)
{
	using namespace GrimAnswers2TestsLocal;
	// 모델: 회복 × (1 + 보너스), 상한에서 자른다
	const FGrimSurvivalRules Rules = UGrimSurvivalSettings::GetRules();
	FGrimSurvivalInputs Inputs;
	Inputs.Health = 50.f;
	Inputs.MaxHealth = 100.f;
	Inputs.Hunger = 80.f;
	Inputs.BodyTemperature = Rules.Vital.NormalBodyTemperature;
	Inputs.Mana = 100.f;
	Inputs.MaxMana = 100.f;
	const float Plain = FGrimSurvivalModel::ComputeTick(Inputs, 1.f, Rules).Health;
	TestEqual(TEXT("기본 회복"), Plain, Rules.Vital.HealthRegenPerSecond, 1e-4f);
	Inputs.HealthRegenBonus = 0.1f;
	TestEqual(TEXT("+10 %"), FGrimSurvivalModel::ComputeTick(Inputs, 1.f, Rules).Health, Plain * 1.1f, 1e-4f);
	Inputs.HealthRegenBonus = 5.f;
	TestEqual(TEXT("상한(생기 인챈트와 같은 50 %)에서 자른다"), FGrimSurvivalModel::ComputeTick(Inputs, 1.f, Rules).Health, Plain * (1.f + Rules.Vital.HealthRegenBonusCap), 1e-4f);
	TestEqual(TEXT("상한 0.5"), Rules.Vital.HealthRegenBonusCap, 0.5f, 1e-4f);

	// 끼기 → 어트리뷰트, 벗기(가방으로) → 0
	FAnswersTestWorld TestWorld;
	AGrimPlayerState* Player = TestWorld.SpawnPlayer();
	if (!TestNotNull(TEXT("플레이어"), Player))
	{
		return false;
	}
	UAbilitySystemComponent* ASC = Player->GetAbilitySystemComponent();
	UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(Player);
	UGrimEquipmentComponent* Equipment = UGrimEquipmentComponent::FindForActor(Player);
	if (!TestNotNull(TEXT("가방"), Bag) || !TestNotNull(TEXT("장비"), Equipment))
	{
		return false;
	}
	auto Bonus = [ASC]() { return ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthRegenBonusAttribute()); };
	TestEqual(TEXT("처음엔 0"), Bonus(), 0.f);
	Bag->AddItem(FGrimItemInstance(TEXT("WildgrassRing"), 1), false);
	TestEqual(TEXT("반지 끼기"), Bag->UseItem(SlotOf(Bag, TEXT("WildgrassRing"))), EGrimItemUseResult::Equipped);
	TestEqual(TEXT("끼면 +0.1"), Bonus(), 0.1f, 1e-4f);
	TestTrue(TEXT("반지 칸에 있다"), Equipment->GetSlots().ContainsByPredicate([](const FGrimItemInstance& Item) { return Item.ItemId == TEXT("WildgrassRing"); }));
	return true;
}

// Q202: 빈 밭에 심을 때 가방의 재 하나를 거름으로 뿌린다(재가 없으면 그냥 심는다, 이미 재가 있는 밭엔 안 쓴다)
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimAnswers2AshTest, "Grimoire.Answers2.Ash", GrimAnswers2TestsLocal::WorldFlags)
bool FGrimAnswers2AshTest::RunTest(const FString& Parameters)
{
	using namespace GrimAnswers2TestsLocal;
	FAnswersTestWorld TestWorld;
	AGrimPlayerState* Player = TestWorld.SpawnPlayer();
	UGrimBuilderComponent* Builder = Player ? UGrimBuilderComponent::FindForActor(Player) : nullptr;
	UGrimInventoryComponent* Bag = Player ? UGrimInventoryComponent::FindForActor(Player) : nullptr;
	if (!TestNotNull(TEXT("건축"), Builder) || !TestNotNull(TEXT("가방"), Bag))
	{
		return false;
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AGrimFarmPlot* PlotA = TestWorld.World->SpawnActor<AGrimFarmPlot>(FVector(400.f, 0.f, 50.f), FRotator::ZeroRotator, Params);
	AGrimFarmPlot* PlotB = TestWorld.World->SpawnActor<AGrimFarmPlot>(FVector(800.f, 0.f, 50.f), FRotator::ZeroRotator, Params);
	AGrimFarmPlot* PlotC = TestWorld.World->SpawnActor<AGrimFarmPlot>(FVector(1200.f, 0.f, 50.f), FRotator::ZeroRotator, Params);
	if (!TestNotNull(TEXT("밭"), PlotA) || !PlotB || !PlotC)
	{
		return false;
	}
	Bag->AddItem(FGrimItemInstance(TEXT("GrainSeed"), 3), false);
	Bag->AddItem(FGrimItemInstance(TEXT("Ash"), 1), false);

	TestTrue(TEXT("심기(재 있음)"), Builder->PlantOrHarvest(PlotA));
	TestTrue(TEXT("재를 뿌렸다"), PlotA->HasAsh());
	TestEqual(TEXT("재 하나 썼다"), Bag->CountOf(TEXT("Ash")), 0);
	TestEqual(TEXT("씨앗 하나 썼다"), Bag->CountOf(TEXT("GrainSeed")), 2);

	TestTrue(TEXT("심기(재 없음)"), Builder->PlantOrHarvest(PlotB));
	TestFalse(TEXT("재가 없으면 그냥 심는다"), PlotB->HasAsh());

	// 이미 재가 있는 밭(불에 탄 밭)에는 쓰지 않는다
	TestTrue(TEXT("재 직접(불에 탄 밭 흉내)"), PlotC->AddAsh());
	TestFalse(TEXT("두 번은 못 뿌린다"), PlotC->AddAsh());
	Bag->AddItem(FGrimItemInstance(TEXT("Ash"), 1), false);
	TestTrue(TEXT("심기(이미 재 밭)"), Builder->PlantOrHarvest(PlotC));
	TestEqual(TEXT("재가 있는 밭엔 가방 재를 안 쓴다"), Bag->CountOf(TEXT("Ash")), 1);
	return true;
}

#endif

#include "Misc/AutomationTest.h"
#include "Items/GrimCauldron.h"
#include "Items/GrimCookingPot.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimInventoryWidget.h"
#include "Items/GrimItemPickup.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemStatics.h"
#include "Items/GrimItemSubsystem.h"
#include "Items/GrimItemTags.h"
#include "Items/GrimItemTypes.h"
#include "Core/GrimElementalTypes.h"
#include "Core/GrimPlayerState.h"
#include "Core/GrimGameplayTags.h"
#include "Creatures/GrimCreatureStorageMath.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Save/GrimPlayerIdentity.h"
#include "Base/GrimBaseSettings.h"
#include "Base/GrimEquipmentComponent.h"
#include "Interaction/GrimElementalObject.h"
#include "Magic/GrimMagicAttributeSet.h"
#include "Quest/GrimQuestSettings.h"
#include "Quest/GrimQuestTypes.h"
#include "Survival/GrimSurvivalComponent.h"
#include "Survival/GrimSurvivalSettings.h"
#include "Survival/GrimSurvivalTags.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/DefaultPawn.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

#if WITH_DEV_AUTOMATION_TESTS

// 유니티 빌드에서 다른 테스트 파일의 도우미와 부딪히지 않게 이름을 붙인다.
namespace GrimItemTestsLocal
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	const TCHAR* ItemsHeader = TEXT("Name,DisplayName,Description,Kind,MaxStack,Weight,Groups,HungerRestore,bRaw,DiseaseChance,BuffSeconds,BuffColdResist,BuffHeatResist,BuffDiseaseResist,HealthRestore,bCuresDisease,CookResult,CookSeconds,TeachesSpell,Shape,Size,Color,SellSol\n");

	/** 시험용 작은 표: 날고기(10 쌓임, 익으면 구운 고기) · 구운 고기 · 허브 · 소금 · 칼(쌓이지 않음) */
	FGrimItemDatabase MakeTestDatabase(FAutomationTestBase& Test)
	{
		const FString Items = FString(ItemsHeader)
			+ TEXT("Raw,날고기,,Food,10,0,\"Meat|Raw\",8,True,-1,0,0,0,0,0,False,Cooked,10,,Cube,20,\"(R=1,G=0,B=0,A=1)\",0\n")
			+ TEXT("Cooked,구운 고기,,Food,10,0,\"Meat|Cooked\",30,False,0,0,0,0,0,0,False,,0,,Cube,20,\"(R=1,G=0,B=0,A=1)\",0\n")
			+ TEXT("Herb,허브,,Material,20,0,Ingredient,0,False,0,0,0,0,0,0,False,,0,,Sphere,10,\"(R=0,G=1,B=0,A=1)\",0\n")
			+ TEXT("Salt,소금,,Material,20,0,Ingredient,0,False,0,0,0,0,0,0,False,,0,,Cube,10,\"(R=1,G=1,B=1,A=1)\",0\n")
			+ TEXT("Knife,칼,,Tool,1,0,,0,False,0,0,0,0,0,0,False,,0,,Cube,10,\"(R=1,G=1,B=1,A=1)\",0\n");
		const FString Recipes = TEXT("Name,DisplayName,Station,Inputs,Output,OutputCount,CookSeconds\n")
			TEXT("Soup,수프,CookingPot,\"#Meat:1|Herb:2|Salt:1\",Cooked,1,5\n");
		FGrimItemDatabase Database;
		TArray<FString> Problems;
		FGrimItemDatabase::BuildFromCSV(Items, Recipes, Database, Problems);
		for (const FString& Problem : Problems)
		{
			Test.AddError(FString::Printf(TEXT("시험 표 문제: %s"), *Problem));
		}
		return Database;
	}

	TArray<FGrimItemInstance> EmptySlots(int32 Num)
	{
		TArray<FGrimItemInstance> Slots;
		Slots.SetNum(Num);
		return Slots;
	}

	/** 자동화 테스트용 게임 월드(BeginPlay 까지). 소멸자가 정리한다 */
	struct FItemTestWorld
	{
		UWorld* World = nullptr;

		FItemTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimItemTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FItemTestWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}

		template <typename T>
		T* Spawn(const FVector& Location)
		{
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			return World->SpawnActor<T>(Location, FRotator::ZeroRotator, Params);
		}

		UGrimInventoryComponent* MakeInventory()
		{
			AActor* Actor = World->SpawnActor<AActor>();
			UGrimInventoryComponent* Inventory = NewObject<UGrimInventoryComponent>(Actor, UGrimInventoryComponent::ComponentName);
			Actor->AddInstanceComponent(Inventory);
			Inventory->RegisterComponent();
			return Inventory;
		}

		AGrimCampfire* SpawnLitCampfire(const FVector& Location)
		{
			AGrimCampfire* Campfire = Spawn<AGrimCampfire>(Location);
			FGrimElementalStimulus Fire;
			Fire.Element = GrimTags::Element_Fire;
			Fire.Intensity = 1.f;
			UGrimElementalStatics::ApplyStimulusToActor(Campfire, Fire, nullptr);
			return Campfire;
		}

		int32 CountPickups(FName ItemId) const
		{
			int32 Count = 0;
			for (TActorIterator<AGrimItemPickup> It(World); It; ++It)
			{
				if (!It->IsActorBeingDestroyed() && It->GetItem().ItemId == ItemId)
				{
					Count += It->GetItem().Count;
				}
			}
			return Count;
		}
	};
}

using namespace GrimItemTestsLocal;

// ───── 표 ─────

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsTableTest, "Grimoire.Items.Table", PureFlags)
bool FGrimItemsTableTest::RunTest(const FString& Parameters)
{
	// 저장소의 표: 문제 없이 읽힌다.
	const UGrimItemSettings* Settings = UGrimItemSettings::Get();
	FString Items, Recipes;
	if (!TestTrue(TEXT("Items.csv 를 연다"), UGrimItemSettings::LoadContentFile(Settings->ItemsCSV, Items))
		|| !TestTrue(TEXT("Recipes.csv 를 연다"), UGrimItemSettings::LoadContentFile(Settings->RecipesCSV, Recipes)))
	{
		return false;
	}
	FGrimItemDatabase Database;
	TArray<FString> Problems;
	TestTrue(TEXT("저장소 표에 문제 없음"), FGrimItemDatabase::BuildFromCSV(Items, Recipes, Database, Problems));
	for (const FString& Problem : Problems)
	{
		AddError(Problem);
	}

	// M3 생물 전리품(갈래 C 가 SpawnPickup 에 넘길 ID) · 튜토리얼 지급
	for (const TCHAR* Id : { TEXT("JackalopeMeat"), TEXT("JackalopeFur"), TEXT("JackalopeAntler"), TEXT("KelpieMane"), TEXT("KelpieWaterEssence"), TEXT("BlackDogHide"), TEXT("BlackDogFang"),
		TEXT("Herb"), TEXT("Salt"), TEXT("Grain"), TEXT("Stew"), TEXT("RoastedJackalopeMeat") })
	{
		TestNotNull(*FString::Printf(TEXT("아이템 %s"), Id), Database.Find(Id));
	}
	const FGrimItemDefinition* Meat = Database.Find(TEXT("JackalopeMeat"));
	if (TestNotNull(TEXT("날고기"), Meat))
	{
		TestTrue(TEXT("날고기는 음식 · 날것"), Meat->IsFood() && Meat->Row.bRaw);
		TestTrue(TEXT("날고기는 익는다 → 구운 고기"), Meat->IsCookable() && Meat->Row.CookResult == FName(TEXT("RoastedJackalopeMeat")));
		TestTrue(TEXT("고기 묶음(튜토리얼 Item.Obtained.Meat)"), Meat->IsInGroup(TEXT("Meat")));
		TestEqual(TEXT("묶음 이벤트 이름"), GrimItemEvents::Obtained(TEXT("Meat")), FName(TEXT("Item.Obtained.Meat")));
	}
	const FGrimItemDefinition* Roasted = Database.Find(TEXT("RoastedJackalopeMeat"));
	if (Meat && TestNotNull(TEXT("구운 고기"), Roasted))
	{
		TestTrue(TEXT("익힌 것이 배를 더 채운다"), Roasted->Row.HungerRestore > Meat->Row.HungerRestore);
		TestFalse(TEXT("익힌 것은 날것이 아니다"), Roasted->Row.bRaw);
	}
	const FGrimRecipeDefinition* Stew = Database.Recipes.FindByPredicate([](const FGrimRecipeDefinition& Recipe) { return Recipe.Row.Output == FName(TEXT("Stew")); });
	if (TestNotNull(TEXT("스튜 레시피"), Stew))
	{
		TestEqual(TEXT("스튜는 냄비에서"), Stew->Row.Station, FName(TEXT("CookingPot")));
		TArray<FGrimItemInstance> Contents = { FGrimItemInstance(TEXT("JackalopeMeat"), 1), FGrimItemInstance(TEXT("Herb"), 1), FGrimItemInstance(TEXT("Salt"), 1), FGrimItemInstance(TEXT("Grain"), 1) };
		TestTrue(TEXT("튜토리얼 재료(고기 + 허브 · 소금 · 곡물)로 스튜가 된다"), Database.FindCompleteRecipe(TEXT("CookingPot"), Contents) == Stew);
	}

	// 연금 솥 물약(Q231): 회복 · 체온 · 해독 — 물약 종류, 레시피는 Station=Cauldron
	for (const TCHAR* Id : { TEXT("HealingPotion"), TEXT("WarmthPotion"), TEXT("AntidotePotion") })
	{
		const FGrimItemDefinition* Potion = Database.Find(Id);
		if (TestNotNull(*FString::Printf(TEXT("물약 %s"), Id), Potion))
		{
			TestTrue(*FString::Printf(TEXT("%s 는 물약 · 쓸 수 있다"), Id), Potion->IsPotion() && Potion->IsUsable());
		}
		const FGrimRecipeDefinition* PotionRecipe = Database.Recipes.FindByPredicate([Id](const FGrimRecipeDefinition& Recipe) { return Recipe.Row.Output == FName(Id); });
		if (TestNotNull(*FString::Printf(TEXT("%s 레시피"), Id), PotionRecipe))
		{
			TestEqual(*FString::Printf(TEXT("%s 는 연금 솥에서"), Id), PotionRecipe->Row.Station, FName(TEXT("Cauldron")));
		}
	}
	if (const FGrimItemDefinition* Healing = Database.Find(TEXT("HealingPotion")))
	{
		TestTrue(TEXT("회복 물약은 HP 를 채운다"), Healing->Row.HealthRestore > 0.f);
	}
	if (const FGrimItemDefinition* Warmth = Database.Find(TEXT("WarmthPotion")))
	{
		TestTrue(TEXT("체온 물약은 추위 · 더위 저항 버프"), Warmth->Row.BuffSeconds > 0.f && Warmth->Row.BuffColdResist > 0.f && Warmth->Row.BuffHeatResist > 0.f);
	}
	if (const FGrimItemDefinition* Antidote = Database.Find(TEXT("AntidotePotion")))
	{
		TestTrue(TEXT("해독 물약은 질병을 낫게 한다"), Antidote->Row.bCuresDisease);
	}
	const TArray<FGrimItemInstance> AntidoteContents = { FGrimItemInstance(TEXT("Herb"), 1), FGrimItemInstance(TEXT("Waterweed"), 2) };
	const FGrimRecipeDefinition* AntidoteRecipe = Database.FindCompleteRecipe(TEXT("Cauldron"), AntidoteContents);
	TestTrue(TEXT("허브 1 · 수초 2 = 해독 물약"), AntidoteRecipe && AntidoteRecipe->Row.Output == FName(TEXT("AntidotePotion")));
	TestNull(TEXT("냄비에서는 물약 레시피가 안 맞는다"), Database.FindCompleteRecipe(TEXT("CookingPot"), AntidoteContents));

	// 스킬북 아이템의 마법 정의가 있다(에디터에서). 노말 스킬 책(Skill:<ID> — 생물 보관함 R38)은 마법이 아니다.
	for (const TPair<FName, FGrimItemDefinition>& Pair : Database.Items)
	{
		FName NormalSkill;
		if (Pair.Value.Row.Kind == EGrimItemKind::Skillbook && GIsEditor && !GrimCreatureStorageMath::ParseNormalSkill(Pair.Value.Row.TeachesSpell, NormalSkill))
		{
			TestNotNull(*FString::Printf(TEXT("스킬북 %s 의 마법 %s"), *Pair.Key.ToString(), *Pair.Value.Row.TeachesSpell.ToString()),
				UGrimQuestSettings::LoadSpell(Pair.Value.Row.TeachesSpell));
		}
	}

	// 튜토리얼 단계의 Item:<ID> 는 아이템 표에 있거나 건축 조각(거점 핵 — 놓을 재료를 준다)이다.
	const FGrimQuestDatabase& Quests = UGrimQuestSettings::GetQuestDatabase();
	for (const FGrimQuestDef& Quest : Quests.Quests)
	{
		for (const FGrimQuestStepDef& Step : Quest.Steps)
		{
			for (const FGrimQuestGive& Give : Step.Gives)
			{
				if (Give.Kind == FGrimQuestGive::EKind::Item && !UGrimBaseSettings::GetDatabase().FindPiece(Give.Id))
				{
					TestNotNull(*FString::Printf(TEXT("퀘스트 %s 의 지급 아이템 %s"), *Quest.Id.ToString(), *Give.Id.ToString()), Database.Find(Give.Id));
				}
			}
		}
	}

	// 잘못된 표는 문제를 낸다.
	const FString BadItems = FString(ItemsHeader)
		+ TEXT("A,가,,Food,0,0,,0,True,2,0,0,0,0,0,False,Nope,0,,Cube,10,\"(R=1,G=1,B=1,A=1)\",0\n")
		+ TEXT("B,나,,Skillbook,1,0,,0,False,0,0,0,0,0,0,False,,0,,Cube,10,\"(R=1,G=1,B=1,A=1)\",3\n")
		+ TEXT("C,다,,Potion,5,0,,0,False,0,0,0,0,0,0,False,,0,,Cube,10,\"(R=1,G=1,B=1,A=1)\",0\n");
	const FString BadRecipes = TEXT("Name,DisplayName,Station,Inputs,Output,OutputCount,CookSeconds\n")
		TEXT("R1,,CookingPot,\"#Nothing:1|Ghost:2|A:x\",Missing,0,0\n");
	FGrimItemDatabase Bad;
	TArray<FString> BadProblems;
	TestFalse(TEXT("잘못된 표는 실패"), FGrimItemDatabase::BuildFromCSV(BadItems, BadRecipes, Bad, BadProblems));
	auto Expect = [this, &BadProblems](const TCHAR* What, const TCHAR* Needle)
	{
		TestTrue(What, BadProblems.ContainsByPredicate([Needle](const FString& Problem) { return Problem.Contains(Needle); }));
	};
	Expect(TEXT("MaxStack 0"), TEXT("MaxStack"));
	Expect(TEXT("음식인데 배고픔 0"), TEXT("HungerRestore"));
	Expect(TEXT("확률 > 1"), TEXT("DiseaseChance"));
	Expect(TEXT("모르는 익은 결과"), TEXT("Nope"));
	Expect(TEXT("스킬북 마법 없음"), TEXT("TeachesSpell"));
	Expect(TEXT("효과 없는 물약"), TEXT("물약인데 효과가 없다"));
	Expect(TEXT("빈 묶음"), TEXT("#Nothing"));
	Expect(TEXT("모르는 재료"), TEXT("Ghost"));
	Expect(TEXT("개수를 못 읽음"), TEXT("A:x"));
	Expect(TEXT("모르는 결과"), TEXT("Missing"));
	Expect(TEXT("OutputCount 0"), TEXT("OutputCount"));
	Expect(TEXT("책은 팔지 않는다(SellSol — Q335)"), TEXT("SellSol"));
	return true;
}

// ───── 쌓기 ─────

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsStackTest, "Grimoire.Items.Stack", PureFlags)
bool FGrimItemsStackTest::RunTest(const FString& Parameters)
{
	const FGrimItemDatabase Database = MakeTestDatabase(*this);
	TArray<FGrimItemInstance> Slots = EmptySlots(3);

	TestEqual(TEXT("빈 3칸에 날고기 30 까지"), FGrimInventoryModel::GetAddableCount(Slots, Database, TEXT("Raw")), 30);
	TestEqual(TEXT("25 를 넣는다"), FGrimInventoryModel::Add(Slots, Database, FGrimItemInstance(TEXT("Raw"), 25)), 25);
	TestEqual(TEXT("칸 0 = 10"), Slots[0].Count, 10);
	TestEqual(TEXT("칸 1 = 10"), Slots[1].Count, 10);
	TestEqual(TEXT("칸 2 = 5"), Slots[2].Count, 5);
	TestEqual(TEXT("더 넣으면 5 만 들어간다"), FGrimInventoryModel::Add(Slots, Database, FGrimItemInstance(TEXT("Raw"), 8)), 5);
	TestEqual(TEXT("가득 — 허브는 못 넣는다"), FGrimInventoryModel::Add(Slots, Database, FGrimItemInstance(TEXT("Herb"), 1)), 0);
	TArray<FGrimItemInstance> Single = EmptySlots(1);
	TestEqual(TEXT("모르는 아이템은 못 넣는다"), FGrimInventoryModel::Add(Single, Database, FGrimItemInstance(TEXT("Nope"), 1)), 0);
	TestEqual(TEXT("모두 30"), FGrimInventoryModel::CountOf(Slots, TEXT("Raw")), 30);

	TestEqual(TEXT("12 를 뺀다(뒤 칸부터)"), FGrimInventoryModel::Remove(Slots, TEXT("Raw"), 12), 12);
	TestEqual(TEXT("칸 2 비었다"), Slots[2].IsEmpty(), true);
	TestEqual(TEXT("칸 1 = 8"), Slots[1].Count, 8);
	TestEqual(TEXT("있는 것보다 많이 빼면 있는 만큼"), FGrimInventoryModel::Remove(Slots, TEXT("Raw"), 100), 18);

	// 앞의 빈 칸보다 쌓을 수 있는 칸이 먼저
	TArray<FGrimItemInstance> Mixed = EmptySlots(3);
	Mixed[2] = FGrimItemInstance(TEXT("Herb"), 15);
	FGrimInventoryModel::Add(Mixed, Database, FGrimItemInstance(TEXT("Herb"), 8));
	TestEqual(TEXT("허브 칸 2 를 먼저 채운다(20)"), Mixed[2].Count, 20);
	TestEqual(TEXT("남은 3 은 첫 빈 칸"), Mixed[0].Count, 3);

	// 쌓이지 않는 것 · 내구도가 있는 것
	TArray<FGrimItemInstance> Tools = EmptySlots(3);
	TestEqual(TEXT("칼 2 개는 두 칸"), FGrimInventoryModel::Add(Tools, Database, FGrimItemInstance(TEXT("Knife"), 2)), 2);
	TestTrue(TEXT("칼 칸 0 · 1"), Tools[0].Count == 1 && Tools[1].Count == 1);
	TArray<FGrimItemInstance> Worn = EmptySlots(2);
	FGrimItemInstance WornMeat(TEXT("Raw"), 1);
	WornMeat.Durability = 0.5f;
	FGrimInventoryModel::Add(Worn, Database, WornMeat);
	FGrimInventoryModel::Add(Worn, Database, FGrimItemInstance(TEXT("Raw"), 1));
	TestTrue(TEXT("내구도가 있으면 따로 쌓인다(M4 자리)"), Worn[0].Count == 1 && Worn[1].Count == 1 && Worn[0].Durability == 0.5f);

	// 칸에서 빼기
	TArray<FGrimItemInstance> One = EmptySlots(1);
	One[0] = FGrimItemInstance(TEXT("Salt"), 4);
	const FGrimItemInstance Taken = FGrimInventoryModel::RemoveAt(One, 0, 3);
	TestTrue(TEXT("칸에서 3 을 뺀다"), Taken.ItemId == FName(TEXT("Salt")) && Taken.Count == 3 && One[0].Count == 1);
	TArray<FGrimItemInstance> Empty = EmptySlots(1);
	TestTrue(TEXT("빈 칸에서 빼면 빈 것"), FGrimInventoryModel::RemoveAt(Empty, 0, 1).IsEmpty());
	return true;
}

// ───── 옮기기 ─────

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsMoveTest, "Grimoire.Items.Move", PureFlags)
bool FGrimItemsMoveTest::RunTest(const FString& Parameters)
{
	const FGrimItemDatabase Database = MakeTestDatabase(*this);
	TArray<FGrimItemInstance> Slots = EmptySlots(4);
	Slots[0] = FGrimItemInstance(TEXT("Raw"), 7);
	Slots[1] = FGrimItemInstance(TEXT("Raw"), 6);
	Slots[2] = FGrimItemInstance(TEXT("Herb"), 3);

	TestTrue(TEXT("같은 것 → 합친다(쌓을 수 있는 만큼)"), FGrimInventoryModel::Move(Slots, Database, 0, 1));
	TestEqual(TEXT("칸 1 = 10"), Slots[1].Count, 10);
	TestEqual(TEXT("칸 0 에 3 이 남는다"), Slots[0].Count, 3);
	TestFalse(TEXT("가득 찬 칸으로는 못 합친다"), FGrimInventoryModel::Move(Slots, Database, 0, 1));

	TestTrue(TEXT("다른 것 → 바꾼다"), FGrimInventoryModel::Move(Slots, Database, 0, 2));
	TestTrue(TEXT("칸 0 = 허브 3 · 칸 2 = 날고기 3"), Slots[0].ItemId == FName(TEXT("Herb")) && Slots[0].Count == 3 && Slots[2].ItemId == FName(TEXT("Raw")) && Slots[2].Count == 3);

	TestTrue(TEXT("빈 칸으로 옮긴다"), FGrimInventoryModel::Move(Slots, Database, 2, 3));
	TestTrue(TEXT("칸 2 비고 칸 3 = 날고기 3"), Slots[2].IsEmpty() && Slots[3].Count == 3);

	TestFalse(TEXT("같은 칸"), FGrimInventoryModel::Move(Slots, Database, 3, 3));
	TestFalse(TEXT("빈 칸에서"), FGrimInventoryModel::Move(Slots, Database, 2, 0));
	TestFalse(TEXT("범위 밖"), FGrimInventoryModel::Move(Slots, Database, 0, 9));

	TArray<FGrimItemInstance> Merge = EmptySlots(2);
	Merge[0] = FGrimItemInstance(TEXT("Raw"), 2);
	Merge[1] = FGrimItemInstance(TEXT("Raw"), 2);
	TestTrue(TEXT("다 합쳐지면"), FGrimInventoryModel::Move(Merge, Database, 0, 1));
	TestTrue(TEXT("옮긴 칸은 빈다"), Merge[0].IsEmpty() && Merge[1].Count == 4);
	return true;
}

// ───── 레시피 ─────

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsRecipeTest, "Grimoire.Items.Recipe", PureFlags)
bool FGrimItemsRecipeTest::RunTest(const FString& Parameters)
{
	const FGrimItemDatabase Database = MakeTestDatabase(*this);
	if (!TestEqual(TEXT("레시피 하나"), Database.Recipes.Num(), 1))
	{
		return false;
	}
	const FGrimRecipeDefinition& Soup = Database.Recipes[0];
	TestEqual(TEXT("재료 셋"), Soup.Inputs.Num(), 3);
	TestTrue(TEXT("#Meat 는 묶음"), Soup.Inputs[0].bGroup && Soup.Inputs[0].Id == FName(TEXT("Meat")));

	TArray<FGrimItemInstance> Contents = { FGrimItemInstance(TEXT("Cooked"), 1), FGrimItemInstance(TEXT("Herb"), 1) };
	FGrimRecipeProgress Progress = Database.EvaluateRecipe(Soup, Contents);
	TestTrue(TEXT("고기 1/1(구운 것도 고기 묶음) · 허브 1/2 · 소금 0/1"), Progress.Filled == TArray<int32>({ 1, 1, 0 }));
	TestFalse(TEXT("아직 덜 찼다"), Progress.IsComplete());
	TestNull(TEXT("완성 레시피 없음"), Database.FindCompleteRecipe(TEXT("CookingPot"), Contents));

	Contents = { FGrimItemInstance(TEXT("Raw"), 1), FGrimItemInstance(TEXT("Herb"), 2), FGrimItemInstance(TEXT("Salt"), 1) };
	TestTrue(TEXT("다 찼다"), Database.FindCompleteRecipe(TEXT("CookingPot"), Contents) == &Soup);
	TestNull(TEXT("다른 시설에서는 아니다"), Database.FindCompleteRecipe(TEXT("Oven"), Contents));

	Contents.Add(FGrimItemInstance(TEXT("Knife"), 1));
	Progress = Database.EvaluateRecipe(Soup, Contents);
	TestTrue(TEXT("남는 것(칼)이 있으면 완성이 아니다"), Progress.IsComplete() && Progress.bHasExtra);
	TestNull(TEXT("남는 것이 있으면 끓지 않는다"), Database.FindCompleteRecipe(TEXT("CookingPot"), Contents));

	TArray<FGrimRecipeInput> Inputs;
	TArray<FString> Problems;
	TestTrue(TEXT("\"A|#B:2\" 를 읽는다"), FGrimItemDatabase::ParseInputs(TEXT("A|#B:2"), Inputs, Problems));
	TestTrue(TEXT("A:1, #B:2"), Inputs.Num() == 2 && Inputs[0].Count == 1 && !Inputs[0].bGroup && Inputs[1].bGroup && Inputs[1].Count == 2);
	Inputs.Reset();
	TestFalse(TEXT("빈 재료는 실패"), FGrimItemDatabase::ParseInputs(TEXT(""), Inputs, Problems));
	TestFalse(TEXT("개수 0 은 실패"), FGrimItemDatabase::ParseInputs(TEXT("A:0"), Inputs, Problems));
	return true;
}

// ───── 먹기 ─────

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsEatTest, "Grimoire.Items.Eat", WorldFlags)
bool FGrimItemsEatTest::RunTest(const FString& Parameters)
{
	const FGrimItemDatabase& Database = UGrimItemSettings::GetDatabase();
	const FGrimItemDefinition* Raw = Database.Find(TEXT("JackalopeMeat"));
	const FGrimItemDefinition* Roasted = Database.Find(TEXT("RoastedJackalopeMeat"));
	const FGrimItemDefinition* Stew = Database.Find(TEXT("Stew"));
	if (!TestNotNull(TEXT("날고기"), Raw) || !TestNotNull(TEXT("구운 고기"), Roasted) || !TestNotNull(TEXT("스튜"), Stew))
	{
		return false;
	}

	// 배탈 확률: 날것 -1 → 생존 기본, 익힌 것 0
	const float DefaultChance = GetDefault<UGrimSurvivalSettings>()->Disease.RawFoodStomachChance;
	TestEqual(TEXT("날고기는 생존 기본 확률"), FGrimFoodModel::GetBaseDiseaseChance(*Raw, DefaultChance), DefaultChance);
	TestEqual(TEXT("구운 고기는 배탈 없음"), FGrimFoodModel::GetBaseDiseaseChance(*Roasted, DefaultChance), 0.f);
	if (const FGrimItemDefinition* Weed = Database.Find(TEXT("Waterweed")))
	{
		TestEqual(TEXT("수초는 표의 확률"), FGrimFoodModel::GetBaseDiseaseChance(*Weed, DefaultChance), Weed->Row.DiseaseChance);
	}

	FItemTestWorld TestWorld;
	AActor* Actor = TestWorld.World->SpawnActor<AActor>();
	UAbilitySystemComponent* ASC = NewObject<UAbilitySystemComponent>(Actor, TEXT("ASC"));
	ASC->RegisterComponent();
	ASC->AddAttributeSetSubobject(NewObject<UGrimMagicAttributeSet>(Actor));
	ASC->AddAttributeSetSubobject(NewObject<UGrimVitalAttributeSet>(Actor));
	ASC->InitAbilityActorInfo(Actor, Actor);

	const FGameplayAttribute Hunger = UGrimVitalAttributeSet::GetHungerAttribute();
	ASC->SetNumericAttributeBase(Hunger, 20.f);
	UGrimItemStatics::ApplyFoodEffects(ASC, *Roasted);
	TestEqual(TEXT("구운 고기: 배고픔 20 + 회복"), ASC->GetNumericAttribute(Hunger), 20.f + Roasted->Row.HungerRestore);
	UGrimItemStatics::ApplyFoodEffects(ASC, *Raw);
	TestTrue(TEXT("익힌 것이 날것보다 효율이 높다(표)"), Roasted->Row.HungerRestore > Raw->Row.HungerRestore);

	const float MaxHunger = GetDefault<UGrimSurvivalSettings>()->Tuning.MaxHunger;
	ASC->SetNumericAttributeBase(Hunger, MaxHunger - 5.f);
	UGrimItemStatics::ApplyFoodEffects(ASC, *Stew);
	TestEqual(TEXT("배고픔은 최대를 넘지 않는다"), ASC->GetNumericAttribute(Hunger), MaxHunger);

	TestTrue(TEXT("스튜 버프 태그"), ASC->HasMatchingGameplayTag(GrimItemTags::Status_Buff_Food));
	const float ColdResist = ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetColdResistAttribute());
	TestEqual(TEXT("스튜: 추위 저항 + 표의 값"), ColdResist, Stew->Row.BuffColdResist);
	UGrimItemStatics::ApplyFoodEffects(ASC, *Stew);
	TestEqual(TEXT("다시 먹어도 겹치지 않는다"), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetColdResistAttribute()), ColdResist);
	return true;
}

// ───── 가방 화면: 더블클릭 사용 ─────

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsBagDoubleClickWindowTest, "Grimoire.Items.BagDoubleClick.Window", PureFlags)
bool FGrimItemsBagDoubleClickWindowTest::RunTest(const FString& Parameters)
{
	FGrimSlotDoubleClick Clicks;
	TestFalse(TEXT("첫 누름"), Clicks.RegisterClick(3, 10.0, 0.5));
	TestTrue(TEXT("창 안의 같은 칸 = 더블클릭"), Clicks.RegisterClick(3, 10.3, 0.5));
	TestFalse(TEXT("세 번째 누름은 새 첫 누름"), Clicks.RegisterClick(3, 10.4, 0.5));
	TestTrue(TEXT("네 번째는 다시 더블클릭"), Clicks.RegisterClick(3, 10.5, 0.5));

	FGrimSlotDoubleClick Slow;
	TestFalse(TEXT("첫 누름"), Slow.RegisterClick(1, 0.0, 0.5));
	TestFalse(TEXT("창 밖은 더블클릭이 아니다"), Slow.RegisterClick(1, 0.8, 0.5));
	TestTrue(TEXT("늦은 누름이 새 시작"), Slow.RegisterClick(1, 1.0, 0.5));

	FGrimSlotDoubleClick Other;
	TestFalse(TEXT("칸 1"), Other.RegisterClick(1, 0.0, 0.5));
	TestFalse(TEXT("다른 칸은 더블클릭이 아니다"), Other.RegisterClick(2, 0.1, 0.5));

	FGrimSlotDoubleClick Canceled;
	TestFalse(TEXT("칸 1"), Canceled.RegisterClick(1, 0.0, 0.5));
	Canceled.Reset();
	TestFalse(TEXT("Reset 뒤에는 첫 누름"), Canceled.RegisterClick(1, 0.1, 0.5));

	FGrimItemDefinition Def;
	const TPair<EGrimItemKind, bool> Kinds[] = {
		{ EGrimItemKind::Food, true }, { EGrimItemKind::Skillbook, true }, { EGrimItemKind::Equipment, true },
		{ EGrimItemKind::Material, false }, { EGrimItemKind::Tool, false }, { EGrimItemKind::Seed, false },
	};
	for (const TPair<EGrimItemKind, bool>& Kind : Kinds)
	{
		Def.Row.Kind = Kind.Key;
		TestEqual(*FString::Printf(TEXT("종류 %d 사용 가능"), static_cast<int32>(Kind.Key)), Def.IsUsable(), Kind.Value);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsBagDoubleClickUseTest, "Grimoire.Items.BagDoubleClick.Use", WorldFlags)
bool FGrimItemsBagDoubleClickUseTest::RunTest(const FString& Parameters)
{
	FItemTestWorld TestWorld;
	AGrimPlayerState* Player = TestWorld.World->SpawnActor<AGrimPlayerState>();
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
	ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHungerAttribute(), 20.f);
	UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(Player);
	if (!TestNotNull(TEXT("가방(서브시스템이 붙임)"), Bag))
	{
		return false;
	}
	const FName MeatId(TEXT("RoastedJackalopeMeat"));
	const FName FurId(TEXT("JackalopeFur"));
	const FName HoodId(TEXT("FurHood"));
	Bag->AddItem(FGrimItemInstance(MeatId, 3), false);
	Bag->AddItem(FGrimItemInstance(FurId, 3), false);
	Bag->AddItem(FGrimItemInstance(HoodId, 1), false);
	const auto SlotOf = [Bag](FName ItemId) { return Bag->GetSlots().IndexOfByPredicate([ItemId](const FGrimItemInstance& Slot) { return Slot.ItemId == ItemId; }); };
	const auto FirstEmpty = [Bag]() { return Bag->GetSlots().IndexOfByPredicate([](const FGrimItemInstance& Slot) { return Slot.IsEmpty(); }); };
	const int32 Meat = SlotOf(MeatId);
	const int32 Fur = SlotOf(FurId);
	const int32 Hood = SlotOf(HoodId);
	const int32 Empty = FirstEmpty();

	UGrimInventoryWidget* Widget = NewObject<UGrimInventoryWidget>(TestWorld.World);
	Widget->SetInventory(Bag);
	TArray<EGrimItemNotice> Notices;
	const FDelegateHandle NoticeHandle = Bag->OnNotice.AddLambda([&Notices](UGrimInventoryComponent*, EGrimItemNotice Notice, FName, int32) { Notices.Add(Notice); });
	const double Window = UGrimItemSettings::Get()->SlotDoubleClickSeconds;

	// 한 번 누름 = 고르기만
	Widget->NotifySlotClicked(Meat, 100.0);
	TestEqual(TEXT("한 번 누르면 고른다"), Widget->GetSelectedSlot(), Meat);
	TestEqual(TEXT("한 번 누르면 쓰지 않는다"), Bag->CountOf(MeatId), 3);

	// 창 안에 또 누름 = 사용(서버 경로) + 알림
	Widget->NotifySlotClicked(Meat, 100.0 + Window * 0.5);
	TestEqual(TEXT("더블클릭으로 하나 먹는다"), Bag->CountOf(MeatId), 2);
	TestTrue(TEXT("배고픔이 찼다"), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHungerAttribute()) > 20.f);
	TestTrue(TEXT("먹었다 알림"), Notices.Contains(EGrimItemNotice::Eaten));
	TestEqual(TEXT("쓴 뒤에도 그 칸이 골라져 있다"), Widget->GetSelectedSlot(), Meat);

	// 느린 두 번 = 사용 아님
	Widget->NotifySlotClicked(Meat, 200.0);
	Widget->NotifySlotClicked(Meat, 200.0 + Window * 2.0);
	TestEqual(TEXT("느린 두 번은 쓰지 않는다"), Bag->CountOf(MeatId), 2);

	// 재료 · 빈 칸 = 아무 일 없음(알림도 없다)
	Notices.Reset();
	Widget->NotifySlotClicked(Fur, 300.0);
	Widget->NotifySlotClicked(Fur, 300.1);
	TestEqual(TEXT("재료는 줄지 않는다"), Bag->CountOf(FurId), 3);
	TestEqual(TEXT("재료 더블클릭은 알림도 없다"), Notices.Num(), 0);
	Widget->NotifySlotClicked(Empty, 310.0);
	Widget->NotifySlotClicked(Empty, 310.1);
	TestEqual(TEXT("빈 칸 더블클릭은 알림도 없다"), Notices.Num(), 0);

	// 장비 = 입기(기존 사용 경로)
	if (TestNotNull(TEXT("장비 컴포넌트"), UGrimEquipmentComponent::FindForActor(Player)))
	{
		Widget->NotifySlotClicked(Hood, 400.0);
		Widget->NotifySlotClicked(Hood, 400.1);
		TestEqual(TEXT("장비는 더블클릭으로 입는다"), Bag->CountOf(HoodId), 0);
		TestTrue(TEXT("입었다 알림"), Notices.Contains(EGrimItemNotice::Equipped));
	}

	// 옮기는 중의 누름은 더블클릭이 아니다
	const int32 Target = FirstEmpty();
	Widget->NotifySlotClicked(Meat, 500.0);
	Widget->SetMoveArmed(true);
	Widget->NotifySlotClicked(Target, 500.1);
	TestFalse(TEXT("놓으면 옮기기가 끝난다"), Widget->IsMoveArmed());
	TestEqual(TEXT("놓을 칸으로 옮겼다"), SlotOf(MeatId), Target);
	Widget->NotifySlotClicked(Target, 500.2);
	TestEqual(TEXT("옮긴 직후 또 눌러도 쓰지 않는다"), Bag->CountOf(MeatId), 2);

	Bag->OnNotice.Remove(NoticeHandle);
	return true;
}

// ───── 요리 ─────

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsCookTest, "Grimoire.Items.Cook", WorldFlags)
bool FGrimItemsCookTest::RunTest(const FString& Parameters)
{
	// 모델: 세기 1 = 초당 1, 바람으로 키운 불(세기 3)은 1 + 2 × 0.5 = 2
	TestEqual(TEXT("불 없음"), FGrimCookingModel::GetCookRate(0.f, 0.5f), 0.f);
	TestEqual(TEXT("세기 1"), FGrimCookingModel::GetCookRate(1.f, 0.5f), 1.f);
	TestEqual(TEXT("세기 3"), FGrimCookingModel::GetCookRate(3.f, 0.5f), 2.f);
	float Progress = 0.f;
	TestFalse(TEXT("5초 — 덜 익음"), FGrimCookingModel::Advance(Progress, 1.f, 5.f, 10.f, 0.5f));
	TestTrue(TEXT("세기 3 으로 2.5초 더 — 다 익음"), FGrimCookingModel::Advance(Progress, 3.f, 2.5f, 10.f, 0.5f));

	const FGrimItemDefinition* Raw = UGrimItemSettings::GetDatabase().Find(TEXT("JackalopeMeat"));
	if (!TestNotNull(TEXT("날고기"), Raw))
	{
		return false;
	}
	const float CookSeconds = Raw->Row.CookSeconds;
	const float Step = UGrimItemSettings::Get()->CookCheckInterval;
	const int32 StepsToCook = FMath::CeilToInt(CookSeconds / Step) + 1;

	FItemTestWorld TestWorld;

	// 1) 불붙은 모닥불 곁의 날고기 → 익는다
	AGrimCampfire* Campfire = TestWorld.SpawnLitCampfire(FVector::ZeroVector);
	TestTrue(TEXT("모닥불에 불이 붙었다"), UGrimElementalStatics::GetStateIntensity(Campfire, GrimTags::State_Burning) > 0.f);
	AGrimItemPickup* NearFire = UGrimItemStatics::SpawnPickup(TestWorld.World, TEXT("JackalopeMeat"), 2, FVector(60.f, 0.f, 20.f));
	if (!TestNotNull(TEXT("모닥불 곁 픽업"), NearFire))
	{
		return false;
	}
	NearFire->UpdateCooking(Step);
	TestTrue(TEXT("모닥불 곁은 달궈진다"), NearFire->IsHeated());
	TestTrue(TEXT("진행이 오른다"), NearFire->GetCookProgress() > 0.f);
	for (int32 Index = 0; Index < StepsToCook; ++Index)
	{
		NearFire->UpdateCooking(Step);
	}
	TestEqual(TEXT("구운 고기가 됐다"), NearFire->GetItem().ItemId, FName(TEXT("RoastedJackalopeMeat")));
	TestEqual(TEXT("개수는 그대로"), NearFire->GetItem().Count, 2);
	TestEqual(TEXT("State.Cooked"), NearFire->GetElementalStateIntensity(GrimItemTags::State_Cooked), 1.f);
	TestEqual(TEXT("구운 고기는 더 익지 않는다"), NearFire->GetCookSeconds(), 0.f);

	// 2) 불에서 먼 날고기 → 그대로, 불 마법이 직접 닿으면 그동안 익는다
	AGrimItemPickup* Far = UGrimItemStatics::SpawnPickup(TestWorld.World, TEXT("JackalopeMeat"), 1, FVector(2000.f, 0.f, 20.f));
	if (!TestNotNull(TEXT("먼 픽업"), Far))
	{
		return false;
	}
	Far->UpdateCooking(Step);
	TestFalse(TEXT("불이 없으면 안 달궈진다"), Far->IsHeated());
	TestEqual(TEXT("진행 없음"), Far->GetCookProgress(), 0.f);
	FGrimElementalStimulus Fire;
	Fire.Element = GrimTags::Element_Fire;
	Fire.Intensity = 1.f;
	TestTrue(TEXT("픽업은 속성 자극을 받는다"), UGrimElementalStatics::ApplyStimulusToActor(Far, Fire, nullptr));
	const float DirectSeconds = UGrimItemSettings::Get()->DirectFireHeatSeconds;
	for (float Time = 0.f; Time < DirectSeconds + 2.f * Step; Time += Step)
	{
		Far->UpdateCooking(Step);
	}
	TestFalse(TEXT("직접 불이 끝나면 식는다"), Far->IsHeated());
	TestTrue(TEXT("직접 불만큼 익었다"), FMath::IsNearlyEqual(Far->GetCookProgress(), DirectSeconds, Step + KINDA_SMALL_NUMBER));
	TestEqual(TEXT("아직 날고기"), Far->GetItem().ItemId, FName(TEXT("JackalopeMeat")));

	// 3) 냄비: 재료가 다 들어가고 아래 불이 있으면 끓어 스튜가 냄비 앞에 놓인다
	AGrimCookingPot* Pot = TestWorld.Spawn<AGrimCookingPot>(FVector(0.f, 0.f, 55.f));
	UGrimInventoryComponent* Inventory = TestWorld.MakeInventory();
	Inventory->AddItem(FGrimItemInstance(TEXT("JackalopeMeat"), 2), false);
	Inventory->AddItem(FGrimItemInstance(TEXT("Herb"), 1), false);
	Inventory->AddItem(FGrimItemInstance(TEXT("Salt"), 1), false);
	Inventory->AddItem(FGrimItemInstance(TEXT("Grain"), 3), false);
	Inventory->AddItem(FGrimItemInstance(TEXT("JackalopeFur"), 1), false);
	TestEqual(TEXT("가방 칸 수 = 설정"), Inventory->GetSlotCount(), UGrimItemSettings::Get()->PlayerSlotCount);

	TestTrue(TEXT("가방에서 재료를 넣는다"), Inventory->InteractWithPot(Pot, false));
	TestEqual(TEXT("고기 하나 남음"), Inventory->CountOf(TEXT("JackalopeMeat")), 1);
	TestEqual(TEXT("곡물 둘 남음"), Inventory->CountOf(TEXT("Grain")), 2);
	TestEqual(TEXT("털은 그대로(레시피에 없음)"), Inventory->CountOf(TEXT("JackalopeFur")), 1);
	TestEqual(TEXT("허브는 들어갔다"), Inventory->CountOf(TEXT("Herb")), 0);
	const FGrimRecipeDefinition* Recipe = Pot->GetMatchingRecipe();
	if (!TestNotNull(TEXT("냄비 내용물이 스튜 레시피와 맞는다"), Recipe))
	{
		return false;
	}
	TestEqual(TEXT("더 넣을 것이 없다 — 끓기 전이면 꺼낸다"), Pot->AddIngredientsFrom(Inventory), 0);

	const int32 PotSteps = FMath::CeilToInt(Recipe->Row.CookSeconds / Step) + 1;
	Pot->UpdateCooking(Step);
	TestTrue(TEXT("아래 모닥불로 달궈진다"), Pot->IsHeated());
	TestEqual(TEXT("끓는 중엔 꺼내지 못한다"), Pot->TakeBackInto(Inventory), 0);
	for (int32 Index = 0; Index < PotSteps; ++Index)
	{
		Pot->UpdateCooking(Step);
	}
	TestEqual(TEXT("다 끓으면 내용물이 사라진다"), Pot->GetContents().Num(), 0);
	TestEqual(TEXT("스튜 하나가 냄비 앞에"), TestWorld.CountPickups(TEXT("Stew")), 1);

	// 4) 불이 없는 냄비는 끓지 않고, 꺼낼 수 있다
	AGrimCookingPot* ColdPot = TestWorld.Spawn<AGrimCookingPot>(FVector(5000.f, 0.f, 0.f));
	Inventory->AddItem(FGrimItemInstance(TEXT("Herb"), 1), false);
	Inventory->AddItem(FGrimItemInstance(TEXT("Salt"), 1), false);
	TestTrue(TEXT("찬 냄비에도 넣는다"), ColdPot->AddIngredientsFrom(Inventory) > 0);
	ColdPot->UpdateCooking(Step);
	TestFalse(TEXT("불이 없다"), ColdPot->IsHeated());
	TestEqual(TEXT("진행 없음"), ColdPot->GetProgress(), 0.f);
	TestTrue(TEXT("꺼낸다"), ColdPot->TakeBackInto(Inventory) > 0);
	TestEqual(TEXT("냄비가 비었다"), ColdPot->GetContents().Num(), 0);

	// 안내 글
	TestTrue(TEXT("냄비 안내에 레시피 이름"), UGrimInventoryWidget::DescribePot(Pot).Contains(TEXT("고기 스튜")));
	TestTrue(TEXT("픽업 안내에 아이템 이름"), UGrimInventoryWidget::DescribePickup(Far).Contains(TEXT("재칼로프 고기")));
	return true;
}

// ───── 연금 솥 (Q231) ─────

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsCauldronTest, "Grimoire.Items.Cauldron", WorldFlags)
bool FGrimItemsCauldronTest::RunTest(const FString& Parameters)
{
	const UGrimItemSettings* Settings = UGrimItemSettings::Get();
	const float Step = Settings->CookCheckInterval;
	FItemTestWorld TestWorld;

	// 불붙은 모닥불 위 솥
	TestWorld.SpawnLitCampfire(FVector::ZeroVector);
	AGrimCauldron* Cauldron = TestWorld.Spawn<AGrimCauldron>(FVector(0.f, 0.f, 55.f));
	if (!TestNotNull(TEXT("연금 솥"), Cauldron))
	{
		return false;
	}
	TestEqual(TEXT("레시피 표의 Station = Cauldron"), Cauldron->GetStationId(), FName(TEXT("Cauldron")));
	TestEqual(TEXT("완성 이벤트는 연금 쪽"), Cauldron->GetCompletedEvent(), GrimItemEvents::AlchemyCompleted);
	TestEqual(TEXT("넣기 이벤트는 연금 쪽"), Cauldron->GetIngredientsAddedEvent(), GrimItemEvents::AlchemyIngredientsAdded);
	TestFalse(TEXT("처음엔 물이 없다"), Cauldron->HasWater());
	TestTrue(TEXT("빈 솥 안내: 물이 없다"), UGrimInventoryWidget::DescribePot(Cauldron).Contains(TEXT("물이 없다")));
	TestTrue(TEXT("안내에 「연금 솥」"), UGrimInventoryWidget::DescribePot(Cauldron).Contains(TEXT("연금 솥")));

	// 가방으로 다 채워지는 레시피를 먼저 고른다: 표 순서로는 회복 물약(허브 2 · 마나초 1)이 먼저지만 마나초가 없다 → 해독 물약
	UGrimInventoryComponent* Inventory = TestWorld.MakeInventory();
	Inventory->AddItem(FGrimItemInstance(TEXT("Herb"), 1), false);
	Inventory->AddItem(FGrimItemInstance(TEXT("Waterweed"), 2), false);
	TestTrue(TEXT("가방에서 약초를 넣는다"), Inventory->InteractWithPot(Cauldron, false));
	const FGrimRecipeDefinition* Recipe = Cauldron->GetMatchingRecipe();
	if (!TestNotNull(TEXT("내용물이 레시피와 맞는다"), Recipe))
	{
		return false;
	}
	TestEqual(TEXT("다 채워지는 해독 물약을 골랐다"), Recipe->Row.Output, FName(TEXT("AntidotePotion")));
	TestEqual(TEXT("가방이 비었다"), Inventory->CountOf(TEXT("Herb")) + Inventory->CountOf(TEXT("Waterweed")), 0);

	// 물이 없으면 불이 있어도 끓지 않는다
	for (int32 Index = 0; Index < 6; ++Index)
	{
		Cauldron->UpdateCooking(Step);
	}
	TestTrue(TEXT("아래 불로 달궈진다"), Cauldron->IsHeated());
	TestEqual(TEXT("물이 없으면 진행 없음"), Cauldron->GetProgress(), 0.f);
	TestTrue(TEXT("안내: 물이 없다"), UGrimInventoryWidget::DescribePot(Cauldron).Contains(TEXT("물이 없다")));

	// 물 마법(물 자극) → State.Wet → 물이 찬다
	FGrimElementalStimulus Water;
	Water.Element = GrimTags::Element_Water;
	Water.Intensity = 1.f;
	TestTrue(TEXT("솥은 속성 자극을 받는다"), UGrimElementalStatics::ApplyStimulusToActor(Cauldron, Water, nullptr));
	TestTrue(TEXT("젖었다"), UGrimElementalStatics::GetStateIntensity(Cauldron, GrimTags::State_Wet) >= Settings->CauldronFillMinWet);
	TestTrue(TEXT("물이 찼다"), Cauldron->HasWater());
	TestEqual(TEXT("달이기 횟수 = 설정"), Cauldron->GetWaterCharges(), Settings->CauldronBrewsPerFill);
	TestFalse(TEXT("물이 차면 「물이 없다」 안내가 사라진다"), UGrimInventoryWidget::DescribePot(Cauldron).Contains(TEXT("물이 없다")));

	// 세이브 왕복(내용물 · 물)
	{
		TArray<uint8> Bytes;
		FMemoryWriter Writer(Bytes);
		Cauldron->WriteSaveData(Writer);
		AGrimCauldron* Loaded = TestWorld.Spawn<AGrimCauldron>(FVector(9000.f, 0.f, 0.f));
		FMemoryReader Reader(Bytes);
		Loaded->ReadSaveData(Reader, Loaded->GetSaveVersion());
		TestFalse(TEXT("세이브 읽기 오류 없음"), Reader.IsError());
		TestEqual(TEXT("세이브: 내용물"), Loaded->GetContents().Num(), Cauldron->GetContents().Num());
		TestEqual(TEXT("세이브: 물"), Loaded->GetWaterCharges(), Cauldron->GetWaterCharges());
		TestTrue(TEXT("세이브 ID 는 Cauldron."), Loaded->GetSaveId().ToString().StartsWith(TEXT("Cauldron.")));
		Loaded->Destroy();
	}

	// 다 달이면 물약이 솥 앞에, 물은 한 번 몫을 쓴다
	const int32 Steps = FMath::CeilToInt(Recipe->Row.CookSeconds / Step) + 1;
	for (int32 Index = 0; Index < Steps; ++Index)
	{
		Cauldron->UpdateCooking(Step);
	}
	TestEqual(TEXT("다 달이면 내용물이 사라진다"), Cauldron->GetContents().Num(), 0);
	TestEqual(TEXT("해독 물약 하나가 솥 앞에"), TestWorld.CountPickups(TEXT("AntidotePotion")), 1);
	TestEqual(TEXT("물 한 번 몫을 썼다"), Cauldron->GetWaterCharges(), Settings->CauldronBrewsPerFill - 1);
	if (!Cauldron->HasWater())
	{
		TestEqual(TEXT("물을 다 쓰면 젖음도 지운다"), UGrimElementalStatics::GetStateIntensity(Cauldron, GrimTags::State_Wet), 0.f);
	}

	// 불이 없는 솥은 물이 있어도 끓지 않는다 — 꺼낼 수 있다
	AGrimCauldron* Cold = TestWorld.Spawn<AGrimCauldron>(FVector(5000.f, 0.f, 0.f));
	Cold->FillWater();
	Inventory->AddItem(FGrimItemInstance(TEXT("Herb"), 2), false);
	Inventory->AddItem(FGrimItemInstance(TEXT("Managrass"), 1), false);
	TestTrue(TEXT("찬 솥에도 넣는다"), Cold->AddIngredientsFrom(Inventory) > 0);
	const FGrimRecipeDefinition* Healing = Cold->GetMatchingRecipe();
	TestTrue(TEXT("허브 2 · 마나초 1 = 회복 물약"), Healing && Healing->Row.Output == FName(TEXT("HealingPotion")));
	Cold->UpdateCooking(Step);
	TestFalse(TEXT("불이 없다"), Cold->IsHeated());
	TestEqual(TEXT("진행 없음"), Cold->GetProgress(), 0.f);
	TestTrue(TEXT("꺼낸다"), Cold->TakeBackInto(Inventory) > 0);

	// 냄비는 그대로(물 없이 끓고, 요리 이벤트)
	AGrimCookingPot* Pot = TestWorld.Spawn<AGrimCookingPot>(FVector(7000.f, 0.f, 0.f));
	TestEqual(TEXT("냄비 완성 이벤트는 요리 쪽"), Pot->GetCompletedEvent(), GrimItemEvents::CookingCompleted);
	TestTrue(TEXT("냄비 안내엔 물 이야기가 없다"), !UGrimInventoryWidget::DescribePot(Pot).Contains(TEXT("물이 없다")) && UGrimInventoryWidget::DescribePot(Pot).Contains(TEXT("냄비")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsPotionTest, "Grimoire.Items.Potion", WorldFlags)
bool FGrimItemsPotionTest::RunTest(const FString& Parameters)
{
	FItemTestWorld TestWorld;
	AGrimPlayerState* Player = TestWorld.World->SpawnActor<AGrimPlayerState>();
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
	UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(Player);
	if (!TestNotNull(TEXT("가방"), Bag))
	{
		return false;
	}
	const FGrimItemDatabase& Database = UGrimItemSettings::GetDatabase();
	const FGrimItemDefinition* Healing = Database.Find(TEXT("HealingPotion"));
	const FGrimItemDefinition* Warmth = Database.Find(TEXT("WarmthPotion"));
	const FGrimItemDefinition* Antidote = Database.Find(TEXT("AntidotePotion"));
	if (!TestNotNull(TEXT("회복 물약"), Healing) || !TestNotNull(TEXT("체온 물약"), Warmth) || !TestNotNull(TEXT("해독 물약"), Antidote))
	{
		return false;
	}
	const auto Drink = [Bag](FName ItemId)
	{
		const int32 SlotIndex = Bag->GetSlots().IndexOfByPredicate([ItemId](const FGrimItemInstance& Slot) { return Slot.ItemId == ItemId; });
		return SlotIndex == INDEX_NONE ? EGrimItemUseResult::Invalid : Bag->UseItem(SlotIndex);
	};
	TArray<EGrimItemNotice> Notices;
	const FDelegateHandle NoticeHandle = Bag->OnNotice.AddLambda([&Notices](UGrimInventoryComponent*, EGrimItemNotice Notice, FName, int32) { Notices.Add(Notice); });

	// 회복: HP + 표의 값, 최대 HP 를 넘지 않는다. 배고픔은 그대로
	const FGameplayAttribute Health = UGrimVitalAttributeSet::GetHealthAttribute();
	const FGameplayAttribute Hunger = UGrimVitalAttributeSet::GetHungerAttribute();
	ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetMaxHealthAttribute(), 100.f);
	ASC->SetNumericAttributeBase(Health, 30.f);
	ASC->SetNumericAttributeBase(Hunger, 50.f);
	Bag->AddItem(FGrimItemInstance(Healing->Id, 2), false);
	TestTrue(TEXT("회복 물약을 마신다"), Drink(Healing->Id) == EGrimItemUseResult::Eaten);
	TestEqual(TEXT("HP 30 + 회복"), ASC->GetNumericAttribute(Health), FMath::Min(100.f, 30.f + Healing->Row.HealthRestore));
	TestEqual(TEXT("물약은 배고픔을 채우지 않는다"), ASC->GetNumericAttribute(Hunger), 50.f);
	TestEqual(TEXT("하나 줄었다"), Bag->CountOf(Healing->Id), 1);
	TestTrue(TEXT("마셨다 알림"), Notices.Contains(EGrimItemNotice::Drank));
	ASC->SetNumericAttributeBase(Health, 95.f);
	Drink(Healing->Id);
	TestEqual(TEXT("HP 는 최대를 넘지 않는다"), ASC->GetNumericAttribute(Health), 100.f);
	TestFalse(TEXT("회복 물약엔 버프가 없다"), ASC->HasMatchingGameplayTag(GrimItemTags::Status_Buff_Food));

	// 체온: 추위 · 더위 저항 버프
	const float ColdBefore = ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetColdResistAttribute());
	const float HeatBefore = ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHeatResistAttribute());
	const float DiseaseBefore = ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetDiseaseResistAttribute());
	Bag->AddItem(FGrimItemInstance(Warmth->Id, 1), false);
	Drink(Warmth->Id);
	TestTrue(TEXT("체온 물약 버프 태그"), ASC->HasMatchingGameplayTag(GrimItemTags::Status_Buff_Food));
	TestEqual(TEXT("추위 저항 + 표의 값"), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetColdResistAttribute()), ColdBefore + Warmth->Row.BuffColdResist);
	TestEqual(TEXT("더위 저항 + 표의 값"), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHeatResistAttribute()), HeatBefore + Warmth->Row.BuffHeatResist);

	// 해독: 걸린 질병이 낫고 질병 저항 버프(체온 버프와는 바꿔 건다)
	UGrimSurvivalComponent* Survival = Player->GetSurvival();
	if (TestNotNull(TEXT("생존 컴포넌트"), Survival))
	{
		Survival->ApplyDisease(EGrimDisease::Stomach);
		TestTrue(TEXT("배탈에 걸렸다"), ASC->HasMatchingGameplayTag(GrimSurvivalTags::Status_Sick));
		Bag->AddItem(FGrimItemInstance(Antidote->Id, 1), false);
		Drink(Antidote->Id);
		TestFalse(TEXT("해독 물약으로 나았다"), ASC->HasMatchingGameplayTag(GrimSurvivalTags::Status_Sick));
		TestEqual(TEXT("질병 저항 + 표의 값"), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetDiseaseResistAttribute()), DiseaseBefore + Antidote->Row.BuffDiseaseResist);
		TestEqual(TEXT("버프는 하나 — 체온 물약의 추위 저항이 빠졌다"), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetColdResistAttribute()), ColdBefore);

		// 쓰러지면 못 마신다
		Bag->AddItem(FGrimItemInstance(Healing->Id, 1), false);
		// 쓰러짐 = Status.Downed 태그(IsDowned) — 테스트 월드엔 생존 틱이 없어 태그를 직접 붙인다
		ASC->AddLooseGameplayTag(GrimSurvivalTags::Status_Downed);
		TestTrue(TEXT("쓰러졌다"), Survival->IsDowned());
		TestTrue(TEXT("쓰러지면 물약을 못 마신다"), Drink(Healing->Id) == EGrimItemUseResult::CannotUse);
		TestEqual(TEXT("쓰지 않았다"), Bag->CountOf(Healing->Id), 1);
		ASC->RemoveLooseGameplayTag(GrimSurvivalTags::Status_Downed);
	}
	Bag->OnNotice.Remove(NoticeHandle);
	return true;
}

// ───── 가방 컴포넌트: 줍기 · 버리기 · 세이브 왕복 ─────

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsInventoryTest, "Grimoire.Items.Inventory", WorldFlags)
bool FGrimItemsInventoryTest::RunTest(const FString& Parameters)
{
	FItemTestWorld TestWorld;
	UGrimInventoryComponent* Inventory = TestWorld.MakeInventory();

	TestEqual(TEXT("모르는 아이템은 못 넣는다"), Inventory->AddItem(FGrimItemInstance(TEXT("NoSuchItem"), 1)), 0);
	TestEqual(TEXT("털 25(쌓기 20)"), Inventory->AddItem(FGrimItemInstance(TEXT("JackalopeFur"), 25)), 25);
	TestEqual(TEXT("두 칸에"), Inventory->GetSlots()[0].Count + Inventory->GetSlots()[1].Count, 25);
	TestTrue(TEXT("칸 옮기기"), Inventory->MoveItem(1, 5));
	TestEqual(TEXT("칸 5 = 5"), Inventory->GetSlots()[5].Count, 5);

	// 픽업을 줍는다(거리 검사 없이 — 폰이 없다)
	AGrimItemPickup* Pickup = UGrimItemStatics::SpawnPickup(TestWorld.World, TEXT("Herb"), 3, FVector(100.f, 0.f, 0.f));
	if (!TestNotNull(TEXT("픽업"), Pickup))
	{
		return false;
	}
	TestEqual(TEXT("셋을 주웠다"), Inventory->PickUp(Pickup, false), 3);
	TestTrue(TEXT("다 주우면 픽업이 사라진다"), !IsValid(Pickup) || Pickup->IsActorBeingDestroyed());
	TestEqual(TEXT("허브 3"), Inventory->CountOf(TEXT("Herb")), 3);
	TestEqual(TEXT("모르는 아이템은 픽업이 안 생긴다"), UGrimItemStatics::SpawnPickup(TestWorld.World, TEXT("NoSuchItem"), 1, FVector::ZeroVector), static_cast<AGrimItemPickup*>(nullptr));

	// 세이브 왕복
	FGrimItemInstance Worn(TEXT("Salt"), 2);
	Worn.Durability = 0.75f;
	Worn.Enchantments = { TEXT("Ench.Test") };
	Inventory->AddItem(Worn, false);
	TArray<uint8> Bytes;
	{
		FMemoryWriter Writer(Bytes, true);
		Inventory->WriteSaveData(Writer);
	}
	UGrimInventoryComponent* Loaded = TestWorld.MakeInventory();
	Loaded->AddItem(FGrimItemInstance(TEXT("Stew"), 1), false); // 읽으면 덮어쓴다
	{
		FMemoryReader Reader(Bytes, true);
		Loaded->ReadSaveData(Reader, Loaded->GetSaveVersion());
		TestFalse(TEXT("다 읽음"), Reader.IsError());
	}
	TestTrue(TEXT("칸 그대로"), Loaded->GetSlots() == Inventory->GetSlots());
	TestEqual(TEXT("스튜는 없다(덮어씀)"), Loaded->CountOf(TEXT("Stew")), 0);
	const FGrimItemInstance* LoadedWorn = Loaded->GetSlots().FindByPredicate([](const FGrimItemInstance& Slot) { return Slot.ItemId == FName(TEXT("Salt")); });
	TestTrue(TEXT("내구도 · 인챈트 자리도 저장된다(M4)"), LoadedWorn && LoadedWorn->Durability == 0.75f && LoadedWorn->Enchantments.Num() == 1);
	TestEqual(TEXT("SaveId"), Inventory->GetSaveId(), FName(TEXT("Items.Inventory")));
	TestTrue(TEXT("플레이어 몫"), Inventory->GetSaveScope() == EGrimSaveScope::Player);

	// 표에 없는 아이템 · 칸 수보다 많은 세이브
	TArray<uint8> Odd;
	{
		FMemoryWriter Writer(Odd, true);
		int32 Num = UGrimItemSettings::Get()->PlayerSlotCount + 1;
		Writer << Num;
		for (int32 Index = 0; Index < Num; ++Index)
		{
			FGrimItemInstance Slot;
			if (Index == 0)
			{
				Slot = FGrimItemInstance(TEXT("RemovedItem"), 1);
			}
			else if (Index == Num - 1)
			{
				Slot = FGrimItemInstance(TEXT("Grain"), 4); // 넘친 칸 — 빈 칸(0)에 들어간다
			}
			Slot.Serialize(Writer);
		}
	}
	UGrimInventoryComponent* OddInventory = TestWorld.MakeInventory();
	{
		FMemoryReader Reader(Odd, true);
		OddInventory->ReadSaveData(Reader, 1);
	}
	TestEqual(TEXT("표에 없는 것은 버린다"), OddInventory->CountOf(TEXT("RemovedItem")), 0);
	TestEqual(TEXT("넘친 칸은 빈 칸으로"), OddInventory->CountOf(TEXT("Grain")), 4);

	// 픽업 세이브
	AGrimItemPickup* Meat = UGrimItemStatics::SpawnPickup(TestWorld.World, TEXT("JackalopeMeat"), 2, FVector(4000.f, 0.f, 0.f));
	if (TestNotNull(TEXT("고기 픽업"), Meat))
	{
		FGrimElementalStimulus Fire;
		Fire.Element = GrimTags::Element_Fire;
		Fire.Intensity = 1.f;
		Meat->ApplyElementalStimulus(Fire, nullptr);
		Meat->UpdateCooking(1.f);
		TArray<uint8> PickupBytes;
		{
			FMemoryWriter Writer(PickupBytes, true);
			Meat->WriteSaveData(Writer);
		}
		AGrimItemPickup* Copy = UGrimItemStatics::SpawnPickup(TestWorld.World, TEXT("Herb"), 1, FVector(4500.f, 0.f, 0.f));
		FMemoryReader Reader(PickupBytes, true);
		Copy->ReadSaveData(Reader, 1);
		TestTrue(TEXT("픽업 아이템 · 요리 진행이 이어진다"), Copy->GetItem() == Meat->GetItem() && FMath::IsNearlyEqual(Copy->GetCookProgress(), Meat->GetCookProgress()));
	}
	return true;
}

// ───── 저절로 줍기 (Q151) ─────

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsAutoPickupTest, "Grimoire.Items.AutoPickup", WorldFlags)
bool FGrimItemsAutoPickupTest::RunTest(const FString& Parameters)
{
	const UGrimItemSettings* Settings = UGrimItemSettings::Get();
	TestTrue(TEXT("저절로 줍기 켜짐(ini)"), Settings->bAutoPickup);
	TestEqual(TEXT("반경 2 m"), Settings->AutoPickupRadius, 200.f);
	TestEqual(TEXT("친 사람 우선 10초"), Settings->OwnerPriorityWindow, 10.f);
	TestEqual(TEXT("버린 사람 3초"), Settings->DropAutoPickupDelay, 3.f);
	const AGrimItemPickup* PickupCDO = GetDefault<AGrimItemPickup>();
	TestFalse(TEXT("픽업은 겹침 이벤트를 쓰지 않는다(거리 검사)"), PickupCDO->GetRootComponent() && PickupCDO->GetRootComponent()->IsA<UPrimitiveComponent>()
		&& Cast<UPrimitiveComponent>(PickupCDO->GetRootComponent())->GetGenerateOverlapEvents());

	FItemTestWorld TestWorld;
	UWorld* World = TestWorld.World;
	AGameStateBase* GameState = World->SpawnActor<AGameStateBase>();
	World->SetGameState(GameState);
	auto MakePlayer = [&](const FVector& Location) -> APawn*
	{
		AGrimPlayerState* PlayerState = World->SpawnActor<AGrimPlayerState>();
		ADefaultPawn* Pawn = TestWorld.Spawn<ADefaultPawn>(Location);
		if (PlayerState && Pawn)
		{
			Pawn->SetPlayerState(PlayerState);
		}
		return Pawn;
	};
	APawn* PawnA = MakePlayer(FVector(0.f, 0.f, 0.f));
	APawn* PawnB = MakePlayer(FVector(150.f, 0.f, 0.f));
	UGrimItemSubsystem* Items = World->GetSubsystem<UGrimItemSubsystem>();
	UGrimInventoryComponent* BagA = UGrimInventoryComponent::FindForActor(PawnA);
	UGrimInventoryComponent* BagB = UGrimInventoryComponent::FindForActor(PawnB);
	if (!TestNotNull(TEXT("서브시스템"), Items) || !TestNotNull(TEXT("가방 A"), BagA) || !TestNotNull(TEXT("가방 B"), BagB)
		|| !TestEqual(TEXT("게임 상태에 둘"), GameState->PlayerArray.Num(), 2))
	{
		return false;
	}

	// 가까이 · 막 떨어진 것은 잠깐 뒤 · 둘이면 더 가까운 사람
	AGrimItemPickup* Herb = UGrimItemStatics::SpawnPickup(World, TEXT("Herb"), 3, FVector(120.f, 0.f, 0.f));
	if (!TestNotNull(TEXT("허브 픽업"), Herb))
	{
		return false;
	}
	TestEqual(TEXT("픽업이 서브시스템에 등록"), Items->GetRegisteredPickupCount(), 1);
	TestEqual(TEXT("막 떨어진 것은 아직(0.6초)"), Items->RunAutoPickup(), 0);
	Herb->AdvanceClockForTest(1.f);
	TestEqual(TEXT("0.6초 뒤 하나 줍는다"), Items->RunAutoPickup(), 1);
	TestEqual(TEXT("더 가까운 B 가 가졌다"), BagB->CountOf(TEXT("Herb")), 3);
	TestEqual(TEXT("A 는 못 가졌다"), BagA->CountOf(TEXT("Herb")), 0);
	TestEqual(TEXT("다 주우면 땅에 없다"), TestWorld.CountPickups(TEXT("Herb")), 0);

	// 멀면 그대로
	AGrimItemPickup* Far = UGrimItemStatics::SpawnPickup(World, TEXT("Salt"), 1, FVector(1000.f, 0.f, 0.f));
	Far->AdvanceClockForTest(5.f);
	TestEqual(TEXT("2 m 밖은 줍지 않는다"), Items->RunAutoPickup(), 0);
	TestEqual(TEXT("멀리 있는 것은 땅에 남는다"), TestWorld.CountPickups(TEXT("Salt")), 1);

	// 마스코트 자리: 거리와 상관없이 「누구 가방에」만 정해 같은 줍기
	TestEqual(TEXT("CollectPickup — 멀어도 주인 가방에"), Items->CollectPickup(Far, PawnA), 1);
	TestEqual(TEXT("A 소금 1"), BagA->CountOf(TEXT("Salt")), 1);

	// 버린 사람은 잠깐 다시 줍지 않는다
	PawnB->SetActorLocation(FVector(5000.f, 0.f, 0.f));
	AGrimItemPickup* Dropped = UGrimItemStatics::SpawnPickup(World, TEXT("Grain"), 2, FVector(50.f, 0.f, 0.f));
	Dropped->BlockAutoPickupFor(PawnA, Settings->DropAutoPickupDelay);
	Dropped->AdvanceClockForTest(1.f);
	TestEqual(TEXT("버린 사람은 3초 동안 안 줍는다"), Items->RunAutoPickup(), 0);
	Dropped->AdvanceClockForTest(Settings->DropAutoPickupDelay);
	TestEqual(TEXT("3초 지나면 줍는다"), Items->RunAutoPickup(), 1);
	TestEqual(TEXT("A 곡물 2"), BagA->CountOf(TEXT("Grain")), 2);

	// 친 사람 우선권(공격 채집) — F 줍기도 같은 규칙
	AGrimItemPickup* Owned = UGrimItemStatics::SpawnPickup(World, TEXT("Wood"), 1, FVector(30.f, 0.f, 0.f));
	Owned->SetOwnerPriority(TEXT("Someone"), Settings->OwnerPriorityWindow);
	Owned->AdvanceClockForTest(1.f);
	TestTrue(TEXT("우선권 주인은 된다"), Owned->IsPriorityAllowed(TEXT("Someone")));
	TestFalse(TEXT("남은 10초 동안 안 된다"), Owned->IsPriorityAllowed(TEXT("Other")));
	TestEqual(TEXT("남이 친 것은 10초 동안 저절로 안 줍는다"), Items->RunAutoPickup(), 0);
	TestEqual(TEXT("F 줍기도 10초 동안 안 된다"), BagA->PickUp(Owned, false), 0);
	Owned->AdvanceClockForTest(Settings->OwnerPriorityWindow);
	TestTrue(TEXT("10초 뒤엔 누구나"), Owned->IsPriorityAllowed(TEXT("Other")));
	TestEqual(TEXT("10초 뒤 줍는다"), Items->RunAutoPickup(), 1);

	// 가방이 차면 땅에 남고 「가방이 찼다」는 한 번만
	for (int32 i = 0; i < BagA->GetSlotCount(); ++i)
	{
		BagA->AddItem(FGrimItemInstance(TEXT("FurHood"), 1), false);
	}
	TArray<EGrimItemNotice> Notices;
	const FDelegateHandle NoticeHandle = BagA->OnNotice.AddLambda([&Notices](UGrimInventoryComponent*, EGrimItemNotice Notice, FName, int32) { Notices.Add(Notice); });
	AGrimItemPickup* NoRoom = UGrimItemStatics::SpawnPickup(World, TEXT("Herb"), 1, FVector(20.f, 0.f, 0.f));
	NoRoom->AdvanceClockForTest(1.f);
	TestEqual(TEXT("가방이 차면 못 줍는다"), Items->RunAutoPickup(), 0);
	TestEqual(TEXT("또 봐도"), Items->RunAutoPickup(), 0);
	TestEqual(TEXT("땅에 남는다"), TestWorld.CountPickups(TEXT("Herb")), 1);
	TestEqual(TEXT("「가방이 찼다」 한 번만"), Notices.FilterByPredicate([](EGrimItemNotice N) { return N == EGrimItemNotice::BagFull; }).Num(), 1);
	BagA->OnNotice.Remove(NoticeHandle);
	BagA->RemoveItem(TEXT("FurHood"), 1);
	TestEqual(TEXT("자리가 나면 다시 다가간 것으로 줍는다"), Items->RunAutoPickup(), 1);
	return true;
}

// ───── 안 주운 것은 게임 하루 뒤 사라짐 (Q284) ─────

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsPickupExpireTest, "Grimoire.Items.PickupExpire", WorldFlags)
bool FGrimItemsPickupExpireTest::RunTest(const FString& Parameters)
{
	const UGrimItemSettings* Settings = UGrimItemSettings::Get();
	TestEqual(TEXT("게임 하루(ini)"), Settings->PickupLifetimeGameDays, 1.f);
	TestEqual(TEXT("5초마다 본다(ini)"), Settings->PickupExpireCheckInterval, 5.f);
	TestEqual(TEXT("세이브 v2(사라질 날)"), GetDefault<AGrimItemPickup>()->GetSaveVersion(), 2);

	FItemTestWorld TestWorld;
	UWorld* World = TestWorld.World;
	UGrimItemSubsystem* Items = World->GetSubsystem<UGrimItemSubsystem>();
	if (!TestNotNull(TEXT("서브시스템"), Items))
	{
		return false;
	}
	const double Today = AGrimItemPickup::GetGameDayNow(World);
	AGrimItemPickup* Herb = UGrimItemStatics::SpawnPickup(World, TEXT("Herb"), 2, FVector(100.f, 0.f, 0.f));
	if (!TestNotNull(TEXT("허브 픽업"), Herb))
	{
		return false;
	}
	TestEqual(TEXT("사라질 날 = 오늘 + 1"), Herb->GetExpireDay(), Today + 1.0, 0.001);

	// 세이브: v2 는 사라질 날 그대로(서버를 다시 켜도 이어진다)
	TArray<uint8> Bytes;
	{
		FMemoryWriter Writer(Bytes);
		Herb->WriteSaveData(Writer);
	}
	AGrimItemPickup* Restored = UGrimItemStatics::SpawnPickup(World, TEXT("Salt"), 1, FVector(300.f, 0.f, 0.f));
	{
		FMemoryReader Reader(Bytes);
		Restored->ReadSaveData(Reader, 2);
	}
	TestEqual(TEXT("v2 를 읽으면 아이템"), Restored->GetItem().ItemId, FName(TEXT("Herb")));
	TestEqual(TEXT("v2 를 읽으면 사라질 날 그대로"), Restored->GetExpireDay(), Herb->GetExpireDay(), 0.001);

	// 저장한 날이 다른 기록(나흘 남음)
	TArray<uint8> Later;
	{
		FMemoryWriter Writer(Later);
		FGrimItemInstance Item(TEXT("Salt"), 3);
		Item.Serialize(Writer);
		float Progress = 0.f;
		Writer << Progress;
		double Day = Today + 5.0;
		Writer << Day;
	}
	AGrimItemPickup* Long = UGrimItemStatics::SpawnPickup(World, TEXT("Salt"), 1, FVector(500.f, 0.f, 0.f));
	{
		FMemoryReader Reader(Later);
		Long->ReadSaveData(Reader, 2);
	}
	TestEqual(TEXT("저장한 사라질 날"), Long->GetExpireDay(), Today + 5.0, 0.001);

	// v1(사라질 날 없음)은 지금부터 하루
	TArray<uint8> Old;
	{
		FMemoryWriter Writer(Old);
		FGrimItemInstance Item(TEXT("Wood"), 1);
		Item.Serialize(Writer);
		float Progress = 0.f;
		Writer << Progress;
	}
	AGrimItemPickup* FromV1 = UGrimItemStatics::SpawnPickup(World, TEXT("Salt"), 1, FVector(700.f, 0.f, 0.f));
	{
		FMemoryReader Reader(Old);
		FromV1->ReadSaveData(Reader, 1);
	}
	TestEqual(TEXT("v1 을 읽으면 지금부터 하루"), FromV1->GetExpireDay(), Today + 1.0, 0.01);

	TestEqual(TEXT("반나절엔 그대로"), Items->ExpireDuePickups(Today + 0.5), 0);
	TestEqual(TEXT("반나절엔 땅에 허브"), TestWorld.CountPickups(TEXT("Herb")), 4);
	TestEqual(TEXT("하루가 지나면 셋이 사라진다(허브 · 되읽은 허브 · v1)"), Items->ExpireDuePickups(Today + 1.01), 3);
	TestEqual(TEXT("허브 없음"), TestWorld.CountPickups(TEXT("Herb")), 0);
	TestEqual(TEXT("나흘 남은 소금은 남는다"), TestWorld.CountPickups(TEXT("Salt")), 3);
	TestEqual(TEXT("닷새 뒤 사라진다"), Items->ExpireDuePickups(Today + 5.01), 1);
	TestEqual(TEXT("땅이 비었다"), TestWorld.CountPickups(TEXT("Salt")), 0);
	return true;
}

// ───── 생물 전리품 우선권 (Q280) ─────

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimItemsLootPriorityTest, "Grimoire.Items.LootPriority", WorldFlags)
bool FGrimItemsLootPriorityTest::RunTest(const FString& Parameters)
{
	UGrimCreatureSpecies* Species = UGrimCreatureSettings::Get()->FindSpecies(TEXT("Jackalope"));
	if (!TestNotNull(TEXT("재칼로프 에셋"), Species))
	{
		return false;
	}
	FItemTestWorld TestWorld;
	UWorld* World = TestWorld.World;
	AGameStateBase* GameState = World->SpawnActor<AGameStateBase>();
	World->SetGameState(GameState);
	AGrimPlayerState* Hunter = World->SpawnActor<AGrimPlayerState>();
	ADefaultPawn* HunterPawn = TestWorld.Spawn<ADefaultPawn>(FVector(3000.f, 0.f, 0.f));
	if (!TestNotNull(TEXT("사냥꾼"), Hunter) || !TestNotNull(TEXT("사냥꾼 폰"), HunterPawn))
	{
		return false;
	}
	HunterPawn->SetPlayerState(Hunter);
	// 키(PlayerId)는 컨트롤러가 있어야 정해진다 — 로컬 플레이어 · 연결이 없는 시험 컨트롤러는 이름으로(「Name-Hunter」)
	Hunter->SetPlayerName(TEXT("Hunter"));
	APlayerController* HunterController = World->SpawnActor<APlayerController>();
	if (!TestNotNull(TEXT("사냥꾼 컨트롤러"), HunterController))
	{
		return false;
	}
	HunterController->PlayerState = Hunter;
	Hunter->SetOwner(HunterController);
	const FString HunterKey = FGrimPlayerIdentity::ResolveServerSide(Hunter);
	TestFalse(TEXT("사냥꾼 키"), HunterKey.IsEmpty());

	// 전리품이 나올 때까지(확률) 몇 마리 — 죽인 이가 플레이어 폰
	auto KillAndCollectKeys = [&](AActor* Killer, const FVector& Where, TArray<FString>& OutKeys) -> bool
	{
		for (int32 Seed = 1; Seed <= 8; ++Seed)
		{
			const FGrimCreatureInstance Instance = GrimCreatureMath::RollInstance(*Species, 4200 + Seed, UGrimCreatureSettings::Get()->Roll);
			AGrimCreature* Prey = AGrimCreature::SpawnCreature(World, Species, Instance, Where + FVector(0.f, Seed * 400.f, 0.f), 0.f);
			if (!Prey)
			{
				continue;
			}
			TArray<AGrimItemPickup*> Before;
			for (TActorIterator<AGrimItemPickup> It(World); It; ++It)
			{
				Before.Add(*It);
			}
			Prey->DebugKill(Killer);
			for (TActorIterator<AGrimItemPickup> It(World); It; ++It)
			{
				if (!Before.Contains(*It))
				{
					OutKeys.Add(It->GetPriorityPlayerKey());
				}
			}
			if (OutKeys.Num() > 0)
			{
				return true;
			}
		}
		return false;
	};

	TArray<FString> Keys;
	if (!TestTrue(TEXT("재칼로프가 전리품을 떨궜다"), KillAndCollectKeys(HunterPawn, FVector(0.f, 0.f, 0.f), Keys)))
	{
		return false;
	}
	TestTrue(TEXT("마지막 일격 플레이어가 먼저"), Keys.ContainsByPredicate([&](const FString& Key) { return Key == HunterKey; }) && !Keys.ContainsByPredicate([&](const FString& Key) { return Key != HunterKey; }));

	// 길들인 생물이 잡으면 그 주인이 먼저
	const FGrimCreatureInstance PalInstance = GrimCreatureMath::RollInstance(*Species, 99, UGrimCreatureSettings::Get()->Roll);
	AGrimCreature* Pal = AGrimCreature::SpawnCreature(World, Species, PalInstance, FVector(-3000.f, 0.f, 0.f), 0.f);
	if (!TestNotNull(TEXT("길들인 생물"), Pal) || !TestNotNull(TEXT("길들이기 컴포넌트"), Pal->GetTaming()))
	{
		return false;
	}
	Pal->GetTaming()->Claim(Hunter, HunterKey);
	TestTrue(TEXT("길들여짐"), Pal->GetTaming()->IsTamed());
	TArray<FString> PalKeys;
	if (TestTrue(TEXT("길들인 생물이 잡은 것도 떨궜다"), KillAndCollectKeys(Pal, FVector(0.f, 8000.f, 0.f), PalKeys)))
	{
		TestTrue(TEXT("길들인 생물의 주인이 먼저"), !PalKeys.ContainsByPredicate([&](const FString& Key) { return Key != HunterKey; }));
	}

	// 야생끼리(죽인 이가 사람도 길들인 것도 아님) — 우선권 없음
	TArray<FString> WildKeys;
	if (TestTrue(TEXT("환경에 죽어도 떨군다"), KillAndCollectKeys(nullptr, FVector(0.f, -8000.f, 0.f), WildKeys)))
	{
		TestTrue(TEXT("우선권 없음"), !WildKeys.ContainsByPredicate([](const FString& Key) { return !Key.IsEmpty(); }));
	}
	TestEqual(TEXT("우선권 = OwnerPriorityWindow(10초)"), UGrimItemSettings::Get()->OwnerPriorityWindow, 10.f);
	return true;
}

#endif

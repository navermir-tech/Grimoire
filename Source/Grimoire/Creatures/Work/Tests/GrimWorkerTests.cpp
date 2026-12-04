// 일꾼 자동화 테스트 — 일 고르기 · 저장 · 물 주기 · 거두기 · 싸움이 먼저(docs/systems/m5-plan 「갈래 W」)

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Creatures/Work/GrimWorkBoard.h"
#include "Creatures/Work/GrimWorkSettings.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureBox.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Creatures/GrimCreatureTags.h"
#include "Base/GrimBaseCore.h"
#include "Base/GrimBaseStations.h"
#include "Base/GrimItemContainerComponent.h"
#include "Core/GrimElementalTypes.h"
#include "Items/GrimItemSettings.h"
#include "AbilitySystemComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

namespace GrimWorkerTest // 유니티 빌드 이름 충돌 방지
{
	constexpr EAutomationTestFlags WorkerTestFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	/** 바닥 + 거점 핵 + 생물 상자 + 저장고 + 밭 하나 */
	struct FWorkWorld
	{
		UWorld* World = nullptr;
		AGrimBaseCore* Core = nullptr;
		AGrimCreatureBox* Box = nullptr;
		AGrimStorageChest* Chest = nullptr;
		AGrimFarmPlot* Plot = nullptr;
		UGrimCreatureSpecies* Species = nullptr;
		FGameplayTagContainer SavedTags;

		FWorkWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimWorkerTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
			AStaticMeshActor* Floor = World->SpawnActor<AStaticMeshActor>(FVector(0.f, 0.f, -50.f), FRotator::ZeroRotator);
			Floor->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
			Floor->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
			Floor->SetActorScale3D(FVector(200.f, 200.f, 1.f));
			Floor->GetStaticMeshComponent()->SetCollisionProfileName(TEXT("BlockAll"));
			Core = Spawn<AGrimBaseCore>(FVector(0.f, -900.f, 0.f));
			Box = Spawn<AGrimCreatureBox>(FVector(-300.f, 0.f, 0.f));
			Chest = Spawn<AGrimStorageChest>(FVector(0.f, 600.f, 0.f));
			Plot = Spawn<AGrimFarmPlot>(FVector(600.f, 0.f, 0.f));
		}

		~FWorkWorld()
		{
			if (Species)
			{
				Species->WorkTags = SavedTags;
			}
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}

		template <class T>
		T* Spawn(const FVector& Location)
		{
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			return World->SpawnActor<T>(Location, FRotator::ZeroRotator, Params);
		}

		/** 길들인 생물을 상자에서 풀어놓는다(적성은 시험에서 정한다) */
		AGrimCreature* Release(FName SpeciesId, int32 Seed, const FGameplayTag& Aptitude)
		{
			Species = UGrimCreatureSettings::Get()->FindSpecies(SpeciesId);
			if (!Species)
			{
				return nullptr;
			}
			SavedTags = Species->WorkTags;
			Species->WorkTags = FGameplayTagContainer(Aptitude);
			FGrimOwnedCreatureRecord Record;
			Record.Instance = GrimCreatureMath::RollInstance(*Species, Seed, UGrimCreatureSettings::Get()->Roll);
			Record.Instance.OwnerId = TEXT("PS-Work");
			Record.Instance.Loyalty = 70.f;
			Box->AddEntry(Record, true);
			return Box->FindReleasedActor(SpeciesId, Seed);
		}

		/** 조건이 될 때까지 틱. 걸린 초(안 되면 음수) */
		float AdvanceUntil(float Seconds, TFunctionRef<bool()> Done, float Step = 0.05f)
		{
			for (float T = 0.f; T < Seconds; T += Step)
			{
				++GFrameCounter;
				World->Tick(LEVELTICK_All, Step);
				if (Done())
				{
					return T;
				}
			}
			return -1.f;
		}
	};
}

using namespace GrimWorkerTest;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimWorkPickTest, "Grimoire.Work.Pick", WorkerTestFlags)
bool FGrimWorkPickTest::RunTest(const FString& Parameters)
{
	using namespace GrimWorkTags;
	const FGameplayTagContainer Waterer(Creature_Work_Watering);
	TArray<FGrimWorkOffer> Offers = {
		{ TEXT("Watering"), Creature_Work_Watering, FVector(900.f, 0.f, 0.f), false },
		{ TEXT("Watering"), Creature_Work_Watering, FVector(300.f, 0.f, 0.f), false },
		{ TEXT("EggLaying"), Creature_Work_Ranching, FVector(100.f, 0.f, 0.f), false },
	};
	const FName Kelpie(TEXT("Kelpie"));
	auto Pick = [&](const FGameplayTagContainer& Tags, TConstArrayView<FGrimWorkOff> Off) { return GrimWorkMath::PickOffer(FVector::ZeroVector, Tags, Kelpie, 7, Off, Offers); };
	TestEqual(TEXT("적성 있는 것 가운데 가까운 것"), Pick(Waterer, {}), 1);
	Offers[1].bTaken = true;
	TestEqual(TEXT("예약된 것은 건너뛴다"), Pick(Waterer, {}), 0);
	TestEqual(TEXT("적성 없는 종은 빈손"), Pick(FGameplayTagContainer(), {}), static_cast<int32>(INDEX_NONE));
	const FGrimWorkOff Mine{ Kelpie, 7, TEXT("Watering") };
	const FGrimWorkOff Others{ Kelpie, 8, TEXT("Watering") };
	TestEqual(TEXT("끈 일은 안 한다"), Pick(Waterer, { Mine }), static_cast<int32>(INDEX_NONE));
	TestEqual(TEXT("남이 끈 것은 나와 상관없다"), Pick(Waterer, { Others }), 0);

	FGrimWorkRow Row;
	Row.Seconds = 3.f;
	Row.MutantSpeed = 1.5f;
	TestEqual(TEXT("돌연변이는 빠르다"), GrimWorkMath::GetWorkSeconds(Row, 1.f, true), 2.f);
	TestTrue(TEXT("일 속도 0 이면 일하지 않는다"), GrimWorkMath::GetWorkSeconds(Row, 0.f, false) < 0.f);

	TArray<uint8> Bytes;
	TArray<FGrimWorkOff> Off = { Mine, Others };
	FMemoryWriter Writer(Bytes);
	GrimWorkMath::SerializeOff(Writer, Off);
	TArray<FGrimWorkOff> Loaded;
	FMemoryReader Reader(Bytes);
	TestTrue(TEXT("읽음"), GrimWorkMath::SerializeOff(Reader, Loaded));
	TestTrue(TEXT("저장했다 읽어도 같다"), Loaded == Off);

	// 표: 세 일이 있고 태그 · 낳는 것이 진짜 있다.
	for (const FName Id : { FName(TEXT("Watering")), FName(TEXT("Harvest")), FName(TEXT("EggLaying")) })
	{
		const FGrimWorkDefinition* Work = UGrimWorkSettings::FindWork(Id);
		if (!TestNotNull(*FString::Printf(TEXT("일 %s"), *Id.ToString()), Work))
		{
			continue;
		}
		TestTrue(TEXT("적성 태그"), Work->Row.WorkTag.IsValid());
		TestEqual(TEXT("물 주기만 속성을 쓴다"), Work->Row.Element.IsValid(), Work->Row.Task == EGrimWorkTask::WaterPlot);
		TestEqual(TEXT("내는 것은 아이템 표에 있다"), UGrimItemSettings::GetDatabase().Find(Work->Row.Product) != nullptr, Work->Row.Task == EGrimWorkTask::Produce);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimWorkWateringTest, "Grimoire.Work.Watering", WorkerTestFlags)
bool FGrimWorkWateringTest::RunTest(const FString& Parameters)
{
	using namespace GrimWorkTags;
	FWorkWorld Test;
	AGrimCreature* Kelpie = Test.Release(TEXT("Kelpie"), 501, Creature_Work_Watering);
	UGrimWorkBoard* Board = Test.Core->FindComponentByClass<UGrimWorkBoard>();
	if (!TestNotNull(TEXT("풀어놓은 켈피"), Kelpie) || !TestNotNull(TEXT("작업 보드"), Board))
	{
		return false;
	}
	TestTrue(TEXT("이 거점의 일꾼"), UGrimWorkBoard::FindFor(*Kelpie) == Board);
	Board->SetOn(*Kelpie, TEXT("Watering"), false);
	Test.Plot->Plant(TEXT("Grain"));
	TestTrue(TEXT("꺼 두면 밭이 마른 채"), Test.AdvanceUntil(30.f, [&] { return Test.Plot->GetMoisture() > 0.f; }) < 0.f);
	Board->SetOn(*Kelpie, TEXT("Watering"), true);
	const UAbilitySystemComponent* ASC = Kelpie->GetAbilitySystemComponent();
	TestTrue(TEXT("켜면 일을 시작한다"), Test.AdvanceUntil(10.f, [&] { return ASC->HasMatchingGameplayTag(Creature_Work_Watering); }) >= 0.f);
	Board->SetOn(*Kelpie, TEXT("Watering"), false);
	TestTrue(TEXT("하다가 꺼도 바로 멈춘다"), Test.AdvanceUntil(1.5f, [&] { return !ASC->HasMatchingGameplayTag(Creature_Work_Watering); }) >= 0.f);
	TestEqual(TEXT("그때까지 밭은 마른 채"), Test.Plot->GetMoisture(), 0.f);
	Board->SetOn(*Kelpie, TEXT("Watering"), true);
	bool bTagged = false;
	const float Took = Test.AdvanceUntil(30.f, [&]
	{
		bTagged |= ASC->HasMatchingGameplayTag(Creature_Work_Watering);
		return Test.Plot->GetMoisture() > 0.f;
	});
	TestTrue(FString::Printf(TEXT("켜면 30초 안에 젖는다(%.1f초)"), Took), Took >= 0.f);
	TestTrue(TEXT("하는 동안 일 태그"), bTagged);
	Test.AdvanceUntil(1.f, [] { return false; });
	TestFalse(TEXT("마치면 일 태그를 뗀다"), ASC->HasMatchingGameplayTag(Creature_Work_Watering));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimWorkHarvestTest, "Grimoire.Work.Harvest", WorkerTestFlags)
bool FGrimWorkHarvestTest::RunTest(const FString& Parameters)
{
	FWorkWorld Test;
	AGrimCreature* Mandrake = Test.Release(TEXT("Mandrake"), 502, GrimCreatureTags::Creature_Work_Handiwork_Farming);
	if (!TestNotNull(TEXT("풀어놓은 맨드레이크"), Mandrake))
	{
		return false;
	}
	UGrimItemContainerComponent* Container = Test.Chest->GetContainer();
	TArray<FGrimItemInstance> Full;
	Full.Init(FGrimItemInstance(TEXT("Salt"), UGrimItemSettings::GetDatabase().Find(TEXT("Salt"))->Row.MaxStack), Container->GetSlotCount());
	Container->SetSlots(Full);
	Test.Plot->Plant(TEXT("Grain"));
	Test.Plot->AdvanceGrowth(1.0e6f);
	if (!Test.Plot->IsMature())
	{
		// 마른 밭은 자라지 않는다(표) — 적시고 다시.
		FGrimElementalStimulus Water;
		Water.Element = UGrimWorkSettings::FindWork(TEXT("Watering"))->Row.Element;
		UGrimElementalStatics::ApplyStimulusToActor(Test.Plot, Water, Mandrake);
		Test.AdvanceUntil(2.f, [] { return false; });
		Test.Plot->AdvanceGrowth(1.0e6f);
	}
	TestTrue(TEXT("다 자람"), Test.Plot->IsMature());
	TestTrue(TEXT("저장고가 꽉 차면 거두지 않는다"), Test.AdvanceUntil(20.f, [&] { return !Test.Plot->IsMature(); }) < 0.f);
	Full.Init(FGrimItemInstance(), Full.Num());
	Container->SetSlots(Full);
	TestTrue(TEXT("자리가 나면 거둔다"), Test.AdvanceUntil(40.f, [&] { return !Test.Plot->IsMature(); }) >= 0.f);
	TestTrue(TEXT("거둔 것은 저장고로"), Container->CountOf(TEXT("Grain")) > 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimWorkEggTest, "Grimoire.Work.Egg", WorkerTestFlags)
bool FGrimWorkEggTest::RunTest(const FString& Parameters)
{
	FWorkWorld Test;
	AGrimCreature* Hen = Test.Release(TEXT("Erdhenne"), 503, GrimWorkTags::Creature_Work_Ranching);
	if (!TestNotNull(TEXT("풀어놓은 에르트헨"), Hen))
	{
		return false;
	}
	Test.AdvanceUntil(60.f, [] { return false; });
	TestEqual(TEXT("하루에 알 하나"), Test.Chest->GetContainer()->CountOf(TEXT("Egg")), 1);

	// 세이브: 낳은 날을 잊지 않는다.
	UGrimWorkBoard* Board = Test.Core->FindComponentByClass<UGrimWorkBoard>();
	TArray<uint8> Bytes;
	FMemoryWriter Writer(Bytes);
	Board->WriteSaveData(Writer);
	FMemoryReader Reader(Bytes);
	Board->ReadSaveData(Reader, 1);
	TestFalse(TEXT("다시 켜도 오늘은 더 낳지 않는다"), Board->Take(*Hen).IsValid());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimWorkFightFirstTest, "Grimoire.Work.FightFirst", WorkerTestFlags)
bool FGrimWorkFightFirstTest::RunTest(const FString& Parameters)
{
	using namespace GrimWorkTags;
	FWorkWorld Test;
	AGrimCreature* Kelpie = Test.Release(TEXT("Kelpie"), 504, Creature_Work_Watering);
	UGrimCreatureSpecies* DogSpecies = UGrimCreatureSettings::Get()->FindSpecies(TEXT("BlackDog"));
	if (!TestNotNull(TEXT("풀어놓은 켈피"), Kelpie) || !TestNotNull(TEXT("검은 개"), DogSpecies))
	{
		return false;
	}
	const UAbilitySystemComponent* ASC = Kelpie->GetAbilitySystemComponent();
	Test.Plot->Plant(TEXT("Grain"));
	TestTrue(TEXT("일을 시작한다"), Test.AdvanceUntil(10.f, [&] { return ASC->HasMatchingGameplayTag(Creature_Work_Watering); }) >= 0.f);
	AGrimCreature* Dog = AGrimCreature::SpawnCreature(Test.World, DogSpecies, GrimCreatureMath::RollInstance(*DogSpecies, 9, UGrimCreatureSettings::Get()->Roll), Kelpie->GetActorLocation() + FVector(0.f, 350.f, 0.f), 0.f);
	Kelpie->Provoke(Dog);
	TestTrue(TEXT("맞으면 일을 놓는다"), Test.AdvanceUntil(1.5f, [&] { return !ASC->HasMatchingGameplayTag(Creature_Work_Watering); }) >= 0.f);
	TestTrue(TEXT("싸우거나 달아난다"), Kelpie->GetAIState() == EGrimCreatureAIState::Fight || Kelpie->GetAIState() == EGrimCreatureAIState::Flee);
	return true;
}

#endif

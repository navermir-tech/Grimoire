#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Dressing/GrimDressingSettings.h"
#include "Dressing/GrimDressingTags.h"
#include "Dressing/GrimDressingTypes.h"
#include "Dressing/GrimHarvestCell.h"
#include "Dressing/GrimReactiveProp.h"
#include "Core/GrimElementalTypes.h"
#include "Core/GrimGameplayTags.h"
#include "Core/GrimInteractable.h"
#include "Interaction/GrimElementalReactionLibrary.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Interaction/GrimInteractionSettings.h"
#include "Interaction/GrimInteractionTags.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemPickup.h"
#include "Items/GrimItemStatics.h"
#include "Items/GrimItemSubsystem.h"
#include "Core/GrimPlayerState.h"
#include "Magic/GrimMagicTags.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "GameFramework/DefaultPawn.h"
#include "GameFramework/GameStateBase.h"
#include "Engine/DataTable.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/WorldSettings.h"
#include "Materials/MaterialInterface.h"
#include "Engine/StaticMesh.h"
#include "HAL/IConsoleManager.h"
#include "NiagaraSystem.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"
#include "UObject/StrongObjectPtr.h"
#include "UObject/UnrealType.h"

namespace GrimDressingTest
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	FGrimElementalStimulus Stim(const FGameplayTag& Element, float Intensity)
	{
		FGrimElementalStimulus Stimulus;
		Stimulus.Element = Element;
		Stimulus.Intensity = Intensity;
		return Stimulus;
	}

	/** 규칙표 + 재질 + 상태만으로 반응을 본다(게임과 같은 CSV) */
	struct FRuleObject
	{
		const UDataTable* Table = nullptr;
		FGameplayTagContainer Material;
		FGrimElementalStateArray States;

		void Hit(const FGameplayTag& Element, float Intensity)
		{
			TArray<FGrimElementalStateChange> Changes;
			FGrimElementalReactionLibrary::ApplyStimulus(Table, States, Material, Stim(Element, Intensity), 1000.f, Changes);
		}
		void Wait(float Seconds)
		{
			TArray<FGrimElementalStateChange> Changes;
			FGrimElementalReactionLibrary::AdvanceTime(Table, States, Material, Seconds, 1000.f, Changes);
		}
		bool Has(const FGameplayTag& Tag) const { return States.Has(Tag); }
	};

	struct FScopedGameWorld
	{
		UWorld* World = nullptr;

		FScopedGameWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimDressingTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FScopedGameWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}

		AGrimReactiveProp* SpawnProp(FName PropId, const FVector& Location)
		{
			const FTransform Transform(Location);
			AGrimReactiveProp* Prop = World->SpawnActorDeferred<AGrimReactiveProp>(AGrimReactiveProp::StaticClass(), Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
			Prop->SetPropId(PropId);
			Prop->FinishSpawning(Transform);
			return Prop;
		}

		int32 CountPickups(FName ItemId = NAME_None) const
		{
			int32 Count = 0;
			for (TActorIterator<AGrimItemPickup> It(World); It; ++It)
			{
				Count += (ItemId.IsNone() || It->GetItem().ItemId == ItemId) ? 1 : 0;
			}
			return Count;
		}
	};

	bool HasReplicatedProperty(UClass* Class, const TCHAR* Name)
	{
		const FProperty* Property = Class->FindPropertyByName(Name);
		return Property && Property->HasAnyPropertyFlags(CPF_Net);
	}
}

// 유니티 빌드에서 다른 테스트 파일과 이름이 겹치지 않게 using 없이 GrimDressingTest:: 로 쓴다

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDressingTablesTest, "Grimoire.Dressing.Tables", GrimDressingTest::Flags)
bool FGrimDressingTablesTest::RunTest(const FString& Parameters)
{
	FGrimDressingData::Reset();
	const UDataTable* Props = FGrimDressingData::GetPropTable();
	const UDataTable* Harvest = FGrimDressingData::GetHarvestTable();
	const UDataTable* Journal = FGrimDressingData::GetJournalTable();
	if (!TestNotNull(TEXT("ReactiveProps.csv"), Props) || !TestNotNull(TEXT("HarvestNodes.csv"), Harvest) || !TestNotNull(TEXT("Journal.csv"), Journal))
	{
		return false;
	}
	// 1차 묶음 중 액터 소품(D01 · D02 · D03 · D04 · D16 · D20 · D21 · D29) — D10 은 채집점, D26 · D27 은 폴리지
	for (const TCHAR* Id : { TEXT("D01_WindCotton"), TEXT("D02_DryGrass"), TEXT("D03_ThirstyFlower"), TEXT("D04_StoneLamp"), TEXT("D16_Butterflies"),
		TEXT("D20_Campfire"), TEXT("D21_Page"), TEXT("D29_FloatStone"), TEXT("D33_AppleTree") })
	{
		TestNotNull(FString::Printf(TEXT("소품 %s"), Id), FGrimDressingData::FindProp(FName(Id)));
	}
	// Q153: 보상을 주는 것(자원)은 게임 일수 재생, 등잔은 아침, 책장(수집품)은 다시 나지 않는다
	for (const TCHAR* Id : { TEXT("D01_WindCotton"), TEXT("D02_DryGrass"), TEXT("D03_ThirstyFlower"), TEXT("D33_AppleTree") })
	{
		const FGrimReactivePropRow* Row = FGrimDressingData::FindProp(FName(Id));
		TestTrue(FString::Printf(TEXT("%s 는 자원 — 게임 일수 재생(Respawn)"), Id), Row && Row->ResetRule == EGrimPropReset::Respawn);
	}
	TestTrue(TEXT("D04 등잔은 아침에 꺼진다"), FGrimDressingData::FindProp(TEXT("D04_StoneLamp"))->ResetRule == EGrimPropReset::Dawn);
	TestTrue(TEXT("D21 책장(수집품)은 다시 나지 않는다"), FGrimDressingData::FindProp(TEXT("D21_Page"))->ResetRule == EGrimPropReset::Never);
	for (const TPair<FName, uint8*>& Pair : Props->GetRowMap())
	{
		const FGrimReactivePropRow& Row = *reinterpret_cast<const FGrimReactivePropRow*>(Pair.Value);
		const FString Id = Pair.Key.ToString();
		for (const TSoftObjectPtr<UStaticMesh>* Mesh : { &Row.Mesh, &Row.AltMesh, &Row.AccentMesh })
		{
			if (!Mesh->IsNull())
			{
				TestNotNull(FString::Printf(TEXT("%s 메시 %s"), *Id, *Mesh->ToString()), Mesh->LoadSynchronous());
			}
		}
		for (const TSoftObjectPtr<UMaterialInterface>* Mat : { &Row.MeshMaterial, &Row.AltMaterial, &Row.AccentMaterial })
		{
			if (!Mat->IsNull())
			{
				TestNotNull(FString::Printf(TEXT("%s 재질 %s"), *Id, *Mat->ToString()), Mat->LoadSynchronous());
			}
		}
		for (const TSoftObjectPtr<UNiagaraSystem>* FX : { &Row.LoopFX, &Row.BurstFX })
		{
			if (!FX->IsNull())
			{
				const UNiagaraSystem* System = FX->LoadSynchronous();
				TestNotNull(FString::Printf(TEXT("%s 이펙트 %s"), *Id, *FX->ToString()), System);
				// 성능 규칙 24 · BUG-006: 환경 이펙트는 EFT_Grim_Ambient
				if (System)
				{
					TestTrue(FString::Printf(TEXT("%s 이펙트에 Effect Type"), *Id), System->GetEffectType() != nullptr && System->GetEffectType()->GetName() == TEXT("EFT_Grim_Ambient"));
				}
			}
		}
		TestTrue(FString::Printf(TEXT("%s 재질 태그가 하나 이상"), *Id), Row.Materials.Num() > 0);
		TArray<FString> Problems;
		for (const FGrimRewardEntry& Entry : FGrimDressingData::ParseRewards(Row.Rewards, &Problems))
		{
			TestTrue(FString::Printf(TEXT("%s 보상 %s 이 Items.csv 에"), *Id, *Entry.Item.ToString()), UGrimItemStatics::IsKnownItem(Entry.Item));
		}
		for (const FGrimRewardEntry& Entry : FGrimDressingData::ParseRewards(Row.BonusRewards, &Problems))
		{
			TestTrue(FString::Printf(TEXT("%s 덤 보상 %s 이 Items.csv 에"), *Id, *Entry.Item.ToString()), UGrimItemStatics::IsKnownItem(Entry.Item));
		}
		TestEqual(FString::Printf(TEXT("%s 보상 문법"), *Id), Problems.Num(), 0);
		if (!Row.JournalId.IsNone())
		{
			TestNotNull(FString::Printf(TEXT("%s 도감 줄"), *Id), FGrimDressingData::FindJournal(Row.JournalId));
		}
		TestTrue(FString::Printf(TEXT("%s 빛 그림자 거리(성능 규칙 23): 끄는 거리 30 m 이하"), *Id), Row.LightCandela <= 0.f || Row.LightMaxDrawDistance <= 3000.f);
	}
	for (const TPair<FName, uint8*>& Pair : Harvest->GetRowMap())
	{
		const FGrimHarvestNodeRow& Row = *reinterpret_cast<const FGrimHarvestNodeRow*>(Pair.Value);
		TestNotNull(FString::Printf(TEXT("채집점 %s 메시"), *Pair.Key.ToString()), Row.Mesh.LoadSynchronous());
		TestTrue(FString::Printf(TEXT("채집점 %s 아이템 %s"), *Pair.Key.ToString(), *Row.Item.ToString()), UGrimItemStatics::IsKnownItem(Row.Item));
		TestTrue(FString::Printf(TEXT("채집점 %s 개수"), *Pair.Key.ToString()), Row.CountMin >= 1 && Row.CountMax >= Row.CountMin);
		// Q153: 자원(공유)은 게임 일수 재생, 수집품(사람별)은 다시 나지 않는다
		TestTrue(FString::Printf(TEXT("채집점 %s 재생 규칙"), *Pair.Key.ToString()),
			Row.Ownership == EGrimHarvestOwnership::Shared ? Row.ResetRule == EGrimPropReset::Respawn : Row.ResetRule == EGrimPropReset::Never);
	}
	TestTrue(TEXT("책장 20 쪽"), Journal->GetRowMap().Num() >= 20);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDressingRewardsTest, "Grimoire.Dressing.Rewards", GrimDressingTest::Flags)
bool FGrimDressingRewardsTest::RunTest(const FString& Parameters)
{
	TArray<FString> Problems;
	const TArray<FGrimRewardEntry> Entries = FGrimDressingData::ParseRewards(TEXT("Stone:1:4|Ash:1-2:4|Bad:0:1|:1"), &Problems);
	TestEqual(TEXT("맞는 조각 둘"), Entries.Num(), 2);
	TestEqual(TEXT("틀린 조각 둘"), Problems.Num(), 2);
	TestEqual(TEXT("Ash 최대 2"), Entries.Num() > 1 ? Entries[1].Max : 0, 2);
	// 무게 4 · 4 · 빈손 2 → 0~0.4 Stone, 0.4~0.8 Ash, 0.8~1 빈손
	TestEqual(TEXT("굴림 0.1 → Stone"), FGrimDressingData::PickReward(Entries, 2.f, 0.1f).Item, FName(TEXT("Stone")));
	TestEqual(TEXT("굴림 0.5 → Ash"), FGrimDressingData::PickReward(Entries, 2.f, 0.5f).Item, FName(TEXT("Ash")));
	TestTrue(TEXT("굴림 0.9 → 빈손"), FGrimDressingData::PickReward(Entries, 2.f, 0.9f).Item.IsNone());
	TestTrue(TEXT("빈 목록 → 빈손"), FGrimDressingData::PickReward({}, 0.f, 0.5f).Item.IsNone());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDressingRulesTest, "Grimoire.Dressing.ReactionRules", GrimDressingTest::Flags)
bool FGrimDressingRulesTest::RunTest(const FString& Parameters)
{
	TArray<FString> Problems;
	TStrongObjectPtr<UDataTable> Table(FGrimElementalReactionLibrary::LoadTableFromCSVFile(
		FPaths::Combine(FPaths::ProjectContentDir(), GetDefault<UGrimInteractionSettings>()->ReactionTableCSV), Problems));
	if (!TestNotNull(TEXT("규칙표"), Table.Get()))
	{
		return false;
	}
	TestEqual(TEXT("규칙표 문제 없음"), Problems.Num(), 0);

	// D01 바람솜꽃: 바람 → 비었다(한 번만). 젖었으면 먼저 마른다
	{
		GrimDressingTest::FRuleObject Cotton{ Table.Get() };
		Cotton.Material.AddTag(GrimDressingTags::Material_Seedhead);
		Cotton.Hit(GrimTags::Element_Wind, 0.3f);
		TestFalse(TEXT("약한 바람(0.3)엔 안 날린다"), Cotton.Has(GrimDressingTags::State_Spent));
		Cotton.Hit(GrimTags::Element_Water, 0.5f);
		Cotton.Hit(GrimTags::Element_Wind, 1.f);
		TestFalse(TEXT("젖은 솜은 바람에 먼저 마른다"), Cotton.Has(GrimDressingTags::State_Spent));
		Cotton.Wait(25.f);
		Cotton.Hit(GrimTags::Element_Wind, 1.f);
		TestTrue(TEXT("마른 솜은 바람에 날린다 → State.Spent"), Cotton.Has(GrimDressingTags::State_Spent));
		TestFalse(TEXT("불에 안 탄다(재질에 Flammable 없음)"), (Cotton.Hit(GrimTags::Element_Fire, 1.f), Cotton.Has(GrimTags::State_Burning)));
	}
	// D03 목마른 들꽃: 비(물 0.5) → 핀다
	{
		GrimDressingTest::FRuleObject Flower{ Table.Get() };
		Flower.Material.AddTag(GrimDressingTags::Material_Thirsty);
		TArray<FGrimElementalStateChange> Changes;
		Flower.States.SetIntensity(GrimDressingTags::State_Wilted, 1.f, Changes);
		Flower.Hit(GrimTags::Element_Water, 0.5f);
		TestTrue(TEXT("비를 맞고 핀다 → State.Bloomed"), Flower.Has(GrimDressingTags::State_Bloomed));
		TestFalse(TEXT("시듦이 지워진다"), Flower.Has(GrimDressingTags::State_Wilted));
		TestFalse(TEXT("처음 물은 젖음이 아니라 피기"), Flower.Has(GrimTags::State_Wet));
	}
	// D02 마른 풀: 불 → 8초 탄다 → 다 탄다
	{
		GrimDressingTest::FRuleObject Grass{ Table.Get() };
		Grass.Material.AddTag(GrimInteractionTags::Material_Flammable);
		Grass.Material.AddTag(GrimInteractionTags::Material_Consumable);
		Grass.Hit(GrimTags::Element_Fire, 1.f);
		TestTrue(TEXT("마른 풀에 불이 붙는다"), Grass.Has(GrimTags::State_Burning));
		Grass.Wait(8.5f);
		TestTrue(TEXT("8초 뒤 다 탔다 → State.Charred"), Grass.Has(GrimInteractionTags::State_Charred));
		Grass.Hit(GrimTags::Element_Fire, 1.f);
		TestFalse(TEXT("탄 풀엔 다시 안 붙는다"), Grass.Has(GrimTags::State_Burning));
	}
	// D04 등잔: 불 → 켜짐, 돌풍 → 꺼짐, 비 → 꺼짐
	{
		GrimDressingTest::FRuleObject Lamp{ Table.Get() };
		Lamp.Material.AddTag(GrimInteractionTags::Material_Flammable);
		Lamp.Hit(GrimTags::Element_Fire, 1.f);
		TestTrue(TEXT("등잔이 켜진다"), Lamp.Has(GrimTags::State_Burning));
		Lamp.Hit(GrimTags::Element_Water, 0.5f);
		TestFalse(TEXT("비에 꺼진다"), Lamp.Has(GrimTags::State_Burning));
	}
	// D21 책장 · D16 나비 · D29 떠 있는 돌
	{
		GrimDressingTest::FRuleObject Page{ Table.Get() };
		Page.Material.AddTag(GrimDressingTags::Material_Paper);
		Page.Hit(GrimTags::Element_Wind, 0.6f);
		TestFalse(TEXT("약한 바람엔 책장이 안 날린다"), Page.Has(GrimDressingTags::State_Blown));
		Page.Hit(GrimTags::Element_Wind, 1.2f);
		TestTrue(TEXT("센 바람에 날린다 → State.Blown"), Page.Has(GrimDressingTags::State_Blown));
		Page.Wait(2.f);
		TestFalse(TEXT("날림은 잠깐"), Page.Has(GrimDressingTags::State_Blown));

		GrimDressingTest::FRuleObject Swarm{ Table.Get() };
		Swarm.Material.AddTag(GrimDressingTags::Material_Swarm);
		Swarm.Hit(GrimTags::Element_Wind, 0.5f);
		TestTrue(TEXT("나비가 흩어진다"), Swarm.Has(GrimDressingTags::State_Scattered));
		Swarm.Wait(21.f);
		TestFalse(TEXT("20초 뒤 돌아온다"), Swarm.Has(GrimDressingTags::State_Scattered));

		GrimDressingTest::FRuleObject Stone{ Table.Get() };
		Stone.Material.AddTag(GrimDressingTags::Material_Floating);
		Stone.Hit(GrimMagicTags::Element_None, 1.f);
		TestTrue(TEXT("충격에 튕긴다 → State.Struck"), Stone.Has(GrimDressingTags::State_Struck));
		Stone.Hit(GrimTags::Element_Fire, 1.f);
		TestFalse(TEXT("돌은 불에 안 붙는다"), Stone.Has(GrimTags::State_Burning));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDressingPropReactTest, "Grimoire.Dressing.PropReact", GrimDressingTest::Flags)
bool FGrimDressingPropReactTest::RunTest(const FString& Parameters)
{
	FGrimDressingData::Reset();
	GrimDressingTest::FScopedGameWorld TestWorld;

	// D01: 바람 → 솜이 빠지고 보상, 아침 → 다시
	AGrimReactiveProp* Cotton = TestWorld.SpawnProp(TEXT("D01_WindCotton"), FVector(0.f, 0.f, 0.f));
	TestTrue(TEXT("D01 처음 상태"), Cotton->IsAtInitialState());
	UGrimElementalStatics::ApplyStimulusToActor(Cotton, GrimDressingTest::Stim(GrimTags::Element_Wind, 1.f), nullptr);
	TestTrue(TEXT("D01 바람 → State.Spent"), Cotton->GetElementalState()->HasState(GrimDressingTags::State_Spent));
	TestTrue(TEXT("D01 바뀐 모습(솜 없음)"), Cotton->IsShowingAlt());
	TestEqual(TEXT("D01 솜씨앗 픽업 하나"), TestWorld.CountPickups(TEXT("WindCotton")), 1);
	UGrimElementalStatics::ApplyStimulusToActor(Cotton, GrimDressingTest::Stim(GrimTags::Element_Wind, 1.f), nullptr);
	TestEqual(TEXT("D01 다시 쏴도 보상은 한 번"), TestWorld.CountPickups(TEXT("WindCotton")), 1);
	// 다시 나기(Q153): 아침이 아니라 게임 3일 뒤
	const double Today = AGrimHarvestCell::GetGameDayNow(TestWorld.World);
	const double Days = GetDefault<UGrimDressingSettings>()->ResourceRespawnGameDays;
	TestEqual(TEXT("자원 재생 기본 3일(ini)"), Days, 3.0);
	const double CottonDay = Cotton->GetRespawnDay();
	TestTrue(TEXT("D01 재생 일 = 지금 + 3일"), FMath::IsNearlyEqual(CottonDay, Today + Days, 0.01));
	Cotton->HandleDawn();
	TestFalse(TEXT("D01 아침에는 그대로(게임 3일 — Q153)"), Cotton->IsAtInitialState());
	TestFalse(TEXT("D01 2.9 일 뒤엔 아직"), Cotton->RespawnIfDue(CottonDay - 0.1));
	TestTrue(TEXT("D01 3일 뒤 다시 난다"), Cotton->RespawnIfDue(CottonDay + 0.01));
	TestTrue(TEXT("D01 처음 상태"), Cotton->IsAtInitialState());
	TestFalse(TEXT("D01 솜이 다시 보인다"), Cotton->IsShowingAlt());
	TestTrue(TEXT("D01 재생 일 지움"), Cotton->GetRespawnDay() < 0.0);

	// D03: 처음 시듦, 물 → 핌 + 꽃잎, 아침 → 다시 시듦
	AGrimReactiveProp* Flower = TestWorld.SpawnProp(TEXT("D03_ThirstyFlower"), FVector(500.f, 0.f, 0.f));
	TestTrue(TEXT("D03 처음엔 시들었다"), Flower->GetElementalState()->HasState(GrimDressingTags::State_Wilted));
	UGrimElementalStatics::ApplyStimulusToActor(Flower, GrimDressingTest::Stim(GrimTags::Element_Water, 0.5f), nullptr);
	TestTrue(TEXT("D03 물 → 핌"), Flower->GetElementalState()->HasState(GrimDressingTags::State_Bloomed));
	TestEqual(TEXT("D03 들꽃잎"), TestWorld.CountPickups(TEXT("WildPetal")), 1);
	Flower->HandleDawn();
	TestFalse(TEXT("D03 아침에는 핀 채로(게임 3일)"), Flower->IsAtInitialState());
	TestTrue(TEXT("D03 3일 뒤"), Flower->RespawnIfDue(Today + Days + 0.01));
	TestTrue(TEXT("D03 3일 뒤 다시 시든다"), Flower->GetElementalState()->HasState(GrimDressingTags::State_Wilted) && Flower->IsAtInitialState());

	// D02: 불 → 탄다 → 다 타면 몸이 사라지고 재 자국 · 보상 굴림(빈손일 수 있다)
	AGrimReactiveProp* Grass = TestWorld.SpawnProp(TEXT("D02_DryGrass"), FVector(1000.f, 0.f, 0.f));
	Grass->SetRewardSeed(7);
	UGrimElementalStatics::ApplyStimulusToActor(Grass, GrimDressingTest::Stim(GrimTags::Element_Fire, 1.f), nullptr);
	TestTrue(TEXT("D02 불 → 탄다"), Grass->GetElementalState()->HasState(GrimTags::State_Burning));
	Grass->GetElementalState()->AdvanceTime(9.f);
	TestTrue(TEXT("D02 다 탔다"), Grass->GetElementalState()->HasState(GrimInteractionTags::State_Charred));
	TestTrue(TEXT("D02 탄 모습"), Grass->IsShowingAlt());
	Grass->HandleDawn();
	TestFalse(TEXT("D02 아침에는 탄 채로(게임 3일)"), Grass->IsAtInitialState());
	TestTrue(TEXT("D02 3일 뒤 다시 자란다"), Grass->RespawnIfDue(Today + Days + 0.01) && Grass->IsAtInitialState());

	// D02 → 옆 등잔 불 번짐은 규칙표 2.5 m(전파 서브시스템) — 여기서는 등잔 자체만
	AGrimReactiveProp* Lamp = TestWorld.SpawnProp(TEXT("D04_StoneLamp"), FVector(1500.f, 0.f, 0.f));
	UGrimElementalStatics::ApplyStimulusToActor(Lamp, GrimDressingTest::Stim(GrimTags::Element_Fire, 1.f), nullptr);
	TestTrue(TEXT("D04 켜진다"), Lamp->GetElementalState()->HasState(GrimTags::State_Burning));
	Lamp->HandleDawn();
	TestFalse(TEXT("D04 아침이면 꺼진다"), Lamp->GetElementalState()->HasState(GrimTags::State_Burning));

	// D20: 켜면 아침에도 그대로(되돌리지 않는다)
	AGrimReactiveProp* Campfire = TestWorld.SpawnProp(TEXT("D20_Campfire"), FVector(2000.f, 0.f, 0.f));
	UGrimElementalStatics::ApplyStimulusToActor(Campfire, GrimDressingTest::Stim(GrimTags::Element_Fire, 1.f), nullptr);
	Campfire->HandleDawn();
	TestTrue(TEXT("D20 모닥불은 아침에도 탄다"), Campfire->GetElementalState()->HasState(GrimTags::State_Burning));

	// D29: 충격 → 튕긴다(연출 틱이 켜졌다 꺼진다)
	AGrimReactiveProp* Stone = TestWorld.SpawnProp(TEXT("D29_FloatStone"), FVector(2500.f, 0.f, 50.f));
	UGrimElementalStatics::ApplyStimulusToActor(Stone, GrimDressingTest::Stim(GrimMagicTags::Element_None, 1.f), nullptr);
	TestTrue(TEXT("D29 State.Struck"), Stone->GetElementalState()->HasState(GrimDressingTags::State_Struck));

	// D21: 센 바람 → 옮겨 간다
	AGrimReactiveProp* Page = TestWorld.SpawnProp(TEXT("D21_Page"), FVector(3000.f, 0.f, 0.f));
	const FVector Before = Page->GetActorLocation();
	UGrimElementalStatics::ApplyStimulusToActor(Page, GrimDressingTest::Stim(GrimTags::Element_Wind, 1.5f), nullptr);
	TestTrue(TEXT("D21 바람에 2.5 m 넘게 날려 갔다"), FVector::Dist2D(Before, Page->GetActorLocation()) >= 249.f);
	TestEqual(TEXT("D21 도감 줄"), Page->GetJournalId(), FName(TEXT("Page_01")));
	Page->SetJournalOverride(TEXT("Page_07"));
	TestEqual(TEXT("D21 쪽마다 덮어쓰기"), Page->GetJournalId(), FName(TEXT("Page_07")));

	// D16: 바람 → 흩어짐
	AGrimReactiveProp* Swarm = TestWorld.SpawnProp(TEXT("D16_Butterflies"), FVector(3500.f, 0.f, 0.f));
	UGrimElementalStatics::ApplyStimulusToActor(Swarm, GrimDressingTest::Stim(GrimTags::Element_Wind, 0.5f), nullptr);
	TestTrue(TEXT("D16 흩어졌다"), Swarm->GetElementalState()->HasState(GrimDressingTags::State_Scattered));
	return true;
}

// 사용자 예(Q151): 멀리서 바람 마법으로 사과나무를 치면 사과 · 나뭇가지가 바닥에 떨어지고, 가까이 가야 저절로 주워진다. 게임 3일 뒤 다시 열린다(Q153)
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDressingAppleTreeTest, "Grimoire.Dressing.AppleTree", GrimDressingTest::Flags)
bool FGrimDressingAppleTreeTest::RunTest(const FString& Parameters)
{
	FGrimDressingData::Reset();
	GrimDressingTest::FScopedGameWorld TestWorld;
	UWorld* World = TestWorld.World;
	AGameStateBase* GameState = World->SpawnActor<AGameStateBase>();
	World->SetGameState(GameState);
	AGrimPlayerState* PlayerState = World->SpawnActor<AGrimPlayerState>();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	// 벤투스 원뿔 끝(10 m)
	ADefaultPawn* Caster = World->SpawnActor<ADefaultPawn>(FVector(1000.f, 0.f, 100.f), FRotator(0.f, 180.f, 0.f), Params);
	if (!TestNotNull(TEXT("플레이어"), PlayerState) || !TestNotNull(TEXT("폰"), Caster))
	{
		return false;
	}
	Caster->SetPlayerState(PlayerState);
	UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(Caster);
	UGrimItemSubsystem* Items = World->GetSubsystem<UGrimItemSubsystem>();
	if (!TestNotNull(TEXT("가방"), Bag) || !TestNotNull(TEXT("아이템 서브시스템"), Items))
	{
		return false;
	}

	AGrimReactiveProp* Tree = TestWorld.SpawnProp(TEXT("D33_AppleTree"), FVector::ZeroVector);
	Tree->SetRewardSeed(11);
	TestTrue(TEXT("처음엔 열매가 달렸다"), Tree->IsAtInitialState() && !Tree->IsShowingAlt());

	// Q282: 줄기만 폰을 막는다(마법 · 비 · 시야는 지나간다 — 반응은 큰 HitBox). Q281: 「친다」 안내 글이 없다
	if (const UBoxComponent* Blocker = Tree->GetPawnBlocker(); TestNotNull(TEXT("줄기 상자"), Blocker))
	{
		TestTrue(TEXT("줄기 상자 충돌 켜짐"), Blocker->IsCollisionEnabled());
		TestEqual(TEXT("폰은 막는다"), Blocker->GetCollisionResponseToChannel(ECC_Pawn), ECR_Block);
		TestEqual(TEXT("마법 투사체(WorldDynamic)는 지나간다"), Blocker->GetCollisionResponseToChannel(ECC_WorldDynamic), ECR_Ignore);
		TestEqual(TEXT("시야 · 카메라는 지나간다"), Blocker->GetCollisionResponseToChannel(ECC_Camera), ECR_Ignore);
		TestTrue(TEXT("줄기 상자는 작다(반 폭 50 cm 이하)"), Blocker->GetUnscaledBoxExtent().X <= 50.f && Blocker->GetUnscaledBoxExtent().Y <= 50.f);
		FCollisionQueryParams Query(TEXT("AppleTrunk"), false);
		const FCollisionShape Capsule = FCollisionShape::MakeCapsule(34.f, 88.f);
		TestTrue(TEXT("폰 캡슐로 줄기를 지나가면 막힌다"), World->SweepTestByChannel(FVector(-300.f, 0.f, 100.f), FVector(300.f, 0.f, 100.f), FQuat::Identity, ECC_Pawn, Capsule, Query));
		TestFalse(TEXT("줄기에서 2 m 옆(갓 아래)은 지나간다"), World->SweepTestByChannel(FVector(-300.f, 200.f, 100.f), FVector(300.f, 200.f, 100.f), FQuat::Identity, ECC_Pawn, Capsule, Query));
	}
	FGrimInteractionOffer Offer;
	TestFalse(TEXT("사과나무는 F 안내를 띄우지 않는다(마법으로만)"), Tree->GetInteractionOffer(Caster, Offer));
	if (AGrimReactiveProp* Cotton = TestWorld.SpawnProp(TEXT("D01_WindCotton"), FVector(-5000.f, 0.f, 0.f)))
	{
		TestFalse(TEXT("줄기 상자가 없는 소품은 충돌 꺼짐"), Cotton->GetPawnBlocker()->IsCollisionEnabled());
	}

	// 약한 바람(0.4)은 못 흔든다, 벤투스 끝 세기(0.6)는 흔든다 — 시전자는 폰
	UGrimElementalStatics::ApplyStimulusToActor(Tree, GrimDressingTest::Stim(GrimTags::Element_Wind, 0.4f), Caster);
	TestEqual(TEXT("약한 바람에는 안 떨어진다"), TestWorld.CountPickups(), 0);
	UGrimElementalStatics::ApplyStimulusToActor(Tree, GrimDressingTest::Stim(GrimTags::Element_Wind, 0.6f), Caster);
	TestTrue(TEXT("바람 → 열매가 떨어졌다(State.Spent)"), Tree->GetElementalState()->HasState(GrimDressingTags::State_Spent));
	TestTrue(TEXT("열매 없는 모습"), Tree->IsShowingAlt());
	const int32 Apples = TestWorld.CountPickups(TEXT("Apple"));
	const int32 Branches = TestWorld.CountPickups(TEXT("Wood"));
	TestTrue(FString::Printf(TEXT("사과 2~3 개가 땅에(%d)"), Apples), Apples >= 2 && Apples <= 3);
	TestTrue(FString::Printf(TEXT("나뭇가지 1~2 개가 땅에(%d)"), Branches), Branches >= 1 && Branches <= 2);
	TestEqual(TEXT("공격 채집은 가방으로 바로 오지 않는다"), Bag->CountOf(TEXT("Apple")) + Bag->CountOf(TEXT("Wood")), 0);
	UGrimElementalStatics::ApplyStimulusToActor(Tree, GrimDressingTest::Stim(GrimTags::Element_Wind, 2.f), Caster);
	TestEqual(TEXT("다시 쳐도 더 안 떨어진다"), TestWorld.CountPickups(), Apples + Branches);

	TArray<AGrimItemPickup*> Dropped;
	for (TActorIterator<AGrimItemPickup> It(World); It; ++It)
	{
		Dropped.Add(*It);
		TestTrue(TEXT("나무 둘레 3 m 안에 흩어졌다"), FVector::Dist2D(It->GetActorLocation(), Tree->GetActorLocation()) <= 301.f);
		It->AdvanceClockForTest(1.f);
	}

	// 멀리(10 m) 있으면 줍지 않는다
	TestEqual(TEXT("멀리서는 저절로 줍지 않는다"), Items->RunAutoPickup(), 0);
	// 가까이 가면 하나씩 저절로
	for (AGrimItemPickup* Pickup : Dropped)
	{
		if (IsValid(Pickup) && !Pickup->IsActorBeingDestroyed())
		{
			Caster->SetActorLocation(Pickup->GetActorLocation() + FVector(50.f, 0.f, 0.f));
			Items->RunAutoPickup();
		}
	}
	TestEqual(TEXT("가까이 가니 사과가 가방에"), Bag->CountOf(TEXT("Apple")), Apples);
	TestEqual(TEXT("나뭇가지(나무)도 가방에"), Bag->CountOf(TEXT("Wood")), Branches);
	TestEqual(TEXT("땅에 남은 것 없음"), TestWorld.CountPickups(), 0);

	// 충격(기본 공격)으로도 흔든다 — 다른 나무
	AGrimReactiveProp* Tree2 = TestWorld.SpawnProp(TEXT("D33_AppleTree"), FVector(5000.f, 0.f, 0.f));
	UGrimElementalStatics::ApplyStimulusToActor(Tree2, GrimDressingTest::Stim(GrimMagicTags::Element_None, 1.f), Caster);
	TestTrue(TEXT("기본 공격 → 열매가 떨어졌다"), Tree2->GetElementalState()->HasState(GrimDressingTags::State_Spent));
	TestTrue(TEXT("기본 공격 보상도 땅에"), TestWorld.CountPickups(TEXT("Apple")) >= 2);

	// 게임 3일 뒤 다시 열린다(세계 공유 — 한 나무 하나의 상태)
	const double Day = Tree->GetRespawnDay();
	TestTrue(TEXT("재생 일이 적혔다"), Day > 0.0);
	TestFalse(TEXT("2.9 일엔 아직"), Tree->RespawnIfDue(Day - 0.1));
	TestTrue(TEXT("3일 뒤 다시 열린다"), Tree->RespawnIfDue(Day + 0.01));
	TestTrue(TEXT("열매가 다시 보인다"), Tree->IsAtInitialState() && !Tree->IsShowingAlt());

	// 세이브 왕복: 열매 없는 나무 + 재생 일
	UGrimElementalStatics::ApplyStimulusToActor(Tree, GrimDressingTest::Stim(GrimTags::Element_Wind, 1.f), Caster);
	const double SavedDay = Tree->GetRespawnDay();
	TArray<uint8> Bytes;
	TArray<uint8> StateBytes;
	{
		FMemoryWriter Writer(Bytes);
		Tree->WriteSaveData(Writer);
		FMemoryWriter StateWriter(StateBytes);
		Tree->GetElementalState()->WriteSaveData(StateWriter);
	}
	AGrimReactiveProp* Loaded = TestWorld.SpawnProp(TEXT("D33_AppleTree"), FVector(9000.f, 0.f, 0.f));
	const int32 PickupsBeforeLoad = TestWorld.CountPickups();
	// 상태는 상태 컴포넌트가 따로 읽는다 — 그때 새로 적히는 날(여기선 일부러 5일)을 세이브의 날이 덮어써야 한다
	UGrimDressingSettings* DressingSettings = GetMutableDefault<UGrimDressingSettings>();
	const float SavedDays = DressingSettings->ResourceRespawnGameDays;
	DressingSettings->ResourceRespawnGameDays = 5.f;
	{
		FMemoryReader StateReader(StateBytes);
		Loaded->GetElementalState()->ReadSaveData(StateReader, Loaded->GetElementalState()->GetSaveVersion());
	}
	DressingSettings->ResourceRespawnGameDays = SavedDays;
	TestTrue(TEXT("세이브: 열매 없는 나무로 읽힌다"), Loaded->GetElementalState()->HasState(GrimDressingTags::State_Spent));
	TestEqual(TEXT("세이브: 읽을 때 보상이 또 떨어지지 않는다"), TestWorld.CountPickups(), PickupsBeforeLoad);
	TestTrue(TEXT("상태를 먼저 읽으면 새 날이 적힌다"), Loaded->GetRespawnDay() > SavedDay + 1.0);
	{
		FMemoryReader Reader(Bytes);
		Loaded->ReadSaveData(Reader, Loaded->GetSaveVersion());
	}
	TestTrue(TEXT("세이브: 재생 일이 그대로"), FMath::IsNearlyEqual(Loaded->GetRespawnDay(), SavedDay, 1e-6));
	TestTrue(TEXT("세이브: 3일 뒤 다시 열린다"), Loaded->RespawnIfDue(SavedDay + 0.01));
	FGrimDressingData::Reset();
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDressingFirstSourcesTest, "Grimoire.Dressing.FirstSources", GrimDressingTest::Flags)
bool FGrimDressingFirstSourcesTest::RunTest(const FString& Parameters)
{
	// Q335 ① 금 간 항아리(솔) · Q336 들벌 둥지(꿀) · 손 채집점 넷+둘(허브 · 마나초 · 수초 · 밀 · 깨움콩 덤불 · 소금 바위)
	FGrimDressingData::Reset();
	for (const TPair<const TCHAR*, const TCHAR*>& Node : TArray<TPair<const TCHAR*, const TCHAR*>>{ { TEXT("D12_Herb"), TEXT("Herb") }, { TEXT("D12_Managrass"), TEXT("Managrass") },
		{ TEXT("D12_Waterweed"), TEXT("Waterweed") }, { TEXT("D12_Grain"), TEXT("Grain") }, { TEXT("D34_WakeBeanBush"), TEXT("WakeBeanSeed") }, { TEXT("D35_SaltRock"), TEXT("Salt") } })
	{
		const FGrimHarvestNodeRow* Row = FGrimDressingData::FindHarvestNode(FName(Node.Key));
		TestTrue(FString::Printf(TEXT("채집점 %s → %s(손 · 세계 공유 · 3일)"), Node.Key, Node.Value), Row && Row->Item == FName(Node.Value)
			&& Row->HitsToHarvest == 1 && Row->Ownership == EGrimHarvestOwnership::Shared && Row->ResetRule == EGrimPropReset::Respawn);
	}

	GrimDressingTest::FScopedGameWorld TestWorld;
	UWorld* World = TestWorld.World;
	AGameStateBase* GameState = World->SpawnActor<AGameStateBase>();
	World->SetGameState(GameState);
	AGrimPlayerState* PlayerState = World->SpawnActor<AGrimPlayerState>();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ADefaultPawn* Caster = World->SpawnActor<ADefaultPawn>(FVector(300.f, 0.f, 100.f), FRotator(0.f, 180.f, 0.f), Params);
	if (!TestNotNull(TEXT("플레이어"), PlayerState) || !TestNotNull(TEXT("폰"), Caster))
	{
		return false;
	}
	Caster->SetPlayerState(PlayerState);

	IConsoleVariable* ForceRoll = IConsoleManager::Get().FindConsoleVariable(TEXT("Grim.Dressing.ForceRewardRoll"));
	if (!TestNotNull(TEXT("점검용 굴림 고정 변수"), ForceRoll))
	{
		return false;
	}
	const float SavedRoll = ForceRoll->GetFloat();

	// 금 간 항아리: 바람에는 안 깨지고, 기본 공격(무속성 충격)에 깨진다. 굴림 0 = 표의 첫 보상(솔 1~5) — 한 무더기
	AGrimReactiveProp* Pot = TestWorld.SpawnProp(TEXT("D07_CrackedPot"), FVector::ZeroVector);
	UGrimElementalStatics::ApplyStimulusToActor(Pot, GrimDressingTest::Stim(GrimTags::Element_Wind, 1.f), Caster);
	TestFalse(TEXT("항아리는 바람에 안 깨진다"), Pot->GetElementalState()->HasState(GrimDressingTags::State_Broken));
	ForceRoll->Set(0.f, ECVF_SetByCode);
	UGrimElementalStatics::ApplyStimulusToActor(Pot, GrimDressingTest::Stim(GrimMagicTags::Element_None, 0.5f), Caster);
	TestTrue(TEXT("기본 공격 → 깨졌다(State.Broken)"), Pot->GetElementalState()->HasState(GrimDressingTags::State_Broken));
	TestTrue(TEXT("깨진 모습"), Pot->IsShowingAlt());
	int32 Sol = 0;
	for (TActorIterator<AGrimItemPickup> It(World); It; ++It)
	{
		Sol += It->GetItem().ItemId == FName(TEXT("Solidus")) ? It->GetItem().Count : 0;
	}
	TestTrue(FString::Printf(TEXT("솔 1~5 가 땅에(%d)"), Sol), Sol >= 1 && Sol <= 5);
	TestEqual(TEXT("솔은 한 무더기"), TestWorld.CountPickups(TEXT("Solidus")), 1);
	// 굴림 0.9 = 빈손(셋 중 둘)
	AGrimReactiveProp* Empty = TestWorld.SpawnProp(TEXT("D07_CrackedPot"), FVector(3000.f, 0.f, 0.f));
	ForceRoll->Set(0.9f, ECVF_SetByCode);
	UGrimElementalStatics::ApplyStimulusToActor(Empty, GrimDressingTest::Stim(GrimMagicTags::Element_None, 0.5f), Caster);
	TestTrue(TEXT("둘째 항아리도 깨졌다"), Empty->GetElementalState()->HasState(GrimDressingTags::State_Broken));
	TestEqual(TEXT("빈 항아리 — 솔이 더 없다"), TestWorld.CountPickups(TEXT("Solidus")), 1);
	ForceRoll->Set(SavedRoll, ECVF_SetByCode);
	TestTrue(TEXT("항아리는 게임 3일 뒤 다시 놓인다"), Pot->RespawnIfDue(Pot->GetRespawnDay() + 0.01) && !Pot->IsShowingAlt());

	// 들벌 둥지: 바람(0.6)에 흔들려 꿀 1~2 가 땅에(공격 채집), 다시 쳐도 더 안 나온다
	AGrimReactiveProp* Nest = TestWorld.SpawnProp(TEXT("D14_BeeNest"), FVector(-3000.f, 0.f, 150.f));
	UGrimElementalStatics::ApplyStimulusToActor(Nest, GrimDressingTest::Stim(GrimTags::Element_Wind, 0.6f), Caster);
	const int32 Honey = TestWorld.CountPickups(TEXT("Honey"));
	TestTrue(FString::Printf(TEXT("꿀 1~2 가 땅에(%d)"), Honey), Honey >= 1 && Honey <= 2);
	UGrimElementalStatics::ApplyStimulusToActor(Nest, GrimDressingTest::Stim(GrimMagicTags::Element_None, 1.f), Caster);
	TestEqual(TEXT("빈 둥지는 더 안 나온다"), TestWorld.CountPickups(TEXT("Honey")), Honey);
	FGrimDressingData::Reset();
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDressingHarvestTest, "Grimoire.Dressing.HarvestRespawn", GrimDressingTest::Flags)
bool FGrimDressingHarvestTest::RunTest(const FString& Parameters)
{
	FGrimDressingData::Reset();
	// 시간 재생 · 사람별 · 두 번 쳐야 하는 행을 시험 표로 더한다(나중의 나무 · 풀 채집 모양)
	TArray<FString> Problems;
	UDataTable* Harvest = FGrimDressingData::LoadCSV(GetDefault<UGrimDressingSettings>()->HarvestNodesCSV, FGrimHarvestNodeRow::StaticStruct(), Problems);
	if (!TestNotNull(TEXT("채집점 표"), Harvest))
	{
		return false;
	}
	FGrimHarvestNodeRow TreeLike = *Harvest->FindRow<FGrimHarvestNodeRow>(TEXT("D10_Branch1"), TEXT("test"));
	TreeLike.Ownership = EGrimHarvestOwnership::PerPlayer;
	TreeLike.HitsToHarvest = 2;
	TreeLike.ResetRule = EGrimPropReset::Seconds;
	TreeLike.ResetSeconds = 5.f;
	Harvest->AddRow(TEXT("Test_TreeLike"), TreeLike);
	// 수집품 모양(사람별) — Respawn 이라 적어도 다시 나지 않는다(Q153 「수집품은 사람별 한 번」)
	FGrimHarvestNodeRow Collectible = *Harvest->FindRow<FGrimHarvestNodeRow>(TEXT("D10_Pebble1"), TEXT("test"));
	Collectible.Ownership = EGrimHarvestOwnership::PerPlayer;
	Collectible.ResetRule = EGrimPropReset::Respawn;
	Harvest->AddRow(TEXT("Test_Collectible"), Collectible);
	TestTrue(TEXT("곁가지는 게임 일수 재생(Q153)"), Harvest->FindRow<FGrimHarvestNodeRow>(TEXT("D10_Branch1"), TEXT("test"))->ResetRule == EGrimPropReset::Respawn);
	FGrimDressingData::SetTablesForTest(nullptr, Harvest, nullptr);

	GrimDressingTest::FScopedGameWorld TestWorld;
	AGrimHarvestCell* Cell = TestWorld.World->SpawnActorDeferred<AGrimHarvestCell>(AGrimHarvestCell::StaticClass(), FTransform::Identity);
	Cell->AddPoint(TEXT("D10_Branch1"), FTransform(FVector(0.f, 0.f, 0.f)));
	Cell->AddPoint(TEXT("D10_Pebble1"), FTransform(FRotator::ZeroRotator, FVector(300.f, 0.f, 0.f), FVector(0.5f)));
	Cell->AddPoint(TEXT("Test_TreeLike"), FTransform(FVector(600.f, 0.f, 0.f)));
	Cell->AddPoint(TEXT("Test_Collectible"), FTransform(FVector(900.f, 0.f, 0.f)));
	Cell->FinishSpawning(FTransform::Identity);
	const double Today = AGrimHarvestCell::GetGameDayNow(TestWorld.World);
	const double Days = GetDefault<UGrimDressingSettings>()->ResourceRespawnGameDays;

	TestTrue(TEXT("점 0 보인다"), Cell->IsPointVisible(0));
	Cell->HarvestPoint(0, TEXT(""), nullptr);
	TestTrue(TEXT("공유 점은 누구에게나 거둔 것"), Cell->IsHarvestedFor(0, TEXT("A")) && Cell->IsHarvestedFor(0, TEXT("B")));
	TestFalse(TEXT("거둔 점은 숨는다(ISM 크기 0)"), Cell->IsPointVisible(0));
	TestEqual(TEXT("복제 기록 1"), Cell->GetHarvestedEntryCount(), 1);
	TestTrue(TEXT("기록이 복제 대상으로 표시됐다"), Cell->GetHarvested().Items[0].ReplicationID != INDEX_NONE);

	// 사람별 · 두 번
	Cell->HarvestPoint(2, TEXT("A"), nullptr);
	TestFalse(TEXT("한 번 친 것은 아직"), Cell->IsHarvestedFor(2, TEXT("A")));
	Cell->HarvestPoint(2, TEXT("A"), nullptr);
	TestTrue(TEXT("두 번 치면 A 몫은 거뒀다"), Cell->IsHarvestedFor(2, TEXT("A")));
	TestFalse(TEXT("B 몫은 그대로"), Cell->IsHarvestedFor(2, TEXT("B")));
	Cell->HarvestPoint(3, TEXT("A"), nullptr);
	TestTrue(TEXT("수집품: A 몫만"), Cell->IsHarvestedFor(3, TEXT("A")) && !Cell->IsHarvestedFor(3, TEXT("B")));

	// 세이브 왕복
	TArray<uint8> Bytes;
	{
		FMemoryWriter Writer(Bytes);
		Cell->WriteSaveData(Writer);
	}
	AGrimHarvestCell* Loaded = TestWorld.World->SpawnActorDeferred<AGrimHarvestCell>(AGrimHarvestCell::StaticClass(), FTransform::Identity);
	for (const FGrimHarvestPoint& Point : Cell->GetPoints())
	{
		Loaded->AddPoint(Point.Kind, Point.Transform);
	}
	Loaded->FinishSpawning(FTransform::Identity);
	{
		FMemoryReader Reader(Bytes);
		Loaded->ReadSaveData(Reader, Loaded->GetSaveVersion());
	}
	TestTrue(TEXT("세이브 왕복: 점 0 거둠"), Loaded->IsHarvestedFor(0, TEXT("")));
	TestTrue(TEXT("세이브 왕복: 점 2 는 A 몫만"), Loaded->IsHarvestedFor(2, TEXT("A")) && !Loaded->IsHarvestedFor(2, TEXT("B")));
	// 재생 일은 절대 게임 일로 저장된다 — 서버를 다시 켜도(시간 서브시스템이 누적 일수를 읽는다) 남은 날이 그대로
	TestEqual(TEXT("세이브 왕복: 2.9 일 뒤엔 아직"), Loaded->RespawnDueDays(Today + Days - 0.1), 0);
	TestEqual(TEXT("세이브 왕복: 3일 뒤 곁가지만 다시"), Loaded->RespawnDueDays(Today + Days + 0.01), 1);
	TestFalse(TEXT("세이브 왕복: 점 0 다시 났다"), Loaded->IsHarvestedFor(0, TEXT("")));

	// v1 세이브(아침 재생 시절 — 재생 일 없음): Respawn 공유 행은 읽은 때부터 다시 센다
	TArray<uint8> OldBytes;
	{
		FMemoryWriter Writer(OldBytes);
		int32 Count = 1;
		int32 Point = 0;
		FString Key;
		int32 Hits = 1;
		float Remaining = -1.f;
		Writer << Count << Point << Key << Hits << Remaining;
	}
	AGrimHarvestCell* Old = TestWorld.World->SpawnActorDeferred<AGrimHarvestCell>(AGrimHarvestCell::StaticClass(), FTransform::Identity);
	Old->AddPoint(TEXT("D10_Branch1"), FTransform(FVector::ZeroVector));
	Old->FinishSpawning(FTransform::Identity);
	{
		FMemoryReader Reader(OldBytes);
		Old->ReadSaveData(Reader, 1);
	}
	TestTrue(TEXT("v1: 거둔 채로 읽는다"), Old->IsHarvestedFor(0, TEXT("")));
	TestEqual(TEXT("v1: 3일 뒤 다시"), Old->RespawnDueDays(Today + Days + 0.01), 1);

	// 시간 재생(Seconds): 5초 뒤
	const double Now = TestWorld.World->GetTimeSeconds();
	Cell->RespawnDue(Now + 2.0);
	TestTrue(TEXT("2초 뒤엔 아직"), Cell->IsHarvestedFor(2, TEXT("A")));
	Cell->RespawnDue(Now + 6.0);
	TestFalse(TEXT("5초 지나면 다시 났다"), Cell->IsHarvestedFor(2, TEXT("A")));
	TestTrue(TEXT("일수 재생 점은 초로는 안 난다"), Cell->IsHarvestedFor(0, TEXT("")));

	// 아침에는 안 난다 — 게임 3일 뒤(Q153)
	Cell->HandleDawn();
	TestTrue(TEXT("아침에는 곁가지가 그대로"), Cell->IsHarvestedFor(0, TEXT("")));
	TestEqual(TEXT("2.9 일 뒤엔 아직"), Cell->RespawnDueDays(Today + Days - 0.1), 0);
	TestEqual(TEXT("3일 뒤 곁가지 하나 다시(수집품은 아님)"), Cell->RespawnDueDays(Today + Days + 0.01), 1);
	TestFalse(TEXT("곁가지가 다시 났다"), Cell->IsHarvestedFor(0, TEXT("")));
	TestTrue(TEXT("다시 보인다"), Cell->IsPointVisible(0));
	TestEqual(TEXT("수집품은 100일 뒤에도 안 난다"), Cell->RespawnDueDays(Today + 100.0), 0);
	TestTrue(TEXT("수집품은 A 몫 그대로"), Cell->IsHarvestedFor(3, TEXT("A")));

	FGrimDressingData::Reset();
	return true;
}

// 액터마다 처음 상태(12-09, 갈래 R): 표에서는 꺼진 돌 등잔(D04)을 어떤 자리에서는 켜진 채 시작 — 되돌림 · 세이브 · IsAtInitialState 가 그 액터의 처음 상태를 따른다
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDressingInitialOverrideTest, "Grimoire.Dressing.InitialOverride", GrimDressingTest::Flags)
bool FGrimDressingInitialOverrideTest::RunTest(const FString& Parameters)
{
	FGrimDressingData::Reset();
	TestTrue(TEXT("덮어쓰기 켬 복제"), GrimDressingTest::HasReplicatedProperty(AGrimReactiveProp::StaticClass(), TEXT("bOverrideInitialState")));
	TestTrue(TEXT("덮어쓴 상태 복제"), GrimDressingTest::HasReplicatedProperty(AGrimReactiveProp::StaticClass(), TEXT("InitialStateOverride")));
	TestTrue(TEXT("덮어쓴 세기 복제"), GrimDressingTest::HasReplicatedProperty(AGrimReactiveProp::StaticClass(), TEXT("InitialIntensityOverride")));

	GrimDressingTest::FScopedGameWorld TestWorld;
	auto SpawnLitLamp = [&](const FVector& Location)
	{
		const FTransform Transform(Location);
		AGrimReactiveProp* Prop = TestWorld.World->SpawnActorDeferred<AGrimReactiveProp>(AGrimReactiveProp::StaticClass(), Transform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		Prop->SetPropId(TEXT("D04_StoneLamp"));
		Prop->SetInitialStateOverride(GrimTags::State_Burning, 1.f);
		Prop->FinishSpawning(Transform);
		return Prop;
	};

	// 표대로인 등잔과 켜진 채 시작하는 등잔
	AGrimReactiveProp* Plain = TestWorld.SpawnProp(TEXT("D04_StoneLamp"), FVector(0.f, 0.f, 0.f));
	AGrimReactiveProp* Lit = SpawnLitLamp(FVector(500.f, 0.f, 0.f));
	FGameplayTag Initial;
	float Intensity = 0.f;
	TestFalse(TEXT("표대로: 처음 상태 없음"), Plain->GetInitialState(Initial, Intensity));
	TestFalse(TEXT("표대로: 꺼진 채 시작"), Plain->GetElementalState()->HasState(GrimTags::State_Burning));
	TestTrue(TEXT("표대로: 처음 상태"), Plain->IsAtInitialState());
	TestTrue(TEXT("덮어쓰기: 처음 상태 = 불 1"), Lit->GetInitialState(Initial, Intensity) && Initial == GrimTags::State_Burning && FMath::IsNearlyEqual(Intensity, 1.f));
	TestTrue(TEXT("덮어쓰기: 켜진 채 시작"), Lit->GetElementalState()->HasState(GrimTags::State_Burning));
	TestTrue(TEXT("덮어쓰기: 켜진 것이 처음 상태"), Lit->IsAtInitialState());

	// 물에 꺼지면 처음이 아니고, 아침에 켜진 채로 돌아간다(표대로인 등잔은 아침에 꺼진다)
	UGrimElementalStatics::ApplyStimulusToActor(Lit, GrimDressingTest::Stim(GrimTags::Element_Water, 1.f), nullptr);
	TestFalse(TEXT("덮어쓰기: 물에 꺼진다"), Lit->GetElementalState()->HasState(GrimTags::State_Burning));
	TestFalse(TEXT("덮어쓰기: 꺼진 것은 처음이 아니다"), Lit->IsAtInitialState());
	UGrimElementalStatics::ApplyStimulusToActor(Plain, GrimDressingTest::Stim(GrimTags::Element_Fire, 1.f), nullptr);
	TestFalse(TEXT("표대로: 켜진 것은 처음이 아니다"), Plain->IsAtInitialState());
	Lit->HandleDawn();
	Plain->HandleDawn();
	TestTrue(TEXT("덮어쓰기: 아침에 다시 켜진다"), Lit->GetElementalState()->HasState(GrimTags::State_Burning) && Lit->IsAtInitialState());
	TestFalse(TEXT("덮어쓰기: 젖음도 걷힌다"), Lit->GetElementalState()->HasState(GrimTags::State_Wet));
	TestTrue(TEXT("표대로: 아침에 꺼진다"), !Plain->GetElementalState()->HasState(GrimTags::State_Burning) && Plain->IsAtInitialState());

	// 세이브 왕복: 꺼진 채 저장 → 켜진 채 시작하는 새 등잔에 읽으면 꺼진 채, 아침에 다시 켜진다
	UGrimElementalStatics::ApplyStimulusToActor(Lit, GrimDressingTest::Stim(GrimTags::Element_Wind, 3.f), nullptr);
	TestFalse(TEXT("돌풍에 꺼진다"), Lit->GetElementalState()->HasState(GrimTags::State_Burning));
	auto RoundTrip = [&](AGrimReactiveProp* From)
	{
		TArray<uint8> StateBytes;
		TArray<uint8> PropBytes;
		{
			FMemoryWriter StateWriter(StateBytes);
			From->GetElementalState()->WriteSaveData(StateWriter);
			FMemoryWriter PropWriter(PropBytes);
			From->WriteSaveData(PropWriter);
		}
		AGrimReactiveProp* Loaded = SpawnLitLamp(From->GetActorLocation() + FVector(0.f, 300.f, 0.f));
		FMemoryReader StateReader(StateBytes);
		Loaded->GetElementalState()->ReadSaveData(StateReader, Loaded->GetElementalState()->GetSaveVersion());
		FMemoryReader PropReader(PropBytes);
		Loaded->ReadSaveData(PropReader, Loaded->GetSaveVersion());
		return Loaded;
	};
	AGrimReactiveProp* LoadedOff = RoundTrip(Lit);
	TestFalse(TEXT("세이브: 꺼진 채 읽힌다"), LoadedOff->GetElementalState()->HasState(GrimTags::State_Burning));
	TestFalse(TEXT("세이브: 꺼진 것은 처음이 아니다"), LoadedOff->IsAtInitialState());
	LoadedOff->HandleDawn();
	TestTrue(TEXT("세이브: 아침에 다시 켜진다"), LoadedOff->GetElementalState()->HasState(GrimTags::State_Burning) && LoadedOff->IsAtInitialState());
	AGrimReactiveProp* LoadedOn = RoundTrip(LoadedOff);
	TestTrue(TEXT("세이브: 켜진 채 저장하면 켜진 채"), LoadedOn->GetElementalState()->HasState(GrimTags::State_Burning) && LoadedOn->IsAtInitialState());

	// 빈 태그로 덮어쓰기 = 아무 상태 없이 시작(표에서 시든 꽃 D03 을 이 자리만 멀쩡하게)
	AGrimReactiveProp* Flower = TestWorld.World->SpawnActorDeferred<AGrimReactiveProp>(AGrimReactiveProp::StaticClass(), FTransform(FVector(1500.f, 0.f, 0.f)));
	Flower->SetPropId(TEXT("D03_ThirstyFlower"));
	Flower->SetInitialStateOverride(FGameplayTag(), 0.f);
	Flower->FinishSpawning(FTransform(FVector(1500.f, 0.f, 0.f)));
	TestFalse(TEXT("빈 덮어쓰기: 시들지 않은 채 시작"), Flower->GetElementalState()->HasState(GrimDressingTags::State_Wilted));
	TestTrue(TEXT("빈 덮어쓰기: 그것이 처음 상태"), Flower->IsAtInitialState());
	Flower->ClearInitialStateOverride();
	TestTrue(TEXT("덮어쓰기를 끄면 표의 처음 상태(시듦)"), Flower->GetInitialState(Initial, Intensity) && Initial == GrimDressingTags::State_Wilted);
	TestFalse(TEXT("덮어쓰기를 끄면 시들지 않은 지금은 처음이 아니다"), Flower->IsAtInitialState());
	FGrimDressingData::Reset();
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDressingReplicationTest, "Grimoire.Dressing.Replication", GrimDressingTest::Flags)
bool FGrimDressingReplicationTest::RunTest(const FString& Parameters)
{
	FGrimDressingData::Reset();
	// 설정: 복제 · 휴면 · 복제 속성(성능 규칙 18 — 상태가 바뀔 때만 깨어난다)
	const AGrimReactiveProp* PropCDO = GetDefault<AGrimReactiveProp>();
	TestTrue(TEXT("소품은 복제된다"), PropCDO->GetIsReplicated());
	TestTrue(TEXT("소품은 휴면(DormantAll)"), PropCDO->NetDormancy == DORM_DormantAll);
	TestTrue(TEXT("소품은 날려 간 자리를 복제한다"), PropCDO->IsReplicatingMovement());
	TestFalse(TEXT("소품은 틱으로 시작하지 않는다"), PropCDO->PrimaryActorTick.bStartWithTickEnabled);
	TestTrue(TEXT("PropId 복제"), GrimDressingTest::HasReplicatedProperty(AGrimReactiveProp::StaticClass(), TEXT("PropId")));
	TestTrue(TEXT("주운 사람 복제"), GrimDressingTest::HasReplicatedProperty(AGrimReactiveProp::StaticClass(), TEXT("CollectedBy")));
	TestTrue(TEXT("상태 컴포넌트는 복제된다"), PropCDO->GetElementalState() && PropCDO->GetElementalState()->GetIsReplicated());

	const AGrimHarvestCell* CellCDO = GetDefault<AGrimHarvestCell>();
	TestTrue(TEXT("셀은 복제된다"), CellCDO->GetIsReplicated());
	TestTrue(TEXT("셀은 휴면"), CellCDO->NetDormancy == DORM_DormantAll);
	TestTrue(TEXT("거둔 점 FastArray 복제"), GrimDressingTest::HasReplicatedProperty(AGrimHarvestCell::StaticClass(), TEXT("Harvested")));
	TestFalse(TEXT("셀은 틱이 없다"), CellCDO->PrimaryActorTick.bCanEverTick);

	// 서버 셀 → 클라이언트 셀: 복제 콜백(PostReplicatedAdd)으로 클라이언트 모습이 따라온다
	GrimDressingTest::FScopedGameWorld TestWorld;
	auto MakeCell = [&]()
	{
		AGrimHarvestCell* Cell = TestWorld.World->SpawnActorDeferred<AGrimHarvestCell>(AGrimHarvestCell::StaticClass(), FTransform::Identity);
		Cell->AddPoint(TEXT("D10_Branch2"), FTransform(FVector(0.f, 0.f, 0.f)));
		Cell->AddPoint(TEXT("D10_Pebble2"), FTransform(FVector(200.f, 0.f, 0.f)));
		Cell->FinishSpawning(FTransform::Identity);
		return Cell;
	};
	AGrimHarvestCell* Server = MakeCell();
	AGrimHarvestCell* Client = MakeCell();
	Server->HarvestPoint(1, TEXT(""), nullptr);
	Client->ApplyReplicatedForTest(Server->GetHarvested());
	TestFalse(TEXT("클라이언트: 거둔 점이 숨었다"), Client->IsPointVisible(1));
	TestTrue(TEXT("클라이언트: 다른 점은 그대로"), Client->IsPointVisible(0));
	Server->RespawnDueDays(AGrimHarvestCell::GetGameDayNow(TestWorld.World) + GetDefault<UGrimDressingSettings>()->ResourceRespawnGameDays + 0.01);
	Client->ApplyReplicatedForTest(Server->GetHarvested());
	TestTrue(TEXT("클라이언트: 3일 뒤 다시 보인다"), Client->IsPointVisible(1));

	// 소품 상태 → 클라이언트 모습: 상태 컴포넌트의 복제 콜백(HandleReplicatedStateChange)이 같은 델리게이트를 부른다
	AGrimReactiveProp* Cotton = TestWorld.SpawnProp(TEXT("D01_WindCotton"), FVector::ZeroVector);
	Cotton->GetElementalState()->HandleReplicatedStateChange(GrimDressingTags::State_Spent, 0.f, 1.f);
	TestFalse(TEXT("복제 콜백만으로는 서버 상태를 바꾸지 않는다"), Cotton->GetElementalState()->HasState(GrimDressingTags::State_Spent));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimDressingVeilTest, "Grimoire.Dressing.Veil", GrimDressingTest::Flags)
bool FGrimDressingVeilTest::RunTest(const FString& Parameters)
{
	// 바람솜 막(D01_CottonVeil): 처음에는 폰을 막고, 바람에 걷히면(몸이 숨는 바뀐 모습) 지나갈 수 있다. 다시 나지 않는다
	FGrimDressingData::Reset();
	GrimDressingTest::FScopedGameWorld TestWorld;
	AGrimReactiveProp* Veil = TestWorld.SpawnProp(TEXT("D01_CottonVeil"), FVector(0.f, 0.f, 0.f));
	AGrimReactiveProp* Lamp = TestWorld.SpawnProp(TEXT("D04_StoneLamp"), FVector(800.f, 0.f, 0.f));
	if (!TestNotNull(TEXT("막 행이 있다"), Veil ? Veil->GetRow() : nullptr))
	{
		return false;
	}
	auto Blocker = [](AGrimReactiveProp* Prop) { return Cast<UBoxComponent>(Prop->GetDefaultSubobjectByName(TEXT("PawnBlocker"))); };
	TestTrue(TEXT("처음: 폰을 막는다"), Blocker(Veil)->IsCollisionEnabled() && Blocker(Veil)->GetCollisionResponseToChannel(ECC_Pawn) == ECR_Block);
	TestTrue(TEXT("처음: 다시 나지 않는 막"), Veil->GetRow()->ResetRule == EGrimPropReset::Never);
	TestTrue(TEXT("처음: 락온 후보"), Veil->CanBeTargetedBy(nullptr));

	UGrimElementalStatics::ApplyStimulusToActor(Veil, GrimDressingTest::Stim(GrimTags::Element_Wind, 1.f), nullptr);
	TestTrue(TEXT("바람: 걷혔다(State.Spent)"), Veil->GetElementalState()->HasState(GrimDressingTags::State_Spent));
	TestFalse(TEXT("바람: 이제 막지 않는다"), Blocker(Veil)->IsCollisionEnabled());
	TestFalse(TEXT("바람: 걷힌 막은 락온 후보가 아니다"), Veil->CanBeTargetedBy(nullptr));

	// 몸이 숨지 않는 바뀐 모습(등잔 켜짐)은 그대로 막는다 — 등잔은 행 bBlocksPawn(맞음 상자)
	UGrimElementalStatics::ApplyStimulusToActor(Lamp, GrimDressingTest::Stim(GrimTags::Element_Fire, 1.f), nullptr);
	const UBoxComponent* LampHit = Cast<UBoxComponent>(Lamp->GetDefaultSubobjectByName(TEXT("HitBox")));
	TestTrue(TEXT("켜진 등잔은 여전히 폰을 막는다"), LampHit && LampHit->GetCollisionResponseToChannel(ECC_Pawn) == ECR_Block);
	TestTrue(TEXT("켜진 등잔은 여전히 락온 후보(끌 수 있다)"), Lamp->CanBeTargetedBy(nullptr));
	return true;
}

#endif

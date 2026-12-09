#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Enchant/GrimEnchantAttributeSet.h"
#include "Enchant/GrimEnchantEffects.h"
#include "Enchant/GrimEnchantMath.h"
#include "Enchant/GrimEnchantService.h"
#include "Enchant/GrimEnchantSettings.h"
#include "Base/GrimBaseSettings.h"
#include "Base/GrimEquipmentComponent.h"
#include "Core/GrimGameplayTags.h"
#include "Core/GrimPlayerState.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemSettings.h"
#include "Magic/GrimMagicAttributeSet.h"
#include "Magic/GrimMagicEffects.h"
#include "Magic/GrimMagicTags.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

namespace GrimEnchantTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	/** 게임 세계 하나(BeginPlay 까지 — 플레이어 컴포넌트를 서브시스템이 붙인다) */
	struct FEnchantTestWorld
	{
		UWorld* World = nullptr;

		FEnchantTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimEnchantTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FEnchantTestWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}

		/** 장비 · 가방이 붙은 플레이어(서클 1, 마나 500) */
		AGrimPlayerState* SpawnPlayer()
		{
			AGrimPlayerState* PlayerState = World->SpawnActor<AGrimPlayerState>();
			if (!PlayerState)
			{
				return nullptr;
			}
			UAbilitySystemComponent* ASC = PlayerState->GetAbilitySystemComponent();
			ASC->InitAbilityActorInfo(PlayerState, PlayerState);
			if (!ASC->GetSet<UGrimMagicAttributeSet>())
			{
				ASC->AddSpawnedAttribute(PlayerState->GetMagicSet());
			}
			ASC->SetNumericAttributeBase(UGrimMagicAttributeSet::GetCircleAttribute(), 1.f);
			ASC->SetNumericAttributeBase(UGrimMagicAttributeSet::GetMaxManaAttribute(), 500.f);
			ASC->SetNumericAttributeBase(UGrimMagicAttributeSet::GetManaAttribute(), 500.f);
			return PlayerState;
		}

		/** 피해를 받을 과녁(ASC + 마법 · 생존 어트리뷰트, 체력 10000) */
		UAbilitySystemComponent* SpawnTarget()
		{
			AActor* Actor = World->SpawnActor<AActor>();
			UAbilitySystemComponent* ASC = NewObject<UAbilitySystemComponent>(Actor, TEXT("ASC"));
			ASC->RegisterComponent();
			ASC->AddAttributeSetSubobject(NewObject<UGrimMagicAttributeSet>(Actor));
			ASC->AddAttributeSetSubobject(NewObject<UGrimVitalAttributeSet>(Actor));
			ASC->InitAbilityActorInfo(Actor, Actor);
			ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetMaxHealthAttribute(), 10000.f);
			ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHealthAttribute(), 10000.f);
			return ASC;
		}
	};

	/** Source 가 Target 에 그 속성 마법 피해 Base 를 준다 → 줄어든 체력 */
	float DealDamage(UAbilitySystemComponent* Source, UAbilitySystemComponent* Target, const FGameplayTag& Element, float Base)
	{
		const float Before = Target->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute());
		FGameplayEffectSpecHandle Damage = Source->MakeOutgoingSpec(UGrimGE_SpellDamage::StaticClass(), 1.f, Source->MakeEffectContext());
		Damage.Data->SetSetByCallerMagnitude(GrimMagicTags::SetByCaller_Damage, Base);
		if (Element.IsValid())
		{
			Damage.Data->AddDynamicAssetTag(Element);
		}
		Source->ApplyGameplayEffectSpecToTarget(*Damage.Data.Get(), Target);
		return Before - Target->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute());
	}

	/** 그 인챈트가 그 칸 후보에 나오는 씨앗을 찾아 둔다(콘솔 Grim.Enchant.Want 와 같은 방법). 못 찾으면 0 */
	int32 FindSeedFor(UGrimEquipmentComponent& Equipment, EGrimEquipSlot Slot, FName WantId, int32& OutIndex)
	{
		const int32 Circle = GrimEnchantService::GetCircleOf(Equipment);
		for (int32 Seed = 1; Seed < 20000; ++Seed)
		{
			const FGrimEnchantSlotView View = GrimEnchantService::BuildView(Equipment, Slot, Circle, Seed);
			OutIndex = View.Candidates.IndexOfByPredicate([WantId](const FGrimEnchantCandidate& Candidate) { return Candidate.Visible.Id == WantId; });
			if (OutIndex != INDEX_NONE)
			{
				Equipment.SetEnchantSeed(Seed);
				return Seed;
			}
		}
		return 0;
	}

	/** 가방에 인챈트 값(각인석 · 재료)을 넉넉히 */
	void GiveCost(UGrimInventoryComponent& Bag)
	{
		Bag.AddItem(FGrimItemInstance(TEXT("EnchantStone"), 10));
		Bag.AddItem(FGrimItemInstance(TEXT("Managrass"), 10));
		Bag.AddItem(FGrimItemInstance(TEXT("KelpieMane"), 10));
		Bag.AddItem(FGrimItemInstance(TEXT("Herb"), 10));
	}
}

// 표: Enchants.csv 52줄(켬 28 — 얼음 · 흑마법 증폭 · 저항은 그 마법이 생길 때까지 끔, 12-09 결정) · 단계 3 · 문제 없음, 장비 표의 칸 · 최고 단계, 기본 완드 400(Q443) · 참나무 완드 600(Q446 ② 12-09).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimEnchantTableTest, "Grimoire.Enchant.Table", GrimEnchantTestsLocal::Flags)
bool FGrimEnchantTableTest::RunTest(const FString& Parameters)
{
	const UGrimEnchantSettings* Settings = UGrimEnchantSettings::Get();
	FString EnchantsText, LevelsText;
	TestTrue(TEXT("Enchants.csv 열기"), UGrimItemSettings::LoadContentFile(Settings->EnchantsCSV, EnchantsText));
	TestTrue(TEXT("EnchantLevels.csv 열기"), UGrimItemSettings::LoadContentFile(Settings->LevelsCSV, LevelsText));
	FGrimEnchantDatabase Database;
	TArray<FString> Problems;
	TestTrue(TEXT("표 문제 없음"), FGrimEnchantDatabase::BuildFromCSV(EnchantsText, LevelsText, Database, Problems));
	for (const FString& Problem : Problems)
	{
		AddError(Problem);
	}
	TestEqual(TEXT("인챈트 52줄"), Database.Enchants.Num(), 52);
	TestEqual(TEXT("오픈 베타 켠 줄 28"), Database.CountEnabled(), 28);
	for (const TCHAR* Off : { TEXT("Amplify.Ice"), TEXT("Amplify.Hex"), TEXT("Resist.Ice"), TEXT("Resist.Hex") })
	{
		const FGrimEnchantDefinition* Def = Database.Find(FName(Off));
		TestTrue(*FString::Printf(TEXT("%s 꺼짐(그 마법이 생길 때까지)"), Off), Def && !Def->Row.bEnabled);
	}
	TestEqual(TEXT("단계 3(Ⅰ~Ⅲ)"), Database.GetLevelCount(), 3);
	TestEqual(TEXT("단계 글자"), Database.GetLevelText(1), FString(TEXT("Ⅰ")));

	const FGrimEnchantDefinition* Fire = Database.Find(TEXT("Amplify.Fire"));
	if (TestNotNull(TEXT("불 증폭"), Fire))
	{
		TestEqual(TEXT("불 증폭 Ⅰ = 8"), Fire->GetValue(1), 8.f);
		TestEqual(TEXT("불 증폭 Ⅲ = 20"), Fire->GetValue(3), 20.f);
		TestTrue(TEXT("완드에만"), Fire->CanGoOn(EGrimEquipSlot::Wand) && !Fire->CanGoOn(EGrimEquipSlot::Body));
		TestEqual(TEXT("능력치 Fire.Power"), Fire->Stats.Num() > 0 ? Fire->Stats[0] : NAME_None, FName(TEXT("Fire.Power")));
	}
	// 켠 줄은 모두 효과 코드가 있는 능력치(표 검사와 같은 것을 한 번 더 — 줄을 켜기만 하고 효과를 잊지 않게).
	for (const TPair<FName, FGrimEnchantDefinition>& Pair : Database.Enchants)
	{
		if (Pair.Value.Row.bEnabled)
		{
			for (const FName Stat : Pair.Value.Stats)
			{
				TestTrue(*FString::Printf(TEXT("%s 의 능력치 %s 지원"), *Pair.Key.ToString(), *Stat.ToString()), GrimEnchantStats::IsSupported(Stat));
			}
		}
	}

	struct FGear { const TCHAR* Id; float Durability; };
	for (const FGear& Gear : { FGear{ TEXT("Wand_Basic"), 400.f }, FGear{ TEXT("Wand_Oak"), 600.f }, FGear{ TEXT("FurHood"), 120.f }, FGear{ TEXT("HideRobe"), 200.f },
		FGear{ TEXT("WildgrassRing"), 120.f }, FGear{ TEXT("KelpieCloak"), 150.f }, FGear{ TEXT("AntlerNecklace"), 120.f } })
	{
		const FGrimEquipmentDefinition* Def = UGrimBaseSettings::GetDatabase().FindEquipment(Gear.Id);
		if (TestNotNull(Gear.Id, Def))
		{
			TestEqual(*FString::Printf(TEXT("%s 인챈트 칸 1"), Gear.Id), Def->Row.EnchantSlots, 1);
			TestEqual(*FString::Printf(TEXT("%s 최고 단계 Ⅰ"), Gear.Id), Def->Row.MaxEnchantLevel, 1);
			TestEqual(*FString::Printf(TEXT("%s 내구도"), Gear.Id), Def->Row.MaxDurability, Gear.Durability);
		}
	}

	// 공격 태그 → 속성 키(정확히 같은 태그만, 없으면 무속성)
	TestEqual(TEXT("불"), Settings->GetElementKey(GrimTags::Element_Fire), FName(TEXT("Fire")));
	TestEqual(TEXT("물"), Settings->GetElementKey(FGameplayTag::RequestGameplayTag(TEXT("Element.Water"))), FName(TEXT("Water")));
	TestEqual(TEXT("얼음은 물과 따로"), Settings->GetElementKeyByName(TEXT("Element.Water.Ice")), FName(TEXT("Ice")));
	TestEqual(TEXT("신성"), Settings->GetElementKey(FGameplayTag::RequestGameplayTag(TEXT("Element.Light.Holy"))), FName(TEXT("Holy")));
	TestEqual(TEXT("무속성 태그"), Settings->GetElementKey(FGameplayTag::RequestGameplayTag(TEXT("Element.None"))), FName(TEXT("Arcane")));
	TestEqual(TEXT("태그 없음 = 무속성"), Settings->GetElementKey(FGameplayTag()), FName(TEXT("Arcane")));
	TestEqual(TEXT("각인석"), Settings->StoneItem, FName(TEXT("EnchantStone")));
	TestNotNull(TEXT("각인석 아이템"), UGrimItemSettings::GetDatabase().Find(Settings->StoneItem));
	TestNotNull(TEXT("기본 재료 아이템"), UGrimItemSettings::GetDatabase().Find(FName(*Settings->DefaultMaterial)));
	return true;
}

// 후보: 장비 7종 모두 셋, 켠 줄 · 그 부위만, 같은 씨앗 = 같은 후보, 묶음(Q16)은 하나만(덤 포함), 이미 붙은 묶음은 빠진다.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimEnchantRollTest, "Grimoire.Enchant.Roll", GrimEnchantTestsLocal::Flags)
bool FGrimEnchantRollTest::RunTest(const FString& Parameters)
{
	const FGrimEnchantDatabase& Database = UGrimEnchantSettings::GetDatabase();
	for (const TCHAR* GearId : { TEXT("Wand_Basic"), TEXT("Wand_Oak"), TEXT("FurHood"), TEXT("HideRobe"), TEXT("WildgrassRing"), TEXT("KelpieCloak"), TEXT("AntlerNecklace") })
	{
		const FGrimEquipmentDefinition* Gear = UGrimBaseSettings::GetDatabase().FindEquipment(GearId);
		if (!TestNotNull(GearId, Gear))
		{
			continue;
		}
		for (uint32 Seed = 1; Seed <= 50; ++Seed)
		{
			FGrimEnchantRollInput Input;
			Input.Slot = Gear->Row.Slot;
			Input.EnchantSlots = Gear->Row.EnchantSlots;
			Input.MaxLevel = GrimEnchantMath::GetRollMaxLevel(Database, Gear->Row.MaxEnchantLevel, Gear->Row.Tier, 1);
			Input.Seed = GrimEnchantMath::MakeRollSeed(static_cast<int32>(Seed * 7919u), Gear->ItemId, Gear->Row.Slot, 0);
			const TArray<FGrimEnchantCandidate> Candidates = GrimEnchantMath::RollCandidates(Database, Input);
			if (Seed == 1)
			{
				TestEqual(*FString::Printf(TEXT("%s 후보 셋"), GearId), Candidates.Num(), 3);
			}
			TSet<FName> Ids;
			for (const FGrimEnchantCandidate& Candidate : Candidates)
			{
				const FGrimEnchantDefinition* Def = Database.Find(Candidate.Visible.Id);
				TestTrue(*FString::Printf(TEXT("%s %s 켠 줄 · 그 부위"), GearId, *Candidate.Visible.Id.ToString()), Def && Def->CanRollOnTable() && Def->CanGoOn(Gear->Row.Slot));
				TestEqual(*FString::Printf(TEXT("%s 단계 Ⅰ(칸 1 · 최고 Ⅰ)"), GearId), Candidate.Visible.Level, 1);
				TestEqual(*FString::Printf(TEXT("%s 칸 1 이면 덤 없음"), GearId), Candidate.Bonus.Num(), 0);
				Ids.Add(Candidate.Visible.Id);
			}
			TestEqual(*FString::Printf(TEXT("%s 후보는 서로 다르다"), GearId), Ids.Num(), Candidates.Num());
			// 같은 씨앗 = 같은 후보(클라이언트 화면 = 서버)
			const TArray<FGrimEnchantCandidate> Again = GrimEnchantMath::RollCandidates(Database, Input);
			bool bSame = Again.Num() == Candidates.Num();
			for (int32 Index = 0; bSame && Index < Again.Num(); ++Index)
			{
				bSame = Again[Index].Visible == Candidates[Index].Visible;
			}
			TestTrue(*FString::Printf(TEXT("%s 같은 씨앗 같은 후보"), GearId), bSame);
		}
	}
	// 꺼진 줄은 안 나온다: 끈 줄(예 Lifesteal …)이 표에 있다는 것과, 수많은 굴림에서 나오지 않는다는 것.
	int32 Disabled = 0;
	for (const TPair<FName, FGrimEnchantDefinition>& Pair : Database.Enchants)
	{
		Disabled += Pair.Value.Row.bEnabled ? 0 : 1;
	}
	TestEqual(TEXT("끈 줄 24"), Disabled, 24);

	// 묶음: 칸 둘(가정)인 몸 장비 — 보이는 것과 덤이 같은 묶음이 아니고, 따뜻함 · 시원함이 함께 나오지 않는다.
	int32 BonusSeen = 0;
	for (uint32 Seed = 1; Seed <= 500; ++Seed)
	{
		FGrimEnchantRollInput Input;
		Input.Slot = EGrimEquipSlot::Body;
		Input.EnchantSlots = 2;
		Input.MaxLevel = 1;
		Input.Seed = Seed * 2654435761u;
		Input.BonusChance = 1.f;
		for (const FGrimEnchantCandidate& Candidate : GrimEnchantMath::RollCandidates(Database, Input))
		{
			TArray<FGrimEnchantRef> All = Candidate.Bonus;
			All.Add(Candidate.Visible);
			BonusSeen += Candidate.Bonus.Num();
			TestFalse(TEXT("한 장비에 같은 묶음 둘 없음"), GrimEnchantMath::HasConflict(Database, All));
			const bool bWarm = All.ContainsByPredicate([](const FGrimEnchantRef& Ref) { return Ref.Id == TEXT("Warmth"); });
			const bool bCool = All.ContainsByPredicate([](const FGrimEnchantRef& Ref) { return Ref.Id == TEXT("Coolness"); });
			TestFalse(TEXT("따뜻함 · 시원함은 함께 붙지 않는다"), bWarm && bCool);
		}
	}
	TestTrue(TEXT("빈칸이 남으면 덤이 붙는다(확률 1)"), BonusSeen > 0);

	// 이미 따뜻함이 붙었으면 시원함(같은 체온 묶음)은 후보에 없고, 빠진 묶음으로 보인다.
	{
		FGrimEnchantRollInput Input;
		Input.Slot = EGrimEquipSlot::Body;
		Input.EnchantSlots = 2;
		Input.MaxLevel = 1;
		Input.Existing = { FGrimEnchantRef(TEXT("Warmth"), 1) };
		for (uint32 Seed = 1; Seed <= 300; ++Seed)
		{
			Input.Seed = Seed * 40503u;
			for (const FGrimEnchantCandidate& Candidate : GrimEnchantMath::RollCandidates(Database, Input))
			{
				TestTrue(TEXT("체온 묶음은 이미 있다"), Candidate.Visible.Id != TEXT("Coolness") && Candidate.Visible.Id != TEXT("Warmth"));
			}
		}
		bool bClimateExcluded = false;
		for (const TPair<FName, TArray<FName>>& Pair : GrimEnchantMath::GetGroupExclusions(Database, EGrimEquipSlot::Body, Input.Existing))
		{
			bClimateExcluded |= Pair.Key == TEXT("Climate") && Pair.Value.Contains(TEXT("Coolness"));
		}
		TestTrue(TEXT("빠진 묶음 줄에 체온(시원함)"), bClimateExcluded);
	}
	// 플레이어 씨앗이 바뀌면 다음 후보도 바뀐다(같지 않은 경우가 있다).
	TestNotEqual(TEXT("다음 씨앗은 다르다"), GrimEnchantMath::NextPlayerSeed(12345), 12345);
	return true;
}

// 순수 계산: 주는 · 받는 피해 배율, 상한, 받는 피해 바닥(50 %), 견고, 이름 · 글.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimEnchantMathTest, "Grimoire.Enchant.Math", GrimEnchantTestsLocal::Flags)
bool FGrimEnchantMathTest::RunTest(const FString& Parameters)
{
	const FGrimEnchantDatabase& Database = UGrimEnchantSettings::GetDatabase();
	TestEqual(TEXT("불 증폭 Ⅰ = ×1.08"), GrimEnchantMath::GetOutgoingScale(8.f, 0.f), 1.08f, KINDA_SMALL_NUMBER);
	TestEqual(TEXT("속성 + 마법 전체는 더한다"), GrimEnchantMath::GetOutgoingScale(8.f, 3.f), 1.11f, KINDA_SMALL_NUMBER);
	TestEqual(TEXT("받는 피해 −8 %"), GrimEnchantMath::GetIncomingScale(-8.f, 0.f, 0.5f), 0.92f, KINDA_SMALL_NUMBER);
	TestEqual(TEXT("속성 · 보호는 곱한다"), GrimEnchantMath::GetIncomingScale(-20.f, -10.f, 0.5f), 0.72f, KINDA_SMALL_NUMBER);
	TestEqual(TEXT("전체 바닥 50 %"), GrimEnchantMath::GetIncomingScale(-40.f, -20.f, 0.5f), 0.5f, KINDA_SMALL_NUMBER);

	// 상한: 불 증폭 Ⅲ 둘 = 40 → 20 에서 자른다. 보호 Ⅲ 셋 = −24 → −20.
	{
		const TArray<TArray<FGrimEnchantRef>> PerItem = { { FGrimEnchantRef(TEXT("Amplify.Fire"), 3) }, { FGrimEnchantRef(TEXT("Amplify.Fire"), 3) } };
		TestEqual(TEXT("불 증폭 상한 20"), GrimEnchantMath::SumPlayerStats(Database, PerItem).Get(TEXT("Fire.Power")), 20.f);
		const TArray<TArray<FGrimEnchantRef>> Guard = { { FGrimEnchantRef(TEXT("Protection"), 3) }, { FGrimEnchantRef(TEXT("Protection"), 3) }, { FGrimEnchantRef(TEXT("Protection"), 3) } };
		TestEqual(TEXT("보호 상한 −20"), GrimEnchantMath::SumPlayerStats(Database, Guard).Get(TEXT("DamageTaken")), -20.f);
		const TArray<TArray<FGrimEnchantRef>> Mixed = { { FGrimEnchantRef(TEXT("Amplify.Fire"), 1), FGrimEnchantRef(TEXT("Durable"), 1) } };
		const FGrimEnchantTotals Totals = GrimEnchantMath::SumPlayerStats(Database, Mixed);
		TestEqual(TEXT("견고(Item 범위)는 플레이어 합에 없다"), Totals.Get(TEXT("DurabilityWear")), 0.f);
		TestEqual(TEXT("불 증폭 Ⅰ 8"), Totals.Get(TEXT("Fire.Power")), 8.f);
	}
	TestEqual(TEXT("견고 Ⅰ = 닳는 양 ×0.8"), GrimEnchantMath::GetItemWearScale(Database, { FGrimEnchantRef(TEXT("Durable"), 1) }), 0.8f, KINDA_SMALL_NUMBER);
	TestEqual(TEXT("견고 Ⅲ = ×0.5"), GrimEnchantMath::GetItemWearScale(Database, { FGrimEnchantRef(TEXT("Durable"), 3) }), 0.5f, KINDA_SMALL_NUMBER);
	TestEqual(TEXT("견고 없음 = ×1"), GrimEnchantMath::GetItemWearScale(Database, { FGrimEnchantRef(TEXT("Amplify.Fire"), 1) }), 1.f);

	// 저장 이름
	FGrimEnchantRef Parsed;
	TestTrue(TEXT("「Amplify.Fire:2」 읽기"), FGrimEnchantRef::Parse(TEXT("Amplify.Fire:2"), Parsed));
	TestTrue(TEXT("ID · 단계"), Parsed == FGrimEnchantRef(TEXT("Amplify.Fire"), 2));
	TestEqual(TEXT("다시 쓰기"), FGrimEnchantRef(TEXT("Amplify.Fire"), 2).Encode(), FName(TEXT("Amplify.Fire:2")));
	TestTrue(TEXT("단계 없으면 Ⅰ"), FGrimEnchantRef::Parse(TEXT("Durable"), Parsed) && Parsed.Level == 1);
	TestEqual(TEXT("못 읽는 것은 버린다"), FGrimEnchantRef::ParseAll({ FName(TEXT("Amplify.Fire:1")), NAME_None }).Num(), 1);

	TestEqual(TEXT("짧은 이름"), GrimEnchantMath::ShortName(Database, FGrimEnchantRef(TEXT("Amplify.Fire"), 1)), FString(TEXT("불 증폭 Ⅰ")));
	const FString Described = GrimEnchantMath::Describe(Database, FGrimEnchantRef(TEXT("Amplify.Fire"), 1), TEXT("증폭"));
	TestTrue(*FString::Printf(TEXT("설명에 값 8 · 묶음 꼬리표: %s"), *Described), Described.Contains(TEXT("8")) && Described.Contains(TEXT("증폭 묶음")) && !Described.Contains(TEXT(" n ")));
	return true;
}

// 완료 기준(m5-plan 갈래 E): 각인대에 완드와 각인석을 올리고 후보 「불 증폭 Ⅰ」을 고르면 붙고, 불 마법이 8 % 세진다(실제 GAS 피해 계산).
// 값(각인석 1 · 마나초 1 · 마나 30)을 내고, 물 마법은 그대로, 완드가 부러지면 효과가 꺼진다.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimEnchantFireAmplifyTest, "Grimoire.Enchant.FireAmplify", GrimEnchantTestsLocal::Flags)
bool FGrimEnchantFireAmplifyTest::RunTest(const FString& Parameters)
{
	using namespace GrimEnchantTestsLocal;
	FEnchantTestWorld TestWorld;
	AGrimPlayerState* Player = TestWorld.SpawnPlayer();
	UGrimEquipmentComponent* Equipment = UGrimEquipmentComponent::FindForActor(Player);
	UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(Player);
	UAbilitySystemComponent* ASC = Player ? Player->GetAbilitySystemComponent() : nullptr;
	UAbilitySystemComponent* Target = TestWorld.SpawnTarget();
	if (!TestNotNull(TEXT("장비"), Equipment) || !TestNotNull(TEXT("가방"), Bag) || !TestNotNull(TEXT("ASC"), ASC))
	{
		return false;
	}
	TestEqual(TEXT("시작 완드"), Equipment->GetSlot(EGrimEquipSlot::Wand).ItemId, FName(TEXT("Wand_Basic")));
	TestTrue(TEXT("씨앗이 정해져 있다"), Equipment->GetEnchantSeed() != 0);
	GiveCost(*Bag);
	const float FireBefore = DealDamage(ASC, Target, GrimTags::Element_Fire, 100.f);
	const float WaterBefore = DealDamage(ASC, Target, FGameplayTag::RequestGameplayTag(TEXT("Element.Water")), 100.f);
	TestTrue(TEXT("인챈트 전 불 피해 > 0"), FireBefore > 0.f);

	int32 Index = INDEX_NONE;
	const int32 Seed = FindSeedFor(*Equipment, EGrimEquipSlot::Wand, TEXT("Amplify.Fire"), Index);
	if (!TestTrue(TEXT("불 증폭이 후보에 나오는 씨앗"), Seed != 0))
	{
		return false;
	}
	const int32 StoneBefore = Bag->CountOf(TEXT("EnchantStone"));
	const int32 GrassBefore = Bag->CountOf(TEXT("Managrass"));
	const float ManaBefore = ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetManaAttribute());
	FGrimEnchantCandidate Applied;
	const EGrimEnchantBlock Block = GrimEnchantService::Enchant(*Equipment, nullptr, EGrimEquipSlot::Wand, Index, TEXT("Amplify.Fire"), false, Applied);
	TestEqual(TEXT("새김"), static_cast<int32>(Block), static_cast<int32>(EGrimEnchantBlock::Ok));
	TestTrue(TEXT("완드에 「Amplify.Fire:1」"), Equipment->GetSlot(EGrimEquipSlot::Wand).Enchantments.Contains(FName(TEXT("Amplify.Fire:1"))));
	TestEqual(TEXT("알림 글"), GrimEnchantService::ResultText(Block, Applied).ToString(), FString(TEXT("「불 증폭 Ⅰ」을(를) 새겼다")));
	TestEqual(TEXT("각인석 −1"), Bag->CountOf(TEXT("EnchantStone")), StoneBefore - 1);
	TestEqual(TEXT("마나초 −1(불 = 기본 재료)"), Bag->CountOf(TEXT("Managrass")), GrassBefore - 1);
	TestEqual(TEXT("마나 −30"), ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetManaAttribute()), ManaBefore - 30.f, KINDA_SMALL_NUMBER);
	TestNotEqual(TEXT("새긴 뒤 씨앗이 바뀐다"), Equipment->GetEnchantSeed(), Seed);
	TestEqual(TEXT("능력치 Fire.Power 8"), ASC->GetNumericAttribute(UGrimEnchantAttributeSet::GetPowerAttributeFor(TEXT("Fire"))), 8.f);

	const float FireAfter = DealDamage(ASC, Target, GrimTags::Element_Fire, 100.f);
	const float WaterAfter = DealDamage(ASC, Target, FGameplayTag::RequestGameplayTag(TEXT("Element.Water")), 100.f);
	TestEqual(TEXT("불 마법 ×1.08"), FireAfter, FireBefore * 1.08f, 0.01f);
	TestEqual(TEXT("물 마법은 그대로"), WaterAfter, WaterBefore, 0.01f);
	AddInfo(FString::Printf(TEXT("불 피해 %.2f → %.2f (×%.3f)"), FireBefore, FireAfter, FireAfter / FireBefore));

	// 다 닳은 완드의 인챈트는 일하지 않는다.
	FGrimItemInstance Wand = Equipment->GetSlot(EGrimEquipSlot::Wand);
	Wand.Durability = 0.f;
	Equipment->SetSlotItem(EGrimEquipSlot::Wand, Wand);
	TestEqual(TEXT("부러진 완드 — 효과 꺼짐"), ASC->GetNumericAttribute(UGrimEnchantAttributeSet::GetPowerAttributeFor(TEXT("Fire"))), 0.f);
	return true;
}

// 서버 판정: 막히면 아무것도 줄지 않는다 — 각인석 · 재료 · 마나 모자람, 후보 바뀜, 칸 다 참. 견고는 그 장비만 덜 닳게 한다. 마나 샘은 주기 GE.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimEnchantRejectTest, "Grimoire.Enchant.Reject", GrimEnchantTestsLocal::Flags)
bool FGrimEnchantRejectTest::RunTest(const FString& Parameters)
{
	using namespace GrimEnchantTestsLocal;
	FEnchantTestWorld TestWorld;
	AGrimPlayerState* Player = TestWorld.SpawnPlayer();
	UGrimEquipmentComponent* Equipment = UGrimEquipmentComponent::FindForActor(Player);
	UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(Player);
	UAbilitySystemComponent* ASC = Player ? Player->GetAbilitySystemComponent() : nullptr;
	if (!TestNotNull(TEXT("장비"), Equipment) || !TestNotNull(TEXT("가방"), Bag) || !TestNotNull(TEXT("ASC"), ASC))
	{
		return false;
	}
	auto Try = [&](int32 Index, FName Expected)
	{
		FGrimEnchantCandidate Applied;
		return GrimEnchantService::Enchant(*Equipment, nullptr, EGrimEquipSlot::Wand, Index, Expected, false, Applied);
	};
	auto Snapshot = [&]() { return FString::Printf(TEXT("stone=%d grass=%d mana=%.0f wand=%d seed=%d"), Bag->CountOf(TEXT("EnchantStone")), Bag->CountOf(TEXT("Managrass")),
		ASC->GetNumericAttribute(UGrimMagicAttributeSet::GetManaAttribute()), Equipment->GetSlot(EGrimEquipSlot::Wand).Enchantments.Num(), Equipment->GetEnchantSeed()); };

	int32 Index = INDEX_NONE;
	TestTrue(TEXT("불 증폭 씨앗"), FindSeedFor(*Equipment, EGrimEquipSlot::Wand, TEXT("Amplify.Fire"), Index) != 0);
	// 각인석 없음
	Bag->AddItem(FGrimItemInstance(TEXT("Managrass"), 5));
	FString Before = Snapshot();
	TestEqual(TEXT("각인석 모자람"), static_cast<int32>(Try(Index, TEXT("Amplify.Fire"))), static_cast<int32>(EGrimEnchantBlock::NotEnoughStone));
	TestEqual(TEXT("각인석 모자람 — 그대로"), Snapshot(), Before);
	// 재료 없음
	Bag->RemoveItem(TEXT("Managrass"), Bag->CountOf(TEXT("Managrass")));
	Bag->AddItem(FGrimItemInstance(TEXT("EnchantStone"), 3));
	Before = Snapshot();
	TestEqual(TEXT("재료 모자람"), static_cast<int32>(Try(Index, TEXT("Amplify.Fire"))), static_cast<int32>(EGrimEnchantBlock::NotEnoughMaterial));
	TestEqual(TEXT("재료 모자람 — 그대로"), Snapshot(), Before);
	// 마나 없음
	Bag->AddItem(FGrimItemInstance(TEXT("Managrass"), 3));
	ASC->SetNumericAttributeBase(UGrimMagicAttributeSet::GetManaAttribute(), 10.f);
	Before = Snapshot();
	TestEqual(TEXT("마나 모자람"), static_cast<int32>(Try(Index, TEXT("Amplify.Fire"))), static_cast<int32>(EGrimEnchantBlock::NotEnoughMana));
	TestEqual(TEXT("마나 모자람 — 그대로"), Snapshot(), Before);
	// 화면이 본 후보가 다르다
	ASC->SetNumericAttributeBase(UGrimMagicAttributeSet::GetManaAttribute(), 500.f);
	Before = Snapshot();
	TestEqual(TEXT("후보 바뀜"), static_cast<int32>(Try(Index, TEXT("Amplify.Water"))), static_cast<int32>(EGrimEnchantBlock::CandidateChanged));
	TestEqual(TEXT("없는 후보 번호"), static_cast<int32>(Try(99, NAME_None)), static_cast<int32>(EGrimEnchantBlock::CandidateChanged));
	TestEqual(TEXT("후보 바뀜 — 그대로"), Snapshot(), Before);
	// 새기고 나면 칸이 다 찬다(칸 1)
	TestEqual(TEXT("새김"), static_cast<int32>(Try(Index, TEXT("Amplify.Fire"))), static_cast<int32>(EGrimEnchantBlock::Ok));
	Before = Snapshot();
	TestEqual(TEXT("칸 다 참"), static_cast<int32>(Try(0, NAME_None)), static_cast<int32>(EGrimEnchantBlock::SlotsFull));
	TestEqual(TEXT("칸 다 참 — 그대로"), Snapshot(), Before);
	// 클라이언트가 보낸 것처럼(곁 확인 켬) — 폰도 각인대도 없으면 멀다
	{
		FGrimEnchantCandidate Applied;
		TestEqual(TEXT("곁이 아니다"), static_cast<int32>(GrimEnchantService::Enchant(*Equipment, nullptr, EGrimEquipSlot::Wand, 0, NAME_None, true, Applied)),
			static_cast<int32>(EGrimEnchantBlock::TooFar));
	}
	// 견고: 그 장비만 덜 닳는다(닳는 양 ×0.8)
	{
		FGrimItemInstance Hood(TEXT("FurHood"), 1);
		Hood.Enchantments.Add(TEXT("Durable:1"));
		Equipment->SetSlotItem(EGrimEquipSlot::Head, Hood);
		FGrimItemInstance Robe(TEXT("HideRobe"), 1);
		Equipment->SetSlotItem(EGrimEquipSlot::Body, Robe);
		const float HoodMax = UGrimEquipmentComponent::GetDurability(Equipment->GetSlot(EGrimEquipSlot::Head));
		const float RobeMax = UGrimEquipmentComponent::GetDurability(Equipment->GetSlot(EGrimEquipSlot::Body));
		Equipment->Wear(EGrimEquipSlot::Head, 10.f);
		Equipment->Wear(EGrimEquipSlot::Body, 10.f);
		TestEqual(TEXT("견고 Ⅰ 두건: 10 → 8"), HoodMax - UGrimEquipmentComponent::GetDurability(Equipment->GetSlot(EGrimEquipSlot::Head)), 8.f, KINDA_SMALL_NUMBER);
		TestEqual(TEXT("견고 없는 옷: 10"), RobeMax - UGrimEquipmentComponent::GetDurability(Equipment->GetSlot(EGrimEquipSlot::Body)), 10.f, KINDA_SMALL_NUMBER);
	}
	// 수호 · 체온 · 마나 샘: 몸 · 목걸이 인챈트가 능력치 GE 로
	{
		FGrimItemInstance Robe = Equipment->GetSlot(EGrimEquipSlot::Body);
		Robe.Enchantments = { TEXT("Resist.Fire:1") };
		Equipment->SetSlotItem(EGrimEquipSlot::Body, Robe);
		FGrimItemInstance Necklace(TEXT("AntlerNecklace"), 1);
		Necklace.Enchantments = { TEXT("ManaSpring:1") };
		Equipment->SetSlotItem(EGrimEquipSlot::Necklace, Necklace);
		TestEqual(TEXT("불 받는 피해 −8"), ASC->GetNumericAttribute(UGrimEnchantAttributeSet::GetTakenAttributeFor(TEXT("Fire"))), -8.f);
		FGameplayEffectQuery Query;
		Query.EffectDefinition = UGrimEnchantManaSpringEffect::StaticClass();
		TestEqual(TEXT("마나 샘 주기 GE 하나"), ASC->GetActiveEffects(Query).Num(), 1);
	}
	return true;
}

// 세이브 v3: 칸의 인챈트 · 씨앗이 남는다. v2 세이브(씨앗 없음)는 지금 씨앗을 그대로 둔다.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimEnchantSaveTest, "Grimoire.Enchant.Save", GrimEnchantTestsLocal::Flags)
bool FGrimEnchantSaveTest::RunTest(const FString& Parameters)
{
	using namespace GrimEnchantTestsLocal;
	FEnchantTestWorld TestWorld;
	AGrimPlayerState* Player = TestWorld.SpawnPlayer();
	UGrimEquipmentComponent* Equipment = UGrimEquipmentComponent::FindForActor(Player);
	AGrimPlayerState* Other = TestWorld.SpawnPlayer();
	UGrimEquipmentComponent* Loaded = UGrimEquipmentComponent::FindForActor(Other);
	if (!TestNotNull(TEXT("장비"), Equipment) || !TestNotNull(TEXT("다른 장비"), Loaded))
	{
		return false;
	}
	TestEqual(TEXT("세이브 판 3"), Equipment->GetSaveVersion(), 3);
	FGrimItemInstance Wand = Equipment->GetSlot(EGrimEquipSlot::Wand);
	Wand.Enchantments = { TEXT("Amplify.Fire:1") };
	Equipment->SetSlotItem(EGrimEquipSlot::Wand, Wand);
	Equipment->SetEnchantSeed(424242);

	TArray<uint8> Bytes;
	FMemoryWriter Writer(Bytes);
	Equipment->WriteSaveData(Writer);
	FMemoryReader Reader(Bytes);
	Loaded->ReadSaveData(Reader, 3);
	TestFalse(TEXT("읽기 오류 없음"), Reader.IsError());
	TestTrue(TEXT("인챈트가 남는다"), Loaded->GetSlot(EGrimEquipSlot::Wand).Enchantments.Contains(FName(TEXT("Amplify.Fire:1"))));
	TestEqual(TEXT("씨앗이 남는다"), Loaded->GetEnchantSeed(), 424242);
	TestEqual(TEXT("다시 불러도 효과"), Other->GetAbilitySystemComponent()->GetNumericAttribute(UGrimEnchantAttributeSet::GetPowerAttributeFor(TEXT("Fire"))), 8.f);

	// v2: 씨앗 줄이 없다 — 칸만 읽고 씨앗은 그대로.
	Loaded->SetEnchantSeed(777);
	TArray<uint8> V2;
	FMemoryWriter V2Writer(V2);
	int32 Count = static_cast<int32>(EGrimEquipSlot::Count);
	V2Writer << Count;
	for (int32 Slot = 0; Slot < Count; ++Slot)
	{
		FGrimItemInstance Item = Equipment->GetSlot(static_cast<EGrimEquipSlot>(Slot));
		Item.Serialize(V2Writer);
	}
	FMemoryReader V2Reader(V2);
	Loaded->ReadSaveData(V2Reader, 2);
	TestFalse(TEXT("v2 읽기 오류 없음"), V2Reader.IsError());
	TestEqual(TEXT("v2 — 씨앗 그대로"), Loaded->GetEnchantSeed(), 777);
	return true;
}

#endif

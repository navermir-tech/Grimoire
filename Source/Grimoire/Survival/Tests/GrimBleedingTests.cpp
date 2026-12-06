#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Core/GrimPlayerState.h"
#include "Factions/GrimShopSettings.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemTypes.h"
#include "Magic/GrimMagicSettings.h"
#include "Magic/GrimSpellAbility.h"
#include "Magic/GrimSpellDefinition.h"
#include "Quest/GrimQuestSettings.h"
#include "Survival/GrimSurvivalComponent.h"
#include "Survival/GrimSurvivalModel.h"
#include "Survival/GrimSurvivalSettings.h"
#include "Survival/GrimSurvivalTags.h"
#include "Survival/GrimSurvivalTickEffect.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "UI/GrimHUDWidget.h"
#include "AbilitySystemComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Serialization/Csv/CsvParser.h"
#include "GameFramework/WorldSettings.h"

namespace GrimBleedingTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	struct FBleedTestWorld
	{
		UWorld* World = nullptr;

		FBleedTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimBleedingTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FBleedTestWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}
	};

	/** 시험 동안만 출혈 원인 한 줄을 더한다(설정 CDO — 끝나면 되돌린다) */
	struct FScopedBleedSource
	{
		TArray<FGrimBleedSource> Saved;

		FScopedBleedSource(FName Species, FName Attack, float Chance)
		{
			UGrimSurvivalSettings* Settings = GetMutableDefault<UGrimSurvivalSettings>();
			Saved = Settings->BleedSources;
			FGrimBleedSource& Row = Settings->BleedSources.AddDefaulted_GetRef();
			Row.SpeciesId = Species;
			Row.AttackName = Attack;
			Row.Chance = Chance;
		}

		~FScopedBleedSource()
		{
			GetMutableDefault<UGrimSurvivalSettings>()->BleedSources = Saved;
		}
	};

	AGrimPlayerState* SpawnPlayer(UWorld* World)
	{
		AGrimPlayerState* Player = World->SpawnActor<AGrimPlayerState>();
		if (Player)
		{
			UAbilitySystemComponent* ASC = Player->GetAbilitySystemComponent();
			ASC->InitAbilityActorInfo(Player, Player);
			if (!ASC->GetSet<UGrimVitalAttributeSet>())
			{
				ASC->AddSpawnedAttribute(Player->GetVitalSet());
			}
			// 시험 월드에선 생존 초기값을 넣지 않아 MaxHealth 가 0 — HP 를 정하려면 먼저 최대치를 둔다
			ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetMaxHealthAttribute(), 100.f);
		}
		return Player;
	}
}

// Q295: 출혈은 상처마다 HP 가 준다(굶주림 · 체온 피해와 더함), 피가 나는 동안 자연 회복이 멈춘다 — 순수 계산 + ini 값.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBleedingModelTest, "Grimoire.Survival.Bleeding.Model", GrimBleedingTestsLocal::PureFlags)
bool FGrimBleedingModelTest::RunTest(const FString& Parameters)
{
	const FGrimSurvivalRules Rules = UGrimSurvivalSettings::GetRules();
	const FGrimBleedingTuning& Bleeding = Rules.Bleeding;
	TestEqual(TEXT("ini: 상처당 초당 0.5"), Bleeding.DamagePerSecondPerWound, 0.5f, 1e-4f);
	TestEqual(TEXT("ini: 상처 3까지"), Bleeding.MaxWounds, 3);
	TestEqual(TEXT("ini: 상처마다 60초"), Bleeding.WoundSeconds, 60.f, 1e-4f);
	TestTrue(TEXT("ini: 피가 나면 자연 회복 멈춤"), Bleeding.bBlocksHealthRegen);
	TestEqual(TEXT("ini: 붕대 묶음"), Bleeding.StopItemGroup, FName(TEXT("Bandage")));

	const UGrimSurvivalSettings* Settings = GetDefault<UGrimSurvivalSettings>();
	TestEqual(TEXT("ini: 검은 개 그림자 물기 25%"), Settings->FindBleedChance(TEXT("BlackDog"), FName(TEXT("그림자 물기"))), 0.25f, 1e-4f);
	TestEqual(TEXT("ini: 재칼로프 뿔 돌진 20%"), Settings->FindBleedChance(TEXT("Jackalope"), FName(TEXT("뿔 돌진"))), 0.2f, 1e-4f);
	TestEqual(TEXT("ini: 맨드레이크 뿌리 할퀴기 10%"), Settings->FindBleedChance(TEXT("Mandrake"), FName(TEXT("뿌리 할퀴기"))), 0.1f, 1e-4f);
	TestEqual(TEXT("표에 없는 공격 0"), Settings->FindBleedChance(TEXT("Kelpie"), FName(TEXT("물 뿜기"))), 0.f);

	FGrimSurvivalInputs Inputs;
	Inputs.Health = 50.f;
	Inputs.MaxHealth = 100.f;
	Inputs.Hunger = 100.f;
	Inputs.BodyTemperature = 37.f;

	const FGrimSurvivalDeltas Healthy = FGrimSurvivalModel::ComputeTick(Inputs, 1.f, Rules);
	TestTrue(TEXT("상처 없으면 자연 회복"), Healthy.Health > 0.f);

	Inputs.BleedWounds = 2;
	const FGrimSurvivalDeltas Two = FGrimSurvivalModel::ComputeTick(Inputs, 1.f, Rules);
	TestEqual(TEXT("상처 둘: 초당 −1"), Two.Health, -2.f * Bleeding.DamagePerSecondPerWound, 1e-4f);

	Inputs.BleedWounds = 1;
	Inputs.Hunger = 0.f; // 굶주림과 더한다
	const FGrimSurvivalDeltas Starving = FGrimSurvivalModel::ComputeTick(Inputs, 1.f, Rules);
	TestEqual(TEXT("굶주림 + 상처 하나"), Starving.Health, -(Rules.Vital.StarvingDamagePerSecond + Bleeding.DamagePerSecondPerWound), 1e-4f);

	Inputs.Hunger = 100.f;
	Inputs.bDowned = true;
	TestEqual(TEXT("쓰러져 있으면 HP 그대로"), FGrimSurvivalModel::ComputeTick(Inputs, 1.f, Rules).Health, 0.f);

	// 피해가 0 이어도(상처당 0) 피가 나면 회복은 멈춘다
	FGrimSurvivalRules NoDamage = Rules;
	NoDamage.Bleeding.DamagePerSecondPerWound = 0.f;
	Inputs.bDowned = false;
	TestEqual(TEXT("피해 0 이어도 피가 나면 회복 멈춤"), FGrimSurvivalModel::ComputeTick(Inputs, 1.f, NoDamage).Health, 0.f);
	NoDamage.Bleeding.bBlocksHealthRegen = false;
	TestTrue(TEXT("설정을 끄면 피가 나도 회복"), FGrimSurvivalModel::ComputeTick(Inputs, 1.f, NoDamage).Health > 0.f);

	// 출혈로 쓰러질 수 있나(MinHealth — 기본 0 = 쓰러질 수 있음)
	TestEqual(TEXT("ini: MinHealth 0(출혈로도 쓰러짐)"), Bleeding.MinHealth, 0.f);
	Inputs.Health = 0.3f;
	Inputs.BleedWounds = 3;
	TestEqual(TEXT("HP 0.3 · 상처 3 → 0 까지"), FGrimSurvivalModel::ComputeTick(Inputs, 1.f, Rules).Health, -0.3f, 1e-4f);
	FGrimSurvivalRules Floor = Rules;
	Floor.Bleeding.MinHealth = 1.f;
	Inputs.Health = 1.6f;
	TestEqual(TEXT("MinHealth 1: HP 1.6 → 1 에서 멈춤"), FGrimSurvivalModel::ComputeTick(Inputs, 1.f, Floor).Health, -0.6f, 1e-4f);
	Inputs.Health = 1.f;
	TestEqual(TEXT("MinHealth 1: HP 1 이면 더 안 깎음(회복도 멈춤)"), FGrimSurvivalModel::ComputeTick(Inputs, 1.f, Floor).Health, 0.f);
	return true;
}

// Q295: 상처를 내고(최대 3, 넘으면 갈아 끼움) · 생물 공격 표로 걸고 · 붕대로 멎게 한다(HP 는 그대로, 피가 안 나면 안 씀).
// HUD 상태 줄은 「출혈 ×n」.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBleedingWoundsTest, "Grimoire.Survival.Bleeding.Wounds", GrimBleedingTestsLocal::PureFlags)
bool FGrimBleedingWoundsTest::RunTest(const FString& Parameters)
{
	using namespace GrimBleedingTestsLocal;
	FBleedTestWorld TestWorld;
	AGrimPlayerState* Player = SpawnPlayer(TestWorld.World);
	if (!TestNotNull(TEXT("플레이어"), Player))
	{
		return false;
	}
	UAbilitySystemComponent* ASC = Player->GetAbilitySystemComponent();
	UGrimSurvivalComponent* Survival = Player->GetSurvival();
	UGrimInventoryComponent* Bag = UGrimInventoryComponent::FindForActor(Player);
	if (!TestNotNull(TEXT("생존"), Survival) || !TestNotNull(TEXT("가방"), Bag))
	{
		return false;
	}
	TestEqual(TEXT("FindForActor(플레이어 상태)"), UGrimSurvivalComponent::FindForActor(Player), Survival);

	// 상처 — 3까지, 넷째는 가장 먼저 멎을 상처를 갈아 끼운다
	TestEqual(TEXT("처음엔 상처 0"), Survival->GetBleedWounds(), 0);
	TestTrue(TEXT("상처 1"), Survival->AddBleedWound());
	TestTrue(TEXT("태그 Status.Bleeding"), ASC->HasMatchingGameplayTag(GrimSurvivalTags::Status_Bleeding));
	const TArray<float> Remaining = ASC->GetActiveEffectsTimeRemaining(FGameplayEffectQuery::MakeQuery_MatchAnyOwningTags(FGameplayTagContainer(GrimSurvivalTags::Status_Bleeding)));
	TestTrue(TEXT("상처 하나 60초"), Remaining.Num() == 1 && FMath::IsNearlyEqual(Remaining[0], 60.f, 0.5f));
	Survival->AddBleedWound();
	Survival->AddBleedWound();
	Survival->AddBleedWound();
	TestEqual(TEXT("넷 내도 상처 3(MaxWounds)"), Survival->GetBleedWounds(), 3);
	TestEqual(TEXT("HUD: 출혈 ×3"), UGrimHUDWidget::DescribeStatuses(ASC).ToString(), FString(TEXT("출혈 ×3")));
	Survival->ApplyDisease(EGrimDisease::Cold);
	TestEqual(TEXT("HUD: 출혈 ×3 · 감기"), UGrimHUDWidget::DescribeStatuses(ASC).ToString(), FString(TEXT("출혈 ×3 · 감기")));
	Survival->CureAllDiseases();

	// 붕대: 피가 나면 모두 멎게, HP 는 그대로 · 아이템 하나 씀
	const FName Bandage(TEXT("Bandage"));
	const FGrimItemDefinition* BandageDef = UGrimItemSettings::GetDatabase().Find(Bandage);
	if (!TestNotNull(TEXT("표: 붕대"), BandageDef))
	{
		return false;
	}
	TestEqual(TEXT("붕대는 HP 를 채우지 않는다(Q295)"), BandageDef->Row.HealthRestore, 0.f);
	ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHealthAttribute(), 50.f);
	Bag->AddItem(FGrimItemInstance(Bandage, 2), false);
	auto SlotOf = [Bag](FName ItemId) { return Bag->GetSlots().IndexOfByPredicate([ItemId](const FGrimItemInstance& Slot) { return Slot.ItemId == ItemId; }); };
	auto CountOf = [Bag](FName ItemId)
	{
		int32 Count = 0;
		for (const FGrimItemInstance& Slot : Bag->GetSlots())
		{
			Count += Slot.ItemId == ItemId ? Slot.Count : 0;
		}
		return Count;
	};
	TArray<TPair<EGrimItemNotice, int32>> Notices;
	const FDelegateHandle NoticeHandle = Bag->OnNotice.AddLambda([&Notices](UGrimInventoryComponent*, EGrimItemNotice Notice, FName, int32 Count) { Notices.Add({ Notice, Count }); });
	TestEqual(TEXT("붕대 감기"), Bag->UseItem(SlotOf(Bandage)), EGrimItemUseResult::Eaten);
	TestEqual(TEXT("붕대: 상처 0"), Survival->GetBleedWounds(), 0);
	TestFalse(TEXT("붕대: 태그 없음"), ASC->HasMatchingGameplayTag(GrimSurvivalTags::Status_Bleeding));
	TestEqual(TEXT("붕대: HP 그대로 50"), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute()), 50.f, 1e-3f);
	TestEqual(TEXT("붕대 하나 씀"), CountOf(Bandage), 1);
	TestTrue(TEXT("「피가 멎었다(상처 3)」 알림"), Notices.Num() > 0 && Notices.Last().Key == EGrimItemNotice::Bandaged && Notices.Last().Value == 3);
	TestEqual(TEXT("피가 안 나면 안 감는다"), Bag->UseItem(SlotOf(Bandage)), EGrimItemUseResult::CannotUse);
	TestEqual(TEXT("안 감으면 붕대 그대로"), CountOf(Bandage), 1);
	TestTrue(TEXT("「피가 나지 않는다」 알림"), Notices.Last().Key == EGrimItemNotice::NotBleeding);
	TestEqual(TEXT("HUD: 아무것도 없으면 빈 줄"), UGrimHUDWidget::DescribeStatuses(ASC).ToString(), FString());
	Bag->OnNotice.Remove(NoticeHandle);

	// 멎게 하는 GE 를 대상에 바로 걸어도(쿠라 길) 모두 멎는다
	Survival->AddBleedWound();
	Survival->AddBleedWound();
	ASC->ApplyGameplayEffectToSelf(GetDefault<UGrimStopBleedingEffect>(), 1.f, ASC->MakeEffectContext());
	TestEqual(TEXT("멎게 하는 GE: 상처 0"), Survival->GetBleedWounds(), 0);
	TestTrue(TEXT("멎게 하는 GE 에셋 태그"), GetDefault<UGrimStopBleedingEffect>()->GetAssetTags().HasTagExact(GrimSurvivalTags::Effect_Cure_Bleeding));

	// 생물 공격: 표에 있으면 확률로(1 = 반드시), 없으면 안 건다
	{
		FScopedBleedSource Source(TEXT("TestBeast"), TEXT("TestBite"), 1.f);
		TestTrue(TEXT("표의 공격(확률 1) → 상처"), UGrimSurvivalComponent::TryBleedFromAttack(Player, TEXT("TestBeast"), TEXT("TestBite")));
		TestFalse(TEXT("표에 없는 공격 → 없음"), UGrimSurvivalComponent::TryBleedFromAttack(Player, TEXT("TestBeast"), TEXT("TestKick")));
		TestEqual(TEXT("상처 1"), Survival->GetBleedWounds(), 1);
	}
	Survival->StopBleeding();
	TestEqual(TEXT("StopBleeding: 0"), Survival->GetBleedWounds(), 0);
	return true;
}

// Q296: 쿠라(신성 3서클 · Ally) — HP 조금 + 질병 모두 + 출혈 모두. 쓰러진 대상은 HP 를 채우지 않는다. 데이터(에셋 · 아이템 · 상점 목록) 확인.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCureTest, "Grimoire.Magic.Cure", GrimBleedingTestsLocal::PureFlags)
bool FGrimCureTest::RunTest(const FString& Parameters)
{
	using namespace GrimBleedingTestsLocal;
	FBleedTestWorld TestWorld;
	AGrimPlayerState* Player = SpawnPlayer(TestWorld.World);
	if (!TestNotNull(TEXT("플레이어"), Player))
	{
		return false;
	}
	UAbilitySystemComponent* ASC = Player->GetAbilitySystemComponent();
	UGrimSurvivalComponent* Survival = Player->GetSurvival();

	// 정의는 시험용으로 만든다(에셋과 같은 값) — 효과 길만 본다
	UGrimSpellDefinition* Cura = NewObject<UGrimSpellDefinition>();
	Cura->Delivery = EGrimSpellDelivery::Ally;
	Cura->AllyHeal = 15.f;
	Cura->AllyEffects = { UGrimCureDiseaseEffect::StaticClass(), UGrimStopBleedingEffect::StaticClass() };

	ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHealthAttribute(), 50.f);
	Survival->ApplyDisease(EGrimDisease::Cold);
	Survival->ApplyDisease(EGrimDisease::Stomach);
	Survival->AddBleedWound();
	Survival->AddBleedWound();
	UGrimSpellAbility::ApplyAllyEffects(Cura, ASC, ASC, 1.f);
	TestEqual(TEXT("쿠라: HP 50 → 65"), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute()), 65.f, 1e-3f);
	TestFalse(TEXT("쿠라: 질병 모두 나음"), ASC->HasMatchingGameplayTag(GrimSurvivalTags::Status_Sick));
	TestEqual(TEXT("쿠라: 출혈 모두 멎음"), Survival->GetBleedWounds(), 0);

	UGrimSpellAbility::ApplyAllyEffects(Cura, ASC, ASC, 1.5f);
	TestEqual(TEXT("서클 위력 ×1.5 → +22.5"), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute()), 87.5f, 1e-3f);

	// 쓰러진 대상: HP 는 채우지 않는다(일으키기는 사나) — 출혈 · 질병은 그대로 낫는다
	ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHealthAttribute(), 0.f);
	ASC->AddLooseGameplayTag(GrimSurvivalTags::Status_Downed);
	Survival->ApplyDisease(EGrimDisease::Fever);
	UGrimSpellAbility::ApplyAllyEffects(Cura, ASC, ASC, 1.f);
	TestEqual(TEXT("쓰러진 대상 HP 그대로 0"), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute()), 0.f, 1e-3f);
	TestFalse(TEXT("쓰러진 대상도 질병은 나음"), ASC->HasMatchingGameplayTag(GrimSurvivalTags::Status_Sick_Fever));
	ASC->RemoveLooseGameplayTag(GrimSurvivalTags::Status_Downed);

	// 대상 찾기: 시선에 아무도 없으면 시전자
	TestNull(TEXT("시전자 없으면 없음"), UGrimSpellAbility::FindAllyTarget(TestWorld.World, Cura, FGrimAimResult(), nullptr));

	// 데이터: 스킬북 아이템 · 상점 목록(탑 서고 300 솔)
	const FGrimItemDefinition* Book = UGrimItemSettings::GetDatabase().Find(TEXT("Skillbook_Cure"));
	if (TestNotNull(TEXT("표: 스킬북 쿠라"), Book))
	{
		TestEqual(TEXT("쿠라 책 → 마법 Cure"), Book->Row.TeachesSpell, FName(TEXT("Cure")));
		// 이름은 ini 한 줄(SpellDisplayNames)로 바뀐다 — 스킬북 아이템 이름도 따라온다
		const FString* IniName = UGrimMagicSettings::Get()->FindSpellDisplayName(TEXT("Cure"));
		TestTrue(TEXT("ini: Cure → 쿠라"), IniName && *IniName == TEXT("쿠라"));
		TestEqual(TEXT("책 이름 「스킬북: 쿠라」"), Book->GetDisplayName().ToString(), FString(TEXT("스킬북: 쿠라")));
		TMap<FName, FString>& Names = GetMutableDefault<UGrimMagicSettings>()->SpellDisplayNames;
		const TMap<FName, FString> SavedNames = Names;
		Names.Add(TEXT("Cure"), TEXT("메델라"));
		TestEqual(TEXT("이름을 바꾸면 책 이름도 「스킬북: 메델라」"), Book->GetDisplayName().ToString(), FString(TEXT("스킬북: 메델라")));
		if (GIsEditor)
		{
			if (const UGrimSpellDefinition* Asset = UGrimQuestSettings::LoadSpell(TEXT("Cure")))
			{
				TestEqual(TEXT("마법 이름도 메델라"), Asset->GetDisplayName().ToString(), FString(TEXT("메델라")));
				TestEqual(TEXT("마법 ID = Cure"), Asset->GetSpellId(), FName(TEXT("Cure")));
			}
		}
		Names = SavedNames;
	}
	const FGrimShopPrice* Price = GrimTowerShop::GetCatalog().FindByPredicate([](const FGrimShopPrice& Row) { return Row.ItemId == FName(TEXT("Skillbook_Cure")); });
	TestNull(TEXT("서고지기는 쿠라를 팔지 않는다(유적 수호자 상자에서 — Q422 · Q424)"), Price);
	{
		// 보스 보상 책은 값이 0 이라 상점 목록 파서는 건너뛴다 — 목록의 쿠라 줄 출처를 바로 본다
		FString BookList;
		TestTrue(TEXT("스킬북 목록을 읽음"), UGrimItemSettings::LoadContentFile(UGrimShopSettings::Get()->SkillbookListCSV, BookList));
		const FCsvParser Parser(BookList);
		const FCsvParser::FRows& Rows = Parser.GetRows();
		const int32 NameCol = Rows.Num() > 0 ? Rows[0].IndexOfByPredicate([](const TCHAR* Cell) { return FCString::Strcmp(Cell, TEXT("Name")) == 0; }) : INDEX_NONE;
		const int32 SourcesCol = Rows.Num() > 0 ? Rows[0].IndexOfByPredicate([](const TCHAR* Cell) { return FCString::Strcmp(Cell, TEXT("Sources")) == 0; }) : INDEX_NONE;
		TArray<FString> CureSources;
		for (int32 Row = 1; Row < Rows.Num() && NameCol != INDEX_NONE && SourcesCol != INDEX_NONE; ++Row)
		{
			if (Rows[Row].IsValidIndex(FMath::Max(NameCol, SourcesCol)) && FCString::Strcmp(Rows[Row][NameCol], TEXT("Skillbook_Cure")) == 0)
			{
				FString(Rows[Row][SourcesCol]).ParseIntoArray(CureSources, TEXT("|"));
			}
		}
		TestTrue(TEXT("쿠라를 얻는 곳은 보스(Boss) — 유적 수호자 상자"), CureSources.Contains(TEXT("Boss")));
	}

	// 에셋(에디터에서만 — make_spells.py 가 만든다)
	if (GIsEditor)
	{
		const UGrimSpellDefinition* Asset = UGrimQuestSettings::LoadSpell(TEXT("Cure"));
		if (TestNotNull(TEXT("에셋 DA_Spell_Cure"), Asset))
		{
			TestEqual(TEXT("3서클"), Asset->Circle, 3);
			TestEqual(TEXT("Ally"), Asset->Delivery, EGrimSpellDelivery::Ally);
			TestEqual(TEXT("HP +15"), Asset->AllyHeal, 15.f, 1e-3f);
			TestTrue(TEXT("질병 낫기 GE"), Asset->AllyEffects.Contains(UGrimCureDiseaseEffect::StaticClass()));
			TestTrue(TEXT("출혈 멎음 GE"), Asset->AllyEffects.Contains(UGrimStopBleedingEffect::StaticClass()));
			TestEqual(TEXT("신성 속성"), Asset->Element.GetTagName(), FName(TEXT("Element.Light.Holy")));
			TestNotNull(TEXT("연출 묶음(이미 있는 빛 묶음)"), Asset->VisualSet.Get());
			TestEqual(TEXT("사거리 15m"), Asset->Range, 1500.f, 1e-3f);
		}
	}
	return true;
}

#endif

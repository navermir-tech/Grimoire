#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Core/GrimPlayerState.h"
#include "Items/GrimInventoryComponent.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemTypes.h"
#include "Survival/GrimSurvivalComponent.h"
#include "Survival/GrimSurvivalSettings.h"
#include "Survival/GrimSurvivalTags.h"
#include "Survival/GrimSurvivalTickEffect.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"

namespace GrimSicknessRecoveryTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	struct FSicknessTestWorld
	{
		UWorld* World = nullptr;

		FSicknessTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimSicknessRecoveryTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FSicknessTestWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}
	};
}

// Q190: 감기 · 열병은 정상 체온에서만 낫고(춥거나 더우면 멈춤), 들꽃차는 남은 시간을 줄이고, 해독 물약 · 치료 GE 는 바로 낫게 한다.
// 낫는 시간은 세이브에 남는다.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimSicknessRecoveryTest, "Grimoire.Survival.Sickness.Recovery", GrimSicknessRecoveryTestsLocal::WorldFlags)
bool FGrimSicknessRecoveryTest::RunTest(const FString& Parameters)
{
	using namespace GrimSicknessRecoveryTestsLocal;
	FSicknessTestWorld TestWorld;
	UWorld* World = TestWorld.World;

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
	const FGrimDiseaseTuning& Tuning = GetDefault<UGrimSurvivalSettings>()->Disease;
	const float Full = Tuning.ExposureRecoverySeconds;
	auto Has = [ASC](const FGameplayTag& Tag) { return ASC->HasMatchingGameplayTag(Tag); };
	FGrimClimateExposure Normal;
	FGrimClimateExposure Cold;
	Cold.Cold = 3;
	FGrimClimateExposure Hot;
	Hot.Heat = 1;
	auto Tick = [Survival, ASC](float Seconds, const FGrimClimateExposure& Deficit)
	{
		for (int32 i = 0; i < FMath::RoundToInt(Seconds); ++i)
		{
			Survival->TickSicknessRecovery(ASC, 1.f, Deficit);
		}
	};

	// 감기: 추운 데서는 안 낫는다
	Survival->ApplyDisease(EGrimDisease::Cold);
	TestTrue(TEXT("감기 걸림"), Has(GrimSurvivalTags::Status_Sick_Cold));
	TestEqual(TEXT("낫는 시간 = 설정"), Survival->GetSicknessRecoveryLeft(EGrimDisease::Cold), Full, 1e-3f);
	Tick(Full * 2.f, Cold);
	TestTrue(TEXT("오래 추운 데 있어도 안 낫는다"), Has(GrimSurvivalTags::Status_Sick_Cold));
	TestEqual(TEXT("추운 동안 낫는 시간은 멈춘다"), Survival->GetSicknessRecoveryLeft(EGrimDisease::Cold), Full, 1e-3f);
	Tick(100.f, Normal);
	TestEqual(TEXT("정상 체온 100초 → 줄어든다"), Survival->GetSicknessRecoveryLeft(EGrimDisease::Cold), Full - 100.f, 1e-3f);
	Tick(50.f, Hot);
	TestEqual(TEXT("더운 데서도 멈춘다(되돌리지 않음)"), Survival->GetSicknessRecoveryLeft(EGrimDisease::Cold), Full - 100.f, 1e-3f);
	Survival->ApplyDisease(EGrimDisease::Cold);
	TestEqual(TEXT("이미 앓으면 다시 걸어도 그대로"), Survival->GetSicknessRecoveryLeft(EGrimDisease::Cold), Full - 100.f, 1e-3f);

	// 열병도 같은 규칙 · 세이브 왕복
	Survival->ApplyDisease(EGrimDisease::Fever);
	TestTrue(TEXT("열병 걸림"), Has(GrimSurvivalTags::Status_Sick_Fever));
	TArray<uint8> Bytes;
	{
		FMemoryWriter Writer(Bytes);
		Survival->WriteSaveData(Writer);
	}
	Survival->CureAllDiseases();
	TestFalse(TEXT("모두 나음(치료 GE)"), Has(GrimSurvivalTags::Status_Sick));
	{
		FMemoryReader Reader(Bytes);
		Survival->ReadSaveData(Reader, Survival->GetSaveVersion());
	}
	TestTrue(TEXT("세이브 뒤: 감기"), Has(GrimSurvivalTags::Status_Sick_Cold));
	TestTrue(TEXT("세이브 뒤: 열병"), Has(GrimSurvivalTags::Status_Sick_Fever));
	TestEqual(TEXT("세이브 뒤: 감기 남은 낫는 시간"), Survival->GetSicknessRecoveryLeft(EGrimDisease::Cold), Full - 100.f, 1e-2f);
	TestEqual(TEXT("세이브 뒤: 열병 남은 낫는 시간"), Survival->GetSicknessRecoveryLeft(EGrimDisease::Fever), Full, 1e-2f);

	// 들꽃차(SicknessRemedies): 남은 시간을 줄인다 — 감기는 0 이 되어 낫고, 열병은 줄어든다
	const FName Tea(TEXT("PetalTea"));
	const FGrimSicknessRemedy* Remedy = GetDefault<UGrimSurvivalSettings>()->FindSicknessRemedy(Tea);
	if (!TestNotNull(TEXT("ini: 들꽃차 약"), Remedy) || !TestNotNull(TEXT("표: 들꽃차"), UGrimItemSettings::GetDatabase().Find(Tea)))
	{
		return false;
	}
	TestEqual(TEXT("들꽃차 −150초"), Remedy->RecoverySeconds, 150.f, 1e-3f);
	Bag->AddItem(FGrimItemInstance(Tea, 3), false);
	auto SlotOf = [Bag](FName ItemId) { return Bag->GetSlots().IndexOfByPredicate([ItemId](const FGrimItemInstance& Slot) { return Slot.ItemId == ItemId; }); };
	TArray<TPair<EGrimItemNotice, int32>> Notices;
	const FDelegateHandle NoticeHandle = Bag->OnNotice.AddLambda([&Notices](UGrimInventoryComponent*, EGrimItemNotice Notice, FName, int32 Count) { Notices.Add({ Notice, Count }); });
	TestEqual(TEXT("들꽃차 먹기"), Bag->UseItem(SlotOf(Tea)), EGrimItemUseResult::Eaten);
	TestEqual(TEXT("열병 300 → 150"), Survival->GetSicknessRecoveryLeft(EGrimDisease::Fever), Full - 150.f, 1e-2f);
	TestTrue(TEXT("감기 200 → 50 … 아직 앓는다"), Has(GrimSurvivalTags::Status_Sick_Cold));
	TestEqual(TEXT("감기 남은 50초"), Survival->GetSicknessRecoveryLeft(EGrimDisease::Cold), Full - 250.f, 1e-2f);
	TestTrue(TEXT("「빨리 낫는다」 알림"), Notices.Num() > 0 && Notices.Last().Key == EGrimItemNotice::Remedied && Notices.Last().Value == 150);
	Bag->UseItem(SlotOf(Tea));
	TestFalse(TEXT("두 잔: 감기 나음"), Has(GrimSurvivalTags::Status_Sick_Cold));
	TestFalse(TEXT("두 잔: 열병 나음"), Has(GrimSurvivalTags::Status_Sick_Fever));
	Bag->UseItem(SlotOf(Tea));
	TestTrue(TEXT("앓지 않으면 그냥 먹었다 알림"), Notices.Last().Key == EGrimItemNotice::Eaten);

	// 해독 물약(bCuresDisease): 바로 낫는다
	Survival->ApplyDisease(EGrimDisease::Fever);
	const FName Antidote(TEXT("AntidotePotion"));
	if (TestNotNull(TEXT("표: 해독 물약"), UGrimItemSettings::GetDatabase().Find(Antidote)))
	{
		Bag->AddItem(FGrimItemInstance(Antidote, 1), false);
		Bag->UseItem(SlotOf(Antidote));
		TestFalse(TEXT("해독 물약: 열병 바로 나음"), Has(GrimSurvivalTags::Status_Sick_Fever));
		TestEqual(TEXT("해독 물약: 낫는 시간 0"), Survival->GetSicknessRecoveryLeft(EGrimDisease::Fever), 0.f);
	}

	// 신성 치료 자리: 대상 ASC 에 치료 GE 를 걸면 낫는다(생존 컴포넌트를 거치지 않아도)
	Survival->ApplyDisease(EGrimDisease::Cold);
	ASC->ApplyGameplayEffectToSelf(GetDefault<UGrimCureDiseaseEffect>(), 1.f, ASC->MakeEffectContext());
	TestFalse(TEXT("치료 GE: 감기 나음"), Has(GrimSurvivalTags::Status_Sick_Cold));
	Survival->TickSicknessRecovery(ASC, 1.f, Normal);
	TestEqual(TEXT("치료 GE 뒤 낫는 시간도 0"), Survival->GetSicknessRecoveryLeft(EGrimDisease::Cold), 0.f);

	// 정상 체온에서 끝까지 — 저절로 낫는다
	Survival->ApplyDisease(EGrimDisease::Fever);
	Tick(Full - 1.f, Normal);
	TestTrue(TEXT("1초 전엔 아직"), Has(GrimSurvivalTags::Status_Sick_Fever));
	Tick(1.f, Normal);
	TestFalse(TEXT("정상 체온 5분 → 열병 나음"), Has(GrimSurvivalTags::Status_Sick_Fever));

	Bag->OnNotice.Remove(NoticeHandle);
	return true;
}

#endif

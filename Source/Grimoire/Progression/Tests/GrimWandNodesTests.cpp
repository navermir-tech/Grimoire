#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// Q288(2026-12-01 「제안대로」): 낮은 서클에서 쓸모없던 시전 속도 노드 둘을 5서클 노드로 옮기고, 그 자리엔 낮은 서클에도 쓸모 있는 노드.
#include "Base/GrimBaseTypes.h"
#include "Core/GrimPlayerState.h"
#include "Magic/GrimMagicAttributeSet.h"
#include "Progression/GrimLevelComponent.h"
#include "Progression/GrimProgressionSettings.h"
#include "Progression/GrimProgressionTypes.h"
#include "Progression/GrimSkillTreeComponent.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"

namespace GrimWandNodesTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	const FGrimSkillEffect* FindEffect(const FGrimSkillNode* Node, const TCHAR* Key)
	{
		return Node ? Node->Effects.FindByPredicate([Key](const FGrimSkillEffect& Effect) { return Effect.Key == FName(Key); }) : nullptr;
	}

	struct FWandTestWorld
	{
		UWorld* World = nullptr;

		FWandTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimWandNodesTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
		}

		~FWandTestWorld()
		{
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimWandNodesTest, "Grimoire.Progression.WandNodes", GrimWandNodesTestsLocal::WorldFlags)
bool FGrimWandNodesTest::RunTest(const FString& Parameters)
{
	using namespace GrimWandNodesTestsLocal;
	UGrimLevelSettings::ResetCurve();
	UGrimSkillTreeSettings::ResetDefinition();
	const FGrimSkillTreeDefinition& Definition = UGrimSkillTreeSettings::GetDefinition();
	if (!TestTrue(TEXT("트리 표"), Definition.Nodes.Num() > 0))
	{
		return false;
	}

	// 표: 시전 속도(CastSpeedScale) 노드는 모두 5서클 이상 · 설명에 「시전 시간이 있는 마법」
	int32 CastSpeedNodes = 0;
	for (const FGrimSkillNode& Node : Definition.Nodes)
	{
		if (FindEffect(&Node, TEXT("CastSpeedScale")))
		{
			++CastSpeedNodes;
			TestTrue(FString::Printf(TEXT("%s: 시전 속도 노드는 5서클부터(시전 시간은 5서클부터)"), *Node.Id.ToString()), Node.RequiredCircle >= 5);
			TestTrue(FString::Printf(TEXT("%s: 설명에 「시전 시간이 있는 마법」"), *Node.Id.ToString()), Node.Description.ToString().Contains(TEXT("시전 시간이 있는 마법")));
		}
	}
	TestEqual(TEXT("시전 속도 노드 둘(빠른 손 · 영창 다루기)"), CastSpeedNodes, 2);

	const FGrimSkillNode* Root = Definition.Find(TEXT("Wand.Power"));
	const FGrimSkillEffect* RootWear = FindEffect(Root, TEXT("Wand.Durability"));
	TestTrue(TEXT("완드 다루기(뿌리 · 1서클) = 완드가 덜 닳는다 −5%"), Root && Root->RequiredCircle == 1 && RootWear && !RootWear->bMultiply && FMath::IsNearlyEqual(RootWear->Value, -5.f));
	const FGrimSkillNode* Slot = Definition.Find(TEXT("Wand.Interaction"));
	const FGrimSkillEffect* SlotMana = FindEffect(Slot, TEXT("ManaCostScale"));
	TestTrue(TEXT("빠른 손 자리(2서클) = 마나 소모 ×0.98"), Slot && Slot->RequiredCircle == 2 && SlotMana && SlotMana->bMultiply && FMath::IsNearlyEqual(SlotMana->Value, 0.98f));

	// 순수: 완드가 닳는 양
	TestEqual(TEXT("보정 없음 → 그대로"), FGrimDurabilityMath::GetWandWear(1.f, 0.f), 1.f, 1e-5f);
	TestEqual(TEXT("완드 다루기 + 완드 손질(−15%) → ×0.85"), FGrimDurabilityMath::GetWandWear(1.f, -15.f), 0.85f, 1e-5f);
	TestEqual(TEXT("−100% 아래로는 0(늘어나지 않음)"), FGrimDurabilityMath::GetWandWear(1.f, -150.f), 0.f, 1e-5f);

	// 컴포넌트: 찍으면 합계가 장비 쪽이 읽는 값이 되고, 시전 속도 노드는 4서클에서 막힌다
	FWandTestWorld TestWorld;
	AGrimPlayerState* Player = TestWorld.World->SpawnActor<AGrimPlayerState>();
	if (!TestNotNull(TEXT("플레이어"), Player))
	{
		return false;
	}
	UAbilitySystemComponent* ASC = Player->GetAbilitySystemComponent();
	ASC->InitAbilityActorInfo(Player, Player);
	if (!ASC->GetSet<UGrimMagicAttributeSet>())
	{
		ASC->AddSpawnedAttribute(Player->GetMagicSet());
	}
	if (!ASC->GetSet<UGrimVitalAttributeSet>())
	{
		ASC->AddSpawnedAttribute(Player->GetVitalSet());
	}
	ASC->SetNumericAttributeBase(UGrimMagicAttributeSet::GetCircleAttribute(), 4.f);
	UGrimLevelComponent* Level = Player->GetCharacterLevel();
	UGrimSkillTreeComponent* Tree = Player->GetSkillTree();
	if (!TestNotNull(TEXT("레벨"), Level) || !TestNotNull(TEXT("트리"), Tree))
	{
		return false;
	}
	Level->SetLevel(20);
	for (const TCHAR* Id : { TEXT("Wand.Power"), TEXT("Wand.Efficiency"), TEXT("Wand.Status"), TEXT("Wand.Interaction"), TEXT("Wand.Survival") })
	{
		TestEqual(FString::Printf(TEXT("찍기 %s"), Id), Tree->TryUnlock(Id), EGrimSkillUnlockResult::Unlocked);
	}
	TestEqual(TEXT("완드 덜 닳기 합 −15(장비가 읽는 Wand.Durability)"), Tree->GetEffectValue(TEXT("Wand.Durability")), -15.f, 1e-4f);
	TestEqual(TEXT("마나 소모 ×0.98(어트리뷰트)"), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetManaCostScaleAttribute()), 0.98f, 1e-4f);
	TestEqual(TEXT("시전 속도 그대로 ×1(낮은 서클에 시전 속도 노드 없음)"), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetCastSpeedScaleAttribute()), 1.f, 1e-4f);
	TestEqual(TEXT("4서클 — 빠른 손 막힘"), Tree->TryUnlock(TEXT("Wand.QuickHands")), EGrimSkillUnlockResult::CircleTooLow);
	ASC->SetNumericAttributeBase(UGrimMagicAttributeSet::GetCircleAttribute(), 5.f);
	TestEqual(TEXT("5서클 — 빠른 손"), Tree->TryUnlock(TEXT("Wand.QuickHands")), EGrimSkillUnlockResult::Unlocked);
	TestEqual(TEXT("5서클 — 영창 다루기"), Tree->TryUnlock(TEXT("Wand.SteadyChant")), EGrimSkillUnlockResult::Unlocked);
	TestEqual(TEXT("시전 속도 ×1.03 × 1.03"), ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetCastSpeedScaleAttribute()), 1.03f * 1.03f, 1e-4f);
	return true;
}

#endif

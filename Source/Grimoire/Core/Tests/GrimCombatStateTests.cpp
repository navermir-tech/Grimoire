#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 공용 전투 상태(Q338 · Q339 확정 2026-12-01): 순수 판정 · 플레이어 상태 · 생물끼리 피해 · 전투 뒤 회복. 설계 docs/systems/combat-state.md
#include "Core/GrimCombatSettings.h"
#include "Core/GrimCombatStateComponent.h"
#include "Core/GrimGameplayTags.h"
#include "Core/GrimPlayerState.h"
#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Factions/Hunters/GrimHunter.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Survival/GrimSurvivalModel.h"
#include "Survival/GrimSurvivalSettings.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"

namespace GrimCombatStateTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	struct FCombatTestWorld
	{
		UWorld* World = nullptr;

		FCombatTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimCombatStateTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FCombatTestWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}

		AGrimCreature* Spawn(FName SpeciesId, int32 Seed, const FVector& Foot) const
		{
			UGrimCreatureSpecies* Species = UGrimCreatureSettings::Get()->FindSpecies(SpeciesId);
			if (!Species)
			{
				return nullptr;
			}
			const FGrimCreatureInstance Instance = GrimCreatureMath::RollInstance(*Species, Seed, UGrimCreatureSettings::Get()->Roll);
			AGrimCreature* Creature = AGrimCreature::SpawnCreature(World, Species, Instance, Foot, 0.f);
			if (Creature && Creature->GetController())
			{
				Creature->GetController()->UnPossess(); // AI 없이 제자리 — 판정만 본다
			}
			return Creature;
		}
	};
}

// 순수: 끝 판정 · 덮어쓰기 · 흔들림 막기 · 전투 뒤 회복 배율 · 생존 틱의 회복 배율
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCombatMathTest, "Grimoire.Combat.Math", GrimCombatStateTestsLocal::PureFlags)
bool FGrimCombatMathTest::RunTest(const FString& Parameters)
{
	TestTrue(TEXT("싸운 적 없고 아무도 없음 → 끝"), FGrimCombatMath::IsCombatOver(-1.f, 10.f, -1.f, 1200.f));
	TestFalse(TEXT("맞은 지 5초 → 아직"), FGrimCombatMath::IsCombatOver(5.f, 10.f, -1.f, 1200.f));
	TestFalse(TEXT("10초 지났어도 위협 8 m → 아직"), FGrimCombatMath::IsCombatOver(30.f, 10.f, 800.f, 1200.f));
	TestTrue(TEXT("10초 · 위협 15 m → 끝"), FGrimCombatMath::IsCombatOver(10.f, 10.f, 1500.f, 1200.f));
	TestEqual(TEXT("생물 판정은 공용과 같다"), GrimCreatureMath::IsCombatOver(5.f, 10.f, -1.f, 1200.f), FGrimCombatMath::IsCombatOver(5.f, 10.f, -1.f, 1200.f));

	TestEqual(TEXT("덮어쓰기 0 → 공용"), FGrimCombatMath::ResolveTuning(0.f, 10.f), 10.f);
	TestEqual(TEXT("덮어쓰기 20 → 20"), FGrimCombatMath::ResolveTuning(20.f, 10.f), 20.f);

	bool bPending = false;
	TestTrue(TEXT("전투 중 · 아직 → 그대로"), FGrimCombatMath::StepCombatState(true, false, bPending) && !bPending);
	TestTrue(TEXT("첫 「끝」 → 아직 전투(한 번 더 본다)"), FGrimCombatMath::StepCombatState(true, true, bPending) && bPending);
	TestTrue(TEXT("그 사이 다시 위협 → 전투 · 기억 지움"), FGrimCombatMath::StepCombatState(true, false, bPending) && !bPending);
	FGrimCombatMath::StepCombatState(true, true, bPending);
	TestFalse(TEXT("「끝」 두 번 → 끝"), FGrimCombatMath::StepCombatState(true, true, bPending));

	TestEqual(TEXT("회복: 전투 중 ×1"), FGrimCombatMath::GetRecoveryScale(true, -1.f, 60.f, 1.5f), 1.f);
	TestEqual(TEXT("회복: 끝난 지 10초 ×1.5"), FGrimCombatMath::GetRecoveryScale(false, 10.f, 60.f, 1.5f), 1.5f);
	TestEqual(TEXT("회복: 끝난 지 60초 ×1"), FGrimCombatMath::GetRecoveryScale(false, 60.f, 60.f, 1.5f), 1.f);
	TestEqual(TEXT("회복: 싸운 적 없음 ×1"), FGrimCombatMath::GetRecoveryScale(false, -1.f, 60.f, 1.5f), 1.f);
	TestEqual(TEXT("회복: 창 0 이하 = 전투 밖이면 늘"), FGrimCombatMath::GetRecoveryScale(false, -1.f, 0.f, 1.5f), 1.5f);

	const UGrimCombatSettings* Settings = UGrimCombatSettings::Get();
	TestTrue(TEXT("ini: 10초 · 12 m · ×1.5 · 60초"), FMath::IsNearlyEqual(Settings->QuietSeconds, 10.f) && FMath::IsNearlyEqual(Settings->ClearRadius, 1200.f)
		&& FMath::IsNearlyEqual(Settings->PostCombatRecoveryScale, 1.5f) && FMath::IsNearlyEqual(Settings->PostCombatRecoverySeconds, 60.f));

	// 생존 틱: 전투 뒤 HP 회복 ×1.5, 마나는 기본 회복의 넘는 몫(+0.5 × 기본)을 더하고 감기 깎기와 합친다
	const FGrimSurvivalRules Rules = UGrimSurvivalSettings::GetRules();
	FGrimSurvivalInputs Inputs;
	Inputs.Health = 50.f;
	Inputs.MaxHealth = 100.f;
	Inputs.Hunger = 100.f;
	Inputs.BodyTemperature = Rules.Vital.NormalBodyTemperature;
	Inputs.Mana = 10.f;
	Inputs.MaxMana = 100.f;
	Inputs.BaseManaRegenPerSecond = 2.f;
	const FGrimSurvivalDeltas Plain = FGrimSurvivalModel::ComputeTick(Inputs, 1.f, Rules);
	Inputs.RecoveryScale = 1.5f;
	const FGrimSurvivalDeltas Rested = FGrimSurvivalModel::ComputeTick(Inputs, 1.f, Rules);
	TestTrue(TEXT("HP 회복이 있다"), Plain.Health > 0.f);
	TestEqual(TEXT("전투 뒤 HP 회복 ×1.5"), Rested.Health, Plain.Health * 1.5f, 1e-4f);
	TestEqual(TEXT("평소 마나 덤 없음"), Plain.Mana, 0.f, 1e-4f);
	TestEqual(TEXT("전투 뒤 마나 덤 = 기본 2 × 0.5"), Rested.Mana, 1.f, 1e-4f);
	Inputs.bColdSick = true;
	const FGrimSurvivalDeltas RestedCold = FGrimSurvivalModel::ComputeTick(Inputs, 1.f, Rules);
	TestEqual(TEXT("감기(−1) 와 합침"), RestedCold.Mana, 1.f - Rules.Disease.ColdManaRegenPenaltyPerSecond, 1e-4f);
	return true;
}

// 플레이어: 싸움 → 전투 중(복제 태그) → 조용한 시간 + 「끝」 두 번 → 끝 → 60초 동안 회복 ×1.5
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCombatPlayerTest, "Grimoire.Combat.Player", GrimCombatStateTestsLocal::WorldFlags)
bool FGrimCombatPlayerTest::RunTest(const FString& Parameters)
{
	using namespace GrimCombatStateTestsLocal;
	FCombatTestWorld TestWorld;
	AGrimPlayerState* Player = TestWorld.World->SpawnActor<AGrimPlayerState>();
	if (!TestNotNull(TEXT("플레이어"), Player))
	{
		return false;
	}
	UAbilitySystemComponent* ASC = Player->GetAbilitySystemComponent();
	ASC->InitAbilityActorInfo(Player, Player);
	UGrimCombatStateComponent* Combat = Player->GetCombatState();
	if (!TestNotNull(TEXT("전투 상태"), Combat))
	{
		return false;
	}
	TestEqual(TEXT("FindFor(PlayerState)"), UGrimCombatStateComponent::FindFor(Player), Combat);
	TestFalse(TEXT("처음엔 전투 아님"), Combat->IsInCombat());
	TestEqual(TEXT("처음 회복 ×1"), Combat->GetRecoveryScaleAt(0.0), 1.f);

	const double T0 = TestWorld.World->GetTimeSeconds();
	Combat->NotifyCombatActivity(nullptr);
	TestTrue(TEXT("싸움 → 전투 중"), Combat->IsInCombat());
	TestTrue(TEXT("태그 State.InCombat"), ASC->HasMatchingGameplayTag(GrimCombatTags::State_InCombat));
	TestEqual(TEXT("전투 중 회복 ×1"), Combat->GetRecoveryScaleAt(T0 + 1.0), 1.f);
	Combat->EvaluateAt(T0 + 5.0);
	TestTrue(TEXT("5초 — 아직"), Combat->IsInCombat());
	Combat->EvaluateAt(T0 + 10.5);
	TestTrue(TEXT("10.5초 첫 「끝」 — 한 번 더 본다"), Combat->IsInCombat());
	Combat->EvaluateAt(T0 + 11.5);
	TestFalse(TEXT("11.5초 둘째 「끝」 — 끝"), Combat->IsInCombat());
	TestFalse(TEXT("태그 뗌"), ASC->HasMatchingGameplayTag(GrimCombatTags::State_InCombat));
	TestEqual(TEXT("끝난 지 20초 회복 ×1.5"), Combat->GetRecoveryScaleAt(T0 + 31.5), 1.5f);
	TestEqual(TEXT("끝난 지 70초 회복 ×1"), Combat->GetRecoveryScaleAt(T0 + 81.5), 1.f);
	TestTrue(TEXT("알림 글(위협 없음)"), Combat->DescribeCombat().Contains(TEXT("조용히")));
	return true;
}

// 플레이어: 반경 안의 사냥꾼은 위협(12-06 플레이테스트 — 생물만 세어 사냥꾼과 싸우는 동안 위협이 없었다), 반경 밖은 아님
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCombatHunterThreatTest, "Grimoire.Combat.HunterThreat", GrimCombatStateTestsLocal::WorldFlags)
bool FGrimCombatHunterThreatTest::RunTest(const FString& Parameters)
{
	using namespace GrimCombatStateTestsLocal;
	FCombatTestWorld TestWorld;
	AGrimPlayerState* Player = TestWorld.World->SpawnActor<AGrimPlayerState>();
	APlayerController* Controller = TestWorld.World->SpawnActor<APlayerController>();
	APawn* Pawn = TestWorld.World->SpawnActor<APawn>(FVector::ZeroVector, FRotator::ZeroRotator);
	if (!TestNotNull(TEXT("플레이어"), Player) || !TestNotNull(TEXT("컨트롤러"), Controller) || !TestNotNull(TEXT("몸"), Pawn))
	{
		return false;
	}
	Controller->PlayerState = Player;
	Controller->Possess(Pawn);
	if (!TestEqual(TEXT("플레이어 상태의 몸"), Player->GetPawn(), Pawn))
	{
		return false;
	}
	UGrimCombatStateComponent* Combat = Player->GetCombatState();
	if (!TestNotNull(TEXT("전투 상태"), Combat))
	{
		return false;
	}
	const float Radius = Combat->GetClearRadius();
	AGrimHunter* Far = AGrimHunter::SpawnHunter(TestWorld.World, TEXT("Tracker"), FVector(Radius + 2000.f, 0.f, 0.f), 180.f);
	if (!TestNotNull(TEXT("먼 사냥꾼"), Far))
	{
		return false;
	}
	float Distance = -1.f;
	TestNull(TEXT("반경 밖 사냥꾼은 위협 아님"), Combat->FindNearestThreat(Radius, Distance));
	AGrimHunter* Near = AGrimHunter::SpawnHunter(TestWorld.World, TEXT("Butcher"), FVector(Radius * 0.5f, 0.f, 0.f), 180.f);
	if (!TestNotNull(TEXT("가까운 사냥꾼"), Near))
	{
		return false;
	}
	TestEqual(TEXT("반경 안 사냥꾼은 위협"), Combat->FindNearestThreat(Radius, Distance), static_cast<AActor*>(Near));
	TestTrue(TEXT("거리"), FMath::IsNearlyEqual(Distance, Radius * 0.5f, 50.f));
	return true;
}

// 생물: 상대가 있는 피해 → 양쪽 전투, 상대 없는 피해(자기 · 환경) → 아님, 나를 노린 상대가 12 m 안이면 안 끝남 · 멀어지면 끝
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCombatCreatureTest, "Grimoire.Combat.Creature", GrimCombatStateTestsLocal::WorldFlags)
bool FGrimCombatCreatureTest::RunTest(const FString& Parameters)
{
	using namespace GrimCombatStateTestsLocal;
	FCombatTestWorld TestWorld;
	AGrimCreature* A = TestWorld.Spawn(TEXT("Jackalope"), 11, FVector(0.f, 0.f, 0.f));
	AGrimCreature* B = TestWorld.Spawn(TEXT("Jackalope"), 12, FVector(500.f, 0.f, 0.f));
	AGrimCreature* C = TestWorld.Spawn(TEXT("Jackalope"), 13, FVector(-5000.f, 0.f, 0.f));
	if (!TestNotNull(TEXT("재칼로프 A"), A) || !TestNotNull(TEXT("재칼로프 B"), B) || !TestNotNull(TEXT("재칼로프 C"), C))
	{
		return false;
	}
	UGrimCombatStateComponent* CombatA = A->GetCombatState();
	UGrimCombatStateComponent* CombatB = B->GetCombatState();
	UGrimCombatStateComponent* CombatC = C->GetCombatState();
	if (!TestNotNull(TEXT("A 전투 상태"), CombatA) || !TestNotNull(TEXT("B 전투 상태"), CombatB) || !TestNotNull(TEXT("C 전투 상태"), CombatC))
	{
		return false;
	}
	TestEqual(TEXT("종 덮어쓰기 없음 → 공용 10초"), CombatA->GetQuietSeconds(), UGrimCombatSettings::Get()->QuietSeconds);

	// 상대 없는 피해(효과의 주인 = 자기 — 불 · 환경)는 싸움이 아니다
	C->ApplyDebugDamage(1.f, GrimTags::Element_Fire, nullptr);
	TestFalse(TEXT("상대 없는 피해 → 전투 아님"), CombatC->IsInCombat());

	// A 가 B 를 때림 → 둘 다 전투 중
	B->ApplyDebugDamage(1.f, GrimTags::Element_Fire, A->GetAbilitySystemComponent());
	TestTrue(TEXT("맞은 B 전투 중"), CombatB->IsInCombat());
	TestTrue(TEXT("때린 A 도 전투 중"), CombatA->IsInCombat());
	TestTrue(TEXT("생물 태그(서버 전용) — 서버 ASC 엔 있다"), B->GetAbilitySystemComponent()->HasMatchingGameplayTag(GrimCombatTags::State_InCombat));
	TestFalse(TEXT("C 는 그대로"), CombatC->IsInCombat());

	// B 를 노린 A 가 5 m — 20초가 지나도 안 끝난다
	float Distance = -1.f;
	TestEqual(TEXT("B 의 위협 = A(나를 노린 상대)"), CombatB->FindNearestThreat(CombatB->GetClearRadius(), Distance), static_cast<AActor*>(A));
	const double T0 = TestWorld.World->GetTimeSeconds();
	CombatB->EvaluateAt(T0 + 20.0);
	CombatB->EvaluateAt(T0 + 21.0);
	TestTrue(TEXT("위협이 12 m 안 → 아직 전투"), CombatB->IsInCombat());
	TestTrue(TEXT("알림 글에 거리"), CombatB->DescribeCombat().Contains(TEXT(" m)")));
	// A 가 30 m 밖으로 → 「끝」 두 번이면 끝
	A->SetActorLocation(FVector(3500.f, 0.f, 0.f));
	CombatB->EvaluateAt(T0 + 22.0);
	TestTrue(TEXT("첫 「끝」"), CombatB->IsInCombat());
	CombatB->EvaluateAt(T0 + 23.0);
	TestFalse(TEXT("둘째 「끝」 → 끝"), CombatB->IsInCombat());
	TestTrue(TEXT("맨드레이크 다시 묻힘이 쓰는 즉시 판정도 끝"), CombatB->IsCombatOverAt(T0 + 23.0));
	return true;
}

#endif

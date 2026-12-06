// 보스 순수 계산 · 표 시험 — docs/systems/ruin-guardian 「시험」.
#include "Misc/AutomationTest.h"
#include "Creatures/Boss/GrimBossBarWidget.h"
#include "Creatures/Boss/GrimBossMath.h"
#include "Creatures/Boss/GrimBossSettings.h"
#include "Creatures/GrimCreatureSettings.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTypes.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GrimBossTestLocal
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	TArray<FGrimBossHealthPoint> Points()
	{
		TArray<FGrimBossHealthPoint> Out;
		for (const TPair<int32, float>& Pair : TArray<TPair<int32, float>>{ { 4, 2.6f }, { 1, 1.f }, { 8, 4.5f }, { 2, 1.6f } })
		{
			FGrimBossHealthPoint& Point = Out.AddDefaulted_GetRef();
			Point.Players = Pair.Key;
			Point.Scale = Pair.Value;
		}
		return Out;
	}

	FGrimBossAttack Attack(EGrimBossAttackKind Kind, float MinRange, float MaxRange, bool bEnragedOnly = false, int32 Every = 0)
	{
		FGrimBossAttack Out;
		Out.Kind = Kind;
		Out.MinRange = MinRange;
		Out.MaxRange = MaxRange;
		Out.bEnragedOnly = bEnragedOnly;
		Out.Every = Every;
		return Out;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBossSleepWakeTest, "Grimoire.Boss.SleepWake", GrimBossTestLocal::Flags)
bool FGrimBossSleepWakeTest::RunTest(const FString& Parameters)
{
	TestTrue(TEXT("잠든 동안 면역"), FGrimBossMath::IsImmune(EGrimBossPhase::Asleep));
	TestFalse(TEXT("깨면 면역 아님"), FGrimBossMath::IsImmune(EGrimBossPhase::Waking));
	TestFalse(TEXT("싸우는 중 면역 아님"), FGrimBossMath::IsImmune(EGrimBossPhase::Tired));
	TestFalse(TEXT("멀면 안 깸"), FGrimBossMath::ShouldWake(EGrimBossPhase::Asleep, 1500.f, 900.f, false));
	TestTrue(TEXT("방 가운데로 오면 깸"), FGrimBossMath::ShouldWake(EGrimBossPhase::Asleep, 900.f, 900.f, false));
	TestTrue(TEXT("맞으면 깸(멀어도)"), FGrimBossMath::ShouldWake(EGrimBossPhase::Asleep, 5000.f, 900.f, true));
	TestFalse(TEXT("아무도 없으면 안 깸"), FGrimBossMath::ShouldWake(EGrimBossPhase::Asleep, TNumericLimits<float>::Max(), 900.f, false));
	TestFalse(TEXT("이미 깬 보스는 다시 안 깸"), FGrimBossMath::ShouldWake(EGrimBossPhase::Ready, 100.f, 900.f, true));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBossWeakSpotTest, "Grimoire.Boss.WeakSpot", GrimBossTestLocal::Flags)
bool FGrimBossWeakSpotTest::RunTest(const FString& Parameters)
{
	// 배율: 지친 동안 뿔만
	TestEqual(TEXT("지친 뿔 ×2"), FGrimBossMath::DamageMultiplier(EGrimBossPhase::Tired, true, 2.f), 2.f);
	TestEqual(TEXT("지친 몸 ×1"), FGrimBossMath::DamageMultiplier(EGrimBossPhase::Tired, false, 2.f), 1.f);
	for (const EGrimBossPhase Phase : { EGrimBossPhase::Asleep, EGrimBossPhase::Waking, EGrimBossPhase::Ready, EGrimBossPhase::Attack, EGrimBossPhase::Dead })
	{
		TestEqual(*FString::Printf(TEXT("상태 %d 뿔 ×1"), static_cast<int32>(Phase)), FGrimBossMath::DamageMultiplier(Phase, true, 2.f), 1.f);
	}

	// 장부: 피해 → 자극 차례
	const int32 A = 1, B = 2;
	{
		FGrimBossHitLedger Ledger;
		Ledger.NoteDamage(&A, 10.f, 1);
		const FGrimBossHitResult Body = Ledger.NoteHit(&A, 1, false, true, 2.f);
		TestEqual(TEXT("몸만: 더하기 없음"), Body.Bonus, 0.f);
		TestEqual(TEXT("몸만: 돌려주기 없음"), Body.Refund, 0.f);
	}
	{
		FGrimBossHitLedger Ledger;
		Ledger.NoteDamage(&A, 10.f, 1);
		const FGrimBossHitResult Horn = Ledger.NoteHit(&A, 1, true, true, 2.f);
		TestEqual(TEXT("지친 뿔만: +10(×2)"), Horn.Bonus, 10.f);
		TestEqual(TEXT("지친 뿔만: 돌려주기 없음"), Horn.Refund, 0.f);
	}
	{
		FGrimBossHitLedger Ledger;
		Ledger.NoteDamage(&A, 10.f, 1);
		const FGrimBossHitResult Horn = Ledger.NoteHit(&A, 1, true, false, 2.f);
		TestEqual(TEXT("안 지친 뿔: 더하기 없음"), Horn.Bonus, 0.f);
	}
	{
		// 부채꼴: 몸 먼저, 뿔 나중(같은 프레임) → 뿔 몫은 돌려주고 몸 몫에 배율
		FGrimBossHitLedger Ledger;
		Ledger.NoteDamage(&A, 10.f, 1);
		Ledger.NoteHit(&A, 1, false, true, 2.f);
		Ledger.NoteDamage(&A, 10.f, 1);
		const FGrimBossHitResult Horn = Ledger.NoteHit(&A, 1, true, true, 2.f);
		TestEqual(TEXT("몸 → 뿔: 돌려주기 10"), Horn.Refund, 10.f);
		TestEqual(TEXT("몸 → 뿔: 더하기 10"), Horn.Bonus, 10.f);
		TestEqual(TEXT("몸 → 뿔: 합 20 = 한 번 ×2"), 10.f + 10.f - Horn.Refund + Horn.Bonus, 20.f);
	}
	{
		// 뿔 먼저, 몸 나중 → 몸 몫을 돌려준다
		FGrimBossHitLedger Ledger;
		Ledger.NoteDamage(&A, 10.f, 1);
		const FGrimBossHitResult Horn = Ledger.NoteHit(&A, 1, true, true, 2.f);
		Ledger.NoteDamage(&A, 10.f, 1);
		const FGrimBossHitResult Body = Ledger.NoteHit(&A, 1, false, true, 2.f);
		TestEqual(TEXT("뿔 → 몸: 합 20"), 10.f + 10.f + Horn.Bonus - Body.Refund, 20.f);
	}
	{
		// 다른 프레임 · 다른 사람은 따로
		FGrimBossHitLedger Ledger;
		Ledger.NoteDamage(&A, 10.f, 1);
		Ledger.NoteHit(&A, 1, false, true, 2.f);
		Ledger.NoteDamage(&A, 10.f, 2);
		const FGrimBossHitResult Next = Ledger.NoteHit(&A, 2, true, true, 2.f);
		TestEqual(TEXT("다음 프레임 뿔: 돌려주기 없음"), Next.Refund, 0.f);
		TestEqual(TEXT("다음 프레임 뿔: +10"), Next.Bonus, 10.f);
		Ledger.NoteDamage(&B, 6.f, 2);
		const FGrimBossHitResult Other = Ledger.NoteHit(&B, 2, true, true, 2.f);
		TestEqual(TEXT("다른 사람 뿔: 제 몫만 +6"), Other.Bonus, 6.f);
		TestEqual(TEXT("다른 사람 뿔: 돌려주기 없음"), Other.Refund, 0.f);
	}
	{
		// 피해 없는 자극(막힘)은 아무것도 안 한다
		FGrimBossHitLedger Ledger;
		const FGrimBossHitResult None = Ledger.NoteHit(&A, 1, true, true, 2.f);
		TestEqual(TEXT("피해 없음: 더하기 없음"), None.Bonus, 0.f);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBossEnrageTest, "Grimoire.Boss.Enrage", GrimBossTestLocal::Flags)
bool FGrimBossEnrageTest::RunTest(const FString& Parameters)
{
	bool bEnraged = false;
	int32 Count = 0;
	for (const float Ratio : { 1.f, 0.8f, 0.51f, 0.5f, 0.49f, 0.3f, 0.7f, 0.2f, 0.05f })
	{
		if (FGrimBossMath::ShouldEnrage(bEnraged, Ratio, 0.5f))
		{
			bEnraged = true;
			++Count;
		}
	}
	TestTrue(TEXT("반 아래에서 성남"), bEnraged);
	TestEqual(TEXT("한 번만"), Count, 1);
	TestFalse(TEXT("딱 반은 아직"), FGrimBossMath::ShouldEnrage(false, 0.5f, 0.5f));
	TestFalse(TEXT("죽은 몸(0)은 안 성남"), FGrimBossMath::ShouldEnrage(false, 0.f, 0.5f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBossResetTest, "Grimoire.Boss.Reset", GrimBossTestLocal::Flags)
bool FGrimBossResetTest::RunTest(const FString& Parameters)
{
	TestFalse(TEXT("아직 기다림"), FGrimBossMath::ShouldReset(EGrimBossPhase::Ready, 5.9f, 6.f));
	TestTrue(TEXT("방이 6 초 비면 처음으로"), FGrimBossMath::ShouldReset(EGrimBossPhase::Ready, 6.f, 6.f));
	TestTrue(TEXT("공격 중에도"), FGrimBossMath::ShouldReset(EGrimBossPhase::Attack, 7.f, 6.f));
	TestTrue(TEXT("지친 중에도"), FGrimBossMath::ShouldReset(EGrimBossPhase::Tired, 7.f, 6.f));
	TestFalse(TEXT("잠든 보스는 그대로"), FGrimBossMath::ShouldReset(EGrimBossPhase::Asleep, 100.f, 6.f));
	TestFalse(TEXT("쓰러진 보스는 그대로"), FGrimBossMath::ShouldReset(EGrimBossPhase::Dead, 100.f, 6.f));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBossHealthScaleTest, "Grimoire.Boss.HealthScale", GrimBossTestLocal::Flags)
bool FGrimBossHealthScaleTest::RunTest(const FString& Parameters)
{
	const TArray<FGrimBossHealthPoint> Points = GrimBossTestLocal::Points();
	TestEqual(TEXT("1 명 1.0"), FGrimBossMath::HealthScaleFor(Points, 1), 1.f);
	TestEqual(TEXT("2 명 1.6"), FGrimBossMath::HealthScaleFor(Points, 2), 1.6f);
	TestEqual(TEXT("4 명 2.6"), FGrimBossMath::HealthScaleFor(Points, 4), 2.6f);
	TestEqual(TEXT("8 명 4.5"), FGrimBossMath::HealthScaleFor(Points, 8), 4.5f);
	TestEqual(TEXT("3 명은 2 · 4 사이 2.1"), FGrimBossMath::HealthScaleFor(Points, 3), 2.1f, 0.001f);
	TestEqual(TEXT("6 명은 4 · 8 사이"), FGrimBossMath::HealthScaleFor(Points, 6), 3.55f, 0.001f);
	TestEqual(TEXT("0 명은 첫 점"), FGrimBossMath::HealthScaleFor(Points, 0), 1.f);
	TestEqual(TEXT("10 명은 끝 점"), FGrimBossMath::HealthScaleFor(Points, 10), 4.5f);
	TestEqual(TEXT("점 없음 = 1"), FGrimBossMath::HealthScaleFor({}, 3), 1.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBossAttackTest, "Grimoire.Boss.Attacks", GrimBossTestLocal::Flags)
bool FGrimBossAttackTest::RunTest(const FString& Parameters)
{
	using namespace GrimBossTestLocal;
	const TArray<FGrimBossAttack> Attacks = {
		Attack(EGrimBossAttackKind::Stomp, 0.f, 2600.f, true, 3),
		Attack(EGrimBossAttackKind::Charge, 0.f, 1200.f),
		Attack(EGrimBossAttackKind::Beam, 1200.f, 2600.f) };
	TestEqual(TEXT("가까우면 돌진"), FGrimBossMath::ChooseAttack(Attacks, 600.f, false, 0), 1);
	TestEqual(TEXT("멀면 빛줄기"), FGrimBossMath::ChooseAttack(Attacks, 2000.f, false, 0), 2);
	TestEqual(TEXT("너무 멀면 없음(다가간다)"), FGrimBossMath::ChooseAttack(Attacks, 3000.f, false, 0), INDEX_NONE);
	TestEqual(TEXT("안 성나면 구르기 없음"), FGrimBossMath::ChooseAttack(Attacks, 600.f, false, 2), 1);
	TestEqual(TEXT("성나면 세 번째마다 구르기"), FGrimBossMath::ChooseAttack(Attacks, 600.f, true, 2), 0);
	TestEqual(TEXT("성나도 그 사이는 다른 것"), FGrimBossMath::ChooseAttack(Attacks, 600.f, true, 3), 1);

	FGrimBossAttack Beam = Attack(EGrimBossAttackKind::Beam, 0.f, 1.f);
	Beam.WindupSeconds = 1.f;
	Beam.ActiveSeconds = 1.f;
	Beam.Sweep = 30.f;
	TestFalse(TEXT("예고 동안은 안 맞음"), FGrimBossMath::IsAttackActive(Beam, 0.9f));
	TestTrue(TEXT("맞는 동안"), FGrimBossMath::IsAttackActive(Beam, 1.5f));
	TestFalse(TEXT("끝난 뒤"), FGrimBossMath::IsAttackActive(Beam, 2.f));
	TestEqual(TEXT("예고: 오른쪽 끝"), FGrimBossMath::BeamYawAt(Beam, 0.5f), 30.f);
	TestEqual(TEXT("가운데"), FGrimBossMath::BeamYawAt(Beam, 1.5f), 0.f);
	TestEqual(TEXT("끝: 왼쪽 끝"), FGrimBossMath::BeamYawAt(Beam, 3.f), -30.f);

	const FVector Origin(0.f, 0.f, 300.f);
	TestTrue(TEXT("앞 줄 위"), FGrimBossMath::IsInBeam(Origin, 0.f, FVector(1000.f, 0.f, 0.f), 2000.f, 5.f, 40.f));
	TestTrue(TEXT("반폭 + 몸 안"), FGrimBossMath::IsInBeam(Origin, 0.f, FVector(1000.f, 120.f, 0.f), 2000.f, 5.f, 40.f));
	TestFalse(TEXT("옆으로 벗어남"), FGrimBossMath::IsInBeam(Origin, 0.f, FVector(1000.f, 300.f, 0.f), 2000.f, 5.f, 40.f));
	TestFalse(TEXT("길이 밖"), FGrimBossMath::IsInBeam(Origin, 0.f, FVector(2100.f, 0.f, 0.f), 2000.f, 5.f, 40.f));
	TestFalse(TEXT("뒤"), FGrimBossMath::IsInBeam(Origin, 0.f, FVector(-1000.f, 0.f, 0.f), 2000.f, 5.f, 40.f));
	TestTrue(TEXT("돌린 줄(90도)"), FGrimBossMath::IsInBeam(Origin, 90.f, FVector(0.f, 1000.f, 0.f), 2000.f, 5.f, 40.f));

	TestEqual(TEXT("막대 반"), UGrimBossBarWidget::ComputePercent(50.f, 100.f), 0.5f);
	TestEqual(TEXT("막대 넘침"), UGrimBossBarWidget::ComputePercent(150.f, 100.f), 1.f);
	TestEqual(TEXT("막대 최대 0"), UGrimBossBarWidget::ComputePercent(10.f, 0.f), 0.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimBossTableTest, "Grimoire.Boss.Table", GrimBossTestLocal::Flags)
bool FGrimBossTableTest::RunTest(const FString& Parameters)
{
	UGrimBossSettings::Get()->ReloadTable();
	const TMap<FName, FGrimBossRow>& Bosses = UGrimBossSettings::Get()->GetBosses();
	TestTrue(TEXT("보스 표에 줄이 있다"), Bosses.Num() > 0);
	const TMap<FName, FGrimDungeonRow> Dungeons = UGrimDungeonSubsystem::LoadDungeons();
	for (const TPair<FName, FGrimBossRow>& Pair : Bosses)
	{
		const FGrimBossRow& Row = Pair.Value;
		const FString Id = Pair.Key.ToString();
		TestNotNull(*FString::Printf(TEXT("%s 종 %s 이 생물 설정에 있다"), *Id, *Row.Species.ToString()), UGrimCreatureSettings::Get()->FindSpecies(Row.Species));
		TestTrue(*FString::Printf(TEXT("%s 공격이 있다"), *Id), Row.Attacks.Num() > 0);
		for (const FGrimBossAttack& Attack : Row.Attacks)
		{
			// 모든 공격은 맞기 0.8 초 전에 몸짓 · 빛이 보인다
			TestTrue(*FString::Printf(TEXT("%s %s 예고 0.8 초 이상"), *Id, *Attack.Name.ToString()), Attack.WindupSeconds >= 0.8f);
			TestTrue(*FString::Printf(TEXT("%s %s 전체가 예고 + 맞음 이상"), *Id, *Attack.Name.ToString()),
				Attack.Kind == EGrimBossAttackKind::Charge || Attack.TotalSeconds >= Attack.WindupSeconds + Attack.ActiveSeconds - KINDA_SMALL_NUMBER);
			TestTrue(*FString::Printf(TEXT("%s %s 속성 태그"), *Id, *Attack.Name.ToString()), Attack.Element.IsValid());
		}
		// 1명은 Q442 로 0.8(12-07 자동 플레이테스트 — docs/dev/playtest)
		TestEqual(*FString::Printf(TEXT("%s 1 명 배율"), *Id), FGrimBossMath::HealthScaleFor(Row.HealthScale, 1), 0.8f, 0.001f);
		TestEqual(*FString::Printf(TEXT("%s 2 명 배율"), *Id), FGrimBossMath::HealthScaleFor(Row.HealthScale, 2), 1.6f, 0.001f);
		TestEqual(*FString::Printf(TEXT("%s 4 명 배율"), *Id), FGrimBossMath::HealthScaleFor(Row.HealthScale, 4), 2.6f, 0.001f);
		TestEqual(*FString::Printf(TEXT("%s 8 명 배율"), *Id), FGrimBossMath::HealthScaleFor(Row.HealthScale, 8), 4.5f, 0.001f);
		for (const FName DungeonId : Row.Dungeons)
		{
			TestTrue(*FString::Printf(TEXT("%s 던전 %s 이 던전 표에 있다"), *Id, *DungeonId.ToString()), Dungeons.Contains(DungeonId));
		}
		const FGrimChestRow* Chest = UGrimDungeonSubsystem::FindChest(Row.ChestId);
		TestNotNull(*FString::Printf(TEXT("%s 상자 %s 이 상자 표에 있다"), *Id, *Row.ChestId.ToString()), Chest);
		if (Chest)
		{
			TestTrue(*FString::Printf(TEXT("%s 첫 보상(책)"), *Id), Chest->FirstItems.Num() > 0);
			TestTrue(*FString::Printf(TEXT("%s 날마다 보상(각인석)"), *Id), Chest->Items.Num() > 0 && Chest->ResetDays > 0);
		}
	}
	return true;
}

#endif

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 사냥꾼(H 갈래 — docs/systems/hunters): 생각(상태 바뀜) · 대상 고르기 · 보기 · 맞음 가르기 · 전리품 굴림 · 표 읽기 · 시험 세계에서 시전과 투사체.
#include "Factions/Hunters/GrimHunter.h"
#include "Factions/Hunters/GrimHunterProjectile.h"
#include "Factions/Hunters/GrimHunterSettings.h"
#include "Factions/Hunters/GrimHunterTypes.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemStatics.h"
#include "Magic/GrimSpellDefinition.h"
#include "AbilitySystemComponent.h"
#include "EngineUtils.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "Serialization/Csv/CsvParser.h"

namespace GrimHunterTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	constexpr float AlertSeconds = 0.6f;
	constexpr float HomeArrive = 150.f;

	FGrimHunterDef MakeTracker()
	{
		FGrimHunterDef Def;
		Def.Id = TEXT("Tracker");
		Def.MaxHealth = 60.f;
		Def.SightRadius = 2500.f;
		Def.SightAngle = 120.f;
		Def.HearRadius = 600.f;
		Def.LoseSightSeconds = 6.f;
		Def.LeashRadius = 4000.f;
		Def.KeepMin = 1200.f;
		Def.KeepMax = 2000.f;
		Def.AttackRange = 2500.f;
		Def.Spells = { TEXT("Fire"), TEXT("Wind") };
		return Def;
	}

	FGrimHunterDef MakeOfficer()
	{
		FGrimHunterDef Def = MakeTracker();
		Def.Id = TEXT("Officer");
		Def.EnrageHealthRatio = 0.5f;
		Def.EnrageCooldownScale = 0.5f;
		Def.EnrageDamageScale = 1.3f;
		Def.EnrageWindupScale = 0.75f;
		Def.Damage = 14.f;
		Def.CastWindup = 0.8f;
		Def.CastCooldown = 2.2f;
		Def.MinionKind = TEXT("Tracker");
		Def.MinionCount = 2;
		return Def;
	}

	FGrimHunterSenses Fighting(float Distance)
	{
		FGrimHunterSenses S;
		S.State = EGrimHunterState::Fight;
		S.bHasTarget = true;
		S.bTargetVisible = true;
		S.SecondsSinceSeen = 0.f;
		S.TargetDistance = Distance;
		S.HomeDistance = 500.f;
		return S;
	}

	struct FHunterTestWorld
	{
		UWorld* World = nullptr;

		FHunterTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimHunterTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FHunterTestWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}

		void Tick(float Seconds, float Step = 1.f / 30.f)
		{
			for (float Elapsed = 0.f; Elapsed < Seconds; Elapsed += Step)
			{
				World->Tick(LEVELTICK_All, Step);
			}
		}

		int32 CountProjectiles() const
		{
			int32 Count = 0;
			for (TActorIterator<AGrimHunterProjectile> It(World); It; ++It)
			{
				if (!It->IsActorBeingDestroyed())
				{
					++Count;
				}
			}
			return Count;
		}
	};

	/** 표 한 칸(머리 이름으로) — 시험이 표의 칸 차례에 매이지 않게 */
	TSet<FName> ReadFirstColumn(const FString& CSV)
	{
		TSet<FName> Out;
		const FCsvParser Parser(CSV);
		const FCsvParser::FRows& Rows = Parser.GetRows();
		for (int32 Row = 1; Row < Rows.Num(); ++Row)
		{
			if (Rows[Row].Num() > 0 && FCString::Strlen(Rows[Row][0]) > 0)
			{
				Out.Add(FName(Rows[Row][0]));
			}
		}
		return Out;
	}
}

// 순수: 못 봄 → 순찰, 봄 → 알아챔 → 싸움, 놓침 → 돌아감, 줄 밖 → 돌아감, 집에 닿으면 순찰
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimHunterDecideStatesTest, "Grimoire.Hunters.Decide.States", GrimHunterTestsLocal::PureFlags)
bool FGrimHunterDecideStatesTest::RunTest(const FString& Parameters)
{
	using namespace GrimHunterTestsLocal;
	const FGrimHunterDef Def = MakeTracker();

	FGrimHunterSenses S;
	FGrimHunterDecision D = GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive);
	TestEqual(TEXT("못 보면 순찰"), D.State, EGrimHunterState::Patrol);
	TestEqual(TEXT("순찰은 돌아다님"), D.Move, EGrimHunterMove::Wander);
	TestFalse(TEXT("순찰은 안 쏨"), D.bCast);

	S.bHasTarget = true;
	S.bTargetVisible = true;
	S.TargetDistance = 1500.f;
	D = GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive);
	TestEqual(TEXT("보면 알아챔"), D.State, EGrimHunterState::Alert);
	TestEqual(TEXT("알아챔 말풍선"), D.Line, EGrimHunterLine::Alert);

	S.State = EGrimHunterState::Alert;
	S.StateSeconds = 0.3f;
	D = GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive);
	TestEqual(TEXT("알아챔 시간 전엔 그대로"), D.State, EGrimHunterState::Alert);
	S.StateSeconds = AlertSeconds;
	D = GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive);
	TestEqual(TEXT("알아챔 시간이 지나면 싸움"), D.State, EGrimHunterState::Fight);

	// 순찰 중 맞으면 알아챔 없이 바로 싸움
	FGrimHunterSenses Hit;
	Hit.bHasTarget = true;
	Hit.bProvoked = true;
	D = GrimHunterMath::Decide(Def, Hit, AlertSeconds, HomeArrive);
	TestEqual(TEXT("맞으면 바로 싸움"), D.State, EGrimHunterState::Fight);

	// 싸움 중 잠깐 가려지면 계속, 오래 못 보면 놓침 → 돌아감
	S = Fighting(1500.f);
	S.bTargetVisible = false;
	S.SecondsSinceSeen = 2.f;
	D = GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive);
	TestEqual(TEXT("잠깐 가려지면 싸움 유지"), D.State, EGrimHunterState::Fight);
	TestEqual(TEXT("가려지면 다가감"), D.Move, EGrimHunterMove::Approach);
	S.SecondsSinceSeen = Def.LoseSightSeconds;
	D = GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive);
	TestEqual(TEXT("오래 못 보면 돌아감"), D.State, EGrimHunterState::Return);
	TestEqual(TEXT("놓침 말풍선"), D.Line, EGrimHunterLine::Lost);
	TestEqual(TEXT("돌아감은 집으로"), D.Move, EGrimHunterMove::GoHome);

	S = Fighting(1500.f);
	S.bHasTarget = false;
	TestEqual(TEXT("대상이 없어지면 돌아감"), GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive).State, EGrimHunterState::Return);

	// 정해진 거리(줄) 밖이면 보여도 돌아감
	S = Fighting(1500.f);
	S.HomeDistance = Def.LeashRadius + 1.f;
	TestEqual(TEXT("줄 밖이면 돌아감"), GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive).State, EGrimHunterState::Return);

	// 돌아가는 중: 맞으면(줄 안) 다시 싸움, 집에 닿으면 순찰
	FGrimHunterSenses Back;
	Back.State = EGrimHunterState::Return;
	Back.HomeDistance = 1000.f;
	TestEqual(TEXT("돌아가는 중"), GrimHunterMath::Decide(Def, Back, AlertSeconds, HomeArrive).Move, EGrimHunterMove::GoHome);
	Back.HomeDistance = HomeArrive * 0.5f;
	TestEqual(TEXT("집에 닿으면 순찰"), GrimHunterMath::Decide(Def, Back, AlertSeconds, HomeArrive).State, EGrimHunterState::Patrol);
	Back.HomeDistance = 1000.f;
	Back.bHasTarget = true;
	Back.bProvoked = true;
	TestEqual(TEXT("돌아가다 맞으면 싸움"), GrimHunterMath::Decide(Def, Back, AlertSeconds, HomeArrive).State, EGrimHunterState::Fight);
	Back.HomeDistance = Def.LeashRadius + 1.f;
	TestEqual(TEXT("줄 밖에서 맞아도 계속 돌아감"), GrimHunterMath::Decide(Def, Back, AlertSeconds, HomeArrive).State, EGrimHunterState::Return);

	// 줄 끝 오감 막기(12-06 플레이테스트): 줄 밖 → 돌아감 → 한 걸음 안쪽에서 맞아도, 여유만큼 들어오기 전에는 다시 싸우지 않는다
	{
		constexpr float Margin = 800.f;
		FGrimHunterSenses Edge = Fighting(1500.f);
		Edge.bProvoked = true;
		Edge.HomeDistance = Def.LeashRadius + 10.f;
		FGrimHunterDecision Step = GrimHunterMath::Decide(Def, Edge, AlertSeconds, HomeArrive, Margin);
		TestEqual(TEXT("줄 밖 싸움 → 돌아감"), Step.State, EGrimHunterState::Return);
		Edge.State = Step.State;
		Edge.HomeDistance = Def.LeashRadius - 10.f;
		Step = GrimHunterMath::Decide(Def, Edge, AlertSeconds, HomeArrive, Margin);
		TestEqual(TEXT("줄 바로 안쪽에서 맞아도 계속 돌아감(여유 800)"), Step.State, EGrimHunterState::Return);
		TestEqual(TEXT("돌아감은 집으로"), Step.Move, EGrimHunterMove::GoHome);
		Edge.HomeDistance = Def.LeashRadius - Margin - 10.f;
		TestEqual(TEXT("여유만큼 들어오면 맞으면 다시 싸움"), GrimHunterMath::Decide(Def, Edge, AlertSeconds, HomeArrive, Margin).State, EGrimHunterState::Fight);

		// 오감 세기: 줄 끝을 0.25초마다 한 걸음(1 m)씩 들락이며 맞는 동안, 상태가 바뀐 횟수
		int32 Flips = 0;
		FGrimHunterSenses Walk = Fighting(1500.f);
		Walk.bProvoked = true;
		for (int32 Tick = 0; Tick < 40; ++Tick)
		{
			Walk.HomeDistance = Def.LeashRadius + ((Tick % 2 == 0) ? 50.f : -50.f);
			const EGrimHunterState Next = GrimHunterMath::Decide(Def, Walk, AlertSeconds, HomeArrive, Margin).State;
			Flips += Next != Walk.State ? 1 : 0;
			Walk.State = Next;
		}
		TestEqual(TEXT("줄 끝을 들락여도 돌아감 한 번뿐"), Flips, 1);
		int32 OldFlips = 0;
		Walk = Fighting(1500.f);
		Walk.bProvoked = true;
		for (int32 Tick = 0; Tick < 40; ++Tick)
		{
			Walk.HomeDistance = Def.LeashRadius + ((Tick % 2 == 0) ? 50.f : -50.f);
			const EGrimHunterState Next = GrimHunterMath::Decide(Def, Walk, AlertSeconds, HomeArrive, 0.f).State;
			OldFlips += Next != Walk.State ? 1 : 0;
			Walk.State = Next;
		}
		TestTrue(TEXT("여유 0(옛 거동)은 오감 — 시험이 버그를 잡는지"), OldFlips > 10);
	}

	// 쓰러짐
	S = Fighting(1500.f);
	S.HealthRatio = 0.f;
	TestEqual(TEXT("체력 0 이면 쓰러짐"), GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive).State, EGrimHunterState::Down);
	return true;
}

// 순수: 싸움 안의 움직임 · 시전 · 전투 금지 · 폭주(체력 반) · 부하 부르기
// 순수: 잠긴 싸움 방 안 — 오래 못 봐도 · 줄을 넘어도 돌아가지 않고 다가감, 대상이 없으면 돌아감, 돌아가던 중 잠기면 다시 싸움, 안 잠기면 예전대로(QA-DGN-063)
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimHunterDecideArenaTest, "Grimoire.Hunters.Decide.Arena", GrimHunterTestsLocal::PureFlags)
bool FGrimHunterDecideArenaTest::RunTest(const FString& Parameters)
{
	using namespace GrimHunterTestsLocal;
	const FGrimHunterDef Def = MakeTracker();

	FGrimHunterSenses S = Fighting(1500.f);
	S.bTargetVisible = false;
	S.SecondsSinceSeen = Def.LoseSightSeconds + 1.f;
	S.bArenaLocked = true;
	FGrimHunterDecision D = GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive);
	TestEqual(TEXT("잠김: 오래 못 봐도 싸움"), D.State, EGrimHunterState::Fight);
	TestEqual(TEXT("잠김: 안 보이면 다가감"), D.Move, EGrimHunterMove::Approach);

	S.bArenaLocked = false;
	D = GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive);
	TestEqual(TEXT("풀림: 오래 못 보면 돌아감(예전대로)"), D.State, EGrimHunterState::Return);

	FGrimHunterSenses Far = Fighting(1500.f);
	Far.HomeDistance = Def.LeashRadius + 500.f;
	Far.bArenaLocked = true;
	D = GrimHunterMath::Decide(Def, Far, AlertSeconds, HomeArrive);
	TestEqual(TEXT("잠김: 줄을 넘어도 싸움"), D.State, EGrimHunterState::Fight);
	Far.bArenaLocked = false;
	D = GrimHunterMath::Decide(Def, Far, AlertSeconds, HomeArrive);
	TestEqual(TEXT("풀림: 줄을 넘으면 돌아감(예전대로)"), D.State, EGrimHunterState::Return);

	FGrimHunterSenses None = Fighting(1500.f);
	None.bHasTarget = false;
	None.bArenaLocked = true;
	D = GrimHunterMath::Decide(Def, None, AlertSeconds, HomeArrive);
	TestEqual(TEXT("잠김이어도 대상이 없으면 돌아감"), D.State, EGrimHunterState::Return);

	FGrimHunterSenses Back;
	Back.State = EGrimHunterState::Return;
	Back.bHasTarget = true;
	Back.HomeDistance = 3000.f;
	Back.bArenaLocked = true;
	D = GrimHunterMath::Decide(Def, Back, AlertSeconds, HomeArrive);
	TestEqual(TEXT("돌아가던 중 잠기면 다시 싸움"), D.State, EGrimHunterState::Fight);
	TestEqual(TEXT("다시 싸우면 다가감"), D.Move, EGrimHunterMove::Approach);
	Back.bArenaLocked = false;
	D = GrimHunterMath::Decide(Def, Back, AlertSeconds, HomeArrive);
	TestEqual(TEXT("풀림: 안 맞으면 계속 돌아감(예전대로)"), D.State, EGrimHunterState::Return);
	return true;
}

// 돌아가다 갇힘(12-12 갈래 Q C3 일곱째 판): 유적 입구 마루에서 미끄럼 비탈로 쫓아 내려간 셋이 줄(40 m) 밖 비탈 밑에서
// 250 초 동안 돌아감인 채 — 집 쪽으로는 못 오르고, 곁의 플레이어에게 맞아도 줄 밖이라 다시 싸우지 않았다.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimHunterDecideStrandedTest, "Grimoire.Hunters.Decide.Stranded", GrimHunterTestsLocal::PureFlags)
bool FGrimHunterDecideStrandedTest::RunTest(const FString& Parameters)
{
	using namespace GrimHunterTestsLocal;
	const FGrimHunterDef Def = MakeTracker();
	constexpr float Margin = 800.f;
	constexpr float Clear = 3000.f;

	// 살핌: 집에 가까워지면 다시 세고, 못 가까워진 채 정한 시간이면 갇힘
	{
		FGrimHunterReturnWatch Watch;
		TestFalse(TEXT("처음 본 때는 갇힘 아님"), GrimHunterMath::UpdateReturnWatch(Watch, 4900.f, 0.0, 15.f, 300.f));
		TestFalse(TEXT("14 초 — 아직"), GrimHunterMath::UpdateReturnWatch(Watch, 4950.f, 14.0, 15.f, 300.f));
		TestTrue(TEXT("15 초 동안 3 m 도 못 가까워지면 갇힘"), GrimHunterMath::UpdateReturnWatch(Watch, 4800.f, 15.0, 15.f, 300.f));
		Watch.Reset();
		GrimHunterMath::UpdateReturnWatch(Watch, 4900.f, 0.0, 15.f, 300.f);
		TestFalse(TEXT("10 초에 4 m 가까워짐 — 다시 셈"), GrimHunterMath::UpdateReturnWatch(Watch, 4500.f, 10.0, 15.f, 300.f));
		TestFalse(TEXT("다시 센 뒤 14 초 — 아직"), GrimHunterMath::UpdateReturnWatch(Watch, 4500.f, 24.0, 15.f, 300.f));
		TestTrue(TEXT("다시 센 뒤 15 초 — 갇힘"), GrimHunterMath::UpdateReturnWatch(Watch, 4500.f, 25.0, 15.f, 300.f));
		FGrimHunterReturnWatch Off;
		GrimHunterMath::UpdateReturnWatch(Off, 4900.f, 0.0, 0.f, 300.f);
		TestFalse(TEXT("시간 0 이면 안 봄"), GrimHunterMath::UpdateReturnWatch(Off, 4900.f, 999.0, 0.f, 300.f));
	}

	// 줄 밖 비탈 밑, 돌아감
	FGrimHunterSenses Back;
	Back.State = EGrimHunterState::Return;
	Back.HomeDistance = Def.LeashRadius + 900.f;
	Back.bHasTarget = true;
	Back.bProvoked = true;
	Back.NearestPlayerDistance = 300.f;
	FGrimHunterDecision D = GrimHunterMath::Decide(Def, Back, AlertSeconds, HomeArrive, Margin, Clear);
	TestEqual(TEXT("안 갇힘: 줄 밖에서 맞아도 계속 돌아감(예전대로)"), D.State, EGrimHunterState::Return);
	TestFalse(TEXT("안 갇힘: 옮기지 않음"), D.bWarpHome);

	Back.bStranded = true;
	D = GrimHunterMath::Decide(Def, Back, AlertSeconds, HomeArrive, Margin, Clear);
	TestEqual(TEXT("갇힘: 줄 밖이어도 맞으면 다시 싸움"), D.State, EGrimHunterState::Fight);
	TestFalse(TEXT("갇힘 + 싸움: 옮기지 않음"), D.bWarpHome);

	Back.bProvoked = false;
	D = GrimHunterMath::Decide(Def, Back, AlertSeconds, HomeArrive, Margin, Clear);
	TestEqual(TEXT("갇힘 · 플레이어 3 m: 안 맞으면 돌아감 그대로(눈앞에서 사라지지 않음)"), D.State, EGrimHunterState::Return);
	TestFalse(TEXT("갇힘 · 플레이어 3 m: 옮기지 않음"), D.bWarpHome);

	Back.NearestPlayerDistance = Clear + 100.f;
	D = GrimHunterMath::Decide(Def, Back, AlertSeconds, HomeArrive, Margin, Clear);
	TestTrue(TEXT("갇힘 · 플레이어 31 m: 집으로 옮김"), D.bWarpHome);
	TestEqual(TEXT("옮기면 순찰"), D.State, EGrimHunterState::Patrol);
	TestEqual(TEXT("옮기면 거닒"), D.Move, EGrimHunterMove::Wander);

	Back.NearestPlayerDistance = -1.f;
	Back.bHasTarget = false;
	TestTrue(TEXT("갇힘 · 플레이어 없음: 집으로 옮김"), GrimHunterMath::Decide(Def, Back, AlertSeconds, HomeArrive, Margin, Clear).bWarpHome);

	// 싸움: 갇힌 사냥꾼은 줄 밖이라고 돌아가지 않는다(싸움 ↔ 돌아감 오감 막기), 놓치면 돌아간다
	FGrimHunterSenses Fight = Fighting(800.f);
	Fight.HomeDistance = Def.LeashRadius + 900.f;
	TestEqual(TEXT("안 갇힘: 줄 밖이면 돌아감(예전대로)"), GrimHunterMath::Decide(Def, Fight, AlertSeconds, HomeArrive, Margin, Clear).State, EGrimHunterState::Return);
	Fight.bStranded = true;
	TestEqual(TEXT("갇힘: 줄 밖이어도 계속 싸움"), GrimHunterMath::Decide(Def, Fight, AlertSeconds, HomeArrive, Margin, Clear).State, EGrimHunterState::Fight);
	Fight.bHasTarget = false;
	TestEqual(TEXT("갇힘: 대상이 없어지면 돌아감"), GrimHunterMath::Decide(Def, Fight, AlertSeconds, HomeArrive, Margin, Clear).State, EGrimHunterState::Return);

	// 집에 닿으면 갇힘과 상관없이 순찰(옮기지 않음)
	Back.HomeDistance = HomeArrive * 0.5f;
	D = GrimHunterMath::Decide(Def, Back, AlertSeconds, HomeArrive, Margin, Clear);
	TestEqual(TEXT("집에 닿으면 순찰"), D.State, EGrimHunterState::Patrol);
	TestFalse(TEXT("집에 닿으면 옮기지 않음"), D.bWarpHome);

	// 값은 ini(DefaultGame.ini) — 코드에 숫자를 적지 않는다
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	TestTrue(TEXT("ReturnStuckSeconds > 0"), Settings->ReturnStuckSeconds > 0.f);
	TestTrue(TEXT("ReturnProgressDistance > 0"), Settings->ReturnProgressDistance > 0.f);
	TestTrue(TEXT("StrandedWarpClearRadius ≥ 사냥꾼 가장 큰 시야(Tracker 25 m)보다 큼"), Settings->StrandedWarpClearRadius > Def.SightRadius);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimHunterDecideFightTest, "Grimoire.Hunters.Decide.Fight", GrimHunterTestsLocal::PureFlags)
bool FGrimHunterDecideFightTest::RunTest(const FString& Parameters)
{
	using namespace GrimHunterTestsLocal;
	const FGrimHunterDef Def = MakeTracker();

	FGrimHunterSenses S = Fighting(1500.f);
	S.bCastReady = true;
	FGrimHunterDecision D = GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive);
	TestTrue(TEXT("사거리 안 · 보임 · 준비 → 쏜다"), D.bCast);
	TestEqual(TEXT("쏠 때는 선다"), D.Move, EGrimHunterMove::Hold);

	S.bCombatBlocked = true;
	D = GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive);
	TestFalse(TEXT("전투 금지 구역이면 안 쏨"), D.bCast);
	TestEqual(TEXT("전투 금지 구역이면 기다림"), D.State, EGrimHunterState::Fight);

	S = Fighting(Def.AttackRange + 100.f);
	S.bCastReady = true;
	D = GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive);
	TestFalse(TEXT("사거리 밖이면 안 쏨"), D.bCast);
	TestEqual(TEXT("멀면 다가감"), D.Move, EGrimHunterMove::Approach);

	S = Fighting(1500.f);
	S.bCastReady = true;
	S.bTargetVisible = false;
	S.SecondsSinceSeen = 1.f;
	TestFalse(TEXT("안 보이면 안 쏨"), GrimHunterMath::Decide(Def, S, AlertSeconds, HomeArrive).bCast);

	TestEqual(TEXT("너무 가까우면 거리 벌림"), GrimHunterMath::Decide(Def, Fighting(600.f), AlertSeconds, HomeArrive).Move, EGrimHunterMove::Retreat);
	TestEqual(TEXT("알맞은 거리면 옆걸음"), GrimHunterMath::Decide(Def, Fighting(1500.f), AlertSeconds, HomeArrive).Move, EGrimHunterMove::Strafe);
	TestEqual(TEXT("멀면 다가감(쉬는 중)"), GrimHunterMath::Decide(Def, Fighting(2300.f), AlertSeconds, HomeArrive).Move, EGrimHunterMove::Approach);
	FGrimHunterSenses Casting = Fighting(600.f);
	Casting.bCasting = true;
	TestEqual(TEXT("시전 중엔 선다"), GrimHunterMath::Decide(Def, Casting, AlertSeconds, HomeArrive).Move, EGrimHunterMove::Hold);

	// 대장: 체력 반에서 폭주 한 번, 싸움에 들어가면 부하를 한 번 부른다
	const FGrimHunterDef Officer = MakeOfficer();
	S = Fighting(1000.f);
	S.HealthRatio = 0.6f;
	TestFalse(TEXT("반 위면 폭주 안 함"), GrimHunterMath::Decide(Officer, S, AlertSeconds, HomeArrive).bEnrage);
	S.HealthRatio = 0.5f;
	D = GrimHunterMath::Decide(Officer, S, AlertSeconds, HomeArrive);
	TestTrue(TEXT("반이면 폭주"), D.bEnrage);
	TestEqual(TEXT("폭주 말풍선"), D.Line, EGrimHunterLine::Enrage);
	S.bEnraged = true;
	TestFalse(TEXT("폭주는 한 번"), GrimHunterMath::Decide(Officer, S, AlertSeconds, HomeArrive).bEnrage);
	TestFalse(TEXT("추적자는 폭주 없음"), GrimHunterMath::Decide(Def, Fighting(1000.f), AlertSeconds, HomeArrive).bEnrage);

	// 혼자면 부하를 줄인다(Q456, QA-DGN-060) — 사람 수 < PartyPlayers 면 MinionCountSolo, -1 이면 그대로
	FGrimHunterDef Solo = MakeOfficer();
	TestEqual(TEXT("혼자 칸이 없으면(-1) 혼자도 그대로"), Solo.MinionCountFor(1, 2), 2);
	Solo.MinionCountSolo = 1;
	TestEqual(TEXT("혼자면 부하 하나"), Solo.MinionCountFor(1, 2), 1);
	TestEqual(TEXT("둘이면 부하 둘"), Solo.MinionCountFor(2, 2), 2);
	TestEqual(TEXT("셋이어도 둘"), Solo.MinionCountFor(3, 2), 2);
	Solo.MinionCountSolo = 0;
	TestEqual(TEXT("혼자 0 이면 안 부름"), Solo.MinionCountFor(1, 2), 0);
	// 혼자만 부르는 줄(DgnOfficer 꼴 — 여럿 0 · 혼자 1)도 부를 때가 된다(12-12 사슬 69: 예전엔 MinionCount > 0 만 봐 안 불렀다)
	FGrimHunterDef SoloOnly = MakeOfficer();
	SoloOnly.MinionCount = 0;
	SoloOnly.MinionCountSolo = 1;
	SoloOnly.MinionHealthRatio = 0.5f;
	TestTrue(TEXT("여럿 0 · 혼자 1 도 체력 문턱 아래면 부른다"), SoloOnly.WantsMinions(false, 0.4f));
	TestFalse(TEXT("문턱 위면 아직"), SoloOnly.WantsMinions(false, 0.6f));
	TestEqual(TEXT("여럿 0 · 혼자 1 — 혼자면 하나 · 둘이면 0"), FIntPoint(SoloOnly.MinionCountFor(1, 2), SoloOnly.MinionCountFor(2, 2)), FIntPoint(1, 0));
	SoloOnly.MinionCountSolo = 0;
	TestFalse(TEXT("둘 다 0 이면 안 부른다"), SoloOnly.WantsMinions(false, 0.1f));

	FGrimHunterSenses Patrol;
	Patrol.bHasTarget = true;
	Patrol.bProvoked = true;
	Patrol.HealthRatio = 0.4f;
	D = GrimHunterMath::Decide(Officer, Patrol, AlertSeconds, HomeArrive);
	TestEqual(TEXT("순찰 중 맞아 반 아래 → 싸움"), D.State, EGrimHunterState::Fight);
	TestTrue(TEXT("싸움 시작에 부하 부름"), D.bCallMinions);
	Patrol.bMinionsCalled = true;
	TestFalse(TEXT("부하는 한 번만"), GrimHunterMath::Decide(Officer, Patrol, AlertSeconds, HomeArrive).bCallMinions);
	TestFalse(TEXT("추적자는 부하 없음"), GrimHunterMath::Decide(Def, Patrol, AlertSeconds, HomeArrive).bCallMinions);

	// 반 체력에 부하(12-11, MinionHealthRatio 0.5) — 가득 찬 채 싸움에 들어가면 안 부르고, 싸우다 반 아래로 내려가면 부른다
	FGrimHunterDef Half = MakeOfficer();
	Half.MinionHealthRatio = 0.5f;
	FGrimHunterSenses Enter;
	Enter.bHasTarget = true;
	Enter.bProvoked = true;
	Enter.HealthRatio = 1.f;
	D = GrimHunterMath::Decide(Half, Enter, AlertSeconds, HomeArrive);
	TestEqual(TEXT("반 체력 대장: 맞으면 싸움"), D.State, EGrimHunterState::Fight);
	TestFalse(TEXT("반 체력 대장: 가득 차면 아직 안 부름"), D.bCallMinions);
	FGrimHunterSenses F = Fighting(1000.f);
	F.HealthRatio = 0.6f;
	TestFalse(TEXT("싸우는 중 0.6 — 안 부름"), GrimHunterMath::Decide(Half, F, AlertSeconds, HomeArrive).bCallMinions);
	F.HealthRatio = 0.5f;
	TestTrue(TEXT("싸우는 중 0.5 — 부름"), GrimHunterMath::Decide(Half, F, AlertSeconds, HomeArrive).bCallMinions);
	F.bMinionsCalled = true;
	TestFalse(TEXT("싸우는 중에도 한 번만"), GrimHunterMath::Decide(Half, F, AlertSeconds, HomeArrive).bCallMinions);

	TestEqual(TEXT("폭주 완드 빛 ×0.75"), GrimHunterMath::GetWindup(Officer, true), 0.6f);
	TestEqual(TEXT("폭주 쉬는 시간 ×0.5"), GrimHunterMath::GetCooldown(Officer, true), 1.1f);
	TestEqual(TEXT("폭주 피해 ×1.3"), GrimHunterMath::GetDamage(Officer, true), 14.f * 1.3f);
	TestEqual(TEXT("평소 피해"), GrimHunterMath::GetDamage(Officer, false), 14.f);
	return true;
}

// 순수: 대상 고르기 · 보기 · 맞음 가르기(사냥꾼끼리 지나감, 방어막은 막음)
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimHunterSensesTest, "Grimoire.Hunters.Senses", GrimHunterTestsLocal::PureFlags)
bool FGrimHunterSensesTest::RunTest(const FString& Parameters)
{
	using namespace GrimHunterTestsLocal;
	const FGrimHunterDef Def = MakeTracker();

	TestTrue(TEXT("앞 · 시야 안 · 가림 없음"), GrimHunterMath::CanSee(Def, 2000.f, 30.f, true, false));
	TestFalse(TEXT("시야 밖 거리"), GrimHunterMath::CanSee(Def, 2600.f, 0.f, true, false));
	TestFalse(TEXT("벽 너머"), GrimHunterMath::CanSee(Def, 500.f, 0.f, false, false));
	TestFalse(TEXT("등 뒤(멀리)"), GrimHunterMath::CanSee(Def, 2000.f, 150.f, true, false));
	TestTrue(TEXT("등 뒤라도 가까우면 듣는다"), GrimHunterMath::CanSee(Def, 500.f, 150.f, true, false));
	TestTrue(TEXT("싸우는 중엔 각도 무시"), GrimHunterMath::CanSee(Def, 2000.f, 150.f, true, true));

	// 0 플레이어(멀리) · 1 생물(가까이) · 2 플레이어(가까이, 안 보임)
	TArray<FGrimHunterCandidate> C;
	C.Add({ false, 1800.f, true, false, false });
	C.Add({ true, 400.f, true, false, false });
	C.Add({ false, 300.f, false, false, false });
	TestEqual(TEXT("추적자: 생물 안 노림 → 보이는 플레이어"), GrimHunterMath::ChooseTarget(EGrimHunterCreaturePolicy::Ignore, C), 0);
	TestEqual(TEXT("도살자: 보이는 가장 가까운 생물"), GrimHunterMath::ChooseTarget(EGrimHunterCreaturePolicy::NearestFirst, C), 1);
	C[1].bProvoker = false;
	C[2].bCurrent = true;
	TestEqual(TEXT("지금 대상은 가려져도 놓지 않음"), GrimHunterMath::ChooseTarget(EGrimHunterCreaturePolicy::NearestFirst, C), 2);
	C[1].bProvoker = true;
	TestEqual(TEXT("나를 친 이가 먼저"), GrimHunterMath::ChooseTarget(EGrimHunterCreaturePolicy::Ignore, C), 1);
	TArray<FGrimHunterCandidate> Hidden;
	Hidden.Add({ false, 300.f, false, false, false });
	TestEqual(TEXT("아무도 안 보이면 없음"), GrimHunterMath::ChooseTarget(EGrimHunterCreaturePolicy::Ignore, Hidden), static_cast<int32>(INDEX_NONE));

	TestEqual(TEXT("사냥꾼끼리는 지나감"), GrimHunterMath::ClassifyHit(true, false), EGrimHunterHit::PassThrough);
	TestEqual(TEXT("방어막 편 사냥꾼도 지나감"), GrimHunterMath::ClassifyHit(true, true), EGrimHunterHit::PassThrough);
	TestEqual(TEXT("방어막은 막음"), GrimHunterMath::ClassifyHit(false, true), EGrimHunterHit::Blocked);
	TestEqual(TEXT("그 밖엔 맞음"), GrimHunterMath::ClassifyHit(false, false), EGrimHunterHit::Normal);
	return true;
}

// 순수: 소지품 칸 읽기 · 전리품 굴림(같은 씨앗 같은 결과, 없는 아이템은 빼고 굴림 차례는 같게)
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimHunterLootMathTest, "Grimoire.Hunters.LootMath", GrimHunterTestsLocal::PureFlags)
bool FGrimHunterLootMathTest::RunTest(const FString& Parameters)
{
	TArray<FString> Problems;
	const TArray<FGrimHunterLootEntry> Belongings = GrimHunterMath::ParseBelongings(TEXT("Grain:1-2:0.5|Salt:1:0.4|Wood"), &Problems);
	TestEqual(TEXT("셋 읽힘"), Belongings.Num(), 3);
	TestTrue(TEXT("범위"), Belongings.Num() == 3 && Belongings[0].Min == 1 && Belongings[0].Max == 2 && FMath::IsNearlyEqual(Belongings[0].Chance, 0.5f));
	TestTrue(TEXT("수 없으면 1개 · 100 %"), Belongings.Num() == 3 && Belongings[2].Min == 1 && Belongings[2].Max == 1 && FMath::IsNearlyEqual(Belongings[2].Chance, 1.f));
	TestEqual(TEXT("문제 없음"), Problems.Num(), 0);
	GrimHunterMath::ParseBelongings(TEXT("Grain:3-1:2"), &Problems);
	TestTrue(TEXT("이상한 수는 문제로"), Problems.Num() > 0);

	FGrimHunterLootRow Row;
	Row.SolMin = 4;
	Row.SolMax = 10;
	Row.SolChance = 1.f;
	Row.Belongings = { { TEXT("Grain"), 1, 2, 1.f } };
	Row.Skillbooks = { TEXT("Missing_Book") };
	Row.SkillbookChance = 1.f;
	auto Known = [](FName Item) { return Item != FName(TEXT("Missing_Book")); };

	TArray<FName> Skipped;
	FRandomStream RngA(42);
	const TArray<FGrimHunterLootDrop> A = GrimHunterMath::RollLoot(Row, RngA, TEXT("Solidus"), Known, &Skipped);
	TestEqual(TEXT("솔 + 곡식(없는 책은 빠짐)"), A.Num(), 2);
	TestTrue(TEXT("솔 범위"), A.Num() >= 1 && A[0].Item == FName(TEXT("Solidus")) && A[0].Count >= 4 && A[0].Count <= 10);
	TestTrue(TEXT("빠진 이름을 알림"), Skipped.Contains(FName(TEXT("Missing_Book"))));

	FRandomStream RngB(42);
	const TArray<FGrimHunterLootDrop> B = GrimHunterMath::RollLoot(Row, RngB, TEXT("Solidus"), Known);
	TestTrue(TEXT("같은 씨앗 같은 결과"), A.Num() == B.Num() && A.Num() == 2 && A[0].Count == B[0].Count && A[1].Count == B[1].Count);

	// 책이 생기면 그 자리에서 나온다 — 굴림 차례가 같으니 다른 결과는 그대로
	FRandomStream RngC(42);
	const TArray<FGrimHunterLootDrop> C = GrimHunterMath::RollLoot(Row, RngC, TEXT("Solidus"), [](FName) { return true; });
	TestTrue(TEXT("책이 있으면 책도"), C.Num() == 3 && C[2].Item == FName(TEXT("Missing_Book")) && C[0].Count == A[0].Count);

	Row.SolChance = 0.f;
	Row.Belongings.Reset();
	Row.SkillbookChance = 0.f;
	FRandomStream RngD(7);
	TestEqual(TEXT("확률 0 이면 아무것도"), GrimHunterMath::RollLoot(Row, RngD, TEXT("Solidus"), Known).Num(), 0);
	return true;
}

// 데이터: Hunters.csv 세 줄 · HunterLoot.csv 세 줄, 전리품 이름이 아이템 표에 있다(책은 스킬북 목록에 있고 아이템이 아직 없으면 빠진다)
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimHunterDataTest, "Grimoire.Hunters.Data", GrimHunterTestsLocal::WorldFlags)
bool FGrimHunterDataTest::RunTest(const FString& Parameters)
{
	using namespace GrimHunterTestsLocal;
	UGrimHunterSettings::ReloadCatalog();
	const FGrimHunterCatalog& Catalog = UGrimHunterSettings::GetCatalog();
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();

	FString Text;
	TArray<FString> Problems;
	TMap<FName, FGrimHunterDef> Parsed;
	TestTrue(TEXT("Hunters.csv 읽힘"), UGrimItemSettings::LoadContentFile(Settings->HuntersCSV, Text) && GrimHunterMath::ParseHuntersCSV(Text, Parsed, Problems));
	TestEqual(TEXT("Hunters.csv 문제 없음"), Problems.Num(), 0);
	for (const FString& Problem : Problems)
	{
		AddError(Problem);
	}
	TMap<FName, FGrimHunterLootRow> ParsedLoot;
	Problems.Reset();
	TestTrue(TEXT("HunterLoot.csv 읽힘"), UGrimItemSettings::LoadContentFile(Settings->HunterLootCSV, Text) && GrimHunterMath::ParseLootCSV(Text, ParsedLoot, Problems));
	TestEqual(TEXT("HunterLoot.csv 문제 없음"), Problems.Num(), 0);

	TestEqual(TEXT("사냥꾼 다섯 줄(신전 대장 DgnOfficer · 신전 추적자 DgnTracker 포함)"), Catalog.Hunters.Num(), 5);
	// 신전 감실 C2 추적자(12-12) — Tracker 와 같고 순찰 반지름만 짧다(좁은 감실 벽 밖 점을 고르지 않게)
	const FGrimHunterDef* FieldTracker = Catalog.FindHunter(TEXT("Tracker"));
	const FGrimHunterDef* DgnTracker = Catalog.FindHunter(TEXT("DgnTracker"));
	if (TestNotNull(TEXT("DgnTracker 줄"), DgnTracker) && FieldTracker)
	{
		TestEqual(TEXT("DgnTracker 역할은 추적자"), DgnTracker->Role, EGrimHunterRole::Tracker);
		TestTrue(TEXT("DgnTracker 순찰 반지름 2 m 이하"), DgnTracker->PatrolRadius <= 200.f);
		TestEqual(TEXT("DgnTracker 시야는 들판과 같다"), DgnTracker->SightRadius, FieldTracker->SightRadius);
		TestEqual(TEXT("DgnTracker 피해는 들판과 같다"), DgnTracker->Damage, FieldTracker->Damage);
	}
	// 신전 E1 전용 대장(12-11) — Officer 와 같고 완드 빛 · 폭주 완드 빛 배율 · 부하 문턱만 다르다
	const FGrimHunterDef* FieldOfficer = Catalog.FindHunter(TEXT("Officer"));
	const FGrimHunterDef* DgnOfficer = Catalog.FindHunter(TEXT("DgnOfficer"));
	if (TestNotNull(TEXT("DgnOfficer 줄"), DgnOfficer) && FieldOfficer)
	{
		TestEqual(TEXT("DgnOfficer 역할은 대장"), DgnOfficer->Role, EGrimHunterRole::Officer);
		TestEqual(TEXT("DgnOfficer 완드 빛 1.0"), DgnOfficer->CastWindup, 1.f);
		TestEqual(TEXT("DgnOfficer 폭주해도 완드 빛 그대로"), DgnOfficer->EnrageWindupScale, 1.f);
		TestEqual(TEXT("DgnOfficer 폭주는 0.3 에(12-11 판 17)"), DgnOfficer->EnrageHealthRatio, 0.3f);
		TestEqual(TEXT("DgnOfficer 체력 260(12-12 메인 — 220 은 쉬움 · 300 은 부하 붙어 길고 빠듯함)"), DgnOfficer->MaxHealth, 260.f);
		TestEqual(TEXT("DgnOfficer 피해는 들판과 같다"), DgnOfficer->Damage, FieldOfficer->Damage);
		// 12-11 E1 표본 2(부하 0.5) Low 0/3 · Mid 0/3 → E1 은 대장 혼자. 2 인 이상은 방에 둔 추적자(HunterSpawn_3, party)만 더해진다
		// 12-12 메인: 사슬 66 E1 10/10 · 이긴 판 11 ~ 25 초(너무 쉬움) → 혼자면 부하 하나(반 체력)로 되돌림, 여럿은 그대로 안 부름
		TestEqual(TEXT("DgnOfficer 는 혼자 부하 하나 · 여럿은 안 부른다"), FIntPoint(DgnOfficer->MinionCountFor(1, 2), DgnOfficer->MinionCountFor(2, 2)), FIntPoint(1, 0));
		TestTrue(TEXT("들판 대장은 그대로 부하를 부른다"), FieldOfficer->MinionCountFor(1, 2) > 0 && FieldOfficer->MinionCountFor(2, 2) > 0);
	}
	if (const FGrimHunterDef* OfficerDef = Catalog.FindHunter(TEXT("Officer")))
	{
		TestEqual(TEXT("대장은 혼자면 부하 하나(MinionCountSolo)"), OfficerDef->MinionCountSolo, 1);
		TestEqual(TEXT("대장은 둘 이상이면 둘"), OfficerDef->MinionCount, 2);
		TestEqual(TEXT("대장은 반 체력에 부하(MinionHealthRatio)"), OfficerDef->MinionHealthRatio, 0.5f);
		TestEqual(TEXT("대장 어둠 피해 10(12-11)"), OfficerDef->Damage, 10.f);
	}
	if (const FGrimHunterDef* TrackerDef = Catalog.FindHunter(TEXT("Tracker")))
	{
		TestEqual(TEXT("빈 MinionCountSolo 는 -1"), TrackerDef->MinionCountSolo, -1);
	}
	const TCHAR* Kinds[] = { TEXT("Tracker"), TEXT("Butcher"), TEXT("Officer") };
	const EGrimHunterRole Roles[] = { EGrimHunterRole::Tracker, EGrimHunterRole::Butcher, EGrimHunterRole::Officer };

	FString SkillbooksText;
	TestTrue(TEXT("스킬북 목록 읽힘"), UGrimItemSettings::LoadContentFile(TEXT("Grimoire/Data/Skillbooks.csv"), SkillbooksText));
	const TSet<FName> Skillbooks = ReadFirstColumn(SkillbooksText);

	for (int32 Index = 0; Index < 3; ++Index)
	{
		const FGrimHunterDef* Def = Catalog.FindHunter(Kinds[Index]);
		if (!TestNotNull(FString::Printf(TEXT("%s 줄"), Kinds[Index]), Def))
		{
			continue;
		}
		TestEqual(FString::Printf(TEXT("%s 역할"), Kinds[Index]), Def->Role, Roles[Index]);
		TestTrue(FString::Printf(TEXT("%s 체력 · 사거리"), Kinds[Index]), Def->MaxHealth > 0.f && Def->AttackRange > 0.f && Def->AttackRange <= Def->SightRadius);
		TestTrue(FString::Printf(TEXT("%s 거리 칸 차례"), Kinds[Index]), Def->KeepMin <= Def->KeepMax && Def->KeepMax <= Def->AttackRange);
		TestFalse(FString::Printf(TEXT("%s 마법 있음"), Kinds[Index]), Def->Spells.IsEmpty());
		for (const FString& Spell : Def->Spells)
		{
			const UGrimSpellDefinition* Definition = Settings->ResolveSpell(Spell);
			if (TestNotNull(FString::Printf(TEXT("%s 마법 %s 정의"), Kinds[Index], *Spell), Definition))
			{
				TestEqual(FString::Printf(TEXT("%s 볼트"), *Spell), Definition->Delivery, EGrimSpellDelivery::Bolt);
				TestEqual(FString::Printf(TEXT("%s 정의 완드 빛 0(표가 기다림)"), *Spell), Definition->CastWindup, 0.f);
				TestEqual(FString::Printf(TEXT("%s 따라가지 않음"), *Spell), Definition->HomingStrength, 0.f);
			}
		}
		TestFalse(FString::Printf(TEXT("%s 쓰러짐 말"), Kinds[Index]), Def->LineDown.IsEmpty());
		if (!Def->MinionKind.IsNone())
		{
			TestNotNull(FString::Printf(TEXT("%s 부하 종류"), Kinds[Index]), Catalog.FindHunter(Def->MinionKind));
		}

		const FGrimHunterLootRow* Loot = Catalog.FindLoot(Def->Loot);
		if (!TestNotNull(FString::Printf(TEXT("%s 전리품 줄 %s"), Kinds[Index], *Def->Loot.ToString()), Loot))
		{
			continue;
		}
		TestTrue(FString::Printf(TEXT("%s 솔 아이템"), Kinds[Index]), UGrimItemStatics::IsKnownItem(Settings->SolItem));
		TestTrue(FString::Printf(TEXT("%s 솔 범위"), Kinds[Index]), Loot->SolMin >= 0 && Loot->SolMin <= Loot->SolMax);
		for (const FGrimHunterLootEntry& Entry : Loot->Belongings)
		{
			TestTrue(FString::Printf(TEXT("%s 소지품 %s 가 아이템 표에"), Kinds[Index], *Entry.Item.ToString()), UGrimItemStatics::IsKnownItem(Entry.Item));
		}
		TestFalse(FString::Printf(TEXT("%s 책 칸"), Kinds[Index]), Loot->Skillbooks.IsEmpty());
		for (const FName Book : Loot->Skillbooks)
		{
			// 책 아이템은 스킬북 갈래(C)가 만든다 — 목록에 있으면 되고, 아이템이 아직 없으면 떨어뜨리지 않는다(오류 아님)
			TestTrue(FString::Printf(TEXT("%s 책 %s 가 스킬북 목록에"), Kinds[Index], *Book.ToString()), Skillbooks.Contains(Book));
			if (!UGrimItemStatics::IsKnownItem(Book))
			{
				AddInfo(FString::Printf(TEXT("%s 책 %s — 아이템 표에 아직 없음, 떨어뜨리지 않음"), Kinds[Index], *Book.ToString()));
			}
		}
	}
	return true;
}

// 세계: 사냥꾼이 서고, 표대로 체력, 시전은 투사체를 낳고, 전투 금지 구역이면 거두고, 사냥꾼끼리는 지나가며, 방어막 태그를 알아본다
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimHunterWorldTest, "Grimoire.Hunters.World", GrimHunterTestsLocal::WorldFlags)
bool FGrimHunterWorldTest::RunTest(const FString& Parameters)
{
	using namespace GrimHunterTestsLocal;
	UGrimHunterSettings::ReloadCatalog();
	FHunterTestWorld Test;

	AGrimHunter* Shooter = AGrimHunter::SpawnHunter(Test.World, TEXT("Tracker"), FVector(0.f, 0.f, 0.f), 0.f);
	AGrimHunter* Other = AGrimHunter::SpawnHunter(Test.World, TEXT("Butcher"), FVector(800.f, 0.f, 0.f), 180.f);
	if (!TestNotNull(TEXT("추적자 섬"), Shooter) || !TestNotNull(TEXT("도살자 섬"), Other))
	{
		return false;
	}
	TestEqual(TEXT("추적자 체력 = 표"), Shooter->GetHealth(), Shooter->GetDef() ? Shooter->GetDef()->MaxHealth : -1.f);
	TestEqual(TEXT("도살자 체력 = 표"), Other->GetHealth(), Other->GetDef() ? Other->GetDef()->MaxHealth : -1.f);
	TestFalse(TEXT("사냥꾼은 사냥꾼을 겨누지 않음"), Other->CanBeTargetedBy(Shooter));

	// 맞음 가르기: 사냥꾼은 지나감, 방어막 태그는 ASC 에서 알아봄, 빈 액터는 그냥 맞음
	TestEqual(TEXT("사냥꾼은 지나감"), AGrimHunterProjectile::ClassifyHitActor(Other), EGrimHunterHit::PassThrough);
	AActor* Plain = Test.World->SpawnActor<AActor>();
	TestEqual(TEXT("ASC 없는 것은 맞음"), AGrimHunterProjectile::ClassifyHitActor(Plain), EGrimHunterHit::Normal);
	UAbilitySystemComponent* OtherASC = Other->GetAbilitySystemComponent();
	TestFalse(TEXT("방어막 없음"), AGrimHunterProjectile::IsShielded(Other));
	OtherASC->AddLooseGameplayTag(GrimHunterTags::State_Shielded);
	TestTrue(TEXT("방어막 태그를 알아봄"), AGrimHunterProjectile::IsShielded(Other));
	OtherASC->RemoveLooseGameplayTag(GrimHunterTags::State_Shielded);

	// 시전: 대상이 있으면 투사체 하나. 사냥꾼끼리라 도살자는 안 다친다.
	Shooter->EngageServer(Other);
	const float OtherHealth = Other->GetHealth();
	Shooter->BeginCastServer();
	TestTrue(TEXT("발사"), Shooter->ReleaseCastServer());
	Shooter->EndCastServer();
	TestEqual(TEXT("투사체 하나"), Test.CountProjectiles(), 1);
	TestEqual(TEXT("시전 수"), Shooter->GetCastCount(), 1);
	for (TActorIterator<AGrimHunterProjectile> It(Test.World); It; ++It)
	{
		TestEqual(TEXT("사냥꾼 볼트끼리 지나감"), AGrimHunterProjectile::ClassifyHitActor(*It), EGrimHunterHit::PassThrough);
	}
	Test.Tick(1.0f);
	TestEqual(TEXT("사냥꾼끼리 안 맞음(체력 그대로)"), Other->GetHealth(), OtherHealth);

	// 전투 금지 구역(Zone.NoCombat 태그 — AGrimNoCombatVolume 이 붙이는 것): 거둔다
	const FGameplayTag NoCombat = FGameplayTag::RequestGameplayTag(TEXT("Zone.NoCombat"), false);
	if (TestTrue(TEXT("Zone.NoCombat 태그 있음"), NoCombat.IsValid()))
	{
		const int32 Before = Shooter->GetCastCount();
		Shooter->GetAbilitySystemComponent()->AddLooseGameplayTag(NoCombat);
		Shooter->BeginCastServer();
		TestFalse(TEXT("전투 금지 구역이면 안 쏨"), Shooter->ReleaseCastServer());
		Shooter->EndCastServer();
		TestEqual(TEXT("시전 수 그대로"), Shooter->GetCastCount(), Before);
		Shooter->GetAbilitySystemComponent()->RemoveLooseGameplayTag(NoCombat);
	}

	// 쓰러짐: 체력 0 → 쓰러짐, 전리품을 굴리고 사라진다
	Shooter->ApplyDebugDamage(1000.f);
	TestTrue(TEXT("쓰러짐"), Shooter->IsDown());
	TestFalse(TEXT("쓰러지면 겨눌 수 없음"), Shooter->CanBeTargetedBy(Plain));
	Test.Tick(UGrimHunterSettings::Get()->VanishSeconds + 0.2f);
	for (const FGrimHunterLootDrop& Drop : Shooter->GetLastLoot())
	{
		TestTrue(FString::Printf(TEXT("떨어뜨린 %s 는 아는 아이템"), *Drop.Item.ToString()), UGrimItemStatics::IsKnownItem(Drop.Item));
	}
	// 같은 씨앗이면 같은 전리품(서버가 굴리고 클라이언트는 줍는 물건만 본다)
	const TArray<FGrimHunterLootDrop> First = Other->RollLootServer(1234);
	const TArray<FGrimHunterLootDrop> Second = Other->RollLootServer(1234);
	TestEqual(TEXT("같은 씨앗 같은 수"), First.Num(), Second.Num());
	return true;
}

// 감전 · 기절(StunTags): 붙으면 예고를 끊고 새 시전을 안 한다. 풀린 뒤 ShockImmuneSeconds(대장 6 · 추적자 0) 동안 다시 걸리면 안 끊긴다(메인 12-11)
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimHunterStunTest, "Grimoire.Hunters.Stun", GrimHunterTestsLocal::WorldFlags)
bool FGrimHunterStunTest::RunTest(const FString& Parameters)
{
	using namespace GrimHunterTestsLocal;
	UGrimHunterSettings::ReloadCatalog();
	const FGameplayTag Stunned = FGameplayTag::RequestGameplayTag(TEXT("Status.Stunned"), false);
	const FGameplayTag Shocked = FGameplayTag::RequestGameplayTag(TEXT("Status.Shocked"), false);
	if (!TestTrue(TEXT("Status.Stunned · Status.Shocked 태그 있음"), Stunned.IsValid() && Shocked.IsValid()))
	{
		return false;
	}
	TestTrue(TEXT("ini StunTags 에 Status.Stunned"), UGrimHunterSettings::Get()->StunTags.Contains(FName(TEXT("Status.Stunned"))));
	TestTrue(TEXT("ini StunTags 에 Status.Shocked"), UGrimHunterSettings::Get()->StunTags.Contains(FName(TEXT("Status.Shocked"))));
	FHunterTestWorld Test;

	// 대장: 면역 6 초
	AGrimHunter* Officer = AGrimHunter::SpawnHunter(Test.World, TEXT("Officer"), FVector(0.f, 0.f, 0.f), 0.f);
	if (!TestNotNull(TEXT("대장 섬"), Officer) || !TestNotNull(TEXT("대장 표"), Officer->GetDef()))
	{
		return false;
	}
	const float Immune = Officer->GetDef()->ShockImmuneSeconds;
	TestEqual(TEXT("대장 면역 = 표(임시 6 초)"), Immune, 6.f);
	UAbilitySystemComponent* ASC = Officer->GetAbilitySystemComponent();
	TestTrue(TEXT("시전 시작"), Officer->TryCastForTest());
	TestTrue(TEXT("예고 중"), Officer->IsCastingServer());
	ASC->AddLooseGameplayTag(Stunned);
	TestTrue(TEXT("감전 따름"), Officer->IsStunnedServer());
	TestFalse(TEXT("예고 끊김"), Officer->IsCastingServer());
	TestEqual(TEXT("끊김 1"), Officer->GetStunInterruptCount(), 1);
	TestFalse(TEXT("감전 중 새 시전 없음"), Officer->TryCastForTest());
	ASC->RemoveLooseGameplayTag(Stunned);
	TestFalse(TEXT("풀림"), Officer->IsStunnedServer());

	// 면역 안(1 초 뒤): 다시 걸려도 안 끊김 — 따르지 않으니 시전도 그대로
	Test.Tick(1.f);
	TestTrue(TEXT("면역 안 — 다시 시전"), Officer->TryCastForTest());
	ASC->AddLooseGameplayTag(Shocked);
	TestFalse(TEXT("면역 안 — 감전 안 따름"), Officer->IsStunnedServer());
	TestTrue(TEXT("면역 안 — 예고 그대로"), Officer->IsCastingServer());
	TestEqual(TEXT("막힘 1"), Officer->GetStunIgnoredCount(), 1);
	TestEqual(TEXT("끊김 그대로 1"), Officer->GetStunInterruptCount(), 1);
	ASC->RemoveLooseGameplayTag(Shocked);

	// 면역이 지난 뒤: 면역 안에서 그대로 둔 예고가 다시 걸린 감전에 끊긴다.
	// (시험 세계는 GFrameCounter 가 늘지 않아 타이머가 한 번만 돈다 — 예고가 저절로 끝나지 않으므로 그 예고를 그대로 쓴다)
	Test.Tick(Immune + 0.1f);
	TestTrue(TEXT("면역 뒤 — 예고 아직"), Officer->IsCastingServer());
	ASC->AddLooseGameplayTag(Stunned);
	TestFalse(TEXT("면역 뒤 — 예고 끊김"), Officer->IsCastingServer());
	TestEqual(TEXT("끊김 2"), Officer->GetStunInterruptCount(), 2);
	ASC->RemoveLooseGameplayTag(Stunned);

	// 추적자: 면역 0 — 풀리자마자 다시 걸어도 끊김. 감전(GE)은 두 태그를 같이 붙인다
	AGrimHunter* Tracker = AGrimHunter::SpawnHunter(Test.World, TEXT("Tracker"), FVector(1500.f, 0.f, 0.f), 0.f);
	if (!TestNotNull(TEXT("추적자 섬"), Tracker))
	{
		return false;
	}
	TestEqual(TEXT("추적자 면역 0"), Tracker->GetDef() ? Tracker->GetDef()->ShockImmuneSeconds : -1.f, 0.f);
	UAbilitySystemComponent* TrackerASC = Tracker->GetAbilitySystemComponent();
	for (int32 Round = 1; Round <= 2; ++Round)
	{
		TestTrue(FString::Printf(TEXT("추적자 시전 %d"), Round), Tracker->TryCastForTest());
		TrackerASC->AddLooseGameplayTag(Shocked);
		TrackerASC->AddLooseGameplayTag(Stunned);
		TestFalse(FString::Printf(TEXT("추적자 예고 끊김 %d"), Round), Tracker->IsCastingServer());
		TrackerASC->RemoveLooseGameplayTag(Stunned);
		TestTrue(TEXT("한 태그가 남으면 아직 감전"), Tracker->IsStunnedServer());
		TrackerASC->RemoveLooseGameplayTag(Shocked);
		TestFalse(TEXT("둘 다 떨어지면 풀림"), Tracker->IsStunnedServer());
	}
	TestEqual(TEXT("추적자 끊김 2(면역 없음)"), Tracker->GetStunInterruptCount(), 2);
	return true;
}

#endif

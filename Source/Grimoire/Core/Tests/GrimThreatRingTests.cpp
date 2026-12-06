#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 예고 고리(Q444): 받는 법 두 가지의 겉모습 값 · 누가 어떤 받는 법인지 · 고리를 띄우고 거두는 차례. 설계 docs/systems/hunters 「예고」
#include "Core/GrimPlayerState.h"
#include "Core/GrimThreatRing.h"
#include "Creatures/Boss/GrimBossSettings.h"
#include "Creatures/Boss/GrimBossTypes.h"
#include "Factions/Hunters/GrimHunterSettings.h"
#include "EngineUtils.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"

namespace GrimThreatRingTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	int32 CountRings(UWorld* World)
	{
		int32 Count = 0;
		for (TActorIterator<AGrimThreatRing> It(World); It; ++It)
		{
			if (!It->IsActorBeingDestroyed())
			{
				++Count;
			}
		}
		return Count;
	}
}

// 값: 두 받는 법이 색과 겹 수 둘 다로 갈린다. 붉은색은 「피해야 함」에만. 사냥꾼 볼트 = 막을 수 있음, 수호자 공격 = 피해야 함
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimThreatStyleTest, "Grimoire.Threat.Style", GrimThreatRingTestsLocal::PureFlags)
bool FGrimThreatStyleTest::RunTest(const FString& Parameters)
{
	const UGrimThreatSettings* Settings = UGrimThreatSettings::Get();
	const FGrimThreatRingStyle& Block = Settings->GetStyle(EGrimAttackGuard::Blockable);
	const FGrimThreatRingStyle& Dodge = Settings->GetStyle(EGrimAttackGuard::Dodge);
	TestFalse(TEXT("막을 수 있음은 한 겹"), Block.bDoubleRing);
	TestTrue(TEXT("피해야 함은 두 겹"), Dodge.bDoubleRing);
	TestTrue(TEXT("피해야 함은 붉은색(Q437)"), Dodge.Color.R > 0.8f && Dodge.Color.G < 0.2f);
	// 12-07 색 견주기: G 0.22 는 밤에 붉은 고리와 가까워졌다 — 0.25 넘게, 붉은색의 G 보다 0.2 넘게(Q450)
	TestTrue(TEXT("막을 수 있음은 붉지 않다(초록이 섞인 호박색)"), Block.Color.G >= 0.25f && Block.Color.G - Dodge.Color.G > 0.2f);
	TestTrue(TEXT("좁혀 들어온다"), Block.StartRadius > Block.EndRadius && Dodge.StartRadius > Dodge.EndRadius);
	TestTrue(TEXT("끝으로 갈수록 가늘다"), Block.StartEdgeCm > Block.EndEdgeCm && Dodge.StartEdgeCm > Dodge.EndEdgeCm);
	TestFalse(TEXT("재질 경로"), Settings->Material.IsNull());
	TestEqual(TEXT("사냥꾼 볼트는 막을 수 있음"), UGrimHunterSettings::Get()->BoltGuard, EGrimAttackGuard::Blockable);
	if (const FGrimBossRow* Row = UGrimBossSettings::Get()->FindBoss(TEXT("RuinGuardian")))
	{
		TestTrue(TEXT("수호자 공격이 있다"), Row->Attacks.Num() > 0);
		for (const FGrimBossAttack& Attack : Row->Attacks)
		{
			TestEqual(*FString::Printf(TEXT("수호자 %s 는 피해야 함"), *Attack.Name.ToString()), Attack.Guard, EGrimAttackGuard::Dodge);
		}
	}
	else
	{
		AddError(TEXT("RuinGuardian 줄이 없다"));
	}
	return true;
}

// 월드: 플레이어 몸에만 띄운다 · 같은 공격자가 같은 대상에 다시 띄우면 바꿔 단다 · 다른 대상은 따로 · 거두기
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimThreatRingShowTest, "Grimoire.Threat.Show", GrimThreatRingTestsLocal::WorldFlags)
bool FGrimThreatRingShowTest::RunTest(const FString& Parameters)
{
	using namespace GrimThreatRingTestsLocal;
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimThreatRingTestWorld"));
	FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
	Context.SetCurrentWorld(World);
	World->InitializeActorsForPlay(FURL());
	World->BeginPlay();
	World->GetWorldSettings()->NotifyBeginPlay();

	auto MakePlayer = [World](const FVector& At)
	{
		AGrimPlayerState* State = World->SpawnActor<AGrimPlayerState>();
		APlayerController* Controller = World->SpawnActor<APlayerController>();
		APawn* Pawn = World->SpawnActor<APawn>(At, FRotator::ZeroRotator);
		Controller->PlayerState = State;
		Controller->Possess(Pawn);
		return Pawn;
	};
	APawn* First = MakePlayer(FVector::ZeroVector);
	APawn* Second = MakePlayer(FVector(500.f, 0.f, 0.f));
	APawn* Creature = World->SpawnActor<APawn>(FVector(1000.f, 0.f, 0.f), FRotator::ZeroRotator);
	AActor* Attacker = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform(FVector(0.f, 2000.f, 0.f)));
	AActor* OtherAttacker = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform(FVector(0.f, -2000.f, 0.f)));

	AGrimThreatRing* Ring = AGrimThreatRing::Show(World, First, 1.f, EGrimAttackGuard::Blockable, Attacker);
	if (TestNotNull(TEXT("플레이어 머리 위 고리"), Ring))
	{
		TestEqual(TEXT("받는 법"), Ring->GetGuard(), EGrimAttackGuard::Blockable);
		TestEqual(TEXT("대상"), Ring->GetTarget(), static_cast<AActor*>(First));
		TestTrue(TEXT("머리 곁(1 m 안)"), FVector::Dist(Ring->GetActorLocation(), First->GetActorLocation()) < 100.f);
	}
	TestNull(TEXT("플레이어가 아닌 몸에는 그리지 않는다"), AGrimThreatRing::Show(World, Creature, 1.f, EGrimAttackGuard::Dodge, Attacker));
	TestEqual(TEXT("고리 하나"), CountRings(World), 1);
	AGrimThreatRing::Show(World, First, 1.f, EGrimAttackGuard::Dodge, Attacker);
	TestEqual(TEXT("같은 공격자 · 같은 대상이면 바꿔 단다"), CountRings(World), 1);
	AGrimThreatRing::Show(World, Second, 1.f, EGrimAttackGuard::Dodge, Attacker);
	AGrimThreatRing::Show(World, First, 1.f, EGrimAttackGuard::Blockable, OtherAttacker);
	TestEqual(TEXT("다른 대상 · 다른 공격자는 따로"), CountRings(World), 3);

	// 같은 대상 · 같은 받는 법이 겹치면 먼저 맞는 하나만 보인다(호박색 둘이 「두 겹」처럼 읽히지 않게)
	AActor* LateAttacker = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform(FVector(2000.f, 0.f, 0.f)));
	AGrimThreatRing* Sooner = nullptr;
	for (TActorIterator<AGrimThreatRing> It(World); It; ++It)
	{
		if (It->GetTarget() == First && It->GetGuard() == EGrimAttackGuard::Blockable)
		{
			Sooner = *It;
		}
	}
	AGrimThreatRing* Later = AGrimThreatRing::Show(World, First, 2.f, EGrimAttackGuard::Blockable, LateAttacker);
	if (TestNotNull(TEXT("늦게 맞는 고리"), Later) && TestNotNull(TEXT("먼저 맞는 고리"), Sooner))
	{
		// 처음 0.15 초는 나타나는 중(투명) — 그 뒤를 본다
		Sooner->Tick(0.2f);
		Later->Tick(0.2f);
		TestTrue(TEXT("먼저 맞는 고리는 보인다"), Sooner->IsShown());
		TestFalse(TEXT("늦게 맞는 고리는 숨는다"), Later->IsShown());
		AGrimThreatRing::ClearFrom(World, OtherAttacker, true);
		Later->Tick(0.2f);
		TestTrue(TEXT("앞 고리가 거둬지면 이어서 보인다"), Later->IsShown());
	}
	AGrimThreatRing::ClearFrom(World, LateAttacker);
	TestEqual(TEXT("다른 공격자 둘을 거둔 뒤"), CountRings(World), 2);

	AGrimThreatRing::ClearFrom(World, Attacker, true);
	TestEqual(TEXT("공격자가 쓰러지면 그 고리만 거둔다"), CountRings(World), 0);

	World->EndPlay(EEndPlayReason::Quit);
	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(false);
	return true;
}

#endif

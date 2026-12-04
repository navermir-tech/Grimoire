#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 나는 종(번개매 — Q382) — docs/systems/creatures 「나는 종」 · docs/qa/creatures.md.

#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureAIController.h"
#include "Creatures/GrimCreatureFlight.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Environment/GrimTimeOfDaySubsystem.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/WorldSettings.h"

namespace GrimCreatureFlightTest // 유니티 빌드 이름 충돌 방지
{
	constexpr EAutomationTestFlags FlightTestFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	/** 윗면이 Z = 0 인 넓은 바닥이 있는 게임 월드 */
	struct FFlightWorld
	{
		UWorld* World = nullptr;

		FFlightWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimCreatureFlightTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
			AStaticMeshActor* Floor = World->SpawnActor<AStaticMeshActor>(FVector(0.f, 0.f, -50.f), FRotator::ZeroRotator);
			Floor->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
			Floor->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
			Floor->SetActorScale3D(FVector(400.f, 400.f, 1.f));
			Floor->GetStaticMeshComponent()->SetCollisionProfileName(TEXT("BlockAll"));
			if (UGrimTimeOfDaySubsystem* Time = World->GetSubsystem<UGrimTimeOfDaySubsystem>())
			{
				Time->SetTimeOfDay(0.5f); // 낮 — 밤에는 자느라 뜨지 않는다
			}
		}

		~FFlightWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}

		void Advance(float Seconds, float Step = 0.033f)
		{
			for (float T = 0.f; T < Seconds; T += Step)
			{
				++GFrameCounter;
				World->Tick(LEVELTICK_All, Step);
			}
		}
	};
}

// 순수 계산: 단계 차례 · 막힘 · 도망 · 높이 · 내려앉는 길 · 돌기
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCreatureFlightMathTest, "Grimoire.Creatures.Flight.Math", GrimCreatureFlightTest::FlightTestFlags)
bool FGrimCreatureFlightMathTest::RunTest(const FString& Parameters)
{
	using namespace GrimCreatureFlightMath;
	using EPhase = EGrimCreatureFlightPhase;
	const FGrimCreatureFlightTuning Tuning;
	auto Next = [&Tuning](EPhase Phase, float Height, float Elapsed, bool bMayFly = true, bool bFlee = false, bool bGrounded = false)
	{
		FGrimCreatureFlightInput In;
		In.Height = Height;
		In.Elapsed = Elapsed;
		In.Duration = 10.f;
		In.bMayFly = bMayFly;
		In.bFlee = bFlee;
		In.bGrounded = bGrounded;
		return static_cast<int32>(NextPhase(Phase, In, Tuning));
	};
	auto Is = [](EPhase Phase) { return static_cast<int32>(Phase); };
	const float Cruise = Tuning.CruiseHeight;
	TestEqual(TEXT("땅에 머무는 시간이 남으면 그대로"), Next(EPhase::Ground, 0.f, 5.f, true, false, true), Is(EPhase::Ground));
	TestEqual(TEXT("시간이 되면 떠오름"), Next(EPhase::Ground, 0.f, 10.f, true, false, true), Is(EPhase::Takeoff));
	TestEqual(TEXT("도망이면 바로 떠오름"), Next(EPhase::Ground, 0.f, 0.f, true, true, true), Is(EPhase::Takeoff));
	TestEqual(TEXT("날 수 없을 때(잠 · 기절)는 안 뜬다"), Next(EPhase::Ground, 0.f, 99.f, false, false, true), Is(EPhase::Ground));
	TestEqual(TEXT("낮으면 계속 떠오름"), Next(EPhase::Takeoff, Cruise * 0.5f, 2.f), Is(EPhase::Takeoff));
	TestEqual(TEXT("순항 높이면 돌아다님"), Next(EPhase::Takeoff, Cruise * 0.95f, 2.f), Is(EPhase::Cruise));
	TestEqual(TEXT("천장에 막히면 그 높이에서 돌아다님"), Next(EPhase::Takeoff, 100.f, Tuning.StuckSeconds), Is(EPhase::Cruise));
	TestEqual(TEXT("나는 시간이 다 되면 내려앉음"), Next(EPhase::Cruise, Cruise, 10.f), Is(EPhase::Land));
	TestEqual(TEXT("도망 중에는 안 내려앉음"), Next(EPhase::Cruise, Cruise, 99.f, true, true), Is(EPhase::Cruise));
	TestEqual(TEXT("날 수 없게 되면 내려앉음"), Next(EPhase::Cruise, Cruise, 0.f, false), Is(EPhase::Land));
	TestEqual(TEXT("발이 닿으면 땅"), Next(EPhase::Land, 0.f, 3.f, true, false, true), Is(EPhase::Ground));
	TestEqual(TEXT("못 내려앉고 막히면 다시 돌아다님"), Next(EPhase::Land, 300.f, Tuning.StuckSeconds), Is(EPhase::Cruise));
	TestEqual(TEXT("날다가 떨어져 땅이면 땅"), Next(EPhase::Cruise, 0.f, 1.f, true, false, true), Is(EPhase::Ground));

	TestTrue(TEXT("낮으면 오름(상한)"), FMath::IsNearlyEqual(CalcVerticalSpeed(0.f, Cruise, false, Tuning), Tuning.ClimbSpeed));
	TestTrue(TEXT("높으면 내려옴(상한)"), FMath::IsNearlyEqual(CalcVerticalSpeed(Cruise, 0.f, true, Tuning), -Tuning.DescendSpeed));
	TestTrue(TEXT("땅 가까이에서는 느리게, 그래도 끝까지 내려온다"), FMath::IsNearlyEqual(CalcVerticalSpeed(1.f, 0.f, true, Tuning), -Tuning.TouchdownSpeed));
	TestTrue(TEXT("바라는 높이면 멈춤"), FMath::IsNearlyZero(CalcVerticalSpeed(Cruise, Cruise, false, Tuning)));

	TestTrue(TEXT("내려앉을 자리 위면 높이 0 · 속도 0"), CalcApproachHeight(0.f, Tuning) <= 0.f && CalcApproachSpeed(0.f, Tuning) <= 0.f);
	TestTrue(TEXT("멀면 순항 높이 · 나는 속도"), FMath::IsNearlyEqual(CalcApproachHeight(100000.f, Tuning), Cruise) && FMath::IsNearlyEqual(CalcApproachSpeed(100000.f, Tuning), Tuning.FlySpeed));
	// 속도 0 이 되는 거리에서 바라는 높이도 0 이어야 공중에 멈춰 서지 않는다
	TestTrue(TEXT("멈춰 서는 거리에서는 높이 0"), CalcApproachHeight(Tuning.SlowSpeed * 0.25f, Tuning) <= 0.f);

	// 앞쪽에 내려앉기(bLandAhead): 그 거리에서 내려앉는 길의 높이가 꼭 지금 높이 — 들자마자 내려가고, 거리(= 시간)가 높이에 비례한다
	TestTrue(TEXT("앞쪽 내려앉기 거리에서 길 높이 = 지금 높이"), FMath::IsNearlyEqual(CalcApproachHeight(CalcLandAheadDistance(Cruise, Tuning), Tuning), Cruise, 0.01f)
		&& FMath::IsNearlyEqual(CalcApproachHeight(CalcLandAheadDistance(Cruise * 0.5f, Tuning), Tuning), Cruise * 0.5f, 0.01f));
	TestTrue(TEXT("높이가 반이면 내려가는 거리도 반"), FMath::IsNearlyEqual(CalcLandAheadDistance(Cruise, Tuning) - CalcLandAheadDistance(0.f, Tuning),
		2.f * (CalcLandAheadDistance(Cruise * 0.5f, Tuning) - CalcLandAheadDistance(0.f, Tuning)), 0.01f));
	TestTrue(TEXT("순항 높이보다 높아도 그 거리까지만"), FMath::IsNearlyEqual(CalcLandAheadDistance(Cruise * 3.f, Tuning), CalcLandAheadDistance(Cruise, Tuning)));
	TestFalse(TEXT("기본값은 먼 자리로 내려앉음 — 번개매는 그대로"), Tuning.bLandAhead);

	const FVector Turned = Steer(FVector::ForwardVector, FVector::RightVector, 10.f);
	TestTrue(TEXT("한 번에 10° 만 돈다"), FMath::IsNearlyEqual(static_cast<float>(Turned.Rotation().Yaw), 10.f, 0.1f));
	TestTrue(TEXT("가까운 쪽으로 돈다(왼쪽)"), Steer(FVector::ForwardVector, -FVector::RightVector, 10.f).Y < 0.f);
	TestTrue(TEXT("넘겨 돌지 않는다"), Steer(FVector::ForwardVector, FVector(1.f, 0.05f, 0.f), 90.f).Rotation().Yaw < 5.f);
	TestFalse(TEXT("기본값은 꺼짐 — 다른 종은 그대로"), Tuning.bEnabled);
	return true;
}

// 실제 종 데이터 · AI 로: 뜨고 → 돌아다니고 → 내려앉고 → 공중에서 죽으면 떨어진다
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCreatureFlightWorldTest, "Grimoire.Creatures.Flight.World", GrimCreatureFlightTest::FlightTestFlags)
bool FGrimCreatureFlightWorldTest::RunTest(const FString& Parameters)
{
	using EPhase = EGrimCreatureFlightPhase;
	GrimCreatureFlightTest::FFlightWorld Test;
	UGrimCreatureSpecies* Species = UGrimCreatureSettings::Get()->FindSpecies(TEXT("ThunderHawk"));
	if (!TestNotNull(TEXT("번개매 종 데이터"), Species))
	{
		return false;
	}
	const FGrimCreatureFlightTuning& Tuning = Species->Flight;
	TestTrue(TEXT("나는 종"), Tuning.bEnabled);
	// 볼퍼팅어의 짧은 활공(앞쪽 내려앉기)을 넣어도 번개매 값은 그대로
	TestTrue(TEXT("번개매 값 그대로"), !Tuning.bLandAhead && FMath::IsNearlyEqual(Tuning.CruiseHeight, 750.f) && FMath::IsNearlyEqual(Tuning.FlySpeed, 700.f)
		&& FMath::IsNearlyEqual(Tuning.DescendSpeed, 260.f) && FMath::IsNearlyEqual(Tuning.TouchdownSpeed, 45.f));
	AGrimCreature* Hawk = AGrimCreature::SpawnCreature(Test.World, Species, GrimCreatureMath::RollInstance(*Species, 7, UGrimCreatureSettings::Get()->Roll), FVector::ZeroVector, 0.f);
	AGrimCreatureAIController* AI = Hawk ? Hawk->GetController<AGrimCreatureAIController>() : nullptr;
	if (!TestNotNull(TEXT("번개매가 나온다"), Hawk) || !TestNotNull(TEXT("AI"), AI))
	{
		return false;
	}
	UCharacterMovementComponent* Move = Hawk->GetCharacterMovement();
	auto Foot = [Hawk]() { return static_cast<float>(Hawk->GetActorLocation().Z) - Hawk->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(); };

	Test.Advance(1.f);
	TestTrue(TEXT("땅에서 시작"), AI->GetFlightPhase() == EPhase::Ground && Move->IsMovingOnGround());
	AI->SkipFlightPhase();
	Test.Advance(1.f);
	TestTrue(TEXT("떠오름 = MOVE_Flying · 발이 땅에서 떨어짐"), AI->GetFlightPhase() == EPhase::Takeoff && Move->MovementMode == MOVE_Flying && Foot() > 30.f);
	Test.Advance(7.f);
	TestTrue(TEXT("순항"), AI->GetFlightPhase() == EPhase::Cruise);

	// 5 초 돌아다님: 높이 · 속도 · 보는 쪽으로 감 · 집 둘레
	float MinFoot = MAX_flt, MaxFoot = 0.f, MinSpeed = MAX_flt, MinFacing = 1.f, MaxHome = 0.f;
	for (int32 Index = 0; Index < 50; ++Index)
	{
		Test.Advance(0.1f);
		const FVector Velocity = Hawk->GetVelocity();
		MinFoot = FMath::Min(MinFoot, Foot());
		MaxFoot = FMath::Max(MaxFoot, Foot());
		MinSpeed = FMath::Min(MinSpeed, static_cast<float>(Velocity.Size2D()));
		MinFacing = FMath::Min(MinFacing, static_cast<float>(FVector::DotProduct(Velocity.GetSafeNormal2D(), Hawk->GetActorForwardVector())));
		MaxHome = FMath::Max(MaxHome, static_cast<float>(FVector::Dist2D(Hawk->GetActorLocation(), Hawk->GetHomeLocation())));
	}
	AddInfo(FString::Printf(TEXT("순항 높이 %.0f ~ %.0f cm · 속도 ≥ %.0f cm/s · 보는 쪽 ≥ %.2f · 집에서 ≤ %.0f cm"), MinFoot, MaxFoot, MinSpeed, MinFacing, MaxHome));
	TestTrue(TEXT("순항 높이를 지킨다"), MinFoot > Tuning.CruiseHeight * 0.8f && MaxFoot < Tuning.CruiseHeight * 1.2f);
	TestTrue(TEXT("멈추지 않고 난다"), MinSpeed > Tuning.FlySpeed * 0.8f);
	TestTrue(TEXT("보는 쪽으로 간다"), MinFacing > 0.9f);
	TestTrue(TEXT("처음 자리 둘레"), MaxHome < Tuning.WanderRadius * 1.6f);

	AI->SkipFlightPhase();
	float LandSeconds = 0.f;
	float TouchSpeed = 0.f;
	while (LandSeconds < Tuning.StuckSeconds && !Move->IsMovingOnGround())
	{
		TouchSpeed = static_cast<float>(Hawk->GetVelocity().Size());
		Test.Advance(0.1f);
		LandSeconds += 0.1f;
	}
	AddInfo(FString::Printf(TEXT("내려앉는 데 %.1f 초 · 닿기 직전 %.0f cm/s"), LandSeconds, TouchSpeed));
	Test.Advance(0.6f);
	TestTrue(TEXT("내려앉음 = 걷기 이동 모드 · 땅 단계"), Move->IsMovingOnGround() && AI->GetFlightPhase() == EPhase::Ground && Foot() < 10.f);

	// 다시 떠서 공중에서 죽으면 떨어진다
	AI->SkipFlightPhase();
	Test.Advance(4.f);
	TestTrue(TEXT("다시 떴다"), Foot() > 300.f);
	Hawk->DebugKill(nullptr);
	Test.Advance(3.f);
	TestTrue(TEXT("공중에서 죽으면 땅에 떨어진다"), Hawk->IsDead() && Foot() < 10.f);
	return true;
}

// 볼퍼팅어(Q391 ① — 낮게 뛰어올라 짧게 활공): 한가할 때 한 번 뛰기가 뛰어오르기 + 미끄러지기 2 ~ 3 초 + 내려앉기 합쳐 5 초 안팎
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCreatureFlightHopTest, "Grimoire.Creatures.Flight.Hop", GrimCreatureFlightTest::FlightTestFlags)
bool FGrimCreatureFlightHopTest::RunTest(const FString& Parameters)
{
	using EPhase = EGrimCreatureFlightPhase;
	GrimCreatureFlightTest::FFlightWorld Test;
	UGrimCreatureSpecies* Species = UGrimCreatureSettings::Get()->FindSpecies(TEXT("Wolpertinger"));
	if (!TestNotNull(TEXT("볼퍼팅어 종 데이터"), Species))
	{
		return false;
	}
	const FGrimCreatureFlightTuning& Tuning = Species->Flight;
	TestTrue(TEXT("나는 짜임 · 앞쪽에 내려앉기"), Tuning.bEnabled && Tuning.bLandAhead);
	AGrimCreature* Wolp = AGrimCreature::SpawnCreature(Test.World, Species, GrimCreatureMath::RollInstance(*Species, 7, UGrimCreatureSettings::Get()->Roll), FVector::ZeroVector, 0.f);
	AGrimCreatureAIController* AI = Wolp ? Wolp->GetController<AGrimCreatureAIController>() : nullptr;
	if (!TestNotNull(TEXT("볼퍼팅어가 나온다"), Wolp) || !TestNotNull(TEXT("AI"), AI))
	{
		return false;
	}
	UCharacterMovementComponent* Move = Wolp->GetCharacterMovement();
	auto Foot = [Wolp]() { return static_cast<float>(Wolp->GetActorLocation().Z) - Wolp->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(); };
	Test.Advance(1.f);
	TestTrue(TEXT("땅에서 시작"), AI->GetFlightPhase() == EPhase::Ground && Move->IsMovingOnGround());
	// 세 번 뛰어 본다(미끄러지는 시간이 2 ~ 3 초에서 굴려진다)
	for (int32 Hop = 0; Hop < 3; ++Hop)
	{
		AI->SkipFlightPhase();
		float Wait = 0.f;
		while (Wait < 2.f && AI->GetFlightPhase() == EPhase::Ground)
		{
			Test.Advance(0.05f);
			Wait += 0.05f;
		}
		float AirSeconds = 0.f, LandSeconds = 0.f, MaxFoot = 0.f;
		while (AirSeconds < Tuning.StuckSeconds * 2.f && !(AI->GetFlightPhase() == EPhase::Ground && Move->IsMovingOnGround()))
		{
			Test.Advance(0.05f);
			AirSeconds += 0.05f;
			LandSeconds += AI->GetFlightPhase() == EPhase::Land ? 0.05f : 0.f;
			MaxFoot = FMath::Max(MaxFoot, Foot());
		}
		AddInfo(FString::Printf(TEXT("뛰기 %d: 공중 %.2f 초(내려앉기 %.2f 초) · 가장 높이 %.0f cm"), Hop + 1, AirSeconds, LandSeconds, MaxFoot));
		TestTrue(TEXT("한 번 뛰기 = 3.5 ~ 6.5 초"), AirSeconds >= 3.5f && AirSeconds <= 6.5f);
		TestTrue(TEXT("내려앉기 2.5 초 안"), LandSeconds > 0.f && LandSeconds <= 2.5f);
		TestTrue(TEXT("순항 높이까지만 뛴다"), MaxFoot > Tuning.CruiseHeight * 0.8f && MaxFoot < Tuning.CruiseHeight * 1.3f);
		TestTrue(TEXT("내려앉아 땅"), Move->IsMovingOnGround() && Foot() < 10.f);
		Test.Advance(0.5f);
	}
	return true;
}

#endif

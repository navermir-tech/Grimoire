#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// F 대상 고르기(UGrimInteractableSubsystem::FindBest): 우선순위가 거리보다 앞선다 — 상자 · 문 · 채집물(0)이 닿으면
// 따라다니는 젬냥 쓰다듬기(PetInteractPriority, 기본 -1)가 양보한다. 설계 docs/systems/companion 「F 안내 우선순위」
#include "Core/GrimInteractable.h"
#include "Companion/GrimCompanionSettings.h"
#include "World/Dungeon/GrimChest.h"
#include "World/Dungeon/GrimDungeonSettings.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/DefaultPawn.h"
#include "GameFramework/WorldSettings.h"

namespace GrimInteractableTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	FGrimInteractionOffer Offer(float Distance, int32 Priority)
	{
		FGrimInteractionOffer Out;
		Out.Distance = Distance;
		Out.Priority = Priority;
		return Out;
	}

	struct FInteractTestWorld
	{
		UWorld* World = nullptr;

		FInteractTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimInteractableTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FInteractTestWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}
	};
}

// 순수: 고르기 규칙
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimInteractablePriorityTest, "Grimoire.Interaction.Priority", GrimInteractableTestsLocal::PureFlags)
bool FGrimInteractablePriorityTest::RunTest(const FString& Parameters)
{
	using GrimInteractableTestsLocal::Offer;
	const int32 Pet = UGrimCompanionSettings::Get()->PetInteractPriority;
	TestTrue(TEXT("쓰다듬기 우선순위는 세계 물건(0)보다 낮다(DefaultGame.ini)"), Pet < 0);

	TestTrue(TEXT("같은 우선순위 → 가까운 쪽"), UGrimInteractableSubsystem::IsPreferred(Offer(100.f, 0), Offer(200.f, 0)));
	TestFalse(TEXT("같은 우선순위 · 먼 쪽 → 아님"), UGrimInteractableSubsystem::IsPreferred(Offer(200.f, 0), Offer(100.f, 0)));
	TestTrue(TEXT("상자 2.4 m(0) 가 젬냥 0.8 m(쓰다듬기)보다 먼저"), UGrimInteractableSubsystem::IsPreferred(Offer(240.f, 0), Offer(80.f, Pet)));
	TestFalse(TEXT("젬냥 0.8 m 는 상자 2.4 m 를 이기지 못한다"), UGrimInteractableSubsystem::IsPreferred(Offer(80.f, Pet), Offer(240.f, 0)));
	// 다른 안내가 없으면 FindBest 는 첫 제안을 비교 없이 받는다(!Best) — 그래서 쓰다듬기만 있으면 젬냥이 뽑힌다
	TestEqual(TEXT("제안의 기본 우선순위는 0(세계 물건)"), FGrimInteractionOffer().Priority, 0);
	return true;
}

// 월드: 실제 상자의 제안 — 받침(90 cm) 위 상자를 둘레 2 m · 1.5 m 에서 받고(우선순위 0) 3 m 밖에서는 없다.
// 젬냥과 함께 닿으면 상자, 상자가 범위 밖이면 젬냥(쓰다듬기 제안만 남음)
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimInteractableChestVsPetTest, "Grimoire.Interaction.ChestVsPet", GrimInteractableTestsLocal::WorldFlags)
bool FGrimInteractableChestVsPetTest::RunTest(const FString& Parameters)
{
	using GrimInteractableTestsLocal::Offer;
	GrimInteractableTestsLocal::FInteractTestWorld TestWorld;
	UWorld* World = TestWorld.World;
	// 땅 0, 받침 윗면 90 cm 에 상자. 사람 몸 가운데는 땅 위 약 90 cm
	AGrimChest* Chest = World->SpawnActor<AGrimChest>(FVector(0.f, 0.f, 90.f), FRotator::ZeroRotator);
	APawn* Pawn = World->SpawnActor<ADefaultPawn>(FVector(200.f, 0.f, 90.f), FRotator::ZeroRotator);
	if (!TestNotNull(TEXT("상자"), Chest) || !TestNotNull(TEXT("폰"), Pawn))
	{
		return false;
	}
	const FGrimInteractionOffer Pet = Offer(80.f, UGrimCompanionSettings::Get()->PetInteractPriority);   // 바로 옆을 따라오는 젬냥
	const float Reach = GetDefault<UGrimDungeonSettings>()->InteractDistance;

	for (const float Yaw : {0.f, 90.f, 180.f, 270.f})
	{
		for (const float Radius : {150.f, 200.f})
		{
			const FVector At = FVector(Radius, 0.f, 0.f).RotateAngleAxis(Yaw, FVector::UpVector) + FVector(0.f, 0.f, 90.f);
			Pawn->SetActorLocation(At, false, nullptr, ETeleportType::TeleportPhysics);
			FGrimInteractionOffer ChestOffer;
			const FString Where = FString::Printf(TEXT("%.0f° %.0f cm"), Yaw, Radius);
			if (TestTrue(Where + TEXT(": 상자 안내가 뜬다"), Chest->GetInteractionOffer(Pawn, ChestOffer)))
			{
				TestEqual(Where + TEXT(": 상자 우선순위 0"), ChestOffer.Priority, 0);
				TestTrue(Where + TEXT(": 젬냥이 더 가까워도 상자"), UGrimInteractableSubsystem::IsPreferred(ChestOffer, Pet));
			}
		}
	}

	Pawn->SetActorLocation(FVector(Reach + 60.f, 0.f, 90.f), false, nullptr, ETeleportType::TeleportPhysics);
	FGrimInteractionOffer Far;
	TestFalse(TEXT("닿는 거리 밖 → 상자 안내 없음(그러면 쓰다듬기만 남아 젬냥이 뽑힌다)"), Chest->GetInteractionOffer(Pawn, Far));
	return true;
}

#endif

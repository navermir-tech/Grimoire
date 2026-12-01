#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 종 행동 — 맨드레이크(묻힘 · 비명) · 세이렌(공중 유영 · 노래 · 울음) · 검은 개(켜진 등잔 피하기). docs/spec/creature-behaviors · docs/qa/creatures.md QA-CRE-04x.

#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureAIController.h"
#include "Creatures/GrimCreatureEffects.h"
#include "Creatures/GrimCreatureStatusFX.h"
#include "Creatures/GrimTamerComponent.h"
#include "Base/GrimBaseCore.h"
#include "Base/GrimBaseSettings.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemGlobals.h"
#include "GameFramework/DefaultPawn.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
#include "Core/GrimCombatSettings.h"
#include "Creatures/GrimCreatureTags.h"
#include "Creatures/GrimCreatureTamingComponent.h"
#include "Creatures/GrimTamingTypes.h"
#include "Creatures/GrimEcosystemSubsystem.h"
#include "Dressing/GrimReactiveProp.h"
#include "Core/GrimElementalTypes.h"
#include "Core/GrimGameplayTags.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Magic/GrimProficiencySettings.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Controller.h"
#include "GameFramework/WorldSettings.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sound/SoundBase.h"

namespace GrimCreatureBehaviorTest // 유니티 빌드 이름 충돌 방지
{
	constexpr EAutomationTestFlags BehaviorTestFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	/** 자동화 테스트용 게임 월드(BeginPlay 까지) + 바닥 판 */
	struct FBehaviorWorld
	{
		UWorld* World = nullptr;

		FBehaviorWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimCreatureBehaviorTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FBehaviorWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}

		/** 윗면이 Z = 0 인 넓은 바닥(WorldStatic) */
		void SpawnFloor()
		{
			AStaticMeshActor* Floor = World->SpawnActor<AStaticMeshActor>(FVector(0.f, 0.f, -50.f), FRotator::ZeroRotator);
			// 런타임 스폰은 Static 이면 메시를 바꿀 수 없다
			Floor->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
			Floor->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
			Floor->SetActorScale3D(FVector(200.f, 200.f, 1.f));
			Floor->GetStaticMeshComponent()->SetCollisionProfileName(TEXT("BlockAll"));
		}

		AGrimCreature* Spawn(FName SpeciesId, int32 Seed, const FVector& Foot)
		{
			UGrimCreatureSpecies* Species = UGrimCreatureSettings::Get()->FindSpecies(SpeciesId);
			if (!Species)
			{
				return nullptr;
			}
			const FGrimCreatureInstance Instance = GrimCreatureMath::RollInstance(*Species, Seed, UGrimCreatureSettings::Get()->Roll);
			return AGrimCreature::SpawnCreature(World, Species, Instance, Foot, 0.f);
		}

		/**
		 * 대상 생물의 AI 를 떼어 제자리에 둔다 — 비명 · 노래 · 방범이 「누구를」 노리는지만 볼 때.
		 * AI 가 살아 있으면 배회(무작위 목표)로 몇 초 안에 반경 밖으로 나가 시험이 가끔 흔들린다(통합 검증 1회째 Siren 「걸림 0」 —
		 * 노래한 세이렌 자신이 배회해 개에서 멀어졌다).
		 */
		static void Freeze(AGrimCreature* Creature)
		{
			if (!Creature)
			{
				return;
			}
			if (AController* Controller = Creature->GetController())
			{
				Controller->UnPossess();
			}
			Creature->GetCharacterMovement()->StopMovementImmediately();
		}

		void Advance(float Seconds, float Step = 0.05f)
		{
			for (float T = 0.f; T < Seconds; T += Step)
			{
				// 타이머 관리자는 엔진 프레임마다 한 번만 돈다(GFrameCounter) — 한 프레임 안에서 여러 번 틱하면 AI 판단 · 노래 타이머가 멈춘다
				++GFrameCounter;
				World->Tick(LEVELTICK_All, Step);
			}
		}
	};
}

using namespace GrimCreatureBehaviorTest;

// 순수 계산: 판단 우선순위 · 불빛 가장자리 · 노래 · 소리 · 다시 묻힘 · 비 온 뒤 · 공중 유영 높이 · 꼬리 물결 · 일 적성 글
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCreatureBehaviorMathTest, "Grimoire.Creatures.Behavior.Math", BehaviorTestFlags)
bool FGrimCreatureBehaviorMathTest::RunTest(const FString& Parameters)
{
	using namespace GrimCreatureMath;
	FGrimCreatureTemperamentInfo Dog;
	Dog.Temperament = EGrimCreatureTemperament::Aggressive;
	Dog.Diet = EGrimCreatureDiet::Carnivore;
	Dog.bAvoidsLight = true;

	// 기절 · 묻힘 · 노래가 가장 먼저(불붙음보다도)
	FGrimCreatureSenses S;
	S.bBurning = true;
	S.bStunned = true;
	TestEqual(TEXT("기절이 먼저"), Decide(S, Dog), EGrimCreatureAIState::Stunned);
	S = FGrimCreatureSenses();
	S.bBuried = true;
	S.bThreatNear = true;
	TestEqual(TEXT("묻힘은 위협에도 그대로"), Decide(S, FGrimCreatureTemperamentInfo()), EGrimCreatureAIState::Buried);
	S = FGrimCreatureSenses();
	S.bSinging = true;
	S.bProvoked = true;
	TestEqual(TEXT("노래는 끝까지"), Decide(S, Dog), EGrimCreatureAIState::Sing);

	// Q203: 불빛 안의 상대 → 서성임, 밖이면 덤빔
	S = FGrimCreatureSenses();
	S.bHostileInAggroRange = true;
	S.bActiveTime = true;
	TestEqual(TEXT("빛 밖 상대 → 싸움"), Decide(S, Dog), EGrimCreatureAIState::Fight);
	S.bFightTargetInLight = true;
	TestEqual(TEXT("빛 안 상대 → 서성임"), Decide(S, Dog), EGrimCreatureAIState::Wary);
	S.bProvoked = true;
	TestEqual(TEXT("맞아도 빛 안이면 서성임"), Decide(S, Dog), EGrimCreatureAIState::Wary);
	S.bLightNear = true;
	TestEqual(TEXT("자기가 빛 안이면 물러남이 먼저"), Decide(S, Dog), EGrimCreatureAIState::Flee);
	FGrimCreatureTemperamentInfo NotAvoid = Dog;
	NotAvoid.bAvoidsLight = false;
	S = FGrimCreatureSenses();
	S.bHostileInAggroRange = true;
	S.bFightTargetInLight = true;
	TestEqual(TEXT("빛을 안 피하는 종은 그냥 싸움"), Decide(S, NotAvoid), EGrimCreatureAIState::Fight);
	S = FGrimCreatureSenses();
	S.bPreyNear = true;
	S.bPreyInLight = true;
	TestEqual(TEXT("먹이가 빛 안 → 서성임"), Decide(S, Dog), EGrimCreatureAIState::Wary);
	S.bPreyInLight = false;
	TestEqual(TEXT("먹이가 빛 밖 → 사냥"), Decide(S, Dog), EGrimCreatureAIState::Hunt);

	// 세이렌: 경계 종 — 가까운 플레이어에게 경고(서성임), 맞으면 싸움
	FGrimCreatureTemperamentInfo Siren;
	Siren.Temperament = EGrimCreatureTemperament::Docile;
	Siren.Diet = EGrimCreatureDiet::Carnivore;
	Siren.bWarns = true;
	S = FGrimCreatureSenses();
	S.bWarnNear = true;
	S.bThreatNear = true;
	TestEqual(TEXT("경고 거리 → 서성임"), Decide(S, Siren), EGrimCreatureAIState::Wary);
	S.bActiveTime = false;
	TestEqual(TEXT("활동 시간 밖이면 잔다"), Decide(S, Siren), EGrimCreatureAIState::Sleep);
	S.bActiveTime = true;
	S.bProvoked = true;
	TestEqual(TEXT("맞으면 싸움"), Decide(S, Siren), EGrimCreatureAIState::Fight);
	Siren.bWarns = false;
	S = FGrimCreatureSenses();
	S.bWarnNear = true;
	TestEqual(TEXT("경고하지 않는 종은 한가함"), Decide(S, Siren), EGrimCreatureAIState::Idle);

	// 불빛 가장자리
	const FVector Light(1000.f, 0.f, 50.f);
	const FVector Edge = CalcLightEdgePoint(Light, FVector(1000.f, 300.f, 0.f), FVector(0.f, 0.f, 20.f), 900.f, 200.f);
	TestEqual(TEXT("가장자리 = 반경 + 여유"), static_cast<float>(FVector::Dist2D(Edge, Light)), 1100.f, 0.5f);
	TestTrue(TEXT("내 쪽(빛을 가로지르지 않는다)"), Edge.X < Light.X - 1000.f);
	TestEqual(TEXT("높이는 나 그대로"), static_cast<float>(Edge.Z), 20.f, 0.01f);
	TestFalse(TEXT("가장자리는 빛 밖"), IsInsideLight(Edge, Light, 900.f));
	TestTrue(TEXT("가운데는 빛 안"), IsInsideLight(Light + FVector(100.f, 0.f, 0.f), Light, 900.f));
	const FVector SameSpot = CalcLightEdgePoint(Light, FVector(1000.f, 500.f, 0.f), Light, 900.f, 200.f);
	TestEqual(TEXT("내가 빛 가운데면 표적 쪽"), static_cast<float>(FVector::Dist2D(SameSpot, Light)), 1100.f, 0.5f);
	TestTrue(TEXT("표적 쪽"), SameSpot.Y > 0.f);

	// 노래 · 소리
	TestEqual(TEXT("혼란 3초"), CalcSoundSeconds(3.f, false, 1.5f), 3.f);
	TestEqual(TEXT("젖으면 1.5배(Q302 — 이끌림 규칙 그대로)"), CalcSoundSeconds(3.f, true, 1.5f), 4.5f);

	// 비틀거림(Q302): 같은 씨드 · 같은 초 = 같은 입력(서버 · 클라이언트), 크기 0.35~1, 씨드 · 시간에 따라 달라진다
	{
		bool bSame = true;
		bool bInRange = true;
		float MaxTurn = 0.f;
		for (int32 i = 0; i <= 60; ++i)
		{
			const float T = i * 0.05f;
			const FVector2D A = CalcStaggerInput(4242, T, 1.2f);
			const FVector2D B = CalcStaggerInput(4242, T, 1.2f);
			bSame &= A.Equals(B, 0.f);
			bInRange &= A.Size() >= 0.34f && A.Size() <= 1.001f;
			if (i > 0)
			{
				const FVector2D Prev = CalcStaggerInput(4242, T - 0.05f, 1.2f);
				MaxTurn = FMath::Max(MaxTurn, FMath::Abs(FMath::FindDeltaAngleRadians(FMath::Atan2(Prev.Y, Prev.X), FMath::Atan2(A.Y, A.X))));
			}
		}
		TestTrue(TEXT("같은 씨드 · 초 → 같은 흔들림"), bSame);
		TestTrue(TEXT("흔들림 크기 0.35~1"), bInRange);
		TestTrue(FString::Printf(TEXT("0.05초에 방향이 크게 튀지 않는다(부드러운 휘청 — 최대 %.2f rad)"), MaxTurn), MaxTurn < 0.6f);
		TestFalse(TEXT("씨드가 다르면 다르다"), CalcStaggerInput(4242, 0.7f, 1.2f).Equals(CalcStaggerInput(4243, 0.7f, 1.2f), 0.01f));
		TestFalse(TEXT("시간이 가면 바뀐다"), CalcStaggerInput(4242, 0.2f, 1.2f).Equals(CalcStaggerInput(4242, 0.8f, 1.2f), 0.01f));
	}
	TestTrue(TEXT("싸움 · 쿨다운 끝 · 가까움 → 노래"), ShouldStartSong(true, true, EGrimCreatureAIState::Fight, 500.f, 900.f));
	TestFalse(TEXT("쿨다운 중"), ShouldStartSong(true, false, EGrimCreatureAIState::Fight, 500.f, 900.f));
	TestFalse(TEXT("멀다"), ShouldStartSong(true, true, EGrimCreatureAIState::Fight, 1000.f, 900.f));
	TestFalse(TEXT("싸움이 아니다"), ShouldStartSong(true, true, EGrimCreatureAIState::Wary, 500.f, 900.f));
	TestFalse(TEXT("노래 종이 아니다"), ShouldStartSong(false, true, EGrimCreatureAIState::Fight, 500.f, 900.f));
	TestTrue(TEXT("비명 4 m 안"), IsAffectedBySound(390.f, 400.f, false));
	TestFalse(TEXT("비명 4 m 밖"), IsAffectedBySound(410.f, 400.f, false));
	TestFalse(TEXT("귀 막음이면 안 걸림"), IsAffectedBySound(100.f, 400.f, true));

	// 전투 끝(Q301 · Q312 제안): 10초 동안 맞지도 때리지도 않고 12 m 안에 위협이 없다
	TestTrue(TEXT("싸운 적 없고 아무도 없음 → 끝"), IsCombatOver(-1.f, 10.f, -1.f, 1200.f));
	TestFalse(TEXT("맞은 지 5초 → 아직 전투"), IsCombatOver(5.f, 10.f, -1.f, 1200.f));
	TestTrue(TEXT("10초 지나고 위협 멀리(15 m) → 끝"), IsCombatOver(10.f, 10.f, 1500.f, 1200.f));
	TestFalse(TEXT("10초 지났어도 위협이 8 m → 아직 전투"), IsCombatOver(30.f, 10.f, 800.f, 1200.f));

	// 다시 묻힘(Q301) — 전투가 끝난 뒤 30초
	TestTrue(TEXT("30초 조용 → 묻힘"), ShouldRebury(true, false, 30.f, 30.f));
	TestFalse(TEXT("29초"), ShouldRebury(true, false, 29.f, 30.f));
	TestFalse(TEXT("길들인 것은 안 묻힘"), ShouldRebury(true, true, 60.f, 30.f));
	TestFalse(TEXT("0 = 안 묻힘"), ShouldRebury(true, false, 60.f, 0.f));

	// 비 온 뒤(맨드레이크 상한)
	TestTrue(TEXT("지금 비"), IsAfterRain(0.5f, 0.2f, 100.0, -1.0, 1200.f));
	TestFalse(TEXT("가랑비는 문턱 아래"), IsAfterRain(0.1f, 0.2f, 100.0, -1.0, 1200.f));
	TestTrue(TEXT("그친 뒤 20분 안"), IsAfterRain(0.f, 0.2f, 1000.0, 0.0, 1200.f));
	TestFalse(TEXT("그친 뒤 20분 넘음"), IsAfterRain(0.f, 0.2f, 1300.0, 0.0, 1200.f));
	TestFalse(TEXT("비 온 적 없음"), IsAfterRain(0.f, 0.2f, 10.0, -1.0, 1200.f));
	TestEqual(TEXT("마른 날 상한 3 × 1/3 = 1"), CalcEffectiveCap(3, 0.34f, false), 1);
	TestEqual(TEXT("마른 날 상한 6 × 1/3 = 2"), CalcEffectiveCap(6, 0.34f, false), 2);
	TestEqual(TEXT("비 온 뒤 상한 그대로"), CalcEffectiveCap(3, 0.34f, true), 3);
	TestEqual(TEXT("비와 상관없는 종"), CalcEffectiveCap(5, 1.f, false), 5);
	TestEqual(TEXT("상한 0"), CalcEffectiveCap(0, 0.34f, false), 0);

	// 공중 유영 · 꼬리 물결
	TestTrue(TEXT("낮으면 오른다"), CalcHoverVerticalSpeed(100.f, 0.f, 80.f, 55.f, 4.f, 400.f) > 0.f);
	TestTrue(TEXT("높으면 내린다"), CalcHoverVerticalSpeed(300.f, 0.f, 80.f, 55.f, 4.f, 400.f) < 0.f);
	TestEqual(TEXT("목표 높이면 0"), CalcHoverVerticalSpeed(135.f, 0.f, 80.f, 55.f, 4.f, 400.f), 0.f, 0.01f);
	TestEqual(TEXT("빠르기 상한"), CalcHoverVerticalSpeed(-5000.f, 0.f, 80.f, 55.f, 4.f, 400.f), 400.f, 0.01f);
	TestEqual(TEXT("몸 앞쪽은 안 흔들림"), CalcTailWaveOffset(-10.f, 0.3f, 14.f, 1.3f, 140.f, 205.f), 0.f);
	float MaxOffset = 0.f;
	for (float T = 0.f; T < 2.f; T += 0.05f)
	{
		MaxOffset = FMath::Max(MaxOffset, FMath::Abs(CalcTailWaveOffset(205.f, T, 14.f, 1.3f, 140.f, 205.f)));
	}
	TestTrue(TEXT("꼬리 끝은 진폭만큼 흔들린다"), MaxOffset > 12.f && MaxOffset <= 14.01f);

	// 일 적성 글
	FGameplayTagContainer Work;
	Work.AddTag(GrimCreatureTags::Creature_Work_Handiwork_Farming);
	TestEqual(TEXT("손재주(농사)"), DescribeWorkTags(Work), FString(TEXT("손재주(농사)")));
	Work.AddTag(GrimCreatureTags::Creature_Work_Guard);
	TestEqual(TEXT("손재주 · 방범"), DescribeWorkTags(Work), FString(TEXT("손재주(농사) · 방범")));
	return true;
}

// 데이터: 두 새 종 · 사용자 답 값 · 아이템 · 소리 · 런타임 서식 구역 표 · 기절이 시전을 막음
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCreatureBehaviorAssetsTest, "Grimoire.Creatures.Behavior.Assets", BehaviorTestFlags)
bool FGrimCreatureBehaviorAssetsTest::RunTest(const FString& Parameters)
{
	const UGrimCreatureSettings* Settings = UGrimCreatureSettings::Get();
	const UGrimCreatureSpecies* Mandrake = Settings->FindSpecies(TEXT("Mandrake"));
	const UGrimCreatureSpecies* Siren = Settings->FindSpecies(TEXT("Siren"));
	const UGrimCreatureSpecies* BlackDog = Settings->FindSpecies(TEXT("BlackDog"));
	if (!TestNotNull(TEXT("맨드레이크"), Mandrake) || !TestNotNull(TEXT("세이렌"), Siren) || !TestNotNull(TEXT("검은 개"), BlackDog))
	{
		return false;
	}
	// Q210 맨드레이크
	TestTrue(TEXT("맨드레이크 풀 · 땅"), Mandrake->PrimaryElement == GrimCreatureTags::Element_Earth_Plant.GetTag() && Mandrake->SecondaryElement == GrimTags::Element_Earth.GetTag());
	TestTrue(TEXT("맨드레이크 묻힘 능력"), Mandrake->Burrow.bEnabled && Mandrake->AbilityTags.HasTagExact(GrimCreatureTags::Creature_Ability_Burrow));
	TestEqual(TEXT("비명 반경 4 m(Q210)"), Mandrake->Burrow.ScreamRadius, 400.f);
	TestEqual(TEXT("기절 2초(Q210)"), Mandrake->Burrow.StunSeconds, 2.f);
	TestTrue(TEXT("다시 묻힘 30초"), FMath::IsNearlyEqual(Mandrake->Burrow.ReburyCalmSeconds, 30.f));
	// 전투 끝(Q312 · Q338): 맨드레이크는 덮어쓰지 않고 공용 값 10초 조용 · 12 m 비움을 쓴다
	TestTrue(TEXT("전투 끝 = 공용(덮어쓰기 0)"), Mandrake->CombatQuietSeconds <= 0.f && Mandrake->CombatClearRadius <= 0.f);
	TestTrue(TEXT("공용 전투 끝 = 10초 조용 · 12 m 비움(Q312)"), FMath::IsNearlyEqual(UGrimCombatSettings::Get()->QuietSeconds, 10.f) && FMath::IsNearlyEqual(UGrimCombatSettings::Get()->ClearRadius, 1200.f));
	TestTrue(TEXT("비명은 생물도 기절(Q300)"), Mandrake->Burrow.bStunCreatures);
	TestEqual(TEXT("겁 많음 — 비명 뒤 도망"), Mandrake->Temperament, EGrimCreatureTemperament::Timid);
	TestTrue(TEXT("길들이면 손재주(농사)"), Mandrake->WorkTags.HasTagExact(GrimCreatureTags::Creature_Work_Handiwork_Farming));
	TestTrue(TEXT("쓰러뜨리면 약재(뿌리)"), Mandrake->Loot.ContainsByPredicate([](const FGrimCreatureLootEntry& E) { return E.ItemId == TEXT("MandrakeRoot") && E.Chance >= 1.f; }));
	TestTrue(TEXT("비 온 뒤 많이(마른 날 상한 < 1)"), Mandrake->DryCapScale > 0.f && Mandrake->DryCapScale < 1.f);
	TestTrue(TEXT("2서클 테라"), Mandrake->TamingCircle == 2 && Mandrake->PreferredPactElement == GrimTags::Element_Earth.GetTag());
	TestTrue(TEXT("축축한 흙 서식지"), Mandrake->HabitatTags.HasTagExact(GrimCreatureTags::Habitat_MoistSoil));

	// Q211 세이렌
	TestTrue(TEXT("세이렌 바람 · 물"), Siren->PrimaryElement == GrimTags::Element_Wind.GetTag() && Siren->SecondaryElement == GrimTags::Element_Water.GetTag());
	TestTrue(TEXT("물 밖 공중 유영"), Siren->Hover.bEnabled && Siren->Hover.Height > 0.f);
	TestTrue(TEXT("홀림 노래"), Siren->Song.bEnabled && Siren->AbilityTags.HasTagExact(GrimCreatureTags::Creature_Ability_LureSong));
	TestTrue(TEXT("노래 10 m · 3초 · 쿨다운 15초"), FMath::IsNearlyEqual(Siren->Song.Radius, 1000.f) && FMath::IsNearlyEqual(Siren->Song.SingSeconds, 3.f) && FMath::IsNearlyEqual(Siren->Song.Cooldown, 15.f));
	TestTrue(TEXT("혼란 3초 · 젖으면 1.5배 · 비틀거림(Q302)"), FMath::IsNearlyEqual(Siren->Song.ConfuseSeconds, 3.f) && FMath::IsNearlyEqual(Siren->Song.WetConfuseScale, 1.5f)
		&& UGrimCreatureSettings::Get()->Behavior.ConfuseStaggerInput > 0.f && Siren->Song.ConfuseMoveScale < 1.f);
	TestTrue(TEXT("주인이 맞으면 10초 노림(Q304)"), FMath::IsNearlyEqual(Siren->Watch.OwnerHurtMemorySeconds, 10.f));
	{
		const UGrimCreatureSettings* CreatureSettings = UGrimCreatureSettings::Get();
		TestTrue(TEXT("웅웅거림 소리 에셋"), !CreatureSettings->Behavior.ConfuseHumSound.IsNull() && CreatureSettings->Behavior.ConfuseHumSound.LoadSynchronous() != nullptr);
		TestTrue(TEXT("먹먹함 저역 통과 < 2 kHz"), CreatureSettings->Behavior.ConfuseLowPassHz > 0.f && CreatureSettings->Behavior.ConfuseLowPassHz < 2000.f);
	}
	TestTrue(TEXT("경고 울음 · 방범 반경"), Siren->Watch.WarnRadius > 0.f && Siren->Watch.GuardRadius > 0.f);
	TestTrue(TEXT("방범 일 적성"), Siren->WorkTags.HasTagExact(GrimCreatureTags::Creature_Work_Guard));
	TestEqual(TEXT("경계(먼저 덤비지 않음)"), Siren->Temperament, EGrimCreatureTemperament::Docile);
	TestTrue(TEXT("4서클 벤투스"), Siren->TamingCircle == 4 && Siren->PreferredPactElement == GrimTags::Element_Wind.GetTag());
	TestTrue(TEXT("꼬리(몸 뒤쪽 부위)가 있다"), Siren->BodyParts.ContainsByPredicate([](const FGrimCreatureBodyPart& P) { return P.Location.X < -150.f; }));

	// Q203 검은 개
	TestTrue(TEXT("검은 개 빛을 피함"), BlackDog->bAvoidsLight);
	TestTrue(TEXT("피하는 반경 = 등잔 불빛 9 m"), FMath::IsNearlyEqual(Settings->AI.LightAvoidRadius, 900.f));

	// 다른 종은 새 행동이 꺼져 있다
	for (const FName Id : { FName(TEXT("Jackalope")), FName(TEXT("Kelpie")), FName(TEXT("BlackDog")) })
	{
		const UGrimCreatureSpecies* Other = Settings->FindSpecies(Id);
		TestTrue(Id.ToString() + TEXT(": 묻힘 · 유영 · 노래 없음"), Other && !Other->Burrow.bEnabled && !Other->Hover.bEnabled && !Other->Song.bEnabled && Other->DryCapScale >= 1.f);
	}

	// 아이템 표
	FString Items;
	FFileHelper::LoadFileToString(Items, *FPaths::Combine(FPaths::ProjectContentDir(), TEXT("Grimoire/Data/Items.csv")));
	for (const TCHAR* Id : { TEXT("MandrakeRoot,"), TEXT("MandrakeLeaf,"), TEXT("SirenScale,") })
	{
		TestTrue(FString(TEXT("아이템 ")) + Id, Items.Contains(FString(TEXT("\n")) + Id));
	}

	// 소리(말소리 없음 — 비명 · 노래 · 울음)
	TestNotNull(TEXT("비명 소리"), Settings->Behavior.ScreamSound.LoadSynchronous());
	TestNotNull(TEXT("노래 소리"), Settings->Behavior.SongSound.LoadSynchronous());
	TestNotNull(TEXT("울음 소리"), Settings->Behavior.CrySound.LoadSynchronous());
	TestTrue(TEXT("귀 막음 태그"), Settings->Behavior.EarsCoveredTag == GrimCreatureTags::State_EarsCovered.GetTag());

	// 기절은 시전 · 주먹질을 막는다
	TestTrue(TEXT("CastBlockingTags 에 Status.Stunned"), UGrimSpellbookSettings::Get()->CastBlockingTags.Contains(FName(TEXT("Status.Stunned"))));

	// 런타임 서식 구역 표(맵을 고치지 않고 놓는다)
	TArray<FName> Names;
	TArray<FGrimCreatureHabitatRow> Rows;
	TArray<FString> Problems;
	TestTrue(TEXT("서식 구역 표를 읽는다"), UGrimEcosystemSubsystem::LoadHabitatsFromCSV(FPaths::Combine(FPaths::ProjectContentDir(), Settings->HabitatsCSV), Names, Rows, Problems));
	TestEqual(TEXT("표 문제 없음"), Problems.Num(), 0);
	int32 MandrakeRows = 0;
	int32 SirenRows = 0;
	for (const FGrimCreatureHabitatRow& Row : Rows)
	{
		TestNotNull(Row.Species.ToString() + TEXT(": 설정에 있는 종"), Settings->FindSpecies(Row.Species));
		TestTrue(TEXT("구역 크기 · 상한"), Row.Extent.X > 0.f && Row.Extent.Y > 0.f && Row.MaxCount > 0);
		MandrakeRows += Row.Species == TEXT("Mandrake") && Row.Map == TEXT("L_OpenBeta") ? 1 : 0;
		SirenRows += Row.Species == TEXT("Siren") && Row.Map == TEXT("L_OpenBeta") ? 1 : 0;
	}
	TestTrue(TEXT("오픈 베타에 맨드레이크 · 세이렌 구역"), MandrakeRows >= 1 && SirenRows >= 1);
	return true;
}

// 맨드레이크: 묻힌 채 나타남 → 맞으면 튀어나와 비명(둘레 생물 기절) → 끝나면 일어남 → 다시 묻힘
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCreatureBehaviorMandrakeTest, "Grimoire.Creatures.Behavior.Mandrake", BehaviorTestFlags)
bool FGrimCreatureBehaviorMandrakeTest::RunTest(const FString& Parameters)
{
	FBehaviorWorld TestWorld;
	TestWorld.SpawnFloor();
	AGrimCreature* Mandrake = TestWorld.Spawn(TEXT("Mandrake"), 101, FVector(0.f, 0.f, 0.f));
	AGrimCreature* Near = TestWorld.Spawn(TEXT("Jackalope"), 102, FVector(250.f, 0.f, 0.f));
	AGrimCreature* Far = TestWorld.Spawn(TEXT("Jackalope"), 103, FVector(900.f, 0.f, 0.f));
	FBehaviorWorld::Freeze(Near);
	FBehaviorWorld::Freeze(Far);
	if (!TestNotNull(TEXT("맨드레이크"), Mandrake) || !TestNotNull(TEXT("가까운 재칼로프"), Near) || !TestNotNull(TEXT("먼 재칼로프"), Far))
	{
		return false;
	}
	TestTrue(TEXT("야생은 묻힌 채 나타난다"), Mandrake->IsBuried());
	TestTrue(TEXT("묻혀도 조준된다(잎 다발)"), Mandrake->CanBeTargetedBy(nullptr));
	TestWorld.Advance(0.5f);
	TestTrue(TEXT("위협이 없어도 그대로 묻힘"), Mandrake->IsBuried());

	Mandrake->ApplyDebugDamage(1.f, GrimTags::Element_Fire, nullptr);
	TestEqual(TEXT("맞으면 튀어나온다"), Mandrake->GetAIState(), EGrimCreatureAIState::Emerging);
	TestTrue(TEXT("튀어나오는 중"), Mandrake->IsEmergingServer());
	TestEqual(TEXT("비명이 4 m 안 생물 하나를 기절시킴"), Mandrake->GetLastSoundHits(), 1);
	TestTrue(TEXT("가까운 재칼로프 기절"), Near->IsStunnedServer() && Near->GetAIState() == EGrimCreatureAIState::Stunned);
	TestFalse(TEXT("먼 재칼로프는 멀쩡"), Far->IsStunnedServer());

	TestWorld.Advance(1.0f);
	TestFalse(TEXT("0.6초 뒤 다 나왔다"), Mandrake->IsEmergingServer() || Mandrake->IsBuried());
	TestTrue(TEXT("기절은 아직(2초)"), Near->IsStunnedServer());
	TestWorld.Advance(1.2f);
	TestFalse(TEXT("2초 뒤 기절이 풀린다"), Near->IsStunnedServer());

	// 다시 묻힘 — 조용한 시간은 판단 시험(ShouldRebury)이 보고, 여기서는 묻히는 동작 자체
	Mandrake->Rebury();
	TestTrue(TEXT("다시 묻힘"), Mandrake->IsBuried());
	Mandrake->ApplyDebugDamage(1.f, GrimTags::Element_Fire, nullptr);
	TestEqual(TEXT("또 맞으면 또 비명"), Mandrake->GetAIState(), EGrimCreatureAIState::Emerging);

	// 전투 끝(10초 조용 · 둘레에 위협 없음 — 재칼로프는 겁 많아 위협이 아니다) → 30초 뒤 다시 묻힘(Q301 · Q312)
	const double HitAt = TestWorld.World->GetTimeSeconds();
	TestWorld.Advance(38.f, 0.1f);
	TestFalse(FString::Printf(TEXT("38초 — 아직(10 + 30초 전) 상태 %d"), static_cast<int32>(Mandrake->GetAIState())), Mandrake->IsBuried());
	TestWorld.Advance(3.5f, 0.1f);
	TestTrue(FString::Printf(TEXT("맞은 지 %.1f초 — 전투 끝 + 30초 → 다시 묻힘"), TestWorld.World->GetTimeSeconds() - HitAt), Mandrake->IsBuried());
	return true;
}

// 혼란(Q302): 노래 효과 = Status.Confused + 걸음 배율 + 비틀거림 씨드(효과 스펙) — 같은 씨드에서 같은 흔들림, 시간이 끝나면 풀림
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCreatureBehaviorConfuseTest, "Grimoire.Creatures.Behavior.Confuse", BehaviorTestFlags)
bool FGrimCreatureBehaviorConfuseTest::RunTest(const FString& Parameters)
{
	FBehaviorWorld TestWorld;
	TestWorld.SpawnFloor();
	AGrimCreature* Siren = TestWorld.Spawn(TEXT("Siren"), 501, FVector(0.f, 0.f, 0.f));
	AGrimCreature* Target = TestWorld.Spawn(TEXT("Jackalope"), 502, FVector(300.f, 0.f, 0.f));
	UAbilitySystemComponent* SourceASC = Siren ? UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(Siren) : nullptr;
	UAbilitySystemComponent* TargetASC = Target ? UAbilitySystemGlobals::GetAbilitySystemComponentFromActor(Target) : nullptr;
	if (!TestNotNull(TEXT("세이렌 ASC"), SourceASC) || !TestNotNull(TEXT("표적 ASC"), TargetASC))
	{
		return false;
	}
	FGameplayEffectContextHandle Context = SourceASC->MakeEffectContext();
	Context.AddSourceObject(Siren);
	// 씨드 = 효과 레벨(복제되는 값)
	const FGameplayEffectSpecHandle Spec = SourceASC->MakeOutgoingSpec(UGrimCreatureConfuseEffect::StaticClass(), 777.f, Context);
	if (!TestTrue(TEXT("혼란 스펙"), Spec.IsValid()))
	{
		return false;
	}
	Spec.Data->SetSetByCallerMagnitude(GrimCreatureEffects::DurationName, 3.f);
	Spec.Data->SetSetByCallerMagnitude(GrimCreatureEffects::MoveScaleName, 0.6f);
	SourceASC->ApplyGameplayEffectSpecToTarget(*Spec.Data.Get(), TargetASC);
	TestTrue(TEXT("Status.Confused"), TargetASC->HasMatchingGameplayTag(GrimCreatureTags::Status_Confused));

	TestWorld.Advance(1.f);
	FGrimConfusionInfo Info;
	const double Now = TestWorld.World->GetTimeSeconds();
	TestTrue(TEXT("효과에서 혼란 읽기"), UGrimCreatureStatusFXSubsystem::GetConfusion(TargetASC, Now, Info));
	TestEqual(TEXT("씨드가 효과 레벨에 실린다"), Info.Seed, 777);
	TestEqual(TEXT("흔들림 세기 = 공통 설정"), Info.Stagger, UGrimCreatureSettings::Get()->Behavior.ConfuseStaggerInput, 0.001f);
	TestEqual(TEXT("걸린 뒤 약 1초"), Info.Elapsed, 1.f, 0.15f);
	TestTrue(TEXT("흔들림 = 같은 씨드 · 경과의 계산"), Info.Input.Equals(GrimCreatureMath::CalcStaggerInput(777, Info.Elapsed, UGrimCreatureSettings::Get()->Behavior.ConfuseStaggerPeriod), 0.0001f));

	TestWorld.Advance(2.3f);
	TestFalse(TEXT("3초 뒤 풀림"), TargetASC->HasMatchingGameplayTag(GrimCreatureTags::Status_Confused));
	TestFalse(TEXT("풀리면 읽을 것 없음"), UGrimCreatureStatusFXSubsystem::GetConfusion(TargetASC, TestWorld.World->GetTimeSeconds(), Info));
	return true;
}

// 세이렌: 물 밖에서 떠서(Flying) 뜨는 높이를 지킴 · 노래(방범) 끝에 둘레 적대 생물 붙잡힘 · 맞으면 노래가 끊김 · 울음 수
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCreatureBehaviorSirenTest, "Grimoire.Creatures.Behavior.Siren", BehaviorTestFlags)
bool FGrimCreatureBehaviorSirenTest::RunTest(const FString& Parameters)
{
	FBehaviorWorld TestWorld;
	TestWorld.SpawnFloor();
	AGrimCreature* Siren = TestWorld.Spawn(TEXT("Siren"), 201, FVector(0.f, 0.f, 0.f));
	AGrimCreature* Dog = TestWorld.Spawn(TEXT("BlackDog"), 202, FVector(500.f, 0.f, 0.f));
	AGrimCreature* Hare = TestWorld.Spawn(TEXT("Jackalope"), 203, FVector(-400.f, 0.f, 0.f));
	// 세이렌도 — 야생 세이렌 AI 가 뜨는 높이를 기다리는 3초 동안 배회해 검은 개에서 10 m 넘게 벗어나면 노래가 아무도 못 잡는다.
	// 뜨는 높이(액터 틱) · 노래(StartSong 직접)는 AI 없이 돈다.
	FBehaviorWorld::Freeze(Siren);
	FBehaviorWorld::Freeze(Dog);
	FBehaviorWorld::Freeze(Hare);
	if (!TestNotNull(TEXT("세이렌"), Siren) || !TestNotNull(TEXT("검은 개"), Dog) || !TestNotNull(TEXT("재칼로프"), Hare))
	{
		return false;
	}
	const UGrimCreatureSpecies* Species = Siren->GetSpecies();
	TestEqual(TEXT("물 밖은 Flying"), static_cast<int32>(Siren->GetCharacterMovement()->MovementMode.GetValue()), static_cast<int32>(MOVE_Flying));
	TestWorld.Advance(3.f);
	const float Size = Siren->GetInstance().SizeScale;
	const float Expected = Species->Hover.Height * Size + Species->CapsuleHalfHeight * Size;
	TestEqual(TEXT("바닥 위 뜨는 높이를 지킨다"), static_cast<float>(Siren->GetActorLocation().Z), Expected, 15.f);
	TestEqual(TEXT("떠 있어도 Flying"), static_cast<int32>(Siren->GetCharacterMovement()->MovementMode.GetValue()), static_cast<int32>(MOVE_Flying));

	// 방범 노래: 끝나는 순간 둘레 적대 생물(검은 개)만 붙잡힌다 — 재칼로프(겁 많음)는 그대로
	TestTrue(TEXT("노래 시작"), Siren->StartSong(true));
	TestTrue(TEXT("노래 중"), Siren->IsSingingServer() && Siren->GetAIState() == EGrimCreatureAIState::Sing);
	TestFalse(TEXT("쿨다운 — 두 번 못 부름"), Siren->StartSong(true));
	TestWorld.Advance(Species->Song.SingSeconds + 0.2f);
	TestFalse(TEXT("노래 끝"), Siren->IsSingingServer());
	TestEqual(FString::Printf(TEXT("적대 생물 하나 붙잡힘(세이렌 – 검은 개 %.0f cm, 노래 반경 %.0f cm)"),
		static_cast<float>(FVector::Dist(Siren->GetActorLocation(), Dog->GetActorLocation())), Species->Song.Radius), Siren->GetLastSoundHits(), 1);
	TestTrue(TEXT("검은 개 붙잡힘"), Dog->IsStunnedServer());
	TestFalse(TEXT("재칼로프는 침입자가 아니다"), Hare->IsStunnedServer());

	// 맞으면 노래가 끊긴다(예고 중에 끊을 수 있다)
	AGrimCreature* Siren2 = TestWorld.Spawn(TEXT("Siren"), 204, FVector(0.f, 1500.f, 0.f));
	TestTrue(TEXT("둘째 노래 시작"), Siren2 && Siren2->StartSong(false));
	if (Siren2)
	{
		Siren2->ApplyDebugDamage(1.f, GrimTags::Element_Fire, nullptr);
		TestFalse(TEXT("맞으면 끊김"), Siren2->IsSingingServer());
	}

	// 울음 — 말하지 않고 울음 수만 복제
	const int32 Before = Siren->GetCryCount();
	Siren->Cry();
	TestEqual(TEXT("울음 수 +1"), Siren->GetCryCount(), Before + 1);
	return true;
}

// 검은 개(Q203): 켜진 돌 등잔 빛 안의 상대에게 들어가지 않고 가장자리에서 서성인다 · 등잔이 꺼지면 다가간다
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCreatureBehaviorLampTest, "Grimoire.Creatures.Behavior.LampAvoid", BehaviorTestFlags)
bool FGrimCreatureBehaviorLampTest::RunTest(const FString& Parameters)
{
	FBehaviorWorld TestWorld;
	TestWorld.SpawnFloor();
	const FVector LampAt(0.f, 0.f, 0.f);
	const FTransform LampTransform(LampAt);
	AGrimReactiveProp* Lamp = TestWorld.World->SpawnActorDeferred<AGrimReactiveProp>(AGrimReactiveProp::StaticClass(), LampTransform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	Lamp->SetPropId(TEXT("D04_StoneLamp"));
	Lamp->FinishSpawning(LampTransform);
	FGrimElementalStimulus Fire;
	Fire.Element = GrimTags::Element_Fire;
	Fire.Intensity = 1.f;
	UGrimElementalStatics::ApplyStimulusToActor(Lamp, Fire, nullptr);
	if (!TestTrue(TEXT("등잔이 켜졌다"), Lamp->GetElementalState()->HasState(GrimTags::State_Burning)))
	{
		return false;
	}
	// 등잔 곁의 표적(빛 안) — 개를 화나게 한 상대
	AGrimCreature* Bait = TestWorld.Spawn(TEXT("Jackalope"), 301, LampAt + FVector(150.f, 0.f, 0.f));
	AGrimCreature* Dog = TestWorld.Spawn(TEXT("BlackDog"), 302, LampAt + FVector(2000.f, 0.f, 0.f));
	if (!TestNotNull(TEXT("미끼"), Bait) || !TestNotNull(TEXT("검은 개"), Dog))
	{
		return false;
	}
	Bait->StunCreature(60.f); // 미끼는 움직이지 않게
	const float LightRadius = UGrimCreatureSettings::Get()->AI.LightAvoidRadius;
	float MinDistance = TNumericLimits<float>::Max();
	bool bSawWary = false;
	for (int32 i = 0; i < 80; ++i)
	{
		Dog->Provoke(Bait);
		TestWorld.Advance(0.1f);
		MinDistance = FMath::Min(MinDistance, static_cast<float>(FVector::Dist2D(Dog->GetActorLocation(), LampAt)));
		bSawWary |= Dog->GetAIState() == EGrimCreatureAIState::Wary;
	}
	TestTrue(TEXT("서성임 상태"), bSawWary);
	TestTrue(FString::Printf(TEXT("빛(%.0fcm) 안으로 들어가지 않았다 — 가장 가까이 %.0fcm"), LightRadius, MinDistance), MinDistance > LightRadius - 60.f);
	TestTrue(TEXT("가장자리까지는 다가온다"), MinDistance < LightRadius + 600.f);

	// 등잔이 꺼지면 다가간다
	Lamp->HandleDawn();
	TestFalse(TEXT("등잔 꺼짐"), Lamp->GetElementalState()->HasState(GrimTags::State_Burning));
	bool bSawFight = false;
	float UnlitMinDistance = TNumericLimits<float>::Max();
	for (int32 i = 0; i < 60; ++i)
	{
		Dog->Provoke(Bait);
		TestWorld.Advance(0.1f);
		bSawFight |= Dog->GetAIState() == EGrimCreatureAIState::Fight;
		UnlitMinDistance = FMath::Min(UnlitMinDistance, static_cast<float>(FVector::Dist2D(Dog->GetActorLocation(), LampAt)));
	}
	TestTrue(TEXT("꺼지면 덤빈다"), bSawFight);
	// 불씨 눈빛(불)이 미끼 · 등잔에 불을 다시 붙이면 개는 또 물러난다(그것도 불빛) — 그래서 가장 가까이 온 거리로 본다
	TestTrue(FString::Printf(TEXT("빛이 없으면 빛 반경 안으로 들어온다 — 가장 가까이 %.0fcm"), UnlitMinDistance), UnlitMinDistance < LightRadius - 100.f);
	return true;
}

// 세이렌 방범(Q211 · Q304): 길들여 「기다리기」로 세우면 둘레 15 m 의 야생 적대 생물을 울음으로 알리고 노래로 붙잡는다 — 겁 많은 생물은 침입자가 아니다
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCreatureBehaviorGuardTest, "Grimoire.Creatures.Behavior.Guard", BehaviorTestFlags)
bool FGrimCreatureBehaviorGuardTest::RunTest(const FString& Parameters)
{
	FBehaviorWorld TestWorld;
	TestWorld.SpawnFloor();
	AGrimCreature* Siren = TestWorld.Spawn(TEXT("Siren"), 401, FVector(0.f, 0.f, 0.f));
	if (!TestNotNull(TEXT("세이렌"), Siren) || !TestNotNull(TEXT("길들이기 컴포넌트"), Siren->GetTaming()))
	{
		return false;
	}
	Siren->GetTaming()->Claim(nullptr, TEXT("TestPlayer"));
	Siren->GetTaming()->SetCommand(EGrimTamedCommand::Wait);
	TestTrue(TEXT("길들임"), Siren->GetInstance().IsTamed());
	AGrimCreature* Hare = TestWorld.Spawn(TEXT("Jackalope"), 402, FVector(600.f, 300.f, 0.f));
	FBehaviorWorld::Freeze(Hare);
	TestWorld.Advance(1.f);
	TestFalse(TEXT("겁 많은 생물만 있으면 노래하지 않는다"), Siren->IsSingingServer());
	const int32 CryBefore = Siren->GetCryCount();

	AGrimCreature* Dog = TestWorld.Spawn(TEXT("BlackDog"), 403, FVector(800.f, 0.f, 0.f));
	FBehaviorWorld::Freeze(Dog);
	if (!TestNotNull(TEXT("검은 개"), Dog) || !TestNotNull(TEXT("재칼로프"), Hare))
	{
		return false;
	}
	bool bSang = false;
	bool bHeld = false;
	for (int32 i = 0; i < 50 && !bHeld; ++i)
	{
		TestWorld.Advance(0.1f);
		bSang |= Siren->IsSingingServer();
		bHeld |= Dog->IsStunnedServer();
	}
	TestTrue(TEXT("침입자를 울음으로 알림"), Siren->GetCryCount() > CryBefore);
	TestTrue(TEXT("방범 노래"), bSang);
	TestTrue(TEXT("침입자(검은 개) 붙잡힘"), bHeld);
	TestFalse(TEXT("재칼로프는 그대로"), Hare->IsStunnedServer());
	return true;
}

// 방범 대상(Q304): 집이 거점 안이면 거점 영역(BaseRadius) 전체를 지킨다(15 m 밖이어도) · 침입자 태그(나중의 약탈자 NPC) · 주인을 때린 상대 기록
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCreatureBehaviorGuardBaseTest, "Grimoire.Creatures.Behavior.GuardBase", BehaviorTestFlags)
bool FGrimCreatureBehaviorGuardBaseTest::RunTest(const FString& Parameters)
{
	// (가) 거점 영역
	{
		FBehaviorWorld TestWorld;
		TestWorld.SpawnFloor();
		AGrimBaseCore* Core = TestWorld.World->SpawnActor<AGrimBaseCore>(FVector(0.f, 0.f, 0.f), FRotator::ZeroRotator);
		AGrimCreature* Siren = TestWorld.Spawn(TEXT("Siren"), 601, FVector(0.f, 0.f, 0.f));
		if (!TestNotNull(TEXT("거점 핵"), Core) || !TestNotNull(TEXT("세이렌"), Siren) || !Siren->GetTaming())
		{
			return false;
		}
		Siren->GetTaming()->Claim(nullptr, TEXT("TestPlayer"));
		Siren->GetTaming()->SetCommand(EGrimTamedCommand::Wait);
		const float BaseRadius = UGrimBaseSettings::Get()->BaseRadius;
		const float GuardRadius = Siren->GetSpecies()->Watch.GuardRadius;
		const float DogAt = FMath::Min(BaseRadius - 300.f, GuardRadius + 600.f);
		if (!TestTrue(FString::Printf(TEXT("거점 반경(%.0f)이 방범 반경(%.0f)보다 넓다"), BaseRadius, GuardRadius), DogAt > GuardRadius + 100.f))
		{
			return false;
		}
		TestWorld.Advance(0.5f);
		const int32 CryBefore = Siren->GetCryCount();
		AGrimCreature* Dog = TestWorld.Spawn(TEXT("BlackDog"), 602, FVector(DogAt, 0.f, 0.f));
		FBehaviorWorld::Freeze(Dog);
		bool bReacted = false;
		for (int32 i = 0; i < 20 && !bReacted; ++i)
		{
			TestWorld.Advance(0.1f);
			bReacted = Siren->GetCryCount() > CryBefore;
		}
		TestTrue(FString::Printf(TEXT("거점 안 %.0f cm(방범 반경 밖)의 검은 개를 알린다"), DogAt), Dog && bReacted);
	}
	// (나) 침입자 태그 — 생물이 아닌 폰(나중의 약탈자 NPC)
	{
		FBehaviorWorld TestWorld;
		TestWorld.SpawnFloor();
		AGrimCreature* Siren = TestWorld.Spawn(TEXT("Siren"), 611, FVector(0.f, 0.f, 0.f));
		if (!TestNotNull(TEXT("세이렌"), Siren) || !Siren->GetTaming())
		{
			return false;
		}
		Siren->GetTaming()->Claim(nullptr, TEXT("TestPlayer"));
		Siren->GetTaming()->SetCommand(EGrimTamedCommand::Wait);
		TestWorld.Advance(0.5f);
		const int32 CryBefore = Siren->GetCryCount();
		ADefaultPawn* Plain = TestWorld.World->SpawnActor<ADefaultPawn>(FVector(600.f, 0.f, 100.f), FRotator::ZeroRotator);
		TestWorld.Advance(0.6f);
		TestEqual(TEXT("태그 없는 폰은 침입자가 아니다"), Siren->GetCryCount(), CryBefore);
		if (Plain)
		{
			Plain->Tags.Add(GrimCreatureTags::Faction_Intruder.GetTag().GetTagName());
		}
		bool bReacted = false;
		for (int32 i = 0; i < 10 && !bReacted; ++i)
		{
			TestWorld.Advance(0.1f);
			bReacted = Siren->GetCryCount() > CryBefore;
		}
		TestTrue(TEXT("Faction.Intruder 태그 폰을 알린다"), bReacted);
	}
	// (다) 주인을 때린 상대 기록 — 플레이어가 때린 것은 적지 않음 · 기억 시간
	{
		FBehaviorWorld TestWorld;
		AActor* Holder = TestWorld.World->SpawnActor<AActor>();
		UGrimTamerComponent* Tamer = Holder ? NewObject<UGrimTamerComponent>(Holder) : nullptr;
		AGrimCreature* Dog = TestWorld.Spawn(TEXT("BlackDog"), 621, FVector(500.f, 0.f, 0.f));
		if (!TestNotNull(TEXT("길들이기 컴포넌트"), Tamer) || !TestNotNull(TEXT("검은 개"), Dog))
		{
			return false;
		}
		Tamer->RegisterComponent();
		FVector Where;
		TestNull(TEXT("처음엔 없음"), Tamer->GetRecentAttacker(10.f, Where));
		Tamer->NoteOwnerHurtBy(Dog, FVector(10.f, 20.f, 0.f));
		TestTrue(TEXT("때린 상대 · 자리"), Tamer->GetRecentAttacker(10.f, Where) == Dog && Where.Equals(FVector(10.f, 20.f, 0.f)));
		TestWorld.Advance(10.5f, 0.25f);
		TestNull(TEXT("10초 지나면 잊는다"), Tamer->GetRecentAttacker(10.f, Where));
	}
	return true;
}

#endif

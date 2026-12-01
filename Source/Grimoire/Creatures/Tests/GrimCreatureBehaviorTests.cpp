#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 종 행동 — 맨드레이크(묻힘 · 비명) · 세이렌(공중 유영 · 노래 · 울음) · 검은 개(켜진 등잔 피하기). docs/spec/creature-behaviors · docs/qa/creatures.md QA-CRE-04x.

#include "Creatures/GrimCreature.h"
#include "Creatures/GrimCreatureAIController.h"
#include "Creatures/GrimCreatureMath.h"
#include "Creatures/GrimCreatureSettings.h"
#include "Creatures/GrimCreatureSpecies.h"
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
#include "GameFramework/WorldSettings.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Sound/SoundBase.h"

namespace GrimCreatureBehaviorTest // 유니티 빌드 이름 충돌 방지
{
	constexpr EAutomationTestFlags BehaviorTestFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter; // 이름이 Flags 면 아래 using namespace 가 유니티 빌드의 다음 파일까지 새어 엔진 헤더의 매개변수 Flags 를 가린다(C4459)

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
	TestEqual(TEXT("이끌림 3초"), CalcLureSeconds(3.f, false, 1.5f), 3.f);
	TestEqual(TEXT("젖으면 1.5배"), CalcLureSeconds(3.f, true, 1.5f), 4.5f);
	TestTrue(TEXT("싸움 · 쿨다운 끝 · 가까움 → 노래"), ShouldStartSong(true, true, EGrimCreatureAIState::Fight, 500.f, 900.f));
	TestFalse(TEXT("쿨다운 중"), ShouldStartSong(true, false, EGrimCreatureAIState::Fight, 500.f, 900.f));
	TestFalse(TEXT("멀다"), ShouldStartSong(true, true, EGrimCreatureAIState::Fight, 1000.f, 900.f));
	TestFalse(TEXT("싸움이 아니다"), ShouldStartSong(true, true, EGrimCreatureAIState::Wary, 500.f, 900.f));
	TestFalse(TEXT("노래 종이 아니다"), ShouldStartSong(false, true, EGrimCreatureAIState::Fight, 500.f, 900.f));
	TestTrue(TEXT("비명 4 m 안"), IsAffectedBySound(390.f, 400.f, false));
	TestFalse(TEXT("비명 4 m 밖"), IsAffectedBySound(410.f, 400.f, false));
	TestFalse(TEXT("귀 막음이면 안 걸림"), IsAffectedBySound(100.f, 400.f, true));

	// 다시 묻힘(Q301)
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
	TestEqual(TEXT("적대 생물 하나 붙잡힘"), Siren->GetLastSoundHits(), 1);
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
	TestWorld.Advance(1.f);
	TestFalse(TEXT("겁 많은 생물만 있으면 노래하지 않는다"), Siren->IsSingingServer());
	const int32 CryBefore = Siren->GetCryCount();

	AGrimCreature* Dog = TestWorld.Spawn(TEXT("BlackDog"), 403, FVector(800.f, 0.f, 0.f));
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

#endif

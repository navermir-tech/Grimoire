#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// 사냥꾼 야영지(M6 갈래 Q — docs/systems/hunters#camps): 사냥꾼 줄 읽기 · 수 굴림 · 자리 · 펴기 / 접기 / 다시 나옴 판단 · 표(Q438 · Q441 그대로) · 시험 세계에서 폄 · 접음 · 다 잡힘 · 세이브.
#include "Factions/Hunters/GrimHunter.h"
#include "Factions/Hunters/GrimHunterCampDressing.h"
#include "Factions/Hunters/GrimHunterCampSubsystem.h"
#include "Factions/Hunters/GrimHunterCampTypes.h"
#include "Factions/Hunters/GrimHunterSettings.h"
#include "Factions/Hunters/GrimHunterTypes.h"
#include "Items/GrimItemSettings.h"
#include "Quest/GrimQuestWorldEvents.h"
#include "World/Dungeon/GrimDungeonSubsystem.h"
#include "World/Dungeon/GrimDungeonTypes.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/WorldSettings.h"
#include "Serialization/MemoryReader.h"
#include "Serialization/MemoryWriter.h"
#include "Dom/JsonObject.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace GrimHunterCampTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	int32 CountKind(const TArray<FName>& Kinds, const TCHAR* Kind)
	{
		return Kinds.FilterByPredicate([Kind](const FName& K) { return K == FName(Kind); }).Num();
	}

	struct FCampTestWorld
	{
		UWorld* World = nullptr;

		FCampTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimHunterCampTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FCampTestWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}

		/** 땅(큰 판) — 야영지가 땅을 찾아 선다 */
		void AddGround()
		{
			UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
			AStaticMeshActor* Ground = World->SpawnActor<AStaticMeshActor>(FVector(0.f, 0.f, -50.f), FRotator::ZeroRotator);
			Ground->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
			Ground->GetStaticMeshComponent()->SetStaticMesh(Cube);
			Ground->GetStaticMeshComponent()->SetCollisionProfileName(TEXT("BlockAll"));
			Ground->SetActorScale3D(FVector(200.f, 200.f, 1.f));
		}

		int32 CountStanding(FName Tag = NAME_None) const
		{
			int32 Count = 0;
			for (TActorIterator<AGrimHunter> It(World); It; ++It)
			{
				if (!It->IsDown() && !It->IsActorBeingDestroyed() && (Tag.IsNone() || It->ActorHasTag(Tag)))
				{
					++Count;
				}
			}
			return Count;
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimHunterCampsMathTest, "Grimoire.Hunters.Camps.Math", GrimHunterCampTestsLocal::PureFlags)
bool FGrimHunterCampsMathTest::RunTest(const FString& Parameters)
{
	using namespace GrimHunterCampTestsLocal;

	// 사냥꾼 줄 읽기
	TArray<FGrimHunterCampMember> Members;
	TArray<FString> Problems;
	TestTrue(TEXT("줄 읽음"), GrimHunterCampMath::ParseMembers(TEXT("Tracker:3-4 | Butcher:2"), Members, Problems));
	TestEqual(TEXT("두 줄"), Members.Num(), 2);
	TestEqual(TEXT("문제 없음"), Problems.Num(), 0);
	if (Members.Num() == 2)
	{
		TestTrue(TEXT("추적자 3 ~ 4"), Members[0].Kind == FName(TEXT("Tracker")) && Members[0].Min == 3 && Members[0].Max == 4);
		TestTrue(TEXT("도살자 2"), Members[1].Kind == FName(TEXT("Butcher")) && Members[1].Min == 2 && Members[1].Max == 2);
	}
	TArray<FGrimHunterCampMember> Bad;
	Problems.Reset();
	TestFalse(TEXT("못 읽는 줄"), GrimHunterCampMath::ParseMembers(TEXT("Tracker:x|Butcher:0"), Bad, Problems));
	TestEqual(TEXT("못 읽은 조각 둘"), Problems.Num(), 2);
	Problems.Reset();
	TArray<FGrimHunterCampMember> Bare;
	TestTrue(TEXT("수 없으면 하나"), GrimHunterCampMath::ParseMembers(TEXT("Officer"), Bare, Problems) && Bare.Num() == 1 && Bare[0].Min == 1);

	// 수 굴림: 중형은 5 ~ 6(추적자 3 ~ 4 + 도살자 2), 둘 다 나와야
	FRandomStream Rng(7);
	TSet<int32> Totals;
	for (int32 Roll = 0; Roll < 200; ++Roll)
	{
		const TArray<FName> Kinds = GrimHunterCampMath::RollMembers(Members, Rng);
		Totals.Add(Kinds.Num());
		if (CountKind(Kinds, TEXT("Butcher")) != 2 || CountKind(Kinds, TEXT("Tracker")) < 3 || CountKind(Kinds, TEXT("Tracker")) > 4)
		{
			AddError(FString::Printf(TEXT("중형 굴림이 표 밖: %d"), Kinds.Num()));
			break;
		}
	}
	TestTrue(TEXT("중형 5 · 6 둘 다 나옴"), Totals.Contains(5) && Totals.Contains(6) && Totals.Num() == 2);
	TArray<FGrimHunterCampMember> Large;
	GrimHunterCampMath::ParseMembers(TEXT("Officer:1|Tracker:2|Butcher:2"), Large, Problems);
	const TArray<FName> LargeKinds = GrimHunterCampMath::RollMembers(Large, Rng);
	TestEqual(TEXT("대형 다섯"), LargeKinds.Num(), 5);
	TestTrue(TEXT("대장이 첫째(가운데)"), LargeKinds.Num() > 0 && LargeKinds[0] == FName(TEXT("Officer")));

	// 자리: 첫째는 가운데 가까이, 나머지는 반지름의 0.6 ~ 1.0
	for (int32 Index = 0; Index < 6; ++Index)
	{
		const float Distance = GrimHunterCampMath::SpotOffset(Index, 6, 1000.f, Rng).Size();
		if (Index == 0)
		{
			TestTrue(TEXT("첫째 가운데 곁"), Distance <= 251.f);
		}
		else
		{
			TestTrue(FString::Printf(TEXT("%d 번째 고리 위(%.0f)"), Index, Distance), Distance >= 599.f && Distance <= 1001.f);
		}
	}
	TestTrue(TEXT("혼자면 가운데"), GrimHunterCampMath::SpotOffset(0, 1, 1000.f, Rng).IsNearlyZero());

	// 판단: 펴기 · 접기(경계 깜박임 없음) · 다 잡힘 · 다시 나옴(시간 · 퀘스트)
	FGrimHunterCampState State;
	const float Unfold = 7000.f, Fold = 9000.f;
	TestEqual(TEXT("멀면 그대로"), GrimHunterCampMath::Decide(State, 0.0, 1.f, 8000.f, Unfold, Fold, false), EGrimHunterCampAction::None);
	TestEqual(TEXT("가까우면 폄"), GrimHunterCampMath::Decide(State, 0.0, 1.f, 6900.f, Unfold, Fold, false), EGrimHunterCampAction::Unfold);
	TestEqual(TEXT("아무도 없으면 그대로"), GrimHunterCampMath::Decide(State, 0.0, 1.f, TNumericLimits<float>::Max(), Unfold, Fold, false), EGrimHunterCampAction::None);
	State.bUnfolded = true;
	TestEqual(TEXT("펼친 채 사이 거리는 그대로"), GrimHunterCampMath::Decide(State, 0.0, 1.f, 8000.f, Unfold, Fold, false), EGrimHunterCampAction::None);
	TestEqual(TEXT("모두 멀면 접음"), GrimHunterCampMath::Decide(State, 0.0, 1.f, 9100.f, Unfold, Fold, false), EGrimHunterCampAction::Fold);
	State.bUnfolded = false;
	State.ClearedAtDays = 3.25;
	TestTrue(TEXT("잡힘"), State.IsCleared());
	TestEqual(TEXT("하루 전엔 안 나옴(가까워도)"), GrimHunterCampMath::Decide(State, 4.0, 1.f, 100.f, Unfold, Fold, false), EGrimHunterCampAction::None);
	TestEqual(TEXT("하루 뒤 다시"), GrimHunterCampMath::Decide(State, 4.25, 1.f, 100000.f, Unfold, Fold, false), EGrimHunterCampAction::Respawn);
	TestEqual(TEXT("퀘스트가 기다리면 바로"), GrimHunterCampMath::Decide(State, 3.3, 1.f, 100.f, Unfold, Fold, true), EGrimHunterCampAction::Respawn);

	TestEqual(TEXT("이벤트 이름"), GrimHunterCampMath::MakeEventName(TEXT("HunterCamp.Cleared."), TEXT("EastBank")), FName(TEXT("HunterCamp.Cleared.EastBank")));

	// 표 검사
	TArray<FGrimHunterCampDef> Defs;
	Problems.Reset();
	const FString CSV = TEXT("Name,Map,Hunters,Radius,UnfoldRadius,FoldRadius\n")
		TEXT("Good,L_Test,Tracker:2,700,0,0\n")
		TEXT("NoMap,,Tracker:2,700,0,0\n")
		TEXT("Flicker,L_Test,Tracker:2,700,8000,8000\n")
		TEXT("Unknown,L_Test,Wizard:1,700,0,0\n");
	TestTrue(TEXT("CSV 읽음"), GrimHunterCampMath::LoadFromCSV(CSV, Defs, Problems));
	TestEqual(TEXT("넷"), Defs.Num(), 4);
	Problems.Reset();
	GrimHunterCampMath::Validate(Defs, [](FName Kind) { return Kind == FName(TEXT("Tracker")); }, Unfold, Fold, Problems);
	TestEqual(TEXT("문제 셋(맵 · 깜박임 · 모르는 종류)"), Problems.Num(), 3);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimHunterCampsDataTest, "Grimoire.Hunters.Camps.Data", GrimHunterCampTestsLocal::WorldFlags)
bool FGrimHunterCampsDataTest::RunTest(const FString& Parameters)
{
	using namespace GrimHunterCampTestsLocal;
	UGrimHunterSettings::ReloadCatalog();
	const UGrimHunterSettings* Settings = UGrimHunterSettings::Get();
	FString CSV;
	if (!TestTrue(TEXT("HunterCamps.csv 열림"), UGrimItemSettings::LoadContentFile(Settings->CampsCSV, CSV)))
	{
		return false;
	}
	TArray<FGrimHunterCampDef> Defs;
	TArray<FString> Problems;
	GrimHunterCampMath::LoadFromCSV(CSV, Defs, Problems);
	GrimHunterCampMath::Validate(Defs, [](FName Kind) { return UGrimHunterSettings::GetCatalog().FindHunter(Kind) != nullptr; },
		Settings->CampUnfoldRadius, Settings->CampFoldRadius, Problems);
	for (const FString& Problem : Problems)
	{
		AddError(Problem);
	}
	TestTrue(TEXT("접는 거리 > 펴는 거리(설정)"), Settings->CampFoldRadius > Settings->CampUnfoldRadius);

	// 1 지역(오픈 베타 맵) 셋 — 크기마다 사냥꾼 줄은 사용자 답(Q438 · Q441) 그대로
	TMap<FName, const FGrimHunterCampDef*> BySize;
	for (const FGrimHunterCampDef& Def : Defs)
	{
		if (Def.Row.Map == TEXT("L_OpenBeta"))
		{
			BySize.Add(Def.Row.Size, &Def);
		}
	}
	TestEqual(TEXT("오픈 베타 맵 야영지 셋"), Defs.FilterByPredicate([](const FGrimHunterCampDef& D) { return D.Row.Map == TEXT("L_OpenBeta"); }).Num(), 3);
	auto Range = [](const FGrimHunterCampDef* Def, const TCHAR* Kind, int32& OutMin, int32& OutMax)
	{
		OutMin = OutMax = 0;
		for (const FGrimHunterCampMember& Member : Def->Members)
		{
			if (Member.Kind == FName(Kind))
			{
				OutMin += Member.Min;
				OutMax += Member.Max;
			}
		}
	};
	int32 Min = 0, Max = 0;
	const FGrimHunterCampDef* const* Small = BySize.Find(TEXT("Small"));
	const FGrimHunterCampDef* const* Medium = BySize.Find(TEXT("Medium"));
	const FGrimHunterCampDef* const* Large = BySize.Find(TEXT("Large"));
	if (TestNotNull(TEXT("소형"), Small))
	{
		Range(*Small, TEXT("Tracker"), Min, Max); TestTrue(TEXT("소형 추적자 2"), Min == 2 && Max == 2);
		Range(*Small, TEXT("Butcher"), Min, Max); TestTrue(TEXT("소형 도살자 1"), Min == 1 && Max == 1);
		TestEqual(TEXT("소형 둘 종류"), (*Small)->Members.Num(), 2);
	}
	if (TestNotNull(TEXT("중형"), Medium))
	{
		Range(*Medium, TEXT("Tracker"), Min, Max); TestTrue(TEXT("중형 추적자 3 ~ 4"), Min == 3 && Max == 4);
		Range(*Medium, TEXT("Butcher"), Min, Max); TestTrue(TEXT("중형 도살자 2"), Min == 2 && Max == 2);
		TestEqual(TEXT("중형 둘 종류"), (*Medium)->Members.Num(), 2);
	}
	if (TestNotNull(TEXT("대형"), Large))
	{
		Range(*Large, TEXT("Officer"), Min, Max); TestTrue(TEXT("대형 대장 1"), Min == 1 && Max == 1);
		Range(*Large, TEXT("Tracker"), Min, Max); TestTrue(TEXT("대형 추적자 2"), Min == 2 && Max == 2);
		Range(*Large, TEXT("Butcher"), Min, Max); TestTrue(TEXT("대형 도살자 2"), Min == 2 && Max == 2);
		const FGrimHunterDef* Officer = UGrimHunterSettings::GetCatalog().FindHunter(TEXT("Officer"));
		TestTrue(TEXT("대장이 둘을 불러 일곱(Q441)"), Officer && Officer->MinionCount == 2);
		// 가장 큰 야영지는 유적 입구 곁
		const TMap<FName, FGrimDungeonRow> Dungeons = UGrimDungeonSubsystem::LoadDungeons();
		if (const FGrimDungeonRow* Ruin = Dungeons.Find(TEXT("OldRuin")))
		{
			const float Gap = FVector::Dist2D(Ruin->Entrance, (*Large)->Row.Center) / 100.f;
			TestTrue(FString::Printf(TEXT("대형은 유적 입구 곁(%.0f m ≤ 150)"), Gap), Gap <= 150.f);
		}
		else
		{
			AddError(TEXT("Dungeons.csv 에 OldRuin 이 없다"));
		}
	}
	// 새로 시작한 사람이 탑 앞에서 공격받지 않게(QA-HUN-011): 탑(0, 0)에서 300 m + 펴는 거리 밖
	for (const FGrimHunterCampDef& Def : Defs)
	{
		if (Def.Row.Map != TEXT("L_OpenBeta"))
		{
			continue;
		}
		const float Unfold = Def.Row.UnfoldRadius > 0.f ? Def.Row.UnfoldRadius : Settings->CampUnfoldRadius;
		const float FromTower = Def.Row.Center.Size2D();
		TestTrue(FString::Printf(TEXT("%s 탑에서 %.0f m — 300 m + 펴는 거리 밖"), *Def.Id.ToString(), FromTower / 100.f), FromTower - Unfold >= 30000.f);
		TestEqual(FString::Printf(TEXT("%s 다 잡고 하루 뒤 다시"), *Def.Id.ToString()), Def.Row.RespawnDays, 1.f);
	}
	// 길에서 들키지 않게(QA-HUN-016): 길 가운데가 「퍼짐(야영지 반지름 · 순찰 반경 중 큰 것) + 그 야영지 사냥꾼 가운데 가장 큰 시야 + 10 m」 밖.
	// 길은 지형 레이아웃(Scripts/Terrain/openbeta_layout.json 의 Paths, 지도 m — 월드 X = (v − 380)·100, Y = (u − 1000)·100)
	FString LayoutText;
	if (!FFileHelper::LoadFileToString(LayoutText, *FPaths::Combine(FPaths::ProjectDir(), TEXT("Scripts/Terrain/openbeta_layout.json"))))
	{
		AddError(TEXT("openbeta_layout.json 을 못 읽음"));
		return true;
	}
	TSharedPtr<FJsonObject> Layout;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(LayoutText);
	const TArray<TSharedPtr<FJsonValue>>* Paths = nullptr;
	if (!FJsonSerializer::Deserialize(Reader, Layout) || !Layout.IsValid() || !Layout->TryGetArrayField(TEXT("Paths"), Paths) || Paths->Num() == 0)
	{
		AddError(TEXT("레이아웃에 길(Paths)이 없음"));
		return true;
	}
	TArray<TPair<FString, TArray<FVector2D>>> Roads;
	for (const TSharedPtr<FJsonValue>& Value : *Paths)
	{
		const TSharedPtr<FJsonObject> Road = Value->AsObject();
		const TArray<TSharedPtr<FJsonValue>>* Points = nullptr;
		if (!Road.IsValid() || !Road->TryGetArrayField(TEXT("Points"), Points))
		{
			continue;
		}
		TPair<FString, TArray<FVector2D>>& Entry = Roads.AddDefaulted_GetRef();
		Road->TryGetStringField(TEXT("Name"), Entry.Key);
		for (const TSharedPtr<FJsonValue>& PointValue : *Points)
		{
			const TSharedPtr<FJsonObject> Point = PointValue->AsObject();
			const double U = Point->GetNumberField(TEXT("X"));
			const double V = Point->GetNumberField(TEXT("Y"));
			Entry.Value.Add(FVector2D((V - 380.0) * 100.0, (U - 1000.0) * 100.0));
		}
	}
	const FGrimHunterCatalog& Catalog = UGrimHunterSettings::GetCatalog();
	for (const FGrimHunterCampDef& Def : Defs)
	{
		if (Def.Row.Map != TEXT("L_OpenBeta"))
		{
			continue;
		}
		float Spread = Def.Row.Radius;
		float Sight = 0.f;
		for (const FGrimHunterCampMember& Member : Def.Members)
		{
			if (const FGrimHunterDef* Hunter = Catalog.FindHunter(Member.Kind))
			{
				Spread = FMath::Max(Spread, Hunter->PatrolRadius);
				Sight = FMath::Max(Sight, Hunter->SightRadius);
			}
		}
		const FVector2D Center(Def.Row.Center.X, Def.Row.Center.Y);
		float Nearest = TNumericLimits<float>::Max();
		FString NearestRoad;
		for (const TPair<FString, TArray<FVector2D>>& Road : Roads)
		{
			for (int32 Index = 0; Index + 1 < Road.Value.Num(); ++Index)
			{
				const FVector2D Closest = FMath::ClosestPointOnSegment2D(Center, Road.Value[Index], Road.Value[Index + 1]);
				const float Gap = FVector2D::Distance(Center, Closest);
				if (Gap < Nearest)
				{
					Nearest = Gap;
					NearestRoad = Road.Key;
				}
			}
		}
		const float Need = Spread + Sight + 1000.f;
		TestTrue(FString::Printf(TEXT("%s 가장 가까운 길 %s %.0f m ≥ 퍼짐 %.0f + 시야 %.0f + 10 m"), *Def.Id.ToString(), *NearestRoad, Nearest / 100.f, Spread / 100.f, Sight / 100.f), Nearest >= Need);
	}
	// 꾸밈 표(길에서 보이는 단서): 에셋이 모두 읽히고, 크기마다 천막(막는 메시) · 연기(나이아가라) · 불빛이 있다
	FString DressingCSV;
	if (!TestTrue(TEXT("꾸밈 표를 읽음"), UGrimItemSettings::LoadContentFile(Settings->CampDressingCSV, DressingCSV)))
	{
		return true;
	}
	TArray<FGrimHunterCampDressingRow> Dressing;
	TArray<FString> DressingProblems;
	GrimHunterCampDressingMath::LoadFromCSV(DressingCSV, Dressing, DressingProblems);
	for (const FString& Problem : DressingProblems)
	{
		AddError(FString::Printf(TEXT("꾸밈 표: %s"), *Problem));
	}
	for (const FGrimHunterCampDressingRow& Row : Dressing)
	{
		if (Row.Kind != EGrimHunterCampDressingKind::Light)
		{
			TestNotNull(FString::Printf(TEXT("꾸밈 에셋 %s"), *Row.Asset.ToString()), Row.Asset.TryLoad());
		}
		// 팩 NS_Fire 는 그려지지 않을 때가 있어 쓰지 않는다 — 불꽃은 Kind Flame(M_Grim_Flame, 메인 12-11). 되돌아가지 않게
		TestFalse(FString::Printf(TEXT("꾸밈 줄에 NS_Fire 없음(%s)"), *Row.Note.Left(12)), Row.Asset.ToString().Contains(TEXT("NS_Fire")));
		if (Row.Kind == EGrimHunterCampDressingKind::Flame)
		{
			TestTrue(TEXT("불꽃 줄은 M_Grim_Flame"), Row.Asset.ToString().Contains(TEXT("M_Grim_Flame")));
			TestTrue(TEXT("불꽃 높이 · 폭 > 0"), Row.Height > 0.f && Row.Value > 0.f);
		}
		// 성능 규칙 23 — 작은 불빛(반경 10 m 아래)은 30 m 안에서 끈다
		if (Row.Kind == EGrimHunterCampDressingKind::Light && Row.Height > 0.f && Row.Height < 1000.f)
		{
			TestTrue(FString::Printf(TEXT("작은 불빛 %s 끄는 거리 0 < Far ≤ 30 m"), *Row.Note.Left(12)), Row.Far > 0.f && Row.Far <= 3000.f);
		}
		// 성능 규칙 23 예외(메인 12-11) — 길에서 보이는 단서 불빛(반경 10 m 이상)은 150 m 안에서 끈다(그림자는 코드가 늘 끈다), 반경은 15 m 까지
		if (Row.Kind == EGrimHunterCampDressingKind::Light && Row.Height >= 1000.f)
		{
			TestTrue(FString::Printf(TEXT("단서 불빛 %s 0 < Far ≤ 150 m · 반경 ≤ 15 m"), *Row.Note.Left(12)), Row.Far > 0.f && Row.Far <= 15000.f && Row.Height <= 1500.f);
		}
	}
	// 야영지마다 멀리 보이는 단서 불빛은 둘까지(모닥불 하나 + 화톳불대 하나)
	for (const FGrimHunterCampDef& Def : Defs)
	{
		int32 FarLights = 0;
		for (const FGrimHunterCampDressingRow& Row : Dressing)
		{
			FarLights += (Row.Kind == EGrimHunterCampDressingKind::Light && Row.Height >= 1000.f && GrimHunterCampDressingMath::Applies(Row, Def.Row.Size, Def.Id)) ? 1 : 0;
		}
		TestTrue(FString::Printf(TEXT("%s 멀리 보이는 불빛 %d ≤ 2"), *Def.Id.ToString(), FarLights), FarLights <= 2);
	}
	for (const TCHAR* Size : { TEXT("Small"), TEXT("Medium"), TEXT("Large") })
	{
		int32 Blocks = 0, Fx = 0, Flames = 0, Lights = 0;
		for (const FGrimHunterCampDressingRow& Row : Dressing)
		{
			if (GrimHunterCampDressingMath::Applies(Row, FName(Size)))
			{
				Blocks += (Row.Kind == EGrimHunterCampDressingKind::Mesh && Row.bBlock) ? 1 : 0;
				Fx += Row.Kind == EGrimHunterCampDressingKind::Fx ? 1 : 0;
				Flames += Row.Kind == EGrimHunterCampDressingKind::Flame ? 1 : 0;
				Lights += Row.Kind == EGrimHunterCampDressingKind::Light ? 1 : 0;
			}
		}
		TestTrue(FString::Printf(TEXT("%s 꾸밈: 천막 · 상자 %d · 연기 %d · 불꽃 %d · 불빛 %d"), Size, Blocks, Fx, Flames, Lights), Blocks >= 2 && Fx >= 1 && Flames >= 1 && Lights >= 1);
	}
	// Size 칸: Any · 크기 · 야영지 이름 가운데 하나. 이름 줄은 그 야영지에만(고목 길목 망보는 불 — 메인 12-11)
	TSet<FName> KnownSizes = { TEXT("Any"), TEXT("Small"), TEXT("Medium"), TEXT("Large") };
	for (const FGrimHunterCampDef& Def : Defs)
	{
		KnownSizes.Add(Def.Id);
	}
	int32 WatchFire = 0, GuideFire = 0;
	for (const FGrimHunterCampDressingRow& Row : Dressing)
	{
		TestTrue(FString::Printf(TEXT("꾸밈 Size %s 는 크기나 야영지 이름"), *Row.Size.ToString()), Row.Size.IsNone() || KnownSizes.Contains(Row.Size));
		WatchFire += Row.Size == TEXT("GiantTreePass") ? 1 : 0;
		GuideFire += Row.Size == TEXT("RuinGate") ? 1 : 0;
		if (Row.Size == TEXT("GiantTreePass"))
		{
			TestTrue(TEXT("이름 줄은 그 야영지에"), GrimHunterCampDressingMath::Applies(Row, TEXT("Medium"), TEXT("GiantTreePass")));
			TestFalse(TEXT("이름 줄은 같은 크기 다른 야영지에 안"), GrimHunterCampDressingMath::Applies(Row, TEXT("Medium"), TEXT("OtherMedium")));
		}
		// 이름 줄(고목 길목 망보는 불 · 유적 입구 길잡이)은 사냥꾼이 서는 곳이 아니다 — 집 둘레(반지름 · 순찰 반경 가운데 큰 것) + 10 m 밖(메인 12-11)
		{
			for (const FGrimHunterCampDef& Def : Defs)
			{
				if (Def.Id != Row.Size)
				{
					continue;
				}
				float Spread = Def.Row.Radius;
				for (const FGrimHunterCampMember& Member : Def.Members)
				{
					if (const FGrimHunterDef* Hunter = Catalog.FindHunter(Member.Kind))
					{
						Spread = FMath::Max(Spread, Hunter->PatrolRadius);
					}
				}
				const float Away = FVector2D(Row.Offset.X, Row.Offset.Y).Size();
				TestTrue(FString::Printf(TEXT("%s 꾸밈 %s 가운데에서 %.0f m ≥ 사냥꾼 퍼짐 %.0f + 10 m"), *Def.Id.ToString(), *Row.Note.Left(12), Away / 100.f, Spread / 100.f), Away >= Spread + 1000.f);
			}
		}
	}
	TestTrue(TEXT("고목 길목 망보는 불 줄 있음"), WatchFire >= 1);
	TestTrue(TEXT("유적 입구 길잡이 줄 있음"), GuideFire >= 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimHunterCampsWorldTest, "Grimoire.Hunters.Camps.World", GrimHunterCampTestsLocal::WorldFlags)
bool FGrimHunterCampsWorldTest::RunTest(const FString& Parameters)
{
	using namespace GrimHunterCampTestsLocal;
	UGrimHunterSettings::ReloadCatalog();
	FCampTestWorld Test;
	Test.AddGround();
	UGrimHunterCampSubsystem* Camps = UGrimHunterCampSubsystem::Get(Test.World);
	if (!TestNotNull(TEXT("야영지 서브시스템"), Camps))
	{
		return false;
	}
	TArray<FGrimHunterCampDef> Defs;
	TArray<FString> Problems;
	GrimHunterCampMath::LoadFromCSV(TEXT("Name,Map,Size,Center,Radius,Hunters,RespawnDays,Seed\n")
		TEXT("TestCamp,GrimHunterCampTestWorld,Small,\"(X=1000,Y=0,Z=500)\",700,Tracker:2|Butcher:1,1,3\n")
		TEXT("OtherMap,L_Somewhere,Small,\"(X=0,Y=0,Z=0)\",700,Tracker:1,1,3\n"), Defs, Problems);
	Camps->SetCamps(Defs, TEXT("GrimHunterCampTestWorld"));
	Camps->SetNowDaysOverride(2.0);
	TestEqual(TEXT("이 맵 줄만"), Camps->GetCamps().Num(), 1);
	const FName CampId(TEXT("TestCamp"));
	const FName Tag(TEXT("HunterCamp_TestCamp"));

	// 퀘스트 표지: 태그 · 이벤트 태그(지도 아이콘)
	AGrimQuestAnchor* Anchor = nullptr;
	for (TActorIterator<AGrimQuestAnchor> It(Test.World); It; ++It)
	{
		Anchor = It->ActorHasTag(Tag) ? *It : Anchor;
	}
	if (TestNotNull(TEXT("야영지 퀘스트 표지"), Anchor))
	{
		TestTrue(TEXT("표지에 다 잡힘 이벤트 태그"), Anchor->ActorHasTag(TEXT("HunterCamp.Cleared.TestCamp")));
		TestTrue(TEXT("표지에 쓰러짐 이벤트 태그"), Anchor->ActorHasTag(TEXT("Hunter.Defeated.Butcher")));
	}

	// 사람이 없으면 펴지 않는다
	Camps->UpdateNow();
	TestEqual(TEXT("사람 없으면 접힌 채"), Test.CountStanding(), 0);

	// 편다: 표의 셋, 태그, 땅 위
	TestTrue(TEXT("폄"), Camps->ForceUnfold(CampId));
	TestEqual(TEXT("사냥꾼 셋"), Test.CountStanding(Tag), 3);
	const FGrimHunterCampRuntime* Camp = Camps->FindCamp(CampId);
	if (TestNotNull(TEXT("야영지 상태"), Camp))
	{
		TestTrue(TEXT("땅을 찾음"), Camp->bGrounded && FMath::Abs(Camp->Ground.Z) < 5.f);
		TestTrue(TEXT("펼침"), Camp->State.bUnfolded);
	}
	for (TActorIterator<AGrimHunter> It(Test.World); It; ++It)
	{
		TestTrue(TEXT("야영지 반지름 안"), FVector::Dist2D(It->GetActorLocation(), FVector(1000.f, 0.f, 0.f)) <= 750.f);
		TestTrue(TEXT("집 = 야영지 가운데"), FVector::Dist2D(It->GetHome(), FVector(1000.f, 0.f, 0.f)) < 5.f);
		TestTrue(TEXT("HunterCamp 태그"), It->ActorHasTag(TEXT("HunterCamp")));
	}

	// 꾸밈(이 컴퓨터용): 띄우면 소형 줄(공통 넷 + 소형 넷)이 땅 위에, 기울기를 쟀다(평평한 큐브 = 0도)
	if (Camps->GetDressingRowCount() > 0)
	{
		Camps->UpdateDressing(true);
		const FGrimHunterCampRuntime* Dressed = Camps->FindCamp(CampId);
		const AGrimHunterCampDressing* Dressing = Dressed ? Dressed->Dressing.Get() : nullptr;
		if (TestNotNull(TEXT("꾸밈을 띄움"), Dressing))
		{
			TestTrue(FString::Printf(TEXT("꾸밈 조각 %d ≥ 6"), Dressing->CountPieces()), Dressing->CountPieces() >= 6);
			TestTrue(TEXT("꾸밈 = 야영지 가운데"), FVector::Dist2D(Dressing->GetActorLocation(), FVector(1000.f, 0.f, 0.f)) < 5.f);
		}
		TestTrue(FString::Printf(TEXT("기울기 %.1f도 — 평평한 땅"), Dressed ? Dressed->MaxSlopeDeg : -1.f), Dressed && Dressed->MaxSlopeDeg >= 0.f && Dressed->MaxSlopeDeg < 1.f);
	}
	else
	{
		AddWarning(TEXT("꾸밈 표를 못 읽어 꾸밈을 건너뜀"));
	}

	// 접는다: 살아 있는 사냥꾼을 지운다, 잡힘 기록 없음
	TestTrue(TEXT("접음"), Camps->ForceFold(CampId));
	Test.World->Tick(LEVELTICK_All, 0.1f);
	TestEqual(TEXT("접으면 사냥꾼 없음"), Test.CountStanding(), 0);
	TestFalse(TEXT("접어도 잡힘 아님"), Camps->FindCamp(CampId)->State.IsCleared());

	// 다시 펴서 모두 쓰러뜨린다 → 잡힘(게임 날 2)
	Camps->ForceUnfold(CampId);
	TArray<AGrimHunter*> Members;
	for (TActorIterator<AGrimHunter> It(Test.World); It; ++It)
	{
		if (!It->IsDown() && It->ActorHasTag(Tag))
		{
			Members.Add(*It);
		}
	}
	TestEqual(TEXT("다시 셋"), Members.Num(), 3);
	for (int32 Index = 0; Index < Members.Num(); ++Index)
	{
		Members[Index]->ApplyDebugDamage(100000.f);
		TestEqual(FString::Printf(TEXT("%d 쓰러짐 — 남으면 아직"), Index), Camps->FindCamp(CampId)->State.IsCleared(), Index == Members.Num() - 1);
	}
	TestEqual(TEXT("잡힌 날"), Camps->FindCamp(CampId)->State.ClearedAtDays, 2.0);

	// 세이브: 잡힘 기록만 남는다
	TArray<uint8> Bytes;
	{
		FMemoryWriter Writer(Bytes);
		Camps->WriteSaveData(Writer);
	}
	Camps->ResetCleared();
	TestFalse(TEXT("기록 지움"), Camps->FindCamp(CampId)->State.IsCleared());
	{
		FMemoryReader Reader(Bytes);
		Camps->ReadSaveData(Reader, Camps->GetSaveVersion());
	}
	TestEqual(TEXT("세이브에서 잡힌 날"), Camps->FindCamp(CampId)->State.ClearedAtDays, 2.0);

	// 하루 뒤: 사람이 없어도 「다시 나옴」(접힌 채 — 다음에 가까이 오면 폄)
	Camps->SetNowDaysOverride(3.01);
	Camps->UpdateNow();
	TestFalse(TEXT("하루 뒤 다시 나옴"), Camps->FindCamp(CampId)->State.IsCleared());
	TestEqual(TEXT("다시 나와도 사람 없으면 접힌 채"), Test.CountStanding(), 0);
	return true;
}

#endif

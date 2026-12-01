#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Core/GrimPlayerState.h"
#include "Magic/GrimSpellAbility.h"
#include "Magic/GrimSpellDefinition.h"
#include "Magic/GrimProficiencySettings.h"
#include "Survival/GrimSurvivalSettings.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"

namespace GrimCastSpeedTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	struct FCastSpeedTestWorld
	{
		UWorld* World = nullptr;

		FCastSpeedTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimCastSpeedTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FCastSpeedTestWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}
	};
}

// Q166: 「시전 속도」 보정(어트리뷰트 CastSpeedScale — 추위 · 성장 트리, 완드 CastSpeed)은 시전 시간에만 걸리고
// 쿨다운은 숙련도만 줄인다. 즉발 마법은 시전 속도가 바꾸지 않는다.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCastSpeedTest, "Grimoire.Magic.CastSpeed.Split", GrimCastSpeedTestsLocal::WorldFlags)
bool FGrimCastSpeedTest::RunTest(const FString& Parameters)
{
	using namespace GrimCastSpeedTestsLocal;
	FCastSpeedTestWorld TestWorld;
	UWorld* World = TestWorld.World;

	TestEqual(TEXT("ini: 시전 속도 어트리뷰트 이름"), UGrimSpellbookSettings::Get()->CastSpeedScaleAttribute, FName(TEXT("CastSpeedScale")));

	AGrimPlayerState* Player = World->SpawnActor<AGrimPlayerState>();
	if (!TestNotNull(TEXT("플레이어"), Player))
	{
		return false;
	}
	UAbilitySystemComponent* ASC = Player->GetAbilitySystemComponent();
	ASC->InitAbilityActorInfo(Player, Player);
	if (!ASC->GetSet<UGrimVitalAttributeSet>())
	{
		ASC->AddSpawnedAttribute(Player->GetVitalSet());
	}
	if (!TestTrue(TEXT("시전 속도 어트리뷰트"), ASC->HasAttributeSetForAttribute(UGrimVitalAttributeSet::GetCastSpeedScaleAttribute())))
	{
		return false;
	}
	auto SetScale = [ASC](float Value) { ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetCastSpeedScaleAttribute(), Value); };
	auto SetFatigue = [ASC](float Value) { ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetFatigueAttribute(), Value); };

	const FGrimSurvivalRules& Rules = UGrimSurvivalSettings::GetRules();
	const float MinCast = Rules.Fatigue.TiredCastTimeMinSeconds;

	UGrimSpellDefinition* Instant = NewObject<UGrimSpellDefinition>();
	Instant->CastWindup = 0.1f; // 불씨 같은 즉발
	Instant->Cooldown = 0.6f;
	UGrimSpellDefinition* Charged = NewObject<UGrimSpellDefinition>();
	Charged->CastWindup = 1.5f; // 시전 시간이 있는 큰 마법(가상)
	Charged->Cooldown = 10.f;
	TestTrue(TEXT("가상 큰 마법은 문턱 이상"), Charged->CastWindup >= MinCast);
	TestTrue(TEXT("즉발은 문턱 아래"), Instant->CastWindup < MinCast);

	auto Cooldown = [ASC](const UGrimSpellDefinition* Spell)
	{
		return UGrimSpellAbility::GetEffectiveCooldown(Spell, UGrimSpellAbility::GetCasterMultipliers(Spell, ASC).Cooldown);
	};

	// 기준
	SetFatigue(0.f);
	SetScale(1.f);
	TestEqual(TEXT("시전 속도 1"), UGrimSpellAbility::GetCasterCastSpeed(ASC), 1.f, 1e-4f);
	TestEqual(TEXT("기준 시전 시간"), UGrimSpellAbility::GetCastTime(Charged, ASC), 1.5f, 1e-4f);
	TestEqual(TEXT("기준 쿨다운"), Cooldown(Charged), 10.f, 1e-4f);

	// 추위 2단계(저체온 「시전 느려짐」 0.75): 시전 시간만 늘고 쿨다운 · 즉발은 그대로
	SetScale(Rules.Climate.HypothermiaCastSpeedScale);
	TestEqual(TEXT("저체온: 시전 시간 ÷ 0.75"), UGrimSpellAbility::GetCastTime(Charged, ASC), 1.5f / Rules.Climate.HypothermiaCastSpeedScale, 1e-4f);
	TestEqual(TEXT("저체온: 쿨다운 그대로(옛 코드는 ÷ 0.75 로 늘렸다)"), Cooldown(Charged), 10.f, 1e-4f);
	TestEqual(TEXT("저체온: 즉발 시전 대기 그대로"), UGrimSpellAbility::GetCastTime(Instant, ASC), 0.1f, 1e-4f);
	TestEqual(TEXT("저체온: 즉발 쿨다운 그대로"), Cooldown(Instant), 0.6f, 1e-4f);

	// 성장 트리 「빠른 손 · 영창 다루기」(5서클 노드 — Q288, ×1.03 · ×1.03): 시전 시간만 짧아진다
	SetScale(1.03f * 1.03f);
	TestEqual(TEXT("성장 트리: 시전 시간 짧아짐"), UGrimSpellAbility::GetCastTime(Charged, ASC), 1.5f / (1.03f * 1.03f), 1e-4f);
	TestEqual(TEXT("성장 트리: 쿨다운 그대로 — 쿨다운을 줄이는 것은 숙련도뿐"), Cooldown(Charged), 10.f, 1e-4f);

	// 지침(피곤함 60) + 저체온: 둘 다 시전 시간에 곱으로, 쿨다운은 그대로
	SetScale(Rules.Climate.HypothermiaCastSpeedScale);
	SetFatigue(60.f);
	TestEqual(TEXT("지침 + 저체온: 1.5 × 1.3 ÷ 0.75"), UGrimSpellAbility::GetCastTime(Charged, ASC),
		1.5f * Rules.Fatigue.TiredCastTimeScale / Rules.Climate.HypothermiaCastSpeedScale, 1e-4f);
	TestEqual(TEXT("지침 + 저체온: 즉발 그대로"), UGrimSpellAbility::GetCastTime(Instant, ASC), 0.1f, 1e-4f);
	TestEqual(TEXT("지침 + 저체온: 쿨다운 그대로"), Cooldown(Charged), 10.f, 1e-4f);

	// 숙련도 배율만 쿨다운을 줄인다(S 0.8 — 표 ProficiencyGrades.csv)
	TestEqual(TEXT("숙련도 S → 쿨 ×0.8"), UGrimSpellAbility::GetEffectiveCooldown(Charged, 0.8f), 8.f, 1e-4f);
	return true;
}

// Q166 데이터 점검: 만든 마법(DA_Spell_*)마다 서클 · 시전 시간 · 쿨다운을 적고, 시전 시간이 있는 마법이 어디 있는지 본다.
// 원칙 「시전 시간은 클래스가 높은 마법에 대부분」 — 지금 만든 마법(1~3서클)은 모두 즉발이어야 한다(바뀌면 이 테스트와 magic 스펙 표를 같이 고친다).
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimCastSpeedDataTest, "Grimoire.Magic.CastSpeed.Data", GrimCastSpeedTestsLocal::WorldFlags)
bool FGrimCastSpeedDataTest::RunTest(const FString& Parameters)
{
	const float MinCast = UGrimSurvivalSettings::GetRules().Fatigue.TiredCastTimeMinSeconds;
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>("AssetRegistry").Get();
	Registry.SearchAllAssets(true);
	TArray<FAssetData> Assets;
	Registry.GetAssetsByClass(UGrimSpellDefinition::StaticClass()->GetClassPathName(), Assets, true);
	Assets.Sort([](const FAssetData& A, const FAssetData& B) { return A.AssetName.LexicalLess(B.AssetName); });
	int32 Count = 0;
	int32 WithCastTime = 0;
	for (const FAssetData& Asset : Assets)
	{
		const UGrimSpellDefinition* Spell = Cast<UGrimSpellDefinition>(Asset.GetAsset());
		if (!Spell)
		{
			continue;
		}
		++Count;
		const bool bHasCastTime = Spell->CastWindup >= MinCast;
		WithCastTime += bHasCastTime ? 1 : 0;
		AddInfo(FString::Printf(TEXT("%s: %d서클 · 시전 시간 %.2f초(%s) · 쿨다운 %.2f초"), *Asset.AssetName.ToString(), Spell->Circle, Spell->CastWindup,
			bHasCastTime ? TEXT("시전 시간 있음") : TEXT("즉발"), Spell->Cooldown));
		TestTrue(*FString::Printf(TEXT("%s: 시전 시간 · 쿨다운은 음수가 아니다"), *Asset.AssetName.ToString()), Spell->CastWindup >= 0.f && Spell->Cooldown >= 0.f);
		if (Spell->Circle < 4)
		{
			TestFalse(*FString::Printf(TEXT("%s: 낮은 서클(%d) 마법은 즉발(Q166 — 시전 시간은 높은 서클에)"), *Asset.AssetName.ToString(), Spell->Circle), bHasCastTime);
		}
	}
	AddInfo(FString::Printf(TEXT("마법 정의 %d개 중 시전 시간이 있는 것 %d개(문턱 %.2f초)"), Count, WithCastTime, MinCast));
	TestTrue(TEXT("마법 정의가 있다"), Count > 0);
	return true;
}

#endif

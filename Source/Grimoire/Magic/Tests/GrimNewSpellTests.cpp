#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

// M6 갈래 C — 라피스(땅 1서클 포물선 돌덩이) · 풀멘(빛 3서클 곧은 번개, 젖으면 감전 · 튐) · 마쿨라(어둠 3서클 저주 +15 %).
// 설계: docs/systems/magic 「스킬북 주문」, 기획: docs/spec/skillbooks.
#include "Magic/GrimDamageExecution.h"
#include "Magic/GrimMagicAttributeSet.h"
#include "Magic/GrimMagicEffects.h"
#include "Magic/GrimMagicTags.h"
#include "Magic/GrimSpellAbility.h"
#include "Magic/GrimSpellDefinition.h"
#include "Magic/GrimSpellDelivery.h"
#include "Magic/GrimSpellProjectile.h"
#include "Core/GrimElementalTypes.h"
#include "Core/GrimGameplayTags.h"
#include "Creatures/GrimCreatureTags.h"
#include "Dressing/GrimDressingTags.h"
#include "Interaction/GrimElementalReactionLibrary.h"
#include "Interaction/GrimElementalReactionTypes.h"
#include "Interaction/GrimElementalStateComponent.h"
#include "Interaction/GrimInteractionSettings.h"
#include "Items/GrimItemSettings.h"
#include "Items/GrimItemTypes.h"
#include "Quest/GrimQuestSettings.h"
#include "Survival/GrimVitalAttributeSet.h"
#include "AbilitySystemComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DataTable.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "Misc/Paths.h"
#include "UObject/StrongObjectPtr.h"

namespace GrimNewSpellTestsLocal // 유니티 빌드에서 다른 테스트 파일과 이름이 부딪히지 않게
{
	constexpr EAutomationTestFlags PureFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
	constexpr EAutomationTestFlags WorldFlags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter;

	/** 액터 BeginPlay · Tick 이 도는 게임 월드. 소멸자가 정리한다 */
	struct FSpellWorld
	{
		UWorld* World = nullptr;

		FSpellWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false, TEXT("GrimNewSpellTestWorld"));
			FWorldContext& Context = GEngine->CreateNewWorldContext(EWorldType::Game);
			Context.SetCurrentWorld(World);
			World->InitializeActorsForPlay(FURL());
			World->BeginPlay();
			World->GetWorldSettings()->NotifyBeginPlay();
		}

		~FSpellWorld()
		{
			World->EndPlay(EEndPlayReason::Quit);
			GEngine->DestroyWorldContext(World);
			World->DestroyWorld(false);
		}

		/** ASC(마법 · 생존 어트리뷰트, HP 100) + 맞는 몸(폰 채널 구) + 속성 상태(젖음 여부) */
		AActor* SpawnBody(const FVector& Location, bool bWet, UAbilitySystemComponent*& OutASC)
		{
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AActor* Actor = World->SpawnActor<AActor>(AActor::StaticClass(), FTransform(Location), Params);

			USphereComponent* Body = NewObject<USphereComponent>(Actor, TEXT("Body"));
			Body->InitSphereRadius(40.f);
			Body->SetCollisionObjectType(ECC_Pawn);
			Body->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
			Body->SetCollisionResponseToAllChannels(ECR_Overlap);
			Actor->SetRootComponent(Body);
			Body->SetWorldLocation(Location);
			Body->RegisterComponent();

			UGrimElementalStateComponent* States = NewObject<UGrimElementalStateComponent>(Actor, TEXT("States"));
			States->RegisterComponent();
			if (bWet)
			{
				States->ResetStates({ { GrimTags::State_Wet, 1.f } });
			}

			UAbilitySystemComponent* ASC = NewObject<UAbilitySystemComponent>(Actor, TEXT("ASC"));
			ASC->RegisterComponent();
			ASC->AddAttributeSetSubobject(NewObject<UGrimMagicAttributeSet>(Actor));
			ASC->AddAttributeSetSubobject(NewObject<UGrimVitalAttributeSet>(Actor));
			ASC->InitAbilityActorInfo(Actor, Actor);
			ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetMaxHealthAttribute(), 100.f);
			ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetHealthAttribute(), 100.f);
			ASC->SetNumericAttributeBase(UGrimVitalAttributeSet::GetFatigueAttribute(), 0.f); // 지침 빗나감 없음
			OutASC = ASC;
			return Actor;
		}

		void Tick(float Seconds, TFunctionRef<void()> EachStep)
		{
			const float Step = 1.f / 60.f;
			for (float Elapsed = 0.f; Elapsed < Seconds; Elapsed += Step)
			{
				// 틱 함수 · 타이머는 엔진 프레임(GFrameCounter)마다 한 번만 돈다 — 한 프레임 안에서 여러 번 틱하면 투사체가 한 걸음 뒤 멈춘다
				++GFrameCounter;
				World->Tick(LEVELTICK_All, Step);
				EachStep();
			}
		}
	};

	float Health(const UAbilitySystemComponent* ASC)
	{
		return ASC->GetNumericAttribute(UGrimVitalAttributeSet::GetHealthAttribute());
	}

	FGameplayEffectSpecHandle MakeDamage(UAbilitySystemComponent* Source, const FGameplayTag& Element, float Base)
	{
		FGameplayEffectSpecHandle Damage = Source->MakeOutgoingSpec(UGrimGE_SpellDamage::StaticClass(), 1.f, Source->MakeEffectContext());
		Damage.Data->SetSetByCallerMagnitude(GrimMagicTags::SetByCaller_Damage, Base);
		Damage.Data->AddDynamicAssetTag(Element);
		return Damage;
	}

	/** 풀멘 수치를 담은 임시 정의(에셋과 따로 — 계산 길만 본다) */
	UGrimSpellDefinition* MakeFulmenLike()
	{
		UGrimSpellDefinition* Definition = NewObject<UGrimSpellDefinition>(GetTransientPackage());
		Definition->Element = GrimTags::Element_Light;
		Definition->Delivery = EGrimSpellDelivery::Beam;
		Definition->Damage = 32.f;
		Definition->WetShockDamageScale = 1.5f;
		Definition->WetShockSeconds = 0.5f;
		Definition->WetChainRadius = 500.f;
		Definition->WetChainMaxTargets = 2;
		Definition->WetChainDamageScale = 0.5f;
		Definition->Stimulus.Element = GrimTags::Element_Light;
		Definition->Stimulus.Intensity = 0.f;
		return Definition;
	}

	int32 CountActive(const UAbilitySystemComponent* ASC, TSubclassOf<UGameplayEffect> EffectClass)
	{
		FGameplayEffectQuery Query;
		Query.EffectDefinition = EffectClass;
		return ASC->GetActiveEffects(Query).Num();
	}
}

using namespace GrimNewSpellTestsLocal;

// 마쿨라 저주: Status.Cursed 가 있는 대상은 받는 피해 ×1.15(ini 한 줄 — 곱은 UGrimDamageExecution 한 곳). 다시 걸면 하나로 묶여 시간만 처음부터.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMagicCurseTest, "Grimoire.Magic.Curse", GrimNewSpellTestsLocal::WorldFlags)
bool FGrimMagicCurseTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("ini: 저주 중 받는 피해 ×1.15"), UGrimDamageSettings::Get()->CursedDamageTakenMultiplier, 1.15f, 1e-4f);

	FGameplayTagContainer Tags;
	TestEqual(TEXT("태그 없음 ×1"), UGrimDamageExecution::CalcDamageTakenScale(&Tags, 1.15f), 1.f, 1e-4f);
	TestEqual(TEXT("태그 목록 없음 ×1"), UGrimDamageExecution::CalcDamageTakenScale(nullptr, 1.15f), 1.f, 1e-4f);
	Tags.AddTag(GrimMagicTags::Status_Shocked);
	TestEqual(TEXT("다른 Status 는 ×1"), UGrimDamageExecution::CalcDamageTakenScale(&Tags, 1.15f), 1.f, 1e-4f);
	Tags.AddTag(GrimMagicTags::Status_Cursed);
	TestEqual(TEXT("저주 ×1.15"), UGrimDamageExecution::CalcDamageTakenScale(&Tags, 1.15f), 1.15f, 1e-4f);

	FSpellWorld TestWorld;
	UAbilitySystemComponent* Source = nullptr;
	UAbilitySystemComponent* Target = nullptr;
	TestWorld.SpawnBody(FVector(-500.f, 0.f, 0.f), false, Source);
	TestWorld.SpawnBody(FVector::ZeroVector, false, Target);

	Source->ApplyGameplayEffectSpecToTarget(*MakeDamage(Source, GrimTags::Element_Dark, 10.f).Data.Get(), Target);
	TestEqual(TEXT("저주 전: 10 → HP 90"), Health(Target), 90.f, 1e-3f);

	UGrimSpellAbility::ApplyTimedEffect(Source, Target, UGrimGE_Curse::StaticClass(), 10.f, nullptr);
	TestTrue(TEXT("저주가 걸리면 Status.Cursed"), Target->HasMatchingGameplayTag(GrimMagicTags::Status_Cursed));
	Source->ApplyGameplayEffectSpecToTarget(*MakeDamage(Source, GrimTags::Element_Dark, 10.f).Data.Get(), Target);
	TestEqual(TEXT("저주 중: 10 × 1.15 → HP 78.5"), Health(Target), 78.5f, 1e-3f);

	UGrimSpellAbility::ApplyTimedEffect(Source, Target, UGrimGE_Curse::StaticClass(), 10.f, nullptr);
	TestEqual(TEXT("다시 걸어도 저주는 하나"), CountActive(Target, UGrimGE_Curse::StaticClass()), 1);
	Source->ApplyGameplayEffectSpecToTarget(*MakeDamage(Source, GrimTags::Element_Dark, 10.f).Data.Get(), Target);
	TestEqual(TEXT("겹쳐 세지 않는다: 또 ×1.15 → HP 67"), Health(Target), 67.f, 1e-3f);

	// 마쿨라 한 방(정의의 HitEffects): 피해 뒤에 건다 — 거는 한 방은 늘어난 피해를 받지 않는다
	UAbilitySystemComponent* Fresh = nullptr;
	AActor* FreshActor = TestWorld.SpawnBody(FVector(0.f, 3000.f, 0.f), false, Fresh);
	UGrimSpellDefinition* Macula = NewObject<UGrimSpellDefinition>(GetTransientPackage());
	Macula->Element = GrimTags::Element_Dark;
	Macula->Damage = 12.f;
	Macula->HitEffects.Add(UGrimGE_Curse::StaticClass());
	Macula->HitEffectSeconds = 10.f;
	UGrimSpellAbility::ApplySpellHit(Macula, Source, MakeDamage(Source, GrimTags::Element_Dark, 12.f), nullptr, FreshActor);
	TestEqual(TEXT("마쿨라 첫 한 방 12(저주는 그 뒤)"), Health(Fresh), 88.f, 1e-3f);
	TestTrue(TEXT("마쿨라에 맞으면 저주"), Fresh->HasMatchingGameplayTag(GrimMagicTags::Status_Cursed));
	UGrimSpellAbility::ApplySpellHit(Macula, Source, MakeDamage(Source, GrimTags::Element_Dark, 12.f), nullptr, FreshActor);
	TestEqual(TEXT("둘째 한 방 12 × 1.15 = 13.8"), Health(Fresh), 88.f - 13.8f, 1e-3f);
	return true;
}

// 풀멘 감전: 젖은 대상은 피해 ×1.5 + 감전(Status.Shocked · 시전 막힘 · 걸음 0), 둘레 5m 의 젖은 대상 둘까지 튄다(×0.5), 마른 대상 · 먼 대상은 안 튄다.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMagicWetShockTest, "Grimoire.Magic.WetShock", GrimNewSpellTestsLocal::WorldFlags)
bool FGrimMagicWetShockTest::RunTest(const FString& Parameters)
{
	using namespace GrimSpellDelivery;
	{
		const TArray<FChainCandidate> Candidates = {
			{ FVector(100.f, 0.f, 0.f), true },
			{ FVector(300.f, 0.f, 0.f), false },
			{ FVector(400.f, 0.f, 0.f), true },
			{ FVector(600.f, 0.f, 0.f), true },
			{ FVector(0.f, 200.f, 0.f), true },
		};
		const TArray<int32> Picked = PickWetChainTargets(FVector::ZeroVector, Candidates, 500.f, 2);
		TestTrue(TEXT("가까운 젖은 둘(100 · 200)"), Picked.Num() == 2 && Picked[0] == 0 && Picked[1] == 4);
		TestEqual(TEXT("상한 5면 반지름 안 젖은 셋"), PickWetChainTargets(FVector::ZeroVector, Candidates, 500.f, 5).Num(), 3);
		TestEqual(TEXT("반지름 0 → 없음"), PickWetChainTargets(FVector::ZeroVector, Candidates, 0.f, 2).Num(), 0);
		TestEqual(TEXT("상한 0 → 없음"), PickWetChainTargets(FVector::ZeroVector, Candidates, 500.f, 0).Num(), 0);
	}

	FSpellWorld TestWorld;
	UAbilitySystemComponent* Source = nullptr;
	AActor* Caster = TestWorld.SpawnBody(FVector(-1500.f, 0.f, 0.f), false, Source);
	{
		const FGameplayTag ElementLight = GrimTags::Element_Light;
		const FGameplayEffectSpecHandle Damage = MakeDamage(Source, ElementLight, 32.f);
		const FGameplayEffectSpecHandle Scaled = UGrimSpellAbility::ScaleDamageSpec(Damage, 1.5f);
		TestEqual(TEXT("피해 사본 32 × 1.5"), Scaled.Data->GetSetByCallerMagnitude(GrimMagicTags::SetByCaller_Damage, false, 0.f), 48.f, 1e-3f);
		TestEqual(TEXT("원본은 그대로 32"), Damage.Data->GetSetByCallerMagnitude(GrimMagicTags::SetByCaller_Damage, false, 0.f), 32.f, 1e-3f);
	}

	UAbilitySystemComponent* HitASC = nullptr;
	UAbilitySystemComponent* NearWetASC = nullptr;
	UAbilitySystemComponent* NearDryASC = nullptr;
	UAbilitySystemComponent* FarWetASC = nullptr;
	AActor* Hit = TestWorld.SpawnBody(FVector::ZeroVector, true, HitASC);
	AActor* NearWet = TestWorld.SpawnBody(FVector(300.f, 0.f, 0.f), true, NearWetASC);
	TestWorld.SpawnBody(FVector(0.f, 200.f, 0.f), false, NearDryASC);
	TestWorld.SpawnBody(FVector(2000.f, 0.f, 0.f), true, FarWetASC);

	UGrimSpellDefinition* Fulmen = MakeFulmenLike();
	TestTrue(TEXT("젖은 대상 = 감전 대상"), UGrimSpellAbility::IsWetShockTarget(Fulmen, Hit));
	TestFalse(TEXT("마른 대상은 아니다"), UGrimSpellAbility::IsWetShockTarget(Fulmen, Caster));

	UGrimSpellAbility::ApplySpellHit(Fulmen, Source, MakeDamage(Source, GrimTags::Element_Light, 32.f), Caster, Hit);
	TestEqual(TEXT("젖은 대상 32 × 1.5 → HP 52"), Health(HitASC), 52.f, 1e-3f);
	TestTrue(TEXT("감전 Status.Shocked"), HitASC->HasMatchingGameplayTag(GrimMagicTags::Status_Shocked));
	TestTrue(TEXT("감전 중 기절(시전 막힘 태그)"), HitASC->HasMatchingGameplayTag(GrimCreatureTags::Status_Stunned));
	TestTrue(TEXT("감전 중 시전 막힘"), UGrimSpellAbility::HasCastBlockingTag(HitASC));
	TestEqual(TEXT("감전 중 걸음 배율 0"), HitASC->GetNumericAttribute(UGrimVitalAttributeSet::GetMoveSpeedScaleAttribute()), 0.f, 1e-4f);

	TestEqual(TEXT("5m 안 젖은 대상에 튐 32 × 0.5 × 1.5 → HP 76"), Health(NearWetASC), 76.f, 1e-3f);
	TestTrue(TEXT("튄 대상도 감전"), NearWetASC->HasMatchingGameplayTag(GrimMagicTags::Status_Shocked));
	TestEqual(TEXT("마른 대상은 안 튄다"), Health(NearDryASC), 100.f, 1e-3f);
	TestFalse(TEXT("마른 대상은 감전 없음"), NearDryASC->HasMatchingGameplayTag(GrimMagicTags::Status_Shocked));
	TestEqual(TEXT("5m 밖 젖은 대상은 안 튄다"), Health(FarWetASC), 100.f, 1e-3f);

	// 마른 대상에 맞으면 ×1, 감전 없음
	UAbilitySystemComponent* DryASC = nullptr;
	AActor* Dry = TestWorld.SpawnBody(FVector(0.f, -3000.f, 0.f), false, DryASC);
	UGrimSpellAbility::ApplySpellHit(Fulmen, Source, MakeDamage(Source, GrimTags::Element_Light, 32.f), Caster, Dry);
	TestEqual(TEXT("마른 대상 32 → HP 68"), Health(DryASC), 68.f, 1e-3f);
	TestFalse(TEXT("마른 대상 감전 없음"), DryASC->HasMatchingGameplayTag(GrimMagicTags::Status_Shocked));

	// 감전 GE 혼자: 다시 걸어도 하나
	UGrimSpellAbility::ApplyTimedEffect(Source, HitASC, UGrimGE_Shock::StaticClass(), 0.5f, Fulmen);
	TestEqual(TEXT("감전은 겹치지 않는다"), CountActive(HitASC, UGrimGE_Shock::StaticClass()), 1);
	return true;
}

// 라피스 포물선: 조준점을 지나는 낮은 호로 던지고, 가운데 벽이 있으면 벽에 막힌다(벽 너머로 안 간다). 벽이 없으면 벽 자리를 지나간다.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMagicLobTest, "Grimoire.Magic.Delivery.Lob", GrimNewSpellTestsLocal::WorldFlags)
bool FGrimMagicLobTest::RunTest(const FString& Parameters)
{
	using namespace GrimSpellDelivery;
	const float GravityZ = -980.f;
	const float Speed = 1800.f;
	const FVector Start(0.f, 0.f, 100.f);
	const FVector Aim(1500.f, 0.f, 0.f);
	{
		const FVector Direction = ComputeLobDirection(Start, Aim, Speed, GravityZ, FVector::ForwardVector);
		TestTrue(TEXT("단위 벡터"), FMath::IsNearlyEqual(static_cast<float>(Direction.Size()), 1.f, 1e-4f));
		TestTrue(TEXT("위로 던진다"), Direction.Z > 0.f);
		const float FlatSpeed = Speed * FVector2D(Direction.X, Direction.Y).Size();
		const float T = 1500.f / FlatSpeed;
		const FVector Reached = Start + Direction * Speed * T + FVector(0.f, 0.f, 0.5f * GravityZ * T * T);
		TestTrue(*FString::Printf(TEXT("호가 조준점을 지난다 (%s)"), *Reached.ToCompactString()), Reached.Equals(Aim, 1.f));
		TestEqual(TEXT("닿지 않으면 45°"), static_cast<float>(ComputeLobDirection(Start, FVector(100000.f, 0.f, 0.f), Speed, GravityZ, FVector::ForwardVector).Z), FMath::Sin(UE_PI / 4.f), 1e-3f);
		TestTrue(TEXT("속력 0 → Fallback"), ComputeLobDirection(Start, Aim, 0.f, GravityZ, FVector::RightVector).Equals(FVector::RightVector));
	}

	UGrimSpellDefinition* Lapis = NewObject<UGrimSpellDefinition>(GetTransientPackage());
	Lapis->Element = GrimTags::Element_Earth;
	Lapis->Delivery = EGrimSpellDelivery::Lob;
	Lapis->BoltSpeed = Speed;
	Lapis->Range = 2500.f;
	Lapis->Radius = 20.f;

	const float WallX = 800.f;
	auto Throw = [&](bool bWall, float& OutMaxX, bool& bOutStopped)
	{
		FSpellWorld TestWorld;
		if (bWall)
		{
			AStaticMeshActor* Wall = TestWorld.World->SpawnActor<AStaticMeshActor>(FVector(WallX, 0.f, 0.f), FRotator::ZeroRotator);
			Wall->GetStaticMeshComponent()->SetMobility(EComponentMobility::Movable);
			Wall->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
			Wall->SetActorScale3D(FVector(0.2f, 10.f, 10.f)); // 두께 20cm · 폭 · 높이 10m
			Wall->GetStaticMeshComponent()->SetCollisionProfileName(TEXT("BlockAll"));
		}
		const FVector Direction = ComputeLobDirection(Start, Aim, Speed, TestWorld.World->GetGravityZ(), FVector::ForwardVector);
		const FTransform SpawnTransform(Direction.Rotation(), Start);
		AGrimSpellProjectile* Projectile = TestWorld.World->SpawnActorDeferred<AGrimSpellProjectile>(AGrimSpellProjectile::StaticClass(), SpawnTransform, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		Projectile->InitFake(Lapis, nullptr);
		Projectile->FinishSpawning(SpawnTransform);
		TWeakObjectPtr<AGrimSpellProjectile> Weak(Projectile);
		OutMaxX = Start.X;
		TestWorld.Tick(1.5f, [&]()
		{
			if (Weak.IsValid())
			{
				OutMaxX = FMath::Max(OutMaxX, static_cast<float>(Weak->GetActorLocation().X));
			}
		});
		bOutStopped = !Weak.IsValid() || Weak->IsActorBeingDestroyed();
	};

	float MaxX = 0.f;
	bool bStopped = false;
	Throw(true, MaxX, bStopped);
	TestTrue(*FString::Printf(TEXT("벽 앞에서 멈춘다 (가장 멀리 X=%.0f, 벽 %.0f)"), MaxX, WallX), MaxX < WallX && MaxX > WallX - 200.f);
	TestTrue(TEXT("벽에 막히면 사라진다"), bStopped);

	Throw(false, MaxX, bStopped);
	TestTrue(*FString::Printf(TEXT("벽이 없으면 벽 자리를 지난다 (X=%.0f)"), MaxX), MaxX > WallX + 200.f);
	return true;
}

// 라피스의 땅 자극(규칙표 그대로): 불붙은 것은 흙으로 덮여 꺼지고, 깨지는 것(금 간 항아리)은 부서진다.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMagicLapisStimulusTest, "Grimoire.Magic.Lapis.Stimulus", GrimNewSpellTestsLocal::WorldFlags)
bool FGrimMagicLapisStimulusTest::RunTest(const FString& Parameters)
{
	TArray<FString> Problems;
	TStrongObjectPtr<UDataTable> Table(FGrimElementalReactionLibrary::LoadTableFromCSVFile(
		FPaths::Combine(FPaths::ProjectContentDir(), GetDefault<UGrimInteractionSettings>()->ReactionTableCSV), Problems));
	for (const FString& Problem : Problems)
	{
		AddError(FString::Printf(TEXT("규칙표 문제: %s"), *Problem));
	}
	if (!TestNotNull(TEXT("규칙표를 읽는다"), Table.Get()))
	{
		return false;
	}
	FGrimElementalStimulus Stone;
	Stone.Element = GrimTags::Element_Earth;
	Stone.Intensity = 1.f;
	TArray<FGrimElementalStateChange> Changes;

	FGrimElementalStateArray Pot;
	FGameplayTagContainer Fragile(GrimDressingTags::Material_Fragile);
	FGrimElementalReactionLibrary::ApplyStimulus(Table.Get(), Pot, Fragile, Stone, 1000.f, Changes);
	TestTrue(TEXT("돌덩이에 금 간 항아리가 깨진다(State.Broken)"), Pot.Has(GrimDressingTags::State_Broken));

	FGrimElementalStateArray Fire;
	Fire.SetIntensity(GrimTags::State_Burning, 1.f, Changes);
	FGrimElementalReactionLibrary::ApplyStimulus(Table.Get(), Fire, FGameplayTagContainer(), Stone, 1000.f, Changes);
	TestFalse(TEXT("불붙은 것은 흙으로 덮여 꺼진다"), Fire.Has(GrimTags::State_Burning));

	FGrimElementalStateArray Plain;
	FGrimElementalReactionLibrary::ApplyStimulus(Table.Get(), Plain, FGameplayTagContainer(), Stone, 1000.f, Changes);
	TestFalse(TEXT("깨지지 않는 것은 그대로"), Plain.Has(GrimDressingTags::State_Broken));
	return true;
}

// 세 주문 에셋(make_spells.py 가 만든다 — 에디터에서만)과 책 아이템: 값 · 상태 · 배우는 책.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimMagicSkillbookSpellsTest, "Grimoire.Magic.SkillbookSpells", GrimNewSpellTestsLocal::WorldFlags)
bool FGrimMagicSkillbookSpellsTest::RunTest(const FString& Parameters)
{
	const FGrimItemDatabase& Items = UGrimItemSettings::GetDatabase();
	for (const TCHAR* Spell : { TEXT("Lapis"), TEXT("Fulmen"), TEXT("Macula") })
	{
		const FName BookId(*FString::Printf(TEXT("Skillbook_%s"), Spell));
		const FGrimItemDefinition* Book = Items.Find(BookId);
		if (TestNotNull(*FString::Printf(TEXT("책 아이템 %s"), *BookId.ToString()), Book))
		{
			TestEqual(*FString::Printf(TEXT("%s → 마법 %s"), *BookId.ToString(), Spell), Book->Row.TeachesSpell, FName(Spell));
			TestEqual(*FString::Printf(TEXT("%s 종류 스킬북"), *BookId.ToString()), Book->Row.Kind, EGrimItemKind::Skillbook);
		}
	}
	if (!GIsEditor)
	{
		return true;
	}

	const UGrimSpellDefinition* Lapis = UGrimQuestSettings::LoadSpell(TEXT("Lapis"));
	const UGrimSpellDefinition* Fulmen = UGrimQuestSettings::LoadSpell(TEXT("Fulmen"));
	const UGrimSpellDefinition* Macula = UGrimQuestSettings::LoadSpell(TEXT("Macula"));
	const UGrimSpellDefinition* Ignis = UGrimQuestSettings::LoadSpell(TEXT("Fireball"));
	if (!TestNotNull(TEXT("에셋 DA_Spell_Lapis"), Lapis) || !TestNotNull(TEXT("에셋 DA_Spell_Fulmen"), Fulmen)
		|| !TestNotNull(TEXT("에셋 DA_Spell_Macula"), Macula) || !TestNotNull(TEXT("에셋 DA_Spell_Fireball"), Ignis))
	{
		return false;
	}

	TestEqual(TEXT("라피스 1서클"), Lapis->Circle, 1);
	TestEqual(TEXT("라피스 포물선(Lob)"), Lapis->Delivery, EGrimSpellDelivery::Lob);
	TestTrue(TEXT("라피스 땅"), Lapis->Element == GrimTags::Element_Earth);
	TestTrue(TEXT("라피스 땅 자극 0.5 이상(불 덮기 · 항아리 깨기)"), Lapis->Stimulus.Element == GrimTags::Element_Earth && Lapis->Stimulus.Intensity >= 0.5f);
	TestTrue(TEXT("라피스 피해 > 0 · 속도 > 0"), Lapis->Damage > 0.f && Lapis->BoltSpeed > 0.f);

	TestEqual(TEXT("풀멘 3서클"), Fulmen->Circle, 3);
	TestEqual(TEXT("풀멘 곧은 번개(Beam)"), Fulmen->Delivery, EGrimSpellDelivery::Beam);
	TestTrue(TEXT("풀멘 빛"), Fulmen->Element == GrimTags::Element_Light);
	TestEqual(TEXT("풀멘은 첫 대상에서 멈춘다"), Fulmen->BeamMaxTargets, 1);
	TestTrue(TEXT("풀멘 젖으면 더 세다 · 감전 · 튐"), Fulmen->WetShockDamageScale > 1.f && Fulmen->WetShockSeconds > 0.f && Fulmen->WetChainRadius > 0.f && Fulmen->WetChainMaxTargets > 0);

	TestEqual(TEXT("마쿨라 3서클"), Macula->Circle, 3);
	TestTrue(TEXT("마쿨라 어둠"), Macula->Element == GrimTags::Element_Dark);
	TestTrue(*FString::Printf(TEXT("마쿨라 작은 피해(%.0f < 이그니스 %.0f 의 반)"), Macula->Damage, Ignis->Damage), Macula->Damage > 0.f && Macula->Damage < Ignis->Damage * 0.5f);
	TestTrue(TEXT("마쿨라 맞으면 저주"), Macula->HitEffects.Contains(UGrimGE_Curse::StaticClass()));
	TestEqual(TEXT("저주 10초"), Macula->HitEffectSeconds, 10.f, 1e-3f);

	TSet<FGameplayTag> Cooldowns;
	for (const UGrimSpellDefinition* Spell : { Lapis, Fulmen, Macula })
	{
		TestNotNull(*FString::Printf(TEXT("%s 연출 묶음"), *Spell->GetName()), Spell->VisualSet.Get());
		TestTrue(*FString::Printf(TEXT("%s 마나 > 0"), *Spell->GetName()), Spell->ManaCost > 0.f);
		TestTrue(*FString::Printf(TEXT("%s 쿨다운 태그"), *Spell->GetName()), Spell->CooldownTag.IsValid());
		Cooldowns.Add(Spell->CooldownTag);
	}
	TestEqual(TEXT("쿨다운 태그는 주문마다 다르다"), Cooldowns.Num(), 3);
	return true;
}

#endif

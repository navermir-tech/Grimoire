#include "Misc/AutomationTest.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodySetup.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GrimTreeCollisionTestsLocal
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;
}

// 2026-12-09 이동 멈춤: 나무 · 덤불 메시에 줄기 캡슐 말고 임포트가 만든 나무 전체 볼록 덩이가 남아 있어,
// 폴리지(BlockAll)의 수관이 보이지 않는 벽이 됐다(줄기에서 3~6 m 떨어진 곳에서 머리가 덩이 아랫면에 끼여 W 를 눌러도 제자리).
// 규칙: 줄기 캡슐(sphyl)을 가진 나무 메시는 충돌이 캡슐뿐이다. 고치는 법은 Scripts/Environment/tree_collision.py.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimTreeCollisionCapsuleOnlyTest, "Grimoire.Environment.Trees.CapsuleOnlyCollision", GrimTreeCollisionTestsLocal::Flags)
bool FGrimTreeCollisionCapsuleOnlyTest::RunTest(const FString& Parameters)
{
	IAssetRegistry& Registry = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry")).Get();
	Registry.SearchAllAssets(true);

	FARFilter Filter;
	Filter.PackagePaths.Add(TEXT("/Game/Grimoire/Environment/Trees"));
	Filter.bRecursivePaths = true;
	Filter.ClassPaths.Add(UStaticMesh::StaticClass()->GetClassPathName());
	TArray<FAssetData> Assets;
	Registry.GetAssets(Filter, Assets);
	Assets.Sort([](const FAssetData& A, const FAssetData& B) { return A.AssetName.LexicalLess(B.AssetName); });

	int32 WithCapsule = 0;
	for (const FAssetData& Asset : Assets)
	{
		const UStaticMesh* Mesh = Cast<UStaticMesh>(Asset.GetAsset());
		const UBodySetup* Body = Mesh ? Mesh->GetBodySetup() : nullptr;
		if (!Body)
		{
			continue;
		}
		const FKAggregateGeom& Geom = Body->AggGeom;
		if (Geom.SphylElems.Num() == 0)
		{
			// 캡슐이 없는 메시(열매 SM_GrimApple<n>_Fruit)는 이 규칙 밖이다 — 배치할 때 충돌을 끄는 쪽이다. 옛 표본 Oak_A/B/C 는 Q458 로 지웠다(12-10).
			AddInfo(FString::Printf(TEXT("%s: 캡슐 없음(볼록 %d) — 건너뜀"), *Asset.AssetName.ToString(), Geom.ConvexElems.Num()));
			continue;
		}
		++WithCapsule;
		const int32 Extra = Geom.GetElementCount() - Geom.SphylElems.Num();
		AddInfo(FString::Printf(TEXT("%s: 캡슐 %d · 그 밖 %d"), *Asset.AssetName.ToString(), Geom.SphylElems.Num(), Extra));
		TestEqual(FString::Printf(TEXT("%s 충돌은 줄기 캡슐뿐(볼록 %d · 상자 %d · 구 %d)"), *Asset.AssetName.ToString(),
			Geom.ConvexElems.Num(), Geom.BoxElems.Num(), Geom.SphereElems.Num()), Extra, 0);
	}

	// 지금 있는 캡슐 나무: 참나무 Big/Mid/Small/Bush 11 + 사과나무 3.
	TestTrue(FString::Printf(TEXT("캡슐 나무 메시를 찾음(%d개, 14개 이상)"), WithCapsule), WithCapsule >= 14);
	return true;
}

#endif

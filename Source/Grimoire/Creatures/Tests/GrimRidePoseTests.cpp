#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Creatures/GrimRidePose.h"

namespace GrimRidePoseTest // 유니티 빌드 이름 충돌 방지
{
	constexpr EAutomationTestFlags RidePoseFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	const FGrimRidePoseBone* FindBone(const TArray<FGrimRidePoseBone>& Bones, FName Name)
	{
		return Bones.FindByPredicate([Name](const FGrimRidePoseBone& Bone) { return Bone.Bone == Name; });
	}
}

/**
 * 탄 자세(docs/systems/creatures 「탄 자세」): 뼈 회전 계산 + ini 의 앉은 자세 데이터가 말이 되는가.
 * 그림(안장 높이 · 다리가 몸에 묻히지 않는가)은 docs/qa/creatures 의 탑승 촬영 항목이 본다.
 */
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGrimRidePoseTest, "Grimoire.Creatures.RidePose", GrimRidePoseTest::RidePoseFlags)
bool FGrimRidePoseTest::RunTest(const FString& Parameters)
{
	using namespace GrimRidePoseTest;

	// 1. 회전 계산: 아래로 뻗은 뼈를 앞으로 — 왼쪽 축은 그대로(무릎 경첩이 안 비틀린다)
	{
		const FVector Down(0.0, 0.0, -1.0), Forward(0.0, 1.0, 0.0), Left(1.0, 0.0, 0.0);
		const FQuat Q = GrimRidePoseMath::SolveBone(Down, Forward, Left);
		TestTrue(TEXT("뼈 방향이 목표로 간다"), Q.RotateVector(Down).Equals(Forward, 1.e-3));
		TestTrue(TEXT("왼쪽 축이 그대로다"), Q.RotateVector(Left).Equals(Left, 1.e-3));

		// 왼쪽 축을 뒤로 돌리라고 하면(Side = −Y) 뼈 방향은 같고 비틀림만 90°
		const FVector Out(1.0, 0.0, 0.0);
		const FQuat Twisted = GrimRidePoseMath::SolveBone(Down, Out, FVector(0.0, -1.0, 0.0));
		TestTrue(TEXT("비틀어도 뼈 방향은 목표"), Twisted.RotateVector(Down).Equals(Out, 1.e-3));
		TestTrue(TEXT("왼쪽 축이 Side 로 간다"), Twisted.RotateVector(Left).Equals(FVector(0.0, -1.0, 0.0), 1.e-3));

		// Side 가 비면 가장 짧은 회전, 방향이 비면 그대로
		const FVector Target = FVector(0.69, 0.50, -0.52).GetSafeNormal();
		TestTrue(TEXT("Side 없음 = 가장 짧은 회전"), GrimRidePoseMath::SolveBone(Down, Target, FVector::ZeroVector).Equals(FQuat::FindBetweenNormals(Down, Target), 1.e-4));
		TestTrue(TEXT("방향 없음 = 그대로"), GrimRidePoseMath::SolveBone(Down, FVector::ZeroVector, Left).Equals(FQuat::Identity, 1.e-4));
		// Side 가 뼈 방향과 나란하면(면에 눕힐 수 없음) 가장 짧은 회전으로 물러난다
		TestTrue(TEXT("Side 가 방향과 나란 = 가장 짧은 회전"), GrimRidePoseMath::SolveBone(Down, Target, Target).Equals(FQuat::FindBetweenNormals(Down, Target), 1.e-4));
	}

	// 2. 자세 무게: 넘어가는 시간에 맞춰 0 ↔ 1, 시간이 0 이면 바로
	{
		float Weight = 0.f;
		Weight = GrimRidePoseMath::StepWeight(Weight, true, 0.1f, 0.25f);
		TestEqual(TEXT("0.1 초 뒤 무게"), Weight, 0.4f, 1.e-3f);
		Weight = GrimRidePoseMath::StepWeight(Weight, true, 1.f, 0.25f);
		TestEqual(TEXT("다 넘어가면 1"), Weight, 1.f);
		Weight = GrimRidePoseMath::StepWeight(Weight, false, 0.05f, 0.25f);
		TestEqual(TEXT("내리면 줄어든다"), Weight, 0.8f, 1.e-3f);
		TestEqual(TEXT("시간 0 = 바로"), GrimRidePoseMath::StepWeight(0.f, true, 0.f, 0.f), 1.f);
	}

	// 2-1. 윗몸이 돌아볼 각: 탈것에서 돈 각을 끝(75°)에서 자르고, 시전 · 책 띄움 무게를 곱한다(무게 0 이면 앞을 본다)
	{
		TestEqual(TEXT("끝 안쪽은 그대로"), GrimRidePoseMath::TargetTwist(40.f, 75.f, 1.f), 40.f);
		TestEqual(TEXT("끝에서 자른다"), GrimRidePoseMath::TargetTwist(143.f, 75.f, 1.f), 75.f);
		TestEqual(TEXT("왼쪽도 자른다"), GrimRidePoseMath::TargetTwist(-143.f, 75.f, 1.f), -75.f);
		TestEqual(TEXT("한 바퀴 넘는 각은 접는다"), GrimRidePoseMath::TargetTwist(350.f, 75.f, 1.f), -10.f, 1.e-3f);
		TestEqual(TEXT("시전이 끝나면 앞"), GrimRidePoseMath::TargetTwist(143.f, 75.f, 0.f), 0.f);
		TestEqual(TEXT("책이 반쯤 떠 있으면 반"), GrimRidePoseMath::TargetTwist(60.f, 75.f, 0.5f), 30.f);
	}

	// 3. ini 의 앉은 자세: 다리 여섯 뼈가 있고, 허벅지는 앞 · 바깥 · 아래, 정강이는 아래, 무릎 경첩이 두 뼈가 이루는 면에 맞고, 좌우가 거울
	{
		const UGrimRidePoseSettings* Settings = UGrimRidePoseSettings::Get();
		TestTrue(TEXT("탄 자세 켜짐"), Settings->bEnabled);
		for (const FGrimRidePoseBone& Bone : Settings->Bones)
		{
			TestFalse(FString::Printf(TEXT("%s 뼈 이름"), *Bone.Bone.ToString()), Bone.Bone.IsNone() || Bone.Child.IsNone());
			TestFalse(FString::Printf(TEXT("%s 방향"), *Bone.Bone.ToString()), Bone.Direction.IsNearlyZero());
		}
		for (const TCHAR* SideName : { TEXT("l"), TEXT("r") })
		{
			const double Out = FCString::Strcmp(SideName, TEXT("l")) == 0 ? 1.0 : -1.0;  // 왼쪽 = +X
			const FGrimRidePoseBone* Thigh = FindBone(Settings->Bones, FName(*FString::Printf(TEXT("thigh_%s"), SideName)));
			const FGrimRidePoseBone* Calf = FindBone(Settings->Bones, FName(*FString::Printf(TEXT("calf_%s"), SideName)));
			const FGrimRidePoseBone* Foot = FindBone(Settings->Bones, FName(*FString::Printf(TEXT("foot_%s"), SideName)));
			if (!TestNotNull(FString::Printf(TEXT("허벅지 %s"), SideName), Thigh) || !TestNotNull(FString::Printf(TEXT("정강이 %s"), SideName), Calf)
				|| !TestNotNull(FString::Printf(TEXT("발 %s"), SideName), Foot))
			{
				continue;
			}
			const FVector ThighDir = Thigh->Direction.GetSafeNormal();
			const FVector CalfDir = Calf->Direction.GetSafeNormal();
			TestTrue(FString::Printf(TEXT("허벅지 %s — 앞 · 바깥 · 아래"), SideName), ThighDir.Y > 0.2 && ThighDir.X * Out > 0.3 && ThighDir.Z < -0.2);
			TestTrue(FString::Printf(TEXT("정강이 %s — 아래"), SideName), CalfDir.Z < -0.8);
			TestTrue(FString::Printf(TEXT("발 %s — 앞"), SideName), Foot->Direction.GetSafeNormal().Y > 0.8);
			const FVector Hinge = FVector::CrossProduct(CalfDir, ThighDir).GetSafeNormal();
			TestTrue(FString::Printf(TEXT("무릎 경첩 %s — 허벅지 Side"), SideName), FVector::DotProduct(Hinge, Thigh->Side.GetSafeNormal()) > 0.98);
			TestTrue(FString::Printf(TEXT("무릎 경첩 %s — 정강이 Side"), SideName), FVector::DotProduct(Hinge, Calf->Side.GetSafeNormal()) > 0.98);
		}
		const FGrimRidePoseBone* ThighL = FindBone(Settings->Bones, TEXT("thigh_l"));
		const FGrimRidePoseBone* ThighR = FindBone(Settings->Bones, TEXT("thigh_r"));
		if (ThighL && ThighR)
		{
			TestTrue(TEXT("허벅지 좌우 거울"), ThighL->Direction.Equals(FVector(-ThighR->Direction.X, ThighR->Direction.Y, ThighR->Direction.Z), 1.e-3));
		}
		// 부모 먼저: 허벅지 → 정강이 → 발 순서
		const int32 ThighIndex = Settings->Bones.IndexOfByPredicate([](const FGrimRidePoseBone& Bone) { return Bone.Bone == TEXT("thigh_l"); });
		const int32 CalfIndex = Settings->Bones.IndexOfByPredicate([](const FGrimRidePoseBone& Bone) { return Bone.Bone == TEXT("calf_l"); });
		const int32 FootIndex = Settings->Bones.IndexOfByPredicate([](const FGrimRidePoseBone& Bone) { return Bone.Bone == TEXT("foot_l"); });
		TestTrue(TEXT("부모 먼저"), ThighIndex != INDEX_NONE && ThighIndex < CalfIndex && CalfIndex < FootIndex);

		// 골반 아래는 탈것 기준, 팔은 돌아본 윗몸 기준. 돌아보는 척추 뼈가 있고 끝 각이 사람 허리 범위
		TestFalse(TEXT("골반 뼈"), Settings->PelvisBone.IsNone());
		TestTrue(TEXT("돌아보는 뼈"), Settings->TwistBones.Num() >= 3);
		TestTrue(TEXT("돌아보는 끝 각"), Settings->MaxTwistDegrees >= 30.f && Settings->MaxTwistDegrees <= 90.f);
		for (const FGrimRidePoseBone& Bone : Settings->Bones)
		{
			const FString Name = Bone.Bone.ToString();
			const bool bLeg = Name.StartsWith(TEXT("thigh")) || Name.StartsWith(TEXT("calf")) || Name.StartsWith(TEXT("foot"));
			const bool bArm = Name.Contains(TEXT("arm")) || Name.StartsWith(TEXT("hand"));
			TestTrue(FString::Printf(TEXT("%s 기준(다리 = 탈것 · 팔 = 윗몸)"), *Name), (bLeg && !Bone.bTorso) || (bArm && Bone.bTorso) || (!bLeg && !bArm));
		}
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS

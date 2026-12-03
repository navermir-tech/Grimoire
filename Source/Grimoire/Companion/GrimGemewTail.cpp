#include "Companion/GrimGemewTail.h"

namespace GrimGemewTailLocal
{
	constexpr float StepSeconds = 1.f / 120.f;
	/** 이보다 오래 멈췄다 돌면(화면 밖 · 멀리) 움직임을 이어 보지 않고 새로 시작 */
	constexpr float ResetSeconds = 0.25f;

	/** 한도에 부드럽게 닿기 */
	float Soft(float Value, float Limit)
	{
		return Limit > 0.f ? Limit * FMath::Tanh(Value / Limit) : 0.f;
	}

	float ValueAt(const TArray<float>& Values, int32 Index, float Default)
	{
		return Values.IsValidIndex(Index) ? Values[Index] : Default;
	}
}

void FGrimGemewTailState::Tick(const FGrimGemewTailInput& In, const FGrimGemewTailTuning& Tuning, float DeltaSeconds)
{
	using namespace GrimGemewTailLocal;
	const int32 NumNodes = Tuning.Hz.Num();
	if (Nodes.Num() != NumNodes)
	{
		Nodes.Reset();
		Nodes.SetNum(NumNodes);
	}
	if (!bStarted || DeltaSeconds > ResetSeconds)
	{
		bStarted = true;
		TurnFast = TurnSlow = 0.f;
		VelocityFast = VelocitySlow = In.Velocity;
		for (FNode& Node : Nodes)
		{
			Node = FNode();
		}
		Bank = 0.f;
		return;
	}
	const int32 NumSteps = FMath::Max(1, FMath::CeilToInt32(DeltaSeconds / StepSeconds));
	const float Dt = DeltaSeconds / NumSteps;
	const float FastAlpha = 1.f - FMath::Exp(-Dt / FMath::Max(0.01f, Tuning.FastSeconds));
	const float SlowAlpha = 1.f - FMath::Exp(-Dt / FMath::Max(0.02f, Tuning.SlowSeconds));
	const float BankAlpha = 1.f - FMath::Exp(-Dt / FMath::Max(0.01f, Tuning.BankSeconds));
	const float WeightStep = Dt / FMath::Max(0.01f, Tuning.WeightSeconds);
	for (int32 Step = 0; Step < NumSteps; ++Step)
	{
		TurnFast += (In.TurnRate - TurnFast) * FastAlpha;
		TurnSlow += (In.TurnRate - TurnSlow) * SlowAlpha;
		VelocityFast += (In.Velocity - VelocityFast) * FastAlpha;
		VelocitySlow += (In.Velocity - VelocitySlow) * SlowAlpha;
		Weight += FMath::Clamp(In.Weight - Weight, -WeightStep, WeightStep);
		const FVector2f Change = VelocityFast - VelocitySlow;

		// 좌우: 돌기 시작엔 반대로 휘두르고, 도는 동안은 안쪽으로 휨. 옆으로 밀리면 반대쪽
		float Yaw = Tuning.TurnHold * TurnSlow - Tuning.TurnKick * (TurnFast - TurnSlow) - Tuning.Side * Change.Y;
		if (In.bFlying)
		{
			BalanceTime += Dt;
			const float Phase = UE_TWO_PI * BalanceTime / FMath::Max(0.1f, Tuning.BalanceSeconds);
			Yaw += Tuning.BalanceYaw * (0.7f * FMath::Sin(Phase) + 0.3f * FMath::Sin(Phase * 0.618f)); // 되풀이로 안 보이게 두 박자
		}
		// 위아래: 멈추면 위로(앞 쏠림을 받음), 나아가면 조금 아래
		const float Pitch = -Tuning.Brake * Change.X;
		const FVector2f Target(Soft(Yaw, Tuning.MaxYaw), Soft(Pitch, Pitch > 0.f ? Tuning.MaxUp : Tuning.MaxDown));
		for (int32 i = 0; i < NumNodes; ++i)
		{
			FNode& Node = Nodes[i];
			const float Omega = UE_TWO_PI * Tuning.Hz[i];
			const FVector2f Wanted = Target * ValueAt(Tuning.Share, i, 1.f / NumNodes);
			Node.Rate += (Omega * Omega * (Wanted - Node.Angle) - 2.f * ValueAt(Tuning.Damping, i, 0.4f) * Omega * Node.Rate) * Dt;
			Node.Angle += Node.Rate * Dt;
		}
		Bank += ((In.bFlying ? Soft(Tuning.BankPerTurn * TurnSlow * FMath::Min(1.f, VelocityFast.Size() / Tuning.BankFullSpeed), Tuning.BankMax) : 0.f) - Bank) * BankAlpha;
	}
}

FVector2f FGrimGemewTailState::GetTip() const
{
	FVector2f Sum = FVector2f::ZeroVector;
	for (const FNode& Node : Nodes)
	{
		Sum += Node.Angle;
	}
	return Sum * Weight;
}

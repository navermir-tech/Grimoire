#pragma once

#include "CoreMinimal.h"
#include "GrimGemewTail.generated.h"

/**
 * 젬냥 런타임 꼬리 값(DA_Gemew_Body 「TailDynamics」 — docs/systems/companion 「런타임 꼬리」).
 * 구운 동작의 꼬리 위에 몸의 실제 움직임(돌기 · 급정지 · 출발 · 밀림)에 대한 반응을 더한다. 겉모습만 — 복제하지 않는다.
 */
USTRUCT(BlueprintType)
struct FGrimGemewTailTuning
{
	GENERATED_BODY()

	/** 꼬리 뼈(밑동 → 끝). 비면 꺼짐 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail")
	TArray<FName> Bones;

	/** 마디(밑동 → 끝)마다 고유 진동(Hz) · 감쇠비 · 휨을 나누는 몫(합 1) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail")
	TArray<float> Hz;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail")
	TArray<float> Damping;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail")
	TArray<float> Share;

	/** 도는 동안 안쪽으로 휨(도 ÷ 도/초) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail", meta = (ClampMin = "0"))
	float TurnHold = 0.f;

	/** 돌기 시작에 반대쪽으로 휘두름(도 ÷ 도/초 변화) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail", meta = (ClampMin = "0"))
	float TurnKick = 0.f;

	/** 급정지에 위로 · 출발에 아래로(도 ÷ cm/s 변화) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail", meta = (ClampMin = "0"))
	float Brake = 0.f;

	/** 옆으로 밀린 반대쪽으로(도 ÷ cm/s 변화) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail", meta = (ClampMin = "0"))
	float Side = 0.f;

	/** 꼬리 끝까지 쌓인 휨 한도(도) — 좌우 · 위 · 아래(아래는 꼬리가 땅에 닿지 않게 작게) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail", meta = (ClampMin = "0"))
	float MaxYaw = 35.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail", meta = (ClampMin = "0"))
	float MaxUp = 25.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail", meta = (ClampMin = "0"))
	float MaxDown = 8.f;

	/** 몸 움직임 거르기(초): 빠른 쪽(떨림 빼기) · 느린 쪽(둘의 차이 = 변화) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail", meta = (ClampMin = "0.01"))
	float FastSeconds = 0.05f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail", meta = (ClampMin = "0.02"))
	float SlowSeconds = 0.2f;

	/** 날 때 느린 좌우 균형(도 · 초) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail", meta = (ClampMin = "0"))
	float BalanceYaw = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail", meta = (ClampMin = "0.1"))
	float BalanceSeconds = 1.6f;

	/** 동작 자리 이름 → 세기. 없는 동작은 0(앉기 · 잠 · 물기 — 꼬리를 땅에 두는 동작, 출발 · 멈춤 · 돌기 — 꼬리가 이미 구워짐) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail")
	TMap<FName, float> ClipWeights;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail", meta = (ClampMin = "0.01"))
	float WeightSeconds = 0.25f;

	/** 꼬리 끝 지느러미가 좌우 휨을 따라 도는 몫(구운 걷기와 같게 — 나머지는 끝 마디에서 되돌린다) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Tail", meta = (ClampMin = "0", ClampMax = "1"))
	float FinFollow = 0.25f;

	/** 날며 돌 때 몸 기울이기(도 ÷ 도/초) · 한도 · 걸리는 시간(초) · 축 높이(cm) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bank", meta = (ClampMin = "0"))
	float BankPerTurn = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bank", meta = (ClampMin = "0"))
	float BankMax = 30.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bank", meta = (ClampMin = "0.01"))
	float BankSeconds = 0.2f;

	/** 이 속도(cm/s)부터 다 기운다 — 떠서 제자리로 돌 때는 덜 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bank", meta = (ClampMin = "1"))
	float BankFullSpeed = 400.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Bank")
	float BankPivotZ = 20.f;
};

/** 한 프레임 몸 움직임(몸 기준) */
struct FGrimGemewTailInput
{
	/** 도는 빠르기(도/초, + = 오른쪽) */
	float TurnRate = 0.f;
	/** 앞 · 오른쪽 속도(cm/s) */
	FVector2f Velocity = FVector2f::ZeroVector;
	/** 이 동작에서의 세기(0 ~ 1) */
	float Weight = 0.f;
	bool bFlying = false;
};

/** 꼬리 마디 용수철 — 순수 계산(자동화 테스트 Grimoire.Companion.Math.Tail) */
struct GRIMOIRE_API FGrimGemewTailState
{
	struct FNode
	{
		/** 좌우(+ = 끝이 오른쪽) · 위아래(+ = 위) 휨(도)과 그 빠르기 */
		FVector2f Angle = FVector2f::ZeroVector;
		FVector2f Rate = FVector2f::ZeroVector;
	};
	TArray<FNode, TInlineAllocator<4>> Nodes;
	float Weight = 0.f;
	/** 몸 기울기(도, + = 오른쪽으로) */
	float Bank = 0.f;

	void Tick(const FGrimGemewTailInput& In, const FGrimGemewTailTuning& Tuning, float DeltaSeconds);

	/** 꼬리 끝까지 쌓인 휨(세기 곱함) — x 좌우 · y 위아래 */
	FVector2f GetTip() const;

private:
	float TurnFast = 0.f;
	float TurnSlow = 0.f;
	FVector2f VelocityFast = FVector2f::ZeroVector;
	FVector2f VelocitySlow = FVector2f::ZeroVector;
	float BalanceTime = 0.f;
	bool bStarted = false;
};

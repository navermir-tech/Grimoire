#pragma once

#include "CoreMinimal.h"
#include "Engine/DeveloperSettings.h"
#include "GrimRidePose.generated.h"

struct FPoseContext;

/**
 * 탄 자세의 뼈 하나(컴포넌트 공간 — 마네킹 기준 +X 왼쪽 · +Y 앞 · +Z 위, 서 있는 몸 기준. 누운 자세 FGrimSleepPoseBone 과 같은 꼴).
 * 그 뼈에서 Child 로 가는 방향을 Direction 으로 돌린다(뼈 축을 몰라도 됨).
 * Side 가 있으면 기준 자세에서 왼쪽(+X)을 보던 축이 Side 쪽을 보게 비틀림까지 정한다 — 무릎 경첩이 허벅지 · 정강이가 이루는 면에 맞는다.
 * Side 가 비면 지금 자세에서 가장 짧게 돌린다(팔 — 대기 동작의 흔들림이 남는다).
 * 방향은 탈것 기준이다(다리 · 골반은 늘 탈것 앞을 본다). bTorso 면 돌아본 윗몸 기준(팔).
 */
USTRUCT()
struct GRIMOIRE_API FGrimRidePoseBone
{
	GENERATED_BODY()

	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	FName Bone;

	/** 방향을 재는 자식 뼈 */
	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	FName Child;

	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	FVector Direction = FVector::ZeroVector;

	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	FVector Side = FVector::ZeroVector;

	/** 윗몸에 달린 뼈(팔) — 방향을 돌아본 윗몸 기준으로 읽는다 */
	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	bool bTorso = false;
};

/** 탄 자세 한 프레임(게임 스레드에서 채워 애님 프록시로 넘긴다) */
struct FGrimRidePoseFrame
{
	/** 0 = 그래프 그대로, 1 = 앉음 */
	float Weight = 0.f;
	/** 탄 사람 요 − 탈것 요(도, −180 ~ 180) — 시전하며 조준 쪽으로 돈 만큼. 골반 · 다리는 이만큼 되돌려 탈것 앞을 보게 한다 */
	float RelativeYaw = 0.f;
	/** 윗몸이 돌아본 각(도) — 시전 · 책을 띄운 동안만, MaxTwistDegrees 까지 */
	float TwistYaw = 0.f;
	/** 골반 위치를 기준 자세 자리에 둔다(설정 bPinPelvis) */
	bool bPinPelvis = true;
};

/**
 * 탈것에 탄 사람의 앉은 자세(docs/systems/creatures 「탄 자세」). 정본은 Config/DefaultGame.ini 의 [/Script/Grimoire.GrimRidePoseSettings].
 * 앉는 동작 애셋이 없어, 그래프가 낸 자세(이동이 꺼져 서서 대기) 위에 다리 · 팔 뼈 몇 개만 돌린다(임시 — 타는 동작이 생기면 그것으로 바꾼다).
 * 안장 높이는 종마다 탑승 프로필의 SaddleOffset(GrimTamingSettings) — 골반이 등 위에 오게 맞춘다.
 */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Grimoire Ride Pose"))
class GRIMOIRE_API UGrimRidePoseSettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	static const UGrimRidePoseSettings* Get() { return GetDefault<UGrimRidePoseSettings>(); }

	virtual FName GetCategoryName() const override { return TEXT("Game"); }

	/** 끄면 예전처럼 선 채 탄다 */
	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	bool bEnabled = true;

	/** 타고 내릴 때 자세가 넘어가는 시간(초) */
	UPROPERTY(Config, EditAnywhere, Category = "Pose", meta = (ClampMin = "0", Units = "s"))
	float BlendSeconds = 0.25f;

	/** 앉은 자세 — 이 뼈들을 차례로 돌린다(부모 먼저) */
	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	TArray<FGrimRidePoseBone> Bones;

	/** 골반 뼈 — 탄 사람이 조준 쪽으로 돌아도(시전) 골반 아래는 탈것 앞을 보게 이 뼈를 되돌린다 */
	UPROPERTY(Config, EditAnywhere, Category = "Twist")
	FName PelvisBone = TEXT("pelvis");

	/**
	 * 탄 동안 골반 위치를 기준 자세 자리에 둔다. 캐릭터 애님 그래프의 발 IK 는 서 있는 발 아래 가까이에 땅이 있으면 골반을 끌어내리는데,
	 * 등이 낮은 탈것(작은 개체)에서는 그 범위에 땅이 들어와 탄 사람이 탈것 몸속으로 내려앉는다. 끄면 그래프가 낸 골반 위치 그대로.
	 */
	UPROPERTY(Config, EditAnywhere, Category = "Pose")
	bool bPinPelvis = true;

	/** 윗몸을 돌아보게 하는 뼈들(부모 먼저) — 돌아본 각을 고르게 나눠 돌린다 */
	UPROPERTY(Config, EditAnywhere, Category = "Twist")
	TArray<FName> TwistBones;

	/** 윗몸이 돌아볼 수 있는 끝(도). 조준이 그보다 뒤면 팔이 마저 간다 */
	UPROPERTY(Config, EditAnywhere, Category = "Twist", meta = (ClampMin = "0", ClampMax = "120"))
	float MaxTwistDegrees = 75.f;

	/** 돌아보는 빠르기(FInterpTo) */
	UPROPERTY(Config, EditAnywhere, Category = "Twist", meta = (ClampMin = "0"))
	float TwistInterpSpeed = 8.f;
};

namespace GrimRidePoseMath
{
	/**
	 * FromDirection(지금 뼈 → 자식 방향)을 Direction 으로 옮기는 회전(컴포넌트 공간).
	 * Side 가 있으면 왼쪽 축(+X)이 Side 쪽을 보게 비틀림까지 정하고, 비거나 방향과 나란하면 가장 짧은 회전.
	 */
	GRIMOIRE_API FQuat SolveBone(const FVector& FromDirection, const FVector& Direction, const FVector& Side);

	/** 타고 내릴 때 자세 무게(0 = 그래프 그대로, 1 = 앉음)를 한 틱 옮긴다 */
	GRIMOIRE_API float StepWeight(float Weight, bool bRiding, float DeltaSeconds, float BlendSeconds);

	/** 윗몸이 돌아볼 각(도) = 탄 사람이 탈것에서 돈 각을 ±MaxTwistDegrees 로 자른 것 × 시전 · 책 띄움 무게(0 ~ 1) */
	GRIMOIRE_API float TargetTwist(float RelativeYaw, float MaxTwistDegrees, float ActiveWeight);
}

namespace GrimRidePose
{
	/** 그래프가 낸 자세 위에 앉은 자세를 Weight 만큼 입힌다(애님 워커 스레드 — 플레이어 애님 프록시가 부른다) */
	GRIMOIRE_API void Apply(FPoseContext& Output, TConstArrayView<FGrimRidePoseBone> Specs, FName PelvisBone, TConstArrayView<FName> TwistBones, const FGrimRidePoseFrame& Frame);
}

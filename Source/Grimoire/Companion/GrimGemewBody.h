#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Companion/GrimCompanionTypes.h"
#include "Companion/GrimGemewTail.h"
#include "GrimGemewBody.generated.h"

class USkeletalMesh;
class UAnimSequence;

/** 제자리 동작의 액터 움직임(프레임마다 값 — art/mascot/gemew_root_motion.py 표를 make_gemew_body.py 가 넣는다) */
USTRUCT(BlueprintType)
struct FGrimGemewRootMotion
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RootMotion")
	float Seconds = 0.f;

	/** 앞으로 간 거리(cm, 누적) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RootMotion")
	TArray<float> Dist;

	/** 돈 각(도, 누적 — 언리얼 부호: + = 오른쪽) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "RootMotion")
	TArray<float> Yaw;
};

/**
 * 젬냥 몸(리깅 메시 · 동작 · 소켓 · 메시 자리) — 에셋 DA_Gemew_Body(`Scripts/Companion/make_gemew_body.py` 가 만든다).
 * 리깅 · 동작은 다시 들어올 수 있으니(리깅 품질 세션 — 뼈 이름 · 위계는 그대로) 코드는 에셋 경로 · 이름을 모르고 이 DataAsset 만 본다.
 * 동작은 「자리 이름 → 시퀀스」 — 자리 이름은 코드의 동작 자리(Idle · Walk · … 25, UGrimGemewAnimInstance::ClipName)와 같다.
 */
UCLASS(BlueprintType)
class GRIMOIRE_API UGrimGemewBody : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	virtual FPrimaryAssetId GetPrimaryAssetId() const override { return FPrimaryAssetId(TEXT("GemewBody"), GetFName()); }

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	TSoftObjectPtr<USkeletalMesh> Mesh;

	/** 동작 자리 이름(Idle · Walk · Run · Sit · SleepCurl · SleepBelly · FetchPick · FetchCarry · FetchDrop · Alert · Talk · MouthOpen · MouthO · MouthSmile ·
	 *  Sulk · WingFlap · Blink · Greet · Startle · Hover · FlyForward · Glide · TakeOff · Land · Trot) → 시퀀스. 빠진 자리는 기준 자세 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	TMap<FName, TSoftObjectPtr<UAnimSequence>> Anims;

	/** 메시 자리(캡슐 바닥 기준 cm) · 돌림(머리가 액터 +X) · 크기 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	FVector MeshOffset = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	FRotator MeshRotation = FRotator(0.f, -90.f, 0.f);

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0.01"))
	float MeshScale = 1.f;

	/** 물건을 무는 소켓(뼈) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	FName MouthSocket = TEXT("mouth_socket");

	/** 고개 돌리기 뼈(목 · 머리) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	FName NeckBone = TEXT("spine_010");

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body")
	FName HeadBone = TEXT("spine_011");

	/**
	 * 걸음 동작 1배속에서 발이 안 미끄러지는 땅 속도(cm/s — 젬냥 속도 사다리, 리깅이 구운 값). 동작이 바뀌면 같이 맞춘다.
	 * 한 발씩 걷기 22 · 트롯 100(쓸 수 있는 86 ~ 120) · 갤럽 204(240 까지) · 나르기 18.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "1"))
	float WalkAnimSpeed = 22.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "1"))
	float TrotAnimSpeed = 100.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "1"))
	float RunAnimSpeed = 204.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "1"))
	float CarryAnimSpeed = 18.f;

	/** 이 속도부터 트롯 · 갤럽 동작(올라갈 때). 내려올 때는 GaitHysteresis 만큼 낮게 — 문턱은 빈 속도대(31 ~ 86 · 120 ~ 180) 안에 둔다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "0"))
	float TrotAnimMinSpeed = 45.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "0"))
	float RunAnimMinSpeed = 150.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "0"))
	float GaitHysteresis = 12.f;

	/** 걸음 재생 배율 한도(가감속 중 빈 속도대를 지날 때만 1 에서 벗어난다) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "0.1"))
	float MinGaitRate = 0.75f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "0.1"))
	float MaxGaitRate = 1.33f;

	/**
	 * 앞으로 날기 날갯짓 박자: 재생 배율 = 나는 속도 ÷ 이 기준 속도(cm/s), MinFlyRate ~ MaxFlyRate 로 자른다(활공 · 떠 있기 · 뛰어오르기 · 내려앉기는 1).
	 * 리깅 기준: 800 cm/s 에서 초당 4.5 번(날개 끝 쓸림 0.53 m · Strouhal 0.3). 12-03 판 FlyForward 는 16 f 에 세 번(4.5 Hz).
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "0"))
	float FlyAnimSpeed = 800.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "0.1"))
	float MinFlyRate = 0.81f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "0.1"))
	float MaxFlyRate = 1.19f;

	/** 동작 자리 이름(WalkStart · WalkStop · WalkStopR · Turn* · SitUp) → 액터 움직임. 비면 예전처럼 바로 걷고 바로 선다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Step")
	TMap<FName, FGrimGemewRootMotion> RootMotion;

	/** 걷기 한 주기(초) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Step", meta = (ClampMin = "0.1"))
	float WalkCycleSeconds = 1.0833f;

	/** 출발이 끝날 때의 걷기 위상 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Step", meta = (ClampMin = "0", ClampMax = "1"))
	float WalkStartEndPhase = 0.6923f;

	/** 오른발 멈춤이 나오는 걷기 위상 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Step", meta = (ClampMin = "0", ClampMax = "1"))
	float WalkStopRPhase = 0.5385f;

	/** 서서 이만큼 지나면 앉는다(초) — 서버도 같은 값으로 일어서기를 먼저 튼다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Step", meta = (ClampMin = "1"))
	float SitAfterSeconds = 10.f;

	/** 움직이며 도는 빠르기: 남은 각 × 이 값(도/초), MaxTurnRate 까지 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Step", meta = (ClampMin = "0.5"))
	float TurnSharpness = 6.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Step", meta = (ClampMin = "30"))
	float MaxTurnRate = 600.f;

	/** 이 각 넘게 돌아야 하면 제자리 돌기 동작 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Step", meta = (ClampMin = "0"))
	float TurnInPlaceMinYaw = 20.f;

	/** 웅크려 잘 때 얼굴이 액터 앞에서 돌아가 있는 각 — 모닥불을 볼 때 이만큼 돌려 눕는다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Step")
	float SleepCurlFaceYaw = 180.f;

	/** 앉기 · 잠으로 들고 나는 섞기(초) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Step", meta = (ClampMin = "0.05"))
	float RestBlendSeconds = 0.6f;

	/** 제자리 돌기 축 — 액터 원점에서 앞으로(cm, art/mascot/gemew_root_motion.py 의 pivot = 허벅지 · 앞허벅지 머리 가운데) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Step")
	float TurnPivotX = 15.3f;

	/** 뛰어오르기에서 웅크려 박찰 때까지(초) — 그동안 액터는 제자리(뛰어오르기 24 프레임 중 발이 떨어지는 때) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Step", meta = (ClampMin = "0"))
	float TakeOffPushSeconds = 0.33f;

	/** 앉기 · 잠에서 일어나 걷기 시작할 때 섞기(초) — 길면 일어나기 전에 몸이 나아가 발이 밀린다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Step", meta = (ClampMin = "0.05"))
	float RiseBlendSeconds = 0.35f;

	/** 런타임 꼬리 — 몸이 돌고 멈추고 밀릴 때의 반응(구운 꼬리 위에 더함) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TailDynamics")
	FGrimGemewTailTuning TailDynamics;

	const FGrimGemewRootMotion* FindRootMotion(EGrimGemewStep Step) const;
	float GetWalkRate(float Speed) const { return FMath::Clamp(Speed / FMath::Max(1.f, WalkAnimSpeed), MinGaitRate, MaxGaitRate); }

	/** 이 에셋이 가리키는 메시 · 동작 경로(미리 싣기) */
	TArray<FSoftObjectPath> GetAssetPaths() const;
};

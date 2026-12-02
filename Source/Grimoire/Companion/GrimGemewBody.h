#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GrimGemewBody.generated.h"

class USkeletalMesh;
class UAnimSequence;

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
	 * 한 발씩 걷기 28 · 트롯 100(쓸 수 있는 86 ~ 120) · 갤럽 180(240 까지) · 나르기 18.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "1"))
	float WalkAnimSpeed = 28.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "1"))
	float TrotAnimSpeed = 100.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "1"))
	float RunAnimSpeed = 180.f;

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
	 * 리깅 기준: 800 cm/s 에서 초당 4.5 번(날개 끝 쓸림 0.53 m · Strouhal 0.3). 지금 FlyForward 는 옛 판(24 f · 4 Hz)이라 4 Hz 가 800 에서 4.5 Hz 가 되는 710,
	 * 리깅 2 단계의 새 FlyForward(800 cm/s 기준 16 f 에 세 번)가 들어오면 800 으로 이 한 칸만 바꾼다.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "0"))
	float FlyAnimSpeed = 710.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "0.1"))
	float MinFlyRate = 0.81f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gait", meta = (ClampMin = "0.1"))
	float MaxFlyRate = 1.19f;

	/** 이 에셋이 가리키는 메시 · 동작 경로(미리 싣기) */
	TArray<FSoftObjectPath> GetAssetPaths() const;
};

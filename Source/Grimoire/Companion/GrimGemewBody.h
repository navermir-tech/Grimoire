#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "GrimGemewBody.generated.h"

class USkeletalMesh;
class UAnimSequence;

/**
 * 젬냥 몸(리깅 메시 · 동작 · 소켓 · 메시 자리) — 에셋 DA_Gemew_Body(`Scripts/Companion/make_gemew_body.py` 가 만든다).
 * 리깅 · 동작은 다시 들어올 수 있으니(리깅 품질 세션 — 뼈 이름 · 위계는 그대로) 코드는 에셋 경로 · 이름을 모르고 이 DataAsset 만 본다.
 * 동작은 「자리 이름 → 시퀀스」 — 자리 이름은 코드의 동작 자리(Idle · Walk · … 24, UGrimGemewAnimInstance::ClipName)와 같다.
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
	 *  Sulk · WingFlap · Blink · Greet · Startle · Hover · FlyForward · Glide · TakeOff · Land) → 시퀀스. 빠진 자리는 기준 자세 */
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

	/** 걷기 · 뛰기 동작 1배속에서 발이 안 미끄러지는 속도(cm/s) · 이 속도부터 뛰기 동작 — 동작이 바뀌면 같이 맞춘다 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "1"))
	float WalkAnimSpeed = 110.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "1"))
	float RunAnimSpeed = 420.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Body", meta = (ClampMin = "0"))
	float RunAnimMinSpeed = 380.f;

	/** 이 에셋이 가리키는 메시 · 동작 경로(미리 싣기) */
	TArray<FSoftObjectPath> GetAssetPaths() const;
};

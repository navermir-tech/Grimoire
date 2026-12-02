#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/GrimSaveTypes.h"
#include "Companion/GrimCompanionTypes.h"
#include "GrimCompanionComponent.generated.h"

class AGrimGemew;
class FGrimCompanionControls;
class APawn;
class APlayerController;
class APlayerState;
class UGrimQuestComponent;
class SWidget;
class STextBlock;
enum class EGrimQuestNotice : uint8;

/**
 * 주인 쪽 젬냥 몫(docs/systems/companion) — PlayerState 에 런타임으로 붙는다(UGrimCompanionSubsystem, 이름 고정 GrimCompanion — 퀘스트 컴포넌트와 같은 방식).
 *  - 서버: 세이브(Player 「Companion.Gemew」 — 캐릭터에 묶임) · 첫 만남(튜토리얼 단계 사건) · 젬냥 액터 만들기 · 지우기(나가면 같이 사라짐).
 *  - 클라이언트 → 서버 요청: 쓰다듬기 · 먹이 · 이름 · 기다려 / 따라와(요청만 — 바꾸는 것은 서버).
 *  - 서버 → 주인 클라이언트: 대사(자막 · 목소리) — 주인 기기에서만. 대화 · 컷신 중이면 그 기기가 말하지 않는다.
 */
UCLASS(ClassGroup = (Grimoire), meta = (BlueprintSpawnableComponent))
class GRIMOIRE_API UGrimCompanionComponent : public UActorComponent, public IGrimSaveParticipant
{
	GENERATED_BODY()

public:
	UGrimCompanionComponent();

	static const FName ComponentName;

	/** 폰 · 컨트롤러 · PlayerState 어느 것이든 */
	static UGrimCompanionComponent* FindForActor(const AActor* Actor);

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	// IGrimSaveParticipant
	virtual EGrimSaveScope GetSaveScope() const override { return EGrimSaveScope::Player; }
	virtual FName GetSaveId() const override { return TEXT("Companion.Gemew"); }
	virtual int32 GetSaveVersion() const override { return 1; }
	virtual void WriteSaveData(FArchive& Ar) override;
	virtual void ReadSaveData(FArchive& Ar, int32 Version) override;

	APlayerState* GetPlayerState() const;
	APawn* GetPawn() const;
	AGrimGemew* GetGemew() const { return Gemew; }
	const FGrimGemewRecord& GetRecord() const { return Record; }

	// ── 서버 ──

	/** 서버: 만난다. bFollowNow = 첫 밤 없이 바로 따라온다(콘솔 · 튜토리얼 밖) */
	void ServerMeet(bool bFollowNow);

	/** 서버: 젬냥이 없으면 만든다(만났고 폰이 있으면) */
	void ServerEnsureGemew();

	/** 서버: 젬냥이 바뀐 기록을 돌려준다(이름 · 기분 · 유대 · 본 종) */
	FGrimGemewRecord& GetRecordMutable() { return Record; }

	/** 서버: 주인 기기로 대사 한 줄(행 이름). 리슨 서버 호스트면 바로 */
	void SendLine(FName RowName);

	/** 서버: 주인 기기에 이름 짓기를 청한다(이름 창 — Q356) */
	void SendNamePrompt();

	// ── 클라이언트 → 서버 ──

	/** 요청: Wait · Follow · Pet(F 짧게 · 동행 메뉴 — FGrimCompanionControls) */
	UFUNCTION(Server, Reliable)
	void Server_Command(FName Command);

	UFUNCTION(Server, Reliable)
	void Server_Feed(FName ItemId);

	UFUNCTION(Server, Reliable)
	void Server_SetName(const FString& NewName);

	// ── 서버 → 주인 클라이언트 ──

	UFUNCTION(Client, Reliable)
	void Client_Line(FName RowName);

	UFUNCTION(Client, Reliable)
	void Client_NamePrompt();

	/** 이 기기에서 마지막으로 낸 자막(점검 · 덤프) — 주인 기기만 채워진다 */
	const FString& GetLastSubtitle() const { return LastSubtitle; }
	int32 GetSubtitleCount() const { return SubtitleCount; }
	int32 GetBlockedLineCount() const { return BlockedLineCount; }

	/** 주인 기기: 안내 한 줄(자막 자리) */
	void ShowHint(const FString& Text);

	/** 주인 기기의 조작(F 길게 메뉴 · 이름 창). 주인 기기가 아니면 nullptr */
	FGrimCompanionControls* GetControls() const { return Controls.Get(); }

	/** 주인 기기의 플레이어 컨트롤러(아니면 nullptr) */
	APlayerController* GetLocalController() const;

	/** 이 기기에서 말을 막나(대화 창 · 컷신 — 시네마틱 모드) */
	bool IsSpeechBlockedLocal() const;

protected:
	UFUNCTION()
	void OnRep_Gemew();

private:
	void ShowLineLocal(FName RowName);
	void ShowSubtitle(const FString& Speaker, const FString& Text, float Seconds);
	void HideSubtitle();
	void ServerPoll();
	void TryBindQuest();
	void HandleQuestNotice(UGrimQuestComponent* Quest, EGrimQuestNotice Notice, FName QuestId, int32 Step);
	FVector FindFirstNightSpot(float& OutYaw) const;
	bool IsTutorialInProgress() const;
	void PullRecordFromGemew();

	UPROPERTY(ReplicatedUsing = OnRep_Gemew)
	TObjectPtr<AGrimGemew> Gemew;

	FGrimGemewRecord Record;
	bool bRecordLoaded = false;
	bool bQuestBound = false;
	bool bOwnerWasSleeping = false;
	FTimerHandle PollTimer;
	FTimerHandle SubtitleTimer;

	// 주인 기기
	FString LastSubtitle;
	int32 SubtitleCount = 0;
	int32 BlockedLineCount = 0;
	TSharedPtr<SWidget> SubtitleWidget;
	TSharedPtr<STextBlock> SubtitleText;
	TSharedPtr<FGrimCompanionControls> Controls;
};

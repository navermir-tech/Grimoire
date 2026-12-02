#pragma once

#include "CoreMinimal.h"
#include "Widgets/SWidget.h"

class APlayerController;
class SBorder;
class SEditableTextBox;
class STextBlock;
class UGrimCompanionComponent;

/** 동행 원형 메뉴 칸(위부터 시계 방향) */
enum class EGrimGemewMenuChoice : uint8
{
	Pet,
	WaitOrFollow,
	Feed,
	Name,
	Num,
	None = 255
};

/**
 * 주인 기기의 젬냥 조작(Q356 — docs/systems/companion 「조작」). UObject 가 아닌 도우미 — UGrimCompanionComponent 가 주인 기기에서만 만든다.
 *  - F 짧게 = 쓰다듬기(떼는 순간 요청), F 길게(MenuHoldSeconds) = 동행 원형 메뉴: 쓰다듬기 · 기다려 / 따라와 · 먹이 · 이름.
 *    메뉴가 떠 있는 동안 마우스를 그 쪽으로 밀면 칸이 골라지고(시점은 멈춤) F 를 떼면 한다. 1 ~ 4 키로 바로 고를 수도 있다.
 *  - F 가 젬냥을 가리킬 때만 잡는다 — 가방 위젯과 같은 차례(주울 것 → 냄비 → F 대상 중 가장 가까운 것)로 다시 골라 본다.
 *  - 이름 창: 글 입력 · 「정하기」 · 「나중에」(첫 아침에 서버가 청한다 · 메뉴 「이름」).
 * 요청은 모두 컴포넌트의 서버 RPC(Server_Command · Server_Feed · Server_SetName)로 — 바꾸는 것은 서버.
 */
class GRIMOIRE_API FGrimCompanionControls : public TSharedFromThis<FGrimCompanionControls>
{
public:
	explicit FGrimCompanionControls(UGrimCompanionComponent* InOwner);
	~FGrimCompanionControls();

	void Tick(APlayerController* PC, float DeltaSeconds);

	void OpenNameWindow(APlayerController* PC);
	void CloseNameWindow(APlayerController* PC);
	bool IsNameWindowOpen() const { return NameWidget.IsValid(); }

	/** 이름 창 「나중에」 — 닫고 안내 한 줄 */
	void ChooseLater(APlayerController* PC);

	/** 이름 창에 글을 넣고 정한다(점검 콘솔) */
	void SubmitNameForTest(APlayerController* PC, const FString& Name);

	bool IsMenuOpen() const { return MenuWidget.IsValid(); }
	EGrimGemewMenuChoice GetHighlighted() const { return Highlighted; }

	/** 점검 콘솔: F 를 Seconds 만큼 누른 것처럼(실제 키와 같은 길). Pick = 메뉴가 뜨면 고를 칸(None = 마우스 그대로) */
	void SimulateHold(float Seconds, EGrimGemewMenuChoice Pick);

	/** 칸 하나를 한다(메뉴 · 점검) */
	void Execute(APlayerController* PC, EGrimGemewMenuChoice Choice);

	static const TCHAR* ChoiceName(EGrimGemewMenuChoice Choice);

private:
	bool IsGemewTheTarget(APlayerController* PC) const;
	bool IsInteractDown(APlayerController* PC) const;
	void OpenMenu(APlayerController* PC);
	void CloseMenu(APlayerController* PC);
	void RefreshMenu();
	FString ChoiceLabel(EGrimGemewMenuChoice Choice) const;
	FName PickFood() const;
	void SetUIInput(APlayerController* PC, bool bUI, TSharedPtr<SWidget> Focus);

	TWeakObjectPtr<UGrimCompanionComponent> Owner;

	// F 누름
	bool bWasDown = false;
	bool bArmed = false;
	double PressTime = 0.0;
	double SimDownUntil = -1.0;
	EGrimGemewMenuChoice SimPick = EGrimGemewMenuChoice::None;

	// 원형 메뉴
	TSharedPtr<SWidget> MenuWidget;
	TArray<TSharedPtr<SBorder>> MenuCells;
	TArray<TSharedPtr<STextBlock>> MenuTexts;
	FVector2D MouseSum = FVector2D::ZeroVector;
	EGrimGemewMenuChoice Highlighted = EGrimGemewMenuChoice::None;

	// 이름 창
	TSharedPtr<SWidget> NameWidget;
	TSharedPtr<SEditableTextBox> NameBox;
};

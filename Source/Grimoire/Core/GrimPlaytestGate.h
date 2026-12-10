#pragma once

#include "CoreMinimal.h"

/** Grim.Play.Run 한 줄을 하기 전에 — 화면에 떠 있는 창을 사람처럼 먼저 다루는가 */
enum class EGrimPlayGate : uint8
{
	/** 그대로 한다 */
	Go,
	/** 젬냥 이름 창이 떠 있다 — 사람은 걷거나 누르기 전에 「나중에」를 누른다 */
	NameLater,
};

/**
 * 각본 걸음과 창의 규칙(2026-12-09 — 이름 창이 열린 채 각본이 걸었다: 각본 입력은 PlayerController::InputKey 로 들어가
 * 창(입력 UI 전용)을 지나쳤지만, 사람의 W 는 창의 글 칸에 「w」로 들어간다).
 * - 이름 창이 떠 있으면 키 · 마우스를 넣는 줄(walk · look · pitch · key)은 먼저 「나중에」를 누른다. `name` 줄은 창을 직접 다룬다.
 * - 이름 창이 없으면 그대로 한다(대화 창처럼 입력을 UI 로 돌리는 다른 창은 그 창이 키를 받으니 손대지 않는다).
 */
struct FGrimPlayGate
{
	static EGrimPlayGate Decide(const FString& Verb, bool bNameWindowOpen)
	{
		// 키 · 마우스를 넣는 줄만 — wait · shot · say 는 창이 떠 있어도 그대로(창을 찍어 볼 수 있다), name 은 창을 직접 다룬다
		const bool bPresses = Verb == TEXT("walk") || Verb == TEXT("look") || Verb == TEXT("pitch") || Verb == TEXT("key");
		return bNameWindowOpen && bPresses ? EGrimPlayGate::NameLater : EGrimPlayGate::Go;
	}
};

#pragma once

#include "CoreMinimal.h"

/** 자동 플레이어(GrimPlaytestBot.cpp)를 밖에서 볼 때 — 신전 각본(Grim.Play.Run)의 bot 줄이 싸움이 끝나기를 기다린다 */
namespace GrimPlaytestBot
{
	/** Grim.Bot.Run · Grim.Bot.Here 가 돌고 있나(개발 빌드만, 출시 빌드는 늘 false) */
	GRIMOIRE_API bool IsRunning();
}

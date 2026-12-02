#include "Survival/GrimSurvivalTags.h"

namespace GrimSurvivalTags
{
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Hungry, "Status.Hungry", "배고픔이 임계값 아래. HP 자연 회복 · 마나 회복 정지");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Starving, "Status.Starving", "배고픔 0. HP 가 서서히 줄어든다");

	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Chilly, "Status.Chilly", "추위 모자람 1 — 쌀쌀함. 이동 · 시전 조금 느려짐");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Hypothermia, "Status.Hypothermia", "추위 모자람 2 이상 — 저체온. 이동 · 시전 느려짐, 피곤함 가속");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Hypothermia_Severe, "Status.Hypothermia.Severe", "추위 모자람 3 이상 — 심한 저체온. HP 감소");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Warm, "Status.Warm", "더위 모자람 1 — 더움. 마나 소모 조금 늘어남");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Hyperthermia, "Status.Hyperthermia", "더위 모자람 2 이상 — 과열. 마나 소모 늘어남, 피곤함 가속");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Hyperthermia_Severe, "Status.Hyperthermia.Severe", "더위 모자람 3 이상 — 열사병. HP 감소");

	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Tired, "Status.Tired", "피곤함 50 이상 — 지침. 시전 시간이 있는 마법이 느려지고 맞혀도 가끔 빗나간다(「MISS」 — Q132)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Exhausted, "Status.Exhausted", "피곤함 80 이상 — 탈진. 달리기 · 마법 시전 불가, 지친 걸음(R29)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Sleeping, "Status.Sleeping", "자는 중(침대 · 침낭). 움직이지 못한다");

	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Downed, "Status.Downed", "HP 0 — 쓰러짐. 동료가 일으키지 않으면 사망 후 부활");

	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Sick, "Status.Sick", "질병(하위 태그가 종류). 치료 GE(Effect.Cure.Disease)가 이 태그를 주는 GE 를 지운다");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Sick_Stomach, "Status.Sick.Stomach", "배탈 — 날것 섭취. 배고픔이 빨리 준다");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Sick_Cold, "Status.Sick.Cold", "감기 — 추위 모자람 3 이상이 5분(R29 · Q115). 마나 회복 감소");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Sick_Fever, "Status.Sick.Fever", "열병 — 더위 모자람 3 이상이 5분(R29 · Q115). 마나 회복 감소 + 피곤함이 빨리 쌓임(Q190)");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Effect_Cure_Disease, "Effect.Cure.Disease", "질병을 모두 낫게 하는 GE(UGrimCureDiseaseEffect) — 해독 물약 · 신성 치료 마법(Q190)");

	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Status_Bleeding, "Status.Bleeding", "출혈(Q295) — 상처 하나마다 GE 하나(UGrimBleedingEffect), 상처마다 HP 가 준다. 붕대 · 신성 치료(쿠라)가 멎게 한다");
	UE_DEFINE_GAMEPLAY_TAG_COMMENT(Effect_Cure_Bleeding, "Effect.Cure.Bleeding", "출혈을 모두 멎게 하는 GE(UGrimStopBleedingEffect) — 붕대 · 쿠라(Q295 · Q296)");
}

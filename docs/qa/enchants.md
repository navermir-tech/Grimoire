# QA — 인챈트 · 각인대

[QA 절차](../dev/qa) · 기획 [인챈트 목록 · 밸런스](../spec/enchants) · [장비 — 인챈트](../spec/equipment#인챈트-—-강화-r19), 설계 [인챈트 · 각인대](../systems/enchant). 마지막 실행 **2026-12-09**(브랜치 `claude/lane-e-enchant-bde67a` — [M5 갈래 E](../systems/m5-plan#lane-e)).

다시 돌리기: 자동화 `Automation RunTests Grimoire.Enchant`, 2인 `powershell -File Scripts\Enchant\net_check_enchant.ps1`, 화면 `powershell -File Scripts\Enchant\capture_enchant.ps1`.

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-ENC-001 | R19 · Q23 · Q54 | 각인대 탭에 후보 3개가 인챈트 하나씩만 보이고(묶음 꼬리표 · 값 · 가방 수), 다시 열어도 같다. 같은 씨앗이면 같은 후보, 클라이언트 화면 = 서버 굴림 | ③ `capture_enchant.ps1`(각인대를 놓고 「불 증폭」 씨앗 → `Grim.Base.Bag EnchantTable` → 찍기) · ① `Grimoire.Enchant.Roll` · ④ `net_check_enchant.ps1` 의 「후보 같음」 | 후보 줄 셋 「… Ⅰ — … 〔증폭 묶음 — 하나만〕」, 값 줄, 장비 7종 모두 후보 셋 · 켠 줄 · 그 부위만, 클라이언트 `enchantcheck` 후보 = 서버 `EnchantWant` 후보 | ⏳ | |
| QA-ENC-002 | R19 · R13 | 두 사람: 참가자가 화면과 같은 RPC 로 새기면 각인석 · 재료 · 마나가 줄고 완드에 붙는다. 서버 · 클라이언트가 같게 보고, 저장 → 다시 읽기 뒤에도 남는다. 칸이 차면 다시 새기기가 막힌다 | ④ `Scripts\Enchant\net_check_enchant.ps1` | 덤프 셋(새기기 전 · 뒤 · 다시 읽은 뒤)이 두 쪽 같음, 각인석 5 → 4, 「「불 증폭 Ⅰ」을(를) 새겼다 (됨)」 · 「인챈트 칸이 다 찼다 (막힘)」, `NETCHECK_RESULT fail=0` | ⏳ | |
| QA-ENC-003 | R19 | 완료 기준: 「불 증폭 Ⅰ」이 붙으면 불 마법이 8 % 세진다(실제 GAS 피해 계산), 물 마법은 그대로, 부러진 완드는 효과 꺼짐 | ① `Grimoire.Enchant.FireAmplify` · ④ 서버 덤프 `fireScale` | 불 피해 ×1.08(±0.01), 물 같음, 값 각인석 1 · 마나초 1 · 마나 30, 서버 `enchantstat Fire.Power=8 fireScale=1.080` | ⏳ | |
| ~~QA-ENC-004~~ | R28 | ~~지우기(에라도)~~ | — | — | ⏸ 만들지 않음(오픈 베타 범위 밖 — [시스템 「아직 없는 것」](../systems/enchant#아직-없는-것-·-다음)) | |
| QA-ENC-005 | R19 | 서버 판정: 각인석 · 재료 · 마나가 모자라거나 · 화면이 본 후보가 다르거나 · 칸이 찼거나 · 멀면 거절하고 아무것도 줄지 않는다 | ① `Grimoire.Enchant.Reject` | 까닭마다 `NotEnoughStone` · `NotEnoughMaterial` · `NotEnoughMana` · `CandidateChanged` · `SlotsFull` · `TooFar`, 가방 · 마나 · 완드 · 씨앗 그대로 | ⏳ | |
| QA-ENC-006 | Q16 · Q54 | 함께 못 하는 묶음: 한 장비에 같은 묶음 둘(덤 포함)이 없고 온기 ↔ 서늘함이 같이 안 붙는다. 이미 붙은 묶음은 후보에서 빠지고 까닭 줄이 나온다 | ① `Grimoire.Enchant.Roll`(칸 둘 가정 · 덤 확률 1 · 500 씨앗) | 충돌 0, 온기가 있으면 서늘함 후보 0, 빠진 묶음 목록에 체온(서늘함) | ⏳ | |
| QA-ENC-007 | R18 · Q54 | 견고는 그 장비만 덜 닳게(Ⅰ ×0.8), 수호 · 마나 샘은 능력치 GE 로 | ① `Grimoire.Enchant.Reject`(뒤쪽) · `Grimoire.Enchant.Math` | 견고 두건 10 → 8, 견고 없는 옷 10, 불 받는 피해 −8, 마나 샘 주기 GE 하나 | ⏳ | |
| QA-ENC-008 | R19 · Q52 | 값 · 상한: 위력은 더하고(속성 + 마법 전체), 받는 피해는 곱하고 바닥 50 %, 인챈트 ID 마다 쌓기 상한 | ① `Grimoire.Enchant.Math` | ×1.08 · ×1.11 · ×0.92 · ×0.72 · 바닥 ×0.5, 불 증폭 Ⅲ 둘 = 20, 보호 Ⅲ 셋 = −20 | ⏳ | |
| QA-ENC-009 | Q51 | 표: 52줄 · 켠 32 · 단계 3 · 문제 없음, 켠 줄 능력치는 모두 효과 코드가 있음, 장비 7종 칸 1 · Ⅰ, 기본 완드 400 · 참나무 600 | ① `Grimoire.Enchant.Table` | 통과 | ⏳ | |
| QA-ENC-010 | R19 | 세이브 v3: 칸의 인챈트 · 씨앗이 남고 다시 읽으면 효과가 다시 걸린다. v2 는 씨앗을 그대로 둔다 | ① `Grimoire.Enchant.Save` · ④ `net_check_enchant.ps1` 덤프③ | 인챈트 · 씨앗 424242 · Fire.Power 8, v2 씨앗 777 그대로 | ⏳ | |

# QA — 인챈트 · 각인대

[QA 절차](../dev/qa) · 기획 [인챈트 목록 · 밸런스](../spec/enchants) · [장비 — 인챈트](../spec/equipment#인챈트-—-강화-r19), 설계 [인챈트 · 각인대](../systems/enchant). 마지막 실행 **2026-12-09**(브랜치 `claude/lane-e-enchant-bde67a` — [M5 갈래 E](../systems/m5-plan#lane-e)).

자동화 묶음 `Grimoire.Enchant+Grimoire.Magic+Grimoire.Base+Grimoire.Items+Grimoire.Save+Grimoire.Answers2` 107/107(12-09. 첫 실행의 `Grimoire.Base.Shelter` 실패는 [BUG-012](./bugs) 가끔 실패 — 다시 돌리니 통과).

다시 돌리기: 자동화 `Automation RunTests Grimoire.Enchant`, 2인 `powershell -File Scripts\Enchant\net_check_enchant.ps1`, 화면 `powershell -File Scripts\Enchant\capture_enchant.ps1`.

각인대 겉모습(임시 — 돌 받침 · 책 · 떠 있는 각인석, 상자 셋)은 이 화면에서 어두운 격자 상자로 보인다(색이 안 입혀짐) — 아트는 뒤로:

![각인대 — 세계](/qa/enchant-table-world.jpg)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-ENC-001 | R19 · Q23 · Q54 | 각인대 탭에 후보 3개가 인챈트 하나씩만 보이고(묶음 꼬리표 · 값 · 가방 수), 다시 열어도 같다. 같은 씨앗이면 같은 후보, 클라이언트 화면 = 서버 굴림 | ③ `capture_enchant.ps1`(각인대를 놓고 「불 증폭」 씨앗 → `Grim.Base.Bag EnchantTable` → 찍기) · ① `Grimoire.Enchant.Roll` · ④ `net_check_enchant.ps1` 의 「후보 같음」 | 후보 줄 셋 「… Ⅰ — … 〔증폭 묶음 — 하나만〕」, 값 줄, 장비 7종 모두 후보 셋 · 켠 줄 · 그 부위만, 클라이언트 `enchantcheck` 후보 = 서버 `EnchantWant` 후보 | ✅ Claude 12-09 — 화면: 후보 「바람 증폭 Ⅰ」·「견고 Ⅰ」·「불 증폭 Ⅰ」 셋, 줄마다 〔… 묶음 — 하나만〕, 값 줄 「각인석 1(가방 5) · 마나초 1(가방 3) · 마나 30(지금 100)」. 2인: 서버 굴림 = 클라이언트 후보(씨앗 1 · `Amplify.Wind:1,Durable:1,Amplify.Fire:1`). 자동화 `Roll` 통과 | ![각인대 후보](/qa/enchant-table-candidates.jpg) `Saved/EnchantCapture/00_candidates.png` |
| QA-ENC-002 | R19 · R13 | 두 사람: 참가자가 화면과 같은 RPC 로 새기면 각인석 · 재료 · 마나가 줄고 완드에 붙는다. 서버 · 클라이언트가 같게 보고, 저장 → 다시 읽기 뒤에도 남는다. 칸이 차면 다시 새기기가 막힌다 | ④ `Scripts\Enchant\net_check_enchant.ps1` | 덤프 셋(새기기 전 · 뒤 · 다시 읽은 뒤)이 두 쪽 같음, 각인석 5 → 4, 「「불 증폭 Ⅰ」을(를) 새겼다 (됨)」 · 「인챈트 칸이 다 찼다 (막힘)」, `NETCHECK_RESULT fail=0` | ✅ Claude 12-09 — `NETCHECK_RESULT fail=0`. 덤프 셋이 두 쪽 같음(① 씨앗 1 · 각인석 5 · 빈 완드 ② 씨앗 2001329407 · 각인석 4 · `Amplify.Fire:1` ③ 저장 뒤 씨앗을 777 로 흩뜨리고 다시 읽으니 ②와 같음). 클라이언트 「「불 증폭 Ⅰ」을(를) 새겼다 (됨)」 · 「인챈트 칸이 다 찼다 (막힘)」 | `Saved/NetCheckEnchant/server.log` · `client.log` |
| QA-ENC-003 | R19 | 완료 기준: 「불 증폭 Ⅰ」이 붙으면 불 마법이 8 % 세진다(실제 GAS 피해 계산), 물 마법은 그대로, 부러진 완드는 효과 꺼짐 | ① `Grimoire.Enchant.FireAmplify` · ④ 서버 덤프 `fireScale` | 불 피해 ×1.08(±0.01), 물 같음, 값 각인석 1 · 마나초 1 · 마나 30, 서버 `enchantstat Fire.Power=8 fireScale=1.080` | ✅ Claude 12-09 — 자동화 `FireAmplify` 통과(불 ×1.08, 물 같음, 부러지면 꺼짐). 2인 서버 `enchantstat Fire.Power=8 fireScale=1.080`, 화면 실행도 같은 줄. 새긴 뒤 화면에 붙은 것 · 칸 1/1 · 묶음 알림 줄 | ![새긴 뒤](/qa/enchant-table-enchanted.jpg) |
| ~~QA-ENC-004~~ | R28 | ~~지우기(에라도)~~ | — | — | ⏸ 만들지 않음(오픈 베타 범위 밖 — [시스템 「아직 없는 것」](../systems/enchant#아직-없는-것-·-다음)) | |
| QA-ENC-005 | R19 | 서버 판정: 각인석 · 재료 · 마나가 모자라거나 · 화면이 본 후보가 다르거나 · 칸이 찼거나 · 멀면 거절하고 아무것도 줄지 않는다 | ① `Grimoire.Enchant.Reject` | 까닭마다 `NotEnoughStone` · `NotEnoughMaterial` · `NotEnoughMana` · `CandidateChanged` · `SlotsFull` · `TooFar`, 가방 · 마나 · 완드 · 씨앗 그대로 | ✅ Claude 12-09 — 자동화 `Reject` 통과(까닭 6가지 모두 아무것도 줄지 않음) | 자동화 107/107 |
| QA-ENC-006 | Q16 · Q54 | 함께 못 하는 묶음: 한 장비에 같은 묶음 둘(덤 포함)이 없고 온기 ↔ 서늘함이 같이 안 붙는다. 이미 붙은 묶음은 후보에서 빠지고 까닭 줄이 나온다 | ① `Grimoire.Enchant.Roll`(칸 둘 가정 · 덤 확률 1 · 500 씨앗) | 충돌 0, 온기가 있으면 서늘함 후보 0, 빠진 묶음 목록에 체온(서늘함) | ✅ Claude 12-09 — 자동화 `Roll` 통과(첫 실행에서 빠진 묶음 목록의 키가 묶음이 아니던 것을 찾아 고침) | 자동화 107/107 |
| QA-ENC-007 | R18 · Q54 | 견고는 그 장비만 덜 닳게(Ⅰ ×0.8), 수호 · 마나 샘은 능력치 GE 로 | ① `Grimoire.Enchant.Reject`(뒤쪽) · `Grimoire.Enchant.Math` | 견고 두건 10 → 8, 견고 없는 옷 10, 불 받는 피해 −8, 마나 샘 주기 GE 하나 | ✅ Claude 12-09 — 자동화 `Reject` · `Math` 통과 | 자동화 107/107 |
| QA-ENC-008 | R19 · Q52 | 값 · 상한: 위력은 더하고(속성 + 마법 전체), 받는 피해는 곱하고 바닥 50 %, 인챈트 ID 마다 쌓기 상한 | ① `Grimoire.Enchant.Math` | ×1.08 · ×1.11 · ×0.92 · ×0.72 · 바닥 ×0.5, 불 증폭 Ⅲ 둘 = 20, 보호 Ⅲ 셋 = −20 | ✅ Claude 12-09 — 자동화 `Math` 통과 | 자동화 107/107 |
| QA-ENC-009 | Q51 | 표: 52줄 · 켠 28(얼음 · 흑마법 증폭 · 저항 끔 — 결정 12-09) · 단계 3 · 문제 없음, 켠 줄 능력치는 모두 효과 코드가 있음, 장비 7종 칸 1 · Ⅰ, 기본 완드 400 · 참나무 600 | ① `Grimoire.Enchant.Table` | 통과 | ✅ Claude 12-09 — 자동화 `Table` 통과(참나무 600 은 Q446 ② 12-09) | 자동화 107/107 |
| QA-ENC-010 | R19 | 세이브 v3: 칸의 인챈트 · 씨앗이 남고 다시 읽으면 효과가 다시 걸린다. v2 는 씨앗을 그대로 둔다 | ① `Grimoire.Enchant.Save` · ④ `net_check_enchant.ps1` 덤프③ | 인챈트 · 씨앗 424242 · Fire.Power 8, v2 씨앗 777 그대로 | ✅ Claude 12-09 — 자동화 `Save` 통과 · 2인 덤프 ③(씨앗 777 → 다시 읽어 2001329407) | 자동화 · `net_check_enchant.ps1` |

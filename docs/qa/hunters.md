# QA — 사냥꾼

> 2026-12-06 사냥꾼(M6 갈래 H)에서 본 것이다. 어떻게 만들었는지는 [사냥꾼](../systems/hunters), 계획은 [M6 갈래 H](../systems/m6-plan#lane-h). 야영지 · 쫓아옴은 [갈래 Q · S](../systems/m6-plan)가 `QA-HUN-010` 부터 채운다. 절차는 [QA 절차](../dev/qa).

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-HUN-001 | R09 | 쏘기 전에 보인다 — 완드 끝이 그 속성 색으로 0.8초 빛나고, 끝에 팔을 튕기며 쏜다 | ③ 화면: `Grim.Hunters.Spawn Tracker 12` · `Grim.Hunters.Engage` 뒤 스크린숏. ④ 참가자 로그의 `[Client] 사냥꾼 #N 완드 빛` | 빛이 보이고 0.8초(대장 폭주 0.6초) 뒤 볼트 | 안 봄 | |
| QA-HUN-002 | R09 | 막기 · 피하기 — 방어막(`State.Shielded`)이 볼트를 막고, 쏜 뒤 옆으로 걸으면 빗나간다 | ① `Grimoire.Hunters.Senses` · `World`. ④ `Scripts/Factions/net_check_hunters.ps1` ② · ③ | 막으면 피해 0 · 막은 수가 늚, 피하면 체력 그대로 | 안 봄 | |
| QA-HUN-003 | R09 | 전리품 — 솔 · 소지품 · 책이 표의 범위 안에서 한 번만, 두 쪽 바닥에 같게. 아이템 표에 없는 책(마쿨라)은 안 떨어짐 | ① `Grimoire.Hunters.Data` · `LootMath`. ④ 같은 스크립트 ④ · ⑤, `Grim.Hunters.Loot <종류> 2000` | 범위 안, 사라짐 한 번에 한 번, 두 쪽 같음 | 안 봄 | |
| QA-HUN-004 | R09 | 쓰러지는 모습 — 무릎 → 한 점으로 말려듦 → 어두운 불티, 1.2초 안에 사라지고 전리품만 남음 | ③ 화면: `Grim.Hunters.Damage 1000` 전후 스크린숏. ④ `[Client] 사냥꾼 #N 사라짐 <초>` | 1.2초 안, 몸이 남지 않음 | 안 봄 | |
| QA-HUN-005 | — | 무게 — 생물 40 + 사냥꾼 6 · 12 · 18, 4인 | ② P3 `Scripts\Perf\measure.ps1 -Only Net`. 언리얼을 셋 이상 띄우면 사용자 허락 뒤 | 예산 안의 수 | 안 봄 | |
| QA-HUN-006 | — | 사냥꾼이 오면 일꾼이 일을 놓는다([W](../systems/m5-plan#lane-w)가 남김) | ② `Grim.Work.Stage` 로 거점을 놓고 도살자를 부름 | 일을 놓고 싸우거나 달아남. 끝나면 다시 일함 | 안 봄 | |
| QA-HUN-007 | R09 | 생각 — 못 봄 · 봄 · 놓침 · 체력 반(폭주) · 정해진 거리 밖이면 돌아감, 전투 금지 구역에서는 안 쏨, 사냥꾼끼리 안 맞음 | ① `Automation RunTests Grimoire.Hunters` | 모두 통과 | 안 봄 | |

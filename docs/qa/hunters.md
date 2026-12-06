# QA — 사냥꾼

> 2026-12-06 사냥꾼(M6 갈래 H)에서 본 것이다. 어떻게 만들었는지는 [사냥꾼](../systems/hunters), 계획은 [M6 갈래 H](../systems/m6-plan#lane-h). 야영지 · 쫓아옴은 [갈래 Q · S](../systems/m6-plan)가 `QA-HUN-010` 부터 채운다. 절차는 [QA 절차](../dev/qa).
>
> **아직 언리얼로 돌린 것이 없다**(12-06 — 언리얼 문지기가 남은 메모리 부족으로 기다리는 중). 빌드만 통과했고, 아래 「결과」는 모두 「안 봄」이다. `net_check_hunters.ps1` 의 판정 부분은 손으로 만든 로그로 `-AnalyzeOnly` 를 돌려 읽는 법만 확인했다.

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-HUN-001 | R09 | 쏘기 전에 보인다 — 멈춰 서서 대상을 보고, 완드 끝이 그 마법 색으로 0.8초 커지며 빛난 뒤 팔을 튕기며 쏜다 | ③ 화면: RHI 단독 게임에서 `Grim.Hunters.Spawn Tracker 12` · `Grim.Hunters.Engage`, 빛나는 동안 스크린숏. ④ `net_check_hunters.ps1` 의 마지막 판정(참가자 로그 `[Client] 사냥꾼 #N 완드 빛 <초>`) | 화면: 완드 끝에 주황(불) · 옅은 청록(바람) · 보라(어둠) 빛. 로그: 0.80초(대장 폭주 0.60초), 참가자도 같은 값 | 안 봄 | |
| QA-HUN-002 | R09 | 막기 · 피하기 — 방어막(`State.Shielded`, 스쿠툼 자리)을 편 사람에게는 볼트가 막히고, 쏜 뒤 옆으로 걸으면 빗나간다(유도 없음). 사냥꾼끼리는 안 맞는다 | ① `Grimoire.Hunters.Senses`(맞음 가르기) · `Grimoire.Hunters.World`(방어막 태그 알아봄 · 사냥꾼끼리 체력 그대로). ④ `net_check_hunters.ps1` ② · ③(`Grim.Hunters.Shield 1` · `grim.Hunters.AutoDodge 400`) | ② 막은 수 +2 이상 · 호스트 체력 그대로 · 참가자 화면의 호스트 체력 같음. ③ 쏜 수 +2 이상 · 체력 그대로 | 안 봄 | |
| QA-HUN-003 | R09 | 전리품 — 솔 · 소지품 · 책이 표의 범위 안에서, 사라지는 사냥꾼 하나에 한 번만, 두 쪽 바닥에 같게. 아이템 표에 없는 책(지금 마쿨라)은 안 떨어지고 오류도 없다 | ① `Grimoire.Hunters.Data`(세 줄 · 이름이 아이템 표 · 스킬북 목록에) · `Grimoire.Hunters.LootMath`(범위 · 같은 씨앗 · 없는 이름 빼기). ④ `net_check_hunters.ps1` ④ · ⑤. 콘솔 `Grim.Hunters.Loot <종류> 2000` | 범위 안, 「사라짐」 줄 하나에 한 번, 서버 · 참가자 `pickups={…}` 같음, `[HunterLoot] Tracker Skillbook_Macula skipped` | 안 봄 | |
| QA-HUN-004 | R09 | 쓰러지는 모습 — 무릎 → 돌며 한 점으로 말려듦 → 어두운 불티 · 보라 섬광, 1.2초 안에 사라지고 전리품만 남음 | ③ 화면: `Grim.Hunters.Damage 1000` 뒤 0.2 · 0.6 · 1.0 · 1.5초 스크린숏. ④ 참가자 로그 `[Client] 사냥꾼 #N 사라짐 <초>` | 1.2초 안(로그 0.9초 언저리), 몸이 남지 않음, 바닥에 줍기 아이템 | 안 봄 | |
| QA-HUN-005 | — | 무게 — 생물 40 + 사냥꾼 6 · 12 · 18 이 모두 싸울 때 | ② `Scripts/Factions/perf_hunters.ps1`(언리얼 둘 + 문지기). 4인 판(`measure.ps1` 식, 언리얼 넷)은 사용자 허락 뒤. 2인 숫자 읽는 법은 [사냥꾼 — 무게](../systems/hunters#perf) | 참가자 한 사람 서버 → 참가자 40 kB/s 아래 · 복제 객체 300 아래 · 서버 월드 틱 2.5 ms 아래(4인 4 ms 로 미룸) | 안 봄 | |
| QA-HUN-006 | — | 사냥꾼이 오면 일꾼이 일을 놓는다([W](../systems/m5-plan#lane-w)가 남김) | ② 게임에서 `Grim.Work.Stage` 로 거점을 놓고 `Grim.Hunters.Spawn Butcher 15`(보이는 생물을 먼저 치는 종류) — `Grim.Work.Dump` 로 일 상태를 봄 | 맞은 일꾼이 일을 놓고 싸우거나 달아남, 방범 세이렌이 사냥꾼을 침입자로 노림. 사냥꾼이 사라지면 다시 일함 | 안 봄 | |
| QA-HUN-007 | R09 | 생각 — 못 봄 · 봄 · 놓침 · 체력 반(폭주 · 부하) · 정해진 거리 밖이면 돌아감, 전투 금지 구역에서는 안 쏨 | ① `Automation RunTests Grimoire.Hunters`(`Decide.States` · `Decide.Fight` · `World`) | 모두 통과 | 안 봄 | |

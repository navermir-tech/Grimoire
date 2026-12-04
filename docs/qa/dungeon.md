# QA — 던전

> 2026-12-04 던전 시험(P1)에서 본 것이다. 방식과 잰 값은 [던전](../systems/dungeon), 이어서는 [M6 던전 갈래](../systems/m6-plan#lane-d)가 채운다. 절차는 [QA 절차](../dev/qa).

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-DGN-001 | — | 호스트와 참가자가 던전의 문 · 상자 · 양초를 똑같이 본다(늦게 들어온 사람도) | `Scripts/World/net_check_dungeon.ps1`(`-Place far` · `-Map` · `-Wild` 로 자리 · 맵 · 들판 입구) | `same=10/10`, `NETCHECK_RESULT fail=0` | ✅ 12-04 — 가벼운 맵 10/10 둘, `L_OpenBeta` 5/5 넷 | `Saved/NetCheck/dungeon_server.log` |
| QA-DGN-002 | — | 들어가고 나올 때 떨어지거나 끼지 않는다 | 같음 | 5초 아래, 떨어짐 20 cm 아래, 땅 위 | ✅ 12-04 — 가장 길 때 0.05초 · 4 cm | 같음 |
| QA-DGN-003 | — | 드나들기를 되풀이해도 메모리가 안 쌓인다 | 같음(`memFirst` → `memLast`) | 다섯 번에 +200 MB 아래 | ✅ 12-04 — +42 ~ +46 MB | 같음 |
| QA-DGN-004 | — | 바깥에 남은 사람에게 던전이 안 보인다 | 같음(참가자 덤프) | `{}` | ✅ 12-04 | `dungeon_client.log` |
| QA-DGN-005 | — | 던전 안에서 저장하고 다시 켜면 입구 앞에서 시작한다 | `Scripts/World/check_dungeon_save.ps1` | 입구 10 m 안 | ✅ 12-04 — 2 cm | `dungeon_save2.log` |
| QA-DGN-006 | — | 세이브에 던전 기록이 남지 않는다 | 같음 | 기록 0줄, 이름 부딪힘 0 | ❌ 12-04 — 양초 1줄 · 부딪힘 경고 2번. [D 갈래가 막는다](../systems/dungeon#save) | `dungeon_save1.log` |
| QA-DGN-007 | R04 | 밖이 정오여도 던전 안은 어둡고, 양초를 켜면 보인다 | `Grim.Dungeon.Enter host` 뒤 화면(두 자리) | 캄캄함 → 불 붙이면 방이 보임 | ✅ 12-04 | ![](/qa/dungeon-p1-sky.jpg) |
| QA-DGN-008 | — | 패키지 실행 파일에서도 던전이 똑같이 된다 | `Scripts/World/net_check_dungeon.ps1 -Package <폴더> -Map /Game/Grimoire/Maps/L_OpenBeta` | `same=10/10`, `fail=0` | ✅ 12-04 | `Saved/NetCheck/dungeon_server.log` |

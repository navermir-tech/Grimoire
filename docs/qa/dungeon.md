# QA — 던전

> 2026-12-05 던전 시스템(M6 갈래 D)에서 본 것이다. 어떻게 만들었는지는 [던전](../systems/dungeon), 이어서는 [M6 의 다른 갈래](../systems/m6-plan)가 채운다. 절차는 [QA 절차](../dev/qa).

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-DGN-001 | — | 호스트와 참가자가 동굴 문에서 F 로 들어가고, 던전의 문 · 상자 · 양초를 똑같이 본다(늦게 들어온 사람도) | `Scripts/World/net_check_dungeon.ps1` | `same=10/10`, `NETCHECK_RESULT fail=0` | ✅ 12-05 — 10/10 | `Saved/NetCheck/dungeon_server.log` |
| QA-DGN-002 | — | 들어가고 나올 때 떨어지거나 끼지 않는다 | 같음 | 5초 아래, 떨어짐 20 cm 아래, 땅 위 | ✅ 12-05 — 어두워지는 시간 0.4초를 빼면 0.02초, 2 cm | 같음 |
| QA-DGN-003 | — | 드나들기를 되풀이해도 메모리가 안 쌓인다 | 같음(`memFirst` → `memLast`) | 다섯 번에 +200 MB 아래 | ✅ 12-05 — 열 번에 +6 MB | 같음 |
| QA-DGN-004 | — | 바깥에 남은 사람에게 던전이 안 보인다 | 같음(참가자 덤프) | `{}` | ✅ 12-05 | `dungeon_client.log` |
| QA-DGN-005 | — | 던전 안에서 저장하고 다시 켜면 입구 앞에서 시작한다 | `Scripts/World/check_dungeon_save.ps1` | 입구 10 m 안 | ✅ 12-05 — 1 m | `dungeon_save2.log` |
| QA-DGN-006 | — | 세이브에 던전 기록이 남지 않는다 | 같음 | 기록 0줄, 이름 부딪힘 0 | ✅ 12-05 — 둘 다 0(12-04 에는 ❌) | `dungeon_save1.log` |
| QA-DGN-007 | R04 | 밖이 정오든 한밤이든 던전 안은 어둡고, 양초를 켜면 보인다 | `Grim.Dungeon.Go` → F 뒤 화면 | 둘 다 캄캄하고 별이 안 보임 → 불 붙이면 방이 보임 | ✅ 12-05 — 밤하늘이 들어온 뒤 다시 봄 | ![동굴 문, 양초를 켠 방, 켜기 전 정오와 한밤](/qa/dungeon-d-look.jpg) |
| QA-DGN-008 | — | 패키지 실행 파일에서도 던전이 똑같이 된다 | `Scripts/World/net_check_dungeon.ps1 -Package <폴더> -Map /Game/Grimoire/Maps/L_OpenBeta` | `same=10/10`, `fail=0` | @@008 | `Saved/NetCheck/dungeon_server.log` |
| QA-DGN-009 | — | 안에서 쓰러지면 밖에서 일어나고, 같은 던전에 다시 들어간다 | QA-DGN-001 과 같은 스크립트 | 다시 들어가짐 | ✅ 12-05 | `dungeon_server.log` |
| QA-DGN-014 | — | 안에서 접속이 끊긴 사람이 돌아오면 입구 앞이다 | 같음 | 입구 10 m 안 | ✅ 12-05 — 1.3 m | `dungeon_client_back.log` |
| QA-DGN-015 | R04 | 던전 안의 추위는 날씨와 낮밤에 상관없이 표의 값이다 | 위 그늘 계곡의 날씨 여섯 가지 · 정오와 한밤에 `Grim.Weather.Dump` | 늘 8 °C, 추위 1 | ✅ 12-05 — 일곱 번 모두 같음 | 로그 |
| QA-DGN-016 | — | 먼 땅(P4)에서 바뀐 것이 저장되고, 다시 켜서 돌아가도 그대로다(혼자 · 호스트) | `L_OpenBeta` 에서 소품에 불 → 1 km 넘게 떠남(맵 조각이 내려감) → 저장 → 다시 켜기 → 돌아가기 | 떠나기 전과 같음 | ✅ 12-05 — 혼자: 탄 것 22 · 타는 것 27 · 시든 것 12 가 그대로. 호스트: 24 · 36 · 12 가 그대로 | 로그 |

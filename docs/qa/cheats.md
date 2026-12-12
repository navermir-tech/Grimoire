# QA — 치트 · 개발 명령 · 에디터

[QA 절차](../dev/qa) · 명령 설명은 [테스트 치트](../dev/cheats). 마지막 실행 **2026-11-06**, 브랜치 `claude/qa-9dda1c`(main `a6da3f7` 기준).

다시 돌리기: `powershell -File Scripts\QA\check_cheats.ps1`(헤드리스 단독 게임 L_OpenBeta, 약 1.5분, 끝에 `PASS`, 로그 `Saved\QA\cheats.log`) · 2인 `powershell -File Scripts\QA\net_check_cheats.ps1`(약 1.5분, 로그 `Saved\QA\netcheats_*.log`).

- 함정: `Grim.Taming.AfterJoin` 안에서 바로 친 치트(CheatManager exec — `GrimSuperCheat` 등)가 안 닿는다. `Grim.At 0 <치트>` 로 한 번 감싼다(`Grim.At` 은 플레이어 컨트롤러로 친다).

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-CHT-001 | — | `Grim.At <초> <명령>` 이 맵이 뜬 뒤 그 시각에 명령을 친다 | ② `check_cheats.ps1` — 모든 단계가 `Grim.At` 으로 돈다 | `[Grim.At] <명령>` 줄이 시간표 차례대로, 각 명령의 결과 줄이 뒤따름 | ✅ 11-06 | `cheats.log` 의 `[Grim.At]` 18줄 |
| QA-CHT-002 | — | `Grim.Go.List <이름 일부>` 가 갈 곳을 보여 준다 | ② `Grim.Go.List Jack` | `[Grim.Go.List] … Jackalope …` 줄 | ✅ 11-06 | `[OK] Grim.Go.List 가 재칼로프 자리를 보여 준다` |
| QA-CHT-003 | R14 | `Grim.Go Jackalope` 는 서식 구역 가운데가 아니라 **실제 무리** 곁으로 가고, 가면 생물이 나온다(60 m 안) | ② `Grim.Go Jackalope` → 4초 뒤 `Grim.Creature.Dump` | `[Grim.Go] Jackalope(…) 곁으로 이동`, `Dump 생물 n` 의 n > 0 | ✅ 11-06 | `[OK] … 이동을 알린다` · `[OK] … 덤프 ① > 0` |
| QA-CHT-004 | — | `Grim.Go Tut_` 처럼 탑 안 대상이면 그 층 바닥에 선다 | ② `Grim.Go Tut_` → `Grim.Terrain.Probe` | `[Grim.Go] Tut_… 곁으로 이동`, 탐침의 플레이어 높이 = 그 층 바닥 + 캡슐 반 높이 | ✅ 11-06 | `Tut_Kitchen(태그) 곁으로 이동 — Z=4500` → `[Probe] 플레이어 (700, 800, 4598) 아래 땅 4500` |
| QA-CHT-005 | — | 없는 이름은 찾지 못했다고 알린다 | ② `Grim.Go NoSuchPlaceQA` | `「NoSuchPlaceQA」 를 찾지 못했다` | ✅ 11-06 | 같은 로그 |
| QA-CHT-006 | — | `Grim.Go` 를 호스트가 치면 모든 플레이어가 함께 옮겨진다 | ④ `Scripts\QA\net_check_cheats.ps1`(새로 만듦, L_OpenBeta 2인) | 둘 다 50 m 넘게 옮겨지고 서로 15 m 안 | ✅ 11-06 | `netcheats.txt` — 호스트 (−150, 800) → (70676, 21939), 클라이언트 (−86, 854) → (70676, 22139) |
| QA-CHT-007 | R14 | `Grim.Spawn Jack 3` 이 앞 6 m 에 3마리를 놓는다 | ② → 2초 뒤 덤프 | `Spawn Jackalope x3`, `Jackalope × 3 를 앞 6m 에 놓았다`, 덤프가 3 이상 늘어남 | ✅ 11-06 | `[OK] … 3마리` · `[OK] 덤프 ② = ① + 3 이상` |
| QA-CHT-008 | — | 인자 없는 `Grim.Spawn` 은 종 목록을 보여 준다 | ② `Grim.Spawn` | `사용: Grim.Spawn <종> … 종: … Jackalope …` | ✅ 11-06 | 같은 로그 |
| QA-CHT-009 | — | `Grim.Creature.Mark 1/0` 켬 · 끔 | ② | `생물 표시 켬 …` · `생물 표시 끔` | ✅ 11-06 | 같은 로그 |
| QA-CHT-010 | — | 표시가 화면에 기둥(초록 순함 · 빨강 사나움 · 노랑 안 나온 무리) · 가장 가까운 생물 줄로 보인다 | ③ `shoot_qa.ps1` 장면 `qa-creature-mark` | 기둥 · 이름 · 거리 글씨 | ✅ 11-06 — 재칼로프마다 초록 기둥 · `Jackalope 15m`, 노란 `BlackDog 무리(아직 안 나옴) 1984m`, 왼쪽 위 `가장 가까운 생물: Jackalope 14m 왼쪽 앞` | `docs/public/qa/qa-creature-mark.jpg` |
| QA-CHT-011 | R03 | `GrimSuperCheat 1` 이 HP · 마나 · 배고픔을 최대로 **고정**, `0` 이면 원래 흐름 | ① `Grimoire.Cheat.Super` + ② `GrimSuperCheat 1` → `Grim.Save.SetAttr Health 10` · `Hunger 5` → `GrimSuperCheat 0` → `Health 10` | 켠 동안 `SetAttr … (지금 최대)`, 끈 뒤 `(지금 10.00)`, 서버 로그 `슈퍼치트 켬/끔` | ✅ 11-06 | 자동화 153/153 · `[OK]` 4줄 |
| QA-CHT-012 | — | 켜 있으면 화면 왼쪽 위에 노란 `CHEAT Super ON` | ③ 장면 `qa-supercheat` | 글씨가 보인다 | ❌ [BUG-011](./bugs) — HUD 가 생존 디버그를 꺼서 글씨가 안 그려진다(치트 효과는 걸림: 배고픔 99 → 100) | `docs/public/qa/qa-supercheat.jpg` |
| QA-CHT-013 | R13 | 멀티 클라이언트도 자기 콘솔의 `GrimSuperCheat` 가 서버에서 자기에게만 걸린다 | ④ `net_check_cheats.ps1` — 클라이언트 `GrimSuperCheat 1` → 둘 다 `grim.Survival.Down` | 클라이언트 HP 그대로, 호스트는 쓰러짐, 서버 로그 `슈퍼치트 켬` 한 번 | ✅ 11-06 (결과 메시지 `GrimSuperCheat ON` 은 화면 전용이라 ⏸) | `netcheats.txt` — 클라이언트 `HP 100 → 100`, 호스트 `HP 0` |
| QA-CHT-014 | — | **에디터 PIE 종료 키 Shift+Esc**(보조 Ctrl+Esc), Esc 단독으로는 안 꺼짐 | ③ 에디터를 띄워(`UnrealEditor.exe Grimoire.uproject -abslog=Saved\QA\editor.log`) 시작 로그 확인 | `PIE 종료 단축키: Shift+Esc (보조 Ctrl+Esc)` | ❌ [BUG-001](./bugs) | QA 에디터(11-06) · 사용자 에디터(11-05) 둘 다 `PlayWorld.StopPlaySession 명령을 찾지 못했다 — Esc 가 그대로다` — 실제 키 누름은 등록부터 실패라 생략 |
| QA-CHT-015 | — | 치트는 출시 빌드(Shipping)에 없다 | `check_package.ps1 -Shipping` — 소스에 등록된 콘솔 명령 233개의 이름을 실행 파일에서 찾는다(개발판에서는 233개가 다 나와 찾는 법이 맞음) | 치트 · 디버그 명령 0 | ✅ 12-05 — 0. 남은 이름 29개는 참가 · 화면 열기 · 표 다시 읽기뿐이고, 배포판에는 콘솔이 없어 칠 수 없다. 전에 남아 있던 서버 세이브 관리 명령은 이때 뺐다 | [빌드 나눠 주는 법](../dev/packaging#result) |
| QA-CHT-015b | — | 12-12 새 개발 명령 다섯(`Grim.Camera.LogClip` · `Grim.Bot.GuestFollow` · `Grim.Bot.GuestPrep` · `Grim.Bot.GuestAuto` · `Grim.Bot.WallStep`)도 출시 빌드에 없다 | 다음 `check_package.ps1 -Shipping` 에서 다섯의 이름이 실행 파일에서 0 번 나오는지 본다(다섯 다 `#if !UE_BUILD_SHIPPING` 안에 등록 · 몸통) | 다섯 모두 0 | 대기 — 다음 출시 꾸러미 때 | [빌드 나눠 주는 법](../dev/packaging#result) |
| QA-CHT-016 | — | `Grim.Bot.Here` 가 지금 자리에서 한 판 싸우고 멈춘다(각본 `bot` 줄은 끝날 때까지 기다림), `Grim.Bot.Run` 은 예전대로 | ③ `play_temple.ps1 -Circle 3 -NoCheat -Script Scripts/Dungeon/play/temple_solo_c3_bot.txt` + `playtest.ps1 -Scenarios Officer -Tiers Low -Runs 3` | Here: 「여기서 싸우기 — 자리 · 반경 · 슬롯」 줄에 지금 슬롯의 화염구 · 불씨 키, 반경 안 적만 세어 결과 줄 하나(`Saved/Playtest/<이름>.csv`), 순간이동 · 레벨 · 슬롯 그대로, 끝나면 각본이 다음 줄로. Run: 판마다 결과 줄 | ✅ 12-11(신전 판 15 E1 — 슬롯 화염구 4 · 불씨 1, 38 초 「Down」 한 줄 뒤 각본이 이어 감. Run Officer Low 3 판 이김 · 결과 줄 셋) | `Saved/QA/play/temple_c3_bot15.log` · `C:/Dev/Grimoire-local/playtest/results/r_runcheck_1211.csv` |
| QA-CHT-017 | — | 각본 `rest` 줄이 HP · 마나가 가득 찰 때까지 기다리고, `cmd` 줄이 콘솔 명령을 친다 | ③ `make_temple_play.py c3 e1 Low 1` 각본으로 `play_temple.ps1 -Circle 3` | 로그에 `cmd GrimSuperCheat 0` 뒤 「… 초 쉼 · HP 115/115 · 마나 112/112」 줄, 그 뒤 `bot` 줄이 이어 감 | ✅ 12-11(E1 표본 10 판 모두 — 치트로 가득이라 0.0 초 쉼 · HP 115/115 · 마나 112/112, 이어 `bot` · `quit`) | `Saved/QA/play/temple_e1_low1.log` |
| QA-CHT-019 | — | `Grim.Bot.Here` 판의 이김은 상대 모음(원 안에서 한 번이라도 산 적, 나중 부하 포함)이 모두 쓰러질 때만 — 산 채 원 밖으로 나간 상대가 있으면 이김 아님 | ① 자동화 `Grimoire.Core.Playtest.FoeTally` ② 사슬 72 개 Mid 영상판 로그 | ① 상대 없음 → 이김 아님, 원 밖 적은 처음부터 안 셈, 원 밖으로 나간 산 대장이 있으면 이김 아님(쓰러뜨림 1 · 남음 1), 늦은 부하 셈, 다 쓰러지면(지워짐 포함) 이김, 판 시작에 비움 ② `[Bot] 상대 N 중 쓰러뜨림 M · 원 밖에 산 상대 K` 줄, Win 이면 N = M | ✅ 12-12 사슬 72 — ① `FoeTally` Success(자동화 15/15, `Grimoire.Hunters.Camps.*` 포함) ② 개 Mid2 영상판 Win 47.7 초 · `[Bot] 상대 3 중 쓰러뜨림 3 · 원 밖에 산 상대 0` | `Saved/QA/play/final72/automation72.log` · `temple_dogs_win72_*.log` |
| QA-CHT-018 | — | 봇 겨눔이 프레임 수와 무관하다(초당 30 걸음) — 실시간 판과 `-fps=30` 판이 같은 빠르기로 겨눈다 | ① 자동화 `Grimoire.Core.Playtest.AimStepFrameRate` ② 사슬 66 확인 판: 수호자 Mid 대본을 실시간(약 200 fps)으로 한 판 | ① 30 fps 프레임마다 한 걸음 · 60 fps 두 프레임에 한 걸음 · 144 · 200 fps 10 초 걸음 300 ± 1 · 20 fps 200 · 끊김 프레임 한 걸음 ② 기본 공격이 12-07 범위(0.5 ~ 1.0 발/초) | ✅ 12-12 — 사슬 66: ① `AimStepFrameRate` Success ② 확인 판(실시간 수호자 Mid) **0.85 발/초**(153 발 · 181 초, 이김) — 사슬 65 M3 는 2.0. 같은 사슬 수호자 10 판 0.26 ~ 1.37(중앙값 0.65) | `Saved/QA/play/final66/automation_aim.log` · `temple_guardian_check66.log` |

## 그림

![QA-CHT-010 — Grim.Creature.Mark 1: 재칼로프 무리 곁 기둥과 가장 가까운 생물 줄](/qa/qa-creature-mark.jpg)

![QA-CHT-012 — GrimSuperCheat 1: 왼쪽 위 CHEAT Super ON](/qa/qa-supercheat.jpg)

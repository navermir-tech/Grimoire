# QA 절차

> **사용자가 처음 테스트하는 사람이 되지 않는다.** 기능을 만든 세션(또는 QA 세션)이 QA 항목을 쓰고, 직접 돌려 결과와 증거를 남긴 뒤에 완료를 보고한다. 결과는 [QA 현황](../qa/)에 모인다.

## 완료 보고 전 QA (모든 세션)

기능 · 수정을 「끝났다」고 보고하기 전에:

1. 그 기능의 QA 항목을 `docs/qa/<영역>.md` 에 더하거나 고친다(없으면 새 영역 페이지 + sidebar 등록).
2. 아래 「검증 수단」 순서로 직접 돌리고 결과 칸(✅ · ❌ · ⏸)과 증거를 채운다.
3. ❌ 는 [버그 목록](../qa/bugs)에 재현 절차와 함께 올린다. 자기 작업 범위의 ❌ 는 고치고 다시 돌린다.
4. ⏸ 는 왜 못 돌렸는지(사람 눈 · 실제 키 입력 · 2대 PC 등)를 적는다. 보고에 ⏸ 수를 밝힌다 — 사용자가 볼 것은 ⏸ 뿐이어야 한다.
5. 보고에 「통과 n · 실패 n · 보류 n」 한 줄.
6. 렌더 · 틱 · 스폰 · 레벨 · 에셋을 바꿨으면 `Scripts\Perf\measure.ps1 -Only Render`, 복제를 바꿨으면 `-Only Net` 으로 재고 [성능 예산](../qa/perf)과 비교한 줄을 남긴다. 최적화 세션을 언제 여는지는 [성능 — 언제 재나](../systems/performance#언제-재나-·-최적화-세션).
7. 보스 · 들판 전투의 밸런스(체력 · 피해 · 예고 · 쉬는 시간 · 사냥꾼 수)를 정하거나 바꾸면 [자동 플레이테스트](./playtest)로 1인(3서클 표준 캐릭터) 판을 실력 셋으로 돌려 표를 남기고, 판마다 영상 하나를 사람에게 보인다(Q440) — 사용자는 표와 영상으로 판단한다.

## 항목 형식

영역 페이지마다 표 하나(필요하면 소제목으로 나눔). 한 줄 = 한 항목.

| 칸 | 내용 |
|---|---|
| ID | `QA-<영역>-<번호>` — 영역 약어는 아래 표. 번호는 지우지 않고 늘리기만 한다(지운 항목은 ~~취소선~~) |
| R | 이어지는 요구사항 `R01`~ · 미결 `Q` 번호 |
| 기능 · 무엇을 | 한 문장 — 무엇이 맞아야 하는가 |
| 방법 | 수단 번호(①~④) + 명령 · 스크립트 · 테스트 이름. 다시 돌릴 수 있게 정확히 |
| 기대 결과 | 로그 줄 · 값 · 화면에서 보여야 할 것 |
| 결과 | ✅ 통과 · ❌ 실패(버그 ID) · ⏸ 보류(이유) · 날짜 |
| 증거 | 로그 파일 · 판정 줄 · 스크린숏(`docs/public/qa/*.jpg`) |

| 영역 | 약어 | 페이지 |
|---|---|---|
| 캐릭터 · 입력 · 조준 | CHR | [character](../qa/character) |
| 마법 · 완드 · 속성 상호작용 | MAG | [magic](../qa/magic) |
| 생존 · 밤낮 · 날씨 | SUR | [survival](../qa/survival) |
| 마법탑 튜토리얼 · 성장 · 세이브 · 접속 | TUT | [tutorial](../qa/tutorial) |
| 생물 · 길들이기 · 보관함 | CRE | [creatures](../qa/creatures) |
| 리깅 — 관절 · 늘어남 · 발 | RIG | [rigging](../qa/rigging) |
| 커스터마이징 | APP | [customization](../qa/customization) |
| 치트 · 개발 명령 · 에디터 | CHT | [cheats](../qa/cheats) |
| 이펙트 · 화면 | FX | [fx](../qa/fx) |
| 성능 예산 | PRF | [perf](../qa/perf) |
| 구역 이름 · 크레딧 | ZON | [world-zones](../qa/world-zones) |
| 지도 · 미니맵 | MAP | [map](../qa/map) |
| 레벨 아트(지형 재질 · 식생 · 소품) | LVL | [level-art](../qa/level-art) |
| 문서 사이트 | DOC | [docs-site](../qa/docs-site) |
| 메이크 툴 | MKT | [make-tool](../qa/make-tool) |
| 인챈트 · 각인대 | ENC | [enchants](../qa/enchants) |
| 던전 | DGN | [dungeon](../qa/dungeon) |
| 사냥꾼 | HUN | [hunters](../qa/hunters) |

## 검증 수단 (이 순서로)

앞 수단으로 확인되면 뒤 수단은 쓰지 않는다. 사람 손이 덜 가는 쪽이 먼저다.

| # | 수단 | 언제 | 어떻게 |
|---|---|---|---|
| ① | **자동화 테스트** | 순수 로직 · 표 · 직렬화 · 계산 | `Automation RunTests Grimoire`(아래 명령). 새 테스트는 `Source/Grimoire/<시스템>/Tests/`, 이름 `Grimoire.<시스템>.*` |
| ② | **헤드리스 시나리오** | 월드 · 액터 · 흐름(맵 로드, 스폰, 퀘스트 단계) | `-game -nullrhi` 단독 게임 + `-ExecCmds` 에 `Grim.At <초> <명령>` 연쇄, 판정은 로그 줄. 스크립트는 `Scripts/<시스템>/check_*.ps1`, 끝에 `PASS` / `FAIL` |
| ③ | **화면 확인** | 크기 · 색 · 글꼴 · UI 배치 · 이펙트 — 눈으로만 알 수 있는 것 | RHI 를 켠 단독 게임(`-game -RenderOffscreen`)에서 `Grim.At <초> shot showui`(UI 포함) 또는 `HighResShot`(장면만). JPG 로 줄여 `docs/public/qa/` 에 두고 항목에 그림을 단다. 에디터 PIE 가 꼭 필요한 것(에디터 단축키 등)만 에디터를 띄운다 「사람이 콘솔 없이 되는가」는 `Scripts/QA/play_run.ps1` — 각본(`Scripts/QA/play/*.txt`)대로 W · 마우스 · F 입력만 넣어 걷고 누른다. 걷다 1 초 넘게 제자리면 매 초 `[Play +초] 제자리` 줄에 이동 모드 · 가속 · 입력 · 앞 30 cm 캡슐 쓸기(발 · 머리 높이, 막은 메시 · 인스턴스 · 충돌 도형 수) · IA_Move · 몽타주 · 태그 · 포커스를 적는다. `Grim.Play.Trace <초>` 면 안 막혀도 그 간격으로 적는다. 젬냥 이름 창(입력을 UI 로 돌린다 — 사람의 키는 글 칸으로 간다)이 떠 있으면 키 · 마우스를 넣는 줄(walk · look · pitch · key) 전에 사람처럼 「나중에」를 누르고 로그에 남긴다. 이름을 지으려면 `name <이름>`, 일부러 닫으려면 `name later`(창이 뜰 때까지 8 초 기다림). 끝줄 `quit` 은 게임이 스스로 닫혀 밖에서 끄지 않아도 된다 |
| ④ | **2인 멀티(서버 권위)** | 복제 · RPC · 소유자 · 서버만 바꾸는 값 | 헤드리스 리슨 서버 + 클라이언트(`-game -nullrhi`, 같은 PC), 양쪽 덤프를 비교. 스크립트 `Scripts/<시스템>/net_check_*.ps1`, 끝에 `NETCHECK_RESULT fail=0` |

```powershell
# ① 전체 자동화 테스트 — 에디터를 닫고
& "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" -ExecCmds="Automation RunTests Grimoire; Quit" -unattended -nopause -nosplash -NullRHI -log

# ①②④ 한 번에 — 자동화 + 모든 점검 스크립트를 차례로(약 35분). 결과 Saved\QA\summary.txt
powershell -File Scripts\QA\run_all.ps1                              # 전부(join 은 아직 건너뜀 — Q436 답으로 허락됐고, 건너뛰기 블록은 다음 문지기 세션이 지운다)
powershell -File Scripts\QA\run_all.ps1 -Only automation,cheats    # 고른 것만

# ③ QA 스크린숏 — docs/public/qa/qa-*.jpg
powershell -File Scripts\QA\shoot_qa.ps1
```

- 빌드 · 테스트는 **자기 워크트리**에서(`Build.bat` PowerShell, 백그라운드, `Result:` · `exit=` 줄 확인). 다른 세션이 `Build.bat` 을 돌리는 중이면 `Build.bat is already running, waiting` 으로 기다린다 — 그대로 둔다.
- **새 워크트리는 에셋이 LFS 포인터다** — 맵을 열면 `Invalid value for PACKAGE_FILE_TAG` · `The summary for the package ... is invalid` 로 빈 월드가 뜨고 모든 시나리오가 실패한다. 처음에 한 번 `git lfs checkout`(공용 `.git/lfs/objects` 에서 채움, 내려받기 없음 · 1분 안쪽).
- 언리얼 프로세스는 **자기가 띄운 PID 로만** 끈다(`Start-Process -PassThru` → `Stop-Process -Id`). 이름으로 끄면(`Stop-Process -Name` · `taskkill /IM`) 다른 세션의 측정 · 점검이 같이 죽는다.
- 언리얼을 띄우는 명령 바깥에 `timeout` 을 걸지 않는다. 시간이 되면 언리얼까지 한꺼번에 잘리는데, 2026-12-04 에 맵을 막 다 연 에디터가 그렇게 잘린 뒤 그래픽 드라이버 안에서 스레드 하나가 계속 돌아 강제 종료도 안 들었다(PC 재시작 말고는 풀 길이 없어 다른 세션의 언리얼까지 모두 멈춤). 오래 걸리는 실행은 백그라운드로 돌리고 스크립트 스스로 끝내게 한다.
- 튜토리얼 동선은 두 맵에서 돈다: `tutorial`(L_Tower — 시험 맵, 그대로 둔다) · `tutorial_openbeta`(L_OpenBeta — 마탑 아트를 고치는 원래 레벨, Q237 · 2026-12-01).
- `check_tutorial.ps1` 기본 실행 시간은 130 초다(2026-12-01, 95 → 130). 실제 시간으로 게임을 끄므로 로드가 늦으면 뒤쪽 단계가 잘린다 — 「사냥꾼 첫 등장」 · 「정화 의식 응답」만 FAIL 이면 먼저 로그 끝 시각을 본다.
- 점검 스크립트 포트는 스크립트마다 다르다(17777~17799). 여러 세션이 같이 돌리면 `-Port` 를 바꾼다 — `run_all.ps1` 은 18700 부터 쓴다.
- 기계가 바쁘면(다른 에디터 · 빌드) 접속 · 맵 로드가 늦어 시간표가 어긋난다 → 스크립트의 `-Start` · `-Shift` · `-RunSeconds` 를 늘려 한 번 더. 두 번 실패하면 ❌.
- 새 `.ps1` 은 **UTF-8 BOM** 으로 저장한다. Windows PowerShell 5.1 은 BOM 없는 파일을 CP949 로 읽어 한글 문자열이 깨지고 구문 오류가 난다(Write 도구는 BOM 을 안 붙인다 — 만든 뒤 `[IO.File]::WriteAllText(경로, 내용, (New-Object Text.UTF8Encoding($true)))`).
- 헤드리스(`-nullrhi`)에서는 위젯 · 메시 조각이 안 만들어진다(외형 조각 수 0 등). 그런 값은 ③ 에서 본다.

- 로그 · 요약(`Saved\QA\` · `Saved\NetCheck*\` · `Saved\Perf\`)은 커밋하지 않는다 — 판정에 쓴 줄을 QA 항목의 「증거」 칸에 옮겨 적는다. 커밋하는 것은 `docs/qa/*.md` · `docs/public/qa/*.jpg` · 스크립트뿐.

## 언리얼 문지기(2 인 점검)

이 PC 는 램 31 GB 라 언리얼은 PC 전체에서 한 번에 하나다. 예외는 2 인 점검(`Scripts/<시스템>/net_check*.ps1`)의 둘뿐이고, 이 스크립트들은 띄우기 직전에 공용 문지기 `Scripts/QA/unreal_gate.ps1` 을 거친다([Q383](../spec/decisions#q383)).

- **차례로 봄**: ① 다른 `UnrealEditor*` 프로세스가 없는가 ② 남은 물리 메모리가 문턱(아래 표) 이상인가 ③ 잠금 파일 `C:\Dev\Grimoire-local\locks\unreal.lock` 을 잡을 수 있는가(30 분 넘었고 언리얼이 없으면 낡은 잠금이라 물려받음).
- **잠금 규칙**(2026-12-05, 본보기 `Scripts/QA/unreal_gate.ps1` 의 `Lock-Unreal` · `Unlock-Unreal`)
  - 잠금은 없을 때만 만든다 — `New-Item -ItemType File -ErrorAction Stop`, `-Force` 금지.
  - 잠금에 적는 시각은 기다리기 시작한 때가 아니라 잡는 순간이다. 아니면 겹쳐 띄운 것처럼 보인다.
  - 낡은 잠금은 「보고 → 지운다」 두 걸음으로 지우지 않는다. 그 사이 남이 만든 새 잠금을 지울 수 있다. 남이 못 여는 손잡이로 파일을 연 채 나이를 다시 보고, 그 자리에서 내 것으로 고쳐 쓴다.
  - 풀 때도 「읽고 → 지운다」로 나누지 않는다. 손잡이를 쥔 채 내 것인지 읽고 그대로 지운다. 남이 잠깐 열고 있으면 다시 해 본다(한 번에 포기하면 잠금이 남는다).
- **아직 이 규칙과 다른 스크립트**
  - 잠금을 아예 안 잡는 `.ps1` 22 개: Creatures 15 · Perf 5 · Environment 2. 부르는 세션이 바깥에서 잠금을 잡아야 한다.
- **언리얼을 하나만 띄우는 스크립트 — `Start-GrimUnreal`**(2026-12-05, `unreal_gate.ps1`)
  - `Start-Process` 자리에 같은 인자로 쓴다. 거절하지 않고 차례를 기다렸다가(3 초마다 봄, 240 분을 넘기면 종료 코드 3) 잠금을 잡고 띄운다. 문턱은 12 GB.
  - 잠금은 숨은 도우미 프로세스가 **그 언리얼이 끝난 뒤** 푼다. 부른 스크립트가 먼저 죽어도 언리얼이 도는 동안 잠금이 남고, 스크립트에 `try / finally` 를 두르지 않아도 된다.
  - 차례를 기다리기 **전에** 하면 남의 그림을 건드리는 일(공용 스크린숏 폴더 비우기 · 「지금부터 찍힌 그림」 시각 적기)은 `-BeforeLaunch { … }` 에 넣는다. 잠금을 잡은 뒤, 띄우기 바로 앞에 돈다. 띄운 뒤로 옮기지 않은 까닭: 아주 빨리 찍힌 첫 그림을 지울 틈이 남는다.
  - 맵을 안 받아서 화면 없는 `L_M1_Sandbox` 점검도 12 GB 를 기다린다(2 인 점검은 10 GB). 기다림이 길어질 수 있다.
  - 언리얼 둘 이상을 **함께** 띄우는 스크립트에는 쓰지 않는다 — 둘째가 첫째가 끝나기를 기다린다. 2 인 점검처럼 `Enter-UnrealGate` 로 감싼다.
- **이미 잠금을 잡은 세션이 부를 때**: 잠금에 적은 글을 환경 변수 `GRIM_UNREAL_LOCK` 에 넣고 부른다(`$env:GRIM_UNREAL_LOCK = (Get-Content C:\Dev\Grimoire-local\locks\unreal.lock -Raw)`). 글이 같으면 그 잠금으로 지나가고, 끝나도 풀지 않는다. 안 넣으면 자기 잠금에 막힌다. `Scripts/MagicFX/run_when_free.ps1` 이 이렇게 잠금을 잡고 넘긴다 — 파이썬으로 언리얼을 띄우는 `fx_showcase.py` 는 이것으로 부른다(바로 부르면 잠금을 안 잡는다).
- **`check_join` · `check_save` · `check_terrain`** 은 `Enter-UnrealGate` 로 감쌌다(앞의 둘은 언리얼을 함께 띄우고, `check_terrain` 은 `&` 로 바로 부른다). 전에는 바로 띄웠지만 이제 자리가 없으면 기다리지 않고 **종료 코드 3** 으로 끝난다. `check_join` 은 잠깐 셋이 함께 돈다(서버 + 손님 둘, 모두 화면 없이). 사용자가 12-06 에 **이 점검만 셋을 허락**했다([Q436](../spec/decisions#q436) ①) — 다른 점검은 그대로 둘까지다. `run_all.ps1` 은 아직 전부로 돌리면 「건너뜀 — Q436 답을 기다림」 을 찍고 넘어가고(`-Only join` 처럼 이름을 대면 돈다), 이 건너뛰기 블록은 다음 성능 · 문지기 세션이 지운다.
- **잠금을 안 잡던 55 개를 바꾸는 차례**
  - 대부분은 머리에 문지기를 부르는 한 줄을 더하고 `Start-Process` 를 `Start-GrimUnreal` 로 바꾼다. `&` 로 바로 부르는 `import_local_body` · `import_rig_bodies` 는 `check_terrain` 처럼 감싼다.
  - **순서와 주인**

    | 차례 | 무엇 | 수 | 주인 세션 |
    |---|---|---|---|
    | 1 — 끝남 | `Start-GrimUnreal` 만들고 가짜 실행 파일 · 가짜 잠금으로 시험([QA-PRF-021](../qa/perf)) | — | 언리얼 문지기 |
    | 2 — 끝남 | Terrain · QA · Survival · Base · Dressing · Integration · Items · Online · Save · Tutorial | 21 | 언리얼 문지기(맡은 세션이 없음) |
    | 3 — 끝남 | Companion · MagicFX(`run_when_free.ps1` 포함) | 12 + 1 | 언리얼 문지기(만든 세션이 쉬는 중 — 메인이 다시 열면 그 세션) |
    | 4 | Creatures 15 · Environment 2 | 17 | 리깅 품질 · 밤하늘 — 돌던 것이 끝난 뒤 |
    | 5 | Perf | 5 | 다음 성능 세션 — 재는 도중에는 안 바꿈 |

- **하나라도 아니면** 이유 한 줄(`[문지기] 띄우지 않음: …` — PID · 남은 메모리 · 잠금 나이)을 찍고 **종료 코드 3**. 아무것도 안 띄우고 앞 실행의 로그도 그대로 둔다. 점검 실패가 아니니 나중에 다시 돌린다. `run_all.ps1` 은 「건너뜀(문지기)」로 적는다.
- **문턱**([Q390](../spec/decisions#q390) ①): 스크립트가 여는 맵을 `-Map` 으로 넘기면 문지기가 고른다. 안 넘기면 12 GB.

  | 문턱 | 점검 |
  |---|---|
  | 10 GB — 화면 없이 `L_M1_Sandbox` | Base 둘 · `net_check_appearance` · `net_check_gemew` · Creatures 넷 · `net_check_gather` · `net_check_meadow` · `net_check_weather` · `net_check_shop` · Integration 셋 · Magic 둘 · `net_check_bleeding` · `net_check_combat` · `net_check_survival` |
  | 12 GB — `L_OpenBeta` · `L_Tower` | `net_check_apple` · `net_check_gather -Placed` · Items 둘 · `net_check_startup_dormancy` · QA 셋 · `net_check_respawn` · `net_check_tower3` |
  | 12 GB — 화면을 그림 | `net_check_gemew_step`(`L_M1_Sandbox` 지만 화면 없이 잰 값이 근거가 안 됨) |

- **큰 맵 점검을 처음 돌리는 세션**: 끝날 때 문지기가 찍는 `[문지기] 메모리 — …` 줄(남은 메모리 처음 → 최저 · 언리얼마다 최고 · 초)을 [QA — 성능 예산](../qa/perf)에 옮겨 적고 메인에 알린다. 그 값으로 12 GB 를 다시 정한다.
- **문턱 바꾸기**: 기본값은 `unreal_gate.ps1` 한 곳. 한 번만 바꾸려면 `$env:GRIM_UNREAL_MIN_FREE_GB = "14"`.
- **잰 값**(2026-12-03, `net_check.ps1` · `L_M1_Sandbox` · 화면 없음): 언리얼 둘이 합쳐 최고 **3.6 GB**(하나 1.8 GB), 105 초. PC 의 남은 메모리는 12.35 → 최저 6.05 GB — 맵을 읽는 동안 2 GB 남짓이 더 줄었다가 돌아왔고, 무엇이 썼는지는 못 가렸다. `L_OpenBeta` 를 쓰는 점검은 2026-12-04 에 쟀다 — [QA-PRF-019](../qa/perf). `L_Tower` 를 쓰는 점검은 아직 안 쟀다. 12-04 에 두 번 더: 언리얼은 똑같이 1.8 + 1.8 GB, 남은 메모리는 17.2 → 최저 10.4 GB(다른 세션의 C++ 빌드가 같이 돌았음) · 17 → 최저 13.2 GB(3.8 GB 줄어듦).
- **끝날 때**(오류 · Ctrl+C 포함) 자기가 띄운 PID 만 끄고, 다 꺼진 뒤 자기 잠금만 지운다.
- 거절 문구에 「종료됐는데 남음」이 붙은 PID 는 꺼졌는데 프로세스가 안 사라진 것이다(그래픽 드라이버 안에서 멈춤 등). 기다려도 안 풀릴 수 있으니 메인에 알린다.
- 새 2 인 점검 스크립트는 문지기 파일 머리의 세 줄(`Enter-UnrealGate` → `try` → `Exit-UnrealGate`)로 감싼다.
- **함정 — 바깥 시간제한 · 강제 종료**(2026-12-04): 언리얼을 띄우는 스크립트가 「시간을 넘기면 `Stop-Process -Force`」 로 끊거나, 부르는 쪽이 실행을 시간제한으로 감싸면 맵을 여는 도중의 에디터가 잘려 위의 「종료됐는데 남음」 프로세스가 된다(PC 전체의 언리얼이 막힌다). 그래서 바깥에서 자동으로 죽이지 않는다 — 끝날 때까지 기다리되 평소 걸리는 시간의 세 배(적어도 10 분)를 넘기면 **죽이지 말고** PID · 지난 시간 · 로그 마지막 줄을 찍고 0 이 아닌 코드(3)로 끝낸다. 남은 프로세스는 그 세션이 로그를 보고 정하고(맵을 여는 도중이면 기다린다), 살아 있는 동안 잠금은 놓지 않는다. `Scripts/Creatures/` 의 촬영 스크립트 열하나는 공용 도우미 `wait_unreal.ps1`(`Wait-GrimUnreal`)로 이렇게 바꿨다([QA-RIG-145](../qa/rigging)). `Scripts/Creatures` 밖 37 파일에는 「시간 넘으면 강제 종료」 가 남아 있다 — 그 스크립트를 다음에 고치는 세션이 `Wait-GrimUnreal` 로 바꾼다(화면 있는 실행 · 맵을 여는 도중의 강제 종료만 급하다. 2 인 점검은 서버 · 손님이 스스로 끝나지 않아 점검이 끝난 뒤 끄는 구조라 성격이 다르다). 폴더별(`Stop-Process` 가 든 `.ps1`, 2026-12-04): Base 2 · Companion 9 · Dressing 2 · Environment 2 · Integration 1 · Items 1 · MagicFX 2 · Online 1 · Perf 5 · QA 4(+ 문지기 `unreal_gate.ps1`) · Save 1 · Survival 3 · Terrain 3 · Tutorial 1.

## 실패 처리

- [버그 목록](../qa/bugs)에 한 줄: `BUG-<번호>` · 발견 날짜 · QA ID · 증상 · **재현 절차**(명령 그대로) · 기대 · 실제 · 증거 · **고칠 세션**(그 파일을 소유한 갈래 — `docs/systems/m*-plan.md` 의 소유 표) · 상태(열림 · 고침 · 확인됨).
- QA 세션은 기본적으로 고치지 않는다. 사소하고 명백한 것(오타 · 스크립트 시간표 · 문서 명령 틀림)만 고치고 상태를 「고침(QA)」으로 표시한다.
- 고친 세션은 그 QA 항목을 다시 돌려 ✅ 로 바꾸고 버그 상태를 「확인됨」으로.
- 사용자가 정해야 하는 것(스펙이 비었거나 두 문서가 다름)은 [결정 기록 · 미결 질문](../spec/decisions)에 Q 행으로 올리고 항목은 ⏸(Q 번호).

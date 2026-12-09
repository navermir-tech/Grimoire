# 성능 측정 방법

예산 · 규칙은 [성능 예산 · 최적화 규칙](../systems/performance). 이 페이지는 「같은 자리에서 다시 재는」 절차다.
최적화 커밋 전후로 한 번씩 돌려 숫자를 남긴다.

## 한 번에 재기

에디터를 닫고(같은 프로젝트를 두 프로세스가 열면 셰이더 · DDC 가 서로 막는다) PowerShell 에서:

```powershell
powershell -File Scripts\Perf\measure.ps1 -Label before                 # 렌더(약 4분) + 2인 네트워크(약 2.5분)
powershell -File Scripts\Perf\measure.ps1 -Label after -Only Render     # 렌더만
powershell -File Scripts\Perf\summarize.ps1 -Dir Saved\Perf\after -Compare Saved\Perf\before   # 전 → 후 표
```

다른 인자(기본값): `-Only All|Render|Net`, `-ResX 1920 -ResY 1080`, `-Settle 12`(옮긴 뒤 기다림 초) · `-SampleSeconds 10` · `-StartDelay 30`(맵이 뜬 뒤 첫 자리까지), `-Port 17790`(네트워크 실행), `-ExtraCmds`(아래), `-ExtraArgs`(렌더 · 네트워크 실행의 명령줄에 더함 — 맵을 읽기 전에 정해야 하는 콘솔 변수는 `-dpcvars=이름=값` 으로). 스크립트는 `Scripts/Perf/measure.ps1`, 표 만들기는 `Scripts/Perf/summarize.ps1`, 콘솔 명령은 `Source/Grimoire/Core/Perf/GrimPerfCapture.cpp`.

결과는 `Saved\Perf\<Label>\` 에 남는다(커밋하지 않는다 — 숫자는 [성능 문서](../systems/performance#측정-기록)에 옮긴다).

| 파일 | 내용 |
|---|---|
| `summary.md` | 요약 표 — 자리별 fps · 프레임 · 스레드 · GPU · 드로 콜, GPU 패스 상위, 네트워크, 메모리 |
| `render.log` | 렌더 실행 로그. `GrimPerf\|` 줄이 자리별 측정값 |
| `csv-<자리>.csv` | 자리별 CSV 프로파일러(`CsvProfile Start/Stop`, `r.GPUCsvStatsEnabled 1`) — 패스별 GPU 시간 |
| `memreport.txt` | 마지막에 `memreport -full` |
| `net-server.log` · `net-client.log` | 2인 헤드리스 실행. `GrimPerfNet\|` 줄이 연결당 대역폭 |

## 무엇을 재는가

**렌더**: RHI 를 켠 단독 게임(`-game -RenderOffscreen`, 1920 × 1080, VSync · 프레임 제한 끔)으로 L_OpenBeta 를 열고,
자리마다 폰을 옮겨(실제 플레이 카메라) 12초 기다린 뒤 10초 잰다. 시각은 오전(0.45)으로 고정, `GrimSuperCheat 1`.

| 자리 | 월드 cm(X, Y), Yaw | 무엇을 보려고 |
|---|---|---|
| door | 4000, 0, 0 | 탑 문 앞 — 그레이박스 · 글씨가 가장 많다 |
| path200 | 23246, 2090, −26 | 큰길 200 m — 보통 이동 |
| hilltop | 56800, −11000, 140 | 봉화 언덕 — 가장 멀리 보인다(그림자 · 폴리지 거리) |
| pond | 12500, −30000, −5 | 연못 — 물 · 반사 |
| valley | 232000, 6000, 57 | 계곡 입구 2.3 km — 스트리밍 · 숲 |
| creatures | `Grim.Go Jackalope` + 12마리 소환 | 생물 AI · 이동 |
| rain | path200 + `Grim.Weather.Set All Rain 0` | 비 Niagara · 젖은 표면 |

**네트워크**: 리슨 서버 + 클라이언트 1(`-nullrhi`) 로 가만히 · 생물 옆 · 비 구간을 20초씩 잰다. 값은 연결 하나당.

## 콘솔 명령(개발 빌드)

직접 PIE · 게임에서도 쓸 수 있다.

| 명령 | 하는 일 |
|---|---|
| `Grim.Perf.Goto <X> <Y> <Yaw> [Pitch] [지연초] [발 높이 Z]` | 로컬 폰을 그 XY 땅 위로 옮기고 그쪽을 보게 한다. 여섯째 인자(월드 cm)를 주면 땅 대신 그 높이에 세운다 — 마법탑 위층처럼 랜드스케이프가 아닌 바닥(`measure.ps1 -TowerOnly` 의 `t3entry` · `t3hall` · `t3gallery` · `t3lounge` · `t3dorm` · `t3terrace` · `t3lantern` — 리디자인 다 안 자리, 2026-12-03. 옛 3판 자리 `towerhall` · `t2*` 는 지웠다) |
| `Grim.Perf.Sample <이름> <초> [지연초]` | 프레임 · 게임 · 렌더 · RHI · GPU ms, p95, 끊김(33 ms 초과) 수, 드로 콜, 메모리, 액터 · 생물 · 글씨 수를 `GrimPerf\|` 한 줄로 |
| `Grim.Perf.Net <이름> <초> [지연초]` | 연결당 받음 · 보냄 kB/s, 패킷/s, 복제 객체 수를 `GrimPerfNet\|` 한 줄로. 「복제 객체」 는 서버 복제 목록 전체(맵 어디든 · 관련성 무관), 「활성」 은 그중 휴면이 아닌 것, 「연결 채널」(`net_channels`)은 연결 하나가 연 액터 채널 = 그 사람 근처에서 실제로 복제되는 것. 서버는 끝에 클래스별 많은 순 12 줄(`GrimPerfNetClass\|` — 요약 표 「클래스」), 레벨 수 · 영속 아닌 레벨의 WorldSettings 가 복제 상태인지 · 그 채널 수 · 셀 WorldSettings 고침 횟수(`GrimPerfNetWS\|`), 채널이 가장 많은 연결의 클래스별 채널 12 줄(`GrimPerfNetChan\|`)을 더 낸다. **복제 객체 수는 패키지로 잰 값이 기준**이다 — 쿡된 셀 WorldSettings 는 에디터 `-game` 에서 안 보인다([성능 예산](../systems/performance) 규칙 18) |

더 깊이 볼 때: `stat unit` · `stat gpu` · `stat scenerendering` · `stat streaming` · `stat net`, Unreal Insights(`-trace=default,gpu`),
`ProfileGPU`(한 프레임 패스 나무).

## 같은 바이너리로 전후 비교

PC 상태(다른 게임 · 에디터)가 바뀌면 실행마다 프레임이 수 ms 흔들린다. 최적화를 콘솔 변수로 켜고 끌 수 있게 만들고, 예전 동작을 `-ExtraCmds` 로 준 실행과 연달아 잰다.

```powershell
powershell -File Scripts\Perf\measure.ps1 -Label legacy -Only Render -ExtraCmds "Grim.Sky.SunRotationStep 0,Grim.DevLabels.MaxDistance 10000000"
powershell -File Scripts\Perf\measure.ps1 -Label after -Only Render
powershell -File Scripts\Perf\summarize.ps1 -Dir Saved\Perf\after -Compare Saved\Perf\legacy
```

맵을 읽기 전에 정해지는 동작(예: 맵 사물의 처음 휴면 `Grim.Net.StartupDormancy`)은 `-ExtraCmds` 로는 늦다 — `-ExtraArgs "-dpcvars=Grim.Net.StartupDormancy=0"` 처럼 명령줄로 준다.

## 드로 콜이 어디서 나나

`Scripts/Perf/drawcall_audit.py`(헤드리스 에디터, 약 1분)가 L_OpenBeta 의 측정 자리(door · hilltop · path200 · toweryard)마다 나나이트 아닌 메시의 드로 콜을 어림해 메시 · 폴더별로 큰 순서로 적는다 → `Saved/Perf/drawcall-audit.md`. 어림은 컴포넌트 × 섹션 × (1 + 그림자), 시야 100° · 끝 컬 거리 안, 가림 무시 — 실제 RHI 수보다 크다. 순위를 보고 고칠 곳을 고르는 데 쓴다.

## 주의
- 실행이 중간에 끊기면(다른 프로세스가 언리얼을 끄는 등) 렌더는 빠진 자리만, 네트워크는 처음부터 최대 2번 더 잰다(`render-retry*.log`). 다른 세션의 점검 스크립트는 자기 프로세스를 **Id 로** 끈다 — 이름으로 끄면 측정이 같이 죽는다.
- 네트워크 실행은 서버 · 클라이언트 모두 `t.MaxFPS 60` — 헤드리스는 제한이 없으면 1,000 fps 로 돌아 이동 RPC 가 실제의 몇 배가 된다.

- **에디터 바이너리**(`UnrealEditor-Cmd -game`)로 잰다. 쿡한 Development · Shipping 보다 게임 스레드가 무겁다 — 절대값보다 **전후 비교**에 쓴다.
- 첫 실행은 셰이더 컴파일 · DDC 채우기로 숫자가 튄다. 기준값은 두 번째 실행부터 쓴다.
- `-RenderOffscreen` 은 창이 없을 뿐 GPU 를 똑같이 쓴다. 다른 GPU 작업(브라우저 영상 · 다른 에디터)을 끄고 잰다.
- **생물 면 수 견줌(`Scripts/Perf/measure_rig.ps1`, Q307)**: Q361(2026-12-02)로 견줌 몸 넷(옛 `SK_BlackDog_walk` · `Q307High` · `Q307Tripo`)을 지워, 스크립트는 이제 게임 몸 `SK_BlackDog_set` + 트롯 150 하나만 잰다 — 예전 q307 측정값과는 몸 · 애님이 달라 견줄 수 없다.

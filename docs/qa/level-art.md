# QA — 레벨 아트

[QA 절차](../dev/qa) · 무엇을 어디에 [레벨 디자인 노트 「8. 레벨 아트 1차」](../dev/level-design#_8-레벨-아트-1차-—-fab-팩-시험-적용-2026-11-08) · 팩 규칙 [마켓 · Fab 에셋 팩](../dev/market-assets). 마지막 실행 **2026-11-08**(`claude/level-dress-fccf15`).

다시 돌리기(순서 — [레벨 디자인 「8」 풀 지도](../dev/level-design#풀-지도-—-랜드스케이프는-처음부터-새-재질로-2026-11-08)):

```powershell
$Cmd = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
# 1) 레벨 아트 에셋(처음 한 번 · 지형 재질을 고칠 때는 $env:GRIM_DRESS_LANDSCAPE = "1")
& $Cmd "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Terrain\dress_openbeta.py" -unattended -nop4 -nosplash -AllowCommandletRendering
# 2) 맵을 새 재질로 처음부터 → 3) 서식 구역 → 4) 입히기(랜드스케이프는 그대로). 4) 만 두 번 돌려도 같은 결과
& $Cmd "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Terrain\build_openbeta.py" -unattended -nop4 -nosplash -AllowCommandletRendering
& $Cmd "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Integration\place_openbeta_gameplay.py" -unattended -nop4 -nosplash -nullrhi
& $Cmd "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Terrain\dress_openbeta.py" -unattended -nop4 -nosplash -AllowCommandletRendering
# 전 · 후 스크린숏 → docs/public/qa/level-dress-<자리>-<Tag>.jpg
powershell -File Scripts\Terrain\shoot_openbeta.ps1 -Set dress -Tag after
```

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-LVL-001 | R16 | 시작 구역(마탑 구간) 식생이 팩 메시로 바뀌고 구역 밖은 그레이박스 그대로 | ② `dress_openbeta.py` 로그 `식생 Tree/Bush/Rock` · `개수` | 구역 안 나무 · 덤불 · 바위가 FT_Dress_* 로, 밖은 FT_Terrain_* 로(합이 생성기 자리 수와 같다) | ✅ 11-08 — 구역 안 나무 933 · 덤불 995 · 바위 194(`FT_Dress_*`), 밖 원뿔 나무 6,724 · 덤불 6,747 · 바위 3,415(`FT_Terrain_*`), 길가 123 | `dress_openbeta.py` 로그 「개수 Dress.* · Greybox.* · PathEdge.*」 |
| QA-LVL-002 | — | 다시 돌려도 같은 결과(손 소품이 쌓이지 않는다) | ② `dress_openbeta.py` 를 두 번 → 외부 액터 파일 수 | 두 번째 로그 「지난 LevelDress 액터 25개 지움」 · 「외부 액터 파일 25개 지움」, 외부 액터 파일 수가 그대로 | ✅ 11-08 — 그루터기를 뺀 뒤 1,543 → 1,543(35 → 25 개 지움 · 25 개 놓음), 그 전 실행도 1,553 → 1,553 | `dress_openbeta.py` 로그 · `Content/__ExternalActors__/Grimoire/Maps/L_OpenBeta/` 파일 수 |
| QA-LVL-003 | — | 랜드스케이프 재질이 맵 전체에서 `M_Terrain_Dress` | ② `build_openbeta.py` 로그 「랜드스케이프 재질: M_Terrain_Dress」 · `dress_openbeta.py` 로그 「랜드스케이프 재질 그대로: M_Terrain_Dress (프록시 32개)」 · ③ 스크린숏 | 두 줄 모두, 화면에 StyleHex 흙 · 풀 텍스처 · 길 | ✅ 11-08 — 두 줄 모두, 스크린숏에 StyleHex 흙 · 풀 · 길 | 로그 · `level-dress-*-after.jpg` |
| QA-LVL-004 | — | 랜드스케이프 풀(StyleHex 풀 · 꽃 · 풀포기)이 풀밭에만 나고 길 · 모래 · 바위 비탈에는 안 난다 | ③ 스크린숏 `level-dress-path100/path200/pond-after` | 길 · 연못 모래 위 풀 없음, 풀밭은 빽빽, 45 m 밖에서 사라짐 | ✅ 11-08 — 길 · 연못 모래 위 풀 없음, 풀밭 빽빽, 멀리는 맨 땅 색 | `level-dress-path100/path200/pond-after.jpg` |
| QA-LVL-005 | — | 풀이 땅 높이에 난다 — 탑 평지 · 언덕 꼭대기에도 나고 하늘에 뜬 풀이 없다 | ③ `level-dress-door-after` · `hilltop-after` · `scan-trunk-after` | 탑 문 앞 · 봉화 언덕 꼭대기 풀밭에 풀, 화면 어디에도 뜬 풀 없음 | ✅ 11-08 — 탑 문 앞 · 봉화 언덕 꼭대기에 풀, 뜬 풀 없음(맵을 새 재질로 다시 만든 뒤. 그 전에는 ❌ — [레벨 디자인 「8」 풀 지도](../dev/level-design#풀-지도-—-랜드스케이프는-처음부터-새-재질로-2026-11-08)) | `level-dress-door/hilltop/scan-trunk-after.jpg` |
| QA-LVL-006 | — | 랜드마크 · POI · 길 · 측정 자리가 그대로이고 손 소품이 막지 않는다 | ② `check_openbeta.ps1` · `check_tutorial.ps1`(맵 · 걷기 · 표식) · ③ 스크린숏 | PASS, 소품이 길 · POI 블록 위에 없다 | ✅ 11-08 — `openbeta` PASS · `tutorial` PASS(맵 · 시작 자리 · 걷기 · 헤엄 · 표식), 자동화 179/179. 전체 `run_all.ps1` 에서 맵과 무관한 2인 스크립트 `taming` 만 ❌ — 이미 열린 [BUG-007](./bugs)(고정 시계, 「탄 채 시전」 한 줄, `L_M1_Sandbox`), `storage` 는 1회 실패 뒤 다시 돌려 PASS | `Saved\QA\summary.txt` · `openbeta.txt` · `tutorial.txt` |
| QA-LVL-007 | — | 구름 카드가 하늘 컨트롤러 밤낮과 따로 놀지 않는다(밤에 어두움) | ③ `grim.Time.Set 23` 뒤 스크린숏(`level-dress-night`) | 밤 하늘에서 구름이 빛나지 않는다 | ✅ 11-18 — [BUG-008](./bugs) 고친 뒤 밤(0.02) 그림에서 구름 카드는 어두운 회색으로 하늘보다 조금 밝을 뿐 빛나지 않는다(11-08: ⏸ — 장면 전체가 낮처럼 밝아 판단 못 함) | `night-meadow-after.jpg`([QA — 생존 「밤 화면」](./survival#밤-화면-q101)) · `level-dress-night-after.jpg`(고치기 전) |
| QA-LVL-008 | R16 | 성능 예산 안 | ① `measure.ps1 -Label level-dress -Settle 25`(전체) | QA-PRF-001~008 모두 예산 안 | ✅ 11-08 — GPU 3.80 ~ 5.14 ms · 게임 2.44 ~ 2.94 · 렌더 4.73 ~ 6.13 · p95 ≤ 7.2 · 끊김 0 · 드로 콜 ≤ 1,068 · 2.93 GB · 대역폭 ≤ 5.4 kB/s | `Saved\Perf\level-dress\summary.md`, [QA — 성능 측정 기록](./perf#측정-기록) |
| QA-LVL-009 | — | 쓰는 팩 파일만 저장소에 | `add_pack_assets.ps1 -DryRun` | 팩별 개수 · 크기, 맵 · 우리 에셋이 참조하는 것만 | ✅ 11-08 — 116 개 202.2 MB: StyleHex 107 개 127.5 MB · BlackCherry 6 개 71.6 MB · HandPaintedClouds 3 개 3.2 MB(그루터기는 134 MB 라 맵에서 뺌) | `Saved\PackDeps\summary.txt` · `used_pack_files.txt` |

**결과(11-08)**: 통과 8 · 실패 0 · 보류 1(QA-LVL-007 — BUG-008). 11-18 BUG-008 을 고친 뒤 QA-LVL-007 ✅ → 통과 9 · 보류 0.

![밤 23시 — 장면이 낮처럼 밝다(BUG-008), 구름 카드는 장면과 같은 밝기](/qa/level-dress-night-after.jpg)

## 전 · 후 (측정 자리 가운데 시작 구역, 눈높이 1.8 m)

| 자리 | 전(그레이박스) | 후(레벨 아트 1차) |
|---|---|---|
| 탑 문 앞(`door`) | ![](/qa/level-dress-door-before.jpg) | ![](/qa/level-dress-door-after.jpg) |
| 큰길 100 m | ![](/qa/level-dress-path100-before.jpg) | ![](/qa/level-dress-path100-after.jpg) |
| 큰길 200 m(`path200`) | ![](/qa/level-dress-path200-before.jpg) | ![](/qa/level-dress-path200-after.jpg) |
| 연못가(`pond`) | ![](/qa/level-dress-pond-before.jpg) | ![](/qa/level-dress-pond-after.jpg) |
| 봉화 언덕 꼭대기(`hilltop`) | ![](/qa/level-dress-hilltop-before.jpg) | ![](/qa/level-dress-hilltop-after.jpg) |

### Q124 · Q125 판단 자료

측정 자리 아님 — 사실적 스캔(쓰러진 나무 · 그루터기)이 StyleHex 옆에 보이는 자리.

| 동쪽 목초지(풍차 쪽, 그루터기 · 쓰러진 나무) | 연못 북동(쓰러진 나무 · 큰 바위) |
|---|---|
| ![](/qa/level-dress-compare-east-after.jpg) | ![](/qa/level-dress-compare-pond-after.jpg) |
| **쓰러진 나무 스캔 12 m 앞**(가운데 오른쪽, 풀에 묻힘) | **그루터기 스캔 9 m 앞**(가운데 어두운 덩이 — 그 뒤 용량 때문에 맵에서 뺐다) |
| ![](/qa/level-dress-scan-trunk-after.jpg) | ![](/qa/level-dress-scan-stump-after.jpg) |

Megaplants 참나무(`Tree_English_Oak_Forest_01_B`, 탑 서쪽 130 m) — 시험으로 놓았다가 지금 맵에서는 뺐다. 왼쪽은 프로젝트 설정 그대로(`r.Nanite.Foliage` 꺼짐 — 줄기 · 가지만), 오른쪽은 명령줄로만 켜서(`-ini:Engine:[/Script/Engine.RendererSettings]:r.Nanite.Foliage=True`, 처음 한 번 셰이더 다시 컴파일 수 분) 찍었다. 두 그림 오른쪽 위 하늘에 뜬 풀은 그때 남아 있던 구운 풀 지도 탓이다(뒤에 고침 — [레벨 디자인 「8」 풀 지도](../dev/level-design#풀-지도-—-랜드스케이프는-처음부터-새-재질로-2026-11-08)).

| `r.Nanite.Foliage` 꺼짐(지금) | 켬(시험) |
|---|---|
| ![](/qa/level-dress-q125-oak-bare.jpg) | ![](/qa/level-dress-q125-oak-nanitefoliage.jpg) |

- 켜면 잎이 나오지만 **어두운 사진 초록**이라 밝은 연두의 StyleHex 나무 옆에서 다른 그림처럼 보인다 — 쓰려면 Q124 의 회화풍 마스터 머티리얼(채도 · 색)이 함께 필요하다. 형태(가지 구조 · 실루엣)는 가장 좋다.

## 레벨 디자인 2차 (2026-11-08)

무엇을 왜 [레벨 디자인 「9」](../dev/level-design#_9-레벨-디자인-2차-—-능선-·-자연-분포-·-구간-구도-2026-11-08). 마지막 실행 **2026-11-08**(`claude/level-design-2-0ec4f5`).

```powershell
# 레이아웃만(맵 없이, 1 분): 설계 검사 · 등고선 지도 · 식생 점 → Saved/Terrain/preview/
& $Cmd "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Terrain\preview_openbeta.py" -unattended -nop4 -nosplash -nullrhi
python Scripts\Terrain\overlay_foliage.py
# 맵: 위 「다시 돌리기」 2) ~ 4) 그대로(build → gameplay → dress). 스크린숏(눈높이 · 하늘 19 장, 약 12 분)
powershell -File Scripts\Terrain\shoot_openbeta.ps1 -Set ld2 -RunSeconds 900
```

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-LVL-010 | — | 마탑 구간 땅에 능선 · 안부 · 골이 있고, 길이 골 · 안부로 지난다 | ③ `ld2-westspine` · `ld2-eastsaddle` · `ld2-hiddenvale` · `ld2-sector-aerial` · 등고선 지도 | 서쪽 등줄기 등성이 위 바위, 동쪽 길이 낮은 고갯마루를 넘고 너머에 풍차, 두 능선 사이 숨은 골. 둥근 언덕이 같은 간격으로 늘어선 「달걀판」이 아니다 | ✅ 11-08 — 서쪽 등줄기 위 큰 바위 · 외딴 나무, 동쪽 길이 안부(8 m)를 넘고 너머에 풍차, 남동 숨은 골 비탈에 침식 물길. 하늘에서 결 있는 등성이 · 골(둥근 언덕 117 → 59) | |
| QA-LVL-011 | — | 설계 검사가 지켜진다(경사 · 구역 높이 차 · 시선 · 밀도 · 길 경사 · 마탑 구간) | ① `Grimoire.Terrain.*` · `preview_openbeta.py` 의 `analysis.txt` | 모두 통과(마탑 구간 가림 기준 65 % — 결정 기록 2026-11-08) | ✅ 11-08 — 경사 72.1 % · 목초지 → 구릉 28.2 m · 시선 최소 3 · 밀도 244 m · 길 12.9°, 마탑 구간 경사 71.7 % · 가림 69.5 % · 랜드마크 100 %(최소 2) · POI 94~116 m(테스트 `Design.*` 5 통과) | |
| QA-LVL-012 | — | 능선(점마다 높이 · 양쪽 폭) · 침식이 정해진 대로 · 다시 돌려도 같다 | ① `Grimoire.Terrain.Generator.Ridgeline` | 꺾은점 꼭대기 = 바닥 + 높이, 안부가 낮다, 왼쪽 폭 밖은 바닥, 침식은 같은 시드 = 같은 높이 · 4 m 넘게 바꾸지 않는다 | ✅ 11-08 — `Generator.Ridgeline` 통과 | |
| QA-LVL-013 | — | 나무 · 덤불 · 바위가 격자로 보이지 않는다 — 숲덩이 · 빈터 · 숲 가장자리 덤불 · 등성이 바위 · 물가 나무 | ① `Grimoire.Terrain.Foliage.Natural`(포아송 간격 · 종 값) · ③ `ld2-hilltop` · `ld2-path200` · `ld2-path400` · 식생 점 지도 | 자리끼리 최소 간격을 지키고, 숲이 몇 그루씩 모인 덩이와 빈터로(고른 간격 「과수원」 아님), 종이 무리 지어 섞인다 | ✅ 11-08 — `Foliage.Natural` 통과. 1회차 숲이 과수원처럼 고른 간격 → 숲 안 덩이(24 m)를 더해 고침(`ld2-path400` 자작나무 숲덩이 · `ld2-hilltop` 덩이 · 빈터) | |
| QA-LVL-014 | — | 구간 구도가 콘셉트 아트대로 | ③ `ld2-path100` · `ld2-path200`(돌담 · 돌 표지) · `ld2-windmill`(밀밭 · 울타리 · 건초 · 곳간) · `ld2-pond`(징검돌 · 섬) · `ld2-door`(등불) | 소품이 길 · 물 · POI 블록 위에 없고 콘셉트 구도로 읽힌다 | ✅ 11-08 — 1회차 지적(등불이 크고 문 앞을 가림 · 밀밭이 회색 판 · 곳간 지붕이 뒤집힘 · 연못 섬이 물속 덩이 · 풍차 언덕을 나무가 가림)을 고친 뒤 다시 찍음 | |
| QA-LVL-015 | — | 거대 고목 큐브 목업 — 멀리서 둥근 큰 나무, 가까이서 뿌리 · 줄기 · 가지가 나뉜다 | ③ `ld2-tree-far`(약 480 m) · `ld2-tree-near`(120 m) · `ld2-tree-under`(30 m) · `ld2-aerial-tree` | 원기둥 하나가 아니라 판뿌리 · 비틀린 줄기 마디 · 가지 · 잎 덩어리 묶음, 멀리서 버섯 · 우산이 아닌 둥근 덩어리 | ✅ 11-08 — 2회차까지 멀리서 「버섯」 실루엣 → 줄기 7 → 5 마디 · 가지를 낮추고 아래 치마 묶음을 더해 둥근 참나무 덩어리로(`ld2-tree-far` · `ld2-aerial-tree`), 밑에서 판뿌리 · 비틀린 줄기 마디(`ld2-tree-under`) | |
| QA-LVL-016 | — | 하늘 구역 이름 — 구역 안 · 멀리서 읽히고, 끌 수 있고, 출시 빌드엔 없다 | ③ `ld2-labels-door` · `ld2-aerial-region` · `Grim.DevLabels.Sections 0` 뒤 `ld2-labels-off` · 코드 `AGrimDevLabel::AreSectionLabelsEnabled`(`UE_BUILD_SHIPPING` 이면 거짓) | 한글이 네모로 깨지지 않고 구역 위 하늘에 보인다, 끄면 사라진다(POI 글씨는 그대로) | ✅ 11-08 — 구역 8 · 소구역 12 가 한글로 보이고, `Grim.DevLabels.Sections 0` 이면 하늘 이름만 사라진다(POI 글씨는 남음). 출시 빌드는 코드로 확인(`UE_BUILD_SHIPPING` → 위젯을 만들지 않음) | |
| QA-LVL-017 | R16 | 걷기 · 표식 · 시작 · 탑 | ② `check_openbeta.ps1` · `check_tutorial.ps1` | PASS | ✅ 11-08 — `openbeta` PASS · `tutorial` PASS(`run_all.ps1 -Only automation,openbeta,tutorial`), 자동화 181/181(새 `Generator.Ridgeline` · `Foliage.Natural` 포함 — 처음엔 침식 상한 4 m 가 시험 능선의 가파른 비탈에 걸려 실패, 최대 6 m · 평균 0.5 m 로 고쳐 통과) | |
| QA-LVL-018 | R16 | 성능 예산 안 | ① `measure.ps1 -Label level-design-2 -Settle 25`(전체) | QA-PRF-001~008 모두 예산 안 | ✅ 11-08 — GPU 4.10 ~ 4.43 ms · 게임 2.47 ~ 3.09 · 렌더 5.17 ~ 5.53 · p95 ≤ 6.8 · 끊김 0 · 드로 콜 ≤ 1,473 · 2.86 GB · 대역폭 ≤ 5.8 kB/s — [성능 측정 기록](../systems/performance#측정-기록) | |
| QA-LVL-019 | — | 쓰는 팩 파일만 저장소에(늘어난 것만) | `add_pack_assets.ps1 -DryRun` | 1차 202 MB 에서 조금만 늘어남(돌 2 · 바위 2 메시) | ✅ 11-08 — 126 개 218.4 MB(1차 116 개 202.2 MB 에서 StyleHex 돌 2 종 메시 · 재질 · 텍스처 10 개 +16 MB). 잎 재질 인스턴스 3 은 우리 에셋(`Content/Grimoire/Terrain/Dress/`) | |

**결과(11-08)**: 통과 10 · 실패 0(QA-LVL-010 ~ 019). 사람 눈 검토는 세 회차 — 회차마다 본 것 · 고친 것은 [레벨 디자인 「9」 결과](../dev/level-design#결과-2026-11-08-—-세-번-고쳐-찍었다)

### 전 · 후 (같은 자리 · 같은 카메라, 눈높이 1.8 m)

| 자리 | 전(레벨 아트 1차) | 후(레벨 디자인 2차) |
|---|---|---|
| 탑 문 앞 | ![](/qa/level-dress-door-after.jpg) | ![](/qa/ld2-door.jpg) |
| 큰길 100 m | ![](/qa/level-dress-path100-after.jpg) | ![](/qa/ld2-path100.jpg) |
| 큰길 200 m | ![](/qa/level-dress-path200-after.jpg) | ![](/qa/ld2-path200.jpg) |
| 연못 | ![](/qa/level-dress-pond-after.jpg) | ![](/qa/ld2-pond.jpg) |
| 봉화 언덕 꼭대기 | ![](/qa/level-dress-hilltop-after.jpg) | ![](/qa/ld2-hilltop.jpg) |
| 하늘에서 마탑 구간 | ![](/art/terrain/openbeta-sector-aerial-v3.jpg) | ![](/qa/ld2-sector-aerial.jpg) |

### 구간마다 (2차 새 자리)

| 서쪽 등줄기 | 동쪽 안부 너머 풍차 | 남동 숨은 골 |
|---|---|---|
| ![](/qa/ld2-westspine.jpg) | ![](/qa/ld2-eastsaddle.jpg) | ![](/qa/ld2-hiddenvale.jpg) |
| **풍차 마당** | **큰길 400 m — 꽃길 초원** | **부유석 언덕** |
| ![](/qa/ld2-windmill.jpg) | ![](/qa/ld2-path400.jpg) | ![](/qa/ld2-floatsteps.jpg) |
| **거대 고목 — 480 m** | **거대 고목 — 120 m** | **거대 고목 — 30 m 밑** |
| ![](/qa/ld2-tree-far.jpg) | ![](/qa/ld2-tree-near.jpg) | ![](/qa/ld2-tree-under.jpg) |
| **하늘 구역 이름(탑 문 앞)** | **구역 이름 끔(`Grim.DevLabels.Sections 0`)** | **하늘 700 m — 지역 전체** |
| ![](/qa/ld2-labels-door.jpg) | ![](/qa/ld2-labels-off.jpg) | ![](/qa/ld2-aerial-region.jpg) |
| **바다 위 280 m — 콘셉트 전경 구도** | **고목 남쪽 하늘 220 m** | |
| ![](/qa/ld2-aerial-south.jpg) | ![](/qa/ld2-aerial-tree.jpg) | |

## 레벨 디자인 3차 (2026-11-08)

무엇을 왜 [레벨 디자인 「10」](../dev/level-design#_10-레벨-디자인-3차-—-능선-·-개울-·-샘-·-돌담-·-채움-2026-11-08). 마지막 실행 **2026-11-08**(`claude/level-design-3-148999`).

```powershell
# 맵: 위 「다시 돌리기」 그대로(build → gameplay → dress). 스크린숏(눈높이 · 하늘 33 장, 약 18 분)
powershell -File Scripts\Terrain\shoot_openbeta.ps1 -Set ld3 -RunSeconds 1300
# 돌담 뜬 돌 검사(맵에 놓인 인스턴스)
& $Cmd "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Terrain\check_walls.py" -unattended -nop4 -nosplash -nullrhi   # → Saved/Terrain/ld3_wall_check.json
```

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-LVL-020 | — | 능선이 이어진 날카로운 등성이로 읽힌다(고분 아님) | ① `Grimoire.Terrain.Generator.SharpRidge` ③ `ld3-hilltop` · `ld3-pond` · `ld3-aerial-south` · `ld3-sector-aerial` | 꼭대기 옆 6 m 가 이미 낮다(둥근 돔 아님), 한쪽이 가파르다, 등성이가 끊기지 않는다. 눈으로: 길게 이어진 등줄기 · 지맥 · 군데군데 바위 | ✅ 11-08 — 테스트 통과. 연못 · 언덕 꼭대기에서 등줄기 실루엣이 하늘에 이어지고, 1 회차 지구라트 띠는 층을 흔들어 없앴다 | |
| QA-LVL-021 | — | 개울이 자연스럽고 연못과 틈 없이 이어진다 | ① `Generator.NaturalCreek`(물 단조 감소 · 끝 = 연못 물 높이 · 합류부에 물 있음 · V 자) ③ `ld3-creek-upper` · `ld3-creek-mid` · `ld3-pond-junction` · `ld3-pond-aerial` · `ld3-creek-aerial` | 굽이 · 폭 변화 · 소 · 돌 · 둑, 상류 V 자 → 하류 넓음. 연못 어귀에 물이 끊기지 않는다 | ✅ 11-08 — 테스트 통과, 한 메시로 이어진 물 표면(`SM_Water_Creek_TowerBrook`). 1 회차 도랑 · 모래 띠 · 흙탕물을 고쳤다 | |
| QA-LVL-022 | — | 돌담 돌이 뜨지 않는다(수치) | ① 쌓을 때 `Saved/Terrain/ld3_wall_report.json` · 맵에 놓인 뒤 `check_walls.py`(바닥 ↔ 랜드스케이프 라인 트레이스 / 아래 돌 안) | 뜬 돌 0 | ✅ 11-08 — 쌓을 때 돌 4,525: 밑돌 모서리 ≤ 7 cm, 윗단은 아래 돌에 2.9 cm 이상 묻힘. 맵 검사 돌 6,421(돌담 + 돌무더기 · 돌집 · 봉화대): 땅 3,022 · 돌 위 3,399 · **뜬 돌 0**. 처음 7 개 → 봉화대 윗단 높이 고침 | |
| QA-LVL-023 | — | 돌담이 불규칙하고 자연스럽다 | ③ `ld3-wall-a` ~ `ld3-wall-e` · `ld3-path100` · `ld3-path200` | 돌 크기 · 방향이 제각각, 끊긴 곳 · 무너진 곳 · 밑동 풀, 땅을 따라 오르내린다. 같은 간격 반복 없음 | ✅ 11-08 — 큰길 담 13 줄 · 비탈 담 8 줄 · 양 우리 6, 무너진 돌 423. 돌탑처럼 솟은 곳을 3 회차에 고쳤다 | |
| QA-LVL-024 | — | 다리가 곧고 수평, 양쪽 둑에 얹혔다 | ① `Generator.NaturalCreek`(다리 하나 · 양끝 노면 = 상판) · 로그 `다리 …: 사이각` ③ `ld3-bridge` · `ld3-bridge-top` · `ld3-bridge-side` · `ld3-fill-road780` | 널이 길 방향에 직각, 물 위 1.6 m, 양쪽이 땅에 닿는다 | ✅ 11-08 — 사이각 89° · 84° · 83°(처음 67° → 물길을 다시 그음). 다리 위 꽃을 없앴다 | |
| QA-LVL-025 | — | 샘이 바위 틈에서 솟는다 | ③ `ld3-spring` · `ld3-spring-near` | 말굽꼴 이끼 바위 · 내민 판 바위 아래 웅덩이, 풀 · 갈대, 흘러나가는 물길, 동심원 | ✅ 11-08 — 구도 확인. 거품 · 튀는 물은 없음(Q135) | |
| QA-LVL-026 | — | 짐수레가 길가에 있고 이야기가 읽힌다 | ③ `ld3-cart` · 레이아웃 `Poi_Meadow_Cart` · `Poi_Pasture_Cart` | 큰길 굽이 길섶, 기운 수레 · 빠진 바퀴 · 쏟아진 짐 | ✅ 11-08 — 길에서 3.4 m 길섶, POI 블록을 겹치지 않음(`bNoGreybox`) | |
| QA-LVL-027 | — | 빈 곳이 채워졌다 · 콘셉트 재사용 | ③ `ld3-fill-road520` · `ld3-fill-road640` · `ld3-path400` · `ld3-hiddenvale` · 표 [콘셉트 목록](../dev/level-design#콘셉트-·-에셋-목록-전수-—-어디에-몇-번) | 작은 콘셉트 여러 변형 · 큰 콘셉트 1 ~ 2 번 더 | ✅ 11-08 — 작은 소품 묶음 약 280 곳, 큰 콘셉트 추가 6 곳 | |
| QA-LVL-028 | — | 설계 검사 · 전체 자동화 · 맵 점검 | ① `Grimoire.*` ② `check_openbeta.ps1` · `check_tutorial.ps1` | 모두 통과 | ✅ 11-08 — 자동화 185/185, `openbeta` · `tutorial` PASS, 전체 경사 70.4 % · 시선 최소 3 · 구간 가림 65.5 % · 랜드마크 최소 1 | |
| QA-LVL-029 | R16 | 성능 예산 안 | ① `measure.ps1 -Label level-design-3 -Settle 25` | QA-PRF-001 ~ 008 예산 안 | ✅ 11-09 — 렌더(`level-design-3b`, 셰이더 캐시가 찬 상태): GPU 4.30 ~ 4.67 ms · 게임 3.10 ~ 3.60 · 렌더 5.53 ~ 6.15 · p95 ≤ 7.6 · 33 ms 넘는 프레임 1 번(70 초) · 드로 콜 533 ~ 1,256 · 메모리 2.61 ~ 2.91 GB. 네트워크(`level-design-3`): 서버 보냄 2.0 ~ 5.5 kB/s · 월드 틱 1.57 ~ 2.12 ms. 재질을 막 바꾼 직후 첫 측정은 셰이더 컴파일로 33 ms 넘는 프레임 5 번(GPU 4.16 ~ 5.44) — [성능 측정 기록](../systems/performance#측정-기록) | |
| QA-LVL-030 | — | 쓰는 팩 파일만 저장소에 | `add_pack_assets.ps1 -DryRun` | 수백 MB 넘지 않음 | ✅ 11-08 — 합계 146 개 236.4 MB(2차 126 개 218.4 MB + 20 개 18 MB — 돌 · 풀 메시 · 재질 · 텍스처). `WaterMaterials`(CC BY, Q126 미결)는 쓰지 않는다 | |

### 전 · 후 (같은 자리 · 같은 카메라)

| 자리 | 2차 | 3차 |
|---|---|---|
| 탑 문 앞 | ![](/qa/ld2-door.jpg) | ![](/qa/ld3-door.jpg) |
| 큰길 100 m | ![](/qa/ld2-path100.jpg) | ![](/qa/ld3-path100.jpg) |
| 큰길 200 m | ![](/qa/ld2-path200.jpg) | ![](/qa/ld3-path200.jpg) |
| 연못 | ![](/qa/ld2-pond.jpg) | ![](/qa/ld3-pond.jpg) |
| 봉화 언덕 꼭대기 | ![](/qa/ld2-hilltop.jpg) | ![](/qa/ld3-hilltop.jpg) |
| 바다 위 280 m | ![](/qa/ld2-aerial-south.jpg) | ![](/qa/ld3-aerial-south.jpg) |
| 하늘에서 마탑 구간 | ![](/qa/ld2-sector-aerial.jpg) | ![](/qa/ld3-sector-aerial.jpg) |

### 고친 곳마다

| 샘 | 상류 | 굽이 |
|---|---|---|
| ![](/qa/ld3-spring-near.jpg) | ![](/qa/ld3-creek-upper.jpg) | ![](/qa/ld3-creek-mid.jpg) |
| **다리(길에서)** | **다리(위에서)** | **연못 어귀** |
| ![](/qa/ld3-bridge.jpg) | ![](/qa/ld3-bridge-top.jpg) | ![](/qa/ld3-pond-junction.jpg) |
| **짐수레** | **돌담** | **돌담 · 비탈 담** |
| ![](/qa/ld3-cart.jpg) | ![](/qa/ld3-wall-c.jpg) | ![](/qa/ld3-wall-b.jpg) |
| **서쪽 등줄기** | **봉화 언덕 쪽** | **동쪽 등줄기** |
| ![](/qa/ld3-ridge-west.jpg) | ![](/qa/ld3-ridge-north.jpg) | ![](/qa/ld3-ridge-east.jpg) |

## 물 재질 (Q126) (2026-11-09)

무엇을 왜 [지형 「물 재질」](../systems/terrain#물-재질) · 결정 [Q126](../spec/decisions#미결-질문) · 표기 [크레딧](../art/credits). 마지막 실행 **2026-11-09**(`claude/serene-stonebraker-d7fe81`).

```powershell
# 재질만 다시 입히기(메시 다시 굽기 포함) — dress_assets.py 의 WATER_SCALARS · WATER_COLORS 를 고친 뒤
& "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Terrain\apply_water_material.py" -unattended -nop4 -nosplash -nullrhi
# 스크린숏(낮 · 황혼, 약 6 분씩)
powershell -File Scripts\Terrain\shoot_openbeta.ps1 -Set water -Tag day -RunSeconds 700
powershell -File Scripts\Terrain\shoot_openbeta.ps1 -Set water -Tag dusk -TimeOfDay 0.74 -RunSeconds 700
```

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-LVL-031 | — | 물 표면이 팩 재질이고 물로 읽힌다 | ③ `water-*-day` · `water-pond-aerial-day` | 연못에 하늘 · 나무가 비치고, 위에서 봐도 흙길로 보이지 않는다 | ✅ 11-09 — `M_River` 인스턴스 `MI_Dress_Water`. 첫 시도 `M_River_Cheaper` 는 볼륨 라이팅이라 하늘을 반사하지 못해 흙길처럼 보여 뺐다 | 아래 표 |
| QA-LVL-032 | — | 물결이 개울을 따라 흐르고 격자무늬가 없다 | ③ `water-creek-mid-day` · `water-creek-aerial-day` · `water-mouth-top-day` | 물길 방향 물결, 연못 어귀에 UV 경계가 튀지 않는다 | ✅ 11-09 — 호 길이 UV 가 1 m 칸마다 끊겨 격자무늬가 보이던 것을 연속값으로 고쳤다(`SampleNaturalWater`). 어귀 매끄러움 | 아래 표 |
| QA-LVL-033 | — | 황혼 · 밤에도 어울리고 스스로 빛나지 않는다 · 샘 동심원이 그대로 | ③ `water-*-dusk`(`Grim.Creature.Time 0.74`) · `water-*-night`(0.96) · `water-spring-top-day` | 황혼 하늘 색을 비춘다. 밤에 물이 빛나지 않는다. 물머리에 동심원 | ✅ 11-09 — 황혼에 하늘 · 언덕이 비치고 밤에는 어둡게 잦아든다. `Spring_Ripple` 동심원이 물 위에 또렷하다 | 아래 표 |
| QA-LVL-034 | R16 | 성능 예산 안 — 반투명 물 비용 | ① `measure.ps1 -Label water-q126 -Only Render -Settle 25` | 연못 · 계곡 자리가 `merge-ld3` 와 비슷하고 예산 안 | ✅ 11-09 — 연못 GPU 4.28 ms(`merge-ld3` 4.45) · 계곡 4.18(같음), 전체 GPU 4.18 ~ 4.86 · 게임 2.57 ~ 3.17 · 렌더 5.10 ~ 5.87 · p95 6.1 ~ 6.9 · 33 ms 초과 1번(탑 문 앞 첫 자리 37 ms) · 드로 콜 534 ~ 1,110 · 메모리 2.99 ~ 3.08 GB. 생물 자리 GPU 4.86 은 그림자 깊이 1.24 ms 탓(물 없는 자리) | `Saved\Perf\water-q126\summary.md`([QA — 성능](./perf)) |
| QA-LVL-035 | — | 자동화 · 맵 점검 | ① `Automation RunTests Grimoire` ② `check_openbeta.ps1` · `check_tutorial.ps1` | 모두 통과 | ✅ 11-09 — 자동화 187/187, `openbeta` · `tutorial` PASS | 로그 |
| QA-LVL-036 | — | 쓰는 팩 파일만 저장소에 · 크레딧 | `add_pack_assets.ps1 -DryRun` · [크레딧](../art/credits) | `WaterMaterials` 는 쓰는 파일만, CC BY 표기 있음 | ✅ 11-09 — `WaterMaterials` 16 개 11.7 MB(재질 · 함수 · 물결 텍스처), 팩 합계 162 개 248.1 MB. 크레딧에 저작자 · 라이선스 · 고친 점 | `Saved\PackDeps\summary.txt` |

알려진 한계: 연못 어귀 자리처럼 아주 낮은 각도로 먼 연못을 보면 물이 모래빛으로 옅게 보인다(반사가 땅 쪽을 비추는 각도). 게임 안 크레딧 화면은 아직 없다([Q137](../spec/decisions#미결-질문)).

### 전 · 후 (3차 그대로 → 팩 재질)

| 자리 | 전 — 낮(3차) | 후 — 낮 | 전 — 황혼 | 후 — 황혼 |
|---|---|---|---|---|
| 개울 가운데 | ![](/qa/ld3-creek-mid.jpg) | ![](/qa/water-creek-mid-day.jpg) | ![](/qa/water-creek-mid-dusk-before.jpg) | ![](/qa/water-creek-mid-dusk.jpg) |
| 상류 | ![](/qa/ld3-creek-upper.jpg) | ![](/qa/water-creek-upper-day.jpg) | ![](/qa/water-creek-upper-dusk-before.jpg) | ![](/qa/water-creek-upper-dusk.jpg) |
| 다리(길) | ![](/qa/ld3-bridge.jpg) | ![](/qa/water-bridge-day.jpg) | ![](/qa/water-bridge-dusk-before.jpg) | ![](/qa/water-bridge-dusk.jpg) |
| 다리(물가) | ![](/qa/ld3-bridge-side.jpg) | ![](/qa/water-bridge-side-day.jpg) | ![](/qa/water-bridge-side-dusk-before.jpg) | ![](/qa/water-bridge-side-dusk.jpg) |
| 연못 어귀 | ![](/qa/ld3-pond-junction.jpg) | ![](/qa/water-pond-junction-day.jpg) | ![](/qa/water-pond-junction-dusk-before.jpg) | ![](/qa/water-pond-junction-dusk.jpg) |
| 연못 | ![](/qa/ld3-pond.jpg) | ![](/qa/water-pond-day.jpg) | ![](/qa/water-pond-dusk-before.jpg) | ![](/qa/water-pond-dusk.jpg) |
| 샘(가까이) | ![](/qa/ld3-spring-near.jpg) | ![](/qa/water-spring-near-day.jpg) | ![](/qa/water-spring-near-dusk-before.jpg) | ![](/qa/water-spring-near-dusk.jpg) |
| 연못 · 어귀 하늘 | ![](/qa/ld3-pond-aerial.jpg) | ![](/qa/water-pond-aerial-day.jpg) | ![](/qa/water-pond-aerial-dusk-before.jpg) | ![](/qa/water-pond-aerial-dusk.jpg) |
| 개울 전체 하늘 | ![](/qa/ld3-creek-aerial.jpg) | ![](/qa/water-creek-aerial-day.jpg) | ![](/qa/water-creek-aerial-dusk-before.jpg) | ![](/qa/water-creek-aerial-dusk.jpg) |

| 샘 동심원 | 어귀(위에서) | 밤 |
|---|---|---|
| ![](/qa/water-spring-top-day.jpg) | ![](/qa/water-mouth-top-day.jpg) | ![](/qa/water-creek-mid-night.jpg) |

## 레벨 디자인 4차 (2026-11-09)

무엇을 왜 [레벨 디자인 「11」](../dev/level-design#_11-레벨-디자인-4차-—-전망대-·-개울-·-어귀-·-능선-·-돌담-2026-11-09). 마지막 실행 **2026-11-09**(`claude/level-design-4-df6e32`).

```powershell
# 맵: 위 「다시 돌리기」 그대로(build → dress → gameplay).
# 지형 수치(경사 · 터 · 물길 · 다리, 맵을 건드리지 않음) — 끝에 PASS/FAIL
powershell -File Scripts\Terrain\check_terrain.ps1 -Label now
# 실제 캐릭터로 비탈을 오르고 터 가장자리까지
powershell -File Scripts\Terrain\check_walk.ps1
# 돌담(맵에 놓인 뒤 — 뜬 돌 · 옆 돌 틈 · 돌탑)
& $Cmd "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Terrain\check_walls.py" -unattended -nop4 -nosplash -nullrhi   # → Saved/Terrain/ld4_wall_check.json
# 스크린숏(눈높이 · 하늘 32 장, 약 18 분)
powershell -File Scripts\Terrain\shoot_openbeta.ps1 -Set ld4 -RunSeconds 1500
```

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-LVL-037 | — | 전망대 · 언덕 위 자리에 사람이 움직일 터가 있다 | ① `check_terrain.ps1`(레이아웃 `Pads` 전부: 안쪽 85 % 높이 차 ≤ 1.3 m · 경사 ≤ 12° · 걸어서 닿음) ① `Generator.Pad` ③ `ld4-beacon-aerial` · `ld4-beacon-top-se` · `ld4-beacon-top-nw` · `ld4-beacon-edge` | 원판 · 봉화대가 땅 위, 가장자리까지 걸을 수 있다. 봉화 언덕 터 18 m | ✅ 11-09 — 터 20 곳 중 19 곳 통과(높이 차 ≤ 0.5 m), 봉화 언덕 원판 뜸 4.2 → 0.15 m. `Pad_ValleyLedge`(구간 밖)는 [Q140](../spec/decisions#미결-질문)으로 검사 제외 | `Saved/Terrain/snap/final/stats.json` · 아래 그림 |
| QA-LVL-038 | — | 전망대까지 끊기지 않는 오솔길 | ③ `ld4-beacon-trail` ① 설계 검사 길 경사 | 큰길에서 터까지 이어짐, 경사 ≤ 15° | ✅ 11-09 — `Path_BeaconTrail` 13.6°(가장 가파른 곳), 터 끝 높이 = 터 | ld4-beacon-trail |
| QA-LVL-039 | — | 개울이 샘에서 연못까지 끊기지 않고 깊이가 충분하다 | ① `check_terrain.ps1`(가운데선 25 cm 마다 수심 · LOD0 · 2 m 솎음) ③ `ld4-creek-*-air` · `ld4-creek-eye-*` · `ld4-pasture-air` | 수심 ≥ 30 cm · 끊김 0 | ✅ 11-09 — 최소 수심 TowerBrook 0.47 m · Pasture 0.52 m, 끊김 0(LOD0 · LOD1). 4 m 솎음(아주 먼 LOD)은 3 곳 8 m | `stats.json` |
| QA-LVL-040 | — | 어귀가 연못으로 자연스럽게 벌어져 든다 | ① `Generator.NaturalCreek`(어귀 물 높이 = 연못 · 둑 없음 · 흐름 정도) ③ `ld4-mouth-air` · `ld4-mouth-oblique` · `ld4-mouth-eye` | 각진 잘림 없음 · 수면 높이 차 · 색 경계 없음 · 둑과 모래 띠가 이어짐 | ✅ 11-09 | 아래 그림 |
| QA-LVL-041 | — | 능선 비탈에 벼랑 띠 · 톱니 그림자가 없고 걸어 오를 수 있다 | ① `check_terrain.ps1`(의도한 벼랑 밖 44.76° 넘는 칸 ≤ 0.2 %) ① `Generator.Talus` ② `check_walk.ps1` ③ `ld4-ridge-*-air` · `ld4-sector-aerial` | 벼랑 띠 없음 · 비탈을 실제로 오른다 | ✅ 11-09 — 못 오르는 칸 3.27 → 0.93 %, 의도한 벼랑 밖 0.07 %, 걷기 6 구간 PASS(남쪽 비탈 +17.7 m) | `stats.json` · `Saved/TerrainCheck/walk.log` |
| QA-LVL-042 | — | 능선 실루엣이 고분으로 돌아가지 않았다 | ① `Generator.SharpRidge` ③ `ld4-door` · `ld4-path100` · `ld4-pond` · `ld4-sector-aerial` | 날카로운 등성이가 그대로 읽힘 | ✅ 11-09 | 아래 그림 |
| QA-LVL-043 | — | 다리 위치 · 직각이 그대로다 | ① `check_terrain.ps1`(사이각 ≥ 75°) ③ `ld4-creek-*` | 3차와 같다 | ✅ 11-09 — 84.0° · 82.6° · 88.6°, 상판 물 위 1.6 m | `stats.json` |
| QA-LVL-044 | — | 돌담이 이유 있는 자리에만, 양이 크게 줄었다 | 레이아웃 `StoneWalls`(줄마다 `Why`) · [레벨 디자인 「돌담」](../dev/level-design#돌담) ③ `ld4-wall-road` · `ld4-wall-mill-lane` · `ld4-wall-field` · `ld4-fold-mill` | 초원을 가르거나 언덕을 곧게 오르는 담 없음 | ✅ 11-09 — 27 줄 약 1,650 m → 7 줄 379 m | 표 · 아래 그림 |
| QA-LVL-045 | — | 돌담이 진짜 마른 돌담처럼 쌓였다(수치) | ① `check_walls.py`(뜬 돌 · 옆 돌 틈 > 6 cm · 돌탑) ③ `ld4-wall-close` | 뜬 돌 0 · 돌탑 0 · 틈 ≤ 2 % | ✅ 11-09 — 돌 4,606 개: 뜬 돌 0 · 돌탑 0 · 틈 1 | `Saved/Terrain/ld4_wall_check.json` |
| QA-LVL-046 | — | 자동화 · 맵 점검 | ① `Automation RunTests Grimoire` ② `check_openbeta.ps1` · `check_tutorial.ps1` | 모두 통과 | ✅ 11-09 — 자동화 189/189, `openbeta` PASS, `tutorial` PASS | 로그 |
| QA-LVL-047 | R16 | 성능 예산 안 | ① `measure.ps1 -Label ld4` | QA-PRF-001 ~ 008 예산 안 | ✅ 11-10 — GPU 4.47 ~ 5.20 ms · 게임 3.37 ~ 4.32 · 렌더 6.32 ~ 7.97 · 드로 콜 ≤ 1,311 · 메모리 ≤ 2.98 GB(다른 Unreal 없음). 같은 맵 세 번 측정 가운데 가장 나쁜 값을 적었다 — 모두 예산 안 | `Saved/Perf/ld4/summary.md` |
| QA-LVL-048 | — | 쓰는 팩 파일만 저장소에 | `add_pack_assets.ps1 -DryRun` | 수백 MB 넘지 않음 · 새 팩 없음 | ✅ 11-10 — 162 개 248.1 MB(3차 + 물 재질 그대로, 새 팩 파일 없음) | `Saved/PackDeps/summary.txt` |

통과 12 · 실패 0 · 보류 0.

| 정상 눈높이 | 정상 — 가장자리 | 오솔길 |
|---|---|---|
| ![](/qa/ld4-beacon-top-se.jpg) | ![](/qa/ld4-beacon-edge.jpg) | ![](/qa/ld4-beacon-trail-air.jpg) |
| **돌담 길가** | **돌담 밭 경계** | **구간 전체(능선)** |
| ![](/qa/ld4-wall-mill-lane.jpg) | ![](/qa/ld4-wall-field.jpg) | ![](/qa/ld4-sector-aerial.jpg) |

사람 눈에 남는 것: 물 깊이 페이드 값(`FadeDistance` 35)은 그대로라 얕은 곳 색은 비치는 바닥을 따른다. 어귀에서 연못 쪽으로 넘어가며 젖은 흙(개울 바닥) → 모래(연못 바닥)로 색이 천천히 바뀐다(경계는 없다).

## 마법탑 구역 아트 시범 (2026-11-18)

무엇을 어디에: [마법탑 구역 아트 시범](../art/tower-art) · [레벨 디자인 「12」](../dev/level-design#_12-마법탑-구역-아트-시범-2026-11-18). 브랜치 `claude/tower-artstyle-3be908`.

```powershell
$Cmd = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
& $Cmd "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Environment\tower_art_import.py" -unattended -nop4 -nosplash -nullrhi
& $Cmd "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Tutorial\tower_art_dress.py" -unattended -nop4 -nosplash -nullrhi
powershell -File Scripts\Terrain\shoot_openbeta.ps1 -Set tower -Tag after -RunSeconds 700
powershell -File Scripts\Terrain\shoot_openbeta.ps1 -Set tower -Tag after-dusk -TimeOfDay 0.74 -Only "aerial|road|yard" -RunSeconds 400
python Scripts/QA/compare_concept.py
powershell -File Scripts\Perf\measure.ps1 -Label tower-after -Only Render -Settle 25 -Tower
```

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-LVL-049 | — | 키트 · 텍스처 · 재질이 스크립트로 다시 만들어진다 | ② `blender_tower_kit.py`(블렌더 경고 없음) · `tower_art_import.py` 로그 | GLB 43 · 「텍스처 21 · 재질 인스턴스 15 · 메시 43」, 「슬롯 … 에 맞는 인스턴스 없음」 없음 | ✅ 11-18 — 블렌더 경고 0, GLB 43. 가져오기 「텍스처 21 · 재질 인스턴스 15 · 메시 43」, 슬롯 경고 0, 「축 검사 −30.0 cm」(블렌더 +Y → 언리얼 −Y) | `Saved/TowerArt/import.log` |
| QA-LVL-050 | — | 탑 구역 입히기가 다시 돌려도 같은 결과(쌓이지 않는다) | ② `tower_art_dress.py` 두 번 → 로그 「지난 TowerArt 액터 N 지움」 · 「지난 외부 액터 파일 N 지움」 | 두 번째 실행의 지운 수 = 첫 실행의 놓은 수, 외부 액터 파일 수 그대로 | ✅ 11-18 — 두 번 돌려 「지난 TowerArt 액터 305 지움」 · 「외부 액터 파일 305 지움」, 외부 액터 파일 2,324 그대로, 폴리지 뺀 수 23 → 23(처음 판은 공유 메시 폴리지가 돌릴 때마다 불어나는 버그 — 고치고 맵 파일을 되돌린 뒤 다시) | `Saved/TowerArt/dress_fix1.log` · `dress_fix2.log` |
| QA-LVL-051 | R08 | 탑 안팎 길 · 게임 액터가 그대로 동작(튜토리얼 처음부터 끝까지) | ② `check_tutorial.ps1` · `check_openbeta.ps1` | PASS | ✅ 11-18 — `run_all`: tutorial PASS · openbeta PASS · save · join · castfail · circle · appearance · cheats PASS(탑 문 · 길 · 게임 액터 그대로) | `Saved/QA/summary.txt` |
| QA-LVL-052 | R08 | 1층 방 안 · 현관 · 마당 포장에 풀이 나지 않는다(BUG-010) | ③ `tower-hall/start/library/kitchen/yard-after` | 방 바닥은 판석 · 마루, 풀 포기 없음. 마당 밖 풀밭은 그대로 | ✅ 11-18 — 홀 · 시작 방 · 서고 · 주방 · 현관 · 마당 포장에 풀 없음(전 그림은 방 안 가득), 마당 밖 풀밭 그대로 — BUG-010 고침 | `tower-*-after.jpg` |
| QA-LVL-053 | — | 콘셉트와 견줘 화풍(양피지색 마름돌 · 남색 슬레이트 · 놋쇠 · 푸른 그늘)이 읽힌다 | ③ `tower-compare-*.jpg` 를 직접 열어 본다 | 색 · 재질 밀도가 콘셉트 쪽, 그레이박스 · 팩과 확연히 다름. 다른 점은 [아트 시범 「콘셉트와 다른 점」](../art/tower-art#콘셉트와-다른-점) | ✅ 11-18 — 직접 열어 봄: 양피지색 마름돌 · 남색 슬레이트 · 놋쇠 · 배너 · 판석이 콘셉트 쪽, 그레이박스와 확연히 다름. 실루엣은 둥근 기단 때문에 콘셉트보다 넓다(Q180), 잎 · 덩굴 없음 | `tower-compare-*.jpg` |
| QA-LVL-054 | — | 해 질 녘 창 · 유리 구 · 놋쇠가 따뜻하게 빛난다(콘셉트 tower-dusk) | ③ `tower-*-after-dusk` | 창이 따뜻한 빛, 하늘 · 노출은 밤 세션 몫이라 판정 밖 | ⏸ 11-18 — `-TimeOfDay 0.74` 그림도 낮 하늘 · 밝기(BUG-008, 밤 밝기 세션 몫). 창 · 관측실 유리 · 놋쇠 구 등은 따뜻하게 빛남 | `tower-*-after-dusk.jpg` |
| QA-LVL-055 | — | 숨긴 그레이박스 · 뺀 팩 인스턴스가 기록되고 되돌릴 수 있다 | ② `tower_art_removed.json` · `GRIM_TOWER_ART_REVERT=1` 로 한 번 → 다시 입히기 | 되돌리면 전 상태(그레이박스 보임 · 인스턴스 돌아옴), 다시 입히면 후 상태 | ✅ 11-18 — 되돌리기: 액터 305 지움 · 외부 액터 파일 2,324 → 2,019(맨 처음과 같음) · JSON 지움, 다시 입히기 2,324 | `Saved/TowerArt/revert.log` |
| QA-LVL-056 | R16 | 성능 예산 안 — 특히 탑 문 앞 · 홀 · 앞마당 | ① `measure.ps1 -Tower` 전(`tower-before`) · 후(`tower-after`) | QA-PRF 예산 안, 문 앞 자리 GPU · 드로 콜 증가가 작다 | ✅ 11-18 — 문 앞 GPU 4.34 → 4.95 ms · 홀 4.67 → 4.88 · 마당 4.42 → 5.19, 렌더 스레드 ≤ 6.2, 드로 콜 ≤ 1,512(홀 · 마당 +900 ~ 1,000 — 다음 줄일 곳). 모두 예산 안 | [아트 시범 「성능」](../art/tower-art#성능) |
| QA-LVL-057 | — | 자동화 테스트 전체 통과 | ② `Scripts/QA/run_all.ps1` | 자동화 모두 통과(알려진 BUG 만) | ✅ 11-18 — 자동화 189/189. FAIL 셋(creatures · storage · taming)은 이 브랜치가 건드리지 않은 `L_M1_Sandbox` 2인 스크립트 — creatures · storage 는 혼자 다시 돌려 PASS, taming 은 알려진 BUG-007 | `Saved/QA/summary.txt` |
| QA-LVL-058 | R08 | 시작 자리(PlayerStart)를 막는 충돌이 덮지 않아 게임을 켜면 탑 시작 방에 선다 · 탑 아트 메시는 충돌 없음(막는 건 숨긴 그레이박스 · `TA_Block_*`) — [BUG-013](./bugs) | ② `check_openbeta.ps1`(「시작 자리 PlayerStart 를 씀」 · 「시작 자리에 섬」 두 줄 — 첫 탐침 플레이어가 (−150, 800) 3 m 안, 아래에 땅) · 게임 안 캡슐 트레이스(시작 방 8 방향 · 몸통 바깥 12 방향) · ③ `shoot_qa.ps1 -Set Zones` | 로그에 `FindPlayerStart: PATHS NOT DEFINED` 없음, 시작 방 벽(숨긴 그레이박스)이 2 ~ 7 m 에서 막고 몸통은 `TA_Block_Drum_*` 가 반지름 약 21 m 에서 막되 정문은 열림, 배너 그림 배경이 탑 시작 방 | ✅ 11-19 — 탑 아트 메시 232 개를 충돌 프로필 `NoCollision` 으로(`Scripts/Tutorial/tower_art_fix_collision.py`, 막는 상자 64 그대로). 플레이어 (−150, 800, 4598) · 땅 4500. 시작 방 트레이스 196 ~ 696 cm(`Wall_Start*` · `Wall_North` · `Wall_HallNorth`), 몸통 11 방향 `TA_Block_Drum_*`, 0° 는 정문을 지나 홀의 스승까지. `check_openbeta` · `check_tutorial` PASS | `Saved/TerrainCheck/openbeta.log` · [QA-ZON-008](./world-zones) 그림 |

## 마법탑 2판 — 들어가 사는 큰 탑 (2026-11-30)

무엇을 어디에: [마법탑 실내 레벨 디자인](../art/tower-interior) · [레벨 디자인 「13」](../dev/level-design#_13-마법탑-2판-—-들어가-사는-큰-탑-2026-11-30). 브랜치 `claude/tower-artstyle-3be908`.

```powershell
powershell -File Scripts\QA
un_all.ps1 -Only automation,tutorial,openbeta
powershell -File Scripts\Tutorial\check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta -RunSeconds 170
powershell -File Scripts\Terrain\shoot_openbeta.ps1 -Set tower2 -Tag b -RunSeconds 800
powershell -File Scripts\Perf\measure.ps1 -Label tower2-after -Only Render -TowerOnly
```

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-LVL-059 | R08 | 탑 안으로 걸어 들어가 층을 오르내린다 — 바닥 · 벽 · 계단 비탈 · 난간 충돌이 있고 보이는 메시는 충돌 없음 | ② `tower2_apply.py` 로그(충돌 메시 7 · 막는 상자 54) · ③ `t2-*` 그림 · `preview_tower2_collision.png` | 층마다 충돌 메시가 놓이고, 계단 비탈 · 층계참 · 회랑 난간이 이어진다 | ✅ 11-30 — 충돌 메시 7(층 6 + 관측층) + 현관, 막는 상자 54. 계단 비탈은 단 대신 26.6° 매끈한 면 | `Saved/…/tower2_apply.log` · `art/env/tower2-kit/preview_tower2_collision.png` |
| QA-LVL-060 | R08 | 시작 자리 · 튜토리얼이 새 방에서 끝까지 돈다(게임 액터는 태그 그대로 옮김) | ② `check_openbeta.ps1` · `check_tutorial.ps1 -Map L_OpenBeta` · `run_all`(L_Tower) | 「시작 자리에 섬」(−109, 1245) · 튜토리얼 18 줄 PASS | ✅ 11-30 — openbeta PASS(시작 자리 (−109, 1245, 4606) 아래 땅 4508), 튜토리얼 L_OpenBeta PASS · L_Tower PASS. 처음엔 「사냥꾼 · 정화」 두 줄이 FAIL — 디버그 `Teleport` 가 폰 높이를 써 낮은 사냥꾼 거점에서 돌아오면 탑 바닥 밑에 놓였다(옛 자리에서도 같았다) → 대상 높이로 고침 | `Saved/QA/summary.txt` · `Saved/NetCheck/tutorial.log` |
| QA-LVL-061 | — | 옮긴 게임 액터가 저장된다 | ② 맵을 다시 열어 `PlayerStart` · `Npc_Master` · `Tut_Stove` 자리 확인 | 새 자리 | ✅ 11-30 — 처음엔 옮긴 것이 저장되지 않았다(커맨드렛에서 `set_actor_location` 만으로는 패키지가 안 더러워짐) → `modify()` 뒤 PlayerStart (−109, 1245) · 스승 (250, −150) 확인 | 확인 스크립트 로그 |
| QA-LVL-062 | — | 창으로 바깥이 보이고 발코니로 나간다 · 1층 바닥에 풀 땅이 비치지 않는다 | ③ `t2-room-b` · `t2-balcony-b` · `t2-library-b` · `t2-start-b` | 반투명 유리 너머 풍경, 발코니 난간 · 꽃 상자, 1층 바닥은 판석 | ✅ 11-30 — 처음 그림(`-a`)은 1층 바닥이 땅 높이라 풀 땅이 비쳐 바닥을 8 cm 올렸다. 2층 정문 위 발코니는 현관 지붕과 겹쳐 뺐다 | `docs/public/qa/t2-*-b.jpg` |
| QA-LVL-063 | — | 방마다 기능 · 꾸밈이 읽힌다(콘셉트 · 1판과 견줌) | ③ `tower2-compare-*.jpg` · `t2-*-b.jpg` 를 직접 연다 | 대홀 · 아트리움 · 회랑 · 대계단이 한눈에, 방마다 정체성 소품 | ✅ 11-30 — 직접 봄. 아트리움 · 계단 · 관측실은 잘 읽힘. 콘셉트보다 장식(덩굴 · 큰 창 · 상들리에)이 적고 벽이 맨 마름돌이라 휑한 방이 있다(다음: 잎 카드 · 벽 장식) | `docs/public/qa/tower2-compare-*.jpg` |
| QA-LVL-064 | R16 | 성능 예산 안 — 실내 여러 자리 | ① `measure.ps1 -TowerOnly`(전 `tripo-before`, 후 `tower2-after`) | GPU ≤ 7 · 렌더 ≤ 10 · 드로 콜 ≤ 2,000 | ✅ 11-30 — GPU 4.36 ~ 4.97 ms, 렌더 스레드 ≤ 6.46, 드로 콜 791 ~ 1,369(대홀 1,240 → 1,104) | `Saved/Perf/tower2-after/summary.md` |
| QA-LVL-065 | — | Tripo 앞마당 소품 넷이 블렌더 대체를 바꾼다 | ② `tower_art_dress.py` 로그(SM_Tower_StoneLantern · Brazier · Well · Cairn) · ③ `t2-exterior-b` · `tripo-*.jpg` | Tripo 메시가 놓이고 크기가 시트와 맞다 | ✅ 11-30 — 넷 모두 Tripo(20만 면으로 줄임), 석등 180 · 화로 87(폭 2.6 m) · 우물 270 · 돌무더기 100 cm | `docs/public/qa/tripo-*.jpg` |
| QA-LVL-066 | — | 자동화 테스트 통과 | ② `run_all -Only automation` | 모두 통과 | ✅ 11-30 — 209/209 | `Saved/QA/summary.txt` |
| QA-LVL-067 | — | 검수 결함 여섯이 없다(난간 동자 가시 · 계단 밑 가시 · 돌 틈 빛 · 창 칼날 · 계단 이끼 · 그림 글씨) | ③ `t2-*-c.jpg` · `tower2-review-*.jpg` 를 직접 연다 | 곧은 동자, 가시 · 칼날 없음, 실내 돌 이끼 없음, 글씨 없음 | ✅ 11-30 — 직접 봄: 회랑 · 아트리움 · 발코니 동자가 곧고, 계단 밑 가시 · 창 칼날 없음, 디딤판 이끼 없음, 그림에 글씨 없음. 틈 빛은 실내 그림에서 안 보임 | `docs/public/qa/tower2-review-*.jpg` |
| QA-LVL-068 | — | 외관이 콘셉트에 다가갔다(단 · 옥상 테라스 · 윗탑 · 관측층 고리 · 버팀벽 · 꽃 · 덩굴) · 실내가 채워졌다 | ③ `tower2-review-exterior` · `-hall` · `t2-greenhouse-c` | 실루엣에 단 · 윗탑이 읽히고, 대홀 · 온실에 생활감 | ⚠️ 11-30 — 실루엣은 단 · 윗탑 · 돔으로 나아졌지만 아래 몸이 지름 33 m 라 콘셉트만큼 가늘지 않다(Q238). 대홀 · 온실 · 방은 채워짐 | `docs/public/qa/tower2-review-*.jpg` |
| QA-LVL-069 | R08 | 검수 뒤에도 튜토리얼 · 시작 자리 · 자동화 | ② `run_all -Only automation,tutorial,openbeta` · `check_tutorial.ps1 -Map L_OpenBeta` | 모두 PASS | ✅ 11-30 — 자동화 209/209 · tutorial · openbeta · 튜토리얼(L_OpenBeta) PASS | `Saved/QA/summary.txt` |
| QA-LVL-070 | R16 | 검수 뒤 성능 | ① `measure.ps1 -Label tower2-v2 -TowerOnly` | 예산 안 | ✅ 11-30 — GPU 4.36 ~ 4.97 ms, 드로 콜 734 ~ 1,445 | `Saved/Perf/tower2-v2/summary.md` |

## 마법탑 3판 — 더 높고 크게 · 아트 톤 · 무드 조명 (2026-11-30)

설계 · 그림: [마법탑 실내 「3판」](../art/tower-interior#_3판-—-더-높고-크게-q238-2026-11-30). 순서: 키트 → `tower_art_import.py`(`GRIM_TOWER2=1`) → `tower2_apply.py` → `world_look.py` → `tower_yard_ground.py` → `check_tower_embeds.py`.

| ID | 요구 | 무엇을 | 어떻게 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-LVL-071 | Q238 | 탑이 더 높고 크다 · 대홀이 바깥벽 큰 아치 창에 닿는다 | ③ `tower3-exterior.jpg` · `tower3-hall.jpg` | 윗탑 · 관측층이 높이 서고, 대홀 서쪽에 큰 아치 창 셋 | ✅ 11-30 — 처마 64 m · 혼천의 75 m, 대홀 창가 큰 창 셋(트레이서리) | `docs/public/qa/tower3-*.jpg` |
| QA-LVL-072 | Q238 | 멀리서 보이나 | ③ `shoot_openbeta.ps1 -Set tower2far -Tag v3` → `tower3-far.jpg` | 앞마당 · 큰길 · 300 · 600 m 에서 보인다 | ⚠️ 11-30 — 90 · 210 · 300 · 570 · 600 m 보임, 1 km 남부 목초지는 앞 언덕에 가림(2판도 같음) | `docs/public/qa/tower3-far.jpg` |
| QA-LVL-073 | — | 벽 속 장식 없음 | ② `check_tower_embeds.py`(커맨드렛) | `tower_embed: PASS` | ✅ 11-30 — 349 개 검사 묻힘 0(2판 맵 23) | `Saved/TowerEmbed/report-v3.json` · `report-v2.json` |
| QA-LVL-074 | Q230 | 첫 스폰 4층 「내 방」 | ② `run_all -Only openbeta`(시작 자리 (1351, −94) 둘레 · 아래 바닥) · ③ `tower3-myroom.jpg` | PASS, 4층 바닥 위 | ✅ 11-30 — openbeta PASS | `Saved/QA/openbeta.txt` |
| QA-LVL-075 | — | 무드 조명(낮은 노출 · 빛 웅덩이 · 차가운 창빛 · 방별 색온도) 낮 · 밤 | ③ `tower3-light-*.jpg` | 2판보다 대비 · 색온도가 살고, 캐릭터 · 길이 보인다 | ✅ 11-30 — 대홀 · 주방 · 아트리움 빛 웅덩이와 어두운 구석, 밤 창 푸름. 온실은 첫 판에 너무 어두워 햇빛 채움 더함 | `docs/public/qa/tower3-light-*.jpg` |
| QA-LVL-076 | Q101 · BUG-008 | 밤 바깥 · 창 빛 | ③ `t2-exterior-v3night.jpg` | 달빛 아래 실루엣, 창은 따뜻하게 켜짐, 낮처럼 밝지 않다 | ✅ 11-30 | `docs/public/qa/t2-exterior-v3night.jpg` |
| QA-LVL-077 | — | 앞마당 바닥 겹 · 나무 | ③ `tower3-yard.jpg` | 탑 밑동 · 길 가장자리 · 앞마당에 풀 · 꽃 · 돌 · 자갈 · 낙엽 · 이끼, 둥근 수관 나무 | ✅ 11-30 — 바닥 겹 1,938 · 나무 10(앞마당 밖은 그대로) | `docs/public/qa/tower3-yard.jpg` |
| QA-LVL-078 | — | 아트 톤 점수표 | ③ 같은 구도 콘셉트 비교 셋으로 여덟 기준 | 통과선(✗ 없음 · ✓ 다섯 이상) | ❌ 11-30 — ✗ 0 · ✓ 2 · △ 6, 통과선 아래(모자란 것은 문서 「아트 톤 점수표」) | [마법탑 실내 「아트 톤 점수표」](../art/tower-interior#아트-톤-점수표-전-·-후) |
| QA-LVL-079 | R08 | 3판 뒤 자동화 · 튜토리얼 · 오픈 베타 | ② `run_all -Only automation,tutorial,openbeta` · `check_tutorial.ps1 -Map L_OpenBeta` · `check_cauldron.ps1` | 모두 PASS | ✅ 11-30 — 자동화 213/213(맵 시험 PlayerStart 1 → 8 고친 뒤) · tutorial · openbeta · 튜토리얼(L_OpenBeta) · 연금 솥 PASS | `Saved/QA/summary.txt` |
| QA-LVL-080 | R16 | 3판 성능 | ① `measure.ps1 -Label tower3b -Only Render -TowerOnly` | 예산 안 | ✅ 11-30 — GPU 4.30 ~ 6.13 ms, 렌더 ≤ 7.88 ms, 드로 콜 720 ~ 1,990(앞마당이 예산에 붙음) | `Saved/Perf/tower3b/summary.md` |
| QA-LVL-081 | — | 스캔 표면 재질(돌 · 슬레이트 · 나무) | ③ `shoot_openbeta.ps1 -Set tower2 -Tag v3scan` → `compare_concept.py --scan v3 v3scan` | 돌 · 나무에 스캔 결 · 노멀이 보이고 색(팔레트)은 그대로 | ✅ 11-30 — 실내 바닥 · 벽 · 책장 결 보임, 색 그대로. 바깥 벽은 차이 작음 · 서고 조금 어두워짐 · 슬레이트 가까이 그림 없음 | `docs/public/qa/tower3scan-*.jpg` |
| QA-LVL-082 | R16 | 스캔 표면 뒤 성능 | ① `measure.ps1 -Label sur -Only Render -Tower`(조용한 PC — 스캔 표면 · 탑 둘레 꾸밈 · 팩 나나이트 함께) | 예산 안(GPU 7 ms · 렌더 10 ms · 드로 콜 2,000) | ✅ 12-01 — GPU 4.37 ~ 5.97 ms · 렌더 ≤ 7.04 ms · 드로 콜 ≤ 1,834(toweryard) | `Saved/Perf/sur/summary.md` |
| QA-LVL-083 | R16 | 스캔 표면 가까이 — 슬레이트 지붕 | ③ `shoot_openbeta.ps1 -Set tower2sur -Only porchroof` | 지붕에 슬레이트 줄이 읽힌다 | ✅ 12-01 — 현관 지붕에 줄 · 노멀 보임(`sur-porchroof-pre.jpg`) | `docs/public/qa/sur-porchroof-*.jpg` |
| QA-LVL-084 | — | 탑 둘레 꾸밈 배치(Q200) | ② `tower_surround_place.py` 로그 · `Saved/TowerSurround/report.json` | 띠별 소품 · 폴리지가 놓이고 튜토리얼 표지 둘레는 비어 있다 | ✅ 12-01 — 액터 18 · 폴리지 1,949(꽃 1,883 · 판석 54 · 룬 돌 10 · 나무 2), 가르침 띠 셋 옮김, 1판 모닥불 돌 고리 6 숨김(1판 마당판 · 화단 넷은 둔다 — 12-01 다시 봄) | [탑 둘레 꾸밈 「1차 구현 결과」](../art/tower-surroundings#_1차-구현-결과-2026-12-01) |
| QA-LVL-085 | — | 탑이 늘 보이나 | ② `Scripts/QA/check_tower_sightlines.py` | PASS | ❌ 12-01 — 이 갈래 것은 가림 0, FAIL 6 은 다른 스크립트의 지형 나무(Q274). 보이지 않는 풀 막이 볼륨은 검사에서 뺀다(한때 FAIL 8) | `Saved/TowerSurround/sightlines.json` |
| QA-LVL-086 | — | 다시 돌려도 겹치지 않나(외부 액터) | ② 맵 감사(태그별 같은 이름 수) | 색 보정 볼륨 1 · 앞마당 나무 10 | ✅ 12-01 — 고치기 전 볼륨 3 · 나무 겹침 30 이름 → 1 · 0 | 이 표 위 |
| QA-LVL-087 | — | 탑 둘레 아트 톤 점수표 · 콘셉트 비교 | ③ `compare_concept.py --surround v3scan sur` | 통과선(✗ 없음 · ✓ 다섯 이상) | ❌ 12-01 — ✓ 2 · △ 6 · ✗ 0 그대로(외관 · 원경에서 50~300 m 가 아직 빈 잔디, 2차 계획 · Q275) | `docs/public/qa/towersur-*.jpg` |
| QA-LVL-088 | — | 광장 · 화단 위가 깨끗한가 | ③ `shoot_openbeta.ps1 -Set tower2sur -Only "plaza\|yard"`(낮) · `-Tag night -TimeOfDay 0.9 -Only plaza` + 커맨드렛으로 광장 둘레 액터 · 폴리지 목록 | 판석 · 화단 위에 앞마당 바닥 겹(돌 · 풀)이 솟지 않고, 숨긴 1판 것은 게임에서도 숨는다 | ✅ 12-01 — 바닥 겹 63 포기 걷은 뒤 판석 위 돌 · 풀 없음, 밤에 놋쇠 선 빛남. 숨김이 저장 안 되던 것(`modify()` 없음) 고침. 남은 회색 5 m 판은 튜토리얼 마른 풀 다섯(임시 상자) — Q276 | `docs/public/qa/sur-plaza-after.jpg` · `sur-plaza-night.jpg` |
| QA-LVL-089 | R14 | 탑 둘레 꾸밈 뒤 튜토리얼 동선 · 자동화 | ② `check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta` · ① `run_all.ps1 -Only automation` | 튜토리얼 처음부터 사냥꾼 · 정화까지 PASS, 자동화 PASS | ✅ 12-01 — 튜토리얼 18 항목 PASS(서클 3 · 퀘스트 넷 완료), 자동화 PASS(227) | `Saved/NetCheck/tutorial.log` · `Saved/QA/automation.txt` |
| QA-LVL-090 | — | 아트 톤 2차 1단계 — 색보정 · 대기 · 노을 | ③ `shoot_gallery`(스샷 모음과 같은 자리 13 — 낮 · 시각 0.77 · 0.795 · 밤 0.95) 전 · 후 | 풀이 올리브 쪽으로, 먼 곳이 옅게, 해넘이 무렵 탑이 노을빛을 받는다 | ✅ 12-01 — 노을 탑 · 분홍 실루엣 하늘 나옴, 낮 풀 색 차이는 작음(원경 점수 ✓1 → ✓2) | `Saved/Gallery/tower-1201-b1/compare-*.jpg` |
| QA-LVL-091 | — | 밤 창가 빛 샘 · 버팀벽(탑 벽돌 점검 증거) | ③ 같은 촬영 33 · 34 · 36(밤) · 35 · 36 | 점검(공유 노트 `tower-brick-review-1201.md`)이 짚은 대로인지 | ❌ 12-01 — 창 둘레 돌 틈마다 밝은 줄(빛 샘) 보임 · 버팀벽은 통돌 상자. 탑 몸체 단계(Q320~Q329)에서 고친다 | 위 그림 |
| QA-LVL-092 | — | 참나무 표본(2단계) | ① `blender_oak.py` → `oak_samples.py` ③ 콘셉트 · 전 · 후(낮 · 노을) | 막대사탕이 아니고 콘셉트 참나무처럼 가지 · 덩이 층이 읽힌다 | ✅ 12-01 — 덩이 층 · 그린 잎 · 회갈색 줄기, 위쪽이 조금 라임빛(사용자 선택 대기) | `Saved/Gallery/tower-1201-oak/oak-compare.jpg` |
| QA-LVL-093 | — | 노을 그늘 채움 | ③ 시각 0.795 서쪽 면 · 실루엣 · 참나무 노을 전후 | 탑이 노을빛이면서 그늘 풀밭이 검지 않고 녹색으로 읽힌다 | ✅ 12-01 — 하늘빛 ×4 · 푸른 녹색, 풀 · 꽃 형태 보임 | `Saved/Gallery/b4-compare.jpg` |
| QA-LVL-094 | — | 바다 재질(4단계) | ① `sea_material.py` ③ 바다 위 원경 · 관측층 · 해안 · 해안 노을 전후 | 회색 면이 아니라 얕은 청록 → 깊은 남청, 물결 결 · 반짝임 | ✅ 12-01 — 격자 평면 + `MI_Grim_Sea`(꼭짓점 넷 평면에서는 반투명 바다가 먼 안개 색 — 고침) | 같은 그림 |
| QA-LVL-095 | R14 | 아트 톤 2차 5단계 — 게임 소품 겉 덮어쓰기 뒤 게임 동작 | ② `check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta` · ① `run_all.ps1 -Only automation` ③ 소품마다 전후 근접(`Saved/Gallery/tower-1201-b5/`) | 마른 풀 · 작물 · 솥 · 거점 터 · 야영지를 바꿔도 튜토리얼 18/18 · 자동화 PASS, 회색 기본 도형이 안 보인다 | ✅ 12-01 — 튜토리얼 18/18 PASS · 자동화 PASS(227). 탑 600 m 안 FT_Block 778 인스턴스 뺌(무리 127) | `docs/art/art-tone-pass2.md` 「5」 |
| QA-LVL-096 | — | 탑 600 m 안 나무 바꾸기(참나무 11 종) | ② `tower_trees.py` 로그 · `check_tower_sightlines.py` ③ 콘셉트 구도 · 다가가는 길 · 정원 · 300 m 전후(낮 · 노을, `Saved/Gallery/tower-1201-trees/`) | StyleHex 막대사탕 나무가 600 m 안에 없고, 탑 몸을 가리지 않으며, 이웃에 같은 나무가 반복되지 않는다 | ✅ 12-01 — 옛 나무 656 뺌 → 참나무 · 덤불 1,246(큰 125 · 중간 177 · 작은 369 · 덤불 575, 숲 덩이 12 · 바위 곁 덤불 64), 시야 검사 PASS(29) | `Saved/tower_trees_placed.json` |
| QA-LVL-097 | R16 | 나무 바꾼 뒤 성능 | ① `measure.ps1`(조용한 PC) | 예산 안(드로 콜 2,000 · GPU 7 ms · 렌더 10 ms) | ✅ 12-01 — 앞마당 드로 콜 1,790 · GPU 5.79 ms, 언덕 1,739 · 6.47 ms(그림자 깊이 1.78 → 2.15 ms — 나무 그림자), 렌더 ≤ 7.77 ms. 모든 자리 예산 안, 가장 빠듯한 곳은 언덕 GPU | `Saved/Perf/trees_tower/summary.md` |
| QA-LVL-098 | — | 잎 색 · 지면 색 변화(2단계 나머지) | ① `terrain_tone.py` · `tower_trees.py` ③ 300 m 초원 · 콘셉트 구도 · 다가가는 길 · 정원 · 콘셉트 구도 노을 전후(`Saved/Gallery/tower-1201-ground/after3/`) ② `check_tower_sightlines.py` · `check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta` | 들판이 밝은 연두 한 장이 아니라 올리브 바탕에 마른 풀 금빛 얼룩 · 길 가장자리 흙 · 바위 둘레 이끼가 보이고, 잎이 라임빛이 아니며 덩이 밑이 어둡다. 시야 · 튜토리얼은 그대로 | ✅ 12-01 — 올리브 · 금빛 얼룩 · 짙은 잎(남은 것: 카메라 앞 풀 포기 밝음 · 노을 잎 위쪽 노람). 시야 검사 PASS(29) · L_OpenBeta 튜토리얼 18/18 PASS | `docs/art/art-tone-pass2.md` 「잎 색 · 지면 색 변화」 |
| QA-LVL-099 | — | 바다 마무리 — 우리 재질 `M_Grim_Ocean`(거품 발광 × 해 높이 · 거리, 먼 노멀 평평) | ① `sea_material.py` ③ 노을 역광 해안 · 낮 해안 · 원경 · 밤 해안 · 관측층(`Saved/Gallery/tower-1201-sea/after18`, 비교 `sea-final.jpg`) | 노을 역광 · 밤에 해안 흰 줄과 수평선 띠가 없고, 낮 바다(청록 → 남청 · 물결 결)는 그대로 | ✅ 12-01 — 노을 흰 줄 · 밤 해안 줄 없음(노을은 해안 쪽 옅은 빛 결만), 낮 얕은 바다 색이 팩과 같다(가운데 띠 평균 44 · 130 · 161 → 42 · 130 · 162). 밤 줄은 세 번 헛짚었다 — 해 방향 노드가 밤에 기본값 | `docs/art/art-tone-pass2.md` 「4. 바다」 |
| QA-LVL-100 | — | 사과나무 겉 · 자리(Q282) | ① `blender_oak.py -- Apple1 Apple2 Apple3` → `apple_trees.py` ② `check_tower_sightlines.py` · `check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta` ③ 정문 · 근접 둘 · 길 · 콘셉트 구도 전후(`Saved/Gallery/tower-1201-apple/`) | 탑 동쪽 앞마당 양옆 셋, 붉은 사과가 근접 · 길에서 읽히고, 쉼터 · 거점 터 · 길과 겹치지 않으며 탑 시야 · 튜토리얼 동선은 그대로 | ✅ 12-01 — 셋 놓음(로그 「겹친 상자 없음」), 시야 PASS(29), 튜토리얼 18/18. 중간 한 판(남쪽 하나만 놓인 때)은 사냥꾼 거점 순간이동 뒤 로그가 끊겨 16/18 — 그 뒤 두 판 18/18(나무와 80 m 떨어진 자리 · 시간 흔들림으로 봄) | `docs/art/art-tone-pass2.md` 「사과나무」 |
| QA-LVL-101 | — | 길 표지 기둥 · 사과나무 꼭대기 덩이(메인 지적) | ① 키트 `camp` → `tower_art_import.py`(GRIM_TOWER2=1 · GRIM_TOWER_ONLY=SM_Camp_Waystone) → `waystone_dress.py` · `apple_trees.py` ② 시야 검사 · `check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta` ③ 길 · 표지 근접 · 사과나무 근접 전후(`apple-way-compare.jpg`) | 600 m 안에 회색 기둥 · 노란 공이 없고, 사과나무 갓 위가 둥글다 | ✅ 12-01 — 표지 8/10 바꿈(600 m 밖 둘은 그대로), 시야 PASS(29). 튜토리얼은 기본 95 초로 14/18(3서클 시험 도중 시간 끝 — 로드가 느린 판), `-RunSeconds 130` 로 18/18 | `docs/art/art-tone-pass2.md` 「5」 · 「사과나무」 |
| QA-LVL-110 | R14 | 아트 톤 2차 갈래에 main(7ad1a2ca) 합친 뒤 | ① 빌드 · `run_all.ps1 -Only automation,tutorial,tutorial_openbeta` ② `check_tower_sightlines.py` | 빌드 성공, 자동화 PASS, 튜토리얼 두 맵 PASS, 탑 시야 PASS | ✅ 12-01 — 빌드 165 초, 자동화 PASS(244), 튜토리얼 L_Tower · L_OpenBeta PASS(130 초), 시야 PASS(29) | `Saved/QA/summary.txt` |
| QA-LVL-120 | — | 농가 터 사과나무 다섯(Q282) | ① `apple_trees.py` → `attach_apple_trees.py` ② 시야 검사 · `check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta` ③ 그루마다 14 m 비스듬한 근접(`Saved/Gallery/tower-1201-farmapple/`) | 다섯 그루가 농가 터 곁에 서고 액터 · 폴리지 나무 · 바위와 겹치지 않으며, 여덟 그루 모두 반응 소품 | ✅ 12-01 — 다섯 놓음(0~7.5 m 옮김, 겹친 상자 · 폴리지 없음), attach 8 그루, 시야 PASS(29), 튜토리얼 18/18 | `docs/art/art-tone-pass2.md` 「사과나무」 |
| QA-LVL-121 | — | 탑 밑동 화단 다섯 — 잎 바탕 위 꽃(메인 「하늘색 · 파랑 · 연보라 납작한 잎 무더기」) | ① `make_flower_material.py` → `tower_flower_beds.py` ② 시야 검사 · `check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta` ③ 화단 넷 근접 전후(`Saved/Gallery/tower-1201-blueflower/blue_before_after.jpg`) · 대홀 전망 60 · 90 · 270 · 300° 다시 | 화단 흙이 낮은 잎 풀로 덮이고 꽃은 잎 위의 작은 송이(납작한 색 판 · 형광 하늘색 없음), 화단 밖 꽃은 그대로, 다시 돌려도 같은 개수 | ✅ 12-01 — 화단 안 꽃 210 → 잎 140 · 꽃 120(마나초 화단 2), 두 번째 실행이 첫 실행 것 90 만 걷어 되풀이 확인, 시야 PASS(29) · 튜토리얼 18/18(130 초) | `docs/art/art-tone-pass2.md` 「화단」 |

## 마법탑 리디자인 원화 1판 (2026-12-01)

[마법탑 리디자인 원화](../art/tower-redesign) — 외관 네 안 · 안마다 1층 대홀(GPT 그림 8장). 게임 안 결과가 아니라 원화 검수다.

| ID | 요구 | 무엇을 | 어떻게 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-LVL-102 | 사용자 12-01 | 여섯 가지(큰 아치 창 · 여섯 속성 마법진 · 뚫린 나선 계단 · 혼천의 · 빛기둥 · 테라스)가 외관 + 대홀 짝마다 있다 | ③ `board-<안>.jpg` 를 눈으로 | 네 안 모두 6/6 | ✅ 12-01 — 네 안 6/6(D 는 마법진이 탑 밖 테라스에 그려짐 → Q345 · 2판 때 고침) | `docs/public/art/tower-redesign/board-*.jpg` |
| QA-LVL-103 | — | 동시 뽑기 섞임 · 금지 항목 | ③ 8장을 프롬프트와 대조(hall-b 는 스크립트가 「세션 그림으로 바꿈」) · 생물 · 글자 · 비행선 없음 | 안마다 제 그림, 금지 항목 없음 | ✅ 12-01 — 8장 모두 제 안(hall-b 창밖 공중 섬 = B), 생물 · 읽히는 글자 없음 | 같은 폴더 |
| QA-LVL-104 | 아트 방향 | 아트 톤 점수표 | ③ 기존 콘셉트와 나란히(보드) 여덟 기준 | 장마다 ✗ 없음 · ✓ 다섯 이상 | ✅ 12-01 — 8장 통과(△ 는 실내 대기 원근 · 고른 조명) | [점수표](../art/tower-redesign#art-tone) |
| QA-LVL-105 | — | 문서 사이트 | ② `npm run docs:build` · 사이드바 「마법탑 리디자인 원화」 | 빌드 성공, 깨진 링크 없음 | ✅ 12-01 | 빌드 로그 |
| QA-LVL-106 | Q343 · Q345 | 2판 A: 외형 유지 · 벽 닫힘 · 돌 틈 빛 없음 | ③ `board-a2.jpg` — 1판 A 와 나란히, 해 질 녘 `ext-a2-land` 줄눈 | 외형 같다, 몸 앞면이 닫혔고 빛은 유리창 · 등실로만 보인다 | ✅ 12-01 — 외형 유지 · 줄눈 빛 없음(`ext-a2` 에 띠처럼 감긴 고리 하나 남음 → 구현은 닫힌 고리) | `docs/public/art/tower-redesign/board-a2.jpg` |
| QA-LVL-107 | 사용자 12-01 | 대홀 창이 바다만 보지 않는다 | ③ `hall-a2.jpg` | 창마다 다른 풍경, 바다만 가득한 창은 하나 이하 | ✅ 12-01 — 왼쪽 초원 · 연못 · 폭포, 가운데 해안선, 오른쪽 곶 절벽 · 바다 | `docs/public/art/tower-redesign/hall-a2.jpg` |
| QA-LVL-108 | Q344 | 구조도 두 안이 외형 · 방 목록과 맞다 | ① `make_structure.py` 면적 표 · ③ 단면 · 평면 SVG 를 브라우저로 | 외형 치수가 두 안 같다, `ROOMS` 의 방이 모두 어딘가에 있다, 몸 벽 아래 받침(기둥 고리 · 대홀 벽)이 보인다 | ✅ 12-01 — `ROOMS` 29 + 관측실 모두 자리 있음(현관 · 대홀 창가는 안 1 에서 대홀에 합침), 안 2 는 빈 층 하나 | `docs/public/art/tower-redesign/struct-*.svg` |
| QA-LVL-109 | — | 문서 사이트(2판) | ② `npm run docs:build` · `npm run docs:check` | 빌드 성공, 오류 0 | ✅ 12-01 | 빌드 로그 |
| QA-LVL-111 | Q346 | 기숙사 안: 침대 수 = 최대 인원, 개인 자리, 첫 스폰 태그, 대홀과 가까움 | ① `make_structure.py` 면적 표 · ③ `struct-plans-1b.svg` · `struct-section-dorm.svg` 를 브라우저로 | 침대 8 = MaxPlayers 8(Q11), 칸마다 침대 · 상자 · 선반 · 칸막이 · 커튼 · 창, 번호 1 ~ 8, 대홀 층 바로 위 | ✅ 12-01 — 몸 19 m 기숙사 둘 × 4(각 78 m²) · 씻는 곳 · 층참, 바로 아래 14 m 견습생 거실, 층 옮김 적음(Q348) | `docs/public/art/tower-redesign/struct-section-dorm.svg` · `struct-plans-1b.svg` |
| QA-LVL-112 | Q347 | 떠오르는 원판이 단면에 있다 | ③ `struct-section-dorm.svg` | 우물 안 빛기둥 둘레 고리 꼴 원판 | ✅ 12-01 | 같은 그림 |
| QA-LVL-113 | — | 문서 사이트(3판) | ② `npm run docs:build` · `npm run docs:check` | 빌드 성공, 오류 0 | ✅ 12-01 | 빌드 로그 |
| QA-LVL-114 | 사용자 12-01 | 대홀 층(지하 · 1층 · 중이층)에 침실이 없다 | ① `make_structure.py` 면적 표에서 `B1` · `F1` · `M1` 방 이름 · ③ `struct-plans-1.svg` · `struct-plans-1b.svg` 의 대홀 + 중이층 평면 | 「침실」 · 「침대」 · 「기숙사」 가 대홀 층에 없다 | ✅ 12-01 — 중이층 = 서고 회랑 · 촛불 공부방 · 상점 자리 · 고치기 자리(Q349), 1-가 · 1-나 공통. 안 2(2판, 고르지 않음) 그림에는 옛 1층 침실이 기록으로 남음 | 같은 그림 |
| QA-LVL-115 | 사용자 12-01 | 정문이 대륙(북) 쪽이고, 리디자인 각도 = 나침반 방위다 | ② `build_openbeta.py` 의 `map_to_world` · `TOWER_YAW` · `tower2_apply.py` 「돌리지 않음」 · [지형](../systems/terrain) 「탑 문이 북쪽 큰길을 본다」를 읽고, ① `make_views.py` 로 표식 방위를 잰다 | 월드 +X = 북 · +Y = 동, 탑 Yaw 0 → 로컬 각 = 나침반 방위. 정문 0° = 큰길 · 앞마당 쪽, 남 = 바다 | ✅ 12-01 — 정문 북(큰길 (1000, 398) · 화로 34° · 108 m), 바다 남 약 230 m, 고목 4° · 1.6 km. 2판 · 3판 문서의 「정문(동)」 등 방위 이름을 바로잡음 | `views-bearings.jpg` |
| QA-LVL-116 | 사용자 12-01 | 창 방위표가 실제 지형과 맞다 | ① `python -X utf8 art/tower-redesign/make_views.py` · ③ `views-bearings.jpg` 를 마탑 구간 지도와 나란히 | 창 쐐기가 남 ~ 서남서(바다), 정문 화살표가 큰길 위, 표식 방위 · 거리가 OpenBeta.json 좌표와 같다 | ✅ 12-01 — 물까지 거리(지도 픽셀): 180° 약 230 m · 210° 225 m · 240° 300 m · 300° 연못 320 m. 실제 화면 캡처 50장(마법탑 세션)과 맞음: 대홀 바닥은 풀 · 하늘 · 수평선 한 줄, 중이층부터 바다 띠, 240° 가 바다 + 해안 절벽. 접촉 시트 `views-hall · mezz · terr · lant · sunset.jpg` | `docs/public/art/tower-redesign/views-bearings.jpg` |
| QA-LVL-117 | 사용자 12-01 | 계단이 대홀 바닥에서 등실까지 끊기지 않고, 층마다 계단참 · 원판 서는 곳 · 회랑 고리가 있다 | ① `make_circulation.py` 표 · ③ `struct-circulation.svg` 를 브라우저로 | 단면에서 계단 선이 0 → 70 m 이어짐, 14 m 갈아타기 하나, 계단참이 층마다 북 · 남 번갈아, 한 층 평면에 회랑 고리 · 계단참 · 원판 · 방 문 | ✅ 12-01 — 대홀 계단 30 m + 갈아타기 9 m + 몸 층마다 12 m, 등실까지 173 m(걷기 35 s · 원판 15 s). 「층참」 → 「공용 보관함」 · 「계단참」 나눔 | `struct-circulation.svg` |
| QA-LVL-118 | — | 구조도 평면이 위 = 북으로 다시 그려졌다 | ③ `struct-plans-1.svg` · `struct-plans-1b.svg` · `struct-plans-2.svg` · `struct-section*.svg` | 정문이 위, 큰 창이 왼쪽 아래(남 ~ 서남서), 단면 글자 「남(바다) ← → 북(정문)」 | ✅ 12-01 | 같은 그림 |
| QA-LVL-119 | — | 문서 사이트(3.5판) | ② `npm run docs:build` · `npm run docs:check` | 빌드 성공, 오류 0 | ✅ 12-01 | 빌드 로그 |
| QA-LVL-122 | 사용자 12-01 | 3.5판 제안 목업 — 지금/제안 같은 카메라 비교 | ① `python -X utf8 art/tower-redesign/make_mock_boards.py` · ③ `mock-windows.jpg` · `mock-terrace.jpg` · `mock-sunset-exterior.jpg` | 34장 모두 있음(「없음:」 칸 없음), 제안 대홀 · 중이층에 창틀, 지금/제안 같은 구도 | ✅ 12-01 — 바닥 +3 m · 곶 깎기로 대홀 175 · 215° 창에 바다 · 해안이 들어옴. 바다 기둥은 안개에 묻힘, 해안 폭포는 절벽이 없어 안 보임(제안 고침) | `docs/public/art/tower-redesign/mock-*.jpg` |
| QA-LVL-123 | 사용자 12-01 | 나무 자동 검수 — 가지 꺾임 · 뜬 잎 · 갈래 끊김 · 굵어짐 | ① `blender -b --factory-startup -P art/tools/blender_oak.py -- Big1 … Apple3` → `python art/tools/oak_check.py` | 14 변형 (a) 꺾임 ≤ 1(기준 경계) · (b) 뜬 잎 0 · (c) 끊김 0 · (d) 굵어짐 0, 키 · 수관이 옛 나무와 ±6 % 안(Mid3 수관만 −16 %) | ✅ 12-01 — 81 · 7,755 · 129 · 0 → 1(Mid2 갈래 57°) · 0 · 0 · 0, 키 −4 ~ +4 % | `art/tools/oak_check.py`(표 출력 — 검수 보고서 폴더(art/trees/check)는 커밋 안 함) |
| QA-LVL-124 | 사용자 12-01 | 나무 검수 그림 — 가지만 · 첫 갈래에서 끊김 · 막대 갈래가 안 보인다 | ① `blender_oak_board.py` (전: `--gen` 고치기 전 생성기) → `oak_board.py --pair` ③ 앞 · 가지만 · 첫 갈래 근접 | 자홍(뜬 잎 · 흠 공)이 없고, 줄기가 큰 가지로 부드럽게 갈라지며, 줄기 꼭대기 · 가지 끝이 닫혀 있다 | ✅ 12-01 — 덤불은 「막대 위 공」 꼴이 조금 짙음(예전과 같은 꼴, 두었다) | `tree-check-pair1.jpg` · `tree-check-pair2.jpg` |
| QA-LVL-125 | 사용자 12-01 | 고친 나무가 맵에 그대로 들어갔다 | ② `reimport_trees.py` · `tree_spots.py`(인스턴스 수) ③ `shoot_trees.ps1 -Tag before/after`(L_OpenBeta 같은 자리 12 곳) | 인스턴스 수 · 자리가 그대로(1,253), 같은 구도에서 크기 · 실루엣이 비슷하고 갈래 · 잎이 붙어 보인다 | ✅ 12-01 — 1,253 → 1,253, 12/12 찍힘 | `tree-check-ingame1.jpg` · `tree-check-ingame2.jpg` |
| QA-LVL-126 | 사용자 12-01 | 4판 층별 실내 원화 1묶음이 확정 구조 · 실제 방위와 맞고 아트 톤을 통과한다 | ③ `board-v4-1.jpg` · `int-*.jpg` 를 2판 대홀 · 구조도 · 창 전망 캡처와 나란히 | 여섯 장 모두 8 기준 ✗ 없음 · ✓ 다섯 이상. 창밖에 해안 절벽 · 폭포 · 바다 기둥 없음. 우물 · 우물 안 계단 · 빛기둥 · 원판이 보인다 | ✅ 12-01 — 6장 통과. 구조 △ 셋(대홀 원판이 공중에 떠 있음 · 중이층에서 대홀이 천장 없이 트여 보임 · 기숙사 침대 줄이 곧음), 대홀 서쪽 창 산이 실제보다 높음 | `docs/public/art/tower-redesign/board-v4-1.jpg` |
| QA-LVL-127 | 메인 12-01 | 4판 2묶음 · 1묶음 고침이 확정 구조 · 실제 방위와 맞고 아트 톤을 통과한다 | ③ `board-v4-2.jpg` · `board-v4-fix.jpg` 를 구조도 · 창 전망 캡처와 나란히 | 2묶음 여섯 장 ✗ 없음, 고친 셋은 지적만 바뀜(대홀 서쪽 창 = 낮은 구릉 · 중이층 = 14 m 천장 + 9 m 구멍 · 기숙사 = 굽은 바깥벽 방사형 침대) | ✅ 12-01 — 아홉 장 통과. 대홀 r2 는 2판 그림을 다시 그려 버려 r3(2판 참고 뺌)로 다시 뽑음. 연금실 솥 밑 여섯 속성 원(△) | `docs/public/art/tower-redesign/board-v4-2.jpg` · `board-v4-fix.jpg` |
| QA-LVL-128 | 메인 12-01 | 4판 마무리 — 연금실 고침 · 12층 보드 | ③ `int-alch-r2.jpg` · `board-v4-final.jpg` 를 대홀 · 구조도와 나란히 | 연금실 바닥에 여섯 속성 원이 없고(놋쇠 한 색 연금 원 · 불 화덕 · 배수 홈), 12층이 높이 순서로 한 장에, 이름표 글자가 깨지지 않는다 | ✅ 12-01 — 연금실 r2 통과. 보드 이름표의 「−」(U+2212)가 맑은 고딕 굵게에서 네모로 나와 「-」로 바꿈 | `docs/public/art/tower-redesign/board-v4-final.jpg` |
| QA-LVL-129 | 메인 12-01 | 나무 검수 2판 렌더 비용이 예산 안 | ② 조용한 시간에 같은 바이너리로 옛 나무 메시 → 새 메시 `measure.ps1 -Only Render -Tower`(`trees-before` · `trees-after`) · `summarize.ps1 -Compare` | 모든 자리 GPU ≤ 7 ms · 렌더 ≤ 10 ms · 드로 콜 ≤ 2,000 | ✅ 12-01 — 언덕 GPU 6.50 → 6.75(여유 0.25), 렌더 최대 9.09, 드로 콜 최대 1,832 | `docs/qa/perf.md` 측정 기록 |
| QA-LVL-130 | 사용자 12-01(Q351) | 탑 곶에서 바닷가까지 걸어서 내려갔다 다시 올라올 수 있다 | ② 지형 스냅숏(`terrain_snapshot.py`, 라벨 `beachpath` — 맵 안 건드림) → ① `python -X utf8 art/tower-redesign/beach_path.py` · ③ `beach-path.jpg` | 캐릭터 한도 44.8° 로 탑에서 바닷가에 닿음, 10 m 평균 15° 안의 편한 길이 하나 이상 | ✅ 12-02 — 닿음(볼 구역 바닷가 860 칸 모두). 편한 길 = 남동 틈(방위 약 125°) → (1236, 212) 540 m · 10 m 평균 최대 10.7°. 곶 끝 바로 아래 해안 띠는 25 ~ 39°(군데군데 못 걷는 곳), 레이아웃 길은 없음 → 바닷가 길 제안(레벨 몫) | `docs/public/art/tower-redesign/beach-path.jpg` |

## 마법탑 리디자인 구현 1 단계 — 회색 뼈대 (2026-12-02)

[마법탑 리디자인 — 구현](../art/tower-redesign#build). 사용자 「구현 시작. 특히 벽돌 측면에 질감이 잔뜩 늘어나서 오류처럼 보이는거 없게 확인하면서 해줘. 실내 꾸밈은 일단 최소화 하고 구조부터」.

| ID | 요구 | 무엇을 | 어떻게 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-LVL-131 | 사용자 12-02 | 탑 메시 돌 옆면에 UV 가 늘어난 줄이 없다 | ② `art/tools/tower_uv_check.py` 로 `art/env/tower3-kit` · ③ 체커 재질 근접(계단 옆 · 밑면 · 층 바닥 모서리 · 창 · 문 두께 면 · 난간 · 기단) | 늘어남 비 > 2 인 면 0, 밀도 0.5 ~ 2 배 밖인 면 0, 체커 동그라미가 타원이 아니다 | ✅ 12-02 — 메시 17 · 세모 21만, 넘은 면 0(가장 큰 늘어남 1.70), 체커 근접 11 장 고름 | `t3-checker.jpg` |
| QA-LVL-132 | main 12-02 | 같은 버그가 걸린 다른 키트(야영지 · 탑 둘레 꾸밈 · 1판 앞마당 · 실내 · 외관) | ② 고친 법선으로 다시 내보내 같은 검사 전 · 후 · ③ 블렌더 체커 전 · 후, 언리얼 체커 근접 6 | 넘은 넓이 0 | ✅ 12-02 — 40.2 → 0 m²(26 메시), 220.8 → 0 m²(41 메시). 탑 2판은 18,650 → 137 m²(법선만) — 새 뼈대로 바꿈 | `t3-uv-before-after.jpg` · 커밋 95420abb · 36ccc42a |
| QA-LVL-133 | 사용자 12-02 | 정문에서 꼭대기까지, 지하까지 걸어서 오간다 | ② 에디터 창(물리 올라온 뒤)에서 `Scripts/QA/check_tower3_walk.py` — 길 81(20 cm 마다 바닥 · 캡슐 쓸기) | 디딤 ≤ 45 cm · 1 m 경사 ≤ 44.8° · 막힘 0 · 바닥 못 찾음 0 | ✅ 12-02 — 81 / 81(디딤 최대 23 cm, 경사 최대 31.1°). 첫 판 57 / 76 → 검사 버그 넷과 문 길 막은 NPC · 양초를 고침 | `Saved/QA/tower3_walk.md` |
| QA-LVL-134 | main 12-02 | 낭떠러지 가장자리에 난간 | ② 같은 검사 — 우물 둘레 · 계단참 우물 쪽 · 대홀 계단 안 · 밖 · 지하 계단 구멍 · 중이층 회랑 길 · 창가 발코니 · 테라스 · 바깥 회랑 · 서재 발코니(반지름 5 cm 구) | 터 둔 곳(계단참 · 다리 · 원판 빛 다리) 말고 막힘 | ✅ 12-02 — 33 / 33. 원판 빛 다리 틈 1.2 m(캡슐 0.84 m 보다 넓음)는 원판 액터의 계단참 문이 막는다 — 게임 확인은 3 단계 | `Saved/QA/tower3_walk.md` |
| QA-LVL-135 | Q347 | 떠오르는 원판 계산 | ① 자동화 `Grimoire.World.TowerDisc.Math` | 높이 · 걸리는 시간 · 버튼 자리 · 한 층씩(끝에서 멈춤) · 바닥 구멍 덮개 | ✅ 12-02 — 자동화 전체 263 / 263 에서 통과 | `Source/Grimoire/World/Tests/GrimTowerDiscTests.cpp` |
| QA-LVL-136 | 사용자 12-02 | 지하 1층에 땅이 차지 않는다 · 곶 평지는 그대로 | ② `tower3_apply.py` 로그 · ③ 지하 1층 그림 | 반지름 19.6 m 안만 지하 바닥 밑으로, 밖은 그대로 | ✅ 12-02 — 정점 1,201 개, 지하 1층 그림에 땅 없음 | `t3-floors.jpg` |
| QA-LVL-137 | main 12-02 | 옛 탑에서 걷은 것 · 옮긴 게임 액터 목록 | ① json 두 개 | 걷은 590 · 옮긴 30(게임 20 · 볼륨 2 · 빛줄기 2 · 빛 6), 되돌리기 길이 있다 | ✅ 12-02 — `Scripts/Tutorial/tower3_removed.json` · `Scripts/Tutorial/tower3_moved.json`(다시 돌려도 걷은 목록을 지킴) | 커밋 fcae5a81 · fab30e65 |
| QA-LVL-138 | main 12-02 | 원화 외관 A 와 실루엣 · 층마다 그림 · 층별 평면 | ③ 견줌 · 층 그림 · 평면 15 층 | 구조가 원화 · 구조도와 맞다 | ✅ 12-02 — 구조도 치수대로. △ 원화보다 가늘고 높아 보임(기단 ↔ 몸 비), 고리가 가늘다, 큰 유리창 줄 없음 → 2 단계 | `t3-concept.jpg` · `t3-floors.jpg` · `t3-plans.jpg` |
| QA-LVL-139 | main 12-02(Q242 · Q346) | 침대 없이 죽으면 처음 깬 기숙사 침대 가운데서 깬다 | ① 자동화 `Grimoire.Core.Spawn.TowerRoom`(무리 고르기) · `.GameMode`(설정 접두로 맵 훑기) · ② 2 인 `Scripts/Survival/net_check_respawn.ps1`(3 단계 — 호스트 · 클라이언트가 각자 자기 기숙사) | 1 ~ 4 에서 깬 사람은 1 ~ 4, 5 ~ 8 은 5 ~ 8, 모르면 여덟 | ✅ 12-02 ① — 자동화 전체 263 / 263(Spawn.TowerRoom · .GameMode 통과). ② 2 인은 3 단계 | `Source/Grimoire/Core/Tests/GrimSpawnTests.cpp` |
| QA-LVL-140 | 사용자 12-02 · Q327 | 2a 곡면 시험 조각 돌 옆면에 UV 늘어남 없음 | ② `tower_uv_check.py` 로 `art/env/tower3-stone-test` · ③ 체커 근접 6(아치 안쪽 · 쐐기돌 · 층 띠 · 세로 창 · 까치발 · 비탈)을 실제 재질과 같은 구도로 | 넘은 면 0, 동그라미가 둥글다 | ✅ 12-02 — 세모 3.1 만, 넘은 면 0 | `t3-2a-sides.jpg` |
| QA-LVL-141 | main 12-02 | 손 닿는 띠(메시) ↔ 위 몸(타일 재질) 이음 · 곡면 타일 | ③ 층 띠 근접 · 몸 크기 기둥(Ø22 × 40 m) 먼 장 · 비낀 빛 | 켜 · 줄눈이 이어지고, 곡면에서 줄눈이 곧고, 되풀이가 거슬리지 않는다 | ✅ 12-02 — 이어짐(타일 쪽 돌이 조금 판판 · 밝음 △), 줄눈 곧음, 되풀이 약함. 한 바퀴 이음은 U 를 타일 정수배로 | `t3-2a-overall.jpg` |
| QA-LVL-142 | Q345 | 밤 — 벽 돌 틈으로 빛이 새지 않는다 | ③ 뒤 닫힌 방에 밝은 빛 · ② 벽 넓이 포화 픽셀 수 | 빛은 유리창으로만, 벽 넓이 포화 0 | ✅ 12-02 — 0(양쪽 벽 넓이) | `t3-2a-night.jpg` |
| QA-LVL-143 | 아트 방향 | 2a 시험 조각 아트 톤 점수표(원화 A 기단 창 둘레와 나란히) | ③ 여덟 기준 | ✗ 없음 · ✓ 다섯 이상 | ❌ 12-02 — ✓ 2 · △ 4 · ✗ 1(판타지 — 놋쇠 창살 · 색유리 · 룬 띠 없음). 방식은 통과, 풍화 · 색 폭 · 창 테 · 판타지 꾸밈을 더해 다시 → 둘째 판 QA-LVL-147 | `t3-2a-concept.jpg` |
| QA-LVL-144 | main 12-02 | 2a 둘째 판(꾸밈) 메시에 UV 늘어남 없음 — 새 메시(놋쇠 창살 · 붙임 기둥 · 받침돌 · 창턱 띠 · 색유리) 포함 | ② `tower_uv_check.py` 로 `art/env/tower3-stone-test` · ③ 체커 근접 9(아치 옆 · 아치 위 · 층 띠 · 세로 창 · 까치발 · 비탈 · 장미 창살 · 붙임 기둥 · 비스듬히) | 넘은 면 0, 동그라미가 둥글다 | ✅ 12-02 — 늘어남 최대 1.71(시험 방) · 겉켜 1.48 · 놋쇠 1.34, 넘은 면 0 · 밀도 넘은 면 0. 체커 동그라미 둥긂 | `t3-2a2-sides.jpg` |
| QA-LVL-145 | main 12-02 | 둘째 판 전 · 후가 같은 카메라 · 꾸밈 다섯 항목이 보인다 | ③ `stonetest_shots.py` 26 장을 1판(`Saved/StoneTestShots_v1`)과 나란히 | 창 둘레 굵게 · 창살 + 색유리 · 돌 색 · 크기 · 풍화(이끼 · 물때 · 밑동 · 덩굴) · 룬 띠가 다 보인다 | ✅ 12-02 — 다섯 다 보임. 돌 색 차는 은은(메시 띠), 물때는 층 띠 · 창턱 밑에서 보이고 까치발 밑은 약함 | `t3-2a2-before-after.jpg` · `t3-2a2-close.jpg` |
| QA-LVL-146 | Q345 | 둘째 판 밤 — 벽 돌 틈으로 빛이 새지 않는다(창살 · 색유리 · 데칼을 더한 뒤) | ③ 뒤 닫힌 방에 밝은 빛 · ② 1판과 같은 벽 넓이 두 곳 포화 픽셀(≥ 250) | 0 | ✅ 12-02 — 0 · 0(가운데값 132 · 176). 창은 하얗게 차고 창살만 보임(노출 △) | `t3-2a2-body-night.jpg` |
| QA-LVL-147 | 아트 방향 | 둘째 판 아트 톤 점수표(원화 A 기단 창 둘레와 나란히) | ③ 여덟 기준 | ✗ 없음 · ✓ 다섯 이상 | ✅ 12-02 — ✓ 5 · △ 2(회화적 색감 · 조명) · ✗ 0. 원화 유리는 속이 비치는 맑은 유리(이 판은 색유리) — 사용자 확인 거리 | `t3-2a2-concept.jpg` |
| QA-LVL-149 | main 12-02(Q368 다) | 둘째 판을 다 안 곡률(R 25) · 큰 창(7.5 × 1 ~ 12.6 m)에 맞춘 조각 — UV · 체커 · 밤 빛 샘 | ② `tower_uv_check.py` · ③ 체커 근접 9 · ② 밤 벽 넓이 포화 픽셀 | 넘은 면 0, 동그라미 둥긂, 벽 포화 0 | ✅ 12-02 — 넘은 면 0(최대 1.44), 동그라미 둥긂, 벽 포화 0(창 밖 포화 98 은 위 세로 창 유리) | `t3-2a3-sides.jpg` · `t3-2a3-body-night.jpg` |
| QA-LVL-155 | 사용자 12-02(Q325 「나중에 수정할 수도 있지?」) | 값만 바꿔 다시 뽑는다 · 손으로 고친 값이 덮이지 않는다 | ② 생성기가 `tower_style.json` 을 읽는지(바꾸기 전과 같은 메시 · 면 수), 재질 스크립트가 인스턴스를 지우지 않는지, `tower_style_pull.py` 되받기 → 같은 값(바뀐 값 0) | 리팩터 뒤 메시가 같다, 되받기 0 | ✅ 12-02 — 겉켜 23,822 · 놋쇠 3,882 면 그대로(GLB 바뀜 없음), 되받기 바뀐 값 0, 표 [바꾸는 곳](../art/tower-redesign#tune) | `art/tools/tower_kit/tower_style.json` |
| QA-LVL-156 | main 12-02 검토 1 · 4 · 5 | 밤 창 날아감 · 이끼 올리브 · 띠 ↔ 타일 색 | ② 창 안 포화 화소 · 올리브 화소 · 타일 B/R 을 전 · 후 같은 카메라로 | 창살이 읽힌다, 올리브가 준다, 타일이 띠 색에 다가간다 | ✅ 12-02 — 창 포화 89 → 63 %(창살 읽힘), 올리브 14.0 → 8.7 % · 3.6 → 1.3 %, 타일 B/R 0.758 → 0.818(띠 0.843). 남은 아치 안쪽 초록은 간접광 — 조명 단계 | `t3-2a3-fix145.jpg` |
| QA-LVL-157 | main 12-02 둘째 검토 | 둘째 홀 배치 — 문턱 단 계단 꼭대기 눈높이에서 큰 창 셋 각 80 % 넘게 · 마법진 · 빛기둥 · 머리 위 14 m 아래 없음 | ② `check_tower3_walk.py` 「정문 첫 장면」(충돌 메시 선 쏘기 — 창 점 56 · 마법진 · 빛기둥 점 17 · 머리 위 피치 60 ~ 90° × 방위 12) · ③ `int_entry_eye` · `int_entry_eye_up` · `int_entry_door` | 모두 PASS | ✅ 12-02 — 창 100 · 100 · 93 %(고르게 36° 기둥이면 255° 52 %), 머리 위 0, 마법진 · 빛기둥 15/17(가린 둘은 마렌 자리 기둥 — 구조물 아님) | `t3-da2-entry.jpg` |
| QA-LVL-158 | main 12-02 | 둘째 홀 배치 걷기 · 난간(큰 계단 · 회랑 · 정문 위 얇은 다리 · 위층 계단 → 테라스 → 315° 문 · 거실) · UV | ① 걷기 · ② `tower_uv_check.py` | 길 · 난간 PASS, 넘은 면 0 | ✅ 12-02 — 길 85 · 난간 33 PASS(첫 돌림 실패 둘은 r 13 길이 문턱 단 계단 옆 난간에 닿음 → 길 자리), UV 19 메시 넘은 면 0 | `Saved/QA/tower3_walk.md` |
| QA-LVL-159 | main 12-02 | 바깥 — 큰 창이 밖에서 크게 읽힌다 · 테라스 난간 · 비례(원화 A 같은 높이 · 거리) | ③ `ext_S` · `ext_W` · `ext_concept` · `ext_concept_eye` | 창 테 · 유리 · 난간이 보인다 | ✅ 12-02 — 창 테돌 · 색유리 · 난간 보임. 고리는 꾸밈 비례 자리표(원화의 떠 있는 금빛 고리는 꾸밈 단계) | `t3-da2-exterior.jpg` · `t3-da2-concept.jpg` |
| QA-LVL-160 | 사용자 12-03 | 셋째 홀 배치 — 홀 안에 따로 선 기둥 0(기둥은 모두 바깥벽에 붙은 벽 기둥) | ① `check_tower3_walk.py` 「홀로 선 기둥」 — 홀 가운데 → r 19.3, 4 · 6 m 높이 수평 선 1° 마다(큰 계단이 지나는 방위만 뺌) | 맞은 구조물 0 | ✅ 12-03 — 0 / 0. 둘째 판(r 17.2 ~ 18.4 기둥 열)은 같은 선에 걸렸다 | `Saved/QA/tower3_walk.md` |
| QA-LVL-161 | 사용자 12-03 | 사용자가 표시한 두 각도를 원화와 나란히 — 정문 계단 꼭대기 앞 · 올려다봄, 회랑 난간에서 내려다봄 | ③ `tower3_shots.py` `int_entry_eye` · `int_entry_eye_up` · `int_M1_mezz_mark` · `int_M1_mezz` · `int_M1_bridge` 를 원화 · 둘째 판과 한 장에 | × 친 기둥이 없다, 동그라미 자리(기둥 → 천장)가 곡선으로 이어진다 | ✅ 12-03 — 기둥은 창 사이 벽에 붙고 머리에서 갈빗대 · 둥근 천장이 휜다. 난간 · 금빛 테 · 색은 꾸밈 단계 | `t3-da3-entry.jpg` · `t3-da3-mezz.jpg` |
| QA-LVL-162 | main 12-03 | 홀 가운데 네 방향 — 벽 기둥 여덟이 벽을 따라 돌고 아치 천장이 이어진다 | ③ `int_center_N/E/S/W`(빛기둥 옆 1.7 m · 화각 90) | 홀 안에 선 기둥 없음, 회랑 밑 아치 · 둥근 천장이 칸마다 | ✅ 12-03 — 넷 모두 벽 기둥이 벽을 따라 돌고 기둥 머리에서 갈빗대 · 둥근 천장이 휜다, 회랑 밑 칸마다 아치. 처음 찍은 것은 빛기둥 뒤(r 0.8)라 하얗게 묻혀 옆(r 3)으로 옮겨 다시 찍음 | `t3-da3-center.jpg` |
| QA-LVL-163 | main 12-03 | 정문 첫 장면 큰 창 · 회랑 눈 가림 | ① 같은 검사 「정문 첫 장면」 · 「회랑 난간 눈」 | 큰 창 셋 각 80 % 이상 · 마법진 17 / 17, 회랑 가운데 눈 큰 창 80 % 이상 | ✅ 12-03 — 정문 175 · 215 · 255° 각 56 / 56(255° 는 벽 기둥을 깎지 않아도 됨), 회랑 87.5° 43 / 45 · 마법진 17 / 17. 55° 눈은 큰 계단 윗단 뒤라 마법진 15 / 17(참고) | `Saved/QA/tower3_walk.md` |
| QA-LVL-164 | main 12-03 | 셋째 배치 걷기 · 난간(회랑 밑 칸 · 벽 기둥 아치 통로 · 큰 계단 · 정문 위 다리 · 위층 계단 → 테라스) | ① 걷기 | 길 · 난간 PASS | ✅ 12-03 — 길 137 · 난간 34 실패 0. 처음엔 아치 구멍이 벽으로 메워져 80 개 실패(벽 덩이 모음을 아치 조각 뒤에서 끊지 않음) → 고침. 아치 통로를 캡슐 어깨가 닿아 넓힘 | `Saved/QA/tower3_walk.md` |
| QA-LVL-165 | 사용자 12-01 · main 12-03 | 셋째 배치 UV · 아치 테 계단 꼴 없음 | ② `tower_uv_check.py` · ③ 체커 근접 여섯(벽 기둥 머리 → 갈빗대 · 받침 · 회랑 밑 아치 · 둥근 천장 · 위층 계단 구멍 · 큰 계단 옆) | 넘은 면 0, 동그라미 둥긂, 아치 테가 매끈 | ✅ 12-03 — 19 메시 252,022 면 넘은 면 0. 아치 테를 기운 덩이(`_slant_block`)로 | `t3-da3-sides.jpg` |
| QA-LVL-166 | main 12-03 | 갈빗대가 천장 면에서 덩어리로 선다 — 기둥 머리 → 갈빗대 → 둥근 구멍 테가 한 줄, 칸 사이 가로 아치도 같은 무게 | ③ `int_entry_eye_up` · `int_center_N/E/S/W` · `cu_pier` · `cu_vault` 를 원화 · 손질 전과 나란히 | 올려다볼 때 갈빗대가 흐린 줄이 아니라 튀어나온 두 켜 띠, 칸마다 가로 아치가 기둥 머리에서 시작 | ✅ 12-03 — 두 켜(1.2 · 0.6 / 1.8 · 0.3) · 가로 아치 깊이 0.75 가 보인다. 대비는 돌색 · 빛 단계에서 더 | `t3-da3f-entry.jpg` · `t3-da3f-center.jpg` |
| QA-LVL-167 | main 12-03 | 큰 계단 · 위층 계단이 떠 있는 판으로 보이지 않는다 | ③ `int_center_E` · `int_center_W` · `cu_hall_stair_side` · `cu_hall_stair_under` · `cu_upper_stair` | 디딤 밑이 두꺼운 덩어리, 낮은 쪽은 바닥까지 찼다, 계단참도 같은 두께 | ✅ 12-03 — 밑면 1.1 m · 옆판 0.32 m, 바닥 위 2.2 m 안은 채움(충돌도) | `t3-da3f-center.jpg` · `t3-da3f-sides.jpg` |
| QA-LVL-168 | main 12-03 | 난간이 통 벽이 아니라 원화 난간 비례로 읽힌다 | ③ `int_M1_mezz` · `int_M1_mezz_mark` · `cu_arcade` | 받침 · 갓돌 · 기둥머리 · 사이 막대, 높이 1.05 | ✅ 12-03 — 58° 에서 막대 사이로 홀이 보인다. 352° 다리 난간은 눈 바로 앞이라 갓돌이 크게 보인다. 깎은 동자는 꾸밈 단계 | `t3-da3f-mezz.jpg` |
| QA-LVL-169 | main 12-03 | 손질 뒤 걷기 · 난간 · 창 · 홀로 선 기둥 · UV 그대로 | ① 걷기 · 정문 첫 장면 · 회랑 눈 · 홀로 선 기둥, ② `tower_uv_check.py` | 모두 PASS, 넘은 면 0 | ✅ 12-03 — 길 137 · 난간 34 실패 0, 창 각 56 / 56, 홀로 선 기둥 0, UV 330,434 면 넘은 면 0 | `Saved/QA/tower3_walk.md` |
| QA-LVL-170 | 사용자 12-03 | 정문 아치가 윗 발코니에 가리지 않는다(작은 문 + 발코니 위 큰 창) | ③ 블렌더 `tower_gate_check.py` — 홀 가운데 눈에서 문 아치(테 포함)를 가리는 발코니 · 난간 픽셀, 충돌 메시 위 걷는 길 | 가림 0, 대홀 → 18 m 테라스 길이 이어짐 | ✅ 12-03 — 3,816 → 0, 맵에서 걷기 길 137 · 난간 34 실패 0 | `t3-gate-1-hall.jpg` ~ `t3-gate-4-concept.jpg` |
| QA-LVL-171 | 사용자 「벽돌 측면 늘어남 없게」 | 2b 차례 1 돌 겉켜 — 옆면 · 비탈 · 테돌 질감이 늘어나지 않는다 | ② `tower_uv_check.py` 로 `art/env/tower3-kit` · ③ 체커 근접(문설주 · 벽 · 비탈 · 경계 · 아치) | 넘은 면 0, 체커가 네모 | ✅ 12-03 — 855,532 면 중 0, 언리얼 근접 · 체커 통과 | `t3-2b2-6-near.jpg` |
| QA-LVL-172 | main 12-03 | 기단 바깥 돌 · 정문 칸이 `L_OpenBeta` 에서 원화 돌로 읽힌다(낮 · 노을 · 밤) | ③ 같은 카메라 전 · 후 · 원화(`tower3_shots.py`) | 세로 줄무늬 없음, 꿀빛 한 갈래 | 🟡 12-03 — 줄무늬 없음, 볕 드는 곳 꿀빛. 낮 그늘은 맵 하늘빛 때문에 녹회색 | `t3-2b2-1-front.jpg` · `t3-2b2-2-sea.jpg` |
| QA-LVL-173 | 자체 | 겉돌을 넣어도 홀 안벽이 까매지지 않는다(루멘) | ③ 홀 가운데 → 북 · 계단참 그림의 검은 픽셀 비율, 전 · 후 | 전과 같은 0 % | ✅ 12-03 — 왼쪽 벽 자리 13 % 로 나빠진 것을 찾아 겉돌을 루멘 장면에서 빼고 0 % | `t3-2b2-3-gate.jpg` |
| QA-LVL-174 | 사용자 「오류처럼 보이는거 없게」 | 정문 계단 옆면 · 9 m 회랑 바닥이 지글거리지 않는다 | ② `tower_zfight_check.py` · ③ 체커 근접 | 보이는 겹친 면 없음 | ✅ 12-03 — 정문 계단 · 회랑 통로 고침. 남은 짝은 속 면으로 보이나 눈으로 다 보지 않음 | `t3-2b2-6-near.jpg` |
| QA-LVL-176 | 사용자 「정문 양 옆 창도 좀 키워주는게」 → 「연구안 크기로」 | 정문 양옆 창이 5.4 × 7.3 m 로 `L_OpenBeta` 에 있고 문 · 창 셋이 한 줄로 읽힌다 | ③ 같은 카메라 전 · 후 · 원화, 낮 · 해질녘 · 밤(`tower3_shots.py` `sw_*` · `gt_front*`) | 정면에서 창 폭이 문의 70 % 이상, 밤에 세 아치가 따뜻하게 빛남 | 🟡 12-03 — 75 %. 맑은 유리로 바꿔 정문 쪽 창은 밤에 어둡다(홀 등불은 대홀 조명 단계) | `t3-sw-1-front.jpg` |
| QA-LVL-177 | main 12-03 「문이 주인공으로 남게」 | 문 테가 창 테보다 깊고 두껍다, 깃발 · 등 자리가 원화 비례다 | ① 테 값 · ③ 정문 바로 앞 그림 | 나온 거리 문 > 창, 깃발이 쐐기돌 앞 | 🟡 12-03 — 문 0.60 m · 창 0.26 m, 깃발 있음. 등은 회색 덩이만(벽등 메시 없음) | `t3-sw-1-front.jpg` |
| QA-LVL-178 | 자체 | 커진 창 · 문 기둥이 길을 막거나 회랑 · 계단과 겹치지 않는다 | ② 걷기 검사(`tower3_shots.py`) · `tower_uv_check.py` · `tower_zfight_check.py` | 실패 0 · 넘은 면 0 · 새로 겹친 면 없음 | ✅ 12-03 — 길 137 · 난간 34 실패 0, UV 847,474 면 중 0 | [정문 양옆 창](../art/tower-redesign#study-side-window) |
| QA-LVL-179 | 사용자 「맑은 유리로」 | 탑 큰 창 · 정문 윗창 · 양옆 창이 맑은 유리다 — 안에서 바깥이, 밖에서 홀 안이 보인다 | ③ 낮 · 해질녘 · 밤 그림 열하나(`tower3_shots.py`) | 색유리 없음, 풍경 보임 | ✅ 12-03 — 열한 자리 모두 맑은 유리 | `t3-sw-5-glass.jpg` |
| QA-LVL-180 | main 12-03 「거실층 구조부터」 | 18 m 거실층 구조안이 원화 `int-s14` 와 같은 각도에서 같은 짜임으로 읽힌다(홀로 선 기둥 0 · 천장으로 휘는 갈빗대) | ③ `tower_lounge_study.py` 로 지금 · 안 · 원화 나란히 | 큰 바다 문 · 벽난로 · 난간 · 빛기둥이 한 화면에 | ✅ 12-03 언리얼 — 큰 바다 문 · 벽난로 · 벽 기둥이 원화 짜임으로 읽힌다. 남은 차이는 천장 높이와 하얗게 날아가는 바깥(`t3-s14-8-inside.jpg`) |
| QA-LVL-181 | 자체 | 거실층 구조안 걷기 · 난간 · 질감 · 겹친 면 | ② `tower_lounge_study.py measure` · `export` → `tower_uv_check.py` · `tower_zfight_check.py` | 문 넷 · 한 바퀴 · 망루에 닿음, 떨어지는 자리 0, 늘어남 0 | ✅ 12-03 — 언리얼 걷기 길 138 · 난간 34 실패 0, 늘어남 0 |
| QA-LVL-182 | 자체 | 망루 벽과 탑 몸 사이에 틈이 없다 | ③ 테라스에서 올려다본 그림 | 검은 틈 없음 | ✅ 12-03 — 망루를 몸 벽에 붙여 맵에서 틈 없음(`t3-s14-7-outside.jpg`) |
| QA-LVL-183 | main 12-03 | 거실층 벽난로 앞에서 바다 문 너머 수평선이 테라스 난간 위로 보인다(선 눈 1.7 m · 앉은 눈 1.2 m) | ② `tower_lounge_study.py measure` · ③ 맵에 넣은 뒤 `tower3_shots.py` `lg_fire_eye` · `lg_fire_sit` | 두 눈 모두 수평선이 난간 위 | 🟡 12-03 — 낮은 게임 화면에서 두 눈 모두 바다가 난간 위로 보인다. 해질녘은 안개 때문에 수평선이 안 읽힘([수평선](../art/tower-redesign#s14-horizon)) |
| QA-LVL-184 | 자체 | `GRIM_S14_PLAN` 을 빈 값으로 주면 넣기 전 맵과 같고, `ga` · `da` 어느 쪽이든 키트가 끝까지 만들어진다 | ② 자리 · 문 · 몸 반지름 견줌, 임시 폴더로 내보내 UV · 겹침 검사 | 비우면 차이 0, 늘어남 0 | ✅ 12-03 — 비우면 차이 0. 가 · 다 모두 메시 40 개 내보냄, 늘어남 0, 겹친 면은 지금 맵(1,254 m², 대부분 묻힌 이음)보다 적다(가 1,218 · 다 1,087) |
| QA-LVL-185 | Q375 「추천대로 ㄱㄱ」 | 다 안 몸(Ø28 → Ø22)이 `L_OpenBeta` 에 있고 고리 · 망루 · 위층 창이 몸에 맞는다 | ③ 바깥 네 방향 같은 카메라 전 · 후 · 원화 | 벌어진 틈 · 파묻힌 고리 없음 | ✅ 12-03 — `t3-s14-7-outside.jpg` |
| QA-LVL-186 | 자체 | 몸이 굵어진 뒤에도 탑의 게임 연결이 그대로다 | ② 튜토리얼 · 2인 탑 · 부활 검사 | 실패 0 | ✅ 12-03 — 셋 다 실패 0 |
| QA-LVL-187 | 자체 | 거실층을 넣은 뒤 성능이 예산 안이다 | ① `measure.ps1 -Only Render -TowerOnly` | GPU 7 ms · 드로 콜 2,000 안 | ✅ 12-03 — 세 번 잰 가운데 값: GPU 3.82 ~ 6.01 ms, 드로 콜 401 ~ 1,303, 정문 바깥 렌더 스레드 7.68 ms |
| QA-LVL-188 | 자체 | 23 m 기숙사 방에 검은 얼룩이 없다 | ③ `int_S19_room` 그림 | 바닥 · 벽이 고르게 보임 | ✅ 12-03 — 이번에 몸이 굵어지며 생긴 것. 빛이 안 닿던 두 방에 빛을 더해 사라짐(`t3-s14-13-fixes.jpg`) |
| QA-LVL-189 | main 12-03 「아치 너머 바다가 보이는 그림」 | 거실 안에서 아치 너머 바깥이 하얗게 날아가지 않는다(낮 · 해질녘) | ③ `shoot_night.ps1 -Only lounge-eye,lounge-sit,lounge-sea,lounge-eye-dusk,lounge-sea-dusk` — 게임 안 | 하늘 · 바다 색이 남는다 | ✅ 12-03 — 다섯 자리 모두(`t3-s14-11-exposure.jpg`) |
| QA-LVL-190 | 자체 | 게임(에디터 아님)에서 탑이 온전한 모형으로 그려진다 | ② 게임 로그에 탑 재질 「missing usage flag Nanite」 없음 · ③ 게임 그림 | 난간 살이 있고 아치가 둥글다 | ✅ 12-03 — 처음에는 탑 전체가 간략 모형이었다. 재질 표시를 켜고 고침(`t3-s14-12-game.jpg`). 둘레 소품 넷은 남음 |
| QA-LVL-191 | 사용자 「맑은 유리로」 | 거실 창 여섯에 맑은 유리가 있다 | ③ `lg_window` 그림 | 살이 보이고 바깥이 비친다 | ✅ 12-03 — `t3-s14-13-fixes.jpg` |
| QA-LVL-192 | main 12-03 | 탑 둘레 소품 넷이 게임에서 온전한 모형이다 | ② 게임 로그 「missing usage flag Nanite」 · ③ 게임 그림(`shoot_night.ps1 -ExtraScenes`) | 로그 0 · 깨진 틈 없음 | ✅ 12-03 — 로그 4 → 0, 우물 · 화로 · 돌무더기 틈 사라짐 · 석등 온전(`t3-s19-4-props.jpg`) |
| QA-LVL-193 | main 12-03 | `shoot_night.ps1` 의 탑 홀 장면이 새 대홀을 찍는다 | ③ `-Only "room-day,room-night"` | 벽 속이 아니라 대홀 안 | ✅ 12-03 — 정문 문턱 단에서 큰 창 · 빛기둥이 보인다. 밤에 큰 창 밖 하늘이 낮처럼 밝던 것은 QA-LVL-196 에서 고침 |
| QA-LVL-194 | 계획(다음 층) | 23 m 기숙사 구조안 — 걷기 · 질감 · 겹친 면(맵 반영 전) | ② `tower_dorm_study.py measure` · `tower_uv_check.py` · `tower_zfight_check.py` · ③ 원화와 나란히 | 침대 여덟 · 시작 자리 여덟에 닿는다 · 늘어난 질감 0 · 보이는 겹친 면 0 | ✅ 12-03 — 모두 닿음 · 0 · 남은 겹침은 안 보이는 속면뿐. 맵 · 게임 확인은 넣은 뒤(`t3-s19-1-concept.jpg`) |
| QA-LVL-195 | main 12-03 | 앞마당 화로에 회색 원판이 없고, 화로를 겨눠 불 마법을 쏘면 켜진다 | ③ 게임 그림(`Grim.Perf.Goto 9190 5810 135 -20` → `Grim.Input.Press Slot1 None`) · 로그 `[Bolt] … 맞음 GrimCampfire` | 그릇 속 장작, 조준 고리가 장작에 걸리고 불이 붙는다 | ✅ 12-03 — 처음에는 숨긴 옛 받침 충돌에 막혀 안 붙었다. 끄고 나서 붙음(`t3-fix-1-brazier.jpg`). 불꽃은 원뿔 임시 메시 |
| QA-LVL-196 | main 12-03 | 대홀 큰 창 밖 하늘 — 밤 · 낮 | ③ `shoot_night.ps1` 같은 자리 전 · 후 | 밤은 남색, 낮은 하늘과 창살이 보인다 | ✅ 12-03 — `t3-fix-2-hall.jpg` |
| QA-LVL-197 | main 12-03 | 18 m 테라스 바닥이 돌로 읽히고, 밤에는 어둡다 | ③ 바다 쪽 · 북쪽 낮, 밤 · ② `Grimoire.Base` 테스트(전투 금지 구역은 지붕이 아니다) · `tower_uv_check.py` | 푸른 판이 아니다 · 테스트 통과 · 늘어난 질감 0 | ✅ 12-03 — 자동화 269 통과 · 0(`t3-fix-3-terrace.jpg`). 그늘에는 푸른 기가 조금 남는다 |
| QA-LVL-198 | main 12-03 | 거실 바다 쪽 문 — 낮 · 해질녘 · 밤 | ③ 같은 자리 그림 | 밤하늘이 남색, 낮 · 해질녘은 그대로 | ✅ 12-03 — `t3-fix-4-lounge.jpg` |
| QA-LVL-199 | Q385 | 23 m 기숙사 「나」 안이 맵에 들어가 있고 걷기가 된다 | ② `tower3_apply.py` 로그 · 걷기 검사(`tower3_shots.py` → `Saved/QA/tower3_walk.md`) · ③ `Scripts/QA/play_run.ps1 -Script Scripts/QA/play/dorm_to_hall.txt` | 방 문 넷(135 · 180 · 225 · 0°) · 회랑 고리 통과, 첫 자리에서 원판까지 걸어가 대홀 스승과 말한다 | ✅ 12-04 — 걷기 240 줄 모두 통과(첫 실행의 난간 틈 하나는 QA-LVL-200), 방 문 · 회랑 고리 모두 통과. 걷기 시작 ~ 스승 대화 28.9 초 · F 다섯 번 |
| QA-LVL-200 | 자체 | 9 m 회랑의 원판 틈(빛 다리 자리)으로 떨어지지 않는다 | ③ `Scripts/QA/play_run.ps1 -Script Scripts/QA/play/gallery_door.txt`(원판은 대홀에 있음, 틈 쪽으로 12 초 걷기) | 문에 막혀 회랑에 남는다 | ✅ 12-04 — 자리 (1442, 945), 높이 5798 그대로. 걷기 검사는 이 틈을 난간 검사에서 뺐고(문은 실행 중에만 있다), 뺀 뒤 다시 돌려 240 줄 모두 통과 |
| QA-LVL-201 | 자체 | 기숙사 안 벽이 하얗게 타지 않고, 밤에 창 밖이 어둡다 | ③ `shoot_night.ps1 -ExtraScenes` 로 침대 줄 · 침대 머리 · 문 낮 · 밤 | 벽 · 천장 색이 낮 · 밤 모두 읽히고 밤 창은 남색 | ✅ 12-04 — 처음에는 안쪽 벽이 하얗게 탔다(등이 벽 2 m 앞). 등을 방 가운데로, 긴 방은 둘씩(`t3-s19-5-game.jpg`) |
| QA-LVL-202 | 자체 | 새 기숙사가 성능 예산 안이다 | ② `measure.ps1 -Only Render -TowerOnly -Label tower3-dorm`(다른 언리얼 없음) | 탑 자리 모두 60 fps 이상 · GPU 8 ms 이하 | ✅ 12-04 — 아홉 자리 138 ~ 167 fps, GPU 3.8 ~ 6.0 ms. 기숙사 144.8 fps · 5.85 ms · 드로 콜 879 |
| QA-LVL-203 | Q384 | 먼 안개 시안(지금 · 가 · 나)이 같은 조건에서 견줘졌고, 맵은 그대로다 | ③ `shoot_night.ps1 -ExtraScenes` 로 여섯 장면 × 네 번(지금 · 가 · 나 · 지금 값으로 되돌림), 날씨를 맑음으로 묶음 · ② 장면마다 `Grim.Perf.Sample` · `git status` 에 맵 변경 없음 | 되돌린 칸이 첫 칸과 같다, 바다 끝에 검은 띠가 없다, 성능이 같다 | ✅ 12-04 — 첫 판은 도중에 날씨가 흐려져 안개 값이 덮어써짐(되돌린 칸이 첫 칸보다 뿌얬다) → 날씨를 묶고 다시 찍어 같음. 검은 띠 없음. 그래픽카드 시간 차이 0.05 ms 이하. 맵 저장 없음. [시안](../art/tower-redesign#fog-draft). 먼 자리는 QA-LVL-204 |
| QA-LVL-204 | Q392 | 안개를 옅게 하면 사라지는 거리가 얼마나 드러나는지, 땅 안개를 안 건드리고 해질녘 수평선만 푸는 안(라)이 되는지 | ③ 아홉 자리 + 탑 꼭대기 난간 너머를 지금 · 가 · 나 · 라로(`shoot_night.ps1 -ExtraScenes`, 칸마다 맑음) · 나무 끝 420 m 와 480 m 그림의 차로 튀어나오는 세기 · ② `far_trees_test.py` 로 HLOD 액터 세기 · 먼 나무 성능 | 같은 조건으로 한 장에서 견줘진다, 라의 가까운 땅이 지금과 같다, 맵 저장 없음 | ✅ 12-04 — 라의 가까운 숲 · 언덕 평균 색이 지금과 255 중 1 차이(반반 이어 붙인 그림에 이음새 없음). 라(안개 상한 0.85)는 튀어나오는 세기가 지금과 같고(34) 수평선이 보인다. 가 47 · 나 59. HLOD 액터 0 개. 나무를 1,440 m 까지 그리면 +0.3 ~ 0.8 ms. 안개 낀 날에는 라가 먼 언덕을 비치게 하므로 고르면 코드로 푼다. 밤 · 비는 안 봄. [시안](../art/tower-redesign#fog-draft) |
| QA-LVL-205 | Q392 | 먼 안개 「라」를 넣었다 — 해질녘 수평선이 보이고, 가까운 땅과 비 · 안개 낀 날은 예전 그대로다 | ① `Grimoire.Environment.Weather.FogCap` · ③ 같은 판에서 `Grim.Sky.Set ClearFogMaxOpacity 1` ↔ `0.85` 로 정문 · 봉화 언덕 · 계곡 · 거실 · 탑 꼭대기 · 바닷가를 맑은 낮 · 해질녘 · 밤 · 흐림 · 비 · 안개에 찍어 띠마다 평균 색을 견줌 | 거실 해질녘에 수평선, 화면 아래쪽 절반 색 차 1 이하, 비 · 안개에서 차이 없음 | ✅ 12-04 — 자동화 273 개 통과. 수평선 보임. 아래쪽 절반 최대 차 1.0, 밤 2.7, 비 0.4, 안개 0.6(255 중). 탑 꼭대기에서 낮에 바다 끝이 얇게 짙은 띠(12)로 보이나 그대로 둠. [그림](../art/tower-redesign#fog-draft) |
| QA-LVL-206 | main 12-04 | 탑 가운데 빛기둥이 흰 판자가 아니라 가는 청록빛이고, 원판에 선 사람과 버튼을 가리지 않는다 | ③ `shoot_night.ps1 -ExtraScenes` 로 대홀 · 기숙사 문 · 18 m · 23 m 원판 위를 낮 · 밤에 찍어 옛 재질과 견줌 | 가장자리가 부드럽다, 낮 · 밤 밝기가 같다, 사람이 하얗게 날아가지 않는다 | ✅ 12-04 — 네 자리 모두 낮 · 밤 통과. 9 m 회랑 원판에서는 여전히 하얗다(빛기둥이 아니라 대홀 등불이 그 자리에 있어서, 남은 것에 적음). [그림](../art/tower-redesign#light-beam) |
| QA-LVL-207 | main 12-04 | 9 m 회랑 높이의 원판에 서도 사람이 하얗게 날아가지 않고, 대홀 창 앞에 떠 있는 물건이 없다 | ③ `shoot_night.ps1 -ExtraScenes` 로 대홀 두 자리 · 9 m 원판 위를 낮 · 밤에 찍어 전과 견줌, `measure.ps1 -Only Render -TowerOnly` | 옷 색이 보인다, 대홀 밝기가 전과 같다, 창 앞이 비었다, GPU 7 ms 안 | ✅ 12-04 — 낮 · 밤 통과. 대홀 GPU 5.2 ms · 회랑 5.3 ms, 잰 아홉 자리 모두 6.3 ms 안. [그림](../art/tower-redesign#hall-center-lamps) |
| QA-LVL-208 | main 12-04 | 거실 벽난로 굴뚝이 천장에 빈틈없이 닿고, 밤 화로 · 벽난로 불꽃이 흰색이 아니라 불 색이다 | ③ `shoot_night.ps1 -ExtraScenes` 로 굴뚝 위 · 앞마당 화로 · 벽난로를 낮 · 밤에 찍어 전과 견줌. 양초도 한 장 | 검은 틈이 없다, 불꽃이 주황 · 노랑으로 읽힌다, 양초가 전과 같다 | ✅ 12-04 Claude — 틈 없음, 불꽃은 낮 · 밤 모두 주황 · 노랑, 양초는 전과 같음. 8 장면 통과, 맵 저장 없음 |
| QA-LVL-217 | main 12-09 · BUG-015 | 나무 · 덤불 곁에서 W 를 누르면 멈추지 않고 걷는다(수관이 보이지 않는 벽이 아니다) | ① 자동화 `Grimoire.Environment.Trees.CapsuleOnlyCollision` — 캡슐 나무 메시의 충돌이 줄기 캡슐뿐인지 · ② `Scripts/Environment/tree_collision.py`(읽기만) 보고서 「고칠 것 0」 · ③ `Grim.Play.Run` 각본 `Scripts/QA/play/move_stall_brazier.txt`(첫 다리 + 화로 제단 둘레 네 걸음) · `move_stall_pond.txt`(굴 → 탑 못가 여덟 걸음, `Grim.Terrain.Teleport 9466 -18639` 뒤) | `[Play +초] 제자리` 줄 0, 걸음마다 12 초 안 도착 | ✅ 12-09 Claude — 자동화 통과(캡슐 나무 14 · 그 밖 도형 0, `Grimoire.Environment` 13 개 모두 통과). 고치기 전 메시로 돌리면 14 개 모두 「볼록 1」로 실패해 테스트가 지킨다. 고치기 전 같은 각본: 화로 쪽 (10665, 4384)에서 +31 초부터 끝까지(약 46 초, 12 초 넘김 넷 — 흥미지점 세션 실행 59 · 71 초와 같은 자리) · 못가 (8124, −17009)에서 23 초(넘김 둘). 막은 것은 폴리지 `SM_GrimOak_Mid3` 인스턴스 2(줄기에서 6 m) · `SM_GrimOak_Small1` 인스턴스 7(3 m)의 볼록 덩이 아랫면(법선 z −0.71, 머리 높이 +50 cm 쓸기가 겹침). 고친 뒤: 제자리 0 — 화로 첫 걸음 2.5 초, 못가 여덟 걸음 각 2.5~3 초 |
| QA-LVL-224 | main 12-10 | 캡슐 없는 첫 표본 나무 `SM_GrimOak_A/B/C`(볼록 덩이만)가 맵에서 쓰이지 않는다 — 쓰이면 수관 벽(BUG-015)이 다시 난다 | ② `Scripts/Environment/tree_collision.py`(읽기만) 보고서 `Saved/TreeCollision/report.txt` 의 「쓰는 곳」 줄 — 에셋 레지스트리 참조를 4 단계까지 거슬러 올라감(맵 · 외부 액터 · 폴리지 타입 · 블루프린트) | A/B/C 쓰는 곳 0, 고칠 것 0 | ✅ 12-10 Claude — A · B · C 모두 쓰는 곳 0(안 쓰임). 열매 `SM_GrimApple<n>_Fruit` 는 `L_OpenBeta` 외부 액터(사과나무)가 바로 쓴다(충돌 없이 놓임). 고칠 것 0. 지우기는 메인 질문 |
| QA-LVL-225 | main 12-10 | 젬냥 이름 창이 떠 있으면 각본(`Grim.Play.Run`)도 사람처럼 창부터 닫고 걷는다 — 사람의 키는 창의 글 칸으로 가니 각본이 창을 지나쳐 걷지 않는다 | ① 자동화 `Grimoire.Core.Playtest.NameWindowGate` · ③ `Grim.Play.Run` 각본 `Scripts/QA/play/name_window_later.txt`(창 그림 → 걷기 → 그림 → `quit`) · `name_window_name.txt`(`name 별이` → 걷기), `Grim.Play.Trace 1` | 창이 떠 있는 그림, 걷기 전 로그 「젬냥 이름 창이 떠 있다 — 사람처럼 「나중에」」 · 「젬냥 이름 창 — 나중에」, 걷는 동안 포커스 SViewport · 뷰포트 입력무시 0. `name` 각본은 「「별이」 정함」 뒤 안내 글이 「별이 쓰다듬기」. 두 실행 모두 `quit` 로 게임이 스스로 닫힌다 | ✅ 12-10 Claude — 자동화 통과. 두 각본 모두 기대대로(창 열림 → 닫힘 → 15 m 를 4 초에 걸음, 진단 줄 4 개 모두 입력무시 0). 그림 `Saved/MoveStall/name_window_open.png` · `_after.png`(커밋 안 함). 게임 버그 아님: 창은 입력을 UI 로 돌리는 설계(Q356)라 사람은 단추 · Enter 로 닫고 움직인다. 12-09 각본은 `PlayerController::InputKey` 로 키를 넣어 창을 지나쳐 걸었다 |
| QA-LVL-226 | Claude 12-10 | 첫 표본 나무 `SM_GrimOak_A/B/C` 그림체 판정(Q458)과 지우기 — 어울리면 남기고 충돌을 캡슐로, 안 어울리면 지우고 참조 0 | ① 블렌더 `art/tools/blender_tree_lineup.py` — 원본 GLB 를 지금 나무 14 종과 같은 해 · 거리로(한 줄 · 짝 근접 · 섞은 숲 · 뜬 잎 표시), 콘셉트 참나무와 나란히 여덟 키워드 점수. ② 지우기 `Scripts/Environment/drop_oak_samples.py`(`GRIM_DROP_OAK=1`, 헤드리스) 보고서 `Saved/TreeCollision/drop_oak_samples.txt` · 뒤이어 `tree_collision.py`(읽기만) 보고서. ③ `git grep SM_GrimOak_A` 등으로 스크립트 · 설정에 이름이 남았는지 | 판정 그림 두 장 · 점수표가 [미술 톤 2차](../art/art-tone-pass2#첫-표본-나무-판정)에 있다. 지우면: 지우기 전 참조 0, 지운 뒤 레지스트리 · 디스크에 없음 · 참조 0, `tree_collision.py` 보고서에 A/B/C 줄 없음 · 캡슐 없음은 열매만. 스크립트에 이름이 남은 곳은 기록 주석뿐 | ✅ 12-10 Claude(판정 · 지우기) — 그림 두 장 · 점수표(고품질 모델링 ✗ — 잎 면이 껍질에서 1 m 넘게 뜸 A 43 % · B 25 % · C 9 %, 지금 14 종 0 %). 메인이 그림을 보고 「지움」 동의. 메모리 3 ~ 7 GB 라 문지기 차례가 안 와 레지스트리 참조 0(QA-LVL-224) 근거로 `git rm`. 지운 뒤 `Content/` 의 `.uasset` · `.umap` 전체에서 `SM_GrimOak_A/B/C` 이름 0 곳(같은 검색이 열매 `SM_GrimApple1_Fruit` → `L_OpenBeta` 외부 액터 2 · `Mid3` → 폴리지 타입 · 외부 액터를 찾아 방법 확인). 스크립트에 남은 이름은 기록 주석과 멈춘 `oak_samples.py` 뿐. ✅ 12-10 Claude(언리얼 다시 열기, 문지기 차례 18:31) — `drop_oak_samples.py`: A/B/C 레지스트리 없음 · 디스크 없음 · 참조 0. `tree_collision.py`: 고칠 것 0, 캡슐 없음은 열매 셋뿐(A/B/C 줄 없음). 두 커맨드릿 모두 `Success - 0 error(s), 0 warning(s)` · 리디렉터 고침 0 |
| QA-LVL-175 | main 12-03 | 기단 겉돌 · 새 마스터 재질 뒤 성능 | ① `measure.ps1 -Only Render -TowerOnly` | GPU 7 ms · 드로 콜 2,000 안 | ✅ 12-03 — 정문 바깥 7.3 ms(138 fps) · GPU 5.8 ms · 드로 콜 1,465, 나머지 여덟 자리 GPU 5.3 ms 밑 | — |
| QA-LVL-148 | 성능 어림 | 둘째 판 세모 · 재질 수 | ② GLB 세모 수(블렌더) · 메시 재질 슬롯 · 데칼 수 | 1판 대비 늘어남을 적고, 2b 로 옮길 때 줄일 곳을 적는다 | ✅ 12-02 — 조각 34,712 → 45,154(+30 %, 유리 7,032 → 116), 재질 4 → 8 + 데칼 재질 2(데칼 8 개). 줄일 곳: 담쟁이 9,776 → 카드 | [2a 둘째 판](../art/tower-redesign#build-2a-v2) |
| QA-LVL-150 | 사용자 12-02 · Q368 다 | 정문으로 들어선 첫 장면 — 문턱 단 위 눈높이에서 마법진 · 빛기둥 · 큰 창이 한눈에, 올려다보면 천장 · 둥근 구멍 · 우물 | ③ `tower3_shots.py` `int_entry_eye` · `int_entry_eye_up`(1.7 m · 화각 90) | 기둥이 문 축 · 큰 창을 가리지 않는다, 위가 트였다 | ✅ 12-02 — 기둥 열(사이 가운데 = 문 · 큰 창). 첫 판(기둥 열둘 · 폭 2 m)은 가렸고 255° 창 앞에 기둥, 중이층 바닥이 문턱 단을 덮었다 → 고침. 정문 위 회랑 길(1.7 m)은 위를 가로지른다(다리) | `t3-da-entry.jpg` |
| QA-LVL-151 | main 12-02 | 다 안 뼈대 걷기 · 난간(새 문턱 단 · 정문 계단 18 단 · 9 m 공중 다리 · 바깥벽 회랑 · 18 m 거실 발코니 · 망루 · 테라스) | ① `check_tower3_walk.py`(편집기 창 — 캡슐 쓸기 · 바닥 · 디딤 · 경사 · 난간 선 쏘기) | 길 · 난간 모두 PASS | ✅ 12-02 — 길 84 · 난간 32 모두 PASS. 첫 판 실패 셋(테라스 문 290° 가 계단 끝 구멍 위 · 지하 1층 길이 넓은 계단 난간에 닿음 · 거실 우물 둘레 → 둥근 구멍)을 고침 | `Saved/QA/tower3_walk.md` |
| QA-LVL-152 | 사용자 12-02 | 다 안 뼈대 메시 UV 늘어남 없음 · 옆면 근접 | ② `tower_uv_check.py` 로 `art/env/tower3-kit` · ③ 체커 근접(기둥 · 공중 다리 밑 · 문턱 단 계단 · 대홀 계단 · 큰 창 안쪽 · 정문 계단 · 비탈) | 넘은 면 0, 동그라미가 둥글다 | ✅ 12-02 — 18 메시 넘은 면 0 · 밀도 넘은 면 0, 동그라미 둥긂 | `t3-da-sides.jpg` |
| QA-LVL-153 | main 12-02 | 원화와 같은 각도 견줌(정문 계단 위 · 홀 가운데에서 올려다봄 · 중이층에서 내려다봄 · 외관 A) · 천장 14 / 18 / 22 m 안 | ③ 나란히 | 구조(문턱 단 → 계단 · 큰 창 셋 · 기둥 아치 · 회랑 · 열린 천장)가 원화와 같은 자리에 있다 | ✅ 12-02 — 같은 자리. 원화는 기둥이 바깥벽(창 사이)에 서고 위 회랑이 홀을 두른다 — 뼈대는 몸을 받치는 안쪽 기둥 고리. 꾸밈 · 조명 · 맑은 유리는 다음 단계 | `t3-da-concept.jpg` · `t3-hall-options.jpg` |
| QA-LVL-154 | main 12-02 | 탑 둘레 꾸밈 물림 · 계단참 문 | ② `tower3_apply.py` 로그 · json · ③ 정문 계단 · 앞뜰 그림 · 원판 계단참 문 | 비탈 Ø54 · 정문 계단 18 단과 겹치지 않는다, 다시 돌려도 두 번 밀리지 않는다, 계단참 문이 원판 없을 때 보인다 | ✅ 12-02 — 77 개를 6 m 물림(두 번 돌려 같은 77), `tower3_surround_moved.json`. 계단참 문 메시를 원판에 넣음(빌드 · 배치 · 걷기 통과). 게임에서 열고 닫힘은 3 단계에서 본다 | `t3-da-exterior.jpg` |

## 탑 문턱 묶음 — 흥미지점 넷 블록아웃 (2026-12-09)

설계 · 진행: [탑 문턱 묶음](../dev/tower-poi). 배치 `Scripts/LevelDesign/run_place.ps1`(→ `tower_poi_place.py`, 결과 `Saved/TowerPoi/report.json`).

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-LVL-209 | R16 | 배치가 튜토리얼 · 길을 막지 않음 | ② `run_place.ps1` 로그 · `report.json` 의 `checks` | 튜토리얼 표지 둘레 · 가르침 띠 2 m · 길 가장자리 1 m 안 FAIL 0 | ✅ 2026-12-09 | 놓음 48 · 숨김 33 · FAIL 0(튜토리얼 표지 5 · 가르침 띠 소품 3 과 대 봄). 1차는 저장 전 멈춤(땅 레이가 먼저 놓은 화로에 막힘 · 상자 붙이기 API) → 7dd4f0f36 로 고침 |
| QA-LVL-210 | — | 다시 돌려도 겹치지 않음 · 되돌리기 | ② 두 번 돌린 뒤 `TowerPoi` 액터 수 · `-Revert` 뒤 0 이고 숨긴 그레이박스 블록이 다시 보임 | 두 번째도 같은 수, 되돌리면 0 | ✅ 2026-12-09 | 두 번째: 걷음 48 · 놓음 48 · 숨김 33 · FAIL 0(git: 액터 파일 48 지움 · 48 새로, 숨긴 33 은 그대로). `-Revert`: 걷음 48 · 되돌림 33 → 커밋 상태 대비 액터 48 지움 · 그레이박스 33 다시 보임. `__ExternalObjects__` 13 파일은 되돌려도 남는다(지우지 않음 — 다음 정리 때 볼 것). 확인 뒤 git 으로 커밋 상태(배치)로 되돌림 |
| QA-LVL-211 | R16 | 1 화로 제단 — 불 셋이면 상자가 솟음 | ③ 게임: 화로 · 등잔 둘에 불 마법 → 돌 받침이 3초에 걸쳐 솟고 상자가 땅 위 40 cm. 등잔 하나만 꺼진 채면 안 솟음. 솟기 전에는 받침 위에서 F 가 안 뜬다 | 셋이 함께 탈 때만 솟고, 열면 처음 따뜻함 물약 1 · 솔 15, 같은 날 다시 열면 「비어 있다」 | ✅ 2026-12-10 | 12-10 제단만 도는 각본(`play/tower_poi_brazier.txt`, 선돌 틈 길): 불 셋이 모두 대상(화로 · 보이는 등잔 · 숨은 등잔)에 맞음 → 돌 받침이 상자를 싣고 솟음(그림 `Saved/TowerPoi/brazier1/play/13_pillar_risen.png`) → F 「상자 열기」 → 따뜻함 물약 1 · 솔 15(로그 `상자 TowerYard_Brazier … 엶`). 61 초, 막힘 0. 등잔 하나만 켠 경우 · 같은 날 다시 열기는 이번 각본에 없음. 2 · 3차는 나무 수관 벽(BUG-015), 4차는 각본 선 자리가 선돌 뒤라 못 풂. 메모리 4.7 GB(사용자 허락, 문턱 4) |
| QA-LVL-212 | R16 | 2 돌무더기 — 모닥불 · 지도 쪽 · 항아리 | ③ 게임: 모닥불에 불 → 탐 · 곁에서 따뜻해짐, 지도 쪽 F → 도감 「길손의 지도 조각」, 항아리 기본 공격 → 깨짐 | 셋 모두 반응 | ✅ 12-11(뒤 판) | 모닥불 ✅ 두 번 다 탐(플라미스 락온). 지도 쪽 ❌ 2 · 3차 F 안내가 안 떴다 — `D21_Page` 는 센 바람에 2.5~6 m 날려 가는 소품이라 놓은 자리에 없었다(1차는 주움 · 도감 「길손의 지도 조각」). 항아리 — 3차는 8 m 밖에서 쳐 시험 못 함 → 8차 이후 돌무더기 ✅, 15차(QA-LVL-231)까지 모닥불 · 지도 쪽 · 항아리 막힘 없이 됨 |
| QA-LVL-213 | R16 | 3 약초 밭 — 채집 · 꽃 | ③ 게임: 마나초 · 허브 F → 가방, 목마른 들꽃에 물 → 핌 · 꽃잎 | 채집점 10 · 꽃 셋 반응 | ✅ 12-11(뒤 판) | 목마른 꽃 물 ✅ 2차 2/3 · 3차 1/3(들꽃잎 2) — 나머지는 락온 대상 없음(조준). 채집 F ❌ 셀 가운데 1.5 m 에서는 안내가 없고 채집점은 둘레 3 m 쯤에 흩어져 있다(젬냥이 「저기. 냄새 나.」로 가리킴, 다른 자리에서 「[F] 줍기 — 마나초」). 1차는 F 로 마나초를 뽑음 → 15차(QA-LVL-231): 캐기 · 덤불 셋에 물 · 셋 다 핌 |
| QA-LVL-214 | R16 | 4 굴 — 마른 풀 · 재칼로프 | ③ 게임: 굴 어귀 마른 풀에 불 → 타고 번짐, 보상. `Grim.Creature.Eco` 에 `OpenBeta_Jackalope_TowerBurrow` 구역, 굴 곁에 재칼로프 | 셋 모두 탐 · 재칼로프 1~3 이 굴 둘레 10 m 안에 펼쳐짐(땅에 섬) | ✅ 2026-12-09(2 · 3차) | 마른 풀 셋 모두 탐(두 번 다) · 보상 재 · 돌. 서버 로그 「런타임 서식 구역 OpenBeta_Jackalope_TowerBurrow — Jackalope 상한 3 (8600, -19400)」, 3차에 굴 곁에서 재칼로프 셋이 나타남(수 둘 · 암 하나). 그림 `Saved/TowerPoi/run3` 41 |
| QA-LVL-215 | — | 탑이 늘 보임 · 그릴 것 | ② `check_tower_sightlines.py` · `measure.ps1 -Only Render -Tower`(앞마당 자리) | 이 묶음 가림 0, 드로 콜 2,000 · GPU 7 ms 안 | ✅ Claude 12-11(17b) | 가림: `check_tower_sightlines.py`(commandlet, 15차 배치 뒤) 검사 26 — PASS. 15차 영상에서도 약초 밭 · 돌아오기 길에서 탑이 보임(30 · 50). 이 검사는 탑 둘레 꾸밈 · 나무 · 키 큰 폴리지만 보며, 흥미지점 소품은 낮다(돌기둥 3.9 m 가 가장 높음). 렌더 예산(드로 콜 · GPU): `measure.ps1` 이 Unreal 문지기(`unreal_gate.ps1`)를 거치지 않아 이 세션에서 돌리지 않음 — 다음 성능 세션 몫 → 17b(둘레 꾸밈 · 돌계단 뒤, main 합친 빌드): 가림 `check_tower_sightlines.py` 검사 29 — PASS. 렌더 `measure.ps1 -Only Render -TowerOnly`(1080p, 에디터 바이너리): 정문 드로 콜 1,410 · GPU 5.87 ms · 앞마당 727 · GPU 4.56 ms · 탑 입구 614 · 홀 538 — 2,000 · 7 ms 안(15차 정문 1,283, 꾸밈 폴리지는 HISM 타입 × 셀이라 +127). `Saved/Perf/yard_dressed17/` |
| QA-LVL-216 | — | 재미 판정 — Claude 판정 · 사용자는 영상(12-10 사용자 「ㅇㅇ 영상으로 일단 보고해줘.」) | ③ 1인 키 입력 한 바퀴(탑 문 출발) 영상 · 로그 · 측정표로 QA-LVL-218~223 을 흥미지점마다 ✅ / △ / ❌ 과 까닭으로 매긴다. 고칠 것은 이 묶음 범위에서 고치고 다시 돈다. 영상 `C:\Dev\Grimoire-local\playtest\<날짜>\`(24 MiB 이하) | 218~223 이 모두 ✅ 또는 까닭 있는 △, 판정표 · 고친 것 · 다시 돈 결과가 이 표와 `docs/dev/tower-poi.md` 에 있다. 사용자는 영상을 본다 | ✅ Claude 12-10(7차) | 7차(12-10, 문 알림 · F 우선순위 고친 빌드) 한 바퀴 8분 44초 — 1 제단 1분 51초 · 2 돌무더기 59초(+항아리 6초) · 3 약초 밭 1분 27초 · 4 굴 1분 16초 · 돌아오기 2분 38초, 막힘 2(제단 받침 옆 상자 · 돌무더기 뒤 큰길). 불 셋 · 받침 솟음 · 빛 터짐 · 상자 엶, 꽃 셋 핌, 굴 마른 풀 셋 탐, 넷 다 지도 발견. 판정(218~223 흥미지점별): **1 제단 ✅ · 2 돌무더기 ✅(눈에 띄기 △) · 3 약초 밭 △ · 4 굴 △** — 3 · 4 는 결과(꽃 꽃잎 · 돌 · 재)가 작고 표지가 회색 덩이라 다음 손질 몫. 영상 `C:\Dev\Grimoire-local\playtest\2026-12-10\tower_poi_tour7_part1~8.mp4`(조각 8, 각 17 ~ 22 MiB, 출발 ~ 굴 끝 · 640×360 20 fps). 판정표 [탑 문턱](../dev/tower-poi#fun) |
| QA-LVL-218 | Q440 | 재미 — 탑 둘레에서 다음 흥미지점이 눈에 띈다 | ③ 한 바퀴 영상에서 앞 흥미지점(또는 탑 앞마당)을 떠나는 순간의 화면 — 다음 흥미지점의 표지(선돌 · 연기 · 빛 · 꽃 색 · 굴 둔덕)가 화면 안에 있는가, 지도 발견 줄(`LogGrimMap`)이 걸어 들어가기 전에 뜨는가 | 넷 모두 떠나는 자리에서 다음 것의 실루엣이나 표지가 보인다(가까이 가야만 보이면 △) | ✅ Claude 12-11(17차) | 1 ✅ 길에서 등잔 뒤로 선돌이 나무 사이에 보임(10) · 4 ✅ 언덕 위 굴 둔덕이 보임(40, 회색 덩이) · 2 △ 큰길에서 돌무더기가 낮아 잘 안 보임(20 — 연기 · 깃발 같은 높은 표지 필요) · 3 △ 둘레길에서 탑은 보이나 약초 밭은 안 보임(30). 지도 발견 줄은 넷 다 걸어 들어가기 전 → 15차 다시 봄: 1 ✅ · 2 ✅(큰길에서 돌무더기 붉은 깃발이 보임, 20) · 4 ✅(골짜기의 짙은 흙 둔덕 셋, 40) · 3 **△ 그대로**(둘레길에서 약초 밭이 안 보임, 30 — 시든 덤불 · 마나초가 낮다. 높은 표지(멀리서 보이는 보랏빛 꽃 한 무더기 · 나비 무리 등)가 손질 몫). 지도 발견 줄은 넷 다 걸어 들어가기 전 → 17차(둘레 꾸밈 뒤, [tower-poi 「둘레 꾸밈」](../dev/tower-poi#dress)): 3 ✅ — 둘레길에서 밭 뒤 분홍 꽃나무가 들판 노랑 · 흰 꽃 위로 보이고(30), 돌무더기 갈림길에 작은 돌탑 · 보랏빛 마나꽃 길잡이(24), 3 → 4 는 옅은 흔적 길 · 25 m 마다 돌 무더기(35). 1 · 2 · 4 ✅ 그대로 — 넷 모두 ✅ |
| QA-LVL-219 | Q440 | 재미 — 흥미지점마다 할 일이 1분 안에 읽힌다 | ③ 영상 · 로그 — 처음 보인 때부터 첫 상호작용(불 · 물 · F)까지 걸린 시간, 그 사이 화면에 할 일을 알리는 것(꺼진 화로 · 목마른 꽃 · 마른 풀 · 반짝임 · 안내 글) | 넷 모두 다가서서 60 초 안에 할 일이 화면에서 읽힌다. 젬냥 · 안내 글 없이도 | ✅ Claude 12-10 | 1 꺼진 화로 + 보이는 등잔 → 불 셋, 숨은 등잔은 선돌 뒤 빛으로 찾음(각본 기준 불 셋 1분 안) · 2 꺼진 모닥불 · 3 목마른 꽃(시든 모양) · 4 마른 풀 — 넷 다 다가서서 첫 동작까지 60 초 안. 사람 실험 없음(각본이 답을 안다) — 숨은 등잔 찾기만 사람 시간이 더 걸릴 수 있음 |
| QA-LVL-220 | Q440 | 재미 — 보상이 수고에 맞다 | ③ 로그의 보상 줄(`보상 …`, 상자 · 도감) — 걸린 시간 · 주문 수 대비 받은 것. 기준: 탑 둘레(0~300 m)는 첫 가르침 몫(`docs/dev/level-design.md` 5 절 크기별 표) | 퍼즐(1)은 상자(물약 · 솔)로 가장 크고, 2 · 3 · 4 는 작은 재료 · 도감. 수고에 비해 없거나 지나친 곳이 없다(잠정 보상 — Q452 다) | ✅ Claude 12-11(15차) | 1 ✅ 상자(따뜻함 물약 + 15 솔) — 퍼즐 수고에 맞음 · 2 ✅ 지도 쪽지(다음 곳을 알려 줌) · 3 △ 꽃잎 1 · 2 · 2(물 세 번에 작은 재료) · 4 △ 돌 1 · 재 · 돌 1 — 굴에 불을 놨는데 재칼로프 반응이 없다(생물 결과 빠짐). 3 · 4 는 결과를 키우는 손질 몫(도감 한 줄 · 생물 튀어나옴) → 15차: 1 상자 ✅ · 2 지도 쪽지 ✅ · 3 ✅ 마나초 2 + 덤불마다 꽃잎 2 · 마나초 씨앗 1(셋이면 꽃잎 6 · 씨앗 3) + 핀 보랏빛 덤불 · 나비 · 4 ✅ 마른 풀마다 재칼로프가 굴에서 튀어나옴(셋) + 재 · 돌 — 굴의 결과가 생물로 읽힘 → 17차: 보상은 바꾸지 않음(컨셉 · 놀이 그대로 꾸밈만) — 판정 그대로. 곳 사이 작은 발견(D01 바람솜꽃 · D29 떠 있는 돌 · D16 나비)은 흥미지점 보상과 겹치지 않는 덤 |
| QA-LVL-221 | Q440 | 재미 — 흥미지점끼리 같은 꼴이 반복되지 않는다 | ② 설계 · 로그 — 흥미지점마다 쓴 동사(불 · 물 · F · 공격)와 결과(솟음 · 탐 · 핌 · 생물)를 나란히 놓는다 | 넷의 「동사 + 결과」 짝이 다 다르다. 같은 동사(불)는 결과가 달라야 한다(1 솟음 · 2 따뜻함 · 4 생물) | ✅ Claude 12-10 | 1 불 → 솟음 · 상자 / 2 불 → 따뜻함 · 쪽지 / 3 물 → 핌 / 4 불 → 탐 — 동사 · 결과 짝이 다 다름. 불이 셋이라 4 는 생물 결과가 들어가야 더 갈림(220 과 같은 손질) |
| QA-LVL-222 | Q440 | 재미 — 퍼즐이 「풀었다」는 순간을 준다 | ③ 영상 — 화로 제단 불 셋째가 붙은 뒤 5 초 안의 화면(받침이 솟음 · 빛 · 소리 줄 · 상자 F 안내) | 받침이 눈에 띄게 솟고(3 초) 상자가 땅 위로 나온다 — 그림 한 장으로 「무언가 열렸다」가 읽힌다 | ✅ Claude 12-10(고친 뒤) | 셋째 불 → 3 초 받침 솟음 → 다 솟으면 상자 위 빛 터짐 · 따뜻한 빛 1.5 초(문 알림 `ON_FULLY_OPEN`) → 상자 F. 고친 것 둘: ① 알림 자리(문 액터는 땅속 기둥 가운데 → 오프셋) ② **F 가 상자 대신 곁의 젬냥을 쓰다듬던 것** — F 안내 우선순위(QA-GEM-014): 받침 둘레 탐침 네 쪽 × 2 · 1.5 m 에서 고치기 전 「상자 열기」 5 · 젬냥 3 → 고친 뒤 상자 6 · 젬냥 1 · 없음 1(동쪽 두 자리는 받침 옆 블록 상자에 막혀 2.5 m 밖에 섬 — 남은 것) |
| QA-LVL-223 | Q440 | 재미 — 한 바퀴에서 지루하게 걷는 구간이 길지 않다 | ③ `tour_measure.py` 측정표 — 흥미지점 사이 걷기 구간의 시간, 그 사이 화면에 볼 것(꾸밈 · 생물 · 탑) | 흥미지점 사이 걷기가 90 초를 넘지 않거나, 넘는 구간에 볼 것이 있다. 막힘(각본 맴돎) 시간은 빼고 잰다 | ✅ Claude 12-11(17차) | 흥미지점 사이: 탑 → 1 약 43 초 · 1 → 2 31 초 · 2 → 3 약 86 초(막힘 12 초 빼면 74 초) · 3 → 4 59 초 — 모두 90 초 안. 돌아오기 2분 38초는 길지만 탑이 내내 보임(볼 것은 있음). 돌아오기 길에 작은 것(새 · 꽃 무더기) 하나가 있으면 좋음 → 15차(`tour_measure.py`, 막힘 0, 한 바퀴 8분 17초): 걷기 탑 → 1 16 초 · 1 → 2 24 초 · 2 → 3 39 초 · 3 → 4 33 초 — 모두 90 초 안(손질로 짧아짐). 돌아오기 2분 18초는 넘지만 탑이 내내 보임(기준의 「볼 것이 있다」). 돌아오기 길의 작은 볼거리는 덤 몫 → 17차(둘레 꾸밈 · 돌계단 뒤, `tour_measure.py`, 막힘 0, 한 바퀴 8분 52초 — 정문 계단 오르내리기 28 초 포함): 걷기 탑 → 1 16 초 · 1 → 2 18 초 · 2 → 3 44 초 · 3 → 4 34 초 — 모두 90 초 안. 돌아오기 2분 17초(탑이 내내 보임). 곳 사이에 볼 것(바람솜꽃 · 떠 있는 돌 둘 · 나비 · 흔적 길 · 쓰러진 나무 쉼터 · 레이 선돌)을 더함 |
| QA-LVL-227 | R16 | 탑 문턱 다시 지은 자리에 옛 탑 아트(그릇 · 돌무더기)와 그 숨은 충돌이 남지 않는다 · 다시 돌려도 안 생긴다 | ② `Scripts/LevelDesign/tower_art_orphans.py`(읽기만 표 → `GRIM_ORPHANS_APPLY=1` 지움) · `tower_art_orphans_verify.py`(`tower_art_dress.py` · `tutorial_props_dress.py` 를 `GRIM_DRESS_NOSAVE=1` 로 돌린 뒤 다시 훑기) ③ 같은 고정 카메라 앞 · 뒤 그림(`play/orphan_views_*.txt`) ③ 상자 탐침(`play/tower_poi_chest_probe.txt`) | 숨은 상자마다 덮는 메시가 있음 — 다시 지은 두 POI 의 짝 넷만 지움, 두 스크립트가 「건너뜀」 · 옛 것 0, 지운 자리에 구멍 · 뜬 소품 없음, 받침 둘레 여덟 자리 모두 「[F] 상자 열기」 | ✅ Claude 12-10 — 숨은 상자 19 중 17 덮는 메시 있음(통 · 석등 · 구슬등 · 우물 · 헛간), 지움 `TA_Block_Poi_Yard_Brazier` · `TA_Block_Poi_Yard_Cairn` · `TA_Tower_Brazier_00` · `TA_Tower_Cairn_00`(외부 액터 파일 넷). 확인 두 판 모두 옛 것 0. 앞마당 그림에서 선돌 뒤 옛 그릇만 사라지고 풀밭 그대로. 탐침 여덟 자리 상자(고치기 전 6 · 젬냥 1 · 없음 1) | `Saved/TowerPoi/tower_art_orphans.md` · `orphans/` · `probe_orphans.log` · [탑 문턱](../dev/tower-poi#orphans) |
| QA-LVL-228 | R16 | 탑 문턱 8차 — 손질 뒤 7차 △ 셋(돌무더기 보임 · 약초 밭 보상 · 굴 결과)이 ✅ 가 되었나 | `make_tour.py` → `run_tour.ps1 -Video`(처음 `name later`), 그림 `Saved/TowerPoi/run8/play/` · 로그 `run8/tour.log` · `tour_measure.py` | 큰길에서 표지 돌 · 깃대가 보임, 핀 꽃이 화면에서 읽히고 덤(마나초 씨앗), 마른 풀이 타면 재칼로프가 튀어나와 달아나는 것이 보임, 퍼즐 끝까지, 막힘 0 | ✅ 12-11(뒤 판) | 8분 26초 · 막힘 0. 돌무더기 **✅**(깃발 천은 역광에 검음). 약초 밭 △ — 씨앗 덤 2 는 되나 핀 꽃이 작아 바뀜이 안 읽히고 둘째 물이 볼퍼팅어로 감(셋 중 둘). 굴 △ — 재칼로프 셋 나옴(로그)이나 둔덕에 가려 영상에 안 잡힘. 제단 퍼즐 끝까지 · 상자 엶. 영상 `tower_poi_tour8*.mp4` — [8차](../dev/tower-poi#fun8) → 남은 약초 밭 · 굴 △ 는 15차(QA-LVL-231)에서 ✅ |
| QA-LVL-229 | R16 | 탑 문턱 9차 — 메인 그림 검토 다섯(깔개 크기 · 굴 둔덕 · 받침 색 · 깃발 · 꽃 피기) 뒤 약초 밭 · 굴 △ 가 ✅ 가 되었나 | `run_place.ps1` → `make_tour.py` → `run_tour.ps1 -Video -Extra "0\|Grim.Targeting.LogChoice 1"`, 그림 `Saved/TowerPoi/run9/` · 영상 프레임 | 깔개가 사람 크기, 둔덕이 낮은 흙 · 구멍이 박힘, 받침이 선돌 색, 깃발이 붉게 읽힘, 물 셋이 다 꽃에, 핀 것이 화면에서 읽힘, 재칼로프가 플레이어 쪽에 나와 멈칫 · 달아남, 막힘 0 | ✅ 12-11(뒤 판) | 8분 22초 · 막힘 0. 깔개 · 받침 · 깃발 ✅. 물 셋 다 꽃(8차 둘) · 마나초 씨앗 셋 · 나비, 그러나 핀 덤불이 무릎 아래라 작음 → 약초 밭 △. 재칼로프 셋, 첫 굴에서 플레이어를 보고 1 초 멈칫 → 둔덕 넘어 달아남(6846~6890 장, 기절 표시 없음) → 굴 ✅. 그림 42 · 43 은 각본 대기(벽시계 15 초)가 길어 놓침 — 게임 시간 8 초로 고침. [9차](../dev/tower-poi#fun9) → 약초 밭(덤불 크기 · 셋 다 피기) · 굴 둔덕은 15차(QA-LVL-230 · 231)에서 ✅ |
| QA-LVL-230 | R16 | 탑 문턱 10~13차 — 핀 꽃이 들판에서 읽히나(보랏빛 · 허리 높이 · 한자리), 굴 둔덕이 흙 둔덕 · 굴 어귀로 읽히나 | `run_place.ps1` → `make_tour.py` → `run_tour.ps1 -Video -Extra "0\|Grim.Targeting.LogChoice 1"`, 그림 `Saved/TowerPoi/run10~13/play/` | 핀 덤불이 들판 꽃과 다른 색 · 허리 높이, 물 셋이 다 덤불에, 둔덕이 짙은 흙 · 다가오는 길에서 검은 어귀가 보임, 재칼로프가 어귀에서 나옴, 막힘 0 | △ Claude 12-11 | 막힘 0 · 재칼로프 셋(네 판 모두). 보랏빛 허리 높이 덤불은 튐 ✅. 물은 10 · 13차 하나, 11 · 12차 0 — 각본 겨눔(폰 기준 · 서는 자리)과 게임 버그(고른 마법 기준 반응 — 숫자 키 시전은 고른 마법을 안 바꿈)에 막힘 → 다음 커밋. 둔덕: 11차에서 짙은 흙 · 어귀 보임, 앞턱이 토관 끝처럼 튀어나옴(메인 △+). 13차 넓은 앞 비탈 · 흙 턱에서는 구멍이 묻힘. [10~13차](../dev/tower-poi#fun10) |
| QA-LVL-231 | R16 | 탑 문턱 14~15차 — 굴 입이 길에서 보이나(튀어나온 덩이 없이), 불이 골라진 채 바로 물을 눌러 덤불 셋이 다 피나 | `run_place.ps1` → `make_tour.py` → `run_tour.ps1 -Video -Extra "0\|Grim.Targeting.LogChoice 1"`, 그림 `Saved/TowerPoi/run14~15/play/` | 세 둔덕의 검은 굴 입이 다가오는 길에서 보임, 통 · 덩이 없음, 물 셋이 덤불 셋에 하나씩(로그 `시전 대상(DA_Spell_WaterJet)` · `보상 ManagrassSeed` 셋), 재칼로프 셋, 막힘 0 | ✅ Claude 12-11 | 14차: 굴 입 ✅, 꽃은 물 셋이 핀 앞 덤불에 — 세모 배치에서 앞 덤불 맞는 상자가 뒤 덤불로 가는 시야 선을 막음. 15차(덤불 옆으로 한 줄 1.6 m): 물 셋 → 덤불 셋, 셋 다 핌, 시전 순간 매번 조준한 덤불 8 ~ 9° · 보임. 재칼로프 셋, 막힘 0. [14~15차](../dev/tower-poi#fun14) |
| QA-LVL-232 | 사용자 12-11 | 탑 정문 앞 원판(옛 마당판 `TA_Tower_Court_00`) 위에서 발이 돌 위에 선다(15차 영상의 엉덩이까지 묻힘) | ② `Scripts/QA/check_yard_floor.py`(메시 삼각형 — 보이는 면 − 밟는 면, 50 cm 칸, 표 `Saved/QA/yard_floor_<태그>.md`) · ③ `shoot_night.ps1 -ExtraScenes` 같은 자리(`Grim.Perf.Goto … 0 <발 높이 Z>`) | 원판 > 25 cm 묻힘 0 · 그림에서 발이 돌 위 | ✅ 12-11 — 원판 충돌 없음(NoCollision)이 까닭, 원판 북쪽 절반이 땅 골(최대 −91 cm) 위에 떠 있었다. 고치기 전 평균 16 · 최대 101 cm · > 25 cm 249 칸 → 뒤 평균 −0.3 · 최대 3.6 · 0 칸. 숨긴 걷기 충돌 사본 `YardFix_*`(`Scripts/LevelDesign/yard_floor_fix.py`, 원본 메시 · 액터 그대로). 그림 `Saved/TowerPoi/yard_before` · `yard_after2`. 둘러보기 막힘 0 은 16차 둘러보기로 |
| QA-LVL-233 | main 12-11 | 정문 계단에서 발이 디딤판에 묻히지 않는다 · 정문 → 대홀 걷기는 그대로 | ② 같은 검사 · `tower3_shots.py`(`GRIM_SHOT_ONLY` 에 없는 이름 — 걷기 검사만) · ③ 같은 자리 그림 셋 | 단 가운데 어긋남 ±10 cm 안, 걷기 240 줄 전과 같음 | ✅ 12-11 — 탑 충돌의 계단 경사판이 디딤판 밑 0 ~ 21 cm(평균 7)를 지나 단 가운데서 묻혔다. 숨긴 경사판(`YardFix_GateStepsRamp`, 31.3°, 길이 856 cm) 한 장을 10 cm 위에 덧댐 — 계단 칸 > 10 cm 68 → 32(남은 것은 벽 면 · 계단 옆 돌을 가른 칸). 걷기 240 줄 PASS(정문 길이 경사판 38 점을 밟음 · 디딤 20 cm · 31.3°) |
| QA-LVL-234 | main 12-11 | 앞마당 꽃밭(`TA_Tower_FlowerBed_00~03`) · 장작 헛간(`TA_Tower_WoodShed_00`)을 뚫고 걷지 않는다 | ② 같은 검사 · ③ 꽃밭 가장자리 그림 | 광장 > 25 cm 0 | ✅ 12-11 — 둘 다 충돌 없음이었다. 같은 숨긴 사본으로 막음 — 광장 > 10 cm 102 → 0 · > 25 cm 40 → 0. 꽃밭은 높이 74 cm 라 오르지 않고 돌아가는 턱 |
| QA-LVL-235 | main 12-11 | 기단 밑동 비탈(r 25 ~ 27 m)의 돌 덧옷과 충돌 | ② 같은 검사(물리 선 쏘기 첫 면 · 가운데값) | 기록 | △ 12-11 — 충돌(`SM_Tower3_Collision_Base`)에 비탈이 있고 보이는 덧옷(`SM_Tower3_BaseStone`)보다 10 ~ 12 cm 안쪽. 56° 비탈이라 걷지 않는 면 — 고치지 않음. 탑 바깥 마감 세션(Q460)이 충돌을 덧옷 면에 맞춘다(tower-redesign #outside-1211) |
| QA-LVL-236 | main 12-11 | 큰길에서 정문 앞 원판으로 올라선다(원판 북쪽 테) | ③ 앞마당만 둘러보기 `play/tower_poi_yard.txt`(`make_tour.py` — 큰길 50 m 나갔다 돌아와 테 넘기 → 정문 계단 오르내리기) | 막힘 0 | ✅ 12-11 임시 — 원판이 땅 골 위에 떠서 방위 −40° ~ +40° 의 테가 땅보다 60 ~ 92 cm 높다. QA-LVL-232 의 걷기 충돌 사본이 그 테를 넘을 수 없는 벽으로 만들어 16차 둘러보기 막힘 13(큰길 쪽에서 원판으로 못 올라옴 · 화단 사이 끼임). 숨긴 경사판 넷(`YardFix_CourtRimRamp_±10 · ±30`, 22°)으로 풂 — 16b 둘러보기 막힘 0. 보이는 뜬 테(그림자 틈)는 17차 돌계단 · 축대로 메움(QA-LVL-239) — 경사판 넷은 단 코 선 경사판 `YardFix_CourtStepsRamp_*` 넷으로 바뀜. 검사가 원판 위 · 계단만 보고 테 바깥 오르기를 안 본 것이 놓친 까닭 — 「밖에서 올라서기」 검사 `Scripts/QA/check_yard_approach.py` 를 더함 |
| QA-LVL-237 | 탑 문턱 세션 12-11 | 정문 계단을 내려오다 옆으로 빠져 계단 판 밑으로 들어가지 않는다 | ③ 같은 앞마당만 둘러보기 · 그림 52 · 54(발이 디딤판 위) | 막힘 0 | ✅ 12-11 임시 — 계단 옆 난간벽(|y| 400 ~ 450)과 밑동 비탈 돌 사이에 좁은 틈이 있어 걸어 들어가면 계단 판 밑 빈 속(보이는 메시 · 탑 충돌 모두 비어 있음)에 갇혔다(16b 막힘 2 — 처음으로 계단을 내려온 판). 숨긴 막음판 둘 `YardFix_GateStepsSide_L · R`(x 2380 ~ 3270, |y| 425 ~ 455, z 4470 ~ 5000) — 16c 막힘 0, 내려오는 발 z 가 계단 선 위. 틈 · 빈 속 자체는 탑 바깥 마감(Q460) 몫(tower-redesign #outside-1211) |
| QA-LVL-238 | main 12-11 | 앞마당 밖에서 올라서기 — 원판 · 광장 둘레 여러 방위와 큰길 축에서 걸어 들어와 안쪽에 닿는다 | ② `Scripts/QA/check_yard_approach.py`(명령줄 도구 — 원판 10 방위 r 14 → 6 m · 큰길 축 · 광장 8 방위 r 15 → 5 m, 10 cm 마다 밟히는 높이: 충돌 메시 삼각형 10 cm 칸 · 랜드스케이프, 줄눈 20 cm 아래 메움) | 「열린 줄」(원판 0° · 15° · 30° · ±90° · 180° · 큰길 축)에 턱 > 45 cm · 폭 < 80 cm 없음. 나머지는 막힌 것이 설계(화단 · 축대 · 구슬등 · 탑 기단)인지 기록 | ✅ Claude 12-11(17b) | 열린 줄 7 모두 PASS — 가장 큰 턱 16 cm(테 · 단 코), 가장 좁은 폭 150 cm. 막힌 줄 기록: 원판 ±45° 화단 턱 86 · 90 cm · 원판 135° 광장 턱 92 cm · 광장 0° · 315° 구슬등 기둥 · 광장 180° · 225° 탑 기단 — 모두 돌아가는 자리. 첫 판(선 쏘기)은 랜드스케이프만 맞아 무효(19 줄 모두 땅) — 삼각형 방식으로 고침. 표 `Saved/QA/yard_approach_run17.md` |
| QA-LVL-239 | main 12-11 | 원판 북쪽 테가 보이게 메워졌다 — 큰길이 닿는 돌계단 · 나머지 축대, 그림자 틈 없음, 오르내리는 발이 디딤 위 | ③ 앞마당만 각본 전후 그림(같은 자리 `y05_road_rim_near`) · 발 `y07` · `y09` · 서쪽 축대 `y06` · 원판에서 큰길 `y08` · 전체 둘러보기 막힘 · `measure.ps1 -Only Render -TowerOnly` | 테 밑 검은 틈 없음, 돌 결이 기단 · 정문 계단과 같음, 발이 디딤 위 ±11 cm, 막힘 0, 드로 콜 2,000 아래 | ✅ Claude 12-11(17 · 17b) | 돌계단 넷(−3° ~ 33°) · 연석 밑 축대(−33° ~ −3°) · 화단 밑 축대(±33° ~ ±78°) · 화단 끝 막음벽 — 액터 10(나나이트). 전후 `docs/public/art/level/tower-poi-court-rim-{before,after}.jpg`. 둘러보기 막힘 0(한 바퀴 8분 51초). 정문 앞 드로 콜 1,410 / GPU 5.87 ms(16차 1,368). 아트 한 줄(여덟 키워드): ✓ 모델 · 스타일 · 재질(기단과 같은 돌) · 환경 디테일(발치 풀) · 판타지(정문으로 오르는 단) · 붙인 티 ✓(마지막 단 · 축대 밑이 땅에 묻힘), △ 색감 · 조명(한낮 고정 — 꾸밈 몫 아님). 콘셉트와 견줘 탑 앞 돌단에 가까워짐 — [tower-poi 「원판 북쪽 테」](../dev/tower-poi#court-rim) |
| QA-LVL-240 | main 12-11 | 풀 위에 놓은 땅 패치 데칼이 풀잎에 찍혀도 붙인 티가 안 난다 — 제단 단 바닥은 밟힌 흙, 들판 흔적 길은 밟힌 풀 줄로 읽힘 | ③ 전체 둘러보기 그림 11(제단 단) · 30(약초 밭 비탈 흔적 길 — 가까이 자름) · 35(약초 밭 → 굴 흔적 길) 전후 | 풀잎 위 서리 같은 흰 막 · 갈색 막 없음. 들판 풀(`GT_Dress_Meadow`)의 데칼 받기는 그대로(밟힌 풀 · 마법 자국 몫) | ✅ Claude 12-11(17c · 17d) | 17b 까지 제단 단 바닥 고운 자갈(밝은 회색)이 풀잎에 서리처럼 찍힘 → 밟힌 흙(Dirt 7.5 × 7 m, 17c). 들판 흔적 길 흙빛(Path)이 풀잎 위 갈색 막 → 새 결 `MI_GrimEnv_GroundTrail`(마른 풀빛 · Amount 0.55, 17d) — 옅은 밟힌 풀 줄. 이 갈래 폴리지 `FT_TowerPoi_*` 는 데칼을 안 받음(폴리지 타입 기본값 — 스크립트가 끔으로 못 박음, 바이트 그대로). 풀잎에 찍힌 것은 랜드스케이프 풀. 막힘 0 · 0. 짝 그림 `C:/Dev/Grimoire-local/playtest/2026-12-11/pairs17/pair4b_30_herbs_close_17c_17d.jpg` — [tower-poi 「메인 검토 뒤 손질」](../dev/tower-poi#dress-fix) |
| QA-LVL-241 | main 12-11 | 돌담 끝(40 m)에서 꺼진 화로의 가는 연기가 보인다 — 옅은 회백 가는 줄, 가까이서 화로를 덮지 않음, 탑 앞 성능 그대로 | ③ 화로 제단만 둘러보기 `play/tower_poi_brazier.txt` 그림 10b(돌담 끝 40 m) · 11(가까이) · 10(큰길 56 m — 참고) · `measure.ps1 -Only Render -TowerOnly` | 10b 에서 선돌 위로 가는 연기 줄(봉화처럼 굵거나 검지 않게), 11 에서 화로가 보임, 효과 유형 `EFT_Grim_AmbientFar` · 입자 30 아래, 정문 드로 콜 · GPU 17b 와 같음 | ✅ Claude 12-11(17e) · 기준 메인 12-11 | 10b ✓ · 11 ✓ · 성능 ✓(17d 연기 넣고 정문 1,411 / GPU 5.91 ms — 17b 1,410 / 5.87). 큰길 56 m(그림 10)에서는 나무 갓(약 13 m)에 가려 안 보인다 — 길가 석등 · 돌담이 첫 단서라 받아들임(메인 12-11). 17d 기둥 3 m(끌림 0.35, 가까이서 화로를 덮음) → 17e 약 14 m. 짝 그림 `C:/Dev/Grimoire-local/playtest/2026-12-11/pairs17/pair1b_10b_brazier_wall_end.jpg` · `pair1c_11_brazier_lit.jpg` — [tower-poi 「메인 검토 뒤 손질」](../dev/tower-poi#dress-fix) |
| QA-LVL-242 | main 12-12 | 탑 문턱 돌무더기가 손으로 쌓은 돌로 읽힌다 — 매끈한 구 · 빵 꼴이 아니다 | ③ `Scripts/LevelDesign/play/cairn_views.txt` 가까이 · 반대편(낮 · 저녁)과 전 그림 짝(`Grimoire-local/playtest/2026-12-12/pairs_cairn/`) | 깨진 납작 들돌이 단을 둘러 엇갈려 쌓여 원뿔(약 2.2 m)을 이루고, 끝이 깬 면으로 뭉툭하다. 콘셉트 시트(`art/env/tower-yard-cairn/`)와 꼴이 같다 | ✅ 12-12 Claude — `pairs_cairn/cairn_3_close_*` · `cairn_4_back_*`(3단계: 끝 깬 돌 · 뿔 돌 뺌 · 낮춘 돌빛 · 밑동 흙 · 자갈 테와 돌멩이) |
| QA-LVL-243 | main 12-12 | 돌무더기 돌이 뜨지 않는다 — 비탈 아래(큰길 쪽) 발치까지 | ① 블렌더 `art/env/traveler-cairn/SM_TravelerCairn_preview_foot_downhill.png`(경사 바닥) · ③ 가까이 낮 그림 | 돌마다 아래 돌 · 땅에 닿고(내려놓기 — 같은 단 이웃은 받침 아님), 비탈 낮은 쪽 발치 밑에 틈 그림자가 없다 | ✅ 12-12 Claude |
| QA-LVL-244 | main 12-12 | 큰길에서 돌무더기와 깃발이 보인다 — 따로 선 표지 기둥 · 원기둥 깃대 없이 | ① `run_probe.ps1 -Script tower_poi_sight.py -Name sight` → `Saved/TowerPoi/sight.log` · ③ 영상 `tower_poi_cairn_walk_720p.mp4`(탑 쪽에서 큰길을 걸어 오며 돌무더기 쪽을 봄) · 큰길 고정 카메라 짝 | 큰길 80 m 의 눈높이 시선 가운데 돌무더기 꼭대기 · 깃발을 큰 나무가 가리는 토막이 없다(낮은 덤불이 아랫돌 하나 가리는 것은 괜찮음). 영상에서 큰길을 걷다 고개를 돌리면 돌무더기 · 붉은 깃발이 한 번에 눈에 든다. 표지 기둥 `Marker` · `FlagPole` · `FlagCloth` 가 없다 | ✅ 12-12 Claude — 옮기기 전: 가장 가까운 토막 24 ~ 32 m 를 들머리 참나무 하나가 다 가림(고정 카메라 `1_road` 자리) → 옮긴 뒤: 탑 쪽에서 오는 0 ~ 36 m 는 낮은 덤불이 아랫돌 하나(20 m)만, 가리는 토막은 들머리를 지난 40 ~ 52 m(그 사이에도 52 m 부터 깃발 보임). `pairs_cairn/cairn_1_road_*` 에서 오솔길 끝에 돌무더기 · 깃발이 하늘 · 언덕을 등지고 선다 |
| QA-LVL-245 | main 12-12 | 돌무더기를 바꿔도 다른 흥미지점 · 꾸밈 자리가 그대로다 | ① `Saved/TowerPoi/place.log` 「꾸밈:」 줄 · `report.json` 을 17차와 비교 | 꾸밈 줄의 다른 곳 수가 같고(돌무더기 곳만 데칼 13 → 14 · 폴리지 58 → 72 — 밑동 흙 테 · 돌멩이) 돌무더기 곳 소품(모닥불 · 지도 쪽 · 항아리 · 깔개 · 장작 · 앉을 돌) 자리가 같다 — 걷은 넷 말고 바뀐 것이 없다. 시선 트기로 옮긴 나무는 하나뿐(같은 타입 187 개 다시 더함 — place.log 「시선 트기」) | ✅ 12-12 Claude |

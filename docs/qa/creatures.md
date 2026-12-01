# QA — 생물 · 길들이기 · 보관함

[QA 절차](../dev/qa) · 스펙 [마법 생물](../spec/creatures), 설계 [마법 생물 · 생태계](../systems/creatures). 마지막 실행 **2026-11-08**(브랜치 `claude/answers-q116-032c8c` — Q102 · Q116~Q120 항목만, 나머지 행은 적힌 날짜 그대로)(main `a6da3f7` 기준).

다시 돌리기: `powershell -File Scripts\QA\run_all.ps1 -Only automation,creatures,taming,storage,cheats`.

## 종 · 생태계 (R02 · R14 · R23)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-CRE-001 | R23 | 종 3(재칼로프 · 검은 개 · 켈피) 에셋 · 개체 차이(암수 · 크기 · 색 · 돌연변이) 굴림 | ① `Grimoire.Creatures.SpeciesAssets` · `.Roll` · `.Actor` | 통과 | ✅ 11-06 | 자동화 153/153 |
| QA-CRE-002 | R14 | 서식 구역 개체군(상한 · 접힘 · 펼침 · 회복) · 60 m 안에서 나옴 | ① `Grimoire.Creatures.Ecosystem` · `.Population` + ② `check_cheats.ps1`(`Grim.Go Jackalope` 뒤 덤프 > 0) | 통과 · 무리 곁에서 생물이 나옴 | ✅ 11-06 | 자동화 · `cheats.txt` |
| QA-CRE-003 | R14 | AI 판단(먹이 · 도망 · 사냥) · 전리품 표 | ① `Grimoire.Creatures.AIDecide` · `.Loot` | 통과 | ✅ 11-06 | 자동화 |
| QA-CRE-004 | R14 · R13 | 2인: 서버가 놓은 생물 · 서식 구역 · 피해(약해짐) · 죽음 · 전리품 · 밤에 검은 개가 재칼로프를 사냥 — 양쪽 덤프가 같다 | ④ `Scripts\Creatures\net_check_creatures.ps1` | 덤프 5번 같음, `NETCHECK_RESULT fail=0` | ✅ 11-06 | `creatures.txt` — 덤프 1~5 같음(8 · 8 · 8 · 3 · 3마리), `Damage 22.0 -> 7마리`, `drops={JackalopeMeat x2,JackalopeFur x1,JackalopeAntler x1}`, `생물 공격 BlackDog(불씨 눈빛) → … Element.Fire 피해 8.0` |
| QA-CRE-005 | R31 | 소형 생물 죽이면 튜토리얼 이벤트 `Creature.Killed.Small` | ④ 같은 스크립트 | `퀘스트 이벤트 Creature.Killed.Small → GrimPlayerState_0` | ✅ 11-06 | 같음 |
| QA-CRE-006 | R23 | 화면: 생물 모습 · 색 차이 · 표시 기둥 | ③ 장면 `qa-creature-mark` | 재칼로프 셋 · 초록 기둥 · 이름 · 거리 | ✅ 11-06 — 모습 · 기둥 · 거리는 보임, 개체마다 다른 털색은 이 거리 · 크기 그림으로는 구분이 어렵다 — [그림](./cheats#그림) | `qa-creature-mark.jpg` |

## 길들이기 · 충성도 · 탑승 (R23 · R33 · Q25 · Q27)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-CRE-010 | R23 · R33 · Q118 · Q119 | 포획 확률 = 조건(약해짐 · 잠 · 먹이 · 속성 맞음 · 완드 · 숙련도) × 등급 · 거대(곱) × 서클 곡선 · 파크툼 에셋(벤투스 1서클) · 명령 · 충성도 · 성격 · 세이브 왕복 | ① `Grimoire.Taming.*`(8) | 통과 | ✅ 11-08(브랜치 `claude/answers-q116-032c8c`) | 자동화 181/181 |
| QA-CRE-033 | Q133 · Q134 | 파크툼 막시마(`Capture.GiantPactSpells`)로 거대 개체에 걸면 거대 깎기 ×0.7 이 없고 속성 일치 +0.25, 거대가 아니면 기본 파크툼과 같음. 전설 요구 서클은 모두 7(`LegendaryRequiredCircle`, 종 값보다 앞섬) | ① `Grimoire.Taming.GiantPact` | 통과 | ✅ 11-18(브랜치 `claude/align-decisions-1c6ee9`) — 데이터 규칙만(전설 종 · 막시마 정의는 아직 없음) | 자동화 195/195 |
| QA-CRE-031 | Q118 | 서클 곡선(팰월드식 9제곱): 차 0 = ×1 · +3 이상 ×1.3 · −1 = (3/4)^9 · −4 = **정확히 0**(굴리지 않음), 서클이 오르면 줄지 않음. 사용자 목표 — 1서클 → 전설(요구 7) 0 · 6서클 0 초과 3 % 미만 · 7~10서클 점점 오름, 보통 생물은 요구 이상 넉넉 · 한 단계 아래 10 % 미만, 어디서든 0~95 % | ① `Grimoire.Taming.CircleCurve` | 통과 | ✅ 11-08 | 자동화 |
| QA-CRE-032 | Q118 · R13 | 2인: 새 곡선으로 실제 계약 — 3서클이 재칼로프(요구 1)에 파크툼, 켈피(중형 · 요구 2)에 파크툼 아쿠아 — 로그에 조건 × 등급 × 서클 | ④ `net_check_taming.ps1` | `확률 69.61% (조건 0.58 …) × 등급 1.00 × 서클 1.2000` · `51.43% … × 등급 0.85 × 서클 1.1000`, 알림 「길들였다! (확률 70%)」 | ✅ 11-08 — 위와 같음. 1회차는 BUG-007(「탄 채 시전」 시간표) fail=1, 2회차 `NETCHECK_RESULT fail=0` | `taming.txt` · `taming_run1.txt` |
| QA-CRE-011 | R23 · R33 · R13 | 2인: 클라이언트가 재칼로프를 약하게 → 파크툼 → 따라오기, 켈피를 파크툼 아쿠아 → 이름 → 타기 → 탄 채 시전 → 내리기 → 기다리기 | ④ `Scripts\Creatures\net_check_taming.ps1` | 덤프 6번 같음, `NETCHECK_RESULT fail=0` | ⚠️ 12-01 — 「탄 채 시전」 표적이 맵 밖이라 못 놓이던 흔들림(통합 2회째 `바닥 없음(맵 밖)`) 고침: 세 번 모두 「탄 채 플라미스 발동=1 탄채=1」, 그중 두 번은 앞이 맵 밖이라 −90° 쪽에 놓음(`시선 -90° · 보임 1`). 세 번 연속 PASS 는 못 함 — 4회 fail=7 · 6회 fail=3 은 서버가 파크툼 조준을 바꿔 재칼로프를 빗나감(`클라이언트 조준이 어긋나 서버 조준으로 바꾼다` — 최적화 세션이 조사 중), 5회 fail=1 은 덤프⑤ 에서 클라이언트에 재칼로프 둘이 아직 안 보임(덤프⑥ 은 같음). 1 · 2회는 다른 세션이 같은 포트(17783)로 점검을 돌려 클라이언트가 그쪽 서버에 붙음(NetChecksumMismatch) → 스크립트가 빈 포트로 옮기고 `Join succeeded` 를 본다. 그 전: ❌ [BUG-007](./bugs)(스크립트 시간표) — 2회차는 덤프 6번 모두 같음(길들임 · 따라오기 · 켈피 길들임 · 이름 · 타기 · 내리기 · 기다리기)이고 「탄 채 시전」 한 줄만 빠짐(fail=1), 1회차는 클라이언트가 맵 밖으로 떨어져 fail=8 | `taming-run4~6.txt`(스크래치) · `taming.txt` · `taming-run1.txt` |

## 데리고 다니기 · 보관함 · 거점 상자 (R38)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-CRE-020 | R38 · Q42 | 서클별 데리고 다니는 수(1~2서클 3 · 3서클 4 · 5서클 5) · 보관함 칸(안 배움 10, 쿠스토디아 10 + 8 · 12 · 16, 노드 +4는 배웠을 때만) | ① `Grimoire.Creatures.Storage.Limits` | 통과 | ✅ 11-07 | 자동화 171/171 |
| QA-CRE-021 | R38 · Q64 | 가득 차면 보관함 → 거점 상자 순, 둘 다 안 되면 계약이 안 걸림 · 옮기기 규칙 | ① `Grimoire.Creatures.Storage.Rules` · `.Actor` | 통과 | ✅ 11-07 | 자동화 171/171 |
| QA-CRE-022 | R38 · Q71 | 마탑 마렌 「스킬북: 쿠스토디아 사기 (120 솔)」 · 「기본 완드 사기 (10 솔)」 늘 판다(두 번 사도 됨) | ① `Grimoire.Creatures.Storage.Shop` · `Grimoire.Quest.Table`(마렌 서비스 아홉 · `Buy:Wand_Basic`) | 통과 | ✅ 11-07 | 자동화 171/171 |
| QA-CRE-023 | R38 | 저장: 보관함 · 풀어놓은 생물 직렬화 | ① `Grimoire.Creatures.Storage.Serialize` · `.ReleasedSave` | 통과 | ✅ 11-06 | 자동화 |
| QA-CRE-024 | R38 · R13 | 2인: 각자 길들이기 → 스킬북(가방)으로 보관함 배움 → 넣기 → 꺼내기 → 상자로 → 풀어놓기 → 다시 데리고 다니기 | ④ `Scripts\Creatures\net_check_storage.ps1` | 클라이언트 · 서버가 본 클라이언트 · 호스트 덤프가 단계마다 맞음, `NETCHECK_RESULT fail=0` | ✅ 11-06 | `storage.txt` — `party=0/3 stored=1/8` → `party=1/3` → `box=yes boxEntries=1` → `released=1` → `party=1/3`, 15개 덤프 「맞음」 |
| QA-CRE-025 | R38 | 화면: 거점 생물 상자 관리 화면 | ③ 장면 `qa-creature-box`(`Grim.Taming.StorageLearn 1` · `SpawnBox 250` · `Box Open`) | 데리고 다님 · 보관함 · 상자 칸이 보인다 | ✅ 11-06 — 「거점 생물 상자 ([F] · [Esc] 닫기)」, `데리고 다님 0/3 · 보관함 0/8 · 상자 0/60(풀어놓음 0/10)`, 세 칸. 열린 동안에도 아래 `[F] 거점 생물 상자 열기` 안내가 남는다(사소) | `qa-creature-box.jpg` |
| QA-CRE-026 | R38 | 화면: 가방(L) 안 보관함 탭(호그와트 레거시처럼 인벤토리에서 바로) | ③ 사람 눈 | — | ⏸ 가방을 여는 콘솔 명령이 없어 장면을 못 만듦 | — |
| QA-CRE-027 | Q42 | 쿠스토디아 없이 처음부터 보관함 10마리(인벤토리처럼 넣고 꺼냄) → 11번째 거절 `StorageFullUnlearned` → 상자 없으면 계약 거절 · 상자 있으면 상자로(Q64 순서) → 배우면 18칸 | ① `Grimoire.Creatures.Storage.BaseCapacity` | 통과 | ✅ 11-07 | 자동화 171/171 |
| QA-CRE-028 | Q42 · R13 | 2인: 보관함 흐름이 새 칸 수로 그대로(배운 뒤 18칸) | ④ `Scripts\Creatures\net_check_storage.ps1` | `stored=1/18` 등 다섯 덤프 맞음, `NETCHECK_RESULT fail=0` | ✅ 11-07 — 2회차(1회차는 호스트 파크툼이 소품 `StaticMeshActor_1` 에 맞아 빗나감 — [BUG-007](./bugs) 계열, 클라이언트 쪽은 1회차도 다섯 덤프 맞음) | `Saved/storage_result2.txt` — 덤프 1~5 같음(`stored=1/18` → `party=1/3` → `boxEntries=1` → `released=1` → `party=1/3`), 클라이언트 · 호스트 덤프 10개 「맞음」, `NETCHECK_RESULT fail=0` |
| QA-CRE-029 | Q42 · M4 | 지은 생물 상자를 쿠스토디아 없이 헐어도 생물이 기본 보관함(10칸)으로 — 사라지지 않음 | ② `Scripts\Base\qa_creature_box.ps1`(C6) | `learned=0 … stored=1/10 box=no`, 「옮길 곳이 없다」 0줄, `QA_RESULT fail=0` | ✅ 11-07 | `Saved/QA/creature_box_2.log` — `learned=0 party=0/3 stored=0/10 box=yes boxEntries=1` → `learned=0 party=0/3 stored=1/10 box=no`, 경고 0줄, C5~C9 PASS |
| QA-CRE-030 | Q64 | 계약이 안 걸리면 까닭 알림(갈 곳 없음 · 서클 · 받지 않음) + 생물 자리 피식 연출 | ① `Grimoire.Magic.CastFailure.Classify`(글) · `Grimoire.Creatures.Storage.BaseCapacity`(거절 판정) — 알림 · 연출 전달 길은 [QA-MAG-043](./magic) 과 같은 `GrimCastFailure::Report` | 통과 | ⏸ 11-07 — 판정 · 글 · 전달 길은 ①④ 로 확인, 「파티 · 보관함 · 상자가 모두 가득한 채 파크툼」을 2인으로 만드는 시나리오는 아직 없다(생물 13마리 길들이기) | 자동화 |

## 3D 모델링 시트 — 1번 지역 (2026-11-30)

[마법 생물 3D](../art/creature-3d). 브랜치 `claude/creature-3d-r1-0a8a98`. 그림 원본은 `art/creatures/raw/`(gitignore), 자른 결과는 그 세션 스크래치 폴더라 다시 돌려 만든다.

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-CRE-034 | R23 | 시트가 10종 + 바로메츠 B 모두 있고, 동시에 뽑을 때 남의 세션 그림이 섞이지 않았다 | 셸: `md5sum art/creatures/raw/*.png art/creatures/raw/rejected/*.png \| sort \| uniq -w32 -d` | 출력 없음(해시 겹침 0), `raw/<id>-sheet.png` 10 + `barometz-sheet-b.png` | ✅ 11-30 — 18장 겹침 0. 「세션 그림으로 바꿈」 셋(켈피 · 검은 개 · 불씨여우)은 `run_codex_job.sh` 가 자기 그림으로 바꿈 | `run_batch` 출력의 `exit=0` 18줄 |
| QA-CRE-035 | R23 | Tripo 대상 9종 시트가 여섯 시점으로 잘리고 일관성 수치가 기준 안 | 셸: `python -X utf8 art/creatures/sheets3d.py cut art/creatures/raw/<id>-sheet.png <폴더>` 9번 | 줄마다 생물 3개, `check.json` 키 차이 ≤ 0.08(넘으면 맞춘 결과를 눈으로) · IoU ≥ 0.75 | ✅ 11-30 — 키 차이 0.007 ~ 0.061, 볼퍼팅어만 0.259(정면 · 뒤를 작게 그림 → 맞춘 결과 눈으로 확인). IoU 0.78 ~ 0.91, 바로메츠 A 0.72(이끼 끝 · 꼬리 차이 — Tripo 는 왼쪽 거울을 넣어 영향 없음). 멧돼지 아래 줄은 칸 나눔(`cell_fallback_rows [2]`) | [자른 시점](/art/creatures-3d/views.jpg) |
| QA-CRE-036 | R23 | 시트가 콘셉트와 같은 개체 · 시트 조건 · IP 닮음 없음 | ③ 눈(Claude): 콘셉트 ↔ 시트 보드 | 종마다 판정 · 쳐낸 판과 까닭이 [검수 표](../art/creature-3d#review)에 | ✅ 11-30 — 통과 9 · 보류 1(바로메츠 A · B, Q250), 쳐냄 7. 메인 검수(켈피 · 재칼로프 · 멧돼지 대표 부위가 줄어 평범한 동물) 뒤 셋 다시 — 23장 중 쳐냄 12 | [시트 보드](/art/creatures-3d/board.jpg) |
| QA-CRE-037 | R23 | 종마다 마법 층(Tripo 몸 · 따로 만드는 부위 · 재질 마스크 · FX)이 빠짐없이 적혀 있고, 완성 예상 그림이 시트와 같은 몸에 그 층을 얹었다 | 셸: `python -X utf8 art/creatures/sheets3d.py layers-md` + ③ 눈(Claude): 보드 셋째 칸 | 10종 네 칸 모두 채움, 메인이 든 예(켈피 갈기 · 재칼로프 뿔 색 · 멧돼지 금 · 흙닭 돌 · 불씨여우 숯 꼬리 · 볼퍼팅어 혈맥 · 검은 개 안개)가 다 있음, 완성 예상 10장이 시트와 같은 개체 | ✅ 11-30 — 10종 · 10장(세션 그림 바꿈 셋은 `run_codex_job.sh` 가 바로잡음, 해시 겹침 0) | [마법 층](/art/creature-3d#layers) · [보드](/art/creatures-3d/board.jpg) |
| QA-CRE-038 | R23 | 사용자가 시트를 3D 정본으로 받아들인다 | ③ 사람 눈 — 시트 보드 · Q250 · Q251 · Q252 | 「진행」 또는 고칠 종 | ✅ 11-30 — Q251 「ㅇㅇ그러자」 · Q252 「그렇게 하자」로 9종 확정, 바로메츠만 Q250 대기 | [결정 기록](../spec/decisions) |
| QA-CRE-039 | — | 새 페이지 · 그림 링크가 문서 빌드를 통과 | 셸: `npm run docs:build` | 깨진 링크 0, 빌드 성공 | ✅ 11-30 | 빌드 로그 |

### 2단계 — Tripo · 언리얼 · 게임 안 메시 (2026-11-30)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-CRE-040 | R23 | Tripo 6종이 시트 디자인대로 나오고 크레딧이 한도 안 | ③ 눈(Claude): Studio 뷰어에서 돌려 봄 + `art/creatures/<종>/tripo/task.json` | 6종 모두 시트 실루엣 · 마법 부위(뿔 · 갈기 · 능선 · 숯 꼬리) 그대로, 종당 30, 잔액 ≥ 60(마법탑 몫) | ✅ 11-30 — 180 크레딧 · 잔액 89 | [결과 보드](/art/creatures-3d/result-board.jpg) |
| QA-CRE-041 | R23 | 블렌더 정리가 문서 크기 · 바닥 기준점 · 깨끗한 텍스처 | 셸: `blender_cleanup.py … --faces 150000` 6번 · `_preview.png` 눈 | 크기 표(검은 개 115 · 켈피 210 …)대로, 털 끝 흰 점 없음 | ✅ 11-30 — 5만 면에서 흰 점(UV 이음매) → 15만으로 고침 | `art/creatures/<종>/SM_<종>_preview.png` |
| QA-CRE-042 | R23 | 언리얼 메시 · 재질 — 색 마스크 발광이 마법 부위에만 | ③ `Scripts\Creatures\shoot_creature_check.ps1` → `check-<종>-close.jpg` 눈 | 검은 개 숯 틈 · 켈피 갈기 · 멧돼지 능선 틈 · 여우 꼬리만 빛나고 털 · 몸은 안 빛남 | ✅ 11-30 | [확인 맵 그림](/art/creature-3d#check-map) |
| QA-CRE-043 | R23 | 확인 맵이 종마다 사람 크기 비교 · 가까이 두 장을 찍는다 | ③ `shoot_creature_check.ps1` | 14장, `PASS` | ✅ 11-30 — 처음엔 PS 5.1 이 BOM 없는 스크립트의 한글 주석에서 다음 줄(`shot`)을 삼켜 0장 → BOM 으로 고침 | `docs/public/art/creatures-3d/check-*.jpg` |
| QA-CRE-044 | R23 · Q253 | 게임 안 재칼로프 · 켈피 · 검은 개가 진짜 메시 몸으로 나오고 앞을 보며 **발이 땅에 닿는다**(낮 깨어 있음 · 밤 잠든 자세) | ③ `Scripts\Creatures\shoot_creature_check.ps1 -Live -LiveTime 0.45` · `-LiveTime 0.02`(시간을 멈춘 뒤 불러내기 → 낮게 옆 카메라) | 세 종 모두 메시 몸, 발굽 · 발이 그림자에 붙음 | ✅ 11-30 — 처음엔 밤에 잠든 켈피가 떴다(잠든 자세가 몸 높이를 0.7 로 눌러 발이 뜸 — 메인 검수) → 메시 몸은 누르지 않고 어느 자세든 가장 낮은 점을 땅에 붙임 | [낮게 옆에서](/art/creatures-3d/live-ground.jpg) · `check-live-*-day/night.jpg` |
| QA-CRE-045 | R23 | 죽은 메시 몸이 떠 있지 않고 땅에 눕는다 | ③ 같은 실행의 `check-live-<종>-<낮·밤>-dead.jpg`(산 채로 찍은 자리에서 그 종만 죽임) | 옆으로 누운 몸이 바닥에 닿음(다리는 공중 — 리깅 전) | ✅ 11-30 — 캡슐 가운데에 뜸 → 가장 낮은 점을 땅에 → 경계 상자가 옆구리보다 넓어 약 20 cm 뜸 → `DeadMeshSinkRatio` 0.2 | `check-live-*-dead.jpg` |
| QA-CRE-046 | R23 | 종 에셋 검사가 메시 몸을 받는다(부위 하나 · 성별 부위 없음 허용 · 메시가 실림) | ① `Grimoire.Creatures.SpeciesAssets` + 전체 `Automation RunTests Grimoire` | 209/209 | ✅ 11-30 — 고친 뒤 209/209 한 번. 다른 세션 언리얼이 같이 돌 때 `Base.Shelter` · `Storage.Rules` 가 번갈아 한 번씩 FAIL(이 변경과 무관한 테스트) → 따로 돌리면 `Grimoire.Base.Shelter` · `Grimoire.Creatures.*` 모두 Success | `Saved\QA\automation.txt` |
| QA-CRE-047 | R23 · R13 | 2인: 메시 몸 생물도 서버 · 클라이언트 덤프가 같다 | ④ `Scripts\Creatures\net_check_creatures.ps1`(`run_all.ps1 -Only creatures`) | `NETCHECK_RESULT fail=0` | ⚠️ 11-30 — 조용할 때 메시 몸(비동기 싣기)으로 PASS 1 · FAIL 1, 다른 세션 셋이 언리얼을 돌리는 동안엔 **바꾸기 전 데이터(기본 도형 몸)로도 FAIL**(생물 4 · 길들이기 7) — 시간표 점검이 부하에 흔들린다. 메시 몸은 이제 그리지 않는 프로세스(-nullrhi)에서 싣지 않아 점검과 무관. 조용한 PC 에서 다시 돌릴 것. 12-01 다시: 다른 세션 언리얼 셋이 도는 중 생물 FAIL 3(덤프 3 · 5 — 서버에만 죽은 개체 줄) · 길들이기 FAIL 3(덤프 여섯 다 같음, 로그 사건 셋이 시간표 안에 없음) — 같은 부하 모양. 12-01 은 게임 코드 · 기존 종 데이터를 바꾸지 않았다(새 종 자산 · 재질 · 확인 맵만) | `Saved\QA\creatures.txt` |
| QA-CRE-048 | Q252 | 위스프 나방 메시 · 재질 — 날개 알파 · 발광 · 날갯짓 | ③ `check-WispMoth-close.jpg` | 날개가 오려지고 배 · 맥이 빛나며 날개가 흔들림(흐림) | ✅ 11-30 | `check-WispMoth-close.jpg` |
| QA-CRE-049 | — | 성능 — 생물 메시가 들어간 뒤 렌더 예산 | ② `Scripts\Perf\measure.ps1 -Only Render` | [성능 예산](./perf) 안 | ⚠️ 11-30 — GPU 4.53 ~ 4.86 ms · 드로 콜 563 ~ 1,464 · p95 8 ~ 15 ms 는 예산 안. 렌더 스레드 6.5 ~ 11.6 ms 로 문 앞 · 큰길 · 비 · 생물 자리가 10 을 넘음 — 생물이 없는 자리도 넘고 측정 중 다른 세션 언리얼 3개가 돌았다(생물 자리 GPU 는 오히려 가장 낮음). 조용한 PC 에서 다시 잴 것. 12-01 도 다른 세션 언리얼 셋이 돌아 재지 않았다(재면 그쪽 측정도 흐려진다) — 메인이 조용한 때를 알려 주면 잰다. 새 여덟 종은 아직 L_OpenBeta 에 없어 이 측정과 무관 | `Saved\Perf\20261130-1823` | `Saved\Perf` |
| QA-CRE-050 | R23 | 발광이 낮엔 거의 색만 · 밤엔 은은하게(형광 · 바닥 비춤 없음) — 켈피 갈기 · 검은 개 금 · 멧돼지 능선 · 여우 꼬리 | ③ `shoot_creature_check.ps1 -Tag glowbefore/glowafter` 낮 · `-Night`(밤 판 맵) 전후 | 낮 후 = 텍스처 색 정도, 밤 후 = 부위만 은은, 바닥에 빛 번짐 없음 | ✅ 11-30 — 처음 값(켈피 2 · 개 8 · 멧돼지 · 여우 6)은 밤에 켈피 빛이 바닥을 비춤(메인 검수 「형광 청록」) → 0.05 ~ 1.2, 켈피 갈기 채도 −35 % | [전후 비교](/art/creatures-3d/glow-compare.jpg) |
| QA-CRE-051 | R23 | 죽은 생물 둘레 「검은 상자」의 정체 | ① 로그(`Saved\QA\shoot-creature-check.log` 「픽업 GrimItemPickup_n: JackalopeMeat …」) · ③ 살아 있을 때 그림 | 상자는 전리품 줍기 아이템이고 몸 부위가 아니다 — 살아 있는 메시 몸 옆엔 없다 | ✅ 11-30 — 아이템 자리표시 모양(아이템 갈래 일) | `check-live-*-dead.jpg` |
| QA-CRE-060 | R23 | 새 종 다섯(Q221) 시트가 **콘셉트를 참고 그림으로 받아** 그려졌고, 동시에 뽑을 때 남의 그림이 섞이지 않았다 | 셸: `grep -l "찾지 못\|사용할 수 없" art/creatures/logs/{shatterling,bubble-snout,geode-walker,mirror-pond,ember-thief}-*.log` · `md5sum art/creatures/raw/*.png art/creatures/raw/rejected/*.png \| sort \| uniq -w32 -d` | 둘 다 출력 없음 | ✅ 11-30 — 처음 11장은 `.refs` 가 워크트리 `raw/`(콘셉트 없음)를 가리켜 ❌(codex 가 글만으로 그림) → 콘셉트를 복사하고 다섯을 다시 뽑아 통과 | [함정](../art/creature-3d#new5-review) |
| QA-CRE-061 | R23 | 다섯 시트가 여섯 시점으로 잘리고 일관성 수치가 기준 안 | 셸: `python -X utf8 art/creatures/sheets3d.py cut art/creatures/raw/<id>-sheet.png art/creatures/<id>/views` 다섯 번 | 키 차이 ≤ 0.08(넘으면 맞춘 결과를 눈으로), 바닥선 맞음 | ✅ 11-30 — 산산이 0.006 · 정동걸음이 0.011 · 거울못 0.000, 방울코 0.151 · 불씨도둑 0.124 는 맞춘 뒤 눈으로 확인 | [자른 시점](/art/creatures-3d/views-new5.jpg) |
| QA-CRE-062 | R23 | 시트가 콘셉트와 같은 개체 · 시트 조건 · 마법 부위 크기 그대로 · IP 닮음 없음 | ③ 눈(Claude): 콘셉트 ↔ 시트 보드 | 종마다 판정이 [검수 표](../art/creature-3d#new5-review)에 | ✅ 11-30 — 통과 5. 메인 검수: 넷 통과, 산산이 ❌(플라스틱 갑옷 판 · 만화 큰 눈 — 장난감) → 깎은 결정 조각 · 콘셉트 눈 비율로 2번째 판 통과(참고 로그 「찾지 못」 0) | [보드](/art/creatures-3d/board-new5.jpg) |
| QA-CRE-063 | R23 | 다섯의 마법 층(Tripo 몸 · 따로 만드는 부위 · 재질 마스크 · FX)이 적혀 있고 완성 예상 그림이 시트와 같은 몸에 그 층을 얹었다 | 셸: `python -X utf8 art/creatures/sheets3d.py layers-md new` + ③ 눈(Claude): 보드 셋째 칸 | 다섯 줄, 그림이 시트와 같은 몸 | ✅ 11-30 — 글만으로 그린 시트 때 방울코(코에 쇠사슬 · 등 안장)와 정동걸음이(짧은 다리)가 어긋나 층 글을 고침 → 콘셉트 참고 시트로 다섯 다시 뽑아 통과 | [마법 층](../art/creature-3d#new5-layers) |
| QA-CRE-064 | R23 | 산산이 구현 판단과 다섯의 크기가 Q270 에 맞는지 적혀 있다 | ③ 눈: [산산이 판단](../art/creature-3d#shatterling-call) · [크기 확인](../art/creature-3d#new5-size) | 다섯 기준 판단 + 넣음 / 빼는 것 권함, 다섯 크기 표 | ✅ 11-30 — 산산이 넣음 권함(Q310), 다섯 다 Q270 ① 안 · 거울못 탑승 방식 Q311 | — |
| QA-CRE-065 | R23 | 사용자가 다섯 시트를 3D 정본으로 받아들인다 | ③ 사람 눈 — 시트 보드 · Q310 · Q311 | 「진행」 또는 고칠 종 | ✅ 12-01 사용자 「제안대로」 — 다섯 시트 승인 · Q310 넣음 · Q311 제안대로 | — |
| QA-CRE-066 | R23 | 새 다섯 + 볼퍼팅어 · 흙닭 · 바로메츠가 Tripo 로 만들어져 실제 크기로 정리된다 | ② 블렌더 `blender_cleanup.py` 로그 · `tripo/task.json` 여덟 · 크레딧 표([둘째](../art/creature-3d#tripo-2)) | 여덟 모두 15만 면 `SM_*.glb` · 문서 크기와 맞음(거울못 긴 쪽 8 m), 종당 30 · 잔액 기록, 결제 · 커뮤니티 모델 없음 | ✅ 12-01 — 6200 → 5960, 크기 표대로(산산이 60 cm · 정동걸음이 2.6 m · 거울못 7.1 × 8.0 × 2.3 m) | — |
| QA-CRE-067 | R23 | Tripo 결과가 시트와 같은 개체이고 아트 방향에 맞다 | ③ 눈: 같은 네 각도 비교 보드 `tripo-new5.jpg` · `tripo-r1-rest.jpg`(`blender_views.py`) + 여덟 키워드 표 | 시트의 대표 부위가 결과에 있다, 키워드 ✗ 없음 | ✅ 12-01 — ✗ 없음. △: 정동걸음이 다리 6 → 4, 거울못 테두리 · 물 홈(블렌더 몫), PBR 은 여덟 다 △(그늘 · 빛이 기본색에) | 정동걸음이 다리는 리깅 때 재시도 · 블렌더 복제 중 고름 |
| QA-CRE-068 | R23 | Tripo 자동 리깅으로 네발 생물이 걷는다(Q253 ② 시범) | ② `SK_BlackDog_walk.glb` 를 블렌더로 열어 뼈 · 동작 수 확인 + ③ Studio 걷기 재생 눈 | 뼈대 · 걷기 동작이 들어 있고 몸이 찢어지지 않는다 | ✅ 12-01 — 뼈 33 · 정점 그룹 33 · 면 18,677 · `preset:quadruped:walk` 62 프레임, 걷기 찢어짐 없음. 2 m `Icosphere` 가 섞여 있음(가져올 때 뺌) | 언리얼 확인은 QA-CRE-071 |
| QA-CRE-069 | R23 | 여덟 종이 언리얼에 실제 크기 · 재질로 들어가 확인 맵에서 보인다 | ② 커맨드렛 로그(`import_creature_mesh` 크기 · `make_creature_materials` MI) + ③ `shoot_creature_check.ps1 -Only …` 사진([언리얼](../art/creature-3d#tripo-2-unreal)) | 여덟 `SM_<종>` · `MI_<종>`, 1.8 m 마네킹 옆 크기가 문서대로, 뜨거나 묻히지 않음 | ✅ 12-01 — 여덟 다 PASS(18 장면), 크기 로그가 블렌더 값과 같음(거울못 711.9 × 800 × 233.4) | — |
| QA-CRE-070 | R23 | 새 종 발광이 낮엔 색, 밤엔 은은하다(11-30 메인 기준) | ③ 확인 맵 낮 · `-Night` 가까이 사진, 고친 전후 `glow-compare-new5.jpg` | 밤에 바닥까지 물들지 않는다 | ✅ 12-01 — 첫 값에서 정동걸음이(1.0) 밤 바닥이 보라 · 산산이(0.3) 모서리 번쩍 → 0.35 · 0.15 로 낮춤. 불씨도둑 주머니 · 볼퍼팅어는 첫 값 그대로 | 레벨의 진짜 밤(자동 노출)에서 다시 볼 일 |
| QA-CRE-071 | R23 | 리깅 검은 개가 언리얼에서 스켈레탈 메시 · 걷기로 돈다 | ② `import_creature_rig.py` 로그 + ③ 확인 맵 「BlackDogRig」 사진(걷기 되풀이 재생) | 스켈레탈 메시 · 스켈레톤 · 애님(2.58 s)이 생기고, 걷는 중 다리가 땅을 딛는다 | ✅ 12-01 — 2 m Icosphere 지우고 1.15 m 로 맞춘 뒤 가져옴, 사진에서 걷는 자세 · 정적 메시 개와 같은 크기 | 게임 안 생물(`AGrimCreature`)에 붙이기는 Q253 뒤 C++ |


## 종 행동 — 맨드레이크 · 세이렌 · 검은 개 (Q203 · Q210 · Q211)

스펙 [생물 행동](../spec/creature-behaviors), 설계 [생물 시스템 — 종 행동](../systems/creatures#종-행동-—-맨드레이크-·-세이렌-·-검은-개). 2026-11-30 브랜치 `claude/creature-behavior-67535d`.

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-CRE-052 | R14 | 판단 우선순위(기절 · 묻힘 · 노래 먼저, 빛 안 상대 → 서성임, 경계 종 경고) · 불빛 가장자리 · 노래 · 소리 · 다시 묻힘 · 비 온 뒤 상한 · 유영 높이 · 꼬리 물결 · 일 적성 글 | ① `Grimoire.Creatures.Behavior.Math` | 통과 | ✅ 11-30 | 자동화 233/233(전체) |
| QA-CRE-053 | R35 | 두 새 종 데이터가 사용자 답 값(비명 4 m · 2초, 손재주 · 약재, 말 없음 · 유영 · 노래 · 방범)과 같고 아이템 · 소리 · 런타임 서식 구역 표 · 기절이 시전을 막음 | ① `Grimoire.Creatures.Behavior.Assets` · `.SpeciesAssets` | 통과 | ✅ 11-30 | 자동화 233/233(전체) |
| QA-CRE-054 | R14 | 맨드레이크: 묻힌 채 나타남 → 맞으면 튀어나오며 비명 — 4 m 안 생물만 2초 기절 → 다 나옴 → 다시 묻힘 → 또 비명 | ① `Grimoire.Creatures.Behavior.Mandrake` + ③ `shoot_creature_behavior.ps1` 그림 둘 | 통과 · 잎 다발만 보이다가 몸이 올라오며 연둣빛 고리 | ✅ 12-01 | 자동화 233/233 · 그림 [묻힘](/qa/behavior-mandrake-buried.jpg) 잎 다발만 · [비명](/qa/behavior-mandrake-scream.jpg) 몸이 올라오고 연둣빛 점 고리 4 m, 로그 `비명 Mandrake … 반경 400cm 기절 2.0초` |
| QA-CRE-055 | R14 | 세이렌: 물 밖 Flying 으로 바닥 위 뜨는 높이를 지킴 · 방범 노래 끝에 적대 생물만 붙잡힘 · 맞으면 노래가 끊김 · 울음 수 | ① `Grimoire.Creatures.Behavior.Siren` + ③ 그림 둘(유영 · 노래 고리) | 통과 · 몸과 땅 사이 틈, 꼬리가 옆으로 물결 | ✅ 12-01 | 자동화 233/233 · 그림 [유영](/qa/behavior-siren-hover.jpg) 몸 아래 그림자가 떨어져 있음(뜸) · [노래](/qa/behavior-siren-song.jpg) 꼬리 물결 + 청록 점 고리. 첫 촬영은 몸 · 고리가 회색 → `BasicShapeMaterial` 로 고친 뒤 다시 찍음 |
| QA-CRE-059 | R02 | 세이렌 방범: 길들여 기다리기 → 겁 많은 생물만 있으면 가만, 검은 개(적대)가 15 m 안에 오면 울음 알림 · 방범 노래로 붙잡음 | ① `Grimoire.Creatures.Behavior.Guard` | 통과 | ✅ 11-30 | 자동화 233/233(전체) |
| QA-CRE-056 | R14 | 검은 개(Q203): 켜진 돌 등잔 빛 안의 상대에게 들어가지 않고 가장자리에서 서성임 → 등잔이 꺼지면 덤빔 | ① `Grimoire.Creatures.Behavior.LampAvoid` + ③ 그림 둘(켜짐 · 꺼짐) | 통과 · 켜짐 그림에서 개가 빛 밖, 꺼짐 그림에서 가까이 | ✅ 12-01 | 자동화 233/233 · 그림 [켜짐](/qa/behavior-blackdog-lamp.jpg) 개가 등잔에서 약 11 m(빛 반경 9 m + 여유) 밖 `state=Wary` · [꺼짐](/qa/behavior-blackdog-unlit.jpg) 아침 처리로 끈 뒤 플레이어에게 붙어 `state=Fight`(그림자 물기). 첫 촬영은 개가 빛 너머 가장자리를 골라(빛을 가로지름) · 화남 기억이 지나 그대로 → 내 쪽 가장자리 · 다시 화나게 해 다시 찍음 |
| QA-CRE-057 | R16 | 2인: 비명 기절 · 노래 이끌림이 클라이언트 플레이어에게도 걸리고(태그 · 걸음) 끌려가는 이동이 끊기지 않음 · 클라이언트가 생물 상태 · 울음을 받음 | ② `Scripts/Creatures/net_check_behavior.ps1` | 양쪽 로그에 같은 상태 · `NETCHECK_RESULT fail=0` | ✅ 11-30 | `net_check_behavior.ps1` `NETCHECK_RESULT fail=0` — 비명이 호스트 기절 · 둘레 생물 기절, 노래 끝에 두 플레이어 이끌림, 클라이언트 자기 이끌림 태그 · 끌림(서버가 본 클라이언트 위치 (0,-300) → (0,-135)), 울음 받음 |
| QA-CRE-058 | — | 성능: 생물 행동을 더해도 렌더 · 복제 예산 안(측정 자리에서 새 생물이 펼쳐지지 않음) | ② `Scripts/Perf/measure.ps1 -Only Render` | 모든 자리 예산 안 | ✅ 12-01 | `Saved\Perf\creature-behavior-r1\summary.md` — GPU 4.61 ~ 5.69 ms · 게임 3.03 ~ 3.56 · 렌더 5.87 ~ 7.04 · p95 7.0 ~ 8.4 · 끊김 0(최대 26.1 ms) · 드로 콜 579 ~ 1,793 · 메모리 3.51 GB, 통합 `integ-1130` 과 오차 안. 런타임 서식 구역 셋(맨드레이크 2 · 세이렌 1)이 맵 시작에 섰고 측정 자리에는 새 종이 펼쳐지지 않음. 측정 직전 · 중 · 직후 다른 언리얼 · UBT · dotnet 없음 |

## 그림

![QA-CRE-025 — 거점 생물 상자 관리 화면(Grim.Taming.Box Open)](/qa/qa-creature-box.jpg)

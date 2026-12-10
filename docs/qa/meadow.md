# QA — 초원 꾸밈

[QA 절차](../dev/qa) · 무엇을 [스펙 — 초원 꾸밈](../spec/meadow-dressing) · 어떻게 [초원 꾸밈 구현](../systems/meadow-dressing). 마지막 실행 **2026-11-18**(`claude/meadow-dressing-1-e6c026`).

다시 돌리기:

```powershell
$Cmd = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
# 1) 에셋(블렌더 · PIL → 언리얼)
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P art/tools/blender_meadow_kit.py -- "$PWD\Saved\MeadowKit"
python art/tools/make_meadow_textures.py
python Scripts/Dressing/make_meadow_tables.py   # 없는 표만 만든다(정본은 표 — 2026-12-03)
& $Cmd "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Dressing\make_meadow_assets.py" -unattended -nop4 -nosplash -AllowCommandletRendering
# 2) 배치(다시 돌려도 같은 결과)
& $Cmd "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Dressing\meadow_place.py" -unattended -nop4 -nosplash -AllowCommandletRendering
# 3) 자동화 · 2인 · 스크린숏 · 성능
& $Cmd "$PWD\Grimoire.uproject" -ExecCmds="Automation RunTests Grimoire.Dressing; Quit" -unattended -nopause -nosplash -NullRHI -log
powershell -File Scripts\Dressing\net_check_meadow.ps1
powershell -File Scripts\Dressing\shoot_meadow.ps1
powershell -File Scripts\Perf\measure.ps1 -Label meadow-after
```

## 항목

결과 칸은 아래 「결과」 절에서 채운다(✅ 통과 · ❌ 실패 · ⏸ 사람 눈).

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-MDW-001 | R16 | 표 셋 · 에셋 · 보상 문법 · 환경 Effect Type | ① `Grimoire.Dressing.Tables` · `.Rewards` | ✅ 11-18 — 8 · 5 · 20 행, 메시 · 재질 · 이펙트 모두 열림, 이펙트 둘 다 `EFT_Grim_Ambient` | | 자동화 로그 |
| QA-MDW-002 | R16 | 규칙표 다섯 행 + 마른 풀 · 등잔 | ① `Grimoire.Dressing.ReactionRules` | ✅ 11-18 — 모두 기대대로 | | 자동화 로그 |
| QA-MDW-003 | R16 | 반응 소품 공통 액터 — 반응 · 보상 · 아침 되돌리기 · 날려 감 | ① `Grimoire.Dressing.PropReact` | ✅ 11-18 — 첫 실행에서 모닥불이 아침에 꺼짐(❌) → `HandleDawn` 이 되돌리기 규칙을 보게 고친 뒤 통과 | | 자동화 로그 |
| QA-MDW-004 | R03 | 채집 셀 관리자 — 공유 · 사람별 · 두 번 · 시간 · 아침 · 세이브 | ① `Grimoire.Dressing.HarvestRespawn` | ✅ 11-18 | | 자동화 로그 |
| QA-MDW-005 | R13 | 복제 설정 · 클라이언트 모습 | ① `Grimoire.Dressing.Replication` | ✅ 11-18 | | 자동화 로그 |
| QA-MDW-006 | — | 다른 시스템 회귀 없음 | ① 자동화 전체 `Grimoire` | ✅ 11-18 — 195/195(앞서 189 + 새 6) | | 자동화 로그 |
| QA-MDW-010 | — | 배치 수 · 비우는 곳 | ② `meadow_place.py` 로그 「개수」 · `Saved/MeadowPlace/report.json` | ✅ 11-18 — 소품 140(D01 16 · D02 24 · D03 12 · D04 26(7 곳) · D16 18 · D20 10 · D21 20 · D29 14) · 채집점 80(셀 17) · 꽃나무 10 · 꽃 띠 30(인스턴스 524). 탑에서 가장 가까운 것 260 m, 전망대 터 안 0, 땅 높이 4.5 m 아래 0. 첫 실행은 마른 풀 15 · 등잔 3 곳 · 모닥불 8 · 떠 있는 돌 4 → 규칙을 넓혀 채웠고, 꽃이 바닷가 모래에 놓여 해안선 · 땅 높이 조건을 더했다 | | 로그 · 보고서 |
| QA-MDW-011 | — | 다시 돌려도 같은 결과(쌓이지 않음) | ② `meadow_place.py` 두 번 → 외부 액터 파일 수 | ✅ 11-18 — 「지난 MeadowDress 액터 157개 걷음 · 외부 액터 파일 157개 지움」, 맵 외부 액터 파일 2,019 → 2,176 그대로(다섯 번 돌림) | | 로그 |
| QA-MDW-020 | R13 | 2인: 상태 복제 · 클라이언트 F 채집 · 사람별 책장 · 클라이언트 앞 픽업 저절로 줍기(11-30) · 아침엔 그대로 · 게임 3일 뒤 재생(11-30) · 남의 우선권 10초 · 안 주운 것 사라짐 복제(12-01) | ② `Scripts/Dressing/net_check_meadow.ps1` | ✅ 12-01 — `NETCHECK_RESULT fail=0`(21 항목 — QA-MDW-070). ✅ 11-30 — `NETCHECK_RESULT fail=0`(13 항목: 서버 「저절로 줍기: GrimPlayerCharacter_1 ← Herb × 2」 · 클라이언트 가방 덤프 `Herb×2` · 서버 「게임 3.52 일 — 1 점이 다시 났다」). 첫 시도는 다른 세션의 빌드(UBT)가 돌아 두 게임이 시작에서 멈춰 전부 실패 — 빌드가 끝난 뒤 다시. ✅ 11-18 — `NETCHECK_RESULT fail=0`(11 항목). 첫 실행은 1 실패 — 같은 PC 두 인스턴스가 같은 PlayerId 를 읽어 호스트도 「주웠다」로 보였다 → 스크립트에 `-GrimPlayerId` 를 따로 | | `Saved/NetCheckMeadow/*.log` |
| QA-MDW-030 | R16 | D01 바람솜꽃 — 바람에 솜이 흩날리고 줄기만 남는다 | ③ `shoot_meadow.ps1` `meadow-D01-before/after` | ✅ 11-18 — 솜이 사라지고 줄기만, 솜씨앗 픽업. 흩날리는 솜 이펙트는 그림에서 거의 안 보인다(작다) | | 그림 |
| QA-MDW-031 | R16 | D02 마른 풀 — 불이 붙고, 다 타면 재 자국 | ③ `meadow-D02-before/after` · `meadow-D02-burnt` | ✅ 11-18 — 누런 풀 → 불꽃 → 재 자국 + 돌 픽업 | | 그림 |
| QA-MDW-032 | R16 | D03 목마른 들꽃 — 물에 핀다 | ③ `meadow-D03-before/after` | ⏸ 11-18 — 핀 뒤 크기 · 자세가 바뀌고 나비가 오고 꽃잎 픽업. 시든 색(갈색)은 안 난다 — 팩 꽃 재질이 꽃잎을 못 물들인다([Q205](../spec/decisions#미결-질문)) | | 그림 — **12-01 Q205: 시든 꽃이 갈색, 핀 꽃이 구역 색(분홍)으로 바뀐다 ✅** (`meadow-D03-close2-before/after`, 자체 꽃 재질 `M_GrimFlower`) |
| QA-MDW-033 | R04 | D04 돌 등잔(황혼) — 불이 켜진다 | ③ `meadow-D04-before/after` | ✅ 11-18 — 그 줄의 등잔 둘에 불꽃 · 빛(늦은 오후 0.62 — 황혼은 자동 노출로 하얗게 날아가 쓰지 않음) | | 그림 |
| QA-MDW-034 | R04 | D20 식은 모닥불(황혼) — 다시 탄다 | ③ `meadow-D20-before/after` | ✅ 11-18 — 돌 고리에 큰 불꽃 · 빛 | | 그림 |
| QA-MDW-035 | R14 | D16 나비(낮) — 바람에 흩어진다 | ③ `meadow-D16-before/after` | ✅ 11-18 — 나비 여럿 → 7.5 초 뒤 없음 | | 그림 |
| QA-MDW-036 | — | D21 책장 — 센 바람에 날려 간다 | ③ `meadow-D21-before/after` | ✅ 11-18 — 4.8 m 날려 감 | | 그림 |
| QA-MDW-037 | — | D29 떠 있는 돌 — 충격에 튕긴다 | ③ `meadow-D29-before/after` | ✅ 11-18 — 위로 튄 돌(0.35 초 뒤) | | 그림 |
| QA-MDW-038 | R03 | D10 곁가지 · 돌멩이 — F 로 거두면 사라진다 | ③ `meadow-D10-branch-*` · `meadow-D10-pebble-*` | ✅ 11-18 — 가지 · 돌이 사라지고 로그 「거둠 — Wood ×1(가방 1)」 · 「Stone ×1」. 풀에 묻혀 잘 안 보여 곁가지를 1.4~1.8 배로 키웠다 | | 그림 · 로그 |
| QA-MDW-039 | — | D26 꽃나무 · D27 꽃밭 — 초원 전경 | ③ `meadow-vista-*` | ⏸ 11-18 — 흰 꽃나무는 언덕 위에서 멀리 보인다. 꽃 띠는 색이 팩 원래 색이라 구역 색이 안 난다([Q205](../spec/decisions#미결-질문)) | | 그림 — **12-01 Q205: 꽃 띠 꽃잎이 띠 색으로 물든다 ✅** (`meadow-D27-*-close2`) |
| QA-MDW-040 | — | 성능 — 예산 안(꾸밈 몫: 드로 콜 +300 · GPU +0.5 ms · 틱 없음 · 복제 액터 100 m 안 40) | ④ `measure.ps1` 전 · 후 | ✅ 11-18 — 드로 콜 최대 +227(몫 300 안) · GPU 4.07~4.26 ms · 틱 없음 · 대역폭 그대로. 복제 객체 90 → 247 은 예산 300 안이지만 여유가 줄었다(아래) | | `Saved/Perf/meadow-*/summary.md` |
| QA-MDW-060 | R16 · R03 | 저절로 줍기 — 2 m 안 · 0.6초 뒤 · 더 가까운 사람 · 멀면 남음 · 버린 사람 3초 · 친 사람 10초 우선(F 도) · 가방 참은 땅에 남고 알림 한 번 · 마스코트 길(CollectPickup) | ① `Grimoire.Items.AutoPickup` | 모두 기대대로 | ✅ 11-30 | 자동화 로그 |
| QA-MDW-061 | R16 | 공격 채집 — 사과나무: 약한 바람(0.4)엔 그대로, 벤투스 끝 세기(0.6) · 기본 공격에 사과 2~3 · 나뭇가지 1~2 가 나무 둘레 3 m 땅에(가방엔 안 옴), 10 m 밖에선 안 줍고 가까이 가면 저절로 가방에 | ① `Grimoire.Dressing.AppleTree` | 모두 기대대로 | ✅ 11-30 | 자동화 로그 |
| QA-MDW-062 | R03 | 다시 나기 — 자원은 아침이 아니라 게임 3일 뒤(2.9 일엔 아직), 세계 공유, 수집품(사람별)은 100일 뒤에도 안 남, 등잔만 아침 | ① `Grimoire.Dressing.HarvestRespawn` · `.PropReact` · `.Tables` · `.Replication` | 모두 기대대로 | ✅ 11-30 | 자동화 로그 |
| QA-MDW-063 | R03 | 세이브 · 서버 재시작 뒤에도 재생 일 그대로(절대 게임 일 — 시간 서브시스템이 누적 일수 저장), v1 세이브는 읽은 때부터 3일, 세이브를 읽을 때 보상이 또 떨어지지 않음 | ① `Grimoire.Dressing.AppleTree` · `.HarvestRespawn` 의 세이브 왕복 | 모두 기대대로 | ✅ 11-30 | 자동화 로그 |
| QA-MDW-064 | R16 | 사용자 예 그대로 — 게임에서 벤투스로 10 m 밖 사과나무를 치고, 떨어진 것에 다가가 저절로 줍기 | ③ `Scripts/Dressing/shoot_apple.ps1`(`L_OpenBeta` 큰길 200 m 에 콘솔로 나무 스폰 — 맵 파일은 안 고침) | 열매가 사라지고 땅에 사과 · 가지, 다가가면 「얻음」 · 땅이 빈다, 3일 뒤 열매 다시 | ✅ 11-30 | 아래 그림 · 로그 |
| QA-MDW-065 | R13 | 성능 — 떨어진 아이템 복제 · 저절로 줍기 타이머가 예산 안 | ④ `measure.ps1 -Only Render` · `-Only Net` | 드로 콜 · 복제 객체 · 대역폭 · 서버 틱이 전과 같은 범위 | ✅ 11-30 | 아래 「성능 (11-30)」 |
| QA-MDW-066 | — | 다른 시스템 회귀 없음 | ① 자동화 전체 `Grimoire` | 모두 통과 | ✅ 11-30 | 자동화 로그 |
| QA-MDW-067 | R16 | 사람 눈 — 2 m 줍기 거리 · 0.6초 · 사과나무 열매 모습(임시 솜 덩이)이 괜찮은가 | ⏸ 사람 — 게임에서 직접 | 너무 멀리서 빨려 오거나 너무 가까워야 하지 않다 | ⏸ | — |
| QA-MDW-068 | R13 | 생물 전리품 우선권(Q280) — 마지막 일격 플레이어 · 길들인 생물이 잡으면 그 주인이 10초 먼저, 환경에 죽으면 우선권 없음 | ① `Grimoire.Items.LootPriority` | 모두 기대대로 | ✅ 12-01 | 자동화 로그 |
| QA-MDW-069 | R13 | 안 주운 것 사라짐(Q284) — 게임 하루 뒤(반나절엔 그대로), 세이브 v2 는 사라질 날 그대로 · v1 은 읽은 때부터 하루 · 다른 날 기록은 그날 | ① `Grimoire.Items.PickupExpire` | 모두 기대대로 | ✅ 12-01 | 자동화 로그 |
| QA-MDW-070 | R13 | 2인 — 남이 우선권 가진 것은 클라이언트가 10초 동안 못 줍고 그 뒤 저절로, 안 주운 것이 사라지면 클라이언트에서도 사라짐 | ② `net_check_meadow.ps1`(새 8 항목) | 서버 로그 시각으로 10초 넘어서 줍기, 클라이언트 땅의 픽업 합계 0 | ✅ 12-01 | `Saved/NetCheckMeadow/*.log` |
| QA-MDW-071 | R16 | 사과나무 줄기 상자(Q282) — 폰은 줄기에 막히고 2 m 옆(갓 아래)은 지나간다, 마법 · 시야는 줄기 상자를 지나간다, F 안내 없음(Q281), 다른 소품은 줄기 상자 꺼짐 | ① `Grimoire.Dressing.AppleTree`(앞부분) | 모두 기대대로 | ✅ 12-01 | 자동화 로그 |
| QA-MDW-072 | — | 다른 시스템 회귀 없음(생물 죽음 · 픽업 세이브 v2) | ① 자동화 전체 `Grimoire` | 모두 통과 | ✅ 12-01 | 자동화 로그 |
| QA-MDW-073 | R16 | 사람 눈 — 마탑 근처 사과나무(마법탑 세션이 놓은 뒤): 처음 걷는 길에서 보이고, 바람 한 번에 열매가 떨어지고, 줄기에 부딪혀 지나가지 못한다 | ⏸ 사람 — 게임에서 직접 | 안내 글 없이도 「쏘면 떨어진다」를 알아챈다 | ⏸ | — |
| QA-MDW-074 | — | Q201 블록아웃 꽃밭 빼기 | ② `remove_blockout_flowers.py`(`GRIM_FLOWER_APPLY=1`) · `plot_q201.py` | 블록아웃 꽃밭만 빠지고 돌담 밑 꽃 · D27 띠는 남는다 | ✅ 12-01 — 무리 27(꽃 596, 무리 크기 14~30 = flower_patch 범위) 지움, 돌담 밑 84 · 한두 포기 112 남김. 드로 콜 자리마다 ±8(측정 자리에서 꽃이 거의 컬링 거리 밖) | `docs/public/qa/q201-flowers-map.png` · `Saved/Perf/q201/summary.md` |
| QA-MDW-075 | — | Q204 나비 3종 · 솜(GPT 그림) | ③ `shoot_meadow.ps1 -Only "D01\|D16" -DistScale 0.5 -Suffix -q204` | 귤빛 · 노랑 · 푸른 나비가 날갯짓, 솜 송이 텍스처 | ✅ 나비 12-01(`meadow-D16-q204-before.jpg` — 세 종이 보이고 접었다 편다) · ⏸ 솜 흩날림은 게임 그림에 못 잡음(솜이 위로 날아 화면 밖 — 텍스처만 확인 `art/meadow/textures/T_Meadow_CottonSeed.png`) | `docs/public/qa/meadow-D16-q204-*.jpg` |
| QA-MDW-074 | R16 · R13 | 맵에 놓인 마탑 근처 사과나무(N1 — `D33_AppleTree`) 2인: 호스트가 10 m 밖에서 바람(0.6) → 사과가 땅에(공격 채집) · 친 호스트 우선 10초 동안 곁의 클라이언트도 못 줍고 그 뒤 저절로 · 게임 3일 뒤 열매 · 안 주운 사과는 게임 하루 뒤 양쪽에서 사라짐 | ② `Scripts/Dressing/net_check_apple.ps1`(`L_OpenBeta`) | `NETCHECK_RESULT fail=0` | ✅ 12-01 | `Saved/NetCheckApple/*.log` |
| QA-MDW-075 | — | 사과나무를 바꾼 맵에서 튜토리얼이 그대로(탑 동쪽 앞마당 동선) | ② `Scripts/Tutorial/check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta`(130 초) | 18/18 · PASS | ✅ 12-01 | `Saved/NetCheck/tutorial.log` |
| QA-MDW-076 | R16 · R13 | 농가 터 다섯을 더한 여덟 그루가 모두 반응한다 — 종류마다 바람에 그 종류 나무가 모두 사과를 떨구고(호스트 우선 10초 · 3일 뒤 열매 · 하루 뒤 사라짐), 튜토리얼 그대로 | ② `net_check_apple.ps1 -PropId` `D33_AppleTree` · `D33_AppleTree2` · `D33_AppleTree3` · `check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta` | 세 판 모두 `fail=0`, 보상 낸 나무 3 · 3 · 2, 튜토리얼 18/18 | ✅ 12-01 | `Saved/NetCheckApple/*.log` |
| QA-MDW-077 | R13 · R16 | 첫 얻는 곳 2인(Q335 · Q336) — 호스트가 기본 공격으로 깬 금 간 항아리의 솔은 곁의 클라이언트가 10초 뒤에야 저절로 줍고, 흔든 들벌 둥지의 꿀이 양쪽에 보이고, 클라이언트 F 로 허브 · 깨움콩 씨앗 · 소금이 바로 가방에, 게임 3일 뒤 항아리가 다시 | ② `Scripts/Dressing/net_check_gather.ps1`(`L_M1_Sandbox`) | `NETCHECK_RESULT fail=0`(17 항목, 우선권 간격 ≥ 9.5 초) | ✅ 12-01 | `Saved/NetCheckGather/*.log` |
| QA-MDW-078 | R16 · R03 | 표 · 규칙(Q335 ~ Q337): 채집점 여섯 행 · 항아리는 바람에 안 깨지고 기본 공격에 깨져 솔 한 무더기 · 빈 항아리 · 둥지 꿀, 팔기 값(책 · 장비 · 화폐 0, 상점 값의 1/4 이하), 완드를 내는 레시피 없음 · 쓰임 없던 재료가 모두 쓰임, 참나무 완드 = 시험 보상 · 상점, 퀘스트 솔 · 아이템 보상 문법, 지은 냄비 · 솥 · 꾸밈(구조 · 표 상자) | ① `Grimoire.Dressing.FirstSources` · `Grimoire.Answers3.Data` · `.Stations` · `Grimoire.Items.Table` · `Grimoire.Quest.TableProblems` | 모두 통과 | ✅ 12-01 | 자동화 로그 |
| QA-MDW-079 | R13 | 튜토리얼이 그대로 끝나고 끝 보상 솔 30 이 가방에(Q335 ②) | ② `Scripts/Tutorial/check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta` | **PASS**(튜토리얼 · 시험 둘 · 사냥꾼 첫 등장 · 정화 의식 모두 OK) · 서버 로그 「퀘스트 Tutorial 보상 Solidus ×30」 | ✅ 12-01 | `Saved/NetCheck/tutorial.log` — 퀘스트 보상 로그 넷(튜토리얼 30 · 2서클 50 + 참나무 완드 · 3서클 80 · 사냥꾼 40) |
| QA-MDW-081 | R13 · R16 | 맵에 놓인 첫 얻는 곳 2인(마법탑 갈래 `113b1bbf` — 71 곳): 놓인 항아리 12 를 호스트가 기본 공격으로 → 첫 항아리 곁 클라이언트는 솔을 10초 뒤에 저절로, 둥지 셋 흔들어 꿀(클라이언트를 둥지 곁으로 데려가 복제 확인), 놓인 허브 · 덤불 · 소금 바위 곁으로 옮겨 F → 바로 가방, 3일 뒤 첫 항아리 둘레가 처음 모습. 튜토리얼 그대로 | ② `net_check_gather.ps1 -Placed`(`L_OpenBeta`) · `check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta` | `fail=0`(17) · 튜토리얼 18/18 | ✅ 12-01 | `Saved/NetCheckGather/*.log` |
| QA-MDW-082 | R16 | 액터마다 처음 상태(12-09 — 유적 회랑의 켜진 돌 등잔): 덮어쓰기를 켠 D04 는 켜진 채 시작하고, 물에 꺼지면 처음이 아니며 아침에 다시 켜진다. 표대로인 D04 는 꺼진 채 시작해 아침에 꺼진다. 꺼진 채 저장 → 켜진 채 시작하는 등잔에 읽으면 꺼진 채 · 그 아침에 켜짐, 켜진 채 저장하면 켜진 채. 빈 태그 덮어쓰기(D03)는 시들지 않은 채가 처음. 세 속성은 처음만 복제 | ① `Grimoire.Dressing.InitialOverride`(`claude/dungeon-props-50cd35`) | 모든 단언 통과 | ✅ 12-09 — `Grimoire.Dressing.InitialOverride` Success(Dressing · Dungeon · Boss 20/20, EXIT CODE 0). 맵에서 회랑 돌 등잔에 쓰는 것은 갈래 R 이 합친 뒤 | `Saved/QA/props-tests.log` |
| QA-MDW-083 | R16 | 바람솜 막 `D01_CottonVeil`(12-09 — 던전 별빛 신전): 처음엔 폰을 막고 바람 0.5 이상에 걷히면(몸이 숨음) 지나갈 수 있다. 다시 나지 않는다. 몸이 숨지 않는 바뀐 모습(켜진 등잔)은 그대로 막는다 | ① `Grimoire.Dressing.Veil` | 모든 단언 통과 | ✅ 12-10 — 테스트 통과 | `Saved/QA/props-tests.log` |
| QA-MDW-084 | R16 | 다 탄 · 걷힌 소품은 락온 후보가 아니다(12-10): `bAltHidesBody` 행이 바뀐 모습(다 탄 마른 풀 · 걷힌 막)이면 소프트 락온이 잡지 않는다. 켜진 등잔(몸이 남음)은 잡는다 | ① `Grimoire.Dressing.Veil` ② 신전 덩굴 문 1인 판(R — 덩굴 셋을 태운 뒤 불의 인장을 쏨) | 테스트 통과. 판: 다 탄 덩굴에 헛맞지 않는다 | ✅ 12-10 — 테스트 통과(32/32), 신전 판은 R | `Saved/QA/props-tests.log` |
| QA-MDW-080 | R16 | 사람 눈 — 맵에 놓인 항아리 · 둥지 · 채집 풀 · 소금 바위(마법탑 갈래가 `gather_place.py` 로 세운 뒤): 자리가 자연스럽고 길에서 보이는가, 둥지 임시 몸(구)이 너무 튀지 않는가 | ⏸ 사람 — 배치 뒤 | — | ⏸ | — |
| QA-MDW-050 | R16 | 실제 마법으로 쏘아 보기(손맛) · F 안내 글 | ⏸ 사람 — 게임에서 벤투스 · 플라미스 · 아쿠엘 · 기본 공격을 소품에 | 소프트 락온이 잡히고 반응이 위 그림대로, F 안내 「줍기 — 곁가지」 · 「줍기 — 낡은 책장」 | ⏸ | — |

## 결과

전 · 후 그림은 `Scripts/Dressing/shoot_meadow.ps1`(배치 보고서의 자리마다, 1600×900). 동그라미는 소프트 락온 표식.

| 요소 | 전 | 후 |
|---|---|---|
| D01 바람솜꽃 — 바람 | ![](/qa/meadow-D01-before.jpg) | ![](/qa/meadow-D01-after.jpg) |
| D02 마른 풀 — 불 | ![](/qa/meadow-D02-before.jpg) | ![](/qa/meadow-D02-after.jpg) |
| D02 다 탄 뒤 | ![](/qa/meadow-D02-burnt.jpg) | |
| D03 목마른 들꽃 — 물 | ![](/qa/meadow-D03-before.jpg) | ![](/qa/meadow-D03-after.jpg) |
| D04 돌 등잔 — 불 | ![](/qa/meadow-D04-before.jpg) | ![](/qa/meadow-D04-after.jpg) |
| D20 식은 모닥불 — 불 | ![](/qa/meadow-D20-before.jpg) | ![](/qa/meadow-D20-after.jpg) |
| D16 나비 — 바람 | ![](/qa/meadow-D16-before.jpg) | ![](/qa/meadow-D16-after.jpg) |
| D21 책장 — 센 바람 | ![](/qa/meadow-D21-before.jpg) | ![](/qa/meadow-D21-after.jpg) |
| D29 떠 있는 돌 — 충격 | ![](/qa/meadow-D29-before.jpg) | ![](/qa/meadow-D29-after.jpg) |
| D10 곁가지 — F | ![](/qa/meadow-D10-branch-before.jpg) | ![](/qa/meadow-D10-branch-after.jpg) |
| D10 돌멩이 — F | ![](/qa/meadow-D10-pebble-before.jpg) | ![](/qa/meadow-D10-pebble-after.jpg) |

| D26 외딴 꽃나무(흰빛, 언덕 위) | D27 꽃 띠(서쪽) | 마탑 구간 전경(서쪽 하늘) |
|---|---|---|
| ![](/qa/meadow-D26.jpg) | ![](/qa/meadow-D27-pink.jpg) | ![](/qa/meadow-vista-west.jpg) |

**사람 눈으로 고친 것(그림을 보고)**

| 회차 | 본 것 | 고친 것 |
|---|---|---|
| 1 | 솜꽃 · 등잔 · 곁가지가 회색 — 메시 재질 칸이 비었다 | `StaticMesh.set_material` 로(파이썬 배열 원소 고치기는 복사본만 바뀜) |
| 1 | 「전」 그림이 이미 반응한 뒤, 「후」 그림이 다음 자리 | 지연 명령이 맵 로딩 전부터 세고, 이름 붙은 ViewFrom 은 4 초 뒤에 찍는다 — 시간표를 다시 짬 · 몇 번째 대신 보고서 좌표로 |
| 1 | 황혼 그림이 하얗게 날아감 | 자동 노출(BUG-008 계열) — 등잔 · 모닥불은 늦은 오후로 |
| 2 | 바람솜꽃 · 들꽃이 바닷가 모래 위 | 해안선 북쪽 20 m · 땅 높이 4 m 위만 |
| 2 | 곁가지가 풀에 묻혀 안 보임 | 1.4~1.8 배, 3 cm 들어 놓기 |
| 2 | 나비가 흩어진 「후」에도 보임 | 남은 입자 수명(5~7 초)만큼 기다려 찍기 |
| 3 | 시든 꽃 · 꽃 띠 색이 안 바뀜 | ✅ 고침(2026-12-01, Q205) — 팩 재질 대신 자체 `M_GrimFlower`(아틀라스 위 줄 꽃잎만 색 · 위치 색 지도 · `Wilt`). 첫 판은 샘플러가 텍스처 설정과 어긋나 기본 재질(회색)이었다 — 샘플러를 텍스처 설정에서 고른다 |

### 성능

`Scripts/Perf/measure.ps1 -Label meadow-before` (배치 전) · `-Label meadow-after` (배치 뒤), 같은 바이너리 · 같은 자리. **「전」 측정 때는 다른 세션의 언리얼이 하나 더 돌고 있었다**(스크립트 경고) — 그래서 프레임 · GPU ms 는 「후」가 오히려 빠르게 나와 비교에 쓰지 않는다. 드로 콜 · 복제 객체 · 대역폭은 다른 프로세스와 상관이 없어 그대로 비교한다.

| 자리 | 드로 콜 전 → 후 | GPU ms 후 | 프레임 ms 후 | 메모리 MB 전 → 후 |
|---|---|---|---|---|
| door | 1,084 → 1,117 (+33) | 4.21 | 5.30 | 2,873 → 2,907 |
| path200 | 987 → 1,028 (+41) | 4.19 | 5.19 | 2,957 → 2,967 |
| hilltop | 856 → 906 (+50) | 4.07 | 5.17 | 2,937 → 2,968 |
| pond | 989 → 1,032 (+43) | 4.26 | 5.31 | 2,963 → 3,066 |
| valley | 534 → 534 (0) | 4.17 | 5.26 | 2,957 → 3,084 |
| creatures | 1,087 → 1,210 (+123) | 4.15 | 5.23 | 2,968 → 3,102 |
| rain | 981 → 1,208 (+227) | 4.25 | 5.22 | 2,955 → 3,097 |

| 네트워크(서버, 가만히) | 전 | 후 |
|---|---|---|
| 복제 객체 · 활성 | 90 · 67 | 247 · 219 |
| 연결당 보냄 kB/s(가만히 · 비) | 2.61 · 4.79 | 2.61 · 5.11 |
| 서버 월드 틱 ms | 1.47 | 0.86 |

판정(꾸밈 몫 예산 — [스펙 「성능 예산 안의 상한」](../spec/meadow-dressing#성능-예산-안의-상한)):

- **드로 콜 ✅** — 늘어난 것 최대 +227(rain 자리, 비 쪽 길가 등잔 줄 · 꽃 띠 · 나비가 한 화면에), 몫 +300 안. 가장 많은 자리 1,210 / 예산 2,000. 꽃 띠 · 꽃나무는 폴리지(종류 11, 몫 16 안), 채집점은 셀마다 ISM 종류 하나씩.
- **GPU ✅** — 후 4.07~4.26 ms / 예산 7 ms(전 값은 다른 프로세스 때문에 못 씀 — 지난 실측 4.18~4.86 ms 와 같은 범위).
- **게임 스레드 ✅** — 소품 · 셀 모두 틱 없음(떠 있는 돌이 튈 때 1.2 초만). 게임 ms 2.76~3.17.
- **복제 ⚠ 예산 안이지만 여유가 줄었다** — 서버 복제 객체 90 → 247(+157 = 이 작업의 액터 전부, 맵에 놓인 액터라 처음 한 번은 다 보낸다). 예산 300 안. 모두 휴면이라 대역폭은 그대로(가만히 2.61 kB/s). 2차 묶음을 더하기 전에 ① 셀의 관련 거리(지금 400 m) 줄이기 ② 반응이 없는 꾸밈(나비)을 복제하지 않는 클라이언트 전용 액터로 바꾸기를 먼저 한다.
- **메모리** +30~140 MB(자리마다 다름 — 메시 8 · 텍스처 2 · 재질, 나머지는 스트리밍 차이).

### 채집 · 줍기 · 다시 나기 (2026-11-30, `claude/gather-rules-53b77d`)

Q151 · Q153 · Q154 확정 반영([초원 꾸밈 구현 — 채집 · 줍기 · 다시 나기](../systems/meadow-dressing#채집-·-줍기-·-다시-나기-q151-·-q153-·-q154-—-2026-11-30)).

- 2인(`net_check_meadow.ps1`): 13/13 — 클라이언트 앞 1.5 m 에 떨어진 허브를 서버가 저절로 주워 클라이언트 가방에(복제), 남이 친 솜씨앗 · 2 m 밖의 들꽃잎은 땅에 남음, 아침엔 그대로 · 게임 3일 뒤 곁가지 · 솜꽃 · 들꽃이 다시.
- 자동화: `Grimoire.Dressing` · `Grimoire.Items` 17/17(새 `Grimoire.Dressing.AppleTree` · `Grimoire.Items.AutoPickup` 포함, 첫 실행 통과), 전체 `Grimoire` **211/211**.
- 사용자 예(`Scripts/Dressing/shoot_apple.ps1`, `L_OpenBeta` 큰길 200 m — 나무는 콘솔 스폰, 맵 파일 안 고침): 벤투스 스킬북을 읽고 **실제 시전**(`Grim.Magic.Cast Breeze` — 「발동=1」)으로 10 m 밖 사과나무를 쳤다 → 로그 「보상 Apple ×1 … 먼저」 셋 · 「Wood ×1」 둘(친 사람 우선권 키) → 나무 둘레를 걸으니 「저절로 줍기: … ← Apple × 1」 다섯 번 · 가방 덤프 `Apple×3 · Wood×2`, 땅에 남은 것 없음 → `Grim.Meadow Respawn 3.01` 로 「다시 났다」. 첫 실행에서는 걸음 자리에서 2 m 밖에 떨어진 나뭇가지 하나가 땅에 그대로 남았다(멀면 안 줍는다 — 기대대로) — 걸음 자리를 하나 더해 다시 찍었다.
- 그림에서 떨어진 사과 · 가지가 어두운 기본 도형으로 보이는 것은 원래 픽업 모양(엔진 기본 도형 — 아트 전 임시)이다. 이 작업에서 바꾸지 않았다.

#### 성능 (11-30 — `Saved\Perf\gather-after\` · `gather-after-net\`)

`measure.ps1 -Label gather-after -Only Render` · `-Label gather-after-net -Only Net`. **두 번 다 다른 세션의 언리얼이 2~3 개 돌고 있었다**(스크립트 경고) — 프레임 · GPU · 스레드 ms 는 흔들려 전후 비교에 쓰지 않는다. 드로 콜 · 복제 객체 · 대역폭은 다른 프로세스와 상관이 없어 본다. 비교 기준은 같은 맵의 마지막 통합 측정 `merge-1119c`([QA — 성능](./perf)).

| 항목 | merge-1119c | 이 브랜치 | 판정 |
|---|---|---|---|
| 드로 콜(자리 7) | 558 ~ 1,233 | 561 ~ 1,474 | ✅ 2,000 안. 늘어난 것은 11-19 뒤 합쳐진 탑 2판 등 — 이 작업은 맵에 아무것도 놓지 않았다(사과나무는 콘솔 스폰만) |
| 서버 복제 객체 · 활성 | 246 ~ 263 | 273 ~ 290 · 238 ~ 244 | ⚠️ 300 안, 여유 10. 측정 중 픽업 0 개(로그) — 이 작업의 몫이 아니다. 픽업 복제 설정(복제 · 4 Hz · 움직임 복제 끔)도 그대로 |
| 연결당 보냄 kB/s(가만히 · 생물 · 비) | ≤ 5.1 | 2.04 · 4.22 · 3.78 | ✅ 15 안 |
| 저절로 줍기 비용 | — | 서버 타이머 0.25 초 하나 · 폰 × 등록 픽업 거리 비교(픽업 0 이면 바로 끝) · 겹침 이벤트 없앰 | ✅ 틱 · 복제 추가 없음 |

공격 채집 한 번에 픽업이 2~5 개(사과나무) 생겼다가 주우면 사라진다 — 떨어진 동안만 복제 객체가 늘어난다. 줍지 않고 두면 계속 남는 것(원래 동작)은 복제 여유가 10 인 지금 신경 쓸 일이라 [Q284](../spec/decisions#미결-질문)로 올렸다.

| 1 전 — 사과가 달린 나무, 오른쪽 아래가 플레이어(10 m) | 2 벤투스 뒤 — 열매가 사라지고 밑동 둘레에 사과(공) · 가지(원통) |
|---|---|
| ![](/qa/meadow-apple-1-before.jpg) | ![](/qa/meadow-apple-2-dropped.jpg) |

| 3 가까이서 — 땅에 떨어진 것 | 4 다가가 걸은 뒤 — 저절로 주워 비었다(오른쪽이 플레이어) | 5 게임 3일 뒤 — 열매가 다시 |
|---|---|---|
| ![](/qa/meadow-apple-3-dropped-near.jpg) | ![](/qa/meadow-apple-4-collected.jpg) | ![](/qa/meadow-apple-5-respawned.jpg) |

### 채집 답 Q280~Q284 (2026-12-01, `claude/gather-rules-53b77d` 2차)

[초원 꾸밈 구현 — 채집 · 줍기 · 다시 나기](../systems/meadow-dressing#채집-·-줍기-·-다시-나기-q151-·-q153-·-q154-—-2026-11-30) · [벌목 · 채광 설계](../systems/meadow-dressing#벌목-·-채광-q281-—-설계).

- 자동화: 전체 `Grimoire` **237/237**(새 `Grimoire.Items.PickupExpire` · `.LootPriority`, `Grimoire.Dressing.AppleTree` 에 줄기 상자 · 안내 없음). 처음 `LootPriority` 는 시험 쪽 실수로 실패 — 시험 플레이어에 컨트롤러 · 이름이 없어 PlayerId 가 비었다(게임 코드 아님) → 시험에 컨트롤러 · 이름을 줬다.
- 2인(`net_check_meadow.ps1`): **21/21**. 새 8 항목 — 클라이언트 앞에 남(키 `Nobody`)의 우선권이 붙은 소금은 클라이언트 화면에 그대로 있다가 서버 로그 시각으로 **10.1초 뒤** 저절로 줍기 · 클라이언트 가방 `Salt×1`, 호스트 앞 20 m 의 돌은 클라이언트에 보였다가 `Grim.Items.ExpireNow 1.01` 에 서버 「아무도 안 주워 사라졌다」(남은 솜씨앗 · 꽃잎도 함께 넷) → 클라이언트 「땅의 픽업 합계 = 0」. 첫 실행 3 실패는 새 콘솔 명령의 실수(「Nobody」를 원격 플레이어로 읽음)와 스크립트 패턴(명령줄 줄을 먼저 잡음) — 둘 다 고쳐 다시.
- 성능: 측정은 돌리지 않았다 — 더한 것은 서버 5초 타이머 하나(등록된 픽업 수만큼 날짜 비교)와 소품마다 꺼진 상자 컴포넌트 하나(사과나무만 켜짐). 사라짐은 복제 객체를 줄이는 쪽이다(11-30 여유 10 의 대책).
- 그림: 없음(겉모습이 바뀐 것은 줄기 상자 — 보이지 않는다). 마탑 근처 사과나무가 놓이면 QA-MDW-073 으로 사람 눈.
- main `24906f7a` 를 합친 뒤 다시(12-01): 빌드 통과 · 자동화 전체 `Grimoire` **237/237** · 2인 **21/21**(우선권 10.2초).

### 마탑 근처 사과나무 연결 (2026-12-01, main `6600d68d` 위)

마법탑 갈래가 세운 사과나무 셋(정적 몸 · 열매)을 `attach_apple_trees.py` 로 반응 소품 D33 셋으로 바꿨다([구현 — 사과나무](../systems/meadow-dressing#사과나무-d33-—-공격-채집-예)).

- 맵 파일: `L_OpenBeta` 외부 액터 — 정적 6 개 지움(N1 · N2 · S1 의 몸 · 열매) · 반응 소품 3 개 새로(`AppleTree_N1` · `_N2` · `_S1`). 다른 맵 액터는 안 바뀜(커밋에서 확인).
- 표: `D33_AppleTree` 몸 · 열매를 `SM_GrimApple1` · `_Fruit` 로, 변형 `D33_AppleTree2` · `D33_AppleTree3` 더함. 맞는 상자 · 줄기 상자는 메시 경계 · 줄기 캡슐을 에디터에서 재어 정했다.
- 자동화 전체 `Grimoire` **244/244**(main 의 새 시험 포함, `Dressing.AppleTree` · `.Tables` 그대로 통과).
- 2인(`net_check_apple.ps1`, QA-MDW-074) **12/12**: 호스트 바람 → 「보상 Apple … 먼저」 · 클라이언트 덤프에 빈 나무(alt=1) · 땅의 사과 셋 → 곁의 클라이언트가 떨어진 뒤 **10.2초**에 처음 저절로 줍기 · 가방에 사과/나뭇가지 → `Respawn 3.01` 에 「다시 났다」 · 클라이언트 마지막 덤프에 빈 나무 없음 → `ExpireNow 1.01` 에 남은 사과 넷 「사라졌다」 · 클라이언트 마지막 덤프에 사과 · 나무 픽업 0. 첫 실행의 1 실패는 판정 쪽(덤프는 처음 상태로 돌아간 소품을 적지 않는다 — 「마지막 덤프에 그 나무 줄이 없음」으로 고침).
- 튜토리얼 `L_OpenBeta`(130 초, QA-MDW-075) **18/18 PASS**.

### 첫 얻는 곳 · 솔 · 제작 범주 (2026-12-01 — Q335 ~ Q337, main `c500f77b` 위)

[채집물 · 획득물](../spec/items-sources) · [구현 — 첫 얻는 곳](../systems/meadow-dressing#첫-얻는-곳-q335-·-q336-—-항아리-·-둥지-·-채집-풀).

- 자동화: 전체 `Grimoire` **250/250**(새 `Grimoire.Dressing.FirstSources` · `Grimoire.Answers3.Data` · `.Stations`, 고친 `Items.Table`(SellSol) · `Quest.TableProblems`(보상 칸)).
- 2인(`net_check_gather.ps1`, QA-MDW-077) **17/17** — 솔 우선권 10.2 초. 첫 판은 항아리를 클라이언트 **뒤**에 세워 솔이 항아리 너머(클라이언트에서 2.2 m — 줍기 반경 2 m 밖)에 떨어져 실패 → 소품은 플레이어를 보고 서므로 앞에 세우게 스크립트를 고침(게임 규칙 문제 아님). 소금 바위 2 m 점도 손이 안 닿아 1.6 m 로.
- 튜토리얼 `L_OpenBeta`(QA-MDW-079) **PASS**(튜토리얼 · 시험 둘 · 사냥꾼 첫 등장 · 정화 의식 모두 OK).
- 배치 좌표: `gather_place.py` 자리만(`GRIM_GATHER_DRY=1`) — 항아리 12 · 둥지 3 · 허브 18 · 마나초 8 · 수초 12 · 밀 6 · 덤불 6 · 소금 바위 6 모두 채움(소금 바위 땅 0.4 ~ 2.4 m). 맵에 놓기는 마법탑 갈래(좌표를 넘김) — 놓인 뒤 QA-MDW-080.

### 맵에 놓인 첫 얻는 곳 확인 (2026-12-01, main `51ac125c` + 마법탑 갈래 `113b1bbf` 의 맵 파일)

마법탑 갈래가 `gather_place.py` 로 71 곳을 세웠다(항아리 12 · 둥지 3 · 허브 18 · 마나초 8 · 수초 12 · 밀 6 · 덤불 6 · 소금 바위 6, 셀 12 — 좌표가 넘긴 표와 2 cm 안). 그 커밋의 맵 외부 액터 · 오브젝트 31 개만 이 워크트리에 잠시 꺼내(커밋하지 않음) 확인했다.

- 2인 `net_check_gather.ps1 -Placed`(QA-MDW-081) **17/17** — 솔 우선권 10.2 초. 놓인 것은 서로 수백 m 떨어져 클라이언트에는 **곁(넷 관련 거리 안)의 것만 복제**된다: 처음엔 둥지 꿀(600 m 밖)이 안 보였고, 지나쳐 온 항아리 다섯(550 m 밖)은 3일 뒤에도 깨진 채로 남아 실패 → 확인할 곳마다 클라이언트를 데려가고, 마지막 검사는 첫 항아리 둘레 50 m 만 센다(돌아온 곁의 항아리 둘은 처음 모습으로 복제됨 — 게임 문제 아님). 서버 · 클라이언트 시계가 1~2 초 어긋나 이동 간격은 4 초. `Grim.Meadow Go` 가 채집점 종류(`D12_Herb` …)도 받게 했다.
- 튜토리얼 `L_OpenBeta` **18/18 PASS**(놓인 것이 탑 둘레 240 m 밖이라 동선 그대로). 샌드박스 판 `net_check_gather.ps1` 도 다시 `fail=0`.

### 농가 터 사과나무 다섯 (2026-12-01, main `64642675` 위)

채집 갈래가 좌표를 정하고(풍차 농가 F1 ~ F3 · 작은 농가 SF1 · SF2) 마법탑 갈래가 `apple_trees.py` 로 세운 뒤 `attach_apple_trees.py` 로 반응 소품이 됐다(맵의 사과나무 여덟 — `D33_AppleTree` 셋 · `D33_AppleTree2` 셋 · `D33_AppleTree3` 둘).

- 2인(`net_check_apple.ps1`, QA-MDW-076) 종류별 세 판 **12/12 · 12/12 · 12/12** — 바람이 그 종류 나무 모두에 닿아 보상을 낸 나무 3 · 3 · 2(여덟 모두), 곁의 클라이언트는 10.0 ~ 10.2 초 뒤에야 저절로 줍기, 3일 뒤 열매 · 하루 뒤 사라짐 복제. `D33_AppleTree2` 첫 판은 다른 워크트리의 빌드(UBT)가 도는 중이라 게임이 시작에서 멈춰 전부 실패 — 빌드가 끝난 뒤 다시 12/12(알려진 함정).
- 농가 쪽 한 그루 곁 확인: `-PropId D33_AppleTree2`(0 째)의 클라이언트 자리가 **SF2(작은 농가 양 우리 동쪽, (18411, 23775))** — 서버 로그 「Grim.Meadow Go D33_AppleTree2 0 → V(X=18410.74, Y=23774.93)」, 그 판 12/12(우선권 10.0 초 뒤 줍기 · 3일 뒤 열매 · 하루 뒤 사라짐).
- 튜토리얼 `L_OpenBeta`(130 초) **18/18 PASS**.
- 스크립트는 `-PropId` · `-Nth` 를 받게 했다(기본 `D33_AppleTree` 0 째 — 전과 같음).

### 탑 시범 브랜치와 합친 뒤 (2026-11-18)

main(`6c285fe1`)과 `claude/tower-artstyle-3be908`(`8e7a287c`)을 이 브랜치에 합쳤다. 양쪽이 고친 `L_OpenBeta` 외부 액터 17 개는 모두 폴리지 파티션 셀(`InstancedFoliageActor`)이라 탑 쪽을 받고 `meadow_place.py` 를 다시 돌렸다 — 지난 MeadowDress 157 을 걷고 156 을 놓음(탑 쪽에서 나무 하나가 빠져 채집 셀 17 → 16), 바뀐 기존 파일은 그 셀 17 개뿐이고 탑의 다른 액터(숨김 태그 · 풀 제외 볼륨 포함)는 건드리지 않았다. 빌드 성공(유니티 묶음이 바뀌어 테스트 두 파일의 이름 겹침을 고침), 자동화 195/195, `net_check_meadow.ps1` fail=0.

| 탑 앞마당 바깥 — 탑 아트와 초원 꾸밈이 함께 | 앞마당 쪽 언덕 |
|---|---|
| ![](/qa/meadow-tower-yard.jpg) | ![](/qa/meadow-tower-yard2.jpg) |


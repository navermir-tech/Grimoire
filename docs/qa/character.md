# QA — 캐릭터 · 입력 · 조준

[QA 절차](../dev/qa) · 조작 스펙 [마법 — 완드 · 조준](../spec/magic#완드-r01). 마지막 실행 **2026-11-06**(main `a6da3f7` 기준). 「호그와트 레거시 조작」(R27 · Q29)의 키 배치는 입력 에셋을 만드는 스크립트 `Scripts/Character/make_input.py` · `Scripts/UI/make_ui_input.py` · `Scripts/Targeting/make_targeting_input.py` 가 정본이다.

다시 돌리기: `powershell -File Scripts\QA\run_all.ps1 -Only automation,controls,delivery,join` · 화면 `Scripts\QA\shoot_qa.ps1`.

## 이동 · 카메라 · 조작

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-CHR-001 | R27 | 3인칭 이동 · 지형 위 걷기 | ② `Scripts\Terrain\check_openbeta.ps1`(`Grim.Terrain.Walk` 로 북 · 동 · 북동 걷기) | 걸은 뒤 탐침 위치가 바뀌고 `MOVE_Walking`, 땅 위 | ✅ 11-06 — `[OK] 걷기 끝(떨어지지 않음)` | `Saved\TerrainCheck\openbeta.log` |
| QA-CHR-002 | R27 | 키 배치: 좌클릭 = 기본 공격, 1~4 = 슬롯 시전, 휠 = 세트 바꾸기, F1~F4 = 세트 고르기, T = 그리모어, Shift(누르는 동안) = 달리기, Q = 프로테고 자리, Ctrl = 회피 자리, Caps Lock = 고정 락온, 우클릭(누르는 동안) = 줌인 조준 | 코드 · 스크립트 확인(입력 에셋 생성 스크립트) + ① `Grimoire.Input.Labels` · `.SpecTags` · `.SlotMath` | 스크립트 표가 스펙과 같다 | ✅ 11-06 (배치 일치) | `make_input.py` `ACTIONS` · `make_ui_input.py` `UI_ACTIONS` · `make_targeting_input.py` |
| QA-CHR-003 | R27 | 패드: R2 탭 = 기본 공격, R2 누른 채 얼굴 버튼 = 슬롯 1~4, R2 + 십자키 = 세트, 십자 → 단독 = 그리모어, L3 = 달리기 토글 | 코드 확인 — `GrimPlayerCharacter::SpellInputPressed`(R2 누른 동안 Y · B 는 프로테고 · 회피로 안 감), `GrimUISubsystem::HandleToggleInput`(R2 누른 채 → 는 그리모어를 안 엶) | 키 겹침이 코드에서 갈린다 | ✅ 11-06 (코드) · 실제 패드 ⏸ | 패드 칸 · 버튼 짝은 호그와트 확인 전(`make_input.py` 주석 「불확실」) — [Q100](../spec/decisions#미결-질문) |
| QA-CHR-004 | R26 · Q4 | 기본 공격을 배우기 전 좌클릭은 **주먹질**(볼트 없음) | ④ `net_check_controls.ps1` 45초 | 서버 · 클라이언트 `주먹질` | ✅ 11-06 | `controls.txt` — `[Server] 주먹질` · `[Client] 주먹질` |
| QA-CHR-005 | R26 · R31 | 기본 공격 스킬북을 읽으면 배우고 좌클릭이 기본 공격 | ④ 같은 스크립트 46~49초 | `스킬북 … 집기(DA_Spell_BasicAttack) → Learned`, 입력 덤프 `BasicAttack=BasicAttack` | ✅ 11-06 | `controls.txt` |
| QA-CHR-006 | R27 | 숫자키 1 = 슬롯 1 마법(불씨)을 **바로** 시전 | ④ 51초 `Grim.Input.Press Slot1` | 클라이언트 `Press Input.Spell.Slot1 → DA_Spell_Ember`, 가짜 볼트 즉시, 양초 `Burning=1` 양쪽 | ✅ 11-06 | `controls.txt` |
| QA-CHR-007 | R27 | 슬롯 세트 2 로 바꾸면 빈 칸, 1 로 돌아오면 첫 세 칸 = 불씨 · 물줄기 · 미풍 | ④ 69~76초 | 서버가 본 클라이언트 `세트=2 … Ember=-`, 다시 `세트=1 … Ember=Slot1 WaterJet=Slot2 Breeze=Slot3` | ✅ 11-06 | `controls.txt` |
| QA-CHR-008 | R27 | 실제 키보드 · 마우스 · 패드로 누르는 손맛(달리기 Shift · 휠 · 패드 R2 콤보) | 사람 손 | — | ⏸ 실제 장치 입력은 자동화가 안 됨(콘솔 `Grim.Input.Press` 는 같은 길을 타지만 키 이벤트는 아님) | — |
| QA-CHR-026 | R27 | 카메라 자기 숨김([설계](../systems/magic#camera-self-hide)): 벽을 등져 카메라가 캡슐 겉면 55 cm 안으로 들어오면 내 화면에서만 몸 · 완드 · 그리모어가 사라지고, 70 cm 밖으로 나가면 다시 보인다. 평소 · 줌 구도에선 숨지 않는다 | ① `Grimoire.Character.CameraSelfHide` ② 신전 E1 남서 구석(벽에서 42 cm, 북쪽을 봄)에 세운 전 · 후 그림(같은 자리, `bSelfHide` 끔 · 켬) + 로그 `카메라 자기 숨김 켬` ③ 방 가운데로 걸어 나오면 `끔` | ① 통과 ② 끔 = 허리주머니 · 옷자락이 화면을 덮음, 켬 = 벽 · 바닥만 보이고 몸 없음 ③ 몸이 다시 보임 | ✅ 12-11 — ① 통과(Character · Dungeon · Targeting 27/27) ② 구석(6368, 4192): 끔 = 허리주머니가 화면 가득, 켬 = 방 · 기둥 · 대장이 보이고 몸 없음, 로그 `켬 (캡슐 겉면 -9 cm)` ③ 방 가운데에서 `끔 (캡슐 겉면 71 cm)`, 몸 다시 보임 | `Saved\QA\play\temple_camhide_off.png` · `_on.png` · `_center.png`, 각본 `Scripts/Dungeon/play/temple_camhide.txt`(`make_temple_play.py c3 camhide`) |
| QA-CHR-027 | R27 | 카메라 자기 숨김 동안에도 내 그림자는 남는다([설계](../systems/magic#camera-self-hide)) | 신전 테라스(햇빛 드는 곳)에서 네 방향(0 · 90 · 180 · 270°, 내려봄 35°)으로 콘솔 `Grim.Camera.SelfHide 0` → 그림, `2`(늘 숨김) → 그림(`make_temple_play.py c3 camhide`) | 숨김 그림에서 몸 · 완드 · 그리모어는 없고 벽 · 바닥의 그림자는 보임 그림과 같다 | ✅ 12-11 다시 찍음(사슬 50): 180° 짝에서 숨겨도 벽 · 바닥의 사람 그림자가 보임 그림과 같다(고치기 전 판은 숨기면 그림자까지 사라짐 → `bCastHiddenShadow` 를 같이 켬). 0 · 90 · 270° 도 같음 | `Saved\QA\play\temple_camshadow_{0,90,180,270}_{show,hide}.png` |

## 조준 (R17 · R24)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-CHR-010 | R17 | 소프트 락온: 카메라 앞 원뿔 · 점수 · 우선순위(적 > 반응 사물 > 사물) · 가림 · 개수 제한 | ① `Grimoire.Targeting.Cone` · `.Score` · `.Priority.Category` · `.Priority.SortAndCap` · `.Occlusion` | 통과 | ✅ 11-06 | 자동화 153/153 |
| QA-CHR-011 | R17 · Q17 | 고정 락온 토글 · 튕겨서 옆 대상 | ① `Grimoire.Targeting.Lock.Switch` · `.Lock.Flick` | 통과 | ✅ 11-06 | 같음 |
| QA-CHR-012 | R24 | 줌인 조준: 누르는 동안/토글, 0.2초 블렌드, 이동 감속(230), 조준 방향, 대상 없이 겨눈 곳으로 곧게 | ① `Grimoire.Targeting.Zoom.*`(5) · `Grimoire.Magic.Delivery.ZoomAim` | 통과 | ✅ 11-06 | 같음 |
| QA-CHR-013 | R17 | 락온된 양초를 원격 클라이언트가 켜고 · 멀리서 키우고 · 가까이서 끈다(M1.5 완료 기준 ③) | ④ `net_check_delivery.ps1` | 양초 `Burning=1` → `2` → 없음 → 다시 켬 → 물줄기 `Wet ≥ 1`, 서버 · 클라이언트 같음 | ✅ 11-06 | `delivery.txt` — 서버 `[Bolt] DA_Spell_Ember 맞음 GrimCandle_1` … `Wet=2.00`, 클라이언트 같은 4줄 |
| QA-CHR-014 | R17 | 대상 표식(속성색 링) · 줌 조준점 · 고정 락온 카메라가 보기 좋은가 | ③ 사람 눈 | — | ⏸ 표식 · 카메라 움직임은 정지 그림으로 판단이 어렵다 — 사용자 플레이 때 | — |
| QA-CHR-025 | R27 | 소프트 락온 조준점 우선([설계](../systems/magic#aim-priority)): 조준점 9° 안의 **적과 퍼즐 표적**(액터 태그 `Grim.Target.Puzzle` + 지금 마법에 반응)이 먼저(조준점에 가까운 순), 들판 풀 · 덤불 같은 주변 소품과 생물은 예전 적 우선 | ① `Grimoire.Targeting.Priority.Aim`(곁에 적 + 조준점 퍼즐 촛불 → 촛불, 조준점 주변 풀 + 곁 적 → 적, 같은 자리 퍼즐 풀 → 풀, 퍼즐 5° · 적 1° → 적, 적이 없으면 조준점 풀, 각 안이 비면 적 먼저, 반응 없는 것은 덤 없음, 지금 대상 2° 덤) · ③ 들판 판 `run_tour.ps1 -Script Scripts/LevelDesign/play/combat_aim_blackdog.txt -Name aim_blackdog2 -Extra "0\|log LogGrimTargeting Verbose~…"`(태그 없는 마른 풀 6 · 9 m + 검은 개, 조준점을 −5 ~ −9° 로 내린 채 옆걸음하며 플라미스 10 번) | 테스트 통과, 대상이 0.3 초 안에 오가며 떨지 않음, 개가 원뿔 안에 있는 동안 풀이 잡히지 않음 | ✅ 12-10 테스트 29/29(Targeting · Interaction · Companion). 1판(덤을 반응 사물 모두에 줌): 플라미스 10 → 개 4 · 조준점 아래 풀 **3** · 바위 2 · 빗나감 1 — 들판에서 풀이 개를 가로채는 회귀(메인 검토)라 퍼즐 표적만으로 좁힘. 2판: 플라미스 10 → 개 6 · 풀 **1** · 땅 · 바위 3. 풀이 잡힌 두 때는 모두 개가 후보에서 먼저 빠진 뒤였다(대상 None → 풀, 또는 개가 곁에서 물던 때 — 원뿔 25° 밖). 개가 후보일 때 풀을 고른 적 0(규칙상 태그 없는 풀은 적을 이길 수 없다 — 테스트 ①-3). 대상 바뀜 25 초에 11 번, 떨림 없음. 3판(12-11, 겉보기 반지름 — 신전 C2 · C4): 테스트 68/68(Targeting · Interaction · Companion · Dressing · Creatures, 새 ①-5 한 줄 등잔). 플라미스 10 → 개 3 · 풀 3 · 대상 없음 4 — 풀 셋은 모두 개가 후보에 없을 때(`Grim.Targeting.LogChoice` 로그: 그 순간 후보 = 풀 · 모닥불뿐), 대상 없음은 후보가 있어도 시야가 막힌 때. 개가 보이는 후보일 때는 매번 개 — 적 락온이 나빠지지 않음(개 수는 개가 도는 자리에 따라 판마다 다름). 4판(12-11, 지금 대상 덤이 몸 위 표적을 못 이기게 — 신전 판 15 C4): 테스트 68/68(새 ①-6 둘), 플라미스 10 → 개 5 · 풀 1 · 대상 없음 4 — 풀은 그 순간 후보가 풀 · 모닥불뿐일 때. 5판(12-11, **시전할 마법 기준** — 숫자 키 시전이 고른 마법을 안 바꿔 첫 물이 엉뚱한 데 가던 것, 탑 문턱 13차): 새 ① `Grimoire.Targeting.Priority.CastSpell`(불이 골라진 채 물 시전 → 조준점 아래 물 반응 덤불이 곁의 생물을 이김, 반응 없는 사물은 덤 없음). 테스트 124/124(Targeting · Interaction · Companion · Dressing · Creatures · Magic). 검은 개 판 `aim_blackdog5`: 플라미스 10 → 개 1 · 풀 4 · 대상 없음 5 — 풀 넷은 모두 그 순간 개가 후보가 아닐 때(25° 원뿔 밖 · 후보 = 풀 · 등잔 · 모닥불뿐), 대상 없음은 개가 조준점 근처여도 시야가 막힌 때. 개가 보이는 후보일 때는 매번 개 — 시전 때 다시 고르기가 적 락온을 나쁘게 하지 않음(고른 마법 = 시전할 마법이라 규칙은 같고, 개 수는 개가 도는 자리에 따라 판마다 다름). 꽃 셋은 탑 문턱 15차(QA-LVL-231 — 덤불 셋에 물 하나씩, 셋 다 핌). 6판(12-11, 비율로 — 개 수가 판마다 3 · 5 · 5 · 1 로 흔들려 메인 요청): `Grim.Targeting.LogChoice 2` 로 적이 후보인 고르기마다 센다(`aim_blackdog6`). **개가 후보인 고르기 191 번 중 개 184 번(96 %), 나머지 7 번은 모두 시야 가림** — 개가 보이는데 다른 것(풀 · 등잔 · 모닥불)이 이긴 적 0. 시전 순간만: 개가 후보 3 번 → 개 3 번(100 %). 플라미스 10 → 개 3 · 풀 2 · 대상 없음 5(그 7 번은 시전 순간에 개가 후보가 아님). 판마다 개 수가 흔들리는 것은 개가 원뿔 안에 있는 때가 판마다 달라서이고 고르기 규칙 탓이 아니다. 사람 손맛은 QA-CHR-014 와 함께 | `Saved/TowerPoi/aim_blackdog.log` · `aim_blackdog2.log` · `aim_blackdog3.log` · `aim_blackdog4.log` · `automation_aim4.log` |

## 기본 자세 · 2인

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-CHR-020 | R21 | 완드가 오른손(`hand_r`)에 붙어 있고 양쪽에서 같다 | ④ `net_check.ps1` 의 `Grim.Magic.DumpWands` | 서버 · 클라이언트 모두 `GrimWand_0/1 … socket=hand_r offset=0.0cm` | ✅ 11-06 | `net_check.txt` |
| QA-CHR-021 | R21 | 화면: 오른손 완드 · 왼손 위에 펼쳐 떠 있는 그리모어 · HUD(HP · 마나 · 배고픔 · 체온 · 피곤함 막대, 슬롯 4칸 · 세트 1/4, 퀘스트) | ③ `shoot_qa.ps1`(`qa-start-hud`) · `shoot_qa.ps1 -Set Pose`(시작 자리 3 m 앞 고정 카메라) | 다 보인다 | ✅ 11-06 — 앞에서 보면 왼손 위 책 · 오른손 완드가 보인다. 뒤(평소 카메라)에서는 책이 얇은 판으로 몸에 가려 거의 안 보임 | `qa-start-hud.jpg` · `qa-pose-front.jpg` |
| QA-CHR-024 | R21 | 시전하면 완드를 휘두르고 책이 빛나며, 마나 · 쿨다운이 HUD 에 | ③ `-Set Pose` 의 `qa-pose-cast`(느린 시간 1/20 에서 슬롯 1) | 완드가 올라가고 책 가장자리가 빛남, 마나 100 → 92, 슬롯에 0.6 | ✅ 11-06 | `qa-pose-cast.jpg` |
| QA-CHR-022 | R13 | 2인: 클라이언트가 리슨 서버에 붙어 서로의 캐릭터가 보인다 | ④ 모든 `net_check_*` 의 `Join succeeded` · `Welcomed by server` + 서버 덤프의 플레이어 2명 | 접속 · 폰 2개 | ✅ 11-06 | `net_check.txt` 등 |
| QA-CHR-023 | R27 | T 로 그리모어 화면(배운 마법 · 서클별 정렬 · 속성 필터 · 슬롯) | ① `Grimoire.UI.GrimoireOrder` · `.ElementFilter` · `.SlotLayout` + ③ 장면 `qa-grimoire-ui`(`Grim.UI.Grimoire 1`) | 통과 + 화면 | ✅ 11-06 — 「그리모어」 창: 서클 · 다음 승급 조건, 탭(마법 · 성장 트리 · 도감), 단축 슬롯 세트 1~4 · 칸 4, 속성 필터 7, 마법 셋(플라미스 · 아쿠엘 · 벤투스)의 등급 D · 경험 · 마나 · 쿨타임 | 자동화 · `qa-grimoire-ui.jpg` |

## 그림

![QA-CHR-021 — 시작 자리: 3인칭 · HUD](/qa/qa-start-hud.jpg)

![QA-CHR-021 — 앞모습: 오른손 완드 · 왼손 위 그리모어(Grim.Cam 고정 카메라)](/qa/qa-pose-front.jpg)

![QA-CHR-024 — 불씨 시전 순간(느린 시간): 완드 휘두름 · 책 빛남 · 마나 92 · 쿨다운 0.6](/qa/qa-pose-cast.jpg)

![QA-CHR-023 — 그리모어 화면(Grim.UI.Grimoire 1)](/qa/qa-grimoire-ui.jpg)

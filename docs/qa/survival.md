# QA — 생존 · 밤낮 · 날씨

[QA 절차](../dev/qa) · 스펙 [생존](../spec/survival) · [세계 · 환경](../spec/world), 설계 [생존](../systems/survival) · [환경 · 날씨](../systems/environment). 마지막 실행 **2026-12-02**(QA-SUR-062 ~ 064 — 브랜치 `claude/survival-tuning-3c9861`, 065 2인 포함), 그 전 **2026-12-01**(QA-SUR-057 ~ 061 — 브랜치 `claude/survival-tuning-3c9861`), 그 전 **2026-11-30**(QA-SUR-004 · 049 ~ 056), 그 전 **2026-11-18**(QA-SUR-004 · 066 · 067 — 그때 번호 037 · 038 — 브랜치 `claude/align-decisions-1c6ee9`), 그 전 **2026-11-08**(브랜치 `claude/answers-q116-032c8c` — Q102 · Q116~Q120 항목만, 나머지 행은 적힌 날짜 그대로)(main `a6da3f7` 기준).

다시 돌리기: `powershell -File Scripts\QA\run_all.ps1 -Only automation,survival,weather,items` · 깨는 음료 `Scripts\Survival\check_drinks.ps1` · 감기 · 열병 낫기 · 반지 · 붕대 `Scripts\Survival\check_sickness.ps1` · 침대 없는 부활 2인 `Scripts\Survival\net_check_respawn.ps1` · 전투 상태 2인 `Scripts\Survival\net_check_combat.ps1` · 출혈 · 붕대 · 쿠라 2인 `Scripts\Survival\net_check_bleeding.ps1` · 지침 「MISS」 · 열병 화면 `Scripts\Survival\capture_tired_fever.ps1` · 화면 `Scripts\QA\shoot_qa.ps1` · 밤 화면 `Scripts\Environment\shoot_night.ps1 -Tag after`.

## 생존 스탯 (R03 · R25 · R29)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-SUR-001 | R03 | 배고픔 감소 · HP · 마나 회복(배고프면 HP 회복 없음) · 어트리뷰트 범위 | ① `Grimoire.Survival.Hunger` · `.Effects` · `.AttributeClamp` · `.Penalty` | 통과 | ✅ 11-06 | 자동화 153/153 |
| QA-SUR-002 | R25 | 지역 · 날씨 등급 − 장비 저항 = 실제 등급(저항 3 이면 추위 등급이 있어도 태그 없음) | ① `Grimoire.Survival.Climate.Exposure` · `.Climate.Status` · `Grimoire.Environment.Climate.*` + ④ `net_check_survival.ps1`(클라이언트 저항 0 3) | 통과, 밤 건너뛴 뒤 클라이언트 `Cold=0` · 태그 없음 | ✅ 11-06 | `survival.txt` |
| QA-SUR-003 | R29 | **체온은 그 존에 들어가면 등급이 즉시** 적용(게이지가 천천히 따라가지 않음) | 코드 · 설정 확인 | 등급 즉시, 수렴 없음 | ❌ [BUG-003](./bugs) | `Grimoire.Survival.BodyTemperature.Converge` 가 아직 2분 지수 수렴을 시험 · `BodyTemperatureTimeConstantSeconds=120` |
| QA-SUR-004 | R29 · Q115 | 체온 모자람 3 이상이 5분 → 감기(추위) · **열병**(더위), 3 아래로 내려가면 시계 처음부터, 모자람 2 는 아무리 오래도 없음. 열병 = ~~체온 게이지 +1.5 ℃~~ 마나 회복 −1 · 피곤함 ×1.5(Q190 확정 11-30 — 게이지 오름은 뺐다, 낫는 법은 QA-SUR-052). 옛 「젖은 채 60초 35 %」 없음 | ① `Grimoire.Survival.Disease` · `.Effects` · ③ `Scripts\Survival\capture_tired_fever.ps1`(열병을 걸고 생존 디버그 글, 20초 뒤 다시) | 통과, 화면에 `Status Fever` · 피곤함이 빨리 쌓임 | ✅ 11-30 자동화(열병 효과 Q190) · 화면은 11-18(브랜치 `claude/align-decisions-1c6ee9` — 그때는 체온이 올랐다, 지금은 오르지 않는다) — 자동화 통과, 화면 `Status Fever` · 20초 뒤 체온 37.24 ℃(목표 38.5 로 2분 수렴 — 계산 37.23) · 피곤함 0 → 0.8(보통이면 0.55, ×1.5) | `qa-surv-fever.jpg` · 로그 `질병 Status.Sick.Fever — 300초` |
| QA-SUR-005 | R29 · Q116 | 피곤함: **탈진(≥ 80) = 달리기 불가 · 지친 걸음 · 마법 시전 불가**(주먹질은 됨), 강제 기절 없음. 탈진 전 「지침」은 QA-SUR-066 · 067(Q132) | ① `Grimoire.Survival.Fatigue` · `.Penalty` · `Grimoire.Magic.Proficiency.Spellbook`(차단 태그) · `Grimoire.Magic.CastFailure.Classify` + ④ `net_check_survival.ps1`(피곤함 85 → 슬롯 1 → 기본 공격) | 탈진에서 걸음 ×0.7 · 시전 배율 그대로 · 슬롯 마법은 「마법 실패 Exhausted」 · 기본 공격은 주먹질, 설정에 기절 키 없음 | ✅ 11-08(브랜치 `claude/answers-q116-032c8c`) — 서버 · 클라이언트 덤프 `Fatigue=85.0 Move=0.70 Cast=1.00 Walk=350 tags=Status.Exhausted`(걸음 500 → 350), 슬롯 1 → `[Server] 마법 실패 … Exhausted` · `[Client] 마법 실패 알림 Exhausted: 너무 지쳐 마법을 쓸 수 없다 — 잠을 자야 풀린다` · 양쪽 피식 연출, 기본 공격 → 양쪽 `주먹질`. 탈진 전 저하는 아직 없음(Q132) | `survival.txt` · 자동화 181/181 |
| QA-SUR-006 | R29 | 질병 = 상태별 디버프 총칭, 치료 수단 태그(약초 · 치료 마법 · 질병별 물약 · 정화) | ① `Grimoire.Survival.Disease` + 설정 확인 | 질병 정의가 데이터(질병마다 치료 수단 태그) | ❌ [BUG-003](./bugs) — 테스트는 통과하지만 질병은 복통 · 감기 둘이 `Disease=(…)` 고정 칸이고, 치료 수단 태그 · 질병 표가 없다 | `Config/DefaultGame.ini` `Disease=(RawFoodStomachChance … ColdDurationSeconds …)` |

## 잠 · 쓰러짐 · 부활 (R29 — 2인)

`powershell -File Scripts\Survival\net_check_survival.ps1` 한 번으로 다섯 단계를 본다. 덤프는 서버 · 클라이언트에서 같은 값이어야 한다.

| ID | R | 기능 · 무엇을 | 기대 결과 | 결과 | 증거(`survival.txt`) |
|---|---|---|---|---|---|
| QA-SUR-010 | R29 | 한 사람만 자면 밤이 안 넘어간다 | 호스트 `Status.Sleeping`, `time=0.927` 그대로 | ✅ 11-06 | `[SurvivalDump Server] hej29 time=0.927 … Status.Sleeping` |
| QA-SUR-011 | R29 | **모두가** 자면 3초 페이드 뒤 밤을 건너뛰고 피곤함이 풀린다 | `밤 건너뜀 — 0.263일, 2명`, 양쪽 `time≈0.19 day=1 Fatigue≈0` | ✅ 11-06 | 서버 · 클라이언트 `time=0.193 day=1` |
| QA-SUR-012 | R29 | 쓰러짐: HP 0 → `Status.Downed`, 걸음 ×0.25 | 양쪽 `HP=0.0 Walk=125 tags=Status.Downed` | ✅ 11-06 | 같은 줄 양쪽 |
| QA-SUR-013 | R29 | 일으킴 → HP 30 쯤, 죽으면 마지막 침대 곁에서 부활(HP 50) | 클라이언트 `HP≈31`, 호스트 `부활 — 마지막 침대` · `HP≈51` · 침대 옆 위치 | ✅ 11-06 | `pos=V(X=-150, Y=130)` |
| QA-SUR-014 | R29 | 침대 · 침낭 F 키 · 잠 페이드 · 쓰러짐 시간 표시가 화면에 맞게 | ③ 사람 눈 | ⏸ 실제 F 키 · 페이드 연출은 정지 그림으로 판단 어려움 — 사용자 플레이 때 | — |

## 밤낮 · 날씨 (R04)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-SUR-020 | R04 | 서버 시간 복제 + 클라이언트 외삽, 밤 판정, 시간대 기온 곡선 | ① `Grimoire.Environment.TimeOfDay.*` · `.Temperature.TimeCurve` | 통과 | ✅ 11-06 | 자동화 |
| QA-SUR-021 | R04 · R16 | 2인 날씨: 맑음 → 비(야외 양초가 꺼지고 젖음) → 뇌우 → 낙뢰 | ④ `Scripts\Environment\net_check_weather.ps1` | 클라이언트에도 `날씨 Meadow: Clear -> Rain`, 양초 `Wet=2.00`, `Rain -> Thunderstorm`, `낙뢰 연출` 2번 | ✅ 11-06 | `weather.txt` — 서버 낙뢰 `GrimCandle_2 (500, 250, 0)` · `땅 (-1973, 1150, 0)` = 클라이언트 `낙뢰 연출` 같은 두 자리 |
| QA-SUR-022 | R04 | 날씨 블렌드 · 전환 · 낙뢰 후보 · 지역 볼륨 섞기 | ① `Grimoire.Environment.Weather.*` · `.Climate.RegionBlend` · `.Climate.Table` | 통과 | ✅ 11-06 | 자동화 |
| QA-SUR-023 | R04 | 비가 시야(100 km → 200 m) · 락온 거리(×0.90 → 뇌우 ×0.85) · 추위 등급(+1)을 바꾼다 | ④ 같은 스크립트의 위치 탐침 | `시야 20000, 락온 x0.90 … 날씨 0/1` | ✅ 11-06 | `weather.txt` |
| QA-SUR-024 | R04 · Q101 | 화면: 밤 하늘 | ③ 장면 `qa-night`(`Grim.Creature.Time 0.02`) — 자세한 것은 아래 「밤 화면」 | 어두운 하늘 · 달빛 | ✅ 11-18 — [BUG-008](./bugs) 고침, QA-SUR-037~043 | `night-meadow-after.jpg`(아래 `qa-night.jpg` 는 고치기 전) |
| QA-SUR-025 | R04 | 화면: 비 | ③ 장면 `qa-rain`(`Grim.Weather.Set All Rain 0`) | 빗줄기 · 젖은 표면 | ❌ [BUG-009](./bugs) — 하늘이 조금 흐려질 뿐 빗줄기가 안 보인다 | `qa-rain.jpg` |

## 밤 화면 (Q101)

2026-11-18, 브랜치 `claude/night-exposure-1a1880`. 목표: 달빛 아래 땅 · 나무 · 캐릭터 윤곽이 또렷하고 색은 많이 빠진 밤(호그와트 레거시 밤 정도), 불 곁은 확실히 밝게, 낮 · 노을 · 탑 안은 그대로 — 설계 [환경 「밤 화면」](../systems/environment#밤-화면-q101-·-bug-008-2026-11-18).

방법: `powershell -File Scripts\Environment\shoot_night.ps1 -Tag before|after` — L_OpenBeta 큰길 200 m(성능 자리 `path200`) · 탑 문 앞 · 탑 홀(고정 카메라)에서 같은 자리 · 같은 카메라로 12장면, 하루 길이를 늘려 시각을 멈춘다. 「전」 은 같은 스크립트로 고치기 전 코드(`c1486f6a`)를 빌드해 찍었다. 수는 그림 가운데 60 % 의 평균 밝기(0~255, 스크립트가 출력). 캐릭터 외형은 실행마다 무작위라 다르다.

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-SUR-037 | Q101 | 밤 섞임: 낮 · 해넘이 순간 0, 한밤 1, 하루 내내 한 번에 튀지 않음, 낮은 달은 최저 높이로, 해넘이 노출 하한 ≤ 밤 하한 | ① `Grimoire.Environment.Sky.NightBlend` | 통과 | ✅ 11-18 | 자동화 |
| QA-SUR-038 | Q101 | 밤 초원(0.02): 하늘 · 땅 · 나무 · 캐릭터 윤곽이 보이고 색이 빠진다 — 낮처럼 밝지도, 캄캄하지도 않다 | ③ `night-meadow` · `night-tower` | 밝기 낮의 1/3 쯤, 실루엣 | ✅ 11-18 — 초원 150.3 → 55.8, 탑 앞 145.0 → 47.5(낮 159.7). 나무 · 길 · 캐릭터 윤곽, 풀은 회녹색, 탑 문 안 불빛만 밝다 | [그림](#밤-화면-그림) |
| QA-SUR-039 | Q101 | 해질녘 · 새벽에 튀지 않는다: 낮 → 해 낮음 → 해넘이 → 막 진 뒤 → 어스름 → 한밤이 차례로 어두워진다 | ③ `night-day` · `night-dusk-a`~`d` · `night-meadow` | 해넘이부터 밤까지 밝기가 줄곧 줄거나 밤 수준에 머문다(노을이 하얗게 뜨거나, 막 진 뒤가 낮처럼 밝아지지 않음) | ✅ 11-18 — 159.7 · 144.6 · 89.7 · 54.0 · 39.6 · 55.8(전: 161.4 · 145.0 · 93.3 · 31.8 · 39.6 · 150.3 — 전에는 막 진 뒤 깊이 꺼졌다가 한밤에 낮처럼 밝아졌다) | 같음 |
| QA-SUR-040 | Q101 | 낮 · 노을은 그대로 | ③ `night-day` · `night-dusk-a` · `night-dusk-b` 전후 | 밝기 · 색이 같다(±4) | ✅ 11-18 — 161.4 → 159.7 · 145.0 → 144.6 · 93.3 → 89.7. 그림도 같은 노을색(가중치 0 이라 후처리를 건너뜀) | 같음 |
| QA-SUR-041 | Q101 | 탑 안(등불 켠 홀)은 밤 · 낮 모두 그대로 | ③ `night-room-night` · `night-room-day` 전후 | 같다(±3) | ✅ 11-18 — 밤 154.0 → 153.9, 낮 158.2 → 158.0. 실내 판정(지붕 + 둘레 벽)을 넣기 전에는 밤 홀이 138 로 어두워졌다 | 같음 |
| QA-SUR-042 | Q101 | 모닥불 · 불 마법 곁이 확실히 밝다 | ③ `night-campfire`(옆 고정 카메라) · `night-ember-cast`(완드 섬광, 게임 0.1초) · `night-ember-hit`(땅에 맞음, 0.2초) | 어두운 둘레 속에서 불 곁 땅 · 캐릭터가 밝고 따뜻한 색 | ✅ 11-18 — 모닥불 177.5(곁 땅 · 캐릭터가 하얗게 밝다 — 조금 과하다), 불씨 섬광 80.7 · 터짐 90.6(같은 자리 불 없이 약 64), 맞은 둘레 땅이 주황 | 같음 |
| QA-SUR-043 | — | 성능: 후처리 1개 · 실내 트레이스(초당 36) · 불씨 점광원(그림자 없음, 0.6초)이 예산 안 | `Scripts\Perf\measure.ps1 -Only Render -Settle 25` 낮 · 밤(`-ExtraCmds "Grim.Creature.Time 0.02 6"`) 전후 | GPU ≤ 7 ms · 게임 ≤ 9 ms · 렌더 ≤ 10 ms | ⚠️ 11-18 — GPU 전 4.18 ~ 4.69 → 후 4.17 ~ 4.85 ms(낮 · 밤), 게임 스레드 2.77 ~ 3.44 → 2.89 ~ 3.73 ms 로 예산 안. 렌더 스레드는 다른 세션이 같은 PC 에서 게임을 띄운 동안 재서(측정 스크립트 경고) 자리마다 5.5 ~ 11.2 ms 로 흔들렸다 — 방해 없던 자리(낮 문 앞 5.83 · 언덕 5.45, 밤 생물 자리 5.69)는 전(5.2 ~ 6.2)과 같다. 합친 뒤 조용할 때 다시 잰다 | `Saved\Perf\night-before*` · `night-after*` |

### 밤 화면 그림

같은 자리 · 같은 카메라의 전(`-before`) · 후(`-after`).

![밤 초원 — 전: 자동 노출이 낮처럼 끌어올림](/qa/night-meadow-before.jpg)

![밤 초원 — 후: 달빛 아래 윤곽 · 색 빠짐](/qa/night-meadow-after.jpg)

![탑 문 앞 밤 — 전](/qa/night-tower-before.jpg)

![탑 문 앞 밤 — 후: 문 안 불빛만 밝다](/qa/night-tower-after.jpg)

![불씨가 땅에 맞은 순간 — 전](/qa/night-ember-hit-before.jpg)

![불씨가 땅에 맞은 순간 — 후: 맞은 둘레가 주황으로 밝다](/qa/night-ember-hit-after.jpg)

![불씨 완드 섬광 — 후](/qa/night-ember-cast-after.jpg)

![모닥불 — 전](/qa/night-campfire-before.jpg)

![모닥불 — 후](/qa/night-campfire-after.jpg)

![해넘이 0.8125 — 전](/qa/night-dusk-b-before.jpg)

![해넘이 0.8125 — 후(그대로)](/qa/night-dusk-b-after.jpg)

![막 진 뒤 0.819 — 전](/qa/night-dusk-c-before.jpg)

![막 진 뒤 0.819 — 후](/qa/night-dusk-c-after.jpg)

![어스름 0.83 — 후](/qa/night-dusk-d-after.jpg)

![탑 홀 밤 — 전](/qa/night-room-night-before.jpg)

![탑 홀 밤 — 후(그대로)](/qa/night-room-night-after.jpg)

![한낮 — 후(그대로)](/qa/night-day-after.jpg)

## 어두운 곳의 자동 노출 (Q298)

2026-12-02, 브랜치 `claude/fx-showcase-ac0b08`. 목표: 불 없는 어두운 실내는 어두운 채로(푸른 회색으로 끌어올리지 않음), 불이 꺼지고 켜질 때 몇 초씩 새까맣거나 하얗게 날아가지 않게, 밤 모닥불 곁 땅이 하얗게 날아가지 않게 — 밤 화면(Q101) 기준은 그대로. 설계 [환경 「바탕 노출 · 밤 국소 노출 · 모닥불 불빛」](../systems/environment#바탕-노출-·-밤-국소-노출-·-모닥불-불빛-q298-「어두운-곳의-자동-노출」-2026-12-02).

방법: ③ 어두운 방 = `FXSHOW_TAG=before|after python Scripts/MagicFX/fx_showcase.py capture --light dark --only exposure`(L_FXShowcase, 양초 · 모닥불을 켜 6초 → 돌풍으로 끄고 10초 → 다시 켜고 8초, 0.25초마다) → `python Scripts/MagicFX/fx_showcase_compare.py --only exposure`. 실제 장면 = `shoot_night.ps1 -Tag before|after -OutDir Saved\NightShots`(L_OpenBeta, 저장 안 함) → `--only night,campfire`. 「전」 은 같은 스크립트로 고치기 전 코드에서 찍었다.

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-SUR-071 | Q298 | 실내 노출 하한 · 따라오는 속도 값: 하한이 엔진 기본보다 높고, 바깥(실내 0)은 엔진 −10, 실내 1 은 설정값, 반쯤은 사이, 속도 양수 | ① `Grimoire.Environment.Sky.NightBlend` | 통과 | ✅ 12-02 | 자동화 |
| QA-SUR-072 | Q298 | 어두운 방: 불을 끄면 몇 초 새까맣다가 푸른 회색으로 밝아지던 것이 → 곧 윤곽이 보이는 어둠에 자리 잡는다. 다시 켜도 몇 초씩 하얗게 날아가지 않는다 | ③ `exposure` 장면 전 · 후 | 꺼진 뒤 자리 잡기 ≤ 3초 · 꺼진 방이 켠 방보다 어둡다 · 다시 켤 때 ≤ 1.5초 | ✅ 12-02 — 꺼진 뒤 10.5 → 2.25초, 꺼진 방 평균 밝기 121 → 20(켠 방 59), 다시 켤 때 2.0 → 1.0초 | [그림](/fx-showcase/q298-fix/exposure.jpg) |
| QA-SUR-073 | Q298 · Q101 | 실제 장면은 그대로: 낮 큰길 · 해넘이 · 어스름 · 밤 초원 · 불씨 터짐 · 탑 앞 · 탑 안 밤/낮 | ③ `night-scenes` 전 · 후 | 평균 밝기 ±3, 날아간 화소 차 ≤ 0.5 %p | ✅ 12-02 — 161 · 131 · 68 · 76 · 76 · 101 · 85 · 92 → 161 · 131 · 67 · 75 · 75 · 100 · 85 · 92, 날아간 화소 차 ≤ 0.1 %p | [그림](/fx-showcase/q298-fix/night-scenes.jpg) |
| QA-SUR-074 | Q298 | 밤 모닥불 곁: 땅이 모래색 투광등처럼 날아가지 않고 주황으로 물들며 흙 결이 보인다, 6 m 밖은 밤 어둠 | ③ `night-campfire` 전 · 0.6 만 · 0.6 + 불빛 두 판 | 날아간 화소(밝기 ≥ 250) < 1 % | ✅ 12-02 — 14.4 % → 0.6 만 3.1 % → 70 cd · 7 m 0.8 % → 50 cd · 6 m · (1, 0.36, 0.08) 0.3 %(정한 값). 같은 판에서 밤 초원 76 · 탑 앞 100 그대로. 메인 세션 통과 | [그림](/fx-showcase/q298-fix/campfire.jpg) |
| QA-SUR-075 | Q298 | 모닥불 빛 값이 데이터에서 온다(ini 를 바꾸면 화면이 바뀐다) · 열 반경과 따로 | ③ `-ExtraArgs "-ini:Game:[/Script/Grimoire.GrimCampfire]:LightCandelaPerIntensity=…"` 로 세 값 · `HeatSourceRadius` 는 `[/Script/Grimoire.GrimSurvivalSettings]` 그대로 | 값마다 불 곁 밝기가 다르다 | ✅ 12-02 — 120 · 70 · 50 cd 에서 불 곁 밝기 140 · 129 · 121. 열 반경은 손대지 않음(생존 `Tuning.HeatSourceRadius` 600) | 같음 |

## 밤하늘 준비 (텍스처 · 문서)

게임에 넣기 전의 검사다 — [밤하늘](../art/night-sky). 게임 안 항목은 [아래 절](#night-sky-game).

다시 돌리기: `python -X utf8 art/tools/night_sky_preview.py check`(언리얼 없이 몇 초, 실패하면 종료 코드 1).

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-SUR-076 | R04 | 텍스처 여섯 장이 정한 크기 · 채널로 있다 | ② `check` | 여섯 장 모두 통과 | ✅ 12-04 — 여섯 장 통과 | `art/sky/textures/` |
| QA-SUR-077 | R04 | 별 밭 · 오로라 · 흐름 텍스처가 사방으로 이어진다 | ② `check` — 경계 차를 안쪽 이웃 차와 견줌 | 경계가 안쪽보다 튀지 않는다 | ✅ 12-04 — 경계 차 0.00 ~ 1.19, 안쪽 0.70 ~ 2.89(255 중) | — |
| QA-SUR-078 | R04 | 은하수 파노라마의 좌우 · 두 극이 이어진다 | ② `check` · ③ 파노라마로 그려 본 하늘 | 세로 줄 · 극의 소용돌이가 없다 | ✅ 12-04 — 좌우 1.76(둘레 1.68), 두 극 흩어짐 0.50. 처음에는 검사가 은하 중심의 큰 밝기 차를 이음매로 잘못 봐 둘레 줄과 견주게 고침 | `11-night-course.jpg` |
| QA-SUR-079 | R04 | 달 노멀의 길이가 1 이고, 빛 방향만 돌려 달 모양 여덟이 나온다 | ② `check` · ③ `4-moon-phase.jpg` | 길이 1 ± 0.02, 그늘 쪽이 빛나지 않는다 | ✅ 12-04 — 0.993 ~ 1.007. 처음에는 그늘 쪽 분화구가 홀로 빛나 공 전체의 방향을 곱해 고침 | `4-moon-phase.jpg` |
| QA-SUR-080 | — | 문서 페이지가 사이트에 들어가고 링크 · 그림이 안 깨진다 | ② `npm run docs:check` · `npm run docs:build` | 오류 0 · 빌드 성공 | ✅ 12-04 — 오류 0 · 경고 0, 빌드 성공, 그림 12 장 주소가 모두 맞음(처음에는 「크게 보기」 링크 셋이 깨져 고침). 브라우저로 눈으로 본 확인은 아직 | — |
| QA-SUR-082 | Q416 | 은하수가 푸른색 + 보라색이고 금색 · 주황이 없다, 이음매가 없다 | ② `check` · 붉은빛이 푸른빛보다 센 화소를 셈 · ③ 금빛 · 콘셉트 · 세 안을 나란히 | 그런 화소 0 %, 이음매 통과 | ✅ 12-04 — 0.0 %(버린 금빛은 7.7 %), 좌우 경계 0.72(둘레 0.75). 게임 화면은 아직 | `9-milkyway-blue.jpg` |
| QA-SUR-083 | Q408 | 달 4 배와 10 배를 같은 하늘에서 견준다 | ③ 크기만 다르게 두 장 | 별 · 은하수가 얼마나 묻히는지 보인다 | ✅ 12-04 — 달무리 3.9° · 9.9°. 사용자가 4 배로 정함 | `7-moon-4-vs-10.jpg` |
| QA-SUR-084 | Q410 | 두 달이 겹치지 않고, 함께 보름인 밤이 드물게 온다 | ② `check` — 440 밤을 계산 | 10° 넘게 떨어짐 · 40 밤에 한 번 | ✅ 12-04 — 가장 가까울 때 17.2°, 12 · 52 · 92 번째 | `8-two-moons.jpg` |
| QA-SUR-085 | Q416 | 오로라가 뜬 밤에는 오로라만 화려하고 은하수가 안 보인다. 아래 끝이 칼같지 않다 | ③ 여느 밤과 오로라 밤을 나란히 | 초록 · 청록 · 보라 · 분홍이 보이고 곧은 선이 없다 | ✅ 12-04 — 처음에는 은하수의 밝은 덩이가 남아 세기를 0.018 → 0.006 으로 낮춤. 게임 화면은 아직 | `10-aurora-night.jpg` |
| QA-SUR-086 | Q417 | 오로라가 북부 고지는 세 밤, 다른 곳은 다섯 밤에 한 번 뜬다 | ② `check` — 1,000 밤을 계산 | 평균 3.0 · 5.0 밤, 여덟 밤 넘게 안 쉰다 | ✅ 12-04 — 3.00 · 5.03 밤, 가장 오래 쉼 5 · 8 밤 | — |

## 밤하늘 — 게임 {#night-sky-game}

설계는 [환경 「밤하늘」](../systems/environment#night-sky). 다시 돌리기: `Scripts/Environment/shoot_night_sky.ps1 -Tag <이름>`(그림, 약 6 분) · `-Perf`(GPU 시간) · `Scripts/Environment/net_check_sky.ps1`(2인). 그림은 L_OpenBeta 큰길 200 m 에서 찍는다.

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-SUR-087 | Q406 ~ Q417 | 밤 번호 · 달 모양 · 오로라 밤 · 별이 도는 정도가 정한 식과 같고 자정에 안 튄다 | ① `Grimoire.Environment.Sky.NightSky` | 통과 | ✅ 12-04 — 환경 테스트 12/12 | 자동화 |
| QA-SUR-088 | Q416 | 여느 밤에 별 · 푸른색과 보라색 은하수 · 달 둘이 보인다. 금색이 없다 | ③ `milky-*` · `moon-*` · `moons-both` | 보름 · 그믐 · 두 달 모두 보름이 밤 번호대로 나온다 | ✅ 12-04 — 4 · 8 · 12 번째 밤 | [그림](/qa/night-sky-game.jpg) |
| QA-SUR-089 | Q416 | 오로라가 뜬 밤은 오로라가 주인공이다 | ③ `aurora-*` | 은하수가 안 보이고 별이 옅다. 초록 · 청록 · 보라 · 분홍 | ✅ 12-04 | 같음 |
| QA-SUR-090 | Q417 | 오로라가 구역 확률대로 뜨고, 걸어서 넘어가면 천천히 나타난다 | ③ `zone-*` — 넷째 밤에 마탑 곶 → 북부 고지 | 마탑 곶 0 → 고지에서 30 초에 걸쳐 1 | ✅ 12-04 — 0 → 8 초 뒤 0.27 → 1.00. 처음에는 지도 좌표를 잘못 넣어 구역을 못 찾음(검사 쪽 실수) | 같음 |
| QA-SUR-091 | R04 | 날씨가 하늘을 가린다 | ③ `cloudy` · `rain` | 흐림은 옅게, 비는 안 보임 | ✅ 12-04 — 비 오는 밤에 엔진의 흰 달이 점으로 남아 껐다 | 같음 |
| QA-SUR-092 | R04 | 낮 · 해질녘 · 밤 땅 밝기가 그대로다 | ③ `dusk-dome-*` · `ground-*` 에서 돔을 켬 ↔ 끔 | 평균 밝기 ±1 | ✅ 12-04 — 해질녘 149.7 · 149.7, 밤 땅 36.0 · 35.8, 오로라 36.8 | — |
| QA-SUR-093 | R04 | GPU 시간이 하늘 몫 1.0 ms 안이고 낮 · 실내는 0 이다 | ③ `-Perf` 로 돔 끔과 번갈아 두 번씩 | 여느 밤 ≤ 0.2 · 오로라 ≤ 0.7 ms | ✅ 12-04 — 0.0 · 0.2 ms(돔 끔 5.26 · 5.30, 여느 밤 5.20 · 5.14, 오로라 5.46 · 5.50), 실내 0.03 ms(잡음). 낮에는 돔을 안 그린다 | [비용](../art/night-sky#cost) |
| QA-SUR-094 | 멀티 | 두 사람이 같은 하늘을 본다 | ② `net_check_sky.ps1` | 밤 번호 · 두 달 · 별 · 오로라가 같다 | ✅ 12-04 — 여섯 값 모두 같음 | `Saved/NetCheckSky/` |
| QA-SUR-095 | R04 | 실제 하루 길이로 별이 돌 때 꼬리가 안 생긴다 | ③ `stars-moving` ↔ `stars-still` | 별 모양이 같다 | ✅ 12-04 — 별이 도는 화면과 멈춘 화면의 별 모양이 같다. 처음에는 하루 길이 단위(분)를 잘못 넣어 별이 멈춰 있었다 | — |
| QA-SUR-096 | Q427 | 맑은 밤에는 안개가 하늘을 회색으로 덮지 않고, 흐린 밤 · 비 · 낮은 그대로다 | ③ `milky-west` · `cloudy` · `rain` · `day` · `ground-*` | 맑은 밤 바탕이 짙은 남색, 땅 밝기 ±1 | ✅ 12-04 — 밤 땅 36.0(전 36.0) | [그림](/qa/night-sky-game.jpg) |
| QA-SUR-097 | Q427 | 오로라가 크고 띠의 굽이가 보이며 색은 그대로다 | ③ `aurora-*` · `zone-highland-30s`, 전 · 후는 `aurora-highland` · `aurora-grove` | 북 · 동 · 마탑 · 고지 어느 쪽에서도 굽이치는 아랫단이 이어져 보인다 | ✅ 12-04 — 첫 판은 아랫단이 흐려 굽이가 안 읽혀서 켜지는 길이를 0.40 → 0.18 로 줄였다 | [전 · 후](/qa/night-sky-aurora-before-after.jpg) |
| QA-SUR-098 | Q430 | 맑은 밤에는 하늘의 구름이 거의 안 보이고, 흐린 밤과 낮은 그대로다 | ③ `-Clouds`(맑은 밤 네 값) · `cloudy` · `clouds-day` ② `Grimoire.Environment` · ③ `-Perf` `perf-cloud-*` | 구름이 별 · 오로라를 가리지 않는다. 흐린 밤 · 낮에는 구름이 보인다. GPU 시간이 안 는다 | ✅ 12-04 — 0.06 배에서 모양이 안 읽힌다. 흐린 밤 · 낮은 구름이 남아 있다. 테스트 12/12. GPU 5.75 · 5.76 → 5.76 · 5.76 ms. 12-05 나눠 주는 판의 맑은 한밤도 같다 | [전 · 후](/qa/night-clouds-before-after.jpg) |
| QA-SUR-099 | Q432 · Q434 | 고른 「조금 더 접힘」 오로라가 지금보다 더 접혀 보이고 색은 그대로다. 낮에는 안 보인다 | ③ `aurora-highland` · `aurora-grove` · `day-highland` · `day-grove`(시안 때는 밤 두 장면을 세 판으로) | 밤: 띠가 되감겨 겹친 자리가 보인다. 낮: 오로라가 없고 하늘 · 구름이 여느 때와 같다 | ✅ 12-07 — 밤 두 지역 모두 겹친 고리가 보이고 색은 그대로. 낮 두 지역은 오로라가 없고 구름이 있다. 첫 시안은 머리 위가 초록으로 덮여 다시 만들었다. GPU 는 다시 안 쟀다(셰이더 · 텍스처 크기 그대로) | [시안 견줌](/qa/night-sky-aurora-fold.jpg) · [넣은 뒤](/qa/night-sky-aurora-fold-final.jpg) |

## 먹기 · 요리 (R03 · R16)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-SUR-030 | R03 | 가방 칸 · 쌓기 · 옮기기 · 표 · 먹기 · 요리 레시피 | ① `Grimoire.Items.*`(9) | 통과 | ✅ 11-06 | 자동화 |
| QA-SUR-031 | R16 · R13 | 2인: 날고기 줍기(소유자 복제) → 냄비 스튜(재료 넣기 · 끓는 중 막기 · 완성 픽업) → 먹기(배고픔 30 → 85 · 음식 버프 · 추위 저항 1) → 직접 불로 굽기 | ④ `Scripts\Items\net_check_items.ps1` | 스크립트 머리말의 기대 줄 | ❌ [BUG-007](./bugs)(스크립트 시간표) — 두 번 돌려 둘 다: 냄비 레시피 `MeatStew` · 끓는 중 · `Stew` 픽업 · 직접 불 `RoastedJackalopeMeat cooked=1` · 날고기 먹으면 `Status.Sick.Stomach` 는 **호스트 쪽에서 됨**, 클라이언트 넣기 · 먹기(배고픔 85 · 음식 버프 · 추위 저항 1)는 못 봄 | `items.txt` · `items-run1.txt` |
| QA-SUR-032 | R03 | 화면: HUD 의 HP · 마나 · 배고픔 · 체온 막대 | ① `Grimoire.UI.BarFraction` · `.AttributeName` + ③ `qa-start-hud` | 통과 + 막대가 보인다 | ✅ 11-06 (로직) · [그림](./character#그림) | 자동화 |
| QA-SUR-033 | R03 | 가방 칸 더블클릭 판정: 같은 칸 · `SlotDoubleClickSeconds` 안 두 번만 사용, 세 번째는 새 첫 누름, 느린 두 번 · 다른 칸은 아님. 사용 가능 = 음식 · 스킬북 · 장비 | ① `Grimoire.Items.BagDoubleClick.Window` | 통과 | ✅ 11-08 | 자동화 |
| QA-SUR-034 | R03 | 더블클릭 사용: 한 번 = 고르기만, 두 번 = 음식 하나 먹음(배고픔 · 「먹었다」 알림), 재료 · 빈 칸 = 줄지 않고 알림도 없음, 장비 = 입기(「입었다」 알림), 옮기기 중의 누름은 쓰지 않음 | ① `Grimoire.Items.BagDoubleClick.Use` | 통과 | ✅ 11-08 | 자동화 |
| QA-SUR-035 | R03 · R13 | 2인: 클라이언트 화면의 더블클릭이 `Server_UseItem` 으로 서버에서 처리되고 소유자에게 복제된다(호스트도 같은 입력) | ④ `Scripts\Items\net_check_bag_doubleclick.ps1` | 끝 줄 `NETCHECK_RESULT fail=0` | ✅ 11-08 | PASS 10 · 클라 고기 3 → 3 → 3 → 2 · 배고픔 29.9 → 59.8 · 털 3 그대로 · 두건 입음 · 서버 「먹었다」 2줄(클라 · 호스트) |
| QA-SUR-036 | R03 | 화면: 실제 칸 단추에 OS 마우스 메시지 경로로 더블클릭 입력 — 개수 ×3 → ×2, 배고픔 막대 30 → 60, 「먹었다」 알림, 재료는 고르기만 | ③ `Scripts\QA\shoot_qa.ps1 -Set Bag`(`Grim.Items.BagMouse`) | 그림과 `shoot.log` 의 덤프 | ✅ 11-08 · [그림](#그림) | `[BagInput] 칸 0 슬레이트 더블클릭 라우팅 됨` → 덤프 `RoastedJackalopeMeat×2` · Hunger 59.9 |
| QA-SUR-066 | R29 · Q132 | 지침(피곤함 50~79 `Status.Tired`): 이동 · 시전 속도 배율은 그대로, 시전 시간이 있는 마법(0.25초 이상)만 ×1.3 · 즉발(불씨 0.1초)은 그대로, 빗나감 확률 50 에서 10 % → 탈진 문턱 쪽 30 %, 탈진에선 굴리지 않음. 서버 굴림은 생물 · 플레이어에게만(사물 자극은 늘) | ① `Grimoire.Survival.Tired` · `Grimoire.Magic.Tired.Miss`(굴림 0 · 0.99, 2,000번 ≈ 20 %, 시전 시간) | 통과 | ✅ 11-18 — 수치는 제안(Q165), 「시전 속도」 보정의 뜻은 Q166 | 자동화 195/195 |
| QA-SUR-067 | Q132 | 화면: 지침에서 생물을 맞혔는데 빗나가면 맞은 자리 위에 「MISS」가 떠올라 사라지고 피해가 없다(로그 `빗나감(지침)`), 맞으면 그대로 | ③ `Scripts\Survival\capture_tired_fever.ps1 -Casts 20`(초원, 재칼로프 셋 8 m, 피곤함 79 고정, 불씨 연사 — 쏠 때마다 장면) | 몇 발이 빗나가고 그 장면에 「MISS」 글 | ✅ 11-18 — 17발 맞음 중 5발 빗나감(≈ 29 %, 피곤함 79 의 기대 30 %), 빗나간 장면에 흰 「MISS」가 터짐 위에 뜬다. 처음엔 기본 글 머티리얼이 불씨 터짐 빛을 받아 주황 덩어리로 뭉개졌다 → 빛을 받지 않는 `UnlitText` 로(데이터 `MissText.Material`) | `qa-surv-miss.jpg` · `Saved\TiredCapture\game.log` |
| QA-SUR-044 | Q231 | 물약 표: 회복 · 체온 · 해독 물약이 종류 `Potion` · 연금 솥 레시피(`Station=Cauldron`), 효과 없는 물약 · 음수 `HealthRestore` 는 표 문제 | ① `Grimoire.Items.Table` | 통과 | ✅ 11-30 | 자동화 213/213 |
| QA-SUR-045 | Q231 · R03 | 물약 마시기: 회복 = HP +40(최대 HP 로 자름, 배고픔 그대로, 「마셨다」 알림), 체온 = 추위 · 더위 저항 +1 버프, 해독 = 배탈이 낫고 질병 저항 +50(버프는 하나 — 체온 버프를 바꿔 건다), 쓰러져 있으면 못 마심 | ① `Grimoire.Items.Potion` | 통과 | ✅ 11-30 | 자동화 213/213 |
| QA-SUR-046 | Q231 · R16 | 연금 솥: F 로 약초 넣기(가방으로 다 채워지는 해독 물약을 표 순서보다 먼저), 물이 없으면 불이 있어도 진행 0 · 안내 「물이 없다」, 물 자극 → `State.Wet` → 물 참, 다 달이면 물약 픽업 · 물 한 번 몫 · 젖음 지움, 불 없는 솥은 안 끓고 꺼냄, 세이브 왕복(내용물 · 물), 냄비는 그대로(`Cooking.*` 이벤트) | ① `Grimoire.Items.Cauldron` · `Grimoire.Items.Cook` | 통과 | ✅ 11-30 | 자동화 213/213 |
| QA-SUR-047 | Q231 | 게임에서 연금 솥: 모닥불 위 솥 → 허브 1 · 수초 2 넣기 → 물 없이는 `progress=0.0 heated=1 water=0` → 물 자극으로 채움 → 20초 뒤 해독 물약 → 줍기 · 마시기 | ② `Scripts\Items\check_cauldron.ps1`(L_Tower, 콘솔 `Grim.Items.SpawnCauldron` · `Water` · `Pot`) | 7줄 `[OK]`, 끝에 `PASS` | ✅ 11-30 | `Saved\NetCheck\cauldron.log` 7/7 `PASS` — `cauldron GrimCauldron_0 … recipe=AntidotePotion progress=0.0 heated=1 water=0` → `물이 찼다(달이기 1번)` → 17초 뒤 `AntidotePotion 완성` · `물 0번 남음` → `AntidotePotion 을(를) 마셨다 … 질병 나음 · 버프` |
| QA-SUR-048 | Q231 | 화면 · 손: 3층 연금실에 놓인 솥에 아쿠엘 물줄기를 쏘면 물이 차고(파랑), 아래 모닥불을 옆에서 플라미스로 켜면 달여져(보라) 물약이 솥 앞에 놓인다 | ③ 사람 눈(L_OpenBeta 3층 연금실) | 물 · 불 · 완성이 마법만으로 된다 | ⏸ 솥이 아직 맵에 없다(맵 세션이 놓는다) · 실제 조준은 사람 손 | — |
| QA-SUR-049 | Q164 | 음료 하루 기록: 날짜마다 따로 세고 제한(깨움차 2 · 강장제 1)을 넘으면 막고, 날짜가 바뀌면 처음으로, 세이브 왕복. ini 값(−25 · 2잔 / −50 · 1잔) · 음료가 아이템 표의 음식 · 만드는 길(깨움콩 → 볶기 → 냄비 깨움차 → + 마나초 · 꿀 강장제) | ① `Grimoire.Survival.Drink.DailyLog` | 통과 | ✅ 11-30 | 자동화 213/213 |
| QA-SUR-050 | Q164 | 가방에서 마시기(서버 경로): 탈진(90)에도 깨움차 −25, 3잔째는 `CannotUse` · 피곤함 · 아이템 그대로 · `DailyLimitReached`(2) 알림, 강장제 −50 따로 세고 0 아래로 안 감, 세이브 v3 왕복 뒤에도 제한, 게임 날짜가 바뀌면 다시 마심, v2 세이브 읽기 | ① `Grimoire.Survival.Drink.Use` | 통과 | ✅ 11-30 | 자동화 213/213 |
| QA-SUR-051 | Q164 | 실제 게임(헤드리스 혼자, L_Tower 22시): 지급 → 마시기 → 제한 → 그 자리에서 자서 밤 건너뛰기(자정을 넘음) → 다음 날 다시 마심, 막힌 잔은 가방에 남음 | ④ `Scripts\Survival\check_drinks.ps1` | 끝 줄 `DRINKCHECK_RESULT fail=0` | ✅ 11-30 | PASS 9 — 서버 로그 「피곤함 90.1 → 65.1 (Day 1, 1/2잔)」 · 「65.2 → 40.2 (2/2잔)」 · 「WakeTea 하루 제한(2잔)」 · 강장제 「40.3 → 0.0 (1/1잔)」 · 「WakeTonic 하루 제한(1잔)」 · 「밤 건너뜀 — 0.262일」 · 「70.0 → 45.0 (Day 2, 1/2잔)」, 덤프 깨움차 3 → 1 · 강장제 2 → 1. 다른 세션 빌드가 `Build.bat` 뮤텍스를 쥐고 있으면 게임이 시작에서 멈춰(UBT ValidatePlatforms) 모두 FAIL — 빌드가 없을 때 다시 돌린다 |
| QA-SUR-052 | Q190 | 감기 · 열병 낫기: 정상 체온(모자람 0)에서만 낫는 시간(300초)이 흐르고 춥거나 더우면 멈춘다(되돌리지 않음), 이미 앓으면 다시 걸어도 그대로, 열병 = 마나 회복 −1 + 피곤함 ×1.5(체온 게이지 그대로), 감기 · 열병 둘 다면 마나 감소를 더함, 세이브 왕복(남은 낫는 시간), 들꽃차 −150초 · 두 잔이면 나음 · 앓지 않으면 그냥 먹음, 해독 물약 · 치료 GE(`UGrimCureDiseaseEffect` — 신성 치료 자리)는 바로 나음 | ① `Grimoire.Survival.Disease` · `.Effects` · `Grimoire.Survival.Sickness.Recovery` | 통과 | ✅ 11-30 | 자동화 231/231 |
| QA-SUR-053 | Q163 · Q287 | 들풀 반지: 반지 칸 장비 · HP 자연 회복 +10 %(어트리뷰트 `HealthRegenBonus` 0.1 → 회복 ×1.1), 상한 50 %(생기 인챈트와 같이 셈), 작업대 허브 4 · 들꽃잎 2 | ① `Grimoire.Answers2.Ring` · `.Data` | 통과 | ✅ 11-30 | 자동화 231/231 |
| QA-SUR-054 | Q202 | 새 재료 쓰임: 솜씨앗 → 붕대(HP +20, 「감았다」 알림) · 침낭(침대와 같은 잠자리, 더 약함), 들꽃잎 → 들꽃차(감기 · 열병 약) · 들풀 반지, 재 → 빈 밭에 심을 때 가방의 재 하나를 저절로 뿌림(재 없으면 그냥 심음, 이미 재 밭엔 안 씀) | ① `Grimoire.Answers2.Data` · `.Ash` | 통과 | ✅ 11-30 | 자동화 231/231 |
| QA-SUR-055 | Q195 | 큰 구역(`Tier=Region`) 첫 진입 경험치 출처 `ZoneDiscovery` 100 < 기후 지역 250, 소구역은 없음 | ① `Grimoire.Answers2.Data`(ini) | 통과 | ✅ 11-30 — 주는 길(`ServerPoll` → `AwardDiscovery`)은 코드 읽기만 | 자동화 231/231 |
| QA-SUR-056 | Q190 · Q163 · Q202 | 실제 게임(헤드리스 혼자, L_Tower): 감기 → 시험 저항으로 추위 모자람 3 → 낫는 시간 멈춤 → 정상 체온 20초 → 줄어듦 → 들꽃차 두 잔으로 나음, 들풀 반지를 끼면 `Regen=0.10`, 붕대 HP +20, 열병 → 해독 물약으로 바로 나음 | ④ `Scripts\Survival\check_sickness.ps1` | 끝 줄 `SICKCHECK_RESULT fail=0` | ✅ 11-30 | PASS 9 — 덤프 `Recover=298` → 추운 20초 뒤 298 → 정상 20초 뒤 275, 「낫는 시간 274 → 124초」, 「Bandage … HP 50.5 → 70.5」 |
| QA-SUR-057 | Q242 | 침대 없는 부활 고르기: 탑 방 PlayerStart(태그 `TowerRoom<번호>`) 가운데 고르게 무작위(400번이면 여덟 방 모두), 후보 번호(`RespawnRoomNumbers`)만, 맵에 없는 번호 · 방 없음 → 없음, 같은 씨앗 = 같은 방. 게임 모드는 이름 없는 PlayerStart 를 부활 자리로 고르지 않고 탑 방 둘이 다 나온다, ini `bRandomRespawnRoom=True` | ① `Grimoire.Core.Spawn.TowerRoom` · `Grimoire.Core.Spawn.GameMode` | 통과 | ✅ 12-01 | 자동화 239/239 |
| QA-SUR-058 | Q242 · R13 | 2인(L_OpenBeta, 침대에서 잔 적 없음): 호스트 · 클라이언트가 번갈아 다섯 번씩 죽으면 서버가 매번 4층 방 여덟 가운데 무작위로 고르고, 서버 · 클라이언트 덤프 모두 그 방 PlayerStart 에 선다 — 한 사람이 한 방에만 가지 않는다. 다른 사람이 서 있는 방에 나도 캡슐이 밀어낸다 | ④ `powershell -File Scripts\Survival\net_check_respawn.ps1` | 끝 줄 `RESPAWNCHECK_RESULT fail=0` | ✅ 12-01 | PASS 11 — 호스트 방 6 · 2 · 6 · 7 · 1, 클라이언트 방 1 · 4 · 3 · 5 · 2, 열 번 모두 양쪽 덤프 0 cm. 앞 회차(점검 스크립트 시계 비교를 고치기 전)에는 두 사람이 연달아 방 7 → 둘째가 84 cm 밀려 섰다 |
| QA-SUR-059 | 목록 정리 | 스킬북 아이템 ID 하나로: 아이템 표에 `Skillbook_Custodia` · `Skillbook_Restituo` 가 있고 옛 `Skillbook_CreatureStorage` · `Skillbook_Repair` 는 없다, 옛 ID 로 쓴 세이브 칸을 읽으면 새 ID(개수 · 내구도 그대로), 바꾸지 않은 ID 는 그대로. 상점(마렌 `Buy:` · 값)과 쿠스토디아 · 레스티투오 시험도 새 ID 로 | ① `Grimoire.Items.IdRedirect` · `Grimoire.Creatures.Storage.*` · `Grimoire.Base.Repair.Unlock` | 통과 | ✅ 12-01 | 자동화 243/243 |
| QA-SUR-060 | Q338 · Q339 | 공용 전투 상태: 끝 = 조용 10초 + 12 m 안 위협 없음(「끝」 두 번 이어야), 플레이어 싸움 → `State.InCombat` → 11.5초 끝 → 1분 동안 회복 ×1.5, 생물끼리 상대 있는 피해 → 양쪽 전투 · 상대 없는 피해 → 아님 · 나를 노린 상대가 12 m 안이면 안 끝남, 생존 틱 HP 회복 ×1.5 · 마나 덤(기본의 0.5배)과 감기 깎기 합침, 맨드레이크는 공용 값 · 다시 묻힘 시간 그대로 | ① `Grimoire.Combat.Math` · `Grimoire.Combat.Player` · `Grimoire.Combat.Creature` · `Grimoire.Creatures.Behavior.Mandrake` | 통과 | ✅ 12-01 | 자동화 247/247 |
| QA-SUR-061 | Q339 · R13 | 2인: 클라이언트가 싸운 셈 → 서버 · 클라이언트 덤프 `Fight=1`(복제 태그) → 잠 거부 「방금 싸웠다 — 조용히 n초 더」 → 전투 끝 → 서버 `Rest=1.50` · 양쪽 `Fight=0` → 잠 됨. 한밤중 검은 개에게 물린 사람 → 「전투 시작 … 상대 GrimCreature」 → 그 사람 잠 거부 「가까이에 검은 개(n m)」, 다른 사람 화면에도 `Fight=1` | ④ `powershell -File Scripts\Survival\net_check_combat.ps1` | 끝 줄 `COMBATCHECK_RESULT fail=0` | ✅ 12-01 | PASS 10 — 「방금 싸웠다 — 조용히 7초 더」, 「가까이에 검은 개(1 m)」. 같은 바이너리로 생물 행동 2인(`net_check_behavior.ps1` — `NETCHECK_RESULT fail=0`) · 생존 2인(`net_check_survival.ps1` — 밤 건너뜀 · 쓰러짐 · 일으킴 · 침대 부활 · 탈진 그대로) |
| QA-SUR-062 | Q295 | 출혈 계산: 상처당 HP −0.5/초 · 상처 둘 −1 · 굶주림과 더함 · 쓰러지면 그대로 · 피가 나는 동안 자연 회복 멈춤(피해 0 이어도) · ini(상처 3 · 60초 · 붕대 묶음 · 생물 공격 표 검은 개 25 % · 재칼로프 20 % · 맨드레이크 10 %) | ① `Grimoire.Survival.Bleeding.Model` | 통과 | ✅ 12-02 | 자동화 262/262(main 02f08164 합친 뒤) |
| QA-SUR-063 | Q295 | 상처 · 붕대: 상처 하나 60초 · 넷 내도 3 · HUD 상태 줄 「출혈 ×3」 · 「출혈 ×3 · 감기」, 붕대를 감으면 상처 0 · HP 그대로 · 붕대 하나 씀 · 알림 「피가 멎었다(상처 3)」, 피가 안 나면 안 감고 그대로 · 「피가 나지 않는다」, 멎게 하는 GE 로도 0, 생물 공격 표에 있으면(확률 1) 상처 · 없으면 없음 | ① `Grimoire.Survival.Bleeding.Wounds` | 통과 | ✅ 12-02 | 같은 실행 |
| QA-SUR-064 | Q295 · Q190 | 실제 게임(헤드리스 혼자, L_Tower): QA-SUR-056 의 붕대 칸이 바뀜 — HP 50 · 상처 2 → 붕대 감기 → 「감았다: 상처 2 멎음」, 뒤 덤프 `Wounds=0` · 출혈 태그 없음(감기 · 들꽃차 · 반지 · 해독 물약은 그대로) | ④ `Scripts\Survival\check_sickness.ps1` | 끝 줄 `SICKCHECK_RESULT fail=0` | ✅ 12-02 | `SICKCHECK_RESULT fail=0`(10 항목 — 「Bandage 을(를) 감았다: 상처 2 멎음」) |
| QA-SUR-065 | Q295 · Q296 · R13 | 2인: 서버가 상처를 낸다(호스트 2 · 클라이언트 1) — 서버 덤프 상처 2 · 1, 클라이언트 덤프 자기 상처 1(소유 — GE 복제) · 호스트는 태그만. 호스트가 3서클이 되어 쿠라 책을 읽고 클라이언트에게 쿠라 → 서버 「HP +15」, 클라이언트 출혈 · 감기 없음(양쪽 덤프). 호스트 붕대 → 「상처 2 멎음」 한 번, 또 감으면 안 감음 · 클라이언트도 피가 안 나 안 감음 → 둘 다 붕대 1, 아무도 출혈 태그 없음 | ④ `powershell -File Scripts\Survival\net_check_bleeding.ps1` | 끝 줄 `BLEEDCHECK_RESULT fail=0` | ✅ 12-02 | `BLEEDCHECK_RESULT fail=0`(9/9 — 쿠라 「HP 47 → 62」, 붕대 「상처 2 멎음」 한 번, 둘 다 붕대 1) |
| QA-SUR-081 | M5 · M6 | 오픈 베타 공통 아이템: 알은 먹고 팔 수 있다(1 솔). 각인석은 가방에 쌓이고 서고지기가 안 산다 | ① `Grimoire.Items.Table` · `Grimoire.Answers3.Data` · ② QA-TUT-045 와 같은 실행에서 `Grim.Items.Give EnchantStone 3` · `Give Egg 2` · `Eat Egg` · `Sell:Egg` · `Sell:EnchantStone` | 먹기 로그, `Sell:Egg → Sell`, `Sell:EnchantStone → Sell.Refused` | ✅ 12-04 | 자동화 79/79(Items · Shop · Answers3 · Quest · Creatures.Storage · Base · Survival · Dressing) · 로그 세 줄 그대로 |

## 그림

![QA-SUR-067 — 지침 빗나감: 맞은 자리 위 「MISS」(초원, 피곤함 79)](/qa/qa-surv-miss.jpg)

![QA-SUR-004 — 열병: 생존 디버그 글 `Status Fever`, 20초 뒤 체온 37.24 ℃ · 피곤함 0.8](/qa/qa-surv-fever.jpg)

![QA-SUR-024 — 고치기 전(11-06) 밤 — 자동 노출로 낮처럼 보인다](/qa/qa-night.jpg)

![QA-SUR-024 — 고치기 전(11-06) 같은 밤, 자동 노출을 끔(r.EyeAdaptationQuality 0) — 캄캄하다](/qa/qa-night-fixed-exposure.jpg)

![QA-SUR-025 — 비(Grim.Weather.Set All Rain 0)](/qa/qa-rain.jpg)

![QA-SUR-036 — 가방: 칸을 고른 뒤(구운 고기 ×3, 배고픔 30)](/qa/qa-bag-selected.jpg)

![QA-SUR-036 — 음식 칸 더블클릭(×2, 배고픔 60, 「먹었다」 알림)](/qa/qa-bag-doubleclick-food.jpg)

![QA-SUR-036 — 재료 칸 더블클릭(고르기만, 털 ×3 그대로)](/qa/qa-bag-doubleclick-material.jpg)

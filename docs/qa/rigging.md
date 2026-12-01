# QA — 리깅(관절 · 늘어남 · 발)

[QA 절차](../dev/qa) · 기준 [생물 리깅 기준](../art/rigging-guide). 검사 도구: `art/tools/rig_check.py` · `art/tools/rig_check_sheet.py` · `Scripts/Creatures/rig_check_ue.py`. 마지막 실행 **2026-12-02**(브랜치 `claude/rigging-quality-b9cae4`).

## 도구 · 「전」 검수

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-RIG-001 | — | 검사 도구가 몸 하나의 모든 동작 × 모든 프레임을 재고 표 · JSON · 접촉 시트(옆 · 앞 · 3/4, 문제 프레임 빨간 테)를 낸다 | 셸: [다시 재기](../art/rigging-guide#reproduce)의 `rig_check.py` 넷 + `rig_check_sheet.py` | 몸 넷(검은 개 · 재칼로프 · 불씨여우 · 젬냥) 모두 표 · JSON · overview 시트, 오류 없음 | ✅ 12-02 — 동작 4 · 4 · 3 · 24, 젬냥 112k 정점 24 동작 약 25 초(그림 빼고) | `art/rigcheck/before/*.md` · [시트](../art/rigging-guide#before) |
| QA-RIG-002 | — | 검사가 알려진 문제를 잡는다(헛통과 없음) | 셸: 같은 결과에서 ① 공용 달리기 팔꿈치 반대 ② 불씨여우 앞다리 늘어남 ③ 재칼로프 엉덩이 가죽 ④ 젬냥 날기 다리 접기가 실패로 나오는지 + 시트 ③ 눈 | 넷 다 ❌, 시트에서 그 자리가 빨강 | ✅ 12-02 — 팔꿈치 +41° · 여우 다리 늘음 5.24 · 재칼로프 14.57(140 mm) · 젬냥 팔꿈치 +29° / 뒷발목 +14° | [「전」 표](../art/rigging-guide#before) |
| QA-RIG-003 | — | 언리얼 쪽 검사가 가져온 · 리타깃한 애님의 뼈 길이 · 크기를 잰다 | 셸: `rig_check_ue.py`(GRIM_RIGCHECK_LABEL=before, 다른 언리얼 · UBT · measure 0 확인 뒤) | 애님 전부 표, 게임이 쓰는 애님 0 % | ✅ 12-02 — 애님 41, 게임 애님 0 %, 리타깃 여우 걷기 골반 11.6 % · 옛 가져오기 셋 42 ~ 44 %(게임 안 씀) | `art/rigcheck/before/ue_before.md` |

## 고친 뒤(모든 리깅 몸 × 동작)

기준: [자동 검사 기준값](../art/rigging-guide#auto-check)(찢어짐 3 배 · 키 2 %, 다리 늘음 p99.9 2.0 — 측정 뒤 고친 까닭은 그 절). 표: `art/rigcheck/after/*.md`.

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-RIG-010 | — | 검은 개 모든 동작(걷기 · 달리기 · 가만히 · 죽기)이 검사 통과 | 셸: `rig_check.py … SK_BlackDog_set.glb --speed walk=73,run=478` | 뼈 길이 0 · 이음 0 · 찢어짐 0 · 다리 늘음 ≤ 2.0 · 반대 꺾임 0 · 파고듦 ≤ 키 1 % · 미끄러짐 한도 안 | ❌ 12-02 — 걷기 · 가만히 ✅(게임 걷기 · 서 있기), 달리기 다리 늘음 2.33 · 죽기 찢어짐 4 · 2.85. 이음 · 반대 꺾임 · 파고듦 · 미끄러짐은 넷 모두 0/한도 안 | [「후」](../art/rigging-guide#after) |
| QA-RIG-011 | — | 재칼로프 모든 동작이 검사 통과(암컷 몸 포함) | 같음 `--speed hop=85,walk=32` | 같음 | ❌ 12-02 — 가만히만 통과. 뛰기 · 걷기 · 죽기 찢어짐 1 ~ 4 · 다리 늘음 2.43 ~ 2.72(엉덩이 늘어진 털 끝). 전 찢어짐 269 · 465 → 3 · 4, 미끄러짐 10.4 → 0.6 cm | [「후」](../art/rigging-guide#after) |
| QA-RIG-012 | — | 불씨여우(Rigify 공용 뼈대) 모든 동작이 검사 통과 · 관절 자리 표 ✅ | 같음 `--speed walk=37,run=229` | 같음 | ❌ 12-02 — 가만히만 통과. 걷기 · 달리기 · 죽기 엉덩이 가죽 다리 늘음 2.97 ~ 3.92 · 찢어짐 1 ~ 6. 관절이 다리 안으로 들어가 앞다리 늘어남은 그림에서 사라짐(전 다리 늘음 5.24 · 7.61, 미끄러짐 138 → 0.1 cm) | [「후」](../art/rigging-guide#after) |
| QA-RIG-013 | Q263 | 젬냥 동작 24 가 검사 통과(막 · 얼굴 · 꼬리 부피는 예외 목록대로) | 같음 `--speed walk=18,run=104,carry=18` | 같음 | ❌ 12-02 — 14 통과(전 6), 반대 꺾임 0 · 이음 0 · 미끄러짐 모두 한도 안. 남은 10 = 앉기 · 잠 둘 · 날기 둘 · 반가움 · 놀람 · 물어 오기 셋 털 · 막 벌어짐, 걷기 · 뛰기 다리 늘음 2.4 ~ 2.7 → [Q360](../spec/decisions#미결-질문) | [「후」](../art/rigging-guide#after) |
| QA-RIG-014 | — | 언리얼에 다시 가져온 애님이 뼈 길이 · 크기 0 % | `rig_check_ue.py`(GRIM_RIGCHECK_LABEL=after, 다른 언리얼 · 측정 0 확인 뒤) | 게임 애님 모두 ✅ | ✅ 12-02 — 애님 43 중 40 ✅(게임 애님 전부 0 %), ❌ 3 = 게임이 안 쓰는 옛 가져오기([Q361](../spec/decisions#미결-질문)) | `art/rigcheck/after/ue_after.md` |
| QA-RIG-015 | — | 확인 맵 낮 · 밤에서 같은 자리 전 · 후 GIF 가 늘어남 · 반대 꺾임 없이 걷는다 | `build_rig_check_map.py`(낮 · 밤) → `shoot_rig_gif.ps1 -Tag before/after [-Night]` → `make_rig_gif.py` + ③ 눈 | 전 GIF 에 보이던 늘어남 · 반대 꺾임 · 묻힘이 후 GIF 에 없음, 털에 흰 줄 없음 | ✅ 12-02 Claude — 자리 8 × 낮 · 밤, 80 장씩 PASS. 여우 앞다리 늘어남 · 검은 개 팔꿈치 젖힘 · 재칼로프 엉덩이 늘어남이 후에 없음. 처음 「후」에 털 흰 줄(이음 열림) → 고쳐 다시 찍음. **메인 검수 🟡 대기** | [언리얼 전 · 후](../art/rigging-guide#ue) |
| QA-RIG-016 | — | 새 종이 공용 스크립트를 그대로 쓰면 기준이 들어간다(늘이기 끔 · IK 발 고정 · 해부 굽힘 · 관절 자리 맞춤) | 셸: [새 종에 쓰는 법](../art/rigging-guide#new-species) 그대로 불씨여우(SM_FoxfireFox.glb 정적 메시에서 시작)를 만들어 `rig_check.py` | 반대 꺾임 0 · 미끄러짐 · 파고듦 한도 안 · 뼈가 다리 안 | ✅ 12-02 — 반대 꺾임 0 · 미끄러짐 ≤ 0.4 cm · 파고듦 0 · 뼈 자리 그림 확인. 다리 늘음은 QA-RIG-012 그대로(엉덩이) | `blender_rigify_quadruped.py --debug` 그림 |
| QA-RIG-017 | — | 공용 다리 모듈 해부 표가 검사 도구와 같다(한 곳) | 셸: `rig_check.py` 가 `rig_legs.profile` · `joints` 를 불러 씀 · 네 몸 관절 표가 뼈대 종류(tripo4 · tripo5 · rigify · gemew)대로 나옴 | 표 이름 · 꼭지 방향 · 허용각이 관절 지도와 같음 | ✅ 12-02 | `art/rigcheck/after/*.md` 관절 표 |
| QA-RIG-018 | — | UV 이음에서 갈라진 정점이 움직일 때 벌어지지 않는다(언리얼에서 털에 흰 줄 없음) | 셸: `rig_check.py` 「이음 벌어짐」(같은 자리 · 같은 재질 정점 무리) + 언리얼 리깅 확인 맵 ③ 눈 | 모든 몸 × 동작 0.5 mm 아래, 확인 맵에 흰 줄 없음 | ✅ 12-02 블렌더 — 다섯 몸 모두 0.0 mm(고치기 전 새 판 검은 개 41 mm · 원래 Tripo 0). 언리얼은 QA-RIG-015 그림 | `art/rigcheck/after/*.md` |
| QA-RIG-019 | — | 재생 배율 1: 검은 개 · 재칼로프 걷기 · 달리기 애님 땅 속도 = 게임 이동 속도 | 셸: `blender_quadruped_actions.py` 로그 「땅 속도」 + `rig_check.py --speed`(미끄러짐) + 언리얼 DA RigBody 읽기 | 검은 개 300 · 800, 재칼로프 220 · 650 cm/s, 미끄러짐 한도 안 | ✅ 12-02 — 트롯 300 · 갤럽 800 · 뛰기 220 · 빠른 뛰기 650(미끄러짐 ≤ 0.1 cm), DA 같음. 다리 늘음 2.5 ~ 3.4 는 QA-RIG-010 · 011 | `art/rigcheck/after/*.md` · [땅 속도](../art/rigging-guide#speeds) |
| QA-RIG-020 | — | 종마다 관절 점 그림(옆 · 앞)과 가장 나쁜 프레임 같은 각도 전 · 후 보드 | 셸: `rig_joint_view.py` · `rig_before_after.py` + ③ 눈 | 관절이 다리 안 꺾이는 자리, 전 · 후에서 늘어남 · 반대 꺾임이 사라짐 | ✅ 12-02 Claude — **메인 검수 🟡 대기** | [「후」](../art/rigging-guide#after) |
| QA-RIG-021 | — | 두 발 새 공용 뼈대(+ 날개 세트 · 페리톤 굽 변형)가 맞춰지고 동작이 검사를 통과 | 셸: [두 발 새](../art/rigging-guide#bird-rig) 명령을 시험 도형 메시 둘에 | 뼈 이름 · 위계대로, 반대 꺾임 0 · 미끄러짐 · 파고듦 한도 안 | ⏸ 12-02 — 반대 꺾임 · 파고듦 0 · 미끄러짐 ≤ 0.3 cm, 페리톤 3/4 · 새 1/4 통과(찢어짐은 도형 메시 탓 — 진짜 Tripo 메시가 나오면 다시) | `art/rigcheck/bird/*.md` |
| QA-RIG-022 | Q263 | 다시 가져온 젬냥(같은 경로 · 이름 · 뼈 위계)으로 동행 코드가 메시 · 동작 24 를 찾는다(main 7d1710cc 합친 뒤) | ① 빌드 → `Automation RunTests Grimoire.Companion`(다른 언리얼 · 측정 0 확인 뒤) | 6/6, 특히 `Grimoire.Companion.Data`(DA_Gemew_Body 의 동작 24) | ✅ 12-02 — 6/6 통과(Math.Follow · Gift · Mood · Rules · Speak · Data) | 자동화 로그 |
| QA-RIG-023 | — | 진짜 페리톤 Tripo 메시에서 다리 2 · 날개 2 를 세고 두 발 뼈대(굽 변형)를 맞춘다 | 셸: `blender_rig_bird.py art/creatures/peryton/SM_Peryton.glb <tmp> 25000 --legs hoof --debug <png>` 로그 「메시에서 센 다리 · 날개」 + 보드 ③ 눈 | 다리 2 · 날개 2, 시점마다 같은 수 | ⏸ 12-02 — 메시가 다리 4 · 날개 2(보드 peryton-count.jpg). 맞추지 않고 생물 3D 에 다리 둘 메시를 다시 맡김 | [두 발 새](../art/rigging-guide#bird-rig) |

# 개발 기록 — 무엇을 · 어떻게 · 어디에

> 마일스톤 · 갈래별로 **무엇을** 만들었고 **어떻게**(핵심 설계 선택 · 도구) 했는지, **어디에**(코드 · 문서) 있는지, **언제** 합쳤는지, 어떤 **함정**을 밟았는지 짧게 적는다. 사람은 훑어보고, AI 는 새 세션에서 맥락을 잡는 데 쓴다.
>
> 자세한 설계는 각 링크의 시스템 문서가 정본이다. 커밋은 `git log --oneline` 의 짧은 해시. 새 갈래를 합칠 때 이 표에 한 줄 더한다([문서 갱신 체크리스트](./docs-checklist)).

## 일하는 방식

- **메인 세션 + 병렬 하위 세션.** 메인 세션이 마일스톤을 갈래로 나눠 「갈래와 파일 소유」 표([M1 작업 분할](../systems/m1-plan) 등)를 쓰고, 갈래마다 하위 세션이 자기 git 워크트리 · 브랜치(`claude/<이름>-<해시>`)에서 만든 뒤 메인이 `main` 에 「합치기:」 커밋으로 합친다. 공통 기반(태그 · 인터페이스 · 설정)은 갈래를 열기 전에 메인이 `main` 에 먼저 넣는다.
- **공유 파일 규칙**: `Grimoire.Build.cs` 는 끝에 한 줄, `Config/DefaultGame.ini` 는 파일 끝에 자기 섹션만, 새 태그는 자기 폴더, `docs/spec/decisions.md` 는 메인만 고친다([M2 후반 작업 분할](../systems/m2b-plan)).
- **에셋은 스크립트가 원본.** `.uasset` 을 손으로 만들지 않고 `Scripts/<시스템>/*.py` 를 헤드리스 에디터로 돌려 만든다 — 에셋은 결과물이라 언제든 다시 만들 수 있다([M1 — 에셋 만드는 방법](../systems/m1-plan#에셋-만드는-방법)).
- **확인은 자동으로.** 순수 계산은 `*Math` 클래스로 떼어 자동화 테스트(`Grimoire.<시스템>.*`), 복제는 헤드리스 리슨 서버 + 클라이언트 2명 스크립트(`Scripts/**/net_check*.ps1`)가 양쪽 상태를 비교한다. 사람 눈이 필요한 것(연출 · 카메라)은 통합 결과에 「사람 눈으로 볼 것」으로 남긴다.
- **도구**: 그림은 GPT(Codex 이미지 — `art/tools/run_codex_job.sh`), 3D 는 Tripo(`art/tools/tripo.py`) → 블렌더 정리(`art/tools/blender_cleanup.py`) → 언리얼 가져오기(`Scripts/Environment/import_env_asset.py`), 이펙트는 NiagaraToolsets(엔진 실험 플러그인)로 Niagara 를 헤드리스 조립. 문서는 VitePress.

## 타임라인

| 날짜 | 마일스톤 · 갈래 | 무엇을 | 합치기 |
|---|---|---|---|
| 11-04 | M0 셋업 | UE 5.8 C++ 뼈대 · Git LFS · 문서 사이트(VitePress + Netlify) · R01~R16 | `b87087b` `577af2d` |
| 11-05 | 경로 이동 | 한글 · OneDrive 경로 빌드 실패 → `C:\Dev\Grimoire` | `3d6c8ae` |
| 11-05 | M1 완드와 양초 (4갈래) | 캐릭터 · 마법 3개 · 속성 상호작용 · 낮밤 · 생존 | `ff12906`~`7772cf9`, 통합 `ba78ea6` |
| 11-05 | 치트 · 2인 버그 | `GrimSuperCheat`, 원격 불빛 · 완드 위치 수정 | `3a902fd` `7d35f92` |
| 11-05 | M1.5 시전 감각 (3갈래 + 줌) | 전달 방식 · 조준 · 연출, 줌인 조준 | `d0acfbe` `7c5938c` `a69bf88` `794ca1e` |
| 11-05 | M2 살아남기 (4갈래) | 줌 · 날씨 · 생존 · 마법 성장 UI | `24be533` `1df527a` `02de3a3` |
| 11-05 | M2 후반 (4갈래) | 레벨 · 성장 트리, 세이브 v1, 조작 · 기본 공격, 마법탑 튜토리얼 | `5b63272` `76ae11d` `9c27b38` `5ee83ed` |
| 11-05 | M3 생물과 친구 (5갈래) | 생물 · 생태계, 접속 · 메뉴, 아이템 · 요리, 지형 1차, 길들이기 · 탑승 | `34fb755` `6c4796e` `ebc373c` `f3d0dc9` `438b74e`, 통합 `7160145` |
| 11-05 | 지형 다시 만들기 | 레벨 디자인 노트 → 초원 2차 → 마탑 구간 먼저 | `38de2ac` `433c30e` |
| 11-06 | 첫 자체 제작 에셋 | 초원 바위 A(GPT → Tripo → 블렌더 → Nanite) | `89644cf` |
| 11-06 | 목록 · 제안 (문서) | 생물 명단 61종, 스킬북 89권, 인챈트 35종, 1번 지역 콘셉트 40장 | `1a5129c` `31aa6d7` `f8c1e7d` `142afdf` |
| 11-06 | 생물 보관함 (R38) | 데리고 다니기 · 쿠스토디아 · 거점 생물 상자 | `68650ec` |
| 11-06 | 커스터마이징 · 성능 · 이펙트 | 외형 조립, 성능 예산 · 첫 최적화, 이펙트 자체 제작 · 볼트 | `7800e3d` `9b815cf` `1f51324` `a6da3f7` |
| 11-07 | 이펙트 다시 (Q85 · Q86) | 볼트 발사 빛줄기, 물줄기 · 미풍을 볼트 빛 언어로, 사양 파일 조립 · `EFT_Grim_Spell` | 브랜치 `claude/fx-rework-1a2d5c` |
| 11-07 | 사용자 답 Q42 · Q64 · Q71 (코드) | 보관함 처음부터 10칸, 기본 완드 실제 아이템 · 빈 칸 = 주먹질, 마법 실패 알림 · 피식 연출 자리 | (메인이 합침) |
| 11-07 | 수리 해금 Q121 (코드) | 레스티투오(2서클) = 작업대 「수리」 탭 · 조각 하나, 막시마 = 거점 전체 수리, 마법탑 대리 수리(솔) | (메인이 합침) |
| 11-07 | 서클 세 축 Q122 (코드) | 서클 표 `Circles.csv` — 격 차이 위력 · 마나, 슬롯 세트 · 장비 등급 해금, 숙련도 승급 자격, 봉인된 책, 그리모어 「서클」 탭 | 브랜치 `claude/zen-goldwasser-c0e153` |
| 11-08 | 사용자 답 Q102 · Q116~Q120 (코드) | 생성 화면 정면 카메라(얼굴 · 전신 · 끌어서 돌림), 탈진 = 마법만 차단 · 지친 걸음 · 기절 삭제, 길들이기 서클 문턱 → 팰월드식 9제곱 확률 곡선(`CalcCircleScale`) · 파크툼 벤투스 1서클, 기본 공격 연타 창 = 마지막 발부터 1초 · 슬롯 마법이 끊지 않음 | 브랜치 `claude/answers-q116-032c8c`(메인이 합침) |
| 11-09 | 물 재질 Q126 | Water Materials 팩(CC BY) `M_River` 인스턴스로 개울 · 연못 물 표면 교체, 크레딧 문서, 호 길이 UV 연속화 | [물 재질 Q126](#물-재질-q126-2026-11-09) |
| 12-01 | 마법탑 둘레 꾸밈 1차(Q200) · 꽃잎 색(Q205) · 블록아웃 꽃밭 빼기(Q201) · 나비 · 솜 GPT 그림(Q204) | 블렌더 키트 묶음 `surround`(광장 · 화로 제단 · 우물 · 벤치 · 화단 · 선돌 · 마나 판석 · 장작 · 이야기 돌 · 떠 있는 룬 돌, 나나이트) + `tower_surround_place.py`(띠 셋, 복제 안 함 · 폴리지), 시야 검사 `check_tower_sightlines.py`, 앞마당 나무 폴리지로, 겹친 외부 액터 고침(색 보정 볼륨 3 → 1), 자체 꽃 재질 `M_GrimFlower`(위치 색 지도 · Wilt), 팩 나나이트 · 그림 거리 적용(최적화 갈래 스크립트), `remove_blockout_flowers.py`(무리 27 · 꽃 596), 나비 3종 · 솜 아틀라스(codex). 조용한 측정 toweryard 1,834. 아트 톤 점수는 그대로(✓2 △6) — 외관 · 원경 첫 인상이 아직 빈 잔디. 이어서: 커맨드렛 숨김이 저장 안 되던 것(`modify()`) 고침, 1판 마당판 · 화단은 살리고 그 위 바닥 겹 63 포기 걷음, 광장 앞 회색 판 = 튜토리얼 마른 풀 임시 상자(Q276) | [마법탑 둘레 꾸밈](../art/tower-surroundings) |
| 12-01 | 아트 톤 2차 1단계(색보정 · 대기 · 노을) · 참나무 표본 | `make_grade_lut.py`(회화풍 LUT — 원색 초록 누르기 · 분할 톤) · `world_look.py` 2차(안개 · 대기 원근 3.5 · LUT), `AGrimSkyController` 노을 늘이기(`HorizonLinger` · 노을 안개 산란, 화면 전용), GPT 잎 덩이 · 껍질 그림 + `blender_oak.py`(뼈대 → 수관 덩이 3~5 · 굽힌 법선 · 정점 색 그늘/해) · `oak_samples.py`(`M_GrimLeafCard` · `M_GrimBark`, 표본 여섯). 탑 벽돌 점검(코드 읽기 — 상자 돌 V 틈 · 막이 띠 빈칸 → 창가 빛 샘, 통돌 버팀벽). 원경 점수 ✓2, 밤 빛 샘 확인 | [아트 톤 2차](../art/art-tone-pass2) |
| 12-01 | 아트 톤 2차 4단계(바다) · 노을 그늘 채움 · 5단계 조사 | 바다: 팩 `M_Ocean` 인스턴스 `MI_Grim_Sea`(청록 → 남청) + 격자 평면 `SM_Grim_SeaGrid`(엔진 평면 꼭짓점 넷 → 반투명 바다가 먼 안개 색이던 것 고침), `sea_material.py`. 하늘 컨트롤러 `SunsetSkyLightBoost` · `SunsetSkyLightColor`(노을 그늘 풀밭이 검게 꺼지던 것). 회색 원뿔 = 사냥꾼 천막(그레이박스), 떠 있는 회색 = 룬 돌 폴리지 + 땅에서 뜬 엔진 육면체 폴리지 여섯 | [아트 톤 2차](../art/art-tone-pass2) |
| 12-01 | 아트 톤 2차 5단계(임시 소품 · 방 조명) | 맵 인스턴스 덮어쓰기만(C++ 그대로): 사냥꾼 야영지(키트 `camp` — 범포 천막 · 상자 · 의자 · 틀), 떠 있는 룬 돌 빛 띠, 탑 600 m 안 FT_Block 블록아웃 778 인스턴스 뺌(`tower_block_override.json` — 장작 · 옛 야영지만 키트로), 마른 풀 · 작물 · 솥(Megascans) · 거점 터 표시(`tutorial_props_dress.py` — 슬롯 0 기본 재질로 게임 색 유지 · 상자 충돌), 봉인 사슬 다시, 연금실 초록 · 어두운 방 빛(`tower_light_tune.py`) | [아트 톤 2차](../art/art-tone-pass2) |
| 12-01 | 아트 톤 2차 2단계 나무(사용자 「표본을 다듬어보자」) | `blender_oak.py` 다듬기(속 그늘 껍질 · 바깥 보는 끝 잎 · 낮은 잎 · 처지는 가지 막음) + 종 넷 × 변형 11, `oak_assets.py`(LOD 셋 · 줄기 캡슐 충돌 · 황금 올리브 색) · `tower_trees.py`(600 m 안 StyleHex · 옛 앞마당 · 황금 나무 656 → 참나무 · 덤불 1,246, 시야 규칙 · 이웃 변형 피함 · 숲 덩이 12 · 바위 곁 덤불) | [아트 톤 2차](../art/art-tone-pass2) |
| 12-01 | 아트 톤 2차 2단계 나머지(잎 색 · 지면 색 변화) | 잎 채도 · 밝기 낮춤 · 덩이 밑 그늘 키움(`oak_assets.py` · `blender_oak.py`, 나무 다시 놓음), 덤불 · 작은 · 중간 나무 먼 LOD 그림자 끔, `M_Terrain_Dress` 올리브 풀 + 얼룩 층(마른 풀 금빛 노이즈 · 비탈 · 등성이, 낮은 땅 짙은 풀, 바위 둘레 이끼, 길 가장자리 맨흙 — `dress_assets.py` · `terrain_tone.py`), 풀 메시 재질 인스턴스 넷(올리브 · 마른 풀) · 크기 변화 넓힘. 원경 ✗ 없어짐(✓3 △5) · 중경 ✓4 △4. `run_all.ps1` 에 L_OpenBeta 튜토리얼 단계 | [아트 톤 2차](../art/art-tone-pass2) |
| 12-01 | 아트 톤 2차 바다 마무리 · 사과나무(Q282) | 바다: 팩 `M_Ocean` 복사본 `M_Grim_Ocean`(`sea_material.py` — 출력 핀 앞에만 노드: 거품 발광 밝은 몫 × 해빛 밝기 · 먼 거리, 먼 노멀 평평) — 노을 역광 해안 흰 줄 · 수평선 띠 · 밤 해안 줄 없앰(밤에 해를 숨기면 해 방향 노드가 기본값이던 함정). 사과나무: 생성기 사과 종 셋(몸 + 같은 원점 열매 메시 — D33 덧붙은 메시용, `M_GrimApple`) · `apple_trees.py`(탑 동쪽 앞마당 양옆 셋, 액터 상자 겹침 · 나선 자리 찾기) — 시야 PASS · 튜토리얼 18/18 | [아트 톤 2차](../art/art-tone-pass2) |
| 12-01 | 길 표지 기둥 · 사과나무 꼭대기 덩이 · Q305 확인 | 레벨 디자인 그레이박스 `Waystone_NN`(회색 기둥 · 노란 공) → 키트 `SM_Camp_Waystone`(`waystone_dress.py`, 600 m 안 8), 사과나무 생성기 `cap`(평평한 갓 위), Q305 — 이 브랜치 맵은 팩 소품 나나이트 교체가 이미 되어 있음(남은 팩 메시 = 반투명 유리병 4), 되돌려 찍은 근접 다섯 곳이 같다 | [아트 톤 2차](../art/art-tone-pass2) |
| 12-01 | Q305 조용한 측정 · 튜토리얼 검사 시간 | `measure.ps1 -TowerOnly`(`q305_tower2`) 앞마당 드로 콜 1,792 · GPU 5.34 ms(예산 안), 다른 세션 프로세스가 낀 1회차는 버림. `check_tutorial.ps1` 기본 95 → 130 초(로드 지연으로 뒤쪽 단계가 잘리던 FAIL) | [QA — 성능](../qa/perf) |
| 12-01 | 아트 톤 2차 통합 준비 | main(7ad1a2ca) 합침 — 맵 · 바이너리 충돌 없음, 문서 충돌 풀이(main 리디자인 QA-LVL-081~088 → 102~109, 초원 QA-MDW 068 · 069 → 074 · 075, ReactiveProps.csv 다시 만듦). 빌드 · 자동화 244 · 튜토리얼 두 맵 · 탑 시야 PASS. art-tone-pass2 에 마지막 점수표(원경 ✓3 △5 · 중경 ✓4 △4 · 근접 ✓3 △5 · 실내 ✓4 △4)와 「탑 몸체는 리디자인 대기」 | [아트 톤 2차](../art/art-tone-pass2) |
| 11-30 | 마법탑 스캔 표면 재질 | 사용자 허락 뒤 Fab 무료 Megascans 셋(바위 · 슬레이트 지붕 · 낡은 나무판) 2K 를 웹에서 받아 색 · 노멀 · 거칠기만 가져옴(`GRIM_SCAN_SRC`), 마스터 재질에 스캔 층(밝기 결 · 노멀 더하기 · 거칠기, 색은 우리 Tint), 같은 구도 전 · 후 `tower3scan-*`. 성능 재기 · 세기 다듬기는 통합 성능 측정 뒤로 미룸 | [마법탑 실내 「스캔 표면 재질」](../art/tower-interior#스캔-표면-재질-2026-11-30-사용자-허락-뒤) |
| 12-01 | 사용자 답 Q197 · Q214 · Q219 · Q222~Q225 · Q270 · Q271 (문서) | 구역 문구 · 경계 그대로 · 거울못 큰 못마다 하나 · 젬냥 키 아트 따로 · 산산이도 파크툼(예외 규칙 최대한 없음 — 생물 원칙) · 불씨도둑은 플레이어가 켠 길가 불도 · 거울못 2명 · 방울코 1명 · 보스 셋 길들임 · 크기 층 확정, 새 미결 Q313(데리고 다니면 무게 — 팰월드 파트너 스킬 조사) · Q314~Q316(아스피도켈론 길들이기 · 부르기 · 등 위 거점) | [사용자 답 Q197 …](#사용자-답-q197-·-q214-·-q219-·-q222-q225-·-q270-·-q271-2026-12-01) · 브랜치 `claude/answers-q151-q169-4f4754` |
| 11-30 | 사용자 답 Q201 · Q204 · Q221 · Q212 · Q213 (문서) | 3차 꽃밭 35 곳 빼기(Q201) · 나비 · 솜 다시 그리기(Q204) — 마법탑 세션 몫, 새 후보 다섯 고름(산산이 조건부) → 오픈 베타 31종(Q221 · Q212 · Q213), 생물 명단 · 생물 콘셉트 페이지에 고름 표시 | [사용자 답 Q201 · Q204 · Q221 …](#사용자-답-q201-·-q204-·-q221-·-q212-·-q213-2026-11-30) · 브랜치 `claude/answers-q151-q169-4f4754` |
| 11-30 | 생물 행동 — 맨드레이크 · 세이렌 · 검은 개 (Q203 · Q210 · Q211) | 맨드레이크 묻힘 → 공격하면 비명 기절 → 도망 → 다시 묻힘, 어인 세이렌 공중 유영 · 홀림 노래 · 경고 울음 · 방범(말 없음), 검은 개 켜진 등잔 빛 안으로 안 들어감. 팰월드 수상 팰 웹 조사, 소리 셋 코드 합성, 맵 대신 런타임 서식 구역 표 | [생물 행동](../spec/creature-behaviors) · [생물 시스템 — 종 행동](../systems/creatures#종-행동-—-맨드레이크-·-세이렌-·-검은-개) · 브랜치 `claude/creature-behavior-67535d` |
| 12-01 | 생물 행동 답 Q300 ~ Q304 · 길들이기 2인 흔들림 | 비명은 생물 · 마법사 모두, 전투 끝(Q312 제안: 10초 조용 + 12 m 비움) 뒤 30초 다시 묻힘, 세이렌 노래 = 혼란(몸 숙임 · 먹먹함 · 같은 씨드의 비틀거림 — 모션 · 소리 임시), 방범 = 거점 영역 안 적대 생물 · 침입자 · 주인을 때린 상대. 길들이기 점검의 표적이 맵 밖일 때 다른 방향으로 · 빈 포트 | 브랜치 `claude/creature-behavior-67535d` |
| 12-01 | 2인 점검 흔들림 — 파크툼 빗나감 · 서버 조준 바꿈 | 「호스트 파크툼이 재칼로프를 빗나감」은 최적화 탓이 아니었다: 점검 스크립트의 시계 · 자리(길들이기 · 생물 시간표를 `AfterJoin` 기준으로 — BUG-007, 시전 직전 표적 묶기 `Grim.Taming.Hold`, 켈피를 클라이언트 뒤에) + **게임 버그 하나** — 제자리에서 홱 돌아 바로 쏘면 서버 시선이 낡아 조준이 거부됨 → 시전 직전 시선을 먼저 보냄(`Server_SyncAimView`) | [2인 점검 흔들림 — 파크툼](#_2인-점검-흔들림-—-파크툼-빗나감-·-서버-조준-바꿈-2026-12-01) |
| 11-30 | 최적화 패스 — 복제 객체 · 드로 콜 여유 | 맵 원소 사물 처음 휴면(`DORM_Initial`, 복제 객체 275 ~ 290 → 80 ~ 95), 그림 거리 규칙 · 탑 팩 소품 나나이트 스크립트(맵 적용은 마법탑 갈래 — 언덕 1,796 → 1,524 · 앞마당 2,007 → 1,637), 이중 바인딩 ensure, 측정 진단 | [최적화 패스](#최적화-패스-—-복제-객체-·-드로-콜-2026-11-30) |
| 11-30 | 사용자 답 Q163 · Q190 · Q192 · Q195~Q213 일부 (문서) | 들풀 반지 = HP 자연 회복(Q163 · Q287), 열병 = 마나 회복 ↓ · 피곤함 ↑ · 감기와 같은 낫는 법(Q190), 탑 둘레 가장 빽빽하게(Q200), 맨드레이크 · 세이렌 행동(Q210 · Q211) 등 14 답 기록, 구역 문구 · 경계 검토 자료(Q197 — 그림 둘 · 표) | [사용자 답 Q163 · Q190 …](#사용자-답-q163-·-q190-·-q192-·-q195-q213-일부-2026-11-30) · 브랜치 `claude/answers-q151-q169-4f4754` |
| 12-01 | 지도 답 Q290 ~ Q294 | 야생 마법 생물 표시 끔(탐지 마법 · 길들인 생물 감각 때만 — 나중) · 오픈 베타는 구운 종이 지도, 나중 손그림 양피지 · 핀 공유 그대로 · 층 지도는 마법탑만(작은 집 · 굴은 다각형 「실내」) · 사냥꾼 범위 그대로 | [지도 답 Q290 ~ Q294](#지도-답-q290-q294-2026-12-01) · 브랜치 `claude/minimap-1a96c5` |
| 11-30 | 통합 — 마법탑 3판 · 생존 조정 · 채집 규칙 · 미니맵 · 생물 3D | 다섯 갈래를 한 갈래에 합쳐 빌드 · 자동화 227/227 · 게임 점검 21 + 7 · 전체 성능 측정(모두 예산 안, 복제 객체 여유 7) | [통합 11-30](#통합-—-마법탑-3판-·-생존-조정-·-채집-규칙-·-미니맵-·-생물-3d-2026-11-30) · 브랜치 `claude/answers-q151-q169-4f4754` |
| 11-30 | 사용자 답 Q50 · Q151~Q169 · Q180 뒤 미결 정리 (문서) | Q50 30종 구성 확인 · 줍기(Q151) · 도감 사다리(Q152) · 재생 3일(Q153) · 크기별 마법 비율과 흥미지점 다시 나누기(Q156) · 1번 지역 이야기 초안(Q157) · 전설 길들이기 · 재등장(Q160 · Q161) · 음료 잔 수(Q164) · 시전 속도(Q166) · 미니맵 아이콘(Q169), 생물 크기 조사(팰월드 · 호그와트 레거시), Q180~Q229 정리, 새 미결 Q270~Q273 | [사용자 답 Q50 · Q151~Q169](#사용자-답-q50-·-q151-q169-·-q180-뒤-미결-정리-2026-11-30) · 브랜치 `claude/answers-q151-q169-4f4754` |
| 11-30 | 채집 · 줍기 · 다시 나기 (Q151 · Q153 · Q154, 코드) | 손 채집(F)은 바로 가방, 공격 채집(마법 · 기본 공격)은 땅에 떨어지고 **가까이(2 m) 가면 저절로 줍기** — 서버 `UGrimItemSubsystem` 이 0.25초 타이머로 폰 × 픽업 거리만(겹침 · 틱 없음), 친 사람 10초 우선, 가방 참은 땅에 남고 알림 한 번, 마스코트가 같은 `CollectPickup` 을 쓰게. 자원은 아침 대신 **게임 3일 뒤**(`ResetRule=Respawn` · `ResourceRespawnGameDays` 서버 설정, 절대 게임 일로 세이브 — 재시작 뒤에도 그대로), 수집품은 사람별 한 번. 사과나무 D33(반응 소품 한 행 + 규칙 두 행 + `BonusRewards` · `RewardScatter`) · 사과 아이템. 불 번짐(Q154)은 지금 규칙 그대로. 세이브를 읽을 때 소품 보상이 또 떨어지던 것도 고침. 새 미결 Q280~Q284 | [초원 꾸밈 — 채집 · 줍기 · 다시 나기](../systems/meadow-dressing#채집-·-줍기-·-다시-나기-q151-·-q153-·-q154-—-2026-11-30) · 브랜치 `claude/gather-rules-53b77d` |
| 12-01 | 채집물 · 획득물 정의 (Q286 — 문서) | 아이템 53 마다 얻는 곳 · 지역 · 길 · 다시 나기 · 쓰임을 한 표로(데이터 표 · 전리품 · 레시피 · 상점 · 튜토리얼 · 도감을 다 훑음), 스펙에만 있는 채집물 15 · 오픈 베타 31 종 전리품 규칙, 지역별 · 방식별 요약. 구멍: 얻는 곳 없음(꿀 · 깨움콩 · 수초 · 솔 · 야생 허브 · 소금 · 파크툼 계약서 · 레스티투오), 쓰임 없음 8(솜씨앗 · 재 · 뿔 · 켈피 둘 · 맨드레이크 둘 · 세이렌 비늘), 겹침(스킬북 ID 둘씩 · 체온 물약 = 스튜 · 참나무 완드 = 기본 완드). 데이터 행은 제안 상태, 새 미결 Q335~Q337 | [채집물 · 획득물](../spec/items-sources) · 브랜치 `claude/gather-rules-53b77d` |
| 12-01 | 채집 답 Q280~Q284 (코드 · 설계) | 생물 전리품도 마지막 일격(길들인 생물이 잡으면 그 주인)에게 10초 우선(`SpawnLootPickups` 에 키), 땅의 픽업은 **게임 하루(48분) 뒤 사라짐**(`PickupLifetimeGameDays` · 5초 타이머 날짜 비교 · 세이브 v2 절대 날 · 맵에 놓은 것은 그대로), 사과나무 줄기만 폰을 막는 `PawnBlocker`(행 `BlockExtent`) · 마탑 근처 2~3 그루 넘길 조건, 「공격으로 친다」 안내 없이 마법으로만 + 벌목 · 채광 설계(마탑 참나무 1,246 중 표시한 일부만 `Strike` 셀 점 — 연결은 나무가 `main` 에 온 뒤), 다시 날 때 눈앞에서 그대로(서버 부담 없음 — 문서). 2인 점검에 우선권 10초 · 사라짐 복제, 콘솔 `Grim.Items.SpawnOwned` · `ExpireNow` | [초원 꾸밈 — 벌목 · 채광](../systems/meadow-dressing#벌목-·-채광-q281-—-설계) · 브랜치 `claude/gather-rules-53b77d` |
| 11-30 | 마법 생물 3D — 새 종 다섯 모델링 시트 | 사용자가 Q221 에서 고른 산산이 · 방울코 · 정동걸음이 · 거울못 · 불씨도둑을 1번 지역과 같은 흐름으로: `sheets3d.py` 의 `NEW5`(종별 3D 메모 · 마법 층 · `write-new`), GPT 시트 → 자르기 · 눈 검수 → 완성 예상. 산산이는 맞붙은 몸을 시트로, 흩어짐은 판 메시를 코드로 벌렸다 모으는 연출로 — 넣음 권함(Q310). 다섯 다 Q270 ① 안, 거울못 탑승은 Q311. **함정**: 콘셉트 PNG 는 gitignore 라 워크트리 `raw/` 에 없다 — `.refs` 가 그곳을 가리키면 codex 가 멈추지 않고 글만으로 그린다(처음 11장) → 로그의 「찾지 못」을 먼저 본다 | [마법 생물 3D — 새 종 다섯](../art/creature-3d#new5) · `art/creatures/sheets3d.py` · [QA-CRE-060~057](../qa/creatures) | 브랜치 `claude/creature-3d-r1-0a8a98` |
| 11-30 | 마법 생물 3D 2단계 — Tripo · 게임 안 메시 | Tripo Studio 웹(사용자 크롬)으로 6종(H3.0 + 2K = 종당 30, 180 크레딧) → 블렌더 15만 면(5만은 UV 이음매 흰 점) → 언리얼 `M_GrimCreature`(색으로 고르는 발광 마스크) · 확인 맵 `L_CreatureCheck`(돌린 넷 + 1.8 m 마네킹, `shoot_creature_check.ps1`) → 부위 `CustomMesh` 로 재칼로프 · 켈피 · 검은 개 게임 안 몸 교체(죽은 자세 땅 붙이기). 위스프 나방은 블렌더(시트 등 쪽 그림 투영 · 날갯짓 WPO). 메인 검수 뒤 고침: 잠든 자세가 메시 몸을 눌러 발이 뜸 → 땅 붙이기, 죽은 자세 `DeadMeshSinkRatio`, 발광 세기 낮춤(켈피 2 → 0.12 등 · 갈기 채도 −35 %), 밤 판 확인 맵. 함정: Studio 「이미지 일괄 3D 변환」은 그림마다 모델(4 배 크레딧), PS 5.1 은 BOM 없는 .ps1 의 한글 주석이 다음 줄을 삼킨다, `tripo.py` 는 User-Agent 없으면 Cloudflare 1010 | [마법 생물 3D 「2단계」](../art/creature-3d#tripo) · 브랜치 `claude/creature-3d-r1-0a8a98` |
| 11-30 | 마법 생물 3D 1단계 — 모델링 시트 | 1번 지역 10종을 Tripo 에 넣기 전에 GPT 모델링 시트로: 조건(3 × 2 · 정투영 · 중립 자세 · 평평한 조명 · 몸만 · 덩어리 정리)을 `art/creatures/sheets3d.py` 에 두고 콘셉트를 참고 그림으로 한 장씩 → 눈 검수 + 자르기 수치(키 · 좌우 실루엣 IoU) → 18장 중 7장 쳐냄. 메인 검수(대표 부위가 줄어 평범한 동물) 뒤 켈피 · 재칼로프 · 멧돼지를 다시(23장 중 12장 쳐냄), 종마다 「마법 층」(Tripo 몸 · 블렌더 부위 · 재질 마스크 · FX) 표와 완성 예상 그림. 자를 때 네 시점 키를 맞추고 오른쪽은 왼쪽 거울. 위스프 나방은 블렌더 + FX, 바로메츠는 그림 · 글이 달라 A · B(Q250). Tripo 크레딧 0 — 사용자 확인 뒤 2단계 | [마법 생물 3D](../art/creature-3d) · 브랜치 `claude/creature-3d-r1-0a8a98` |
| 11-30 | 마법탑 3판 — 더 높고 크게 · 아트 톤 · 무드 조명 (Q230 ~ Q238) | 지름 38 m · 처마 64 m(혼천의 꼭대기 75 m) · 1층 9 m · 윗탑 4단, 대홀 창가 큰 아치 창, 깨진 돌 · 깊은 줄눈 · 트레이서리 · 놋쇠 테 · 첨탑 · 문장, 잎 모양 덩굴, 2K 재질 + 아래쪽 때 · 스캔 이끼(Megascans), 앞마당 바닥 겹 · 케나풍 나무, 벽 속 장식 자동 검사 · 벽면에 붙이기, 무드 조명(실내 노출 · 빛 웅덩이 · 빛줄기 판 · 방별 색온도) · 화면 톤(안개 · 대기 · 색 보정). 코드: 첫 스폰 4층 「내 방」(`GrimSpawnSettings` · `ChoosePlayerStart`), 튜토리얼 0단계 글, 연금 솥 `AGrimCauldron` · 물약 셋 | [마법탑 실내 「3판」](../art/tower-interior#_3판-—-더-높고-크게-q238-2026-11-30) · [튜토리얼 「시작 자리」](../systems/tutorial#시작-자리-q230-·-q234) · [건축 「연금 솥」](../systems/building#연금-솥-agrimcauldron-q231) |
| 11-30 | 마법탑 2판 검수 반영 | 나나이트가 가는 면을 가시로 줄여 가는 조각을 `_Thin`(나나이트 끔) 메시로 분리, 벽 속 막이 · 테가 벽 두께를 덮음, 실내 돌 이끼 끔, 외관 단 들이기 · 옥상 테라스 · 윗탑, 실내 꾸밈 2차 | [마법탑 실내 「검수 반영」](../art/tower-interior#검수-반영-2026-11-30-2차) |
| 11-30 | 마법탑 2판 — 들어가 사는 큰 탑 (Q180) | 큰 성 실내 레벨 디자인에서 원리만 조사 → 설계 문서 · 평면 자료(`tower2_plan.py`) → 블렌더 키트로 속 빈 탑(지름 33 m · 6층 + 관측층 · 아트리움 · 나선 대계단 · 층별 충돌 전용 메시) → 게임 액터 옮기기 · 시설(침대 · 상자 · 작업대 · 밭 · 생물 보관함 · 벽난로) · 방 꾸밈(키트 + EnchantedPotionRoom). Tripo 앞마당 소품 넷(240 크레딧). `Grim.Perf.Goto` 에 발 높이 인자 | [마법탑 실내 레벨 디자인](../art/tower-interior) · [레벨 디자인 「13」](./level-design#_13-마법탑-2판-—-들어가-사는-큰-탑-2026-11-30) · 브랜치 `claude/tower-artstyle-3be908` |
| 12-01 | 공용 전투 상태 Q338 · Q339 | `UGrimCombatStateComponent`(플레이어 · 생물) + `State.InCombat`, 10초 · 12 m 는 ini(종이 덮어씀), 전투 중 잠 · 밤 건너뛰기 거부(까닭 알림) · 전투 뒤 1분 회복 ×1.5, 맨드레이크 다시 묻힘이 공용 상태를 씀 | 브랜치 `claude/survival-tuning-3c9861` |
| 12-01 | 채집물 목록 정리 — 코드 몫 | 스킬북 아이템 ID 하나로(`Skillbook_Custodia` · `Skillbook_Restituo`, 옛 세이브는 ini `ItemIdRedirects`), 체온 물약 · 참나무 완드 차이 제안(수치 그대로), 생존 스펙 미결 줄(Q280~Q284) 정리 | 브랜치 `claude/survival-tuning-3c9861` |
| 12-01 | 사용자 답 Q288 · Q312 (성장 트리 · 전투 상태 조사) | 시전 속도 노드 둘을 5서클 줄로, 완드 다루기 갈래 위쪽은 완드가 덜 닳는다 −5 % · 마나 소모 −2 %(`Wand.Durability` 가 완드 닳기에 실제로 이어짐), 「전투 끝」 공용화 조사 · 제안([전투 상태](../systems/combat-state), 새 미결 Q338 · Q339) | 브랜치 `claude/survival-tuning-3c9861` |
| 12-01 | 사용자 답 Q240 ~ Q242 (생존) | 침대 없이 죽으면 탑 4층 방 여덟 가운데 무작위로 부활(서버 `AGrimGameMode::ChooseRespawnStart`, 후보 ini `RespawnRoomNumbers`), 먹고 마시는 버프 한 칸 · 연금 솥 불 세기 = 속도만은 문서로 | 브랜치 `claude/survival-tuning-3c9861` |
| 11-30 | 사용자 답 2차 Q163 · Q190 · Q192 · Q195 · Q202 (코드) | 감기 · 열병은 정상 체온에서만 낫고(들꽃차 −150초 · 해독 물약 · 신성 치료 자리 `UGrimCureDiseaseEffect`), 열병 = 마나 회복 ↓ + 피곤함 ↑, 들풀 반지 HP 자연 회복 +10 %, 물 · 바람 · 빛 볼트 묶음, 큰 구역 첫 진입 경험치 100, 붕대 · 침낭 · 재 거름 | [아래](#생존-·-마법-2차-q163-·-q190-·-q192-·-q195-·-q202-2026-11-30) |
| 11-30 | 사용자 답 Q163~Q166 (코드) | 깨움차 · 각성 강장제(하루 2 · 1잔, 게임 날짜가 바뀌면 처음으로 — 서버 · 세이브 v3), 「시전 속도」는 시전 시간에만 · 쿨다운은 숙련도만(코드 고침), 지침 수치 확정, 들풀 반지 「채집 2배」 제안은 겹침이라 보류(Q287) | [피곤함 음료 · 시전 속도](#피곤함-음료-·-시전-속도-q163-q166-2026-11-30) |
| 12-01 | 마법 생물 3D — 새 다섯 · 남은 셋 Tripo · 리깅 시범 | 사용자 승인(새 5종 시트 · Q310 산산이 넣음 · Q311 거울못 앉는 자리 · 불러 타기, 오픈 베타 31종) 뒤 Tripo Studio(크롬) H3.0 · 2K 로 산산이 · 방울코 · 정동걸음이 · 거울못 · 불씨도둑 · 볼퍼팅어 · 흙닭 · 바로메츠(Q250 A) 여덟 종(240 크레딧), 블렌더 정리 15만 면(`blender_cleanup.py --span` — 지름이 정본인 거울못), 시트와 같은 네 각도 렌더 `blender_views.py` → 비교 보드 · 아트 방향 여덟 키워드 평가(정동걸음이 다리 6 → 4 만 △). 리깅 시범(Q253 ②, 검은 개): 자동 리깅은 48.6만 면에서 거절 → 리토폴로지 2만 면(35) → 「기타」 리깅 뼈 33(20) → 걷기 프리셋 · 제자리 내보내기(무료). 잔액 6200 → 5905. 「재개」 뒤 언리얼: 여덟 가져오기 · `MI_<종>`(발광 산산이 0.15 · 정동걸음이 0.35 — 첫 값이 밤에 바닥을 물들여 낮춤) · 확인 맵 낮 · 밤 촬영, 리깅 개는 `blender_rig_cleanup.py`(섞여 온 Icosphere 지움 · 1.15 m) → `import_creature_rig.py` 스켈레탈 + 걷기, 확인 맵에서 걷기 재생. **함정**: 확인 맵 다시 만들 때 커맨드렛 `delete_asset` 이 디스크 `.umap` 을 못 지워 `new_level` 실패 — 파일을 먼저 지운다. 같은 날 메인이 준 **조용한 시간**(다른 언리얼 0 개)에 main 46965a2c 를 합쳐(명단 충돌 · QA 번호 겹침 → 이 갈래 QA 060~071) 빌드 — main 의 `GrimCreatureBehaviorTests.cpp` 가 유니티 빌드에서 C4459(파일 범위 `using namespace` 가 `Flags` 를 다음 파일로 흘림)로 깨져 `BehaviorTestFlags` 로 이름을 바꿈. 2인 생물 FAIL 3(클라이언트가 한 단계 앞에 덤프 — 알려진 시계 흔들림, 값 어긋남 없음) · 길들이기 **PASS(fail=0)** · 렌더 6.02 ~ 7.00 ms(✅, 11-30 넘김은 부하 탓) | [2단계 둘째](../art/creature-3d#tripo-2) · 브랜치 `claude/creature-3d-r1-0a8a98` |
| 12-01 | 마법 생물 3D — 게임 안 리깅 몸 · 세 길 견줌 · 개체 색 (Q253 · Q254) | 사용자 「253 1~3번길을 모두 사용하면서 어색하면 계속 수정하면서 함 · 254 제안대로」. main 2c125f29 합침(통합 준비 `be41750c` — 빌드 · 자동화 235/235 · 2인 생물 · 길들이기 fail=0). 종 정의 `RigBody`(스켈레탈 + 걷기 — 재생 속도 = 이동 속도 ÷ 발 미끄러짐 없는 속도) · `MeshVariation`(커스텀 프리미티브 데이터로 털 색조 곱 · 마스크 색상 · 성별 부풀림 — 개체마다 MID 없음), 콘솔 `Grim.Creature.MeshVariation`. 게임 안 검은 개(Tripo 걷기) · 재칼로프(Tripo 리깅 + 블렌더 키 hop — Tripo 프리셋은 개처럼 걷고 AI 동작은 사람형만) 걷는다, 불씨여우는 Rigify 늑대 메타리그 + 개 걷기 IK 리타깃(확인 맵). 리토폴로지 2 ~ 2.5만 면 + LOD 3 단(Q307). 함정: 리깅 GLB 물체 배율이 언리얼에서 두 번 곱해짐(1.15 → 1.63 m) · 스켈레탈 슬롯을 파이썬으로 바꾸면 비어 회색 · 물리 애셋 경계로 몸이 뜸 · Tripo 메시는 정점을 붙여야 뼈 열 가중치가 풀림. 새 미결 Q340 ~ Q342. Tripo 75 크레딧(잔액 5710) | [마법 생물 3D — 게임 안 리깅 몸](../art/creature-3d#rig-ingame) · [진짜 메시 몸](../systems/creatures#mesh-body) · QA-CRE-072 ~ 077 |
| 12-01 | 마법 생물 3D — Q307 견줌(리토폴로지 · 나나이트 스켈레탈 · Tripo 저면) | 사용자 「둘다해서 어떤게 효율적인지 알려줘 · 2~3만면으로 애초에 트라이포에서부터 제한해서 뽑는게 낫지 않나?」. 검은 개 A(Tripo 리토폴로지 2만 + LOD) · B(15만 + 블렌더 뼈 열 가중치 → 나나이트 스켈레탈 — UE 5.8 기본 켬) · B0(나나이트 끔) · C(Tripo 처음부터 2.5만 → 바로 리깅, 50 크레딧). 측정 명령 `Grim.Perf.Crowd`(걷는 스켈레탈 무리) · `Scripts/Perf/measure_rig.ps1`. 30 마리에서 렌더 스레드 A 6.35 · B 5.10 · C 6.53 ms(드로 콜 304 대 185), GPU 0.4 ms 안, B0 그림자 4 배. 모습은 B 가 가까이서 조금 날카로울 뿐. 추천: 새 종은 C, 무리 종만 B 시범 → 사용자 「307은 추천대로 ㄱㄱ」로 확정, 종 제작 순서를 3D 문서에. 같은 조용한 시간에 `-Only Render`(렌더 6.23 ~ 7.96 · GPU 4.63 ~ 5.37 예산 안). Tripo 잔액 5660 | [마법 생물 3D — Q307 견줌](../art/creature-3d#q307) · QA-CRE-078 |
| 11-19 | 마법탑 외관 Tripo 시험 | 콘셉트 그림 한 장 → Tripo Studio 웹(크롬, 55 크레딧) → GLB(삼각형 189만, 4K) → 블렌더 검토 렌더(`art/tools/inspect_glb.py`). 언리얼 배치 전, 1층 방과 맞추는 길은 Q180 | [Tripo 외관 시험](../art/tower-art#tripo-외관-시험-2026-11-19) · 브랜치 `claude/tower-artstyle-3be908` |
| 11-18 | 마법탑 구역 아트 시범 (Q96) | 탑 외관 · 1층 · 앞마당을 자체 제작 에셋으로 — 블렌더 모듈 키트 43 · 절차 텍스처 21 · `M_GrimEnv_Master` + 인스턴스 15, 그레이박스 · 팩은 숨김(충돌 유지), 풀 제외 볼륨(BUG-010) | [마법탑 구역 아트 시범](../art/tower-art) · 브랜치 `claude/tower-artstyle-3be908` |
| 11-09 | 초원 꾸밈 기획 (문서) | 소품을 마법 반응으로 — 요소 32 · 장면 8 · 분포 규칙 · 1차 11(Q150~Q157), 다른 게임 조사 근거 | [초원 꾸밈](../spec/meadow-dressing) |
| 11-18 | 밤 화면 Q101 | 해가 진 뒤 자동 노출 하한(−5.5 → −2 EV100) · 채도 빼기, 달빛 최저 높이 30°, 불씨 섬광 · 터짐 빛 — 달빛 아래 실루엣, 낮 · 노을 · 탑 안 그대로(BUG-008) | [밤 화면 Q101](#밤-화면-q101-—-달빛-아래-실루엣-2026-11-18) |
| 11-18 | 마법 · 생존 결정 맞추기 (코드) | 발사 빛줄기는 원격 지연 당김에만(Q110) · 연출 묶음 부모 태그로 · 무속성 · 땅 · 어둠 볼트 묶음 + 연기 가닥 · 돌가루(Q113 · Q87) · 열병 + 모자람 3 이상 5분 질병(Q115) · 지침 = 시전 시간 · 「MISS」(Q132) · 막시마 · 전설 7서클 규칙(Q133 · Q134) · 「포만」 · 쿠스토디아 막시마 줄 삭제(Q53 · Q61) | [마법 · 생존 결정 맞추기](#마법-·-생존-결정-맞추기-2026-11-18) |
| 11-18 | 사용자 답 Q46~Q110 (문서) | 전설도 길들일 수 있다(Q48) · 피곤함 · 배고픔은 인챈트로 못 막고 커피 · 에너지 드링크로(Q53) · 인챈트 칸 · 단계는 데이터에(Q51) · 묶음 알리는 법(Q54) · 보관은 크기 무관(Q61) · 천둥새도 잡는다(Q162) · 마법탑 아트풍 시범(Q96) · Q85 빛줄기는 원격만(Q110) 등, 새 미결 Q160 · Q161 · Q163 · Q164 | [사용자 답 Q46~Q110](#사용자-답-q46-q110-→-문서-2026-11-18) |
| 11-18 | 사용자 답 Q111~Q150 (문서) | 낙뢰는 빛 자극 하나(Q111) · 밤 건너뛰기 비율은 서버 옵션 기본 전원(Q114) · 열병 추가 · 그늘 더위 −1 없음(Q115) · 피곤함 「지침」 = 시전 시간 · 맞은 뒤 빗나감 MISS(Q132) — 시전 속도와 쿨다운 용어 정리 · 레스티투오 하나씩 수리(Q123) · 「개인만 무료」 받아 둘 14 개(Q128) · 크레딧은 설정 안 탭(Q137) · **지도 · 미니맵 스펙 새로**(Q130), 새 미결 Q165~Q169 | [사용자 답 Q111~Q150](#사용자-답-q111-q150-→-문서-2026-11-18) |
| 11-18 | 초원 꾸밈 1차 묶음 (Q150) | 반응 소품 공통 액터 · 채집 셀 관리자 · 도감 임시 목록 · F 대상 약속, 요소 11 을 `L_OpenBeta` 마탑 구간에 배치 스크립트로(소품 140 · 채집점 80 · 꽃 524), `EFT_Grim_Ambient` | 브랜치 `claude/meadow-dressing-1-e6c026` |
| 11-18 | 구역 이름 · 크레딧 탭 (Q130 · Q137, 코드) | 구역에 처음 들어서면 화면 위쪽에 이름 + 한 줄(젤다 · 엘든 링식, 본 구역은 플레이어 세이브), 레이아웃 `Sections` 에 큰 구역 경계 · 게임 문구, 설정 → 「크레딧 확인」 탭(정본 `Credits.json` → 문서 표 · `CREDITS.txt`) | [구역 이름 · 크레딧](#구역-이름-·-크레딧-탭-q130-·-q137-2026-11-18) |
| 11-19 | 합치기 묶음 통합 확인 | 탑 아트 시범 · 초원 꾸밈 1차 · 결정 맞추기(밤 화면) · 구역 이름 · 크레딧 탭을 한 브랜치에 모아 빌드 · 자동화 209 · 2인 · 성능(`merge-1119`) 확인. 시작 자리를 못 써 땅 밑에 생기던 것(BUG-013 — 탑 아트 메시 충돌이 켜져 몸통이 PlayerStart 를 덮음)을 고치고 `check_openbeta` 에 시작 자리 확인을 더함 | [QA — 성능](../qa/perf) · [BUG-013](../qa/bugs) · 브랜치 `claude/meadow-dressing-1-e6c026` |

## M0 · 셋업 (2026-11-04 ~ 05)

- **무엇을**: UE 5.8 C++ 단일 모듈 `Grimoire`, Git LFS(`.uasset` · `.umap` · 그림), 문서 사이트, 요구사항 R01~R16([스펙 개요](../spec/)).
- **함정 — 한글 경로**: 처음 자리(OneDrive · 「바탕 화면」)에서 C++ 빌드가 `C1083` 으로 실패. UBT 응답 파일(BOM 없는 UTF-8)을 `cl.exe` 가 CP949 로 읽어 경로가 깨진다. 정션 우회도 안 됨 → `C:\Dev\Grimoire` 로 이동([시작하기 — 프로젝트 경로](./setup#프로젝트-경로-—-영문-경로에-둔다)).

## M1 · 완드와 양초 (2026-11-05)

[M1 작업 분할](../systems/m1-plan) · 공통 기반 `f27fce1`(GAS · 플레이어 상태 · 입력 태그 ASC · 속성 자극 인터페이스 · 공용 태그).

| 갈래 | 무엇을 · 어떻게 | 어디에 |
|---|---|---|
| A 캐릭터 | 3인칭 캐릭터, ASC 는 **PlayerState 가 소유**(죽어도 유지), 입력 액션 → GameplayTag 배열로 어빌리티에 전달, 샌드박스 맵을 스크립트로 | `Source/Grimoire/Character/`, `Scripts/Character/` |
| B 마법 · 완드 | 불씨 · 물줄기 · 미풍(`DA_Spell_*` = `UGrimSpellDefinition`), 비용 · 쿨다운 GE(SetByCaller), 상성 피해 `UGrimDamageExecution` | `Source/Grimoire/Magic/`, `Scripts/Magic/make_spells.py`, [마법](../systems/magic) |
| C 속성 상호작용 | `UGrimElementalStateComponent`(FastArray 복제 · Net Dormancy), 반응 규칙표는 **CSV 를 런타임에 읽음**(`Content/Grimoire/Data/ElementalReactions.csv`), 양초 · 모닥불 · 마른 풀 | `Source/Grimoire/Interaction/` |
| D 환경 · 생존 | 시간은 스냅숏 복제 + 클라이언트 외삽, 하늘 액터, 생존은 1초 주기 GE + 순수 계산 `GrimSurvivalModel` | `Source/Grimoire/Environment/`, `Source/Grimoire/Survival/`, [환경](../systems/environment) · [생존](../systems/survival) |

- **치트**: `GrimSuperCheat 1/0`([테스트 치트](./cheats)).
- **함정 — 휴면 깨우기 순서**: 상태를 바꾼 **뒤** `FlushNetDormancy` 를 부르면 엔진이 현재 값으로 기준을 새로 잡아 변화가 안 간다 → 원격 클라이언트에 불빛이 안 보였다. 바꾸기 **직전**에 flush(`7d35f92`).
- **함정 — 완드 부착**: `KeepRelativeTransform` 으로 붙여 손에서 떨어져 보였다 → `SnapToTargetNotIncludingScale` + Grip 오프셋.
- **함정 — 워크트리**: 메인 체크아웃에서 에디터가 떠 있으면 워크트리 빌드도 「Live Coding is active」 로 실패(뮤텍스 공유) → `-NoHotReloadFromIDE`. 워크트리의 `.uasset` 은 LFS 포인터라 에셋 테스트가 실패 → `git lfs checkout`.
- **함정 — 헤드리스 실행 뒤** 에디터가 `Config/DefaultEngine.ini` 에 AndroidFileServer 섹션을 자동으로 쓴다 → 커밋에 섞지 않는다.

## M1.5 · 시전 감각 (2026-11-05)

[M1.5 작업 분할](../systems/m15-plan) · [투사체 · 시전 감각](../systems/spell-feel).

- **A 전달 방식 · 네트워크**: Bolt · Stream · Cone 세 가지, 조준은 TargetData 로 서버에 보내 시차 보정, 시전자 화면엔 가짜 볼트로 즉시 반응.
- **B 조준**: 소프트 락온 · 고정 락온(R17 — 호그와트 레거시 참고), 대상 인터페이스 `IGrimTargetable`(`Source/Grimoire/Targeting/`).
- **C 연출 · 동작**: GameplayCue 로 시전 · 줄기 · 명중 연출, 마법별 연출 묶음 `VS_*`(VisualSet), 왼손 그리모어(책장 넘김). 연출은 **상태를 복제하고 클라이언트가 만든다**(RPC 로 뿌리지 않음).
- **Z 줌인 조준**(R24): 어깨 카메라 보간 · `State.Aiming`. 줌 중 마법은 유도 없이 겨눈 지점으로(`d4d592c`).
- **함정 — 유니티 빌드 이름 충돌**: 다른 .cpp 의 익명 네임스페이스 · 지역 이름이 한 번역 단위로 묶여 충돌. 이름 붙인 네임스페이스(`GrimMagicDebugLocal`)로. 이후 M3 에서도 두 번 더 났다(`d02b523` `d2616fd`) — 테스트 도우미 · 상수엔 파일별 고유 이름.
- **함정 — 확인 스크립트**: 시작 지점에 선 호스트가 클라이언트의 불씨를 몸으로 막았다 → `Grim.Magic.Place` 가 호스트를 비켜 세운다.

## M2 · 살아남기 (2026-11-05)

[M2 작업 분할](../systems/m2-plan) · [M2 후반 작업 분할](../systems/m2b-plan).

| 갈래 | 무엇을 · 어떻게 | 어디에 |
|---|---|---|
| W 날씨 | 기후 지역 볼륨 + 기후 표, 지역별 날씨 상태 머신(복제), 지붕 판정, 비 자극(양초가 꺼짐) · 낙뢰 | `Source/Grimoire/Environment/`, [환경](../systems/environment) |
| S 생존 | 체온 등급 · 저항, 피곤함, 질병 2종, 잠 · 전원 잠이면 밤 건너뛰기(`AGrimBed` · `UGrimSleepSubsystem`), 쓰러짐 · 부활 | `Source/Grimoire/Survival/`, [생존](../systems/survival) |
| G 마법 성장 · UI | 숙련도 D~S(데이터 표로 밸런스), 스킬북 사용, 서클 승급, HUD · 그리모어 화면 | `Source/Grimoire/Magic/`, `Source/Grimoire/UI/` |
| L 레벨 · 성장 트리 | 레벨 곡선 · 경험 출처, 속성 트리 4개 84노드 | `Source/Grimoire/Progression/`, [레벨 · 성장 트리](../systems/progression) |
| V 세이브 v1 | 세계 · 플레이어 세이브, 시스템마다 **세이브 참여 인터페이스**(`IGrimSaveParticipant`)를 구현해 붙는 방식, 모르는 레코드는 보존, CRC 봉투 + `.bak` 백업. PlayerId 는 PC 마다 만든 GUID(OSS Null id 가 실행마다 바뀌어서) | `Source/Grimoire/Save/`, [세이브](../systems/world-multiplayer) |
| K 조작 · 기본 공격 | 호그와트식 슬롯 바로 시전, 기본 공격(4연타 강타, 스킬북으로 배움) | `Source/Grimoire/Magic/`, `Source/Grimoire/Character/` |
| T 마법탑 튜토리얼 | 퀘스트 시스템(표 · 목표 · 진행 · 세이브), 탑의 스승 대화 · 서비스 · 승급 시험, `L_Tower` 그레이박스 | `Source/Grimoire/Quest/`, `Source/Grimoire/Factions/`, [튜토리얼](../systems/tutorial) |

- **설계 선택**: 서클은 최대 마나와 무관 — 레벨이 정한다(`3622f43`). 시작 마법은 개발 옵션 `-GrimStartingSpells` 로만(R31) — 그래서 확인 스크립트는 이 옵션을 붙인다.
- **통합 뒤 스펙 변경**(R29): 체온은 게이지 수렴 대신 등급 즉시 적용, 피곤함 탈진 · 강제 기절 없음 — 갈래 V 가 같은 파일을 고치는 중이라 합친 뒤 한 번에.
- **함정**: 탑 실내 피해는 `Zone.NoCombat` 로 막되 속성 자극은 그대로 둔다(`3b32cad`). 겹친 채 스폰된 스킬북이 마법 판정에 걸려 터짐 → 콜리전 종류 변경(`777bac0`).

## M3 · 생물과 친구 (2026-11-05)

[M3 작업 분할](../systems/m3-plan).

| 갈래 | 무엇을 · 어떻게 | 어디에 |
|---|---|---|
| C 생물 · 생태계 | 재칼로프 · 켈피 · 검은 개, 개체 굴림(암수 · 색 · 크기), AI, 서식 구역 스폰, 두 속성 상성(Q35 — 절반 반영) | `Source/Grimoire/Creatures/`, `Scripts/Creatures/make_creature_species.py`, [생물](../systems/creatures) |
| J 접속 · 메뉴 | `UGrimSessionSubsystem`(OSS Null — Steam 으로 바꿀 자리), `L_MainMenu`, IP 참가 · LAN 찾기 | `Source/Grimoire/Online/`, `Scripts/Online/` |
| I 아이템 · 요리 | 아이템 · 요리 표(CSV), 가방(FastArray · 세이브), 픽업 `SpawnPickup`, 요리는 **R16 그대로** — 날고기 + 불 자극 → `State.Cooked` | `Source/Grimoire/Items/` |
| W 지형 1차 | `L_OpenBeta`(World Partition, 2 × 4 km), 높이 지도 생성기(순수 C++) + JSON 레이아웃 + 맵 만들기 스크립트 | `Source/Grimoire/World/`, `Scripts/Terrain/`, [지형](../systems/terrain) |
| T 길들이기 · 탑승 | 파크툼 6권, 포획 확률 · 저항, 충성도 · 성격(Q27), 켈피 탑승(입력 중계 · 물 위 달리기 · 탄 채 시전), 세이브 `Creatures.Owned` | `Source/Grimoire/Creatures/`, `Scripts/Magic/make_pactum_spells.py` |

- **설계 선택**: 갈래 사이 결합을 줄이려 전리품은 **아이템 id + 개수** 로만 주고받았다(I 가 없으면 이벤트만). 튜토리얼 목표는 `UGrimQuestComponent::NotifyQuestEvent`(정적 함수) 이벤트 태그로. 개체는 `FGrimCreatureInstance` 하나(종 + 씨앗)로 다녀 복제 · 생태계 · 주인 세이브 · 보관함이 같은 구조체를 쓴다. AI 는 StateTree 대신 C++ 상태 기계 + 순수 판단 함수(`GrimCreatureMath::Decide`) — 바이너리 에셋 없이 자동화 테스트로 검증. 탑승은 Possess 가 아니라 **입력 중계** — ASC · 조준 · 가방 · 세이브가 「컨트롤러의 폰 = 플레이어」에 기대므로.
- **함정 — 상성 표**: `GetAffinity` 는 태그가 정확히 같을 때만 찾아 `Element.Dark.Shadow` · `Element.Earth.Plant` 가 부모 행을 못 받고 ×1. 연출 묶음 기본값도 정확히 같은 태그로만 골라 무속성 · 땅 · 그림자 파크툼이 불 이펙트로 보인다(Q113).
- **지형 1차 실패 → 다시**: 초원이 평지(기복 9 m — 경사 1~2°), 랜드마크가 탑 하나, POI 없음. 레벨 디자인 노트(린치 다섯 요소 · 랜드마크 · 삼각형 규칙 · POI 밀도)를 쓰고 2차(언덕 군 232 · 랜드마크 7 · POI 40, 설계 검사 자동 테스트), 이어 **마탑 구간 먼저 완성**(POI 21 · 한글 떠 있는 글씨 `AGrimDevLabel` · 공사 중 경계)([레벨 디자인 노트](./level-design)).
- **플레이 테스트 수정**: 마법이 트리거 상자에 맞아 터짐, 호그와트식 어깨 카메라, 달리기, 이동 · 소환 치트 `Grim.Go` · `Grim.Spawn` · 지연 명령 `Grim.At`, 이펙트를 Niagara Examples Pack 으로 임시 교체(`59dbe76` `21a414a`).

## 목록 · 아트 제안 (2026-11-06, 문서 위주)

- **생물 명단 61종**(8지역, 나무위키 상상의 동물 각색 + 창작) · 기능 분류 — [지역별 생물 명단](../spec/creature-roster). 콘셉트 프롬프트는 `art/creatures/make_prompts.py`.
- **스킬북 89권** — [스킬북 목록](../spec/skillbooks), 표는 `Scripts/Magic/skillbooks_md.py`.
- **인챈트 35종 · Ⅰ~Ⅲ 밸런스** — [인챈트 목록](../spec/enchants), `Content/Grimoire/Data/Enchants.csv` · `EnchantLevels.csv`.
- **1번 지역 콘셉트 40장 · 3D 모델 목록** — [콘셉트](../art/region1-concepts) · [모델 목록](../art/region1-assets). 함정: GPT 이미지를 동시에 여러 장 뽑으면 결과가 섞였다(`7adb2bb`) — 한 장씩 또는 잡마다 폴더를 나눈다.
- **미결 번호 나누기**: 병렬 세션이 미결 질문 번호를 미리 구간으로 나눠 가졌다(예: 인챈트 Q51~Q58) — 합칠 때 겹치지 않게.

## 자체 제작 에셋 파이프라인 (2026-11-06)

- **초원 바위 A**(`89644cf`): GPT 4면 시트 → Tripo 멀티뷰 → 블렌더 정리(실제 크기 · 바닥 기준점 · 충돌) → 언리얼 Nanite. 원본은 `art/env/rock-meadow-a/`, 결과는 `Content/Grimoire/Environment/`. 도구별 역할은 [아트 방향 — 리소스 만드는 길](../spec/art-direction#리소스-만드는-길-—-자체-제작-gpt-·-tripo-·-블렌더).

## 생물 보관함 (R38, 2026-11-06)

- 데리고 다니는 수 제한, 보관함 「쿠스토디아」(노말 스킬북 · 마법탑 상점), 가방 「생물」 탭, 거점 생물 상자, 세이브 · 2인 확인(`aaa1ba1`). 코드 `Source/Grimoire/Creatures/`(콘솔 `Grim.Taming.Storage*`), 확인 `Scripts/Creatures/net_check_storage.ps1`. 문서는 M4 통합 뒤 [생물 시스템](../systems/creatures)에 맞춘다.

## 커스터마이징 (R39, 2026-11-06)

- 외형 데이터는 **CSV 카탈로그**(`Content/Grimoire/Data/Appearance/`), 조립 `UGrimAppearanceComponent`, 플레이어 정본은 PlayerState 의 `UGrimPlayerAppearanceComponent`(세이브 · 서버 RPC), NPC 는 규칙 + 씨앗 생성, 최소 생성 화면 · 치트 `GrimCreator` · `GrimAppearanceRandom`([커스터마이징](../systems/customization)).
- **함정**: `UUserWidget` 안 지역 변수 이름 `Slot` 금지(`UWidget::Slot` 을 가려 C4458). 파이썬 일반 문자열의 `Scripts\Character\net_…` 은 `\n` 이 줄바꿈이 된다 — raw 문자열 · 슬래시로.

## 성능 (2026-11-06)

- 예산 · 규칙 26개([성능 예산](../systems/performance)), 되풀이 측정 `Scripts/Perf/measure.ps1`(콘솔 `Grim.Perf.Goto/Sample/Net`, [성능 측정 방법](./perf-measure)).
- **첫 최적화**: 하늘이 매 프레임 해를 조금씩 돌려 가상 섀도 맵 캐시가 통째로 무효 → 0.1도 단위로 돌림. GPU 그림자 깊이 2.0~2.6 → 0.4~0.6 ms. 개발 글씨 250 m 밖 숨김 · 위젯 틱 끔으로 프레임당 틱 83 → 39.
- **함정**: 같은 PC 의 다른 세션 게임 · 에디터가 숫자를 흔든다 — 절대값 말고 같은 조건 전후 비교. `UnrealEditor-Cmd` 를 **이름으로** 끄면(`Stop-Process -Name`) 다른 세션의 측정까지 죽는다 → `Start-Process -PassThru` 의 자기 Id 로만.

## 마법 이펙트 자체 제작 (2026-11-06)

- **길**: GPT 시안 → 파이썬 사양 → NiagaraToolsets(`unreal.ToolsetRegistry.execute_tool`, 헤드리스 커맨드렛)로 Niagara 조립 → 캡처 `Scripts/MagicFX/capture_spell.ps1` → 시안과 비교 `compare_fx.py`([이펙트 자체 제작](../systems/magic-fx-authoring)).
- **볼트**(사용자 참고 그림): 속성 7종 GPT 시안 · 레이어 분해 → GPT 텍스처 → `NS_Bolt_Cast/Trail/Impact` + 가산 머티리얼, 색은 `User.Color` 하나로 속성마다([투사체 · 시전 감각 — 볼트 이펙트](../systems/spell-feel)). 원본 `art/fx/`.
- **함정**: 같은 세션에서 Niagara 시스템을 지우고 같은 이름으로 만들면 저장 때 크래시 → 지우지 말고 비워 다시 채움. 컴파일 중 저장도 위험 → 기다리는 C++ 도우미. 자동 노출이 발광을 하얗게 민다 → 발광에 `EyeAdaptationInverse`. 볼트 앞당김은 원격 시전자의 지연이 시전 대기(`CastWindup`)를 넘을 때 넘은 만큼만(상한 0.15초, `Source/Grimoire/Magic/GrimSpellDelivery.cpp`) — 호스트 · 단독은 기다렸다 완드 끝에서 쏜다(Q110). `SpawnSystemAtLocation` 컴포넌트는 붙여도 안 따라온다.

## 이펙트 다시 — 발사 빛줄기 · 물줄기 · 미풍 (2026-11-07, Q85 · Q86)

- **무엇을**: 사용자가 Q85 · Q86 을 「제안대로」로 정했다. ① 볼트는 75~90 m/s 라 가까운 표적에서 꼬리가 거의 안 보였다 → 판정은 그대로, 보이는 볼트가 시작할 때 완드 끝부터 첫 0.1초 길(맞을 곳이 가까우면 거기까지, 원격 지연으로 당긴 틈은 다 덮음)을 한 번 긋는 `NS_Bolt_Launch`(`AGrimSpellProjectile::SpawnLaunchStreak`, 연출 묶음 칸 `LaunchStreak`). ② 물줄기 · 미풍을 볼트와 같은 빛 언어로 — 이어진 바늘 빛줄기 + 물방울 불티(`NS_Stream_*`, 줄기 큐가 판정 호의 발사 방향 · 속도 · 중력 · 막힌 곳을 넣음), 깃털 빛줄기 부채꼴(`NS_Cone_*`, 시전 큐가 원뿔 사거리 · 반각을 넣음). 구 펄스 · 구슬 · 원뿔 껍질은 껐다([투사체 · 시전 감각](../systems/spell-feel)).
- **어떻게**: `make_bolt_fx.py` 의 조립 방식을 **JSON 사양 파일**(`art/fx/specs/spell/*.json`) + 실행기 `Scripts/MagicFX/make_spell_fx.py`(`spell_fx_spec.py`)로 꺼내 다시 돌릴 수 있게 했다. 같은 실행기가 Effect Type `EFT_Grim_Spell` 을 만들어 마법 Niagara 14개에 붙인다(성능 규칙 24, BUG-006 마법 몫). 순수 계산 `GrimSpellDelivery::CalcLaunchStreakLength` · `CalcArcTimeToPoint` 는 자동화 테스트. 화면 QA 는 실제 시전 + 연출만 띄우는 새 개발 명령 `Grim.FX.Spawn`([QA — 이펙트](../qa/fx) 005 · 008 ~ 011).
- **함정**: Niagara 식에 난수가 없다 → 수명 난수를 0~1 로 펴서 각도 · 속력에 씀. `Particles.Position` 은 position 타입. Effect Type 중요도 처리기 클래스가 파이썬에 없다 → C++ 도우미. **`Grim.Cam` 고정 카메라는 조준도 바꾼다**(폰의 조준 = 카메라 시선) — 줄기 · 부채가 카메라 쪽으로만 나가 짧아 보였다 → 옆 · 위 시점은 `Grim.FX.Spawn` 으로. `capture_spell.ps1` 은 누름 시간(`-Hold`)이 없어 줄기를 못 찍었다 → 더함.

## 문서 맞추기 (2026-11-06)

- 빠른 합치기로 어긋난 시스템 · 스펙 문서를 코드에 맞추고, 구현된 절마다 「구현: `Source/...` 의 `UGrim...`」 로 코드 위치를 적었다. 앞으로는 [문서 갱신 체크리스트](./docs-checklist)와 검사 스크립트 `npm run docs:check` 로 지킨다.

## 사용자 답 Q42 · Q64 · Q71 → 코드 (2026-11-07)

- **Q42 생물 보관함**: 쿠스토디아 없이 처음부터 10칸(`StorageBaseCapacity`), 배우면 기존 설계 수치(8 · 12 · 16 + 노드 4)만큼 더한다 — 순수 계산 `GrimCreatureStorageMath::ComputeStorageCapacity`. 「안 배움」 거절(`NotLearned`)은 없애고 기본 칸이 차면 `StorageFullUnlearned`(「배우면 늘어난다」). 꽉 찼을 때 순서는 Q64 그대로(보관함 → 거점 상자 → 거절) — [생물 시스템](../systems/creatures#데리고-다니기-·-보관함-·-거점-상자-r38).
- **Q71 완드**: 「보이지 않는 기본 완드」를 없애고 장비 완드 칸이 정한다. 빈 칸 = 복제 루스 태그 `Status.WandMissing`(부러짐과 같은 길) → 마법 불가 · 기본 공격 입력은 주먹질, 손의 완드 액터는 서버가 숨긴다. 「기본 완드」 `Wand_Basic` 는 실제 장비(내구도 200, 기존 M4 수리 규칙), 처음 입고 시작(`StartingEquipment`), 마렌이 10 솔에 늘 판다. 옛 세이브(`Base.Equipment` v1)는 빈 칸에 기본 완드를 넣어 준다(v2) — [마법 — 완드](../systems/magic#완드-agrimwand).
- **Q64 실패 알림**: `GrimCastFailure` — GAS `NotifyAbilityFailed` → 소유 클라이언트는 복제 값으로 걸러 서버에 묻고(`Server_ReportCastFailed`), **서버가 판정**해 `Client_CastFailed` 로 소유 클라이언트 HUD 에 한 줄, `GameplayCue.Magic.Fizzle` 은 모두에게. 계약(파크툼) 실패 · 2서클 스킬북도 같은 길. 연출은 임시(엔진 기본 파티클 작게 + 비어 있는 몽타주 자리) — [마법 실패 알림](../systems/magic#마법-실패-알림-q64).
- **함정**: 예측 발동이 클라이언트에서 막히면 서버는 아무것도 모른다 — 「서버 판정」을 지키려고 클라이언트가 Spec 핸들만 보내 서버가 다시 판정하게 했다(연타 간격 같은 「알릴 것 없음」은 클라이언트가 미리 걸러 RPC 를 아낀다). C++ `UGameplayCueNotify_Static` 은 블루프린트 자식 에셋이 있어야 큐 관리자가 찾는다(`Scripts/Magic/make_fizzle_cue.py`).
- **확인**: 자동화 171/171, 2인 `Scripts/Magic/net_check_castfail.ps1` · `Scripts/Creatures/net_check_storage.ps1` fail=0, `Scripts/Base/qa_creature_box.ps1` PASS, 화면 `shoot_qa.ps1 -Set Fizzle`. 보류: 실패 몸짓(애니메이션 에셋 없음), 「모두 가득한 채 파크툼」 2인 시나리오.

## 수리 해금 Q121 → 코드 (2026-11-07)

- **무엇을**: 1서클 「수리」 볼트 하나가 장비 · 조각 · 거점을 다 고치던 것(Q70)을 나눴다. 레스티투오(같은 에셋 `DA_Spell_Repair` 를 2서클로)를 배우면 작업대 옆 「수리」 탭(`UGrimRepairTab`)이 열리고 볼트는 조각 · 시설 하나만 고친다(Q123 제안). 노말 스킬 레스티투오 막시마(`Skill:RestituoMaxima`, 4서클)는 거점 핵 「전체 수리」를 연다. 배우기 전엔 마법탑 스승의 대리 수리(재료 몫 × 5 솔) — [건축 — 수리](../systems/building#내구도-·-수리-·-인챈트-r18-·-r19).
- **어떻게**: 잠김은 Q64 실패 알림 길(`GrimCastFailure::Report` — `RepairLocked` · `BaseRepairLocked`, 연출 없음)로 서버가 판정해 소유 클라이언트에 알린다. 노말 스킬은 그 기능의 컴포넌트가 든다(막시마 = `UGrimBuilderComponent::LearnedSkills`, 세이브 `Base.Skills` v1). 장비 수리는 `UGrimEquipmentComponent::RepairWith`(재료 공급 함수) 하나로 작업대 · 대리 수리가 같은 규칙(수리 횟수 · 최대치 −10%)을 쓴다.
- **확인**: 자동화 173/173(새 `Grimoire.Base.Repair.Unlock` · `.NpcService`), 2인 `Scripts/Base/net_check_repair.ps1` fail=0.
- **함정**: 콘솔 `Grim.Base.Repair <작업대>` 는 볼트가 아니라 「수리」 탭이라 작업대 몸이 아니라 장비를 고친다 — 조각 하나 확인은 저장고 같은 다른 시설로.

## 서클 세 축 Q122 → 코드 (2026-11-07)

- **무엇을**: 사용자가 「서클 성장의 이점이 확실해야 한다」며 Q122 를 정했다 — 스킬 = 넓이 · 숙련도 = 깊이 · 서클 = 높이. 서클이 주는 것을 ① 수치 보정 ② 해금으로, 승급 자격을 숙련도로 바꿨다([성장 — 세 축의 역할](../spec/progression#세-축의-역할-q122), [마법 — 서클](../systems/magic#서클)).
- **어떻게**: 서클 1~10 의 보정 · 해금 · 승급 자격을 **표 하나**(`Content/Grimoire/Data/Circles.csv`, `FGrimCircleRow` · 순수 계산 `FGrimCircleMath` — `Source/Grimoire/Magic/GrimCircleTypes.h`)에 두고, 이미 있던 자리에 꽂았다: 격 차이 위력은 `MakeDamageSpec`(서버), 마나 효율은 `GetCasterMultipliers`(Cost GE · 판정 · 그리모어 표시가 함께), 슬롯 세트는 마법서 `GetUnlockedSlotSets`(자동 슬롯 · 배치 · 세트 돌리기 · HUD), 장비 등급은 `Equipment.csv` 의 새 `Tier` 칸과 `EquipFromBag`. 승급은 예전 「배운 마법 수 · 등급 합」(ini)을 없애고 등급별 마법 수(누적) + 지금 서클 마법 하나 이상, 모자라면 Q64 실패 알림 길(`PromotionGrade` · `PromotionCurrentCircle`, 글만)로 서버가 까닭을 보낸다. 두 승급 시험이 자격을 보도록 `RequireCircleConditions = True`. 서클이 모자란 책은 「봉인된 책」(`SealedSpells`, 세이브 v2)으로 받아 두고 승급 때 저절로 읽는다. 그리모어에 「서클」 탭(지금 · 다음 서클 보상, 자격, 봉인된 책).
- **미연결**: 각인 최고 단계 · 동시 유지 · 출입 ID · 4서클 이상 시험 과제는 그 시스템이 없어 표 · 조회 함수만. 생물 · 성장 트리 큰 노드 서클 값은 원래 표가 정본이라 다시 적지 않았다.
- **확인**: 자동화(새 `Grimoire.Magic.Circle.*` 다섯), 2인 `Scripts/Magic/net_check_circle.ps1`(봉인 · 거절 까닭 · 승급 · 격 차이를 서버가 정함), 튜토리얼 `check_tutorial.ps1`(자격 모자람 → 숙련도 채움 → 시험), 화면 `shoot_qa.ps1 -Set Circle` — [QA — 마법](../qa/magic#서클-보상-·-승급-자격-q122) · [QA — 튜토리얼](../qa/tutorial).
- **함정**: 1서클 슬롯 세트가 하나가 되면서 「세트 2」를 쓰던 테스트 · 2서클 책 알림을 보던 2인 스크립트(`net_check_castfail.ps1` — 이제 `Sealed`)를 함께 고쳐야 했다. 새 파일로 유니티 묶음이 바뀌자 `GrimPlayerSaveParticipants.h` 의 전방 선언만 있던 `APlayerState` 가 `TWeakObjectPtr` 대입에서 깨졌다 → 헤더에 include.

## 레벨 아트 1차 — Fab 팩 시험 적용 (2026-11-08)

- **무엇을**: 2026-11-07 받은 Fab 무료 팩으로 `L_OpenBeta` 시작 구역(마탑 구간 약 1 km²)을 입혔다 — 지형 재질(StyleHex 지형 텍스처, 맵 전체) · 랜드스케이프 풀 · 꽃(StyleHex) · 생성기 나무 · 덤불 · 바위 자리를 StyleHex 메시로 · 길가 돌 · 쓰러진 나무 · 큰 바위 · 먼 하늘 손그림 구름 카드. 저장소에 올린 팩 파일 116 개 202 MB(StyleHex 127.5 · BlackCherry 71.6 · 구름 3.2). 무엇을 어디에는 [레벨 디자인 노트 「8」](./level-design#_8-레벨-아트-1차-—-fab-팩-시험-적용-2026-11-08).
- **어떻게**: `Scripts/Terrain/dress_openbeta.py`(+ `dress_assets.py`) — 만든 맵 위에 덧입히는 헤드리스 스크립트. World Partition 액터를 모두 올리고, 지난번 것(태그 `LevelDress` · `FT_Dress_*`)을 걷고, 생성기 식생 자리를 그대로 써서(같은 시드 = 같은 자리) 구역 안만 팩 메시로 바꾼다. 우리 에셋은 `Content/Grimoire/Terrain/Dress/` 에만 만들고 팩은 참조만. 쓰는 팩 파일만 올리는 `Scripts/Terrain/add_pack_assets.ps1`(+ `collect_pack_deps.py` — 에셋 레지스트리 의존을 끝까지 따라감) — [마켓 · Fab 에셋 팩](./market-assets#스크립트로-2026-11-08).
- **확인**: 전 · 후 스크린숏(측정 자리 가운데 시작 구역 5 + Q124 · Q125 비교 3) · 다시 돌려도 같은 결과(외부 액터 수) · 성능 전체 측정 · 자동화 · 맵 점검 — [QA — 레벨 아트](../qa/level-art).
- **함정**:
  - 커맨드렛 저장은 **지운 액터의 외부 패키지 파일을 지우지 않는다** — 다시 돌릴 때마다 손 소품이 쌓였다(1519 → 1557 → 1595). 스크립트가 저장 뒤 그 파일을 직접 지운다.
  - **연 맵의 랜드스케이프 재질을 바꿔 저장하면 풀 지도 높이가 틀어진다**(탑 평지 · 언덕 꼭대기 풀이 묻히고 골 위 하늘에 풀이 뜸). 저장(`PreSave`)이 늘 풀 지도를 굽기 때문 — 텍스처 밉 강제 · 스트리밍 끄기 · 에디터 창 저장 · 재질 상태 바꾸기 · 시작 때 `EvictAll` 모두 안 됐다. 처음부터 새 재질로 만든 랜드스케이프는 맞다 → `build_openbeta.py` 가 `M_Terrain_Dress` 로 만들고 `dress_openbeta.py` 는 랜드스케이프를 건드리지 않는다. 쿡 빌드는 `grass.GrassMap.UseRuntimeGeneration=1`(`Config/DefaultEngine.ini`)로 런타임에 만든다. 그래서 이 브랜치는 맵을 다시 만들어 외부 액터 파일 이름이 모두 바뀌었다.
  - `GrassDensity` 단위는 **10 m × 10 m(100 m²) 당** 개수다 — 1 m² 당으로 넣었다가 풀이 100 배 성겼다.
  - 쓰는 팩 파일 모으기는 머티리얼 부모까지 따라가야 한다 — 스캔 그루터기 하나가 부모 `Universal_Mat` 의 기본 텍스처(다른 스캔 4K) 때문에 134 MB 가 되어 뺐다.
  - Megaplants 나무는 스켈레탈 메시 + Nanite 어셈블리라 `r.Nanite.Foliage`(읽기 전용 프로젝트 설정)가 꺼져 있으면 줄기만 보인다 — 놓지 않았다(Q125).
  - 이 PC 의 Bash 도구는 히어독 안 `\\` 를 하나로 줄인다 — 백슬래시가 든 문서 편집은 Write 도구로 만든 파이썬 파일로.

## 레벨 디자인 4차 — 전망대 · 개울 · 어귀 · 능선 · 돌담 (2026-11-09)

- **무엇을**: 3차를 에디터에서 본 사용자 피드백 전부 — 전망대 · 언덕 위 POI 터(20 곳, 봉화 언덕 18 m)와 정상 오솔길, 끊기지 않는 넓은 개울 · 연못 어귀(깔때기, 물 높이 일치), 벼랑 띠 · 톱니 그림자 제거(못 오르는 칸 3.27 → 0.93 %, 의도한 벼랑 밖 0.07 %), 돌담을 이유 있는 7 줄로(약 1,650 → 약 380 m) 납작한 단으로 다시 쌓기.
- **어떻게**: 생성기(`GrimTerrainGenerator.cpp` — `Pads` · `TalusAngleDeg` · `MaxFlankDeg` · `MinDepth` · `BedRatio` · `MouthLength` · `MaxGradeDeg`), 물 표면(`SampleNaturalWater` · `BuildWaterSurfaceMesh` — 어귀 UV 연장 · 흐름 정도), 레이아웃(`openbeta_layout.json` — `Pads` · `StoneWalls` · `IntentionalCliffs`), `Scripts/Terrain/ld4_walls.py`, 검사 `Scripts/Terrain/check_terrain.ps1` · `check_walk.ps1` · `check_walls.py`. 무엇을 왜: [레벨 디자인 「11」](./level-design#_11-레벨-디자인-4차-—-전망대-·-개울-·-어귀-·-능선-·-돌담-2026-11-09).
- **확인**: [QA — 레벨 아트](../qa/level-art) 「레벨 디자인 4차」.
- **함정**: 터 둘레 경사 조건이 비탈과 거의 평행하면 산 전체를 메운다(높이를 평균 쪽으로, 경사를 비탈보다 가파르게). 터는 개울 골 뒤 · 길 앞이어야 한다(골이 터를 깎고, 길은 터까지 올라와야). 경사 완화 뒤 넓어진 지맥이 안부 시선을 막을 수 있어 설계 검사를 함께 본다. `.ps1` 에 한글 문자열을 쓰면 UTF-8 BOM 이 있어야 Windows PowerShell 5 이 읽는다. `build_openbeta.py` 가 `new_level 실패`(맵 파일은 지워졌는데 `Intermediate/CachedAssetRegistry*` 에 남음)로 멈추면 맵 세 파일을 `git checkout` + `git lfs checkout` 으로 되돌리고 캐시를 지운 뒤 다시 돌린다.

## 레벨 디자인 3차 — 능선 · 개울 · 샘 · 돌담 · 채움 (2026-11-08)

- **무엇을**: 사용자 피드백(개울이 인위적 · 다리 비뚦 · 연못과 끊김 · 샘 · 짐수레가 언덕 꼭대기 · 빈 느낌 · 돌담이 뜸 · 능선이 고분) 전부. 능선 29 줄(날카로운 단면 · 지맥 · 호그백), 자연 개울 2 + 연못과 한 메시인 물 표면, 곡선 교점 다리 3, 샘 2, 돌담 27 줄(돌 4,525), 길섶 짐수레 2, 작은 소품 묶음 약 280 곳 · 큰 콘셉트 추가 6 곳.
- **어떻게**: 생성기 C++(`GrimTerrainGenerator.cpp` — `bSharpCrest` · `bNatural` · `FGrimTerrainBridge` · 물 표면 자료, `UGrimTerrainEditorLibrary::BuildWaterSurfaceMesh`), 레이아웃(`openbeta_layout.json`), `Scripts/Terrain/ld3_dress.py`(돌담을 실제로 쌓고 샘 · 짐수레 · 채움) · `check_walls.py`(뜬 돌 검사), `dress_assets.py`(이끼 · 물 · 동심원 재질). 무엇을 왜: [레벨 디자인 「10」](./level-design#_10-레벨-디자인-3차-—-능선-·-개울-·-샘-·-돌담-·-채움-2026-11-08), 만드는 법: [지형](../systems/terrain).
- **확인**: [QA — 레벨 아트](../qa/level-art) 「레벨 디자인 3차」 — 스크린숏 33 장(다섯 회차), 뜬 돌 0, 자동화 185/185, `openbeta` · `tutorial`, 성능 측정.
- **함정**:
  - 메인 체크아웃에 에디터가 떠 있으면 워크트리 `Build.bat` 이 Live Coding 뮤텍스로 실패 → `-NoHotReloadFromIDE`(`docs/dev/setup.md`).
  - UE 파이썬의 bool 속성은 `b` 가 빠진다(`bSurfaceMesh` → `.surface_mesh`).
  - `SM_Stone_*` 피벗은 메시 **가운데**다 — 바운드로 바닥을 재서 앉혀야 한다. 커맨드렛 `unreal.log` 는 `Saved/Logs` 에 간다.
  - 있는 스태틱 메시를 다시 `Build` 하면 비동기 RenderData ensure → 지우고 새로 만든다.
  - `new_level` 이 지운 맵이 「이미 있다」로 실패할 때가 있다 → `build_openbeta.py` 가 한 번 더 지우고 다시 훑는다.

## 레벨 디자인 2차 — 능선 · 자연 분포 · 구간 구도 (2026-11-08)

- **무엇을**: 사용자 피드백(「너무 규칙적 — 랜덤성 · 구릉과 능선, 콘셉트대로 구간 디테일, 하늘에 섹션 글씨, 큰 나무 자리는 큐브로 쪼갠 목업, 레퍼런스를 많이 보고 차용」)대로 `L_OpenBeta` 를 고쳤다 — 마탑 구간 땅을 **능선 7 줄(안부) + 뒤튼 능선형 노이즈 + 물방울 침식 + 결 맞춘 언덕**으로, 식생을 **포아송 원판 · 숲 무늬 · 무리 · 숲 안 덩이 · 등성이 / 골 · 물가**로(맵 전체 StyleHex, 잎 색 · 나무 끝 컬 480 m), 구간마다 콘셉트 구도(큰길 돌담 · 돌 표지 · 등불, 능선 꼭대기 바위 · 외딴 나무, 풍차 밭 · 곳간, 봉화대, 연못 징검돌 · 섬, 부유석 디딤돌, 고목 둥치), **하늘 구역 이름 20**, 거대 고목 **큐브 목업**.
- **어떻게**: 생성기 C++(`Source/Grimoire/World/GrimTerrainGenerator.cpp` — `Ridgelines` · 구역 `Ridged*` · `Erosion*` · 언덕 군 방향 · 식생 자연 분포, `GetFoliageInstances` 로 종 값), `AGrimDevLabel` 의 구역 이름 모드(`bSectionLabel`, 콘솔 `Grim.DevLabels.Sections`), 레이아웃 `Scripts/Terrain/openbeta_layout.json`, 새 `Scripts/Terrain/section_dress.py` · `preview_openbeta.py` · `overlay_foliage.py`, 고친 `dress_openbeta.py` · `dress_assets.py` · `landmark_greybox.py` · `shoot_openbeta.ps1`(`-Set ld2`). 레퍼런스 · 차용은 [레벨 디자인 「9」](./level-design#_9-레벨-디자인-2차-—-능선-·-자연-분포-·-구간-구도-2026-11-08).
- **확인**: [QA — 레벨 아트](../qa/level-art) 「레벨 디자인 2차」 — 스크린숏(눈높이 · 하늘, 같은 자리 전 · 후), 설계 검사, 자동화 테스트, `openbeta` · `tutorial`, 성능 측정.
- **함정**:
  - 워크트리의 LFS 파일이 포인터로만 있으면(`Invalid value for PACKAGE_FILE_TAG`) 맵 · 팩 에셋이 안 열린다 — 워크트리에서 `git lfs pull` 먼저.
  - 파이썬 커맨드렛의 `unreal.log` 는 표준 출력으로 오지 않는다 — `Saved/Logs/Grimoire.log`(지난 실행은 `Grimoire-backup-*.log`)를 본다.
  - 포아송 원판을 고른 밀도에 쓰면 숲이 **과수원처럼** 고른 간격이 된다 — 숲 안에도 덩이 노이즈(`ForestPatchScale`)로 몇 그루씩 모이고 빈터가 생겨야 자연스럽다.
  - 나무 끝 컬 300 m 는 눈높이에서도 먼 언덕을 민둥산으로 만든다 — 480 m(스트리밍 512 m 안). 더 먼 나무는 HLOD 가 필요하다(Q129).
  - 구역 순서: 높이가 같은 두 구역이 겹치면 뒤 구역이 「검사 영역」을 가져간다 — 마탑 구간을 목초지 뒤로 옮겨 목초지 평균 높이에 구간 능선이 섞이지 않게 했다(높이는 그대로).

## 「미결 질문」 표 → 카드 (2026-11-08)

- **무엇을**: 사용자 피드백(「표가 길어져 가로 스크롤이 불편하고, 줄이면 줄바꿈이 잦다」)대로 [미결 질문](../spec/decisions#미결-질문)을 카드 목록으로 보여 준다 — 번호 · 상태 뱃지 · 질문 · 후보 · 결정, 미결 · 답변됨 · 전체 필터(처음은 미결), Q 번호 앵커(`#q48`), 검색이 카드 단위로 찾음.
- **어떻게**: 여러 세션이 표에 줄을 더하므로 원본 파이프 표는 그대로 두고 빌드 단계에서 바꾼다 — markdown-it 규칙 `docs/.vitepress/questionCards.ts` + 커스텀 테마 `docs/.vitepress/theme/QuestionBoard.vue`. 「결정 기록」 표는 그대로. 쓰는 법은 [문서 사이트 · 배포](./docs-site#미결-질문-카드).
- **확인**: [QA — 문서 사이트](../qa/docs-site) — 빌드 결과를 1440 · 375 폭, 라이트 · 다크로.
- **함정**:
  - VitePress 검색창 Enter(`router.go`)는 `hashchange` 를 안 내므로 필터를 풀려면 `router.onAfterRouteChange` 도 걸어야 한다.
  - 검색 색인은 `<hN>…<a href="#…"></a></hN>` 이 한 줄일 때만 절로 나눈다 — 카드 제목 줄에 줄바꿈을 넣으면 번호 검색이 페이지 맨 위로 간다.
  - 한글 머리글 `id` 는 NFD(자모 분리)다 — `getElementById('미결-질문')` 처럼 NFC 문자열로는 못 찾는다.

## 마법 · 생존 결정 맞추기 (2026-11-18)

- **무엇을**: 사용자 답(2026-11-18)과 어긋난 마법 · 생존 코드 · 데이터를 맞췄다. 브랜치 `claude/align-decisions-1c6ee9`(밤 화면 Q101 브랜치 위).
  - **Q110** 볼트 발사 빛줄기는 원격 시전자의 지연을 당긴 볼트에만, 완드 끝부터 볼트 자리(틈)까지 — 혼자 · 호스트는 긋지 않는다. 당긴 시간을 투사체 `LaunchAdvanceSeconds`(처음 한 번 복제)로 보내고, 연출 묶음의 `LaunchStreakSeconds` 는 지웠다([투사체 · 시전 감각 — 발사 빛줄기](../systems/spell-feel)).
  - **Q113 · Q87** 연출 묶음 기본값을 부모 태그로 거슬러 찾고(`GrimMagicFXMath::FindByTagOrParent`), 볼트 · 포물선은 `DefaultBoltVisualSets` 먼저 — 무속성 `VS_Arcane` · 땅 `VS_Earth`(덧그림 돌가루 `NS_Bolt_Dust`) · 어둠 `VS_Dark`(덧그림 연기 가닥 `NS_Bolt_Smoke`), 모르면 무속성. 투사체도 같은 고르기를 써서 파크툼 볼트가 바늘 빛줄기로 난다. 연출 묶음 칸 `TrailAccent` 를 더했다.
  - **Q115** 체온 질병을 R29 대로 — 모자람 3 이상 5분 → 감기 · **열병**(새 `Status.Sick.Fever`, 감기와 대칭 제안: 300초 · 체온 게이지 +1.5 ℃ · 피곤함 ×1.5). 옛 「젖은 채 추위 60초마다 35 %」는 지웠다. 세이브 `Survival.Vitals` v2(열병 · 더위 시계, v1 도 읽음). 그늘 더위 −1 은 넣지 않았다([생존 — 질병](../systems/survival#질병)).
  - **Q132** 지침(피곤함 50~79, `Status.Tired`): 시전 시간 0.25초 이상인 마법만 시전 시간 ×1.3(지금 마법은 모두 즉발이라 체감 없음, 쿨다운 그대로), 서버가 생물 · 플레이어에게 맞은 뒤 10 → 30 % 로 빗나감을 굴려 피해 · 상태 · 숙련도를 막고 시전자 화면에 「MISS」(`AGrimMissText`)([생존 — 피곤함](../systems/survival#피곤함)).
  - **Q133 · Q134** 데이터 규칙: 파크툼 막시마(`GiantPactSpells`)는 거대 개체에 ×0.7 없이 속성 일치 +0.25, 전설 요구 서클은 모두 7(`LegendaryRequiredCircle`) — 전설 종 · 막시마 정의는 아직 없다([생물 — 길들이기](../systems/creatures)).
  - **Q53 · Q61** `Enchants.csv` 의 `Satiety`(포만), `Skillbooks.csv` 의 `Skillbook_Custodia_Maxima` 줄을 지우고 스킬북 표를 다시 뽑았다(90권). 레스티투오 설명에 「하나씩 수리」(Q123)를 넣었다.
  - **Q123** 은 코드가 이미 그 규칙(Q121 때)이라 테스트만 더했다. **Q114** `SleepSkipRatio` 기본 1 을 테스트로 확인.
- **어떻게**: 순수 계산은 `FGrimSurvivalModel`(`AccumulateExposureSickness` · `ComputeTiredMissChance` · `ComputeTiredCastTime`) · `GrimSpellDelivery::CalcLaunchStreakLength` · `GrimTamingMath::ResolveRequiredCircle` 로 떼어 자동화 테스트. 새 Niagara 는 사양 파일 `art/fx/specs/spell/bolt_accent.json` → `make_spell_fx.py`(`GRIM_FX_SPEC=bolt_accent`), 묶음은 `make_magicfx_assets.py`(`GRIM_FX_STEPS=visual_sets`). 화면은 `Grim.FX.Bolt … <당김초>`(새 인자) · `Scripts/Survival/capture_tired_fever.ps1`(새).
- **확인**: 자동화 195/195(새 `Grimoire.MagicFX.VisualSet.Resolve` · `Grimoire.Survival.Tired` · `Grimoire.Magic.Tired.Miss` · `Grimoire.Taming.GiantPact` · `Grimoire.Base.Repair.Piece`, 고친 `Grimoire.Magic.Delivery.LaunchStreak` · `Grimoire.Survival.Disease` · `.Sleep` · `.Effects` · `Grimoire.MagicFX.Assets`), 화면 [QA — 이펙트](../qa/fx) 012 · 014, [QA — 생존](../qa/survival) 004 · 037 · 038.
- **함정**:
  - 투사체의 발사 빛줄기를 `BeginPlay` 에서만 그으면 서버(호스트 화면)는 `CatchUp` 전이라 틈이 늘 0 이다 — 서버 사본은 당긴 직후에 긋는다.
  - 새 워크트리는 LFS 파일이 포인터로만 있다 — 헤드리스 스크립트가 「Invalid value for PACKAGE_FILE_TAG」로 에셋을 못 연다. `git lfs checkout`(공유 저장소에서 꺼냄, 1.9 GB)부터.
  - NiagaraToolsets 의 Fountain 템플릿 이미터에는 `ScaleSpriteSize` 모듈이 없다 — 끄기를 시키면 설정 실패로 센다.
  - 「시전 속도」 보정(완드 · 추위 · 성장 트리)은 코드가 여전히 쿨다운을 나눈다(Q166 미결) — 지침은 그것과 따로 시전 시간만 건드린다.

## 밤 화면 Q101 — 달빛 아래 실루엣 (2026-11-18)

- **무엇을**: 사용자 답(Q101 — 「호그와트 레거시 밤 정도로」)대로 밤을 「달빛 아래 땅 · 나무 · 캐릭터 윤곽이 보이고 색이 많이 빠진」 화면으로, 모닥불 · 불 마법 곁은 확실히 밝게. 낮 · 노을 · 등불 켠 탑 안은 그대로([BUG-008](../qa/bugs) 고침) — [환경 「밤 화면」](../systems/environment#밤-화면-q101-·-bug-008-2026-11-18).
- **어떻게**: 하늘 컨트롤러에 무한 범위 후처리 `NightLook` 하나. 해가 진 뒤에만(밤 섞임 `GetNightBlend` — 해가 지평선에서 약 10° 아래로 내려가는 동안 0 → 1) 자동 노출 **하한**을 해넘이 −5.5 → 밤 −2 EV100 으로 올리고 채도(전체 0.85 · 어두운 영역 0.4)를 뺀다. 하한이라 모닥불처럼 밝은 곳은 손대지 않고, 카메라가 실내(지붕 + 둘레 8 방향 중 6 이 막힘)면 뺀다. 달빛은 최저 높이 30°(`GetMoonDirection`). 불씨 연출에 빛만 내는 펄스(섬광 10 cd · 터짐 25 cd). 값은 `Config/DefaultGame.ini` 의 환경 설정 · `Scripts/MagicFX/make_magicfx_assets.py`.
- **확인**: [QA — 생존 「밤 화면」](../qa/survival#밤-화면-q101) — 같은 자리 · 같은 카메라 전후 그림 11쌍(`Scripts/Environment/shoot_night.ps1`), 자동화 `Grimoire.Environment.Sky.NightBlend`, 렌더 측정 낮 · 밤 전후.
- **함정**:
  - 노출 하한을 엔진 후처리 가중치에 맡기면 −10 에서 선형으로 오른다 — 어스름 초반엔 거의 묶이지 않아 막 진 뒤(EV100 −6.5) 장면을 자동 노출이 한낮처럼 끌어올렸다. 가중치는 0/1 로만 쓰고 값을 직접 섞는다.
  - 밤 섞임을 「1 − 낮 섞임」(지평선에서 절반)으로 하면 달이 지는 해와 같이 켜져 노을이 하얗게 뜬다 — 해가 진 뒤부터 섞는다.
  - 달을 늘 해의 맞은편에 두면 해가 막 진 때 달빛이 땅을 스치기만 해서, 노출을 묶은 뒤엔 해질녘이 한밤보다 훨씬 캄캄했다(평균 밝기 2.5 대 42).
  - 노출 값은 `ShowFlag.VisualizeHDR 1` 로 그림에 찍어 읽었다(장면 평균 EV100 · 하한).
  - 등불 켠 탑 홀도 장면 노출이 밤 하한보다 조금 낮아 처음엔 어두워졌다(154 → 138) — 하한만으로는 실내를 못 지킨다. 실내 판정으로 뺐다.
  - 이 프로젝트 해는 10 lux 뿐이라 모닥불 120 cd 는 낮에도 해보다 밝다 — 불빛 세기를 올릴 때 낮 그림도 본다.

## 물 재질 Q126 (2026-11-09)

- **무엇을**: 사용자 결정(「Water Materials 팩 쓸래 … 출처 표기하고 쓰자」)대로 개울 · 합류 연못의 물 표면을 팩 재질로 바꿨다. 다른 CC BY 에셋은 아직 안 쓴다. 게임 안 크레딧 화면은 [Q137](../spec/decisions#미결-질문).
- **어떻게**: 팩의 `M_River` 인스턴스 `MI_Dress_Water`(값은 `Scripts/Terrain/dress_assets.py` `WATER_SCALARS` · `WATER_COLORS`), `Scripts/Terrain/apply_water_material.py` 가 물 표면 메시를 다시 굽고 메시 · 맵 액터에 입힌다(맵 전체를 다시 만들지 않는다). 메시 UV0 의 호 길이를 꺾은점 번호 + 앞뒤 거리로 연속화(`FGrimTerrainGenerator::SampleNaturalWater`). 표기는 [크레딧](../art/credits), 쓰임은 [지형 「물 재질」](../systems/terrain#물-재질).
- **확인**: [QA — 레벨 아트](../qa/level-art) 「물 재질」 — 낮 · 황혼 · 밤 스크린숏, 자동화 187/187, `openbeta` · `tutorial`, 렌더 측정(`water-q126`).
- **함정**:
  - `M_River_Cheaper` 는 볼륨 라이팅이라 하늘을 반사하지 못한다(큐브맵 자체 발광뿐) — 낮에 위에서 보면 흙길이었다(큐브맵은 시각 변화를 따르지 않는다). 사진으로 먼저 가려야 한다. 재질 이름의 「Cheaper」만 보고 고르면 안 된다.
  - 물 표면 UV0 의 호 길이가 정수 꺾은점 번호라 큰 물결 텍스처에서 1 m 칸마다 끊겨 격자무늬가 보였다 — 자체 재질에서는 물결이 잘아서 눈에 띄지 않았다.
  - 워크트리 생성 직후에는 LFS 파일이 포인터뿐이라 맵이 안 열린다 — 네트워크 없이 `git lfs checkout`(이 워크트리는 3,340 개 1.9 GB).

## 가방 칸 더블클릭 사용 (2026-11-08)

- **무엇을**: 소지품(L) 가방 칸을 더블클릭하면 바로 쓴다(음식 먹기 · 스킬북 읽기 · 장비 입기). 재료 · 도구 · 씨앗 · 빈 칸은 아무 일 없다 — [건축 · 인벤토리 「화면」](../systems/building).
- **어떻게**: 사용 단추와 같은 `Server_UseItem` 을 부른다(새 RPC 없음, 판정 · 알림은 서버). `SButton` 은 더블클릭을 또 한 번의 누름으로 처리해 `OnClicked` 가 두 번 오므로, 칸 단추의 누름 간격을 `FGrimSlotDoubleClick` 이 본다(ini `SlotDoubleClickSeconds`, 기본 0.5초 = Windows 기본). 클라이언트는 `FGrimItemDefinition::IsUsable` 로 쓸 수 있는 종류만 보낸다 — 재료 더블클릭에 「쓸 수 없다」 알림이 뜨지 않게. 옮기기 중의 누름은 세지 않는다. 가방에는 끌어 놓기가 아직 없어(남은 것 「아이콘 · 끌어 놓기 UI」) 드래그와 겹치지 않는다.
- **확인**: 자동화 `Grimoire.Items.BagDoubleClick.*`(2), 2인 `Scripts/Items/net_check_bag_doubleclick.ps1`, 화면 `Scripts/QA/shoot_qa.ps1 -Set Bag` — [QA — 생존](../qa/survival#먹기-·-요리-r03-·-r16).
- **함정**: 합성 입력을 `RoutePointerDownEvent` · `RoutePointerMoveEvent` 에 경로와 함께 직접 넣으면 창 없는 실행(`-RenderOffscreen`)에서 엔진 배열 어서트로 죽었다. `ProcessMouseMoveEvent` + `OnMouseDown` · `OnMouseUp` · `OnMouseDoubleClick`(OS 메시지가 들어오는 함수)에 좌표를 주면 창 찾기 · 칸 맞히기까지 실제 입력과 같은 길로 돌고 죽지 않는다(`Grim.Items.BagMouse`). 화면이 그려지기 전이면 칸 크기가 0 이라 못 한다.

## 사용자 답 Q111~Q150 → 문서 (2026-11-18)

- **무엇을**: 사용자 답 두 번째 묶음(Q111~Q115 · Q123~Q125 · Q127~Q137 · Q140 · Q150 — 메인 세션이 모아 넘김)을 [결정 기록 · 미결 질문](../spec/decisions)과 스펙에 옮겼다. 코드 · 데이터는 고치지 않았다 — 코드 몫은 다른 세션 셋(마법 · 생존 결정 맞추기 / 구역 이름 · 크레딧 화면 / 초원 꾸밈 1차 묶음)이 한다.
- **바뀐 스펙**: ① 낙뢰는 빛 자극 하나(R16 규칙 4 — 코드가 이미 맞다). ② 그리모어 촤르륵은 슬롯 세트를 바꿀 때. ③ 밤 건너뛰기 비율은 서버 옵션으로 남기되 기본 전원(R29 의 「비율 옵션 없음」을 바꿈). ④ 열병을 넣고 그늘 더위 −1 은 없앤다. ⑤ 피곤함 50 이상 「지침」 = 시전 시간이 있는 마법만 느려지고 쿨다운은 그대로, 명중 저하는 조준 퍼짐이 아니라 맞은 뒤 확률 빗나감 + 「MISS」 숫자([생존 — 지침](../spec/survival#피곤함-—-지침과-탈진-q132)). ⑥ 레스티투오를 배우면 조각 · 시설 하나씩 수리. ⑦ 파크툼 막시마는 거대 개체 감점 없음 + 속성 일치 몫, 전설은 모두 요구 7. ⑧ 크레딧은 설정 화면 안 「크레딧 확인」 탭. ⑨ 구역에 처음 들어서면 이름을 띄우고(젤다 · 엘든 링식), 호그와트 레거시 같은 미니맵을 만든다 — 새 페이지 [지도 · 미니맵](../spec/map).
- **용어**: 시전 속도(시전 시간이 있는 마법의 시전 시간)와 쿨다운(재사용 대기)을 스펙 · 시스템 문서에서 갈라 적었다. 코드의 `CastSpeed`(완드) · `CastSpeedScale`(추위 · 성장 트리)은 이름과 달리 **쿨다운을 나눈다**(`UGrimSpellAbility::GetCasterMultipliers`) — 어느 쪽으로 맞출지는 미결 Q166.
- **에셋**: Megaplants 등 나무 · 풀은 나중에 채집 · 베기 대상이 되므로 시험 때 채집 가능한 개체로 바꿀 수 있는 구조인지 함께 본다(Q125). 「개인만 무료」 14 개를 받을 체크리스트로 정리했다([Fab 무료 에셋 — 개인만 무료 받아 둘 것](../art/fab-free-assets#개인만-무료-받아-둘-것-q128)) — 받기는 사용자가 한다.
- **새 미결**: Q165 지침 수치 · Q166 「시전 속도」 보정의 뜻 · Q167 미니맵 모양 · 돌아감 · Q168 지도 밝히기 · Q169 실내 · 던전 · 일행 · 적 표시.
- **남은 것(데이터 · 다른 세션 몫)**: `Content/Grimoire/Data/Skillbooks.csv` 레스티투오 설명의 「Q123 제안」 문구, 열병 · 감기 조건(Q115) · 연출 묶음 부모 태그(Q113) · 지침(Q132) 코드, 구역 이름 표시(Q130) · 크레딧 탭(Q137) 화면.
## 구역 이름 · 크레딧 탭 Q130 · Q137 (2026-11-18)

- **무엇을**: 사용자 답 Q130 「젤다랑 엘든링식으로」 · Q137 「설정 탭 안에 크레딧 확인 탭」. ① 구역(큰 구역 8 · 소구역 12)에 **처음** 들어서면 화면 위쪽 가운데에 이름 + 줄 + 한 줄 설명을 크게 띄웠다 사라진다. 다시 들어서면 큰 구역만 이름을 작게(3 분 안엔 다시 안 띄움), 소구역은 띄우지 않는다. 본 구역은 플레이어 세이브(`World.Zones`), 멀티는 플레이어마다. 미니맵 · 큰 지도가 쓸 조회(`UGrimZoneSubsystem` — 자리의 구역 · 정의 · 월드 경계 · 좌표 변환)를 뒀다. ② 메인 메뉴 · Esc 메뉴가 같이 쓰는 설정 칸에 「설정 · 크레딧 확인」 탭 — CC BY 표기 · 엔진 표기를 스크롤로. [구역 이름 표시 · 크레딧 탭](../systems/world-zones).
- **어떻게**: 정본은 레이아웃 `Sections`(하늘 글씨와 같은 데이터)에 큰 구역 `Polygon`(맞닿게 손으로) · 게임 문구 `Subtitle` 을 더하고, `Scripts/Terrain/export_zones.py` 가 게임용 `Content/Grimoire/Data/WorldZones.json` 을 만든다(테스트가 둘을 비교). 소구역은 자기 큰 구역 안의 보로노이. 서버가 0.5 초마다 폰 자리를 보고(1 초 머물러야 들어섬 — 경계 깜빡임 막기) 소유 클라이언트에 RPC, 컴포넌트는 퀘스트처럼 런타임에 PlayerState 에 붙인다(Core 안 고침). 크레딧은 `Content/Grimoire/Data/Credits.json` 하나를 정본으로 게임이 읽고, `Scripts/Docs/credits.mjs` 가 `docs/art/credits.md` 의 표 · 표기 문구와 출시본 `CREDITS.txt` 를 만든다(`docs:check` 가 어긋남을 잡는다).
- **확인**: 자동화 197/197(새 `Grimoire.World.Zones.*` 6 · `Grimoire.UI.Credits.*` 2), 헤드리스 `Scripts/QA/check_zones.ps1`(세이브 두 번 켜기) · `Scripts/QA/net_check_zones.ps1`(2인), 화면 `Scripts/QA/shoot_qa.ps1 -Set Zones` · `-Set MenuCredits` — [QA — 구역 이름 · 크레딧](../qa/world-zones).
- **함정**:
  - 레이아웃 `Zones` 의 `TowerSector` 다각형은 서쪽(x 650 ~ 860 m)에서 북쪽으로 y 1,000 m 를 넘는다 — 그 위에 「y 1,000 m 까지 목초지」를 그리면 다각형이 꼬여 겹친다. 경계는 서로 맞닿게(같은 꼭짓점 · 같은 변 위 점) 그리고, 테스트(`DataMatchesLayout` — 50 m 격자 빈틈 · 겹침)로 확인한다.
  - 레이아웃의 `Note` 에는 개발용 POI 번호(「S1 꺼진 화로 제단」)가 있어 게임 문구로 못 쓴다 — `Subtitle` 을 따로 둔다.
  - 이 워크트리도 처음엔 LFS 가 포인터뿐이라 입력 · 캐릭터 에셋을 쓰는 테스트 4 개가 실패하고 생물 보관 테스트에서 죽었다 — `git lfs checkout` 뒤 197/197.

## 사용자 답 Q46~Q110 → 문서 (2026-11-18)

- **무엇을**: 사용자가 문서 사이트의 미결 질문에 단 답(Q46 · Q48~Q57 · Q60~Q62 · Q87 · Q90 · Q95 · Q96 · Q100 · Q101 · Q110, 그리고 이 세션이 올린 Q162 — 메인 세션이 중간에 넘긴 추가 답 포함)를 [결정 기록 · 미결 질문](../spec/decisions)과 스펙에 옮겼다. 코드 · 데이터는 고치지 않았다.
- **바뀐 스펙**: ① 전설 생물도 길들이고 교배한다 — 천둥새 같은 신앙의 존재도 그대로(묘사만 정중하게), 「잡을 수 없는 시험 · 축복의 상대」 규칙 삭제([생물 명단 — 전설](../spec/creature-roster#전설-—-잡고-·-자랑하고-·-교배한다-q48)). ② 피곤함 · 배고픔은 인챈트 · 장신구로 못 막는다 — 인챈트 「포만」 삭제(35 → 34종), 피곤함은 잠 또는 거점에서 만든 커피 · 에너지 드링크([생존](../spec/survival#피곤함을-푸는-법-—-잠과-깨는-음료-q53)). ③ 인챈트 칸 · 단계는 데이터에만 두고, 함께 못 하는 묶음(견고 ↔ 자가 회복)을 알리는 법을 설계 · 확정, 장비 수명 기준(1등급 활동 2시간)과 그 재는 법 확정([인챈트](../spec/enchants)). ④ 생물 보관은 크기와 상관없음 — 쿠스토디아 막시마 없음. ⑤ 9 · 10서클은 잠정(나중에 더 넣음). ⑥ 마법탑 실외 · 실내 · 앞마당 아트풍 시범([아트 방향](../spec/art-direction#시범-—-마법탑-실외-·-실내-·-앞마당-q96)). ⑦ Q85 발사 빛줄기는 원격 · 고지연일 때 앞당긴 구간에만(Q110).
- **새 미결**: Q160 전설 길들이기 조건 · Q161 전설 재등장 · 번식 · Q163 들풀 반지 새 효과 · Q164 음료 이름 · 회복량 · 재료 · 시설.
- **코드에서 확인한 것**: 전설을 막는 코드는 없다(종 정의 `bTameable` 기본 참, 포획 곡선에 전설 몫이 이미 있음). 인챈트 칸 · 단계 숫자는 코드에 박혀 있지 않다(세는 코드가 아직 없음, 서클별 후보 단계는 `Circles.csv`). **발사 빛줄기는 결정(Q110)과 다르다** — `AGrimSpellProjectile::SpawnLaunchStreak` 가 혼자 · 호스트를 포함한 모든 볼트에 약 7.5 m 를 긋는다([투사체 · 시전 감각](../systems/spell-feel)).
- **남은 것(데이터 · 다른 세션 몫)**: `Content/Grimoire/Data/Enchants.csv` 의 `Satiety` 줄 · `Content/Grimoire/Data/Skillbooks.csv` 의 `Skillbook_Custodia_Maxima` 줄 지우기, 생물 명단 정본 `art/creatures/make_prompts.py` 의 전설 줄(「길들이기 불가」)을 명단 문서에 맞추기 — 문서의 전설 줄은 손으로 먼저 고쳤다. 발사 빛줄기를 원격 · 고지연일 때만 긋게 고치기(Q110 — 코드 세션).

## 사용자 답 Q197 · Q214 · Q219 · Q222~Q225 · Q270 · Q271 (2026-12-01)

- **무엇을**: 사용자 답 아홉을 [결정 기록](../spec/decisions)에 옮기고 생물 문서에 반영했다. 코드는 고치지 않았다.
  - Q197 구역 문구 20줄 · 경계는 고칠 줄 없이 확정([구역 검토](../systems/world-zones#구역-문구-·-경계-검토-q197)).
  - Q214 거울못은 큰 못마다 한 마리. Q219 젬냥은 4면 시트 → Tripo 와 함께 2D 키 아트 · 아이콘 · 스티커를 따로.
  - Q225 마스코트 나머지 후보는 넣지 않음(보류). Q271 필드 보스 셋도 길들이고 시 서펀트는 불러 타기.
- **원칙 하나**: Q222 사용자 「예외 규칙 최대한 두지 마. 플레이어에게 학습량이 너무 많아져.」 → [마법 생물 — 원칙](../spec/creatures#원칙)에 한 줄. 산산이의 「조각 줍기 → 밤에 찾아와 계약」 길들이기를 빼고 파크툼으로, 떨어진 조각은 재료. 같은 생각을 새 미결 제안(Q313 · Q314)에도 썼다.
- **바뀐 수**: Q224 거울못 2명 · 방울코 1명. Q223 불씨도둑은 들판 모닥불에 더해 **플레이어가 켠** 가로등 · 길가 촛불도 훔친다(거점 화로 · 아궁이는 못 건드림).
- **다른 갈래와 어긋남**: 생물 3D 갈래(`claude/creature-3d-r1-0a8a98` — 아직 main 아님)의 Q310 칸 「떨어진 조각 줍기 길들이기 변형」과 Q311 칸 「앉는 자리 4 ~ 6 개」는 이 답(Q222 · Q224)으로 바뀐다. 그 갈래 파일은 건드리지 않고 결정 칸에 「합칠 때 고친다」고 적었다.
- **새 미결**: Q313 — 데리고 다니면 무게 한도가 느나(사용자 물음 「팰월드처럼?」). 팰월드 파트너 스킬(Cattiva +50 ~ Wumpo +120)을 출처와 함께 붙이고, 운반 몇 종 · 가장 큰 하나만 · 가방 무게 제한과 함께를 제안. Q314 ~ Q316 — 아스피도켈론 「움직이는 거점」의 길들이기(병든 곳 셋 → 심장 샘에서 파크툼) · 부르기(바닷가 확인 · 60 초 · 쿨다운 · 서버에 하나) · 등 위 거점(보관함처럼 시간 멈춤 · 10 초 예고 뒤 기슭으로 · 주인만 · 움직이는 바닥).
- **확인**: [QA-DOC-016](../qa/docs-site).

## 사용자 답 Q201 · Q204 · Q221 · Q212 · Q213 (2026-11-30)

- **무엇을**: 같은 갈래에서 사용자 답을 더 옮겼다 — [결정 기록](../spec/decisions)의 Q201(3차 블록아웃 꽃밭 35 곳을 빼고 D27 색 꽃밭 30 띠만) · Q204(GPT 로 나비 3 종 · 솜 텍스처 다시) — 둘 다 같은 맵을 맡은 마법탑 세션이 구현, Q221(새 후보 다섯 고름) · Q212(오픈 베타에 넣음) · Q213(지역 제안대로). Q192 · Q196 은 이미 ✅ 라 Q192 에 다시 확인한 날만 덧붙였다. 코드는 고치지 않았다.
- **고른 것**: 사용자가 다섯(산산이 · 방울코 · 정동걸음이 · 거울못 · 불씨도둑)을 고르며 「구현이 힘들면 산산이 제외」라고 했다 — 산산이는 **조건부**로 적고, 판단은 생물 3D 세션이 시트 단계에서 보고한다. 셈은 1~3번 지역 26종 + 다섯 = **31종**(Q15 의 「30종 안팎」), 산산이가 빠지면 30종 — Q212 질문의 「5종이 모자란다」는 카벙클을 빼며 하나 더 센 셈이라 결정 칸에 실제 수를 적었다. 고르지 않은 번개뿌리 · 무지개그늘은 그림 · 글을 기록으로 남겼다.
- **문서**: [생물 명단](../spec/creature-roster) — 「지역별 요약」에 오픈 베타 종 표, 새 종 후보 표에 고름 · 안 고름, 「고른 것」 줄, 남은 일. [생물 콘셉트](../art/creature-concepts) — 「쓰임」 · 「한눈에」 · 「새 후보 7 — 5종 고름」과 표의 「Q221」 칸. 이 페이지는 `art/creatures/publish.py` 가 만들므로 같은 글을 `publish.py` 와 `ideas.py`(`PICKS` · `PICK_NOTE`)에 넣고, 그림을 다시 굽지 않으려 md 는 손으로 맞췄다. [초원 꾸밈 기획](../spec/meadow-dressing)의 D27 · D16 줄에 Q201 · Q204 답.
- **확인**: [QA-DOC-015](../qa/docs-site).

## 사용자 답 Q163 · Q190 · Q192 · Q195~Q213 일부 (2026-11-30)

- **무엇을**: 통합 검증 뒤 같은 갈래에서 사용자 답 14 개를 [결정 기록](../spec/decisions)에 옮기고(원문은 결정 칸, 구현 담당을 적음 — 생존 Q163 · Q190 · Q192 · Q195 · Q202, 마법탑 Q200 · Q205, 생물 행동 Q203 · Q210 · Q211), Q197 검토 자료를 만들었다. 코드는 고치지 않았다 — 설계 문서(장비 · 생존 · 생물)는 각 구현 세션이 자기 문서와 함께 고친다.
- **고른 것**: Q163 · Q287 은 같은 질문이라 둘 다 「③ HP 자연 회복 ↑(작게)」로 닫았다. Q201 · Q204 는 사용자가 뜻을 물어 결정 칸을 비워 두었다(메인이 설명). Q212 는 Q221(새 후보 7 고르기) 답이 있어야 채워진다고 적었다.
- **Q197 검토 자료**: 새 스크립트 `Scripts/Terrain/draw_zones_review.py`(파이썬 + Pillow, 언리얼 없음)가 레이아웃 `Sections` 를 미니맵 종이 지도 위에 그린다 — 큰 구역 8 경계 · 이름 · 문구(`docs/public/world/zones-review.jpg`)와 마탑 곶 소구역 12 확대(`zones-review-tower.jpg`), 표 20 줄. [구역 이름 — 문구 · 경계 검토](../systems/world-zones#구역-문구-·-경계-검토-q197). 판정은 게임과 같은 규칙(큰 구역 = 첫 다각형, 소구역 = 가장 가까운 점).
- **확인**: [QA-DOC-014](../qa/docs-site).

## 통합 — 마법탑 3판 · 생존 조정 · 채집 규칙 · 미니맵 · 생물 3D (2026-11-30)

- **무엇을**: 그날 끝난 갈래 다섯을 답 반영 갈래(`claude/answers-q151-q169-4f4754`, main `b85fd342` 뒤)에 차례로 합치고 한곳에서 검증했다 — `claude/tower-artstyle-3be908`(`cef47d18`) → `survival-tuning-3c9861`(`015e245a`) → `gather-rules-53b77d`(`bc6c14cc`) → `minimap-1a96c5`(`3a36822a`) → `creature-3d-r1-0a8a98`(`d68fda7d`). 원래 갈래들은 건드리지 않았다.
- **충돌과 해결**: 바이너리는 두 갈래가 같은 파일을 바꾼 곳이 없었다. 글 · 표만:
  - `Items.csv` — 마법탑이 모든 줄에 `HealthRestore · bCuresDisease` 두 칸을 더했다. 생존 새 줄 6(깨움콩 ~ 꿀) · 채집 새 줄 `Apple` 에 `BuffDiseaseResist` 뒤 `0,False` 를 넣었다. `Recipes.csv` 는 물약 3 + 깨움차 3 모두.
  - `EGrimItemNotice::Drank` — 마법탑(물약)과 생존(음료)이 같은 이름을 따로 더했다. 하나로 합치고 가방 알림 글은 음료면 「오늘 n/m잔」, 아니면 「마셨다」(LOCTEXT 키 `DrankFatigue` 로 나눔).
  - [결정 기록](../spec/decisions) — 미결 표를 번호로 합쳤다(한쪽만 바뀐 줄은 바뀐 쪽): 마법탑 Q239~Q242 · 채집 Q280~Q284 · 생존 Q285~Q288 · 미니맵 Q290~Q294 · 생물 Q253 · Q254, Q250 은 생물 갈래의 답, Q251 · Q252 는 네 칸으로 고친 쪽. 번호 겹침 없음, 모든 줄 네 칸.
  - 초원 꾸밈 기획 · 설계의 Q151~Q157 표 — 구현한 Q151 · Q153 · Q154 는 채집 글, Q152 · Q155~Q157 은 답 반영 글. `systems/building.md` 설정 목록은 채집 줍기 값 + 마법탑 솥 값.
  - QA 번호 — 생존의 QA-SUR-044~046 이 마법탑 044~048 과 겹쳐 049~051 로 옮겼다. 답 반영의 QA-DOC-012 는 main 의 마스코트 이름(QA-DOC-012)과 겹쳐 013 으로 옮겼다. 답 반영의 QA-DOC-012 는 main 의 마스코트 이름(QA-DOC-012)과 겹쳐 013 으로 옮겼다.
  - `DefaultGame.ini` 끝 — 채집 `GrimDressingSettings` 와 미니맵 `GrimMapSettings` 절 둘 다.
- **통합 때문에 고친 것**: 탑 층 지도(`Scripts/UI/make_map_data.py`)가 3판 평면의 문 없는 「대홀 창가」(`door=None`)에서 멈췄다 → 문이 없으면 회랑 고리벽을 열어 그린다. 3판 탑(바깥 반지름 19 m + 현관 4.6 m)이 그림 범위 ±22 m 를 넘어 ±25 m 로 넓혔다(범위는 JSON `HalfExtent` 로 게임에 간다). 다시 생성 — 새 층 `Tower_UP3` · `Tower_UP4`.
- **확인**: 빌드 성공. 자동화 227/227. `run_all.ps1` 21 단계 — 판정 14 PASS(튜토리얼 L_Tower · 저장 · 접속 · 생물 · 길들이기 · 보관함 2인 · 오픈 베타 등), 판정 줄 없는 7 은 로그에 크래시 · 실패 없음. 따로: 튜토리얼 L_OpenBeta(`-RunSeconds 150`) · 연금 솥 · 음료(`check_drinks.ps1`) · 초원 2인(`net_check_meadow.ps1`) · 지도 2인(`net_check_map.ps1`) PASS, 벽 묻힘(`check_tower_embeds.py`) 장식 349 개 묻힘 0. 성능 [QA — 성능](../qa/perf) `integ-1130` — 모두 예산 안, 복제 객체 275 ~ 293 / 300(여유 7 — [성능 다음 할 일](../systems/performance#다음-할-일-계속-갱신) 맨 앞). 측정 · 2인 점검 직전마다 다른 언리얼 프로세스를 적어 두었다(측정 직전 없음).
- **남은 것(통합 문제 아님)**: `GrimElementalObject.cpp:56` 델리게이트 중복 바인딩 ensure(반응 소품이 다시 스트리밍될 때 — 기존 코드, 미니맵 세션이 먼저 봄)가 오픈 베타 · 치트 점검 로그에 남는다. `docs/qa/survival.md` 의 QA-SUR-037 · 038 이 두 번 쓰인 것은 main 에 이미 있던 일이다.
- **함정**: PowerShell 변수는 대소문자를 가리지 않는다 — 스크립트에서 `$S`(경로)와 `foreach ($s in …)` 가 같은 변수가 되어 경로가 덮였다. PS 5.1 로 도는 .ps1 을 Write 로 만들면 BOM 이 없어 한글이 깨진다 — BOM 을 붙여 다시 쓴다.

## 사용자 답 Q50 · Q151~Q169 · Q180 뒤 미결 정리 (2026-11-30)

- **무엇을**: 사용자가 단 답(Q50 · Q151~Q161 · Q163~Q169)을 [결정 기록 · 미결 질문](../spec/decisions)과 설계 문서에 옮기고, 「180번부터 미결질문들 한번 살펴보고 유효한 것들만 남겨줘」에 따라 Q180~Q229 를 정리했다. 코드 · 데이터는 고치지 않았다 — 줍기 · 재생 · 불(Q151 · Q153 · Q154)은 채집 세션, 들풀 반지 · 음료 · 지침 · 시전 속도(Q163~Q166)는 생존 세션, 미니맵(Q167~Q169)은 미니맵 세션이 같은 날 따로 구현하며 자기 문서(`survival.md` · `map.md` · `magic.md` 의 해당 절, 초원 꾸밈의 줍기 · 재생 절)를 고친다.
- **바뀐 설계(이 세션 몫)**: ① Q50 — 1~3번 지역 26종이 전부라 30종 안팎에 4종 안팎이 모자라고, 그 몫은 새 종(Q212 · Q213 · Q221)이다. 카벙클은 마스코트 동행이라 빠진 것까지 셈이 맞는다([생물 명단](../spec/creature-roster)). ② Q160 · Q161 — 전설 길들이기 · 재등장 · 번식 확정([마법 생물](../spec/creatures)). ③ Q152 — 도감 사다리 확정, 가방 칸 보상은 새 미결. ④ Q156 — 흥미지점을 대형(랜드마크 8) · 중형(POI 56) · 소형(요소 32)으로 나누고 비율 목표와 「탐험 흥미」 원칙 여섯을 두었다. 지금 목록을 다시 나눈 표: 대형 마법 3 → 6, 중형 9 → 28, 소형 5 → 13([레벨 디자인 — 크기별 마법 비율](./level-design#흥미지점-크기별-마법-비율-q156-—-2026-11-30) · [초원 꾸밈](../spec/meadow-dressing#마법-흔적의-비율-q156)). ⑤ Q157 — [1번 지역 이야기 초안](../spec/world#_1번-지역-이야기-—-초안-q157)과 흔적 소품이 가리키는 것. ⑥ Q155 — 제안대로 먼저.
- **생물 크기 조사(Q160 뒤 사용자 질문)**: 150 m 는 필드 보스가 아니라 전설 아스피도켈론. 팰월드 · 호그와트 레거시는 공식 키 · 길이를 공개하지 않아 데이터마인(paldb 충돌 캡슐) · 팬 측정 · 추정으로 적었다 — 그린모스 키 4~4.5 m, 빙천마 약 3 m, 가장 긴 팰 요르문타이드 약 18.5 m, 그래핀 3~4 m 추정([생물 크기](../spec/creature-roster#생물-크기-—-다른-게임과-견주기-q160-·-q270)). 최대 크기 제안은 Q270.
- **미결 정리(Q180~Q229)**: 닫음 — Q191(Q166 답으로), Q217(Q247 답으로). 넘김 — Q216 · Q227 → Q245, Q218 → Q260 · Q261, Q228 → Q261. 무효 — Q226(한국 신화 일반 종이 명단에 없음), Q229(마스코트가 새가 아님). Q180 은 답이 다섯째 칸에 들어가 카드가 「미결」로 보이던 것을 고쳤다. 남김 — Q181 · Q190 · Q192 · Q195~Q197 · Q200~Q205 · Q210~Q214 · Q219 · Q221~Q225. Q239~Q244 는 쓰인 적이 없다.
- **새 미결**: Q270 생물 최대 크기 · Q271 필드 보스 셋 길들이기 · Q272 흥미지점 다시 나누기 표대로 바꿀까 · Q273 도감 사다리 보상을 가방 칸으로.
- **남은 것**: 책장 쪽 글 20 개(`Content/Grimoire/Data/Journal.csv`, 잠정)를 Q157 초안에 맞춰 다시 쓰기, Q272 답 뒤 소품 · 재질 · FX 바꾸기와 배치 스크립트의 비율 세기.
- **함정**: 이 머신의 Bash 에서 `cat > 파일` 뒤에 `python - <<'EOF'` 를 이으면 `cat` 이 터미널 입력을 기다리며 멈춘다 — 고치기 스크립트는 Write 로 파일을 만든 뒤 `python 파일 </dev/null` 로 돌린다.

## 생물 콘셉트 · 키 아트 다시 (2026-11-18, Q50 · Q95)

- **무엇을**: 오픈 베타 30종 고르기(Q50)용 생물 콘셉트 28장 — 1번 지역 10종 · 2번 8종 · 3번 8종 각 한 장, 전설 오초 · 천둥새는 「길들인 뒤 동행 장면」 시안 B 를 하나 더(Q48 답: 전설도 길들인다). 새 페이지 [마법 생물 콘셉트 — 오픈 베타 후보](../art/creature-concepts). 1번 지역 키 아트 `r1-key-aerial` 을 정본 탑 `tower-exterior` 에 맞춰 다시 그렸다(Q95) — 이전 판은 `r1-key-aerial-v1.jpg` 로 [1번 지역 콘셉트](../art/region1-concepts) 그림 아래 접어 남김.
- **어떻게**: 프롬프트는 `art/creatures/make_prompts.py`(전설은 「길들이고 싶은」 줄 `LEGEND_APPEAL` · 동행 장면 `<id>-b`), 페이지 · JPG 는 `art/creatures/publish.py`(지역별 표 + 그림 카드). 키 아트는 `art/region1/make_prompts.py` 에서 탑 모양을 글로 박고 `tower-exterior` 그림을 참고(`-i`)로 줬다.
- **함정**: 동시에 3개씩 돌리면 codex 가 「모든 세션의 최근 그림」을 `raw/` 로 복사해 28장 중 3장이 남의 그림이었다 — `art/tools/run_codex_job.sh` 가 이제 자기 세션 폴더 그림과 비교해 다르면 바꾼다. VitePress 페이지의 HTML `<a href>` 에는 base(`/Grimoire/`)가 안 붙는다(`img src` 는 붙음) — `withBase` 로 붙였다.

## 초원 꾸밈 1차 묶음 (2026-11-18)

- **무엇을**: 사용자 답 Q150 「제안대로」 — 기획안의 1차 11 개(D01 바람솜꽃 · D02 마른 풀 · D03 목마른 들꽃 · D04 돌 등잔 · D10 곁가지 · 돌멩이 · D16 나비 · D20 식은 모닥불 · D21 흩날리는 책장 · D26 외딴 꽃나무 · D27 색 꽃밭 · D29 떠 있는 돌)를 만들어 마탑 구간에 놓았다. Q151~Q157 은 제안을 잠정값으로 표에 — [초원 꾸밈 구현](../systems/meadow-dressing).
- **어떻게**: 소품마다 클래스를 만들지 않고 `AGrimReactiveProp`(표 `ReactiveProps.csv` 한 행) + 속성 상태 단일 시스템(규칙표에 다섯 행). 줍는 것은 `AGrimHarvestCell`(256 m 셀 · ISM · FastArray). 도감은 PlayerState 에 런타임으로 붙는 `UGrimJournalComponent`, F 는 Core 의 `IGrimInteractable` 로 가방 위젯에 끼웠다. 에셋은 블렌더 스크립트(메시 8) · PIL(나비 · 솜) · 팩 재질 인스턴스. 배치는 `Scripts/Dressing/meadow_place.py`(시드 고정, 탑 둘레 260 m · 길 · 물 · POI · 전망대 터 · 바닷가 비움).
- **확인**: [QA — 초원 꾸밈](../qa/meadow) — 자동화 195/195(새 `Grimoire.Dressing.*` 6), 2인 `net_check_meadow.ps1` fail=0, 요소별 전 · 후 스크린숏, 성능 전 · 후.
- **함정**:
  - 파이썬 `StaticMesh.static_materials` 배열 원소를 고쳐 다시 넣어도 칸이 비었다 — `set_material(0, …)`.
  - `MaterialEditingLibrary.set_material_instance_*_parameter_value` 의 돌려준 값은 늘 False — 이름 목록으로 확인한다.
  - 팩 꽃 재질의 `Custom Color` 는 꽃잎 색을 바꾸지 못했다(`Desaturate Texture?` 를 켜도) — 색 꽃밭 · 시든 꽃 색은 [Q205](../spec/decisions#미결-질문).
  - 마탑 구간 다각형이 남쪽 바닷가까지 들어온다 — 첫 배치에서 꽃이 모래 위에 놓였다. 땅 높이 · 해안선으로 거른다.
  - 같은 PC 의 두 인스턴스는 같은 PlayerId(GameUserSettings.ini)를 읽는다 — 사람별 확인은 `-GrimPlayerId=` 를 따로 준다.
  - 이름 붙은 `Grim.Terrain.ViewFrom` 은 4 초 뒤에 찍는다, 그리고 `-ExecCmds` 지연은 맵 로딩 전부터 센다 — 반응 전 · 후 그림은 그만큼 띄운다.


## 생물 콘셉트 「킥」 다시 그리기 (2026-11-19)

- **무엇을**: 사용자 「동물에 뿔 달고 이끼 얹은 느낌」 → 1~3번 지역 생물 콘셉트 28장을 다시 그렸다([생물 콘셉트](../art/creature-concepts), 옛 판은 카드의 「옛 판 보기」). 맨드레이크는 걷는 인삼 뿌리 사람으로(Q210). 시범 5장 확인 뒤 나머지.
- **어떻게**: `art/creatures/make_prompts.py` 에 공통 `KICK`(실루엣만 봐도 실제 동물이 아님 · 있을 수 없는 특징 · 마법 쓰는 순간 · 구현 가능성)과 종별 `MAGIC`(특징 `f` · 순간 `m` · FX `fx` · 색 변이 `var`). 구도를 도감 포즈에서 「마법 동작 + 바닥 한 조각 무대」로.
- **함정**: 첫 규칙만으로는 흐르는 물줄기 꼬리 · 연기로 풀리는 몸처럼 메시로 못 만드는 그림이 나왔다(할시온 · 검은 개 시범) — 「몸은 모양이 정해진 덩어리 + 재질, 흩어지는 것은 FX, FX 를 지워도 실루엣이 선다」를 규칙에 넣었다. 진단: 켈피만 몸 일부가 속성 재질이고 마법이 일어나는 중이었다 — 나머지는 생김새 글부터 「실제 동물 + 덧붙임」이었고 공통 프롬프트가 「실제 동물처럼 · 도감 일러스트 · 속성 색 절제」로 사실 쪽을 밀었다.
- **2차 고침(같은 날)**: 사용자 피드백으로 6장을 다시 그렸다 — 세이렌을 어인(인어형)으로(id `siren-bird` → `siren`, Q211), 볼퍼팅어를 날다람쥐 체형 + 빛나는 혈맥 비막으로, 키키모라를 붕대 천 + 알 같은 실타래로, 대롱여우 · 페리톤 다리 개수, 흙닭 축척. 페이지의 「옛 판 보기」에 v2 도 접어 둔다(`raw/<id>-v2.png`). **함정**: 생성 그림은 다리 · 팔 개수가 틀리기 쉽다(바람 줄기 · 비막 가장자리가 다리처럼 보임) — 종 설명에 「다리는 꼭 넷」을 쓰고 색 변이 띠까지 직접 센다.
- **세이렌 3차(같은 날)**: 얼굴을 사람 아닌 쪽으로, 다리 없이 긴 꼬리 하나. 사용자 참고 그림은 남의 작품이라 생성기에 넣지 않고 특징을 말로만 옮겼다. 색 변이 줄의 「가만히 선 자세」가 꼬리를 다리처럼 세우게 해서 종별 `MAGIC[...]["strip"]`(색 변이 자세)을 더했다.
- **새 종 후보 5종(같은 날)**: 사용자 참고 그림 5장의 느낌(보석 · 유리 막 · 스스로 빛나는 무늬)으로 카벙클 · 피랄리스 유리도마뱀 · 나비볏 암피프테르 · 꽃깃 용새 · 늪 히드라를 설계했다. 지역 명단(`CREATURES`)과 따로 `NEW_SPECIES` 에 두어 지역별 종 수 · 기능 집계는 그대로이고, 페이지에는 「새 종 후보」 묶음으로(Q212~Q214). `KICK` 에 「유리 · 보석은 프레넬 · 굴절 흉내 겉껍질, 막은 얇은 메시」 줄을 더했다.
- **새 종 후보 2차(2026-11-20)**: 사용자가 카벙클은 「다듬자」, 나머지 넷은 「뻔하다」 — 「뻔하지 않다」 기준 여섯을 두고 고리 한 줄부터 후보 27개를 써 7개를 남기고(쳐낸 20개는 까닭과 함께 페이지에), 카벙클 시안 A · B · C 와 새 후보 7을 큰 그림 한 장씩 그렸다. 정본 `art/creatures/ideas.py`, 모아 본 그림 `carbuncle-drafts.jpg` · `ideas-board.jpg`. 고르는 건 Q220 · Q221.

## 마스코트 콘셉트 시안 (2026-11-19, Q215~Q219)

- **무엇을**: 사용자 「팰월드 까부냥 · 포켓몬 피카츄처럼 엄청 귀여운, 오픈 베타에 꼭 넣을 오리지널 마스코트」 → 방향 6개(책장귀 · 깃펜 도롱뇽 · 서클 나방 · 꼬리등불 · 마나결정 천산갑 · 첨탑 소라게)를 글로 정하고 시안 시트를 하나씩 그렸다. 새 페이지 [마스코트 콘셉트 시안](../art/mascot-concepts), 여섯을 한 장에 모은 비교 그림 `docs/public/art/mascot/mascot-compare.jpg`. 고를 것은 Q215~Q219.
- **어떻게**: `art/mascot/make_prompts.py`(`DIRECTIONS` — 콘셉트 · 이름 후보 · 역할 · 마법 부위 · 순간 · FX · 표정 · 색 변이 · 닮을 위험) · `art/mascot/publish.py`(JPG · 비교 그림 · 페이지). 시트 한 장에 3/4 마법 순간 · 정면 · 옆 · 표정 넷 · 사람 실루엣 크기 · 색 변이 셋. 그리기는 생물 콘셉트와 같은 `run_codex_job.sh`, 다른 세션과 같은 때라 2장씩 세 번.
- **함정**: 생물 쪽 `STYLE` 은 「포켓몬 · 팰월드 같은 마스코트풍 금지」라 import 하면 안 된다 — 마스코트 화풍(「아트 방향의 가장 귀여운 끝」, 3D 스타일라이즈드 렌더 마감)을 따로 두었다. 색 변이는 「몸 색도 바꾼다」고 써도 지붕 · 비늘만 바꾸고 몸 색을 그대로 둘 때가 있다(첨탑 소라게 · 천산갑) — 고른 뒤 다시 그릴 때 변이마다 몸 색을 따로 적는다.
- **v2(2026-11-20)**: 사용자 「너무 틀에 박힌 느낌」으로 v1 반려 — 여섯이 「귀여운 동물 + 게임 소품 + 인형 비율」 한 공식이었다. 고리 먼저 33개 → 기준으로 25개 쳐냄 → 8개를 시트가 아닌 「그 생물다운 순간」 한 장씩([마스코트 후보](../art/mascot-concepts)). 정본 `art/mascot/make_prompts.py`(`CANDIDATES` · `REJECTED`), v1 은 `make_prompts_v1.py` · `mascot-compare-v1.jpg`. 그린 뒤 스스로 평가해 넷은 다시 그렸다(첫 판 `raw/rejected/`). **함정**: 「유리 같은 굳은 주문」은 유리병 · 플라스크로, 「봉랍 원반」은 공 모양 날고기로, 「다리 둘 달린 알」은 사람 다리로 나왔다 — 모양(병목 · 공 · 긴 다리 금지)과 구도(옆에서 본 얇은 원반)를 글로 못 박아야 했다. 얼굴을 「잉크 방울 눈, 흰자 없음」처럼 재료로 정하지 않으면 사람 눈 · 코가 붙어 섬뜩해진다.
- **v3 한국 신화(2026-11-20, Q215 · Q225~Q227)**: 사용자 「해태나 동양적인 마스코트」 → 카벙클은 마스코트에서 빼고(파판 · 뿌요뿌요 대표 캐릭터 · 민담 이름) 한국 신화에서 출발한 창작 생물로. 고리 먼저 36개 → 28개 쳐냄 → 8개(불먹이 · 쇠먹이 · 몽당이 · 비색이 · 우렁이 · 어둑이 · 보따리 · 불개)를 v2 위에 더했다(v2 는 그대로). 정본 `art/mascot/make_prompts_v3.py`(v2 의 `RULES` · `STYLE` 을 import 하고 한국 결 규칙 `KOREAN` 을 더함), 비교 그림 `mascot-compare-v3.jpg`(3 × 3 — 아홉째 칸은 비교용 v2 끄적이). 한국의 결은 민화 그림체가 아니라 재질(돌 · 단청 · 청자 · 나전 · 먹 · 조각보)로 넣었다. 다시 그린 셋: 어둑이(귀 달린 둥근 몸이 토토로 → 귀 금지 · 「먹 방울을 세운 모양」), 우렁이(로브 입은 유령 · 고리 순간 없음 → 「천 · 로브 금지」 · 들킨 순간을 글로 못 박음), 불먹이(둘째 판이 송곳니로 사나워져 첫 판을 씀). **함정**: 「불을 빨아들인다」는 두 번 다 「불을 뿜는다」로도 읽혔다 — 방향(불꽃 끝이 입 안으로 사라진다)을 써도 모호하다. 「색동」 지느러미는 무지개 줄로 나온다. 크기는 「0.45 m」라고 써도 사람 손보다 몇 배 크게 나온다 — 옆 사물(모닥불 돌 · 솥)과 견주어 적어야 한다.
- **v4 톤 축(2026-11-21, Q215 · Q225 · Q228)**: 사용자가 v3 여덟을 모두 반려 「너무 귀여운거에만 치중되어 있지 않아? 다른 시안 여러 컨셉으로」 — 비색이는 이야기만 살린다. 톤 축 7개(위엄 · 기묘 · 우아 · 날렵 · 아이콘 · 트릭스터 · 태고)를 먼저 정하고 글 36개 → 27개 쳐냄 → 비색이 3안(위엄 · 우아 · 기묘) + 새 후보 6(별등 · 야광이 · 활개 · 꾀깨비 · 맺음 · 천마)을 그렸다. 정본 `art/mascot/make_prompts_v4.py` — v2 의 `RULES` 를 import 하지 않고(「귀여움은 행동에서」라는 줄이 귀여운 쪽으로 끈다) 「귀여움 금지 공식」(큰 머리 · 큰 눈 · 동그란 몸 · 웃는 얼굴 · 혀 · 인형 비율)과 톤별 `mood`(빛 · 구도 · 표정)를 프롬프트에 넣었다. 비교 그림 `mascot-compare-v4.jpg`(칸마다 이름 · 톤 축 · 고리, 비색이 칸은 대비), v3 는 페이지에서 접었다. 다시 그린 둘: 야광이(길쭉한 뒷머리 · 갈비뼈가 에일리언 제노모프 → 「학처럼 우아한 키다리 · 작은 둥근 머리 · 갈비뼈 · 가시 금지」), 활개(평평한 도마뱀 → 활 실루엣은 살았지만 각궁이 등에 얹은 안장처럼 나와 「동물 + 소품」으로 돌아감 — 두 판 모두 약함). **함정**: 「귀여움 금지」를 넣으니 이번엔 공포 쪽(에일리언 · 슬렌더맨)으로 미끄러진다 — 기묘 톤은 「우아한 · 공포 · 고어 아님」과 몸의 해부(갈비뼈 · 가시 · 머리 모양)까지 금지해야 한다. 「몸 자체가 ○○」(각궁)은 그림에서 「몸 + 위에 얹은 ○○」로 바뀌기 쉽다. 「빈 홈」은 관 · 고리처럼 튀어나온다 — 「턱 안으로 파인」이라고 써야 한다. 한 장이 16분 걸리기도 한다(활개 둘째 판).
- **v5 섬네일 탐색(2026-11-27, Q215 · Q226~Q228)**: 사용자가 v4 를 반려 「촌스러운 느낌 · 억지로 설정에 끼워맞춘 느낌」 — 네 번 반려 끝에 후보가 아니라 **방법**을 바꿨다. 정본 `art/mascot/make_prompts_v5.py` 는 신화 · 고리 · 시스템 필드가 아예 없고(몸 구조 · 톤 · 크기 · 주색 · 생김새만) 모든 칸이 같은 `STYLE`(단색 연회색 스튜디오 · 왼쪽 위 키 라이트 하나 · 역광 · 금빛 · 파티클 · 소품 · 사람 금지)을 쓴다. 20장 → 9장 쳐냄 → 잘 된 방향(자연스러운 해부 + 마법 재질 하나, 굵고 단순한 형태)으로 8장 더 → 남은 17 가운데 가장 약한 하나를 빼 16장 보드(`publish.py` 의 `board` — 칸엔 번호 + 이름만). 자체 비평의 「실루엣」 체크는 `silhouette_board` 로 흑백 실루엣을 자동으로 만들어 봤다(배경과 다른 픽셀 + 가장자리에서 flood fill + 채도 없는 중간 회색 = 접지 그림자 빼기). **함정**: 스튜디오 섬네일은 한 장에 40~70초로 장면 그림(2~16분)보다 훨씬 빠르다 — 탐색은 섬네일로 하는 게 맞다. 「실제 동물을 유리로」(유리 뱀 · 유리 해마) · 「실제 동물 + 마법 부위 하나」(유리 뿔 영양 · 유약 발 표범 — 고무장화처럼 나온다)는 거의 늘 약하고, 매끈한 원색 단색 몸(에나멜 풍뎅이 · 클레이 네팔)은 플라스틱 장난감으로 읽힌다. 자동 실루엣은 회색 · 크롬 몸에서 깨진다.
- **v5 2차(2026-11-27, 17~32)**: 사용자 「다른 안도 뽑아줘」 — 1차는 그대로, 같은 파일 `make_prompts_v5.py` 에 `THUMBS_R2` · `IDEAS_CUT_R2` · `REVIEW_R2` · `BOARD_ORDER_R2` 를 더하고(2차는 성격이 보이는 포즈 · 표정 `pose` 칸이 더 있다), `publish.py` 가 번호를 1차 다음(17)부터 이어 `mascot-board-v5b*.jpg` 를 만든다. 20장 → 4장 쳐냄 → 남은 16 가운데 약한 넷을 바꾸려 6장 더 → 16장. **함정**: `pose` 를 넣자 성격은 바로 살았지만 렌더가 흔한 3D 애니(픽사 · 드림웍스) 얼굴 쪽으로 기운다 — 능글맞은 개구리는 페페 밈, 물풍선 코끼리는 덤보, 세 콩은 식품 광고 캐릭터가 됐다. 「등에 돌을 진 게」 = 돌살이처럼 몸 구조가 포켓몬에 이미 있는 경우가 많다.
- **v5 3차 전령 새(2026-11-28, 33~48)**: 사용자가 부엉이 · 매 · 까마귀 · 봉황 + 「전령」 역할을 냈다. `make_prompts_v5.py` 에 `THUMBS_R3`(새 칸 `bird` · `axis` · `prop`) · `IDEAS_CUT_R3` · `REVIEW_R3` · `BOARD_ORDER_R3` 와 모든 3차 프롬프트에 붙는 전령 · IP 줄 `R3_NOTE` 를 더했다. 소품이 있는 칸만 `STYLE` 의 「소품 금지」를 「허용한 소품 하나 말고는」으로 바꿔 넣는다. 새마다 7장 → 4장(28 → 16), `publish.py` 가 번호를 33 부터 이어 `mascot-board-v5c*.jpg` 를 만든다. **함정**: 남색 · 빨간 단순형 새에 찌푸린 눈썹이 붙으면 바로 포켓몬 새(니로우 · 아머까오 · 화살꼬빈) 얼굴이 되고, 남색 몸 + 붉은 볏은 스왈로 배색이다. 흰 몸 + 붉은 볏 + 긴 다리는 두루미(전통 학)로 읽힌다. 새는 흑백 실루엣끼리 서로 닮아, 몸 밖으로 뻗는 한 획(비행운 · 꼬리 판)이 있어야 실루엣이 선다.
- **v5 4차 까치류(2026-11-28, 49~64)**: 사용자가 까치류로 방향을 좁혔다(물까치 베이스, 「예쁜 새」). `make_prompts_v5.py` 에 `THUMBS_R4`(새 칸 `base` · `group`) · `IDEAS_CUT_R4` · `REVIEW_R4` · `BOARD_ORDER_R4` · `R4_NOTE` 를 더했고, `style_for()` 가 소품 칸과 짝 · 무리 칸(`group` — 「생물 하나만」을 「두 마리(짝)」 등으로 바꿈)의 `STYLE` 을 고친다. 28 → 16, `publish.py` 가 번호를 49 부터 이어 `mascot-board-v5d*.jpg` 를 만든다. 꼬리를 실루엣의 무기로 쓰자 3차와 달리 실루엣이 칸마다 갈렸다. **함정**: ① 포즈에 「부리를 벌리고」 · 「반가운」을 넣으면 거의 모든 칸이 같은 3D 애니 웃는 얼굴이 된다. ② 단순 아이콘형 새는 둘 다 만화 얼굴(볏 컬 · 찌푸린 눈썹)로 무너졌다 — 아이콘형은 「표정 없음 · 눈은 점 하나」를 못 박아야 한다. ③ 이미지 생성이 가끔 3:2 가 아닌 그림(라켓꼬리 1312 × 1199)을 내 보드에서 꼬리가 잘린다 — 좌우를 가장자리 회색으로 늘려 맞췄다(원본 `raw/*.orig.png`).
- **마스코트 확정 — 카벙클 시안 C(2026-11-30)**: 사용자가 카벙클 C 를 마스코트로 골랐다(Q215 · Q220). 「C 는 더는 카벙클이 아니다」 — 우리 고유 종으로 새 이름(Q245)을 붙인다. 새 정본 `art/mascot/make_prompts_c.py`(`DESIGN` = C 원본에서 읽은 생김새를 모든 그림에, 참고 그림 `art/creatures/raw/carbuncle-c.png` 를 `.refs` 로) · `JOBS`(얼굴 · 표정 시트 · 4면 모델링 시트 · 크기 비교 · 아이콘 포즈) · `REVIEW` · `NAMES`(웹 겹침 확인) · `LORE`. `publish.py` 의 `final_section()` 이 페이지 맨 위 「확정」을 만들고 `icon_sizes()` 가 실루엣 · 색 그림을 256 → 16 px 로 줄인 시험 그림을 만든다(흰 털 · 투명 날개는 기존 `silhouette()` 가 연회색 배경과 못 갈라 밝은 몸용 `silhouette_light()` 를 따로 둠). 32 px 아래에서 온몸 포즈가 뭉개져 작은 아이콘용 머리 그림 `mc_icon_head` 를 더 그렸다. 한 장씩 뽑았다(다른 세션도 Codex 를 씀). **함정**: ① 참고 그림을 줘도 4면 시트에서 결정 깃이 매달린 펜던트 몇 개로, 날개가 둥근 요정 날개로 바뀌었다 — 유일한 마법 재질은 「목을 두른 촘촘한 고리 · 늘어뜨리지 않음」처럼 모양을 못 박아야 한다. ② 얼굴 시트는 1774 × 887(2 : 1)로 나왔다 — 시트라 그대로 썼다. ③ 밝은 몸의 자동 실루엣은 닫기(Max/Min 필터) 크기에 민감하다 — 정면 얼굴은 크게(15) 닫아야 구멍이 안 생기고, 온몸 포즈를 크게 닫으면 머리 · 날개가 붙어 용처럼 보인다(그래서 그림마다 다르게). ④ **4면 시트를 정본 C 원본 참고만으로 뽑으면 다른 생물이 된다**(메인 검수 2026-11-30 — 막 없는 평범한 귀 · 껑충한 사슴 체형 · 박쥐 날개). 가장 잘 나온 그림(로고 포즈 `mc_icon`)을 `ref` 로 넣고 귀 · 체형 · 날개 결을 「가장 중요」로 못 박아 3판을 남겼다. 기준 그림이 한쪽에 날개 셋을 보이면 「네 장」을 못 박아도 셋으로 나온다(4판) — 날개 수는 Q246 으로.
- **마스코트 동행 설계 · 이름 2차 · 날개 접은 자세(2026-11-30, Q245 · Q246 · Q247 답 → Q248 · Q249 · Q260~Q264)**: 사용자 「외형은 좋아」 · 날개 「6장 ㄱㄱ」 · 「이름은 다시 추천해줘」 + 역할 답 (따라다니며 돕는 고양이 같은 생물, 계약 뒤 성장, 마음을 나눈 상대와만 계약 = 파크툼 확률 0, 야생에는 안 나옴). 기획 페이지 [마스코트 동행](../spec/companion) 을 새로 썼다 — 계약 전 역할 후보 12개를 쓸모 · 고양이다움 · 겹침 · 비용으로 견줘 넷(선물 · 알리기 · 기분 버프 · 곁잠)을 골랐고, 전투 보조는 파티 생물과 겹쳐 계약 후 성장으로 미뤘다. 성장은 **새 메시 없이** 결정 고리의 결정 수 + 결정 빛 다섯 갈래(그때 기분 색의 갈래가 켜짐 — 고양이 성격이 빌드), 상한은 서클. 리깅 메모(날개마다 뼈 사슬 · 커브 하나 + 위상 지연 · 막은 `_Thin` 처럼 따로 메시 · 나나이트 끔). 날개 접은 자세 4면 시트 `mc_fold` 는 `make_prompts_c.py` 의 새 작업(기준 그림 둘 = 4면 3판 + 로고, `WINGS6` 로 날개 줄만 여섯으로 바꿔 넣음 — 다른 작업의 프롬프트는 그림을 만든 그대로 둠)으로 한 번에 남김. 이름 2차 아홉(제안 이리 Iri) — 웹 확인에서 곁 Kith(패션 KITH 가 게임 분류 상표) · 나비(로스트아크 고양이 · 고양이 게임 NABI) · 미오(제노블레이드 3 주인공)를 쳐냄. 함정: 「부르기 쉬운 두 음절 우리말」은 흔한 낱말이라 겹침보다 **영어 소리**(아롱 → 「a wrong」, 마중 → mahjong)에서 걸린다 — 표에 「어감」 칸을 따로 둠. 함정 둘: ① 미결 칸 안에 다른 Q 를 `[Q261](#q261)` 처럼 걸면 빌드가 「MiniSearch: duplicate ID」로 깨진다 — 다른 Q 는 글자로만 쓴다. ② VitePress 는 한글 제목 id 를 **NFD(자모 분리)**로 만들고 손으로 쓴 `#한글-앵커` 링크는 NFC 라 문자열이 다르다 — 링크를 받을 절에는 `{#rigging}` 같은 영문 앵커를 단다.
- **마스코트 이름 = 젬냥 · Gemew(2026-11-30, Q245 답)**: 사용자가 직접 지었다(젬 + 냥, 영문 gem + mew — 「제뮤」). 웹 겹침 검색을 KIPRIS(젬냥 0 · GEMEW 는 다른 낱말 GEMEWIZARD 뿐) · USPTO 단어 상표(gemew 0) · 스팀 · 구글 플레이 · itch.io · 사전 · 도메인(RDAP) · DeviantArt 에서 했다 — 젬냥 겹침 없음, Gemew 는 상표 · 게임 겹침 없고 포켓몬 「뮤」 팬아트 「Gemew」 하나로 연상 위험 중간. 결과는 `art/mascot/make_prompts_c.py` 의 `NAME_FINAL` · `NAME_CHECK` · `NAME_MEW` · `NAME_READ` 가 정본이고 `publish.py` 가 [이름 — 젬냥 · Gemew](../art/mascot-concepts#final-names) 로 펼친다(2차 후보는 `#final-names-r2` 기록). 동행 페이지 · 명단 · 생물 문서에서 마스코트를 젬냥으로 부른다. **함정**: USPTO 상표 검색(tmsearch)은 주소창 `?query=` 로는 검색이 돌지 않아 아는 상표(pokemon)도 0건으로 나온다 — 검색창에 쳐야 한다. 이 머신 `nslookup` 은 이름은 있고 주소가 없는 도메인을 「이름:」 줄만 내니 등록 여부는 RDAP(`rdap.verisign.com`)로 본다.
- **젬냥 동행 2판 · 3D 고퀄 시트(2026-12-01, Q248 ~ Q264 답 → Q330 ~ Q332)**: 사용자 답을 [젬냥 동행](../spec/companion)에 반영 — 모토 「귀엽기만 한 게 아니라 쓸모도 있다」, 계약 전 역할은 선물 · **목소리로 알리기(젬냥은 사람 말을 한다)** · 곁잠(배 위에서 자는 연출만), 기분 버프 보류, 「제멋대로」는 규칙이 아니라 표정 · 연출 · 대사, 성장은 외형과 무관한 트리(결정 소켓안 버림 → 세 갈래 초안 Q331), 외형은 스킨 · 옷 BM(Q332), 목소리 제안(TTS → 성우, Q330), 오픈 베타 전 계약 전 동행만. 3D 는 생물 시트와 같은 조건(`sheets3d.py` 의 `SHEET_RULES` · 3 × 2 · `cut`)에 젬냥 메모(`make_prompts_c.py` 의 `SHEET3D_NOTE`, 작업 `mc_sheet3d`)를 더해 세 판 뽑고 2판을 남겼다(키 차이 0.005) — 새 페이지 [젬냥 3D](../art/mascot-3d)(판 기록 · 콘셉트 나란히 `sheet3d_board.py` · 점수표 · Tripo 계획 · 리깅 계획). Tripo 는 메인 검수 뒤. **함정**: 시트에서 날개 판 · 귀 막을 투명하게 그리면 Tripo 가 배경과 섞으니 불투명한 진주 판으로 칠하게 하고, 뒤 칸 꼬리는 「보는 쪽으로 뻗어 짧게 줄어 보임」을 못 박지 않으면 땅으로 늘어뜨려 옆 칸과 어긋난다(1판). 위 날개와 귀 밑동의 닿음은 프롬프트로 못 뗐다 — 블렌더에서 날개를 몸과 나눠 판 메시로 다시 만든다. 메인이 2판을 승인한 뒤 Tripo Studio(사용자 크롬 · 자기 탭)에서 H3.5 프리뷰 · 울트라 메시 · 4K · 조명 제거 · PBR · 면 500만으로 두 판을 뽑아 1판을 골랐다(492만 면, 크레딧 160 — `art/mascot/gemew/tripo/task.json`). 네 각도 검수 렌더는 새 `art/tools/blender_views4.py`. **함정**: Studio 의 4K 내보내기는 크레딧이 든다(40 — 2K 는 무료였다), 「부분별 생성」은 켜면 텍스처가 꺼진다. 메인이 1판을 승인한 뒤 블렌더 정리(`art/mascot/blender_gemew.py`): 4 mm 복셀로 안쪽을 깎아 두께 있는 몸만 남기고 2 cm 밖을 막으로 나눠 판마다 한쪽 면만(두께 0), 다리 −12 % · 가슴 · 엉덩이 털 +8 mm, 얼굴 B(눈 약 8 % · 볼 · 주둥이 · 입꼬리), 21만 삼각형 + 4K 노멀 굽기 → 언리얼 `gemew_check.py` · 확인 맵 `L_GemewCheck(_Night)` · `shoot_gemew_check.ps1`. **함정**: 막의 판 방향을 갈비살로 갈라진 작은 조각마다 잡으면 좁은 조각에서 PCA 가 틀려 앞뒤 면을 다 버린다(구멍) — 판 단위로 묶을 것. 언리얼 `new_level` 은 같은 이름 맵이 메모리에 남아 있으면 지우기 · 만들기가 실패한다 — 맵을 열어 액터를 비우고 다시 채운다. 다시 가져오기(Interchange)는 바뀐 에셋만 돌려주니 폴더를 읽는다.

## 피곤함 음료 · 시전 속도 Q163~Q166 (2026-11-30)

- **무엇을**: 사용자 답 Q163~Q166 의 코드 몫(브랜치 `claude/survival-tuning-3c9861`). 결정 기록은 답 반영 세션이 맡고, 이 갈래는 구현 · 자기 영역 문서 · 새 미결(Q285~Q288)만.
- **깨는 음료(Q164)**: 깨움차(피곤함 −25 · 하루 2잔) · 각성 강장제(−50 · 하루 1잔). 마시는 길은 음식 먹기 그대로(`UGrimInventoryComponent::EatFood`)에 하루 제한을 앞에 끼웠다 — `UGrimSurvivalComponent::TryDrinkFatigueDrink`(서버)가 `FGrimDailyUseLog`(게임 날짜 + 아이템별 잔 수)를 보고, 제한이면 아무것도 바꾸지 않고 `DailyLimitReached` 알림. 날짜는 시간 서브시스템의 `GetDayIndex`(자정) — 밤을 자서 건너뛰면 아침엔 다시 마신다. 세이브 `Survival.Vitals` v3. 만드는 길은 표에 줄만: 깨움콩(새 작물) → 모닥불에 볶기 → 냄비 깨움차 → + 마나초 · 꿀 강장제(요리대 M5 전까지 냄비).
- **어떻게 — 아이템 표에 열을 더하지 않았다**: 회복량 · 하루 제한은 `[/Script/Grimoire.GrimSurvivalSettings] +FatigueDrinks` 에 뒀다. 마법탑 갈래가 `Items.csv` 모든 줄에 열(`HealthRestore` · `bCuresDisease`)을 더하는 중이라, 이 갈래까지 열을 더하면 합칠 때 줄마다 부딪힌다. 언리얼 CSV 가져오기는 칸이 모자란 줄을 문제로 보므로(「Too few cells」) 「끝에만 열 더하기」도 안 된다. 이 갈래는 `Items.csv` 끝에 새 줄 6개만 더했다 — 마법탑 갈래와 합칠 때 그 6줄에 빈 칸 두 개(`0,False`)를 넣으면 된다.
- **시전 속도(Q166)**: 완드 `CastSpeed` · 어트리뷰트 `CastSpeedScale`(추위 · 성장 트리)이 쿨다운을 나누던 코드를 고쳤다 — 쿨다운 = 기본 × 숙련도뿐(`GrimMagicMath::CalcCooldown`), 시전 시간 = 정의의 `CastWindup` 이 0.25초(지침과 같은 문턱 하나) 이상일 때만 × 지침 ÷ (완드 × `CastSpeedScale`)(`UGrimSpellAbility::GetCastTime` · `GetCasterCastSpeed`). 지금 만든 마법은 모두 즉발이라 게임 안 체감은 없다. 인챈트 「빠른 영창」은 읽는 코드가 아직 없다(M5) — 표 설명만 고쳤다. 데이터 점검: 만든 마법 12개(1~3서클) 모두 즉발 — 원칙과 맞고, 스킬북 표에는 시전 시간 칸이 없어 제안 표를 Q285 로.
- **지침(Q165)**: 2026-11-18 에 제안값으로 이미 구현돼 있어 문서의 「제안」만 「확정」으로.
- **들풀 반지(Q163)**: 「채집 2배 행운」은 반지 「행운의 매듭」 · 인챈트 「풍요」와 겹치고 풍요 상한을 우회해 구현하지 않았다 — 이유와 대안은 Q287 · [장비 — 장신구](../spec/equipment#장신구의-작은-보정-제안).
- **확인**: 자동화 `Grimoire.Magic.CastSpeed.Split` · `.CastSpeed.Data` · `Grimoire.Survival.Drink.DailyLog` · `.Drink.Use`(+ 기존 `Grimoire.*`), 헤드리스 `Scripts\Survival\check_drinks.ps1` — [QA-SUR-049 ~ 051](../qa/survival)(합칠 때 마법탑 갈래의 044~048 과 겹쳐 옮김) · [QA-MAG-064 · 065](../qa/magic).
- **함정**: 워크트리에서 Bash 로 다른 워크트리에 `cd` 하면 세션의 작업 폴더가 그쪽으로 바뀐다 — 다른 워크트리는 `git -C` 나 절대 경로로만 본다.
- **함정 — 테스트 이름**: `Grimoire.Magic.CastSpeed` 와 `Grimoire.Magic.CastSpeed.Data` 를 함께 두면 앞의 것이 「묶음」 이름이 되어 **돌지 않는다**(Found 212 — 하나 빠짐). 잎 이름(`.Split`)으로 바꿨다. 새 테스트는 다른 테스트 이름의 앞부분이 되지 않게 짓는다.
- **함정 — 헤드리스 게임이 시작에서 멈춤**: 다른 세션의 빌드가 `Build.bat` 뮤텍스를 쥐고 있으면 `UnrealEditor-Cmd -game` 이 시작할 때 부르는 UBT(ValidatePlatforms)가 기다려 시간표가 하나도 돌지 않는다 — 결과가 모두 FAIL 이면 로그 끝의 「Launching UnrealBuildTool」을 보고, 빌드가 없을 때 다시 돌린다.
## 생존 · 마법 2차 Q163 · Q190 · Q192 · Q195 · Q202 (2026-11-30)

- **무엇을**: 사용자 답 다섯의 코드 몫(브랜치 `claude/survival-tuning-3c9861`, main `b97e3151` 을 합친 뒤). 결정 기록은 통합 세션, 이 갈래는 구현 · 자기 영역 문서 · QA · 새 미결(Q289 · Q295~Q297).
- **감기 · 열병(Q190)**: 「정상 체온으로 돌아오면 시간이 지나 낫는다」를 GAS 지속 시간으로는 못 멈추므로 감기 · 열병 GE 를 **무한**으로 바꾸고, 낫는 시간은 생존 컴포넌트가 센다(정상 체온 — 추위 · 더위 모자람 0 — 일 때만, 멈추면 되돌리지 않음). 세이브는 버전을 올리지 않았다 — 예전의 「남은 지속」 칸을 「남은 낫는 시간」으로 읽으면 뜻이 같다. 열병의 「체온 게이지 +1.5 ℃」는 지웠다(정상 체온이면 낫는 규칙과 화면이 어긋나므로), 대신 감기처럼 마나 회복 −1.
- **약 · 신성 치료 자리**: 해독 물약(`bCuresDisease`, 마법탑 갈래가 먼저 만든 것)에 잇고, 「빨리 낫게 하는」 약으로 들꽃차(Q202 들꽃잎 — ini `SicknessRemedies`)를 더했다. 치료는 한 길 — `UGrimCureDiseaseEffect`(즉시 GE, `URemoveOtherGameplayEffectComponent` 로 `Status.Sick` 을 주는 GE 를 지움, 에셋 태그 `Effect.Cure.Disease`). 신성 치료 마법은 대상에게 이 GE 만 걸면 된다.
- **들풀 반지(Q163 · Q287)**: 장비 표에 `HealthRegenBonus` 열(모든 줄), 생존 어트리뷰트 `HealthRegenBonus`(상한 0.5 = 인챈트 생기 상한)를 장비 GE 가 더하고 생존 틱이 HP 회복에 곱한다. 반지가 상한을 우회하지 않게 상한은 어트리뷰트에서 자른다.
- **볼트 묶음(Q192)**: 사양 파일(`art/fx/specs/spell/bolt_accent.json`)에 덧그림 셋을 더해 `make_spell_fx.py` 로 만들고, `make_magicfx_assets.py`(`GRIM_FX_STEPS=visual_sets`)로 `VS_Water` · `VS_Wind` · `VS_Light`, ini `DefaultBoltVisualSets` 에 세 줄. 빛 마법이 아직 없어 `Grim.FX.Bolt` 에 「정의@속성」(정의를 복사해 속성만 바꿈)을 더해 찍었다.
- **큰 구역 경험치(Q195)**: `UGrimZoneDiscoveryComponent::ServerPoll` 이 처음 들어선 구역이 `Tier=Region` 이면 `AwardDiscovery(ZoneDiscovery, 이름)` — 중복은 레벨 컴포넌트의 발견 기록(세이브)이 막는다. 100(기후 지역 250).
- **새 재료(Q202)**: 붕대(물약 길 — 「감았다」 알림은 묶음 `Bandage`), 침낭(건축 조각 — 침대와 같은 `AGrimBaseBed`), 들꽃차, 재 거름(심을 때 가방의 재를 저절로 — `UGrimBaseSettings::FertilizerItem`). 염료는 쓰는 곳(옷 색 바꾸기)이 생길 때.
- **확인**: 자동화 231/231(새 `Grimoire.Survival.Sickness.Recovery` · `Grimoire.Answers2.Data` · `.Ring` · `.Ash`, 고친 `Grimoire.Survival.Disease` · `.Effects` · `Grimoire.MagicFX.VisualSet.Resolve` · `.Assets`), 헤드리스 `Scripts\Survival\check_sickness.ps1` PASS 9, 볼트 화면 `capture_bolt.ps1`([QA-MAG-068](../qa/magic)).
- **함정 — Bash 히어독 안의 역슬래시**: 이 머신의 Bash 도구는 히어독 안의 `\\` 를 `\` 로 줄인다 — 파이썬으로 문서를 고칠 때 `Scripts\\QA\\run_all` 이 `\r` (줄바꿈)이 되어 찾기가 실패했다. 역슬래시가 든 글은 `chr(92)` 로 만들거나 Edit 도구로.
- **함정 — 밝은 방의 가산 덧그림**: 훈련 방(밝은 회색 벽)에서는 가산 발광 덧그림이 옅다 — 물방울은 크기 · 밝기를 두 배쯤 올려야 보였다. 바람 줄무늬와 빛 바늘은 모양이 비슷해 색으로만 갈린다(플레이로 다듬을 것).
- **함정 — 헤드리스 게임이 시작에서 멈춤(또)**: 다른 세션의 빌드(dotnet)가 돌면 `-game` 이 「Launching UnrealBuildTool… ValidatePlatforms」에서 멈춰 시간표 명령이 하나도 안 돈다 — 모두 FAIL 이면 dotnet 이 없을 때 다시.

## 사용자 답 Q240 ~ Q242 — 부활 방 · 버프 한 칸 · 불 세기 (2026-12-01)

- **무엇을**: 생존 갈래(브랜치 `claude/survival-tuning-3c9861`, main `2c125f29` 을 합친 뒤)의 사용자 답 셋. 결정 칸은 미결 답 세션이 적는다.
- **Q242 부활 방**(「침대 없이 죽으면 처음 깬 4층 방중 랜덤으로」): 예전엔 엔진 `StartSpot`(처음 깬 방)으로만 갔다. `AGrimGameMode::ChooseRespawnStart` 가 맵의 탑 방 PlayerStart(태그 `TowerRoom<번호>` — 처음 깨는 자리와 같은 약속, 평면 자료 `Scripts/Tutorial/tower2_plan.py`)를 모아 `[/Script/Grimoire.GrimSpawnSettings] RespawnRoomNumbers`(비면 모두)에 든 것 가운데 고르게 하나를 고르고, 생존 컴포넌트 `DieAndRespawn` 이 침대가 없을 때 그것을 쓴다. 고르기는 순수 `FGrimSpawnMath::ChooseRespawnRoom`(난수 흐름을 받아 시험에서 씨앗을 고정). 사람이 서 있는 방도 후보다(캡슐이 밀어냄 — 2인 점검 1회차에서 두 사람이 연달아 방 7 → 84 cm 밀려 섰다). 처음 깨는 자리(가장 빈 방)는 그대로. 탑 방이 없는 맵(L_Tower · 샌드박스)은 예전처럼 `FindPlayerStart`.
- **Q240 버프 한 칸**(「한칸으로해. 그래서 힐링이나 정화같은 마법의 니즈가 커지도록」): 코드는 그대로(음식 · 물약 버프가 같은 GE), 까닭을 [생존 스펙 — 먹기 · 요리](../spec/survival#먹기-·-요리)에 적었다.
- **Q241 불 세기**(「일단 오픈베타는 속도만」): 코드 그대로. 레시피 `MinHeat` 열은 두 번째 물약 묶음 때 — [건축 — 연금 솥](../systems/building#연금-솥-agrimcauldron-q231).
- **합치기**: main 과 겹친 곳은 `Items.csv`(양쪽 새 행 — 맨드레이크 · 세이렌 재료와 들풀 반지 · 들꽃차 · 붕대), `decisions.md`(양쪽 새 미결 행), `docs/qa/magic.md`(main 의 조준 동기화가 QA-MAG-066 을 먼저 써서 이 갈래 볼트 항목을 067 · 068 로 옮기고 링크를 고침).
- **확인**: 빌드 성공, 자동화 239/239, 2인 `Scripts/Survival/net_check_respawn.ps1` PASS 11(열 번 부활 · 양쪽 덤프 0 cm) — [QA — 생존](../qa/survival) QA-SUR-057 · 058.
- **함정 — 2인 점검의 「합류 뒤 n 초」는 두 프로세스에서 같은 때가 아니다**: `Grim.Taming.AfterJoin 2` 로 시간표를 맞춰도 서버는 클라이언트 컨트롤러가 생기는 순간(클라이언트가 맵을 다 읽기 전) 둘로 센다. L_OpenBeta 는 클라이언트가 약 10초 늦어, 「같은 차례 덤프끼리」 비교하면 다른 순간을 견준다. 로그 앞 벽시계(같은 기계)로 「이 사건 뒤 첫 덤프」를 양쪽에서 찾아 견준다.
- **함정 — 새 .ps1 은 UTF-8 BOM**: Windows PowerShell 5.1 은 BOM 없는 파일을 ANSI(CP949)로 읽어 한글 문자열 안의 따옴표 · 괄호가 깨지고 구문 오류가 난다. 다른 점검 스크립트처럼 BOM 을 붙인다.

## 사용자 답 Q288 · Q312 — 완드 다루기 갈래 · 전투 상태 조사 (2026-12-01)

- **Q288**(「제안대로」): 시전 속도는 시전 시간에만 듣고(Q166) 시전 시간은 5서클부터라, 1 · 2서클 노드 「완드 다루기 · 빠른 손」이 아무 일도 안 했다. 표만 고쳤다 — 뿌리 「완드 다루기」 = 완드가 덜 닳는다 −5 %, 「빠른 손」 자리 = 「마력 다듬기」 마나 소모 ×0.98, 시전 속도 노드 「빠른 손」 · 「영창 다루기」는 특성 아래 5서클 줄(`GridY=4`). 노드 86 · 비용 100 — 포인트 비율 32.0 % · 37.2 %(30 ~ 40 % 그대로). 덤으로 `Wand.Durability`(완드 손질 −10 % 도)가 태그 · 합계뿐이던 것을 완드 닳기(`FGrimDurabilityMath::GetWandWear`)에 이었다. [레벨 · 성장 트리](../systems/progression#완드-다루기-갈래-—-낮은-서클의-쓸모-q288-확정-2026-12-01).
- **Q312**(「전투가 끝났다는 정의를 프로젝트 전체 공용으로 쓸 수 있을까? 확인해봐」): 코드를 훑어 같은 뜻의 판단 다섯 곳(맨드레이크 다시 묻힘 · 생물 화남 기억 · 거점 방범 · 잠 거부 반경 · 탈것 위 마법서 책)과 비슷하지만 다른 셋(기본 공격 연타 · 조준 순서 · 전투 금지 구역)을 찾았다. 공용 `UGrimCombatStateComponent`(아직 없음) + `State.InCombat` 안을 바꿀 곳 · 복제 비용(새 복제 속성 없음) · 위험과 함께 [전투 상태](../systems/combat-state)에 적었다. 구현은 답 뒤 — 새 미결 Q338(넣을지 · 범위) · Q339(무엇을 막나).
- **확인**: 빌드 성공, 자동화 240/240(새 `Grimoire.Progression.WandNodes`), [QA — 마법](../qa/magic) QA-MAG-069.

## 채집물 목록 정리 — 스킬북 ID · 물약 · 완드 (2026-12-01)

- **무엇을**: 채집 세션의 [채집물 · 획득물 목록](../spec/items-sources)이 찾은 코드 쪽 정리 거리(main `d153cfda` 을 합친 뒤).
- **스킬북 ID 둘씩**: 아이템 표 · 상점은 `Skillbook_CreatureStorage` · `Skillbook_Repair`, 스킬북 목록은 `Skillbook_Custodia` · `Skillbook_Restituo` 였다. 목록 이름으로 맞추고(`Items.csv` · `TowerNpcs.csv` 마렌 `Buy:` · 상점 값 · 시험 · 점검 스크립트 · 문서), 옛 세이브는 ini `[/Script/Grimoire.GrimItemSettings] ItemIdRedirects` 를 세이브 읽기 한 곳(`FGrimItemInstance::Serialize`)이 적용해 새 ID 로 바뀐다 — 세이브 판은 그대로. 시험 `Grimoire.Items.IdRedirect`.
- **체온 물약 · 참나무 완드**: 수치는 그대로 두고 제안만 — 물약은 「즉시 체온 정상 + 3분 저항 +2」(위급용, 스튜와 갈림 — [생존 — 먹기 · 요리](../spec/survival#먹기-·-요리)), 참나무 완드는 「풀 · 땅 위력 +5 %」(장비 표에 속성 친화 열 — [장비](../spec/equipment#참나무-완드와-기본-완드-제안)).
- **생존 스펙 「미결」 절**: 11-30 줄이 Q280~Q284 를 아직 미결로 적고 있었다 — 본문(「채집 · 줍기 · 다시 나기」)에 이미 들어간 답으로 고쳤다.
- **합치기**: main 과 겹친 곳은 `decisions.md` 새 미결 행(Q335~Q337 와 이 갈래 Q338 · Q339)뿐 — 번호 순으로.
- **확인**: 빌드 성공 · 자동화 243/243(새 `Grimoire.Items.IdRedirect`), [QA — 생존](../qa/survival) QA-SUR-059.

## 공용 전투 상태 Q338 · Q339 (2026-12-01)

- **무엇을**: 사용자 「제안대로」(Q338 · Q339) — Q312 의 「전투 끝」(10초 조용 + 12 m 안 위협 없음)을 플레이어 · 생물 공용 상태로. 설계 · 쓰는 곳 · 복제 비용은 [전투 상태](../systems/combat-state).
- **어떻게**: `UGrimCombatStateComponent`(Core — PlayerState · 생물의 기본 컴포넌트)가 자기 ASC 의 HP 감소를 보고 효과의 주인을 「몸」으로 바꿔 양쪽에 「싸움」을 알린다 — 주인이 없거나 자기인 피해(불 · 추위 · 배고픔)는 싸움이 아니다. 전투 중에만 1초마다 「끝」을 보고 두 번 이어 나와야 끝낸다(흔들림 막기). 결과는 루스 태그 `State.InCombat`(플레이어 `TagOnly` 복제 · 생물 서버 전용) — 새 복제 속성이 없어 넷 측정은 하지 않았다. 순수 판정은 `FGrimCombatMath`, 수치는 `[/Script/Grimoire.GrimCombatSettings]`, 종 덮어쓰기는 `UGrimCreatureSpecies::CombatQuietSeconds` · `CombatClearRadius`(맨드레이크 `Burrow` 의 두 칸을 옮김 — 맨드레이크는 공용 값과 같아 0).
- **쓰는 곳**: 잠 · 밤 건너뛰기 거부(`EGrimSleepResult::InCombat` — 까닭 「가까이에 검은 개(9 m)」 · 「방금 싸웠다 — 조용히 n초 더」를 HUD 알림), 자다가 맞으면 깸, 전투 끝 뒤 1분 HP · 마나 자연 회복 ×1.5(생존 틱 — 마나는 기본 회복의 넘는 몫), 맨드레이크 다시 묻힘(AI 의 둘레 위협 찾기를 컴포넌트로 옮김). 탈것 부르기는 막지 않는다.
- **해석 하나**: Q339 ② 「전투가 끝나면 빨라진다(×1.5 — 싸운 뒤 쉬는 맛)」를 **끝난 뒤 1분 창**으로 만들었다(`PostCombatRecoverySeconds=60`). 「전투 밖이면 늘 ×1.5」로 바꾸려면 그 값을 0 으로.
- **확인**: 빌드 성공 · 자동화 247/247(새 `Grimoire.Combat.Math` · `.Player` · `.Creature`), 2인 `Scripts/Survival/net_check_combat.ps1` PASS 10 · 생물 행동 2인 fail=0 · 생존 2인 그대로 — [QA — 생존](../qa/survival) QA-SUR-060 · 061.
- **함정 — 상대 없는 피해로 깨운 맨드레이크**: 행동 시험은 주인 없는 피해(`ApplyDebugDamage(…, nullptr)`)로 맨드레이크를 깨운다. 「상대 있는 피해만 싸움」으로 바꾸자 깨운 직후가 전투가 아니어서 30초 만에 다시 묻혔다(기대 40초) — 땅에서 끌려 나오는 것(`WakeFromBurrow`)을 싸움의 시작으로 쳐서 예전 시간을 지켰다.
- **함정 — PowerShell 함수가 한 줄을 돌려주면 문자열**: 점검 스크립트의 `Lines` 가 맞는 줄이 하나면 배열이 아니라 문자열을 돌려줘 `$Dog[0]` 이 첫 글자(`[`)가 됐다 — 부르는 쪽을 `@(…)` 로 감싼다.

## 미니맵 · 큰 지도 Q167 ~ Q169 (2026-11-30)

- **무엇을**: 사용자 답 Q167(오른쪽 아래 둥근 미니맵 · 지름 20 % · 가운데 화살표 · 제안대로) · Q168(땅 · 길 · 물은 처음부터 흐린 종이 지도, 이름 · 흥미지점 · 지물은 80 m 안을 지난 곳만, 사람별 세이브) · Q169(실내 · 던전 · 일행은 제안대로, 아이콘 고침 — NPC 연두 사람 · 사냥꾼 빨간 삼각형 · 선공 마법 생물 빨간 원 · 아닌 생물 하늘색 원, 생물 표시는 시험). ① 미니맵(카메라를 따라 돎 · 북쪽 N · 줌 · 아래 띠 구역 · 시각) ② 큰 지도(M — 휠 · 끌기 · 클릭 핀 · 가 본 구역 이름 · 경계 · 범례) ③ 마법탑 안은 층별 평면도(미니맵 · 큰 지도, 층 바꾸기) ④ 가 본 곳 · 핀은 서버가 정하고 플레이어 세이브(`World.Map`), 일행 위치는 서버가 1 초마다. [지도 · 미니맵 구현](../systems/map-minimap).
- **어떻게**: 씬 캡처 대신 **구운 종이 지도 한 장** — `Scripts/UI/bake_world_map.py`(헤드리스 에디터)가 레이아웃을 지형 생성기로 돌려 `ExportParchmentMap`(양피지 · 옅은 음영 · 등고선 · 잉크 길 · 청록 물 · 숲 점)으로 굽는다. 표식 · 탑 층은 `Scripts/UI/make_map_data.py`(언리얼 없음)가 레이아웃 `Landmarks` · `Pois` 와 `tower2_plan.py` 에서 `OpenBeta.json` · `Tower_<층>.png` 를 만든다 — 탑 3판이 오면 이것만 다시 돌린다. 그림은 `.uasset` 이 아니라 `Content/Grimoire/Data/Map` 의 파일을 런타임에 읽어 밉 있는 텍스처로. 그리기는 위젯 블루프린트 · 머티리얼 없이 Slate `NativePaint` — 둥근 지도는 부채꼴 꼭짓점마다 돌린 UV(`MakeCustomVerts`), 아이콘 모양은 프로그램이 만든 64 px 그림을 물들인다. 실내 판정은 맵에 볼륨을 놓지 않고(`L_OpenBeta` 를 안 고침) 평면 자료의 원기둥 층으로. 아이콘은 각 기기가 자기에게 복제된 액터(생물 · NPC · 「지도 표시」 컴포넌트)를 읽기만 한다 — 사냥꾼이 아직 없어 적은 `UGrimMapMarkerComponent`(Kind = Enemy)를 다는 자리만 두고 시험 표식으로 확인.
- **확인**: 자동화 `Grimoire.World.Map.*` 7 · `Grimoire.UI.Map.Shapes`, 2인 `Scripts/QA/net_check_map.ps1`, 화면 `Scripts/QA/shoot_qa.ps1 -Set Map` — [QA — 지도 · 미니맵](../qa/map). 새 미결 Q290 ~ Q294.
- **함정**:
  - 탑 평면(`tower2_plan.py`)의 「+X = 동쪽(정문)」은 평면 안의 이름이고, 배치는 평면 (x, y) 를 월드 (X, Y) 그대로 쓴다 — 월드 X 는 지도의 **북**이다. 층 그림은 위 = 평면 +x 로 그려야 미니맵과 맞는다(문서용 평면도 `tower2_draw_plans.py` 는 +x 를 오른쪽으로 그린다).

## 지도 답 Q290 ~ Q294 (2026-12-01)

- **무엇을**: 미니맵 구현 뒤 나온 미결에 사용자가 답했다 — 「290 끄자 · 291 오픈베타때는 저렇게 하고 나중에 레벨이 좀 완성되고 하면 양피지처럼 다시 그리자 · 292 제안대로 · 293 마법탑만 실내 맵층이 구별되고 작은집, 굴 등은 그냥 다각형 실내만 · 294 제안대로」. ① 야생 마법 생물 표시 끔(`bShowWildCreatures=False` — ini · C++ 기본값, 자동화가 지킴), 탐지 마법 · 길들인 생물 감각 때만 보이게는 그 기능이 생길 때 ② 오픈 베타는 구운 종이 지도, 레벨이 완성되면 손그림 양피지로 다시(같은 그림 자리라 코드 그대로) ③ 핀 공유 그대로 ④ 층 지도는 마법탑만, 작은 집 · 굴은 `Interiors` 다각형 「실내」 표시만(첫 건물이 생길 때 판정 코드) ⑤ 사냥꾼 표시 범위 그대로. [지도 · 미니맵](../spec/map) · [지도 · 미니맵 구현](../systems/map-minimap).
- **확인**: 자동화 `Grimoire.World.Map.*` · `Grimoire.UI.Map.Shapes`(새 검사 — 생물 표시 기본 끔), 화면 QA-MAP-022 — [QA — 지도 · 미니맵](../qa/map).

## 최적화 패스 — 복제 객체 · 드로 콜 (2026-11-30)

- **무엇을**: 통합(`b97e3151`) 뒤 예산 여유가 가장 작던 둘 — 복제 객체 293 / 300 · 드로 콜(언덕 1,797 · 탑 문 앞 1,658) / 2,000. 마법탑 세션이 탑 둘레를 더 꾸미기 전에 여유를 만든다. 동작 · 아트는 바꾸지 않았다. 브랜치 `claude/perf-pass-170094`.
- **어떻게 — 먼저 잰다**: `Grim.Perf.Net` 에 연결 채널 수(`net_channels`)와 서버 복제 목록 클래스별 줄(`GrimPerfNetClass|`)을 더했고, 드로 콜은 `Scripts/Perf/drawcall_audit.py`(자리별 · 메시별 어림)로 봤다. 예전 동작을 명령줄로 켜는 `measure.ps1 -ExtraArgs "-dpcvars=…"` 로 같은 바이너리 전후.
- **복제 객체**: 목록 275 개 중 205 개가 맵에 놓인 원소 사물이었다. `DORM_DormantAll` 은 클라이언트에게 한 번 관련돼야 휴면 목록으로 빠져, 멀리 있는 것은 늘 「활성」이다 → 맵에 놓인 것은 BeginPlay 에서 `DORM_Initial`(`AGrimElementalObject`, 콘솔 `Grim.Net.StartupDormancy`). 처음 상태 · 모든 변경은 이미 바꾸기 전에 `FlushNetDormancy` 하는 길이 있어(`HandlePreStateChange` · 줍기 · 날림 · 세이브) 그대로 `DormantAll` 로 돌아가 복제된다. 275 ~ 290 → 80 ~ 95, 근처 복제 · 대역폭 그대로. 2인 점검 `net_check_startup_dormancy.ps1`.
- **드로 콜**: ① 탑 실내 팩 소품(EnchantedPotionRoom — 나나이트 아님 · 그림 거리 없음 · 그림자)이 560 m 밖 언덕에서도 ② 공사 중 표시 · 작은 POI 그레이박스가 수 km 까지 그려졌다 → `apply_draw_distances.py`(실내 80 m · 작은 그레이박스 250 m, 규칙 27). 앞마당(30 ~ 60 m)은 그림 거리로 못 줄여 `nanite_pack_props.py` — 쓰는 팩 메시 48 · 재질 28 을 `Tower2/PackNanite` 로 복사해 나나이트(팩 파일은 안 고침, 규칙 1). **맵 적용은 마법탑 갈래**(같은 외부 액터를 그 갈래가 고치는 중이라 — 이 갈래는 새 에셋 · 스크립트만 커밋).
- **덤**: 반응 소품이 다시 스트리밍될 때 뜨던 `GrimElementalObject.cpp` 델리게이트 이중 바인딩 ensure → `AddUniqueDynamic`. `Grim.Meadow Go … All`(둘 다 옮기기).
- **확인**: 조용한 PC(메인이 다른 세션을 멈추고, 측정마다 직전 다른 언리얼 · 빌드 0 확인) — [성능 「측정 기록」](../systems/performance) · [QA — 성능](../qa/perf) QA-PRF-008 · 011 ~ 013. 새 미결 Q305 ~ Q309. 자동화 227/227 · `run_all` 의 튜토리얼 · 저장 · 접속 · 오픈 베타 등 PASS. 생물 2인은 혼자 다시 돌려 PASS. 이때 **길들이기 · 보관함 2인 FAIL** 을 「기존 문제」로 넘겼는데 원인을 잘못 짚었다 — 게임이 아니라 점검 스크립트의 시계 · 자리였다(12-01, 아래 [2인 점검 흔들림 — 파크툼](#_2인-점검-흔들림-—-파크툼-빗나감-·-서버-조준-바꿈-2026-12-01)).
- **함정**:
  - 빌드 뒤 **첫 렌더 측정은 버린다** — 셰이더 예열로 바깥 자리 렌더 스레드가 8.7 ~ 10.7 ms 로 부풀었다(다시 재니 5.8 ~ 7.0).
  - 마켓 팩 재질은 「나나이트에서 씀(`used_with_nanite`)」 표시가 없다 — 메시만 나나이트로 복사하면 `-game` 에서 기본 재질이 된다. 재질도 복사해 표시를 켠다.
  - 맵을 읽기 전에 정해지는 콘솔 변수는 `-ExecCmds` 로는 늦다 → `-dpcvars=이름=값`.
  - 2인 점검 스크립트는 `-forcelogflush` 를 꼭 — 프로세스를 강제로 끄면 버퍼에 남은 로그가 사라져 판정이 모두 FAIL 이 된다.
  - 마법탑 세션의 `tower2_apply.py` 가 방을 다시 놓으면 나나이트 복사본 · 그림 거리가 사라진다 → 탑 파이프라인 끝에 늘 두 스크립트(나나이트 → 그림 거리 순).
## 생물 행동 — 맨드레이크 · 세이렌 · 검은 개 (Q203 · Q210 · Q211, 2026-11-30)

- **무엇을**: 사용자 답대로 세 종의 고유 행동 — 맨드레이크(축축한 흙에 잎 다발만 내놓고 묻힘 → 공격받으면 튀어나와 비명 4 m · 2초 기절 → 도망 → 30초 조용하면 다시 묻힘, 비 온 뒤 많이, 손재주 적성 · 약재), 어인 세이렌(말 없음 — 노래 · 울음만, 물 밖에서 0.8 m 떠서 꼬리를 물결치며 공중 유영, 홀림 노래 → 이끌림, 경고 울음, 길들이면 어느 거점에서나 방범), 검은 개(켜진 돌 등잔 9 m 안의 상대에게 들어가지 않고 빛 가장자리에서 서성임). 문서 [생물 행동](../spec/creature-behaviors) · [팰월드 수상 팰 조사](../spec/palworld-water-pals).
- **어떻게**:
  - 순서: 문서 · 조사 · 설계를 먼저 하고, 통합 갈래가 main 에 오른 뒤(생물 메시 · `CustomMesh` · 자동 줍기) `git merge main` 하고 코드를 시작했다.
  - 팰월드 조사는 하위 에이전트가 위키 · 스팀 토론 · 공략을 직접 열어 출처를 모았다 — 위키에는 「땅 위 이동」이 거의 없어 공중 유영은 플레이어 증언이 근거다. 노래 군중 제어는 팰월드에 없다(우리 고유).
  - 새 행동은 **종 정의의 묶음 필드**(`Burrow` · `Hover` · `Song` · `Watch` · `WorkTags` · `DryCapScale`)와 **AI 상태 다섯**(`Buried` · `Emerging` · `Stunned` · `Sing` · `Wary`)으로. 판단은 여전히 순수 함수 `GrimCreatureMath::Decide` — 자동화 테스트로 우선순위를 본다.
  - 복제를 늘리지 않으려고 겉모습(묻힌 깊이 · 튀어나옴 · 떠오르내림 · 꼬리 물결 · 소리 고리 · 소리)은 이미 복제되는 AI 상태가 바뀔 때 각 기기가 낸다. 새 복제 값은 울음 수(uint8) 하나.
  - 이끌림의 「끌려감」은 서버가 밀지 않고 **소유 기기가 이동 입력을 더한다**(이동 예측 그대로 — 서버 보정으로 끊기지 않게). 효과 원인(소스 오브젝트) = 노래한 세이렌.
  - 맵(`L_OpenBeta`)은 마법탑 세션 몫이라 고치지 않고, **런타임 서식 구역 표**(`CreatureHabitats.csv`)를 서버가 맵 시작에 읽어 서식 구역을 스폰한다. 자리는 성능 측정 자리에서 110 m 넘게.
  - 소리는 파이썬 `wave` 로 합성(`make_creature_sounds.py`) — 저장소에 소리 에셋이 하나도 없던 상태.
- **어디에**: `Source/Grimoire/Creatures/GrimCreatureBehavior.cpp` · `GrimCreatureEffects.*` · `GrimCreatureSoundRing.*` · `GrimCreatureAIController.cpp`(`ThinkBehavior` · `ThinkGuard`) · `GrimEcosystemSubsystem.cpp`(런타임 서식 구역 · 비 온 뒤), 데이터 `Scripts/Creatures/make_creature_species.py`(맨드레이크 · 세이렌) · `Content/Grimoire/Data/CreatureHabitats.csv` · `Items.csv`, 확인 `Scripts/Creatures/shoot_creature_behavior.ps1`, 테스트 `Grimoire.Creatures.Behavior.*`.
- **함정**: `AGrimCreature` 는 틱이 꺼져 있었다(`bCanEverTick = false`) — `SetActorTickEnabled` 가 아무 일도 안 한다. 틱을 쓸 수 있게 하되 시작은 꺼 두고 필요한 종만 켠다. `UGameplayEffect::GEComponents` 는 protected 라 GE 생성자 안에서만 더한다(밖의 도우미 함수 불가). 길들인 명령은 `Wait`(「Stay」 아님).
- **함정 — 기본 도형 색**: 이 엔진 빌드에서 `/Engine/BasicShapes/*` 메시의 슬롯 재질이 `DefaultMaterial`(색 파라미터 없음)로 풀려, 기본 도형 몸(세이렌) · 소리 고리가 회색으로 나왔다 — 다이내믹 재질을 `BasicShapeMaterial` 에서 직접 만든다.
- **함정 — 테스트에서 여러 번 틱**: `FTimerManager` 는 엔진 프레임(`GFrameCounter`)마다 한 번만 돈다. 테스트가 한 프레임 안에서 `World->Tick` 을 여러 번 부르면 AI 판단 · 노래 타이머가 멈춘다 → 틱마다 `++GFrameCounter`. 런타임에 스폰한 `AStaticMeshActor` 는 Static 이라 메시를 못 바꾼다(바닥 판) → `SetMobility(Movable)` 먼저.
- **함정 — 2인 점검 시계**: 클라이언트의 `Grim.At` 은 접속 시점에 따라 서버와 몇 초씩 어긋난다(12초 늦게 띄워도 같은 숫자에 맞지 않음) — 짧은 상태(기절 2초 · 이끌림 3초)는 클라이언트가 1초마다 덤프해 잡는다.
- **함정 — 촬영 장면**: 화남 기억은 12초(`ProvokedMemorySeconds`)라 한 번 화나게 한 개는 다음 장면에서 가만히 선다 — 장면마다 다시 화나게 한다. 등잔 끄기는 테스트와 같은 아침 처리(`Grim.Meadow Dawn`)로.
- **확인**(12-01): 빌드 성공. 자동화 233/233. 2인 `net_check_behavior.ps1` `NETCHECK_RESULT fail=0`. 확인 맵 그림 6장 ([QA — 생물](../qa/creatures) QA-CRE-054 ~ 056). 렌더 측정 `creature-behavior-r1` — 7자리 모두 예산 안, `integ-1130` 과 오차 안([QA — 성능](../qa/perf)).

## 생물 행동 답 Q300 ~ Q304 — 혼란 · 전투 끝 · 거점 방범 (2026-12-01)

- **무엇을**: 사용자 답대로 — 맨드레이크 비명은 생물 · 마법사 모두 기절(Q300, 동작 그대로 · 문서에 범위), **전투가 끝났다고 본 뒤 30초**면 다시 묻힘(Q301 — 「전투 끝」 정의는 새 미결 Q312 로 제안 · 구현), 세이렌 노래는 이끌림 대신 **혼란**(머리 감싸기 · 웅웅거림 + 먹먹한 소리 · 비틀거림, Q302), 세이렌 자리 그대로(Q303), 방범은 **거점 안**의 적대 마법 생물 · 침입자와 **거점 안에서 주인을 때린 상대**(Q304).
- **어떻게**:
  - 전투 끝(Q312 제안): 생물이 맞거나 공격을 발동하면 서버가 `LastCombatTime` 을 적고, 판단마다 「10초 조용 + 12 m 안에 화나게 한 이 · 플레이어 · 적대 생물 없음」(`GrimCreatureMath::IsCombatOver`)이 처음 참이 된 때부터 30초. 수치는 종 데이터 `Burrow.CombatQuietSeconds` · `CombatClearRadius`.
  - 혼란: GE `UGrimCreatureConfuseEffect`(`Status.Confused` · 걸음 ×0.6 · 3초 · 젖으면 ×1.5 — 이끌림의 시간 규칙을 `CalcSoundSeconds` 로 그대로). 겉모습 · 소리 · 입력은 새 각 기기 서브시스템 `UGrimCreatureStatusFXSubsystem` — 모두에게 보이는 몸 숙임 · 흔들림 · 머리 위 점(태그는 Mixed 복제로 모두가 받는다), 걸린 본인만 먹먹함(런타임 `USoundMix` 저역 통과) · 웅웅거림 · 비틀거림 입력.
  - 비틀거림이 서버 권위 · 이동 예측과 어긋나지 않게: 서버가 정한 **씨드를 효과 레벨**에 싣고, 걸린 본인 기기가 「씨드 + 효과의 서버 시작 시각부터 경과」로 `CalcStaggerInput` 을 계산해 이동 입력으로 더한다 — 소유 기기 입력이라 이동 예측이 서버로 보내 같은 결과(이끌림 때 쓴 방식). 새 복제 값은 없다.
  - 방범 지키는 곳 = 집이 거점 안이면 거점 영역(`AGrimBaseCore::IsInside` — `BaseRadius`), 아니면 집 둘레 15 m. 침입자 = 야생 적대 생물 + `Faction.Intruder` 를 단 폰(나중의 약탈자 NPC 자리). 주인 피격은 `UGrimTamerComponent` 가 PlayerState ASC 체력 변화에서 원인을 10초 기억(플레이어가 때린 것은 빼고) — 맞은 자리가 지키는 곳 안이면 그 상대를 먼저.
  - 임시: 머리 감싸기(애니메이션 대신 몸 숙임 · 흔들림 + 점), 웅웅거림(합성음 `S_Creature_ConfuseHum`). 촬영 · 점검용 디버그 `Grim.Creature.Act Tame`.
- **어디에**: `Source/Grimoire/Creatures/GrimCreatureStatusFX.*`(새) · `GrimCreatureEffects.*` · `GrimCreatureBehavior.cpp` · `GrimCreatureAIController.cpp`(`ThinkGuard` · `FindNearestThreatDistance`) · `GrimTamerComponent.*`(`GetRecentAttacker`) · `GrimCreatureMath.*`, 데이터 `make_creature_species.py`(`GRIM_CREATURE_ONLY` 로 두 종만 다시 저장) · `make_creature_sounds.py`(있는 소리는 건너뜀) · ini `Behavior.Confuse*`, 문서 [생물 행동](../spec/creature-behaviors) · [생물 설계 「혼란」](../systems/creatures) · [QA — 생물](../qa/creatures) QA-CRE-060 ~ 063 · [결정 기록](../spec/decisions) Q300 ~ Q312.
- **함정 — SetByCaller 는 복제되지 않는다**: 처음에 비틀거림 씨드 · 세기를 효과의 SetByCaller 에 실었더니 클라이언트가 0 을 읽었다(`FGameplayEffectSpec` 의 SetByCaller 는 `TMap` — 속성 복제가 안 된다). 길이 · 걸음 배율처럼 서버가 계산해 결과(길이 · 속성)로 복제되는 값만 SetByCaller 에 두고, 클라이언트가 직접 읽어야 하는 씨드는 효과 **레벨**(복제되는 float)에, 세기 · 주기는 공통 ini 로 옮겼다.
- **함정 — 셸 히어독의 역슬래시**: 이 머신의 Bash 도구는 따옴표 친 히어독 안의 `\\` 도 `\` 로 바꾼다 — 경로 · 정규식이 든 파이썬 패치는 Write 도구로 파일을 만들어 돌린다.
- **함정 — 촬영**: `BugItGo`(플레이어 자리 · 방향 되돌리기)는 유령(날기) 모드로 바꾼다 — 바로 `Walk`. `Grim.At` 시각은 게임 시각과 조금 어긋나 「노래 시작 + 3.3초」에 찍으면 혼란이 아직 없을 수 있다(0.8초 여유). 경계 종 세이렌은 7 m 밖에 두면 물러나 노래 반경 10 m 를 벗어난다(5 m 에 놓는다). 비틀거림은 몸을 500°/s 로 돌려 찍을 때 방향을 정할 수 없다 — 비스듬히 위에서 찍는다.
- **함정 — 시험 속 AI 배회(12-01 통합 검증에서 발견)**: 자동화 시험 월드의 야생 생물은 AI 가 그대로 돌아 몇 초 안에 무작위 목표로 걷는다 — `Behavior.Siren` 이 가끔(약 1/5) 「걸림 0」으로 실패했다. 처음엔 검은 개만 붙잡아 두었는데 그래도 1/5 — 노래한 **세이렌 자신**이 뜨는 높이를 기다리는 3초 동안 배회해 10 m 밖으로 갔다. 「누구를 노리나」만 보는 시험은 대상 · 노래하는 쪽 모두 `FBehaviorWorld::Freeze`(AI 떼기 · 멈춤)로 붙잡고, 실패 글에 거리를 넣었다. 확인: 전체 연속 5회 235/235 · 행동만 10회 8/8.
- **확인**(12-01): 빌드 성공. 자동화 235/235(새 `Confuse` · `GuardBase`). 2인 `net_check_behavior.ps1` `NETCHECK_RESULT fail=0`(같은 씨드 · 서버 끝 자리 = 클라이언트 예측 1 cm · 보정 0). 확인 맵 그림 여덟 장(새 [혼란](/qa/behavior-siren-confused.jpg) · [방범](/qa/behavior-siren-guard.jpg)). 새 복제 값이 없어 네트워크 측정은 하지 않았다.

## 길들이기 2인 점검 흔들림 — 탄 채 시전 표적 (2026-12-01)

- **무엇을**: `net_check_taming.ps1` 이 켈피를 타고 간 끝이 맵 가장자리일 때(실행마다 켈피 자리가 다르다) 66초 단계의 표적 재칼로프를 못 놓아 「탄 채 플라미스」가 대상을 못 찾던 흔들림. 게임 규칙은 그대로, 점검 쪽만 고쳤다.
- **어떻게**: 디버그 명령 `Grim.Taming.SpawnNearClient` 가 시선 앞 → 좌우 45° · 90° · 135° → 뒤, 그다음 거리 0.6배로 바닥이 있고 폰에서 보이는 첫 자리를 쓴다(보이는 자리가 없으면 바닥만 있는 첫 자리). 로그에 고른 각도 · 보임 · 자리를 남긴다. 스크립트는 포트가 쓰이고 있으면 빈 포트로 옮기고, 서버 로그에 `Join succeeded` 가 없으면 실패로 센다.
- **어디에**: `Source/Grimoire/Creatures/GrimTamingDebug.cpp`(`SpawnNearClientCommand`) · `Scripts/Creatures/net_check_taming.ps1`, [QA — 생물](../qa/creatures) QA-CRE-011.
- **함정 — 같은 포트**: 다른 세션이 같은 점검을 같은 기본 포트로 돌리면 내 클라이언트가 **그쪽 서버**(다른 워크트리 바이너리)에 붙어 `NetChecksumMismatch`(`Default__GrimCreature`)로 끊기고, 내 서버 로그에는 접속이 아예 없다.
- **확인**: 세 번 모두 탄 채 시전 성공(두 번은 앞이 맵 밖이라 −90° 쪽). 세 번 연속 PASS 는 아직 — 남은 실패는 서버 파크툼 조준 바꿈(최적화 세션이 조사 중) · 덤프 순간 복제 늦음이다.

## 2인 점검 흔들림 — 파크툼 빗나감 · 서버 조준 바꿈 (2026-12-01)

- **무엇을**: 최적화 갈래에서 길들이기 · 보관함 2인 점검이 「파크툼이 재칼로프를 빗나감」으로 FAIL — 메인이 이 갈래 탓인지 좁히라고 했다. 최적화 변경이 없는 생물 행동 갈래에서도 같은 빗나감(`[Server] … 클라이언트 조준이 어긋나 서버 조준으로 바꾼다`)이 나와, 서버가 왜 클라이언트 조준을 거부하는지로 방향을 바꿨다. 브랜치 `claude/perf-pass-170094`.
- **어떻게 — 로그로 좁힘**: 실행마다 클라이언트의 `조준=` · `가짜 볼트 발사` 줄과 서버의 `계약` · `어긋나` 줄을 나란히 뽑았다(main 바이너리 실행 6 · 이 갈래 실행 20 여). 이 갈래 DLL 은 전날 밤 실패 · 다음 날 아침 PASS 가 **같은 빌드**였다 — 코드 차이가 아니다.
- **원인 셋(모두 점검 스크립트)**:
  1. **고정 시계**(BUG-007): `net_check_taming.ps1` 은 클라이언트 명령을 「클라이언트 시작 + n 초」로 세고 서버보다 약 10초 늦다고 가정했다 — 기계가 바쁘면 클라이언트 시전이 서버의 「앞에 두기」보다 5 ~ 8초 늦어 재칼로프가 30 m 달아난 뒤 쏜다(서버 `대상=None`). → 보관함처럼 `Grim.Taming.AfterJoin`(두 플레이어가 모인 때부터) 기준으로.
  2. **사거리 경주**: 시계를 맞추니 플라미스가 의도대로 맞아, 불붙은 재칼로프가 2 ~ 3초 사이 15 ~ 20 m 달아나 파크툼 사거리 밖(보관함도 같은 경주 — 14.5 m 에서 빗나감). 클라이언트의 `AfterJoin` 시각은 서버보다 0.5 ~ 0.8초 늦다 → 클라이언트가 쏘기 직전(겨누는 0.6초 안)에 서버가 다시 앞에 둔다(길들이기 19.4초 · 보관함 6.9초).
  3. **맵 가장자리**: 재칼로프를 쫓은 쪽으로 켈피를 놓고 타고 달리면 샌드박스 가장자리(Y ≈ 5,040)에서 클라이언트 켈피만 떨어져, 탄 채 플라미스가 땅 밑 157 m 에서 나간다 → 서버가 시선 시작 오차(800 cm)로 **정당하게** 거부. 켈피를 클라이언트 **뒤**(`SpawnNearClient Kelpie -700` — 쫓아온 방향의 반대 = 안쪽, 보이는 자리)에 두어 안쪽으로 달린다. 맵 가운데(호스트 앞)에 두는 안은 가운데 소품이 화살을 막아 버렸다.
- **서버 조준 검증 — 정당한 거부 셋**: main 의 Ember(옛 시계로 놓이기 전에 쏨 · 사거리 밖) · 30 m 밖 파크툼 · 땅 밑 157 m 탄 채 Ember — `IsClientAimPlausible` 이 할 일을 한 것. 휴면(`DORM_Initial`)은 원소 사물만 바꾸고 조준 검증은 폰 위치 · 시선만 본다 — 관계없다.
- **게임 버그 — 홱 돌아 바로 쏘기**: 조용한 PC 에서도 켈피(클라이언트 뒤)로 150 ~ 160° 돌아 쏜 파크툼 아쿠아가 「각 60° 밖」으로 거부됐다. 서 있는 원격 클라이언트의 시선(컨트롤 회전)은 캐릭터 이동 갱신(`ServerMove`, 비신뢰 · 폰 채널)으로만 서버에 가서, 돌자마자 쏘면 서버가 아직 옛 시선을 본다 — 실제 플레이어도 겪을 수 있다. 고침(서버 권위 그대로, 기준 800 cm · 60° · 사거리 + 300 은 안 넓힘):
  1. 시전 직전 클라이언트가 지금 시선을 `UGrimAbilitySystemComponent::Server_SyncAimView`(신뢰 RPC — TargetData 와 같은 플레이어 스테이트 채널이라 먼저 도착)로 보내 서버 컨트롤 회전을 맞춘다. 컨트롤 회전은 원래 클라이언트가 정하는 값(`ServerMove` 가 그대로 싣는다)이라 새로 믿는 것은 없다.
  2. 그것만으로는 거부가 남았다(126°) — 먼저 보낸 이동 갱신이 늦게 와 컨트롤 회전을 옛 값으로 되돌렸다. → 받은 시선 · 시각을 ASC 에 두고, 방향 검사가 「지금 서버 시선」에 걸리면 **1초 안의 보낸 시선**으로 한 번 더 본다.
  - 확인: 같은 바이너리에서 `Grim.Taming.CastAimSeconds=0`(돌자마자 쏘기)로 예전 동작(`Grim.Magic.SyncAimView=0`) 거부 2/2(154° · 157°) → 수정 0/2 · 길들이기 PASS. 거부 경고 줄에 걸린 검사 · 값(`시선시작오차` · `조준점거리` · `각` · 서버 · 클라이언트 · 보낸 시선 yaw)을 남긴다. [QA — 마법](../qa/magic) QA-MAG-066, [마법 설계](../systems/magic).
- **점검 쪽 마저**: 달아나는 재칼로프를 맞히는 것은 실제로도 빗나갈 수 있는 일이라 점검에서 없앤다 — 디버그 `Grim.Taming.Hold <종> [초] [지연] [Client|Host]`(이동만 끔, AI 판단 그대로)로 시전 직전 표적을 묶는다(길들이기 19.5초 · 보관함 5.1 · 9.1초). `net_check_creatures.ps1` 도 고정 시계(클라이언트 = 서버 − 12초)라 클라이언트 덤프가 서버 피해보다 먼저 찍혔다 → `AfterJoin` 기준, 클라이언트 덤프는 0.5초 뒤.
- **어디에**: `Source/Grimoire/Core/GrimAbilitySystemComponent.*`(`Server_SyncAimView` · `GetRecentSyncedAimView`) · `Magic/GrimSpellAbility.cpp`(보내기 · 검증 · 거부 경고) · `Creatures/GrimTamingDebug.cpp`(`Grim.Taming.Hold` · `Grim.Taming.CastAimSeconds`), `Scripts/Creatures/net_check_taming.ps1`(`-ExtraArgs` · `서버 조준 바꿈 N` 참고 줄) · `net_check_storage.ps1` · `net_check_creatures.ps1`. 디버그 명령 `Grim.Taming.SpawnNearClient` 의 맵 밖 대체 자리 · 포트 · `Join succeeded` 확인은 생물 행동 갈래 `639bfc92` 를 가져왔다(위 절). [QA — 생물](../qa/creatures) QA-CRE-011 · 024, [QA 버그](../qa/bugs) BUG-007.
- **확인**: 빌드 성공 · 자동화 227/227. 조용한 PC(12-01 12:13 ~ 12:32, 매 회차 직전 · 도중 · 직후 다른 워크트리 언리얼 · 빌드 0 — 도중에 다른 세션 언리얼이 뜬 회차는 버리고 다시)에서 길들이기 · 보관함 · 생물 2인 각 2/2 PASS, 여섯 번 모두 서버 조준 바꿈 0. `measure.ps1 -Only Net`(`pp-quiet-net-1201b`) 복제 객체 80 ~ 98 · 연결 채널 48 ~ 66 · 대역폭 ≤ 5.5 kB/s · 서버 월드 틱 0.75 ~ 0.98 ms — 예산 안. [QA — 생물](../qa/creatures) QA-CRE-004 · 011 · 024, [QA — 마법](../qa/magic) QA-MAG-066.
- **함정**:
  - 2인 점검에서 클라이언트가 「겨누고 쏘기」까지 걸리는 시간(접속 시각 차 0.5 ~ 0.8초 + 겨눔 0.6초 + 화살 비행)이 달아나는 생물에게는 길다 — 서버가 앞에 두는 명령은 클라이언트 시전과 같은 초에 둔다.
  - 다른 세션의 언리얼이 셋 이상 돌면 빌드 뒤 첫 실행이 115초 안에 맵에 못 들어가거나(`Building Assets For WindowsEditor` 에서 끝남) 클라이언트가 `ConnectionTimeout` 으로 끊긴다 — 스크립트가 아니라 부하, 조용한 시간에 다시.

## 마법탑 건축 조사 · 다시 세우기 계획 (2026-12-01, Q320~Q329)

- **무엇을**: 사용자 판정 「마탑은 좀 심각함」(돌 틈 빛 샘 · 칼로 벤 듯한 절단면 · 까닭 없는 다리 · 지지대 · 「건축에 너무 무지하다」) → 구현 전에 실제 건축을 조사하고 계획을 세웠다. [마법탑 건축 계획](../art/tower-architecture): 진단 셋(① 바깥벽이 곧은 상자 돌을 원 둘레에 늘어놓은 것이라 V 틈 · 꿰뚫린 줄눈, 숨긴 막이 띠가 창 옆 30 ~ 80 cm 에서 빠져 빛이 샘 ② 모든 돌에 같은 무작위 · 평면 귀퉁이 깨기 · 40° 하드 엣지 · 64 개 등간격 받침돌 ③ 볼트 없는 둥근 탑에 통돌 버팀벽, 높이 : 지름 ≈ 2 의 층층 케이크), 석조 · 탑 구조 · 실제 예 · 게임 제작 방식 조사(출처 링크), 콘셉트 요소별 남김 / 다시 해석 / 뺌, 제안(넓은 기단 + 지름 22 m 몸 · 꼭대기 약 90 m, 「곶 위의 마법 등대」, 밑동 비탈 + 박차, 쓰는 방 앞만 발코니), 제작 방식(이어진 셸 + 손 닿는 띠 돌 메시 + 위 타일 재질 변위 + 테돌 키트 + 풍화 마스크), 단계 · 작업량(약 9 ~ 15 세션 일).
- **어떻게**: 마법탑 세션의 「벽돌 점검」(키트 읽기만)과 이 세션의 키트 코드 읽기(`kit_common.ashlar_ring` · `stone_block` · `_chip`, `kit_tower2.backing` · `buttresses`, `tower2_plan`) · 스샷 22장(`Saved/Gallery/tower-1201`) · 웹 조사. 도해 일곱 장은 `docs/public/art/tower-architecture/make_figures.py` 가 SVG 를 글자로 쓴다(matplotlib 없음, 진단 모음만 Pillow). 다른 게임 스샷 · 실제 건물 사진은 올리지 않고 링크만(Q328).
- **어디에**: `docs/art/tower-architecture.md` · `docs/public/art/tower-architecture/` · [결정 · 미결](../spec/decisions) Q320 ~ Q329. 메시 · 맵은 고치지 않았다(마법탑 세션이 승인 뒤 구현).
- **함정**: 호그와트 레거시가 알닉 · 더럼 · 옥스퍼드를 참고했다는 말은 영화 촬영지 이야기다 — 게임 쪽 공식 출처는 찾지 못했다. 나나이트 테셀레이션은 5.6 문서까지 「실험」이라 5.8 에서 쓸지 구현 때 확인한다.

## 마법탑 리디자인 원화 1판 (2026-12-01, Q343~Q345)

- **무엇을**: 사용자 「마법탑 새롭게 리디자인 · 너무 현실적인 건축물로만 가는 것 같아서 · 판타지적 요소를 좀 섞어줘 · 1층 와우 포인트」 → 외관 네 안(A 빛고리 등대탑 · B 나선 회랑 탑 · C 수정 심장 탑 · D 공중 정원 성채)과 안마다 1층 대홀 원화. 사용자가 좋아한 여섯 가지(큰 아치 창 · 여섯 속성 마법진 · 뚫린 나선 계단 · 혼천의 · 빛기둥 · 테라스)를 모두에 넣었다. [건축 조사](../art/tower-architecture) Q320~Q329 는 보류(원리는 유지).
- **어떻게**: `art/tower-redesign/make_prompts.py`(안 정의 `OPTIONS` → 프롬프트) → `run_batch.sh` 4개 동시(GPT 이미지) → `publish.py`(사이트 JPG · 기존 콘셉트와 나란히 보드). 사용자 무드 그림 다섯 장은 GPT 에 넣지 않고 읽은 요소만 말로 풀었다. 참고 그림은 옷 기준 하나뿐(기존 탑 콘셉트도 넣지 않아 옛 탑을 베끼지 않게).
- **어디에**: `docs/art/tower-redesign.md` · `docs/public/art/tower-redesign/` · `art/tower-redesign/`(원본 PNG · 무드 그림은 gitignore) · [결정 · 미결](../spec/decisions) Q343 ~ Q345 · QA-LVL-102 ~ 105(합칠 때 아트 톤 갈래의 081~088 과 겹쳐 새 번호).
- **함정**: GPT 는 실내를 보여 주려고 바깥벽을 열어 단면 그림을 만든다(A 몸 앞면 · D 탑 앞면) — 외관 원화를 구현 근거로 쓸 때 벽이 닫힌 모양으로 다시 읽어야 한다(Q345). 동시 4개 중 하나(hall-b)가 25분 걸리고 스크립트가 세션 그림으로 바꿔 넣었다 — 눈으로 대조해 맞았다.

## 마법탑 리디자인 2판 — A 다듬기 · 구조도 (2026-12-01, Q344 · Q346 · Q347)

- **무엇을**: 사용자가 A(빛고리 등대탑)를 골랐다 — 「창은 바다만 보이게 하지마」 · 「공중 섬은 지금은 추가 안하고 싶어」 · 「벽 돌틈 사이에서 보이는게 문제」 · 「1층 구성을 바꾸는 것은 구조도를 보고 결정하고 싶어」. → 원화 셋(같은 구도 · 땅 쪽 해 질 녘 · 대홀)과 구조도(단면 · 층별 평면, 안 1 끝까지 뚫린 우물 · 안 2 기단까지만)를 만들었다.
- **어떻게**:
  - 원화: `make_prompts.py` 의 `V2` 에 1판 A 그림(우리 그림)을 참고로 넣어 외형을 지켰다. 벽 닫기 · 줄눈 빛 없음 · 닫힌 고리 · 창 풍경 방향(지형 문서의 남 바다 · 서 들판 · 북 계곡)을 말로 적었다.
  - 구조도: `make_structure.py`(순수 SVG)가 같은 외형 치수(건축 조사 A 안)에 두 안의 방 배치를 그리고 면적 표를 낸다.
  - 몸 벽 아래 받침은 안 1 이 기둥 · 아치 고리, 안 2 가 대홀 벽이다.
- **어디에**: `docs/art/tower-redesign.md` 「2판」 · `docs/public/art/tower-redesign/`(`ext-a2*` · `hall-a2` · `board-a2` · `struct-*.svg`) · `art/tower-redesign/` · Q346 · Q347 · QA-LVL-106 ~ 109.
- **함정**:
  - GPT 가 참고 그림의 나선 띠 고리를 한 장(`ext-a2`)에 다시 그렸다. 「닫힌 평평한 고리」라고 써도 참고 그림이 이긴다. 구현 근거는 땅 쪽 그림 · 대홀 쪽이다.
  - 땅 쪽 그림은 정문 양옆에도 큰 아치 창을 그렸다. 구조도(큰 창은 남서쪽 셋)와 다르니 실내 원화 때 맞춘다.
  - Edge 헤드리스 스크린샷은 이 머신에서 그림을 남기지 않았다. SVG 검수는 viewBox 를 잘라 낸 사본을 브라우저 창으로 봤다.

## 마법탑 리디자인 3판 — 기숙사 안 · 1층 침실 뺌 (2026-12-01, Q344 · Q347 답, Q346 · Q348 · Q349)

- **무엇을**:
  - 사용자 「1안으로, 346 개인룸이 아닌 기숙사처럼 여럿이 쓰는 방이면 어떰? 347 좋아」 → 안 1 구조에서 견습생 방 여덟 대신 몸 19 m(대홀 층 바로 위)에 기숙사 둘 × 침대 4(최대 동시 접속 8 = Q11)를 그렸다.
  - 이어서 사용자 「1층에 견습생 침실 빼줘. 그게 개뜬금없이 들어가있음」 → 대홀 층(지하 · 1층 · 중이층)에서 잠자리를 모두 뺐다. 처음 잡았던 「중이층 기숙사」 안도 이 지시에 걸려 19 m 로 올렸다.
  - 중이층 빈 자리는 상점 자리 · 고치기 자리(Q239 후보)로 제안했다.
  - 층 확대 평면(침대 · 개인 상자 · 창가 선반 · 칸막이 · 커튼 · 첫 스폰 번호), 층 옮김(14 m 견습생 거실 · 34 m 공부방 · 기록실 · 39 m 빈 층)을 그렸다.
  - 단면에 떠오르는 원판(Q347)을 그렸다.
  - 개인 방 안(1-가)과 나란히 놓았다.
- **어떻게**: `make_structure.py` 에 `OPT1B`(`OPT1` 복사 후 14 · 19 · 34 · 39 · 44 m 만 바꿈) · `dorm_floor()` · `draw_section_dorm()` 을 더했다. 중이층 방 안쪽 벽을 13.7 m 로 물려 기둥 고리 사이에 대홀을 내려다보는 회랑 길을 냈다(1-가 · 1-나 공통).
- **어디에**: `docs/art/tower-redesign.md` 「3판」 · `docs/public/art/tower-redesign/struct-section-dorm.svg` · `struct-plans-1b.svg` · `struct-plans-1.svg`(중이층 침실 뺌) · Q348 · Q349 · QA-LVL-111 ~ 114.
- **함정**:
  - 첫 스폰 태그가 `TowerRoom1 ~ 8` → `TowerDorm1 ~ 8` 로, 튜토리얼 침대(`Tut_Bed_0` · `1`)가 1층 → 19 m 기숙사로 바뀐다. 그러면 다음을 함께 고쳐야 한다(이번에는 문서 · 그림만 바꿨다):
    - `tower2_plan.ROOMS` · `GAMEPLAY`
    - 배치 스크립트
    - 튜토리얼 퀘스트 표(잠 단계 위치)
    - 오픈 베타 점검(`run_all -Only openbeta` 시작 자리 검사)
  - 안 2(2판, 고르지 않음) 그림에는 옛 1층 침실이 기록으로 남아 있다.

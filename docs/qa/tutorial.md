# QA — 마법탑 튜토리얼 · 성장 · 세이브 · 접속 · 지형

[QA 절차](../dev/qa) · 설계 [마법탑 튜토리얼 · 퀘스트](../systems/tutorial) · [레벨 · 성장 트리](../systems/progression) · [월드 · 멀티 · 세이브](../systems/world-multiplayer) · [지형 1차](../systems/terrain). 마지막 실행 **2026-11-07**(QA-TUT-001 ~ 004 · 009 — 서클 Q122 브랜치 `claude/zen-goldwasser-c0e153`), 그 밖은 2026-11-06(main `a6da3f7` 기준).

다시 돌리기: `powershell -File Scripts\QA\run_all.ps1 -Only automation,tutorial,save,join,openbeta`.

## 튜토리얼 · 퀘스트 (R08 · R31)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-TUT-001 | R31 | 튜토리얼 0~24단계가 조건대로 넘어간다(스승 대화 · 과녁 · 양초 셋 · 작물 · 앞마당 · 사냥 · 파크툼 · 주방 · 요리 · 모닥불 · 침낭 · 잠 · 거점 자리) | ② `Scripts\Tutorial\check_tutorial.ps1` | `[OK] 튜토리얼 시작` … `[OK] 튜토리얼 완료` · `[OK] 퀘스트 경험치`, 끝에 `PASS` | ✅ 11-07 | `tutorial.txt` 18/18 `PASS`(11-06 은 16/16 — 자격 확인 두 줄을 더함) |
| QA-TUT-002 | R31 | 탑 실내는 전투 금지(`Zone.NoCombat`), 앞마당은 풀림 | ② 같은 스크립트 | `[OK] 전투 금지 구역 붙임` · `뗌` | ✅ 11-07 | 같음 |
| QA-TUT-003 | R06 · R08 | 서클 승급 시험: 실패 뒤 다시, 2 · 3서클 통과, 시험 소품 되돌림 | ② 같은 스크립트 | `[OK] 시험 실패 뒤 다시` · `2서클 시험 통과` · `3서클 시험 통과` · `서클 3` | ✅ 11-07 (Q122 뒤 다시 — 자격을 채운 뒤) | `tutorial.txt` 18/18 `PASS`, `[Server] GrimPlayerState_0 서클 1 → 2` · `서클 2 → 3` |
| QA-TUT-009 | R06 · Q122 | 승급 시험을 청할 때 **자격**을 본다: 숙련도가 모자라면 스승이 「아직 승급 조건이 모자라다」(`Trial.NotReady`) + HUD 까닭 한 줄(2서클 = `PromotionGrade` C 이상 0/2, 3서클 = `PromotionCurrentCircle` — B 이상 둘이 모두 1서클 마법), 숙련도를 채우면 시험이 시작된다 | ② 같은 스크립트(52.1 · 57.3 에 자격 없이 청함 → `Grim.Magic.AddXP` → 다시 청함) | `[OK] 승급 자격 모자람 대사` · `[OK] 승급 자격 까닭 알림`, 그 뒤 시험 통과 | ✅ 11-07 | `[OK] 승급 자격 모자람 대사` · `[OK] 승급 자격 까닭 알림`. 로그: `서비스 Trial → Trial.NotReady` + `마법 실패 알림 PromotionGrade: 승급 자격이 모자라다 — 숙련도 C 이상인 마법 0/2개`(2서클), `… PromotionCurrentCircle: … 하나는 지금 2서클의 마법이어야 한다`(3서클), 그 뒤 두 시험 통과 |
| QA-TUT-004 | R09 | 사냥꾼 거점에 처음 들어가면 사냥꾼 첫 등장 퀘스트, 정화 의식 응답 | ② 같은 스크립트 | `[OK] 사냥꾼 첫 등장` · `[OK] 정화 의식 응답` | ✅ 11-07 | 같음 |
| QA-TUT-005 | R31 | 퀘스트 표 · 대화 · 세이브 · 시각 조건 · 시간 제한 · 표 오류 찾기 | ① `Grimoire.Quest.*`(8) | 통과 | ✅ 11-06 | 자동화 153/153 |
| QA-TUT-006 | R31 · R13 | 2인에서 튜토리얼이 플레이어마다 따로 진행(아이템 이벤트로 11 · 17 · 18 단계) | ④ `Scripts\Items\net_check_items.ps1` | 클라이언트 고기 줍기 → 12단계, 냄비 완성 → 18 | ❌ [BUG-007](./bugs) — 고기 줍기 → 12 는 됨(`GrimPlayerState_1 신호 Event Item.Obtained.Meat`), 클라이언트 요리 단계는 스크립트 시간표가 어긋나 못 봄 | `items.txt` |
| QA-TUT-007 | R31 | 화면: 스승 대화 · 퀘스트 글 · 과녁 · 시험 연출이 읽히는가 | ③ 사람 눈 | — | ⏸ 대화 창은 F 키 대화가 필요해 이번 장면에 없음. 퀘스트 글(오른쪽 위 「마법탑의 견습」)은 [시작 그림](./character#그림)에 보인다 | — |
| QA-TUT-008 | R08 | 화면: 탑 방 안에서 3인칭 카메라 · 바닥 | ③ 장면 `qa-tower-room`(`Grim.Go Tut_` → 주방) | 캐릭터 · 방이 함께 보이고 바닥이 돌 | ❌ → ✅ 11-18 바닥 · 풀 고침([QA-LVL-052](./level-art), 판석 · 마루 + 풀 제외 볼륨). 처음: [BUG-010](./bugs) — 방 바닥이 초원 · 방 안에 풀. 좁은 방이라 카메라가 등에 붙어 캐릭터가 화면을 채운다(벽 충돌 — 탑 방 크기는 지형 · 레벨 디자인 몫) | `qa-tower-room.jpg` |
| QA-TUT-033 | Q230 · Q234 | 처음 나는 자리: PlayerStart 태그 `TowerRoom<n>` 읽기(대소문자 무시, 0 · 숫자 아님 · 다른 태그 거절), 혼자면 1번(「내 방」), 차 있는 방(`OccupiedRadius` 안 다른 폰)은 뒤로 · 같으면 작은 번호, 탑 방이 없는 맵(L_Tower)은 엔진 기본 · 있으면 이름 없는 PlayerStart 무시 | ① `Grimoire.Core.Spawn.TowerRoom` · `Grimoire.Core.Spawn.GameMode` | 통과 | ✅ 11-30 | 자동화 213/213(브랜치 `claude/tower-artstyle-3be908`) |
| QA-TUT-034 | Q230 · Q234 | L_OpenBeta 에서 첫 접속이 4층 「내 방」(`TowerRoom1`)에, 둘째 사람은 다른 4층 방에 나고, 침대 없이 죽으면 처음 깬 방에서 다시 난다 | ④ 리슨 서버 + 클라이언트 L_OpenBeta, 로그 `[Server] 시작 자리:` 두 줄 · `grim.Survival.Die` 뒤 위치 | 호스트 `탑 방 1`, 클라이언트 `탑 방 2`, 부활 위치 = 처음 방 | ⏸ 맵에 `TowerRoom1~8` PlayerStart 가 아직 없다(맵 세션이 놓는다) — 놓은 뒤 돌린다 | — |
| QA-TUT-035 | Q234 | 튜토리얼 0단계 글이 「1층 홀의 스승 마렌 … 4층 「내 방」에서 깨어났다면 대계단을 따라 내려간다」, 5단계 「1층 「시작 방」 탁자 위의 양초」로 바뀌고 단계 · 목표는 그대로라 흐름이 끝까지 넘어간다 | ① `Grimoire.Quest.*`(8) + ② `Scripts\Tutorial\check_tutorial.ps1`(L_Tower) | 통과 · 끝에 `PASS` | ✅ 11-30 | 자동화 `Grimoire.Quest.*` 8/8(`TutorialFlow` 포함, 전체 213/213) · `tutorial.txt` 18/18 `PASS` |
| QA-TUT-036 | Q317 · Q318 · Q335 | 서고지기 상점: 목록 = 스킬북 목록 「탑 서고」 책(파크툼 벤투스 60 · 쿠스토디아 120 · 파크툼 아쿠아 150 · 레스티투오 400 — 쿠라는 12-06 에 유적 수호자 보상으로 옮김, Q424) + 기본 완드 10, 탑 서고에 없는 책은 안 판다. 마렌은 장사하지 않고(일곱 줄) 서고지기 = 상점 창 한 줄 · 대사가 다 있다. 팔기: 10개까지 제값 · 11번째 90 % · 12번째 80 % · 바닥 25 % · 적어도 1 솔, SellSol 0 · 화폐 · 책은 안 산다, 가방에 없으면 Sell.None, 장부 세이브 왕복 · 사람마다 따로, 날짜가 바뀌면 처음으로. 서고지기는 목록의 Buy · 아무 Sell 을 받고 마렌은 안 받는다 | ① `Grimoire.Shop.Math` · `Grimoire.Shop.Data` · `Grimoire.Shop.Trade` · `Grimoire.Quest.Table` · `Grimoire.Creatures.Storage.Shop` | 통과 | ✅ 12-01 | 자동화 253/253(main acbbb1da 합친 뒤 — 사과는 이제 팔 값 1 이라 시험이 제 값을 둔다) |
| QA-TUT-037 | Q317 · Q318 · R13 | 2인(L_M1_Sandbox): 런타임에 둔 서고지기를 클라이언트도 찾는다(NpcId 복제) → 두 사람이 같은 책(파크툼 벤투스 60)을 같은 때 산다(둘 다 됨 · 각자 60 솔) → 호스트 두 번째는 솔 모자람 → 둘이 같은 때 약초를 판다(호스트 12 · 클라이언트 5 — 하루 판 수는 따로, 호스트 11번째 4 · 12번째 3) → 책 팔기는 Sell.Refused → 서버 · 클라이언트 덤프의 솔 · 장부가 같다 | ④ `powershell -File Scripts\Factions\net_check_shop.ps1` | 끝 줄 `SHOPCHECK_RESULT fail=0` | ✅ 12-01 | PASS 9 — 호스트 `sol=87 … Herb:12(다음 3)`, 클라이언트 `sol=60 … Herb:5(다음 4)`(서버 · 클라이언트 같음). 약초 팔 값은 하루 값 내림이 잘 보이게 시험 값 `Grim.Shop.SetSellSol Herb 4`(표 값 1). main acbbb1da 합친 뒤 다시 돌려 같음 |
| QA-TUT-038 | Q317 | L_OpenBeta 에 놓인 서고지기: 혼자 하는 게임(-game -nullrhi)에서 `Teleport Librarian` 으로 곁에 가 상점 창(`Service Librarian Shop` → `Shop`) · 파크툼 벤투스 사기(60 솔) | ② 헤드리스 L_OpenBeta, `Grim.Taming.AfterJoin 1 …` 로 Teleport · Give Solidus 100 · Service Shop · Buy · `Grim.Shop.Dump` | `서비스 Shop → Shop` · 「… 60 Solidus 에 샀다」 · 덤프 `sol=40 … Skillbook_Pactum_Ventus:1` | ✅ 12-01 | 서고지기 자리 V(-932, -629, 4600)(탑 1층 바닥 + 92 — 그 곁 Teleport Z 4700). 화면(렌더)으로는 보지 않았다 — 리디자인 촬영 때 |
| QA-TUT-039 | R31 | 튜토리얼 22 → 23 → 24: 스승과 대화하면 거점 핵 재료(돌 5 · 나무 5)를 받고, 거점 자리(`Tut_BaseSite`)에 닿고, 그 재료로 핵을 **실제로 놓으면** 튜토리얼이 끝난다(L_Tower · L_OpenBeta) | ② `Scripts\Tutorial\check_tutorial.ps1`, `-Map /Game/Grimoire/Maps/L_OpenBeta` | `BaseCore 재료 Stone 지급 5/5` → `놓음 BaseCore` → `신호 Event Base.CorePlaced` → `퀘스트 완료: Tutorial`, 끝에 `PASS` | ✅ 12-03 | 두 맵 모두 20/20 `PASS` |
| QA-TUT-040 | R31 | 24 단계 전에 핵을 먼저 놓아도(플레이어당 하나라 다시 못 놓음) 튜토리얼이 막히지 않는다 | ② 헤드리스 L_Tower: `Grim.Quest.At … Skip Tutorial` 로 23 단계까지 → `Grim.Base.At 43 Core 400`(앞마당) → `Grim.Quest.At 46 Teleport Tut_BaseSite 0` | 놓을 때는 23 단계 그대로, 자리에 닿으면 `단계 시작: Tutorial 24` 바로 뒤 `퀘스트 완료: Tutorial` | ✅ 12-03 | 24 시작 0.2초 뒤 완료, 경험치 100 · 솔 30 |
| QA-TUT-041 | R31 | 표가 기다리는 이벤트 이름 = 거점 코드가 보내는 이름, 앞 단계가 거점 핵 재료를 준다 | ① `Grimoire.Quest.BaseStep` · `TutorialFlow` | 통과 | ✅ 12-03 | 자동화 `Grimoire.Quest` · `Items` · `Base` 42/42(퀘스트 9/9) |
| QA-TUT-042 | main 12-03 | 안내 글 · 마렌 대사가 가리키는 길이 새 탑과 맞는다(기숙사 → 원판 → 대홀 · 지하 1층 수련실 · 주방 · 회랑 양초 · 정문 · 거점 터) | ③ L_OpenBeta 게임에서 그 자리마다 서서 본 그림(`Grim.Perf.Goto`), 원판을 타고 23 m → 대홀 · ① 자동화 전체 | 글이 말하는 것이 그 자리에 있고, 원판이 사람을 태워 마렌 앞에 내려놓는다 · 통과 | ✅ 12-03 — 자동화 271 통과. 층 지도(미니맵 · 큰 지도)는 아직 옛 탑 평면 | ![안내 글이 가리키는 자리](/art/tower-redesign/t3-tutorial-route.jpg) |
| QA-TUT-043 | main 12-03 | 새로 들어온 플레이어가 **콘솔 없이** 23 m 기숙사에서 대홀 스승까지 간다(0 단계 글대로) | ③ `Scripts/QA/play_run.ps1 -Script Scripts/QA/play/dorm_to_hall.txt` — 순간이동 없이 W · 마우스 · F 입력만 넣는다 | 원판을 부르고 타고 내려와 스승과 말한다 | ✅ 12-03 — 12-04 새 조작(Q387)으로 다시: 걷기 시작부터 대화 창까지 29 초, F 다섯 번(부르기 1 · 아래 버튼 3 · 말 걸기 1) | 로그 `[Play …]` · ![](/qa/qa-play-dorm-to-hall.jpg) |
| QA-TUT-044 | Q387 | 원판을 **콘솔 없이** 모든 층에서 부르고 위 · 아래 버튼으로 다닌다 | ③ `Scripts/QA/play_run.ps1 -Script Scripts/QA/play/disc_floors.txt`(W · 마우스 · F 만): 기숙사에서 부름 → 아래 버튼 넷 → 지하 1층에서 내려 계단으로 대홀 → 대홀에서 부름 → 위 버튼 → 9 m 회랑 빛 다리를 걸어 건넘 → 큰 계단으로 내려와 대홀에서 다시 부름 | 부른 곳마다 원판이 오고, 버튼 앞에서만 안내 글(갈 층 이름)이 뜨고, 한 층씩 간다 | ✅ 12-04 — 막힘 없이 70 초, F 여덟 번 모두 맞게. 내려오는 원판 밑(대홀 · 지하 1층)에 서 있으면 다치지 않고 원판 위에 선다. main 을 합친 뒤(기숙사 「나」 맵) 다시: 같은 각본 막힘 없음 · 자동화 271 통과 · 2 인 점검 실패 0 | ![](/qa/qa-disc-buttons.jpg) |
| QA-TUT-045 | Q400 | 서고지기가 파는 책은 세 권(파크툼 벤투스 60 · 쿠스토디아 120 · 레스티투오 400 — 쿠라는 12-06 에 유적 수호자 보상으로 뺌, Q424)이고 이그니스 · 파크툼 아쿠아는 안 판다 | ① `Grimoire.Shop.Data` · ② 헤드리스 `L_M1_Sandbox`, `Grim.Taming.AfterJoin 1 …` 로 서고지기 세우기 → `Service Librarian Buy:Skillbook_Fireball` · `Buy:Skillbook_Custodia` → `Grim.Shop.Dump` | 이그니스 `Refused`, 쿠스토디아 120 솔, 목록에 책 셋과 완드 둘(12-06 전에는 쿠라까지 넷) | ✅ 12-05(`Grimoire.Shop.Data`) · 12-06 쿠라를 뺀 뒤 `Grimoire.Shop` 3/3 · `Grimoire.Creatures.Storage.Shop` 통과 · ② 는 12-04 책 다섯일 때 | `서비스 Buy:Skillbook_Fireball → Refused` · `[ShopDump] 목록 {…}` 일곱 가지. 상점 창은 화면으로 안 봄 |

## 성장 · 세이브 (R05~R08 · R27)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-TUT-010 | R27 | 레벨 곡선 · 경험치 반복 감쇠 · 속성 성장 트리(예산 · 계산 · 표) | ① `Grimoire.Progression.*`(6) | 통과 | ✅ 11-06 | 자동화 |
| QA-TUT-011 | R05 · R06 | 숙련도 · 스킬북 · 서클 승급 흐름 | ② `check_growth.ps1` | [QA-MAG-022 · 023](./magic#기본-공격-·-성장) | ✅ 11-06 | `growth.txt` |
| QA-TUT-012 | R13 | 세이브 v1: 세계 · 호스트 · 클라이언트 파일, 퇴장 · 종료 저장, 재접속 이어짐, 서버를 다시 켜면 시각 · 날씨 · 양초 · 탄 풀 · 서클 · 숙련도 · HP · 배고픔 · 부활 지점 · 침대가 돌아온다 | ②④ `Scripts\Save\check_save.ps1` | 모든 줄 `PASS` | ✅ 11-06 | `save.txt` 29/29 |
| QA-TUT-013 | R13 | 세이브 파일 봉투 · 백업 · 왕복 · 레코드 병합 · 불러오는 차례 · 버전 | ① `Grimoire.Save.*`(10) | 통과 | ✅ 11-06 | 자동화 |

## 접속 · 메뉴 (R13)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-TUT-020 | R13 | 메인 메뉴 → 서버 열기(슬롯 · 최대 인원) · IP 참가 · 없는 포트면 실패 메시지 · 한글 이름 · LAN 찾기 · 가득 차면 거절 · 나가기 저장 · 호스트가 닫으면 메시지 | ②④ `Scripts\Online\check_join.ps1`(프로세스 4개) | 모든 줄 `PASS` | ✅ 11-06 (스크립트 기대값을 고친 뒤 다시 돌림 — [BUG-005](./bugs)) | `join.txt` 20/20 — 서버 맵 `L_OpenBeta`, 한글 이름 「시험손님」, `서버가 가득 찼다`, `호스트가 서버를 닫았다` |
| QA-TUT-021 | R13 | 주소 · 이름 · 슬롯 이름 · 접속 실패 글 | ① `Grimoire.Online.*`(5) | 통과 | ✅ 11-06 | 자동화 |
| QA-TUT-022 | R13 | 메인 메뉴 · Esc 메뉴 화면(버튼 · 글꼴 · 커서) | ③ 사람 눈 | — | ⏸ 메뉴 위젯 클릭은 아직 자동화 수단이 없다(콘솔 `Grim.Online.*` 로 같은 함수를 부르는 것까지 확인) | — |

## 지형 1차 (R12 · R34)

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-TUT-030 | R34 | 오픈 베타 2 × 4 km: 크기 · 길 · POI · 시야선 · 탑 구간 · 자동 식생 규칙 · 생성기 결정성 | ① `Grimoire.Terrain.*`(10) | 통과 | ✅ 11-06 | 자동화 |
| QA-TUT-031 | R34 | 맵에서: 탑 안 시작 자리 · 표식의 땅 높이 · 걷기 · 초원 · 계곡 · 비 · 연못 헤엄 · 랜드스케이프 그림 높이 = 충돌 높이 | ② `Scripts\Terrain\check_openbeta.ps1` | 끝에 `PASS` | ✅ 11-06 | `openbeta.txt` 11/11 — 랜드스케이프 로드 · 시작 자리 땅 · 서식 구역 표식 셋 · 걷기 끝(떨어지지 않음) · 초원 비 · 연못 물 볼륨(헤엄) · 그림 높이 −2505 ~ 18675 cm |
| QA-TUT-032 | R34 | 사람 눈높이 그림(탑 문 · 큰길 · 언덕 · 연못) | ③ `Scripts\Terrain\shoot_openbeta.ps1` | [레벨 디자인 노트](../dev/level-design) 의 그림 | ✅ 지형 세션이 찍어 둠(이번 QA 에선 다시 찍지 않음) | `docs/public/art/terrain/openbeta-*-v3.jpg` |

## 그림

![QA-TUT-008 — 탑 주방(Grim.Go Tut_): 카메라가 등에 붙고 바닥에 풀](/qa/qa-tower-room.jpg)

> 2026-12-01(Q237): `run_all.ps1` 에 `tutorial_openbeta`(`check_tutorial.ps1 -Map /Game/Grimoire/Maps/L_OpenBeta`)를 더했다. 마탑 아트는 L_OpenBeta 에서만 고치므로 같은 동선을 원래 레벨에서도 확인한다. L_Tower 검사(`tutorial`)는 그대로다.
>
> 2026-12-01: `check_tutorial.ps1` 기본 실행 시간 95 → 130 초. 게임은 실제 시간으로 꺼지는데 단계는 게임 시간(맵 로드 뒤)으로 진행돼, L_OpenBeta 로드가 늦은 판에서 뒤쪽(3서클 시험 · 사냥꾼 · 정화)이 잘려 FAIL 했다(16/18 · 14/18) — 130 초로 18/18.

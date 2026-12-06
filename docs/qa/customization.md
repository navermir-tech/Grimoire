# QA — 캐릭터 커스터마이징

[QA 절차](../dev/qa) · 스펙 [캐릭터 커스터마이징](../spec/customization) (R39), 설계 [커스터마이징 — 외형 조립](../systems/customization). 마지막 실행 **2026-12-04**(브랜치 `claude/outfit-art-85dce9` — 견습생 옷 QA-APP-012 ~ 017 과 자동화 일곱. 나머지 행은 적힌 날짜 그대로).

다시 돌리기: `powershell -File Scripts\QA\run_all.ps1 -Only automation,appearance` · 화면 `Scripts\QA\shoot_qa.ps1`.

| ID | R | 기능 · 무엇을 | 방법 | 기대 결과 | 결과 | 증거 |
|---|---|---|---|---|---|---|
| QA-APP-001 | R39 | 외형 CSV 표(조각 · 색 · 규칙 · NPC)를 읽는다 | ① `Grimoire.Appearance.Catalog` | 통과 | ✅ 12-04 | `Grimoire.Appearance` 7/7 |
| QA-APP-002 | R39 | 저장(이름으로 — 순서가 바뀌어도 읽힘, 없어진 조각은 기본값 — 플레이어가 비울 수 없는 칸은 첫 조각) · 복제 직렬화 왕복 | ① `Grimoire.Appearance.Serialization` · `.NetSerialize` | 통과 | ✅ 12-04 | 같음 |
| QA-APP-003 | R39 | NPC: 같은 규칙 + 같은 씨앗 = 늘 같은 얼굴 | ① `Grimoire.Appearance.NpcDeterminism` | 통과 | ✅ 12-04 | 같음 |
| QA-APP-004 | R39 · R13 | 서버 검사: 카탈로그에 없는 조각 · NPC 전용 조각 · 범위 밖 슬라이더 → 기본값, 서클 고리는 서버가 채움 | ① `Grimoire.Appearance.Sanitize` | 통과 | ✅ 12-04 | 같음 |
| QA-APP-005 | R39 | 조립: 고리 수 = 서클, 미리보기, 체형 | ① `Grimoire.Appearance.Assemble` | 통과 | ✅ 12-04 | 같음 |
| QA-APP-006 | R39 · R13 | 2인: 서버가 모든 플레이어를 씨앗 777 로 바꾸고 시험관 3 · 사서 2 를 줄 세운 뒤 양쪽 외형 해시가 같다(늦게 들어온 사람도 같은 모습) | ④ `Scripts\Character\net_check_appearance.ps1` | 끝에 `PASS` | ✅ 11-06 | `appearance.txt` — `PASS — 외형 7개가 양쪽에서 같다` |
| QA-APP-007 | R39 | 화면: 탑 NPC 규칙(시험관)으로 줄 세운 사람 — 시안 A 실루엣 · 색 규칙 | ③ 장면 `qa-lineup` | 원통 모자 · 긴 로브 실루엣, 서클 고리 | ✅ 11-06 — 3명 모두 높은 원통 모자 · 긴 로브(자리 표시 도형), 얼굴 · 키가 서로 다름. **12-04 뒤로 낡음**: 시험관이 견습생 로브를 빌려 입는다 — 시험관 옷을 만들 때 다시 | `qa-lineup.jpg` |
| QA-APP-008 | R39 · Q102 | 화면: 캐릭터 생성 화면(`GrimCreator`) — 칸들 + **정면 카메라**: 열면 전신 정면(캐릭터는 판에 가리지 않게 오른쪽), 얼굴 칸 → 얼굴 가까이, 끌어서(콘솔 `Grim.Appearance.CreatorOrbit`) 돌림, 몸 칸 → 다시 전신 | ③ `Scripts\QA\shoot_qa.ps1 -Set Creator` + ① `Grimoire.Appearance.CreatorCamera` | 네 장: 정면 전신 · 얼굴 · 45° 돌린 얼굴 · 45° 전신 | ✅ 11-08(브랜치 `claude/answers-q116-032c8c`) — 네 장 모두 기대대로. 얼굴은 머리 · 어깨까지(마네킹 `head` 뼈가 두개골 아래라 +14 cm 올림). 자리 표시 머리 메시(흰 돔)가 마네킹 얼굴을 덮어 얼굴 생김새는 아직 안 보인다(아트 자리 표시). HUD 퀘스트 · 슬롯이 생성 화면 위에 그대로 보인다. **12-04 뒤로 낡음**: 이제 실제 얼굴 · 옷이 보인다 — 생성 화면은 다시 찍지 않았다 | `qa-creator.jpg` · `qa-creator-face.jpg` · `qa-creator-orbit.jpg` · `qa-creator-body-orbit.jpg` |
| QA-APP-011 | Q102 | 실제 마우스로 판 밖 빈 곳을 끌면 돌고, 판의 버튼 · 슬라이더는 그대로 눌린다(끌기가 가로채지 않음) · 닫으면 평소 카메라 | ③ 사람 눈(에디터 PIE 에서 `GrimCreator`) | 끌기로 돈다 · 버튼 눌림 · 닫으면 등 뒤 카메라 | ⏸ 마우스 끌기를 자동으로 줄 수단이 없다 — 같은 각을 콘솔로 준 화면은 QA-APP-008 | — |
| QA-APP-009 | R39 | 생성 화면에서 고르는 동안 **내 화면에만** 보이고, 확인하면 서버 검사 뒤 모두에게, Esc · 취소 = 되돌림 | ③④ 위젯 클릭 필요 | — | ⏸ 위젯 버튼을 누르는 자동화 수단이 없다(서버 쪽 검사 · 복제는 APP-004 · 006 으로 확인) | — |
| QA-APP-010 | R39 | 처음 들어온 캐릭터는 생성 화면 전에도 무작위 견습생 한 벌 | ④ 접속 직후 덤프 | 플레이어 둘이 같은 마네킹이 아님 | ⏸ 지금 스크립트는 `Randomize 777` 뒤에만 덤프한다(그 뒤 해시는 `8aba6b98` · `2ec88b87` 로 다름) — 접속 직후 덤프를 더해 다음 QA 에서 | `appearance_server.log` |
| QA-APP-012 | Q399 | 플레이어가 마네킹이 아니라 옷 입은 사람으로 보인다(완드 · 그리모어를 든 진짜 플레이어) | ③ `Scripts\Character\shoot_outfit.ps1 -Rules Player_Start:3 -Player` | 앞 · 시전 · 뒤에서 회색 마네킹 살 · 기본 도형이 없다(완드 · 그리모어는 이번 범위 밖) | ✅ 12-04 | `outfit-a-player.jpg` |
| QA-APP-013 | Q399 | 견습생 옷이 움직여도 뚫리지 않는다 | ③ 같은 스크립트 `-Rules Player_Start:8` — 가만히 · 달리기 둘 · 휘두르기 × 앞 · 3/4 · 옆 · 뒤 | 살이 옷을 뚫거나, 옷이 늘어나거나, 떠 있는 조각이 없다 | ✅ 12-04 — 정지 화면 16장면을 눈으로 봤다. 로브 자락은 천 흉내 없이 다리를 따라간다 | `outfit-a-poses.jpg` |
| QA-APP-014 | Q399 | 머리 모양 셋(곱슬 단발 · 묶은 · 짧은)이 머리에 맞는다 | ③ 같은 스크립트 씨앗 3 · 4 · 8 | 이마 · 귀 · 목덜미에서 살이 뚫고 나오지 않는다 | ✅ 12-04 | `outfit-a-hair.jpg` |
| QA-APP-015 | Q399 | 색을 바꿔도 얼룩이 없다(밝은 로브 + 노란 안감이 가장 잘 드러난다) | ③ 같은 스크립트 씨앗 4 | 갈색 · 주황 점이 없다 | ✅ 12-04 — 처음엔 깃 · 단추에 점이 있었다(옆 조각 색 번짐 + 어두운 천을 안감으로 잡음). 마스크를 고쳐 다시 찍음 | `outfit-a-hair.jpg` 가운데 줄 |
| QA-APP-016 | Q399 | 조각 수가 성능 예산 안 | ② `Grim.Appearance.Dump` | 스켈레탈 ≤ 8 · 스태틱 ≤ 10 | ✅ 12-04 — `skel=8 static=1 rings=1`. 프레임 시간은 성능 세션 몫 | [성능 예산](../systems/customization#성능-예산-제안-—-측정-뒤-고친다) |
| QA-APP-018 | Q399 | 머리카락에 가닥 결이 보이고, 눈썹이 머리색을 따라 희어지지 않고, 어두운 피부도 얼굴이 읽힌다 | ③ 같은 스크립트 씨앗 3 · 4 · 8 + `-Player` | 찰흙 덩어리가 아니다 · 흰 머리에 짙은 눈썹 · 그늘에서 눈코입이 보인다 | ✅ 12-04 | `outfit-a-hair.jpg` · `outfit-a-player.jpg` |
| QA-APP-019 | Q399 | 견습생 벨트에 구워진 메모 책이 없고, 그 자리에 구멍이 없다 | ③ 같은 스크립트, 앞 · 3/4 · 옆 | 빈 고리만 있다 · 뒤 배경이 비치는 점이 없다 | ✅ 12-04 — 첫 촬영에서 흰 구멍 둘을 봐서 메우고 다시 찍음 | `outfit-a-player.jpg` |
| QA-APP-020 | Q399 | 캐릭터 재질이 화면 있는 실행에서 컴파일된다 | ③ 촬영 뒤 `Saved\QA\outfit-shoot.log` 에서 `Failed to compile` 찾기 | 없다 | ✅ 12-04 — 처음엔 기본 마스크 텍스처의 종류가 달라 온몸이 회색이었다. 화면 없는 자동화 테스트는 이것을 못 잡는다 | 로그 |
| QA-APP-017 | Q399 | 패키지 빌드에서도 견습생 옷이 보인다 | 쿡한 빌드로 시작 | 옷 · 머리가 보인다 | ✅ 12-04 — 첫 패키지의 밤 들판 화면에 옷과 머리가 나온다(뒷모습 한 장, [첫 결과](../dev/packaging#result)) | `docs/public/qa/package-night.jpg` |
| QA-APP-021 | Q399 | 서고지기 베다가 시안 A 의 옷을 입고 서 있다 | ③ `Scripts\Character\shoot_outfit.ps1 -Rules Npc_Veda:1` — 가만히 · 시전 × 앞 · 3/4 · 옆 · 뒤 | 살이나 장화가 옷을 뚫지 않고, 소매 끝이 치마에 묻히지 않고, 떠 있는 조각이 없다 | ✅ 12-04 — 처음엔 소매 끝이 치마 속으로 들어가 고치고 다시 찍음. 달리기에서는 장화가 치마를 뚫는다(서 있는 사람이라 그대로 둠) | `npc-veda-game.jpg` |
| QA-APP-022 | Q414 | 1번 지역 마법사의 허리에 같은 그리모리가 매여 있다 | ③ 같은 스크립트 `-Rules Npc_Veda:1 -Player` | 베다와 책을 거둔 플레이어의 책 · 걸이 모양이 같다 | ✅ 12-04 | `npc-veda-game.jpg` · `grimoire-game.jpg` |
| QA-APP-023 | Q414 | 플레이어가 책을 띄우면 허리에는 걸이만 남고, 거두면 닫힌 책이 걸이에 매달린다 | ③ 같은 스크립트 `-Player`(`Grim.Book.Stow 1`) | 책이 두 권 보이거나 걸이가 사라지는 때가 없다 | ✅ 12-04 — 정지 화면. 0.3초 동안 날아가는 움직임은 사람 눈으로 본다 | `grimoire-game.jpg` |
| QA-APP-024 | Q414 | 그리모리 표와 책 액터 | ② `Automation RunTests Grimoire.Appearance+Grimoire.MagicFX` | 표의 메시가 모두 열리고, 거둔 정도에 따라 펼친 책 · 닫힌 책이 바뀐다 | ✅ 12-04 — 21개 통과 | `Saved/QA/outfit-tests.log` |
| QA-APP-025 | Q399 | 마렌이 시안 A 의 교관 옷을 입고 서 있다 | ③ `Scripts\Character\shoot_outfit.ps1 -Rules Npc_Maren:1` — 가만히 · 달리기 · 시전 × 앞 · 3/4 · 옆 · 뒤, 그리고 건너편 | 살이나 장화가 옷을 뚫지 않고, 망토가 팔에 붙지 않고, 떠 있는 조각이 없다 | ✅ 12-04 — 처음엔 망토의 면이 뒤집혀 겉이 주황이라 고치고 다시 찍음 | `npc-maren-game.jpg` |
| QA-APP-029 | Q399 | 마렌의 망토가 시안처럼 오른어깨와 팔을 덮고, 얼굴이 또렷하다 | ③ `Scripts\Character\shoot_outfit.ps1 -Rules Npc_Maren:1` — 가만히 · 달리기 · 시전 × 앞 · 3/4 · 옆 · 뒤, 그리고 건너편 | 소매가 망토를 뚫지 않고, 망토 윗단이 어깨 케이프 밑에 숨고, 눈 · 눈썹 · 입이 읽힌다 | ✅ 12-04(가만히 · 시전) — 처음엔 소매 끝과 윗모서리가 나와 고치고 다시 찍음. ⚠️ 달리기 뒷모습에는 망토에 가는 그림자 줄이 남았다(탑 NPC 는 달리지 않는다) | `npc-maren-game.jpg` |
| QA-APP-030 | Q399 | 가장 밝은 피부도 햇빛에서 얼굴 굴곡이 보이고, 다른 피부색은 그대로다 | ③ 같은 스크립트 씨앗 3(밝음) · 4(어두움) · 8(중간) | 얼굴이 하얗게 날아가지 않는다 · 4 와 8 은 전과 같다 | ✅ 12-04 | `outfit-a-hair.jpg` |
| QA-APP-026 | Q428 | 사냥꾼의 꿰맨 책이 허리와 손 위에서 제자리에 있다 | ③ 같은 스크립트 `-Player`(`Grim.Book.Origin Hunter`) | 책이 걸이에 매달리고, 펼치면 종이와 표지가 한 권으로 보이고, 고리에 구멍이 있다 | ✅ 12-04 — 정지 화면. 처음엔 자른 자리가 고리를 지나가 고리를 책 쪽에 남김 | `grimoire-hunter-game.jpg` |
| QA-APP-027 | Q399 | 베다의 허리 책이 앞표지를 보인다 | ③ 같은 스크립트 `-Rules Npc_Veda:1` | 시안 A 처럼 걸쇠 달린 푸른 표지가 앞을 본다 | ✅ 12-04 — 처음엔 종이 쪽이 앞을 봐서 돌림 | `npc-veda-game.jpg` |
| QA-APP-028 | Q399 · Q414 · Q76 | 패키지 빌드에서도 베다 · 마렌의 옷, 그리모리 책, 체형 B 의 몸이 보인다 | 쿡한 빌드에서 두 사람 앞에 서고, 책을 띄웠다 거둔다. 체형 B 를 고른 캐릭터를 앞뒤로 본다 | 옷 · 책 · 걸이가 보인다 · 체형 B 는 좁은 몸이고 옷이 맞는다(살이 옷을 뚫지 않고, 분홍 재질이나 빈 재질이 없다) | ✅ 12-05 — 나눠 주는 판의 정지 화면. 옷 · 펼친 책 · 거둔 책과 걸이가 보이고 분홍 · 빈 재질 0. 체형 B 는 뒤에서 어깨와 팔이 좁다 | [패키지 화면](/qa/package-look.jpg) |
| QA-APP-031 | Q399 · Q76 | 체형 B 를 고르면 어깨 · 허리 · 팔다리가 좁은 몸이 되고 옷이 맞는다 | ③ `Scripts\Character\shoot_outfit.ps1 -Rules Player_Start:2:A,Player_Start:2:B,Player_Start:4:B,Player_Start:8:B` — 가만히 · 달리기 둘 · 시전 × 앞 · 3/4 · 옆 · 뒤 | A 와 나란히 놓으면 바로 구별된다 · 살이 옷을 뚫거나 떠 있는 조각이 없다 · 머리 셋이 맞는다 | ✅ 12-04 — 정지 화면. 뒤에서는 차이가 뚜렷하고, 앞에서는 로브 때문에 작다 | `body-b-game.jpg` |
| QA-APP-032 | Q414 | 체형 B 의 허리 그리모리와 스톨 고리가 옷에 붙어 있다 | ③ 같은 스크립트 `-Player -PlayerBody B` | 책 · 걸이 · 고리가 옷에서 뜨거나 묻히지 않는다 | ✅ 12-04 — 고리는 1서클(하나)만 봤다 | `Saved\QA\outfit\player-stow.jpg` |
| QA-APP-033 | Q399 | 멀리 있는 사람의 옷 조각 사이가 벌어지지 않는다 | ③ `Scripts\Character\shoot_outfit.ps1 -Rules Player_Start:2:A,Player_Start:2:B,Npc_Veda:1,Npc_Maren:1 -Lods` — 먼 거리용 메시 세 단을 달리는 자세로 가까이서 찍는다 | 바지와 장화 사이 · 허리띠 둘레 · 목으로 뒤가 비치지 않고 옷이 구겨지지 않는다 | ✅ 12-05 — 고치기 전에는 세 단 모두 벌어졌다 | `Saved\QA\outfit\*-lod1 ~ 3.jpg` |

## 그림

![QA-APP-012 — 진짜 플레이어: 앞 · 시전 · 뒤](/art/characters/outfit-a-player.jpg)

![QA-APP-013 — 가만히 · 달리기 · 달리기 · 휘두르기](/art/characters/outfit-a-poses.jpg)

![QA-APP-014 · 015 — 곱슬 단발 · 묶은 · 짧은 머리](/art/characters/outfit-a-hair.jpg)

![QA-APP-021 — 서고지기 베다](/art/characters/npc-veda-game.jpg)

![QA-APP-025 — 마렌](/art/characters/npc-maren-game.jpg)

![QA-APP-031 — 왼쪽 체형 A, 오른쪽 체형 B](/art/characters/body-b-game.jpg)

![QA-APP-026 — 사냥꾼의 그리모리](/art/characters/grimoire-hunter-game.jpg)

![QA-APP-022 · 023 — 그리모리](/art/characters/grimoire-game.jpg)

![QA-APP-007 — Tower_Examiner 규칙 3명(자리 표시 도형)](/qa/qa-lineup.jpg)

![QA-APP-008 — GrimCreator 캐릭터 생성 화면, 정면 전신(Q102)](/qa/qa-creator.jpg)

![QA-APP-008 — 얼굴 칸 → 얼굴 가까이](/qa/qa-creator-face.jpg)

![QA-APP-008 — 끌어서 45° 돌림(얼굴)](/qa/qa-creator-orbit.jpg)

![QA-APP-008 — 몸 칸 → 다시 전신(45°)](/qa/qa-creator-body-orbit.jpg)

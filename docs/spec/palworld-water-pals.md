# 팰월드 수상 팰 조사 — 세이렌 설계 참고

> 목적: 사용자 답 Q211(「팰월드에 수상 팰들이 어떻게 움직이고 어떻게 하는지 조사해서 참고하자」). **따라 만들지 않고 방식만 참고한다.** 조사일 2026-11-30, 웹 공개 자료(위키 · 공략 · 스팀 토론). 결과는 [생물 행동 — 어인 세이렌](./creature-behaviors#어인-세이렌-q211)에 썼다.
>
> 위키의 능력치 문서에는 「땅 위에서 어떻게 움직이나」가 거의 없다. 물 밖에서 공중을 헤엄치는 모습은 주로 **플레이어 증언**(스팀 토론)이다. 확인하지 못한 것은 「확인 못 함」으로 적었다.

## 팰별 요약

| 팰 | 속성 | 물 밖 이동(출처 기준) | 작업 적성 | 파트너 스킬 |
|---|---|---|---|---|
| Pengullet | 물 · 얼음 | 두 발 펭귄 — 걷는다 | 급수 1 · 수작업 1 · 냉각 1 · 운반 1 | 팰을 발사기 탄으로 쏜다 |
| Fuack | 물 | 오리 — 걷는다 | 급수 1 · 수작업 1 · 운반 1 | 서핑하듯 미끄러져 들이받는다 |
| Gobfin | 물 | 두 발로 걷는다 | 급수 2 · 수작업 2 · 운반 1 | 강한 물총 · 파티면 플레이어 공격력 ↑ |
| Kelpsea | 물 | 해마 — 「공중을 헤엄친다」고 지목됨(스팀) | 급수 1 | 파티의 물 팰 공격력 ↑ |
| Celaray | 물 | 가오리 — 「난다」고 지목됨(스팀) | 급수 1 · 운반 1 | 글라이더 강화 · 낙하 피해 없음 |
| Surfent | 물 | 뱀 — 물 위 탈것 | 급수 3 · 농장 2 | 타고 물 위를 다닌다 |
| Azurobe | 물 · 용 | 리본 단 해룡 — 물 위 탈것 | 급수 4 | 물 위 탈것, 타는 동안 공격이 물 속성 |
| Jormuntide | 용 · 물 | 거대 해룡 — 물 위 탈것, 덩치 때문에 지형에 잘 끼인다(위키) | 급수 7 | 물 위에서 스태미나가 줄지 않음 |
| Penking | 물 · 얼음 | 두 발 황제펭귄 | 급수 2 · 수작업 2 · 채굴 3 · 냉각 2 · 운반 3 | 불 팰을 쓰러뜨리면 전리품 ↑ |
| Elphidran Aqua | 용 · 물 | 비행 탈것 — 하늘 · 땅 · 물을 모두 다님 | 급수 4 · 벌목 3 | 비행 탈것, 화상 면역 |
| Suzaku Aqua | 물 | 비행 탈것 | 급수 6 | 비행 탈것, 물 공격 ↑ |

노래 · 잠을 거는 팰은 찾지 못했다(Lyleen 은 풀 속성 회복).

## 1. 물 밖에서 어떻게 움직이나

- **다리 없는 물 팰은 땅 위에서 떠서 「공중을 헤엄친다」.** 스팀 요청 글이 Jormuntide · Surfent · Azurobe · Kelpsea · Celaray 를 꼽아 「물 팰이 공중을 헤엄치는 것을 없애 달라」고 했고, 반대 댓글은 「물에서 사냥하고 해변에서 쉰다」는 설정을 들었다. 곧 팰월드는 **다리 없는 몸 = 공중 유영** 하나로 땅 · 물 이동을 따로 만들지 않았고, 그 대가로 「물고기가 왜 나느냐」는 불만을 들었다.
- **다리 있는 물 팰**(Gobfin · Penking · Pengullet · Fuack)은 그냥 걷는다.
- 떠 있는 높이 · 멈춤 · 걷기 · 달리기 모습은 위키에 없다 — 「확인 못 함」(영상으로 볼 것).
- 물속: 깊은 물에서 헤엄 탈것을 부르면 바닥으로 가라앉는다는 증언이 있다. 잠수 여부는 「확인 못 함」 — 공략은 「물 위를 건넌다」고만 쓴다.

## 2. 데리고 다니기 · 탈것

- 탈것은 땅 · 헤엄 · 비행 · 글라이더 넷. 헤엄 탈것(Surfent · Azurobe · Jormuntide 등)은 물에서 스태미나가 줄지 않고, 땅 탈것은 물에서 줄어 다 떨어지면 빠진다.
- 안장(기술 해금 · 제작)이 있어야 타고 파트너 스킬도 쓴다.
- 물 팰이 땅 · 물에서 플레이어를 어떻게 따라오는지는 자료가 없다 — 「확인 못 함」.

## 3. 거점 작업 · 방어

- 물 팰의 주 적성은 **급수**(밭 물 주기 · 수차). 다리 있는 것은 수작업 · 운반 · 냉각 · 채굴도 하고, 뱀 · 물고기 꼴은 대개 급수만.
- 거점에 물이 있어야 한다는 자료는 없다(없어도 된다고 적은 자료도 없음 — 「확인 못 함」). 물 팰도 물 없는 거점에서 떠다니며 일한다는 것이 증언과 맞는다.
- **경비 전용 역할은 없다.** 습격이 오면 거점 팰이 그냥 싸우고, 습격은 습격자 전멸 · 거점 팰 전멸 · 시간 초과 퇴각으로 끝난다. 거치형 석궁에 수작업 팰을 붙이면 알아서 장전해 쏜다. 감시대(Monitoring Stand)는 작업 강도만 정하고 경비 모드는 없다.

## 4. 싸움

- 물 팰은 대부분 원거리(물총 · 거품 · 물줄기 — 위력 순 Hydro Jet → Aqua Gun → Bubble Blast → Aqua Burst → Hydro Laser → Geyser Gush). 고유 기술은 Jormuntide 의 꼬리 · 몸통 치기 정도.
- 상태 이상 9종. **Soak**(젖음)는 물 공격 · 물에 잠김으로 걸려 느려지고 전기 피해 2배 · 불 피해 절반. **Stun** 은 잠깐 쓰러져 못 움직임 — 플레이어 · 중형 이상 팰은 면역. Freeze 약 3초.
- **노래 · 소리로 거는 군중 제어는 없다** — 수면 상태 이상도 없다.

## 5. 소리

- 팰은 말하지 않고 종마다 고유한 울음을 낸다(리뷰). 발성 설계 공식 자료는 「확인 못 함」.

## 세이렌에 가져온 것 (방식만)

| 팰월드에서 본 것 | 세이렌에 | 바꾼 점 |
|---|---|---|
| 다리 없는 몸 = 공중 유영 하나로 땅 · 물 이동 | 물 밖에서 허리 높이에 떠서 꼬리를 물결치며 나아간다(사용자 답 그대로) | 「왜 나느냐」 불만 → 낮게 떠서 꼬리 S 자 물결 · 천천히 떠오르내림으로 **헤엄 동작**을 보여 준다 |
| 물에서는 수면만, 잠수 문제 | 물에서는 지금의 헤엄 그대로(수면) | 잠수는 만들지 않는다 |
| 긴 몸이 지형에 끼임(Jormuntide) | 충돌은 몸통 캡슐 하나, 꼬리는 겉모습만 | 꼬리는 서버가 모른다 |
| 거점 물 필요 없음 · 거점 팰이 습격에 그냥 싸움 | 물 없는 거점에서도 방범 | 경비가 **따로 있다** — 침입자를 먼저 알리고(울음) 노래로 붙잡는다 |
| 노래 군중 제어 없음 | 홀림 노래 = **이끌림**(플레이어) · **붙잡힘**(생물) | 우리 고유 — 조건 · 시간 · 면역(귀 막음)을 데이터로. 젖은 대상에게 더 오래(속성 상태와 엮음 — Q302) |
| 말하지 않고 고유 울음 | 노래(허밍) · 울음 두 소리 | 노래 시작음이 곧 예고 — 피할 틈(3초 노래 중 10 m 밖으로) |
| 물 팰 작업 = 급수 + 1~2 | 세이렌은 방범 하나(명단 그대로) | 급수는 켈피 몫 |

## 출처 (직접 연 페이지)

- 팰월드 위키(palworld.wiki.gg): [Surfent](https://palworld.wiki.gg/wiki/Surfent) · [Jormuntide](https://palworld.wiki.gg/wiki/Jormuntide) · [Kelpsea](https://palworld.wiki.gg/wiki/Kelpsea) · [Celaray](https://palworld.wiki.gg/wiki/Celaray) · [Azurobe](https://palworld.wiki.gg/wiki/Azurobe) · [Gobfin](https://palworld.wiki.gg/wiki/Gobfin) · [Fuack](https://palworld.wiki.gg/wiki/Fuack) · [Pengullet](https://palworld.wiki.gg/wiki/Pengullet) · [Penking](https://palworld.wiki.gg/wiki/Penking) · [Elphidran Aqua](https://palworld.wiki.gg/wiki/Elphidran_Aqua) · [Suzaku Aqua](https://palworld.wiki.gg/wiki/Suzaku_Aqua) · [Lyleen](https://palworld.wiki.gg/wiki/Lyleen) · [Flying](https://palworld.wiki.gg/wiki/Flying) · [Status Effects](https://palworld.wiki.gg/wiki/Status_Effects) · [Base Raids](https://palworld.wiki.gg/wiki/Base_Raids) · [Mounted Crossbow](https://palworld.wiki.gg/wiki/Mounted_Crossbow)
- 스팀 토론: [물 팰 공중 유영 요청](https://steamcommunity.com/app/1623730/discussions/0/4361242944243010821) · [토론 2](https://steamcommunity.com/app/1623730/discussions/0/4139439021819119384) · [토론 3](https://steamcommunity.com/app/1623730/discussions/0/4203615689063845429/?l=german)
- 공략: [TheGamer — 헤엄 탈것](https://www.thegamer.com/palworld-swimming-mounts-complete-guide/) · [allthings.how — 1.0 물 탈것](https://allthings.how/palworld-1-0-the-best-water-mounts-for-crossing-the-ocean/)
- 검색 요약으로만 본 것(페이지 열지 않음): 감시대 · 거점 방어 공략, [MMOBomb 리뷰](https://mmobomb.com/palworld-things-i-love-and-hate)(울음). Game8 · Fandom 은 열리지 않았다.

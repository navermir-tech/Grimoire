# 날개 접기 조사 — 해부 · 업계 · 곤충(2026-12-02)

리깅 품질 세션이 사용자 지적(「날개를 구겨서 접는게 아니고… 진짜 생물들의 날개 접는걸 학습좀 해봐」) 뒤 한 조사 노트 넷을 그대로 옮긴 것이다. 표시 **[확인]**(원문 · 초록을 직접 읽음) · **[재인용]**(다른 글을 거쳐 봄) · **[미확인]** 과 「못 본 것」은 적은 그대로 둔다. 실제 사진 · 영상은 싣지 않고 링크만 둔다.
정리한 기준 · 시범 결과는 [리깅 가이드 「날개 접기 — 실제 새」](rigging-guide#wing-fold-real).

## 요약 · 고른 길 — 날개 접기 — 조사 요약 · 고른 길(리깅 품질, 2026-12-02)

사용자 「날개를 구겨서 접는게 아니고… 진짜 생물들의 날개 접는걸 학습좀 해봐」. 조사 세 갈래(출처 · 검증 표시는 각 노트):
「wingfold-research-anatomy.md」(새 해부 · 깃 · 막 날개) · 「wingfold-research-industry.md」(게임 · 영화 리그) · 「wingfold-research-insect.md」(곤충 · 요정 날개 — 젬냥).

### 내가 본 영상(브라우저로 멈춰 본 장면)

- 흰머리수리 내려앉아 날개 접기(YouTube Shorts 9umDsK6AMZE, 25 s): 17 s 한쪽 날개 반 접힘 — 손목을 위로 굽히고 손(첫째깃)이 아래 · 뒤로, 깃은 아직 부채지만 좁아짐. 19.5 s 날개를 거의 세워 부채가 닫히며 깃이 서로 미끄러져 포개져 넓이가 줄어듦(판이 구겨지지 않음). 22 ~ 24.5 s 다 접힘 — 날개가 옆구리에 붙은 매끈한 어두운 덩어리, 손목은 가슴 옆, 첫째깃은 몸 뒤로 숨음.
- 비둘기 깃 재배치 해설(YouTube Shorts nRKTRDaJA6I, 81 s — 해설 도식): 관절이 결합 조직으로 깃 부채 전체를 움직임(깃마다 근육이 아님), 접을 때 깃이 미끄러져 자리를 덜 차지함, 갈고리는 펼 때만 걸림, PigeonBot 은 진짜 깃 40 개를 관절 4 개로 움직임.
- 못 본 것: 맹금 접힘의 옆모습 느린 화면(찾았으나 쓸 만한 것을 못 봄), 박쥐 접힘 영상.

### 알게 된 것(근거)

1. **뼈**: 위팔 뒤 · 아래팔 앞 · 손 뒤의 Z 접힘, 팔꿈치 · 손목이 함께 움직임(Vazquez 1994). 다만 평면 경첩이 아니라 손이 면 밖으로 돌며 접힘(Stowers 2017 — 3D · 6 절 링크). 손목 굽힘 칠면조 5 ~ 123°(Sullivan 2010). 쉼 각도(도) 실측은 못 찾음.
2. **깃 — 구겨짐의 답**: 접힐 때 **깃은 휘지 않고 이웃 깃 밑으로 미끄러져 겹침이 커진다**. 위에서 본 쌓임 차례 = **안쪽이 위**: 셋째깃(맨 위) > 덮깃 > 둘째깃 > 첫째깃(가장 바깥 첫째깃이 맨 아래) — 첫째깃은 둘째깃 밑으로 들어가 끝만 보임. 깃 밑동의 탄성 조직이 손목 각에 거의 1 차로 깃 20 개를 함께 펼침 · 모음(Matloff 2020 Science — 20 : 1 덜 구동). 셋째깃 · 어깨깃 · 옆구리 깃이 접힌 날개의 위 · 몸 이음을 덮어 매끈하게.
3. **겉모습**: 몸 옆 매끈한 물방울, 손목 굽이 = 가슴 옆, 첫째깃 끝이 꽁지 위(긴 날개 — 송골매는 꽁지 끝까지, 둥근 날개 매류는 못 미침). 짧고 둥근 날개(닭 · 꿩)는 옆구리에 짧게.
4. **업계**: 깃(또는 깃 묶음)마다 **단단한 카드 + 밑동 피벗 뼈 하나(가중치 1)**, 층으로 쌓아 미끄러지게, 손목 · 팔꿈치 각으로 부채를 자동(드리븐 · 펼침 ↔ 접힘 두 자세 보간). DreamWorks 『The Wild Robot』(SIGGRAPH 2025 — 깃 관절을 「접힘 면」에 붙이고 몸 충돌), Auto-Rig Pro 날개(구간마다 깃 수 · 층 수 · 접힘 동작), 마켓 사랑앵무 168 뼈. 한 장 살갗을 구부리는 방식은 아무도 안 씀. 모프 · 메시 바꿔 끼우기만으로는 중간 자세가 녹아 보임.
5. **막 날개**: 박쥐 — 손가락이 모이며 막의 엘라스틴이 주름을 만들어 스스로 접힘(Cheney 2015 · 2017). 날다람쥐 — 손목 연골 막대, 쉴 때 막이 옆구리로 당겨짐. **곤충 · 요정(젬냥)** — 막은 쉴 때 판판함(맥이 뼈대), 접기는 **뿌리에서 돌리기만**, 앞날개가 위에 덮임, 부채처럼 벌린 채 쉬는 곤충은 없음.

### 지금 길이 안 되는 까닭

Tripo 날개는 깃이 한 장으로 붙은 판이다. 뼈 셋(위팔 · 아래팔 · 손)으로 꺾으면 판이 손목 · 팔꿈치에서 접히며 **깃이 서로 미끄러질 수 없어 판 속에서 겹쳐 뭉개진다**(찢어짐 10 ~ 60 이 그 자국). 실제 날개는 접힐수록 깃의 겹침이 커지는데(면적이 줄어듦) 한 장 판은 면적이 그대로라 남는 넓이가 주름 · 구김이 된다. → 뼈 · 무게 · 접는 각도로는 고칠 수 없다.

### 고른 길: 가 — 접히게 설계한 깃 날개(깃마다 뼈 · 부채 구동)

- **깃 카드를 만든다**(블렌더 파이썬 생성기): 첫째깃 10 · 둘째깃 10 ~ 12 · 셋째깃 3 · 덮깃 두 줄(큰 덮깃 · 가운데 덮깃 — 깃보다 짧은 판). 카드마다 얇은 두 면 판(앞뒤 가장자리 두께), 밑동은 뼈 위.
- **자리 · 길이 · 색은 지금 Tripo 날개에서**: 편 날개(지금 메시 자세)의 뒤 가장자리 윤곽까지 깃 길이를 재고, 깃 정점을 원래 날개 겉면에 투영해 **그 UV 를 그대로** 쓴다 → 텍스처 · 재질(SpeciesMI)을 바꾸지 않고 같은 색 · 무늬.
- **뼈**: 깃마다 밑동 회전 뼈(가중치 1 — 섞지 않음), 부모 = 손(첫째깃) · 아래팔(둘째 · 셋째 · 덮깃). 원래 날개 판은 몸에서 지운다(어깨 둘레 덮깃 띠는 몸에 남기고 이음을 덮깃 카드로 덮음).
- **접힘 = 부채 닫기**: 날개 접기(0 ~ 1)에 따라 깃 각을 편 각 ↔ 접힌 각으로 보간(Matloff — 손목 각에 1 차). 접힌 각은 깃이 부모 뼈와 나란히 모이고 **안쪽 깃이 위(층 간격)** 로 쌓이게. 뼈 Z 접힘은 지금처럼(위팔 뒤 · 아래팔 앞 · 손 뒤) + 손의 면 밖 비틀림.
- **뼈 수**: 날개 하나 ~ 30(맹금) → 새 하나 60 ~ 90 + 몸 30 = 90 ~ 120. 언리얼 PC 한도 256 안, 먼 LOD 에서 깃 뼈를 뺌(Bones to Remove).
- **판정을 바꿈**: 찢어짐 · 날개 벌림에 더해 **깃 차례(첫째깃이 둘째깃 밑 — 위에서 본 깊이 차례로 셈)**, **깃끼리 뚫고 지나감 0**(카드 사이 거리), 접힌 날개 겉이 매끈한지(옆 · 위 윤곽) — 구겨진 판이 보이면 실패.
- 나(접힘 · 편 메시 바꿔 끼우기)와 다(모프)는 중간 자세가 녹아 보여 버림. 먼 거리 장식 새에만.
- **생성기는 리깅 세션이 쓴다**(뼈 · 부채 구동 · 동작과 한 몸이라). 생물 3D 는 깃 색 · 모양 검수, 필요하면 깃 모양(끝 둥글기 · 뾰족함) 값을 종별로 정해 준다.

### 젬냥 날개 여섯 · 볼퍼팅어

- 젬냥: 쉼 자세를 **천막 쌓기**로(곤충 — 날개 판을 판판히 둔 채 뿌리에서만 돌려 등 위에 지붕처럼 겹침, 위 날개가 바깥 · 위, 벌어진 부채 없음). 펴기 · 접기는 뿌리 회전만, 아래 날개부터 접고 위 날개가 마지막에 덮음. 날개 판 안 뼈(.001 · .002)는 쉼 · 접힘에서 0.
- 볼퍼팅어 비막: 따로 판 메시(요구서 넷) + 다리 벌림 — 박쥐처럼 막이 주름질 필요는 접힘 끝에서만(모프 한 둘).

## 새 · 박쥐 · 날다람쥐 해부 — 실제 새 · 박쥐 · 날다람쥐는 날개를 어떻게 접나 — 자료 조사 (2026-12-02)

목적: 「구겨진」 접힌 날개(한 장짜리 깃 판을 뼈 셋으로 꺾음)를 다시 짜기 위해 실제 해부 · 깃 동작을 원 자료로 확인.
표기: **[확인]** = 출처 본문 · 초록에서 직접 확인, **[2차]** = 보도 · 블로그 · 위키 등 2차 자료, **[미확인]** = 찾지 못했거나 내 추론.
대부분 논문은 전문(PMC · 학회 사이트)이 막혀(403 · reCAPTCHA) 초록 · 색인 레코드 · 보도로 확인했다. 그 점을 각 줄에 적었다.

---

### 1. 뼈대가 접히는 방식

#### 1-1. Z 자 접기와 팔꿈치 · 손목 연동
- 날개 뼈는 위팔(상완골 humerus) → 아래팔(요골 radius + 척골 ulna, 나란히 놓인 두 막대) → 손(손목뼈 + 손허리손목뼈 carpometacarpus, 손가락뼈 몇 개).
  쉬는 자세에서 위팔은 몸 옆을 따라 **뒤로**, 아래팔은 **앞으로** 되접히고, 손은 다시 **뒤로** 꺾여 아래팔 옆에 겹친다 → 옆에서 보면 Z(또는 N) 자. [2차 — 아래 Coues 설명과 해부 일반론. 「Z」라는 표현을 쓴 1차 문헌은 못 찾음]
- **팔꿈치 · 손목은 함께 움직인다.** 아래팔의 두 막대가 서로 조금씩 미끄러지며 하나는 밀고 하나는 당겨, 손목을 어깨 쪽으로 접으면 손도 팔꿈치 쪽으로 접힌다. Coues(1884) 는 날개의 어느 부분도 나머지를 함께 열고 닫지 않고는 움직일 수 없다고 적었다. [확인 — 그림 설명문]
  https://etc.usf.edu/clipart/70000/70018/70018_duckwingbone.htm
- Vazquez(1994, Zoomorphology 114:59–71): 팔꿈치를 굽히면 「drawing parallels(평행자)」 기구 + 척측 손목 굽힘근(flexor carpi ulnaris) 이 손목을 **자동으로** 굽힌다. 이 연동은 뼈 형태에 드러나 화석에서도 읽힌다. [확인 — 초록 · 서지 레코드만]
  https://link.springer.com/doi/10.1007/BF00574915
  https://scilit.com/publications/6d200d168fbc13af057c6efe5d0bb8db
- Stowers, Matloff & Lentink(2017, J R Soc Interface 14:20170224): 비둘기 날개 뼈 운동을 측정하니 경로가 **강하게 3 차원**이라 해부 평면에 놓이지 않음 → 1839 년부터 쓰던 평면 「drawing parallels」 설명은 기각. μCT 7 자세 × 비둘기 3 마리에서 손목뼈 둘, 특히 **미끄러지는 척골측 손목뼈(ulnare)** 가 접기에 기여. 4 절 링크는 잠기거나 요골 · 척골이 교차해야 해서 비현실적이고, **6 절 링크**(요골 · 척골 평행 + ulnare 미끄러짐)가 측정 운동을 정확히 재현. [확인 — 초록(Europe PMC 레코드)]
  https://pubmed.ncbi.nlm.nih.gov/28794161/ (DOI 10.1098/rsif.2017.0224)
  https://rs.figshare.com/collections/Supplementary_material_from_How_pigeons_couple_three-dimensional_elbow_and_wrist_motion_to_morph_their_wings_/3832504
  → **리깅 시사점**: 손은 평면 안에서만 접히지 않는다. 접힐 때 손(날개 끝)이 위아래로도 돌아 몸 쪽에 붙는다 — 한 축 회전만으로는 부족. 정확한 비틀림 각은 전문을 못 읽어 [미확인].
- Baliga, Szabo & Altshuler(2019, Science Advances): **61 종** 모두 팔꿈치 · 손 운동을 근골격 연동으로 짝지을 수 있음(「linkage trajectory」). 완전히 접은 상태에서 팔꿈치를 최대로 폈다가 되접는 동작을 6 회 · 약 0.5 Hz 로 측정. 무거운 종일수록 굽힘 · 비틀림 범위가 좁음. 비행 중에는 완전 펼침을 거의 쓰지 않음. [확인 — PMC 본문]
  https://pmc.ncbi.nlm.nih.gov/articles/PMC6810231

#### 1-2. 손목(접힌 날개의 「굽이」) 관절
- Sullivan 외(2010, Proc R Soc B 277:2027–2033): 새의 손목은 **척골 쪽으로만** 크게 꺾여(외전) 날개를 완전히 접을 수 있다. 칠면조 측정값: 최소 외전 약 **5°**(더 펴지지 않음), 최대 외전 약 **123°**(손허리뼈가 손목뼈에 닿아 멈춤). 날개 접기에는 큰 손목 외전이 필요. [확인 — PMC 본문]
  https://pmc.ncbi.nlm.nih.gov/articles/PMC2880093
  → 해석: 손은 펼친 날개에서도 아래팔과 일직선이 아니며, 접힐 때 아래팔 축에서 최대 약 120° 넘게 꺾여 아래팔 옆에 거의 나란히 겹친다(칠면조 기준). [수치 확인, 「거의 나란히」는 추론]

#### 1-3. 관절 각도 수치 (찾은 것 · 못 찾은 것)
- **쉬는 자세의 팔꿈치 · 손목 각도(°)를 명시한 1 차 자료는 찾지 못함.** [미확인] Stowers 2017 · Baliga 2019 보충자료에 있을 가능성이 높으나 전문 접근 실패.
- 송골매(Falco peregrinus) 골격 CT 기반 단순 4 절 모델(Tang 외 2024, PLoS One 19:e0299982): 완전 펼침을 0° 로 놓고, 팔꿈치 반 펼침 15.54° / 「완전 수축」 37.18°, 손목 22.84° / 55.65°. **주의**: 이는 비행 중 모핑(활강 · 급강하 날개 오므림) 범위 모델 값이지 앉아서 완전히 접은 자세가 아니다. [확인 — PMC 본문, 해석 주의]
  https://pmc.ncbi.nlm.nih.gov/articles/PMC10986943/
- 비둘기 운동학 최적화 경계(Shen 외 2024, Biomimetics 9:555): 손목 yaw 90°~240° 등 — 측정값이 아닌 탐색 경계. [확인, 쓸모 낮음]
  https://pmc.ncbi.nlm.nih.gov/articles/PMC12068018/
- 각도 정의(Wong 외 2025, J R Soc Interface): 팔꿈치 = 상완골 · 요골 사이 예각, 손목 = 척골 · 손허리손목뼈 사이 예각. [확인]
  https://zoology.ubc.ca/article/publication/j-c-m-wong-et-al-journal-royal-society-interface

#### 1-4. 접혔을 때 손목 위치 · 날개 끝 위치
- 손목(「bend of the wing」)은 접힌 날개의 맨 앞, 어깨 · 가슴 옆에 오고, 깃 끝(첫째날개깃)은 꼬리 쪽을 향한다. [2차 · 일반 해부 — 위치를 수치로 준 자료는 못 찾음]
- 관련 깃: 쉬는 참새목에서 작은 · 가장자리 덮깃은 보통 **어깨깃 · 옆구리깃(scapular · side feathers)에 가려** 안 보이고, 경계 자세로 날개를 몸에서 띄울 때만 드러난다(Sibley 도해 설명). [2차]
  https://swartzentrover.com/cotor/Photos/Hiking/Birds/BirdPages/Anatomy/Anatomy.htm
- **날개 끝 vs 꼬리 끝**: 맹금 식별에서 「앉은 새의 날개 끝이 꼬리 끝 대비 어디 오는가」가 표준 식별 형질. 아메리카 대륙 매류 중 앉았을 때 날개 끝이 꼬리 끝에 닿는 것은 **송골매뿐**(W.S. Clark, Raptor Research Foundation 기법 매뉴얼 2 장). → 매(장익형)는 꼬리 끝 근처, 수리매 · 새매류는 꼬리 끝에 한참 못 미침. [확인 — 매뉴얼 본문 · 그림 설명]
  https://raptorresearchfoundation.org/wp-content/uploads/2023/02/Techniques_Manual_Chapter-2.pdf
  (새매류=둥근 날개 · 긴 꼬리, 말똥가리류=둥근 날개 · 짧은 꼬리, 매=뾰족한 날개: https://www.allaboutbirds.org/news/id-tips-for-raptor-watching-season-use-tail-and-wing-shape )
- 양 날개 끝이 꼬리 위에서 **엇갈리는지**: 종마다 다름(칼새 · 제비 등 장익형에서 흔하다고 알려짐). 이를 직접 서술한 자료는 못 찾음. [미확인]

---

### 2. 접을 때 깃은 어떻게 움직이나

#### 2-1. 겹침 순서 (등 쪽에서 본 위 · 아래) — 핵심
- 규칙: **안쪽(몸 쪽) 깃이 바깥쪽 깃 위에 얹힌다.**
  - 청둥오리 날개 연구 인용: 첫째날개깃 1~9 번 각각의 배 쪽 면이 다음(더 바깥) 첫째날개깃의 등 쪽 면 위에 겹침(10 번은 11 번과 안 겹침). 즉 P1 이 P2 위, P2 가 P3 위 … [2차 — 검색 요약으로만 확인, 원 논문 제목 · 저자 미확인(SORA 링크가 리디렉트로 막힘)]
    https://sora.unm.edu/sites/default/files/journals/condor/v063n05/p0365-p0385.pdf
  - Sibley 도해 설명(참새목 접힌 날개): **셋째날개깃(tertials)이 맨 위, 가장 안쪽 셋째날개깃이 가장 높고, 가장 바깥 첫째날개깃이 더미 맨 아래**. 날개깃은 바깥 깃판 가장자리만 보인다. [2차 — Sibley Field Guide 그림을 옮긴 개인 페이지]
    https://swartzentrover.com/cotor/Photos/Hiking/Birds/BirdPages/Anatomy/Anatomy.htm
  - 접히면 첫째날개깃이 둘째날개깃 **밑으로** 들어가, 접힌 날개에서 보이는 면은 대부분 둘째날개깃이고 첫째날개깃은 끝만 뒤로 삐져나와 날개의 뾰족한 뒤끝을 만든다. [2차 — 텀블러 그림 해설(kedreeva), 위 Sibley 순서와 일치]
    https://www.tumblr.com/wingreference/tagged/feathers
- 정리(등 쪽에서 위 → 아래): 어깨깃(scapulars, 몸에서 남) ≥ 셋째날개깃(안쪽이 위) > 큰 · 중간 · 작은 덮깃(둘째날개깃 뿌리 덮음) > 둘째날개깃(안쪽 S 가 위, S1 이 아래) > 첫째날개깃 덮깃 · 작은날개(alula) > 첫째날개깃(P1 이 위, 가장 바깥 P 가 맨 아래). [위 2 차 자료 종합 + 내 정리. 덮깃 · 어깨깃의 상대 높이는 미확인]
- 각 깃은 등 쪽에서 **바깥 깃판(앞 가장자리)** 만 드러나고 안쪽 깃판은 옆 깃에 덮인다 — 접힌 날개에 비늘처럼 엇갈린 가장자리 줄이 보이는 이유. [2차 — Sibley 설명 「only the outer edges of the remiges are visible」]

#### 2-2. 깃 뿌리를 잇는 조직 — 뼈가 움직이면 깃이 저절로 펼쳐지고 모인다
- 깃촉(calamus)은 인대로 날개뼈에 단단히 붙고, 두꺼운 힘줄 띠 **뒤날개막(postpatagium)** 이 날개깃을 붙잡아 받친다(Podulka 외 2003, Cornell 조류학 교재 인용). [2차 — Wikipedia]
  https://en.wikipedia.org/wiki/Flight_feather
- Matloff 외(2020, Science 367:293–297, DOI 10.1126/science.aaz3358): 깃 뿌리의 **탄성 결합조직**이 골격이 움직일 때 겹친 깃을 수동으로 재배치. 비둘기 날개깃 20 장 각도가 **손목 각도에 거의 선형**으로 따라감 → 손목 하나가 깃 20 개를 움직이는 20:1 「저구동(underactuated)」 구조. [확인 — 초록 + SICB 초록 + 보도]
  https://www.eurekalert.org/news-releases/753268
  https://sicb.org/?p=8305
- Chang 외(2020, Science Robotics 5:eaay1246, PigeonBot): 깃 40 장(첫째 20 + 둘째 20)을 **손목 · 손가락 두 관절만** 흉내 내서 다 움직임. [2차 — 검색 요약]
  https://techcrunch.com/2020/01/16/pigeonbot-brings-flying-robots-closer-to-real-birds
- Hieronymus(2016, J Anat 229:631–656, DOI 10.1111/joa.12511): 비둘기 해부 · 조직 검사로 **작은 평활근 다발**이 아래팔 위 덮깃(deck feathers)을 척골에 잇고, 손 부위 큰 날개깃 사이 연결의 대부분을 이룸을 발견. 이 평활근이 **접힌 날개 자세를 적은 에너지로 유지**하게 돕는다고 제안. 근육 · 인대 연결 패턴이 날개 면 모양을 수동으로 안내. [확인 — 초록(Europe PMC)]
  https://pubmed.ncbi.nlm.nih.gov/27320170/
- 백악기 새 화석(Navalón 외 2015, Sci Rep 5:14864): 뒤날개막 안 줄무늬 다발이 **각 깃촉 가운데에 비스듬히** 붙음. 이 인대 · 탄성 힘줄 · 평활근 체계가 현생 조류와 매우 비슷. [2차 — 검색 발췌]
  https://pmc.ncbi.nlm.nih.gov/articles/PMC4594305
- 「ligamentum elasticum」·「interremigial ligament」 이라는 용어로 경로(어디서 어디까지)를 서술한 원문은 찾지 못함 — 검색 발췌 한 줄(「모든 첫째 · 둘째날개깃 뿌리를 잇는 인대」)뿐. [미확인]

#### 2-3. 방향성 잠금(「방향성 벨크로」) — Matloff 2020
- 겹친 두 깃 사이: **밑에 깔린 깃**의 엽상 섬모(lobate cilia) 수천 개가 **위에 얹힌 깃**의 갈고리 잔가지(hooked rami)에 확률적으로 걸림. [2차 — 보도 요약]
- **펼칠 때**(깃이 서로 미끄러져 벌어질 때) 걸려서 틈을 막고, **접을 때**(겹침이 늘 때) 저절로 풀림 → 접기는 저항 없이 깃이 서로 밑으로 미끄러져 들어감. 펼침 방향에서만 깃이 서로 「끝 멈춤」 역할. [확인 — 초록 · SICB 초록]
  https://physicstoday.aip.org/news/microstructures-of-a-feather-lock-together
- 비둘기 외 12 종 이상(매 · 물수리 등)에서 확인, **올빼미는 없음**(소리 없는 비행). [2차]
  https://www.eurekalert.org/news-releases/753268
- → **리깅 시사점**: 실제 깃은 접힐 때 서로 **관통하거나 휘지 않고 「밑으로 미끄러져 겹침이 늘어난다」**. 한 장짜리 판을 뼈 셋으로 꺾으면 이 미끄러짐이 없으니 구겨질 수밖에 없다 — 깃 단위(또는 깃 묶음 단위) 판을 따로 두고 손목 각도에 선형으로 깃 각도를 묶는 구조가 실제와 같다.

#### 2-4. 셋째날개깃 · 어깨깃 · 덮깃의 역할
- 셋째날개깃: 뼈에 붙지 않는 「진짜」 셋째날개깃은 **접힌 첫째 · 둘째날개깃의 전부나 일부를 덮는 보호 덮개**(Ferguson-Lees & Christie 2001). 참새목은 가장 안쪽 둘째날개깃 셋이 같은 역할. [2차 — Wikipedia] 셋째날개깃은 접힌 날개에서 첫째날개깃 **뿌리**를 덮는다(BTO). [2차]
  https://en.wikipedia.org/wiki/Flight_feather
- 도요 · 물떼새류: 접으면 셋째날개깃이 **첫째날개깃을 거의 다 덮고**, 쉴 때 등이 아니라 꼬리 위에 얹힘. 어깨깃 두 무리가 느슨히 늘어져 날개 대부분을 덮음; 둘째 · 첫째날개깃은 거의 또는 전혀 안 보임. [2차]
  https://www.birdsoutsidemywindow.org/2009/12/04/anatomy-secondaries-and-tertials/
  https://swartzentrover.com/cotor/Photos/Hiking/Birds/BirdPages/Anatomy/Anatomy.htm
- 덮깃: 큰 날개깃 하나마다 큰덮깃 하나, 그 위에 더 작은 중간덮깃 … 앞 가장자리의 아주 작은 덮깃까지 층층이 깃 뿌리를 덮는다(Sibley 블로그). 날개 위 · 아래 모두 최소 한 층. [2차]
  https://www.goodreads.com/author_blog_posts/2205157-all-wings-are-the-same-in-some-ways
- 깃 개수: 첫째날개깃 보통 9~11(참새목 10), 둘째날개깃 6(벌새)~40(일부 앨버트로스), 날개가 긴 종일수록 많음. [2차 — Wikipedia]

---

### 3. 쉬는 새의 접힌 날개 겉모습

#### 3-1. 공통
- 접힌 날개는 몸 옆구리를 따라 앞(손목) 이 둥글고 뒤(첫째날개깃 끝) 가 뾰족한 **길쭉한 물방울 · 잎 모양**; 앞쪽 위는 어깨깃, 아래 · 앞은 가슴 옆 · 옆구리깃이 덮어 날개와 몸의 경계가 매끈하게 이어진다. [2차 · 종합 — 「물방울」이란 표현은 내 묘사]
- **첫째날개깃 돌출(primary projection)**: 접힌 날개에서 첫째날개깃이 셋째날개깃 끝 너머로 나온 길이. 셋째날개깃 대비 첫째날개깃이 길수록 돌출이 큼(장거리 이동 · 장익형). 예: 버들솔새는 큼, 검은다리솔새는 작음; 영국 기본 밭종다리류는 거의 없음. 이와 별개로 **wing projection** = 옆에서 볼 때 날개가 꼬리 너머로 나온 길이. [확인 — BTO 현장 식별 글(검색 발췌)]
  https://ociweb.bto.org/sites/default/files/field_craft_bto_news_summer_2024.pdf
- Sibley: 동부 파랑새는 홈 파인 첫째날개깃이 셋째날개깃 끝 바로 너머, 산파랑새는 그 중간쯤 — 돌출 안의 깃 끝 간격도 종 특징. [2차 — 검색 발췌]

#### 3-2. 장익형 (맹금 · 왜가리)
- **매(송골매)**: 앉으면 날개 끝이 꼬리 끝에 닿음(위 1-4). 급강하 시 날개를 거의 몸에 붙일 만큼 접음. [확인 — RRF 매뉴얼]
- **말똥가리 · 새매류**: 둥근 날개 → 날개 끝이 꼬리 끝에 못 미침; 새매류는 꼬리가 길어 차이가 더 큼. [확인 — 형태 / 날개 끝-꼬리 비율 일반은 RRF 매뉴얼이 형질로 언급]
- 썬더호크 · 썬더버드(맹금형) 적용: 매형이면 날개 끝 ≈ 꼬리 끝, 수리 · 말똥가리형이면 꼬리 끝보다 짧게. [추론]
- **왜가리 · 백로**: 날개는 넓고 길며 손가락처럼 갈라짐(Audubon 형태 분류: 넓음 · 갈라짐 · 김 · 뾰족, 꼬리 짧음). 날개깃이 나머지 날개보다 뚜렷이 짙음(왜가리). 어깨깃이 길고 창 모양으로 등 위에 늘어짐(Coues 1884 왜가리 묘사). [확인 — 각 페이지]
  https://www.audubon.org/field-guide/bird/great-blue-heron
  https://www.pugetsound.edu/great-blue-heron
  - 꼬리가 짧아 접힌 날개 끝이 꼬리와 거의 같은 길이까지 오거나 덮는다는 식별 서술은 **찾지 못함**. 사진 관찰로는 그런 경향이 있으나 [미확인]. 넓은 날개를 접으면 긴 둘째날개깃 다발이 옆구리를 크게 덮는 「망토」 모양이 되는 것도 [미확인 · 관찰 기반].

#### 3-3. 짧고 둥근 날개 (닭 · 꿩류, 물총새)
- 꿩 · 자고새(닭목)는 **타원형(짧고 둥근) 날개** — 순간 이륙용. [2차 — Wikipedia Bird wing]
  https://en.wikipedia.org/wiki/Bird_wing
- 닭 날개 용어: 날개 활(wing bow, 어깨깃과 날개띠 사이 짧은 덮깃), 날개띠(wing bar, 둘째날개깃 뿌리 덮는 짧은 깃), 첫째날개깃(가장 길고 바깥), 둘째날개깃(안쪽). [2차 — Wikipedia]
  https://en.wikipedia.org/wiki/List_of_poultry_feathers
  - 닭이 쉴 때 첫째날개깃이 둘째날개깃 밑에 완전히 숨고 날개 전체가 옆구리 · 등 깃 속에 「끼워지는」 모습은 가금 해부 자료에서 직접 서술을 **못 찾음**. 일반 규칙(2-1)으로는 그렇게 된다. [미확인]
- 물총새: 성조 날개 길이 평균 **78.8 mm**(76–82, n = 607, BTO 표지 자료), 몸길이 16–19.5 cm. 형태 서술은 자료마다 「길고 둥근」(메릴랜드 확장 서비스) vs 「좁고 뾰족」(Audubon, 북미 띠물총새) 으로 엇갈림. 짧은 꼬리 · 큰 머리의 앞무거운 몸. [확인 — 수치 BTO, 형태 서술 불일치]
  https://www.bto.org/understanding-birds/birdfacts/kingfisher
  https://extension.umd.edu/resource/woodland-wildlife-spotlight-belted-kingfisher
  https://www.audubon.org/birds/belted-kingfisher
  - 앉은 물총새의 날개 끝이 꼬리 어디까지 오는지 서술은 **못 찾음**. [미확인]

---

### 4. 막 날개 (박쥐 · 날다람쥐)

#### 4-1. 박쥐
- 날개막 구역: 몸~5 번째 손가락 = 옆구리막(plagiopatagium), 2~5 번째 손가락 사이 = 손가락막(dactylopatagium). 엄지는 날개 앞 가장자리에 발톱으로 따로 남음. [2차]
  https://animaldiversity.org/collections/mammal_anatomy/bat_wings/
- 쉬는 자세: 일부 손가락(특히 **3 번째**)이 비행하지 않을 때 **접혀 넘어가고**, 날개는 촘촘히 접히거나 몸 아랫면을 일부 감싼다(Britannica). [2차 — 검색 발췌, 페이지 403]
  https://www.britannica.com/animal/bat-mammal/Form-and-function
- 한 표본 해부 기록: 막이 아래팔 밑, 몸에 붙어 접히고, 연한 안쪽 날개는 몸 옆 오목한 곳에 숨고 끝은 옆구리 작은 주머니에 들어감; 3 · 4 번째 손가락의 둘째 마디가 몸을 따라 **뒤로 젖혀짐**. 관절 형태 때문에 이 방식으로만 접힘. [2차 — 단일 표본, 검색 발췌(뉴질랜드 학술 문헌, 페이지 접근 실패)]
  https://nzetc.victoria.ac.nz/tm/scholarly/tei-Vic28Zool-t1-body-d2-d0.html
- 292 종 조사: 날개 접는 방식이 종마다 크게 다르고 날개 모양과 연관. [2차 — SICB 초록 제목 · 발췌]
  https://sicb.org/?p=26936
- **탄성섬유와 주름** — Cheney, Konow, Bearnot & Swartz(2015, J R Soc Interface 12:20141286, 「A wrinkle in flight」): 날개 피부 속 큰 엘라스틴 섬유가 주변 막에 **주름**을 만든다. 미리 늘어난 섬유가 덜 늘어난 바탕을 눌러 주름이 생기고, 날개를 펴면 주름이 펴진다. 바탕은 막 평면에서 등방성이며 높은 응력을 지고, 섬유는 낮은 응력에서만 일하며 방향성을 준다. 이 배열이 큰 늘음과 **스스로 접히고 포개지는(self-folding / self-packing)** 성질을 준다. 종별 패턴: Glossophaga 는 날개 길이 방향 섬유 → 길이 방향 주름, Tadarida 는 두 방향 섬유 → 비스듬한 주름. [확인 — 초록(Europe PMC) + 인용 논문 발췌]
  https://eprints.soton.ac.uk/471787 (관련), DOI 10.1098/rsif.2014.1286
- Cheney, Allen & Swartz(2017, J Anat 230:510–523): **17 과 130 종** 모두 옆구리막 · 손가락막에 엘라스틴 다발(지름 수십~수백 μm). 주로 **날개 길이 방향(몸 → 끝)**, 곧 접고 펴는 축을 따라 달림; 큰박쥐과는 ±45° 격자, 일부는 벌집 모양. 손가락 근처에서 갈라지고 합쳐지며 관절로 모임. 엘라스틴은 길이 2 배 넘게 늘고 저장 변형 에너지의 약 90 % 를 돌려줌. 날개 피부 두께 약 **10 μm**(몸통 피부 75–190 μm, 6 g 박쥐). 다발이 날개 접기 · 펴기를 돕는다는 가설 지지. [확인 — PMC 본문]
  https://pmc.ncbi.nlm.nih.gov/articles/PMC5345682
  → **리깅 시사점**: 박쥐 막은 접혀도 「구겨지지」 않고 손가락 사이에서 **길이 방향 잔주름**으로 줄어든다. 손가락 뼈를 모으면 막은 손가락 사이 부채꼴 주름(접부채)으로, 몸 쪽 막은 몸 옆으로 당겨져 접힘.

#### 4-2. 날다람쥐 (그리고 하늘다람쥐류)
- 털 난 활공막이 **손목에서 발목까지**. 손목에서 뻗는 연골 돌기 **styliform cartilage(송곳 연골)** 는 날다람쥐에만 있고, 활공 때 위로 세워 손과 함께 「날개 끝」을 만들며 그 각도로 공력 조절. 손목이 막 팽팽함을 바꿈. 최장 활공 90 m. [2차 — Wikipedia]
  https://en.wikipedia.org/wiki/Flying_squirrel
- Thorington, Darrow & Anderson(1998, J Mammal 79:245–250): 날개 끝을 손목 연골로 펴는 유일한 활공 포유류. 펴는 기구: 낫 모양 뼈(falciform) → 송곳 연골 인대 + 척측 손목 굽힘근(속에 따라 다름). 활공막은 손목에서 연골이 받치고, 쉴 때는 **몸 쪽으로 접혀 들어가며** 그 접기는 아마 피부근(transversus cutaneus, humerodorsalis I) 이 한다. [2차 — 검색 발췌, PDF 403]
  https://repository.si.edu/bitstream/handle/10088/4758/VZ_rwt3.pdf
- 송곳 연골은 1981 연구에서 막 면적을 늘리되 몸 크기에 등비로 커짐. 기원은 털쥐 · 나무다람쥐 손목 연골(하이포테나) 설 vs 콩알뼈(pisiform) 설; 2016/17 연구는 둘 다 있음을 확인. [2차]
  https://www.pubmed.gov/27611816/
  https://repository.si.edu/server/api/core/bitstreams/be421adb-b280-4dfd-9da4-59335cd5884f/content
- 쉴 때 송곳 연골이 아래팔 옆(척측)으로 눕는지 · 막이 옆구리 주름 하나로 들어가는지 정확한 서술은 **못 찾음**. 사진상 막은 네 다리를 몸 밑에 모으면 옆구리를 따라 늘어진 털 접힘(주름 띠)이 된다 [미확인 · 관찰 기반].

---

### 5. 다시 설계할 때 바로 쓸 정리 (자료 → 리깅)

1. 뼈: 위팔 뒤로 · 아래팔 앞으로 · 손 뒤로(Z). 팔꿈치와 손목은 **연동**(한쪽만 굽히지 않는다). 손은 평면 밖으로도 돈다(Stowers 2017). 손목은 척골 쪽으로 최대 ~120° 꺾임(칠면조).
2. 깃: 한 장 판이 아니라 **겹친 깃 더미**. 안쪽 깃이 바깥 깃 위(셋째 > 둘째 > 첫째, 첫째날개깃 안에서도 P1 위 · P10 아래). 접으면 깃이 **바로 밑 깃 아래로 미끄러져** 겹침이 늘 뿐 휘지 않는다. 깃 각도는 손목 각도에 **선형**으로 따라간다(Matloff 2020).
3. 겉모습: 보이는 것은 셋째날개깃 · 덮깃 · 둘째날개깃 바깥 가장자리 + 첫째날개깃 끝(돌출). 어깨깃 · 옆구리깃이 위 · 아래 경계를 덮어 매끈. 매형은 날개 끝 ≈ 꼬리 끝, 둥근 날개(말똥가리 · 새매 · 닭 · 꿩)는 꼬리 끝보다 짧게.
4. 막: 박쥐는 손가락을 모으면 막이 길이 방향 잔주름으로 줄어든다(엘라스틴). 날다람쥐는 송곳 연골 + 피부근으로 막이 몸 쪽으로 당겨진다.

### 못 찾은 것 / 확인 필요 (요약)
- 쉬는 자세 팔꿈치 · 손목 각도 수치(Stowers 2017 · Baliga 2019 보충자료 후보) — 전문 접근 실패.
- 청둥오리 첫째날개깃 겹침 원 논문의 제목 · 저자(Condor 63권 5호 365–385 쪽으로 추정).
- 「ligamentum elasticum / interremigial ligament」 경로 원문 서술(Lucas & Stettenheim 1972 · Proctor & Lynch 1993 · Videler 2005 는 온라인 본문 접근 불가로 확인 못 함).
- 왜가리 · 물총새 · 닭의 앉은 자세에서 날개 끝-꼬리 관계를 수치로 준 자료.
- 날개 끝이 꼬리 위에서 엇갈리는 종 목록.

## 게임 · 영화 업계 — 접히는 새 날개 — 게임 · 영화 업계 조사 메모 (2026-12-02, 웹 조사만)

목적: Tripo 한 장 판 날개를 뼈 3 개(위팔 · 아래팔 · 손)로 접으면 깃이 구겨진다. 업계가 "진짜 새처럼 접히는 날개"를 어떻게 만드는지 정리하고, 블렌더 파이썬으로 새 14 종을 절차 생성하는 우리 파이프라인에 맞는 방식을 권한다.
표기: **[확인]** = 출처 본문에서 확인, **[미확인]** = 출처를 못 찾았거나 추정, **[제안]** = 우리 쪽 판단.

---

### 0. 한 줄 결론

- 업계 공통 원리: **깃 하나(또는 깃 묶음) = 단단한 판 하나 + 깃뿌리에 피벗**, 깃들이 **서로 미끄러져 겹치게** 하고, 깃 펼침 · 접힘은 **손목 · 팔꿈치 각도에서 자동으로 나눠 주는 "부채(fan)" 드라이버**로 돌린다. 한 장 피부를 3 뼈로 구부리는 방식은 게임에서도 영화에서도 접힘 품질이 안 나온다(아래 1 · 2 절).
- 우리 권고 **[제안]**: 원본 메시에서 색을 옮긴 **깃 띠(카드) 메시를 절차 생성**, 깃 카드마다 뼈 1 개(가중치 1.0, 섞지 않음), 블렌더 안에서 부채 드라이버로 접기를 자동화하고 **동작마다 구워서(bake) glTF 로 내보낸다**. 날개 하나 깃 뼈 약 12 ~ 18 개, 새 한 마리 총 60 ~ 90 개. UE5 PC 에서 문제 없는 범위(5 절).

---

### 1. 깃 단위 리그(feather-level rig)

#### 1.1 생물학 근거 — 왜 "손목 각도에 비례한 부채"가 맞는가
- 비둘기 날개 측정에서 깃 위치가 **손목 각도에 대략 선형으로** 따라 움직이고, 깃 사이 배분은 깃뿌리의 탄성 결합 조직이 **수동으로** 해 준다(뼈가 움직이면 깃이 저절로 재배분되는 저구동 시스템). 이웃 깃은 갈고리 미세구조로 펼침 방향에서 서로 걸린다. **[확인]**
  - Matloff 외 2020, *Science* 367:293 (DOI 10.1126/science.aaz3358). 요약: https://www.engineering.iastate.edu/~shermanp/AERE355/AERE331/How%20feathers%20stay%20together%20Standord%201_17_20.pdf , https://physicstoday.aip.org/news/microstructures-of-a-feather-lock-together
  - 팔꿈치 각도와의 관계는 요약문에 없음 **[미확인]**.
- → 리그로 옮기면: 각 칼깃(primary)의 회전 = 손목 각도 × 깃별 계수(바깥 깃일수록 작게/크게). 이것이 업계 "fan" 속성의 생물학적 정당화다 **[제안]**.
- 접힌 날개에서 칼깃은 둘째날개깃(secondaries) · 셋째날개깃(tertials) **밑으로** 들어가 쌓이고, 위에서 보면 셋째날개깃과 덮깃이 덮는다 — 일반 조류 해부 지식, 이번 조사에서 출처 본문 확인 못함 **[미확인]**. 이미 있는 메모 `rigging-bird-research.md` 의 해부 항목과 함께 볼 것.

#### 1.2 영화 · 애니메이션
- **DreamWorks 「The Wild Robot」(SIGGRAPH 2025 Talk, "Surface Constraint Wing Fold System")** **[확인]**: 날개 관절과 깃 판(feather plane) 관절을 별도의 "날개 접힘 면"에 구속하고, 그 면은 **몸 관절로만** 변형(날개 관절 제외)해 의존 루프를 끊음. 날개는 월드 공간, 깃 판은 로컬 공간에서 블렌드. 칼깃 · 둘째날개깃 · 어깨깃(scapular)별로 구속 강도를 따로 조절. 몸통 관통은 비틀림 없는 척추 띠 + 충돌 디포머로 막음. https://history.siggraph.org/?p=227376
  - 원리: "접힌 날개가 몸에 붙어 있는 상태"를 애니메이터 역보정 없이 자동 유지 → 우리에겐 "접힘 자세의 깃 위치를 몸통 기준으로 정해 둔다"로 단순화 가능 **[제안]**.
- **Reel FX 「Free Birds」** **[확인]**: 비행깃은 애니메이션이 리그한 NURBS 면이 몰고, 깃 위에 폴리곤 "Aim Mesh" 케이지를 씌워 깃 방향을 정함. 깃을 위로 **쌓아 두께를 애니메이션이 조절**(날개를 손처럼 쓸 때). 시뮬레이션 충돌 해결은 포기, 케이지만으로 충돌 약 99 % 방지. https://www.cgw.com/Publications/CGW/2013/Volume-36-Issue-7-Nov-Dec-2013-/Birds-of-a-Feather.aspx
- **Triggerfish 「Adventures in Zambezia」** **[확인]**: 날개가 비행 · 손짓 · 몸에 접기 세 역할을 해야 해서 **접기가 가장 어려운 리깅 과제**였고, 리그와 토폴로지를 여러 번 다시 만듦. 깃은 리그 뒤에 ICE 플러그인으로 심음, 새당 평균 깃 약 18,000. 먼 새는 깃 수 · 폴리곤을 줄이고 가장 먼 새는 텍스처만. https://www.cgw.com/Publications/CGW/2013/Volume-36-Issue-2-Jan-Feb-2013-/Winging-It.aspx
- **Maya Rigging Wiki 「Wing」(Blizzard 까마귀, Blur 새-용 등 실무자 토론)** **[확인]**: 깃마다 날개 표면의 한 점에 붙여(표면 따라가기) 접힘 · 펼침을 따라가게 함 — 깃의 로컬 Z 축으로 광선을 쏴 표면 점을 만들고 붙이는 스크립트. 까마귀 날개는 깃이 튀어나오지 않을 때까지 **4 ~ 5 번 다시 리그**. 아래 피부 변형이 깨끗해야 함(핀치가 깃에서 과장됨). 뿌리는 단단히, 끝으로 갈수록 느슨하게. https://www.sites.google.com/site/mayariggingwiki/rigging-notes/modular-rigging/modular-rig-parts/wing
- 「Rango」「Buckbeak(해리 포터)」「Fantastic Beasts」「가디언의 전설」「Rio」 의 깃 리그 세부는 공개 자료를 찾지 못함 **[미확인]**. ILM 은 「Jurassic World: Dominion」 깃 그루밍 툴셋을 다시 만들었다는 기사만 확인(접힘 세부 없음): https://beforesandafters.com/2022/07/22/groom-gains/

#### 1.3 리깅 도구 · 튜토리얼의 "부채" 구현
- **Auto-Rig Pro(블렌더)** **[확인]**: 팔 옵션 → Wings. 위팔 · 아래팔 · 손 각각 깃 수(Arm/Forearm/Hand Feathers), 깃 층 수(Feather Layers, 예시 3), 깃당 뼈 마디 수(Feather Subdivisions, 예시 4)를 정함. **Wings Fold 컨트롤러**: `rig_wings_fold` 액션에 0 프레임 = 펼침, 10 프레임 = 접힘을 키로 찍어 두면 컨트롤러 크기(scale)로 두 자세 사이를 오감(= 액션 구속). 뼈 이름 예 `c_hand_feather_02_03_02.l`. https://www.lucky3d.fr/auto-rig-pro/doc/auto_rig.html , https://www.blendernation.com/2023/05/25/automatic-wing-rig-with-auto-rig-pro/
  - 게임 내보내기 시 깃 뼈 제한에 대한 언급 없음 **[미확인]**.
- **Rigify**: 새 날개 · 깃 전용 rig type 없음. 필요하면 피처 세트를 직접 짜야 함 **[확인: 공식 문서에 없음]** https://docs.blender.org/manual/en/latest/addons/rigging/rigify/introduction.html
- **Mansur-Rig(Maya) Wing 모듈** **[확인]**: 칼깃 기둥 수 `featherJoints` 기본 15, 기둥당 마디 `featherFKSections` 기본 3(→ 관절 4), 보간 관절 격자로 전체 실루엣 → 묶음 말림 → 깃 하나 순으로 층층이 제어. 깃 스프링 옵션, 박쥐 날개 모드 있음. https://docs.mansur-rig.com/wing_settings/ , https://80.lv/articles/mansur-rig-gets-a-new-tool-for-rigging-feathered-wings
- **Tuts+ 만화 앵무새(Maya)** **[확인]**: 깃 10 개를 세 묶음으로 나누고, 묶음마다 가운데 컨트롤의 회전을 복사 + 깃별 고정 오프셋(식). "Fan" 속성을 깃 관절 회전에 연결. https://design.tutsplus.com/tutorials/modelling-rigging-a-cartoon-parrot-in-maya-part-11--cms-24877
- **Pluralsight 날개 리깅 강좌(3ds Max · Maya · Softimage · C4D)** 목차에 "깃 부채", "날개 접기 자동화", "접는 동안 깃 보정", "중간 깃 컨트롤로 자동 지연" 항목 **[확인: 목차만]**. https://pluralsight.com/courses/rigging-wings-3ds-max-643 , https://pluralsight.com/courses/rigging-wings-softimage-89
- **WingCreator(Texas A&M 석사논문, 2011)** **[확인: 초록만]**: 해부 기반 날개 리그 생성 도구, 날갯짓 · 접기 제어, 리거 2 · 애니메이터 1 사용자 시험. "그룹 기반" 세부는 본문 미확인. https://tdl-ir.tdl.org/handle/1969.1/ETD-TAMU-2011-12-10635

#### 1.4 게임 — 깃 뼈 수
- 요청한 게임들(Horizon Zero Dawn, Ghost of Tsushima, Assassin's Creed 독수리, RDR2 새, Hogwarts Legacy 히포그리프, Monster Hunter 비룡)의 날개 리그 · 깃 뼈 수는 **공개 자료를 찾지 못함 [미확인]**. GDC Vault 에서도 새 날개 전용 강연은 검색되지 않음.
- **The Last Guardian(트리코)** **[확인]**: CEDEC 2017 「트리코를 움직이기」 — 프레임 순서 AI → 애니메이션 → 절차 애니메이션 → 물리 → 털 → 렌더. 몸 깃털은 Shadow of the Colossus 의 셸(shell) 방식 대신 **핀(fin, 길고 좁은 띠) 방식**, 깃끼리 비비는 것 · 바람 세기에 따른 매개변수를 설계. 날개 뼈 수는 슬라이드에 없음. https://docs.google.com/presentation/d/1cYDabTQGYe09w3PyUU4XLrDn2fHy9X5eJIFUjVDt89U/htmlpresent , https://blog.eu.playstation.com/2016/11/22/the-little-details-that-make-the-last-guardian-an-adventure-to-savour-on-ps4/
- **Falcon Age(VR 매)** **[확인]**: 작은 덮깃은 뼈가 아니라 **셰이더로 흔듦**(풀 셰이더처럼 정점색에 깃별 시간 오프셋 · 흔들림 크기, 뿌리 고정 · 끝만). 날개 접기 · 깃 뼈 세부는 기사에 없음. https://gamedeveloper.com/design/game-design-deep-dive-creating-i-falcon-age-s-i-feathered-companion
- **Fab 「Budgerigar」(UE 용 사랑앵무, 상용 에셋)** **[확인]**: 뼈 **168 개**, "작게 접히는 날개", 정점 2.8 k(로우) / 10 k(미들), UE5.6+ 모프 타깃 추가. 깃 리그 방식은 미기재. https://fab.com/listings/1a17031f-601f-4493-b0c8-c44dc19a9147
- **Low Poly Junco(블렌더 게임용)** **[확인]**: "outline" 메시 정점마다 헬퍼를 붙이고 깃 뼈를 그 헬퍼에 구속(= 표면 따라가기의 블렌더판), 접힌 날개 자세 포함. https://superhivemarket.com/products/low-poly-junco/docs
- Polycount 토론 **[확인: 검색 요약 경유, 본문 403]**: 모바일 새는 날개를 한 덩어리로 두고 주요 관절만 리그 — 깃별 리그는 통제력은 좋지만 손이 많이 감. 다른 글: 깃은 단단하니 **피벗을 깃뿌리(날개 앞전)** 에, 깃을 한 덩어리로 만들지 말고 뼈로 **서로 미끄러지게** 하라. 실제 새는 위아래가 아니라 **뒤에서 앞으로** 접는다. https://polycount.com/discussion/comment/1628222 , https://polycount.com/discussion/comment/1636325 , https://polycount.com/discussion/comment/2449812/
- UE 포럼: 새 날개는 깃 제어 때문에 박쥐 날개보다 뼈가 많이 든다는 의견 **[확인: 의견]**. https://forums.unrealengine.com/t/can-i-do-articulate-wings-with-art1-0/96476

---

### 2. 메시 구성 — 깃 카드 대 한 장 피부

- **깃 카드(깃마다 판 하나)** 가 업계 게임 에셋의 기본형: Sketchfab 게임용 깃 날개는 칼깃 · 둘째날개깃을 **깃마다 카드 하나**, 어깨 · 팔 덮깃은 망토처럼 넓은 판에 그려 씌움, 약 10 k 삼각형 **[확인]** https://sketchfab.com/3d-models/game-ready-realistic-feathered-wings-1e0930b95cb948f29d4437db7c546897
- 한 장 피부를 접으면 생기는 문제: 깃은 단단한데 피부는 늘고 줄어 **구김 · 핀치**가 생기고, 깃이 그걸 과장함(Maya Wiki, Zambezia 기사) **[확인]**. 우리 Tripo 판 증상과 같은 원인.
- 관통을 피하는 업계 방법(출처 종합):
  1. **깃 하나 = 뼈 하나, 가중치 1.0**(깃 사이 가중치를 섞지 않음) → 깃은 구부러지지 않고 미끄러짐 **[제안, Polycount 원리와 같음]**.
  2. **피벗을 깃뿌리(칼깃은 손 뼈 뒷전, 둘째날개깃은 아래팔 뒷전)** 에 둔다 **[확인: Polycount · ARP 배치]**.
  3. **층 순서 + 법선 방향 오프셋**: 접힐 때 바깥 깃이 안쪽 깃 밑으로 들어가도록 층(칼깃 < 둘째날개깃 < 셋째날개깃 < 덮깃)을 법선 방향으로 조금씩 띄움. ARP 의 Feather Layers, Free Birds 의 "쌓기" 와 같은 발상. 오프셋 수치는 출처 없음 **[미확인 — 새 크기의 0.2 ~ 0.5 % 정도부터 시험, 제안]**.
  4. **접힘 면/케이지에 붙이기**(DreamWorks 접힘 면, Free Birds Aim Mesh, Junco outline 메시) — 영화급. 우리 규모에서는 "접힘 자세를 미리 정해 두고 부채로 보간" 으로 충분 **[제안]**.
  5. 덮깃 · 몸깃은 뼈 대신 **피부 + 텍스처**(먼 새는 텍스처만, Zambezia) 또는 **셰이더 흔들림**(Falcon Age).
- 색 옮기기: 원본 메시 색을 새 깃 카드로 옮기는 업계 출처는 못 찾음. 블렌더 "선택→활성 굽기(Selected to Active)" 로 원본 Tripo 날개에서 새 카드 UV 로 굽는 것이 일반적인 방법 **[제안]**. Skyrim 모드 사례로 "더미 메시에 가중치를 먼저 칠하고 깃 메시로 가중치 전달" 이 언급됨(검색 요약 경유, 원문 미확인) **[미확인]**.

---

### 3. 메시 바꾸기 · 모프 타깃(보정 셰이프)

| 방식 | 장점 | 단점 | 근거 |
|---|---|---|---|
| **메시 바꾸기**(접힌 날개 메시 ↔ 펼친 날개 메시) | 리그 단순, 두 자세 모두 깨끗 | 전환 순간 튐(펼치는 1 ~ 2 프레임을 가려야), 중간 자세 없음, 메시 2 벌 관리 | 업계 사례 출처 못 찾음 **[미확인]**. 먼 배경 새 · 앉은 장식 새에 맞음 **[제안]** |
| **보정 모프**(접힘 보정 셰이프) | 뼈 3 개 리그 유지, 접힘 자세 구김만 고침 | 깃이 실제로 미끄러지지 않음(중간 자세에서 녹는 듯 보임), 동작이 늘면 셰이프도 는다 | 박쥐 막 날개에 흔히 씀(4 절). UE **Pose Driver** 노드가 뼈 회전(RBF)으로 모프 커브를 몰 수 있음 **[확인]** https://dev.epicgames.com/documentation/unreal-engine/pose-driver-in-unreal-engine |
| **깃 뼈 + 부채**(1 절) | 실제 새처럼 겹쳐 미끄러짐, 모든 중간 자세 자연스러움 | 뼈 수 증가, 깃 메시 재구성 필요 | 업계 표준(1 절 전부) |

- UE 모프 비용: 공식 문서는 "GPU 로 모프 계산" 설정(Project Settings → Rendering → Optimizations)이 CPU 병목일 때 이득이라고만 함 **[확인]** https://dev.epicgames.com/documentation/en-us/unreal-engine/morph-target-previewer . `r.MorphTarget.Mode` 기본 1(GPU)는 제3자 위키 기준 **[미확인]**. 모프 개수별 정량 비용 공식 수치 없음, 포럼의 "100 개 이하" 는 UE4 시절 경험담 **[미확인]**. 날개당 모프 1 ~ 2 개는 비용 걱정 수준이 아님 **[제안]**.
- glTF: 블렌더 셰이프 키는 glTF morph target 으로 나가고 UE 가 모프로 받음. 단 **블렌더 드라이버는 내보내지지 않으므로** 모프 가중치는 UE 쪽(Pose Driver · 애니 커브)에서 다시 몰아야 함 **[제안: glTF 사양상 드라이버 개념 없음]**.

---

### 4. 박쥐 · 막 날개(용 · 박쥐류)

- 구조: 손가락 뼈 사슬(보통 손가락 3 ~ 4 개 × 2 ~ 3 마디) + 손가락 사이 막. Monster Hunter 비룡도 손가락 뼈 연장 위에 막이 덮인 구조로 설정됨(설정 위키, 리그 자료 아님) **[확인: 설정만]** https://www.monsterhunterwiki.org/wiki/Flying_Wyvern
- 막 구동: 이웃 손가락 두 개의 중간값으로 막 가이드를 계산하고, 손가락 위치로 만든 면에 작은 관절 격자(행 × 열)를 UV 핀으로 붙임. 접을 때 같은 면이 줄어들어야 해서 **이웃 손가락 관계**가 관절 회전만큼 중요. 더 단단한 접기는 보정 셰이프 · 충돌을 다음 단계로 남김 **[확인]** https://guidogonzalezc.github.io/posts/dragon_wings.html
- 주름 · 관통: 같은 가중치로는 반대로 굽힐 때 막이 자기 자신을 뚫음 → **보정 블렌드셰이프** 가 해법 중 하나 **[확인]** https://blenderartists.org/t/wing-modeling/455304 . 앞막(propatagium)에 블렌드셰이프 + 아래팔 회전으로 set driven key **[확인]** https://80.lv/articles/physically-accurate-propatagium-membrane-set-up-in-maya
- 보정 셰이프는 게임에서도 흔함(3ds Max 포럼 의견) **[확인: 의견]**. 막 날개에는 **손가락 뼈 + 막 중간 뼈 몇 개 + 접힘 보정 모프 1 ~ 2 개(Pose Driver)** 가 게임 표준형으로 보임 **[제안]**. 클로스 시뮬은 비용 · 안정성 때문에 히어로 생물 외엔 비권장 **[제안]**.

---

### 5. 권고 — 새 14 종, 블렌더 파이썬 절차 생성, UE5

#### 5.1 방식: "깃 띠 메시 + 깃 뼈 + 블렌더 부채 드라이버 → 동작별 굽기"
1. **깃 메시 재구성(절차)**: Tripo 날개 판은 버리거나 덮깃 판(팔 위 망토)으로만 남기고, 칼깃 · 둘째날개깃 · 셋째날개깃을 **깃마다 사각 카드(4 ~ 8 삼각형, 약간 휜 단면)** 로 생성. 깃 길이 · 폭 · 수는 종별 데이터(DataAsset 이 아니라 생성 스크립트의 종 표)에서. 원본 판에서 색을 "선택→활성 굽기"로 카드 아틀라스에 옮김.
2. **층 오프셋**: 칼깃(맨 아래) → 둘째날개깃 → 셋째날개깃 → 덮깃 판(맨 위) 순으로 법선 방향 오프셋, 같은 층 안에서는 바깥 깃이 안쪽 깃 밑으로(접힐 때 겹치는 방향과 같게).
3. **뼈**: 깃 카드마다 뼈 1 개, 가중치 1.0, 부모는 깃뿌리가 붙은 팔 뼈(칼깃 → 손, 둘째날개깃 → 아래팔, 셋째날개깃 → 아래팔 안쪽/위팔). 깃이 긴 대형 종(독수리급)은 칼깃만 2 마디(끝 휨).
4. **부채 드라이버(블렌더 안에서만)**: 깃 i 의 회전 = lerp(펼침 각 i, 접힘 각 i, t), t = 손목 각도(+ 팔꿈치 각도) 정규화값. 펼침 · 접힘 각은 종별 표 또는 ARP 처럼 "펼침 자세 / 접힘 자세" 두 포즈를 정해 두고 액션 구속으로 보간(손목 각에 선형 — Matloff 2020 근거).
5. **굽기**: 각 동작(날갯짓 · 활공 · 접기 · 앉기)을 시각 키로 구워 glTF 로 내보냄 → UE 에서는 런타임 로직 없이 그냥 재생. 런타임 부채가 필요해지면 그때 Control Rig 으로 같은 식을 옮김(지금은 불필요) **[제안]**.
6. 몸 · 꼬리 덮깃은 지금처럼 피부 + 텍스처, 흔들림은 필요하면 머티리얼 WPO(Falcon Age 방식).

#### 5.2 날개 하나 뼈 수(대략) **[제안]**

| 등급 | 팔 | 칼깃 | 둘째날개깃 | 셋째날개깃 · 작은날개깃(alula) | 합계/날개 |
|---|---|---|---|---|---|
| 작은 새(참새 · 물총새급) | 3 | 5 ~ 6(2 깃씩 묶음) | 4 ~ 5(묶음) | 1 ~ 2 | 약 13 ~ 16 |
| 중형(까마귀 · 맹금 · 올빼미) | 3 | 8 ~ 10 | 6 ~ 8(2 깃씩 묶음 가능) | 2 ~ 3 | 약 19 ~ 24 |
| 대형 · 히어로(페리톤 · 큰 맹금, 칼깃 2 마디) | 3 ~ 4 | 10 × 2 마디 = 20 | 8 ~ 10 | 3 | 약 34 ~ 37 |

- 실제 새 칼깃은 대개 9 ~ 11 개, 둘째날개깃은 종에 따라 크게 다름(일반 지식) **[미확인]**. 게임에선 눈에 띄는 칼깃만 1:1, 둘째날개깃은 2 ~ 3 깃 묶음이 타협점.
- 새 한 마리 총합: 몸 · 목 · 꼬리 · 다리 약 30 ~ 40 + 날개 2 × (13 ~ 24) ≈ **60 ~ 90 개**(히어로 ~110). 비교: Fab 사랑앵무 168 개 **[확인]**.

#### 5.3 UE5 성능 메모
- 뼈 한도: 섹션당 8 비트 인덱스 기본 → **256 뼈/섹션**, 넘으면 16 비트 인덱스 설정 필요. 기본 최대 65536, **모바일만 75/섹션**. 섹션이 복잡하면 청크로 쪼개져 드로콜이 는다 **[확인]** https://dev.epicgames.com/documentation/en-us/unreal-engine/skeletal-mesh-rendering-paths-in-unreal-engine → 60 ~ 110 뼈는 PC 에서 한도와 무관.
- 정점당 영향 뼈: 기본 4 또는 8(플랫폼별). 깃 카드는 영향 1 개라 오히려 싸다 **[확인 + 제안]** (같은 문서).
- LOD: LOD 정보의 **Bones to Remove** 로 먼 LOD 에서 깃 뼈를 지우면 정점은 부모 뼈로 넘어감(수동 지정) **[확인]** https://dev.epicgames.com/documentation/en-us/unreal-engine/skeletal-mesh-lods-in-unreal-engine . 권장 **[제안]**: LOD0 전부, LOD1 둘째날개깃 묶음을 절반으로, LOD2 깃 뼈 전부 제거(접힌 몸 실루엣만 — 이때는 접힌 자세가 팔 3 뼈만으로 성립하게 카드 피벗을 잡아 둘 것), 아주 먼 새는 메시 바꾸기/임포스터.
- 애니 틱 비용: 새 떼 · 다수 동시 등장 시 **Animation Budget Allocator** · URO 로 먼 새의 업데이트 빈도를 낮춤 **[확인]** https://dev.epicgames.com/documentation/en-us/unreal-engine/animation-budget-allocator-in-unreal-engine , https://dev.epicgames.com/documentation/en-us/unreal-engine/animation-optimization-in-unreal-engine
- 모프: 날개당 1 ~ 2 개 정도면 무시해도 됨(3 절). 깃 뼈 방식에선 원칙적으로 불필요, 덮깃 판 접힘 보정에만 쓸 수 있음 **[제안]**.

#### 5.4 위험 · 미해결
- 접힘 자세 정의를 종 14 개마다 손으로 정하면 시간 — 날개 길이 비율로 접힘 각을 자동 산출하는 규칙(칼깃이 꼬리 쪽으로 몸 길이의 x %)을 먼저 만들 것 **[제안]**.
- 깃 카드는 양면 · 알파 마스크가 필요할 수 있음(오버드로 · 그림자 비용, 니어 클립) **[제안]**.
- 접힌 칼깃이 몸통을 뚫는 문제는 DreamWorks 도 충돌 디포머까지 썼음 — 우리는 접힘 자세에서 몸 반지름 + 여유만큼 바깥으로 각을 잡는 검사(굽기 후 자동 관통 검사)로 대신 **[제안]**.
- 막 날개 종(있다면)은 깃 방식 대신 4 절 방식.

---

### 출처 목록(본문 인용 외 참고)
- 블렌더 Rigify 문서: https://docs.blender.org/manual/en/latest/addons/rigging/rigify/introduction.html
- Blender Artists 새 날개 리깅 토론: https://blenderartists.org/t/bird-wing-rigging/560852 , https://blenderartists.org/t/bird-wing/417919
- SideFX 포럼 새 날개: https://www.sidefx.com/forum/post/84995
- UE Pose Driver(4.27): https://docs.unrealengine.com/4.27/AnimatingObjects/SkeletalMeshAnimation/AnimPose/PoseDriverNode/

## 곤충 · 요정 날개(젬냥) — 접힌 날개 조사 — 곤충 날개 · 판타지 요정 날개 (젬냥 6 장 막 날개용)

작성 2026-12-02. 웹 조사만 했다(저장소 파일은 고치지 않음). 출처는 각 줄 끝 URL. 인용은 출처마다 15 단어 미만 한 번까지.
새 · 박쥐는 다른 조사가 맡는다. 여기서는 **곤충 막 날개**와 **요정 · 판타지 관례**만 다룬다.

### 0. 한 줄 결론

- 곤충 막 날개는 쉴 때 **구겨지지 않는다.** 날개맥이 뼈대(버팀대)라서 막이 판째로 움직이고, 접히는 곳은 미리 정해진 접는 선(fold line)뿐이다.
- 쉬는 자세는 거의 다 **날개 뿌리(관절)에서 판을 통째로 돌려** 등 위에 겹쳐 놓는 것이다. 판을 휘어서 접는 곤충은 없다(딱정벌레 · 집게벌레의 접기는 미리 박힌 주름선을 따르는 종이접기형 — 예외이자 대조군).
- 앞 날개와 뒷날개가 있으면 **앞 날개가 위(바깥)에서 뒷날개를 덮는다.** 날개들 사이에 틈을 둔 부채꼴로 쉬는 곤충은 없다.
- 젬냥 추천: 한쪽 세 장을 **판 그대로, 위 날개를 가장 바깥에 두고, 앞 가장자리를 나란히 맞춰 등 위에 지붕처럼(텐트형) 겹친다.** 펼침 → 쉼은 뿌리 축 회전만으로.

### 1. 곤충 무리별 쉬는 자세

#### 공통 원리
- 날개 접기는 신시류(Neoptera)의 능력이다. 날개 뿌리의 제3 겨드랑판(3rd axillary sclerite)을 가슴 근육이 돌려 날개를 뒤로 젖혀 등 위로 눕힌다. 잠자리 · 하루살이(고시류 Palaeoptera)는 이 장치가 없어 날개를 몸 위로 접지 못한다. https://en.wikipedia.org/wiki/Insect_wing
- 접히는 자리는 미리 정해진 **접는 선(fold line)** 과 날 때 휘는 **굽힘선(flexion line)** 뿐이다. 접는 선은 보통 날개 뿌리에서 방사상으로 뻗고, 가장 흔한 것은 뒤쪽 가장자리 가까운 jugal fold 하나다. 즉 판 대부분은 접히지 않는다. https://en.wikipedia.org/wiki/Insect_wing
- 앞 가장자리 맥(costa · subcosta · 앞 radius)이 묶여 **앞전 버팀대(leading-edge spar)** 를 이루고, 뿌리 쪽과 앞쪽 맥이 굵고 단단하다. 휘는 것은 끝 · 뒤쪽의 얇은 부분이 날 때 공기힘을 받아 수동으로 휘는 정도다. 쉴 때는 휘게 할 힘이 없으니 판은 평평하다. Wootton 2020, Insects 11(7):446 — https://pmc.ncbi.nlm.nih.gov/articles/PMC7412480 (인용: "adapted for rigid support, with thick veins, high relief")
- 날개맥 그물이 방향마다 다른 강성을 주고, 앞전 맥이 그 핵심이라는 유한요소 연구도 있다. 강체 막대 모형만으로 실제 곤충의 굽힘선이 재현된다(= 판 몇 조각 + 경첩으로 보면 충분). https://arxiv.org/html/2306.01612v2

#### 무리별 표

| 무리 | 쉬는 자세 | 겹침 · 위에 오는 것 | 메모 |
|---|---|---|---|
| 나비 | 네 장을 등 위로 **곧게 세워 맞붙임**(양쪽 판이 수직면에서 만남) | 앞 날개가 뒷날개 앞에 겹침. 세운 자세에서는 뒷날개도 보임 | 예외 많음(옆으로 펴고 쉬는 종, 등 위로 덮는 종). https://stories.sandiegozoo.org/?p=135022 , https://ucanr.edu/node/108122 |
| 나방 | 앞 날개를 뒤로 젖혀 **가파른 지붕(텐트)** 처럼 덮거나, **수평으로 납작하게** 가운데서 맞붙임 | 앞 날개가 뒷날개를 완전히 덮음(뒷날개는 안 보임) | 지붕형 · 납작형 모두 판은 평평. https://archive.org/download/biostor-129935/biostor-129935.pdf , https://pmc.ncbi.nlm.nih.gov/articles/PMC3733769/figure/F2 |
| 잠자리 | **접지 못함.** 네 장을 비행기 날개처럼 옆으로 수평(또는 약간 아래로) 편 채 쉼 | 겹치지 않음 | 고시류. https://www.reconnectwithnature.org/News-Events/The-Buzz/What-the-Difference-Dragonfly-vs-Damselfly , https://en.wikipedia.org/wiki/Damselfly |
| 실잠자리 | 네 장을 **한데 모아 배 위로 나란히** 붙임(대부분 세운 듯 모음) | 네 장이 거의 한 장처럼 포개짐 | 청실잠자리과는 반쯤 벌림. https://www.britannica.com/animal/damselfly , https://genent.cals.ncsu.edu/insect-identification/order-odonata/ |
| 풀잠자리(Neuroptera) | 배 위로 **지붕(텐트)형**, 일부는 납작 | 앞 날개가 바깥 | 맥이 촘촘한 막 날개 — 젬냥 날개와 가장 닮은 겉모습. https://mdc.mo.gov/discover-nature/field-guide/green-lacewings , https://australian.museum/learn/animals/insects/lacewings-and-antlions-order-neuroptera/ |
| 매미 · 멸구류 | 두 쌍 막 날개를 몸 위에 **텐트형**으로 비스듬히 덮음 | 앞 날개가 바깥 | https://www.amentsoc.org/insects/fact-files/orders/hemiptera-auchenorrhyncha.html , https://australian.museum/learn/species-identification/ask-an-expert/what-do-plant-hoppers-and-cicadas-look-like/ |
| 벌 | 배 위로 **납작하게** 뒤로 눕힘 | **앞 날개가 뒷날개를 덮음.** 날 때 걸던 갈고리(hamuli)는 쉴 때 풀림 | https://australian.museum/learn/species-identification/ask-an-expert/what-do-bees-look-like/ , https://pmc.ncbi.nlm.nih.gov/articles/PMC8373159/ |
| 말벌과(Vespidae) | 납작하게 눕히되 앞 날개를 **세로로 반 접음**(맥 하나를 따라 미리 정해진 선) | 앞 날개가 위 | 정해진 선 하나만 접힘 — 막이 구겨지는 게 아님. https://genent.cals.ncsu.edu/insect-identification/order-hymenoptera/family-vespidae , https://bwars.com/sites/default/files/diary_downloads/Vespine%20wasps%20key_v3_3_20220807.pdf |
| 파리 | 한 쌍을 등 위로 뒤로 곧게 눕히거나 살짝 비스듬히 | 종에 따라 좌우가 겹침 | https://en.wikipedia.org/wiki/Insect_wing (집파리: 등 위로 비스듬히), https://australian.museum/learn/species-identification/ask-an-expert/what-do-flies-look-like/ |
| 딱정벌레(대조) | 뒷날개를 세로 · 가로로 **종이접기**해 딱지날개(elytra) 밑에 넣음 | 딱지날개가 뚜껑 | 맥이 탄성 버팀대, 정해진 주름선을 따라 접음. Saito 외 2017 PNAS — https://pmc.ncbi.nlm.nih.gov/articles/PMC5465895 |
| 집게벌레(대조) | 뒷날개를 펼친 넓이의 1/10 아래로 접어 짧은 앞 날개 밑에 넣음 | 앞 날개가 뚜껑 | 레질린 탄성 관절로 "열림 / 접힘" 두 상태에 딸깍 고정. Faber 외 2018 Science — https://www.sciencenews.org/article/earwigs-take-origami-extremes-fold-their-wings |

#### 표에서 뽑을 규칙
1. **쉬는 자세는 세 가지뿐**: (가) 등 위로 세워 맞붙임(나비), (나) 등 위 지붕 · 텐트형(나방 · 풀잠자리 · 매미), (다) 등 위 납작(벌 · 파리 · 실잠자리). 그 밖은 "접지 못해 편 채"(잠자리).
2. **앞 날개가 바깥 · 위**. 뒷날개는 그 밑에 숨거나 가장자리만 보인다.
3. **앞 가장자리(costa)는 곧은 선으로 남는다.** 쉬는 자세에서 앞전이 등선과 거의 평행하게 놓여 실루엣의 위쪽 테두리를 만든다(지붕형이면 용마루 쪽).
4. 날개끼리 **바짝 포갠다** — 사이에 틈이 벌어진 부채꼴은 쉬는 곤충에 없다(부채꼴은 펼침 동작 중간에만 나온다).
5. 막을 "접는" 곤충(말벌 · 딱정벌레 · 집게벌레)은 **미리 정해진 직선 주름**에서만 꺾인다. 아무 데나 휘는 막은 곤충 날개로 읽히지 않는다 → "구겨짐".

### 2. 두 쌍이 겹치는 방식
- 벌 · 말벌: 날 때는 뒷날개 앞전의 갈고리(hamuli)가 앞 날개 뒷전의 말린 막에 걸려 한 장처럼 움직이고, 쉴 때 풀린다. 쉴 때는 큰 앞 날개가 뒷날개를 배 위에서 덮는다. https://pmc.ncbi.nlm.nih.gov/articles/PMC8373159/ (인용: "uncouples them at rest") , https://en.wikipedia.org/wiki/Wing_coupling
- 나방은 frenulum(가시털 고리)으로 묶고, 쉴 때 앞 날개가 뒷날개를 완전히 가린다. https://www.amentsoc.org/insects/glossary/terms/frenulum
- 보통 접히는 쪽은 뒷날개이고(앞 날개 밑에 숨기려고), 말벌과만 앞 날개를 접는다. https://en.wikipedia.org/wiki/Insect_wing
- 그림 교본도 같은 관례를 쓴다: 쉴 때 앞 날개가 뒷날개를 덮고, 날개를 세운 자세일 때만 뒷날개가 바깥에서 보인다. https://tips.clip-studio.com/en-us/articles/7966 (인용: "Butterfly or insects usually fold their wings along their backs when resting.")

### 3. 판타지 · 요정 날개 관례
- 피터 팬 & 웬디(2023, Framestore)의 팅커벨: 날개 **모양은 투명 날개 나비**, **움직임 · 속도는 잠자리**를 참고했다. 리그는 비틀림 · 휨 · 진폭 · 속도를 날갯짓 주파수에 묶은 몇 개 커브로 조절 — 휨은 **날 때의 변형**으로만 쓰였다. 날개 떨림을 감정 표현(기쁨 · 슬픔)에 썼다. https://framestore.com/work/peter-pan-wendy
- 그림 교본: 요정 날개 붙는 자리는 견갑골 위(낮으면 둔해 보임). 쉬는 곤충형 날개는 등을 따라 뒤로 눕히고 앞 날개가 뒷날개를 덮는다. 꽉 접은 날개는 수줍음 · 화남, 펼친 날개는 활기로 읽힌다. https://tips.clip-studio.com/en-us/articles/7966 , https://clipstudio.net/how-to-draw/archives/168451
- 교본의 "접힌 막에 주름을 그린다"는 조언은 **박쥐 · 용 같은 뼈 사이 막(웹 날개)** 에 대한 것이다. 곤충 · 요정 날개에는 해당하지 않는다(같은 글이 둘을 나눠 설명). https://tips.clip-studio.com/en-us/articles/7966
- 게임 쪽: 날개 달린 캐릭터의 대기 자세를 펼친 채 두는 건 실루엣 · 식별을 위해서라는 논의가 있다(WoW 드랙티르 포럼). 대기 중 날갯짓은 키가 적으면 덜컹거려 보인다는 개발자 소감도 있다. https://us.forums.blizzard.com/en/wow/t/among-all-of-the-flaws-with-the-dracthyr-models/1844793 , https://itch.io/post/1400912
- 관찰상 흔한 판타지 관례(출처 약함, 일반 관찰): (1) 나비형 요정은 쉴 때 날개를 등 뒤로 세워 모으거나 살짝 V 로 벌림, (2) 잠자리형 요정 · 생물은 날개를 등을 따라 뒤로 눕혀 겹침(실제 잠자리와 달리 "실잠자리식"으로 접음 — 이게 게임에서 더 깔끔해서). Disney 공식 접힘 설정 자료는 찾지 못했다.

### 4. 젬냥(한쪽 세 장, 막 + 짙은 맥 판)에 대한 권장

#### 왜 지금 "구겨져" 보이는가 (조사 기준 추정)
- 쉴 때 세 장을 **높이 방향으로 벌린 부채꼴** — 곤충은 쉴 때 이런 자세가 없다. 펼침 중간 동작처럼 읽혀 "덜 접힘 · 처짐"으로 보인다.
- 날개 안 뼈(체인)가 쉬는 자세에서 회전값을 가지면 판이 휘어 맥이 꺾여 보인다 — 곤충 막은 쉴 때 평평하다.
- 세 장의 각도 · 간격이 제각각이거나 서로 · 몸을 뚫으면 주름 · 구김으로 읽힌다.

#### 권장안 A (1 순위): 등 위 지붕형 겹침 — 풀잠자리 · 매미 · 나방형
- 한쪽 세 장을 뿌리에서 뒤로 돌려(yaw) 등선과 거의 평행하게 눕히고, 판을 바깥쪽 아래로 기울여(roll) **지붕 경사 약 20~35°** (좌우가 등 위 용마루에서 만나는 텐트). 납작형(벌)보다 몸통을 덜 뚫고, 세 장이 모두 조금씩 보여 진주빛을 살린다.
- **겹침 순서**: 위 날개가 가장 바깥(=앞 날개 역할), 가운데, 아래 날개 순으로 안쪽. 각 판 사이는 판 두께 + 여유만큼만 띄움(바짝 포갬). 아래 날개일수록 살짝 짧게 보이거나 1~3 cm 앞 · 안쪽으로 물려 가장자리가 층층이 보이게.
- **앞 가장자리(앞전 맥)를 나란히**: 세 장의 앞전이 등선과 평행한 곧은 선 셋으로 겹쳐야 정돈돼 보인다. 날개 끝은 꼬리 쪽을 향하고 몸 길이를 크게 넘지 않게.
- **판은 강체**: 쉬는 자세에서 날개 안 뼈 회전 0(또는 바인드 포즈). 휨은 날갯짓 때 끝 · 뒷전에만 조금.

#### 권장안 B: 나비형 — 세워 맞붙임
- 좌우 세 장씩을 등 위로 세워 수직면에서 맞붙임. 실루엣이 높고 또렷(마스코트 식별엔 유리)하나, 한쪽 세 장이면 세운 판이 두꺼운 돛처럼 보이고 머리 · 카메라를 가릴 수 있다. 세 장을 거의 한 장처럼 포개야 한다(나비는 앞 날개를 뒷날개 사이로 내려 겹침 면적을 줄인다 — 일반 관찰).

#### 권장안 C: 실잠자리형 — 모아서 배 위로 나란히
- 세 장을 거의 한 장으로 포개 등 위로 뒤로 뻗음. 가장 단정하나 날개가 세 장이라는 점이 쉴 때 거의 안 보인다.

#### 피할 것
- 쉴 때 날개 사이가 벌어진 부채꼴, 날개 안 뼈 휨으로 접기, 판끼리 · 몸과 관통, 앞전이 물결치는 것.
- 말벌식 세로 접기 · 딱정벌레식 종이접기는 **미리 박힌 직선 주름 + 그 선만 꺾는 리그**가 있을 때만. 젬냥 판은 그런 선이 없으니 쓰지 않는다.

#### 펼침 → 쉼 전환
- **판마다 뿌리 경첩 한 점에서 회전만**(곤충의 제3 겨드랑판 장치처럼): 뒤로 젖힘(yaw/sweep) + 지붕 경사로 기울임(roll/pronation) + 약간 내림. 판 안의 뼈는 움직이지 않는다.
- 순서: 아래 · 가운데 날개가 먼저(2~4 f 앞서) 자리 잡고 **위 날개가 마지막에 덮으며** 닫힌다 — "앞 날개가 덮는다"는 겹침을 동작으로 보여 줌. 펼 때는 반대로 위 날개가 먼저 들림.
- 끝에 작은 안착(settle)만 — 판 전체가 1~2° 넘쳤다 돌아오는 강체 반동. 막을 출렁이게 하지 않는다.
- 쉬는 중의 생동감은 날개 전체의 아주 작은 회전 떨림(뿌리 기준, 1° 안팎)이나 진주빛 셰이더 변화로 — 판 휨으로 주지 않는다.

### 출처 목록
- https://en.wikipedia.org/wiki/Insect_wing
- https://pmc.ncbi.nlm.nih.gov/articles/PMC7412480 (Wootton 2020)
- https://arxiv.org/html/2306.01612v2
- https://stories.sandiegozoo.org/?p=135022 · https://ucanr.edu/node/108122
- https://archive.org/download/biostor-129935/biostor-129935.pdf · https://pmc.ncbi.nlm.nih.gov/articles/PMC3733769/figure/F2
- https://www.reconnectwithnature.org/News-Events/The-Buzz/What-the-Difference-Dragonfly-vs-Damselfly · https://www.britannica.com/animal/damselfly · https://genent.cals.ncsu.edu/insect-identification/order-odonata/
- https://mdc.mo.gov/discover-nature/field-guide/green-lacewings · https://australian.museum/learn/animals/insects/lacewings-and-antlions-order-neuroptera/
- https://www.amentsoc.org/insects/fact-files/orders/hemiptera-auchenorrhyncha.html
- https://australian.museum/learn/species-identification/ask-an-expert/what-do-bees-look-like/ · https://pmc.ncbi.nlm.nih.gov/articles/PMC8373159/ · https://en.wikipedia.org/wiki/Wing_coupling
- https://genent.cals.ncsu.edu/insect-identification/order-hymenoptera/family-vespidae
- https://pmc.ncbi.nlm.nih.gov/articles/PMC5465895 (Saito 2017) · https://www.sciencenews.org/article/earwigs-take-origami-extremes-fold-their-wings
- https://framestore.com/work/peter-pan-wendy · https://tips.clip-studio.com/en-us/articles/7966 · https://clipstudio.net/how-to-draw/archives/168451


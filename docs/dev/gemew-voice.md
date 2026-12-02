# 젬냥 목소리 — 내 목소리로 만들기 (조사)

> 상태: **길은 섞기로 확정(12-02, Q363). 녹음 · 시범은 대사 세트가 정해진 뒤(Q364 보류). 대사 표는 젬냥 줄만이 아니라 PC(플레이어 캐릭터) 줄과 짝으로 짠다.** 조사 · 제안(2026-12-02) — 아직 아무것도 내려받거나 설치하지 않았다. [Q330](../spec/decisions#q330) 「젬냥 목소리 · 대사」에 대한 사용자 답(「내 목소리 샘플 주면 가공해서 음성 딸 수 있어? 내가 전직 성우였음 … 목소리는 개인한테만 들려」)을 받아, 무엇이 되고 무엇이 안 되는지 정리했다. 사실(라이선스 · 값 · 지원 언어)은 모두 웹에서 2026-12-02 에 확인했고 출처를 붙였다. 확인하지 못한 것은 「확인 못 함」. 법률 자문이 아니다 — 출시 전에 쓰는 도구의 LICENSE 원문을 다시 본다.
>
> **다음에 정할 것**(질문으로 올리지 않음 — 대사를 쓸 때 다시 본다): 지금 대사 표 `GemewLines.csv`(40 줄)는 젬냥 혼잣말 위주라 PC 와 주고받는 줄이 없다. PC 쪽 대사 · 목소리를 어떻게 할지는 아직 정해지지 않았다.
>
> 관련: [기획 — 목소리 · 대사](../spec/companion#voice) · [구현 — 대사 · 목소리](../systems/companion) · 대사 표 `Content/Grimoire/Data/GemewLines.csv`

## 한 화면 답 {#answer}

**된다.** 사용자 목소리로 젬냥 대사를 만들 수 있고, **목소리가 PC 밖으로 나가지 않는 길**이 있다. 다만 두 가지는 솔직히 적는다.

- **Claude 가 목소리를 「듣고」 만드는 것이 아니다.** Claude 는 이 PC 에 도구를 세우고, 대사 표를 한꺼번에 돌리는 스크립트를 짜고, 결과를 언리얼에 넣는 일을 한다. 소리를 듣고 「이게 젬냥이다」를 고르는 것은 사용자 귀다. Claude 는 WAV 를 열어 보지 않는다(파일 이름 · 길이 · 형식만 본다).
- **이 PC 의 그래픽 카드는 AMD(Radeon RX 9070, 16 GB)다.** 음성 복제 도구는 대부분 NVIDIA(CUDA)를 기준으로 만들어져 있다. AMD 로도 돌릴 길은 있지만(아래 [이 PC 에서 되나](#this-pc)) 시범에서 처음 확인하는 것이라 막힐 수 있다. 막히면 CPU 로 느리게라도 돌린다.

### 권하는 길 — 섞어 쓰기(내 PC 안에서) {#recommend}

1. 사용자가 **기준 녹음**(약 30 ~ 40 분 — 고른 소리 문장 · 젬냥 말투 · 감정별)을 한다.
2. 그 녹음을 참고로 **Qwen3-TTS**(코드 · 가중치 모두 Apache-2.0, 한국어 공식 지원, 3 초 참고로 복제)를 이 PC 에서 돌려 대사 표를 한꺼번에 읽힌다 — 「내 목소리 TTS」.
3. TTS 가 츤츤 말맛을 못 살리는 줄 · 핵심 줄(첫 만남 · 이름 · 계약 장면)은 **직접 녹음**한다(성우였으니 120 줄이 두세 시간 일이다).
4. 둘 다 **같은 가공 사슬**(높이 +4 · 포먼트 +2 반음에서 시작 → EQ → 얕은 코러스 → 반짝임 잔향 → 크기 맞추기)을 지나 「젬냥 목소리」가 된다. 같은 사슬이라 TTS 줄과 녹음 줄이 한 목소리로 들린다.
5. 남에게 들리는 「냥냥」 · 골골 · 하품 · 「흥」은 TTS 로 만들지 않고 직접 내서 같은 사슬로 가공한다.

**까닭**: ① 목소리가 PC 밖으로 나가지 않는다(클라우드는 표본을 보관하고 학습에 쓰는 조건이 붙는다 — [클라우드](#cloud)). ② 코드와 **가중치** 모두 상업 이용이 되는 라이선스다(복제 도구의 반은 가중치가 비상업이다 — [라이선스](#license)). ③ 대사를 고칠 때마다 다시 녹음하지 않고 TTS 로 바로 들어 본다(Q330 제안의 「개발 중엔 TTS」). ④ TTS 가 모자란 곳은 성우 본인이 메운다 — 이 프로젝트만 가진 강점이다. ⑤ 가공이 머신러닝이 아니라 DSP 라 줄마다 결과가 흔들리지 않는다.

**출시 줄은 어느 쪽?** TTS 로 만든 줄을 게임에 넣어 팔면 Steam 에 **AI 콘텐츠로 공개**해야 한다(내 목소리라도 예외 없음 — [출시에 걸리는 것](#release)). 공개는 금지가 아니라 상점 페이지 설명이다. 전부 직접 녹음으로 바꾸면 공개할 것이 없다 — 사용자가 정한다.

### 사용자가 직접 해야 하는 일

| 무엇 | 언제 | 얼마나 |
|---|---|---|
| 길 고르기 · 아래 [정할 것](#decide) 답 | 지금 | — |
| **내려받기 허락**(파이썬 3.12 · AMD 용 PyTorch · Qwen3-TTS 코드 · 모델 4.5 GB · 오디오 도구 — [시범 계획](#pilot)의 목록) | 시범 전 | 한 번 |
| 기준 녹음(아래 [녹음 안내](#recording)) → `D:\GrimoireVoice\raw\` | 시범 전 | 30 ~ 40 분 녹음 + 정리 |
| 시범 10 줄 듣고 고르기 · 높이 정하기 | 시범 뒤 | 한 시간 안팎 |
| (클라우드를 고르면) 계정 · 결제 · 표본 올리기 | — | Claude 는 하지 않는다 |

## 길 견줌 {#compare}

| | ① 내 PC 의 복제 TTS(Qwen3-TTS 등) | ② 클라우드 복제(ElevenLabs · Typecast 등) | ③ 직접 녹음 + 가공 | ④ 섞기(권함) |
|---|---|---|---|---|
| 한국어 품질 | 공식 지원. 한국어 수치는 만든 곳 자체 측정뿐 — 독립 평가 **확인 못 함**. 시범으로 귀로 판단 | 좋음(ElevenLabs · Typecast 한국어 공식) | 가장 좋음(성우 본인) | ③ 수준 + ① 의 속도 |
| 감정 · 츤츤 말투 | **참고 녹음이 말투를 끌고 간다**(Qwen3-TTS 복제 모델은 글 지시로 감정을 못 바꾼다). 감정별 참고 녹음이 필요 | 서비스마다 감정 태그 · 프리셋 | 연기 그대로 | 핵심 줄은 연기, 나머지는 참고 녹음 |
| 120 줄 한결같음 | 같은 참고 · 같은 씨앗으로 대체로 유지, 줄마다 3 ~ 5 번 뽑아 고른다(일반론) | 같음 | 회차가 바뀌면 흔들림(같은 장비 · 거리로 막는다) | 가공 사슬이 묶어 준다 |
| 표본 | 3 초부터(참고 녹음 + 그 글). 미세 조정은 GPT-SoVITS 가 「1 분」부터 — 넉넉히 10 ~ 30 분(추정) | ElevenLabs 즉석 1 ~ 2 분 · 전문 30 분 ~ 3 시간, Typecast 즉석 5 ~ 150 초 | 표본 대신 대사 전부 | 기준 녹음 30 ~ 40 분 + 핵심 줄 |
| 장비 | GPU — 이 PC 는 AMD 라 [빠듯함](#this-pc). CPU 로도 느리게 | 브라우저만 | 마이크 · 방 | ① + ③ |
| 시간 | 첫 설치 반나절 ~ 하루(막히면 더), 그 뒤 120 줄 뽑기 수십 분(추정) + 고르기 두세 시간 | 가입 · 학습(전문 복제 3 ~ 24 시간) | 녹음 두세 시간 + 고르기 · 정리 | ① + 핵심 줄 녹음 |
| 돈 | 0 원 | ElevenLabs 상업 $6 ~ $22/월, Typecast ₩9,900 ~ ₩29,000/월 | 0 원(장비 있으면) | 0 원 |
| 상업 라이선스 | Qwen3-TTS 코드 · 가중치 Apache-2.0 — 됨 | 유료 요금제만 상업 | 내 녹음 — 문제없음 | 됨 |
| 개인 정보 | **PC 안** | 서비스 서버에 보관 · 학습 기본값 켜짐(ElevenLabs · Typecast) | PC 안 | PC 안 |
| Steam AI 공개 | 필요(출시 줄에 남으면) | 필요 | 필요 없음 | TTS 줄이 남으면 필요 |

### 내 PC 에서 도는 복제 TTS — 후보 {#local}

> 확인 2026-12-02. 「게임 판매」 칸은 **가중치** 라이선스 기준이다.

| 모델 | 한국어 | 복제 방식 | 코드 | 가중치 | 게임 판매 | 메모 |
|---|---|---|---|---|---|---|
| **Qwen3-TTS** 1.7B Base(2026-01) | 공식(10 개 언어) | 3 초 즉석 복제(참고 소리의 글 `ref_text` 를 주면 더 좋음), 미세 조정 폴더 있음 | Apache-2.0 | Apache-2.0 | **됨** | 모델 파일 3.86 GB · 저장소 4.54 GB. 예제는 CUDA 기준, VRAM 수치 없음 — [모델](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base) · [코드](https://github.com/QwenLM/Qwen3-TTS) · [기술 보고서](https://arxiv.org/abs/2601.15621) |
| **GPT-SoVITS** v2Pro · v4 · V5 | 공식(v2 부터) | 5 초 즉석 + **「1 분」부터 미세 조정**(내 목소리를 단단히 묶는 정통 길) | MIT | MIT(HF 표시) | 됨(학습 데이터 출처는 **확인 못 함**) | 윈도우 설치는 CUDA · CPU 뿐, ROCm 은 리눅스만 — [코드](https://github.com/RVC-Boss/GPT-SoVITS) · [가중치](https://huggingface.co/lj1995/GPT-SoVITS) |
| Fun-CosyVoice3 0.5B | 공식(9 개 언어) | 즉석, 감정 · 속도 글 지시 · `[breath]` | Apache-2.0 | Apache-2.0(HF 표시) | 됨(카드에 「학술 목적」 면책 문구) | 설치가 리눅스 · NVIDIA 위주 — [모델](https://huggingface.co/FunAudioLLM/Fun-CosyVoice3-0.5B-2512) |
| Chatterbox Multilingual V3 | 공식(23 개 언어) | 즉석, 감정 세기 값 | MIT | MIT | 됨 — 모든 출력에 들리지 않는 워터마크 | 2026-08 부터 관리 끝 — [코드](https://github.com/resemble-ai/chatterbox) |
| ZONOS3-Mini(2026-11) | 공식(43 개 언어) | 5 ~ 10 초 즉석 | MIT(2 차 출처) | Apache-2.0 | 됨 | C++ 실행기가 Vulkan 을 써 AMD 에서 돌 수도(**확인 못 함**). 리뷰에서 VRAM 25 GB — [모델](https://huggingface.co/Zyphra/ZONOS3-Mini) |
| OpenVoice V2 + MeloTTS-Korean | 공식 | 음색 옮기기 | MIT | MIT | 됨 | 라이선스는 가장 깔끔, 표현력은 낮을 것(추정) — [코드](https://github.com/myshell-ai/OpenVoice) |
| IndexTTS2 | 언급 없음 | 즉석, 감정 벡터 | 자체 | 자체 | 조건부(월 사용자 1 억 · 매출 10 억 위안 미만) | 한국어가 없어 뺌 |

**쓰면 안 되는 것(가중치가 비상업)** — 코드가 MIT 여도 가중치가 막는다:

| 모델 | 가중치 라이선스 | 출처 |
|---|---|---|
| F5-TTS | CC-BY-NC-4.0 | [HF](https://huggingface.co/SWivid/F5-TTS) |
| Fish Speech · OpenAudio S1-mini · Fish S2 | CC-BY-NC-SA · Fish Audio Research License(상업은 따로 계약) | [HF](https://huggingface.co/fishaudio/openaudio-s1-mini) · [블로그](https://fish.audio/ko/blog/what-we-mean-by-open-source-for-s2/) |
| XTTS-v2(Coqui) | CPML(비상업), 회사는 문을 닫음(2 차 출처) | [HF](https://huggingface.co/coqui/XTTS-v2) · [토론](https://github.com/coqui-ai/TTS/discussions/4145) |
| MaskGCT | CC-BY-NC-4.0 | [HF](https://huggingface.co/amphion/MaskGCT) |
| Spark-TTS | CC-BY-NC-SA-4.0(한국어도 없음) | [HF](https://huggingface.co/SparkAudio/Spark-TTS-0.5B) |
| Higgs Audio v3 | 비상업(v2 는 연 10 만 사용자 넘으면 확장 라이선스) | [토론](https://huggingface.co/bosonai/higgs-audio-v2-tokenizer/discussions/8) |

- VibeVoice 는 TTS 코드가 지워졌고 상업 사용을 권하지 않는다([VibeVoice](https://github.com/microsoft/VibeVoice)). MegaTTS3 는 복제에 필요한 인코더가 공개되지 않았고 한국어가 없다. Kokoro 는 복제가 없다.

### 클라우드 — 견주기만 {#cloud}

> 확인 2026-12-02. **권하지 않는다** — 표본이 서버에 남고, 대부분 기본값으로 모델 학습에 쓴다. 성우에게 목소리는 생계 자산이다.

| 서비스 | 한국어 | 복제 · 표본 | 상업 요금제 | 표본 권리 · 학습 | 보관 | 동의 확인 |
|---|---|---|---|---|---|---|
| **ElevenLabs** | 공식(ko) | 즉석 1 ~ 2 분(10 초부터) · 전문 30 분 ~ 3 시간, 학습 3 ~ 24 시간 | Starter $6/월(즉석 · 상업), Creator $22/월(전문). 무료는 비상업 | 출력 권리는 내 것. 다만 올린 것에 **영구 · 취소 불가 라이선스**(서비스 개선 · 새 서비스), 학습 **기본 켜짐**(설정에서 끔, 지난 것엔 소급 안 됨) | 목소리 유래 데이터 마지막 이용 뒤 **최대 3 년**, 미국 | 목소리 캡차(10 초 안에 문장 읽기) |
| **Typecast**(한국) | 한국어 기본 | 즉석 5 ~ 150 초 · 프리미엄 5 분 넘게 | Basic ₩9,900/월(상업 가능) · Plus ₩29,000. 게임 안에 넣는 것은 문구 **확인 못 함** | 원본 권리는 내 것, 회사가 **AI 학습에 쓸 수 있음**, 거부는 이메일로만 | 삭제 요청 가능. 모델은 **내보낼 수 없고** 구독 중에만 씀(이미 만든 소리는 계속 씀). 저장 지역 **확인 못 함** | 본인 확인 + 동의(생체 정보일 수 있다고 적음) |
| Fish Audio | 지원 | 10 초 ~ 1 ~ 2 분 | Plus $11/월 | 영구 · 취소 불가 라이선스, 학습에 쓸 수 있음, 거부 문구 없음 | 완전 삭제가 안 될 수 있다고 적음 | **확인 못 함** |
| MiniMax | 지원 | 10 초 ~ 5 분 | 목소리당 $3 + 글자 백만당 $60 ~ 100 | 서비스 개선에 씀 | 7 일 안 쓰면 복제 삭제 | 계정 인증 |
| Resemble AI | 페이지 있음, 목록 **확인 못 함** | 10 초 · 전문 10 ~ 25 분 | Team $350/월 등, 상업 요금제 **확인 못 함** | 일반 학습엔 안 씀(묶은 데이터는 씀) | 계정 지우면 30 일 뒤 삭제 | 동의 녹음 |
| Azure 개인 음성 | 약 90 개 언어 | 5 ~ 90 초 | **제한 접근** — 마이크로소프트 관리 고객만, 1 인 개발자는 사실상 안 됨 | 학습에 안 씀 | 모델 · 동의 파일 보관 | 동의 문장 녹음 + 성문 대조 |
| Google Chirp 3 즉석 맞춤 음성 | ko-KR | 10 초 + 동의 10 초 | **허용 목록만**(영업 문의), 값 **확인 못 함** | **확인 못 함** | **확인 못 함** | 정해진 동의 문장 |

- **없어진 것**: Supertone(Play · API · Voice Builder) — 주주총회가 해산을 정했고(2026-07-15, [이데일리](https://en.edaily.co.kr/news/eda202607275504/)) 서비스는 2026-08-31 에 끝났다는 종료 공지(지금은 안 열림). PlayHT — 2025 년 메타가 팀을 데려가고 2025-12-31 에 닫음(2 차 출처 — [Murf](https://murf.ai/blog/play-ai-transition-guide)).
- **네이버 CLOVA 더빙**은 있지만 「MY 보이스」는 기본 목소리의 속도 · 크기만 바꾼다 — 내 목소리 복제가 아니다([NCP 가이드](https://guide.ncloud-docs.com/docs/clovadubbing-overview)). CLOVA 에서 스스로 하는 내 목소리 복제는 찾지 못했다(확인 못 함).
- 출처: ElevenLabs [요금](https://elevenlabs.io/pricing) · [이용 약관](https://elevenlabs.io/terms-of-use) · [개인 정보](https://elevenlabs.io/privacy-policy) · [전문 복제](https://elevenlabs.io/docs/product-guides/voices/voice-cloning/professional-voice-cloning) · [모델 언어](https://elevenlabs.io/docs/overview/models), Typecast [요금](https://typecast.ai/kr/pricing) · [정책](https://typecast.ai/kr/policy) · [API 약관](https://help.typecast.ai/en/articles/11872662-typecast-api-terms-of-use), Fish Audio [요금](https://fish.audio/plan/) · [약관](https://fish.audio/terms-of-service/), MiniMax [요금](https://platform.minimax.io/docs/guides/pricing-speech), Resemble [요금](https://www.resemble.ai/pricing/) · [개인 정보](https://www.resemble.ai/privacy-policy), Azure [개요](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/personal-voice-overview) · [제한 접근](https://learn.microsoft.com/en-us/legal/cognitive-services/speech-service/text-to-speech/limited-access) · [데이터](https://learn.microsoft.com/en-us/legal/cognitive-services/speech-service/custom-neural-voice/data-privacy-security-custom-neural-voice), Google [Chirp 3](https://docs.cloud.google.com/text-to-speech/docs/chirp3-instant-custom-voice).
- 그래도 클라우드를 고른다면: ElevenLabs(문서가 가장 분명, 목소리 캡차로 남이 내 목소리를 복제하지 못함, 학습 끄기를 스스로) — **첫 업로드 전에** 학습을 끄고, 목소리를 비공개로 두고, 대사를 다 뽑은 뒤 목소리와 계정을 지운다. 계정 · 결제 · 업로드는 사용자가 한다.

## 라이선스 — 코드와 가중치는 다르다 {#license}

- 복제 TTS 는 **두 겹**이다: 프로그램(코드)과 학습된 모델 파일(가중치). 코드가 MIT · Apache 여도 **가중치가 비상업(CC-BY-NC 등)이면 그 가중치로 만든 소리를 파는 게임에 넣을 수 없다**. 위 「쓰면 안 되는 것」이 그 경우다.
- 권하는 Qwen3-TTS 는 코드 · 가중치 모두 Apache-2.0 이다(모델 카드 머리 「License: apache-2.0」, 저장소 「Apache-2.0 license」 — 2026-12-02 확인).
- GPT-SoVITS 는 가중치가 MIT 로 표시돼 있지만, 학습 데이터 출처 · 딸린 모델의 라이선스가 분명하지 않다는 지적이 있다(**확인 못 함**). 미세 조정 길로 갈 때 다시 본다.
- 가공 도구(Audacity · ffmpeg · 플러그인)는 소리를 만드는 **도구로만** 쓰고 게임과 함께 배포하지 않는다 — 결과 WAV 에 조건이 따라오지 않는다(GPL 도 출력은 대개 묶지 않는다 — [GNU FAQ](https://www.gnu.org/licenses/gpl-faq.en.html)).
- **목소리 주인의 동의**(Q330 제안의 조건)는 사용자 본인 목소리라 풀린다. 다만 나중에 다른 사람(외주 성우)이 젬냥을 맡으면 그때 서면 동의 · 권리 계약이 필요하다.

## 개인 정보 — 목소리가 어디에 남나 {#privacy}

| 길 | 표본이 남는 곳 | 학습에 쓰이나 | 지우기 |
|---|---|---|---|
| 내 PC(①③④) | `D:\GrimoireVoice\` 뿐 | 아니오 — 모델은 내 PC 에서만 돈다 | 폴더를 지우면 끝 |
| ElevenLabs | 서비스 서버(미국), 마지막 이용 뒤 최대 3 년 | 기본 켜짐(끌 수 있음, 소급 안 됨) | 목소리 · 계정 삭제 |
| Typecast | 서비스 서버(지역 **확인 못 함**) | 쓸 수 있음(이메일로 거부) | 삭제 요청 |
| Fish Audio | 서비스 서버 | 쓸 수 있음(거부 문구 없음) | 완전 삭제가 안 될 수 있음 |

- 한국 개인정보보호법: 목소리는 생체정보의 예로 들고, **사람을 알아보거나 나이 · 감정을 추정하려고 기술적으로 처리하면** 민감한 생체인식정보로 다룬다(개인정보보호위원회 생체정보 지침 — [보안뉴스](https://m.boannews.com/html/detail.html?idx=100553) · [법률신문](https://www.lawtimes.co.kr/news/articleViewAmp.html?idxno=172836)). 복제 서비스의 화자 특징 값이 그것에 드는지는 확인 못 함. 로컬 길은 사용자 자신이 처리하므로 걱정이 없다.
- 내 PC 의 복제 모델(`D:\GrimoireVoice\model\`)도 **내 목소리를 누구든 낼 수 있게 하는 파일**이다 — 저장소 · 클라우드 동기화 · 메신저로 옮기지 않는다.
- 게임 안 보안: 출시 빌드에 들어가는 것은 **가공된 대사 WAV 뿐**이다(복제 모델 · 날 표본은 넣지 않는다). 가공된 대사로 다시 목소리를 복제할 수는 있다 — 모든 게임 대사가 지는 위험과 같다. 가공(높이 · 포먼트)이 원래 목소리와 거리를 두는 효과는 있다.

## 이 PC 에서 되나 {#this-pc}

> 읽기 전용 명령으로 2026-12-02 에 확인: 그래픽 카드 **AMD Radeon RX 9070**(RDNA4, 레지스트리 메모리 15.9 GB — NVIDIA 없음, `nvidia-smi` 없음) · CPU Ryzen 5 9600X(6 코어 12 스레드) · 메모리 31 GB · 윈도우 11 Pro(빌드 26300) · WSL 배포판 없음 · 시스템 파이썬 3.14 · C: 남은 자리 35 GB, **D: 1.4 TB**(모델 · 가상 환경은 D: 에).

**AMD 로 PyTorch 를 돌리는 길**(확인 2026-12-02):

- **윈도우 그대로**: AMD 의 「PyTorch on Windows」(ROCm 7.2.1 구성 요소, PyTorch 2.9)에 **RX 9070 이 올라 있다**([호환 표](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compatibility/compatibilityrad/windows/windows_compatibility.html)). 제한: **파이썬 3.12 만**, **학습(미세 조정) 지원 없음**, ROCm 전체가 아니라 PyTorch 만, 윈도우 11 만([제한](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/limitations/limitationsrad.html)). → 시스템 파이썬 3.14 는 못 쓰고 3.12 가상 환경을 따로 만든다. **추론(대사 뽑기)만** 된다.
- **WSL2 + ROCm 7.2.1**: 지원 목록에 RX 9070 이 있다(우분투 22.04 · 24.04, PyTorch 2.9.1 — [WSL 호환 표](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compatibility/compatibilityrad/wsl/wsl_compatibility.html)). 학습 제한은 그 문서에 없다 — 미세 조정이 필요하면 이 길(추정). WSL 우분투부터 설치해야 한다.
- 실제 사례: RX 9070 XT 에서 Qwen 계열 TTS 를 AMD 프리뷰 빌드로 돌린 설치기(2026-07)가 있다 — 내장 그래픽이 먼저 잡히는 문제를 `HIP_VISIBLE_DEVICES` 로 풀었다([이슈](https://github.com/jamiepine/voicebox/issues/918)). 공식 사례는 없다.
- **CPU**: 대부분 PyTorch 모델은 CPU 로도 돈다. 120 줄을 한 번 뽑는 일이면 느려도 쓸 만하다(추정).

| 후보 | 이 PC | 까닭 |
|---|---|---|
| DSP 가공 사슬(Audacity · 플러그인 · ffmpeg) | **돌릴 수 있음** | CPU 만 쓴다 |
| Qwen3-TTS 1.7B — 대사 뽑기 | **빠듯함** | 공식 예제는 CUDA 뿐. AMD 윈도우 PyTorch(파이썬 3.12)로 갈 길이 있고 사례가 하나 있다. 모델 파일 3.86 GB 라 16 GB 에 들어갈 것(추정). 안 되면 CPU |
| Qwen3-TTS 미세 조정 | **빠듯함** | 윈도우 AMD 는 학습 지원 없음 → WSL2 + ROCm 필요. 시범엔 쓰지 않는다(즉석 복제로 충분한지 먼저 본다) |
| GPT-SoVITS 미세 조정 | **빠듯함** | 윈도우 설치는 CUDA · CPU 뿐, ROCm 은 리눅스만 → WSL2 우분투. CPU 학습은 비현실적(추정) |
| Chatterbox Multilingual | 빠듯함 | cuda · cpu 만 — CPU 로는 됨(추정). 관리 끝 |
| ZONOS3-Mini | **확인 못 함** | Vulkan 실행기면 AMD 에서 돌 수도. 양자화 안 한 것은 VRAM 25 GB 보고 — 16 GB 에 넘칠 수 있음 |
| Applio(RVC) 음성 변환 | 빠듯함 | 추론은 CPU · DirectML, 학습은 **확인 못 함** |
| 클라우드 | (해당 없음) | 브라우저만 — 다만 권하지 않음 |

## 출시에 걸리는 것 {#release}

- **Steam**: 개발자 설문의 「미리 만든(Pre-Generated)」 AI 콘텐츠 — 「AI 도구의 도움으로 만들어 게임과 함께 나가 플레이어가 소비하는 것」, 예로 「소리」가 들어 있다([Steamworks 콘텐츠 설문](https://partner.steamgames.com/doc/gettingstarted/contentsurvey)). 2026-01 에 「개발 효율로만 쓴 AI 는 빼라」고 고쳤다([GamingOnLinux](https://www.gamingonlinux.com/2026/01/valve-tweak-steam-ai-disclosure-form-for-developers-to-clarify-its-for-content-consumed-by-players)). → **TTS 로 만든 대사가 출시 빌드에 남으면 공개 대상**이다. 내 목소리 복제에 대한 예외 문구는 없다(우리 해석). **개발 중에만 TTS 를 쓰고 출시 줄을 모두 직접 녹음으로 바꾸면 공개할 것이 없다.** 공개 내용은 상점 페이지에 나온다(2024-01 발표, 2 차 출처).
- **한국 AI 기본법**(2026-01-22 시행, 과태료 유예 1 년 넘게): 표시 의무는 「AI 사업자」(AI 를 만들거나 AI 로 서비스를 하는 사업자)에게 있고, AI 도구로 콘텐츠를 만드는 개인 · 창작자는 대상이 아니라는 보도가 있다([대한민국 정책브리핑](https://www.korea.kr/news/policyNewsView.do?newsId=148958380)). AI 음성이 든 게임을 파는 1 인 개발자가 대상인지는 **확인 못 함**. 딥페이크(실제 사람과 헷갈리는 결과물)는 늘 표시해야 하지만, 본인 목소리를 가공한 마스코트는 해당하기 어렵다(우리 해석).

## 녹음 안내 {#recording}

> 이 절은 표본을 **어떻게** 녹음하나다. 무엇을 녹음할지(방식마다 길이)는 길을 고른 뒤 정한다 — [사용자가 정할 것](#decide).

### 장비 · 방

- **마이크**: 쓰던 콘덴서 · 다이내믹 마이크면 된다(성우 시절 장비 그대로가 가장 좋다). USB 마이크도 된다 — 품질보다 **한결같음**이 중요하다: 모든 회차를 같은 마이크 · 같은 거리(주먹 하나 ~ 15 cm) · 같은 입력 크기로.
- **방**: 울림이 적은 곳(옷장 · 이불 · 흡음재). 에어컨 · 컴퓨터 팬 · 냉장고 소리를 끈다. 처음 2 초는 말하지 않고 방 소리만 담는다(잡음 제거 기준).
- **팝 필터**를 쓴다(「ㅂ · ㅍ」 터짐이 복제 모델에 그대로 배운다).
- 마이크 앞 효과(노이즈 게이트 · 컴프레서 · 리버브 · 자동 이득)를 **모두 끈다**. 가공은 나중에 한다 — 날 소리가 표본이다.

### 형식

| 항목 | 값 | 까닭 |
|---|---|---|
| 파일 | **WAV**(무압축 PCM) | MP3 · AAC 는 압축 흔적을 모델이 배운다 |
| 표본화 주파수 | **48 kHz**(44.1 kHz 도 됨) | 도구가 필요한 값(대개 16 ~ 44.1 kHz)으로 줄이는 것은 쉽고, 늘리는 것은 안 된다 |
| 비트 | **24 비트**(16 비트도 됨) | 여유 — 최대 크기 -6 ~ -3 dBFS 근처, 절대 0 dBFS(찢어짐)에 닿지 않게 |
| 채널 | **모노** | 스테레오 마이크면 한쪽만 |
| 한 파일 | 한 문장(2 ~ 12 초) | 긴 녹음 하나보다 문장별 파일이 미세 조정 · 고르기에 쉽다. 앞뒤 0.3 초 여백 |

### 파일 이름

`<묶음>_<번호>_<감정>.wav` — 영어 · 숫자 · 밑줄만(도구들이 한글 경로에서 깨지는 일이 잦다, [시작하기 — 프로젝트 경로](./setup)).

| 묶음 | 예 | 무엇 |
|---|---|---|
| `base` | `base_001_neutral.wav` | 아래 「고른 소리 문장」(보통 말투) |
| `line` | `line_Morning_2_sulky.wav` | 대사 표 줄 이름(`GemewLines.csv` 의 `Name`) 그대로 |
| `emo` | `emo_007_joy.wav` | 감정별 같은 문장 |
| `nv` | `nv_nyang_03.wav` · `nv_purr_01.wav` | 말 없는 소리 |

그리고 같은 폴더에 `transcript.csv`(`파일,글`) — 녹음한 글을 **녹음한 그대로**(더듬었으면 더듬은 대로) 적는다. 미세 조정은 글과 소리가 맞아야 한다.

### 두는 자리 — 저장소 밖 {#where}

- **`D:\GrimoireVoice\`** 를 권한다(이 PC 의 로컬 디스크, 남은 자리 1.4 TB). 저장소(`C:\Dev\Grimoire`) 밖이라 git · LFS · 다른 세션이 건드릴 일이 없다.
  - `D:\GrimoireVoice\raw\` — 날 녹음(지우지 않는다, 백업은 외장 디스크로)
  - `D:\GrimoireVoice\model\` — 만든 목소리 모델(이것도 **내 목소리의 복제**다 — 표본과 같은 무게로 다룬다)
  - `D:\GrimoireVoice\out\` — 만든 대사 WAV(가공 전 · 후)
- 저장소 안 `art/voice/raw/` 도 `.gitignore`(`art/**/raw/`)에 걸려 올라가지 않지만 권하지 않는다 — 그 규칙은 「다시 만들 수 있는 Codex 산출물」을 위한 것이라 누가 지워도 되는 폴더로 여긴다. 목소리 표본은 다시 만들 수 없다.
- 저장소에 들어가는 것은 **게임에 넣을 마지막 WAV 를 가져온 사운드 에셋**(`Content/Grimoire/Audio/Gemew/`(아직 없음) — LFS, 예정)뿐이다. 날 표본 · 모델 · 녹음 글은 올리지 않는다.
- 클라우드 동기화 폴더(OneDrive · 구글 드라이브 · 드롭박스)에 두지 않는다 — 그 순간 「PC 밖으로 나가지 않는다」가 깨진다.
- Claude 세션에도 표본을 맡기지 않는다(이 조사 세션은 표본을 받지 않았다). 시범 때 Claude 가 하는 일은 도구를 돌리는 명령을 짜는 것까지고, 들어 보고 고르는 것은 사용자 귀다.

### 읽을 글

#### 고른 소리 문장 {#phonetic}

한국어 자음 19 · 모음 21 · 받침 일곱 소리가 고루 들게 지은 문장(새로 지음 — 남의 글이 아니다). 보통 말투, 반말, 천천히 또박또박 한 번 + 평소 속도로 한 번.

1. 마법탑 꼭대기에서 별빛이 쏟아졌어.
2. 따뜻한 빵 냄새가 부엌 쪽에서 퍼져 와.
3. 겨울 숲은 쥐 죽은 듯 조용해.
4. 찢어진 지도를 풀로 꼼꼼히 붙였어.
5. 횃불이 꺼지기 전에 동굴을 빠져나가자.
6. 왜 자꾸 귀를 쫑긋 세우는 거야?
7. 얼음 위에 앉은 여우가 하품을 했지.
8. 파란 꽃잎 열두 장을 주머니에 넣었어.
9. 의자 밑에 떨어진 열쇠 좀 집어 줘.
10. 뭐든 괜찮아. 대신 늦지만 마.
11. 휘파람 소리가 계곡을 타고 메아리쳤어.
12. 낡은 책장 사이에서 깃털 펜을 찾았어.
13. 쌀쌀한 바람에 볼이 빨갛게 얼었네.
14. 닭이 울기도 전에 짐을 다 쌌어.
15. 외딴 오두막엔 촛불 하나만 흔들렸어.
16. 웬일로 네가 먼저 왔어? 희한하네.
17. 끓는 물에 약초 잎을 살짝 데쳐.
18. 흙 묻은 발로 침대에 올라오지 마.
19. 큰 늑대 발자국이 늪 쪽으로 이어졌어.
20. 엽서 뒷면에 짧게 고맙다고 적었어.

#### 젬냥 말투 대사

지금 대사 표(`Content/Grimoire/Data/GemewLines.csv`) 40 줄을 그대로 읽는다 — 파일 이름은 줄 이름(`line_<Name>_<감정>.wav`). 줄마다 **세 번** 다르게(무심하게 · 툭 던지듯 · 살짝 쑥스럽게) 녹음해 두면 나중에 고르거나 모델 학습에 쓴다. 츤츤의 기준은 [기획 — 목소리 · 대사](../spec/companion#voice)(말끝에 「냥」 없음, 혀 짧은 소리 없음).

#### 감정별

젬냥의 여덟 감정(평온 · 기쁨 · 호기심 · 놀람 · 졸림 · 경계 · 서운함 · 애정 — [기분](../systems/companion))마다 아래 다섯 문장을 그 감정으로 한 번씩(8 × 5 = 40 파일).

1. 저기 뭔가 있어.
2. 왔네.
3. 그거 나 줘.
4. 오늘은 여기까지야.
5. 너 진짜 이상한 녀석이야.

#### 말 없는 소리

| 파일 | 무엇 | 몇 개 |
|---|---|---|
| `nv_nyang_NN` | 「냥」 · 「냥냥」 · 「냐앙?」(짧게 · 물음 · 투덜) — **남의 기기에서 들리는 소리**(아래 [멀티](#multiplayer)) | 10 ~ 15 |
| `nv_purr_NN` | 골골(목 울림, 3 ~ 5 초) | 3 |
| `nv_yawn_NN` | 하품 | 3 |
| `nv_hmph_NN` | 「흥」 | 5 |
| `nv_hiss_NN` | 하악(경계) | 3 |
| `nv_chirp_NN` | 짧게 「끄릉?」(반가움 · 호기심) | 3 |

말 없는 소리는 TTS 로 만들지 않는다 — 복제 TTS 는 글을 읽는 도구라 골골 · 하품을 잘 못 낸다. 직접 내고 [가공](#process)한다.

## 「가공」 — 사람 목소리를 젬냥 목소리로 {#process}

> 확인 2026-12-02. 「(경험칙)」은 출처 없는 현장 기준 — 시범에서 귀로 정한다.

**먼저 연기, 그다음 가공.** 젬냥답게 들리는 몫의 반 이상은 성우가 처음부터 조금 높고 · 작게 · 짧게 연기하는 데서 나온다(경험칙). 가공은 그 위에 「사람보다 작은 몸」과 「마법 생물의 반짝임」을 얹는 일이다. 가공만으로 사람 목소리를 고양이로 바꾸면 인공적으로 들리기 쉽다 — 동물다움은 거친 성문음 · 숨소리에서 온다는 것이 생물 소리 디자이너들의 말이다([Sound Ideas — Designing Creature Vocals](https://sound-ideas.com/blogs/sound-ideas/designing-creature-vocals-part-1)).

### 길 셋

| 길 | 무엇 | 이 PC | 라이선스 | 판단 |
|---|---|---|---|---|
| **DSP 사슬**(머신러닝 없음) | 높이 · 포먼트 옮기기 + EQ + 얕은 코러스 + 짧은 반짝임 잔향 | CPU 로 바로 — GPU 필요 없음 | 도구로만 쓰므로 결과물에 조건 없음 | **권함** — 줄마다 결과가 같고(같은 설정 = 같은 목소리), 고치기 쉽다 |
| **음성 변환**(RVC 계열 — Applio) | 내 녹음을 「목표 목소리」로 바꾼다 | AMD 는 CPU · DirectML · 실험 경로(ZLUDA) — RX 9070 에서 되는지 **확인 못 함** | Applio 코드 MIT, 상업 이용 허용을 적었다(이용 약관 — 처리하는 음성이 내 것일 것)([Applio](https://github.com/IAHispano/Applio) · [약관](https://github.com/IAHispano/Applio/blob/main/TERMS_OF_USE.md)). 기본 가중치의 라이선스 문구는 **확인 못 함** | **나중** — 「젬냥 목소리」라는 목표 표본(10 분 넘게 권장 — [RVC README](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/blob/main/docs/en/README.en.md))이 따로 없어 이득이 작다. DSP 결과를 목표로 학습하는 우회는 된다 |
| **표본 하나로 흉내 내는 변환**(Seed-VC) | 1 ~ 30 초 참고 소리로 바로 | **확인 못 함** | 코드 · 가중치 GPL-3.0, 2025-11-21 보관(갱신 끝)([Seed-VC](https://github.com/Plachtaa/seed-vc)) | 권하지 않음 — 갱신이 끝났다 |

- so-vits-svc 는 AGPL-3.0 에 「학술용 · 제품용 아님」이라 적었고 2023-11 보관 — 빼다([so-vits-svc](https://github.com/svc-develop-team/so-vits-svc)).
- GPL 도구로 만든 **소리 파일**은 보통 그 도구 라이선스에 묶이지 않는다(「프로그램의 출력은 대개 코드의 저작권이 미치지 않는다」 — [GNU GPL FAQ](https://www.gnu.org/licenses/gpl-faq.en.html)). 도구를 게임과 함께 배포할 때만 문제가 된다. 이것은 해석이지 법률 자문이 아니다.

### DSP 사슬 — 권하는 설정에서 시작

| 차례 | 무엇 | 도구(무료 · 로컬) | 처음 값 |
|---|---|---|---|
| 1 | 높이(피치) 올리기 | **Graillon 3 Free**(피치 · 포먼트 ±12 반음, 무료판은 더블러 등만 빠짐 — [Auburn Sounds](https://www.auburnsounds.com/products/Graillon.html)) 또는 **MAutoPitch**(무료 묶음, 포먼트 ±12 — [Melda 설명서](https://develop.meldaproduction.com/download/documentation/MAutoPitch_intro.pdf)) | **+4 반음**(경험칙 +3 ~ +6. 이미 높게 연기했다면 +2 ~ +3) |
| 2 | 포먼트(목 · 입 크기) 올리기 | 같은 플러그인 | **+2 반음**(경험칙 +1 ~ +3, **피치보다 작게** — 피치만큼 올리면 다람쥐 소리) |
| 3 | EQ | Audacity 기본 | 120 Hz 아래 자름 · 2 ~ 4 kHz 살짝 올려 또렷이 · 8 ~ 12 kHz +2 dB(경험칙) |
| 4 | 얕은 코러스 · 디튠 | Audacity · 무료 플러그인 | 젖은 소리 10 ~ 20 %(경험칙) — 「사람 하나가 아닌」 결 |
| 5 | 반짝임 잔향(옥타브 위 시머) | 무료 리버브 | 0.8 ~ 1.5 초, 10 ~ 15 %(경험칙). 많으면 알아듣기 어렵다 |
| 6 | 크기 맞추기 | **ffmpeg** `loudnorm`(EBU R128, 두 번 재기 — [필터 문서](https://ayosec.github.io/ffmpeg-filters-docs/8.0/Filters/Audio/loudnorm.html)) | 줄마다 같은 기준(경험칙 -20 ~ -23 LUFS, 최대 -1 dBTP) · 최종 크기는 언리얼 사운드 클래스에서 |

- Audacity 의 「Change Pitch」에는 포먼트 칸이 없다(「고품질 늘리기」만 — [Audacity 설명서](https://www.audacityteam.org/manual/effects/pitch-and-tempo/change-pitch)). 그래서 포먼트는 플러그인으로.
- Audacity **매크로**로 같은 사슬을 여러 파일에 한꺼번에 건다(VST 도 넣을 수 있다 — [매크로 설명서](https://manual.audacityteam.org/man/macros.html)).
- 다른 길: Praat 「Change gender」(포먼트 비율 · 새 높이 중앙값 — [Praat](https://www.fon.hum.uva.nl/praat/manual/Sound__Change_gender___.html)), WORLD 보코더(수정 BSD — [WORLD](https://github.com/mmorise/World)). Rubber Band 는 GPL 이고 CLI 의 포먼트 옵션은 R2 엔진에서만 듣는다([Rubber Band](https://breakfastquay.com/rubberband/)) — 첫 후보는 아니다.
- 게임 크기 기준: ITU-R 보고서는 콘솔 게임이 대개 -24 ± 2 LKFS 라고 적는다([ITU-R BS.2434](https://www.itu.int/dms_pub/itu-r/opb/rep/R-REP-BS.2434-2018-PDF-E.pdf)). **대사 파일 하나의 공식 기준은 찾지 못했다.** 1 ~ 2 초 짧은 줄은 크기 재기가 불안정하니 귀로 함께 본다.

### 어디까지 자동, 어디부터 손

| 자동(일괄) | 사람(줄마다) |
|---|---|
| 앞뒤 무음 자르기 · 120 Hz 자르기 · EQ · 피치 · 포먼트 설정 · 코러스 · 잔향 · 크기 맞추기 · 이름 붙여 내보내기 · 언리얼 가져오기 | 줄마다 듣기 — 「ㅅ · ㅆ」 치찰음, 「ㅂ · ㅍ」 터짐, 높은 소리의 쇳소리, 숨소리 · 감정이 센 줄(「흥!」 · 외침)은 피치 ±1 반음 따로 · 속삭임 · 웃음(피치 추적이 깨진다) · **게임 안에서** 다른 소리와 함께 듣기 |

### 말 없는 소리(냥냥 · 골골 · 하품 · 흥)

- 「냥」 · 「흥」 — 사용자가 직접 연기해 대사와 **같은 사슬**로(같은 생물로 들리게).
- 골골 — 성대 프라이(낮게 긁는 소리)로 연기하면 피치를 거의 안 옮겨도 된다. 더 고양이답게 하려면 **라이선스가 확실한** 실제 고양이 녹음(CC0 · 산 효과음)을 아래에 낮게 깐다(경험칙).
- 하품 — 연기에 실제 고양이 하품을 10 ~ 30 % 섞는다(경험칙). 영화 · 애니메이션은 사람 연기 위에 실제 동물 소리를 겹치는 일이 흔하다([A Sound Effect — Smallfoot](https://www.asoundeffect.com/smallfoot-animation-sound)).
- 같은 소리가 되풀이되면 금방 귀에 걸린다 — 종류마다 변형 여럿 + 재생 때 높이 ±3 % 무작위.
- 음성 변환으로 「고양이 음색」을 만드는 길은 학습할 고양이 목소리 데이터가 없어 권하지 않는다.

## 게임에 넣는 길 {#pipeline}

> 상태: **계획** — 아래는 길을 고른 뒤 만들 것. 지금 코드는 `Voice` 칸이 비어 있으면 자막만 띄운다([젬냥 동행 구현 — 대사 · 목소리](../systems/companion)).

1. **대사 표가 정본**: `Content/Grimoire/Data/GemewLines.csv` 의 `Text` 가 자막이자 TTS 입력이다. 대사를 고치면 이 표를 고치고, 표에서 다시 만든다.
2. **한꺼번에 만들기**(PC 안, 저장소 밖): 표를 읽어 줄마다 WAV 3 ~ 5 개(다른 씨앗 · 다른 참고 감정)를 `D:\GrimoireVoice\out\<Name>\take_N.wav` 로 쏟는 스크립트. 감정은 `Mood` 칸에 맞는 참고 녹음(`emo_*_<감정>.wav`)을 고른다.
3. **사람이 고르기**: 줄마다 가장 나은 하나를 고른다(듣는 데 줄당 1 분 안팎 — 120 줄이면 두세 시간). 고른 것을 `D:\GrimoireVoice\pick\<Name>.wav`.
4. **가공 사슬**(일괄): 높이 · 포먼트 → 효과 → 크기 맞추기 → 48 kHz · 16 비트 모노 WAV. 같은 설정 파일로 모든 줄을 같이 돌린다(줄마다 손대면 목소리가 흔들린다).
5. **언리얼로 가져오기**: 헤드리스 에디터 스크립트 `import_gemew_voice.py`(예정 — `Scripts/Companion/` 에 둔다)가 `pick` 폴더를 `Content/Grimoire/Audio/Gemew/Voice/` 로 가져와 `SW_Gemew_<Name>`(예: `SW_Gemew_Morning_2`)를 만들고, 대사 표의 `Voice` 칸에 그 경로를 채운다. 말 없는 소리는 `Content/Grimoire/Audio/Gemew/NonVerbal/` 의 `SW_Gemew_NV_<종류>_NN` 를 사운드 큐(`SC_Gemew_NV_<종류>` — 무작위 하나 + 높이 ±3 %) 하나로 묶어 설정 `NonVerbalSounds`(종류 → 사운드)에 넣는다.
6. **사운드 클래스**: 대사는 `Voice` 클래스(음량 설정을 따로 둘 수 있게), 말 없는 소리는 `SFX`. 대사는 주인 기기에서 **2D**(지금 코드), 말 없는 소리는 젬냥 위치에서 **3D**(지금 코드 — `PlaySoundAtLocation`).
7. **자막**: 지금처럼 표의 `Text`(「이름: 대사」). 자막 시간은 지금 글자 수로 잰다 — 목소리가 들어가면 **소리 길이**와 글자 수 중 긴 쪽으로 바꾸는 것을 권한다(예정).
8. **언어**: 한국어만 녹음한다. 다른 언어판이 생기면 그 언어는 자막만 바꾸고 목소리는 한국어 그대로 두거나(애니메이션 식), 말 없는 소리만 내게 한다(예정 — 정할 것).

### 멀티 — 주인에게만 목소리, 남에게는 가끔 「냥냥」 {#multiplayer}

사용자 결정(2026-12-02): **젬냥 목소리는 주인에게만 들린다. 다른 사람에게는 가끔 「냥냥」 소리만 들린다.**

| | 지금 코드 | 사용자 결정 | 다른 점 |
|---|---|---|---|
| 주인 | 서버가 고른 대사를 주인 연결로만(`Client_Line`) — 자막 + `Voice`(비어 있음) | 같음 | 없음 |
| 남 | 젬냥이 말할 **때마다** 젬냥 자리에서 `Talk` 말 없는 소리(자리표시, 0.4 초 안 겹침) — `AGrimGemew::OnRep_Speak` | **가끔** 「냥냥」 | ① 소리가 「냥냥」으로 정해짐(지금은 비어 있는 자리표시) ② 「가끔」 — 지금은 말할 때마다 한 번. 넷이 함께 있으면 알리기 · 선물 대사가 많아 「냥냥」이 잦을 수 있다 |

- ①은 녹음(`nv_nyang_*`)을 `NonVerbalSounds` 의 `Talk` 에 넣으면 끝 — 코드 없음.
- ②는 「가끔」을 어떻게 셀지 정해야 한다(정할 것): 남의 기기에서 `Talk` 소리를 **확률**(예: 40 %)로 내거나, **쉬는 시간**(예: 같은 젬냥은 20 초에 한 번)을 두거나. 쉬는 시간이 들리는 양을 예측하기 쉬워 권한다. 바꾸면 `docs/systems/companion.md`「대사 · 목소리」와 설정 키 한 줄(예정).
- 몸짓 소리(골골 · 흥 · 하악 · 털 털기)는 지금처럼 모두에게 들린다 — 「냥냥」 외의 말 없는 소리를 남에게 막을지는 사용자 결정에 없다(지금대로 둔다고 적고 확인받는다).
- 젬냥 목소리가 사용자 본인 목소리라는 점: 다른 플레이어는 젬냥 **목소리를 듣지 않는다**(자막도 없다). 들리는 「냥냥」도 가공한 소리다. 사용자가 스트리머 · 영상으로 게임을 보면 그 화면의 주인 목소리는 들린다 — 그것은 막을 수 없다.

## 시범 계획 — 대사 10 줄 {#pilot}

> 상태: **계획** — 사용자가 길을 고르고 기준 녹음을 `D:\GrimoireVoice\raw\` 에 두고 **내려받기를 허락한 뒤** 연다. 아래 목록의 어느 것도 아직 내려받지 않았다.

### 내려받을 것(허락 뒤)

| 무엇 | 크기 | 출처 | 라이선스 | 왜 |
|---|---|---|---|---|
| 파이썬 3.12(설치기) | 확인 못 함(작음) | python.org | 내려받기 전 확인 | AMD 윈도우 PyTorch 가 3.12 만 받는다. 시스템 3.14 는 그대로 둔다 |
| AMD PyTorch on Windows(ROCm 7.2.1 · PyTorch 2.9 휠) | 확인 못 함(수 GB 로 짐작) | [AMD ROCm Radeon 문서](https://rocm.docs.amd.com/projects/radeon-ryzen/en/latest/docs/compatibility/compatibilityrad/windows/windows_compatibility.html) | 확인 못 함(PyTorch 본체는 BSD 계열 — 내려받기 전 확인) | RX 9070 에서 모델 돌리기. 드라이버(Adrenalin) 판 요구도 그때 본다 |
| Qwen3-TTS 코드 + 파이썬 꾸러미(transformers 등) | 확인 못 함 | [GitHub QwenLM/Qwen3-TTS](https://github.com/QwenLM/Qwen3-TTS) | Apache-2.0 | 복제 TTS |
| Qwen3-TTS-12Hz-1.7B-Base 가중치 | **4.54 GB**(모델 파일 3.86 GB) | [Hugging Face](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base) | Apache-2.0 | 〃 |
| Audacity | 확인 못 함 | audacityteam.org | 내려받기 전 확인(GPL 계열 — 도구로만 씀) | 가공 · 매크로 일괄 |
| Graillon 3 Free | 확인 못 함 | [Auburn Sounds](https://www.auburnsounds.com/products/Graillon.html) | 무료판 이용 조건 확인 못 함 | 높이 · 포먼트 |
| ffmpeg(윈도우 빌드) | 확인 못 함 | ffmpeg.org | LGPL 2.1+ / GPL 빌드([법적 고지](https://ffmpeg.org/legal.html)) — 도구로만 씀 | 크기 맞추기 · 형식 바꾸기 |

- 모두 **D:\GrimoireVoice\tools\**(가상 환경 · 모델 포함)에 둔다 — C: 는 35 GB 밖에 안 남았다.
- 계정이 필요한 것은 없다(Hugging Face 공개 모델은 로그인 없이 받는다 — 막히면 그때 묻는다).

### 할 일

1. 기준 녹음 확인 — 파일 이름 · 길이 · 형식(48 kHz · 모노)만 스크립트로 본다. Claude 는 소리를 열어 보지 않는다.
2. 설치(위 목록, 허락 뒤) → RX 9070 이 잡히는지 한 줄 시험. 안 잡히면 CPU 로 바꾸고 걸린 시간을 적는다.
3. 대사 10 줄을 줄마다 **3 번**(감정에 맞는 참고 녹음으로) 뽑는다:
   `Meet_0` · `Morning_2`(서운) · `Return_2`(기쁨) · `FoundHarvest_0` · `DangerCreature_1` · `Gift_1` · `Pet_2`(애정) · `PetTooMuch_0` · `Feed_1`(기쁨) · `Wake_0`(하품 섞임)
4. 같은 10 줄을 사용자가 **직접 녹음**한 것과 나란히 둔다.
5. 둘 다 가공 사슬을 **세 가지 높이**(피치 +2 · +4 · +6, 포먼트는 그 절반 안팎)로 돌린다.
6. 사용자가 듣고 고른다 — 보는 것: 발음(받침 · 「ㅆ」), 츤츤 말맛, 10 줄이 한 목소리인가, TTS 와 녹음이 섞여도 같은 생물로 들리나, 젬냥 높이.
7. 결과를 이 문서에 적는다(든 시간 · 막힌 곳 · 고른 높이 · TTS 가 쓸 만한 줄의 비율) → 길 확정 → 120 줄로.

시범에서 **판단할 것**: TTS 줄이 「쓸 만함」 비율이 높으면 ④ 그대로, 낮으면 ③(직접 녹음 + 가공) 쪽으로 기운다. 한국어가 어색하면 GPT-SoVITS 미세 조정(WSL2)을 두 번째 시범으로.

## 사용자가 정할 것 {#decide}

> **12-02 답**: 길 = 섞기([Q363](../spec/decisions#q363)), 시범 내려받기 · 두는 자리는 대사 세트 뒤로 보류([Q364](../spec/decisions#q364)), 출시 줄 TTS 는 보류([Q365](../spec/decisions#q365)). 냥냥 쉬는 시간 · 몸짓 소리 · 기획 고침 · 높이는 메인 기본값(결정 기록 12-02).

메인 세션이 미결 질문에 올린다. 각 줄의 **제안**이 이 문서의 권함이다.

- **길** — 섞기(내 PC 의 Qwen3-TTS + 핵심 줄 직접 녹음 + 같은 가공 사슬) / 직접 녹음 + 가공만 / 내 PC TTS 만 / 클라우드. **제안: 섞기.**
- **출시 줄에 TTS 를 남기나** — 남기면 Steam 에 AI 콘텐츠로 공개. **제안: 개발 · 빈칸 메우기엔 TTS, 출시 전 대사 표가 굳으면 시범 결과를 보고 정한다**(TTS 가 충분히 좋으면 남기고 공개, 아니면 전부 녹음).
- **시범 내려받기 허락** — [위 목록](#pilot)(파이썬 3.12 · AMD PyTorch · Qwen3-TTS 코드 · 모델 4.54 GB · Audacity · Graillon 3 Free · ffmpeg), 모두 `D:\GrimoireVoice\tools\` 에. **제안: 허락 — 기준 녹음이 준비되면.**
- **표본 · 모델 두는 자리** — **제안: `D:\GrimoireVoice\`**(저장소 밖, 클라우드 동기화 밖).
- **남에게 들리는 「냥냥」의 「가끔」** — 같은 젬냥은 N 초에 한 번(쉬는 시간) / 말할 때마다 확률. **제안: 쉬는 시간 20 초**(들리는 양이 예측된다).
- **「냥냥」 밖의 몸짓 소리(골골 · 흥 · 하악 · 털 털기)를 남에게도 들리게** — **제안: 지금대로 들리게**(목소리가 아니고 젬냥이 거기 있다는 느낌).
- **기획 문서의 「성우 녹음(한국어 한 사람)」** — 그 성우가 사용자 본인. **제안: 기획 · 결정 기록을 「사용자 본인 목소리(녹음 + 로컬 복제 TTS), 가공으로 젬냥 목소리」로 고친다.**
- **젬냥 목소리 높이** — **제안: 시범에서 피치 +2 · +4 · +6 셋을 듣고 고른다.**

## 덧붙임 — 대사 표에서 본 것

- `Meet_0` 와 `Morning_1` 의 글이 같다(「…뭘 봐. 아침이야.」). 녹음 · TTS 는 한 번만 하고 같은 소리를 쓰면 된다 — 일부러 같게 둔 것인지 대사 표 담당이 확인할 것.

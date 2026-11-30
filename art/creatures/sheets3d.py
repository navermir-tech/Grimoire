"""마법 생물 3D 모델링 시트(Tripo 멀티뷰 입력) — 조건 · 종별 3D 메모 · 프롬프트 · 자르기 · 검사 · 보드.

    python -X utf8 art/creatures/make_prompts.py                         # prompts/<id>-sheet.txt 도 이 파일의 sheet_prompt 로 쓴다
    bash art/tools/run_codex_job.sh art/creatures <id>-sheet <콘셉트.png>  # 한 장씩 뽑는다(참고 그림 = 콘셉트 정본)
    python -X utf8 art/creatures/sheets3d.py cut <시트.png> <결과 폴더>    # 여섯 칸을 잘라 views/ + check.json(일관성 수치)
    python -X utf8 art/creatures/sheets3d.py board <보드.jpg> <시트.png> …  # 문서용 보드(시트 여러 장을 한 장으로)
    python -X utf8 art/creatures/sheets3d.py layers-md [new]              # 문서 「마법 층」 표(MAGIC_LAYERS — new 면 새 종 2차 다섯)
    python -X utf8 art/creatures/sheets3d.py write-new                    # 새 종 2차 다섯(NEW5)의 시트 · 마법 층 프롬프트
    bash art/tools/run_codex_job.sh art/creatures <id>-layers <시트.png>,<콘셉트.png>  # 마법 층 완성 예상(문서 보드용)

조건의 정본은 docs/art/creature-3d.md 「좋은 Tripo 입력 시트」, 이 파일의 SHEET_RULES 가 그 조건을 GPT 에 주는 글이다.
시트 배치(1536 × 1024, 3 × 2 칸):
    위 줄   정면 · 왼쪽 옆(머리가 그림 왼쪽) · 뒤
    아래 줄 오른쪽 옆(머리가 그림 오른쪽) · 3/4 앞 · 3/4 뒤
Tripo 는 정면 · 왼쪽 · 뒤 · 오른쪽 넷만 받는다(art/tools/tripo.py multiview). 3/4 두 칸은 검수와 블렌더 정리 참고용이다.
자르기에 Pillow 가 필요하다(pip install --user pillow).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

VIEWS = ("front", "left", "back", "right", "q-front", "q-back")
VIEW_NAMES = {"front": "정면", "left": "왼쪽 옆", "back": "뒤", "right": "오른쪽 옆", "q-front": "3/4 앞", "q-back": "3/4 뒤"}

SHEET_LAYOUT = """- 배치: 가로 1536 × 세로 1024 한 장을 3 × 2 의 같은 크기 칸(512 × 512)으로 나눈다. 칸마다 같은 생물 하나, 칸 안에 꼬리 · 귀 · 뿔 끝까지 다 들어오게(칸 가장자리와 여백을 둔다).
  위 줄 왼쪽부터 ① 정면(생물이 보는 사람을 똑바로 봄) ② 왼쪽 옆(생물의 왼쪽 옆구리 — 머리가 그림 왼쪽을 향함) ③ 뒤(엉덩이 · 꼬리 쪽).
  아래 줄 왼쪽부터 ④ 오른쪽 옆(생물의 오른쪽 옆구리 — 머리가 그림 오른쪽을 향함) ⑤ 3/4 앞(왼쪽 앞 45°) ⑥ 3/4 뒤(오른쪽 뒤 45°).
  3/4 두 칸은 몸 전체를 45° 돌린 모습이다 — 옆모습에서 머리만 돌린 그림이 아니다(3/4 앞은 가슴과 왼쪽 옆구리가 함께, 3/4 뒤는 엉덩이와 오른쪽 옆구리가 함께 보인다).
"""

SHEET_RULES = """
[모델링 시트 조건 — 3D 모델러(Tripo 멀티뷰)에 넣는 그림이다. 예쁜 그림보다 이 조건이 먼저다]
{layout}- 같은 개체 · 같은 축척: 여섯 칸이 같은 디자인(무늬 · 색 · 뿔 가지 수 · 다리 수가 칸마다 같음), 같은 크기. 정면 · 옆 · 뒤의 키(바닥에서 머리 · 귀 끝까지)가 같고, 모든 칸의 발바닥이 같은 높이의 바닥선에 닿는다. 왼쪽 옆과 오른쪽 옆은 서로 거울처럼 같은 모양.
- 원근 없음: 눈높이(몸통 가운데 높이)에서 본 정투영 — 망원 렌즈처럼 앞뒤 크기 차이가 없다. 위에서 내려다보거나 아래에서 올려다보지 않는다.
- 중립 자세: 네발 짐승은 네 다리로 곧게 서서 무게를 고르게 싣고(걷거나 뛰거나 웅크리지 않음), 머리는 앞을 보고 입은 다문다. 두 발 생물은 A 자세(두 다리를 어깨너비로 벌리고, 팔은 몸에서 40° 쯤 벌려 아래로). 날개는 몸에서 떨어지게 반쯤 펴고, 꼬리 · 갈기 · 긴 털은 몸 · 다리와 겹치지 않게 뒤나 아래로 둔다. 다리 사이 · 팔과 몸 사이로 배경이 보여야 한다(정면 · 뒤 · 옆 모두).
- 조명: 고르고 평평한 스튜디오 빛(구름 낀 날 같은 빛). 강한 명암 · 그림자 · 반사광 · 가장자리 빛 · 하이라이트 없음 — 재질 색(알베도)이 그대로 보이게. 빛나는 부위(발광 재질)는 밝은 색으로 칠하기만 하고 빛 번짐 · 광채 · 빛줄기는 없다.
- 배경: 칸 구분 없는 하나의 연회색 단색(#BDBDBD 쯤) 바탕. 바닥면 · 바닥 그림자 · 풀 · 흙 · 무대 없음.
- 몸만: 마법 효과(안개 · 물보라 · 불티 · 빛가루 · 음파 · 바람 고리) · 떠 있는 장식 · 소품 · 사람 실루엣 · 색 변이 띠 · 칸 테두리 · 글자 · 숫자 · 화살표 없음. 마법은 몸의 재질과 무늬로만 남긴다.
- 마법 부위는 줄이지 않는다: 그 종을 마법 생물로 만드는 부위(뿔 · 갈기 · 등 능선 · 비막 · 숯 꼬리 등)는 콘셉트의 크기 · 부피 · 길이 · 색 대비 그대로 — 덩어리로 정리해도 실루엣에서 먼저 읽혀야 한다. 몸 메시로 못 만드는 것(투명감 · 빛 · 흩어지는 것)만 색으로 남긴다.
- 덩어리로 정리: 털 · 깃 · 갈기 · 잎은 낱가닥이 아니라 큼직한 다발 · 덩어리로(조각한 듯 또렷하게). 수염 · 더듬이 · 가는 줄기 · 잔뿌리처럼 가는 조각은 빼거나 굵고 짧게. 반투명 · 유리 · 물 재질은 불투명하게 그리되 색으로 그 재질을 알린다(투명감은 나중에 언리얼 재질로 낸다).
- 결: 콘셉트와 같은 회화적 사실 재질(털 결 · 껍질 · 깃 · 비늘의 색과 결이 살아 있게). 귀여운 마스코트풍 · 만화 · 치비 · 다른 게임 생물 닮음 금지.
"""

# 종별 3D 메모 — 콘셉트에서 Tripo 가 망칠 부분을 어떻게 덩어리로 정리하나, 무엇을 빼서 따로 만드나.
# path: tripo(멀티뷰) · blender(직접 모델링 — 시트는 참고 그림), status: 콘셉트 확인 상태(docs/art/creature-3d.md 「디자인 정본」).
SHEET_3D = {
    "jackalope": dict(
        path="tripo", status="confirmed",
        note="네 발로 곧게 선 산토끼(뛰지 않음). 귀 둘은 위로 곧게 서서 서로 떨어져 있다. 이마의 뿔이 이 종의 마법 부위다 — 콘셉트 크기 그대로: 끝이 귀 끝 높이 가까이 닿을 만큼 크게(귀 길이와 거의 같은 높이) 위 · 뒤로 뻗은 사슴뿔 한 쌍 — 굵은 줄기 하나에 가지 셋 · 넷, 끝은 뭉툭. 작은 돌기 뿔 금지, 머리 크기보다 확실히 크다. 뿔 색은 콘셉트처럼 밝고 맑은 연두(몸 털의 갈색과 확 다른 색, 불투명) — 정면 · 옆 · 뒤 어느 칸에서나 뿔이 귀와 떨어져 실루엣에서 또렷이 읽힌다. 뒷다리의 길게 갈라진 털은 끝이 연두로 물든 넓적한 털 다발 서너 개로 다리에 붙인다. 꼬리는 짧고 둥근 털 뭉치. 수염 없음.",
    ),
    "kelpie": dict(
        path="tripo", status="confirmed",
        note="네 다리로 곧게 선 날렵한 말, 머리는 들어 앞을 본다. 갈기와 꼬리가 이 종의 마법 부위다 — 콘셉트의 부피 · 길이 그대로, 짧게 줄이지 않는다. 갈기 · 꼬리의 가닥은 말갈기 털 · 머리카락 결이 아니라 **물풀 · 다시마 같은 납작하고 넓은 리본 잎**이다 — 리본마다 폭이 손바닥만 하고 가장자리가 물결치며, 리본 사이가 갈라져 하나하나 보인다. 갈기는 정수리 앞머리부터 목덜미 끝까지 이어진 그런 물풀 리본 다발 대여섯 가닥이 목 양옆으로 길게 흘러 어깨 아래 · 가슴 높이까지 내려온다(앞다리와는 떨어져 있다). 꼬리는 엉덩이에서 뒤아래로 흐르는 굵은 물풀 다발 대여섯 가닥으로 발목 높이까지 길고, 부피가 몸통 높이의 절반쯤 — 뒷다리와 떨어져 있고 땅에는 닿지 않는다. 갈기 · 꼬리 색은 콘셉트처럼 밝은 청록에서 하늘색 · 연두빛으로 끝이 밝아지는 그라데이션(몸보다 훨씬 밝게, 불투명), 가닥 안에 물결 결이 흐른다. 몸은 짙은 청록 털에 은은한 물결 결만 — 몸에 굵은 줄무늬를 그리지 않는다. 물방울 · 발굽 물보라 없음.",
    ),
    "black-dog": dict(
        path="tripo", status="feedback-applied",
        note="네 다리로 곧게 선 큰 검은 늑대, 머리는 수평으로 앞을 보고 입을 다문다, 귀는 곧게 섰다. 털은 큼직한 다발로 조각한 듯, 목 갈기도 덩어리. 숱 많은 꼬리는 뒷다리에서 떨어지게 뒤아래로 늘어뜨린다. "
             "등줄기 · 어깨의 숯 결과 갈라진 틈의 호박색 불씨 빛은 털 다발 위의 주황 색 무늬로만(빛 번짐 없음). 눈은 호박색. 그림자 안개 · 발밑 웅덩이 · 불씨 없음.",
    ),
    "wolpertinger": dict(
        path="tripo", status="feedback-applied",
        note="네 다리로 선 날다람쥐 · 슈가글라이더 체형(다리는 꼭 넷, 날개 · 팔 따로 없음). 비막은 접혀서 앞다리 손목에서 뒷다리 발목까지 옆구리를 따라 늘어진 두툼한 털 주름 한 장 — 몸 옆에 또렷한 판으로 보이고 다리 사이 틈은 남긴다. "
             "비막 안쪽 잎맥 같은 혈맥은 연녹색 색 무늬로만. 넓적한 꼬리는 뒤로 수평에 가깝게 뻗어 몸 위로 말리지 않는다. 이마의 뿔은 콘셉트처럼 작은 노루 뿔 한 쌍 — 두세 갈래, 길이는 귀보다 짧고 가지 끝은 뭉툭하게(큰 사슴뿔 금지). 털은 콘셉트처럼 짙은 적갈색(밤색) — 연한 갈색 · 베이지 금지, 배 · 턱 아래만 크림색. 비막은 연녹색 바탕에 더 밝은 연녹색 잎맥 혈맥이 또렷하게. 머리 · 귀 크기는 콘셉트의 실제 날다람쥐 비율 그대로(머리는 몸통 길이의 1/4 쯤, 귀는 머리 높이를 넘지 않음) — 귀엽게 키우지 않는다. 털은 사실적인 짧은 털 결. 긴 꼬리도 자기 칸 안에 들어오게 몸을 칸 가운데에 둔다. 눈은 크지 않게(만화 눈 금지), 노란색 · 검은 줄무늬 금지.",
    ),
    "erdhenne": dict(
        path="tripo", status="feedback-applied",
        note="두 다리로 선 묵직한 검은 들닭, 날개는 몸에 붙여 접고 목은 곧게. 볏 · 고기수염 없음 — 머리 꼭대기에 작은 흙빛 돌 비늘 장식이 붙어 있다(떠 있는 돌 셋은 그리지 않는다 — 따로 만든다). "
             "깃은 흙빛 금속 광택의 단단한 비늘 깃 덩어리, 꽁지깃은 큼직한 깃 다발 몇 개로 위뒤로 부채꼴. 다리의 깃털 장화는 발목을 감싼 덩어리, 땅을 파는 넓은 발톱 발은 바닥에 평평하게.",
    ),
    "barometz": dict(
        path="tripo", status="confirmed",  # Q250 답 A(2026-11-30)
        note="네 다리로 곧게 선 통통한 양, 머리는 앞을 본다. 털은 고사리 · 이끼가 겹친 큼직한 잎 덩어리로(낱잎 아님) 몸을 덮고 다리 아래쪽은 드러난다. 굽은 숫양 뿔은 단단한 덩어리 — 감긴 덩굴은 뿔 표면에 붙은 굵은 줄기로. "
             "등의 가는 줄기와 솜털 꼬투리는 그리지 않는다(따로 만든다). 발굽 둘레 뿌리털 없음(FX · 데칼).",
        # B안(raw/rejected/barometz-sheet-b.png) — 옛 글 설명(「양털 대신 이끼 · 고사리」)을 따른 판, Q250 에서 A 를 골라 쳐냄. 위 note 의 첫 두 문장을 이것으로 바꿔 뽑았다.
        alt="네 다리로 곧게 선 통통한 양, 머리는 앞을 본다. 흰 양털 · 곱슬 양털이 한 올도 없다 — 목 · 가슴 · 배 · 몸통 · 엉덩이 · 꼬리 · 다리 윗부분까지 온몸의 털이 이끼와 고사리 잎이 겹친 큼직한 초록 잎 덩어리다(낱잎 아님). "
            "정면에서 보는 가슴 · 목 아래와 옆에서 보는 배 아래쪽도 초록 이끼다 — 크림색 · 베이지색 털이 보이는 곳은 얼굴뿐. 다리는 무릎 위까지 이끼, 그 아래는 짧은 털의 짙은 갈색(털 장식 없음). 콘셉트처럼 몸 전체가 초록 덤불 덩어리로 읽힌다.",
    ),
    "wisp-moth": dict(
        path="blender", status="concept-only",
        note="손바닥만 한 나방 한 마리. 날개 넷을 좌우로 평평하게 다 편 자세(다리는 몸 아래로 접음). 배 · 가슴은 불투명한 호박색 덩어리, 날개는 빛줄기 무늬가 있는 얇은 판 — 불투명하게 칠하되 무늬가 또렷하게. 깃털 더듬이는 굵고 짧은 판 모양 둘. "
             "다리는 가늘어도 된다(블렌더로 만든다).",
        layout="""- 배치(이 종만 다름): 가로 1536 × 세로 1024 한 장을 3 × 2 의 같은 크기 칸(512 × 512)으로 나눈다. 칸마다 같은 나방 하나, 같은 축척.
  위 줄 왼쪽부터 ① 위에서 똑바로 내려다본 모습(등 쪽 — 날개 넷을 좌우로 평평하게 다 펴서 날개 무늬가 한 장의 도안처럼 다 보이게) ② 왼쪽 옆(머리가 그림 왼쪽) ③ 정면(머리 쪽에서 — 날개는 좌우로 수평).
  아래 줄 왼쪽부터 ④ 아래에서 똑바로 올려다본 모습(배 쪽 — 다리 · 배 마디가 보이게) ⑤ 3/4 앞 위(몸 전체를 45° 돌리고 위에서 30°) ⑥ 뒤(꽁무니 쪽에서).
  날개 무늬 · 더듬이 모양 · 몸 마디 수가 여섯 칸에서 같다.
""",
    ),
    "mandrake": dict(
        path="tripo", status="confirmed",
        note="두 뿌리 다리로 선 늙은 인삼 뿌리 사람, A 자세 — 두 갈래 다리는 어깨너비로 벌리고 곁뿌리 두 팔은 몸통에서 40° 쯤 벌려 아래로(끝은 굵은 뿌리 갈래 셋, 사람 손 아님). 입은 작게 벌린 둥근 구멍(비명 아닌 기본 얼굴), 옹이 눈 구멍 둘. "
             "온몸의 수염 잔뿌리는 굵고 짧은 몇 가닥만 몸에 붙인다. 머리 꼭대기 잎 다발은 큼직한 넓은 잎 대여섯 장이 위로 둥글게 모인 덩어리, 보랏빛 꽃과 주황 열매는 잎 사이에 붙어 있다.",
    ),
    "foxfire-fox": dict(
        path="tripo", status="concept-only",
        note="네 다리로 곧게 선 날렵한 붉은여우, 머리는 앞을 보고 입을 다문다. 꼬리는 하나 — 뒤로 수평에 가깝게 뻗어 몸 · 뒷다리와 떨어진다. 꼬리 반 이상은 검게 탄 숯 같은 털 덩어리, 그 틈의 주황 불씨는 색 무늬로만(불꽃 · 불길 · 빛 번짐 없음). "
             "다리 · 귀 끝은 검다. 머리 둘레 여우불 구슬 없음(FX).",
    ),
    "hill-boar": dict(
        path="tripo", status="confirmed",
        note="네 다리로 곧게 선 소만 한 멧돼지, 머리는 수평으로 앞을 본다. 등의 바위 능선이 이 종의 마법 부위다 — 콘셉트 높이 그대로: 목덜미에서 엉덩이까지 들쭉날쭉한 두툼한 선돌 일고여덟 장이 산맥처럼 솟고, 어깨 위의 가장 큰 돌판은 등에서 위로 솟은 높이가 머리 높이만큼(어깨 높이의 절반 가까이), 엉덩이 쪽으로 낮아진다. 돌판은 등에 단단히 박힌 두꺼운 바위(얇은 칼날 아님), 돌판 사이 · 밑동의 금에만 주황 · 금색 무늬(발광 자리) — 옆구리 · 다리 · 머리 털에는 주황 무늬가 없다(털은 짙은 흙빛 한 가지). 위로 휜 굵은 엄니는 결 있는 매끈한 돌. 털은 큼직한 덩어리. 꼬리는 짧게 아래로. 발자국 들꽃 · 흙덩이 · 갈라진 땅 없음. 흰 털 · 여러 눈 · 촉수 금지.",
    ),
}


def sheet_prompt(c):
    cid, reg, name, src, adapt, main, sub, size, height, temper, role, habitat, use, rarity, look = c
    s3 = SHEET_3D.get(cid)
    note = f"- 이 종의 3D 정리: {s3['note']}\n" if s3 else ""
    return (
        f"$imagegen\n"
        f"그리모리 마법 생물 「{name}」의 3D 모델링 시트(Tripo 멀티뷰 입력용). 함께 준 콘셉트 그림과 같은 개체다 — 머리 모양 · 비율 · 색 · 무늬 · 마법 부위를 그대로 지키고, "
        f"콘셉트의 동작 · 마법 효과 · 배경 · 사람 실루엣 · 아래 색 변이 띠는 따르지 않는다.\n"
        f"- 생김새(확인용): {look}\n"
        f"- 크기: {size}({height}).\n"
        f"{note}"
        f"{SHEET_RULES.replace('{layout}', s3.get('layout', SHEET_LAYOUT) if s3 else SHEET_LAYOUT)}"
        f"- 결과 PNG 를 raw/{cid}-sheet.png 로 복사한다.\n"
    )


# ── 마법 층 ──────────────────────────────────────────────────
# Tripo 는 몸 메시 하나만 만든다. 그 종을 마법 생물로 만드는 나머지(따로 만드는 부위 · 재질 마스크 · FX)가 빠지지 않게
# 종마다 네 층으로 적는다. 정본은 이 표, 문서 표는 `sheets3d.py layers-md` 로 뽑는다(docs/art/creature-3d.md 「마법 층」).
#   body  = Tripo 몸 메시에 들어가는 것(형태 · 실루엣)
#   parts = 따로 만드는 부위(블렌더) — 소켓 · 본에 붙인다
#   masks = 발광 · 색 변이 재질 마스크(언리얼 머티리얼 인스턴스 파라미터)
#   fx    = 나이아가라 · 데칼
MAGIC_LAYERS = {
    "jackalope": dict(
        body="산토끼 몸 · 콘셉트 크기의 가지 적은 사슴뿔 한 쌍 · 끝이 연두로 물든 뒷다리 털 다발",
        parts="없음(뿔은 몸 메시에 — 재질 슬롯만 몸 털과 나눈다)",
        masks="**뿔 마스크** — 색 변이 파라미터(기본 연두 · 암수 하늘 · 돌연변이 호박 / 보라), 은은한 발광 + 뿔 속을 흐르는 바람 결 무늬(UV 패닝). 뒷다리 털끝 연두 마스크(뿔과 같은 색 파라미터)",
        fx="뒷발 아래 바람 고리(도약 때) · 몸을 따라 흐르는 바람 줄기 · 맴도는 씨앗",
    ),
    "kelpie": dict(
        body="말 몸 · 갈기와 꼬리의 **부피 덩어리**(콘셉트 길이 · 부피의 불투명 속심 — 실루엣을 지킨다)",
        parts="**물풀 가닥**(블렌더 — 갈기 · 꼬리 속심 겉에 겹치는 리본 카드 · 가는 튜브 15 ~ 25 가닥, 목 · 꼬리 본 사슬에 붙여 달릴 때 흔들림)",
        masks="**갈기 · 꼬리 물 재질** — 가닥은 반투명 · 굴절 흉내 · 가장자리 빛(프레넬) · 흐르는 물결 노멀 패닝, 속심은 밝은 청록 발광 그라데이션. 몸 털의 물결 결 은은한 발광",
        fx="발굽 아래 물 원판(물 위 달리기) · 뒤로 남는 물보라 자취 · 갈기 · 꼬리 끝 물방울",
    ),
    "black-dog": dict(
        body="큰 늑대 몸 · 숯 결 털 덩어리",
        parts="없음",
        masks="**숯 틈 불씨 발광**(맥박 파라미터 — 밤 경비 때 밝아짐) · 눈 호박색 발광",
        fx="**그림자 안개**(다리 · 등에서 피어오름) · 발밑 그림자 웅덩이(데칼) · 발자국의 불씨",
    ),
    "wolpertinger": dict(
        body="날다람쥐 몸 · 접힌 비막 · 작은 노루 뿔 · 고리 무늬 꼬리",
        parts="**활공 비막** — 비막 본(앞 · 뒷다리 사이)으로 펴는 리깅, 안 되면 활공 전용 펼친 메시로 바꿔 끼움(2단계 리깅 조사에서 정함)",
        masks="**비막 혈맥 발광**(잎맥 무늬, 활공 때 밝아짐) · 뿔 색",
        fx="뒤로 남는 바람 자취 · 맴도는 나뭇잎",
    ),
    "erdhenne": dict(
        body="묵직한 들닭 몸 · 머리의 작은 돌 비늘 장식 · 깃털 장화 · 비늘 깃",
        parts="**떠 도는 돌 셋**(블렌더 납작한 흙빛 돌 3 — 머리 소켓에 붙인 회전 컴포넌트, 울 때 빨라짐)",
        masks="깃 끝 흙빛 금속 광택(메탈릭 마스크) · 떠 도는 돌의 은은한 금빛 금(울 때 발광)",
        fx="발밑 금빛 동심원 진동 무늬(데칼 — 울 때) · 튀어 오르는 흙 알갱이",
    ),
    "barometz": dict(
        body="양 몸 · 이끼 · 고사리 털 덩어리 · 덩굴 감긴 숫양 뿔(크림 양털 + 이끼 · 고사리 망토 — Q250 A)",
        parts="**등의 가는 줄기 + 솜털 꼬투리**(블렌더 곡선 줄기 5 ~ 6 + 꼬투리, 흔들림 본) · 밤에 내리는 발굽 뿌리(블렌더 뿌리 메시, 쉴 때만 보임)",
        masks="이끼 사이 빛나는 녹색 맥(밤에 발광) · 꼬투리 은은한 발광",
        fx="땅 위로 퍼지는 빛나는 맥(데칼 — 뿌리 내릴 때) · 떠오르는 포자",
    ),
    "wisp-moth": dict(
        body="없음 — Tripo 를 쓰지 않는다(Q252)",
        parts="**블렌더 전부**: 가슴 · 배 마디 덩어리 + 날개 카드 넷(시트의 등 쪽 그림) + 깃털 더듬이 카드 + 날갯짓 본 2",
        masks="**배 · 가슴 호박 등불 발광** · 날개 빛줄기 무늬 발광 + 알파(반투명)",
        fx="**떼**(나이아가라 메시 파티클 3 ~ 5 마리) · 나방이 남기는 빛 자취 · 빛가루",
    ),
    "mandrake": dict(
        body="걷는 인삼 뿌리 몸 · 잎 다발 머리 · 보랏빛 꽃 · 주황 열매",
        parts="가는 잔뿌리 수염(선택 — 블렌더 카드) · 잎 흔들림 본",
        masks="없음(자연물 — 사실 재질만). 열매 아주 약한 광택",
        fx="**비명 음파 고리**(뽑힐 때 — 둘레 기절 범위를 보이게) · 튀는 흙먼지 · 잔돌",
    ),
    "foxfire-fox": dict(
        body="붉은여우 몸 · **숯 꼬리 덩어리**(꼬리 반 이상이 검게 탄 숯 털)",
        parts="**여우불 구슬 셋**(블렌더 작은 구 메시 + 점광 — 머리 둘레 궤도 컴포넌트, FX 와 함께)",
        masks="**숯 꼬리 불씨 발광**(맥박 — 불 지필 때 밝아짐) · 눈 호박색",
        fx="여우불 구슬 빛 · 꼬리 불티 · 풀끝에 옮겨붙는 불씨",
    ),
    "hill-boar": dict(
        body="소만 한 멧돼지 몸 · **등 바위 능선**(콘셉트 높이 · 일고여덟 장) · 돌 엄니",
        parts="없음(능선은 몸 메시 — 우두머리 보스는 크기 파라미터로 키움)",
        masks="**돌판 사이 금 발광**(돌진 때 맥박) · 털 / 돌 재질 슬롯 나눔",
        fx="갈라지며 솟는 땅 · 떠오르는 흙덩이 · 돌 조각 · 발자국마다 피는 들꽃",
    ),
}


# ── 새 종 2차(Q221 에서 고른 다섯 — 2026-11-30 사용자 「산산이, 방울코, 정동걸음이, 거울못, 불씨도둑」) ──
# 정본(고리 · 생김새 · 크기)은 art/creatures/ideas.py IDEAS, 콘셉트는 raw/<id>.png. 여기는 3D 시트 메모 · 마법 층만.
NEW5 = ("shatterling", "bubble-snout", "geode-walker", "mirror-pond", "ember-thief")

SHEET_3D.update({
    "shatterling": dict(
        path="tripo", status="concept-only",
        # 참고 그림은 정본 콘셉트(raw/shatterling.png — 흩어진 무지갯빛 결정 조각) 하나. 첫 판(shatterling-t1 — 털 몸에 매끈한 판)은 갑옷 · 장난감 쪽으로 끌어 뺐다(2026-11-30 메인 검수)
        refs=("shatterling.png",),
        # 2026-11-30 메인 검수: 첫 통과 판이 「불투명하고 매끈한 플라스틱 갑옷 판 + 만화 큰 눈 — 장난감 로봇 토끼」 → 깎은 결정 조각 · 콘셉트 눈 비율로 다시
        note="네 다리로 곧게 선 작은 짐승(새끼 사슴과 토끼 사이), 머리는 앞을 본다. 흩어지지 않고 모여 있는 모습이지만, 몸은 **무지갯빛 결정 조각들이 모여 이룬 것**으로 읽혀야 한다 — 콘셉트 그림의 조각들을 한데 모은 모습. "
             "**장난감 · 플라스틱 · 갑옷 판 · 로봇처럼 보이면 실패**: 매끈하게 이어 붙인 곡면 판, 판을 두른 굵은 금테, 쨍한 분홍 · 청록 원색 금지. "
             "조각은 **깎은 보석 결정**이다 — 조각마다 납작하게 깎인 면(패싯)이 서너 개 있어 면마다 밝기가 조금씩 다르고, 조각 모서리를 따라 가는 밝은 선(모서리 하이라이트를 색으로 칠함), 조각 가운데는 안쪽에서 비치듯 조금 더 밝고 맑은 색. "
             "조각 색은 콘셉트처럼 **채도를 낮춘 옅은 무지갯빛** — 연한 청록 · 장밋빛 분홍 · 호박 · 연보라가 한 조각 안에서도 비스듬히 섞인 오팔 같은 빛깔, 바탕은 맑은 유리 같은 옅은 회백. "
             "조각 크기는 제각각(손톱만 한 것부터 몸통 높이의 1/4 쯤까지 섞임, 잔가루는 아님) — 비늘처럼 살짝 겹치거나 사이에 좁은 틈이 있어 **조각 하나하나가 따로 떨어질 것처럼** 보인다(틈 속은 옅은 금빛 · 어두운 속살이 살짝 보임, 몸 실루엣은 끊기지 않게). 조각 가장자리의 금빛은 가는 선 정도. "
             "긴 귀 둘이 이 종의 마법 부위다 — 콘셉트 크기 그대로(머리 높이의 두 배쯤) 위로 곧게 서서 서로 떨어져 있고, 귀는 길쭉한 결정 조각 두세 장이 겹친 것. "
             "얼굴은 콘셉트처럼 옅은 크림 · 진줏빛 매끈한 결정 판에 **콘셉트 비율의 눈**(머리 폭의 1/5 쯤 크기의 순한 호박색 눈 둘 — 만화 같은 큰 눈 · 속눈썹 금지), 작은 코. "
             "가슴 한가운데 심장 모양 결정 하나는 따뜻한 호박 · 주황(발광 자리 — 빛 번짐 없이 색만, 안쪽이 더 밝게). 다리는 가늘어도 결정 조각 서너 마디로 두께가 있게(성냥개비 다리 금지), 발은 작은 결정 발굽. 꼬리는 짧고 둥근 결정 다발. "
             "조각은 불투명하게 칠하되 깎은 면 · 모서리 선 · 안쪽 밝음으로 결정임을 보인다(투명감 · 굴절은 언리얼 재질). 떠 있는 조각 · 빛 실 · 빛 번짐 · 반짝이 별 없음. 수염 없음.",
    ),
    "bubble-snout": dict(
        path="tripo", status="concept-only",
        note="가늘고 긴 다리 넷으로 곧게 선 짐승, 머리는 앞을 본다. 풀무 몸통과 관 코가 이 종의 마법 부위다 — 콘셉트 크기 그대로. "
             "몸통은 반쯤 부푼 둥근 통(공처럼 다 부푼 모습도 바람 빠진 모습도 아님) — 옆구리 전체가 아코디언처럼 세로 주름 일고여덟 겹이 진 막 주머니로, 주름 골이 어느 칸에서나 또렷하다. 막 색은 진주빛 연보라 바탕에 주름마다 무지개 띠(분홍 · 연두 · 하늘)를 칠한 불투명 색(투명감 · 무지갯빛 일렁임은 언리얼 재질). "
             "**머리는 콘셉트처럼 노루 · 라마 같은 짧은 주둥이의 작은 머리**다 — 주둥이 자체가 길어지거나 코끼리 코 · 맥 코 · 개미핥기 주둥이처럼 늘어나지 않는다. 관 코는 그 짧은 주둥이 끝 콧구멍에서 **따로 꽂힌 가는 관**처럼 나온다(관 굵기가 주둥이 굵기의 1/3 쯤으로 확 가늘어서, 머리와 관이 어느 칸에서나 따로 읽힌다). 관 코는 콘셉트 길이 그대로(몸통 길이만큼) — 콧구멍에서 앞으로 뻗어 완만한 S 자로 휘고 끝이 가슴 높이쯤에 온다(땅 · 앞다리에 닿지 않게, 옆 칸에서 몸 앞으로 몸통 길이의 반 넘게 나와 있다). 관 굵기는 사람 손목만큼(가는 실 금지 — 메시로 남아야 한다, 주름 마디 없는 매끈한 관), 끝은 지름이 머리만 한 나팔꽃 모양 나팔로 벌어진다 — 나팔은 옅은 하늘빛 유리색(불투명). "
             "등 · 머리 · 다리는 부드러운 회보라 털 덩어리, 목 둘레에 털 깃. 작은 둥근 귀 둘, 크고 순한 눈, 짧은 꼬리 털 뭉치. 다리는 가늘고 길지만 발굽이 둘로 갈라진 짧은 발. "
             "방울 · 물방울 · 물보라 · 초록 빛줄기 없음. 코끼리 · 맥 · 사슴 · 알파카를 닮지 않게.",
    ),
    "geode-walker": dict(
        path="tripo", status="concept-only",
        note="수정 다리 넷으로 일어선 모습(콘셉트처럼) — 몸은 둥근 회색 바위 하나이고, 가운데 가로 이음매를 따라 조개처럼 위아래가 벌어져 있다. "
             "벌어진 틈은 바위 높이의 1/4 쯤(콘셉트보다 조금 좁게 — 위 껍데기와 아래 껍데기가 앞 · 옆 · 뒤 어느 칸에서나 두 덩어리로 또렷하다), 앞쪽이 가장 넓고 뒤로 갈수록 좁아져 뒤쪽은 거의 닫혀 있다. "
             "틈 안은 큼직한 육각 자수정 · 수정 결정 덩어리(결정 하나가 주먹 ~ 팔뚝만 하게 — 잔가루 금지)로 가득하고, 그 깊은 곳에 작고 순한 눈 둘(밝은 연노랑 색 점, 빛 번짐 없음). 바위 겉은 거친 회색 돌에 금이 몇 줄, 이끼 없음. "
             "다리 넷이 이 종의 마법 부위다 — 콘셉트 길이 · 벌림 그대로: 바위 아래쪽 네 귀퉁이의 육각 돌 고리에서 나와 **바깥으로 넓게 벌어진** 긴 육각 수정 기둥이다. 위 마디(바위 지름의 0.6 배 길이)는 바깥 아래로 비스듬히 뻗고, 무릎 마디에서 꺾인 아래 마디(바위 지름의 0.7 배 길이)는 바깥 아래로 땅에 닿는다 — 정면 · 뒤 칸에서 두 발끝 사이 너비가 바위 지름의 1.6 배쯤으로 바위보다 훨씬 넓고, 다리가 바위 밑에 곧게 내려선 탁자 다리나 짧고 뭉툭한 그루터기 다리처럼 보이면 실패. **바위 밑바닥은 땅에서 바위 지름의 0.4 배 높이에 떠 있다**(사람 무릎 위 — 다리가 길게 보인다), 무릎 마디는 바위 가운데 높이쯤에서 바깥으로 꺾인다(거미 · 게처럼 무릎이 바깥 위로 솟음). 기둥 굵기는 바위 지름의 1/10 쯤(가는 거미 다리 금지), 결정 면이 또렷한 맑은 연보라 수정. "
             "다리 · 결정 색은 맑은 연보라 · 자수정 보라(불투명, 결정 면이 또렷하게). 바위는 땅에서 떠 있고 다리 사이 · 바위 밑으로 배경이 훤히 보인다. 키(바닥에서 바위 꼭대기)는 바위 지름의 1.4 배쯤. 틈 속 결정은 밝고 맑은 자수정 보라(바위 회색과 확 대비, 결정마다 밝은 면 · 어두운 면). 돌가루 · 빛가루 · 빛 번짐 · 보랏빛 땅 없음.",
    ),
    "mirror-pond": dict(
        path="tripo", status="concept-only",
        note="짧고 굵은 다리 넷으로 선 넓고 납작한 타원 몸, 등은 **수평**(콘셉트처럼 기울지 않음), 작은 머리는 앞을 본다. "
             "등 전체가 이음매 없는 평평한 거울판이 이 종의 마법 부위다 — **비친 하늘 · 나무 · 연잎을 그리지 않는다**: 고르고 밝은 은회색 거울색 한 가지(살짝 푸른 기, 무늬 없음). 거울판은 테두리 비늘과 **같은 높이로 매끈하게 이어진다** — 냄비 · 쟁반 · 수조처럼 둘레에 턱이 솟은 그릇 모양 금지(옆 칸에서 거울은 몸 맨 위의 얇은 은빛 선으로만 보인다). **정면 · 뒤 · 옆 네 칸 모두 정확히 몸 높이 눈높이에서 본다 — 거울 윗면의 타원이 보이면 실패, 원반의 위 가장자리가 어느 칸에서나 수평 직선 하나다**(위에서 내려다본 모습은 3/4 두 칸에만). 원반은 위에서 보면 거의 원이라 정면 · 뒤 칸의 원반 너비와 옆 칸의 원반 길이(머리 · 꼬리 빼고)가 같고, 네 칸의 키도 같다. "
             "거울판 둘레를 두른 두툼한 테두리(몸 두께)는 진주 · 오팔 빛 큼직한 둥근 비늘(방패만 한 비늘이 겹친 덩어리)로 덮였다 — 비늘은 크림 · 진주 바탕에 비늘마다 옅은 하늘 · 분홍 · 금빛 오팔 색(불투명). "
             "몸은 탁자 · 접시가 아니라 **살아 있는 짐승**이다 — 원반 아래쪽은 비늘 덮인 둥근 배로 불룩하게 내려오고(몸 두께의 절반은 배), 굵은 다리 넷은 배 밑 안쪽에서 나와 몸을 받친다. 몸 지름이 키의 세 배쯤 넓고, 배 아래 · 다리 사이로 배경이 보인다. 원반 몸이 칸 너비를 거의 다 쓰게 그린다. "
             "앞쪽 테두리 밑에서 **짧은 목이 앞으로 나와 작은 머리가 원반 앞 가장자리 밖으로 또렷이 내민다**(옆 칸에서 머리가 원반 앞쪽 밖에 있다) — 머리는 원반 지름의 1/8 쯤, 콘셉트처럼 넓적하고 둥근 주둥이에 살짝 웃는 입, 크고 순한 눈 둘(순한 거북 · 도롱뇽 같은 얼굴). **수염 · 엄니 · 콧수염 없음**(수염 둘은 블렌더로 따로 붙인다) — 바다코끼리 · 메기 얼굴처럼 보이면 실패. 다리는 굵은 기둥에 둥근 발가락, 진주빛 비늘. 짧은 꼬리는 뒤로. "
             "물줄기 · 물보라 · 물안개 · 물웅덩이 · 연잎 · 낙엽 없음. 거북 등딱지 무늬 · 육각 등판 금지(등은 매끈한 거울 하나).",
    ),
    "ember-thief": dict(
        path="tripo", status="concept-only",
        note="네 다리로 곧게 선 여우 새끼만 한 작은 밤짐승, 머리는 앞을 보고 입을 다문다(앞발은 짐승 발 — 사람 손 금지). "
             "짙은 남색 · 숯색 벨벳 털이 큼직한 다발로 보송하다(마르거나 쥐 같아 보이면 실패), 볼 · 가슴 털은 조금 밝은 회청색. 큰 둥근 호박색 눈 둘, 곧게 선 큰 귀 둘. "
             "목주머니와 꼬리가 이 종의 마법 부위다 — 콘셉트 크기 그대로. 목주머니는 턱 밑에서 가슴까지 늘어진 큰 물방울 모양(머리만 한 크기, 앞다리와 떨어짐) — 연기빛 회색 유리색(불투명)이고, 안에 서로 다른 색 불씨 세 점(주황 · 노랑 · 파랑)이 둥근 색 반점으로 칠해져 있다(불꽃 모양 · 빛 번짐 없음). "
             "꼬리는 몸보다 긴 풍성한 털 꼬리(맨살 금지), 굵기가 몸통만 하다 — 엉덩이에서 뒤로 뻗어 위로 완만하게 휘어 오르되 등 위로 말려 몸을 덮지 않는다(옆 칸에서 등과 꼬리 사이로 배경이 보이게). 꼬리 끝 쪽 털은 보랏빛 남색. "
             "연기 · 불꽃 줄기 · 초록 바람 줄기 없음.",
    ),
})

MAGIC_LAYERS.update({
    "shatterling": dict(
        body="**모인 몸** — 깎은 결정 조각(패싯 · 크기 제각각 · 조각 사이 좁은 틈) 덩어리 · 긴 귀 둘 · 심장 결정(조각 경계 = 가는 금빛 선 텍스처)",
        parts="**흩어지는 판** — 블렌더에서 몸 메시를 이음선대로 판 20 ~ 30 장으로 자르고 판마다 본 하나(강체 가중치). 흩어짐 = 판 본을 바깥으로 벌렸다 모으는 애니메이션(대안: 몸을 숨기고 같은 판 메시를 나이아가라 메시 파티클로 흩뿌렸다 모음). 떨어진 판 하나 = 줍기 아이템 메시",
        masks="**결정 조각 재질** — 불투명 바탕 + 패싯 노멀 · 모서리 하이라이트 · 안쪽에서 비치는 빛(서브서피스 흉내) · 시선각 따라 도는 옅은 무지갯빛(채도 낮게) · 프레넬, 조각 색 파라미터 셋(교배로 이어지는 판 색 조합 — Q254 개체 색 자리) · **금빛 이음선 발광** · 심장 판 따뜻한 발광(맥박, 흩어지면 밝아짐)",
        fx="흩어진 판 사이를 잇는 가는 빛 실 · 판 모서리 반짝임 · 떨어진 판의 반짝임(줍기 알림)",
    ),
    "bubble-snout": dict(
        body="가는 다리 짐승 몸 · **풀무 막 주머니**(반쯤 부푼 통) · 콘셉트 길이의 **관 코** 속심",
        parts="**유리 나팔 끝**(블렌더 얇은 껍질 — 코 끝 소켓) · **방울**(블렌더 구 메시 — 코 끝 나팔에서 불어 내 몸 밖에 따로 떠 있는 비눗방울: 작은 방울 몇 개 · 짐을 담는 방울 · 몸보다 큰 탈것 방울 — 탈 사람이 방울 **안에** 들어가 떠서 건넌다, 몸에 붙이는 안장 · 띠 없음) · 굳은 방울 유리 구슬(줍기 아이템) · 관 코 속 뼈대 6 ~ 8 마디(겉에 안 보임 — 코가 휘게)",
        masks="**막 주머니 무지갯빛 박막**(시선각 따라 도는 박막 간섭 색, 부풂 · 오므림은 모프 타깃) · 방울 박막 재질(굳으면 유리로 바뀌는 파라미터) · 나팔 유리 프레넬",
        fx="방울 불 때 코 끝 물방울 · 방울 터질 때 튀는 물방울 · 방울 겉 일렁임(재질)",
    ),
    "geode-walker": dict(
        body="둥근 바위(위 · 아래 껍데기) · 벌어진 틈 속 수정 결정 · **길고 바깥으로 넓게 벌어진 육각 수정 기둥 다리 넷**(시트 그대로 — 무릎이 바깥 위로 꺾이고, 바위 밑바닥이 땅에서 바위 지름의 0.4 배 높이에 떠 있다. 짧고 뭉툭한 다리 금지)",
        parts="**위 껍데기 분리**(블렌더에서 이음매 평면으로 잘라 위 껍데기 본 하나 — 닫히면 바위, 열리면 틈) · 다리 접기 본(다리 넷 × 두 마디 — 닫힐 때 바위 밑으로 접어 넣음) · 떨어진 수정 조각(채광 아이템 메시)",
        masks="**속 수정 발광**(색 파라미터 — 먹인 광물로 바뀌고 새끼에게 이어짐, Q254) · 다리 수정 반투명 · 프레넬 · 굴절 흉내 · 틈 속 눈 연노랑 발광 · 낮에는 발광 0(바위 흉내)",
        fx="껍데기 열릴 때 떨어지는 돌가루 · 수정 둘레 빛가루 · 발밑 보랏빛 빛 웅덩이(데칼)",
    ),
    "mirror-pond": dict(
        body="넓은 타원 원반 몸(지름 8 m · 두께 1 m) · 오팔 비늘 테두리 · 굵은 다리 넷 · 작은 머리",
        parts="**거울 등판**(블렌더 평면 — 몸 메시의 등을 잘라 따로, 탈것 바닥 충돌 · 탈 자리 소켓 4 ~ 6) · **껍데기 가장자리 테두리**(블렌더 — 시트는 위에서 보면 흰 쟁반처럼 납작하다: 거울 둘레에 두께 30 ~ 40 cm 로 솟았다 바깥으로 말려 내려가는 오팔 비늘 테두리 링을 몸 메시에 덧대 완성 예상 그림의 「물 담긴 껍데기」 두께를 낸다) · **물 흘러내리는 자리**(테두리 바깥 둘레 6 ~ 10 곳에 낮은 홈 · 소켓 — 물줄기 FX 가 나오는 자리, 일어설 때 기운 쪽 홈에서 많이) · 수염 둘(블렌더 곡선 카드 + 흔들림 본)",
        masks="**거울 재질**(메탈릭 1 · 거칠기 0 가까이 — Lumen 반사가 하늘 · 나무를 비춘다, 가장자리 프레넬 · 잔물결 노멀로 물 느낌) · 오팔 비늘 무지갯빛(시선각 색)",
        fx="**일어설 때 가장자리에서 쏟아지는 물**(나이아가라 물줄기 리본 — 테두리 홈 소켓에서, 걷는 동안은 가늘게 계속 흘러내림) · 물안개 · 발밑 물결 고리(데칼) · 숨은 못일 때 등 위 연잎 · 낙엽(소품 메시)",
    ),
    "ember-thief": dict(
        body="여우 새끼만 한 밤짐승 몸 · **풍성한 긴 꼬리** · **목주머니**(물방울 모양 덩어리)",
        parts="목주머니 속 불씨 셋(작은 구 메시 3 — 주머니 안에서 떠 도는 회전 컴포넌트, 훔친 불마다 색) · 꼬리 흔들림 본",
        masks="**목주머니 연기빛 유리**(반투명 · 프레넬, 속 불씨가 비침) · **불씨 발광**(모닥불 주황 · 양초 노랑 · 주문 파랑 — 훔친 불 종류) · 눈 호박색",
        fx="**빨려 드는 불꽃 줄기**(주둥이 ↔ 모닥불 — 훔칠 때) · 꺼진 숯 위 연기 · 목주머니 둘레 불티",
    ),
})


def new_species():
    """NEW5 를 make_prompts.CREATURES 와 같은 15 칸 튜플로(sheet_prompt · layers_prompt 입력)"""
    from ideas import IDEAS
    by = {d["id"]: d for d in IDEAS}
    out = []
    for cid in NEW5:
        d = by[cid]
        out.append((cid, d["region"], d["name"], d["src"], "", d["main"], d["sub"], d["size"], d["height"],
                    d["temper"], d["role"], "", d["use"], "", d["look"]))
    return out


def write_new():
    """새 종 2차 다섯의 prompts/<id>-sheet.txt · -sheet.refs · -layers.txt"""
    out = os.path.join(HERE, "prompts")
    for c in new_species():
        cid = c[0]
        refs = SHEET_3D[cid].get("refs", (cid + ".png",))
        with open(os.path.join(out, cid + "-sheet.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(sheet_prompt(c))
        with open(os.path.join(out, cid + "-sheet.refs"), "w", encoding="utf-8", newline="\n") as f:
            f.write(",".join(os.path.join(HERE, "raw", r).replace(os.sep, "/") for r in refs))
        with open(os.path.join(out, cid + "-layers.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(layers_prompt(c))
    print(f"새 종 {len(NEW5)} × (시트 · 마법 층) 프롬프트 → {out}")


def layers_md(ids=None):
    """문서 「마법 층」 표 — ids 를 주면 그 종만(새 종 2차 = NEW5)"""
    from make_prompts import CREATURES
    from ideas import IDEAS
    names = {c[0]: c[2] for c in CREATURES}
    names.update({d["id"]: d["name"] for d in IDEAS})
    rows = ["| 종 | Tripo 몸 메시 | 따로 만드는 부위(블렌더) | 발광 · 색 변이 재질 마스크 | FX |", "|---|---|---|---|---|"]
    for cid, l in MAGIC_LAYERS.items():
        if (ids is None and cid in NEW5) or (ids is not None and cid not in ids):
            continue
        rows.append(f"| {names[cid]} | {l['body']} | {l['parts']} | {l['masks']} | {l['fx']} |")
    return "\n".join(rows)


def layers_prompt(c):
    """마법 층 완성 예상 — 시트의 몸에 따로 만드는 부위 · 발광 재질 · FX 를 얹은 3/4 한 장(문서 보드용, 게임 에셋 아님)"""
    cid, reg, name = c[0], c[1], c[2]
    l = MAGIC_LAYERS[cid]
    clean = lambda t: t.replace("**", "")
    return (
        f"$imagegen\n"
        f"그리모리 마법 생물 「{name}」의 「마법 층 완성 예상」 한 장 — 3D 모델에 게임에서 마법 층을 다 얹었을 때의 모습을 미리 보는 그림이다. "
        f"함께 준 첫 그림(3D 모델링 시트)과 같은 개체 · 같은 몸(형태 · 비율 · 털색 · 무늬)이고, 둘째 그림(콘셉트)은 마법이 어떤 느낌인지 참고만 한다.\n"
        f"- 시점 · 자세: 왼쪽 앞 3/4 시점 한 마리, 시트의 중립 자세 그대로(움직임 없이 서 있음). 전신이 다 보이게.\n"
        f"- 몸(3D 메시): {clean(l['body'])}.\n"
        f"- 따로 붙는 부위: {clean(l['parts'])}.\n"
        f"- 재질 · 발광: {clean(l['masks'])}.\n"
        f"- 게임 효과(FX): {clean(l['fx'])} — 몸 둘레에 가볍게, 몸을 가리지 않게.\n"
        f"- 배경: 짙은 회청색 단색 스튜디오(발광이 보이게), 발밑에 약한 그림자와 작은 바닥 원판 하나. 소품 · 사람 · 글자 없음.\n"
        f"- 결: Painterly High-Fidelity Stylized Realism — 게임 엔진 실시간 렌더처럼(사실적 털 · 재질, 은은한 림라이트). 귀여운 마스코트풍 금지.\n"
        f"- 정사각 1024 × 1024 한 장. 결과 PNG 를 raw/{cid}-layers.png 로 복사한다.\n"
    )


# ── 자르기 · 검사 ──────────────────────────────────────────────

def _runs(flags):
    found, start = [], None
    for i, flag in enumerate(list(flags) + [False]):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            found.append((start, i))
            start = None
    return found


def _mask(img, background, threshold=22):
    from PIL import Image, ImageChops
    diff = ImageChops.difference(img, Image.new("RGB", img.size, background)).convert("L")
    return diff.point(lambda v: 255 if v > threshold else 0)


def _background(sheet):
    # 네 귀퉁이 중앙값 — 한 귀퉁이에 잡티가 있어도 버틴다
    w, h = sheet.size
    pts = [sheet.getpixel((x, y)) for x, y in ((3, 3), (w - 4, 3), (3, h - 4), (w - 4, h - 4))]
    return tuple(sorted(p[i] for p in pts)[1] for i in range(3))


def _objects_in_band(band, background, count):
    """띠 한 줄에서 배경과 다른 열이 이어진 구간 → 큰 것부터 count 개를 왼쪽부터 순서대로"""
    mask = _mask(band, background)
    cols = [mask.crop((x, 0, x + 1, band.height)).getbbox() is not None for x in range(band.width)]
    runs = [r for r in _runs(cols) if r[1] - r[0] > band.width * 0.03]
    # 한 생물이 틈 때문에 둘로 갈라졌으면(꼬리 끝 등) 가까운 구간을 붙인다
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < band.width * 0.02:
            merged[-1] = (merged[-1][0], r[1])
        else:
            merged.append(r)
    merged = sorted(sorted(merged, key=lambda r: r[1] - r[0], reverse=True)[:count])
    out = []
    for x0, x1 in merged:
        sub = mask.crop((x0, 0, x1, band.height))
        bbox = sub.getbbox()
        out.append((x0, bbox[1], x1, bbox[3]))
    return out, mask


def _cells_in_band(band, background, count):
    """이웃 칸의 생물이 맞닿아 구간으로 못 가를 때 — 띠를 같은 칸 count 개로 나눠 칸마다 경계 상자"""
    mask = _mask(band, background)
    w = band.width // count
    out = []
    for i in range(count):
        bbox = mask.crop((i * w, 0, (i + 1) * w, band.height)).getbbox()
        if bbox:
            out.append((i * w + bbox[0], bbox[1], i * w + bbox[2], bbox[3]))
    return out, mask


def cut(sheet_path, out_dir):
    """여섯 칸을 잘라 같은 정사각 캔버스에 놓는다.
    키(바닥에서 꼭대기까지)는 수직축으로 돌려도 변하지 않으므로, 여섯 장을 네 시점(정면 · 왼쪽 · 뒤 · 오른쪽) 키의 중앙값에 맞춰 크기를 고른다 —
    GPT 가 칸마다 크기를 조금씩 다르게 그린 것(정투영이면 생길 수 없는 차이)을 지운다. 고르기 전 차이는 check.json 의 height_spread."""
    from PIL import Image, ImageOps

    os.makedirs(out_dir, exist_ok=True)
    sheet = Image.open(sheet_path).convert("RGB")
    bg = _background(sheet)
    half = sheet.height // 2
    boxes, masks, fallback = [], [], []
    for row in range(2):
        band = sheet.crop((0, row * half, sheet.width, (row + 1) * half))
        found, mask = _objects_in_band(band, bg, 3)
        if len(found) != 3:
            found, mask = _cells_in_band(band, bg, 3)
            fallback.append(row + 1)
        if len(found) != 3:
            sys.exit(f"{row + 1}째 줄에서 생물 {len(found)} 개를 찾았다(3 개여야 한다): {sheet_path}")
        for x0, y0, x1, y1 in found:
            boxes.append((x0, row * half + y0, x1, row * half + y1))
            masks.append(mask.crop((x0, y0, x1, y1)))
    objs = [sheet.crop(b) for b in boxes]
    raw_h = {k: o.height for k, o in zip(VIEWS, objs)}
    target = sorted(raw_h[k] for k in ("front", "left", "back", "right"))[1:3]
    target = round(sum(target) / 2)
    scale = {k: target / raw_h[k] for k in VIEWS}
    objs = [o.resize((max(1, round(o.width * scale[k])), target), Image.LANCZOS) for k, o in zip(VIEWS, objs)]
    masks = [m.resize((max(1, round(m.width * scale[k])), target)) for k, m in zip(VIEWS, masks)]
    side = int(max(max(o.width, o.height) for o in objs) * 1.2)
    report = {"sheet": os.path.basename(sheet_path), "background": bg, "cell_fallback_rows": fallback, "views": {}}
    for key, obj, box in zip(VIEWS, objs, boxes):
        canvas = Image.new("RGB", (side, side), bg)
        canvas.paste(obj, ((side - obj.width) // 2, int(side * 0.92) - obj.height))
        canvas.save(os.path.join(out_dir, f"{key}.png"))
        report["views"][key] = {"raw_h": raw_h[key], "scale": round(scale[key], 3), "w": obj.width, "h": obj.height,
                                "bottom": box[3] - (0 if box[1] < half else half)}
        if key == "left":  # Tripo 오른쪽 입력 기본값 — 왼쪽 옆을 거울로(좌우 대칭 생물이면 그린 오른쪽보다 어긋남이 없다)
            ImageOps.mirror(canvas).save(os.path.join(out_dir, "right-mirror.png"))
    v = report["views"]
    # 일관성 수치: 키 차이(고르기 전), 너비 차이 · 실루엣 겹침(고른 뒤), 바닥선
    hs = [raw_h[k] for k in ("front", "left", "back", "right")]
    bottoms = [v[k]["bottom"] for k in ("front", "left", "back", "right")]
    lm, rm = masks[1], ImageOps.mirror(masks[3])
    size = (max(lm.width, rm.width), max(lm.height, rm.height))

    def place(m):
        c = Image.new("L", size, 0)
        c.paste(m, ((size[0] - m.width) // 2, size[1] - m.height))
        return c
    a, b = place(lm), place(rm)
    inter = sum(1 for p, q in zip(a.tobytes(), b.tobytes()) if p and q)
    union = sum(1 for p, q in zip(a.tobytes(), b.tobytes()) if p or q)
    report["check"] = {
        "height_spread": round(max(hs) / min(hs) - 1, 3),          # 고르기 전 정면 · 옆 · 뒤 · 옆 키 차이(0 = 같음)
        "front_back_width": round(v["front"]["w"] / v["back"]["w"] - 1, 3),
        "side_width": round(v["left"]["w"] / v["right"]["w"] - 1, 3),
        "ground_spread_px": max(bottoms) - min(bottoms),          # 위 줄 · 아래 줄 각자 띠 안의 바닥 높이 차
        "left_right_iou": round(inter / union, 3) if union else 0,  # 왼쪽 옆과 거울 뒤집은 오른쪽 옆의 실루엣 겹침(1 = 같음)
        "cell_fallback_rows": fallback,                            # 칸 나눔으로 자른 줄(이웃과 맞닿음 — 눈으로 자른 결과를 본다)
    }
    with open(os.path.join(out_dir, "check.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report["check"], ensure_ascii=False))
    return report


def board(out_path, sheets, width=1536):
    """시트 여러 장을 세로로 이어 한 장의 JPG 로(문서용, 각 시트 아래 이름 없이 — 이름은 문서 표가 단다)"""
    from PIL import Image
    ims = [Image.open(p).convert("RGB") for p in sheets]
    ims = [im.resize((width, round(im.height * width / im.width))) for im in ims]
    gap = 12
    out = Image.new("RGB", (width, sum(im.height for im in ims) + gap * (len(ims) - 1)), (255, 255, 255))
    y = 0
    for im in ims:
        out.paste(im, (0, y))
        y += im.height + gap
    out.save(out_path, quality=85)
    print(f"보드 {out_path} ({out.width}×{out.height})")


def jpg(src, dst, width=1536):
    from PIL import Image
    im = Image.open(src).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)))
    im.save(dst, quality=85)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a[:1] == ["cut"] and len(a) == 3:
        cut(a[1], a[2])
    elif a[:1] == ["board"] and len(a) >= 3:
        board(a[1], a[2:])
    elif a[:1] == ["jpg"] and len(a) == 3:
        jpg(a[1], a[2])
    elif a[:1] == ["layers-md"]:
        print(layers_md(NEW5 if a[1:2] == ["new"] else None))
    elif a[:1] == ["write-new"]:
        write_new()
    else:
        sys.exit(__doc__)

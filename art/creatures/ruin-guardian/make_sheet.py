"""유적 수호자 유니콘(U1 · 어깨 2.8 m — Q418 · Q419)의 Tripo 입력용 모델링 시트 프롬프트 — prompts/<job>.txt (+ .refs).

    python -X utf8 art/creatures/ruin-guardian/make_sheet.py
    bash art/tools/run_batch.sh /c/dev/Grimoire/art/creatures/ruin-guardian 2 u1-sheet-g u1-sheet-h
    (고른 판 g 를 raw/u1-sheet.png 로 복사) python -X utf8 art/creatures/ruin-guardian/make_sheet.py cut u1-sheet   → raw/u1-sheet/<시점>.png · check.json

조건의 정본은 art/creatures/sheets3d.py 의 SHEET_RULES(docs/art/creature-3d.md 「좋은 Tripo 입력 시트」).
참고 그림은 우리가 만든 U1 콘셉트와 동작판뿐이다.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import sheets3d  # noqa: E402

JOBS = ("u1-sheet-g", "u1-sheet-h")
REFS = "raw/u1-sheet-e.png,raw/u1-pure.png"  # 앞 판 시트(3판 e) + 콘셉트
# 1판(a · b): 흰 몸이 연회색 배경에 묻혀 좌우 실루엣 겹침이 0.3 → 배경을 짙은 회색으로. 다리는 켈피 시트처럼 쌍을 나란히(왼쪽 거울을 오른쪽으로 넣으므로)
# 2판(c · d): d 가 자세 · 꼬리 틈은 맞으나 뿔이 짧고 갈기가 빈약해 평범한 말 → 콘셉트의 긴 뿔 · 풍성한 갈기를 되살림
# 3판(e · f): e 가 다 맞으나 뒤 칸의 꼬리만 짧고 배 뒤쪽에 살주름 → 그 둘만 고침

NOTE = """- **정확히 이 수**: 다리 4(통굽) · 뿔 1 · 귀 2 · 꼬리 1 · 날개 0. 여섯 칸 모두 같다.
- 말의 비례를 지킨다(말 뼈대를 물려받는다): 배 아래 다리 길이가 어깨 높이의 60 %, 몸통 길이가 어깨 높이의 1.1 배. 깊은 가슴, 두꺼운 목. 앞무릎 · 뒷무릎 · 뒷발목 관절과 발굽의 자리가 옆에서 또렷이 읽힌다. 발목 털은 짧게.
- 자세: 네 다리로 곧게 서고 머리는 앞을 본다. 목은 앞 위로 자연스럽게 들고 얼굴은 아래로 45 도쯤. **왼발과 오른발이 나란하다** — 옆 칸에서는 앞다리 둘이 하나로 겹치고 뒷다리 둘도 하나로 겹친다. 정면 · 뒤 칸에서는 다리가 둘만 보이고 그 사이로 배경이 넓게 보인다. 3/4 칸에서는 네 다리가 모두 따로 보인다.
- **뿔**: 이마 한가운데에서 앞 위로 45 도로 곧게 뻗은 나선 뿔 정확히 하나. 휘지 않는다. 밑동은 주먹 굵기, 끝으로 고르게 가늘어지고 끝은 너무 가늘지 않다. 상아색이고 나선 홈은 옅은 금빛 색으로만(빛 없음). 앞머리털 · 귀와 떨어져 밑동이 깨끗이 보인다(나중에 따로 떼어 낸다). 길이는 머리 길이의 1.3 배. 모든 칸에서 길이와 각도가 같다.
- **갈기 · 앞머리털**: 은백색의 굵은 다발. 목 위쪽 선을 따라 나서 뒤로 흘러 목의 위쪽 절반만 덮고, 어깨 앞에서 끝난다. **가슴 · 어깨 · 앞다리에 닿지 않는다.** 다발 끝이 목 옆면에서 조금 떠 있다. 좌우가 거의 같다. 앞머리털은 귀 사이의 짧은 다발로 눈과 뿔을 가리지 않는다.
- **꼬리**: 은백색 말 꼬리 하나. 엉덩이에서 뒤로 먼저 뻗었다가 아래로 늘어져 **뒷다리와 꼬리 사이로 배경이 보인다.** 끝은 뒷발목 관절 높이에서 끝나고 땅에서 멀다. 켈피처럼 뒤로 45 도쯤 떠서 흐르는 모양이다. 정면 칸에서는 꼬리가 보이지 않는다.
- 털: 콘셉트처럼 밝고 깨끗한 진주빛 흰 털에 아주 연한 회색 얼룩 조금(회색 말이 아니다). 어깨 2.8 m 의 아주 오래 산 큰 개체다 — 나이는 깊고 차분한 눈, 묵직한 근육, 조금 거친 털결로만 보인다. 몸에 문양 · 금 장식 · 돌 · 이끼 · 흉터 · 안장 없음. 귀엽거나 무지갯빛이면 실패.
- 배 아래와 사타구니는 매끈하다(생식기 · 살주름 없음)."""

RULES = sheets3d.SHEET_RULES.replace("{layout}", sheets3d.SHEET_LAYOUT)
assert "연회색 단색(#BDBDBD 쯤)" in RULES
RULES = RULES.replace("연회색 단색(#BDBDBD 쯤)", "**짙은 회색 단색(#4A4A4A 쯤 — 흰 몸의 가장자리가 또렷하게)**")


def prompt(job):
    return f"""$imagegen
그리모리 유적 수호자 「유니콘」의 3D 모델링 시트(Tripo 멀티뷰 입력용). 함께 준 첫 그림이 앞 판 시트다. **첫 그림을 그대로 다시 그린다** — 여섯 칸의 배치 · 크기 · 자세 · 얼굴 · 뿔 · 갈기 · 색 · 배경이 모두 같다. 둘째 그림은 같은 유니콘의 콘셉트다(확인용 — 동작 · 빛 · 배경 · 사람은 따르지 않는다).
- **고칠 것은 둘뿐이다**: ① 위 줄 오른쪽 「뒤」 칸의 꼬리가 짧다 → 옆 칸의 꼬리와 끝 높이가 같게, 두 뒷다리 사이를 지나 **뒷발목 관절 높이까지** 길게 늘어뜨린다(양옆으로 다리와 배경 틈이 보인다) ② 배 뒤쪽 · 뒷다리 사이의 작은 살주름을 없애 배 아래 선을 매끈하게 한다.
{NOTE}
{RULES}- 결과 PNG 를 raw/{job}.png 로 복사한다.
"""


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "cut":
        print(sheets3d.cut(os.path.join(HERE, "raw", sys.argv[2] + ".png"), os.path.join(HERE, "raw", sys.argv[2])))
        sys.exit()
    for job in JOBS:
        for ext, text in ((".txt", prompt(job)), (".refs", REFS + "\n")):
            with open(os.path.join(HERE, "prompts", job + ext), "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
    print(" ".join(JOBS))

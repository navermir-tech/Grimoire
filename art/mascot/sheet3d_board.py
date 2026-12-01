"""젬냥 Tripo 입력 시트 검수 보드 — 콘셉트와 나란히(메인 검수 · 아트 톤 점수표용).

    python -X utf8 art/mascot/sheet3d_board.py <결과.jpg> <시트.png> [<시트2.png> …]

위 줄: 콘셉트 정본 셋(카벙클 시안 C · 로고 포즈 · 4면 시트 3판), 아래: 검수할 시트(여럿이면 세로로 이어서).
모든 칸을 같은 높이로 맞춘다 — 생김새 · 비율 · 마법 부위 크기를 눈으로 견주기 위해.
"""
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REFS = [
    os.path.join(os.path.dirname(HERE), "creatures", "raw", "carbuncle-c.png"),
    os.path.join(HERE, "raw", "mc_icon.png"),
    os.path.join(HERE, "raw", "mc_turn.png"),
]
WIDTH = 1536
GAP = 12


def row(paths, width):
    ims = [Image.open(p).convert("RGB") for p in paths]
    h = 600
    ims = [im.resize((round(im.width * h / im.height), h)) for im in ims]
    total = sum(im.width for im in ims) + GAP * (len(ims) - 1)
    out = Image.new("RGB", (total, h), (255, 255, 255))
    x = 0
    for im in ims:
        out.paste(im, (x, 0))
        x += im.width + GAP
    return out.resize((width, round(h * width / total)))


def main(out_path, sheets):
    parts = [row(REFS, WIDTH)]
    for s in sheets:
        im = Image.open(s).convert("RGB")
        parts.append(im.resize((WIDTH, round(im.height * WIDTH / im.width))))
    out = Image.new("RGB", (WIDTH, sum(p.height for p in parts) + GAP * (len(parts) - 1)), (255, 255, 255))
    y = 0
    for p in parts:
        out.paste(p, (0, y))
        y += p.height + GAP
    out.save(out_path, quality=85)
    print(f"보드 {out_path} ({out.width}×{out.height})")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:])

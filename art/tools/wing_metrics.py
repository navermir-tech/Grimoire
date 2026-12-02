"""편 날개 위 · 아래 렌더 두 장(원래 날개 · 깃 카드, 같은 카메라)에서 날개 윤곽 겹침(IoU) · 원래 덮음 · 금빛 넓이 비(docs/art/rigging-guide.md 「v10」).
    python art/tools/wing_metrics.py <원래.png> <카드.png> [--body-half 0.16] [--out 겹침.png]
금빛 = 언리얼 마스터와 같은 결(빨강 > 초록 > 파랑 · 채도 · 밝기). 겹침 그림: 빨강 = 원래만, 파랑 = 카드만, 회색 = 둘 다."""
import sys

import numpy as np
from PIL import Image

ref, new = sys.argv[1], sys.argv[2]
BH = float(sys.argv[sys.argv.index("--body-half") + 1]) if "--body-half" in sys.argv else 0.16
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else ""


def load(p):
    a = np.asarray(Image.open(p).convert("RGB")).astype(np.float32) / 255
    bgc = a[3, 3]
    fg = np.abs(a - bgc).sum(2) > 0.06
    H, W = fg.shape
    xs = np.arange(W)[None, :].repeat(H, 0)
    wing = fg & (np.abs(xs - W / 2) > BH * W)  # 몸통 가운데 띠를 뺀 날개
    mx = a.max(2)
    mn = a.min(2)
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    gold = wing & (r > g) & (g > b) & ((g - b) > 0.35 * (r - b)) & (s > 0.45) & (mx > 0.25)
    return wing, gold


wr, gr = load(ref)
wn, gn = load(new)
inter = (wr & wn).sum()
union = (wr | wn).sum()
print(f"윤곽 IoU {inter / union:.3f} · 원래 덮음 {inter / wr.sum():.3f} · 카드가 원래 밖 {((wn & ~wr).sum()) / wn.sum():.3f} · 넓이 비 {wn.sum() / wr.sum():.3f}")
print(f"금빛 넓이 비(카드 ÷ 원래) {gn.sum() / max(1, gr.sum()):.3f} · 원래 {gr.sum()} px · 카드 {gn.sum()} px")
if OUT:
    img = np.zeros(wr.shape + (3,), np.uint8) + 235
    img[wr & ~wn] = (220, 60, 60)   # 원래만(카드가 못 덮음) 빨강
    img[wn & ~wr] = (60, 110, 220)  # 카드만 파랑
    img[wr & wn] = (90, 90, 90)
    Image.fromarray(img).save(OUT)

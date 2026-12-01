# Q204(2026-12-01, 사용자 「ㅇㅇ그래」): GPT(codex 이미지) 나비 3종 · 솜 송이 그림 → 게임 텍스처(알파).
#   bash art/tools/run_codex_job.sh art/meadow butterflies ; bash art/tools/run_codex_job.sh art/meadow cotton   (프롬프트 art/meadow/prompts/*.txt)
#   python art/tools/make_meadow_cards.py → art/meadow/textures/T_Meadow_Butterflies.png(3칸 아틀라스, 칸 256²) · T_Meadow_CottonSeed.png(2×2, 칸 128²)
# 크로마키(#00FF00) 배경을 알파로 바꾸고, 칸마다 몸통(나비) · 무게 중심(솜)을 칸 가운데로 맞춘다 — 나비 머티리얼이 칸 가운데 축으로 날개를 접는다.
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "..", "meadow", "raw")
OUT = os.path.join(HERE, "..", "meadow", "textures")


def key_alpha(rgb):
    """초록 크로마키 → 알파(초록이 다른 채널보다 얼마나 앞서나) + 가장자리 초록 번짐 빼기"""
    a = rgb.astype(np.float32) / 255.0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    green = np.clip((g - np.maximum(r, b)) * 3.0 - 0.15, 0, 1)
    alpha = 1.0 - green
    g2 = np.minimum(g, np.maximum(r, b) + 0.02)          # 번짐(despill)
    out = np.stack([r, g2, b, alpha], -1)
    return (out * 255).clip(0, 255).astype(np.uint8)


def butterflies():
    im = np.asarray(Image.open(os.path.join(RAW, "butterflies.png")).convert("RGB"))
    h, w, _ = im.shape
    cw = w // 3
    cells = []
    for k in range(3):
        cell = key_alpha(im[:, k * cw:(k + 1) * cw])
        al = cell[..., 3].astype(np.float32) / 255
        # 몸통 = 어두운 갈색 세로 띠 — 가운데 1/3 에서 어두운 픽셀 열의 무게 중심
        lum = cell[..., :3].mean(-1) / 255
        dark = (lum < 0.35) & (al > 0.5)
        mid = slice(cw // 3, 2 * cw // 3)
        cols = dark[:, mid].sum(0)
        cx = cw // 3 + (np.arange(len(cols)) * cols).sum() / max(cols.sum(), 1)
        ys = np.where(al.max(1) > 0.5)[0]
        cy = (ys.min() + ys.max()) / 2
        size = int(max(ys.max() - ys.min(), 2 * max(abs(np.where(al.max(0) > 0.5)[0] - cx)))) + 40
        img = Image.fromarray(cell)
        box = (int(cx - size / 2), int(cy - size / 2), int(cx + size / 2), int(cy + size / 2))
        crop = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        crop.paste(img.crop((max(box[0], 0), max(box[1], 0), min(box[2], cw), min(box[3], h))), (max(-box[0], 0), max(-box[1], 0)))
        cells.append(crop.resize((256, 256), Image.LANCZOS))
    atlas = Image.new("RGBA", (768, 256), (0, 0, 0, 0))
    for k, c in enumerate(cells):
        atlas.paste(c, (k * 256, 0))
    atlas.save(os.path.join(OUT, "T_Meadow_Butterflies.png"))
    print("butterflies ok")


def cotton():
    p = os.path.join(RAW, "cotton.png")
    if not os.path.exists(p):
        print("cotton 없음")
        return
    im = np.asarray(Image.open(p).convert("RGB"))
    h, w, _ = im.shape
    out = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    for k in range(4):
        i, j = k % 2, k // 2
        cell = key_alpha(im[j * h // 2:(j + 1) * h // 2, i * w // 2:(i + 1) * w // 2])
        al = cell[..., 3].astype(np.float32) / 255
        ys, xs = np.nonzero(al > 0.3)
        cy, cx = ys.mean(), xs.mean()
        size = int(max(ys.max() - ys.min(), xs.max() - xs.min())) + 30
        img = Image.fromarray(cell)
        box = (int(cx - size / 2), int(cy - size / 2))
        crop = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        crop.paste(img, (-box[0], -box[1]))
        out.paste(crop.resize((128, 128), Image.LANCZOS), (i * 128, j * 128))
    out.save(os.path.join(OUT, "T_Meadow_CottonSeed.png"))
    print("cotton ok")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    butterflies()
    cotton()

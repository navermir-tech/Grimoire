# 참나무 표본 텍스처(아트 톤 2차 2단계, 2026-12-01): codex 그림 → 게임 텍스처.
#   bash art/tools/run_codex_job.sh art/trees oak_leaf_atlas ; bash art/tools/run_codex_job.sh art/trees oak_bark   (프롬프트 art/trees/prompts/*.txt)
#   python art/tools/make_tree_textures.py
#   → art/trees/textures/T_GrimOak_Leaves.png(2 × 2 잎 덩이, 알파) · T_GrimOak_Bark.png · T_GrimOak_Bark_N.png(밝기 → 높이 → 노멀, OpenGL 아님 — DirectX 초록)
import os

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "..", "trees", "raw")
OUT = os.path.join(HERE, "..", "trees", "textures")


def leaves():
    im = np.asarray(Image.open(os.path.join(RAW, "oak_leaf_atlas.png")).convert("RGB").resize((1024, 1024), Image.LANCZOS)).astype(np.float32) / 255
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    # 자홍(#FF00FF) 크로마키: 빨강 · 파랑이 초록보다 얼마나 앞서나
    key = np.clip((np.minimum(r, b) - g) * 3.0 - 0.25, 0, 1)
    alpha = 1.0 - key
    # 가장자리 자홍 번짐 빼기 — 빨강 · 파랑을 초록 + 조금으로 누른다
    lim = g + 0.08
    r2 = np.where(alpha < 0.98, np.minimum(r, lim + 0.1), r)
    b2 = np.where(alpha < 0.98, np.minimum(b, lim), b)
    rgb = np.stack([r2, g, b2], -1)
    # 알파 바깥 색을 안쪽 색으로 번지게(밉맵에서 자홍 테가 안 생기게) — 흐린 색 / 흐린 알파
    a_img = Image.fromarray((alpha * 255).astype(np.uint8))
    blur_rgb = np.asarray(Image.fromarray((rgb * alpha[..., None] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32) / 255
    blur_a = np.asarray(a_img.filter(ImageFilter.GaussianBlur(6))).astype(np.float32)[..., None] / 255
    fill = blur_rgb / np.maximum(blur_a, 1e-3)
    rgb = np.where(alpha[..., None] > 0.5, rgb, np.clip(fill, 0, 1))
    out = np.concatenate([rgb, alpha[..., None]], -1)
    Image.fromarray((out * 255).clip(0, 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "T_GrimOak_Leaves.png"))
    print("leaves ok", float(alpha.mean()))


def bark():
    im = Image.open(os.path.join(RAW, "oak_bark.png")).convert("RGB").resize((1024, 1024), Image.LANCZOS)
    im.save(os.path.join(OUT, "T_GrimOak_Bark.png"))
    h = np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32) / 255
    s = 4.0
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * s
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * s
    n = np.stack([-dx, dy, np.ones_like(h)], -1)          # 언리얼(DirectX) 초록 — 위가 −V
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(OUT, "T_GrimOak_Bark_N.png"))
    print("bark ok")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    leaves()
    bark()

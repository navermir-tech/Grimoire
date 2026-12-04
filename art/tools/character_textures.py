# 캐릭터 조각의 텍스처 — Tripo 그림 세 장(색 · 노멀 · 거칠기/금속)을 꺼내고, 색 칸 마스크(R · G · B)와 parts.json 을 만든다.
# 마스크는 조각마다 다른 규칙(fit.json parts[].mask)으로 칠하되 한 장에 함께 담는다 — UV 가 겹치지 않아서 된다.
#   "clean": "색 조건" — R 칸 안에서 이 조건인 점(옆 조각에서 번진 갈색 얼룩)을 그 칸의 평균 색으로 다시 칠한다
#   "mask": {"R": ["Primary", "색 조건"], "G": ["Lining", "색 조건"]}  — 조건의 r g b(0~1 sRGB) v(밝기) s(채도) x y z(모델 자리, x 는 좌우 같음)
#   "metal"(fit.json 맨 위): "색 조건" — 버클 · 놋쇠 고리. 색 칸에서 빼고 놋쇠 색 · 금속 값을 넣는다
# parts.json: 조각 → 재질에 넣을 칸 번호(ChannelR…)와 칸의 평균 색(RefR…, 선형). Scripts/Character/import_outfit_part.py 가 읽는다.
import json
import os

import bpy
import character_strands
import numpy as np

CHANNELS = ["None", "Primary", "Secondary", "Leather", "Metal", "Lining", "Skin", "Hair", "Eye", "Under"]  # EGrimAppearanceChannel 순서


def rasterize(uv, label, size, corners):
    """면 이름표와 원래 자리(x y z)를 UV 그림판에 그린다(행 0 = 아래)."""
    out = np.zeros((size, size), dtype=np.uint8)
    pos = np.zeros((size, size, 3), dtype=np.float32)
    tri = uv * size
    lo = np.clip(np.floor(tri.min(1) - 1), 0, size - 1).astype(int)
    hi = np.clip(np.ceil(tri.max(1) + 1), 0, size - 1).astype(int)
    for f in np.nonzero(label)[0]:
        (x0, y0), (x1, y1) = lo[f], hi[f]
        if x1 <= x0 or y1 <= y0:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        a, b, c = tri[f]
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9:
            continue
        u = ((xs - a[0]) * (c[1] - a[1]) - (ys - a[1]) * (c[0] - a[0])) / d
        v = ((b[0] - a[0]) * (ys - a[1]) - (b[1] - a[1]) * (xs - a[0])) / d
        pad = 0.6 / max(abs(d) ** 0.5, 0.5)  # 가장자리 한 칸쯤 넉넉히
        inside = (u >= -pad) & (v >= -pad) & (u + v <= 1 + pad)
        out[y0:y1 + 1, x0:x1 + 1][inside] = label[f]
        p = corners[f]
        pos[y0:y1 + 1, x0:x1 + 1][inside] = p[0] + u[inside][:, None] * (p[1] - p[0]) + v[inside][:, None] * (p[2] - p[0])
    return out, pos


def blur(a, rounds=1):
    for _ in range(rounds):
        a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5
    return a


def grow(label, rounds):
    """이음매 번짐을 막으려고 빈 곳으로 이름표를 넓힌다."""
    for _ in range(rounds):
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            moved = np.roll(label, step, axis)
            label = np.where(label == 0, moved, label)
    return label


def linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def save_rgb(array, path):
    h, w, _ = array.shape
    img = bpy.data.images.new("out", w, h, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    px = np.ones((h, w, 4), dtype=np.float32)
    px[:, :, :3] = array
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw, img.file_format = path, "PNG"
    img.save()
    bpy.data.images.remove(img)


def read(img, size):
    a = np.empty(size * size * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(size, size, 4)[:, :, :3].copy()


def save_source(mesh, out, name, node_image):
    for kind, suffix in (("base", "D"), ("normal", "N"), ("rm", "RM")):
        img = node_image(mesh, kind)
        if img is None:
            print("TEXTURE 없음", kind)
            continue
        img.filepath_raw, img.file_format = os.path.join(out, f"T_{name}_{suffix}.png"), "PNG"
        img.save()


def write(mesh, image, label, names, uv, cfg, out, name, node_image, original, forced=None, strand_mesh=None):
    os.makedirs(out, exist_ok=True)
    save_source(mesh, out, name, node_image)
    size = image.shape[0]
    idx = np.array([p.vertices[:] for p in mesh.data.polygons])
    atlas, pos = rasterize(uv, label, size, original[idx])
    atlas = grow(atlas, 6)
    r, g, b = (image[:, :, k] for k in range(3))
    v = image.max(2)
    env = {"r": r, "g": g, "b": b, "v": v, "s": (v - image.min(2)) / np.maximum(v, 1e-4), "np": np, "x": np.abs(pos[:, :, 0]), "y": pos[:, :, 1], "z": pos[:, :, 2]}
    mask = np.zeros((size, size, 3), dtype=np.float32)
    lin = linear(image)
    info = {}
    patch = np.zeros((size, size), dtype=bool)  # 납작하게 편 자리 — 옛 그림(책)을 지우고 그 조각의 천으로 칠한다
    if forced is not None:
        patch = grow(rasterize(uv, np.array([f not in (None, "-") for f in forced]).astype(np.uint8), size, original[idx])[0], 6) > 0
    painted = image[:, :, :3].copy()
    metal = np.zeros((size, size), dtype=bool)
    if "metal" in cfg:
        metal = (atlas > 0) & ~patch & np.broadcast_to(eval(cfg["metal"], {"np": np}, env), atlas.shape)  # noqa: S307
        near = blur(metal.astype(np.float32), 2)
        metal = near > 0.3  # 외톨이 점은 버리고 가장자리를 메운다
        tone = np.clip(v / np.median(v[metal]), 0.45, 1.35)[:, :, None]
        painted[metal] = (np.array([0.75, 0.57, 0.30]) * tone)[metal]  # 놋쇠
        print(f"METAL {metal.sum()} 점")
    for part in cfg["parts"]:
        where = atlas == names.index(part["name"])
        entry = {"slots": part.get("slots", [part["name"]])}
        if (patch & where).any() and "R" in part.get("mask", {}):
            cloth = where & ~patch & np.broadcast_to(eval(part["mask"]["R"][1], {"np": np}, env), where.shape)  # noqa: S307
            noise = np.random.default_rng(7).normal(1.0, 0.07, (size, size, 1)).astype(np.float32)
            painted[patch & where] = (np.median(image[cloth], axis=0) * blur(noise))[patch & where]
        for k, c in enumerate("RGB"):
            if c not in part.get("mask", {}):
                continue
            channel, rule = part["mask"][c]
            hit = where & ~patch & ~metal & np.broadcast_to(eval(rule, {"np": np}, env), where.shape)  # noqa: S307 — 우리 저장소의 설정
            mask[:, :, k] = np.maximum(mask[:, :, k], hit)
            ref = np.median(lin[hit], axis=0) if hit.any() else np.array([0.5] * 3)
            if c == "R" and "clean" in part:
                dirty = hit & np.broadcast_to(eval(part["clean"], {"np": np}, env), where.shape)  # noqa: S307
                painted[dirty] = np.median(image[:, :, :3][hit & ~dirty], axis=0)
                print(f"CLEAN {part['name']} {dirty.sum() / hit.sum() * 100:.1f}%")
            if c == "R":
                mask[:, :, 0] = np.maximum(mask[:, :, 0], patch & where)
            entry[f"Channel{c}"] = CHANNELS.index(channel)
            entry[f"Ref{c}"] = [round(float(x), 5) for x in ref]
            print(f"MASK {part['name']}.{c} {channel} {hit.mean() * 100:.1f}% ref {entry[f'Ref{c}']}")
        info[part["name"]] = entry
    if "strands" in cfg:
        st = cfg["strands"]
        h, hair = character_strands.make(*strand_mesh, size, st["length"])
        deep = np.zeros_like(h)
        painted *= np.where(hair, 1 + st["color"] * (h - 0.5) * 2, 1)[:, :, None]
        if "valley" in st:
            deep = character_strands.valley(*strand_mesh, size)
            print("VALLEY", np.percentile(deep[hair], [50, 80, 95, 99]).round(2))
            painted *= (1 - st["valley"] * np.sqrt(deep))[:, :, None]
        a = read(node_image(mesh, "rm"), size)
        lo, hi = st["rough"]
        a[:, :, 1] = np.where(hair, hi - (hi - lo) * h, a[:, :, 1])
        a[:, :, 1] = np.minimum(a[:, :, 1] + 0.45 * np.sqrt(deep), 1)  # 골은 번들거리지 않는다
        save_rgb(a, os.path.join(out, f"T_{name}_RM.png"))
        a = read(node_image(mesh, "normal"), size)
        gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * st["bump"], (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * st["bump"]
        n = np.stack([a[:, :, 0] * 2 - 1 - gx * hair, a[:, :, 1] * 2 - 1 - gy * hair, np.ones_like(h)], -1)
        save_rgb(n / np.linalg.norm(n, axis=2, keepdims=True) * 0.5 + 0.5, os.path.join(out, f"T_{name}_N.png"))
        save_rgb(np.clip(painted, 0, 1), os.path.join(out, f"T_{name}_D.png"))
    if patch.any() or metal.any():
        for suffix, kind, flat in (("N", "normal", (0.5, 0.5, 1.0)), ("RM", "rm", None)):
            a = read(node_image(mesh, kind), size)
            if patch.any():
                a[patch] = flat if flat else np.median(a[(atlas == 1) & ~patch], axis=0)
            if suffix == "RM":
                a[metal] = (1.0, 0.38, 0.95)
            save_rgb(a, os.path.join(out, f"T_{name}_{suffix}.png"))
    if patch.any() or metal.any() or any("clean" in part for part in cfg["parts"]):
        save_rgb(painted, os.path.join(out, f"T_{name}_D.png"))
    for k in range(3):
        mask[:, :, k] = blur(mask[:, :, k])
    save_rgb(mask, os.path.join(out, f"T_{name}_Mask.png"))
    json.dump({"textures": name, "parts": info}, open(os.path.join(out, "parts.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)

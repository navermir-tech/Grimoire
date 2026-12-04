"""유니콘 Tripo 메시의 텍스처를 콘셉트에 맞춘다 — 굽만 짙은 회색, 눈은 짙게, 몸은 도자기처럼 번들거리지 않게.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/creatures/ruin-guardian/finish_mesh.py -- <원본.glb> <결과.glb> [--probe]
    → 이어서 art/tools/blender_cleanup.py 로 크기를 맞춘다.

- 삼각형을 UV 로 펴서 텍셀마다 실제 자리를 구하고, 자리로 칠할 곳을 고른다.
- 굽: 다리와의 경계(앞이 높고 뒤가 낮은 휘어진 선) 아래만 짙은 회색.
- 눈: 시트의 반사광이 흰 점으로 구워졌다 → 눈알 자리만 짙은 갈색 · 반들반들하게(반사는 게임의 빛이 만든다).
- 거칠기: Tripo 값 평균 0.47(다른 네발은 0.9 안팎) → 0.73.
- --probe: 칠하지 않고 굽 높이별 밝기와 눈 자리를 찍는다(경계를 찾을 때).
"""
import os
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
PROBE = "--probe" in argv
LINE = ((0, 0.125, 0.375, 0.625, 0.875, 1), (0.027, 0.030, 0.0395, 0.0445, 0.048, 0.049))  # 굽 경계 — 뒤(0) → 앞(1), 높이(키의 비율)
SOFT = 0.0012                             # 경계 번짐(키의 비율)
HOOF = np.array([0.285, 0.275, 0.268])    # 콘셉트의 짙은 회색(sRGB)
EYE = np.array([0.085, 0.065, 0.055])     # 짙은 갈색 눈
EYE_R = 0.0105                            # 눈알을 칠할 반지름(키의 비율)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
me = obj.data
me.calc_loop_triangles()
co = np.array([(obj.matrix_world @ v.co)[:] for v in me.vertices])
co[:, 2] -= co[:, 2].min()
co /= co[:, 2].max()  # 키 = 1
uv = np.array([d.uv[:] for d in me.uv_layers[0].data])
tex = [n for n in obj.active_material.node_tree.nodes if n.type == "TEX_IMAGE"]


def feeds(node):
    """이 그림이 닿는 노드 종류 — 색은 바로 BSDF 로, 거칠기 · 금속은 채널 가르기로 간다."""
    return {link.to_node.type for o in node.outputs for link in o.links}


img = {"color": next(n.image for n in tex if "BSDF_PRINCIPLED" in feeds(n)),
       "rm": next(n.image for n in tex if feeds(n) & {"SEPARATE_COLOR", "SEPRGB"})}
size = img["color"].size[0]
px = {k: np.array(i.pixels[:], dtype=np.float32).reshape(size, size, 4) for k, i in img.items()}
lum = px["color"][..., :3].mean(-1)


def positions(keep, pad=3.0):
    """keep(세 꼭짓점) 인 삼각형을 UV 에 칠해 텍셀마다 실제 자리를 준다. 이음매에 줄이 남지 않게 pad 텍셀 밖까지."""
    pos = np.full((size, size, 3), np.nan, dtype=np.float32)
    best = np.full((size, size), 99.0, dtype=np.float32)
    for t in me.loop_triangles:
        p = co[list(t.vertices)]
        if not keep(p):
            continue
        q = uv[list(t.loops)] * size - 0.5
        m = np.array([q[1] - q[0], q[2] - q[0]]).T
        det = abs(np.linalg.det(m))
        if det < 1e-9:
            continue
        lo, hi = np.floor(q.min(0) - pad).astype(int), np.ceil(q.max(0) + pad).astype(int)
        xs, ys = np.meshgrid(np.arange(max(lo[0], 0), min(hi[0], size - 1) + 1), np.arange(max(lo[1], 0), min(hi[1], size - 1) + 1))
        st = np.stack([xs - q[0, 0], ys - q[0, 1]], -1) @ np.linalg.inv(m).T
        w = np.stack([1 - st.sum(-1), st[..., 0], st[..., 1]], -1)
        alt = det / np.linalg.norm([q[2] - q[1], q[0] - q[2], q[1] - q[0]], axis=1)  # 꼭짓점마다 높이(텍셀)
        out = np.maximum((-w * alt).max(-1), 0)                                       # 삼각형 밖으로 나간 거리(텍셀)
        hit = (out <= pad) & (out < best[ys, xs])
        c = np.clip(w, 0, 1)
        c /= c.sum(-1, keepdims=True)
        pos[ys[hit], xs[hit]] = (c @ p)[hit]
        best[ys[hit], xs[hit]] = out[hit]
    return pos, ~np.isnan(pos[..., 0])


# 굽
pos, ok = positions(lambda p: p[:, 2].min() < 0.07)
hoof = np.zeros((size, size), dtype=np.float32)
for hind in (False, True):  # 얼굴이 -Y 를 본다
    for side in (-1, 1):
        sel = ok & ((pos[..., 1] > 0) == hind) & (pos[..., 0] * side > 0)
        foot = sel & (pos[..., 2] < 0.02)
        y0, y1 = pos[..., 1][foot].min(), pos[..., 1][foot].max()
        t = np.clip((y1 - pos[..., 1]) / (y1 - y0), 0, 1)  # 0 뒤 → 1 앞
        z = pos[..., 2]
        if PROBE:
            print("굽", "뒤" if hind else "앞", side)
            for a in (0.0, 0.25, 0.5, 0.75):
                row = [lum[sel & (t >= a) & (t < a + 0.25001) & (z >= b) & (z < b + 0.004)] for b in np.arange(0, 0.068, 0.004)]
                print("  %.2f " % a + " ".join("%.2f" % r.mean() if r.size else " -- " for r in row))
        hoof = np.where(sel, np.clip((np.interp(t, *LINE) - z) / (2 * SOFT) + 0.5, 0, 1), hoof)

# 눈 — 머리 옆의 가장 어두운 자리 한가운데
pos, ok = positions(lambda p: p[:, 2].min() > 0.72 and p[:, 1].max() < -0.2)
eye = np.zeros((size, size), dtype=np.float32)
for side in (-1, 1):
    dark = ok & (lum < 0.22) & (pos[..., 0] * side > 0.02) & (pos[..., 2] < 0.86)
    if PROBE:
        print("눈", side, "텍셀", int(dark.sum()), "자리", pos[dark].mean(0).round(4), "작은", pos[dark].min(0).round(4), "큰", pos[dark].max(0).round(4))
    c = np.median(pos[dark], axis=0)
    d = np.linalg.norm((pos - c) * (1, 1, 1.4), axis=-1)  # 가로로 긴 눈
    eye = np.where(ok & (pos[..., 0] * side > 0), np.clip((EYE_R - d) / (EYE_R * 0.35), 0, 1), eye)
if PROBE:
    sys.exit()

m, e = hoof[..., None], eye[..., None]
detail = np.clip(lum / lum[hoof > 0.9].mean(), 0.6, 1.4)[..., None]
col = px["color"][..., :3] * (1 - m) + HOOF * detail * m
px["color"][..., :3] = col * (1 - e) + EYE * e
rough = px["rm"][..., 1].copy()
new = np.clip(0.5 + 0.5 * rough, 0, 0.95) * (1 - hoof) + np.clip(0.3 + 0.5 * rough, 0, 1) * hoof
px["rm"][..., 1] = new * (1 - eye) + 0.15 * eye
for k, i in img.items():
    i.pixels[:] = px[k].ravel()
    i.update()
    i.pack()
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB")
print(f"[finish] 굽 텍셀 {int((hoof > 0.5).sum())}, 눈 텍셀 {int((eye > 0.5).sum())}, 거칠기 평균 {rough.mean():.2f} → {px['rm'][..., 1].mean():.2f}, 저장 {OUT}")

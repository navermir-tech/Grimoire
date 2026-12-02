# 새 메시 날개 재기: 편 폭 ÷ 몸 길이, 앞에서 본 위팔 들림(바깥 반 날개 윗선), 깃 면 기울기(PCA), 위에서 본 앞 가장자리 젖힘
import sys, bpy, numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=argv[0])
P = np.array([tuple(o.matrix_world @ v.co) for o in bpy.context.scene.objects if o.type == "MESH" for v in o.data.vertices])
x, y, z = P.T
span = x.max() - x.min(); L = y.max() - y.min(); H = z.max()
half = span / 2
out = [f"편 폭 {span:.2f} · 길이 {L:.2f} · 키 {H:.2f} · 편 폭 ÷ 길이 {span / L:.2f}"]
for side, sgn in (("왼", 1), ("오", -1)):
    w = P[(sgn * x) > 0.45 * half]
    if len(w) < 50:
        continue
    ax = np.abs(w[:, 0])
    # 앞에서: |x| 칸마다 가장 높은 z → 들림각(0.45 ~ 0.8 반폭)
    bins = np.linspace(0.45 * half, 0.8 * half, 8)
    top = [(b, w[(ax >= b) & (ax < b + (bins[1] - bins[0]))][:, 2].max()) for b in bins[:-1] if ((ax >= b) & (ax < b + (bins[1] - bins[0]))).any()]
    k = np.polyfit([t[0] for t in top], [t[1] for t in top], 1)[0]
    # 위에서: |x| 칸마다 가장 앞(y 최소 — 머리 −Y) → 젖힘각
    fr = [(b, w[(ax >= b) & (ax < b + (bins[1] - bins[0]))][:, 1].min()) for b in bins[:-1] if ((ax >= b) & (ax < b + (bins[1] - bins[0]))).any()]
    kb = np.polyfit([t[0] for t in fr], [t[1] for t in fr], 1)[0]
    c = w - w.mean(0); n = np.linalg.svd(c, full_matrices=False)[2][2]
    tilt = np.degrees(np.arccos(abs(n[2])))
    tip_z = w[np.argmax(ax)][2]
    out.append(f"{side}: 앞에서 윗선 들림 {np.degrees(np.arctan(k)):+.0f}° · 위에서 앞 가장자리 젖힘 {np.degrees(np.arctan(kb)):+.0f}° · 깃 면 기울기 {tilt:.0f}°(0 = 수평) · 날개 끝 높이 {tip_z / H:.2f} 키")
print("[wing]", argv[0].split("/")[-1], " | ".join(out))

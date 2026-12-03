"""마법탑 메시 UV 늘어남 · 텍셀 밀도 검사(블렌더를 화면 없이) — 리디자인(2026-12-02) 「벽돌 옆면에 질감이 길게 늘어난 줄」 막기.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/tower_uv_check.py -- <GLB 폴더> [이름 접두=SM_Tower] [--csv <파일>] [--worst <n>]

삼각형마다 3D → UV 사상(2 × 2 야코비안)의 특이값 s1 ≥ s2(UV / m)를 잰다:
- 늘어남 비 = s1 / s2 — 한 면에서 UV 가 한쪽으로만 줄어든 정도. 1 = 고름, s2 → 0 이면 그 방향으로 텍스처가 한 줄로 당겨진다(무한대 = UV 가 선으로 접힘).
- 밀도 = √(s1 · s2) ÷ 기준(키트 1 UV = 2 m → 0.5 UV/m). 1 = 기준.
한도(기본 — 재어 보고 문서에 적는다): 늘어남 비 > STRETCH_MAX 인 면 0, 밀도가 DENSITY_RANGE 밖인 면 0. 넓이 1 cm² 아래 면은 뺀다.
메시마다 한 줄: 면 수 · 넘은 면 수 · 넘은 면 넓이(m²) · 가장 나쁜 값. 재질 슬롯별로도 나눈다(UV 를 쓰지 않는 Glass · Rune · LightShaft 등은 뺀다).
"""
import glob
import math
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opts = {}
pos = []
i = 0
while i < len(argv):
    if argv[i].startswith("--"):
        opts[argv[i][2:]] = argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else "1"
        i += 2 if opts[argv[i][2:]] != "1" else 1
    else:
        pos.append(argv[i])
        i += 1
SRC = os.path.abspath(pos[0]) if pos else os.path.abspath("art/env/tower2-kit")
PREFIX = pos[1] if len(pos) > 1 else "SM_Tower"
UV_PER_M = float(opts.get("uv-per-m", 0.5))
STRETCH_MAX = float(opts.get("stretch-max", 2.0))
DENSITY_RANGE = (float(opts.get("density-min", 0.5)), float(opts.get("density-max", 2.0)))
MIN_AREA = 1e-4
SKIP_MATS = {"Glass", "GlassClear", "Rune", "RuneBlue", "LightShaft", "Banner", "Rug", "Leaf", "Cloth"}   # UV 를 안 쓰거나(색 · 빛) 그림 한 장 UV


def tri_metrics(p0, p1, p2, u0, u1, u2):
    e1, e2 = p1 - p0, p2 - p0
    n = e1.cross(e2)
    area = n.length / 2
    if area < 1e-12 or e1.length < 1e-9:
        return area, None, None
    x = e1.normalized()
    y = n.normalized().cross(x)
    q1 = (e1.length, 0.0)
    q2 = (e2.dot(x), e2.dot(y))
    d1 = (u1[0] - u0[0], u1[1] - u0[1])
    d2 = (u2[0] - u0[0], u2[1] - u0[1])
    det = q1[0] * q2[1] - q1[1] * q2[0]
    if abs(det) < 1e-14:
        return area, None, None
    # M = [d1 d2] · inv([q1 q2])
    iq = ((q2[1] / det, -q2[0] / det), (-q1[1] / det, q1[0] / det))
    a = d1[0] * iq[0][0] + d2[0] * iq[1][0]
    b = d1[0] * iq[0][1] + d2[0] * iq[1][1]
    c = d1[1] * iq[0][0] + d2[1] * iq[1][0]
    d = d1[1] * iq[0][1] + d2[1] * iq[1][1]
    # 2 × 2 특이값
    s = a * a + b * b + c * c + d * d
    dt = abs(a * d - b * c)
    r = math.sqrt(max(s * s / 4 - dt * dt, 0.0))
    s1 = math.sqrt(max(s / 2 + r, 0.0))
    s2 = math.sqrt(max(s / 2 - r, 0.0))
    stretch = s1 / s2 if s2 > 1e-9 else float("inf")
    density = math.sqrt(s1 * s2) / UV_PER_M
    return area, stretch, density


def check_object(obj):
    me = obj.data
    me.calc_loop_triangles()
    uv = me.uv_layers.active
    if uv is None:
        return None
    mw = obj.matrix_world
    verts = [mw @ v.co for v in me.vertices]
    stats = {}
    worst = []
    for t in me.loop_triangles:
        mat = me.materials[t.material_index].name.split(".")[0] if me.materials else "?"
        if mat in SKIP_MATS:
            continue
        p = [verts[me.loops[li].vertex_index] for li in t.loops]
        u = [tuple(uv.data[li].uv) for li in t.loops]
        area, st, de = tri_metrics(p[0], p[1], p[2], u[0], u[1], u[2])
        if area < MIN_AREA:
            continue
        s = stats.setdefault(mat, dict(n=0, area=0.0, n_st=0, a_st=0.0, n_de=0, a_de=0.0, max_st=0.0, min_de=9e9, max_de=0.0))
        s["n"] += 1
        s["area"] += area
        bad_st = st is None or st > STRETCH_MAX
        if bad_st:
            s["n_st"] += 1
            s["a_st"] += area
        if st is not None:
            s["max_st"] = max(s["max_st"], st)
        else:
            s["max_st"] = float("inf")
        if de is not None:
            s["min_de"] = min(s["min_de"], de)
            s["max_de"] = max(s["max_de"], de)
            if not (DENSITY_RANGE[0] <= de <= DENSITY_RANGE[1]):
                s["n_de"] += 1
                s["a_de"] += area
        if bad_st:
            c = (p[0] + p[1] + p[2]) / 3
            worst.append((area, st if st is not None else float("inf"), mat, (round(c.x, 2), round(c.y, 2), round(c.z, 2))))
    return stats, worst


def main():
    files = sorted(glob.glob(os.path.join(SRC, PREFIX + "*.glb")))
    files = [f for f in files if "Collision" not in os.path.basename(f)]
    rows = []
    worst_all = []
    for f in files:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=f)
        name = os.path.splitext(os.path.basename(f))[0]
        total = {}
        for obj in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
            r = check_object(obj)
            if r is None:
                continue
            stats, worst = r
            for mat, s in stats.items():
                t = total.setdefault(mat, dict(n=0, area=0.0, n_st=0, a_st=0.0, n_de=0, a_de=0.0, max_st=0.0, min_de=9e9, max_de=0.0))
                for k in ("n", "area", "n_st", "a_st", "n_de", "a_de"):
                    t[k] += s[k]
                t["max_st"] = max(t["max_st"], s["max_st"])
                t["min_de"] = min(t["min_de"], s["min_de"])
                t["max_de"] = max(t["max_de"], s["max_de"])
            worst_all += [(name,) + w for w in worst]
        for mat, t in sorted(total.items()):
            rows.append((name, mat, t))
    print(f"UVCHECK 한도: 늘어남 비 > {STRETCH_MAX} · 밀도 {DENSITY_RANGE[0]} ~ {DENSITY_RANGE[1]} 밖(기준 {UV_PER_M} UV/m), 넓이 {MIN_AREA} m² 아래 뺌")
    print("UVCHECK 메시 | 재질 | 면 | 넓이 m² | 늘어남 넘은 면 | 그 넓이 m² | 밀도 넘은 면 | 그 넓이 m² | 늘어남 최대 | 밀도 범위")
    bad_meshes = set()
    for name, mat, t in rows:
        if t["n_st"] or t["n_de"]:
            bad_meshes.add(name)
        mx = "∞" if t["max_st"] == float("inf") else f"{t['max_st']:.2f}"
        print(f"UVCHECK {name} | {mat} | {t['n']} | {t['area']:.1f} | {t['n_st']} | {t['a_st']:.2f} | {t['n_de']} | {t['a_de']:.2f} | {mx} | {t['min_de']:.2f} ~ {t['max_de']:.2f}")
    n_all = sum(t["n"] for _, _, t in rows)
    n_st = sum(t["n_st"] for _, _, t in rows)
    a_st = sum(t["a_st"] for _, _, t in rows)
    n_de = sum(t["n_de"] for _, _, t in rows)
    print(f"UVCHECK 합계 메시 {len({r[0] for r in rows})} · 면 {n_all} · 늘어남 넘은 면 {n_st}({a_st:.1f} m²) · 밀도 넘은 면 {n_de} · 넘은 메시 {len(bad_meshes)}")
    nw = int(opts.get("worst", 15))
    for w in sorted(worst_all, key=lambda w: -w[1])[:nw]:
        print(f"UVCHECK 가장 큰 늘어남 면: {w[0]} {w[3]} 넓이 {w[1]:.3f} m² 늘어남 {w[2]:.1f} 자리(블렌더 m) {w[4]}")
    if "csv" in opts:
        with open(opts["csv"], "w", encoding="utf-8") as fh:
            fh.write("mesh,material,faces,area,stretch_faces,stretch_area,density_faces,density_area,max_stretch,min_density,max_density\n")
            for name, mat, t in rows:
                fh.write(f"{name},{mat},{t['n']},{t['area']:.3f},{t['n_st']},{t['a_st']:.3f},{t['n_de']},{t['a_de']:.3f},{t['max_st']},{t['min_de']:.3f},{t['max_de']:.3f}\n")


main()

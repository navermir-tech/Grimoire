"""볼퍼팅어 비막(날다람쥐 활공 막)을 블렌더로 따로 만든다 — Tripo 몸의 좁은 막 띠를 떼고 좌 · 우 새 판을 붙인다(2026-12-02 메인).

    B="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
    # ① 떼기: 몸의 옛 막(옆구리 띠의 연두 혈맥 면 + 그 판 두께 6 mm 안 면)을 몸 겉면 속으로 눌러 숨긴다 → body_strip.glb (+ 랜드마크 json)
    $B -b --factory-startup -P art/tools/blender_patagium.py -- strip <SM_Wolpertinger.glb> <body_strip.glb>
    # ①' 닫기(4 판): 떨어진 몸 조각을 지우고 옆구리 U 자 틈을 두 입술 다리 놓기로 막는다 → body_closed.glb (+ json 그대로) → glb_cap_fix.py --medoid --mirror-x 로 새 면 UV(좌우 같은 빛)
    $B -b --factory-startup -P art/tools/blender_patagium.py -- close <body_strip.glb> <body_closed.glb> [--minc 200] [--ring 1] [--sub 1] [--seg 1.0]
    # ② 붙이기: 좌 · 우 막 판(격자 --nu × --nv, 두께 --thick)을 만들어 몸과 한 파일로 → SM_Wolpertinger_b.glb (+ .blend)
    $B -b --factory-startup -P art/tools/blender_patagium.py -- build <body_strip.glb> <out.glb> --marks <body_strip.json> [--nu 10] [--nv 24] [--thick 0.005] [--spur 0] [--aspur 0] [--bow 0.20] [--sag 0.028] [--droop 0.022] [--seamtop] [--plug 0.006]
    # 4 판(12-03): strip --thin 0.012 --bandtop 0.75 --weld 0.014 → close → glb_cap_fix.py --medoid --mirror-x → build --seamtop --plug 0.006
    #   --plug: 막 뿌리를 몸 정점에 용접하지 않고 닫힌 옆구리 겉면 위 한 줄 곡선에서 안쪽으로 묻는다(막은 닫힌 껍질, 몸 · 막 공유 정점 0).

블렌더 좌표(머리 -Y · 위 +Z · 옆 ±X). 막은 몸과 떨어진 조각(옆구리 이음 줄에서 3 mm 묻힘 — 잇는 모서리는 그 줄뿐).
- 가장자리 넷(Coons 판): 안 = 옆구리 이음 줄(옛 막이 몸에 붙은 줄을 매끈히 — 겨드랑이 A → 사타구니 G), 앞 = A → 앞 손목 바깥 Wr,
  뒤 = G → 뒷 발목 바깥 An, 바깥 = Wr → An 을 몸 쪽으로 휜 곡선(--bow, 콘셉트처럼 안으로 휨). 앞 모서리는 손목 밖 --spur(날다람쥐 손목 연골 가시),
  뒤 모서리는 발목 밖 --aspur. 쉼 자세(다리 벌림 앞 28° · 뒤 41°) 그대로 다리 사이에 느슨히 걸린 판 — 가운데 --sag · 바깥 가장자리 가운데 --droop 만큼
  처진다(접힌 주름 없음 — 리깅이 다리 뼈로 펴고 접는다). 다리가 짧아 연골 가시 없이는 막 폭이 쉼 10 % · 다 편 14 % 였다(기준 20 ~ 30 %).
- 격자 고르게: 가로(몸 → 바깥) --nu 칸 · 세로(앞 → 뒤) --nv 칸 → 리깅이 다리 뼈 사이로 무게를 고르게 나눈다. 두께 --thick(윗면 · 아랫면 · 가장자리 띠).
- 재질 슬롯 「WolpertingerMembrane」 + 텍스처 T_Wolpertinger_Membrane_BC · _N · _RM(1024², numpy):
  아래 절반 V 0 ~ 0.5 = 윗면(연한 연녹 막 + 밝은 혈맥 + 바깥 · 앞 · 뒤 가장자리 털빛 띠), 위 절반 = 아랫면(더 옅은 막 + 혈맥 + 가는 털 가장자리).
  UV: U = 앞 → 뒤, V = 몸 → 바깥(윗면 0 ~ 0.49 · 아랫면 0.51 ~ 1). 혈맥만 밝고(선형 명도 > 0.8) 막 바탕은 어둡게 — 언리얼 MI_Wolpertinger_Membrane 의
  색 마스크(make_creature_materials.py SLOTS)가 혈맥만 골라 밤에 빛낸다.
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index("--") + 1:]
MODE, SRC, OUT = argv[0], os.path.abspath(argv[1]), os.path.abspath(argv[2])


def opt(name, default=None, cast=str):
    return cast(argv[argv.index(name) + 1]) if name in argv else default


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    ms = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    return ms[0]


def green_faces(o, vmin=0.45, smin=0.25, hlo=0.12, hhi=0.30):
    """몸 텍스처에서 연두 혈맥 막 색인 면(색상 0.12 ~ 0.30 · 채도 > 0.25 · 명도 > 0.45 — sRGB)."""
    img = next(i for i in bpy.data.images if "basecolor" in i.name.lower() or i.name.lower().endswith("_bc"))
    W, H = img.size
    px = np.array(img.pixels[:], np.float32).reshape(H, W, 4)[..., :3]
    me = o.data
    uv = me.uv_layers.active.data
    out = np.zeros(len(me.polygons), bool)
    for p in me.polygons:
        u = sum(uv[l].uv.x for l in p.loop_indices) / p.loop_total
        v = sum(uv[l].uv.y for l in p.loop_indices) / p.loop_total
        r, g, b = px[min(H - 1, max(0, int(v * H))), min(W - 1, max(0, int(u * W)))]
        mx, mn = max(r, g, b), min(r, g, b)
        if mx < vmin or (mx - mn) / max(mx, 1e-6) < smin:
            continue
        if mx == r:
            h = ((g - b) / (mx - mn)) % 6
        elif mx == g:
            h = (b - r) / (mx - mn) + 2
        else:
            h = (r - g) / (mx - mn) + 4
        h /= 6
        out[p.index] = hlo < h < hhi
    return out


# ------------------------------------------------------------------ ① 떼기
if MODE == "strip":
    o = load(SRC)
    me = o.data
    gf = green_faces(o)
    cen = np.array([tuple(p.center) for p in me.polygons])
    zmax = max(v.co.z for v in me.vertices)
    gf &= (cen[:, 2] > 0.1 * zmax) & (cen[:, 2] < 0.55 * zmax) & (np.abs(cen[:, 0]) > 0.05)   # 옆구리 띠만(뿔 · 귀의 연두빛 면 제외)
    gc = cen[gf]
    # 막 판 = 연두 면 + 그 판 두께(6 mm) 안의 옆 면(가장자리 털빛 띠 · 막 테) — 몸통 옆(|x| > 몸 반폭 0.07)만
    kd = KDTree(len(gc))
    for i, c in enumerate(gc):
        kd.insert(c, i)
    kd.balance()
    # 판 = 연두 면에서 이웃 면으로 번지되 「얇은 면」(면 안쪽으로 쏜 광선이 THIN 안에서 반대 겉면을 맞힘)만 — 막 판(4 mm)은 얇고 다리 · 몸은 두껍다.
    # 옆구리 띠(높이 · |x|)로 한정해 귀 · 발가락 · 꼬리 털 끝은 안 번진다. (색만 보면 어두운 막 자리 · 털빛 테가 남았다)
    from mathutils.bvhtree import BVHTree
    THIN = float(argv[argv.index("--thin") + 1]) if "--thin" in argv else 0.012
    bvh0 = BVHTree.FromPolygons([tuple(v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    thin = np.zeros(len(me.polygons), bool)
    BANDTOP = float(argv[argv.index("--bandtop") + 1]) if "--bandtop" in argv else 0.6
    band = (cen[:, 2] > 0.06 * zmax) & (cen[:, 2] < BANDTOP * zmax) & (np.abs(cen[:, 0]) > 0.055)
    for p in me.polygons:
        if not band[p.index]:
            continue
        n = p.normal
        hit = bvh0.ray_cast(p.center - n * 1e-4, -n, THIN)
        thin[p.index] = hit[0] is not None
    adj = [[] for _ in me.polygons]
    e2f = {}
    for p in me.polygons:
        for ek in p.edge_keys:
            e2f.setdefault(ek, []).append(p.index)
    for fs_ in e2f.values():
        for a_ in fs_:
            adj[a_] += [b_ for b_ in fs_ if b_ != a_]
    plate = gf.copy()
    st = list(np.where(gf)[0])
    while st:
        f_ = st.pop()
        for g_ in adj[f_]:
            if not plate[g_] and thin[g_] and band[g_]:
                plate[g_] = True
                st.append(g_)
    # 둘째 번짐: 막 빛(누런 연두 — 색상 0.08 ~ 0.32 · 채도 > 0.15 · 명도 > 0.3)이면 두께와 상관없이 판에 붙은 이웃으로 번진다
    # (다리 안쪽 · 겨드랑이에 붙은 옛 막 테가 두꺼워 첫 번짐에 안 걸려 조각으로 남았다 — 메인 12-02)
    loose_g = green_faces(o, vmin=0.30, smin=0.15, hlo=0.08, hhi=0.32)
    band2 = (cen[:, 2] > 0.06 * zmax) & (cen[:, 2] < 0.8 * zmax) & (np.abs(cen[:, 0]) > 0.05)
    st = list(np.where(plate)[0])
    n2 = 0
    while st:
        f_ = st.pop()
        for g_ in adj[f_]:
            if not plate[g_] and loose_g[g_] and band2[g_]:
                plate[g_] = True; n2 += 1
                st.append(g_)
    # 셋째 번짐: 판에 붙은 얇은 면(12 mm)이면 몸 가운데 쪽(|x| 제한 없음)까지 — 배 아래로 처진 옛 막 털빛 테
    thin3 = np.zeros(len(me.polygons), bool)
    band3 = (cen[:, 2] > 0.06 * zmax) & (cen[:, 2] < 0.6 * zmax)
    for p in me.polygons:
        if band3[p.index] and not plate[p.index]:
            n = p.normal
            thin3[p.index] = bvh0.ray_cast(p.center - n * 1e-4, -n, THIN)[0] is not None
    st = list(np.where(plate)[0])
    n3 = 0
    while st:
        f_ = st.pop()
        for g_ in adj[f_]:
            if not plate[g_] and thin3[g_]:
                plate[g_] = True; n3 += 1
                st.append(g_)
    # 넷째: 옛 막과 같은 UV 섬 — 판으로 잡힌 면이 섬의 ISL 넘게면 그 섬을 통째로(옛 막 털빛 테가 막 텍스처 섬에 같이 그려져 있다 — 메인 12-02 3 판)
    ISL = float(argv[argv.index("--isl") + 1]) if "--isl" in argv else 1.1   # 기본 끔(1.1) — Tripo 섬이 다리 · 몸에 걸쳐 다리까지 지워졌다
    uvd = me.uv_layers.active.data
    e2l = {}
    for p in me.polygons:
        for li in p.loop_indices:
            l = me.loops[li]
            e2l.setdefault(l.edge_index, []).append((p.index, li))
    def uvk(li):
        return (round(uvd[li].uv.x, 5), round(uvd[li].uv.y, 5))
    par_ = list(range(len(me.polygons)))
    def fnd_(a):
        while par_[a] != a:
            par_[a] = par_[par_[a]]; a = par_[a]
        return a
    for ei, lst in e2l.items():
        if len(lst) != 2:
            continue
        (fa, la), (fb, lb) = lst
        ed = me.edges[ei].vertices
        # 두 면이 그 모서리 두 끝에서 같은 UV 를 쓰면 같은 섬
        def uv_at(fi, v):
            for li in me.polygons[fi].loop_indices:
                if me.loops[li].vertex_index == v:
                    return uvk(li)
        if all(uv_at(fa, v) == uv_at(fb, v) for v in ed):
            ra, rb = fnd_(fa), fnd_(fb)
            if ra != rb:
                par_[ra] = rb
    isl = {}
    for p in me.polygons:
        isl.setdefault(fnd_(p.index), []).append(p.index)
    n4 = 0
    for fs_ in isl.values():
        fs_ = np.array(fs_)
        frac = plate[fs_].mean()
        if 0 < frac < 1 and frac > ISL and band2[fs_].mean() > 0.5:
            n4 += int((~plate[fs_]).sum())
            plate[fs_] = True
    print(f"[patagium strip] 막 빛 둘째 번짐 {n2} 면 · 얇은 면 셋째 번짐 {n3} 면 · 옛 막 UV 섬 넷째 {n4} 면")
    # 손으로 정한 영역(메인 12-02 3 판): 배 밑 가운데(|x| < KX · 높이 < KZ · 앞 · 뒤 다리 사이)에 옆을 보며(|법선 x| > 0.6) 얇은(12 mm) 세로 판 —
    # 옛 막 두 쪽 아랫겹이 배 밑에서 만난 용골 같은 털빛 판(옆에서 배 선 아래 흰 들쭉날쭉 조각으로 보임)
    n5 = 0
    if "--keel" in argv:
        KX, KZ = [float(v) for v in argv[argv.index("--keel") + 1].split(",")]
        gs = gc[:, 1]
        y0_, y1_ = gs.min(), gs.max()
        for p in me.polygons:
            c = p.center
            if plate[p.index] or not (abs(c.x) < KX and c.z < KZ and y0_ < c.y < y1_) or abs(p.normal.x) < 0.6:
                continue
            if bvh0.ray_cast(c - p.normal * 1e-4, -p.normal, THIN)[0] is not None:
                plate[p.index] = True; n5 += 1
        # 그 판에 붙은 얇은 이웃까지
        st = list(np.where(plate)[0])
        while st:
            f_ = st.pop()
            for g_ in adj[f_]:
                c = me.polygons[g_].center
                if not plate[g_] and abs(c.x) < KX and c.z < KZ and y0_ < c.y < y1_ and bvh0.ray_cast(c - me.polygons[g_].normal * 1e-4, -me.polygons[g_].normal, THIN)[0] is not None:
                    plate[g_] = True; n5 += 1; st.append(g_)
    print(f"[patagium strip] 배 밑 세로 판(손으로 정한 영역) {n5} 면")
    # 랜드마크(쪽마다): 옛 막 안쪽 줄(몸에 붙은 줄) — y 조각마다 |x| 가장 작은 연두 면 가운데
    marks = {}
    P = np.array([tuple(v.co) for v in me.vertices])
    for s in (1, -1):
        g = gc[np.sign(gc[:, 0]) == s]
        ys = np.linspace(g[:, 1].min(), g[:, 1].max(), 13)
        seam = []
        for a, b in zip(ys[:-1], ys[1:]):
            sl = g[(g[:, 1] >= a) & (g[:, 1] <= b)]
            if len(sl) < 3:
                continue
            k = np.argsort(np.abs(sl[:, 0]))[:max(3, len(sl) // 10)]
            seam.append(sl[k].mean(0))
        seam = np.array(seam)
        # 발: 가장 낮은 정점 무리 — 앞(y < 몸 가운데) · 뒤
        low = P[(P[:, 2] < 0.012) & (np.sign(P[:, 0]) == s)]
        ymid = 0.5 * (P[:, 1].min() + P[:, 1].max())
        fr, hd = low[low[:, 1] < ymid], low[low[:, 1] >= ymid]
        fpaw, hpaw = fr.mean(0), hd.mean(0)

        def leg_point(paw, zlo, zhi):
            m = (np.sign(P[:, 0]) == s) & (P[:, 2] > zlo) & (P[:, 2] < zhi) & (np.hypot(P[:, 0] - paw[0], P[:, 1] - paw[1]) < 0.05)
            q = P[m]
            c = q.mean(0)
            outer = q[np.argmax(s * q[:, 0])]
            return np.array([outer[0], c[1], c[2]])
        marks["L" if s > 0 else "R"] = dict(seam=seam.tolist(), wrist=leg_point(fpaw, 0.025, 0.045).tolist(), ankle=leg_point(hpaw, 0.025, 0.045).tolist(),
                                          fpaw=fpaw.tolist(), hpaw=hpaw.tolist())
    if "--mark" in argv:   # 확인용: 판 면 자홍 · 연두 면 노랑
        for nm_, col_, sel_ in (("MarkPlate", (1, 0, 1, 1), plate & ~gf), ("MarkGreen", (1, 1, 0, 1), gf)):
            mm = bpy.data.materials.new(nm_); mm.use_nodes = True
            mm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = col_
            me.materials.append(mm)
            k_ = len(me.materials) - 1
            for i_ in np.where(sel_)[0]:
                me.polygons[i_].material_index = k_
        bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_texcoords=True, export_normals=True)
        sys.exit(0)
    # 옛 막 판 면을 지우고, 판이 몸 · 다리에 붙어 있던 자리의 가는 틈(윗면 · 아랫면 붙은 줄 사이 ~ 4 mm)을 경계 정점끼리 붙여 닫는다.
    # (구멍 막기는 옆구리 ↔ 다리 C 자 고리를 큰 평판으로 막았고, 판 정점을 겉면으로 누르면 한 면의 꼭짓점이 옆구리 · 다리로 갈라져 판이 그대로 걸쳤다)
    WELD = float(argv[argv.index("--weld") + 1]) if "--weld" in argv else 0.006
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i_] for i_ in np.where(plate)[0]], context="FACES")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    nb0 = sum(1 for e in bm.edges if e.is_boundary)
    for _ in range(3):
        bv = list({v for e in bm.edges if e.is_boundary for v in e.verts})
        bmesh.ops.remove_doubles(bm, verts=bv, dist=WELD)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    nb1 = sum(1 for e in bm.edges if e.is_boundary)
    # 다리 옆 깎기(--erode k): 다리 쪽(|x| > EX · 높이 < EZ)에서 열린 경계에 닿은 면을 k 겹 지우고 다시 붙인다 —
    # 옛 막 테가 뒷다리를 따라 가는 줄(앞 · 뒤 보기의 「힘줄」)로 남던 것(메인 12-02 3 판)
    if "--erode" in argv:
        EK = int(argv[argv.index("--erode") + 1]); EX, EZ = 0.09, 0.10
        for _ in range(EK):
            ring = {f for e in bm.edges if e.is_boundary for f in e.link_faces
                    if abs(f.calc_center_median().x) > EX and f.calc_center_median().z < EZ}
            if not ring:
                break
            bmesh.ops.delete(bm, geom=list(ring), context="FACES")
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        for _ in range(2):
            bv = list({v for e in bm.edges if e.is_boundary for v in e.verts})
            bmesh.ops.remove_doubles(bm, verts=bv, dist=WELD)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    # 남은 작은 고리만 막기(둘레 < 6 cm)
    filled = 0
    seen_e = set()
    for e in [e for e in bm.edges if e.is_boundary]:
        if e in seen_e:
            continue
        loop, cur = [], e
        stack = [e]
        while stack:
            x = stack.pop()
            if x in seen_e:
                continue
            seen_e.add(x); loop.append(x)
            for v in x.verts:
                for y in v.link_edges:
                    if y.is_boundary and y not in seen_e:
                        stack.append(y)
        per = sum(x.calc_length() for x in loop)
        if per < 0.06:
            r_ = bmesh.ops.holes_fill(bm, edges=loop, sides=0)
            filled += len(r_["faces"])
    # 옆구리 틈(옛 막이 붙었던 줄 — 옆에서 배 밑 띠가 비쳐 흰 조각처럼 보였다, 메인 12-02 3 판): 남은 고리를 차례대로 따라 가운데 점 부채로 막는다
    fanned = 0
    if "--fan" in argv:
        uvl_ = bm.loops.layers.uv.active
        for _ in range(200):
            left = [e for e in bm.edges if e.is_boundary]
            if not left:
                break
            e0 = left[0]; a_, b_ = e0.verts
            cyc, cur, used_e = [a_, b_], b_, {e0}
            while True:
                nx = [e for e in cur.link_edges if e.is_boundary and e not in used_e]
                if not nx:
                    break
                used_e.add(nx[0]); cur = nx[0].other_vert(cur)
                if cur is cyc[0]:
                    break
                cyc.append(cur)
            if len(cyc) < 3 or cur is not cyc[0]:
                break
            fwd = True
            for l in e0.link_faces[0].loops:
                if l.vert is a_ and l.link_loop_next.vert is b_:
                    fwd = False
            cen_ = sum((v.co for v in cyc), Vector()) / len(cyc)
            cv = bm.verts.new(cen_)
            src = e0.link_faces[0]
            uvc = sum((l[uvl_].uv for l in src.loops), Vector((0, 0))) / len(src.loops)
            for k in range(len(cyc)):
                x_, y_ = cyc[k], cyc[(k + 1) % len(cyc)]
                try:
                    f = bm.faces.new((x_, y_, cv) if fwd else (y_, x_, cv))
                    for l in f.loops:
                        l[uvl_].uv = uvc
                    fanned += 1
                except ValueError:
                    pass
    nb2 = sum(1 for e in bm.edges if e.is_boundary)
    # 옆구리 틈 위 가장자리: 쪽마다 이음 줄 y 범위의 열린 경계 정점 중 y 조각마다 가장 높은 것 — 막 이음 줄을 여기로 올려 몸 털 밑에서 나오게(틈을 막이 덮음)
    bv_ = np.array([tuple(v.co) for v in {v for e in bm.edges if e.is_boundary for v in e.verts}]) if nb2 else np.zeros((0, 3))
    for key_, s_ in (("L", 1), ("R", -1)):
        sm_ = np.array(marks[key_]["seam"])
        q_ = bv_[(np.sign(bv_[:, 0]) == s_) & (bv_[:, 1] > sm_[:, 1].min() - 0.01) & (bv_[:, 1] < sm_[:, 1].max() + 0.01) & (np.abs(bv_[:, 0]) > 0.03)] if len(bv_) else bv_
        top_ = []
        for a_, b_ in zip(np.linspace(sm_[:, 1].min(), sm_[:, 1].max(), 13)[:-1], np.linspace(sm_[:, 1].min(), sm_[:, 1].max(), 13)[1:]):
            sl_ = q_[(q_[:, 1] >= a_) & (q_[:, 1] < b_)] if len(q_) else q_
            if len(sl_):
                top_.append(sl_[np.argmax(sl_[:, 2])].tolist())
        if len(top_) >= 6:
            marks[key_]["seam_top"] = top_
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_texcoords=True, export_normals=True)
    print(f"[patagium strip] 옆구리 틈 부채 막기 면 {fanned}")
    json.dump(marks, open(os.path.splitext(OUT)[0] + ".json", "w"), indent=1)
    print(f"[patagium strip] 연두 막 면 {gf.sum()} · 판(얇은 면으로 번짐) {plate.sum()} 지움 — 경계 모서리 {nb0} → 틈 붙이기({WELD*1000:.0f} mm) {nb1} → 작은 고리 막기(면 {filled}) {nb2} → {OUT}")
    for k, m in marks.items():
        print(f"[patagium strip] {k}: 이음 줄 {len(m['seam'])} 점 y {m['seam'][0][1]:.3f} → {m['seam'][-1][1]:.3f} · 손목 {np.round(m['wrist'], 3)} · 발목 {np.round(m['ankle'], 3)}")
    sys.exit(0)

# ------------------------------------------------------------------ ①' 닫기(4 판, 12-03 — 리깅 진단 `wolp-membrane-fix` 의 cap.py 방식)
# 떼고 남은 몸에서 떨어진 작은 조각(옛 막 뒤 테, 면 < --minc)을 지우고, 열린 경계 고리 둘레 --ring 겹을 걷어 낸 뒤
# 긴 고리(옆구리 U 자 틈)는 두 입술 다리 놓기(DP 지퍼), 짧은 고리는 holes_fill 로 막는다. 새 면 · 둘레 --smr 겹은 고른다.
# 새 면 UV 는 세 모서리 모두 가까운 입술 정점 하나의 UV(넓이 0) — 이어 glb_cap_fix.py 가 둘레 색에 맞는 UV 조각으로 바꾼다.
if MODE == "close":
    o = load(SRC)
    MINC, RING, SMALL = opt("--minc", 200, int), opt("--ring", 1, int), opt("--small", 12, int)
    SMR, SMI, SMF = opt("--smr", 2, int), opt("--smi", 8, int), opt("--smf", 0.5, float)
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    uvl = bm.loops.layers.uv.active
    nb0 = sum(1 for e in bm.edges if e.is_boundary)
    seen, small = set(), []
    for f0 in bm.faces:
        if f0 in seen:
            continue
        st, c = [f0], []
        seen.add(f0)
        while st:
            x = st.pop(); c.append(x)
            for e in x.edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g); st.append(g)
        if len(c) < MINC:
            small += c
    bmesh.ops.delete(bm, geom=small, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    nb1 = sum(1 for e in bm.edges if e.is_boundary)
    bv = {v for e in bm.edges if e.is_boundary for v in e.verts}
    dele = {f for v in bv for f in v.link_faces}
    fr = set(dele)
    for _ in range(RING - 1):
        fr = {g for f in fr for v in f.verts for g in v.link_faces} - dele
        dele |= fr
    bmesh.ops.delete(bm, geom=list(dele), context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    # 지운 뒤 생긴 작은 떨어진 조각도 지움
    seen, small2 = set(), []
    for f0 in bm.faces:
        if f0 in seen:
            continue
        st, c = [f0], []
        seen.add(f0)
        while st:
            x = st.pop(); c.append(x)
            for e in x.edges:
                for g in e.link_faces:
                    if g not in seen:
                        seen.add(g); st.append(g)
        if len(c) < MINC:
            small2 += c
    bmesh.ops.delete(bm, geom=small2, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")

    def order_loop(comp):
        ad = {}
        for e in comp:
            a, b = e.verts
            ad.setdefault(a, []).append(b); ad.setdefault(b, []).append(a)
        if any(len(x) != 2 for x in ad.values()):
            return None
        s0 = comp[0].verts[0]
        seq, prev, cur = [s0], None, s0
        while True:
            nx = [x for x in ad[cur] if x is not prev]
            if nx[0] is s0:
                break
            prev, cur = cur, nx[0]
            seq.append(cur)
            if len(seq) > len(comp) + 2:
                return None
        return seq

    def bridge_loop(seq):
        n = len(seq)
        bi, bj, bd = 0, 0, -1.0
        for i in range(n):
            for j in range(i + 1, n):
                d = (seq[i].co - seq[j].co).length
                if d > bd:
                    bi, bj, bd = i, j, d
        A = seq[bi:bj + 1]
        Bs = (seq[bj:] + seq[:bi + 1])[::-1]
        m, k_ = len(A), len(Bs)
        INF = 1e18
        cost = [[INF] * k_ for _ in range(m)]
        back = [[None] * k_ for _ in range(m)]
        cost[0][0] = 0.0
        for i in range(m):
            for j in range(k_):
                c = cost[i][j]
                if c >= INF:
                    continue
                if i + 1 < m:
                    w = c + (A[i + 1].co - Bs[j].co).length
                    if w < cost[i + 1][j]:
                        cost[i + 1][j] = w; back[i + 1][j] = (i, j, "a")
                if j + 1 < k_:
                    w = c + (A[i].co - Bs[j + 1].co).length
                    if w < cost[i][j + 1]:
                        cost[i][j + 1] = w; back[i][j + 1] = (i, j, "b")
        out, i, j = [], m - 1, k_ - 1
        while back[i][j] is not None:
            pi, pj, t = back[i][j]
            tri = (A[pi], A[i], Bs[pj]) if t == "a" else (A[pi], Bs[j], Bs[pj])
            i, j = pi, pj
            if len(set(tri)) < 3:
                continue
            try:
                out.append(bm.faces.new(tri))
            except ValueError:
                pass
        return out, m, k_, bd

    new = []
    for it in range(4):
        bnd = [e for e in bm.edges if e.is_boundary]
        if not bnd:
            break
        adj = {}
        for e in bnd:
            for v in e.verts:
                adj.setdefault(v, []).append(e)
        seen = set()
        for e0 in bnd:
            if e0 in seen or not e0.is_valid:
                continue
            comp, st = [], [e0]
            seen.add(e0)
            while st:
                e = st.pop(); comp.append(e)
                for v in e.verts:
                    for g in adj[v]:
                        if g not in seen:
                            seen.add(g); st.append(g)
            seq = order_loop(comp) if len(comp) > SMALL else None
            if seq is not None:
                nf, m_, k2, bd = bridge_loop(seq)
                print(f"[patagium close] 다리 놓기 고리 {len(comp)} — 입술 {m_} · {k2} · 띠 {bd:.3f} m → 세모 {len(nf)}")
            else:
                r = bmesh.ops.holes_fill(bm, edges=comp, sides=0)
                nf = [f for f in bmesh.ops.triangulate(bm, faces=r["faces"])["faces"] if f.is_valid]
                if it == 0 or nf:
                    print(f"[patagium close] 고리 {len(comp)} 막기 → 면 {len(nf)}")
            new += nf
    new = [f for f in new if f.is_valid]
    # 다리 놓은 띠는 세모가 커서(틈 2 ~ 4 cm) 각지게 보였다 — 띠 안 모서리를 --sub 번 나눈다(새 면은 임시 재질 번호로 표시해 나눈 뒤에도 찾는다)
    TAG = 31
    mi0 = new[0].material_index if new else 0
    for f in new:
        f.material_index = TAG
    for _ in range(opt("--sub", 1, int)):
        inner = [e for e in bm.edges if e.link_faces and all(f.material_index == TAG for f in e.link_faces)]
        bmesh.ops.subdivide_edges(bm, edges=inner, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if f.material_index == TAG and len(f.verts) > 3])
    new = [f for f in bm.faces if f.material_index == TAG]
    for f in new:
        f.material_index = mi0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    lip = {v for f in new for v in f.verts}
    rings, allv = [lip], set(lip)
    for _ in range(SMR):
        nx = {w for v in rings[-1] for e in v.link_edges for w in e.verts if w not in allv}
        rings.append(nx); allv |= nx
    for _ in range(SMI):
        for d, rv in enumerate(rings):
            bmesh.ops.smooth_vert(bm, verts=list(rv), factor=SMF * (1.0 - d / (SMR + 1)), use_axis_x=True, use_axis_y=True, use_axis_z=True)
    # UV: 새 면을 쪽 · 앞뒤 --seg 마디로 묶어 마디마다 한 UV(넓이 0) — glb_cap_fix 가 마디째 둘레 털빛 한 조각으로 칠한다
    # (세모마다 따로 칠하면 밑 · 뒤에서 톱니 무늬로 보였다). 진짜 면 UV 에서 3e-5 비켜 glTF 정점이 갈리게.
    SEG = opt("--seg", 1.0, float)
    newset = set(new)
    groups = {}
    for f in new:
        c = f.calc_center_median()
        groups.setdefault((c.x > 0, int(math.floor(c.y / SEG))), []).append(f)
    for gk, fs in groups.items():
        cen = sum((f.calc_center_median() for f in fs), Vector()) / len(fs)
        best, bd = None, 1e9
        for f in fs:
            for l in f.loops:
                for l2 in l.vert.link_loops:
                    if l2.face not in newset:
                        d = (l2.vert.co - cen).length
                        if d < bd:
                            best, bd = l2[uvl].uv.copy(), d
        uv0 = (best.x + 3e-5, best.y + 3e-5) if best is not None else (0.0, 0.0)
        for f in fs:
            for l in f.loops:
                l[uvl].uv = uv0
            f.smooth = True
    nb2 = sum(1 for e in bm.edges if e.is_boundary)
    nm = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_texcoords=True, export_normals=True)
    js = os.path.splitext(SRC)[0] + ".json"
    if os.path.exists(js):
        json.dump(json.load(open(js)), open(os.path.splitext(OUT)[0] + ".json", "w"), indent=1)
    print(f"[patagium close] 열린 경계 {nb0} → 떨어진 조각 면 {len(small)} 지움 {nb1} → 둘레 {RING} 겹 걷음 {len(dele)} 면 · 뒤 조각 {len(small2)} 면 → 새 면 {len(new)} → 열린 경계 {nb2} · 비다양체 {nm} → {OUT}")
    sys.exit(0)

# ------------------------------------------------------------------ ② 붙이기
NU, NV = opt("--nu", 10, int), opt("--nv", 24, int)   # 안밖 10 · 앞뒤 24(리깅 요구서 「볼퍼팅어 쉼 자세」)
THICK = opt("--thick", 0.005, float)
BOW = opt("--bow", 0.20, float)       # 바깥 가장자리 안으로 휨(손목 ↔ 발목 길이 몫)
SPUR = opt("--spur", 0.0, float)    # 손목 바깥 연골 가시(날다람쥐 styliform cartilage) — 막 앞 모서리를 손목 밖으로
ASPUR = opt("--aspur", 0.0, float)  # 발목 쪽 모서리를 바깥으로
SPREAD = opt("--spread", 40.0, float) # 다 편 다리 돌림(리깅 펴기 +40°) — 폭 예상용
SAG = opt("--sag", 0.028, float)      # 가운데 처짐(m)
DROOP = opt("--droop", 0.022, float)  # 바깥 가장자리 가운데가 늘어짐(m) — 느슨히 걸린 판
INSET = opt("--inset", 0.0, float)  # 이음 줄을 옆구리 속으로
marks = json.load(open(opt("--marks")))
body = load(SRC)
rnd = random.Random(5)


def resample(pts, n):
    pts = np.asarray(pts, float)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    t = np.linspace(0, d[-1], n)
    return np.stack([np.interp(t, d, pts[:, k]) for k in range(3)], 1)


def smooth(pts, k=2):
    p = np.asarray(pts, float).copy()
    for _ in range(k):
        q = p.copy()
        q[1:-1] = 0.25 * p[:-2] + 0.5 * p[1:-1] + 0.25 * p[2:]
        p = q
    return p


# --plug D(4 판, 12-03): 막 뿌리를 몸 정점에 용접하지 않고, 닫힌 옆구리 겉면 위 한 줄 곡선(이음 줄을 3 차 곡선으로 맞춰 겉면에 투영 · 고르기 반복)에서
# 겉면 법선 안쪽 D 만큼 묻는다 — 막은 닫힌 껍질로 몸에 꽂힌다(리깅 진단 「용접 대신 꽂기」). 뿌리 정점은 앞 → 뒤 길이로 고르게.
# 손목 · 발목 모서리도 그 자리 겉면에서 안쪽 D/2 로 묻는다.
PLUG = opt("--plug", 0.0, float)
if PLUG:
    from mathutils.bvhtree import BVHTree
    _bmp = bmesh.new()
    _bmp.from_mesh(body.data)
    _bmp.transform(body.matrix_world)
    bmesh.ops.remove_doubles(_bmp, verts=_bmp.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(_bmp, faces=_bmp.faces)
    BVH = BVHTree.FromBMesh(_bmp)


def surf(p):
    loc, n, _, _ = BVH.find_nearest(Vector(tuple(p)))
    return np.array(tuple(loc)), np.array(tuple(n))


def plug_root(seam, s):
    y = seam[:, 1]
    px, pz = np.polyfit(y, seam[:, 0], 3), np.polyfit(y, seam[:, 2], 3)
    ys = np.linspace(y[0], y[-1], 160)
    c = np.stack([np.polyval(px, ys), ys, np.polyval(pz, ys)], 1)
    for _ in range(4):
        c = np.array([surf(q)[0] for q in c])
        c = smooth(c, 25)
    n = np.array([surf(q)[1] for q in c])
    if (n[:, 0] * s).mean() < 0:
        n = -n
    n = smooth(n, 25)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return resample(c - n * PLUG, NV + 1)


def bury(p, depth, s):
    q, n = surf(p)
    if n[0] * s < 0 and n[2] < 0.5:
        n = -n
    return q - n * depth


def side_patch(m, s):
    seam = smooth(m["seam_top"] if ("--seamtop" in argv and "seam_top" in m) else m["seam"], 3)
    Wr, An = np.array(m["wrist"]), np.array(m["ankle"])
    Wr = Wr + np.array([s * SPUR, 0.0, 0.004])   # 손목 연골 가시: 바깥으로 · 살짝 위
    An = An + np.array([s * ASPUR, 0.0, 0.0])
    if PLUG:
        S = plug_root(seam, s)
        Wr, An = bury(Wr, PLUG / 2, s), bury(An, PLUG / 2, s)
    else:
        S = resample(seam, NV + 1)
        S[:, 0] -= s * INSET
    A, G = S[0], S[-1]
    F = np.stack([A + (Wr - A) * u for u in np.linspace(0, 1, NU + 1)])
    K = np.stack([G + (An - G) * u for u in np.linspace(0, 1, NU + 1)])
    vv = np.linspace(0, 1, NV + 1)
    # 바깥 가장자리: 손목 → 발목 3 차 곡선 — 두 끝에서 바로 안으로 휘어 들어가 가운데가 깊게 팬다(콘셉트 · 메인 12-02 「네모난 판」 고침).
    L = np.linalg.norm(An - Wr)
    inward = np.array([-s, 0.0, 0.0])
    P1 = Wr + (An - Wr) * 0.28 + inward * BOW * L * 1.33
    P2 = An + (Wr - An) * 0.28 + inward * BOW * L * 1.33
    O = np.stack([(1 - v) ** 3 * Wr + 3 * (1 - v) ** 2 * v * P1 + 3 * (1 - v) * v * v * P2 + v ** 3 * An for v in vv])
    # 곡선 위 점을 길이로 고르게(격자 칸이 고르게)
    O = resample(O, NV + 1)
    F[0] = S[0]; K[0] = S[-1]
    grid = np.zeros((NU + 1, NV + 1, 3))
    for i, u in enumerate(np.linspace(0, 1, NU + 1)):
        for j, v in enumerate(vv):
            c = (1 - u) * S[j] + u * O[j] + (1 - v) * F[i] + v * K[i] \
                - ((1 - u) * (1 - v) * S[0] + u * (1 - v) * O[0] + (1 - u) * v * S[-1] + u * v * O[-1])
            c[2] -= SAG * math.sin(math.pi * u) * math.sin(math.pi * v) + DROOP * u * u * math.sin(math.pi * v)
            grid[i, j] = c
    return grid


def normals(grid):
    du = np.gradient(grid, axis=0)
    dv = np.gradient(grid, axis=1)
    n = np.cross(du, dv)
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    if n[..., 2].mean() < 0:      # 윗면이 위를 보게
        n = -n
    return n


# ---------- 텍스처(1024², V 아래 절반 윗면 · 위 절반 아랫면) ----------
TW = TH = 1024
TEXDIR = os.path.join(os.path.dirname(OUT), "tex")
yy, xx = np.mgrid[0:TH, 0:TW].astype(np.float32)
U = xx / (TW - 1)                    # 앞 → 뒤
Vh = (yy % (TH // 2)) / (TH // 2 - 1)  # 몸 → 바깥(반쪽 안)
top = yy < TH // 2
nrng = np.random.default_rng(7)


def noise(scale, oct=3):
    out = np.zeros((TH, TW), np.float32)
    amp = 1.0
    for o_ in range(oct):
        k = int(scale * 2 ** o_)
        g = nrng.random((k + 2, k + 2)).astype(np.float32)
        xi, yi = xx / TW * k, yy / TH * k
        x0, y0 = xi.astype(int), yi.astype(int)
        tx, ty = xi - x0, yi - y0
        a = g[y0, x0] * (1 - tx) + g[y0, x0 + 1] * tx
        b = g[y0 + 1, x0] * (1 - tx) + g[y0 + 1, x0 + 1] * tx
        out += amp * (a * (1 - ty) + b * ty)
        amp *= 0.5
    return out / out.max()


n1 = noise(6)
memb_top = np.array([0.70, 0.74, 0.40]) * (0.85 + 0.25 * n1[..., None])
memb_bot = np.array([0.78, 0.80, 0.52]) * (0.88 + 0.2 * n1[..., None])
bc = np.where(top[..., None], memb_top, memb_bot)
# 혈맥: 이음 줄(V 0)에서 바깥으로 갈라지는 잎맥 — 반쪽마다 같은 무늬
vein = np.zeros((TH // 2, TW), np.float32)


def stroke(x, y, ang, length, w, depth):
    steps = int(length)
    for k in range(steps):
        ang += rnd.gauss(0, 0.06)
        x += math.cos(ang); y += math.sin(ang)
        if not (0 <= x < TW and 0 <= y < TH // 2):
            return
        ww = max(1.0, w * (1 - k / steps))
        r = int(math.ceil(ww))
        xi, yi = int(x), int(y)
        y0_, y1_, x0_, x1_ = max(0, yi - r), min(TH // 2, yi + r + 1), max(0, xi - r), min(TW, xi + r + 1)
        gy, gx = np.mgrid[y0_:y1_, x0_:x1_]
        dd = np.hypot(gx - x, gy - y)
        vein[y0_:y1_, x0_:x1_] = np.maximum(vein[y0_:y1_, x0_:x1_], np.clip(ww - dd + 0.5, 0, 1))
        if depth < 2 and k > 10 and rnd.random() < 0.035:
            stroke(x, y, ang + rnd.choice((-1, 1)) * rnd.uniform(0.5, 0.9), (steps - k) * rnd.uniform(0.4, 0.7), ww * 0.7, depth + 1)


for vi in np.linspace(0.06, 0.94, 8):
    base = (vi - 0.5) * 0.9          # 앞 혈맥은 앞으로, 뒤 혈맥은 뒤로 퍼짐
    stroke(vi * TW + rnd.uniform(-20, 20), 2.0, math.pi / 2 - base * 0.9, TH // 2 * rnd.uniform(0.85, 1.05), 5.0, 0)
vein_full = np.vstack([vein, vein])
glowc = np.array([0.80, 1.0, 0.62])
halo = np.clip(vein_full * 1.0, 0, 1)
bc = bc * (1 - halo[..., None]) + glowc[None, None] * halo[..., None]
# 털빛 가장자리: 윗면 바깥(V > 0.88) · 앞(U < 0.05) · 뒤(U > 0.95), 아랫면은 바깥 가는 띠(V > 0.95)
fur = np.array([0.66, 0.38, 0.19]) * (0.75 + 0.35 * noise(40, 2)[..., None])
edge_top = np.clip((Vh - 0.93) / 0.04, 0, 1)
edge_top = np.maximum(edge_top, np.clip((0.035 - U) / 0.025, 0, 1) * np.clip(Vh / 0.2, 0, 1))
edge_top = np.maximum(edge_top, np.clip((U - 0.965) / 0.025, 0, 1) * np.clip(Vh / 0.2, 0, 1))
edge_bot = np.clip((Vh - 0.94) / 0.04, 0, 1)
ef = np.where(top, edge_top, edge_bot)
ef = np.clip(ef + (noise(60, 1) - 0.5) * 0.5 * (ef > 0.02), 0, 1)
bc = bc * (1 - ef[..., None]) + fur * ef[..., None]
bc = np.clip(bc, 0, 1)
hgt = vein_full * 0.6 + (noise(30, 2) - 0.5) * 0.15 + ef * noise(80, 1) * 0.4
dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 2.0
dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 2.0
nrm = np.stack([-dx, -dy, np.ones_like(hgt)], -1)
nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
rm = np.stack([np.ones_like(hgt), 0.62 + 0.3 * ef, np.zeros_like(hgt)], -1)


def save_img(name, arr, non_color):
    os.makedirs(TEXDIR, exist_ok=True)
    img = bpy.data.images.new(name, TW, TH, alpha=False)
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    px = np.ones((TH, TW, 4), np.float32)
    px[..., :3] = arr                        # 행 0 = V 0(블렌더 그림은 아래 줄부터)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = os.path.join(TEXDIR, name + ".png")
    img.file_format = "PNG"
    img.save()
    return img


img_bc = save_img("T_Wolpertinger_Membrane_BC", bc, False)
img_n = save_img("T_Wolpertinger_Membrane_N", nrm * 0.5 + 0.5, True)
img_rm = save_img("T_Wolpertinger_Membrane_RM", rm, True)
mat = bpy.data.materials.new("WolpertingerMembrane")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
nbc, nn, nrmn = (nt.nodes.new("ShaderNodeTexImage") for _ in range(3))
nbc.image, nn.image, nrmn.image = img_bc, img_n, img_rm
sep = nt.nodes.new("ShaderNodeSeparateColor")
nmap = nt.nodes.new("ShaderNodeNormalMap")
nt.links.new(nbc.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(nrmn.outputs["Color"], sep.inputs["Color"])
nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
nt.links.new(nn.outputs["Color"], nmap.inputs["Color"])
nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

# ---------- 막 메시(좌 · 우) ----------
BP = np.array([tuple(body.matrix_world @ v.co) for v in body.data.vertices])
weld = []


def body_near(p, used):
    """p 에 가장 가까운 몸 정점 자리(앞서 쓴 자리는 건너뜀 — 이음 줄 정점이 한 자리에 겹치지 않게)."""
    d = np.linalg.norm(BP - p, axis=1)
    for k in np.argsort(d)[:40]:
        key_ = tuple(np.round(BP[k], 6))
        if key_ not in used:
            used.add(key_)
            return BP[k].copy()
    return BP[np.argmin(d)].copy()


pieces = []
grids = []
stats = {}
for key, s in (("L", 1), ("R", -1)):
    grid = side_patch(marks[key], s)
    grids.append(grid)
    nrmg = normals(grid)
    topg = grid + nrmg * THICK / 2
    botg = grid - nrmg * THICK / 2
    used = set()
    for j in range(NV + 1):
        q = grid[0, j].copy() if PLUG else body_near(grid[0, j], used)
        topg[0, j] = botg[0, j] = q
        weld.append(q)
    for j in (0, NV):
        q = grid[NU, j].copy() if PLUG else body_near(grid[NU, j], used)
        topg[NU, j] = botg[NU, j] = q
        weld.append(q)
    me = bpy.data.meshes.new(f"Membrane{key}")
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    vt = [[bm.verts.new(topg[i, j]) for j in range(NV + 1)] for i in range(NU + 1)]
    vb = [[bm.verts.new(botg[i, j]) for j in range(NV + 1)] for i in range(NU + 1)]

    def uvt(i, j, bottom):
        u_, v_ = j / NV, i / NU
        return (0.01 + 0.98 * u_, (0.51 if bottom else 0.01) + 0.48 * v_)

    def quad(vs, uvs):
        f = bm.faces.new(vs)
        for l, uv in zip(f.loops, uvs):
            l[uvl].uv = uv
        return f
    for i in range(NU):
        for j in range(NV):
            ids = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            quad([vt[a][b] for a, b in ids], [uvt(a, b, False) for a, b in ids])
            quad([vb[a][b] for a, b in ids[::-1]], [uvt(a, b, True) for a, b in ids[::-1]])
    # 가장자리 띠: 앞(j=0) · 뒤(j=NV) · 바깥(i=NU) — 윗면 가장자리 털빛 UV
    for i in range(NU):
        for j in (0, NV):
            uvs_ = [uvt(i, j, False), uvt(i + 1, j, False), uvt(i + 1, j, False), uvt(i, j, False)]
            vs_ = [vt[i][j], vt[i + 1][j], vb[i + 1][j], vb[i][j]]
            quad(vs_ if j == NV else vs_[::-1], uvs_ if j == NV else uvs_[::-1])
    for j in range(NV):
        vs_ = [vt[NU][j], vt[NU][j + 1], vb[NU][j + 1], vb[NU][j]]
        uvs_ = [uvt(NU, j, False), uvt(NU, j + 1, False), uvt(NU, j + 1, False), uvt(NU, j, False)]
        quad(vs_[::-1], uvs_[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(f"Membrane{key}", me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    pieces.append(ob)
    # 막 폭: 몸통 반폭 밖으로 나온 가로 폭(앞 · 뒷다리 사이 가운데 세로 줄 — 바깥 끝 |x|)
    mid = grid[:, NV // 2]
    # UV 늘어남: 윗면 칸의 3D 가로 · 세로 길이 비 ÷ UV 비
    du = np.linalg.norm(np.diff(grid, axis=0), axis=-1).mean()
    dv = np.linalg.norm(np.diff(grid, axis=1), axis=-1).mean()
    piv_x = s * 0.6 * 0.074
    piv_z = float(np.mean([q[2] for q in marks[key]["seam"]]))
    outer = grid[-1]
    th = math.radians(SPREAD)
    ox = []
    for j_, q in enumerate(outer):
        dx_, dz_ = q[0] - piv_x, q[2] - piv_z
        # 앞에서 본 회전: 아래로 처진 다리를 바깥 · 위로(앞 · 뒤 같은 각)
        r_ = math.hypot(dx_, dz_); ang0 = math.atan2(dz_, dx_ * s)
        ox.append(abs(piv_x + s * r_ * math.cos(ang0 + th)))
    spread_mid = float(ox[NV // 2])
    # 리깅 걷어 올림용: 뿌리 줄 정점 간격 고르기(표준편차 ÷ 평균) · 뿌리 → 바깥 줄이 곧은 정도(줄마다 현에서 가장 먼 거리)
    rsp = np.linalg.norm(np.diff(grid[0], axis=0), axis=1)
    dev = []
    for j_ in range(NV + 1):
        a_, b_ = grid[0, j_], grid[NU, j_]
        ch = (b_ - a_) / max(np.linalg.norm(b_ - a_), 1e-9)
        r_ = grid[:, j_] - a_
        dev.append(np.linalg.norm(r_ - np.outer(r_ @ ch, ch), axis=1).max())
    stats[key] = dict(spread_mid_x=spread_mid, outer_mid_x=float(abs(mid[-1, 0])), len_front_back=float(np.linalg.norm(grid[0, -1] - grid[0, 0])),
                      cell_u=du, cell_v=dv, uv_stretch=float((du / (0.48 / NU)) / (dv / (0.98 / NV))),
                      root_cv=float(rsp.std() / rsp.mean()), root_mm=float(rsp.mean() * 1000), row_dev_mm=float(max(dev) * 1000),
                      row_dev_mean_mm=float(np.mean(dev) * 1000), row_len_mm=float(np.mean([np.linalg.norm(grid[NU, j_] - grid[0, j_]) for j_ in range(NV + 1)]) * 1000))

# 막을 뚫는 몸 조각 지우기(--shards): 막 안쪽(가장자리에서 1.5 cm 넘게 떨어진) 겉면 2 cm 안의 몸 면은 옛 막 테가 남은 가는 조각이다 —
# 막을 뚫고 나와 뒤 보기에서 어두운 줄 · 찢긴 자국으로 보였다(메인 12-02 3 판). 지운 뒤 열린 경계는 14 mm 안에서 붙인다.
nshard = 0
if "--shards" in argv:
    from mathutils.bvhtree import BVHTree
    mv, mf, edge_pts = [], [], []
    for ob in pieces:
        off = len(mv)
        mv += [tuple(ob.matrix_world @ v.co) for v in ob.data.vertices]
        mf += [tuple(off + i for i in p.vertices) for p in ob.data.polygons]
    for g_ in grids:
        for i in range(NU + 1):
            edge_pts += [g_[i, 0], g_[i, NV]]
        for j in range(NV + 1):
            edge_pts += [g_[0, j], g_[NU, j]]
    mb = BVHTree.FromPolygons(mv, mf)
    ek = KDTree(len(edge_pts))
    for k, q in enumerate(edge_pts):
        ek.insert(Vector(q), k)
    ek.balance()
    bmb = bmesh.new()
    bmb.from_mesh(body.data)
    bmesh.ops.remove_doubles(bmb, verts=bmb.verts, dist=1e-6)   # glTF 에서 UV 이음마다 갈라진 정점을 먼저 합쳐야 진짜 열린 경계만 남는다
    nb_pre = sum(1 for e in bmb.edges if e.is_boundary)
    kill = []
    for f in bmb.faces:
        c = f.calc_center_median()
        loc, nrm_, fi, d = mb.find_nearest(c, 0.02)
        if loc is None:
            continue
        if ek.find(loc)[2] > 0.015:
            kill.append(f)
    nshard = len(kill)
    bmesh.ops.delete(bmb, geom=kill, context="FACES")
    bmesh.ops.delete(bmb, geom=[v for v in bmb.verts if not v.link_faces], context="VERTS")
    for _ in range(2):
        bv = list({v for e in bmb.edges if e.is_boundary for v in e.verts})
        bmesh.ops.remove_doubles(bmb, verts=bv, dist=0.014)
    bmb.to_mesh(body.data)
    bmb.free()
    print(f"[patagium build] 막을 뚫는 몸 조각 {nshard} 면 지움 · 몸 열린 경계 {nb_pre} → {sum(1 for e in body.data.edges if False)}")
bpy.ops.object.select_all(action="DESELECT")
for ob in pieces:
    ob.select_set(True)
body.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
# 용접: 이음 줄 · 손목 · 발목 자리에 겹친 정점(막 두 겹 + 몸)을 하나로 — 막과 몸이 같은 정점을 써 같은 뼈 무게를 받는다(리깅 12-02)
bm = bmesh.new()
bm.from_mesh(body.data)
kdw = KDTree(len(weld))
for k, q in enumerate(weld):
    kdw.insert(Vector(q), k)
kdw.balance()
wv = [v for v in bm.verts if kdw.find(v.co)[2] < 1e-6]
nb_before = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=wv, dist=1e-6)
bm.to_mesh(body.data)
bm.free()
print(f"[patagium build] 용접 자리 {len(weld)} · 겹친 정점 {len(wv)} → 하나로 {nb_before - len(body.data.vertices)} 줄임")
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(OUT)[0] + ".blend")
P = np.array([tuple(v.co) for v in body.data.vertices])
for k, st in stats.items():
    BL, HW = 0.60, 0.074
    print(f"[patagium build] {k}: 막 폭(몸통 반폭 {HW*100:.1f} cm 밖, 몸 길이 {BL*100:.0f} cm 몫) 쉼 {(st['outer_mid_x']-HW)*100:.1f} cm({(st['outer_mid_x']-HW)/BL*100:.0f} %) · "
          f"다 편 예상(+{SPREAD:.0f}°) {(st['spread_mid_x']-HW)*100:.1f} cm({(st['spread_mid_x']-HW)/BL*100:.0f} %)")
    print(f"[patagium build] {k}: 격자 {NU} × {NV} · 바깥 가장자리 가운데 |x| {st['outer_mid_x']*100:.1f} cm · 이음 줄 길이 {st['len_front_back']*100:.1f} cm · "
          f"칸 {st['cell_u']*1000:.1f} × {st['cell_v']*1000:.1f} mm · UV 늘어남(가로 ÷ 세로) {st['uv_stretch']:.2f}")
    print(f"[patagium build] {k}: 뿌리 줄 {NV + 1} 점 앞 → 뒤 간격 {st['root_mm']:.1f} mm(고르기 표준편차 {st['root_cv']*100:.1f} %) · "
          f"뿌리 → 바깥 줄 {NV + 1} 개 길이 {st['row_len_mm']:.0f} mm, 현에서 벗어남 평균 {st['row_dev_mean_mm']:.1f} · 최대 {st['row_dev_mm']:.1f} mm(처짐 몫)")
print(f"[patagium build] 정점 {len(P)} · 면 {len(body.data.polygons)} · 슬롯 {[m.name for m in body.data.materials]} → {OUT}")

"""볼퍼팅어 비막(날다람쥐 활공 막)을 블렌더로 따로 만든다 — Tripo 몸의 좁은 막 띠를 떼고 좌 · 우 새 판을 붙인다(2026-12-02 메인).

    B="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
    # ① 떼기: 몸의 옛 막(옆구리 띠의 연두 혈맥 면 + 그 판 두께 6 mm 안 면)을 몸 겉면 속으로 눌러 숨긴다 → body_strip.glb (+ 랜드마크 json)
    $B -b --factory-startup -P art/tools/blender_patagium.py -- strip <SM_Wolpertinger.glb> <body_strip.glb>
    # ①' 닫기(4 판): 떨어진 몸 조각을 지우고 옆구리 U 자 틈을 두 입술 다리 놓기로 막는다 → body_closed.glb (+ json 그대로) → glb_cap_fix.py --medoid --mirror-x 로 새 면 UV(좌우 같은 빛)
    $B -b --factory-startup -P art/tools/blender_patagium.py -- close <body_strip.glb> <body_closed.glb> [--minc 200] [--ring 1] [--sub 1] [--seg 1.0]
    # ② 붙이기: 좌 · 우 막 판(격자 --nu × --nv, 두께 --thick)을 만들어 몸과 한 파일로 → SM_Wolpertinger_b.glb (+ .blend)
    $B -b --factory-startup -P art/tools/blender_patagium.py -- build <body_strip.glb> <out.glb> --marks <body_strip.json> [--nu 10] [--nv 24] [--thick 0.005] [--spur 0] [--aspur 0] [--bow 0.20] [--sag 0.028] [--droop 0.022] [--seamtop] [--plug 0.006] [--rear-match 8]
    # 4 판(12-03): strip --thin 0.012 --bandtop 0.75 --weld 0.014 → close → glb_cap_fix.py --medoid --mirror-x → build --seamtop --plug 0.006
    #   --plug: 막 뿌리를 몸 정점에 용접하지 않고 닫힌 옆구리 겉면 위 한 줄 곡선에서 안쪽으로 묻는다(막은 닫힌 껍질, 몸 · 막 공유 정점 0).
    # ①'' 다리 정강이 다시 만들기(5 판): 네 다리 축 둘레를 지우고 원본(막 전) 겉면에 붙인 관(--nr 고리 × --ns 각)으로 다시 잇는다.
    #   못 닿는 각도(옛 막과 붙었던 안쪽)는 둘레 반지름을 이어 채우고, 관 아래 발목 · 손목 정점이 원본에서 뜬 것은 원본 겉면으로 되돌린다.
    #   다리마다 한 섬으로 등각 펼침 · 원본 텍스처를 옮겨 그림(직접 → 가장자리 거울 → 다리 평면 거울 → 돌림 → 번짐) → <out>_tex/
    $B -b --factory-startup -P art/tools/blender_patagium.py -- legs <body_closed.glb> <body_legs.glb> --ref <SM_Wolpertinger_b_before_membrane.glb> [--ns 16] [--nr 14] [--rdel 0.030] [--zlo 0.026] [--zhi-hind 0.12] [--zhi-front 0.10] [--rough-min 0.48] [--snap-tol 0.001]
    # 5 판(12-03): 4 판 body_closed → legs → glb_cap_fix.py --medoid --mirror-x → (json 복사) → build --seamtop --plug 0.006
    # 6 판(12-03): … → glb_cap_fix.py → (json 복사) → blender_patagium_fur.py(왼 사타구니 살 채우기 · 새 다리 면 바깥 털 빛) → build --seamtop --plug 0.006 --rear-match 8
    # 7 판(12-03): 6 판과 같은 차례 · 같은 옵션 — blender_patagium_fur.py 가 왼 사타구니 빠진 살만 채우고(원본 겉면은 그대로) 다리 뿌리 면을 법선 갈래(바깥 털 / 크림)로 그린다
    #   legs 는 json 에 "_legs"(다리 축 c0 · d · 길이 · UV 섬 자리)를 적어 blender_patagium_fur.py 가 읽는다.
    #   --rear-match N: 좌우 막의 뒤 뿌리 끝(사타구니 G)이 5 mm 넘게 다르면 몸 쪽으로 더 들어간 쪽의 뒤 뿌리 모서리(가로 N 칸 · 뒤 8 줄)를 반대쪽 거울로 맞추고,
    #   좌우 모두 뒤 가장자리 3 줄에서 몸 겉면을 스치는 점(−4 ~ +6 mm)을 4 mm 묻는다.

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

# ------------------------------------------------------------------ ①'' 다리 다시 씌우기(5 판, 12-03 — 메인 결정 A)
# 떼기(strip)가 옛 막과 붙은 정강이 안쪽 겉면까지 지우고, 닫기(close)가 그 틈을 지퍼로 막아 왼 뒷다리는 철사 · 오른 뒷다리는 판이 되었다.
# 다리마다(앞 · 뒤 × 좌 · 우) 원본(--ref, 막 손대기 전 메시) 단면 중심을 이은 축을 따라 --ns 각 × --nr 고리 관을 새로 깐다.
# 고리 정점은 축에서 바깥으로 쏜 광선이 원본 다리 겉면(면 법선이 광선 쪽 · 연두 막 빛 아님 · 반지름 4 ~ 24 mm)에 닿으면 그 자리(원본 윤곽 그대로),
# 못 닿으면(옛 막과 붙었던 안쪽) 둘레 살아 있는 각도의 반지름을 이어 채운다. 지금 몸에서 축 둘레 --rdel 안 · 관 구간의 면을 지우고,
# 관 아래 · 위 고리를 남은 몸 경계 고리에 DP 로 잇는다. UV: 네 모서리가 모두 원본 겉면 위인 관 면은 가장 가까운 원본 면의 3D → UV 아핀으로(원본 털빛 그대로),
# 채운 면 · 잇는 면은 다리마다 한 묶음 넓이 0 UV(→ glb_cap_fix --medoid 가 둘레 털빛으로).
if MODE == "legs":
    from mathutils.bvhtree import BVHTree
    REF = opt("--ref")
    NS, NR = opt("--ns", 16, int), opt("--nr", 14, int)
    RDEL = opt("--rdel", 0.030, float)
    ZLO = opt("--zlo", 0.026, float)
    ZHI_H, ZHI_F = opt("--zhi-hind", 0.12, float), opt("--zhi-front", 0.10, float)
    ROUGH_MIN = opt("--rough-min", 0.48, float)   # 원본 RM 의 G(거칠기)가 이보다 낮으면 옛 막(반들)으로 보고 안 옮김 — 다리 털 5 % 값 0.56 · 막 띠 95 % 값 0.44(12-03 잼)
    marks_ = json.load(open(os.path.splitext(SRC)[0] + ".json"))
    # 원본: BVH · UV · 연두 막 빛 면
    ro = load(REF)
    gm = green_faces(ro)
    rbm = bmesh.new()
    rbm.from_mesh(ro.data)
    rbm.transform(ro.matrix_world)
    rbm.faces.ensure_lookup_table()
    ruvl = rbm.loops.layers.uv.active
    RBVH = BVHTree.FromBMesh(rbm)
    rdens = []
    for f in rbm.faces:
        if len(f.loops) != 3:
            continue
        u_ = [l[ruvl].uv for l in f.loops]
        auv = abs((u_[1].x - u_[0].x) * (u_[2].y - u_[0].y) - (u_[2].x - u_[0].x) * (u_[1].y - u_[0].y)) / 2
        a3 = f.calc_area()
        if a3 > 1e-9 and auv > 1e-12:
            rdens.append(math.sqrt(auv / a3))
    RD = float(np.median(rdens))
    rtris = [[np.array(v.co) for v in f.verts] for f in rbm.faces if len(f.verts) == 3 and not gm[f.index]]
    # 옛 막 빛 면을 뺀 원본 겉면 — 발목 둘레 정점 되돌리기용
    RBVH_NG = BVHTree.FromPolygons([tuple(v.co) for v in rbm.verts],
                                   [[v.index for v in f.verts] for f in rbm.faces if not gm[f.index]])
    SNAP_TOL = opt("--snap-tol", 0.001, float)

    def slice_center(z, near_xy):
        segs = []
        for a, b, c in rtris:
            pts = []
            for p, q in ((a, b), (b, c), (c, a)):
                if (p[2] - z) * (q[2] - z) < 0:
                    t = (z - p[2]) / (q[2] - p[2]); pts.append(p + (q - p) * t)
            if len(pts) == 2:
                m_ = (pts[0] + pts[1]) / 2
                if np.hypot(m_[0] - near_xy[0], m_[1] - near_xy[1]) < 0.022:
                    segs.append(m_)
        return np.mean(segs, 0) if segs else None

    LEGS = []
    fits = {}
    for key_, s in (("L", 1), ("R", -1)):
        for kind, mk in (("hind", "ankle"), ("front", "wrist")):
            a0 = np.array(marks_[key_][mk])
            near = a0[:2] - np.array([s * 0.004, 0.0])
            cs = []
            for z in (0.024, 0.030, 0.036, 0.042, 0.048):
                c_ = slice_center(z, near)
                if c_ is not None:
                    cs.append(c_); near = c_[:2]
            cs = np.array(cs)
            fits[(kind, key_)] = (np.polyfit(cs[:, 2], cs[:, 0], 1), np.polyfit(cs[:, 2], cs[:, 1], 1))
    # 원본은 좌우 대칭(단면 반지름이 같다) — 축도 좌우 평균을 거울로 맞춰 한쪽 단면 잡음이 기울기를 흔들지 않게
    for kind, zhi in (("hind", ZHI_H), ("front", ZHI_F)):
        (pxL, pyL), (pxR, pyR) = fits[(kind, "L")], fits[(kind, "R")]
        pxm, pym = (pxL - pxR) / 2, (pyL + pyR) / 2
        for key_, s in (("L", 1), ("R", -1)):
            px, py = pxm * s, pym
            LEGS.append(dict(name=f"{kind}.{key_}", s=s, px=px, py=py, zlo=ZLO, zhi=zhi))
            print(f"[patagium legs] {kind}.{key_}: 축 x = {px[0]:+.2f} z {px[1]:+.3f}, y = {py[0]:+.2f} z {py[1]:+.3f} · 구간 z {ZLO:.3f} ~ {zhi:.3f} "
                  f"(좌우 따로 맞춘 기울기 {fits[(kind, 'L')][0][0]:+.2f} · {fits[(kind, 'R')][0][0]:+.2f})")

    o = load(SRC)
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    uvl = bm.loops.layers.uv.active
    mi0 = next(iter(bm.faces)).material_index

    def axis_pt(L_, z):
        return np.array([np.polyval(L_["px"], z), np.polyval(L_["py"], z), z])

    stats_ = {}
    LEGDATA = []
    for L_ in LEGS:
        c0, c1 = axis_pt(L_, L_["zlo"]), axis_pt(L_, L_["zhi"])
        d = (c1 - c0) / np.linalg.norm(c1 - c0)
        Lax = np.linalg.norm(c1 - c0)
        u = np.cross(d, [0.0, 0.0, 1.0]); u /= np.linalg.norm(u)
        v = np.cross(d, u)
        # 1) 지움: 축 구간 안 · 반지름 RDEL 안 몸 면
        kill = []
        for f in bm.faces:
            q = np.array(f.calc_center_median())
            t = (q - c0) @ d
            if 0.0 < t < Lax:
                rr = np.linalg.norm((q - c0) - t * d)
                if rr < RDEL:
                    kill.append(f)
        # 관 아래 끝 바로 밑(발목)에서 닫기가 만든 원본 밖 면(원본 겉면에서 2.5 mm 넘게 뜬 것)도 지운다 — 오른 발목 지느러미
        ks = set(kill)
        for f in bm.faces:
            if f in ks:
                continue
            q = np.array(f.calc_center_median())
            t = (q - c0) @ d
            if -0.012 < t <= 0.0 and np.linalg.norm((q - c0) - t * d) < RDEL:
                if RBVH.find_nearest(Vector(tuple(q)))[3] > 0.0025:
                    kill.append(f); ks.add(f)
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS")

        # 구멍 둘레 손질: 나비넥타이 정점(경계 변 3 개 이상) · 경계 변 2 개 이상인 매달린 면을 지워 단순 고리로
        def in_zone(p):
            p = np.array(p); t = (p - c0) @ d
            return -0.02 < t < Lax + 0.03 and np.linalg.norm((p - c0) - t * d) < RDEL + 0.02
        for _ in range(10):
            bad = set()
            for x in bm.verts:
                nb_ = sum(1 for e in x.link_edges if e.is_boundary)
                if nb_ > 2 and in_zone(x.co):
                    bad.update(x.link_faces)
            for f in bm.faces:
                if sum(1 for e in f.edges if e.is_boundary) >= 2 and in_zone(f.calc_center_median()):
                    bad.add(f)
            if not bad:
                break
            kill += list(bad)
            bmesh.ops.delete(bm, geom=list(bad), context="FACES")
            bmesh.ops.delete(bm, geom=[x for x in bm.verts if not x.link_faces], context="VERTS")
        # 1b) 관 아래(발목 · 손목) 남은 몸 정점 중 원본 겉면에서 --snap-tol 넘게 뜬 것을 원본 겉면(옛 막 빛 면 뺌)으로 되돌린다 —
        # 4 판 close 가 띠 둘레를 고르며 민 원본 정점(오른 발목 앞 안쪽 4 ~ 7 mm)이라, 겉선을 원본에 맞춘다
        nsnap, dsnap = 0, 0.0
        for x in bm.verts:
            p = np.array(x.co); t = (p - c0) @ d
            if -0.03 < t < 0.006 and np.linalg.norm((p - c0) - t * d) < RDEL:
                loc_, n_, fi_, dist_ = RBVH_NG.find_nearest(x.co)
                if loc_ is not None and dist_ > SNAP_TOL:
                    x.co = loc_; nsnap += 1; dsnap = max(dsnap, dist_)
        print(f"[patagium legs] {L_['name']}: 관 아래 원본 겉면으로 되돌린 정점 {nsnap}(가장 뜬 {dsnap * 1000:.1f} mm)")
        # 2) 관 고리: 원본 겉면에 붙이기 / 못 닿으면 채우기
        ts = np.linspace(0.004, Lax - 0.004, NR)
        ang = np.linspace(0, 2 * math.pi, NS, endpoint=False)
        dirs = [math.cos(a_) * u + math.sin(a_) * v for a_ in ang]
        Rr = np.zeros((NR, NS)); ok = np.zeros((NR, NS), bool)
        for i, t in enumerate(ts):
            c = c0 + t * d
            for k, dk in enumerate(dirs):
                hit = RBVH.ray_cast(Vector(tuple(c)), Vector(tuple(dk)), 0.026)
                if hit[0] is None:
                    continue
                loc, n, fi, dist = hit
                if 0.004 <= dist <= 0.024 and np.dot(np.array(tuple(n)), dk) > 0.3 and not gm[fi]:
                    Rr[i, k] = dist; ok[i, k] = True
        print(f"[patagium legs] {L_['name']}: 고리별 원본 겉면 붙은 각도 수 {ok.sum(1).tolist()} · 반지름(mm, 붙은 곳 가운데) {[round(float(np.median(Rr[i][ok[i]])) * 1000, 1) if ok[i].any() else 0 for i in range(NR)]}")
        for i in range(NR):
            if ok[i].sum() < 3:
                continue
            idx = np.where(ok[i])[0]
            for k in range(NS):
                if ok[i, k]:
                    continue
                # 원형으로 가장 가까운 앞 · 뒤 살아 있는 각도 사이를 선형으로
                prv = max((j for j in idx if j < k), default=idx[-1] - NS)
                nxt = min((j for j in idx if j > k), default=idx[0] + NS)
                w_ = (k - prv) / (nxt - prv)
                Rr[i, k] = (1 - w_) * Rr[i, prv % NS] + w_ * Rr[i, nxt % NS]
        for i in range(NR):   # 살아 있는 각도가 모자란 고리는 이웃 고리
            if ok[i].sum() < 3:
                j = min((j for j in range(NR) if ok[j].sum() >= 3), key=lambda j: abs(j - i))
                Rr[i] = Rr[j]
        # 채운 자리만 고리 방향으로 조금 고름(살아 있는 자리는 원본 그대로)
        for _ in range(3):
            R2 = Rr.copy()
            for i in range(1, NR - 1):
                for k in range(NS):
                    if not ok[i, k]:
                        R2[i, k] = 0.25 * Rr[i - 1, k] + 0.5 * Rr[i, k] + 0.25 * Rr[i + 1, k]
            Rr = R2
        ring = []
        for i, t in enumerate(ts):
            c = c0 + t * d
            ring.append([bm.verts.new(tuple(c + Rr[i, k] * dirs[k])) for k in range(NS)])
        tube, fillf = [], []
        tube_q = [[None] * NS for _ in range(NR - 1)]
        for i in range(NR - 1):
            for k in range(NS):
                k2 = (k + 1) % NS
                f = bm.faces.new((ring[i][k], ring[i][k2], ring[i + 1][k2], ring[i + 1][k]))
                f.material_index = mi0; f.smooth = True
                tube_q[i][k] = f
                (tube if (ok[i, k] and ok[i, k2] and ok[i + 1, k] and ok[i + 1, k2]) else fillf).append(f)
        # 3) 관 끝 고리 ↔ 남은 몸 경계 고리(DP)
        bnd = [e for e in bm.edges if e.is_boundary]
        adj_ = {}
        for e in bnd:
            for x in e.verts:
                adj_.setdefault(x, []).append(e)
        loops_, seen_ = [], set()
        ringset = {x for r_ in ring for x in r_}
        for e0 in bnd:
            if e0 in seen_ or any(x in ringset for x in e0.verts):
                continue
            comp, st = [], [e0]; seen_.add(e0)
            while st:
                e = st.pop(); comp.append(e)
                for x in e.verts:
                    for g in adj_[x]:
                        if g not in seen_:
                            seen_.add(g); st.append(g)
            loops_.append(comp)

        def ordered(comp):
            ad = {}
            for e in comp:
                a_, b_ = e.verts
                ad.setdefault(a_, []).append(b_); ad.setdefault(b_, []).append(a_)
            if any(len(x) != 2 for x in ad.values()):
                return None
            s0 = comp[0].verts[0]; seq, prev, cur = [s0], None, s0
            while True:
                nx = [x for x in ad[cur] if x is not prev]
                if nx[0] is s0:
                    return seq
                prev, cur = cur, nx[0]; seq.append(cur)
                if len(seq) > len(comp) + 2:
                    return None

        def bridge_rings(A, B):
            # A, B: 닫힌 고리. B 를 A[0] 에 가장 가까운 점부터 · A 와 같은 돌림으로 맞춘 뒤 DP 지퍼
            j0 = min(range(len(B)), key=lambda j: (B[j].co - A[0].co).length)
            B = B[j0:] + B[:j0]
            fw = (B[1].co - A[1].co).length + (B[2 % len(B)].co - A[2].co).length
            bw = (B[-1].co - A[1].co).length + (B[-2].co - A[2].co).length
            if bw < fw:
                B = [B[0]] + B[1:][::-1]
            A2, B2 = A + [A[0]], B + [B[0]]
            m_, k_ = len(A2), len(B2)
            INF = 1e18
            cost = [[INF] * k_ for _ in range(m_)]; back = [[None] * k_ for _ in range(m_)]
            cost[0][0] = 0.0
            for i in range(m_):
                for j in range(k_):
                    c_ = cost[i][j]
                    if c_ >= INF:
                        continue
                    if i + 1 < m_:
                        w = c_ + (A2[i + 1].co - B2[j].co).length
                        if w < cost[i + 1][j]:
                            cost[i + 1][j] = w; back[i + 1][j] = (i, j, "a")
                    if j + 1 < k_:
                        w = c_ + (A2[i].co - B2[j + 1].co).length
                        if w < cost[i][j + 1]:
                            cost[i][j + 1] = w; back[i][j + 1] = (i, j, "b")
            out, i, j = [], m_ - 1, k_ - 1
            while back[i][j] is not None:
                pi, pj, t_ = back[i][j]
                tri = (A2[pi], A2[i], B2[pj]) if t_ == "a" else (A2[pi], B2[j], B2[pj])
                i, j = pi, pj
                if len(set(tri)) == 3:
                    try:
                        out.append(bm.faces.new(tri))
                    except ValueError:
                        pass
            return out

        joins = []
        info = []
        ends_ = []
        for end, rg in (("아래", ring[0]), ("위", ring[-1])):
            cen = np.mean([np.array(x.co) for x in rg], 0)
            best = None
            for comp in loops_:
                seq = ordered(comp)
                if seq is None:
                    continue
                cc = np.mean([np.array(x.co) for x in seq], 0)
                dd = np.linalg.norm(cc - cen)
                if best is None or dd < best[0]:
                    best = (dd, seq, comp)
            if best is None or best[0] > 0.03:
                info.append(f"{end} 고리 못 찾음"); continue
            loops_.remove(best[2])
            ends_.append((end, rg, best[1]))

        # 끝 MB 고리는 몸 경계 쪽으로 서서히 벌려(같은 각도의 경계 점을 향해) 관이 몸에 턱 없이 녹아들게,
        # 원본 겉면 위였던 정점은 다시 가장 가까운 원본 겉면으로
        MB = 3
        def polar(p):
            w_ = np.array(p) - c0; t_ = w_ @ d; r_ = w_ - t_ * d
            return math.atan2(r_ @ v, r_ @ u), t_
        nsnap2 = 0
        for end, rg, seq in ends_:
            top = end == "위"
            if not top:
                # 아래(발목 · 손목) 경계 정점도 원본 겉면에서 뜬 것은 되돌린다(4 판 close 고르기가 민 원본 정점 — 관 구간 안 t > 0 이라 1b 에서 빠진 것)
                for x in seq:
                    loc_, n_, fi_, dist_ = RBVH_NG.find_nearest(x.co)
                    if loc_ is not None and SNAP_TOL < dist_ < 0.012:
                        x.co = loc_; nsnap2 += 1
            bp = [(polar(x.co), np.array(x.co)) for x in seq]
            t_end = ts[-1] if top else ts[0]
            anc = NR - 1 - MB if top else MB
            # 경계 고리를 각도로 훑어 a_k 를 품는 변에서 선형 보간(가까운 경계 정점 하나로 잡으면 이웃 각도가 같은 점에 몰려 관 면이 찌그러진다)
            nbp = len(bp)
            for k in range(NS):
                a_k = ang[k]
                cand_ = []
                for j in range(nbp):
                    (th0, tt0), P0_ = bp[j]; (th1, tt1), P1_ = bp[(j + 1) % nbp]
                    d0 = (th0 - a_k + math.pi) % (2 * math.pi) - math.pi
                    d1 = (th1 - a_k + math.pi) % (2 * math.pi) - math.pi
                    if d0 * d1 <= 0 and abs(d0 - d1) < math.pi:
                        w_ = 0.5 if abs(d0 - d1) < 1e-9 else d0 / (d0 - d1)
                        Pm_ = P0_ + (P1_ - P0_) * w_
                        cand_.append((abs((tt0 + (tt1 - tt0) * w_) - t_end), Pm_))
                if cand_:
                    Bk = min(cand_, key=lambda z_: z_[0])[1]
                else:
                    Bk = min(bp, key=lambda z_: (abs((z_[0][0] - a_k + math.pi) % (2 * math.pi) - math.pi), abs(z_[0][1] - t_end)))[1]
                A_k = np.array(ring[anc][k].co)
                for j in range(1, MB + 1):
                    idx = anc + j if top else anc - j
                    P = A_k + (Bk - A_k) * (j / (MB + 0.6))
                    x = ring[idx][k]
                    x.co = Vector(tuple(P))
                    if ok[idx, k]:
                        loc, n, fi, dist = RBVH.find_nearest(x.co)
                        if loc is not None and dist < 0.004 and not gm[fi]:
                            x.co = loc
                        elif not top and (loc := RBVH_NG.find_nearest(x.co)[0]) is not None and (loc - x.co).length < 0.012:
                            x.co = loc; nsnap2 += 1   # 아래 끝은 원본이 막과 안 붙은 자리 — 벌린 점이 떠도 원본 겉면으로
                        else:
                            ok[idx, k] = False
        for i in range(NR - 1):   # 끝 고리에서 원본 겉면을 놓친 면은 채운 면으로
            for k in range(NS):
                k2 = (k + 1) % NS
                f = tube_q[i][k]
                if f in tube and not (ok[i, k] and ok[i, k2] and ok[i + 1, k] and ok[i + 1, k2]):
                    tube.remove(f); fillf.append(f)
        for end, rg, seq in ends_:
            nf = bridge_rings(list(rg), seq)
            for f in nf:
                f.material_index = mi0; f.smooth = True
            joins += nf
            info.append(f"{end} 고리 {len(seq)} 정점 → 잇는 면 {len(nf)}")
        info.append(f"아래 끝 원본 겉면으로 되돌린 정점 {nsnap2}")
        LEGDATA.append(dict(name=L_["name"], ring=ring, tube_q=tube_q, joins=joins, c0=c0, d=d, u=u, v=v, Lax=Lax))
        print(f"[patagium legs] {L_['name']}: 지운 면 {len(kill)} · 관 {NR} 고리 × {NS} 각 · 원본 겉면 붙은 정점 {ok.sum()}/{ok.size} · {' · '.join(info)}")
    # 남은 열린 경계(관 끝 고리 못 찾은 곳 등)는 holes_fill
    nb = [e for e in bm.edges if e.is_boundary]
    extra = 0
    if nb:
        r = bmesh.ops.holes_fill(bm, edges=nb, sides=0)
        t_ = bmesh.ops.triangulate(bm, faces=r["faces"])
        extra = len(t_["faces"])
        for f in t_["faces"]:
            for l in f.loops:
                l[uvl].uv = (0.5 + 3e-5, 0.5 + 3e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    nb2 = sum(1 for e in bm.edges if e.is_boundary)
    nm = sum(1 for e in bm.edges if len(e.link_faces) > 2)
    # 5) 다리 UV 섬 + 텍스처 옮겨 그리기
    # 원본 아틀라스는 잘게 쪼개진 섬이라 새 면마다 원본 UV 를 빌리면 조각보가 된다. 그래서 다리마다(관 + 위아래 잇는 띠) 블렌더 등각(CONFORMAL)
    # 펼침으로 섬 하나를 만들고(이음매는 안쪽 뒤 세로줄 하나 + 끝 띠를 가르는 변 하나씩), 원본 가운데 텍셀 밀도에 맞춰 키운 뒤
    # 아틀라스 빈 곳(원본은 42 % 만 씀)에 놓는다. 섬 텍셀마다 새 면 위 3D 점 → 가장 가까운 원본 겉면(4 mm 안 · 연두 막 빛 아님 ·
    # 법선 같은 쪽 · RM 거칠기 ROUGH_MIN 넘음 = 옛 막 아님)의 UV 에서 베이스 · 노멀 · RM 을 옮겨 그린다. 못 쓰는 자리(옛 막과 붙었던 안쪽)는
    # 다리 앞뒤 면에 비춘 거울 점, 그래도 없으면 다리 축 둘레로 돌린 점(±15° … 180°)에서 가져온다.
    # 노멀(접선 공간)은 원본 접선틀(거울 · 돌림을 되돌려 놓은 것)을 새 접평면에 눕힌 각만큼 x · y 를 돌린다(큰 굴곡 차는 넣지 않음).
    from mathutils.geometry import barycentric_transform
    from mathutils import Matrix
    bm.normal_update()
    imgs = {}
    for im in bpy.data.images:
        n_ = im.name.lower()
        if "membrane" in n_:
            continue
        if "basecolor" in n_:
            imgs["bc"] = im
        elif "normal" in n_:
            imgs["n"] = im
        elif n_.endswith("_rm") or "_rm." in n_:
            imgs["rm"] = im
    TWp, THp = imgs["bc"].size
    ARR = {}
    for k_, im in imgs.items():
        a_ = np.empty(im.size[0] * im.size[1] * 4, np.float32)
        im.pixels.foreach_get(a_)
        ARR[k_] = a_.reshape(im.size[1], im.size[0], 4)
        assert im.size[0] == TWp and im.size[1] == THp, (k_, im.size)
    SRCA = {k_: v_.copy() for k_, v_ in ARR.items()}

    def raster_tri(shape, P3):
        # P3: 세 점(픽셀 좌표, 텍셀 가운데 = +0.5) → (x0, y0, 안 마스크, 무게 셋)
        xs = [p[0] for p in P3]; ys = [p[1] for p in P3]
        x0, x1 = max(0, int(math.floor(min(xs)))), min(shape[1] - 1, int(math.ceil(max(xs))))
        y0, y1 = max(0, int(math.floor(min(ys)))), min(shape[0] - 1, int(math.ceil(max(ys))))
        if x1 < x0 or y1 < y0:
            return None
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        (ax, ay), (bx, by), (cx, cy) = P3
        det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(det) < 1e-12:
            return None
        l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / det
        l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / det
        l3 = 1 - l1 - l2
        return x0, y0, (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4), l1, l2, l3

    # 5-1) 다리마다 이음매(안쪽 뒤 세로줄) · 면 번호
    bm.faces.index_update(); bm.edges.index_update(); bm.verts.index_update()
    for Lg in LEGDATA:
        ring = Lg["ring"]; c0_, d_ = Lg["c0"], Lg["d"]
        rset = {x for r_ in ring for x in r_}
        sgn = 1.0 if Lg["name"].endswith(".L") else -1.0
        inner = Vector((-sgn, 0.6, 0.0)).normalized()
        mid = ring[len(ring) // 2]
        cm_ = Vector(tuple(np.mean([np.array(x.co) for x in mid], 0)))
        ks = max(range(NS), key=lambda k: (mid[k].co - cm_).normalized().dot(inner))
        seam = set()
        for i in range(len(ring) - 1):
            e = bm.edges.get((ring[i][ks], ring[i + 1][ks]))
            if e:
                seam.add(e.index)
        jf = set(Lg["joins"])
        for er, sg_ in ((ring[0], -1.0), (ring[-1], 1.0)):
            x = er[ks]
            best_e = None
            for e in x.link_edges:
                y = e.other_vert(x)
                if y in rset or not any(f in jf for f in e.link_faces):
                    continue
                al = (y.co - x.co).normalized().dot(Vector(tuple(d_)) * sg_)
                if best_e is None or al > best_e[0]:
                    best_e = (al, e)
            if best_e:
                seam.add(best_e[1].index)
        Lg["seam"] = seam
        Lg["fidx"] = [f.index for row in Lg["tube_q"] for f in row] + [f.index for f in Lg["joins"]]
        Lg["ntube"] = (len(ring) - 1) * NS
        Lg["ks"] = ks
    newfi = {i for Lg in LEGDATA for i in Lg["fidx"]}
    # 5-2) 펼치기(블렌더 UV 펼침은 편집 모드 연산자 — 메시에 쓰고 다리마다 그 면만 골라)
    bm.to_mesh(me)
    bm.free()
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    UVS = {}
    for Lg in LEGDATA:
        bpy.ops.object.mode_set(mode="EDIT")
        bme = bmesh.from_edit_mesh(me)
        bme.faces.ensure_lookup_table(); bme.edges.ensure_lookup_table()
        for f in bme.faces:
            f.select = False
        for e in bme.edges:
            e.select = False; e.seam = False
        for v in bme.verts:
            v.select = False
        for ei in Lg["seam"]:
            bme.edges[ei].seam = True
        for fi in Lg["fidx"]:
            bme.faces[fi].select_set(True)
        bmesh.update_edit_mesh(me)
        bpy.ops.uv.unwrap(method="CONFORMAL", margin=0.0)
        bme = bmesh.from_edit_mesh(me)
        bme.faces.ensure_lookup_table()
        ul_ = bme.loops.layers.uv.active
        UVS[Lg["name"]] = {(fi, j): tuple(l[ul_].uv) for fi in Lg["fidx"] for j, l in enumerate(bme.faces[fi].loops)}
        for e in bme.edges:
            e.seam = False
        bpy.ops.object.mode_set(mode="OBJECT")
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv.active
    bm.normal_update()
    # 5-3) 아틀라스 빈 곳 지도(MN², 다른 몸 면 UV 가 덮은 칸 + 2 칸 띄움)
    MN = 512
    occ = np.zeros((MN, MN), bool)
    for f in bm.faces:
        if f.index in newfi:
            continue
        uvs_ = [l[uvl].uv * MN for l in f.loops]
        for j in range(1, len(uvs_) - 1):
            r_ = raster_tri(occ.shape, [uvs_[0], uvs_[j], uvs_[j + 1]])
            if r_ is None:
                continue
            x0, y0, ins, *_ = r_
            occ[y0:y0 + ins.shape[0], x0:x0 + ins.shape[1]] |= ins
    for _ in range(2):
        o2 = occ.copy()
        o2[1:] |= occ[:-1]; o2[:-1] |= occ[1:]; o2[:, 1:] |= occ[:, :-1]; o2[:, :-1] |= occ[:, 1:]
        occ = o2
    print(f"[patagium legs] 아틀라스 다른 면이 덮은 칸 {occ.mean() * 100:.0f} %(2 칸 띄움 포함)")

    def parea(P):
        return sum(((P[i_] - P[0]).cross(P[i_ + 1] - P[0])).length / 2 for i_ in range(1, len(P) - 1))
    for Lg in LEGDATA:
        U_ = UVS[Lg["name"]]
        a3 = sum(bm.faces[fi].calc_area() for fi in Lg["fidx"])
        au = sum(parea([Vector((U_[(fi, j)][0], U_[(fi, j)][1], 0.0)) for j in range(len(bm.faces[fi].loops))]) for fi in Lg["fidx"])
        us = np.array(list(U_.values()))
        Lg["ub0"] = us.min(0); Lg["ubs"] = us.max(0) - us.min(0)
        Lg["k3"] = math.sqrt(a3 / max(au, 1e-12))      # UV 1 당 3D 미터(펼침 결과 배율)
    PADC = 4   # 섬 둘레 띄움(MN 칸, 2048 텍스처에서 16 텍셀)
    sf = 1.0
    for _try in range(14):
        oc = occ.copy(); place = {}
        order = sorted(LEGDATA, key=lambda L: -(L["ubs"][0] * L["ubs"][1] * L["k3"] ** 2))
        okp = True
        for Lg in order:
            s_leg = RD * sf * Lg["k3"]
            wu, hu = Lg["ubs"][0] * s_leg, Lg["ubs"][1] * s_leg
            wc, hc = int(math.ceil(wu * MN)) + 2 * PADC, int(math.ceil(hu * MN)) + 2 * PADC
            I_ = np.zeros((MN + 1, MN + 1), int); I_[1:, 1:] = np.cumsum(np.cumsum(oc, 0), 1)
            spot = None
            for y in range(0, MN - hc, 2):
                for x in range(0, MN - wc, 2):
                    if I_[y + hc, x + wc] - I_[y, x + wc] - I_[y + hc, x] + I_[y, x] == 0:
                        spot = (x, y); break
                if spot:
                    break
            if spot is None:
                okp = False; break
            x, y = spot
            oc[y:y + hc, x:x + wc] = True
            place[Lg["name"]] = ((x + PADC) / MN, (y + PADC) / MN, wu, hu, s_leg)
        if okp:
            break
        sf *= 0.92
    assert okp, "아틀라스 빈 곳에 다리 섬을 못 놓음"
    print(f"[patagium legs] 다리 섬 4 개(등각 펼침) — 원본 가운데 텍셀 밀도 × {sf:.2f} · " + " · ".join(
        f"{n_} UV ({p_[0]:.3f}, {p_[1]:.3f}) {p_[2]:.3f} × {p_[3]:.3f}" for n_, p_ in place.items()))
    for Lg in LEGDATA:
        ox, oy, wu, hu, s_leg = place[Lg["name"]]
        Lg["place"] = place[Lg["name"]]
        U_ = UVS[Lg["name"]]; b0 = Lg["ub0"]
        for fi in Lg["fidx"]:
            for j, l in enumerate(bm.faces[fi].loops):
                u0, v0 = U_[(fi, j)]
                l[uvl].uv = (ox + (u0 - b0[0]) * s_leg, oy + (v0 - b0[1]) * s_leg)

    # 5-4) 텍셀 옮겨 그리기
    rframe = {}

    def frame(P, U, N):
        e1, e2 = P[1] - P[0], P[2] - P[0]
        du1, dv1, du2, dv2 = U[1].x - U[0].x, U[1].y - U[0].y, U[2].x - U[0].x, U[2].y - U[0].y
        det = du1 * dv2 - du2 * dv1
        if abs(det) < 1e-14:
            return None
        T = (e1 * dv2 - e2 * dv1) / det
        B = (e2 * du1 - e1 * du2) / det
        T = (T - N * N.dot(T))
        if T.length < 1e-12:
            return None
        T.normalize()
        hand = 1.0 if N.cross(T).dot(B) >= 0 else -1.0
        return T, N.cross(T) * hand, N

    def bilinear(A, u, v):
        x = u * A.shape[1] - 0.5; y = v * A.shape[0] - 0.5
        x0 = int(math.floor(x)); y0 = int(math.floor(y)); fx = x - x0; fy = y - y0
        x0 = min(max(x0, 0), A.shape[1] - 2); y0 = min(max(y0, 0), A.shape[0] - 2)
        return (A[y0, x0] * (1 - fx) * (1 - fy) + A[y0, x0 + 1] * fx * (1 - fy) + A[y0 + 1, x0] * (1 - fx) * fy + A[y0 + 1, x0 + 1] * fx * fy)

    def ref_src(Pq, nq):
        # 원본에서 가져올 수 있으면 (uv, 원본 면 번호, RM 값)
        loc, n, rfi, dist = RBVH.find_nearest(Pq)
        if loc is None or dist > 0.004 or gm[rfi] or n.dot(nq) < 0.2:
            return None
        rf = rbm.faces[rfi]
        if len(rf.verts) != 3:
            return None
        RP = [x_.co for x_ in rf.verts]
        RU = [Vector((l[ruvl].uv.x, l[ruvl].uv.y, 0.0)) for l in rf.loops]
        uv_ = barycentric_transform(loc, *RP, *RU)
        rm_ = bilinear(SRCA["rm"], uv_.x, uv_.y) if "rm" in SRCA else None
        if rm_ is not None and rm_[1] < ROUGH_MIN:
            return None
        if rfi not in rframe:
            rframe[rfi] = frame(RP, [x_.to_2d() for x_ in RU], rf.normal.copy())
        if rframe[rfi] is None:
            return None
        return uv_, rfi

    ROTS = [math.radians(a) for a in (15, -15, 30, -30, 45, -45, 60, -60, 90, -90, 120, -120, 150, -150, 180)]
    bake_stat = []
    stretch_ = []
    for Lg in LEGDATA:
        ox, oy, wu, hu, s_leg = Lg["place"]
        c0v = Vector(tuple(Lg["c0"])); dv_ = Vector(tuple(Lg["d"])); mv = Vector(tuple(Lg["v"]))   # mv: 안 ↔ 바깥 방향(거울면 법선)
        Rm = Matrix.Identity(3) - 2 * Matrix([[mv.x * mv.x, mv.x * mv.y, mv.x * mv.z], [mv.y * mv.x, mv.y * mv.y, mv.y * mv.z], [mv.z * mv.x, mv.z * mv.y, mv.z * mv.z]])
        XF = [("거울", Rm)] + [("돌림", Matrix.Rotation(a_, 3, dv_)) for a_ in ROTS]
        # 높이 × 각도 쓸 수 있음 표(원본 겉면에 축에서 광선): 못 쓰는 부채꼴은 가까운 가장자리 각도의 축 평면에 비춰(경계에서 끊김 없이) 채운다
        uv_u = Vector(tuple(Lg["u"])); uv_v = mv
        tv_ = [(bm.faces[fi].calc_center_median() - c0v).dot(dv_) for fi in Lg["fidx"]]
        tb0, tb1 = min(tv_) - 0.01, max(tv_) + 0.01
        NTB, NTH = 64, 72
        VT = np.zeros((NTB, NTH), bool)
        for it in range(NTB):
            cc_ = c0v + dv_ * (tb0 + (it + 0.5) * (tb1 - tb0) / NTB)
            for ith in range(NTH):
                th_ = (ith + 0.5) * 2 * math.pi / NTH
                dr_ = uv_u * math.cos(th_) + uv_v * math.sin(th_)
                hit = RBVH.ray_cast(cc_, dr_, 0.045)
                if hit[0] is None or hit[3] < 0.003 or hit[1].dot(dr_) < 0.3 or gm[hit[2]]:
                    continue
                rf = rbm.faces[hit[2]]
                if len(rf.verts) != 3:
                    continue
                uvh = barycentric_transform(hit[0], *[x_.co for x_ in rf.verts], *[Vector((l[ruvl].uv.x, l[ruvl].uv.y, 0.0)) for l in rf.loops])
                if "rm" in SRCA and bilinear(SRCA["rm"], uvh.x, uvh.y)[1] < ROUGH_MIN:
                    continue
                VT[it, ith] = True
        VT = VT | (np.roll(VT, 1, 1) & np.roll(VT, -1, 1))

        def edge_reflect(P):
            w_ = P - c0v; t_ = w_.dot(dv_); r_ = w_ - dv_ * t_
            th_ = math.atan2(r_.dot(uv_v), r_.dot(uv_u)) % (2 * math.pi)
            it = min(NTB - 1, max(0, int((t_ - tb0) / (tb1 - tb0) * NTB)))
            row = VT[it]
            if row.all() or not row.any():
                return None
            ith = int(th_ / (2 * math.pi) * NTH) % NTH
            dl = next(k for k in range(1, NTH) if row[(ith - k) % NTH])
            dr = next(k for k in range(1, NTH) if row[(ith + k) % NTH])
            # 가장자리 각 = 살아 있는 칸과 빈 칸 사이
            the = (((ith - dl + 1) * 2 * math.pi / NTH) if dl <= dr else ((ith + dr) * 2 * math.pi / NTH))
            ne = uv_u * (-math.sin(the)) + uv_v * math.cos(the)
            return Matrix.Identity(3) - 2 * Matrix([[ne.x * ne.x, ne.x * ne.y, ne.x * ne.z], [ne.y * ne.x, ne.y * ne.y, ne.y * ne.z], [ne.z * ne.x, ne.z * ne.y, ne.z * ne.z]])
        X0 = int(math.floor((ox - PADC / MN) * TWp)); X1 = int(math.ceil((ox + wu + PADC / MN) * TWp))
        Y0 = int(math.floor((oy - PADC / MN) * THp)); Y1 = int(math.ceil((oy + hu + PADC / MN) * THp))
        h_, w_ = Y1 - Y0, X1 - X0
        Pm = np.zeros((h_, w_, 3)); Nf = np.full((h_, w_), -1, int)
        flist = [bm.faces[fi] for fi in Lg["fidx"]]
        tfr = {}
        for fi_, f in enumerate(flist):
            L = list(f.loops)
            for j in range(1, len(L) - 1):
                tri = (L[0], L[j], L[j + 1])
                P3 = [(l[uvl].uv.x * TWp - X0, l[uvl].uv.y * THp - Y0) for l in tri]
                U3 = [Vector((l[uvl].uv.x, l[uvl].uv.y)) for l in tri]
                if fi_ not in tfr:
                    tfr[fi_] = frame([l.vert.co for l in tri], U3, f.normal.copy())
                # 늘어남: 3D → UV 자코비안 특이값(삼각형 제 평면 직교 기저)
                e1, e2 = tri[1].vert.co - tri[0].vert.co, tri[2].vert.co - tri[0].vert.co
                if e1.length > 1e-9 and e1.cross(e2).length > 1e-12:
                    b1 = e1.normalized(); b2 = e1.cross(e2).normalized().cross(b1).normalized()
                    Mx = np.array([[e1.dot(b1), e2.dot(b1)], [e1.dot(b2), e2.dot(b2)]])
                    Uv = np.array([[U3[1].x - U3[0].x, U3[2].x - U3[0].x], [U3[1].y - U3[0].y, U3[2].y - U3[0].y]])
                    J_ = Uv @ np.linalg.inv(Mx)
                    sv_ = np.linalg.svd(J_, compute_uv=False)
                    stretch_.append((float(sv_[0] / max(sv_[1], 1e-12)), float(math.sqrt(sv_[0] * sv_[1]) / (RD * sf)),
                                     tuple((tri[0].vert.co + tri[1].vert.co + tri[2].vert.co) / 3), Lg["name"], fi_ < Lg["ntube"],
                                     float(e1.cross(e2).length / 2)))
                r_ = raster_tri((h_, w_), P3)
                if r_ is None:
                    continue
                x0, y0, ins, l1, l2, l3 = r_
                sub = (slice(y0, y0 + ins.shape[0]), slice(x0, x0 + ins.shape[1]))
                V3 = [np.array(l.vert.co) for l in tri]
                Pt = l1[..., None] * V3[0] + l2[..., None] * V3[1] + l3[..., None] * V3[2]
                Pm[sub][ins] = Pt[ins]
                Nf[sub][ins] = fi_
        valid = np.zeros((h_, w_), bool)
        outc = {k_: np.zeros((h_, w_, 4), np.float32) for k_ in ARR}
        cnt_ = {"원본": 0, "가장자리 비춤": 0, "거울": 0, "돌림": 0, "없음": 0}
        for y in range(h_):
            for x in range(w_):
                fi_ = Nf[y, x]
                if fi_ < 0 or tfr.get(fi_) is None:
                    continue
                Tt, Bt, Nt = tfr[fi_]
                P = Vector(tuple(Pm[y, x]))
                got_ = ref_src(P, Nt)
                M_ = None; kind = "원본"
                if got_ is None:
                    M_ = edge_reflect(P); kind = "가장자리 비춤"
                    if M_ is not None:
                        got_ = ref_src(c0v + M_ @ (P - c0v), M_ @ Nt)
                if got_ is None:
                    for kind, M_ in XF:
                        got_ = ref_src(c0v + M_ @ (P - c0v), M_ @ Nt)
                        if got_ is not None:
                            break
                if got_ is None:
                    cnt_["없음"] += 1
                    continue
                uv_, rfi = got_
                cnt_[kind] += 1
                for k_ in ARR:
                    outc[k_][y, x] = bilinear(SRCA[k_], uv_.x, uv_.y)
                if "n" in ARR:
                    Ts, Bs, Ns = rframe[rfi]
                    if M_ is not None:      # 원본 틀을 새 자리로 되돌림(거울은 자기 역, 돌림은 전치)
                        Mi = M_.transposed()
                        Ts, Bs, Ns = Mi @ Ts, Mi @ Bs, Mi @ Ns
                    c_ = outc["n"][y, x]
                    nx_, ny_, nz_ = c_[0] * 2 - 1, c_[1] * 2 - 1, c_[2] * 2 - 1
                    hs = 1.0 if Ns.cross(Ts).dot(Bs) >= 0 else -1.0
                    ht = 1.0 if Nt.cross(Tt).dot(Bt) >= 0 else -1.0
                    Ts2 = Ts - Nt * Nt.dot(Ts)
                    NxT = Nt.cross(Tt)
                    ph = math.atan2(Ts2.dot(NxT), Ts2.dot(Tt))
                    cph, sph = math.cos(ph), math.sin(ph)
                    tx = nx_ * cph - ny_ * hs * sph
                    tb = (nx_ * sph + ny_ * hs * cph) * ht
                    outc["n"][y, x, :3] = (tx * 0.5 + 0.5, tb * 0.5 + 0.5, nz_ * 0.5 + 0.5)
                valid[y, x] = True
        cover = Nf >= 0
        # 섬 둘레(밖 8 텍셀)와 못 채운 텍셀은 이웃 평균으로 번짐
        for _ in range(10):
            grow = (~valid)
            if not grow.any():
                break
            acc = {k_: np.zeros_like(outc[k_]) for k_ in ARR}; cnt = np.zeros((h_, w_))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                sv = np.roll(valid, (dy, dx), (0, 1))
                for k_ in ARR:
                    acc[k_] += np.roll(outc[k_], (dy, dx), (0, 1)) * sv[..., None]
                cnt += sv
            new_ = grow & (cnt > 0)
            for k_ in ARR:
                outc[k_][new_] = acc[k_][new_] / cnt[new_][:, None]
            valid = valid | new_
        wmask = valid
        for k_ in ARR:
            sub = ARR[k_][Y0:Y1, X0:X1]
            sub[wmask] = outc[k_][wmask]
            ARR[k_][Y0:Y1, X0:X1] = sub
            ARR[k_][Y0:Y1, X0:X1, 3] = np.where(wmask, 1.0, ARR[k_][Y0:Y1, X0:X1, 3])
        bake_stat.append(f"{Lg['name']} 섬 {w_}×{h_} 텍셀 · 면 위 {int(cover.sum())} — 원본 겉면 {cnt_['원본']} · 가장자리 비춤 {cnt_['가장자리 비춤']} · 거울 {cnt_['거울']} · 축 둘레 돌림 {cnt_['돌림']} · 못 찾아 번짐 {cnt_['없음']}")
    # 고친 텍스처는 OUT 옆 _tex/ 에 원래 형식(베이스 · RM 은 JPEG 95, 노멀은 PNG)으로 저장해 내보내기가 그 파일을 싣게 한다(PNG 로 싸면 GLB 가 두 배)
    tdir = os.path.splitext(OUT)[0] + "_tex"
    os.makedirs(tdir, exist_ok=True)
    for k_, im in imgs.items():
        im.pixels.foreach_set(ARR[k_].ravel())
        im.update()
        jpg = k_ != "n"
        fp = os.path.join(tdir, im.name.split(".")[0] + (".jpg" if jpg else ".png"))
        im.file_format = "JPEG" if jpg else "PNG"
        im.save(filepath=fp, quality=95)
        if im.packed_file:
            im.unpack(method="REMOVE")   # 싸 둔 원본 바이트를 버려야 내보내기가 고친 파일을 싣는다
        im.filepath = fp
        im.reload()
    print("[patagium legs] 텍스처 옮겨 그림 — " + " | ".join(bake_stat))
    if stretch_:
        # 늘어남: 면 3D → UV 자코비안 특이값 — 방향 비(큰 ÷ 작은, 1 이 고름) · 밀도(섬 목표 밀도 대비, 1 이 목표).
        # 삼각형마다(사각 면은 둘로) 잰다. 1 mm² 아래 실 같은 삼각형은 따로 센다(넓이가 없어 화면에 안 보임)
        big = [s_ for s_ in stretch_ if s_[5] >= 1e-6]
        sl = len(stretch_) - len(big)
        an = np.array([s_[0] for s_ in big]); sc_ = np.array([s_[1] for s_ in big])
        mxa = max(big, key=lambda s_: s_[0])
        mxs = max(big, key=lambda s_: max(s_[1], 1 / s_[1]))
        print(f"[patagium legs] 새 면 UV 늘어남(1 mm² 넘는 삼각형 {len(big)}) — 방향 비 가운데 {np.median(an):.2f} · 99 % {np.percentile(an, 99):.2f} · 최대 {mxa[0]:.2f} @ {np.round(mxa[2], 3)}"
              f"({mxa[3]} · {'관' if mxa[4] else '잇는 면'} · 삼각형 {mxa[5] * 1e6:.1f} mm²) | 밀도 {sc_.min():.2f} ~ {sc_.max():.2f} · 가장 먼 값 {mxs[1]:.2f} @ {np.round(mxs[2], 3)}({mxs[3]} · {'관' if mxs[4] else '잇는 면'})"
              f" | 1 mm² 아래 삼각형 {sl}")
        json.dump([[s_[0], s_[1], list(s_[2]), s_[3], s_[4], s_[5]] for s_ in stretch_], open(os.path.splitext(OUT)[0] + ".stretch.json", "w"))
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_texcoords=True, export_normals=True)
    # 다리 축 · UV 섬 자리 — blender_patagium_fur.py(6 판 바깥 털 빛 다시 그리기)가 읽는다
    marks_["_legs"] = {Lg["name"]: dict(c0=[float(x) for x in Lg["c0"]], d=[float(x) for x in Lg["d"]], Lax=float(Lg["Lax"]), rect=[float(x) for x in Lg["place"][:4]]) for Lg in LEGDATA}
    json.dump(marks_, open(os.path.splitext(OUT)[0] + ".json", "w"), indent=1)
    print(f"[patagium legs] 남은 경계 막기 면 {extra} → 열린 경계 {nb2} · 비다양체 {nm} → {OUT}")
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


def rear_match(grids_):
    """--rear-match(6 판): 뿌리 끝 G 가 반대쪽보다 5 mm 넘게 몸 가운데 쪽이면(왼쪽 x 0.060 ↔ 오른쪽 0.083) 그쪽 뒤 뿌리 모서리
    (i 0 ~ 6 × j NV-8 ~ NV)를 반대쪽 같은 칸의 거울 자리로 옮긴다 — 무게는 모서리에서 1, 안쪽으로 갈수록 0. 뒤 가장자리가 좌우 똑같이 허벅지 살 속에 묻힌다."""
    out = dict(grids_)
    gx = {k: abs(g[0, NV, 0]) for k, g in grids_.items()}
    for key, o_ in (("L", "R"), ("R", "L")):
        if gx[key] > gx[o_] - 0.005:
            continue
        g0 = grids_[key]; g = g0.copy(); M = grids_[o_] * np.array([-1.0, 1.0, 1.0])
        for i in range(NU + 1):
            for j in range(NV - 8, NV + 1):
                w = min(1.0, max(0.0, (RM_I - i) / 2.0)) * min(1.0, max(0.0, (j - (NV - 8)) / 5.0))
                g[i, j] += w * (M[i, j] - g[i, j])
        d = np.linalg.norm(g - g0, axis=2); ch = d > 1e-4; P_ = g0[ch]
        print(f"[patagium build] {key}: 뿌리 끝 |x| {gx[key] * 1000:.0f} ↔ {gx[o_] * 1000:.0f} mm → 뒤 뿌리 모서리를 반대쪽 거울로 · 바뀐 격자점 {ch.sum()}(윗 · 아랫면 정점 {ch.sum() * 2})"
              f" · 옮김 최대 {d.max() * 1000:.1f} · 가운데 {np.median(d[ch]) * 1000:.1f} mm · 자리 x {P_[:, 0].min():+.3f} ~ {P_[:, 0].max():+.3f} y {P_[:, 1].min():+.3f} ~ {P_[:, 1].max():+.3f} z {P_[:, 2].min():.3f} ~ {P_[:, 2].max():.3f}")
        out[key] = g
    for key, g in out.items():      # 뒤 가장자리 세 줄이 살 겉면에 스치거나 얕게 나온 점은 4 mm 묻는다(멀리 펼친 막 칸은 그대로)
        n_, mx = 0, 0.0
        for i in range(1, NU):
            for j in range(NV - 2, NV + 1):
                q, n = surf(g[i, j]); sd = float((g[i, j] - q) @ n)
                if -0.004 < sd < 0.006 and np.linalg.norm(g[i, j] - q) < 0.006:
                    c = q - n * 0.004
                    mx = max(mx, float(np.linalg.norm(c - g[i, j]))); g[i, j] = c; n_ += 1
        print(f"[patagium build] {key}: 뒤 가장자리 스친 점 {n_} 묻음(최대 {mx * 1000:.1f} mm)")
    return out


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
GRIDS = {key: side_patch(marks[key], s) for key, s in (("L", 1), ("R", -1))}
RM_I = opt("--rear-match", 0, int)      # 뿌리에서 몇 칸까지 맞추나(0 = 안 함)
if RM_I:
    GRIDS = rear_match(GRIDS)
for key, s in (("L", 1), ("R", -1)):
    grid = GRIDS[key]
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

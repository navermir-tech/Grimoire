"""날개 종: 날개를 뗀 깨끗한 몸(SM_<종>_body) + 편 날개 참고 겉면(SM_<종>_wingref)으로 나눈다(2026-12-02 — 새 깃 날개 방식, 메인).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_wing_detach.py -- \
        <메시.glb> <무게.glb> <결과 폴더> --name ThunderHawk [--wthresh 0.3] [--xbody 0.55 --zmin 0.3] [--keepy -0.4 --keepz 0.75] [--crotch] [--fair 30] [--bulge 0.35]

- 날개 = --wthresh 가 0 보다 크면 날개 뼈 무게 합이 그 값을 넘는 정점(어깨 뿌리 그루터기까지 — 깨끗한 몸), 0 이면 `blender_rig_bird.py` → `blender_rig_weights.py --mode smooth`)에서 가장 큰 무게가 `wing_*.<L|R>` 인 정점 — 리깅의 깃 날개 생성기
  (`blender_feather_wing.py`)와 같은 가름. 무게 메시와 정점 순서가 달라도 가장 가까운 정점으로 옮긴다. 면은 세 꼭짓점 중 둘 넘게 날개면 날개.
- **wingref**: 날개 면을 쪽마다 따로 · 날개 면(주성분 평면) 법선으로 윗면(위를 봄) · 아랫면으로 나눠 네 조각(WingRef_L_top · _L_bot · _R_top · _R_bot).
  몸과 같은 좌표 · 같은 UV · 재질 — 생성기가 깃 윤곽 · 길이 · UV 를 여기서 가져온다. 몸 + wingref = 원래 메시(면 수 그대로).
- **body**: 날개 면을 지우고 어깨에 난 구멍(경계 고리)을 막는다 — 고리를 채운 뒤 안쪽을 잘게 나누고(정점 더함) 둘레를 고정한 채 이웃 평균으로 --fair 번
  펴서(조화 막) 경계 고리 평균 법선 쪽으로 --bulge × 고리 반지름 × (1 − (경계까지 거리 비)²) 만큼 부풀린다 — 어깨 몸 겉면처럼 둥글게.
  막은 면 UV 는 한 점(가까운 면) — 뒤에 `glb_cap_fix.py` 로 둘레 깃 색 · 법선을 고른다. 열린 경계 수를 적는다(0 이 목표).
- --crotch: 날개와 상관없는 고리(사타구니 가르기 ③ 틈)도 막되, 다리 무게(.L/.R)로 왼 · 오 줄로 나눠 따로 부채 — 두 다리를 잇지 않는다.
- wingref 조각마다 가장 큰 조각의 5 % 아래 떠 있는 섬은 지운다.
"""
import json
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, WGT, OUTD = (os.path.abspath(a) for a in argv[:3])


def opt(n, d, c=str):
    return c(argv[argv.index(n) + 1]) if n in argv else d


NAME = opt("--name", "Bird")
FAIR = opt("--fair", 30, int)
BULGE = opt("--bulge", 0.35, float)
os.makedirs(OUTD, exist_ok=True)

# 무게 메시에서 정점별 가장 큰 무리
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=WGT)
wm = max((o for o in bpy.context.scene.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
gname = {g.index: g.name for g in wm.vertex_groups}
WP = np.array([tuple(wm.matrix_world @ v.co) for v in wm.data.vertices])
wside = np.zeros(len(WP), int)   # 0 몸 · 1 L 날개 · -1 R 날개
WTH = opt("--wthresh", 0.0, float)
wleg = np.zeros(len(WP), int)   # 다리 쪽(가장 큰 무게가 다리 뼈 .L/.R)
for v in wm.data.vertices:
    if not v.groups:
        continue
    nm_ = gname[max(v.groups, key=lambda e: e.weight).group]
    if any(t in nm_.lower() for t in ("thigh", "shin", "foot", "toe", "leg", "tarsus")):
        wleg[v.index] = 1 if nm_.endswith(".L") else -1 if nm_.endswith(".R") else 0
    if WTH > 0:   # 날개 무게 합이 WTH 넘으면 날개(어깨 뿌리 그루터기까지)
        for sfx, sg in ((".L", 1), (".R", -1)):
            if sum(e.weight for e in v.groups if gname[e.group].startswith("wing") and gname[e.group].endswith(sfx)) > WTH:
                wside[v.index] = sg
    else:         # 가장 큰 무게가 wing_* (생성기와 같은 가름)
        n = gname[max(v.groups, key=lambda e: e.weight).group]
        if n.startswith("wing"):
            wside[v.index] = 1 if n.endswith(".L") else -1 if n.endswith(".R") else 0
kd = KDTree(len(WP))
for i, p in enumerate(WP):
    kd.insert(p, i)
kd.balance()

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
o = max((x for x in bpy.context.scene.objects if x.type == "MESH"), key=lambda x: len(x.data.vertices))
me = o.data
P = np.array([tuple(o.matrix_world @ v.co) for v in me.vertices])
vside = np.array([wside[kd.find(p)[1]] for p in P])
XBODY = opt("--xbody", 0.0, float)
ZMIN = opt("--zmin", 0.0, float)   # 키 비
if XBODY > 0:   # 몸 반폭 밖 · 어깨 높이 위 = 날개 뿌리 그루터기(무게는 어깨 · 척추라 무게로 못 가름) — blender_wing_spread.py --body 와 같은 값
    Hm = P[:, 2].max()
    KEEPY, KEEPZ = opt("--keepy", -1e9, float), opt("--keepz", 1.0, float)
    head = (P[:, 1] < KEEPY) & (P[:, 2] > KEEPZ * Hm)   # 머리 · 뿔(머리 -Y 쪽, 키 KEEPZ 위) — 페리톤 뿔이 몸 반폭 밖
    extra = (np.abs(P[:, 0]) > XBODY) & (P[:, 2] > ZMIN * Hm) & (vside == 0) & ~head
    vside[extra] = np.sign(P[extra, 0]).astype(int)
    print(f"[detach] 몸 반폭 {XBODY} m 밖 · 키 {ZMIN:.2f} 위 정점 {extra.sum()} 도 날개로")
fside = np.zeros(len(me.polygons), int)
for p in me.polygons:
    s_ = vside[list(p.vertices)]
    for s in (1, -1):
        if (s_ == s).sum() * 2 > len(s_):
            fside[p.index] = s
print(f"[detach] 정점 {len(P)} · 면 {len(me.polygons)} — 날개 면 L {(fside == 1).sum()} · R {(fside == -1).sum()}")

# ---------- wingref ----------
H = P[:, 2].max()
pieces = {}
# 쪽마다 떠 있는 섬(같은 정점으로 이어진 날개 면 묶음 중 가장 큰 것의 5 % 아래)은 날개에서 뺀다 — 리깅이 윤곽 · 경계 상자를 재는 참조(메인 12-02)
vkey = [tuple(round(c, 6) for c in p) for p in P]
side_islands = {}
for s_ in (1, -1):
    idx = np.where(fside == s_)[0]
    par = {}
    def fnd(a):
        par.setdefault(a, a)
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for i_ in idx:
        ks = [vkey[v] for v in me.polygons[i_].vertices]
        for k2 in ks[1:]:
            ra, rb = fnd(ks[0]), fnd(k2)
            if ra != rb: par[ra] = rb
    comp = {}
    for i_ in idx:
        comp.setdefault(fnd(vkey[me.polygons[i_].vertices[0]]), []).append(i_)
    big = max(len(c) for c in comp.values())
    small_i = [i_ for c in comp.values() if len(c) < 0.05 * big for i_ in c]
    fside[small_i] = 0 if "--islands-to-body" in argv else 9   # 9 = 아무 데도 안 넣음(몸에서도 지움)
    side_islands["L" if s_ > 0 else "R"] = (len(comp), sum(1 for c in comp.values() if len(c) < 0.05 * big), len(small_i))
print(f"[detach] 쪽마다 날개 조각 수 · 떠 있는 섬 · 그 면 {side_islands}")
for s, k in ((1, "L"), (-1, "R")):
    idx = np.where(fside == s)[0]
    vs = np.unique(np.concatenate([list(me.polygons[i].vertices) for i in idx]))
    Q = P[vs]
    c = Q.mean(0)
    _, _, vt = np.linalg.svd(Q - c, full_matrices=False)
    nrm = vt[2] if vt[2][2] >= 0 else -vt[2]    # 날개 면 법선(위)
    top = [i for i in idx if np.dot(np.array(me.polygons[i].normal), nrm) >= 0]
    bot = [i for i in idx if np.dot(np.array(me.polygons[i].normal), nrm) < 0]
    pieces[k] = (top, bot, nrm)


islands = {}


def export_faces(faces_by_name, path):
    """원래 메시에서 면 묶음만 남긴 조각들(이름별)을 한 GLB 로."""
    objs = []
    for nm, faces in faces_by_name.items():
        ob = o.copy()
        ob.data = me.copy()
        ob.name = nm
        bpy.context.scene.collection.objects.link(ob)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.faces.ensure_lookup_table()
        keep = set(faces)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
        # 떠 있는 작은 섬(가장 큰 조각의 5 % 아래)은 지운다 — 리깅이 윤곽 · 경계 상자를 재는 참조라(메인 12-02)
        bm.faces.ensure_lookup_table()
        seen_, comps_ = set(), []
        for f in bm.faces:
            if f.index in seen_:
                continue
            st_, c_ = [f], []
            seen_.add(f.index)
            while st_:
                x_ = st_.pop(); c_.append(x_)
                for e_ in x_.edges:
                    for g_ in e_.link_faces:
                        if g_.index not in seen_:
                            seen_.add(g_.index); st_.append(g_)
            comps_.append(c_)
        big = max((len(c_) for c_ in comps_), default=0)
        drop = []   # 섬 지우기는 쪽 전체에서 미리(아래 side_islands) — 윗 · 아랫면으로 나눈 뒤에는 면 법선 때문에 잘게 갈라져 멀쩡한 날개까지 지워졌다
        islands[nm] = (len(comps_), len([c_ for c_ in comps_ if len(c_) < 0.05 * big]), len(drop))
        bmesh.ops.delete(bm, geom=drop, context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
        objs.append(ob)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True)
    for ob in objs:
        bpy.data.objects.remove(ob, do_unlink=True)


wref = os.path.join(OUTD, f"SM_{NAME}_wingref.glb")
export_faces({"WingRef_L_top": pieces["L"][0], "WingRef_L_bot": pieces["L"][1], "WingRef_R_top": pieces["R"][0], "WingRef_R_bot": pieces["R"][1]}, wref)
print(f"[detach] wingref L 윗면 {len(pieces['L'][0])} · 아랫면 {len(pieces['L'][1])} · R 윗면 {len(pieces['R'][0])} · 아랫면 {len(pieces['R'][1])} → {wref}")

# ---------- body ----------
bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
wingf = [f for f in bm.faces if fside[f.index] != 0]
cutkey = {tuple(round(c, 6) for c in v.co) for f in wingf for v in f.verts}   # 날개를 뗀 자리(이 정점에 닿은 고리만 막는다)
bmesh.ops.delete(bm, geom=wingf, context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
# 작은 떨어진 조각(날개 띠 부스러기) 지우기 — 면 < 몸의 0.2 %
bm.faces.ensure_lookup_table()
seen, comps = set(), []
for f in bm.faces:
    if f.index in seen:
        continue
    st, comp = [f], []
    seen.add(f.index)
    while st:
        x = st.pop(); comp.append(x)
        for e in x.edges:
            for g in e.link_faces:
                if g.index not in seen:
                    seen.add(g.index); st.append(g)
    comps.append(comp)
comps.sort(key=len, reverse=True)
small = [f for c in comps[1:] if len(c) < 0.002 * len(bm.faces) for f in c]
bmesh.ops.delete(bm, geom=small, context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
uvl = bm.loops.layers.uv.active


def cycles():
    """열린 경계를 순서 있는 고리(정점 차례)로 — 꼭짓점에 경계가 넷 이상 모이면 아무 쪽으로 이어 가며 끊어 낸다."""
    left = {e for e in bm.edges if e.is_boundary}
    out = []
    while left:
        e0 = left.pop()
        a, b = e0.verts
        cyc, cur, prev = [a, b], b, e0
        while True:
            nxt = [e for e in cur.link_edges if e in left]
            if not nxt:
                break
            e = nxt[0]
            left.discard(e)
            cur = e.other_vert(cur)
            if cur is cyc[0]:
                break
            cyc.append(cur)
        if len(cyc) >= 3:
            out.append(cyc)
    return out


def fill_cycle(cyc):
    """순서 있는 경계 고리를 가운데 점 부채로 막고 잘게 나눠 펴고 부풀린다. (둘레, 둘레 정점, 안 정점) 을 돌려준다."""
    n = len(cyc)
    rc = sum((v.co for v in cyc), Vector()) / n
    rn = sum((v.normal for v in cyc), Vector())
    rn = rn.normalized() if rn.length > 1e-9 else Vector((0, 0, 1))
    rad = max((v.co - rc).length for v in cyc)
    per = sum((cyc[k].co - cyc[(k + 1) % n].co).length for k in range(n))
    ringco = [v.co.copy() for v in cyc]
    # 감김: 경계 모서리의 기존 면이 a → b 로 쓰면 새 면은 b → a
    e01 = next((e for e in cyc[0].link_edges if e.other_vert(cyc[0]) is cyc[1]), None)
    fwd = True
    if e01 and e01.link_faces:
        for l in e01.link_faces[0].loops:
            if l.vert is cyc[0] and l.link_loop_next.vert is cyc[1]:
                fwd = False
    c = bm.verts.new(rc)
    newf = []
    for k in range(n):
        a, b = cyc[k], cyc[(k + 1) % n]
        try:
            f = bm.faces.new((a, b, c) if fwd else (b, a, c))
            newf.append(f)
        except ValueError:
            pass
    before = set(bm.faces) - set(newf)
    avg = per / n
    for _ in range(5):
        fill = [f for f in bm.faces if f not in before]
        fs = set(fill)
        long_e = [e for e in {e for f in fill for e in f.edges} if len(e.link_faces) == 2 and all(g in fs for g in e.link_faces) and e.calc_length() > 2.0 * avg]
        if not long_e:
            break
        bmesh.ops.subdivide_edges(bm, edges=long_e, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if f not in before and len(f.verts) > 3])
    fill = [f for f in bm.faces if f not in before]
    ringset = set(cyc)
    inner = list({v for f in fill for v in f.verts if v not in ringset})
    for _ in range(FAIR):
        newco = {}
        for v in inner:
            nb = [e.other_vert(v).co for e in v.link_edges]
            newco[v] = sum(nb, Vector()) / len(nb)
        for v, cc in newco.items():
            v.co = cc
    for v in inner:
        dmin = min((v.co - r).length for r in ringco)
        t = min(1.0, dmin / max(rad * 0.5, 1e-6))
        v.co += rn * BULGE * rad * 0.5 * (1 - (1 - t) ** 2)
    near = [f for f in bm.faces if f in before and any(v in ringset for v in f.verts)]
    if near:
        kd2 = KDTree(len(near))
        for k, f in enumerate(near):
            kd2.insert(f.calc_center_median(), k)
        kd2.balance()
        for f in fill:
            _, k, _ = kd2.find(f.calc_center_median())
            c_ = sum((l[uvl].uv for l in near[k].loops), Vector((0, 0))) / len(near[k].loops)
            for l in f.loops:
                l[uvl].uv = c_
    return (round(per, 3), n, len(inner))


report = []
crotch_note = []
skipped = 0
done = set()
while True:
    # 고리를 하나 막을 때마다 다시 찾는다(앞 고리를 막으며 bmesh 참조가 바뀐다)
    cand = []
    for cyc in cycles():
        k_ = frozenset(tuple(round(c, 5) for c in v.co) for v in cyc)
        if k_ not in done:
            cand.append((k_, cyc))
    if not cand:
        break
    k_, cyc = cand[0]
    done.add(k_)
    if sum(tuple(round(c, 6) for c in v.co) in cutkey for v in cyc) < 0.5 * len(cyc):
        if "--crotch" not in argv:
            skipped += 1      # 날개 떼기와 상관없는 고리(사타구니 가르기 틈 등)는 둔다
            continue
        # 사타구니 가르기 틈(③): 두 다리를 잇지 않게 왼 · 오로 나눠 따로 막는다(메인 12-02 — 할시온 배 구멍과 같은 기준, 나는 자세에서 아래가 보임).
        # 정점마다 다리 무게(.L/.R), 몸이면 x 부호 → 다수결로 다듬어 왼 줄 · 오 줄 둘 → 각각 부채(두 부채는 앞 · 뒤 두 끝을 잇는 한 모서리만 나눈다)
        nleg = sum(1 for v in cyc if wleg[kd.find(v.co)[1]] != 0)
        if nleg == 0:   # 다리 정점이 없는 고리 = 두 허벅지를 따로 막은 뒤 남은 배 쪽 구멍 — 통째로 막아도 다리를 잇지 않는다
            report.append(fill_cycle(cyc)); crotch_note.append(f"배 쪽 구멍(다리 정점 0 · {len(cyc)} 정점) 통째로 막음")
            continue
        lab = []
        for v in cyc:
            g_ = wleg[kd.find(v.co)[1]]
            lab.append(g_ if g_ != 0 else (1 if v.co.x >= 0 else -1))
        n_ = len(cyc)
        for _ in range(3):
            lab = [1 if sum(lab[(k + d) % n_] for d in range(-3, 4)) >= 0 else -1 for k in range(n_)]
        starts = [k for k in range(n_) if lab[k] != lab[k - 1]]
        if len(starts) != 2:
            report.append(fill_cycle(cyc)); crotch_note.append(f"나눔 실패(바뀜 {len(starts)}) — 통째로 막음")
            continue
        p_, q_ = starts
        ch1 = [cyc[(p_ + k) % n_] for k in range((q_ - p_) % n_ + 1)]
        ch2 = [cyc[(q_ + k) % n_] for k in range((p_ - q_) % n_ + 1)]
        for ch in (ch1, ch2):
            if len(ch) >= 3:
                report.append(fill_cycle(ch))
        crotch_note.append(f"왼 · 오 줄 {len(ch1)} · {len(ch2)} 정점으로 나눠 막음")
        continue
    report.append(fill_cycle(cyc))
# 남은 아주 작은 틈(둘레 < 2 cm — 정점 둘 · 셋짜리 갈라진 모서리)은 경계 정점끼리 붙인다
for _ in range(3):
    tiny = [e for e in bm.edges if e.is_boundary]
    if not tiny or len(tiny) > 6 or sum(e.calc_length() for e in tiny) > 0.05:
        break
    bmesh.ops.remove_doubles(bm, verts=list({v for e in tiny for v in e.verts}), dist=max(e.calc_length() for e in tiny) + 1e-4)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-7)
nb_left = sum(1 for e in bm.edges if e.is_boundary)
bm.normal_update()
bm.to_mesh(me)
bm.free()
for p in me.polygons:
    p.use_smooth = True
body = os.path.join(OUTD, f"SM_{NAME}_body.glb")
bpy.ops.object.select_all(action="DESELECT")
o.select_set(True)
bpy.ops.export_scene.gltf(filepath=body, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True)
print(f"[detach] body: 떨어진 조각 {len(small)} 면 지움 · 어깨 고리 {len(report)} 막음 (둘레 m · 둘레 정점 · 안 정점) {report} · 날개와 상관없는 고리 {skipped} 둠 {crotch_note} · 남은 열린 경계 {nb_left} → {body}")
json.dump(dict(loops=report, open_edges=nb_left), open(os.path.join(OUTD, f"SM_{NAME}_detach.json"), "w"))

"""젬냥 판 S 리깅 — 네발 공용 뼈대 + 날개 묶음 + 젬냥 덧뼈(docs/art/mascot-3d.md 「리깅」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b -P art/mascot/blender_gemew_rig.py -- <SM_Gemew_S.blend> <결과 폴더>

결과: <결과 폴더>/SK_Gemew_rig.blend(동작 스크립트 입력) · SK_Gemew_rig.glb(동작 없음 — 확인용).

뼈 이름 = 생물 3D 네발 공용 뼈대(art/tools/blender_rigify_quadruped.py — Rigify 늑대 메타리그 이름, 31 뼈)를 그대로 쓰고
(동작 리타깃 · 공용 동작 스크립트가 그대로 붙는다), 그 위에 덧뼈를 더한다:
- 꼬리 끝 tail_tip · .001 · .002(공용 꼬리 넷 spine.003 ~ spine 뒤 — 젬냥 꼬리는 일곱 마디)
- 날개 묶음(docs/art/creature-3d.md 「날개 달린 네발」): wing<번호>.<L|R> · .001 · .002(뿌리 → 끝 앞 가장자리) + wing<번호>_fan.<L|R>(뒤 가장자리 펼침).
  번호는 위에서 아래로 1 · 2 · 3(볼퍼팅어처럼 한 쌍인 종은 wing1 만).
- 귀 ear.<L|R> · .001 · .002 + ear_membrane.<L|R>, 꼬리 지느러미 tail_fin.<L|R> · .001
- 얼굴 jaw · lips.<L|R>(입꼬리) · cheek.<L|R> · lid.T.<L|R> · lid.B.<L|R>(눈꺼풀 — 둘레 털을 가운데로 모아 덮는다) · eye.<L|R>(눈알을 안으로),
  whisker.<L|R>(주둥이 수염) · brow_whisker.<L|R>(눈썹 수염), mouth_socket(변형 없음 — 물어 오기 물건 자리)
가중치: 몸 = 복셀로 닫은 대리 메시에서 뼈 열 → 가까운 면 보간으로 옮김. 막 · 수염 · 얼굴은 모양에서 바로 계산(뼈 열은 막 · 얼굴 작은 뼈에 안 맞는다).
등 한가운데 세로 막 둘 · 꼬리 위 세로 막 하나는 지운다 — 시트 옆모습의 날개 · 지느러미 겹침을 Tripo 가 몸 한가운데 세로 판으로 만든 것(콘셉트 앞 · 뒤에 없음).
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[1] if len(argv) > 1 else os.path.dirname(bpy.data.filepath)
os.makedirs(OUT, exist_ok=True)

PROXY_VOXEL = 0.006      # 몸 대리 메시 복셀(m)
PROXY_FACES = 40000
SAIL_X = 0.02            # 가운데 세로 막: 가운데 |x| 아래 · x 폭 아래
TAIL_BONES = 12  # 공용 꼬리 넷 + tail_tip 여덟 — 털찐 고양이 꼬리처럼 둥글게 휘게(사용자 12-01 「꼬리가 완전 덩어리 진 느낌」, 처음 7)
# 머리 둘레 털 지느러미 펴기(메인 「귀 둘레 먹빛 털 줄과 볼 아래 몇 줄은 리깅하면서 같이 손봐 주세요」, 2026-12-01):
# 형상만 그린 진단에서도 보이는 줄 = 귀 밑동 · 볼 아래의 얇은 털 지느러미(정리 단계 대역 누름보다 커서 남음 — 정리 단계 HEAD_FIN 시도는 거의 안 바뀜).
# 머리 가운데에서 FIN_R 안, 두께 FIN_T 아래이거나 몸 표면에서 FIN_SPIKE 넘게 솟은 자리(+ 한 고리)를 이웃 평균으로 FIN_ITERS 번 편다. 눈 · 코 · 수염은 뺀다.
FIN_R, FIN_T, FIN_SPIKE, FIN_ITERS = 0.13, 0.004, 0.002, 40


def log(*a):
    print("[rig]", *a, flush=True)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


scene = bpy.context.scene
obj = next(o for o in scene.objects if o.type == "MESH" and o.name.startswith("SM_Gemew"))
for o in list(scene.objects):
    if o is not obj:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = obj.data
MAT = {m.name: i for i, m in enumerate(me.materials)}
BODY, MEMB, WHISK = MAT["M_Gemew_Body"], MAT["M_Gemew_Membrane"], MAT["M_Gemew_Whisker"]


def islands(bm, mat_index):
    faces = [f for f in bm.faces if f.material_index == mat_index]
    fs, seen, out = set(faces), set(), []
    for f in faces:
        if f in seen:
            continue
        st, comp = [f], []
        seen.add(f)
        while st:
            g = st.pop()
            comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h in fs and h not in seen:
                        seen.add(h)
                        st.append(h)
        out.append(comp)
    return sorted(out, key=len, reverse=True)


# 1. 가운데 세로 막 지우기 ─────────────────────────────
bm = bmesh.new()
bm.from_mesh(me)
kill = []
for comp in islands(bm, MEMB) + islands(bm, BODY)[1:]:
    vs = {v for f in comp for v in f.verts}
    xs = [v.co.x for v in vs]
    thin_x = 0.03 if comp[0].material_index == MEMB else 0.012  # 몸 재질은 세로 막 밑동 띠(등 한가운데)만
    # 막 재질은 크기와 상관없이(메인 12-02 2 차 — 20 면 이하 조각이 꼬리 끝 가운데에 남아 걸을 때 유리 가시처럼 솟아 보였다), 몸 재질은 20 면 넘는 띠만
    if abs(sum(xs) / len(xs)) < SAIL_X and max(xs) - min(xs) < thin_x and (len(comp) > 20 or comp[0].material_index == MEMB):
        kill += comp
        c = sum((v.co for v in vs), Vector()) / len(vs)
        log("가운데 세로 막 지움", len(comp), "면 · 가운데", tuple(round(x, 3) for x in c))
bmesh.ops.delete(bm, geom=kill, context="FACES")
loose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=loose, context="VERTS")
log("떠도는 정점 지움", len(loose))
bm.verts.index_update()
bm.faces.index_update()
main_body = set()
_bi = islands(bm, BODY)
for v in {v for f in _bi[0] for v in f.verts}:
    main_body.add(v.index)
stray_islands = [sorted({v.index for f in c for v in f.verts}) for c in _bi[1:]]
log("몸 덩어리", [len(c) for c in _bi])
bm.to_mesh(me)
bm.free()
me.update()

# 2. 자리 재기 ─────────────────────────────────────
n = len(me.vertices)
co = np.empty(n * 3, np.float32)
me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3).astype(np.float64)
pmat = np.empty(len(me.polygons), np.int32)
me.polygons.foreach_get("material_index", pmat)
vmat = np.full(n, -1, np.int32)
for p in me.polygons:
    for vi in p.vertices:
        vmat[vi] = p.material_index
body = vmat == BODY
# 색(눈 · 코 찾기)
img = next(nd.image for nd in me.materials[BODY].node_tree.nodes if nd.type == "TEX_IMAGE" and nd.image and "_D" in nd.image.name)
W, H = img.size
px = np.empty(W * H * 4, np.float32)
img.pixels.foreach_get(px)
px = px.reshape(H, W, 4)
luv = np.empty(len(me.loops) * 2, np.float32)
me.uv_layers.active.data.foreach_get("uv", luv)
lv = np.empty(len(me.loops), np.int64)
me.loops.foreach_get("vertex_index", lv)
vuv = np.zeros((n, 2), np.float32)
vuv[lv] = luv.reshape(-1, 2)
col = px[np.clip((vuv[:, 1] * H).astype(int), 0, H - 1), np.clip((vuv[:, 0] * W).astype(int), 0, W - 1), :3]
del px

head_zone = body & (co[:, 1] < -0.36) & (co[:, 2] > 0.45) & (co[:, 2] < 0.65)
yellow = head_zone & (col[:, 0] > 0.45) & (col[:, 1] > 0.25) & (col[:, 2] < 0.6 * col[:, 1]) & (col[:, 0] - col[:, 2] > 0.25)
EYE = {}
for s, sg in (("L", 1), ("R", -1)):
    m = yellow & (co[:, 0] * sg > 0.015)
    EYE[s] = co[m].mean(0)
    EYE[s + "r"] = float(np.percentile(np.linalg.norm(co[m] - EYE[s], axis=1), 95))
eye_c = (EYE["L"] + EYE["R"]) / 2
front = body & (np.abs(co[:, 0]) < 0.006) & (co[:, 2] > eye_c[2] - 0.08) & (co[:, 2] < eye_c[2])
NOSE = co[front][np.argmin(co[front][:, 1])]
MOUTH = NOSE + [0, 0.012, -0.028]
log("눈 L", EYE["L"].round(3), "R", EYE["R"].round(3), "반지름", round(EYE["Lr"], 4), "· 코", NOSE.round(3))

# 2b. 머리 둘레 털 지느러미 펴기 ────────────────────────
headc0 = np.array([0, eye_c[1] + 0.055, eye_c[2] - 0.01])
_, wid = np.unique(np.round(co / 1e-6).astype(np.int64), axis=0, return_inverse=True)
wid = wid.ravel()
nw = wid.max() + 1
me.calc_loop_triangles()
tri = np.array([t.vertices[:] for t in me.loop_triangles])
ttri_body = tri[vmat[tri[:, 0]] == BODY]
wt_ = wid[ttri_body]
ed = np.unique(np.sort(np.concatenate([wt_[:, [0, 1]], wt_[:, [1, 2]], wt_[:, [0, 2]]]), axis=1), axis=0)
ed = ed[ed[:, 0] != ed[:, 1]]
deg = np.bincount(ed[:, 0], minlength=nw) + np.bincount(ed[:, 1], minlength=nw)


def nmean(x):
    out = np.empty_like(x)
    for c in range(x.shape[1]):
        out[:, c] = np.bincount(ed[:, 0], weights=x[ed[:, 1], c], minlength=nw) + np.bincount(ed[:, 1], weights=x[ed[:, 0], c], minlength=nw)
    return out / np.maximum(deg, 1)[:, None]


cnt = np.bincount(wid, minlength=nw)
cw = np.stack([np.bincount(wid, weights=co[:, c], minlength=nw) for c in range(3)], 1) / np.maximum(cnt, 1)[:, None]
bw = np.bincount(wid, weights=body.astype(float), minlength=nw) > 0
zone = bw & (np.linalg.norm(cw - headc0, axis=1) < FIN_R)
for s in "LR":
    zone &= np.linalg.norm(cw - EYE[s], axis=1) > EYE[s + "r"] * 1.6
zone &= np.linalg.norm(cw - NOSE, axis=1) > 0.014
fn = np.cross(co[ttri_body[:, 1]] - co[ttri_body[:, 0]], co[ttri_body[:, 2]] - co[ttri_body[:, 0]])
nor = np.zeros((nw, 3))
for k in range(3):
    np.add.at(nor, wt_[:, k], fn)
nor /= np.maximum(np.linalg.norm(nor, axis=1), 1e-12)[:, None]
_bvh = BVHTree.FromPolygons([tuple(map(float, v)) for v in co], ttri_body.tolist())
thin = np.zeros(nw, bool)
for i in np.where(zone)[0]:
    p, d = cw[i], nor[i]
    h = _bvh.ray_cast(Vector(tuple(p - d * 1e-5)), Vector(tuple(-d)), FIN_T)
    thin[i] = h[0] is not None
sm = cw.copy()
for _ in range(20):
    sm += 0.5 * (nmean(sm) - sm)
spike = zone & (np.linalg.norm(cw - sm, axis=1) > FIN_SPIKE)
sel = zone & (thin | spike)
ring = np.zeros(nw, bool)
ring[ed[sel[ed[:, 0]], 1]] = True
ring[ed[sel[ed[:, 1]], 0]] = True
sel |= ring & zone
c0 = cw.copy()
for _ in range(FIN_ITERS):
    cw[sel] += 0.5 * (nmean(cw)[sel] - cw[sel])
moved = np.linalg.norm(cw - c0, axis=1)
# 정리 단계가 넣은 매끄러운 노멀(꼭짓점마다 저장)은 옛 모양 것이라 편 자리에서 얼룩이 된다 → 편 자리만 새로(매끄럽게 한 복사본 노멀 0.85 + 제 노멀)
ln = np.empty(len(me.loops) * 3, np.float32)
me.corner_normals.foreach_get("vector", ln)
ln = ln.reshape(-1, 3).astype(np.float64)
co = np.where(body[:, None], cw[wid], co)
me.vertices.foreach_set("co", co.astype(np.float32).ravel())
me.update()


def wnormals(x):
    f_ = np.cross(x[wt_[:, 1]] - x[wt_[:, 0]], x[wt_[:, 2]] - x[wt_[:, 0]])
    nn = np.zeros((nw, 3))
    for k in range(3):
        np.add.at(nn, wt_[:, k], f_)
    return nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]


smc = cw.copy()
for _ in range(25):
    smc += 0.5 * (nmean(smc) - smc)
nn = 0.85 * wnormals(smc) + 0.15 * wnormals(cw)
nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
lw = smoothstep(0.0, 0.001, moved)[wid[lv]][:, None] * body[lv][:, None]
ln = (1 - lw) * ln + lw * nn[wid[lv]]
ln /= np.maximum(np.linalg.norm(ln, axis=1), 1e-12)[:, None]
me.normals_split_custom_set([tuple(v) for v in ln])
me.update()
log("머리 털 지느러미 펴기: 자리", int(zone.sum()), "· 얇음", int(thin.sum()), "· 솟음", int(spike.sum()), "· 편 자리", int(sel.sum()),
    "· 움직임 평균 / 최대 mm", round(float(moved[sel].mean() * 1000), 2), "/", round(float(moved.max() * 1000), 1))

# 2c. 꼬리 끝 가운데 날 누르기(메인 12-02 2 차 — 「꼬리 밑동의 짙은 막대」) ─────────────
# 꼬리 끝 좌우 지느러미 사이, 몸 가운데(|x| < 1.2 cm)에 몸 재질의 얇은 세로 날(지느러미 밑동이 털 메시에 붙어 구워진 것)이
# 옆 털 윗선보다 4 ~ 7 cm 솟아 있었다(y 23 ~ 33 cm). 꼬리가 흔들려 날이 옆을 보면 털 덩이 위로 짙은 막대 · 가시로 보였다.
# 날 정점을 그 단면 옆 털(1.2 ~ 4.5 cm) 윗선 TIP_BLADE_SINK 아래로 누른다(털 속으로). 노멀은 위로.
TIP_BLADE_X, TIP_BLADE_Y, TIP_BLADE_SINK = 0.012, (0.215, 0.345), 0.003
_ys = np.arange(TIP_BLADE_Y[0], TIP_BLADE_Y[1] + 1e-6, 0.005)
_band = body & (np.abs(co[:, 0]) >= TIP_BLADE_X) & (np.abs(co[:, 0]) < 0.045)
_env = np.array([co[_band & (np.abs(co[:, 1] - y_) < 0.01), 2].max() if np.any(_band & (np.abs(co[:, 1] - y_) < 0.01)) else 0.0 for y_ in _ys])
_envv = np.interp(co[:, 1], _ys, _env)
_blade = body & (np.abs(co[:, 0]) < TIP_BLADE_X) & (co[:, 1] > TIP_BLADE_Y[0]) & (co[:, 1] < TIP_BLADE_Y[1]) & (co[:, 2] > _envv - TIP_BLADE_SINK)
_lift = co[_blade, 2] - (_envv[_blade] - TIP_BLADE_SINK)
co[_blade, 2] = _envv[_blade] - TIP_BLADE_SINK
me.vertices.foreach_set("co", co.astype(np.float32).ravel())
me.update()
if _blade.any():
    ln = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", ln)
    ln = ln.reshape(-1, 3).astype(np.float64)
    ln[_blade[lv]] = (0.0, 0.0, 1.0)
    me.normals_split_custom_set([tuple(v) for v in ln])
    me.update()
log("꼬리 끝 가운데 날 누르기: 정점", int(_blade.sum()), "· 내린 높이 평균 / 최대 cm",
    round(float(_lift.mean() * 100), 2) if _blade.any() else 0, "/", round(float(_lift.max() * 100), 1) if _blade.any() else 0)

low = body & (co[:, 2] < 0.03)
FEET = {}
for fr in (True, False):
    for s, sg in (("L", 1), ("R", -1)):
        m = low & ((co[:, 1] < -0.15) == fr) & (co[:, 0] * sg > 0)
        FEET[(fr, s)] = (co[m].mean(0), co[m][np.argmin(co[m][:, 1])])


def leg_center(foot, z):
    """발 기둥을 위로 따라가며 z 높이의 단면 가운데."""
    c = foot[:2].copy()
    for zz in np.arange(0.02, z + 1e-6, 0.01):
        m = body & (np.abs(co[:, 2] - zz) < 0.006) & (np.linalg.norm(co[:, :2] - c, axis=1) < 0.04)
        if m.sum() > 10:
            c = 0.5 * c + 0.5 * co[m][:, :2].mean(0)
    return np.array([c[0], c[1], z])


# 뼈 자리: 발 · 눈에서 고양이 비율로 둔다. 털 단면 가운데로 재면 가슴 갈기 · 결정 고리 때문에 어깨 · 목이 앞 · 위로 끌려
# 목 사슬이 뒤로 꺾였다(첫 판 12-01). 무게는 뼈 열이라 뼈가 몸 안에만 있으면 된다.
V = Vector
B = {}  # 이름 → (머리, 꼬리, 부모, 변형)


def add(name, head, tail, parent, deform=True):
    B[name] = (V(tuple(map(float, head))), V(tuple(map(float, tail))), parent, deform)


yf = (FEET[(True, "L")][0][1] + FEET[(True, "R")][0][1]) / 2    # 앞발 가운데 y
yh = (FEET[(False, "L")][0][1] + FEET[(False, "R")][0][1]) / 2   # 뒷발 가운데 y
hips = np.array([0, yh + 0.085, 0.26])
chest = np.array([0, yf + 0.085, 0.30])
# 척추 마디 자리(Q360 1 단계 — 고양이 요추가 길다: L7 이 흉추 뒤쪽보다 길어 허리가 크게 굽는다). 엉덩이 → 가슴을 같은 간격 넷이 아니라
# 요추 둘(spine.004 · .005)이 56 %, 흉추 둘이 44 % — 걷기 옆 굽힘 · 갤럽 접고 폄이 허리에서 일어나게
SPF = [0.0, 0.30, 0.56, 0.79, 1.0]
sp = [hips + (chest - hips) * f + [0, 0, 0.012 * math.sin(math.pi * f)] for f in SPF]  # 등이 살짝 둥글게
neck0 = np.array([0, yf - 0.005, 0.37])
headc = np.array([0, eye_c[1] + 0.055, eye_c[2] - 0.01])
neck2 = np.array([0, eye_c[1] + 0.04, eye_c[2] - 0.045])
neck1 = (neck0 + neck2) / 2 + [0, 0.008, 0]
head_top = np.array([0, eye_c[1] + 0.01, eye_c[2] + 0.09])
ground_c = np.array([0, (yf + yh) / 2, 0])
add("root", ground_c, ground_c + [0, -0.1, 0], None, False)
add("spine.004", sp[0], sp[1], "root")
add("spine.005", sp[1], sp[2], "spine.004")
add("spine.006", sp[2], sp[3], "spine.005")
add("spine.007", sp[3], sp[4], "spine.006")
add("spine.008", sp[4], neck0, "spine.007")
add("spine.009", neck0, neck1, "spine.008")
add("spine.010", neck1, neck2, "spine.009")
add("spine.011", neck2, head_top, "spine.010")
log("등 · 목", [tuple(np.round(p, 3)) for p in sp + [neck0, neck1, neck2, head_top]])

# 꼬리: 엉덩이 뒤 몸 단면 가운데를 y 로 따라가다 끝은 지느러미 뿌리로
tail_pts = [sp[0] + [0, 0.03, -0.015]]
for y in np.arange(sp[0][1] + 0.06, 0.30, 0.03):
    m = body & (np.abs(co[:, 1] - y) < 0.015) & (co[:, 2] > 0.06) & (np.abs(co[:, 0]) < 0.08)
    if m.sum() > 30:
        tail_pts.append(co[m].mean(0) * [0, 1, 1])
fin_tip_zone = body & (co[:, 1] > 0.28) & (co[:, 2] > 0.2)
tail_pts.append(co[fin_tip_zone].mean(0) * [0, 1, 1] if fin_tip_zone.sum() > 10 else tail_pts[-1] + [0, 0.03, 0.03])
tp = np.array(tail_pts)
seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(tp, axis=0), axis=1))]
at = np.linspace(0, seg[-1], TAIL_BONES + 1)
tq = np.stack([np.interp(at, seg, tp[:, k]) for k in range(3)], 1)
TAIL = ["spine.003", "spine.002", "spine.001", "spine", "tail_tip"] + [f"tail_tip.{k:03d}" for k in range(1, TAIL_BONES - 4)]
for i, nm in enumerate(TAIL):
    add(nm, tq[i], tq[i + 1], "spine.004" if i == 0 else TAIL[i - 1])
log("꼬리 길이", round(seg[-1], 3), "m · 끝", tq[-1].round(3))

# 다리(고양이: 앞 = 어깨뼈 · 위팔 · 아래팔 · 발 · 발가락, 뒤 = 허벅지 · 정강이 · 발허리 · 발가락).
# 발목 아래는 발 기둥 단면으로, 위 마디는 발 가운데에서 고양이 비율(팔꿈치 뒤 · 무릎 앞 · 발뒤꿈치 뒤)로.
for s, sg in (("L", 1), ("R", -1)):
    fc, tip = FEET[(True, s)]
    wrist = leg_center(fc, 0.055)
    x = wrist[0]
    elbow = np.array([x, fc[1] + 0.035, 0.155])
    shj = np.array([x * 0.95, fc[1] + 0.015, 0.25])
    ball = np.array([fc[0], fc[1] - 0.005, 0.016])
    add(f"shoulder.{s}", [sg * 0.025, fc[1] + 0.06, 0.33], shj, "spine.008")
    add(f"front_thigh.{s}", shj, elbow, f"shoulder.{s}")
    add(f"front_shin.{s}", elbow, wrist, f"front_thigh.{s}")
    add(f"front_foot.{s}", wrist, ball, f"front_shin.{s}")
    add(f"front_toe.{s}", ball, [tip[0], tip[1] + 0.006, 0.006], f"front_foot.{s}")
    fc, tip = FEET[(False, s)]
    x = leg_center(fc, 0.05)[0]
    hock = np.array([x, fc[1] + 0.045, 0.07])
    knee = np.array([x, fc[1] - 0.005, 0.15])
    hj = np.array([x * 0.95, fc[1] + 0.065, 0.22])
    ball = np.array([fc[0], fc[1] - 0.005, 0.016])
    add(f"thigh.{s}", hj, knee, "spine.004")
    add(f"shin.{s}", knee, hock, f"thigh.{s}")
    add(f"foot.{s}", hock, ball, f"shin.{s}")
    add(f"toe.{s}", ball, [tip[0], tip[1] + 0.006, 0.006], f"foot.{s}")

# 귀: 몸 귀(머리 위 바깥) 밑동 → 끝
EAR = {}
for s, sg in (("L", 1), ("R", -1)):
    m = body & (co[:, 0] * sg > 0.02) & (co[:, 2] > eye_c[2] + 0.05) & (co[:, 1] < eye_c[1] + 0.2)
    tipp = co[m][np.argsort(-co[m][:, 2])[:30]].mean(0)
    basem = m & (co[:, 2] < eye_c[2] + 0.075)
    base = co[basem].mean(0)
    base[2] = eye_c[2] + 0.06
    EAR[s] = (base, tipp)
    pts = [base + (tipp - base) * k / 3 for k in range(4)]
    add(f"ear.{s}", pts[0], pts[1], "spine.011")
    add(f"ear.{s}.001", pts[1], pts[2], f"ear.{s}")
    add(f"ear.{s}.002", pts[2], pts[3], f"ear.{s}.001")

# 얼굴
jaw_h = np.array([0, MOUTH[1] + 0.055, MOUTH[2] + 0.004])
add("jaw", jaw_h, [0, MOUTH[1] - 0.004, MOUTH[2] - 0.012], "spine.011")
add("mouth_socket", [0, MOUTH[1] - 0.008, MOUTH[2] - 0.006], [0, MOUTH[1] - 0.03, MOUTH[2] - 0.006], "jaw", False)
for s, sg in (("L", 1), ("R", -1)):
    corner = MOUTH + [sg * 0.017, 0.010, 0.002]
    add(f"lips.{s}", corner + [0, 0.012, 0], corner, "spine.011")
    ck = MOUTH + [sg * 0.038, 0.028, 0.016]
    add(f"cheek.{s}", ck + [0, 0.015, 0], ck + [sg * 0.01, 0, 0], "spine.011")
    e = EYE[s]
    add(f"lid.T.{s}", e + [0, 0.02, EYE[s + "r"] * 0.6], e + [0, 0.0, EYE[s + "r"] * 0.6], "spine.011")
    add(f"lid.B.{s}", e + [0, 0.02, -EYE[s + "r"] * 0.6], e + [0, 0.0, -EYE[s + "r"] * 0.6], "spine.011")
    add(f"eye.{s}", e + [0, 0.02, 0], e, "spine.011")

# 3. 막 · 수염 덩어리 ───────────────────────────────
bm = bmesh.new()
bm.from_mesh(me)
memb = []
for comp in islands(bm, MEMB):
    vi = np.array(sorted({v.index for f in comp for v in f.verts}))
    memb.append(vi)
whisk = []
for comp in islands(bm, WHISK):
    whisk.append(np.array(sorted({v.index for f in comp for v in f.verts})))
bm.free()
big = [m for m in memb if len(m) > 800]
small = [m for m in memb if len(m) <= 800]


def dist_line(p, a, b):
    d = b - a
    t = np.clip(((p - a) @ d) / (d @ d), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * d), axis=1)


WINGS, EARM, FINS = [], {}, {}
for vi in big:
    P = co[vi]
    c = P.mean(0)
    s = "L" if c[0] > 0 else "R"
    if c[1] > 0.2:  # 꼬리 지느러미
        FINS[s] = vi
    elif c[2] > eye_c[2] + 0.03 and abs(c[0]) < 0.2:  # 귀 막
        EARM[s] = vi
    else:
        WINGS.append((s, c[2], vi))
order = {}
for s in "LR":
    ws = sorted([w for w in WINGS if w[0] == s], key=lambda w: -w[1])
    for k, w in enumerate(ws):
        order[(s, k + 1)] = w[2]
log("날개", sorted(order), "· 귀 막", sorted(EARM), "· 지느러미", sorted(FINS), "· 작은 막 조각", len(small), "· 수염", len(whisk))

WINGB = {}
for (s, k), vi in order.items():
    P = co[vi]
    root = P[np.argsort(np.abs(P[:, 0]))[:40]].mean(0)  # 몸 쪽 끝
    tip = P[np.argmax(np.linalg.norm(P - root, axis=1))]
    lead = (tip - root) / np.linalg.norm(tip - root)
    perp = (P - root) - ((P - root) @ lead)[:, None] * lead
    trail = P[np.argmax(np.linalg.norm(perp, axis=1))]
    nm = f"wing{k}.{s}"
    pts = [root + (tip - root) * j / 3 for j in range(4)]
    add(nm, pts[0], pts[1], "spine.008")
    add(nm + ".001", pts[1], pts[2], nm)
    add(nm + ".002", pts[2], pts[3], nm + ".001")
    add(f"wing{k}_fan.{s}", root, root + (trail - root) * 0.66, "spine.008")
    WINGB[(s, k)] = (root, tip, trail)
# 옷 자리(Q332 「제안대로」 2026-12-02) — 옷 = 같은 뼈대를 따르는 작은 메시(모자 · 목도리 · 리본 · 망토 · 방울). 변형 없는 뼈 넷(이름에 점 없음 —
# 언리얼이 점을 밑줄로 바꾸므로 붙일 컴포넌트가 이름 그대로 쓰게). 젬냥 뼈 이름 90 은 그대로 두고 더하기만 한다. 날개 여섯 · 결정 고리를 가리지 않는 자리:
#   outfit_hat  — 머리 위(두 귀 밑동 사이 정수리 겉면), 부모 spine.011
#   outfit_neck — 목 둘레 가운데(목도리 · 리본 · 방울 고리 가운데), 부모 spine.009
#   outfit_back — 등 겉면, 날개 뿌리(가장 뒤 뿌리)보다 7 cm 뒤 — 망토 뿌리, 부모 그 자리 척추 마디
#   outfit_tail — 꼬리 둘째 마디 머리(리본), 부모 spine.002
# 망토처럼 몸을 따라 휘어야 하는 옷은 이 뼈에 붙이지 않고 젬냥 메시처럼 무게를 받는다: 망토 = spine.005 · spine.006 · spine.007(등) + 끝자락 spine.003(꼬리 밑동).
def _top(y, w=0.02):
    m = body & (np.abs(co[:, 0]) < w) & (np.abs(co[:, 1] - y) < w)
    return float(co[m, 2].max()) if m.sum() else None


_hy = float(np.mean([EAR[k][0][1] for k in EAR]))  # 두 귀 밑동 사이(정수리) — 머리 뼈 끝(이마)은 앞에 치우쳤다
_hz = _top(_hy, 0.012)
hat = np.array([0.0, _hy, _hz if _hz else B["spine.011"][1][2]])
add("outfit_hat", hat, hat + [0, 0, 0.04], "spine.011", False)
_n = B["spine.009"][1]
add("outfit_neck", [0.0, _n[1], _n[2]], [0.0, _n[1] - 0.04, _n[2] - 0.01], "spine.009", False)
_wy = max(r[1] for r, _t, _tr in WINGB.values()) + 0.07  # 날개 뿌리(가장 뒤)보다 7 cm 뒤 — 3 cm 는 위 날개 뿌리 위였다
_bz = _top(_wy)
_par = min(("spine.005", "spine.006", "spine.007", "spine.008"), key=lambda n: abs(0.5 * (B[n][0][1] + B[n][1][1]) - _wy))
back = np.array([0.0, _wy, _bz if _bz else 0.33])
add("outfit_back", back, back + [0, 0.04, 0], _par, False)
_t = B["spine.002"][0]
add("outfit_tail", [0.0, _t[1], _t[2]], [0.0, _t[1] + 0.03, _t[2]], "spine.002", False)
log("옷 자리", {n: tuple(np.round(np.array(B[n][0]), 3)) for n in ("outfit_hat", "outfit_neck", "outfit_back", "outfit_tail")}, "· 망토 뿌리 부모", _par)
# 도움 뼈(2 단계 무게 손질 2 차 — 메인 12-03 (가)): 다리 ↔ 몸통 · 꼬리 ↔ 몸통 이음 띠 털이 크게 도는 허벅지 · 위팔 · 든 꼬리에 끌려 늘었다 —
# 「붙은 뼈의 돎을 반만 따라 도는 뼈」를 같은 자리 · 같은 쉰 방향(반 길이)으로 두고 이음 띠 무게를 그리로 옮긴다. 변형 뼈 다섯, 이름 앞머리 hlp_
# (옷 자리 outfit_* · 다리 찾기 이름과 섞이지 않게). 동작 값은 블렌더 동작 스크립트가 프레임마다 구워 넣는다(언리얼은 따로 계산 안 함):
#   hlp_hip.L · R  — 허벅지(thigh) 돎의 HELP_K 몫, 부모 = 허벅지 부모(spine.004)
#   hlp_sho.L · R  — 위팔(front_thigh) 돎의 몫, 부모 = 어깨뼈(shoulder)
#   hlp_tail       — 꼬리 앞 세 마디(spine.003 → spine.001)를 합한 돎의 몫, 부모 = spine.004, 자리 = 꼬리 첫 마디
# 시험 결과(12-03): 늘음이 줄지 않았다(트롯 2.22 → 2.20 · 갤럽 2.41 → 2.42 · 날기 4.33 → 4.56) — 남은 늘음은 무게 섞기가 아니라 굽힘 자체라
# 같은 자리에서 주 뼈만 도움 뼈로 바뀌었다. 그래서 기본은 끔(GEMEW_HELP_W=0 — 뼈도 더하지 않음, 뼈 95). 켜려면 GEMEW_HELP_W=1
HELP_W = float(os.environ.get("GEMEW_HELP_W", "0"))
HELPERS = {}  # 이름 → (따르는 끝 뼈, 쉰 자리를 베낀 뼈)
for s in ("LR" if HELP_W > 0 else ""):
    for hn, tn in ((f"hlp_hip.{s}", f"thigh.{s}"), (f"hlp_sho.{s}", f"front_thigh.{s}")):
        h_, t_, p_, _d = B[tn]
        add(hn, h_, np.array(h_) + (np.array(t_) - np.array(h_)) * 0.5, p_, True)
        HELPERS[hn] = (tn, tn)
if HELP_W > 0:
    h_, t_, p_, _d = B[TAIL[0]]
    add("hlp_tail", h_, np.array(h_) + (np.array(t_) - np.array(h_)) * 0.5, p_, True)
    HELPERS["hlp_tail"] = (TAIL[2], TAIL[0])
    log("도움 뼈", list(HELPERS))
for s, vi in EARM.items():
    P = co[vi]
    base, tipp = EAR[s]
    out = P[np.argmax(dist_line(P, base, tipp))]
    add(f"ear_membrane.{s}", base, base + (out - base) * 0.7, f"ear.{s}")
for s, vi in FINS.items():
    P = co[vi]
    root = P[np.argmin(np.linalg.norm(P - tq[-2], axis=1))]
    tip = P[np.argmax(np.linalg.norm(P - root, axis=1))]
    mid = root + (tip - root) * 0.45
    add(f"tail_fin.{s}", root, mid, TAIL[-1])
    add(f"tail_fin.{s}.001", mid, tip, f"tail_fin.{s}")
WH = {}
for vi in whisk:
    P = co[vi]
    c = P.mean(0)
    s = "L" if c[0] > 0 else "R"
    kind = "brow_whisker" if c[2] > eye_c[2] - 0.02 else "whisker"
    WH.setdefault((kind, s), []).append(vi)
for (kind, s), lst in WH.items():
    allv = np.concatenate(lst)
    P = co[allv]
    root = P[np.argsort(np.abs(P[:, 0]))[: max(4, len(P) // 10)]].mean(0)
    tip = P[np.argsort(-np.abs(P[:, 0]))[: max(4, len(P) // 10)]].mean(0)
    add(f"{kind}.{s}", root, tip, "spine.011")

# 4. 뼈대 만들기 ────────────────────────────────────
arm_data = bpy.data.armatures.new("Armature")
arm = bpy.data.objects.new("Armature", arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm_data.edit_bones
for nm, (h, t, p, d) in B.items():
    b = eb.new(nm)
    b.head, b.tail = h, t
    if (t - h).length < 1e-4:
        b.tail = h + V((0, 0, 0.01))
    b.use_deform = d
for nm, (h, t, p, d) in B.items():
    if p:
        eb[nm].parent = eb[p]
        eb[nm].use_connect = False
# 굴림(roll): 옆으로 휘는 뼈가 같은 축을 쓰게 — 몸 · 다리 · 꼬리는 Z 위, 날개는 날개 판 노멀
for b in eb:
    b.align_roll(V((0, 0, 1)))
bpy.ops.object.mode_set(mode="OBJECT")
log("뼈", len(B), "개(변형", sum(1 for v in B.values() if v[3]), ")")

# 5. 몸 가중치: 대리 메시 뼈 열 → 옮김 ─────────────────────
BODY_BONES = ["spine.004", "spine.005", "spine.006", "spine.007", "spine.008", "spine.009", "spine.010", "spine.011"] + TAIL + \
    [f"{p}.{s}" for s in "LR" for p in ("shoulder", "front_thigh", "front_shin", "front_foot", "front_toe", "thigh", "shin", "foot", "toe",
                                         "ear", "ear", "ear")]
BODY_BONES = list(dict.fromkeys(BODY_BONES + [f"ear.{s}.00{k}" for s in "LR" for k in (1, 2)]))
proxy_me = bpy.data.meshes.new("proxy")
bm = bmesh.new()
bm.from_mesh(me)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != BODY], context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.to_mesh(proxy_me)
bm.free()
proxy = bpy.data.objects.new("proxy", proxy_me)
scene.collection.objects.link(proxy)
bpy.context.view_layer.objects.active = proxy
rm = proxy.modifiers.new("rm", "REMESH")
rm.mode, rm.voxel_size = "VOXEL", PROXY_VOXEL
bpy.ops.object.modifier_apply(modifier="rm")
dec = proxy.modifiers.new("dec", "DECIMATE")
dec.ratio = min(1.0, PROXY_FACES / max(1, len(proxy.data.polygons)))
bpy.ops.object.modifier_apply(modifier="dec")
log("대리 메시 면", len(proxy.data.polygons))
# 몸 뼈만 변형으로 두고 뼈 열
saved = {b.name: b.use_deform for b in arm_data.bones}
for b in arm_data.bones:
    b.use_deform = b.name in BODY_BONES
bpy.ops.object.select_all(action="DESELECT")
proxy.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
for b in arm_data.bones:
    b.use_deform = saved[b.name]
pn = len(proxy.data.vertices)
gidx = {g.index: g.name for g in proxy.vertex_groups}
names = list(B.keys())
col_of = {nm: i for i, nm in enumerate(names)}
PW = np.zeros((pn, len(names)))
for v in proxy.data.vertices:
    for g in v.groups:
        PW[v.index, col_of[gidx[g.group]]] = g.weight
empty = int((PW.sum(1) < 1e-6).sum())
log("대리 뼈 열 빈 정점", empty, "/", pn)
if empty:  # 빈 정점은 이웃 평균으로 메움
    pe = np.array([(e.vertices[0], e.vertices[1]) for e in proxy.data.edges])
    for _ in range(50):
        z = PW.sum(1) < 1e-6
        if not z.any():
            break
        acc = np.zeros_like(PW)
        np.add.at(acc, pe[:, 0], PW[pe[:, 1]])
        np.add.at(acc, pe[:, 1], PW[pe[:, 0]])
        PW[z] = acc[z]
PW /= np.maximum(PW.sum(1, keepdims=True), 1e-9)
# 옮김: 가까운 면 무게중심 보간
pco = np.array([v.co[:] for v in proxy.data.vertices])
ptri = []
pm = proxy.data
pm.calc_loop_triangles()
ptri = np.array([t.vertices[:] for t in pm.loop_triangles])
bvh = BVHTree.FromPolygons([tuple(p) for p in pco], ptri.tolist())
WT = np.zeros((n, len(names)))
bi = np.where(body)[0]
for i in bi:
    loc, _, fi, _ = bvh.find_nearest(V(co[i]))
    a, b_, c_ = pco[ptri[fi]]
    p = np.array(loc)
    v0, v1, v2 = b_ - a, c_ - a, p - a
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
    den = d00 * d11 - d01 * d01
    if abs(den) < 1e-18:
        WT[i] = PW[ptri[fi][0]]
        continue
    l1 = (d11 * d20 - d01 * d21) / den
    l2 = (d00 * d21 - d01 * d20) / den
    l0 = 1 - l1 - l2
    WT[i] = np.clip(l0, 0, 1) * PW[ptri[fi][0]] + np.clip(l1, 0, 1) * PW[ptri[fi][1]] + np.clip(l2, 0, 1) * PW[ptri[fi][2]]
bpy.data.objects.remove(proxy, do_unlink=True)
# 대리 메시에서 떨어진 덩어리(날개 뿌리 곁 혹 등)는 뼈 열이 닿지 않아 0 으로 옮겨진다 — 곧바로 가장 가까운 무게 있는 몸 정점으로 메운다
# (안 메우면 매끄럽게 한 뒤 아주 작은 합이 정규화로 한 뼈 100 % 가 되어 이웃과 11 cm 벌어졌다, 12-01)
emp = bi[WT[bi].sum(1) < 1e-6]
if len(emp):
    src = bi[WT[bi].sum(1) >= 1e-6]
    kd = KDTree(len(src))
    for i, v in enumerate(src):
        kd.insert(V(co[v]), i)
    kd.balance()
    for v in emp:
        _, j, _ = kd.find(V(co[v]))
        WT[v] = WT[src[j]]
log("몸 가중치 옮김", len(bi), "정점 · 빈 정점 메움", len(emp))


def put(mask_idx, bone, f):
    """mask_idx 정점들에 bone 무게 f(0 ~ 1)를 덮어 넣고 나머지를 (1 - f) 로 줄인다."""
    j = col_of[bone]
    WT[mask_idx] *= (1 - f)[:, None]
    WT[mask_idx, j] += f


# 몸 무게를 겉면을 따라 매끄럽게(묶은 이웃 평균 WEIGHT_SMOOTH 번) — 털 지느러미 · 배 털이 밑동과 다른 뼈를 따라 벌어졌다
# (복셀 대리 메시에서 배 털과 다리가 붙어 뼈 열이 털에 다리 무게를 흘림 — 걷기 · 앉기에서 3 배 · 15 mm 넘게 벌어진 모서리 수백,
# gemew_rig_stretch.py 12-01). 다리 둘레 원통으로 자르는 시도는 다리 털을 끊어 더 나빴다.
WEIGHT_SMOOTH = 12
# 아랫다리 뼈 무게는 그 다리 기둥(위에서 본 거리) 안에서만: 배 밑 털이 네 다리 정강이 무게를 나눠 갖고(뼈 열이 늘어진 털을 타고 흘러),
# 정점마다 4 개로 자르면 이웃끼리 다른 다리를 가져 걷기에서 배가 5 cm 넘게 찢어졌다(12-01). 위에서 본 거리라 다리 털 두께는 남는다.
# 허벅지 · 위팔 기둥(2 단계에 좁혀 봄 — 나빠져 0.09 그대로): 0.09(× 1.5 까지 흐림)는 엉덩이 앞 20 cm 배 털까지 허벅지 무게(0.13 ~ 0.45)가 번져 날 때
# 뒷다리를 뒤로 뻗으면 배 털이 끌려 늘음 4.8 · 벌어짐 93(앞으로 날기). GEMEW_COLUMN_THIGH 로 바꿔 시험
_CT = float(os.environ.get("GEMEW_COLUMN_THIGH", "0.09"))  # 0.065 · 0.05 는 걷기 · 트롯 · 뛰기 · 날기 모두 더 나빠짐(무게 경계)
COLUMN_R = {"thigh": _CT, "front_thigh": _CT, "shin": 0.065, "front_shin": 0.065, "foot": 0.06, "front_foot": 0.06, "toe": 0.06, "front_toe": 0.06}
for s_ in "LR":
    for k_, r_ in COLUMN_R.items():
        nm_ = f"{k_}.{s_}"
        j_ = col_of[nm_]
        idx_ = np.where(WT[:, j_] > 0)[0]
        h_, t_ = np.array(B[nm_][0]), np.array(B[nm_][1])
        h_[2] = t_[2] = 0.0
        p_ = co[idx_].copy()
        p_[:, 2] = 0.0
        WT[idx_, j_] *= smoothstep(r_ * 1.5, r_, dist_line(p_, h_, t_))
# 귀 · 어깨뼈 무게도 제 둘레 안에서만(3D 거리) — 목 뒤 등 털 볏이 귀 · 양 어깨 무게를 나눠 가져 고개를 숙이면 6 cm 넘게 찢어졌다
NEAR_R = {"ear": 0.05, "ear.%s.001": 0.04, "ear.%s.002": 0.035, "shoulder": 0.085}
for s_ in "LR":
    for k_, r_ in NEAR_R.items():
        nm_ = (k_ % s_) if "%s" in k_ else f"{k_}.{s_}"
        j_ = col_of[nm_]
        idx_ = np.where(WT[:, j_] > 0)[0]
        WT[idx_, j_] *= smoothstep(r_ * 1.5, r_, dist_line(co[idx_], np.array(B[nm_][0]), np.array(B[nm_][1])))
cnt_w = np.bincount(wid[body], minlength=nw)
Ww = np.zeros((nw, WT.shape[1]))
for j in range(WT.shape[1]):
    Ww[:, j] = np.bincount(wid[body], weights=WT[body, j], minlength=nw)
Ww /= np.maximum(cnt_w, 1)[:, None]
for _ in range(WEIGHT_SMOOTH):
    acc = np.zeros_like(Ww)
    np.add.at(acc, ed[:, 0], Ww[ed[:, 1]])
    np.add.at(acc, ed[:, 1], Ww[ed[:, 0]])
    Ww = 0.5 * Ww + 0.5 * acc / np.maximum(deg, 1)[:, None]
log("몸 무게 겉면 매끄럽게", WEIGHT_SMOOTH, "번")
# 5c. 이음 띠 무게 더 매끄럽게(2 단계 무게 손질 — 메인 12-03): 걷기 · 트롯 · 갤럽 · 날기에서 한도(2.0)를 넘는 모서리는 대부분 주 무게 뼈가
# 같은 정점끼리(허벅지 ↔ 허벅지 · 몸통 spine.006 ↔ 같은 뼈 · 꼬리 spine ↔ 같은 뼈)였다 — 다리 ↔ 몸통, 꼬리 ↔ 몸통 무게가 섞이는 띠
# (허벅지 앞 배 · 옆구리 털, 꼬리 밑동 아래 뒷다리 사이 털, 앞다리 사이 가슴 털)에서 둘째 무게가 짧은 거리에 가파르게 바뀌어 늘어났다
# (gemew_stretch_where.py). 그 띠(다리 몫 또는 꼬리 몫이 MIX_LO ~ MIX_HI 인 정점 + MIX_RING 고리)만 이웃 평균을 MIX_SMOOTH 번 더 —
# 띠 밖(다리 기둥 안쪽 · 몸통 가운데)은 그대로라 관절 굽힘은 바뀌지 않는다. GEMEW_MIX_SMOOTH=0 이면 손질 전 무게와 같다(되돌리기)
MIX_SMOOTH = int(os.environ.get("GEMEW_MIX_SMOOTH", "80"))
MIX_LO, MIX_HI = float(os.environ.get("GEMEW_MIX_LO", "0.04")), float(os.environ.get("GEMEW_MIX_HI", "0.96"))
MIX_RING = int(os.environ.get("GEMEW_MIX_RING", "3"))
if MIX_SMOOTH > 0:
    _leg_cols = [col_of[f"{p}.{s}"] for s in "LR" for p in ("shoulder", "front_thigh", "front_shin", "front_foot", "front_toe", "thigh", "shin", "foot", "toe")]
    _tail_cols = [col_of[nm] for nm in TAIL]
    _head_cols = [col_of[nm] for nm in names if nm.startswith(("spine.009", "spine.010", "spine.011", "ear"))]
    _lsum, _tsum, _hsum = Ww[:, _leg_cols].sum(1), Ww[:, _tail_cols].sum(1), Ww[:, _head_cols].sum(1)
    _zone = (((_lsum > MIX_LO) & (_lsum < MIX_HI)) | ((_tsum > MIX_LO) & (_tsum < MIX_HI))) & (_hsum < 0.05)
    for _ in range(MIX_RING):
        _z2 = _zone.copy()
        _z2[ed[_zone[ed[:, 0]], 1]] = True
        _z2[ed[_zone[ed[:, 1]], 0]] = True
        _zone = _z2 & (_hsum < 0.05)
    for _ in range(MIX_SMOOTH):
        acc = np.zeros_like(Ww)
        np.add.at(acc, ed[:, 0], Ww[ed[:, 1]])
        np.add.at(acc, ed[:, 1], Ww[ed[:, 0]])
        Ww[_zone] = 0.5 * Ww[_zone] + 0.5 * (acc / np.maximum(deg, 1)[:, None])[_zone]
    log("이음 띠 무게 더 매끄럽게", MIX_SMOOTH, "번 · 띠 정점(묶음)", int(_zone.sum()), "/", nw)
WT[body] = Ww[wid[body]]

# 꼬리 무게: 뼈 열이 준 꼬리 몫(합)은 그대로 두고, 꼬리 안에서는 꼬리 중심선을 따라 잰 거리(호 길이)로 마디마다 고르게 나눈다 —
# 이웃 마디 둘 ~ 셋이 겹쳐 꺾이는 곳 없이 둥글게 휜다(뼈 열만으로는 마디 사이에서 꺾였다).
TAIL_SPREAD = float(os.environ.get("GEMEW_TAIL_SPREAD", "2.0"))   # 마디 길이의 몇 배까지 이웃 마디와 겹치나(2 단계 1.35 → 2.0 — 든 꼬리 밑면 늘음 트롯 2.71 → 2.58)
tcols = [col_of[nm] for nm in TAIL]
tsum = WT[:, tcols].sum(1)
ti = np.where(body & (tsum > 1e-3))[0]
# 꼬리 위 자리 = 뼈 열 무게의 평균 마디 번호(겉면을 따라 매끄럽다). 중심선에 가장 가까운 마디로 재면 위로 말린 꼬리 끝 곁에서
# 먼 마디로 뛰어(마디 둘 ~ 셋 건너뜀) 세운 꼬리 · 앉기에서 6 cm 넘게 찢어졌다(12-01).
idx_f = (WT[np.ix_(ti, tcols)] * np.arange(len(TAIL))[None]).sum(1) / tsum[ti]
acc_len = float(np.sum(np.linalg.norm(np.diff(tq, axis=0), axis=1)))
best_s = (idx_f + 0.5) * acc_len / len(TAIL)
seg_len = acc_len / len(TAIL)
centers = (np.arange(len(TAIL)) + 0.5) * seg_len
hat = np.maximum(0.0, 1.0 - np.abs(best_s[:, None] - centers[None]) / (TAIL_SPREAD * seg_len))
hat[:, 0] = np.where(best_s < centers[0], 1.0, hat[:, 0])
hat[:, -1] = np.where(best_s > centers[-1], 1.0, hat[:, -1])
hat /= np.maximum(hat.sum(1, keepdims=True), 1e-9)
WT[np.ix_(ti, tcols)] = tsum[ti, None] * hat
log("꼬리 무게 고르게", len(ti), "정점 · 마디", len(TAIL), "· 마디 길이", round(seg_len * 100, 1), "cm")


# 얼굴(몸 정점, 머리 앞)
hd = np.where(body & (np.linalg.norm(co - headc, axis=1) < 0.14))[0]
P = co[hd]
# 턱: 입 선 아래 · 주둥이 앞쪽
fj = smoothstep(MOUTH[2] + 0.002, MOUTH[2] - 0.010, P[:, 2]) * smoothstep(MOUTH[1] + 0.075, MOUTH[1] + 0.04, P[:, 1]) \
    * smoothstep(0.05, 0.03, np.abs(P[:, 0])) * smoothstep(MOUTH[2] - 0.075, MOUTH[2] - 0.045, P[:, 2])
put(hd, "jaw", fj)
for s, sg in (("L", 1), ("R", -1)):
    put(hd, f"lips.{s}", 0.9 * smoothstep(0.014, 0.004, np.linalg.norm(P - np.array(B[f"lips.{s}"][1]), axis=1)))
    put(hd, f"cheek.{s}", 0.8 * smoothstep(0.03, 0.008, np.linalg.norm(P - np.array(B[f"cheek.{s}"][0]) - [0, -0.015, 0], axis=1)))
    # 눈 감기: 눈알(가운데)은 eye 뼈로 머리 안쪽으로 밀고, 둘레 털 고리(위 · 아래)는 눈꺼풀 뼈로 가운데에 모아 눈 위를 덮는다
    # (눈꺼풀 형상이 따로 없는 메시 — 위아래로 모으기만 하면 눈 무늬가 띠로 남았다)
    e, r = EYE[s], EYE[s + "r"]
    d = np.linalg.norm((P - e)[:, [0, 2]], axis=1)
    front_of = smoothstep(e[1] + 0.03, e[1] + 0.01, P[:, 1])
    core = smoothstep(r * 1.0, r * 0.7, d) * front_of
    ring = smoothstep(r * 1.9, r * 1.2, d) * front_of * (1 - core)
    up = smoothstep(-0.15 * r, 0.15 * r, P[:, 2] - e[2])
    put(hd, f"eye.{s}", core)
    put(hd, f"lid.T.{s}", ring * up)
    put(hd, f"lid.B.{s}", ring * (1 - up))

# 수염: 통째로
for (kind, s), lst in WH.items():
    allv = np.concatenate(lst)
    WT[allv] = 0
    WT[allv, col_of[f"{kind}.{s}"]] = 1


# 막: 뿌리에서 끝으로(사슬) · 앞 가장자리 ↔ 뒤 가장자리(펼침)
def chain_w(t, k):
    """t(0 ~ 1)를 k 마디에 겹치는 모자 함수로."""
    c = (np.arange(k) + 0.5) / k
    w = np.maximum(0, 1 - np.abs(t[:, None] - c[None]) * k)
    w[:, 0] = np.where(t < c[0], 1, w[:, 0])
    w[:, -1] = np.where(t > c[-1], 1, w[:, -1])
    return w / w.sum(1, keepdims=True)


for (s, k), vi in order.items():
    root, tip, trail = WINGB[(s, k)]
    P = co[vi] - root
    L = np.linalg.norm(tip - root)
    lead = (tip - root) / L
    tr = (trail - root)
    tr = tr - (tr @ lead) * lead
    tr /= np.linalg.norm(tr)
    ang = np.arctan2(P @ tr, P @ lead)
    ang_tr = math.atan2((trail - root) @ tr, (trail - root) @ lead)
    fan = smoothstep(0.25 * ang_tr, 0.95 * ang_tr, ang)
    t = np.clip(np.linalg.norm(P, axis=1) / L, 0, 1)
    cw = chain_w(t, 3)
    WT[vi] = 0
    nm = f"wing{k}.{s}"
    for j, b in enumerate([nm, nm + ".001", nm + ".002"]):
        WT[vi, col_of[b]] = cw[:, j] * (1 - fan)
    WT[vi, col_of[f"wing{k}_fan.{s}"]] = fan
for s, vi in EARM.items():
    base, tipp = EAR[s]
    P = co[vi]
    t = np.clip(((P - base) @ (tipp - base)) / ((tipp - base) @ (tipp - base)), 0, 1)
    out = smoothstep(0.005, 0.04, dist_line(P, base, tipp))
    cw = chain_w(t, 3)
    WT[vi] = 0
    for j, b in enumerate([f"ear.{s}", f"ear.{s}.001", f"ear.{s}.002"]):
        WT[vi, col_of[b]] = cw[:, j] * (1 - 0.6 * out)
    WT[vi, col_of[f"ear_membrane.{s}"]] = 0.6 * out
for s, vi in FINS.items():
    h0, h1 = B[f"tail_fin.{s}"][0], B[f"tail_fin.{s}.001"][1]
    P = co[vi]
    t = np.clip(((P - np.array(h0)) @ np.array(h1 - h0)) / ((h1 - h0).length ** 2), 0, 1)
    WT[vi] = 0
    # 뿌리(t < 0.15)는 꼬리 끝 뼈만 — 좌우 지느러미 뿌리가 꼬리 한가운데에서 맞닿아 서로 반대로 움직이면 사이가 15 배 늘었다
    root_w = smoothstep(0.18, 0.04, t)
    WT[vi, col_of[f"tail_fin.{s}"]] = smoothstep(0.75, 0.3, t) * (1 - root_w)
    WT[vi, col_of[f"tail_fin.{s}.001"]] = smoothstep(0.3, 0.75, t) * (1 - root_w)
    WT[vi, col_of[TAIL[-1]]] = root_w
# 작은 막 조각: 가장 가까운 큰 막 · 몸 정점의 무게
if small:  # 꼬리 끝 한가운데(|x| < 2 cm) 조각은 몸도 후보에 — 좌우 지느러미 사이 조각이 양쪽으로 찢어졌다. 날개 곁 조각은 막만(몸을 따르면 날개 뿌리가 찢어짐)
    for cand in (big, big + [np.where(body)[0]]):
        bigv = np.concatenate(cand)
        kd = KDTree(len(bigv))
        for i, v in enumerate(bigv):
            kd.insert(V(co[v]), i)
        kd.balance()
        for vi in small:
            mid = abs(co[vi][:, 0].mean()) < 0.02
            if mid != (len(cand) > len(big)):
                continue
            for v in vi:
                _, j, _ = kd.find(V(co[v]))
                WT[v] = WT[bigv[j]]

# 몸 재질의 작은 조각(날개 위 · 등 위 몇 면)은 가장 가까운 본몸 · 막 정점의 무게를 따른다
mainb = np.zeros(n, bool)
mainb[list(main_body)] = True
stray = np.where(body & ~mainb)[0]
if len(stray):
    src = np.where(mainb | (vmat == MEMB))[0]
    kd = KDTree(len(src))
    for i, v in enumerate(src):
        kd.insert(V(co[v]), i)
    kd.balance()
    # 날개 위로 멀리 나간 조각은 한 덩어리로(가운데에서 가장 가까운 정점 하나의 무게) — 정점마다 고르면 목 · 날개로 갈라져 찢어졌다
    # 본몸에서 1.5 cm 안 조각은 본몸을, 날개 위로 멀리 나간 조각은 막을 따른다(날개 뿌리 곁 조각이 막 무게를 받아 목과 갈라졌다)
    srcb = np.where(mainb)[0]
    kdb = KDTree(len(srcb))
    for i, v in enumerate(srcb):
        kdb.insert(V(co[v]), i)
    kdb.balance()
    for isl in stray_islands:
        isl = np.array(isl)
        c_ = V(co[isl].mean(0))
        _, jb, db = kdb.find(c_)
        if db < 0.015:  # 본몸 곁: 정점마다 가장 가까운 본몸 정점(본몸과 모서리로 맞닿아 있어 한 덩어리로 주면 이음에서 갈라졌다)
            for v in isl:
                _, jv, _ = kdb.find(V(co[v]))
                WT[v] = WT[srcb[jv]]
        else:
            _, j, _ = kd.find(c_)
            WT[isl] = WT[src[j]]
    log("몸 재질 조각", len(stray_islands), "개(정점", len(stray), ") → 조각마다 가장 가까운 정점 하나의 무게")

# 마지막 이음 고르기: 실제 모서리로 이어진 몸 정점끼리 FINAL_SMOOTH 번 평균(얼굴 뼈 무게가 있는 정점은 그대로) — 본몸 곁 조각 ·
# 빈 정점 메움처럼 따로 무게를 받은 정점이 이웃과 달라 날개 뿌리 곁에서 11 cm 벌어졌다(12-01)
FINAL_SMOOTH = 4
me_ed = np.empty(len(me.edges) * 2, np.int64)
me.edges.foreach_get("vertices", me_ed)
me_ed = me_ed.reshape(-1, 2)
me_ed = me_ed[body[me_ed[:, 0]] & body[me_ed[:, 1]]]
face_cols = [col_of[nm] for nm in names if nm.startswith(("lid.", "eye.", "jaw", "lips.", "cheek."))]
free = body & (WT[:, face_cols].sum(1) < 1e-4)
deg_e = np.bincount(me_ed[:, 0], minlength=n) + np.bincount(me_ed[:, 1], minlength=n)
for _ in range(FINAL_SMOOTH):
    acc = np.zeros_like(WT)
    np.add.at(acc, me_ed[:, 0], WT[me_ed[:, 1]])
    np.add.at(acc, me_ed[:, 1], WT[me_ed[:, 0]])
    avg = acc / np.maximum(deg_e, 1)[:, None]
    m_ = free & (deg_e > 0)
    WT[m_] = 0.5 * WT[m_] + 0.5 * avg[m_]

# 도움 뼈로 이음 띠 무게 옮기기: 정점마다 따르는 쪽(다리 · 꼬리) 몫 a 와 붙은 쪽(몸통 등) 몫 b 중 작은 값 m(× HELP_W)을 양쪽에서 빼고
# 도움 뼈에 2m — 반반 섞인 정점은 도움 뼈(반 돎) 하나를 따른다(둘의 선형 섞기는 굽을 때 부피가 꺼지고 짧은 거리에서 늘었다). HELP_W 0 = 손질 1 차 무게
if HELP_W > 0:
    _sets = {}
    for s in "LR":
        _sets[f"hlp_hip.{s}"] = ([f"thigh.{s}"], ["spine.004", "spine.005", "spine.006"])
        _sets[f"hlp_sho.{s}"] = ([f"front_thigh.{s}"], [f"shoulder.{s}", "spine.007", "spine.008"])
    _sets["hlp_tail"] = (TAIL[:4], ["spine.004", "spine.005", "thigh.L", "thigh.R"])
    for hn, (a_n, b_n) in _sets.items():
        ac, bc, hc = [col_of[x] for x in a_n], [col_of[x] for x in b_n], col_of[hn]
        a_, b_ = WT[:, ac].sum(1), WT[:, bc].sum(1)
        m_ = np.minimum(a_, b_) * HELP_W
        sel = np.where(m_ > 1e-4)[0]
        WT[np.ix_(sel, ac)] *= (1 - m_[sel] / np.maximum(a_[sel], 1e-9))[:, None]
        WT[np.ix_(sel, bc)] *= (1 - m_[sel] / np.maximum(b_[sel], 1e-9))[:, None]
        WT[sel, hc] += 2 * m_[sel]
        log("도움 뼈 무게", hn, "정점", len(sel), "· 무게 합", round(float(WT[:, hc].sum()), 1))

# 정리: 작은 값 버림 · 정점마다 MAX_INFL 개까지 · 합 1 — 4 개로 자르면 이웃끼리 넷째 뼈가 달라 찢어졌다(언리얼은 8 개까지 받는다)
MAX_INFL = 8
WT = WT / np.maximum(WT.sum(1, keepdims=True), 1e-12)  # 자르기 전에 합 1(아주 작은 합의 정점이 잘려 한 뼈만 남지 않게)
WT[WT < 0.01] = 0
if True:
    keep = np.argsort(-WT, axis=1)[:, :MAX_INFL]
    mask = np.zeros_like(WT, bool)
    np.put_along_axis(mask, keep, True, axis=1)
    WT[~mask] = 0
s_ = WT.sum(1, keepdims=True)
zero = np.where(s_[:, 0] < 1e-6)[0]
if len(zero):  # 남은 빈 정점: 가장 가까운 무게 있는 같은 재질 정점(몸 정점이 막 무게를 받으면 날개 뿌리에서 목과 갈라졌다)
    for same in (True, False):
        zero = np.where(WT.sum(1) < 1e-6)[0]
        if not len(zero):
            break
        for mat_ in np.unique(vmat[zero]):
            zz = zero[vmat[zero] == mat_]
            src = np.where((WT.sum(1) >= 1e-6) & ((vmat == mat_) if same else True))[0]
            if not len(src):
                continue
            kd = KDTree(len(src))
            for i, v in enumerate(src):
                kd.insert(V(co[v]), i)
            kd.balance()
            for v in zz:
                _, j, _ = kd.find(V(co[v]))
                WT[v] = WT[src[j]]
    zero = np.where(s_[:, 0] < 1e-6)[0]
    s_ = WT.sum(1, keepdims=True)
log("가중치 없던 정점", len(zero), "→ 가까운 정점 무게")
WT = WT / np.maximum(s_, 1e-9)

for g in list(obj.vertex_groups):
    obj.vertex_groups.remove(g)
for nm in names:
    if not B[nm][3]:
        continue
    j = col_of[nm]
    g = obj.vertex_groups.new(name=nm)
    idx = np.where(WT[:, j] > 0)[0]
    for w in np.unique(np.round(WT[idx, j], 3)):
        sel = idx[np.round(WT[idx, j], 3) == w]
        g.add(sel.tolist(), float(w), "REPLACE")
obj.parent = arm
mod = obj.modifiers.new("Armature", "ARMATURE")
mod.object = arm
obj.name = "SK_Gemew"
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "SK_Gemew_rig.blend"))
log("저장", os.path.join(OUT, "SK_Gemew_rig.blend"))

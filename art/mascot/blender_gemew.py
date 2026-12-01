"""젬냥 Tripo 결과(GLB) → 게임용 정리 — 블렌더를 화면 없이 돌린다(docs/art/mascot-3d.md 「3단계」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/mascot/blender_gemew.py -- \
        art/mascot/gemew/tripo/gemew-r1_raw.glb art/mascot/gemew <A|B> [--body 150000] [--membrane 60000] [--tex 4096]

한 일(순서대로):
1. 얇은 막 나누기 — 메시를 4 mm 복셀로 채워 안쪽을 3 칸(1.2 cm) 깎으면 몸(두께 있는 것)만 남는다. 그 몸에서 2 cm 넘게 떨어진
   꼭짓점 = 날개 여섯 · 귀 막 · 꼬리 지느러미. 막 덩어리마다 판의 방향(PCA)을 구해 **한쪽 면만** 남긴다 → 두께 없는 판(양면 재질).
2. 비례(메인 검수 2026-12-01 「다리가 조금 길고 몸이 가늘어 여우 · 페넥 쪽」): 배 높이 아래를 LEG_SHORTEN 만큼 눌러 다리를 줄이고,
   가슴 · 엉덩이 털을 FUR_PUSH 만큼 바깥으로 부풀린다.
3. 얼굴(B 만): 눈을 EYE_SCALE 만큼(눈 면 안에서만) 키우고 볼 · 주둥이를 조금 부풀리고 입꼬리를 살짝 올린다. A 는 그대로.
4. 실제 크기(SCALE — 귀 끝 약 0.75 m, 크기 비교 그림과 같음) · 바닥 가운데 기준점.
5. 면 줄이기(Decimate 접기 — UV 유지, 색 · 거칠기 지도는 Tripo 것 그대로) → 줄이기 전 메시에서 **노멀만 다시 굽는다**(Cycles, --tex).
6. 재질 둘: M_Gemew_Body(불투명) · M_Gemew_Membrane(막 — 언리얼에서 양면 · 반투명). 결과 SM_Gemew_<A|B>.glb · .blend · T_Gemew_<A|B>_N.png.

수치(LEG_SHORTEN 등)는 이 파일 위쪽 상수 — 메인 검수 수치(다리 10 ~ 15 %)에 맞춘 것이다. 랜드마크(배 높이 · 눈 · 코)는 Tripo 1판(dd0faeaf) 좌표.
"""
import math
import os
import sys
import time

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
if len(argv) < 3:
    sys.exit(__doc__)
SRC, OUT, VARIANT = os.path.abspath(argv[0]), os.path.abspath(argv[1]), argv[2].upper()
BODY_TRIS = int(argv[argv.index("--body") + 1]) if "--body" in argv else 150000
MEMB_TRIS = int(argv[argv.index("--membrane") + 1]) if "--membrane" in argv else 60000
TEX = int(argv[argv.index("--tex") + 1]) if "--tex" in argv else 4096
os.makedirs(OUT, exist_ok=True)

# ── 수치 ──────────────────────────────────────────────
VOX, ERODE, REACH = 0.004, 3, 0.02          # 막 나누기: 복셀 4 mm, 안쪽 1.2 cm 깎음, 몸에서 2 cm 밖 = 막
MIN_PIECE = 20000                           # 이보다 작은 판(볼 털 끝 — 약 7천 면)은 몸에 남김
BELLY_Z = 0.19                              # 배 높이(Tripo 좌표) — 그 아래가 다리
LEG_SHORTEN = 0.12                          # 다리 12 % 줄임(메인 10 ~ 15 %)
FUR = [((0.0, -0.28, 0.30), 0.13, 0.008),   # 가슴 털: 가운데 · 반경 · 부풀림(m)
       ((0.0, -0.02, 0.27), 0.12, 0.008)]   # 엉덩이 털
EYES = [(-0.0355, -0.4293, 0.5733), (0.0367, -0.4289, 0.5739)]
EYE_R, EYE_SCALE = 0.030, 1.10              # B: 눈 둘레 반경 · 가운데 키움 10 %(눈 가장자리에서 약 8 % — 메인 5 ~ 10 %)
HEAD_C = (0.0, -0.385, 0.565)               # 볼 · 주둥이 부풀림의 바깥 방향 기준
CHEEKS = [((-0.040, -0.445, 0.543), 0.022, 0.0035), ((0.040, -0.445, 0.543), 0.022, 0.0035),
          ((0.0, -0.470, 0.540), 0.018, 0.0020)]          # 볼 둘 · 주둥이
MOUTH = [((-0.011, -0.468, 0.528), 0.007, 0.0015), ((0.011, -0.468, 0.528), 0.007, 0.0015)]  # 입꼬리 올림(z)
SCALE = 0.95                                # 귀 끝 약 0.75 m
# ────────────────────────────────────────────────────


def log(*a):
    print("[gemew]", *a, flush=True)


t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
me = obj.data
n, nf = len(me.vertices), len(me.polygons)
co = np.empty(n * 3, np.float64); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
tri = np.empty(nf * 3, np.int64); me.polygons.foreach_get("vertices", tri); tri = tri.reshape(-1, 3)
log("읽음", n, nf, f"{time.time() - t0:.0f}s")


def nb(g):
    h = g.copy()
    h[1:] |= g[:-1]; h[:-1] |= g[1:]
    h[:, 1:] |= g[:, :-1]; h[:, :-1] |= g[:, 1:]
    h[:, :, 1:] |= g[:, :, :-1]; h[:, :, :-1] |= g[:, :, 1:]
    return h


# 1. 막 나누기 ─────────────────────────────────────────
lo = co.min(0) - 3 * VOX
shape = tuple(((co.max(0) - lo) / VOX).astype(int) + 4)
surf = np.zeros(shape, bool)
for p in (co, co[tri].mean(1), (co[tri[:, 0]] + co[tri[:, 1]]) / 2, (co[tri[:, 1]] + co[tri[:, 2]]) / 2, (co[tri[:, 0]] + co[tri[:, 2]]) / 2):
    surf[tuple(((p - lo) / VOX).astype(int).T)] = True
ext = np.zeros(shape, bool)
ext[0], ext[-1], ext[:, 0], ext[:, -1], ext[:, :, 0], ext[:, :, -1] = True, True, True, True, True, True
ext &= ~surf
while True:
    new = nb(ext) & ~surf
    if new.sum() == ext.sum():
        break
    ext = new
core = ~ext
for _ in range(ERODE):
    core = ~nb(~core)
c0 = np.argwhere(core)
seed = np.zeros(shape, bool)
seed[tuple(c0[np.argmin(((c0 - c0.mean(0)) ** 2).sum(1))])] = True
while True:  # 가장 큰 덩어리(몸)만
    new = nb(seed) & core
    if new.sum() == seed.sum():
        break
    seed = new
near = seed
for _ in range(int(round(REACH / VOX)) + ERODE):
    near = nb(near)
app_v = ~near[tuple(((co - lo) / VOX).astype(int).T)]
app_f = app_v[tri].all(1)

# 막을 판(날개 하나 · 귀 막 하나 · 지느러미) 단위로 묶는다 — 갈비살을 따라 잘게 갈라진 조각마다 PCA 를 하면
# 좁고 휜 조각에서 판의 방향을 잘못 잡아 앞뒤 면을 다 버린다(구멍). 막 꼭짓점의 복셀을 8 mm 넓혀 이어진 덩어리 = 판 하나.
fno = np.empty(nf * 3); me.polygons.foreach_get("normal", fno); fno = fno.reshape(-1, 3)
vidx = ((co - lo) / VOX).astype(int)
ag = np.zeros(shape, bool)
ag[tuple(vidx[app_v].T)] = True
for _ in range(2):
    ag = nb(ag)
BIG = np.iinfo(np.int32).max
glab = np.where(ag, np.arange(ag.size, dtype=np.int32).reshape(shape), BIG)
while True:
    m = glab.copy()
    m[1:] = np.minimum(m[1:], glab[:-1]); m[:-1] = np.minimum(m[:-1], glab[1:])
    m[:, 1:] = np.minimum(m[:, 1:], glab[:, :-1]); m[:, :-1] = np.minimum(m[:, :-1], glab[:, 1:])
    m[:, :, 1:] = np.minimum(m[:, :, 1:], glab[:, :, :-1]); m[:, :, :-1] = np.minimum(m[:, :, :-1], glab[:, :, 1:])
    m = np.where(ag, m, BIG)
    if (m == glab).all():
        break
    glab = m
flab = np.where(app_f, glab[tuple(vidx[tri[:, 0]].T)], -1)
role = np.zeros(nf, np.int32)  # 0 몸 · 1 막(남김) · 2 막 뒷면(지움)
pieces = []
for L, cnt in zip(*np.unique(flab[app_f], return_counts=True)):
    fs = np.where(flab == L)[0]
    if cnt < MIN_PIECE:
        continue  # 털 끝 — 몸에 남김
    pts = co[np.unique(tri[fs])]
    c = pts.mean(0)
    w, v = np.linalg.eigh(np.cov((pts - c).T))
    nrm = v[:, 0]
    nrm = nrm if nrm[np.argmax(np.abs(nrm))] > 0 else -nrm  # 판마다 한쪽 면(어느 쪽이든 양면 재질)
    keep = fno[fs] @ nrm > 0.0
    role[fs[keep]] = 1
    role[fs[~keep]] = 2
    pieces.append((int(cnt), c.round(3).tolist(), round(float(w[0] / w[1]), 3)))
log("막 덩어리", len(pieces), sorted(pieces, reverse=True)[:12])

# 2 · 3. 비례 · 얼굴 ────────────────────────────────────
x, y, z = co[:, 0], co[:, 1], co[:, 2]
drop = LEG_SHORTEN * BELLY_Z
co[:, 2] = np.where(z < BELLY_Z, z * (1 - LEG_SHORTEN), z - drop)


def smooth(dist, r):
    t = np.clip(1 - dist / r, 0, 1)
    return t * t * (3 - 2 * t)


body_v = np.zeros(n, bool); body_v[tri[role == 0].ravel()] = True
for (cx, cy, cz), r, amt in FUR:
    cc = np.array([cx, cy, cz - drop])
    d = co - cc; dist = np.linalg.norm(d, axis=1)
    f = smooth(dist, r) * body_v
    co += d / np.maximum(dist, 1e-6)[:, None] * (amt * f)[:, None]
if VARIANT == "B":
    hc = np.array(HEAD_C) - [0, 0, drop]
    for ex, ey, ez in EYES:
        ec = np.array([ex, ey, ez - drop])
        en = ec - hc; en /= np.linalg.norm(en)
        d = co - ec
        dn = (d @ en)[:, None] * en
        f = smooth(np.linalg.norm(d, axis=1), EYE_R)
        co = ec + dn + (d - dn) * (1 + (EYE_SCALE - 1) * f)[:, None]
    for (cx, cy, cz), r, amt in CHEEKS:
        cc = np.array([cx, cy, cz - drop])
        out = cc - hc; out /= np.linalg.norm(out)
        f = smooth(np.linalg.norm(co - cc, axis=1), r)
        co += out * (amt * f)[:, None]
    for (cx, cy, cz), r, amt in MOUTH:
        cc = np.array([cx, cy, cz - drop])
        f = smooth(np.linalg.norm(co - cc, axis=1), r)
        co[:, 2] += amt * f

# 4. 크기 · 기준점
co *= SCALE
co[:, 0] -= (co[:, 0].min() + co[:, 0].max()) / 2
co[:, 1] -= (co[:, 1].min() + co[:, 1].max()) / 2
co[:, 2] -= co[:, 2].min()
me.vertices.foreach_set("co", co.astype(np.float32).ravel())
me.update()
log("크기 m", (co.max(0) - co.min(0)).round(3).tolist(), f"{time.time() - t0:.0f}s")

# 5. 나누기 · 재질 · 면 줄이기 · 노멀 굽기 ─────────────────
src_mat = obj.active_material
tex = {nd.image.name: nd.image for nd in src_mat.node_tree.nodes if nd.type == "TEX_IMAGE"}
img_base = next(i for k, i in tex.items() if "basecolor" in k)
img_rm = next(i for k, i in tex.items() if "_rm" in k)
img_n = next(i for k, i in tex.items() if "normal" in k)  # Tripo 노멀(높은 메시용 — 굽기의 원본)


def make_mat(name, normal_img, link_normal=True):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tb = nt.nodes.new("ShaderNodeTexImage"); tb.image = img_base
    nt.links.new(tb.outputs["Color"], bsdf.inputs["Base Color"])
    trm = nt.nodes.new("ShaderNodeTexImage"); trm.image = img_rm; trm.image.colorspace_settings.name = "Non-Color"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(trm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = normal_img; tn.image.colorspace_settings.name = "Non-Color"
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    if link_normal:  # 구울 그림을 쓰는 재질은 굽는 동안 잇지 않는다(순환)
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    nt.nodes.active = tn
    return mat


baked = bpy.data.images.new(f"T_Gemew_{VARIANT}_N", TEX, TEX, alpha=False, float_buffer=False)
baked.colorspace_settings.name = "Non-Color"
baked.generated_color = (0.5, 0.5, 1.0, 1.0)
m_body = make_mat("M_Gemew_Body", baked, link_normal=False)
m_memb = make_mat("M_Gemew_Membrane", baked, link_normal=False)
h_body = make_mat("High_Body", img_n)
h_memb = make_mat("High_Membrane", img_n)
me.materials.clear()
for m in (h_body, h_memb, bpy.data.materials.new("Drop")):
    me.materials.append(m)
me.polygons.foreach_set("material_index", role)
me.update()
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="DESELECT")
obj.active_material_index = 2
bpy.ops.object.material_slot_select()
bpy.ops.mesh.delete(type="FACE")
bpy.ops.object.mode_set(mode="OBJECT")
obj.data.materials.pop(index=2)
obj.name = "high"
log("막 뒷면 지움 → 면", len(obj.data.polygons), f"{time.time() - t0:.0f}s")

low = obj.copy(); low.data = obj.data.copy(); low.name = f"SM_Gemew_{VARIANT}"
bpy.context.scene.collection.objects.link(low)
low.data.materials[0] = m_body
low.data.materials[1] = m_memb
# 몸과 막을 따로 줄인다(막이 몸 비율로 너무 깎이지 않게)
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = low; low.select_set(True)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT")
low.active_material_index = 1; bpy.ops.object.material_slot_select()
bpy.ops.mesh.separate(type="SELECTED")
bpy.ops.object.mode_set(mode="OBJECT")
memb = [o for o in bpy.context.selected_objects if o != low][0]
for o, target in ((low, BODY_TRIS), (memb, MEMB_TRIS)):
    before = len(o.data.polygons)
    mod = o.modifiers.new("Decimate", "DECIMATE"); mod.decimate_type = "COLLAPSE"; mod.ratio = min(1.0, target / before)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=mod.name)
    log("면 줄임", o.name, before, "→", len(o.data.polygons))
bpy.ops.object.select_all(action="DESELECT")
low.select_set(True); memb.select_set(True); bpy.context.view_layer.objects.active = low
bpy.ops.object.join()
for p in low.data.polygons:
    p.use_smooth = True
log("낮은 메시 면", len(low.data.polygons), f"{time.time() - t0:.0f}s")

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 1
bk = scene.render.bake
bk.use_selected_to_active = True
bk.cage_extrusion = 0.006
bk.max_ray_distance = 0.02
bk.margin = 32  # 조각 경계에서 굽지 않은 파랑(평평한 노멀)이 밉맵에 번지지 않게
bk.margin_type = "EXTEND"
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT")
baked.filepath_raw = os.path.join(OUT, f"T_Gemew_{VARIANT}_N.png")
baked.file_format = "PNG"
baked.save()
log("노멀 구움", f"{time.time() - t0:.0f}s")
for m in (m_body, m_memb):
    nt = m.node_tree
    nt.links.new(next(nd for nd in nt.nodes if nd.type == "NORMAL_MAP").outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])

bpy.data.objects.remove(obj, do_unlink=True)
low.data.name = low.name  # 언리얼 정적 메시 이름 = 메시 이름
img_base.name, img_rm.name = "T_Gemew_D", "T_Gemew_RM"  # 언리얼 텍스처 이름
for im in (img_base, img_rm):
    im.filepath_raw = os.path.join(OUT, ("T_Gemew_D.jpg" if im is img_base else "T_Gemew_RM.jpg"))
    im.file_format = "JPEG"
    im.save()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"SM_Gemew_{VARIANT}.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f"SM_Gemew_{VARIANT}.glb"), export_format="GLB", export_image_format="AUTO")
counts = {m.name: 0 for m in low.data.materials}
for p in low.data.polygons:
    counts[low.data.materials[p.material_index].name] += 1
log("끝", VARIANT, counts, f"{time.time() - t0:.0f}s")

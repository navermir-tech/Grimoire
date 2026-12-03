# blender_wing_graft.py — 바탕 에셋(기증자)의 날개 뭉치(날개 뼈 + 깃 메시 + 팔 살 + 뼈별 키)를 우리 새 몸에 통째로 붙인다.
#   blender -b --factory-startup --disable-autoexec -P art/tools/blender_wing_graft.py -- <우리 세트.glb> <기증자.blend> <결과.glb>
#       --map "idle=land_idle_A0:1:1" --map "flap=air_fly_A0:1:31" --map "wingflap=land_fly_start_A:1:24:pp" …
#       [--new "takeoff=36:idle>flap"]         # 우리에게 없는 동작: 프레임 수(우리 fps) : 몸 키를 A 첫 프레임 → B 첫 프레임으로 섞어 만든다
#       [--lock "flap=1" --lock "takeoff=0>1"]   # 날개를 기증자의 세계 방향에 잠그는 정도(0 = 우리 가슴을 따라감, 1 = 기증자와 같은 세계 방향). a>b 는 처음 → 끝
#       [--tilt "idle=8" --tilt "takeoff=8>0"]   # 접힌 날개를 어깨 가운데를 축으로 뒤 · 위로 드는 고정 각(도) — 접힌 깃 끝이 땅에 닿을 때
#       [--repeat "flap=2"] [--stretch "wingflap=2"]   # 우리 몸 키를 n 번 되풀이 / 배로 느리게 깔아 동작 길이를 기증자 박자에 맞춘다
#       [--cap-holes]                          # 펴진 채 빚어진 날개(천둥새 · 할시온 · 늪새): 날개를 잘라 낸 어깨 구멍을 면으로 메운다
#       [--stray-wing "head:2.1"]              # 날개 뼈 무게가 잘못 묻은 덩어리(페리톤 뿔 — 높이 2.1 m 위로 올라가고 날개 길이 40 % 밖으로 안 나가는 것)를 그 뼈로 옮긴다
#       [--keep-arm-tube --bake-our-fold "idle:0"]   # 몸에 빚어진 날개(흙닭): 지우지 않고 우리 세트의 접힌 자세로 굳혀 몸에 붙여 둔다(밑이 뚫려 있어 지우면 구멍)
#       [--scale K | --scale-mul 1.0] [--pitch 도] [--dx m] [--dy m] [--dz m] [--tex-dir <텍스처 폴더>] [--report out.json]
#       [--donor-meshes "robin_wings,robin_body"] [--wing-prefix wing] [--chest "Spine.003.Chest"] [--our-wing "^(wing_|f[tsp]\d\d)"] [--feather-mat Feathers] [--influences 8]
# 원리: 기증자를 쉰 자세에서 한 번에(고른 배율 K · 몸 기울기 맞춤 X 회전 · 어깨 자리 이동) 옮긴 뒤 날개 뼈를 우리 가슴 뼈의 자식으로 붙인다.
#       붙인 뼈는 쉰 자세 축이 그대로라, 기증자 동작의 뼈별 키(회전 · 크기는 그대로, 자리는 × K)를 복사하면 가슴에 대한 날개 움직임이 같다 — 풀 것이 없다.
# 주의: 결과물은 기증자의 메시 · 뼈 · 키가 든 파생물이다 — 저장소 밖 로컬 전용 폴더에 쓴다(docs/dev/market-assets.md 「동물 갈래별 애니메이션 바탕 에셋」). 기증자 .blend 는 --disable-autoexec 로만.
import json
import math
import os
import re
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OURS, DONOR, DST = [os.path.abspath(a) for a in argv[:3]]
opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
multi = lambda k: [argv[i + 1] for i, a in enumerate(argv) if a == k]
MAPS = [m.split("=", 1) for m in multi("--map")]
NEWS = [m.split("=", 1) for m in multi("--new")]
PREFIX = opt("--wing-prefix", "wing")
D_CHEST = opt("--chest", "Spine.003.Chest")
D_MESHES = opt("--donor-meshes", "robin_wings,robin_body").split(",")
OUR_WING = re.compile(opt("--our-wing", r"^(wing_|f[tsp]\d\d)"))
FEATHER_MAT = opt("--feather-mat", "Feathers")
INFL = int(opt("--influences", "8"))
TEX = opt("--tex-dir")
REPORT = opt("--report")
PARENT_MAP = {"Spine.003.Chest": "chest", "Spine.001.Pelvis": "spine.001", "Spine.002.Waist": "spine.002"}
log = lambda *a: print("[graft]", *a)

# ── 우리 세트
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=OURS)
scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
body = max((o for o in scene.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
our_actions = {a.name: a for a in bpy.data.actions}
FPS = scene.render.fps / scene.render.fps_base
for o in (arm, body):
    assert max(abs(s - 1) for s in o.scale) < 1e-4, f"{o.name} 크기가 1 이 아니다"
A = arm.matrix_world
# --bake-our-fold "idle:0": 몸에 빚어진 날개(흙닭)를 우리 세트의 그 동작 · 프레임 자세(접힌 날개)로 굳힌다 — 날개 뼈가 만든 변형만 정점에 굽는다
#   (가슴에 대한 날개 뼈 움직임만. 다른 뼈의 자세는 굽지 않는다). 뒤에서 날개 뼈 무게가 chest 로 가면 접힌 채로 몸에 붙어 있다. 지우면 그 밑이 뚫려 있다.
BAKE = opt("--bake-our-fold")
if BAKE:
    b_act, b_fr = BAKE.split(":")
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = our_actions[b_act]
    if getattr(ad.action, "slots", None) and len(ad.action.slots):
        ad.action_slot = ad.action.slots[0]
    scene.frame_set(int(b_fr))
    bpy.context.view_layer.update()
    wing_re = re.compile(opt("--our-wing", r"^(wing_|f[tsp]\d\d)"))
    skin = {}
    for b in arm.data.bones:
        if not wing_re.search(b.name):
            continue
        ref = b.parent
        while ref and wing_re.search(ref.name):
            ref = ref.parent
        pb = arm.pose.bones
        skin[b.name] = ref.matrix_local @ pb[ref.name].matrix.inverted() @ pb[b.name].matrix @ b.matrix_local.inverted()
    to_arm = A.inverted() @ body.matrix_world
    gname = {g.index: g.name for g in body.vertex_groups}
    moved_d = []
    for v in body.data.vertices:
        ws = [(gname[g.group], g.weight) for g in v.groups if g.weight > 0]
        tot = sum(w for _, w in ws)
        if tot <= 0 or not any(n in skin for n, _ in ws):
            continue
        c = to_arm @ v.co
        out = Vector((0, 0, 0))
        for n, w in ws:
            out += (w / tot) * ((skin[n] @ c) if n in skin else c)
        moved_d.append((out - c).length)
        v.co = to_arm.inverted() @ out
    ad.action = None
    for pb_ in arm.pose.bones:
        pb_.matrix_basis = Matrix.Identity(4)
    scene.frame_set(0)
    bpy.context.view_layer.update()
    moved_d.sort()
    log(f"우리 날개를 {b_act} f{b_fr} 자세로 굳힘: 정점 {len(moved_d)} · 옮긴 거리 가운데 {moved_d[len(moved_d) // 2] * 100:.1f} · 최대 {moved_d[-1] * 100:.1f} cm")
bone_w = lambda n: A @ arm.data.bones[n].head_local
our_sh = [bone_w(n) for n in ("wing_upper.L", "wing_upper.R")]
our_mid = (our_sh[0] + our_sh[1]) / 2
our_tail = bone_w("tail.001")
fi = [i for i, m in enumerate(body.data.materials) if m and m.name.startswith(FEATHER_MAT)]
fverts = {v for p in body.data.polygons if p.material_index in fi for v in p.vertices}
our_tip = max((body.matrix_world @ body.data.vertices[v].co).x for v in fverts) if fverts else our_sh[0].x + 1
our_L = our_tip - our_sh[0].x

# ── 기증자(.blend 에서 오브젝트 · 동작만 가져온다 — 스크립트는 실행하지 않는다)
with bpy.data.libraries.load(DONOR, link=False) as (src, dst):
    arm_names = list(src.objects)
    dst.objects = list(src.objects)
    dst.actions = list(src.actions)
d_objs = [o for o in dst.objects if o is not None]
d_arm = next(o for o in d_objs if o.type == "ARMATURE")
d_meshes = [o for o in d_objs if o.type == "MESH" and o.name in D_MESHES]
for o in d_objs:
    if o is d_arm or o in d_meshes:
        scene.collection.objects.link(o)
    else:
        bpy.data.objects.remove(o, do_unlink=True)
d_actions = {a.name.split("|")[-1]: a for a in dst.actions if a is not None}
if TEX:
    for img in bpy.data.images:
        p = os.path.join(TEX, os.path.basename(img.filepath.replace("\\", "/")) or img.name)
        if os.path.exists(p):
            img.filepath = p
            img.reload()
is_wing = lambda n: n.startswith(PREFIX) and not n.endswith("_end")
side = lambda n: 1 if re.search(r"\.L(\.|$)", n) else (-1 if re.search(r"\.R(\.|$)", n) else 0)

# 기증자 깃 메시에서 날개가 아닌 것(꽁지 깃 · 몸)을 지운다
for o in d_meshes:
    gi = {g.index: g.name for g in o.vertex_groups}
    kill = []
    for v in o.data.vertices:
        tot = sum(g.weight for g in v.groups)
        w = sum(g.weight for g in v.groups if is_wing(gi[g.group]))
        if tot <= 0 or w / tot < 0.5:
            kill.append(v.index)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in kill], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    log(f"기증자 {o.name}: 날개 아닌 정점 {len(kill)} 지움 → {len(o.data.vertices)} 정점")

# ── 배율 · 기울기 · 자리
D = d_arm.matrix_world.copy()
db = lambda n: D @ d_arm.data.bones[n].head_local
d_sh = [db(f"{PREFIX}.L.003"), db(f"{PREFIX}.R.003")]
d_mid = (d_sh[0] + d_sh[1]) / 2
d_tail = db("Tail")
d_tip = max((o.matrix_world @ v.co).x for o in d_meshes if o.name == D_MESHES[0] for v in o.data.vertices)
d_L = d_tip - d_sh[0].x
K = float(opt("--scale", our_L / d_L)) * float(opt("--scale-mul", "1"))
ang = lambda v: math.atan2(v.z, v.y)
auto_pitch = math.degrees(ang(our_mid - our_tail) - ang(d_mid - d_tail))
PITCH = float(opt("--pitch", auto_pitch))
R = Matrix.Rotation(math.radians(PITCH), 4, "X")
S = Matrix.Scale(K, 4)
off = Vector((float(opt("--dx", "0")), float(opt("--dy", "0")), float(opt("--dz", "0"))))
T = Matrix.Translation(Vector((0, our_mid.y, our_mid.z)) + Vector((0, off.y, off.z)) - (R @ S @ d_mid.to_4d()).to_3d() * Vector((0, 1, 1)))
M = T @ R @ S
DXS = our_sh[0].x - (M @ d_sh[0]).x + off.x     # 어깨 너비 차 — 한쪽씩 옆으로 민다
log(f"우리 L {our_L:.3f} m · 기증자 L {d_L * 100:.2f} cm → 배율 K {K:.2f} · 기울기 {PITCH:.1f}°(자동 {auto_pitch:.1f}°) · 어깨 옆 밀기 {DXS * 100:.1f} cm")
# 오브젝트 변환을 데이터에 바로 굽는다(transform_apply 연산자는 배경 모드에서 아마추어 뼈를 안 옮겼다)
for o in d_meshes:
    o.data.transform(M @ o.matrix_world)
    o.parent = None
    o.matrix_world = Matrix.Identity(4)
d_arm.data.transform(M @ D)
d_arm.matrix_world = Matrix.Identity(4)
bpy.context.view_layer.update()
chk = d_arm.data.bones[f"{PREFIX}.L.003"].head_local
assert abs(chk.z - our_mid.z - off.z) < 0.02 * K and abs(chk.y - our_mid.y - off.y) < 0.02 * K, f"기증자 뼈가 안 옮겨졌다: {tuple(chk)}"
for o in d_meshes:
    gi = {g.index: g.name for g in o.vertex_groups}
    for v in o.data.vertices:
        s = sum(g.weight * side(gi[g.group]) for g in v.groups)
        v.co.x += DXS * (1 if s > 0 else (-1 if s < 0 else (1 if v.co.x > 0 else -1)))

# ── 우리 날개를 떼어 낸다(깃 판 · 팔 관 · 날개 뼈)
import bmesh
gi = {g.index: g.name for g in body.vertex_groups}
bm = bmesh.new()
bm.from_mesh(body.data)
dl = bm.verts.layers.deform.verify()
# --stray-wing "head:2.1": 날개 뼈 무게가 잘못 묻은 덩어리(페리톤 뿔 — 자동 무게가 뿔 가지를 wing_upper 에 묶어 두었다)를 날개로 보지 않는다.
#   날개 뼈가 가장 센 정점끼리 이어진 덩어리 가운데 「날개 길이의 40 % 밖으로 안 나가고 · 높이 2.1 m(세계 z) 위로 올라가는」 것은 날개가 아니다 →
#   날개 뼈 무게를 그 뼈(head)로 옮긴다. 안 그러면 날개와 함께 지워진다. 메시는 UV 이음매로 갈려 있어 자리로 묶어 잇는다.
STRAY = opt("--stray-wing")
if STRAY:
    s_bone, s_z = STRAY.split(":")
    s_z = float(s_z)
    Wb = body.matrix_world
    major = {}
    for v in bm.verts:
        ws = v[dl]
        if ws and OUR_WING.search(gi[max(ws.items(), key=lambda kv: kv[1])[0]]):
            major[v] = Wb @ v.co
    pk = lambda v: tuple(round(c, 5) for c in v.co)
    par = {}

    def sfind(k):
        while par.setdefault(k, k) != k:
            par[k] = par[par[k]]
            k = par[k]
        return k

    for e in bm.edges:
        if e.verts[0] in major and e.verts[1] in major:
            par[sfind(pk(e.verts[0]))] = sfind(pk(e.verts[1]))
    comps = {}
    for v in major:
        comps.setdefault(sfind(pk(v)), []).append(v)
    tip_x = max(abs(c.x) for c in major.values())
    reach = abs(our_sh[0].x) + 0.4 * (tip_x - abs(our_sh[0].x))
    s_gi = body.vertex_groups[s_bone].index
    n_stray = n_comp = 0
    for vs in comps.values():
        if max(abs(major[v].x) for v in vs) < reach and max(major[v].z for v in vs) > s_z:
            n_comp += 1
            for v in vs:
                ws = v[dl]
                for k in [k for k in ws.keys() if OUR_WING.search(gi[k])]:
                    ws[s_gi] = ws.get(s_gi, 0.0) + ws[k]
                    del ws[k]
                n_stray += 1
    log(f"날개 뼈 무게가 잘못 묻은 덩어리 {n_comp} 개(정점 {n_stray})를 {s_bone} 로 옮김 — 날개 덩어리 {len(comps) - n_comp} · 닿는 한계 |x| {reach:.2f} m · 높이 {s_z} m")
kill = set()
for f in bm.faces:
    if f.material_index in fi:
        kill.update(f.verts)
for v in bm.verts:
    ws = v[dl]
    if ws:
        k, w = max(ws.items(), key=lambda kv: kv[1])
        if OUR_WING.search(gi[k]) and "--keep-arm-tube" not in argv:
            kill.add(v)
n_kill = len(kill)
CAP = "--cap-holes" in argv
vkey = lambda v: tuple(round(c, 5) for c in v.co)
ekey = lambda e: tuple(sorted((vkey(e.verts[0]), vkey(e.verts[1]))))


def open_edges():
    # 메시가 UV 이음매마다 갈려 있어(같은 자리에 정점 둘) 그냥 세면 이음매가 다 열린 가장자리다 → 자리로 묶어 면이 하나뿐인 가장자리만 고른다
    cnt = {}
    for e in bm.edges:
        k = ekey(e)
        cnt[k] = cnt.get(k, 0) + len(e.link_faces)
    return {k for k, c in cnt.items() if c == 1}


pre_open = open_edges() if CAP else set()          # 처음부터 열려 있던 가장자리는 메우지 않는다
bmesh.ops.delete(bm, geom=list(kill), context="VERTS")
if CAP:
    # --cap-holes: 날개를 잘라 낸 자리(어깨)에 생긴 구멍을 메운다 — 펴진 채 빚어진 날개(천둥새 · 할시온 · 늪새)는 뿌리 단면이 커서 이식 날개가 다 못 가리고,
    # 뚫린 채로 두면 게임에서 몸속이 들여다보인다. 잘린 가장자리를 이어진 것끼리 · 왼쪽 오른쪽으로 묶고, 묶음마다 가운데 점 하나에 부채꼴 면을 단다.
    # 새 면의 UV 는 그 가장자리의 UV(가운데 점은 두 끝의 중간) — 가장자리 깃 색이 가운데로 늘어난다. 날개 밑에 가려지는 자리다.
    uvl = bm.loops.layers.uv.verify()
    now_open = open_edges() - pre_open
    cut = [e for e in bm.edges if len(e.link_faces) == 1 and ekey(e) in now_open]
    par = {}

    def find(k):
        while par.setdefault(k, k) != k:
            par[k] = par[par[k]]
            k = par[k]
        return k

    for e in cut:
        par[find(vkey(e.verts[0]))] = find(vkey(e.verts[1]))
    groups = {}
    for e in cut:
        sx = (A @ ((e.verts[0].co + e.verts[1].co) / 2)).x >= 0
        groups.setdefault((find(vkey(e.verts[0])), sx), []).append(e)
    n_cap = 0
    for es in groups.values():
        if len(es) < 3:
            continue
        vs = {v for e in es for v in e.verts}
        cen = bm.verts.new(sum((v.co for v in vs), Vector((0, 0, 0))) / len(vs))
        acc = {}
        for v in vs:
            for k, w in v[dl].items():
                acc[k] = acc.get(k, 0.0) + w / len(vs)
        for k, w in acc.items():
            cen[dl][k] = w
        for e in es:
            l = e.link_loops[0]                     # 남은 면에서 이 가장자리는 l.vert → 다음 정점으로 돈다 — 새 면은 거꾸로 돌아야 겉이 맞는다
            v1, v2 = l.vert, l.link_loop_next.vert
            uv1, uv2 = l[uvl].uv.copy(), l.link_loop_next[uvl].uv.copy()
            f = bm.faces.new((v2, v1, cen))
            f.material_index = l.face.material_index
            f.smooth = True
            for fl, uv in zip(f.loops, (uv2, uv1, (uv1 + uv2) / 2)):
                fl[uvl].uv = uv
            n_cap += 1
    big = sorted((len(es) for es in groups.values()), reverse=True)[:4]
    log(f"잘라 낸 자리 메움: 잘린 가장자리 {len(cut)} · 묶음 {len(groups)}(큰 것 {big}) → 부채꼴 면 {n_cap}")
    bm.verts.ensure_lookup_table()
chest_i = body.vertex_groups["chest"].index
moved = 0
for v in bm.verts:
    ws = v[dl]
    for k in [k for k in ws.keys() if OUR_WING.search(gi[k])]:
        ws[chest_i] = ws.get(chest_i, 0.0) + ws[k]
        del ws[k]
        moved += 1
bm.to_mesh(body.data)
bm.free()
for g in [g for g in body.vertex_groups if OUR_WING.search(g.name)]:
    body.vertex_groups.remove(g)
log(f"우리 몸: 깃 판 · 팔 관 정점 {n_kill} 지움 → {len(body.data.vertices)} 정점 · 날개 뼈 무게 {moved} 개를 chest 로")

# ── 세계 잠금(--lock): 날 때는 날개를 기증자의 세계 방향 그대로 둔다(우리 몸 기울기가 기증자와 달라도 날갯짓 면이 눕지 않게).
#    기증자 가슴의 「쉰 자세에서 돈 만큼」을 표본 시각마다 떠 둔다(이미 옮긴 뒤라 우리 공간 값이다).
def parse(spec):
    p = spec.split(":")
    return p[0], float(p[1]), float(p[2]), (len(p) > 3 and p[3] == "pp")


def sample_times(nfr, t0, t1, pp):
    out = []
    for f in range(nfr + 1):
        u = f / nfr if nfr else 0
        if pp:
            u = 1 - abs(2 * u - 1)
        out.append(t0 + (t1 - t0) * u)
    return out


LOCKS = {}
for spec in multi("--lock"):
    n, v = spec.split("=")
    a, b = (v.split(">") + [v])[:2]
    LOCKS[n] = (float(a), float(b))
TILTS = {}      # 접힌 날개를 어깨 가운데를 축으로 뒤 · 위로 드는 고정 각(도) — 접힌 깃 끝이 땅에 닿을 때. a>b 는 처음 → 끝
for spec in multi("--tilt"):
    n, v = spec.split("=")
    a, b = (v.split(">") + [v])[:2]
    TILTS[n] = (float(a), float(b))
new_len = {n: int(sp.split(":")[0]) for n, sp in NEWS}
REPEAT = {m.split("=")[0]: int(m.split("=")[1]) for m in multi("--repeat")}        # 우리 몸 키를 n 번 되풀이(루프 동작을 길게)
STRETCH = {m.split("=")[0]: float(m.split("=")[1]) for m in multi("--stretch")}    # 우리 몸 키를 배로 느리게
PLAN = []
for name, spec in MAPS:
    dname, t0, t1, pp = parse(spec)
    base_len = 0 if name in new_len else int(round(our_actions[name].frame_range[1] - our_actions[name].frame_range[0]))
    nfr = new_len[name] if name in new_len else int(round(base_len * REPEAT.get(name, 1) * STRETCH.get(name, 1)))
    PLAN.append((name, dname, t0, t1, pp, nfr))
D_CHEST_ROT = {}
d_rest_inv = d_arm.data.bones[D_CHEST].matrix_local.inverted()
for name, dname, t0, t1, pp, nfr in PLAN:
    if name not in LOCKS:
        continue
    ad = d_arm.animation_data or d_arm.animation_data_create()
    for tr in ad.nla_tracks:
        tr.mute = True
    ad.action = d_actions[dname]
    if getattr(ad.action, "slots", None) and len(ad.action.slots):
        ad.action_slot = ad.action.slots[0]
    rows = []
    for t in sample_times(nfr, t0, t1, pp):
        scene.frame_set(int(t), subframe=t - int(t))
        rows.append((d_arm.pose.bones[D_CHEST].matrix @ d_rest_inv).to_quaternion())
    D_CHEST_ROT[name] = rows
    d_arm.animation_data.action = None
PIVOT = Vector((0, our_mid.y, our_mid.z))

# ── 뼈대 합치기: 기증자 날개 뼈를 우리 가슴 아래로
d_parent = {b.name: (b.parent.name if b.parent else None) for b in d_arm.data.bones}
wing_bones = [b.name for b in d_arm.data.bones if is_wing(b.name)]
bpy.ops.object.select_all(action="DESELECT")
d_arm.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.join()
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
W = set(wing_bones)
for n in wing_bones:
    b = eb[n]
    s = side(n)
    if s:
        b.head.x += DXS * s
        b.tail.x += DXS * s
for n in wing_bones:
    b = eb[n]
    p = d_parent[n]
    if p not in W:
        b.use_connect = False
        b.parent = eb[PARENT_MAP.get(p, "chest")]
drop = [b.name for b in eb if (b.name in d_parent and b.name not in W) or OUR_WING.search(b.name)]
for n in drop:
    eb.remove(eb[n])
bpy.ops.object.mode_set(mode="OBJECT")
ROOTS = [n for n in wing_bones if d_parent[n] not in W]
log(f"뼈: 기증자 날개 뼈 {len(wing_bones)} 붙임 · 뺀 뼈 {len(drop)} → 모두 {len(arm.data.bones)}")

# ── 메시 합치기(무게 이름 정리 → 한 메시)
for o in d_meshes:
    for g in list(o.vertex_groups):
        if g.name in W:
            continue
        tgt = PARENT_MAP.get(g.name, "tail.001" if g.name.startswith("Tail") else ("spine.001" if g.name.startswith("Leg") else "chest"))
        tg = o.vertex_groups.get(tgt) or o.vertex_groups.new(name=tgt)
        for v in o.data.vertices:
            for e in v.groups:
                if e.group == g.index and e.weight > 0:
                    tg.add([v.index], e.weight, "ADD")
        o.vertex_groups.remove(g)
    for m in o.modifiers:
        if m.type == "ARMATURE":
            m.object = arm
    o.parent = arm
    o.matrix_parent_inverse = arm.matrix_world.inverted()
    # 색 텍스처가 쓰는 UV 를 우리 몸의 첫 UV 이름으로(합칠 때 이름으로 짝짓는다)
    if o.data.uv_layers and body.data.uv_layers:
        o.data.uv_layers[0].name = body.data.uv_layers[0].name
bpy.ops.object.select_all(action="DESELECT")
for o in d_meshes:
    o.select_set(True)
body.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=INFL)
bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
log(f"메시: {len(body.data.vertices)} 정점 · 재질 {[m.name for m in body.data.materials if m]} · 정점당 뼈 ≤ {INFL}")


# ── 동작: 우리 몸 키 + 기증자 날개 키
def fcurves(action):
    if getattr(action, "layers", None):
        for layer in action.layers:
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    for fc in bag.fcurves:
                        yield bag, fc
    else:
        for fc in action.fcurves:
            yield action, fc


def donor_table(action):
    tab = {}
    for _, fc in fcurves(action):
        m = re.match(r'pose\.bones\["(.+?)"\]\.(\w+)', fc.data_path)
        if m and m.group(1) in W:
            tab.setdefault((m.group(1), m.group(2)), {})[fc.array_index] = fc
    return tab


def use(action):
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = action
    if action is not None and getattr(action, "slots", None) and len(action.slots):
        ad.action_slot = action.slots[0]


pb = arm.pose.bones
for n in wing_bones:
    pb[n].rotation_mode = "QUATERNION"
body_bones = [b.name for b in arm.data.bones if b.name not in W]
IDENT = {"rotation_quaternion": (1, 0, 0, 0), "location": (0, 0, 0), "scale": (1, 1, 1)}
made, rep_actions = [], []


def body_pose_at(action, frame):
    use(action)
    scene.frame_set(int(frame), subframe=frame - int(frame))
    return {n: (pb[n].rotation_quaternion.copy(), pb[n].location.copy()) for n in body_bones}


def bake(name, base, nfr, dname, t0, t1, pp, body_seq=None):
    don = donor_table(d_actions[dname])
    if base is not None:
        act = base.copy()
        for bag, fc in list(fcurves(act)):
            m = re.match(r'pose\.bones\["(.+?)"\]', fc.data_path)
            if m and m.group(1) not in arm.data.bones:
                bag.fcurves.remove(fc)
        base.name = name + "_src"
    else:
        if name in our_actions:
            our_actions[name].name = name + "_src"
        act = bpy.data.actions.new(name)
    act.name = name
    use(act)
    if body_seq:
        moved = {n for n in body_bones if any(row[n][1].length > 1e-6 for row in body_seq)}
        for f, row in enumerate(body_seq):
            for n in body_bones:
                pb[n].rotation_mode = "QUATERNION"
                pb[n].rotation_quaternion = row[n][0]
                pb[n].location = row[n][1]
                pb[n].keyframe_insert("rotation_quaternion", frame=f, group=n)
                if n in moved:
                    pb[n].keyframe_insert("location", frame=f, group=n)
        use(act)
    times = sample_times(nfr, t0, t1, pp)
    nkeys = 0
    lock = LOCKS.get(name)
    tilt = TILTS.get(name)
    rooted = bool(lock or tilt)
    if rooted:    # 뿌리 뼈(부모가 우리 뼈)만: 새 바탕값 = 쉰⁻¹ · G · 쉰 · 바탕값, G = 우리 가슴 돌림⁻¹ · 기증자 가슴 돌림(어깨 가운데를 축으로) · 드는 각
        chest_rest_inv = arm.data.bones["chest"].matrix_local.inverted()
        for f, t in enumerate(times):
            scene.frame_set(f)
            u = f / nfr if nfr else 0
            g = Quaternion()
            if lock:
                r_o = (pb["chest"].matrix @ chest_rest_inv).to_quaternion()
                g = Quaternion().slerp(r_o.inverted() @ D_CHEST_ROT[name][f], lock[0] + (lock[1] - lock[0]) * u)
            if tilt:
                g = g @ Quaternion((1, 0, 0), math.radians(tilt[0] + (tilt[1] - tilt[0]) * u))
            G = Matrix.Translation(PIVOT) @ g.to_matrix().to_4x4() @ Matrix.Translation(-PIVOT)
            for bn in ROOTS:
                val = {}
                for path in IDENT:
                    comps = don.get((bn, path), {})
                    val[path] = [comps[i].evaluate(t) if i in comps else IDENT[path][i] for i in range(len(IDENT[path]))]
                basis = Matrix.LocRotScale(Vector(val["location"]) * K, Quaternion(val["rotation_quaternion"]), Vector(val["scale"]))
                rest = arm.data.bones[bn].matrix_local
                loc, rot, sc = (rest.inverted() @ G @ rest @ basis).decompose()
                pb[bn].location, pb[bn].rotation_quaternion, pb[bn].scale = loc, rot, sc
                pb[bn].keyframe_insert("location", frame=f, group=bn)
                pb[bn].keyframe_insert("rotation_quaternion", frame=f, group=bn)
                nkeys += 2
    for (bn, path), comps in don.items():
        if path not in IDENT or (rooted and bn in ROOTS):
            continue
        vals = [[comps[i].evaluate(t) if i in comps else IDENT[path][i] for i in range(len(IDENT[path]))] for t in times]
        if path != "rotation_quaternion" and all(max(abs(a - b) for a, b in zip(v, IDENT[path])) < 1e-6 for v in vals):
            continue
        for f, v in enumerate(vals):
            if path == "location":
                v = [x * K for x in v]
            setattr(pb[bn], path, v)
            pb[bn].keyframe_insert(path, frame=f, group=bn)
            nkeys += 1
    act.use_fake_user = True
    use(None)
    for n in wing_bones:
        pb[n].rotation_quaternion, pb[n].location, pb[n].scale = (1, 0, 0, 0), (0, 0, 0), (1, 1, 1)
    made.append(act)
    rep_actions.append({"name": name, "frames": nfr, "seconds": round(nfr / FPS, 3), "donor": dname, "t0": t0, "t1": t1, "pingpong": pp, "wing_keys": nkeys})
    log(f"동작 {name}: {nfr} 프레임({nfr / FPS:.2f} s) ← {dname} f{t0:g} ~ f{t1:g}{' 왕복' if pp else ''} · 날개 키 {nkeys}")


SEQ = {}      # 몸 키를 새로 깔아야 하는 동작: 섞기(--new) · 되풀이(--repeat) · 느리게(--stretch) — 원본 동작에서 먼저 떠 둔다
for name, spec in NEWS:
    nfr, mix = spec.split(":")
    nfr = int(nfr)
    a_, b_ = mix.split(">")
    pa, pbm = body_pose_at(our_actions[a_], 0), body_pose_at(our_actions[b_], 0)
    rows = []
    for f in range(nfr + 1):
        u = f / nfr
        u = u * u * (3 - 2 * u)
        rows.append({n: (pa[n][0].slerp(pbm[n][0], u), pa[n][1].lerp(pbm[n][1], u)) for n in body_bones})
    SEQ[name] = rows
for name, dname, t0, t1, pp, nfr in PLAN:
    if name in REPEAT or name in STRETCH:
        base = our_actions[name]
        bl = base.frame_range[1] - base.frame_range[0]
        k = STRETCH.get(name, 1)
        SEQ[name] = [body_pose_at(base, base.frame_range[0] + ((f / k) % bl if (f / k) < bl * REPEAT.get(name, 1) else bl)) for f in range(nfr + 1)]
        if name in REPEAT:
            SEQ[name][-1] = SEQ[name][0]
use(None)
for n in body_bones:
    pb[n].rotation_quaternion, pb[n].location = (1, 0, 0, 0), (0, 0, 0)
for name, dname, t0, t1, pp, nfr in PLAN:
    if name in SEQ:
        bake(name, None, nfr, dname, t0, t1, pp, SEQ[name])
    else:
        bake(name, our_actions[name], nfr, dname, t0, t1, pp)

for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
for a in list(bpy.data.actions):
    if a not in made:
        bpy.data.actions.remove(a)
for act in made:
    tr = arm.animation_data.nla_tracks.new()
    tr.name = act.name
    tr.strips.new(act.name, 0, act)
os.makedirs(os.path.dirname(DST), exist_ok=True)
kw = dict(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS")
try:
    bpy.ops.export_scene.gltf(export_influence_nb=INFL, **kw)
except TypeError:
    bpy.ops.export_scene.gltf(**kw)
log(f"저장 {DST} — 뼈 {len(arm.data.bones)} · 정점 {len(body.data.vertices)} · 동작 {[a.name for a in made]}")
if REPORT:
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump({"ours": os.path.basename(OURS), "donor": os.path.basename(DONOR), "scale": K, "pitch_deg": PITCH, "auto_pitch_deg": auto_pitch, "shoulder_shift_m": DXS,
                   "our_L_m": our_L, "donor_L_m": d_L, "bones": len(arm.data.bones), "wing_bones": len(wing_bones), "verts": len(body.data.vertices), "influences": INFL, "fps": FPS, "actions": rep_actions}, f, ensure_ascii=False, indent=1)

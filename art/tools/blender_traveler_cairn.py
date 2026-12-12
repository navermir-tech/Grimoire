# 길손의 돌무더기(탑 문턱 흥미지점 2, docs/dev/tower-poi.md#cairn) — 사람 손으로 쌓은 돌탑 하나 + 꽂은 깃대 · 붉은 천.
#   "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P art/tools/blender_traveler_cairn.py -- art/env/traveler-cairn
# 출력: SM_TravelerCairn.glb(1 m = 100 언리얼 단위, 원점 = 땅 가운데, 앞 = +X — 언리얼에서 +X 를 큰길로 돌린다. 천 넓은 면도 +X 를 본다)
#       + .blend + 미리보기(앞 · 옆 · 뒤 · 사람 키 막대 1.8 m).
# 재질 칸(kit_common 슬롯 이름 — 언리얼 tower_poi_assets.py 가 고른다): Stone · StoneDark(돌, 섞어 쌓음) · Wood(깃대) · Banner(천 → MI_GrimEnv_BannerRed).
#
# 왜(12-12 사용자 「탑 둘레 꾸밈에서 돌무더기 부분이 가장 어색해」): 옛 SM_Tower2_Cairn 은 매끈한 구 여섯(빵 · 조약돌 같음)이 서로 거의 닿지 않고
# 남색 원통이 옆으로 삐져나왔고, 1.2 m 로 낮아 4.2 m 길 표지 기둥 · 맨 깃대 원기둥이 따로 서서 「돌무더기」 셋이 흩어져 보였다.
# → 넓은 밑 더미(납작하게 깨진 돌이 안으로 기대 쌓임) 위에 콘셉트(tower-yard-cairn-sheet)의 납작돌 탑을 올리고, 깃대를 더미에 꽂아 하나로 묶는다.
# 돌마다 아래 돌 · 땅에 실제로 닿게 쌓는다(BVH 로 내려 놓기 — 떠 있는 돌 · 서로 파묻힌 돌 없음). 생성 도구 · 판매자 파일은 쓰지 않는다.
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils import noise as mnoise
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tower_kit"))
sys.dont_write_bytecode = True
OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(HERE, "..", "env", "traveler-cairn"))
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
import kit_common  # noqa: E402
from kit_common import Kit, R, T, cylinder, set_stone_detail, stone_block  # noqa: E402

NAME = "SM_TravelerCairn"
GROUND_SINK = 0.16      # 밑돌은 땅에 이만큼 묻는다(비탈 10 cm/m 에서도 낮은 쪽이 뜨지 않게)
OVERLAP = 0.012         # 얹은 돌이 아래 돌에 파고드는 깊이(틈이 빛에 새지 않게)
POLE_TOP = 6.4          # 깃대 끝 높이(옛 깃대 6.5 m 와 같은 키 — 큰길에서 보이는 표지)
# 자리 땅 기울기(메시 지역 좌표, m 당 m): 12-12 L_OpenBeta 에 놓인 소품 13 개 높이로 맞춘 평면 — 동 11 · 북 8 cm/m 오름,
# 언리얼 요 −139°(앞 +X 가 큰길) 로 돌리면 앞(큰길 쪽)이 내리막. 밑단 · 발치 돌이 이 비탈을 따라 앉는다(평지로 쌓으면 큰길 쪽 발치가 뜸)
SLOPE_X, SLOPE_Y = -0.131, -0.033

kit = Kit(NAME, seed=20261212)
rng = kit.rng
set_stone_detail(2)
placed = {"verts": [], "polys": []}     # 받침이 되는 돌(월드) — 다음 돌을 내려놓을 BVH. 같은 단 이웃은 단이 끝난 뒤 넣는다(이웃 위로 올라타 탑이 솟지 않게)
pending = {"verts": [], "polys": []}


def commit():
    base = len(placed["verts"])
    placed["verts"].extend(pending["verts"])
    placed["polys"].extend([[base + i for i in poly] for poly in pending["polys"]])
    pending["verts"], pending["polys"] = [], []


def rubble(L, D, H, ends=False):
    """깨진 납작 들돌: 타원체(길이 L · 폭 D) 위아래를 결 따라 쪼갠 평평한 면(H 두께) + 끝 · 옆을 1~3 번 깬 면, 결 노이즈.
    상자에서 깎은 돌(옛 첫 판)은 두꺼운 상자 · 접힌 주름으로 보여서 — 둥근 닳은 테 + 날 선 깬 면이 콘셉트 돌에 가깝다."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.5)
    ez = H * 0.62
    for v in bm.verts:
        v.co = Vector((v.co.x * L, v.co.y * D, v.co.z * 2 * ez))

    def cut(n, dist):
        n = n.normalized()
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=n * dist, plane_no=n, clear_outer=True)
        edges = [e for e in bm.edges if e.is_boundary]
        if edges:
            bmesh.ops.holes_fill(bm, edges=edges, sides=0)

    def reach(n):
        n = n.normalized()
        return math.sqrt((L / 2 * n.x) ** 2 + (D / 2 * n.y) ** 2 + (ez * n.z) ** 2)

    for sgn in (1, -1):                                          # 결 따라 쪼갠 윗면 · 밑면
        n = Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), sgn))
        cut(n, H / 2 * rng.uniform(0.86, 0.96))
    if ends:                                                     # 단 돌: 두 끝을 깬 면으로 뭉툭하게(둥근 끝은 옆에서 소시지 · 빵처럼 보였다 — 12-12 1단계 그림)
        for sx in (1, -1):
            n = Vector((sx, rng.uniform(-0.25, 0.25), rng.uniform(-0.2, 0.2)))
            cut(n, reach(n) * rng.uniform(0.74, 0.86))
    for _ in range(rng.choice((1, 2, 2, 3)) if ends else rng.choice((2, 2, 3, 3, 4))):   # 깬 면(끝 · 옆)
        a = rng.uniform(0, math.tau)
        n = Vector((math.cos(a), math.sin(a), rng.uniform(-0.35, 0.35)))
        cut(n, reach(n) * rng.uniform(0.55, 0.8))
    seed = Vector((rng.uniform(0, 100), rng.uniform(0, 100), rng.uniform(0, 100)))
    size = min(L, D)
    for v in bm.verts:
        v.co.z += mnoise.noise(Vector((v.co.x, v.co.y, 0.0)) * (1.4 / size) + seed) * H * 0.14     # 결이 살짝 휜 판(고르게 깎은 떡이 아니게)
        v.co += mnoise.noise_vector(v.co * (3.0 / size) + seed) * size * 0.035
    return bm


def bm_world(bm, M):
    return [M @ v.co for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces]


def drop(bm, x, y, yaw, tilt_dir, tilts, mat, on_ground=True, sink=None, spread=25):
    """돌을 (x, y) 위에서 떨어뜨려 아래 돌 · 땅에 닿는 높이에 놓는다.
    기울기 후보(tilts, 도) × 기우는 쪽(tilt_dir ± spread) 가운데 밑면이 받침(돌 · 땅)에 가장 고르게 붙는 것을 고른다 —
    한 끝만 걸치고 다른 끝이 뜬 돌이 없게(실제로 놓으면 돌이 기울어 양쪽에 닿는다)."""
    bm.verts.ensure_lookup_table()
    tree = BVHTree.FromPolygons(placed["verts"], placed["polys"]) if placed["polys"] else None
    sink_m = GROUND_SINK if sink is None else sink
    best = None
    for dd in ((-spread, 0, spread) if spread else (0,)):
        for tilt in tilts:
            td = tilt_dir + dd
            rot = Matrix.Rotation(math.radians(td), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "Y") @ Matrix.Rotation(math.radians(yaw - td), 4, "Z")
            M0 = Matrix.Translation(Vector((x, y, 0.0))) @ rot
            pts = [M0 @ v.co for v in bm.verts]
            zc = sum(p.z for p in pts) / len(pts)
            needs = []
            for p in pts:
                if p.z > zc:
                    continue
                need = (SLOPE_X * p.x + SLOPE_Y * p.y - sink_m) - p.z if on_ground else None
                if tree:
                    hit = tree.ray_cast(Vector((p.x, p.y, p.z + 20.0)), Vector((0, 0, -1)), 40.0)
                    if hit[0] is not None:
                        need = hit[0].z - p.z if need is None else max(need, hit[0].z - p.z)
                if need is not None:
                    needs.append(need)
            if not needs:
                continue
            lift = max(needs) - OVERLAP
            gap = lift - sum(needs) / len(needs)          # 밑면 평균 틈(작을수록 고르게 붙음)
            if best is None or gap < best[0]:
                best = (gap, lift, M0)
    if best is None:
        raise RuntimeError(f"받침 없음 ({x:.2f}, {y:.2f})")
    gap, lift, M0 = best
    M = Matrix.Translation(Vector((0, 0, lift))) @ M0
    vs, ps = bm_world(bm, M)
    base = len(pending["verts"])
    pending["verts"].extend(vs)
    pending["polys"].extend([[base + i for i in poly] for poly in ps])
    top = max(v.z for v in vs)
    kit.add(bm, M, mat)
    return top


def stone_mat():
    return "StoneDark" if rng.random() < 0.6 else "Stone"


# ── 1. 단을 둘러 쌓은 원뿔 돌무더기(길손이 하나씩 얹은 돌 — 단마다 이음매가 엇갈림) ──
COURSES = [(1.1, 0.24), (0.99, 0.22), (0.88, 0.21), (0.77, 0.2), (0.66, 0.19), (0.55, 0.18), (0.44, 0.17), (0.34, 0.16)]   # (바깥 반지름 m, 두께 m)
a0 = rng.uniform(0, 360)
for k, (r_out, h) in enumerate(COURSES):
    depth = min(0.5, r_out * 0.95) * rng.uniform(0.8, 0.95)
    r_mid = max(r_out - depth / 2, 0.12)
    rows = [(r_mid, depth, 1.06)]
    if r_mid - depth * 0.75 > 0.15:                               # 안 줄(속 채움 돌) — 바깥 줄 틈 뒤가 빈 속 · 흙이 아니라 돌로 보이게
        rows.append((r_mid - depth * 0.75, depth * 0.9, 1.0))
    for row_r, row_d, jit in rows:
        circ = 2 * math.pi * row_r
        lengths = []
        while sum(lengths) < circ * 1.1 or len(lengths) < 3:      # 크고 작은 돌을 섞어 둘레를 채움(고른 소시지 고리가 아니게)
            lengths.append(0.5 * rng.choice((0.6, 0.75, 0.9, 1.0, 1.15)))
        k_fit = circ * 1.25 / sum(lengths)                       # 이웃과 살짝 겹침
        a = a0 + rng.uniform(0, 30)
        for L in lengths:
            L *= k_fit
            span = L / circ * 360.0
            am = a + span / 2
            a += span
            r = row_r * rng.uniform(2.0 - jit, jit)
            bm = rubble(L / 0.8, row_d * rng.uniform(0.85, 1.05), h * rng.uniform(0.9, 1.35), ends=True)   # 끝을 깨면 길이가 약 0.8 배
            drop(bm, r * math.cos(math.radians(am)), r * math.sin(math.radians(am)), am + 90 + rng.uniform(-14, 14), am, range(-6, 8, 2), stone_mat(), sink=0.12, spread=0)
    a0 += rng.uniform(25, 50)
    commit()
top_course = max(v.z for v in placed["verts"])

# ── 2. 갓: 콘셉트(tower-yard-cairn-sheet)의 납작돌 탑 셋 + 꼭지 돌 — 맨 단보다 넓게 얹어 뚜껑처럼 ──
cx, cy = 0.0, 0.0
top = 0.0
for k, (w, d, h) in enumerate(((0.66, 0.54, 0.17), (0.5, 0.42, 0.16), (0.36, 0.3, 0.15), (0.2, 0.17, 0.12))):
    cx += rng.uniform(-0.03, 0.03)
    cy += rng.uniform(-0.03, 0.03)
    top = drop(rubble(w, d, h), cx, cy, rng.uniform(0, 360), rng.uniform(0, 360), (0, 2, 4, 6), "Stone" if k % 2 == 0 else "StoneDark", on_ground=False, spread=60)
    commit()

# ── 3. 속(단 틈으로 보이는 안쪽 — 짙은 돌 원뿔, 받침 아님) ──
core = bmesh.new()                                              # 원뿔꼴 덩이(구를 위로 좁혀) — 안 줄 돌 뒤 가운데만 채운다
bmesh.ops.create_icosphere(core, subdivisions=3, radius=1.0)
cseed = Vector((rng.uniform(0, 100), rng.uniform(0, 100), 0))
for v in core.verts:
    z = (v.co.z + 1.0) / 2.0 * 1.45
    f = 0.62 * (1.0 - 0.87 * z / 1.45)
    v.co = Vector((v.co.x * f, v.co.y * f, z))
    v.co += mnoise.noise_vector(v.co * 5.0 + cseed) * 0.06
kit.add(core, Matrix.Translation(Vector((0, 0, -0.12 - 0.62 * math.hypot(SLOPE_X, SLOPE_Y)))), "StoneDark")

# ── 3b. 단 턱에 얹은 작은 돌(길손이 하나씩 올린 돌) ──
for k in range(0):      # 12-12 1단계: 턱 위 작은 돌이 가장자리에 걸쳐 뿔처럼 튀어나와 보여 뺐다
    ang = rng.uniform(0, 360)
    r = rng.uniform(0.3, 1.0)
    sz = rng.uniform(0.13, 0.22)
    drop(rubble(sz, sz * rng.uniform(0.65, 0.9), sz * rng.uniform(0.33, 0.42)), r * math.cos(math.radians(ang)), r * math.sin(math.radians(ang)), rng.uniform(0, 360), rng.uniform(0, 360), range(0, 30, 5), stone_mat(), on_ground=False, spread=60)
commit()

# ── 4. 발치: 밑단에 기대 누운 큰 판돌(안 끝은 돌무더기 · 바깥 끝은 땅) · 굴러 나온 작은 돌 ──
for k in range(7):
    a = k * 360.0 / 7 + rng.uniform(-15, 15)
    r = rng.uniform(1.18, 1.32)
    L = rng.uniform(0.5, 0.72)
    drop(rubble(L, L * rng.uniform(0.6, 0.8), rng.uniform(0.13, 0.18)), r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), a + rng.uniform(-25, 25), a, range(0, 36, 4), stone_mat(), sink=0.08, spread=0)
commit()
for k in range(12):
    a = rng.uniform(0, 360)
    r = rng.uniform(1.4, 2.0)
    sz = rng.uniform(0.12, 0.28)
    drop(rubble(sz, sz * rng.uniform(0.6, 0.9), sz * rng.uniform(0.4, 0.55)), r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), rng.uniform(0, 360), rng.uniform(0, 360), (0, 4, 8), stone_mat(), sink=sz * 0.25, spread=0)
commit()

# ── 4. 깃대: 더미 뒤쪽(−X)에 꽂은 굽은 막대 셋 마디 + 감은 끈 · 천은 +Y 로 날려 넓은 면이 +X(큰길)를 본다 ──
foot = Vector((-0.4, 0.18, 0.2))          # 돌무더기 뒤 비탈(높이 약 1.4 m 에서 나옴) — 밑동은 단 돌 사이에 묻힘
mid1 = Vector((-0.45, 0.2, 2.4))
mid2 = Vector((-0.5, 0.17, 4.3))
tip = Vector((-0.56, 0.21, POLE_TOP))


def pole(a, b, r0, r1):
    d = b - a
    M = Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "X").to_matrix().to_4x4()
    kit.add(cylinder(r0, d.length + 0.04, 10, radius_top=r1, center_z=True), M, "Wood", smooth=True)


pole(foot, mid1, 0.062, 0.056)
pole(mid1, mid2, 0.056, 0.048)
pole(mid2, tip, 0.048, 0.038)
for z in (1.6, 1.7, 5.25, 6.1):      # 감은 끈(돌무더기에서 나온 곳 · 천 위아래)
    p = foot.lerp(mid1, (z - foot.z) / (mid1.z - foot.z)) if z < mid1.z else mid2.lerp(tip, (z - mid2.z) / (tip.z - mid2.z))
    kit.add(cylinder(0.072 if z < 2 else 0.055, 0.05, 12, center_z=True), Matrix.Translation(p), "Wood", smooth=True)


def pennant(z_top, z_bot, length, tail, wave, droop):
    """깃대에 묶인 천 한 장(두 면) — u = 깃대에서 끝(+Y), v = 아래 → 위. 끝은 제비꼬리. UV 0~1(배너 그림 한 장)"""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    nu, nv = 14, 6
    grid = []
    for j in range(nv + 1):
        v = j / nv
        row = []
        for i in range(nu + 1):
            u = i / nu
            h = (z_top - z_bot) * (1.0 - 0.45 * u)                      # 끝으로 갈수록 좁게
            zc = z_top - (z_top - z_bot) * 0.5 - droop * u * u
            z = zc + (v - 0.5) * h
            cut = tail * (1.0 - abs(v - 0.5) * 2.0) if u > 0.999 else 0.0   # 제비꼬리(가운데가 파임)
            y = tip.y + 0.04 + length * u - cut
            x = tip.x + math.sin(u * math.pi * 1.6 + 0.4) * wave * u + mnoise.noise(Vector((u * 3.0, v * 2.0, 0.5))) * 0.03
            row.append((bm.verts.new((x, y, z)), (u, v)))
        grid.append(row)
    faces = []
    for j in range(nv):
        for i in range(nu):
            q = (grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])
            f = bm.faces.new([c[0] for c in q])
            for loop, c in zip(f.loops, q):
                loop[uv].uv = c[1]
            faces.append(f)
    back = bmesh.ops.duplicate(bm, geom=faces)["geom"]
    bmesh.ops.reverse_faces(bm, faces=[f for f in back if isinstance(f, bmesh.types.BMFace)])
    kit.add(bm, Matrix(), "Banner", smooth=True, keep_uv=True)


pennant(6.05, 5.0, 1.35, 0.32, 0.16, 0.22)
pennant(5.0, 4.6, 0.75, 0.16, 0.10, 0.12)      # 아래 작은 띠(날리는 꼴 — 옛 둘째 천)

obj = kit.build()
dims = obj.dimensions
tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
print(f"[traveler_cairn] {NAME}: {dims.x:.2f} × {dims.y:.2f} × {dims.z:.2f} m, 삼각형 {tris}, 돌탑 꼭대기 {top:.2f} m, 슬롯 {[m.name for m in obj.data.materials]}")
kit_common.export_glb(obj, os.path.join(OUT, NAME + ".glb"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, NAME + ".blend"))

# ── 미리보기: 앞(+X, 큰길에서) · 옆 · 뒤, 사람 키 막대 1.8 m ──
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "MATERIAL"
scene.render.resolution_x, scene.render.resolution_y = 900, 1100
for m in obj.data.materials:
    if m.name == "Banner":
        m.diffuse_color = (0.75, 0.12, 0.06, 1)
man = bpy.data.objects.new("man", bpy.data.meshes.new("man"))
bmm = bmesh.new()
bmesh.ops.create_cube(bmm, size=1.0)
bmesh.ops.scale(bmm, vec=Vector((0.35, 0.25, 1.8)), verts=bmm.verts)
bmesh.ops.translate(bmm, vec=Vector((0.4, -1.7, 0.9)), verts=bmm.verts)
bmm.to_mesh(man.data)
scene.collection.objects.link(man)
gnd = bpy.data.objects.new("ground", bpy.data.meshes.new("ground"))      # 자리 비탈(뜬 돌 확인용 — 내보내지 않음)
bmg = bmesh.new()
bmesh.ops.create_grid(bmg, x_segments=2, y_segments=2, size=4.0)
for v in bmg.verts:
    v.co.z = SLOPE_X * v.co.x + SLOPE_Y * v.co.y
bmg.to_mesh(gnd.data)
gmat = bpy.data.materials.new("GroundPreview")
gmat.diffuse_color = (0.35, 0.5, 0.25, 1)
gnd.data.materials.append(gmat)
scene.collection.objects.link(gnd)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
for tag, pos, aim in (("front", (8.0, -1.2, 1.8), (0, 0, 2.6)), ("side", (0.6, -8.5, 1.6), (0, 0, 2.6)), ("back", (-7.5, 2.5, 2.2), (0, 0, 2.6)), ("closeup", (3.0, -0.9, 1.5), (0, 0, 0.9)), ("foot_downhill", (3.2, 1.6, 0.25), (0, 0, 0.2))):
    cam.location = pos
    cam.rotation_euler = (Vector(aim) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, f"{NAME}_preview_{tag}.png")
    bpy.ops.render.render(write_still=True)
print("[traveler_cairn] 끝")

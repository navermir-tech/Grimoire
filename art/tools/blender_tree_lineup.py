# 나무 나란히 보기(2026-12-10 — Q458 첫 표본 나무 A/B/C 그림체 판정): art/trees/*.glb 를 한 장면에 실제 크기로 세우고
# 같은 해 · 같은 하늘 · 같은 거리에서 찍는다. 미리 보기와 같은 재질(blender_oak_preview.material)을 쓴다.
#   blender -b --factory-startup -P art/tools/blender_tree_lineup.py -- <결과 폴더>
#   → lineup.png(모두 한 줄 · 같은 거리) · group_big.png · group_small.png · group_bush.png(종마다 표본과 지금 나무) · grove.png(섞어 심은 숲 · 눈높이) · grove_back.png(역광)
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blender_oak_preview as P  # noqa: E402

TREES = P.TREES
OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(TREES, "lineup")
os.makedirs(OUT, exist_ok=True)

LINE = ["A", "Big1", "Big2", "Big3", "Mid1", "Mid2", "B", "Small1", "Small2", "Apple1", "C", "Bush1", "Bush2", "Bush3"]
GROUPS = {"big": ["A", "Big1", "Big2", "Mid1"], "small": ["B", "Small1", "Small2", "Apple1"], "bush": ["C", "Bush1", "Bush2", "Bush3"]}
# 섞어 심은 숲(눈높이에서 표본이 섞여 튀는지) — (이름, x, y, 돌림°)
GROVE = [("Big2", -14, 34, 20), ("A", 9, 40, 140), ("Mid1", 28, 30, 70), ("Small1", -26, 18, 200), ("B", 1, 20, 300),
         ("Small2", 18, 14, 40), ("Apple1", -8, 8, 110), ("C", -16, 2, 10), ("Bush1", 7, 0, 250), ("Bush3", 16, -2, 80), ("Bush2", -3, -4, 160)]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bark = P.material("BarkP", "T_GrimOak_Bark.png", normal="T_GrimOak_Bark_N.png")
leaf = P.material("LeafP", "T_GrimOak_Leaves.png", alpha=True)
apple_mat = None


def apple_material():
    global apple_mat
    if apple_mat:
        return apple_mat
    am = bpy.data.materials.new("AppleP")
    am.use_nodes = True
    nt = am.node_tree
    vc = nt.nodes.new("ShaderNodeVertexColor")
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vc.outputs["Color"], sep.inputs["Color"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.42, 0.5, 0.1, 1)
    ramp.color_ramp.elements[1].color = (0.45, 0.04, 0.03, 1)
    nt.links.new(sep.outputs["Red"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.42
    apple_mat = am
    return am


def load(nm):
    """나무 하나를 들여와 빈 부모(Empty) 아래로 묶는다 — 부모를 옮기면 나무 · 열매가 같이 간다."""
    stem = f"SM_Grim{nm}" if nm.startswith("Apple") else f"SM_GrimOak_{nm}"
    root = bpy.data.objects.new(f"T_{nm}", None)
    sc.collection.objects.link(root)
    for path, fruit in ((os.path.join(TREES, f"{stem}.glb"), False), (os.path.join(TREES, f"{stem}_Fruit.glb"), True)):
        if not os.path.exists(path):
            continue
        before = set(sc.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        for o in set(sc.objects) - before:
            if o.parent is None:
                o.parent = root
            if o.type != "MESH":
                continue
            if fruit:
                o.data.materials.clear()
                o.data.materials.append(apple_material())
            else:
                for i, slot in enumerate(o.material_slots):
                    slot.material = bark if "Bark" in (slot.name or "") or i == 0 else leaf
    return root


def meshes(root):
    return [o for o in root.children_recursive if o.type == "MESH"]


def bbox(roots):
    bpy.context.view_layer.update()
    lo, hi = Vector((1e9, 1e9, 1e9)), Vector((-1e9, -1e9, -1e9))
    for r in roots:
        for o in meshes(r):
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                lo = Vector(map(min, lo, w))
                hi = Vector(map(max, hi, w))
    return lo, hi


trees = {nm: load(nm) for nm in LINE}
size = {}
for nm, r in trees.items():
    lo, hi = bbox([r])
    size[nm] = (hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)
    print(f"[lineup] {nm}: 너비 {size[nm][0]:.1f} 깊이 {size[nm][1]:.1f} 높이 {size[nm][2]:.1f} m")

# 빛 · 하늘 · 땅(미리 보기와 같은 값, 해는 조금 낮고 따뜻하게)
sc.render.engine = "BLENDER_EEVEE"
sc.render.film_transparent = False
w = bpy.data.worlds.new("W")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.68, 0.85, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
sc.world = w
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.5
sun.data.color = (1.0, 0.95, 0.85)
sun.rotation_euler = (math.radians(50), 0, math.radians(35))
sc.collection.objects.link(sun)
bpy.ops.mesh.primitive_plane_add(size=600)
gm = bpy.data.materials.new("G")
gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.25, 0.32, 0.12, 1)
bpy.context.object.data.materials.append(gm)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
sc.collection.objects.link(cam)
sc.camera = cam


def show_only(names):
    for nm, r in trees.items():
        hide = nm not in names
        r.hide_render = hide
        for o in r.children_recursive:
            o.hide_render = hide


def row(names, gap=2.0):
    """이름 순서대로 x 줄에 세운다(밑동이 y=0). 실제 크기 그대로."""
    x = 0.0
    for nm in names:
        r = trees[nm]
        r.rotation_euler = (0, 0, 0)
        wdt = size[nm][0]
        r.location = (0, 0, 0)
        lo, hi = bbox([r])
        r.location = (x - lo.x, 0, 0)
        x += wdt + gap
    return x - gap


def shoot(name, names, res, z_eye=None, pad=1.08):
    show_only(names)
    lo, hi = bbox([trees[n] for n in names])
    cx, cz = (lo.x + hi.x) / 2, (hi.z) / 2
    wdt, hgt = (hi.x - lo.x) * pad, hi.z * pad
    cam.data.lens = 50
    fov = 2 * math.atan(36 / 2 / 50)                       # 가로 화각(센서 36 mm)
    aspect = res[0] / res[1]
    need = max(wdt, hgt * aspect)
    d = need / 2 / math.tan(fov / 2) + max(size[n][1] for n in names) / 2
    cam.location = (cx, -d, z_eye if z_eye is not None else cz)
    cam.rotation_euler = (math.radians(90), 0, 0)
    cam.data.shift_y = (cz - cam.location.z) / need if z_eye is not None else 0
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(OUT, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print(f"[lineup] {name}: 거리 {d:.1f} m → {sc.render.filepath}")


# 1) 모두 한 줄 · 같은 거리
row(LINE)
shoot("lineup", LINE, (3200, 900))
# 2) 종마다 — 표본과 지금 나무, 같은 거리
for g, names in GROUPS.items():
    row(names, gap=1.0)
    shoot(f"group_{g}", names, (1800, 900))
# 3) 섞어 심은 숲 — 눈높이 1.7 m, 앞에서(순광) · 뒤에서(역광)
show_only([n for n, *_ in GROVE])
for nm, x, y, yaw in GROVE:
    r = trees[nm]
    r.location = (x, y, 0)
    r.rotation_euler = (0, 0, math.radians(yaw))
sc.render.resolution_x, sc.render.resolution_y = (1920, 1080)
cam.data.lens = 24
cam.data.shift_y = 0.12
for name, loc, rot, sun_z in (("grove", (0, -38, 1.7), (90, 0, 0), 35), ("grove_back", (0, -38, 1.7), (90, 0, 0), 200)):
    cam.location = loc
    cam.rotation_euler = tuple(math.radians(v) for v in rot)
    sun.rotation_euler = (math.radians(62 if sun_z > 90 else 50), 0, math.radians(sun_z))
    sc.render.filepath = os.path.join(OUT, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print(f"[lineup] {name} → {sc.render.filepath}")
print("[lineup] 끝")

# 4) 짝 근접(표본 | 지금 나무) — 눈높이 1.7 m, 그리고 뜬 잎 표시(잎 면 가운데에서 가장 가까운 껍질 정점까지 > 0.45 m 자홍 · > 1 m 빨강)
from mathutils.kdtree import KDTree  # noqa: E402

PAIRS = [("A", "Big1"), ("B", "Small1"), ("C", "Bush1")]
mag = bpy.data.materials.new("Float045")
mag.use_nodes = True
mag.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.9, 0.2, 0.8, 1)
mag.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.9, 0.2, 0.8, 1)
mag.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.6
red = bpy.data.materials.new("Float100")
red.use_nodes = True
red.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.9, 0.05, 0.05, 1)
red.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.9, 0.05, 0.05, 1)
red.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.6
saved = {}


def mark_floating(nm, on):
    for o in meshes(trees[nm]):
        me = o.data
        if on:
            saved[o.name] = [p.material_index for p in me.polygons]
            if mag.name not in me.materials:
                me.materials.append(mag)
                me.materials.append(red)
            i_mag, i_red = list(me.materials).index(mag), list(me.materials).index(red)
            bark_v = {v for p in me.polygons if p.material_index == 0 for v in p.vertices}
            if not bark_v:
                continue
            kd = KDTree(len(bark_v))
            for i, vi in enumerate(bark_v):
                kd.insert(me.vertices[vi].co, i)
            kd.balance()
            for p in me.polygons:
                if p.material_index == 0:
                    continue
                d = kd.find(p.center)[2]
                if d > 1.0:
                    p.material_index = i_red
                elif d > 0.45:
                    p.material_index = i_mag
        elif o.name in saved:
            for p, mi in zip(me.polygons, saved[o.name]):
                p.material_index = mi


sun.rotation_euler = (math.radians(50), 0, math.radians(35))
for a, b in PAIRS:
    names = [a, b]
    for nm in names:
        trees[nm].rotation_euler = (0, 0, 0)
    row(names, gap=2.0)
    show_only(names)
    lo, hi = bbox([trees[n] for n in names])
    cx = (lo.x + hi.x) / 2
    wdt, hgt = (hi.x - lo.x) * 1.1, hi.z * 1.15
    cam.data.lens = 35
    fov = 2 * math.atan(36 / 2 / 35)
    res = (1800, 1100)
    need = max(wdt, hgt * res[0] / res[1])
    d = need / 2 / math.tan(fov / 2) + max(size[n][1] for n in names) / 2
    cam.location = (cx, -d, 1.7)
    cam.rotation_euler = (math.radians(90), 0, 0)
    cam.data.shift_y = (hi.z / 2 - 1.7) / need
    sc.render.resolution_x, sc.render.resolution_y = res
    for tag, on in (("pair", False), ("float", True)):
        for nm in names:
            mark_floating(nm, on)
        sc.render.filepath = os.path.join(OUT, f"{tag}_{a}_{b}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[lineup] {tag}_{a}_{b}: 거리 {d:.1f} m")
    for nm in names:
        mark_floating(nm, False)
print("[lineup] 짝 끝")

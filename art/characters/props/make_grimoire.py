# 그리모리 소품 — 닫힌 책 · 허리 걸이 · 펼친 책을 한 모델(Tripo GLB)에서 잘라 만든다(customization.md 「그리모리」).
#   blender -b --factory-startup -P art/characters/props/make_grimoire.py -- art/characters/grimoire-tower SM_GrimGrimoireTower
# 닫힌 책과 걸이는 원점이 같다(걸이 고리 가운데 = 허리띠가 지나는 자리) — 책만 떼어 내도 걸이가 남는다.
# 언리얼 축: 닫힌 책 = 표지 +Y · 책등 −X · 위 +Z / 펼친 책 = 책 위쪽 +X · 오른쪽 면 +Y · 펼친 면 +Z(AGrimGrimoireBook 의 책 기준).
import json
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

SRC, NAME = sys.argv[sys.argv.index("--") + 1:][:2]
OUT = os.path.dirname(os.path.abspath(__file__))
# 모델에서 잰 자리. 모델마다 다르면 <폴더>/book.json 에 바꿀 것만 적는다
P = {
    "cover": 0.19,             # 표지 높이(m)
    "bottom": 0.195, "top": 0.788,  # 표지 아래 · 위
    "cut": 0.788,              # 책과 걸이를 나누는 높이
    "open": [0.195, 0.788],    # 펼친 책이 남기는 높이(삐져나온 종이까지)
    "middle": 0.0125, "spine": -0.185,  # 책장 가운데(앞뒤) · 책등이 시작되는 자리
    "page": [0.215, 0.62],     # 종이 색을 빌릴 자리(x, z)
    "loop": [0.01, 0.012, 0.955],  # 허리띠가 지나는 자리
    "thick": 0.85,             # 닫힌 책 두께 배율
    "open_thick": 0.75,        # 펼친 반쪽: 표지 −0.6 ~ 책장 위 2.1 cm(코드의 PagesTop)
    "triangles": [4000, 700, 5000],
}
own = os.path.join(SRC, "book.json")
if os.path.exists(own):
    P.update(json.load(open(own, encoding="utf-8")))
COVER, BOTTOM, TOP, MIDDLE, SPINE, THICK, OPEN_THICK = (P[k] for k in ("cover", "bottom", "top", "middle", "spine", "thick", "open_thick"))
LOOP = Vector(P["loop"])
S = COVER / (TOP - BOTTOM)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, "tripo", os.path.basename(os.path.abspath(SRC)) + "_raw.glb"))
src = next(o for o in bpy.data.objects if o.type == "MESH")
src.data.materials[0].name = "MI_" + NAME[3:]
sys.path.insert(0, os.path.join(OUT, "..", "..", "tools"))
import character_fit as cf  # noqa: E402

os.makedirs(os.path.join(OUT, "textures"), exist_ok=True)
for kind, want in (("D", "base"), ("N", "normal"), ("RM", "rm")):
    image = cf.node_image(src, want).copy()
    image.scale(1024, 1024)
    image.filepath_raw = os.path.join(OUT, "textures", f"T_{NAME[3:]}_{kind}.png")
    image.file_format = "PNG"
    image.save()
base = bmesh.new()
base.from_mesh(src.data)
base.transform(src.matrix_world)
bmesh.ops.remove_doubles(base, verts=base.verts, dist=1e-6)
page = min(base.verts, key=lambda v: (v.co - Vector((P["page"][0], MIDDLE, P["page"][1]))).length)
PAGE_UV = page.link_loops[0][base.loops.layers.uv.active].uv.copy()


def cut(*planes, page_caps=()):
    """planes = (점, 바깥쪽 법선) — 법선 쪽을 버리고 자른 자리를 메운다. page_caps 번째 평면의 메운 면은 책장 색."""
    bm = base.copy()
    uv = bm.loops.layers.uv.active
    for i, (co, no) in enumerate(planes):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
        edges = [e for e in bm.edges if e.is_boundary and all(abs((v.co - Vector(co)).dot(Vector(no))) < 1e-4 for v in e.verts)]
        before = set(bm.faces)
        bmesh.ops.holes_fill(bm, edges=edges, sides=0)
        new = [f for f in bm.faces if f not in before]
        new = bmesh.ops.triangulate(bm, faces=new)["faces"]
        for f in new:
            f.smooth = False
            near = None
            for e in f.edges:
                for other in e.link_faces:
                    if other not in new and near is None:
                        near = other.loops[0][uv].uv.copy()
            for loop in f.loops:
                loop[uv].uv = PAGE_UV if i in page_caps or near is None else near
    return bm


def rot(x, y, z, scale, move=(0, 0, 0)):
    """모델의 x · y · z 축이 갈 방향(블렌더 축)과 배율"""
    m = Matrix((Vector(x) * scale[0], Vector(y) * scale[1], Vector(z) * scale[2])).transposed().to_4x4()
    return Matrix.Translation(move) @ m


def save(parts, suffix, triangles):
    out = bmesh.new()
    out.from_mesh(src.data)
    bmesh.ops.delete(out, geom=out.verts[:], context="VERTS")
    for bm, m in parts:
        bm.transform(m)
        if m.to_3x3().determinant() < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        tmp = bpy.data.meshes.new("t")
        bm.to_mesh(tmp)
        out.from_mesh(tmp)
    mesh = bpy.data.meshes.new(f"{NAME}_{suffix}")
    out.to_mesh(mesh)
    if "custom_normal" in mesh.attributes:  # 잘린 면이 옛 노멀을 물려받으면 얼룩진다
        mesh.attributes.remove(mesh.attributes["custom_normal"])
    mesh.materials.append(src.data.materials[0])
    o = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.scene.collection.objects.link(o)
    for other in bpy.context.scene.objects:
        other.select_set(other is o)
    bpy.context.view_layer.objects.active = o
    reduce = o.modifiers.new("d", "DECIMATE")
    reduce.ratio = triangles / len(mesh.polygons)
    bpy.ops.object.modifier_apply(modifier="d")
    mesh = o.data
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, o.name + ".fbx"), use_selection=True, axis_forward="Y", axis_up="Z", mesh_smooth_type="FACE")
    co = [v.co for v in mesh.vertices]
    print("GRIMOIRE", o.name, len(mesh.polygons), [f"{(min(c[i] for c in co)) * 100:.1f}~{(max(c[i] for c in co)) * 100:.1f}" for i in range(3)])
    return o


X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
upright = Matrix.Diagonal((S, S * THICK, S, 1)) @ Matrix.Translation(-LOOP)
closed = save([(cut(((0, 0, P["cut"]), Z)), upright)], "Closed", P["triangles"][0])
hanger = save([(cut(((0, 0, P["cut"]), -Z)), upright)], "Hanger", P["triangles"][1])

mid = (TOP + BOTTOM) / 2
cover = [((0, 0, P["open"][1]), Z), ((0, 0, P["open"][0]), -Z)]
front = cut(((0, MIDDLE, 0), Y), ((SPINE, 0, 0), -X), *cover, page_caps=(0,))
back = cut(((0, MIDDLE, 0), -Y), ((SPINE, 0, 0), -X), *cover, page_caps=(0,))
spine = cut(((SPINE, 0, 0), X), *cover)
ribbon = cut(((0, 0, BOTTOM), Z))
t = S * OPEN_THICK
PAGES_TOP, GAP = 0.021, 0.0
half = (S, t, S)
left = rot(Y, Z, X, half, (-mid * S, GAP - SPINE * S, PAGES_TOP - MIDDLE * t))
right = rot(-Y, -Z, X, half, (-mid * S, -GAP + SPINE * S, PAGES_TOP + MIDDLE * t))
under = rot(Z, -Y, X, (S * 0.4, S * 0.5, S), (-mid * S, MIDDLE * S * 0.5, 0.249 * S * 0.4 - 0.009))
tail = rot(-Y, -Z, X, (S * 0.6, S * 0.3, S), (-mid * S + 0.004, 0.01 * S, PAGES_TOP - 0.006))
opened = save([(front, left), (back, right), (spine, under), (ribbon, tail)], "Open", P["triangles"][2])

if "--render" in sys.argv:
    src.hide_render = True
    s = bpy.context.scene
    s.render.engine = "BLENDER_WORKBENCH"
    s.display.shading.light = "STUDIO"
    s.display.shading.color_type = "TEXTURE"
    s.render.resolution_x = s.render.resolution_y = 520
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 0.42
    for o, views in ((closed, {"f": (0.5, -1, 0.5), "b": (-0.5, 1, 0.6)}), (hanger, {"f": (0.5, -1, -0.5)}), (opened, {"t": (-0.7, 0, 1), "s": (-1, 0.5, 0.25), "u": (-0.5, 0.2, -1)})):
        for other in (closed, hanger, opened):
            other.hide_render = other is not o
        box = [Vector(c) for c in o.bound_box]
        c = sum(box, Vector()) / 8
        for n, d in views.items():
            d = Vector(d).normalized()
            cam.location = c + d * 2
            cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            s.render.filepath = os.path.join(sys.argv[-1], f"gp_{o.name[-4:]}_{n}.png")
            bpy.ops.render.render(write_still=True)

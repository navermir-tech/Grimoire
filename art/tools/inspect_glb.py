# GLB 하나를 열어 크기 · 기준점 · 면 수를 적고 앞 · 옆 · 위(+ 비스듬) 렌더를 찍는다 — Tripo 결과 검토용.
#   blender -b --factory-startup -P art/tools/inspect_glb.py -- <in.glb> <out_dir> [목표 높이 m]
# 결과: <out_dir>/<이름>_{front,side,top,persp}.png, <out_dir>/<이름>_info.json
# 블렌더 -b 에서 Workbench 는 죽으므로 EEVEE 로 찍는다(art/tools/blender_tower_kit.py 와 같다).
import json
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, out_dir = os.path.abspath(argv[0]), os.path.abspath(argv[1])   # 상대 경로면 렌더가 드라이브 뿌리에 저장된다
target_h = float(argv[2]) if len(argv) > 2 else 0.0
name = os.path.splitext(os.path.basename(src))[0]
os.makedirs(out_dir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]

dg = bpy.context.evaluated_depsgraph_get()
tris = verts = 0
lo = Vector((1e9, 1e9, 1e9))
hi = Vector((-1e9, -1e9, -1e9))
for o in meshes:
    me = o.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    tris += len(me.loop_triangles)
    verts += len(me.vertices)
    for v in me.vertices:
        w = o.matrix_world @ v.co
        lo = Vector(map(min, lo, w))
        hi = Vector(map(max, hi, w))
    o.evaluated_get(dg).to_mesh_clear()
size = hi - lo
images = [{"name": i.name, "size": list(i.size)} for i in bpy.data.images]
info = {
    "file": os.path.basename(src), "objects": len(meshes), "triangles": tris, "vertices": verts,
    "bounds_min": [round(c, 4) for c in lo], "bounds_max": [round(c, 4) for c in hi],
    "size": [round(c, 4) for c in size],
    "origin_offset_from_base_center": [round(-(lo.x + hi.x) / 2, 4), round(-(lo.y + hi.y) / 2, 4), round(-lo.z, 4)],
    "materials": [m.name for m in bpy.data.materials], "images": images,
}
if target_h > 0:
    info["scale_for_target_height"] = round(target_h / size.z, 4)
    info["size_at_target_height_m"] = [round(c * target_h / size.z, 2) for c in size]
with open(os.path.join(out_dir, f"{name}_info.json"), "w", encoding="utf-8") as f:
    json.dump(info, f, ensure_ascii=False, indent=1)
print("INSPECT", json.dumps(info, ensure_ascii=False))

# 렌더 — 직교 카메라, 해 + 하늘빛
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE"
scene.render.resolution_x = 900
scene.render.resolution_y = 1200
scene.render.film_transparent = False
world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.62, 0.72, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
scene.world = world
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(50), 0, math.radians(35))
scene.collection.objects.link(sun)

center = (lo + hi) / 2
diag = size.length
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
scene.collection.objects.link(cam)
scene.camera = cam


def shoot(tag, direction, ortho=True, res=(900, 1200)):
    scene.render.resolution_x, scene.render.resolution_y = res
    d = Vector(direction).normalized()
    cam.location = center + d * diag * 2.0
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()   # 카메라 위(로컬 Y)를 월드 위로
    cam.data.type = "ORTHO" if ortho else "PERSP"
    cam.data.ortho_scale = max(size) * 1.1
    cam.data.lens = 50
    cam.data.clip_end = diag * 10
    scene.render.filepath = os.path.join(out_dir, f"{name}_{tag}.png")
    bpy.ops.render.render(write_still=True)


# glTF: +Y 앞(블렌더 −Y 를 바라보는 정면은 -Y 쪽 카메라)
shoot("front", (0, -1, 0))
shoot("side", (1, 0, 0))
shoot("back", (0, 1, 0))
shoot("top", (0, 0, 1), res=(1000, 1000))
shoot("persp", (0.8, -1.0, 0.45), ortho=False)
print("INSPECT_DONE", out_dir)

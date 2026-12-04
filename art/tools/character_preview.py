# 내보낸 조각 FBX 여러 벌을 한 몸에 겹쳐 본다 — 머리 · 깃 · 장갑 이음매 확인.
#   blender -b --factory-startup -P art/tools/character_preview.py -- <출력 폴더> <head|body|all> <조각.fbx> …
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import character_fit as cf  # noqa: E402

out, what, *files = sys.argv[sys.argv.index("--") + 1:]
MANNEQUIN = os.environ.get("GRIM_MANNEQUIN_DIR", "C:/Dev/Grimoire-local/mannequin")
bpy.ops.wm.read_factory_settings(use_empty=True)
rig = None
for f in files:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=f, automatic_bone_orientation=False, ignore_leaf_bones=False)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    for m in [o for o in new if o.type == "MESH"]:
        folder = os.path.join(os.path.dirname(os.path.dirname(f)), "textures")
        base = next((os.path.join(folder, t) for t in os.listdir(folder) if t.endswith("_D.png")), None)
        if base:
            mat = bpy.data.materials.new("m")
            mat.use_nodes = True
            tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(base)
            bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            mat.node_tree.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
            mat.node_tree.nodes.active = tex
            for i in range(len(m.data.materials)):
                m.data.materials[i] = mat
        if rig:
            for mod in m.modifiers:
                mod.object = rig
    rig = rig or arm
os.makedirs(out, exist_ok=True)
if what in ("head", "all"):
    cam = cf.make_camera(800)
    for view, angle in (("front", 0), ("q", 40), ("side", 90), ("back", 180)):
        cf.shoot(cam, os.path.join(out, f"head_{view}.png"), angle, (0, 0, 1.66), 0.5)
if what in ("body", "all"):
    cf.render_checks(rig, MANNEQUIN, out)
print("PREVIEW_DONE")

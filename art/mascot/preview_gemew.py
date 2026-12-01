"""젬냥 정리 결과(.blend)를 블렌더에서 가까이 찍는다 — 털 · 막 재질 전후를 언리얼 없이 먼저 볼 때(docs/art/mascot-3d.md 「털 · 막 재질」).

    blender.exe -b art/mascot/gemew/SM_Gemew_A.blend -P art/mascot/preview_gemew.py -- <결과 폴더> [--fur] [--film] [--center x,y,z] [--ortho m] [--size 900]

- 기본: .blend 의 재질 그대로(정리 직후 — 언리얼 이전 모습에 가까움).
- --fur: 몸 재질에 ORM 의 R(AO)로 기본색을 곱하고(다발 사이 그늘 · 끝 밝음) 쉰(sheen — 솜털 가장자리 빛)을 켠다. 언리얼 M_Gemew_Body 의 털 설정과 같은 뜻.
- --film: 막 재질에 박막 무지갯빛(보는 각에 따라 색이 도는 얇은 막 — 언리얼 M_Gemew_Membrane 과 같은 식)과 반투명을 켠다.
- 빛: 낮(해 4 + 하늘 0.8, Filmic 없음) — 언리얼 확인 맵 낮과 비슷하게. 결과 face-front.png · face-q30.png · body-q30.png.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(argv[0])
FUR = "--fur" in argv
FILM = "--film" in argv
CENTER = Vector([float(v) for v in argv[argv.index("--center") + 1].split(",")]) if "--center" in argv else Vector((0, -0.38, 0.52))
ORTHO = float(argv[argv.index("--ortho") + 1]) if "--ortho" in argv else 0.2
SIZE = int(argv[argv.index("--size") + 1]) if "--size" in argv else 900
os.makedirs(OUT, exist_ok=True)

scene = bpy.context.scene
obj = next(o for o in scene.objects if o.type == "MESH")


def find(nt, kind, pred=lambda n: True):
    return next((n for n in nt.nodes if n.type == kind and pred(n)), None)


for mat in obj.data.materials:
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    if "Body" in mat.name and FUR:
        base = find(nt, "TEX_IMAGE", lambda n: n.image and n.image.name.endswith("_D"))
        orm = find(nt, "TEX_IMAGE", lambda n: n.image and "ORM" in n.image.name)
        if orm:
            sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(orm.outputs["Color"], sep.inputs["Color"])
            mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "FLOAT"
            mix.inputs["A"].default_value = 1.0
            nt.links.new(sep.outputs["Red"], mix.inputs["B"]); mix.inputs["Factor"].default_value = 0.5  # AO 세기
            mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
            nt.links.new(base.outputs["Color"], mul.inputs["A"]); nt.links.new(mix.outputs["Result"], mul.inputs["B"])
            nt.links.new(mul.outputs["Result"], bsdf.inputs["Base Color"])
        nm = find(nt, "NORMAL_MAP")
        if nm:
            nm.inputs["Strength"].default_value = 0.35  # 언리얼 NormalStrength 와 같게 — 털끝 잔 그늘을 줄인다
        bsdf.inputs["Sheen Weight"].default_value = 0.8
        bsdf.inputs["Sheen Roughness"].default_value = 0.45
        bsdf.inputs["Sheen Tint"].default_value = (1.0, 0.95, 0.97, 1.0)
    if "Membrane" in mat.name and FILM:
        base = find(nt, "TEX_IMAGE", lambda n: n.image and n.image.name.endswith("_D"))
        # 박막: 보는 각(1 - N·V)으로 색상을 돌린 무지개(코사인 팔레트)를 기본색에 섞고, 가장자리일수록 밝게
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
        pal = []
        for i, ph in enumerate((0.0, 0.33, 0.67)):
            mth = nt.nodes.new("ShaderNodeMath"); mth.operation = "MULTIPLY_ADD"
            nt.links.new(lw.outputs["Facing"], mth.inputs[0]); mth.inputs[1].default_value = 6.0; mth.inputs[2].default_value = ph * 6.2832 + 1.0
            cs = nt.nodes.new("ShaderNodeMath"); cs.operation = "COSINE"; nt.links.new(mth.outputs[0], cs.inputs[0])
            sc = nt.nodes.new("ShaderNodeMath"); sc.operation = "MULTIPLY_ADD"; nt.links.new(cs.outputs[0], sc.inputs[0])
            sc.inputs[1].default_value = 0.5; sc.inputs[2].default_value = 0.5
            pal.append(sc)
        comb = nt.nodes.new("ShaderNodeCombineColor")
        for i, sc in enumerate(pal):
            nt.links.new(sc.outputs[0], comb.inputs[i])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "OVERLAY"; mix.inputs["Factor"].default_value = 0.3
        nt.links.new(base.outputs["Color"], mix.inputs["A"]); nt.links.new(comb.outputs["Color"], mix.inputs["B"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Alpha"].default_value = 0.85
        bsdf.inputs["Roughness"].default_value = 0.25
        bsdf.inputs["Coat Weight"].default_value = 0.4
        mat.surface_render_method = "BLENDED"

world = scene.world or bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.65, 0.8, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = 4.0
sun.rotation_euler = (math.radians(52), 0, math.radians(-35)); scene.collection.objects.link(sun)
scene.render.engine = "BLENDER_EEVEE"
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x = scene.render.resolution_y = SIZE
scene.render.film_transparent = True
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); cam.data.type = "ORTHO"
scene.collection.objects.link(cam); scene.camera = cam
for name, deg, c, s in (("face-front", 0, CENTER, ORTHO), ("face-q30", 35, CENTER, ORTHO), ("body-q30", 35, Vector((0, 0, 0.38)), 1.0)):
    a = math.radians(deg)
    pos = c + Vector((math.sin(a) * 3, -math.cos(a) * 3, 0.2))
    cam.location = pos
    cam.rotation_euler = (c - pos).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = s
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
print("[preview] 끝", OUT, "fur" if FUR else "", "film" if FILM else "")

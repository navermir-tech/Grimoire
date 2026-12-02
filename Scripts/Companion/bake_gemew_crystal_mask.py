# 젬냥 결정 마스크 굽기(Q355) — R = 결정 고리 · 매달린 구슬만 1(털 0), G = 그 둘레로 넓게 번진 값인 UV 마스크 PNG. docs/systems/companion 「결정 빛」.
#
# 젬냥 메시는 결정 마스크 · 버텍스 색이 없고 털이 떨어진 다발 8천여 개라, 목 둘레(바인드 자세) 면 가운데
# **거칠기(ORM 의 G)가 낮은 면**을 결정으로 본다 — 결정은 매끈하고(0.3 ~ 0.45) 털은 거칠다(0.7 ~ 0.9). 블렌더는 glb 를 읽기만 한다
# (SK 를 다시 가져오거나 메시를 고치지 않는다 — 메시 · 리깅은 리깅 세션 몫).
#
#   python Scripts/Companion/bake_gemew_crystal_mask.py                 # → Saved/GemewCrystalMask/T_Gemew_CrystalMask.png (+ 블렌더 미리보기)
#   이어서 make_gemew_crystal.py 가 그 PNG 를 T_Gemew_CrystalMask 로 가져와 몸 재질에 쓴다.
import os
import io
import subprocess
import sys

GLB_REL = os.path.join("Art", "mascot", "gemew", "rig", "SK_Gemew.glb")
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
# 목 둘레 타원(블렌더 좌표 m — 머리 = −Y). 결정 고리는 spine.009 앞 · 아래
CENTER = (0.0, -0.351, 0.395)
RADII = (0.24, 0.16, 0.12)
ROUGH_MAX = 0.5   # 이보다 매끈하면 결정
Z_MAX = 0.43      # 이보다 위(턱 · 입)는 뺀다
SIZE = 2048


def blender_part(out_npz):
    import bpy
    import bmesh
    import numpy as np
    from mathutils import Vector
    glb = sys.argv[sys.argv.index("--") + 1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb)
    ob = next(o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.polygons) > 1000)
    im = bpy.data.images['T_Gemew_S_ORM']
    w, h = im.size
    orm = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    uv = bm.loops.layers.uv.active
    mw = ob.matrix_world
    c0 = Vector(CENTER)
    tris = []
    for f in bm.faces:
        if f.material_index != 0:
            continue
        c = mw @ f.calc_center_median()
        d = Vector(((c.x - c0.x) / RADII[0], (c.y - c0.y) / RADII[1], (c.z - c0.z) / RADII[2]))
        if d.length >= 1.0 or c.z > Z_MAX:
            continue
        ls = list(f.loops)
        for k in range(1, len(ls) - 1):
            tri = [[l[uv].uv.x, l[uv].uv.y] for l in (ls[0], ls[k], ls[k + 1])]
            u = sum(t[0] for t in tri) / 3
            v = sum(t[1] for t in tri) / 3
            r = float(orm[min(h - 1, int(v * h)), min(w - 1, int(u * w)), 1])
            if r < ROUGH_MAX:
                tris.append(tri)
    np.save(out_npz, np.array(tris, dtype=np.float32))
    print(f"BAKE triangles {len(tris)}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    glb = os.path.join(root, GLB_REL)
    if not os.path.exists(glb):
        glb = os.path.join(r"C:\Dev\Grimoire", GLB_REL)  # 원본은 메인 체크아웃에만 있다
    out_dir = os.path.join(root, "Saved", "GemewCrystalMask")
    os.makedirs(out_dir, exist_ok=True)
    npy = os.path.join(out_dir, "tris.npy")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.abspath(__file__), "--", glb, npy], capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("\n".join(l for l in r.stdout.splitlines() if l.startswith("BAKE") or "Error" in l))
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    tris = np.load(npy)
    img = Image.new("L", (SIZE, SIZE), 0)
    draw = ImageDraw.Draw(img)
    for tri in tris:
        # 그림 위 = UV v 1(블렌더) — 언리얼 · glTF 의 v 0
        draw.polygon([(u * SIZE, (1.0 - v) * SIZE) for u, v in tri], fill=255)
    # R = 결정(섬 가장자리 번짐 막기 — 조금 넓히고 부드럽게), G = 둘레 털에 번진 듯한 옅은 물듦(넓게 흐림 — 재질이 몇 % 만 쓴다)
    crisp = img.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
    spill = img.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(18))
    zero = Image.new("L", (SIZE, SIZE), 0)
    out = os.path.join(out_dir, "T_Gemew_CrystalMask.png")
    Image.merge("RGB", (crisp, spill, zero)).save(out)
    print(f"마스크 {out} · 삼각형 {len(tris)}")


if __name__ == "__main__":
    if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 2:
        blender_part(sys.argv[sys.argv.index("--") + 2])
    else:
        main()

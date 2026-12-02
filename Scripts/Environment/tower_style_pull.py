# 마법탑 재질 값 되받기(Q325 — 「나중에 수정할 수도 있지?」): 에디터에서 손으로 고친 재질 인스턴스 값을 tower_style.json 으로 되받는다.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\tower_style_pull.py" -unattended -nop4 -nosplash -nullrhi
# art/tools/tower_kit/tower_style.json 「materials」 에 적힌 인스턴스 · 값 이름만 읽는다(새 값을 받으려면 json 에 이름을 먼저 적는다).
# 그 뒤 make_ashlar_tile_material.py · make_tower_deco_materials.py 를 다시 돌려도 손으로 고친 값이 덮이지 않는다(같은 값을 다시 넣는다).
import json
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PATH = os.path.join(ROOT, "art", "tools", "tower_kit", "tower_style.json")
MAT_DIR = "/Game/Grimoire/Environment/Materials"
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary


def log(msg):
    unreal.log(f"tower_style_pull: {msg}")


def dump(d):
    """한 줄에 값 하나(목록은 한 줄) — 사람이 고치기 쉬운 꼴 그대로"""
    out = ["{"]
    keys = list(d)
    for i, k in enumerate(keys):
        v = d[k]
        tail = "," if i < len(keys) - 1 else ""
        if isinstance(v, dict):
            out.append(f' {json.dumps(k, ensure_ascii=False)}: {{')
            sub = list(v)
            for j, k2 in enumerate(sub):
                t2 = "," if j < len(sub) - 1 else ""
                out.append(f'  {json.dumps(k2, ensure_ascii=False)}: {json.dumps(v[k2], ensure_ascii=False)}{t2}')
            out.append(f" }}{tail}")
        else:
            out.append(f' {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}{tail}')
    out.append("}")
    return "\n".join(out) + "\n"


style = json.load(open(PATH, encoding="utf-8"))
changed = []
for name, vals in style["materials"].items():
    if name.startswith("_"):
        continue
    mi = eal.load_asset(f"{MAT_DIR}/{name}")
    if mi is None:
        log(f"없음 {name} — 건너뜀")
        continue
    for k, v in list(vals.items()):
        if isinstance(v, list):
            c = mel.get_material_instance_vector_parameter_value(mi, k)
            new = [round(c.r, 4), round(c.g, 4), round(c.b, 4)]
        else:
            new = round(float(mel.get_material_instance_scalar_parameter_value(mi, k)), 4)
        if new != v:
            changed.append(f"{name}.{k}: {v} → {new}")
            vals[k] = new
with open(PATH, "w", encoding="utf-8") as f:
    f.write(dump(style))
log(f"바뀐 값 {len(changed)}: " + "; ".join(changed))

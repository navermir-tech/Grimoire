# 나무 메시 충돌 검사 · 고침(2026-12-09 걸음 멈춤 — SM_GrimOak_Mid3 에 줄기 캡슐 말고 수관 크기의 볼록 껍질이 남아 나무 6 m 밖에서 플레이어 머리를 눌렀다).
# 나무 · 덤불은 줄기 캡슐 하나만 막는다(oak_assets.finish_tree 의 뜻) — 그 밖의 단순 도형(볼록 · 상자 · 구)은 지운다.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\tree_collision.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_TREE_COLLISION_FIX=1 이면 고쳐 저장한다(없으면 읽기만). 결과 Saved/TreeCollision/report.txt
# 캡슐이 없는 메시(볼록 덩이만)는 어디서 쓰는지 에셋 레지스트리로 거슬러 올라가 적는다(맵 · 외부 액터 · 폴리지 타입 · 블루프린트).
import os

import unreal

DIR = "/Game/Grimoire/Environment/Trees"
FIX = os.environ.get("GRIM_TREE_COLLISION_FIX") == "1"
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(ROOT, "Saved", "TreeCollision")
os.makedirs(OUT, exist_ok=True)
lines = []


def log(msg):
    unreal.log(f"tree_collision: {msg}")
    lines.append(msg)


def describe(geom):
    parts = []
    for c in geom.get_editor_property("sphyl_elems"):
        ctr = c.get_editor_property("center")
        parts.append(f"캡슐 r{c.get_editor_property('radius'):.0f} l{c.get_editor_property('length'):.0f} z{ctr.z:.0f}")
    for b in geom.get_editor_property("box_elems"):
        ctr = b.get_editor_property("center")
        parts.append(f"상자 {b.get_editor_property('x'):.0f}x{b.get_editor_property('y'):.0f}x{b.get_editor_property('z'):.0f} z{ctr.z:.0f}")
    for s in geom.get_editor_property("sphere_elems"):
        parts.append(f"구 r{s.get_editor_property('radius'):.0f}")
    for v in geom.get_editor_property("convex_elems"):
        try:
            pts = list(v.get_editor_property("vertex_data"))
        except Exception:  # noqa: BLE001 — 파이썬에 안 열린 판
            pts = []
        if pts:
            xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
            parts.append(f"볼록 {max(xs) - min(xs):.0f}x{max(ys) - min(ys):.0f}x{max(zs) - min(zs):.0f} z{min(zs):.0f}~{max(zs):.0f}")
        else:
            parts.append("볼록(크기 못 읽음)")
    return parts


REG = unreal.AssetRegistryHelpers.get_asset_registry()
REG.search_all_assets(True)
DEP = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True,
                                            include_searchable_names=False, include_soft_management_references=False,
                                            include_hard_management_references=False)


def users(package, depth=4):
    """package 를 참조하는 패키지를 depth 단계까지 거슬러 올라간다. [(단계, 패키지)]"""
    seen, out, frontier = {package}, [], [package]
    for d in range(1, depth + 1):
        nxt = []
        for p in frontier:
            for r in REG.get_referencers(p, DEP) or []:
                r = str(r)
                if r not in seen:
                    seen.add(r)
                    out.append((d, r))
                    nxt.append(r)
        frontier = nxt
    return out


bad = 0
fixed = 0
no_capsule = []
for path in sorted(unreal.EditorAssetLibrary.list_assets(DIR, recursive=True, include_folder=False)):
    mesh = unreal.load_asset(path)
    if not isinstance(mesh, unreal.StaticMesh):
        continue
    body = mesh.get_editor_property("body_setup")
    if not body:
        log(f"{mesh.get_name()}: 몸(BodySetup) 없음")
        continue
    geom = body.get_editor_property("agg_geom")
    parts = describe(geom)
    extra = len(geom.get_editor_property("box_elems")) + len(geom.get_editor_property("sphere_elems")) + len(geom.get_editor_property("convex_elems"))
    caps = len(geom.get_editor_property("sphyl_elems"))
    bounds = mesh.get_bounding_box()
    size = f"{bounds.max.x - bounds.min.x:.0f}x{bounds.max.y - bounds.min.y:.0f}x{bounds.max.z - bounds.min.z:.0f}"
    flag = "고칠 것" if extra and caps else ("캡슐 없음" if not caps else "OK")
    log(f"{mesh.get_name()} ({size} cm) {flag}: {' · '.join(parts) or '충돌 없음'} · {body.get_editor_property('collision_trace_flag')}")
    if not caps:
        no_capsule.append(mesh)
    if extra and caps:
        bad += 1
        if FIX:
            geom.set_editor_property("box_elems", [])
            geom.set_editor_property("sphere_elems", [])
            geom.set_editor_property("convex_elems", [])
            body.set_editor_property("agg_geom", geom)
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
            mesh.modify()
            unreal.EditorAssetLibrary.save_loaded_asset(mesh, False)
            after = describe(mesh.get_editor_property("body_setup").get_editor_property("agg_geom"))
            log(f"  → 고침: {' · '.join(after)}")
            fixed += 1
for mesh in no_capsule:
    pkg = mesh.get_outermost().get_name()
    refs = users(pkg)
    maps = [r for _, r in refs if "/__ExternalActors__/" in r or "/Maps/" in r]
    direct = [r for d, r in refs if d == 1]  # 바로 쓰는 곳만 적는다(맵을 거치면 맵의 외부 액터 모두가 잡힌다)
    log(f"{mesh.get_name()} 쓰는 곳 {len(refs)}(맵 · 외부 액터 {len(maps)}) · 바로 {len(direct)}: " + (", ".join(direct) or "없음"))
log(f"끝 — 고칠 것 {bad} · 고침 {fixed} ({'고치기' if FIX else '읽기만'})")
with open(os.path.join(OUT, "report.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

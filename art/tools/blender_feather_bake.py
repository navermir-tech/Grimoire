"""깃 카드 전용 텍스처 굽기 — blender_feather_wing.py 가 카드를 만든 뒤 제 이름공간에서 exec 로 부른다(따로 돌리지 않음).

까닭(시범 2 판): Tripo 아틀라스는 깃 손가락마다 섬이 따로라, 카드 하나(깃 여럿을 덮는 판)가 원래 아틀라스에서 무늬를 집으면
섬 하나 안에서만(금빛 번개 줄이 얼룩으로 끊김) 또는 섬을 건너(삼각형마다 엉뚱한 조각 — 회로 같은 줄) 깨졌다.
→ 카드마다 제 판 좌표로 섬을 만들어 새 아틀라스(슬롯 Feathers)에 꾸리고, 원래 날개 겉면(지우기 전 사본)에서 Cycles 로 쏘아 굽는다:
   색(EMIT — 텍스처를 그대로 빛으로) · rm(같은 방법, Non-Color) · 노멀(탄젠트 — 원래 노멀 맵 결 포함). 윗면 카드는 위에서, 아랫면은 아래에서 맞은 면.
안 맞은 텍셀(깃 사이 틈 너머로 나간 카드 끝)은 원래 날개 정점 색 평균으로 채운다.
결과: <결과.glb 이름>_feathers_bc.png · _rm.png · _n.png(glb 에 묻힘) — 언리얼은 이 셋으로 깃 MI(슬롯 Feathers)를 만든다.
"""
import os

import bmesh
import bpy
import numpy as np

_sc = bpy.context.scene
_base = os.path.splitext(DST)[0]

# 1) 카드 UV 섬 꾸리기(카드 면 = 재질 FSLOT 만 골라)
bpy.context.view_layer.objects.active = mesh
for o_ in bpy.context.view_layer.objects:
    o_.select_set(o_ is mesh)
bpy.ops.object.mode_set(mode="EDIT")
_bm = bmesh.from_edit_mesh(me)
for f_ in _bm.faces:
    f_.select = f_.material_index == FSLOT
bmesh.update_edit_mesh(me)
_sc.tool_settings.use_uv_select_sync = True
bpy.ops.uv.pack_islands(rotate=True, margin=0.004)
bpy.ops.object.mode_set(mode="OBJECT")

# 2) 굽기 대상(카드만 — 쉰 자세, 변형 없음) · 원본(날개 면만)
LOW = mesh.copy()
LOW.data = me.copy()
LOW.name = "FeatherBakeTarget"
for m_ in list(LOW.modifiers):
    LOW.modifiers.remove(m_)
LOW.parent = None
LOW.matrix_world = mesh.matrix_world.copy()
_sc.collection.objects.link(LOW)
_b = bmesh.new()
_b.from_mesh(LOW.data)
bmesh.ops.delete(_b, geom=[f_ for f_ in _b.faces if f_.material_index != FSLOT], context="FACES")
# 굽는 동안만 카드를 제 층만큼 원래 겉면 쪽으로 내림 — 층이 12 cm 까지 쌓여 위쪽 카드는 쏜 빛이 원래 겉면에 못 닿았다(대부분 비어 검게)
_lay = {f"{c_[1]}.{c_[0]}": (c_[7], c_[8]) for c_ in cards}
_dl = _b.verts.layers.deform.active
_gn = {g.index: g.name for g in LOW.vertex_groups}
_inv3 = LOW.matrix_world.inverted().to_3x3()
for v_ in _b.verts:
    if _dl is None or not v_[_dl]:
        continue
    gi_, w_ = max(v_[_dl].items(), key=lambda kv: kv[1])
    nm_ = _gn.get(gi_)
    if nm_ in _lay:
        lay_, n_ = _lay[nm_]
        if opt("--bake-drop", "z") == "z" and abs(n_.z) > 0.2:
            # 월드 Z(위 · 아래 보기 방향)로 내림 — 층 꼭대기 카드가 위 보기에서 제 자리 무늬를 집게. n 으로 내리면 층 높이(16 cm)만큼
            # 위 보기에서 어긋나 덮깃 줄마다 번개 줄기가 밀려 가는 빗금 다발로 흩어졌다(v10 위 · 밤 — 메인 v11 검토 3)
            from mathutils import Vector as _V
            v_.co -= _inv3 @ (_V((0.0, 0.0, 1.0)) * (lay_ / n_.z))
        else:
            v_.co -= _inv3 @ (n_ * lay_)
_b.to_mesh(LOW.data)
_b.free()

_hd = HI.data
_hg = {g.index: g.name for g in HI.vertex_groups}
_wing_v = np.array([bool(v.groups) and _hg[max(v.groups, key=lambda e: e.weight).group].startswith("wing") for v in _hd.vertices])
if HI.vertex_groups:  # 옛 입력(날개 붙은 몸) — 날개 면만 남김. 깨끗한 몸 입력은 wingref 그대로
    _b = bmesh.new()
    _b.from_mesh(_hd)
    _b.verts.ensure_lookup_table()
    bmesh.ops.delete(_b, geom=[f_ for f_ in _b.faces if not all(_wing_v[v.index] for v in f_.verts)], context="FACES")
    _b.to_mesh(_hd)
    _b.free()

# 3) 원래 재질에서 텍스처 셋 찾기(색 = Base Color 로 가는 것, 노멀 = Normal Map 으로 가는 것, 나머지 = rm)
_om = HI.data.materials[0]
_nt = _om.node_tree
_tex = {}
for n_ in _nt.nodes:
    if n_.type != "TEX_IMAGE" or n_.image is None:
        continue
    to = [l.to_node for l in n_.outputs[0].links]
    socks = [l.to_socket.name for l in n_.outputs[0].links]
    if "Base Color" in socks:
        _tex["bc"] = n_
    elif any(t.type == "NORMAL_MAP" for t in to):
        _tex["n"] = n_
    else:
        _tex["rm"] = n_
print("[feather-bake] 원래 텍스처", {k: v.image.name for k, v in _tex.items()})


def _img(name, cs, fill):
    im = bpy.data.images.new(name, TEX, TEX, alpha=False, float_buffer=False)
    im.colorspace_settings.name = cs
    im.pixels.foreach_set(np.tile(np.array(fill, dtype=np.float32), TEX * TEX))  # 안 맞은 텍셀 채움(generated_color 는 안 먹었다 — rm 0 = 거울처럼 매끈)
    return im


def _mean(node):
    px = np.array(node.image.pixels[:], dtype=np.float32).reshape(-1, 4)[::97, :3]
    return tuple(float(x) for x in px.mean(0)) + (1.0,)


def _dark(node):
    """안 맞은 텍셀 색 = 원래 색 텍스처의 어두운 쪽 중앙값(깃 바탕) — 아틀라스 전체 평균은 금빛 · 발이 섞여 회갈색 판으로 보였다(v9 어깨 · 팔 관)."""
    px = np.array(node.image.pixels[:], dtype=np.float32).reshape(-1, 4)[::31, :3]
    lum = px.mean(1)
    dark = px[lum < np.percentile(lum, 60)]
    return tuple(float(x) for x in np.median(dark, 0)) + (1.0,)


IMG = {"bc": _img(os.path.basename(_base) + "_feathers_bc", "sRGB", _dark(_tex["bc"]) if "bc" in _tex else (0.05, 0.05, 0.05, 1)),
       "rm": _img(os.path.basename(_base) + "_feathers_rm", "Non-Color", _mean(_tex["rm"]) if "rm" in _tex else (0, 0.7, 0, 1)),
       "n": _img(os.path.basename(_base) + "_feathers_n", "Non-Color", (0.5, 0.5, 1.0, 1.0))}

# 굽기 대상 재질: 이미지 노드 하나(활성) — 패스마다 이미지를 바꿔 낌
_lm = bpy.data.materials.new("FeatherBakeTargetMat")
_lm.use_nodes = True
_ln = _lm.node_tree.nodes.new("ShaderNodeTexImage")
_lm.node_tree.nodes.active = _ln
LOW.data.materials.clear()
LOW.data.materials.append(_lm)
for p_ in LOW.data.polygons:
    p_.material_index = 0

# 원본 재질 사본(빛으로 바꿔 끼울 것)
_hm = _om.copy()
HI.data.materials.clear()
HI.data.materials.append(_hm)
_hn = _hm.node_tree
_out = next(n_ for n_ in _hn.nodes if n_.type == "OUTPUT_MATERIAL")
_surf = _out.inputs["Surface"].links[0].from_socket if _out.inputs["Surface"].links else None
_em = _hn.nodes.new("ShaderNodeEmission")

_sc.render.engine = "CYCLES"
_sc.cycles.device = "CPU"
_sc.cycles.samples = 4
_bk = _sc.render.bake
_bk.use_selected_to_active = True
_bk.cage_extrusion = 0.3  # 밑동을 어깨 면에 눌러 놓아 카드와 원래 겉면 사이가 뜸 — 어깨 둘레는 wingref 가 15 cm 넘게 휘어 위에서 쏜 빛이 아랫면을 맞혀 회색 판(v9)
_bk.max_ray_distance = 0.6
_bk.use_clear = False  # 채운 색을 지우지 않음(지우면 안 맞은 텍셀이 검정 = rm 0 → 거울처럼 매끈)
_bk.margin = 6
for o_ in bpy.context.view_layer.objects:
    o_.select_set(o_ in (HI, LOW))
bpy.context.view_layer.objects.active = LOW


def _gold_grow(img):
    """윗면 카드 텍셀에서만 금빛(색상 · 채도 · 밝기 마스크 — 언리얼 마스터와 같은 결)을 k 텍셀 넓힘(--gold-grow k).
    원래 날개는 휘어진 3D 겉면, 카드는 한 면이라 위에서 보면 번개 줄이 줄어 금빛 넓이가 원래의 0.77 배였다(v10 — 밤 정체성)."""
    k = int(opt("--gold-grow", "0"))
    if k <= 0:
        return
    px = np.array(img.pixels[:], dtype=np.float32).reshape(TEX, TEX, 4)
    rgb = px[..., :3]
    mx, mn = rgb.max(2), rgb.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    gold = (r > g) & (g > b) & ((g - b) > 0.35 * (r - b)) & (sat > 0.45) & (mx > 0.25)
    # 윗면 텍셀 마스크: 카드 윗면(깃대 줄이 있는 쪽 — 법선이 카드 n 쪽) 면의 UV 다각형을 칠함
    topm = np.zeros((TEX, TEX), dtype=bool)

    def _fill(pts):  # UV 세모 칠하기(블렌더 파이썬에는 PIL 이 없다)
        (x0, y0), (x1, y1), (x2, y2) = pts
        lo_x, hi_x = int(max(0, min(x0, x1, x2))), int(min(TEX - 1, max(x0, x1, x2) + 1))
        lo_y, hi_y = int(max(0, min(y0, y1, y2))), int(min(TEX - 1, max(y0, y1, y2) + 1))
        if hi_x < lo_x or hi_y < lo_y:
            return
        X, Y = np.meshgrid(np.arange(lo_x, hi_x + 1) + 0.5, np.arange(lo_y, hi_y + 1) + 0.5)
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(d) < 1e-9:
            return
        a_ = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / d
        b_ = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / d
        m_ = (a_ >= -0.01) & (b_ >= -0.01) & (a_ + b_ <= 1.01)
        topm[lo_y:hi_y + 1, lo_x:hi_x + 1] |= m_
    uvd = me.uv_layers.active.data
    gnm = {g_.index: g_.name for g_ in mesh.vertex_groups}
    cn = {f"{c_[1]}.{c_[0]}": c_[8] for c_ in cards}
    for p_ in me.polygons:
        if p_.material_index != FSLOT:
            continue
        vx = me.vertices[p_.vertices[0]]
        nm_ = next((gnm[e.group] for e in vx.groups if gnm.get(e.group) in cn), None)
        if nm_ is None or (mesh.matrix_world.to_3x3() @ p_.normal).dot(cn[nm_]) < 0.5:
            continue
        q_ = [(uvd[li].uv.x * TEX, uvd[li].uv.y * TEX) for li in p_.loop_indices]
        for k_ in range(1, len(q_) - 1):
            _fill((q_[0], q_[k_], q_[k_ + 1]))
    grown = gold.copy()
    for _ in range(k):
        g2 = grown.copy()
        g2[1:, :] |= grown[:-1, :]
        g2[:-1, :] |= grown[1:, :]
        g2[:, 1:] |= grown[:, :-1]
        g2[:, :-1] |= grown[:, 1:]
        grown = g2
    add = grown & ~gold & topm
    if gold.any():
        gc = rgb[gold].mean(0)
        rgb[add] = rgb[add] * 0.25 + gc * 0.75
    px[..., :3] = rgb
    img.pixels.foreach_set(px.ravel())
    print(f"[feather-bake] 금빛 넓힘 {k} 텍셀 — 윗면 금빛 {int((gold & topm).sum())} → {int(((gold & topm) | add).sum())}")


def _rachis(img):
    """깃대 선: 카드 윗면 가운데 정점 줄(rachis_mark)을 UV 에서 이어 조금 밝게 — 몸 깃처럼 깃대가 읽히게(메인 검토 2)."""
    if "rachis_mark" not in mesh.vertex_groups or "--no-rachis" in argv:
        return
    gi_ = mesh.vertex_groups["rachis_mark"].index
    mark = {vx.index for vx in me.vertices if any(e.group == gi_ and e.weight > 0.5 for e in vx.groups)}
    px = np.array(img.pixels[:], dtype=np.float32).reshape(TEX, TEX, 4)
    uvd = me.uv_layers.active.data
    hit = np.zeros((TEX, TEX), dtype=bool)
    for p_ in me.polygons:
        if p_.material_index != FSLOT:
            continue
        lps = list(p_.loop_indices)
        for a_, b_ in zip(lps, lps[1:] + lps[:1]):
            if me.loops[a_].vertex_index in mark and me.loops[b_].vertex_index in mark:
                ua, ub = uvd[a_].uv, uvd[b_].uv
                for t_ in np.linspace(0.0, 1.0, 24):
                    x_ = int((ua.x + (ub.x - ua.x) * t_) * TEX)
                    y_ = int((ua.y + (ub.y - ua.y) * t_) * TEX)
                    hit[max(0, y_ - 1):y_ + 1, max(0, x_ - 1):x_ + 1] = True
    rgb_ = px[..., :3]
    mx_, mn_ = rgb_.max(2), rgb_.min(2)
    sat_ = np.where(mx_ > 0, (mx_ - mn_) / np.maximum(mx_, 1e-6), 0)
    gold_ = (rgb_[..., 0] > rgb_[..., 1]) & (rgb_[..., 1] > rgb_[..., 2]) & (sat_ > 0.45) & (mx_ > 0.25)
    hit &= ~gold_  # 금빛 위에는 깃대 선을 안 그음 — 번개 줄기가 깃마다 끊겨 빗금 다발로 보였다(v11)
    px[hit, :3] = px[hit, :3] * 0.55 + np.array([0.46, 0.42, 0.36], dtype=np.float32) * 0.45
    img.pixels.foreach_set(px.ravel())
    print(f"[feather-bake] 깃대 선 텍셀 {int(hit.sum())}")


def _tex_node_in_copy(key):
    nm = _tex[key].name
    return _hn.nodes[nm]


for key in ("bc", "rm", "n"):
    if key not in _tex:
        continue
    _ln.image = IMG[key]
    if key in ("bc", "rm"):
        for l_ in list(_out.inputs["Surface"].links):
            _hn.links.remove(l_)
        _hn.links.new(_tex_node_in_copy(key).outputs[0], _em.inputs["Color"])
        _hn.links.new(_em.outputs[0], _out.inputs["Surface"])
        bpy.ops.object.bake(type="EMIT")
        if key == "rm":
            _ra = float(opt("--rough-add", "0"))
            if _ra:
                # 거칠기(G) 더함: 카드는 평평해 하늘빛을 한 면으로 고르게 반사 — 울퉁불퉁한 원래 판보다 밝은 회색 판으로 보였다(나는 날갯짓 내리침 옆 — 메인)
                _px = np.array(IMG["rm"].pixels[:], dtype=np.float32).reshape(-1, 4)
                _px[:, 1] = np.clip(_px[:, 1] + _ra, 0, 1)
                IMG["rm"].pixels.foreach_set(_px.ravel())
        if key == "bc":
            _gold_grow(IMG["bc"])
            _rachis(IMG["bc"])
    else:
        for l_ in list(_out.inputs["Surface"].links):
            _hn.links.remove(l_)
        if _surf is not None:
            _hn.links.new(_surf, _out.inputs["Surface"])
        bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT")
        _ns = float(opt("--normal-strength", "0.5"))
        if _ns < 0.999:
            # 원래 판의 손가락 가장자리 굴곡이 카드마다 실려 위 보기 번개 줄기가 깃마다 끊긴 빗금처럼 그늘졌다(v11) — 평평 쪽으로 섞음
            _px = np.array(IMG["n"].pixels[:], dtype=np.float32).reshape(-1, 4)
            _v = (_px[:, :3] * 2 - 1) * _ns + np.array([0, 0, 1.0], dtype=np.float32) * (1 - _ns)
            _v /= np.maximum(np.linalg.norm(_v, axis=1, keepdims=True), 1e-6)
            _px[:, :3] = _v * 0.5 + 0.5
            IMG["n"].pixels.foreach_set(_px.ravel())
    IMG[key].filepath_raw = f"{_base}_feathers_{key}.png"
    IMG[key].file_format = "PNG"
    IMG[key].save()
    print(f"[feather-bake] {key} → {IMG[key].filepath_raw}")

# 4) 깃 재질(슬롯 Feathers) = 원래 재질 사본에서 이미지만 바꿈 → glTF 에 같은 짜임으로 나감
_fn = FMAT.node_tree
for key, n_ in _tex.items():
    _fn.nodes[n_.name].image = IMG[key]
    IMG[key].pack()

for o_ in (LOW, HI):
    bpy.data.objects.remove(o_, do_unlink=True)
_sc.render.engine = "BLENDER_WORKBENCH"
print(f"[feather-bake] 깃 텍스처 {TEX}² × 3 · 슬롯 {FMAT.name}(재질 {FSLOT})")

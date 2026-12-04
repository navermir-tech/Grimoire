"""공용 다리 모듈 — 해부 굽힘 · 늘이기 없는 IK · 발 고정 · 땅 맞춤(docs/art/rigging-guide.md 「뼈 · IK · 가중치 규칙」 · 「동작 규칙」).

블렌더 스크립트(-P)에서 `sys.path.insert(0, <art/tools>)` 뒤 `import rig_legs` 로 쓴다.
쓰는 곳: blender_quadruped_actions.py(공용 동작) · blender_hop_cycle.py · art/mascot/blender_gemew_actions.py · rig_check.py(관절 표).

- profile(arm): 뼈 이름으로 뼈대 종류(rigify · gemew · tripo4 · tripo5)를 알아내 다리 사슬 · 관절 해부 표를 준다.
  관절 = 옆에서 볼 때 꼭지 방향(+1 앞 = 머리 쪽 / -1 뒤). 굽힘 = 꼭지가 더 뾰족해지는 쪽.
- Legs(arm): 쉰 자세 길이를 재 두고, 프레임마다 ① 몸(뿌리 · 척추)을 먼저 자세 잡은 뒤 ② plant(다리, 발끝 자리, 발 각)로
  두 뼈 해석 IK(위 · 아랫다리)를 풀어 발목을 맞춘다. 늘이지 않는다 — 닿지 않으면 발 뼈를 엉덩이 쪽으로 세워 닿게 하고, 그래도 멀면 편 채로 멈춘다.
  무릎 · 팔꿈치가 향하는 쪽은 해부 표의 꼭지 방향(폴 대신).
- 돌림은 모두 「월드에서 원하는 방향으로 뼈를 향하게」(aim)라 뼈 굴림 · 축이 종마다 달라도 같은 뜻이다. 뼈 길이 · 크기는 건드리지 않는다.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

# ── 뼈대 종류 · 다리 사슬 ─────────────────────────────────────────────
# 다리 = dict(chain=[뼈…], up=i, low=i, foot=i, toe=i, front=bool, mid=꼭지(위 ↔ 아랫다리 관절), ank=꼭지(아랫다리 ↔ 발 관절))
#   앞다리: 위 = 위팔, 아래 = 아래팔, 발 = 앞발(손허리) — 팔꿈치 꼭지 뒤(-1) · 앞발목(손목) 꼭지 앞(+1)
#   뒷다리: 위 = 허벅지, 아래 = 정강이, 발 = 뒷발(발허리) — 무릎 꼭지 앞(+1) · 뒷발목(hock) 꼭지 뒤(-1)
# 반대로 넘어가도 되는 각(rig_check.py): 팔꿈치 · 무릎 · 뒷발목 10°, 앞발목 25°(디딜 때 젖혀짐), 어깨 10°.
TOL = {"어깨": 10, "팔꿈치": 10, "앞발목": 25, "무릎": 10, "뒷발목": 10}


def profile(arm):
    names = {b.name for b in arm.data.bones}
    legs = {}
    # 다리 없는 몸(art/tools/blender_rig_body.py): 사슬(꼬리 · 촉수 · 더듬이 · 팔)은 chains — rig_check · relax 가 다리 대신 이 사슬 둘레 늘음을 잰다.
    # scale_ok = 일부러 크기를 바꾸는 뼈(해파리 우산 맥박 — 자식 없음).
    if "fin.L" in names and "tail.001" in names:
        tail = sorted(n for n in names if n.startswith("tail."))
        arms = [[f"upper_arm.{s}", f"forearm.{s}", f"hand.{s}"] for s in ("L", "R")]
        return dict(kind="siren", legs={}, root="root", spine=["hips", "spine", "chest"], flex=["hips", "spine", "chest"],
                    head=["neck", "head"], tail=tail + ["fin.L", "fin.R"], wings={}, chains=[tail + ["fin.L"], tail + ["fin.R"]] + arms, scale_ok=[])
    if "shell" in names and "foot_front" in names:
        ch = [["foot_back.002", "foot_back.001", "body", "foot_front", "neck.001", "neck.002", "head"]]
        ch += [[f"eye.{s}.001", f"eye.{s}.002"] for s in ("L", "R")] + [[f"tentacle.{s}"] for s in ("L", "R")]
        return dict(kind="snail", legs={}, root="root", spine=["body"], flex=["body"], head=["neck.001", "neck.002", "head"],
                    tail=["foot_back.001", "foot_back.002"], wings={}, chains=ch, scale_ok=[])
    if "bell" in names and "body" in names:
        tl = sorted({n.rsplit(".", 1)[0] for n in names if n.startswith("tent")})
        ch = [sorted(n for n in names if n.rsplit(".", 1)[0] == t) for t in tl]
        return dict(kind="jelly", legs={}, root="root", spine=["body"], flex=["body"], head=[], tail=[n for c in ch for n in c],
                    wings={}, chains=ch, scale_ok=["bell"])
    if "leg1.L" in names and "body" in names:
        # 게 공용 뼈대(art/tools/blender_rig_crab.py): 다리 n = leg<n>(밑마디 → 무릎) · leg<n>_mid(→ 발목) · leg<n>_tip(→ 발끝).
        # 다리가 몸 옆으로 뻗어 다리마다 세로 평면에서 굽는다 — 몸 옆축(앞뒤 평면) 기준 관절 표 · 반대 꺾임은 맞지 않아 joints() 는 비운다.
        for s in ("L", "R"):
            i = 1
            while f"leg{i}.{s}" in names:
                legs[f"{i}{s}"] = dict(chain=[f"leg{i}.{s}", f"leg{i}_mid.{s}", f"leg{i}_tip.{s}"], up=0, low=1, foot=2, toe=3, front=i <= 2, base=None)
                legs[f"{i}{s}"]["mid"], legs[f"{i}{s}"]["ank"] = +1, -1
                i += 1
        return dict(kind="crab", legs=legs, root="root", spine=["body"], flex=["body"], head=[], tail=[], wings={},
                    claws={s: [f"claw_arm.{s}", f"claw_fore.{s}", f"claw_hand.{s}", f"claw_finger.{s}"] for s in ("L", "R") if f"claw_arm.{s}" in names})
    if "tarsus.L" in names:
        # 두 발 새 공용 뼈대(art/tools/blender_rig_bird.py): 허벅지(몸 속) · 정강이 · 부척골(페리톤 = 대롱뼈) · 발가락(페리톤 = 발굽 위 마디 → 굽)
        #   무릎 꼭지 앞(+1, 깃털 · 털 속) · 발목 = 「거꾸로 무릎」 꼭지 뒤(-1)
        kind = "bird"
        for s in ("L", "R"):
            legs["B" + s] = dict(chain=[f"thigh.{s}", f"shin.{s}", f"tarsus.{s}", f"toe.{s}"], up=0, low=1, foot=2, toe=3, front=False, base=None,
                                 thigh_follow=0.35,  # 허벅지는 IK 돌림의 35 % 만 — 정강이 · 부척골이 걷는다(Legs.plant)
                                 extra_toes=[n for n in (f"toe_back.{s}",) if n in names])  # 뒤 발가락도 땅에 누운 쉰 방향으로(부척골을 따라 돌면 땅을 판다)
        for L in legs.values():
            L["mid"], L["ank"] = +1, -1
        return dict(kind=kind, legs=legs, root="root", spine=["spine.001", "spine.002", "chest"], flex=["spine.001", "spine.002", "chest"],
                    head=["neck.001", "neck.002", "neck.003", "head"], tail=[n for n in ("tail.001", "tail.002") if n in names],
                    wings={s: [f"wing_upper.{s}", f"wing_fore.{s}", f"wing_hand.{s}"] for s in ("L", "R") if f"wing_upper.{s}" in names})
    if "upper_arm.L" in names and "thigh.L" in names and "front_thigh.L" not in names:
        # 두 발 사람 꼴 공용 뼈대(art/tools/blender_rig_biped.py — 맨드레이크): 다리는 네발 뒷다리와 같은 규칙(무릎 꼭지 앞 +1 · 발목 꼭지 뒤 -1),
        # 팔은 사슬(chains — rig_check · relax 가 둘레 늘음을 잰다). 머리 위 잎 다발(leaf<i>.001 → .002)은 leaves — 동작 스크립트가 흔든다
        for s in ("L", "R"):
            legs["B" + s] = dict(chain=[f"thigh.{s}", f"shin.{s}", f"foot.{s}", f"toe.{s}"], up=0, low=1, foot=2, toe=3, front=False, base=None, mid=+1, ank=-1)
        arms = {s: [f"upper_arm.{s}", f"forearm.{s}", f"hand.{s}"] for s in ("L", "R") if f"upper_arm.{s}" in names}
        stems = sorted({n.rsplit(".", 1)[0] for n in names if n.startswith("leaf")})
        spine = [n for n in ("hips", "spine", "chest") if n in names]
        return dict(kind="biped", legs=legs, root="root", spine=spine, flex=spine, head=[n for n in ("neck", "head") if n in names], tail=[], wings={},
                    arms=arms, leaves=[sorted(n for n in names if n.rsplit(".", 1)[0] == t) for t in stems], chains=list(arms.values()))
    if "front_thigh.L" in names:
        kind = "gemew" if "wing1.L" in names else "rigify"
        for s in ("L", "R"):
            legs["F" + s] = dict(chain=[f"shoulder.{s}", f"front_thigh.{s}", f"front_shin.{s}", f"front_foot.{s}", f"front_toe.{s}"],
                                 up=1, low=2, foot=3, toe=4, front=True, base=0)
            legs["B" + s] = dict(chain=[f"thigh.{s}", f"shin.{s}", f"foot.{s}", f"toe.{s}"], up=0, low=1, foot=2, toe=3, front=False, base=None)
        root = "root"
        spine = ["spine.005", "spine.006", "spine.007", "spine.008"]
        head = ["spine.009", "spine.010", "spine.011"]
        tail = [n for n in ("spine.003", "spine.002", "spine.001", "spine") if n in names]
    else:
        five = any(n.endswith("_Limb_4") for n in names)
        kind = "tripo5" if five else "tripo4"
        k = 5 if five else 4
        for side, s in (("Left", "L"), ("Right", "R")):
            f = [f"tripo::0_{side}_Limb_{i}" for i in range(k)]
            b = [f"tripo::1_{side}_Limb_{i}" for i in range(k)]
            if five:  # 재칼로프: 앞 0 = 어깨뼈 · 1 = 위팔 · 2 = 아래팔 · 3 = 앞발 · 4 = 발가락 / 뒤 0 허벅지 · 1 정강이 · 2 발허리 · 3 · 4 발가락
                legs["F" + s] = dict(chain=f, up=1, low=2, foot=3, toe=4, front=True, base=0)
            else:     # 검은 개: 앞 0 = 위팔 · 1 = 아래팔 · 2 = 앞발 · 3 = 발가락
                legs["F" + s] = dict(chain=f, up=0, low=1, foot=2, toe=3, front=True, base=None)
            legs["B" + s] = dict(chain=b, up=0, low=1, foot=2, toe=3, front=False, base=None)
        root = "tripo::Root"
        spine = [n for n in ("tripo::Spine_0", "tripo::Spine_1", "tripo::Spine_2") if n in names]
        head = [n for n in ("tripo::Head_0", "tripo::Head_1") if n in names]
        tail = [n for n in ("tripo::Tail_0", "tripo::Tail_1", "tripo::Tail_2", "tripo::Tail_3") if n in names]
    for L in legs.values():
        L["mid"] = -1 if L["front"] else +1
        L["ank"] = +1 if L["front"] else -1
    return dict(kind=kind, legs=legs, root=root, spine=spine, flex=spine, head=head, tail=tail, wings={})


def joints(prof):
    """rig_check.py 관절 표: (부모 뼈, 자식 뼈, 이름, 꼭지, 허용각)."""
    out = []
    if prof["kind"] in ("crab", "siren", "snail", "jelly"):
        return out
    for name, L in prof["legs"].items():
        s = name[1]
        c = L["chain"]
        if L["front"]:
            if L["base"] is not None:
                out.append((c[L["base"]], c[L["up"]], f"어깨.{s}", +1, TOL["어깨"]))
            out.append((c[L["up"]], c[L["low"]], f"팔꿈치.{s}", -1, TOL["팔꿈치"]))
            out.append((c[L["low"]], c[L["foot"]], f"앞발목.{s}", +1, TOL["앞발목"]))
        else:
            out.append((c[L["up"]], c[L["low"]], f"무릎.{s}", +1, TOL["무릎"]))
            out.append((c[L["low"]], c[L["foot"]], f"뒷발목.{s}", -1, TOL["뒷발목"]))
    return out


# ── 자세 도우미 ─────────────────────────────────────────────────────
class Legs:
    base_follow = 0.5  # 어깨뼈가 따라 도는 비율

    def __init__(self, arm, prof=None):
        self.arm = arm
        self.pb = arm.pose.bones
        self.prof = prof or profile(arm)
        self.legs = self.prof["legs"]
        self.reset()
        W = arm.matrix_world
        self.rest = {b.name: (W @ b.head_local).copy() for b in arm.data.bones}
        self.rest_tail = {b.name: (W @ b.tail_local).copy() for b in arm.data.bones}
        for L in self.legs.values():
            c = L["chain"]
            P = [self.rest[n] for n in c] + [self.rest_tail[c[-1]]]
            L["l1"] = (P[L["low"]] - P[L["up"]]).length
            L["l2"] = (P[L["foot"]] - P[L["low"]]).length
            L["lf"] = (P[L["toe"]] - P[L["foot"]]).length
            L["toe0"] = P[L["toe"]].copy()                  # 발 볼(발가락 뿌리) — 디딤 자리
            L["foot_dir0"] = (P[L["toe"]] - P[L["foot"]]).normalized()
            L["toe_dirs0"] = [(P[i + 1] - P[i]).normalized() for i in range(L["toe"], len(c))]
            L["hip0"] = P[L["up"]].copy()
            L["thigh_dir0"] = (P[L["low"]] - P[L["up"]]).normalized()
            # 쉰 자세 엉덩이 ↔ 발목 거리 — 기둥 다리(거북 · 곰 · 아팡크)는 쉰 자세가 이미 거의 곧아 닿음 한도(0.985)를 넘는다
            L["rest_reach"] = (P[L["toe"]] - L["foot_dir0"] * L["lf"] - P[L["up"]]).length
            # 기둥 다리 = 쉰 자세가 거의 곧고(0.97 넘음) 뒤꿈치 · 손목이 땅 가까이(엉덩이 높이 0.12 아래 — 발바닥 보행: 거북 · 아팡크 · 오초).
            # 검은 개 앞다리도 곧지만(0.99) 손목이 높아(0.19) 빼야 했다 — 넣으면 갤럽 보폭이 줄어 발이 4.7 cm 미끄러졌다(4 판)
            _heel = (P[L["foot"]].z - P[L["toe"]].z) / max(P[L["up"]].z - P[L["toe"]].z, 1e-6)
            L["plantigrade"] = False  # 발바닥 보행은 동작 스크립트 --foot plant 로만 켠다(뒤꿈치 높이로 가르면 재칼로프 앞발도 걸려 빠른 뛰기 땅 속도가 줄었다)
            L["column"] = L["rest_reach"] > 0.97 * (L["l1"] + L["l2"]) and _heel < 0.12
            # 쉰 자세 무릎 · 팔꿈치가 엉덩이 ↔ 발목 선에서 벗어난 방향(꼭지) — 다리가 옆으로 벌어진 몸(거북 팔꿈치)은 앞뒤 평면이 아니다
            _A0 = P[L["toe"]] - L["foot_dir0"] * L["lf"]
            _u0 = (_A0 - P[L["up"]]).normalized()
            _k = P[L["low"]] - P[L["up"]]
            _w0 = _k - _u0 * _k.dot(_u0)
            L["apex0"] = _w0.normalized() if _w0.length > 1e-6 else None
            # 발 · 발가락 뼈 쉰 자세 위 방향(뼈 Z) — 겨눈 뒤 비틀림을 되돌리는 기준
            L["up0"] = {n: (arm.matrix_world.to_3x3() @ arm.data.bones[n].matrix_local.to_3x3() @ Vector((0, 0, 1))).normalized()
                        for n in c[L["foot"]:]}
            L["extra_dirs0"] = [(self.rest_tail[n] - self.rest[n]).normalized() for n in L.get("extra_toes", [])]
        self.ground = min((L["toe0"].z for L in self.legs.values()), default=min(p.z for p in self.rest.values()))  # 다리 없는 몸(세이렌 · 달팽이 · 해파리)은 가장 낮은 뼈 머리

    # 뼈 행렬
    def world_head(self, n):
        return self.arm.matrix_world @ self.pb[n].head

    def end_of(self, n):
        """뼈 n 의 「끝」: 사슬 다음 뼈 머리(없으면 꼬리). 뼈 꼬리는 glTF 가져오기가 어림해 붙이므로 다음 관절을 쓴다."""
        for L in self.legs.values():
            c = L["chain"]
            if n in c and c.index(n) + 1 < len(c):
                return self.world_head(c[c.index(n) + 1])
        return self.arm.matrix_world @ self.pb[n].tail

    def reset(self, names=None):
        for b in (self.pb[n] for n in names) if names else self.pb:
            b.rotation_mode = "QUATERNION"
            b.rotation_quaternion = Quaternion()
            b.location = Vector()
            b.scale = Vector((1, 1, 1))

    def update(self):
        bpy.context.view_layer.update()

    def body_axes(self):
        """뿌리 뼈 기준 몸 앞(머리 -Y) · 옆(+X) · 위(+Z) — 몸이 굴러도 따라 돈다."""
        R = (self.arm.matrix_world @ self.pb[self.prof["root"]].matrix).to_3x3().normalized()
        R0 = (self.arm.matrix_world @ self.arm.data.bones[self.prof["root"]].matrix_local).to_3x3().normalized()
        Q = R @ R0.inverted()
        return (Q @ Vector((0, -1, 0))).normalized(), (Q @ Vector((1, 0, 0))).normalized(), (Q @ Vector((0, 0, 1))).normalized()

    def _body_q(self):
        R = (self.arm.matrix_world @ self.pb[self.prof["root"]].matrix).to_3x3().normalized()
        R0 = (self.arm.matrix_world @ self.arm.data.bones[self.prof["root"]].matrix_local).to_3x3().normalized()
        return (R @ R0.inverted()).to_quaternion()

    def _unroll(self, n, up_want):
        """뼈 n 을 제 축 둘레로만 돌려 뼈 Z(위)가 up_want(쉰 자세 위를 몸 돌림만큼)에 가깝게 — 겨누기(가장 작은 돌림)가 쌓은 비틀림을 되돌린다.
        발바닥이 누운 발(발바닥 보행)은 비틀리면 발바닥이 옆으로 기울어 땅을 판다(4 판 거북 앞발 25°)."""
        self.update()
        M = (self.arm.matrix_world @ self.pb[n].matrix).to_3x3()
        y = (M @ Vector((0, 1, 0))).normalized()
        z = (M @ Vector((0, 0, 1))).normalized()
        zw = up_want - y * up_want.dot(y)
        if zw.length < 1e-6:
            return
        zw.normalize()
        ang = z.angle(zw)
        if ang < 1e-4:
            return
        sgn = 1.0 if y.dot(z.cross(zw)) > 0 else -1.0
        self.turn(n, y, math.degrees(ang) * sgn)

    def aim(self, n, target, end=None):
        """뼈 n 을 「머리 → 끝」이 target 점을 향하게(지금 자세에서 가장 작은 돌림)."""
        self.update()
        b = self.pb[n]
        h = self.world_head(n)
        e = end if end is not None else self.end_of(n)
        cur = (e - h)
        want = (target - h)
        if cur.length < 1e-9 or want.length < 1e-9:
            return
        qw = cur.normalized().rotation_difference(want.normalized())
        Mq = (self.arm.matrix_world @ b.matrix).to_quaternion()
        b.rotation_quaternion = b.rotation_quaternion @ (Mq.inverted() @ qw @ Mq)

    def turn(self, n, axis, deg):
        """뼈 n 을 월드 축 둘레로 deg 돌린다(부모를 따른 지금 자세 위에)."""
        self.update()
        b = self.pb[n]
        Mq = (self.arm.matrix_world @ b.matrix).to_quaternion()
        qw = Quaternion(axis.normalized(), math.radians(deg))
        b.rotation_quaternion = b.rotation_quaternion @ (Mq.inverted() @ qw @ Mq)

    def flex(self, leg, joint, deg):
        """해부 굽힘(FK): joint = "mid"(팔꿈치 · 무릎) · "ank"(앞발목 · 뒷발목) · "toe". deg > 0 = 굽힘, < 0 = 폄."""
        L = self.legs[leg]
        _, side, _ = self.body_axes()
        c = L["chain"]
        if joint == "mid":
            n, apex = c[L["low"]], L["mid"]
        elif joint == "ank":
            n, apex = c[L["foot"]], L["ank"]
        elif joint == "up":
            n, apex = c[L["up"]], +1  # 어깨 · 엉덩이 돌림: + = 다리를 뒤로
        else:
            n, apex = c[L["toe"]], +1
        # 굽힘(꼭지가 더 뾰족해짐) = 자식이 옆축(+X) 둘레로 꼭지 부호만큼 — 꼭지 앞(+1)이면 + 돌림이 자식 끝을 뒤로 보낸다
        self.turn(n, side, apex * deg)

    # ── IK ──
    reach_by = {}  # 종별 IK 닿음 한도 {"F": 0.995} — 비면 0.985(고양이 앞다리는 디딤에 곧은 기둥 — 젬냥 12-02 2 차)

    def plant(self, leg, toe, foot_pitch=0.0, toe_pitch=0.0, reach=None):
        """leg 의 발 볼을 월드 점 toe 에 두고, 발 뼈 방향 = 쉰 자세 방향을 옆축 둘레 foot_pitch(도, + = 발끝이 뒤로 / 발등이 앞으로 눕음)
        만큼, 발가락 = 쉰 자세 월드 방향에서 toe_pitch. 위 · 아랫다리는 해석 IK(늘이지 않음)."""
        L = self.legs[leg]
        if reach is None:
            reach = self.reach_by.get("F" if L["front"] else "B", 0.985)
        c = L["chain"]
        fwd, side, up = self.body_axes()
        if L["base"] is not None:
            # 어깨뼈는 위팔을 따라 반쯤 돈다(어깨뼈가 가만히 있으면 위팔이 뒤로 갈 때 어깨 관절이 반대로 꺾인다)
            self.update()
            Hs = self.world_head(c[L["base"]])
            d0 = (L["toe0"] - self.rest[c[L["base"]]])  # 쉰 자세도 어깨뼈 머리에서(예전 위팔 머리 — 쉰 자리에 디뎌도 어깨뼈가 돌았다)
            d1 = (toe - Hs)
            a0 = math.atan2(-d0.dot(fwd), -d0.dot(up))
            a1 = math.atan2(-d1.dot(fwd), -d1.dot(up))
            self.turn(c[L["base"]], side, math.degrees(a1 - a0) * self.base_follow)
        self.update()
        H = self.world_head(c[L["up"]])
        l1, l2, lf = L["l1"], L["l2"], L["lf"]
        dir0 = Quaternion(side, math.radians(foot_pitch)) @ L["foot_dir0"]
        A = toe - dir0 * lf
        far = (l1 + l2) * reach
        if L.get("column", False):  # 기둥 다리만
            far = min(max(far, L["rest_reach"] * 1.001), (l1 + l2) * 0.9995)
        # ↑ 쉰 자세가 한도보다 곧으면 쉰 길이까지 허용 — 아니면 서 있기만 해도 「닿지 않음」으로 발을 세워 발가락이 땅을 팠다(4 판 거북 · 아팡크 · 오초)
        short = (A - H).length - far
        column = L.get("column", False)  # 기둥 다리(곧고 뒤꿈치 낮음)만
        if column and 0 < short < 0.03 * (l1 + l2):
            # 기둥 다리가 조금 모자람(다리 길이 3 % 안) → 발을 엉덩이 쪽으로 그만큼 옮긴다(몇 mm 미끄러짐). 뒤꿈치를 들면 기둥 다리(거북 · 아팡크 · 오초)는
            # 숨쉬기 · 고개 돌림만으로도 발 볼 둘레로 발이 돌아 발 · 발가락 사이 정점이 땅을 146 mm 팠다(4 판)
            A = H + (A - H).normalized() * far
            toe = A + dir0 * lf
        elif short > 0:  # 많이 모자람 → 발 뼈를 엉덩이 쪽으로 세운다(뒤꿈치 듦) — 늘이지 않는다
            lo, hi = 0.0, 1.0
            aim_dir = (toe - H).normalized()
            mix = lambda m: (dir0 * (1 - m) + aim_dir * m).normalized()
            for _ in range(24):
                m = (lo + hi) / 2
                if (toe - mix(m) * lf - H).length > far:
                    lo = m
                else:
                    hi = m
            dir0 = mix(hi)
            A = toe - dir0 * lf
        u = A - H
        d = u.length
        d = min(max(d, abs(l1 - l2) + 1e-4), (l1 + l2) * 0.9999)
        u = u.normalized()
        # 꼭지 방향: 몸 앞(fwd)을 다리 평면(옆축에 수직)에서 u 에 수직으로
        w = fwd - u * fwd.dot(u)
        w = w - side * w.dot(side)
        w = w.normalized() if w.length > 1e-6 else up.cross(u).normalized()
        Qb = self._body_q()
        if L.get("apex0") is not None:
            # 꼭지 = 쉰 자세 무릎 · 팔꿈치가 벗어난 방향(몸을 따라 돎) — 그 다리 쉰 평면을 지켜, 쉰 발자리에 디디면 쉰 자세가 그대로 나온다
            # (4 판: 앞뒤 평면으로 억지로 넣으면 거북 뒷다리가 쉰 자리에 서기만 해도 5 ~ 9° 돌아 발바닥이 20 mm 내려갔다). 꼭지가 해부와 반대면 예전대로.
            wr = Qb @ L["apex0"]
            wr = wr - u * wr.dot(u)
            if wr.length > 1e-6 and wr.normalized().dot(w * L["mid"]) > 0 and wr.normalized().angle(w * L["mid"]) > math.radians(8):
                w = wr.normalized() * L["mid"]  # 8° 안은 예전대로(앞뒤 평면) — 검은 개 갤럽은 쉰 평면을 따르면 디딘 발이 4.7 cm 미끄러졌다
        ca = max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))
        sa = math.sqrt(max(0.0, 1 - ca * ca))
        K = H + u * (l1 * ca) + w * (l1 * sa * L["mid"])
        At = H + u * d
        tf = L.get("thigh_follow")
        if tf is not None:
            # 두 발 새: 허벅지(몸 속)는 IK 돌림의 tf 만큼만 따르고, 정강이 · 부척골이 두 뼈 IK 로 발을 디딘다(발목 꼭지 뒤) —
            # 허벅지가 다 돌면 배 · 엉덩이 가죽이 끌려 늘어났다(2026-12-02 페리톤 걷기). 부척골이 쉰 각도에서 tarsus_tilt 도 넘게 기울면
            # (발 볼 둘레로 돌아 뒤꿈치가 땅을 팜 — 시험 새) tf 를 올려 허벅지가 더 따르게 한다. 닿지 않으면 위의 해(허벅지 다 돎).
            R = (self.arm.matrix_world @ self.pb[self.prof["root"]].matrix).to_3x3().normalized()
            R0 = (self.arm.matrix_world @ self.arm.data.bones[self.prof["root"]].matrix_local).to_3x3().normalized()
            Qb = R @ R0.inverted()
            rest_dir = Qb @ L["thigh_dir0"]
            foot_rest = Qb @ L["foot_dir0"]
            tilt_max = math.radians(L.get("tarsus_tilt", 25.0))
            for k in range(8):
                f = tf + (1.0 - tf) * k / 7
                kd = (rest_dir * (1 - f) + (K - H).normalized() * f).normalized()
                Kp = H + kd * l1
                v = toe - Kp
                dd = v.length
                if not (abs(l2 - lf) + 1e-4 < dd < (l2 + lf) * 0.9999):
                    continue
                uu = v.normalized()
                w2 = fwd - uu * fwd.dot(uu)
                w2 = w2 - side * w2.dot(side)
                w2 = w2.normalized() if w2.length > 1e-6 else up.cross(uu).normalized()
                ca2 = max(-1.0, min(1.0, (l2 * l2 + dd * dd - lf * lf) / (2 * l2 * dd)))
                sa2 = math.sqrt(max(0.0, 1 - ca2 * ca2))
                Ap = Kp + uu * (l2 * ca2) + w2 * (l2 * sa2 * L["ank"])
                if (toe - Ap).normalized().angle(foot_rest) <= tilt_max or k == 7:
                    K, At = Kp, Ap
                    break
        self.aim(c[L["up"]], K)
        self.aim(c[L["low"]], At)
        self.aim(c[L["foot"]], toe)
        if column:  # 비틀림 되돌림은 기둥 다리(누운 발바닥)만 — 검은 개 발에선 디딘 발이 미끄러졌다
            self._unroll(c[L["foot"]], Qb @ L["up0"][c[L["foot"]]])
        # 발가락: 쉰 자세 월드 방향(땅에 누움)을 toe_pitch 만큼
        for i, n in enumerate(c[L["toe"]:]):
            td = Quaternion(side, math.radians(toe_pitch)) @ L["toe_dirs0"][i]
            self.update()
            self.aim(n, self.world_head(n) + td)
            if column and n in L["up0"]:
                self._unroll(n, Qb @ L["up0"][n])
            elif n in L.get("flat_up", {}):  # 모은 다리(gather_stance): 발가락 판은 쉼 자세 위 그대로 — 다리 판 돌림만큼 발바닥이 옆으로 기울어 땅을 팠다
                self._unroll(n, Qb @ L["flat_up"][n])
        for n, d0 in zip(L.get("extra_toes", []), L.get("extra_dirs0", [])):
            td = Quaternion(side, math.radians(toe_pitch)) @ d0
            self.update()
            self.aim(n, self.world_head(n) + td, end=self.arm.matrix_world @ self.pb[n].tail)

    def lowest(self, leg):
        """발(발 뼈 · 발가락) 점들의 지금 높이 − 쉰 자세 높이 중 가장 작은 값(발바닥이 쉰 자세보다 얼마나 내려갔나)."""
        L = self.legs[leg]
        c = L["chain"]
        self.update()
        pts = [(self.world_head(n), self.rest[n]) for n in c[L["toe"]:]]
        pts.append((self.arm.matrix_world @ self.pb[c[-1]].tail, self.rest_tail[c[-1]]))
        return min(p.z - r.z for p, r in pts)

    def toe_rest(self, leg):
        return self.legs[leg]["toe0"].copy()


# ── 걸음(제자리 이동) ─────────────────────────────────────────────────
# 이름: 디딤 비율 β · 다리 위상 · 보폭(엉덩이 높이 비) · 발 들기(엉덩이 높이 비) · 기본 속도 cm/s(키 1 m 기준) · 몸 낮춤(엉덩이 높이 비)
# beta_min: 빠른 속도에서 디딤 비율을 여기까지 줄인다(실제 네발도 빠를수록 발이 땅에 있는 비율이 준다 — 갤럽 0.2 안팎).
# 게임은 생물을 종 데이터 걷기 · 달리기 속도 그대로 움직이므로(GrimCreature MaxWalkSpeed) 애님 땅 속도를 그 속도에 맞춰야
# 재생 배율이 1 ± 0.2 안에 든다(Lyra 블로그 — docs/art/rigging-guide.md 「땅 속도」).
# 위상 = 디딤 시작(착지) 시각, 주기 비율. 걷기 = 옆 차례(LS) 네 박 — 같은 쪽 앞발이 뒷발 뒤 0.25(Hildebrand · Clayton & Hobbs 2019).
# 걷기 β 0.78: 같은 쪽 두 발이 함께 공중인 시간 = max(0, (1 - β) - 0.25) = 0 에 3 % 여유(0.75 딱 맞춤은 프레임 표본에서 한 프레임씩 걸렸다) — β 0.62(2026-12-02 까지)는 주기의 13 ~ 67 % 를
# 같은 쪽 두 발만 공중(옆 지지 — 측대보 꼴)으로 보내 「같은 쪽 앞 · 뒷다리가 함께 움직인다」로 보였다(사용자 12-02, rig_footfall.py 로 잼).
GAITS = {
    # 보통 걷기(5 판 2 차 — 메인 「살금 걸음」): 옆 차례 · 대각 짝 걷기(Hildebrand LS diagonal-couplets) — 같은 쪽 위상 0.38 · β 0.68.
    # 같은 쪽 두 발이 함께 공중 = max(0, (1 - β) - 0.38) = 0(여유 0.06 — 0.02 는 9 ~ 17 프레임 표본에서 한 프레임씩 걸렸다), 대신 대각 두 발이 주기의 0.2 만큼 함께 휘둘러 「대각 다리가 함께」로 읽힌다.
    # β 0.66 은 보통 걷기 값(개 0.58 ~ 0.65), 디딤은 엉덩이 높이 0.8 까지 — 느린 걷기(β 0.78)의 1.3 ~ 2.5 배 빠르기
    "walk": dict(beta=0.68, beta_min=0.66, phase={"BL": 0.0, "FL": 0.38, "BR": 0.5, "FR": 0.88}, stride=0.80, lift=0.11, v=70.0, drop=0.03, natural=True),
    # 느린 걷기(풀 뜯기 · 살피기): 네 박 고른 걷기(singlefoot) — 같은 쪽 위상 0.25 · β 0.78(한 번에 한 발만 공중)
    "walkslow": dict(beta=0.78, beta_min=0.76, phase={"BL": 0.0, "FL": 0.25, "BR": 0.5, "FR": 0.75}, stride=0.55, lift=0.10, v=35.0, drop=0.03, natural=True),
    # 빠른 걸음(트롯): 대각선 다리가 함께(뒷왼 · 앞오 / 뒷오 · 앞왼) — 개 · 여우가 걷기와 달리기 사이 속도에서 쓰는 걸음
    # 고양이 보통 걷기(젬냥 2026-12-02 — 조사 기준서 cat-gait-spec 1-1: 5no0 옆 보기 실측): 왼뒤 0 · 왼앞 0.18 · 오른뒤 0.53 · 오른앞 0.68,
    # 디딤 앞 0.75 > 뒤 0.63(beta_leg), 발 들기 앞 0.08 · 뒤 0.10 다리(lift_leg). 주기 ≥ 0.9 s 는 부르는 쪽이 frames 로 준다
    "catwalk": dict(beta=0.69, beta_min=0.6, phase={"BL": 0.0, "FL": 0.18, "BR": 0.53, "FR": 0.68}, stride=1.4, lift=0.09, v=28.0, drop=0.03,
                    beta_leg={"FL": 0.75, "FR": 0.75, "BL": 0.63, "BR": 0.63}, lift_leg={"F": 0.12, "B": 0.15}, lift_min=0.0),
    "trot": dict(beta=0.45, beta_min=0.35, phase={"BL": 0.0, "FR": 0.02, "BR": 0.5, "FL": 0.52}, stride=0.75, lift=0.14, v=250.0, drop=0.07),
    "run": dict(beta=0.28, beta_min=0.18, phase={"BL": 0.0, "BR": 0.10, "FR": 0.42, "FL": 0.52}, stride=0.80, lift=0.22, v=450.0, drop=0.07),
    "hop": dict(beta=0.30, beta_min=0.22, phase={"BL": 0.0, "BR": 0.04, "FL": 0.45, "FR": 0.52}, stride=0.55, lift=0.20, v=90.0, drop=0.05),
    # 두 발(새 · 페리톤): 한 발씩 — 두 발 디딤 ↔ 한 발 디딤
    "walk2": dict(beta=0.62, beta_min=0.5, phase={"BL": 0.0, "BR": 0.5}, stride=0.55, lift=0.14, v=60.0, drop=0.04),
    "run2": dict(beta=0.40, beta_min=0.25, phase={"BL": 0.0, "BR": 0.5}, stride=0.80, lift=0.22, v=250.0, drop=0.06),
    # 다람쥐 뜀(바운드 — 볼퍼팅어 달리기 12-04, docs/art/rigging-guide.md #wolp-bound): 뒷발 둘이 함께 차고(0 ~ 0.28) 길게 뜬 뒤(0.28 ~ 0.6)
    # 앞발 둘이 함께 닿고(0.6 ~ 0.88), 앞발이 뜨자마자 뒷발이 앞발 자리 가까이에 닿는다. 뜬 동안 뒷다리는 뒤로 · 앞다리는 앞으로 뻗는다(swing_ext).
    # 몸(등 굽힘 · 기울기 · 높이 · 꼬리)은 blender_quadruped_actions.py BOUND 표. --gait run=bound 로만 쓴다
    "bound": dict(beta=0.28, beta_min=0.22, phase={"BL": 0.0, "BR": 0.0, "FL": 0.6, "FR": 0.6}, stride=1.1, lift=0.4, v=135.0, drop=0.0,
                  swing_ext={"B": (0.45, 0.0), "F": (0.0, 0.30)}, lift_leg={"F": 0.5, "B": 0.45}, mid_x={"F": 0.32}),
    "hopfast": dict(beta=0.25, beta_min=0.10, phase={"BL": 0.0, "BR": 0.03, "FL": 0.40, "FR": 0.46}, stride=0.70, lift=0.28, v=400.0, drop=0.07),
}
MIN_FRAMES = 6


G = 9.81
NATURAL_K = 0.8  # 주기가 자연 주기의 이만큼보다 짧으면(다리가 닿는 보폭이 짧아 발을 빨리 놀려야 하면) 속도를 줄인다


def natural_stride(v, hip):
    """한 주기 거리(보폭) λ = 2.3 · 엉덩이 높이 · Fr^0.3, Fr = v² / (g · 엉덩이 높이) — 네발 · 두 발 모두(Alexander & Jayes 1983).
    자연 주기 = λ / v."""
    fr = max(v, 1e-3) ** 2 / (G * hip)
    return 2.3 * hip * fr ** 0.3, fr


def plan_gait(LG, name, v, fps, hip, frames=None, hind_fwd=0.0, front_fwd=0.0, natural=None):
    """보폭 = min(걸음 보폭, 다리가 닿는 범위) — 늘이지 않는 다리가 디딤 처음 · 끝에서 발 볼에 닿게. 다리마다 디딤 가운데를 닿는 범위 안으로.
    v: 땅 속도 m/s. frames 를 주면 주기를 그 프레임 수로 두고 보폭을 v 에서 정한다(닿는 범위를 넘으면 v 를 줄여 알린다)."""
    g = dict(GAITS[name])
    fwd = Vector((0, -1, 0))
    # 기둥 다리(쉰 자세가 거의 곧은 다리 — 거북 · 아팡크 · 오초): 걸을 때 몸을 조금 더 낮춰 다리가 디딤 처음 · 끝까지 닿게(4 판 — 아팡크 걷기 보폭 13 cm 로 줄었다)
    cols = [L for L in LG.legs.values() if L.get("column", False) or L.get("plantigrade", False)]
    need = max((L["rest_reach"] - 0.86 * (L["l1"] + L["l2"])) for L in cols) if cols else 0.0  # 걸을 때 다리가 0.86 까지 굽게 몸을 낮춤(닿는 0.9 안에서 보폭이 나오게)
    if need > 0:  # 기둥 다리가 있는 몸만(검은 개처럼 쉰 자세가 0.9 ~ 0.97 곧은 다리는 예전 걸음 그대로 — 갤럽 발이 4.7 cm 미끄러졌다)
        g["drop"] = max(g["drop"], need / hip)
    spans = {}
    for leg, L in LG.legs.items():
        # 발 볼을 앞뒤로 옮겨 발목(발 볼 − 쉰 방향 발 뼈)이 엉덩이에서 (위 + 아랫다리) × 0.95 안에 드는 범위를 바로 잰다 —
        # 예전 식((위 + 아랫다리 + 발) 길이로 원)은 발이 누운 발바닥 보행에서 닿는 범위를 부풀려 디딤 처음 · 끝에 뒤꿈치가 들려 땅을 팠다(4 판)
        hip_d = L["hip0"] - Vector((0, 0, g["drop"] * hip))
        reach = (L["l1"] + L["l2"]) * (0.9 if L.get("plantigrade") else 0.95)  # 발바닥 보행은 어깨뼈 · 척추가 움직일 몫을 더 남김(디딤 처음에 앞발이 닿지 않아 뒤꿈치가 41° 들렸다)
        fb = "F" if L["front"] else "B"
        if fb in g.get("reach_leg", {}):
            # 종별 닿음 한도(고양이 걷기 — 젬냥 12-02 2 차): 앞다리 디딤은 곧은 기둥이라 0.95 까지 굽히면 몸을 낮춰야만 보폭이 나왔다(웅크린 걷기)
            reach = (L["l1"] + L["l2"]) * g["reach_leg"][fb]
        if fb in g.get("hip_dz", {}):
            hip_d = hip_d + Vector((0, 0, g["hip_dz"][fb] * hip))  # 그 다리 관절 높이를 따로(어깨만 조금 낮춤 등 — 엉덩이 높이 비)
        ok = [x for x in (i * 0.005 * hip for i in range(-400, 401))
              if (L["toe0"] + fwd * x - L["foot_dir0"] * L["lf"] - hip_d).length <= reach]
        new = (min(ok), max(ok)) if ok else (-0.05 * hip, 0.05 * hip)
        if fb in g.get("span_extra", {}):
            # 어깨뼈 미끄러짐 몫(고양이 앞다리 — 디딤 처음 · 끝에 어깨 관절이 앞 · 뒤로 감): 닿는 범위를 앞뒤로 그만큼(엉덩이 높이 비) 넓힘.
            # 바로 잰 범위로 계산하고(아래 예전 식은 쓰지 않음) 실제 닿음은 동작 스크립트가 어깨뼈를 돌려 맞춘다
            ex = g["span_extra"][fb] * hip
            spans[leg] = (new[0] - ex, new[1] + ex)
            continue
        # 예전 식(다리 + 발 길이 원)과 겹치는 범위만 — 예전 범위를 넘지 않게(넘으면 검은 개 갤럽 디딤 처음에 발이 4.7 cm 미끄러졌다)
        rmax = (L["l1"] + L["l2"]) * 0.97 + L["lf"]
        dz = (L["hip0"].z - g["drop"] * hip) - L["toe0"].z
        R = math.sqrt(max(rmax * rmax - dz * dz, 0.0)) * 0.95
        b0 = (L["toe0"] - L["hip0"]).dot(fwd)
        flat = L.get("column", False) or L.get("plantigrade", False)  # 기둥 다리 · --foot plant 몸만
        if flat:  # 누운 발(발바닥 보행) · 기둥 다리만 바로 잰 범위로 좁힌다
            lo, hi = max(new[0], -R - b0), min(new[1], R - b0)
            spans[leg] = (lo, hi) if hi > lo else new
        else:  # 선 발(발가락 · 굽 보행)은 예전 식 그대로 — 바로 재면 검은 개 갤럽이 닿는 폭 41 → 31 cm 로 줄어 땅 속도가 686 이 됐다
            spans[leg] = (-R - b0, R - b0)
    width = min(hi - lo for lo, hi in spans.values())
    if g.get("beta_leg"):  # 다리마다 디딤 비율이 다르면 가장 긴 디딤(앞다리)이 닿는 폭 안에 들게 평균 디딤 거리를 줄여 잰다
        width *= g["beta"] / max(g["beta_leg"].values())
    natural = g.get("natural", False) if natural is None else natural
    v_ask, nat_note = v, ""
    if frames is None and natural:
        # 자연 걸음(5 판): 디딤 거리 = β · 자연 보폭(닿는 폭까지). 닿는 폭이 모자라 주기가 자연 주기의 NATURAL_K 보다 짧아지면
        # 발을 빨리 놀리는 종종걸음이 된다(대롱여우 · 라이쥬 걷기 6 프레임 = 0.25 s) → 속도를 줄여 주기를 늘인다(로그에 알림)
        for _ in range(200):
            lam, fr = natural_stride(v, hip)
            stance = min(g["beta"] * lam, width, g["stride"] * hip)  # 바라는 디딤(stride × 엉덩이 높이)을 넘지 않게 — 넘으면 사슴 걷기 디딤 90 cm 에 다리 늘음 2.35
            if stance / (v * g["beta"]) >= NATURAL_K * lam / v - 1e-6:
                break
            v *= 0.97
        frames = max(MIN_FRAMES, int(round(stance / (v * g["beta"]) * fps)))
        v = stance / (g["beta"] * frames / fps)
        lam, fr = natural_stride(v, hip)
        nat_note = f"자연 보폭 {lam * 100:.0f} cm · Fr {fr:.2f} · 자연 주기 {lam / v:.2f} s"
        if v < v_ask * 0.97:
            nat_note += f" — 닿는 폭 {width * 100:.0f} cm 로는 {v_ask * 100:.0f} cm/s 를 자연 주기로 못 걸어 {v * 100:.0f} cm/s 로 줄임"
        if fr > 0.5:
            nat_note += f" — Fr {fr:.2f} > 0.5 는 트롯 속도(이 몸은 이 속도에서 걷지 않는다)"
    if frames is None:
        stance = min(g["stride"] * hip, width)
        # 빠르면 주기가 MIN_FRAMES 아래로 짧아진다 → 디딤 비율을 beta_min 까지 줄여 주기를 늘린다(보폭은 그대로)
        need = stance / (v * MIN_FRAMES / fps)
        if need < g["beta"]:
            g["beta"] = max(g["beta_min"], need)
        frames = max(MIN_FRAMES, int(math.floor(stance / (v * g["beta"]) * fps)))  # 내림 — 올리면 보폭이 닿는 폭을 넘어 속도를 줄여야 했다
    stance = v * g["beta"] * frames / fps
    if stance > width:  # 정한 프레임 수로는 닿지 않음 → 속도를 줄인다
        stance = width
        v = stance / (g["beta"] * frames / fps)
    center = {}
    for leg, (lo, hi) in spans.items():
        center[leg] = min(max(0.0, lo + stance / 2), hi - stance / 2) if hi - lo >= stance else (lo + hi) / 2  # 예전 식과 같은 뜻(쉰 자리 기준)
        if front_fwd and LG.legs[leg]["front"] and hi - lo >= stance:
            # 앞다리 디딤을 앞(+) · 뒤(-)로 — 앞다리를 크게 뻗는 달리기는 가슴 이음 가죽이 늘었다(라이쥬 달리기 2.12 ~ 2.32)
            center[leg] = min(max(center[leg] + front_fwd * stance, lo + stance / 2), hi - stance / 2)
        if hind_fwd and not LG.legs[leg]["front"] and hi - lo >= stance:
            # 뒷다리 디딤을 앞으로(디딤 거리 × hind_fwd) — 같은 보폭 · 속도에서 허벅지가 뒤로 덜 뻗는다(빠른 걸음 엉덩이 가죽 늘음 — 2026-12-02 3 판)
            center[leg] = min(center[leg] + hind_fwd * stance, hi - stance / 2)
    if frames <= 12:  # 짧은 주기(작은 몸 — 대롱여우 9 ~ 12 프레임)는 다리마다 위상을 프레임에 맞춘다 — 왼 · 오른 같은 쪽 위상이 반올림으로 0.33 · 0.44 로 갈렸다
        ph0 = g["phase"]
        snap = {k: round(v_ * frames) / frames for k, v_ in ph0.items()}
        for lk, rk in (("BL", "BR"), ("FL", "FR")):  # 오른쪽 = 왼쪽 + 같은 프레임 수(홀수 프레임에서 0.5 반올림이 한쪽만 밀지 않게)
            if lk in ph0 and rk in ph0:
                snap[rk] = (snap[lk] + round(((ph0[rk] - ph0[lk]) % 1.0) * frames) / frames) % 1.0
        g["phase"] = snap
    g.update(v=v, stance=stance, frames=frames, center=center, width=width, want=g["stride"] * hip, v_ask=v_ask, natural_note=nat_note)
    return g


def gait_targets(LG, g, t, hip, height):
    """걸음 g 의 시각 t(0 ~ 1)에서 다리마다 (발 볼 목표, 발 각, 발가락 각, 휘두름?, 들어 올린 높이)."""
    fwd = Vector((0, -1, 0))
    out = {}
    for leg, L in LG.legs.items():
        p = (t - g["phase"][leg]) % 1.0
        b_ = g.get("beta_leg", {}).get(leg, g["beta"])  # 다리마다 디딤 비율(고양이 걷기 — 앞이 뒤보다 오래 디딤)
        st_ = g["stance"] * b_ / g["beta"]  # 같은 땅 속도로 디딤 시간이 길면 디딤 거리도 김
        lift_ = g.get("lift_leg", {}).get("F" if L["front"] else "B", g["lift"])
        if p < b_:
            s = p / b_
            x, z, fp, tp, sw = st_ / 2 - st_ * s, 0.0, 0.0, 0.0, False
        else:
            s = (p - b_) / (1 - b_)
            x = -st_ / 2 + st_ * smoothstep(s)
            ext = g.get("swing_ext", {}).get("F" if L["front"] else "B")
            if ext:
                # 휘두름 뻗기(고양이 갤럽 — 펼친 공중에서 뒷다리는 뗀 자리 너머 뒤로, 앞다리는 디딜 자리 너머 앞으로 쭉 뻗음): 휘두름 처음 · 끝에
                # 엉덩이 높이 × (뒤, 앞) 만큼 더 — 공중이라 닿지 않으면 다리가 곧게 그쪽을 향한다
                x += hip * (-ext[0] * math.exp(-((s - 0.18) / 0.16) ** 2) + ext[1] * math.exp(-((s - 0.78) / 0.16) ** 2))
            z = max(lift_ * hip, g.get("lift_min", 0.07) * height) * math.sin(math.pi * s) ** 0.6  # 빨리 떼고 늦게 내림 · 작은 몸도 넉넉히
            fold = math.sin(math.pi * min(1.0, s * 1.3))
            sf = g.get("swing_fold_leg", {}).get("F" if L["front"] else "B", g.get("swing_fold", 1.0))  # 앞 · 뒤 따로(고양이 앞발목 ≥ 90° — 젬냥)
            fp = (45.0 if L["front"] else 30.0) * fold * sf  # 앞발목 굽힘(발이 뒤로 접힘) · 뒷발도 끌리듯 뒤로
            tp = 25.0 * fold * sf
            if L.get("plantigrade"):  # 발바닥 보행(거북 · 곰 · 아팡크)은 발을 거의 접지 않고 들어 옮긴다 — 다 접으면 땅 가까운 손목이 4 배 늘었다(4 판)
                fp, tp = 0.3 * fp, 0.3 * tp
            sw = True
        side_x = 0.0
        fb = "F" if L["front"] else "B"
        if fb in g.get("mid_x", {}):
            # 발 줄(고양이 — 앞발을 가슴 가운데 선 위에 거의 한 줄로, 좌우 간격 0.10 ~ 0.15 다리): 발 볼 옆 자리를 몸 가운데에서 mid_x × 엉덩이 높이로
            sg = 1.0 if L["toe0"].x >= 0 else -1.0
            side_x = sg * g["mid_x"][fb] * hip - L["toe0"].x
            if sw:  # 휘두르는 발은 디딘 발을 비켜 바깥으로 둥글게(swing_out × 엉덩이 높이) — 한 줄 디딤에서 두 발이 겹치지 않게
                side_x += sg * g.get("swing_out", {}).get(fb, 0.0) * hip * math.sin(math.pi * s)
        out[leg] = (L["toe0"] + fwd * (x + g["center"][leg]) + Vector((side_x, 0, z)), fp, tp, sw, z)
    return out


def plant_clear(LG, leg, target, fp, tp, z, mesh, footv, low0):
    """휘두르는 발: 발 메시(발바닥 털 · 발톱 포함) 가장 낮은 점이 들어 올린 높이 z 의 0.7 배는 뜨게 목표를 올린다."""
    LG.plant(leg, target, foot_pitch=fp, toe_pitch=tp)
    for _ in range(2):
        low = float(mesh_points(mesh, footv)[:, 2].min()) - low0
        need = 0.7 * z - low
        if need <= 1e-4:
            break
        target = target + Vector((0, 0, need))
        LG.reset(LG.legs[leg]["chain"])
        LG.plant(leg, target, foot_pitch=fp, toe_pitch=tp)


def foot_vertices(mesh, LG):
    """다리마다 발(발허리 · 발가락 무게 > 0.5) 정점과 쉰 자세 가장 낮은 높이."""
    gi = {g.index: g.name for g in mesh.vertex_groups}
    rest = mesh_points(mesh)
    fv, low0 = {}, {}
    for leg, L in LG.legs.items():
        pc = set(L["chain"][L["foot"]:])
        idx = [v.index for v in mesh.data.vertices if sum(e.weight for e in v.groups if gi.get(e.group) in pc) > 0.5]
        fv[leg] = np.array(idx, np.int64)
        low0[leg] = float(rest[fv[leg], 2].min()) if idx else float(rest[:, 2].min())
    return fv, low0


# ── 메시 땅 맞춤 ─────────────────────────────────────────────────────
def mesh_points(mesh, idx=None):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = mesh.evaluated_get(dg)
    m = ev.to_mesh()
    co = np.empty(len(m.vertices) * 3, np.float32)
    m.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    co = co.reshape(-1, 3).astype(np.float64)
    M = np.array(mesh.matrix_world)
    co = co @ M[:3, :3].T + M[:3, 3]
    return co if idx is None else co[idx]


def body_vertices(mesh, exclude_prefixes):
    """땅 맞춤에 쓸 정점: 가장 큰 무게 뼈가 exclude_prefixes(꼬리 · 날개 막 등)로 시작하지 않는 정점."""
    g = {v.index: v.name for v in mesh.vertex_groups}
    keep = []
    for v in mesh.data.vertices:
        best, bw = None, 0.0
        for e in v.groups:
            if e.weight > bw:
                best, bw = g.get(e.group), e.weight
        if best is None or not best.startswith(tuple(exclude_prefixes)):
            keep.append(v.index)
    return np.array(keep, np.int64)


def torso_halfwidth(mesh, LG, band=0.25):
    """쉰 자세 몸통 반폭 — 앞 = 어깨 ↔ 엉덩이 사이 앞 band 몫, 뒤 = 뒤 band 몫 앞뒤 띠에서 몸통 뼈(척추 · 골반 · 뿌리)가 가장 큰 무게인 정점의
    |x − 가운데| 90 백분위. 막 슬롯(이름에 Membrane) · 다리 · 꼬리 · 머리 정점은 뺀다(벌린 다리 메시는 엉덩이 단면 옆을 허벅지가 차지해
    그 높이만 재면 몸통이 5 cm 로 좁게 나온다 — 볼퍼팅어). 땅 동작 발 옆 거리의 기준(볼퍼팅어 다리 모으기 —
    rigging-guide 「볼퍼팅어 비막」 · blender_quadruped_actions.py --stance · rig_check.py --stance-max)."""
    prof = LG.prof
    torso = set(prof["spine"]) | {prof["root"], "spine.004"}
    g = {v.index: v.name for v in mesh.vertex_groups}
    memb = set()
    ms = [i for i, s in enumerate(mesh.material_slots) if s.material and "membrane" in s.material.name.lower()]
    if ms:
        for p in mesh.data.polygons:
            if p.material_index in ms:
                memb.update(p.vertices)
    rest = mesh_points(mesh)
    keep = np.zeros(len(rest), bool)
    for v in mesh.data.vertices:
        if v.index in memb:
            continue
        best = max(v.groups, key=lambda e: e.weight, default=None)
        keep[v.index] = best is not None and g.get(best.group) in torso
    yf = float(np.mean([L["hip0"].y for L in LG.legs.values() if L["front"]] or [0.0]))
    yb = float(np.mean([L["hip0"].y for L in LG.legs.values() if not L["front"]] or [0.0]))
    out = {}
    for key, front in (("front", True), ("hind", False)):
        Ls = [L for L in LG.legs.values() if L["front"] == front]
        if not Ls:
            continue
        y0, y1 = (yf, yf + band * (yb - yf)) if front else (yb - band * (yb - yf), yb)
        cx = float(np.mean([L["hip0"].x for L in Ls]))
        sel = keep & (rest[:, 1] >= min(y0, y1)) & (rest[:, 1] <= max(y0, y1))
        out[key] = float(np.percentile(np.abs(rest[sel, 0] - cx), 90)) if sel.sum() > 10 else float(np.mean([abs(L["hip0"].x - cx) for L in Ls]))
    return out


def gather_stance(LG, mesh, k):
    """땅 동작 발 옆 자리 모음(볼퍼팅어 — 쉼 메시는 막을 펴려고 다리를 옆으로 벌렸지만 시트는 발이 몸 옆선 바로 밑):
    발 볼 디딤 자리(L["toe0"])의 x 를 몸통 반폭(torso_halfwidth)의 k 배 안으로 당기고, 다리 판을 통째로 엉덩이 · 어깨에서 안으로
    돌린다(앞뒤 축) — 발 볼만 옮기면 발 · 발가락 쉼 방향이 바깥을 그대로 가리켜 뒷발목이 옆으로 꺾였다(rig_check 반대 꺾임 +137 ~ +179°,
    12-03 시험). 발 · 허벅지 · 무릎 꼭지 · 발 뼈 위 방향을 같은 돌림으로, 발가락은 땅에 누운 기울기(쉼 z)를 지킨다.
    L["gather_deg"] 에 돌린 각(바깥 + → 안, 도)을 둔다. 로그 줄들을 돌려준다.
    여러 번 불러도 된다(동작마다 k 가 다를 때 — stance_spec): 처음 부를 때 쉼 자리를 L["_stance0"] 에 두고, 그 뒤엔 늘 그 쉼 자리에서
    다시 모은다(k ≤ 0 = 쉼 자리로 되돌림만)."""
    keys = ("toe0", "foot_dir0", "thigh_dir0", "apex0", "toe_dirs0", "extra_dirs0", "up0")
    for L in LG.legs.values():
        if "_stance0" not in L:
            L["_stance0"] = {key: _stance_copy(L.get(key)) for key in keys}
        else:
            for key, v in L["_stance0"].items():
                L[key] = _stance_copy(v)
        L.pop("flat_up", None)
        L["gather_deg"] = 0.0
    if k <= 0:
        return []
    # 반폭은 처음 한 번(쉼 자세)만 잰다 — 동작마다 다시 재면 앞 동작이 남긴 자세의 메시로 재져 동작마다 7.2 ~ 7.5 cm 로 흔들렸다
    hw = getattr(LG, "_stance_hw", None) or torso_halfwidth(mesh, LG)
    LG._stance_hw = hw
    out = []
    for n, L in LG.legs.items():
        pair = [M for M in LG.legs.values() if M["front"] == L["front"]]
        cx = float(np.mean([M["hip0"].x for M in pair]))
        d = L["toe0"].x - cx
        lim = k * hw["front" if L["front"] else "hind"]
        L["gather_deg"] = 0.0
        c = L["chain"]
        if abs(d) <= lim:
            continue
        v0 = L["toe0"] - L["hip0"]
        L["toe0"].x = cx + math.copysign(lim, d)
        v1 = L["toe0"] - L["hip0"]
        q = Vector((v0.x, 0, v0.z)).normalized().rotation_difference(Vector((v1.x, 0, v1.z)).normalized())
        for key in ("foot_dir0", "thigh_dir0", "apex0"):
            if L.get(key) is not None:
                L[key] = q @ L[key]
        for key in ("toe_dirs0", "extra_dirs0"):
            L[key] = [Vector(((q @ u).x, (q @ u).y, 0)).normalized() * math.sqrt(max(0.0, 1 - u.z * u.z)) + Vector((0, 0, u.z)) for u in L.get(key, [])]
        L["flat_up"] = {b: u.copy() for b, u in L["up0"].items() if b in c[L["toe"]:]}
        L["up0"] = {b: q @ u for b, u in L["up0"].items()}
        L["gather_deg"] = math.degrees(q.angle)
        out.append(f"발 옆 자리 {n}: |x| {abs(d) * 100:.1f} → {lim * 100:.1f} cm(몸통 반폭 {hw['front' if L['front'] else 'hind'] * 100:.1f} cm × {k}) · 다리 판 {L['gather_deg']:.0f}° 안으로")
    return out


def _stance_copy(v):
    if v is None:
        return None
    if isinstance(v, dict):
        return {a: b.copy() for a, b in v.items()}
    if isinstance(v, list):
        return [u.copy() for u in v]
    return v.copy()


def stance_spec(text):
    """--stance 값 읽기: "1.0"(모든 땅 동작) · "idle=1.0,walk=1.1,run=1.2"(동작마다) · "1.0,run=1.2"(기본 + 덮어쓰기).
    돌려줌: 동작 이름 → k 를 주는 함수(없으면 기본, 기본 없으면 0 = 끔)."""
    base, per = 0.0, {}
    for part in [p.strip() for p in str(text).split(",") if p.strip()]:
        if "=" in part:
            a, v = part.split("=", 1)
            per[a.strip()] = float(v)
        else:
            base = float(part)
    return lambda action: per.get(action, base)


def smoothstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)

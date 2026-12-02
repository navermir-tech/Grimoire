# 속성 볼트 틀(Q298 「볼트 전체」, 2026-12-02) — 볼트 여덟을 색을 가려도 모양 · 움직임으로 갈리게.
# 이 파일이 정본이다: 부품(몸통 · 꼬리 · 터짐 조각)을 함수로 두고, ELEMENTS 표에서 속성마다 부품을 고른다.
# 실행하면 사양 art/fx/specs/spell/bolt_elements.json 을 쓴다 → make_spell_fx.py(GRIM_FX_SPEC=bolt_elements)가 Niagara 로 조립한다.
#
#   python Scripts/MagicFX/bolt_elements.py            # 사양 쓰기 + 입자 어림 표
#   python Scripts/MagicFX/bolt_elements.py --only Fire,Wind
#
# 새 속성 볼트를 채울 때: ELEMENTS 에 한 줄(색은 연출 묶음이 넣는다 — 여기 색은 미리 보기용) + make_magicfx_assets.py 의 bolt_set 한 줄.
# 머티리얼은 MI_BoltEl_*(make_bolt_element_materials.py — 노출 되돌림): 가산 El_Streak · Wisp · Spark · Ring · Flare · Burst,
# 반투명 El_Smoke · Chunk · Drop(배경보다 어둡게 — 어둠 연기 · 흙먼지 · 돌 조각 · 물방울).
#
# 벡터 VM 에 smoothstep · step 이 없다 → saturate((x - a) / 폭). HLSL 에 난수가 없다 → 수명 난수를 0~1 로 편 {U}(spell_fx_spec 「defs」), 결이 다른 값은 frac({U} × 소수).
# 몸통 칸은 투사체에 붙어 함께 난다(월드 공간). 제자리에 남는 입자는 한 프레임 동안 지난 길에 흩어 낸다({SPREAD}) —
# 60 fps 에서 45 m/s 볼트는 한 프레임에 75 cm 를 가서, 흩지 않으면 점선이 된다.
import argparse
import sys
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "art", "fx", "specs", "spell", "bolt_elements.json")
FOLDER = "/Game/Grimoire/MagicFX/Bolt/Elements"

D = "normalize(Engine.Owner.Velocity + float3(0.001, 0.0, 0.0))"          # 나는 방향(몸통 칸)
F = "normalize(Particles.SpriteFacing + float3(0.0001, 0.0, 0.0))"          # 태어날 때 적어 둔 나는 방향
A_OF = "normalize(cross({F}, float3(0.0, 0.0, 1.0)) + float3(0.0, 0.0001, 0.0))"
B_OF = "cross({F}, {A})"
SPREAD = "Engine.Owner.Position - Engine.Owner.Velocity * Engine.DeltaTime * frac({U} * 7.31)"
BASE_DEFS = {"D": D, "F": F, "A": A_OF, "B": B_OF}

# 낮 가독성 기준값(cm) — 1 서클 볼트(4 판, 메인 검토: 1 서클 불덩이가 캐릭터 몸통만 하면 위 서클이 남지 않는다).
# 1080p · 3 인칭(팔 2.7 m · 시야 85°)에서 카메라로부터 D m 는 1 m ≈ 1047 / D 픽셀 — 10 m 앞(카메라 12.7 m) 불덩이 55 cm ≈ 45 px.
# 작아진 크기의 낮 대비는 밝은 심 + 짙은 테 + 꼬리 길이로 맞춘다. 재는 법 Scripts/MagicFX/fx_daytest.py.
DAY = {
    "fire_head": 55.0,       # 불덩이 폭(혜성 머리 — 길이는 1.5 배, 검붉은 테) · 안쪽 주황 0.8 · 노랑(가산) 0.5 · 흰 심 0.25
    "fire_tongue_w": 24.0,   # 불꽃 혀 폭(길이는 2.4 배)
    "fire_burst": 145.0,     # 불 터짐 불덩이 · 연기 크기
    "burst_r": 80.0,         # 터짐 반지름 — 바람 바람결 고리도 불과 같게
    "wind_edge_w": 18.0,     # 바람 나선 짙은 테 폭
    "wind_ring": 40.0,       # 바람 고리 처음 지름
    "wind_core_w": 18.0,     # 바람 몸통 흰 심 폭(짙은 껍질은 2.2 배)
    "wind_lens": 90.0,       # 바람 굴절 렌즈 지름(몸통)
}

# 서클 사다리(제안, 4 판): 서클이 하나 오를 때 약 1.25 배. 볼트 머리 지름 · 터짐 반지름(cm). 9 · 10 서클은 지역 마법이라 볼트가 아니다.
# 지금 만든 볼트는 모두 1 서클(플라미스 · 파크툼 여섯), 이그니스(2 서클)는 플라미스 묶음을 같이 쓴다 — 서클별로 키우는 것은
# 다음(연출 묶음이 서클 배율을 User 변수로 넘기는 길, magic-fx-authoring 「다음에 채울 것」).
CIRCLE_LADDER = {1: (55, 80), 2: (70, 100), 3: (90, 125), 4: (110, 150), 5: (135, 180), 6: (160, 210), 7: (190, 245), 8: (220, 280)}


def u_def(lifetime):
    lo, hi = lifetime
    return "saturate((Particles.Lifetime - %s) / %s)" % (lo, max(hi - lo, 1e-4))


SCALE = "Engine.Owner.Scale.x"   # 서클 사다리(Q298): 큐 · 투사체가 (연출 묶음 배율 × 서클 배율)을 컴포넌트 배율로 넘긴다


def scaled(entries, kind):
    """크기는 늘, 터짐 · 시전(burst · still)의 속도와 「Engine.Owner.Position + 오프셋」 자리는 오프셋만 서클 배율로 곱한다.
    몸통(stream)의 길 위 자리 · 속도는 그대로 — 볼트 길은 서클과 상관없다."""
    out = []
    for attr, typ, expr in entries:
        if attr == "Particles.SpriteSize":
            expr = "(%s) * %s" % (expr, SCALE)
        elif kind in ("burst", "still") and attr == "Particles.Velocity":
            expr = "(%s) * %s" % (expr, SCALE)
        elif kind in ("burst", "still") and attr == "Particles.Position" and expr.startswith("Engine.Owner.Position + "):
            expr = "Engine.Owner.Position + (%s) * %s" % (expr[len("Engine.Owner.Position + "):], SCALE)
        out.append([attr, typ, expr])
    return out


def em(name, kind, mi, lifetime, **kw):
    """사양 이미터 하나(spell_fx_spec 형식). kw: aligned · rate · count · size · disable · set · spawn · update · renderer."""
    e = {"name": name, "kind": kind, "mi": mi, "lifetime": list(lifetime)}
    e.update({k: v for k, v in kw.items() if v is not None})
    for stage in ("spawn", "update"):
        if e.get(stage):
            e[stage] = scaled(e[stage], kind)
    defs = dict(BASE_DEFS)
    defs["U"] = u_def(lifetime)
    e["defs"] = defs
    return e


# 몸통 칸 공통: 모양 모듈을 끄고(자리 = 투사체), 중력 · 끌림은 부품이 정한다.
QUIET = [["spawn", "ShapeLocation"], ["update", "ScaleColor"], ["update", "GravityForce"], ["update", "Drag"]]
QUIET_KEEP_FORCES = [["spawn", "ShapeLocation"], ["update", "ScaleColor"]]


def col(k, alpha, add=None):
    rgb = "User.Color.rgb * %s" % k if add is None else "User.Color.rgb * %s + float3(%s, %s, %s)" % (k, add, add, add)
    return ["Particles.Color", "color", "float4(%s, %s)" % (rgb, alpha)]


# ================================================================ 몸통 · 꼬리 부품

def glow_sort(mi):
    return {"SortMode": "ViewDepth"} if mi.startswith("El_Glow") else None


def needle(width, length, rate=90.0, k=1.0, name="Core", mi="El_Streak"):
    """바늘 빛줄기 몸통 — 투사체와 함께 나는 속도 정렬 줄. 가산(El_Streak)은 흰 심, 반투명(El_GlowStreak)은 속성색 껍질."""
    return em(name, "stream", mi, (0.04, 0.055), aligned=True, rate=rate, disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"],
                     ["Particles.SpriteSize", "vec2", "float2(%s, %s)" % (width, length)]],
              update=[col(k, "1.0 - Particles.NormalizedAge")], renderer=glow_sort(mi))


def orb(size, rate=90.0, k=1.0, mi="El_Flare", alpha="1.0", name="Head"):
    """둥근 머리(투사체와 함께) — 불덩이 · 물구슬 · 빛 알."""
    return em(name, "stream", mi, (0.03, 0.04), rate=rate, size=[size, size], disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"]],
              # 크기를 직접 — 계속 뿜는 템플릿(Fountain)의 크기 줄임(ScaleSpriteSize)이 수명 동안 작게 만들어 머리가 작아 보였다
              update=[["Particles.SpriteSize", "vec2", "float2(%s, %s)" % (size, size)], col(k, alpha)], renderer=glow_sort(mi))


def feather(width, length, speed=0.75, rate=110.0, life=(0.12, 0.2), k=0.9, alpha_pow=2.0, name="Tail"):
    """깃털 꼬리 — 볼트보다 조금 느려 뒤로 늘어지는 옅은 띠."""
    return em(name, "stream", "El_Wisp", life, aligned=True, rate=rate, disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity * %s" % speed]],
              update=[["Particles.SpriteSize", "vec2", "float2(%s, %s) * (1.0 - 0.5 * Particles.NormalizedAge)" % (width, length)],
                      col(k, "pow(1.0 - Particles.NormalizedAge, %s)" % alpha_pow)])


def flame_tongues():
    """불: 뒤로 늘어지며 위로 솟는 불꽃 혀(주황 → 붉게)."""
    life = (0.14, 0.3)
    return em("Tongues", "stream", "El_Glow", life, aligned=True, rate=240.0, renderer=glow_sort("El_Glow"), disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Position", "position", SPREAD],
                     ["Particles.Velocity", "vec3", "Engine.Owner.Velocity * 0.18 + float3(0.0, 0.0, 160.0 + 140.0 * {U})"]],
              update=[["Particles.SpriteSize", "vec2", "float2(16.0 + 18.0 * Particles.NormalizedAge, 38.0 + 34.0 * Particles.NormalizedAge)"],
                      ["Particles.Color", "color", "float4(lerp(User.Color.rgb * 1.2 + float3(0.25, 0.12, 0.0), User.Color.rgb * float3(0.8, 0.3, 0.2), Particles.NormalizedAge), pow(1.0 - Particles.NormalizedAge, 1.4))"]])


def embers(rate=120.0, rise=260.0, name="Embers"):
    """위로 오르며 깜박이는 불티."""
    life = (0.3, 0.7)
    return em(name, "stream", "El_Spark", life, aligned=True, rate=rate, size=[2.5, 5.0], disable=QUIET_KEEP_FORCES,
              set=[["spawn", "AddVelocity", "Cone Angle", {"float": 180.0}],
                   ["update", "GravityForce", "Gravity", {"vec3": [0.0, 0.0, rise]}],
                   ["update", "Drag", "Drag", {"float": 2.5}]],
              spawn=[["Particles.Position", "position", SPREAD],
                     ["Particles.Velocity", "vec3", "Particles.Velocity * 0.35 + Engine.Owner.Velocity * 0.05"],
                     ["Particles.SpriteSize", "vec2", "Particles.SpriteSize * float2(0.5, 2.4)"]],
              update=[col(1.6, "(1.0 - Particles.NormalizedAge) * (0.55 + 0.45 * sin(Particles.Age * 55.0 + {U} * 20.0))", "0.15")])


def droplets():
    """물: 뒤로 떨어지는 물방울(반투명 — 밝은 방에서도 읽힌다)."""
    life = (0.4, 0.75)
    return em("Drops", "stream", "El_Drop", life, aligned=True, rate=300.0, size=[8.0, 13.0], disable=QUIET_KEEP_FORCES,
              set=[["spawn", "AddVelocity", "Cone Angle", {"float": 180.0}],
                   ["update", "GravityForce", "Gravity", {"vec3": [0.0, 0.0, -1100.0]}],
                   ["update", "Drag", "Drag", {"float": 1.2}]],
              spawn=[["Particles.Position", "position", SPREAD],
                     ["Particles.Velocity", "vec3", "Particles.Velocity * 0.15 + Engine.Owner.Velocity * 0.04 + float3(0.0, 0.0, 60.0)"],
                     ["Particles.SpriteSize", "vec2", "Particles.SpriteSize * float2(0.75, 1.7)"]],
              update=[col(1.5, "0.9 * (1.0 - Particles.NormalizedAge * Particles.NormalizedAge)", "0.12")],
              renderer={"SortMode": "ViewDepth"})


def wake_ring():
    """물: 구슬 뒤에 남는 작은 물결 고리(나는 방향에 수직) — 몇 개만."""
    life = (0.22, 0.3)
    return em("Wake", "stream", "El_Ring", life, rate=30.0, size=[1.0, 1.0], disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Position", "position", SPREAD], ["Particles.Velocity", "vec3", "float3(0.0, 0.0, 0.0)"],
                     ["Particles.SpriteFacing", "vec3", D]],
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (22.0 + 40.0 * Particles.NormalizedAge)"],
                      col(1.2, "0.7 * (1.0 - Particles.NormalizedAge)")],
              renderer={"FacingMode": "CustomFacingVector"})


def rock_body():
    """땅: 구르며 나는 돌덩이(반투명 어두운 흙빛, 빙글 돈다)."""
    life = (0.03, 0.04)
    return em("Rock", "stream", "El_Chunk", life, rate=110.0, size=[30.0, 30.0], disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"]],
              update=[["Particles.SpriteRotation", "float", "Engine.Time * 1400.0"], col(0.9, "1.0")],
              renderer={"SortMode": "ViewDepth"})


def grit_chunks():
    """땅: 떨어져 나가는 돌 조각(무겁게 떨어지며 돈다)."""
    life = (0.4, 0.8)
    return em("Chunks", "stream", "El_Chunk", life, rate=150.0, size=[5.0, 11.0], disable=QUIET_KEEP_FORCES,
              set=[["spawn", "AddVelocity", "Cone Angle", {"float": 180.0}],
                   ["update", "GravityForce", "Gravity", {"vec3": [0.0, 0.0, -1500.0]}],
                   ["update", "Drag", "Drag", {"float": 1.0}]],
              spawn=[["Particles.Position", "position", SPREAD],
                     ["Particles.Velocity", "vec3", "Particles.Velocity * 0.3 + Engine.Owner.Velocity * 0.05 + float3(0.0, 0.0, 120.0)"]],
              update=[["Particles.SpriteRotation", "float", "Particles.Age * (900.0 * {U} - 450.0)"],
                      col(0.75, "1.0 - pow(Particles.NormalizedAge, 3.0)")],
              renderer={"SortMode": "ViewDepth"})


def dust_trail(k=0.9, alpha=0.4, rate=80.0, name="Dust"):
    """땅: 볼트 길에 남는 흙먼지(반투명)."""
    life = (0.5, 0.9)
    return em(name, "stream", "El_Smoke", life, rate=rate, disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Position", "position", SPREAD],
                     ["Particles.Velocity", "vec3", "Engine.Owner.Velocity * 0.04 + float3(0.0, 0.0, -15.0)"]],
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (18.0 + 42.0 * Particles.NormalizedAge)"],
                      col(k, "%s * (1.0 - Particles.NormalizedAge)" % alpha)],
              renderer={"SortMode": "ViewDepth"})


def wind_swirl(name, phase, radius=30.0, pitch=120.0):
    """바람: 볼트 길을 감아 도는 나선 바람결(심이 없다). 나선 각도는 시간이 아니라 길 위 자리로 정한다 —
    θ = (태어난 자리 · 나는 방향) × 2π / pitch. 그래서 한 프레임에 75 cm 를 가는 실제 속도에서도 나선이 끊기지 않는다.
    입자는 거의 제자리에 남아 나선 접선 쪽으로 천천히 흐르고(속도 정렬 → 대시가 나선을 따른다), 반지름이 조금 벌어진다."""
    life = (0.3, 0.5)
    pos = "(%s)" % SPREAD
    th = "(dot(%s, {D}) * %s + %s)" % (pos, 6.28318 / pitch, phase)
    ad = "normalize(cross({D}, float3(0.0, 0.0, 1.0)) + float3(0.0, 0.0001, 0.0))"
    bd = "cross({D}, %s)" % ad
    slope = 6.28318 * radius / pitch
    return em(name, "stream", "El_GlowStreak", life, aligned=True, rate=520.0, renderer=glow_sort("El_Glow"), disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Position", "position", "%s + (%s * cos(%s) + %s * sin(%s)) * %s" % (pos, ad, th, bd, th, radius)],
                     ["Particles.Velocity", "vec3", "((%s * -sin(%s) + %s * cos(%s)) * %s + {D}) * 70.0 + (%s * cos(%s) + %s * sin(%s)) * 25.0"
                      % (ad, th, bd, th, slope, ad, th, bd, th)]],
              update=[["Particles.SpriteSize", "vec2", "float2(12.0, 56.0 + 24.0 * Particles.NormalizedAge)"],
                      col(1.15, "sin(3.14159 * Particles.NormalizedAge)", "0.05")])


def haze_bands():
    """바람: 볼트 길을 따라 길게 늘어진 옅은 띠(Q298 원래 제안)."""
    life = (0.3, 0.5)
    return em("Bands", "stream", "El_Glow", life, renderer=glow_sort("El_Glow"), aligned=True, rate=90.0, disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Position", "position", SPREAD],
                     ["Particles.Velocity", "vec3", "Engine.Owner.Velocity * 0.12"]],
              update=[["Particles.SpriteSize", "vec2", "float2(18.0 + 20.0 * Particles.NormalizedAge, 260.0)"],
                      col(0.8, "0.35 * sin(3.14159 * Particles.NormalizedAge)")])


def dark_smoke(rate=220.0):
    """어둠: 뒤로 풀리는 짙은 연기(반투명 — 배경보다 어둡다)."""
    life = (0.35, 0.7)
    return em("Smoke", "stream", "El_Smoke", life, rate=rate, disable=QUIET_KEEP_FORCES,
              set=[["spawn", "AddVelocity", "Cone Angle", {"float": 180.0}],
                   ["update", "GravityForce", "Gravity", {"vec3": [0.0, 0.0, 40.0]}],
                   ["update", "Drag", "Drag", {"float": 3.0}]],
              spawn=[["Particles.Position", "position", SPREAD],
                     ["Particles.Velocity", "vec3", "Particles.Velocity * 0.12 + Engine.Owner.Velocity * 0.06"]],
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (20.0 + 46.0 * Particles.NormalizedAge)"],
                      ["Particles.SpriteRotation", "float", "{U} * 360.0 + Particles.Age * 90.0"],
                      col(0.22, "0.8 * pow(1.0 - Particles.NormalizedAge, 1.3)")],
              renderer={"SortMode": "ViewDepth"})


def dark_core():
    """어둠: 검은 알 + 보랏빛 테(가산 테 아래 반투명 검은 심)."""
    return em("Void", "stream", "El_Smoke", (0.03, 0.04), rate=110.0, size=[34.0, 34.0], disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"]],
              update=[["Particles.Color", "color", "float4(User.Color.rgb * 0.05, 1.0)"]],
              renderer={"SortMode": "ViewDepth"})


def glints(rate=150.0):
    """빛: 지나간 길에 잠깐 남아 반짝이는 별빛(제자리, 깜박임)."""
    life = (0.25, 0.5)
    return em("Glints", "stream", "El_Flare", life, rate=rate, size=[7.0, 13.0], disable=QUIET_KEEP_FORCES,
              set=[["spawn", "AddVelocity", "Cone Angle", {"float": 180.0}], ["update", "Drag", "Drag", {"float": 6.0}]],
              spawn=[["Particles.Position", "position", SPREAD],
                     ["Particles.Velocity", "vec3", "Particles.Velocity * 0.08"]],
              update=[col(1.5, "(1.0 - Particles.NormalizedAge) * abs(sin(Particles.Age * 38.0 + {U} * 30.0))", "0.35")])


def rune_rings():
    """무속성(파크툼): 길에 줄지어 남는 작은 마법진 고리(나는 방향에 수직)."""
    life = (0.22, 0.32)
    return em("Runes", "stream", "El_Ring", life, rate=45.0, disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Position", "position", SPREAD], ["Particles.Velocity", "vec3", "float3(0.0, 0.0, 0.0)"],
                     ["Particles.SpriteFacing", "vec3", D]],
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (34.0 - 16.0 * Particles.NormalizedAge)"],
                      ["Particles.SpriteRotation", "float", "Particles.Age * 400.0"],
                      col(1.3, "1.0 - Particles.NormalizedAge")],
              renderer={"FacingMode": "CustomFacingVector"})


def motes(rate=60.0, k=1.3, name="Motes"):
    """작은 빛 알갱이(제자리에서 옅게)."""
    life = (0.2, 0.4)
    return em(name, "stream", "El_Spark", life, rate=rate, size=[3.0, 5.0], disable=QUIET_KEEP_FORCES,
              set=[["spawn", "AddVelocity", "Cone Angle", {"float": 180.0}], ["update", "Drag", "Drag", {"float": 4.0}]],
              spawn=[["Particles.Position", "position", SPREAD], ["Particles.Velocity", "vec3", "Particles.Velocity * 0.1"]],
              update=[col(k, "1.0 - Particles.NormalizedAge")])


# ================================================================ 터짐 부품 (시스템 +Z = 맞은 면 법선)

def flash(size, life=0.12, k=1.2, mi="El_Flare", name="Flash"):
    return em(name, "still", mi, (life, life),
              update=[["Particles.SpriteSize", "vec2", "float2(%s, %s) * (1.0 - 0.4 * Particles.NormalizedAge)" % (size, size)],
                      col(k, "(1.0 - Particles.NormalizedAge) * (1.0 - Particles.NormalizedAge)", "0.1")])


def ring_wave(r0, r1, life=0.3, k=1.2, flat=False, delay=0.0, name="Ring"):
    """퍼지는 고리 — flat 이면 맞은 면에 눕는다(법선 = 시스템 Z)."""
    a = "saturate((Particles.NormalizedAge - %s) / %s)" % (delay, 1.0 - delay)
    upd = [["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (%s + %s * sqrt(%s))" % (r0, r1 - r0, a)],
           col(k, "saturate((Particles.NormalizedAge - %s) * 1000.0) * (1.0 - %s)" % (delay, a))]
    spawn = []
    rend = None
    if flat:
        spawn = [["Particles.SpriteFacing", "vec3", "Engine.Owner.SystemZAxis"]]
        rend = {"FacingMode": "CustomFacingVector"}
    return em(name, "still", "El_Ring", (life, life), spawn=spawn or None, update=upd, renderer=rend)


def spark_burst(count, speed=1.3, gravity=-300.0, life=(0.25, 0.55), k=1.5, stretch=3.5, up=0.0, name="Sparks"):
    return em(name, "burst", "El_Spark", life, aligned=True, count=count, size=[3.0, 6.0], disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"]],
              set=[["update", "GravityForce", "Gravity", {"vec3": [0.0, 0.0, gravity]}], ["update", "Drag", "Drag", {"float": 3.0}]],
              spawn=[["Particles.Velocity", "vec3", "Particles.Velocity * %s + float3(0.0, 0.0, %s)" % (speed, up)],
                     ["Particles.SpriteSize", "vec2", "Particles.SpriteSize * float2(0.5, %s)" % stretch]],
              update=[col(k, "1.0 - Particles.NormalizedAge", "0.1")])


def fire_bloom():
    """불: 사방으로 피었다가 위로 말려 오르는 불꽃 혀."""
    life = (0.3, 0.55)
    return em("Bloom", "burst", "El_Glow", life, aligned=True, count=26, renderer=glow_sort("El_Glow"), disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"]],
              set=[["update", "GravityForce", "Gravity", {"vec3": [0.0, 0.0, 380.0]}], ["update", "Drag", "Drag", {"float": 4.5}]],
              spawn=[["Particles.Velocity", "vec3", "Particles.Velocity * 0.9 + Engine.Owner.SystemZAxis * 120.0"]],
              update=[["Particles.SpriteSize", "vec2", "float2(22.0 + 26.0 * Particles.NormalizedAge, 46.0 + 50.0 * Particles.NormalizedAge)"],
                      ["Particles.Color", "color", "float4(lerp(User.Color.rgb * 1.2 + float3(0.25, 0.12, 0.0), User.Color.rgb * float3(0.8, 0.3, 0.2), Particles.NormalizedAge), pow(1.0 - Particles.NormalizedAge, 1.3))"]])


def smoke_puff(count=8, k=0.25, alpha=0.55, rise=70.0, life=(0.8, 1.3), size=(30.0, 90.0), name="Smoke", mi="El_Smoke", add=None):
    return em(name, "burst", mi, life, count=count, disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"], ["update", "GravityForce"]],
              set=[["update", "Drag", "Drag", {"float": 3.0}]],
              spawn=[["Particles.Velocity", "vec3", "Particles.Velocity * 0.35 + float3(0.0, 0.0, %s)" % rise]],
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (%s + %s * Particles.NormalizedAge)" % (size[0], size[1] - size[0])],
                      ["Particles.SpriteRotation", "float", "{U} * 360.0 + Particles.Age * 40.0"],
                      col(k, "%s * saturate((Particles.NormalizedAge - 0.0) / 0.15) * (1.0 - Particles.NormalizedAge)" % alpha, add)],
              renderer={"SortMode": "ViewDepth"})


def splash_crown():
    """물: 맞은 면에서 왕관처럼 튀어 올라 포물선으로 떨어지는 물방울."""
    life = (0.45, 0.8)
    return em("Crown", "burst", "El_Drop", life, aligned=True, count=56, size=[14.0, 24.0], disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"]],
              set=[["update", "GravityForce", "Gravity", {"vec3": [0.0, 0.0, -1300.0]}], ["update", "Drag", "Drag", {"float": 1.0}]],
              spawn=[["Particles.Velocity", "vec3", "normalize(Particles.Velocity + float3(0.001, 0.0, 0.0)) * (160.0 + 120.0 * {U}) + Engine.Owner.SystemZAxis * 140.0 + float3(0.0, 0.0, 280.0)"],
                     ["Particles.SpriteSize", "vec2", "Particles.SpriteSize * float2(0.7, 1.8)"]],
              update=[col(1.5, "0.95 * (1.0 - pow(Particles.NormalizedAge, 2.0))", "0.12")],
              renderer={"SortMode": "ViewDepth"})


def debris():
    """땅: 튀어 올라 무겁게 떨어지는 돌 조각(돈다)."""
    life = (0.6, 1.0)
    return em("Debris", "burst", "El_Chunk", life, count=22, size=[8.0, 16.0], disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"]],
              set=[["update", "GravityForce", "Gravity", {"vec3": [0.0, 0.0, -1600.0]}], ["update", "Drag", "Drag", {"float": 0.8}]],
              spawn=[["Particles.Velocity", "vec3", "Particles.Velocity * 0.9 + Engine.Owner.SystemZAxis * 120.0 + float3(0.0, 0.0, 380.0)"]],
              update=[["Particles.SpriteRotation", "float", "Particles.Age * (1200.0 * {U} - 600.0)"],
                      col(0.8, "1.0 - pow(Particles.NormalizedAge, 4.0)")],
              renderer={"SortMode": "ViewDepth"})


def vortex(name, phase, count=26):
    """바람: 맞은 자리에서 돌며 법선(시전자 쪽)을 따라 원뿔로 퍼져 나가는 소용돌이(속도 정렬 가는 줄).
    시전자 시점에서는 둥근 소용돌이, 옆에서는 벌어지는 나선."""
    life = (0.45, 0.7)
    w = 13.0
    th = "(%s + {U} * 6.28318 + Particles.Age * %s)" % (phase, w)
    r = "(20.0 + 130.0 * Particles.NormalizedAge)"
    ax = "Engine.Owner.SystemXAxis"
    ay = "Engine.Owner.SystemYAxis"
    az = "Engine.Owner.SystemZAxis"
    return em(name, "burst", "El_GlowStreak", life, aligned=True, count=count, renderer=glow_sort("El_Glow"),
              disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"], ["spawn", "ShapeLocation"]],
              update=[["Particles.Position", "position",
                       "Engine.Owner.Position + (%s * cos(%s) + %s * sin(%s)) * %s + %s * (10.0 + 220.0 * Particles.NormalizedAge) + float3(0.0, 0.0, 40.0 * Particles.NormalizedAge)"
                       % (ax, th, ay, th, r, az)],
                      ["Particles.Velocity", "vec3", "(%s * -sin(%s) + %s * cos(%s)) * %s * %s + %s * 200.0" % (ax, th, ay, th, r, w, az)],  # 법선 쪽 속도 200 은 정렬 방향만 기울인다(자리는 위 식이 정한다)
                      ["Particles.SpriteSize", "vec2", "float2(7.0, 56.0)"],
                      col(0.9, "sin(3.14159 * Particles.NormalizedAge)", "0.1")])


def implode(name="Implode", count=28, r=110.0, mi="El_Streak", k=1.3, add="0.05"):
    """어둠: 둘레에서 가운데로 빨려 드는 줄(공 표면에서 태어나 안으로)."""
    life = (0.28, 0.36)
    return em(name, "burst", mi, life, aligned=(mi == "El_Streak"), count=count,
              # 모양(구) 모듈은 켜 둔다 — 터짐 템플릿의 속도는 「점에서 바깥으로」라 자리가 퍼져 있어야 방향이 사방으로 갈린다
              disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"], ["update", "GravityForce"], ["update", "Drag"]],
              spawn=[["Particles.Position", "position", "Engine.Owner.Position + normalize(Particles.Velocity + float3(0.001, 0.0, 0.0)) * %s" % r],
                     ["Particles.Velocity", "vec3", "normalize(Particles.Velocity + float3(0.001, 0.0, 0.0)) * -%s / Particles.Lifetime" % r]],
              update=[["Particles.SpriteSize", "vec2", "float2(6.0, 40.0) * (1.0 - 0.6 * Particles.NormalizedAge)" if mi == "El_Streak"
                       else "float2(1.0, 1.0) * (40.0 - 26.0 * Particles.NormalizedAge)"],
                      col(k, "saturate((Particles.NormalizedAge - 0.0) / 0.25) * (1.0 - 0.6 * Particles.NormalizedAge)", add)],
              renderer=None if mi == "El_Streak" else {"SortMode": "ViewDepth"})


def shrink_ring():
    """어둠: 안으로 오므라드는 고리."""
    life = 0.32
    return em("Shrink", "still", "El_Ring", (life, life),
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (220.0 - 200.0 * Particles.NormalizedAge * Particles.NormalizedAge)"],
                      col(1.2, "0.3 + 0.7 * Particles.NormalizedAge")])


def late_puff():
    """어둠: 빨려 든 뒤 터지는 짙은 연기(늦게 나타난다)."""
    life = (0.7, 1.0)
    return em("Puff", "burst", "El_Smoke", life, count=8, disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"], ["update", "GravityForce"]],
              set=[["update", "Drag", "Drag", {"float": 4.0}]],
              spawn=[["Particles.Velocity", "vec3", "Particles.Velocity * 0.4"]],
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (20.0 + 90.0 * saturate((Particles.NormalizedAge - 0.3) / 0.7))"],
                      ["Particles.SpriteRotation", "float", "{U} * 360.0"],
                      col(0.2, "0.85 * saturate((Particles.NormalizedAge - 0.3) / 0.1) * (1.0 - Particles.NormalizedAge)")],
              renderer={"SortMode": "ViewDepth"})


def rays(size, life=0.18, k=1.3):
    """빛: 방사 빛살."""
    return em("Rays", "still", "El_Burst", (life, life),
              update=[["Particles.SpriteSize", "vec2", "float2(%s, %s) * (0.5 + 0.8 * Particles.NormalizedAge)" % (size, size)],
                      col(k, "1.0 - Particles.NormalizedAge", "0.2")])


def cross_flare(length, rot, life=0.22, name="Cross"):
    """빛: 십자 섬광의 한 팔(가로 · 세로 둘)."""
    return em(name, "still", "El_Streak", (life, life),
              spawn=[["Particles.SpriteRotation", "float", str(rot)]],
              update=[["Particles.SpriteSize", "vec2", "float2(22.0, %s) * (1.0 - 0.5 * Particles.NormalizedAge)" % length],
                      col(1.4, "1.0 - Particles.NormalizedAge", "0.3")])


def sparkle_float(count=24):
    """빛: 천천히 떠도는 반짝임(중력 없음)."""
    life = (0.5, 0.9)
    return em("Sparkle", "burst", "El_Flare", life, count=count, size=[7.0, 12.0], disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"], ["update", "GravityForce"]],
              set=[["update", "Drag", "Drag", {"float": 3.0}]],
              spawn=[["Particles.Velocity", "vec3", "Particles.Velocity * 0.45"]],
              update=[col(1.5, "(1.0 - Particles.NormalizedAge) * abs(sin(Particles.Age * 30.0 + {U} * 30.0))", "0.3")])


def rising_motes(count=12):
    """무속성: 천천히 오르는 빛 알갱이."""
    life = (0.6, 1.0)
    return em("Motes", "burst", "El_Spark", life, count=count, size=[3.0, 5.0], disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"], ["update", "GravityForce"]],
              set=[["update", "Drag", "Drag", {"float": 3.0}]],
              spawn=[["Particles.Velocity", "vec3", "Particles.Velocity * 0.25 + float3(0.0, 0.0, 70.0)"]],
              update=[col(1.4, "1.0 - Particles.NormalizedAge", "0.1")])



# ================================================================ 2 판(메인 검토 2026-12-02) — 불 · 바람 다시, 시전 섬광 부품

def fire_head():
    """불: 겹친 혜성 불꽃 머리 — 온도 층(첫 묶음 손질, 메인 검토 2): 가장 뜨거운 앞이 가장 밝게.
    반투명 혜성 두 겹(검붉은 테 · 주황)은 텍스처의 둥근 머리(V 0.3)를 축(PivotInUVSpace)으로 둬 같은 자리에서 겹치고(테가 앞으로
    삐져나와 앞 끝이 검붉던 것), 가산 노랑 · 흰 심은 머리 폭의 15 % 만큼 앞으로 당긴다. 속도 정렬 혜성은 뒤에서 보면 납작해지니
    카메라를 보는 주황 덩이 한 겹을 더해 뒤(게임 카메라)에서도 밝은 덩이로 보이게(메인 검토 1)."""
    stay = QUIET + [["spawn", "AddVelocity"]]
    follow = [["Particles.Velocity", "vec3", "Engine.Owner.Velocity"]]
    life = (0.03, 0.045)
    hd = DAY["fire_head"]
    jit = "(0.9 + 0.2 * frac({U} * 13.7))"
    ahead = [["Particles.Position", "position", "Engine.Owner.Position + {D} * %s * %s" % (hd * 0.15, SCALE)]] + follow

    def flame(name, k_w, color, alpha):
        return em(name, "stream", "El_GlowFlame", life, aligned=True, rate=150.0, disable=stay, spawn=follow,
                  renderer={"SortMode": "ViewDepth", "PivotInUVSpace": {"x": 0.5, "y": 0.3}},
                  update=[["Particles.SpriteSize", "vec2", "float2(%s, %s) * %s" % (hd * k_w, hd * k_w * 1.5, jit)],
                          ["Particles.Color", "color", "float4(%s, %s)" % (color, alpha)]])

    def blob(name, k_w, color, alpha, mi, spawn):
        return em(name, "stream", mi, life, rate=150.0, size=[1.0, 1.0], disable=stay, spawn=spawn,
                  renderer=glow_sort(mi),
                  update=[["Particles.SpriteSize", "vec2", "float2(%s, %s) * %s" % (hd * k_w, hd * k_w, jit)],
                          ["Particles.Color", "color", "float4(%s, %s)" % (color, alpha)]])
    return [
        flame("Rim", 0.95, "User.Color.rgb * float3(0.62, 0.16, 0.08)", "0.6"),
        flame("Ball", 0.82, "User.Color.rgb * 1.15 + float3(0.12, 0.06, 0.0)", "0.95"),
        blob("Front", 0.75, "User.Color.rgb * 1.25 + float3(0.25, 0.12, 0.0)", "1.0", "El_GlowBlob", follow),
        blob("Yellow", 0.55, "float3(0.75, 0.5, 0.1)", "1.0", "El_Flare", ahead),
        blob("Core", 0.3, "float3(0.7, 0.62, 0.45)", "1.0", "El_Flare", ahead),
    ]


def flame_trail():
    """불: 머리 뒤 불꽃 혀(첫 묶음 손질, 메인 검토 1 — 뒤에서 본 「주황 고깔」): 혜성 불꽃 텍스처로 한 장씩 갈래진 혀,
    수명을 짧게(0.07~0.14초) · 나이 들수록(= 카메라 쪽) 빨리 가늘어지고 옅어지며, 장마다 밝기가 일렁인다.
    거리당 수는 그대로(초당 1,100 — 점선이 안 되게)."""
    life = (0.11, 0.2)   # 2 판: 길이를 되찾는다(0.07~0.14 는 낮 색 차가 전 수준으로) — 가늘어지고 옅어지는 것은 그대로
    return em("Tongues", "stream", "El_GlowFlame", life, aligned=True, rate=1100.0, renderer=glow_sort("El_Glow"), disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Position", "position", SPREAD],
                     ["Particles.Velocity", "vec3", "Engine.Owner.Velocity * 0.1 + float3(0.0, 0.0, 120.0 + 160.0 * {U})"]],
              update=[["Particles.SpriteSize", "vec2", "float2(%s, %s) * (1.0 - 0.75 * Particles.NormalizedAge) * (0.7 + 0.6 * frac({U} * 7.3))" % (DAY["fire_tongue_w"], DAY["fire_tongue_w"] * 2.6)],
                      ["Particles.Color", "color", "float4(lerp(User.Color.rgb * 1.15 + float3(0.12, 0.05, 0.0), User.Color.rgb * float3(0.55, 0.15, 0.1), Particles.NormalizedAge), 0.9 * pow(1.0 - Particles.NormalizedAge, 2.0) * (0.55 + 0.45 * sin(Particles.Age * 70.0 + {U} * 40.0)))"]])


def smoke_tail():
    """불: 지나간 길에 오르는 옅은 회색 연기 꼬리(반투명 — 배경보다 어둡다)."""
    life = (0.5, 0.9)
    return em("SmokeTail", "stream", "El_SmokeBlob", life, rate=170.0, renderer=glow_sort("El_Glow"), disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Position", "position", SPREAD],
                     ["Particles.Velocity", "vec3", "Engine.Owner.Velocity * 0.02 + float3(0.0, 0.0, 70.0 + 40.0 * {U})"]],
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (%s + 70.0 * Particles.NormalizedAge)" % (DAY["fire_head"] * 0.4)],
                      ["Particles.SpriteRotation", "float", "{U} * 360.0 + Particles.Age * 60.0"],
                      ["Particles.Color", "color", "float4(0.05, 0.045, 0.04, 0.55 * saturate(Particles.NormalizedAge / 0.15) * (1.0 - Particles.NormalizedAge))"]])


def fire_impact():
    """불 터짐: 한두 프레임의 큰 섬광(흰 → 노랑) + 주황 불덩이 · 피는 꽃잎 불꽃 + 오르는 불티 + 남는 짙은 연기."""
    return [
        em("Flash", "still", "El_Flare", (0.06, 0.06),
           update=[["Particles.SpriteSize", "vec2", "float2(%s, %s) * (1.0 - 0.3 * Particles.NormalizedAge)" % (DAY["burst_r"] * 1.4, DAY["burst_r"] * 1.4)],
                   ["Particles.Color", "color", "float4(0.9, 0.7, 0.35, 1.0 - Particles.NormalizedAge)"]]),
        em("Fireball", "still", "El_GlowBlob", (0.24, 0.24), renderer=glow_sort("El_Glow"),
           update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (%s + %s * Particles.NormalizedAge)" % (DAY["fire_burst"] * 0.55, DAY["fire_burst"] * 0.45)],
                   ["Particles.Color", "color", "float4(lerp(User.Color.rgb * 1.1 + float3(0.25, 0.12, 0.0), User.Color.rgb * float3(0.6, 0.15, 0.1), Particles.NormalizedAge), 0.95 * (1.0 - Particles.NormalizedAge))"]]),
        em("Bloom", "burst", "El_GlowBlob", (0.3, 0.6), aligned=True, count=40, renderer=glow_sort("El_Glow"),
           disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"]],
           set=[["update", "GravityForce", "Gravity", {"vec3": [0.0, 0.0, 420.0]}], ["update", "Drag", "Drag", {"float": 4.0}]],
           # 4 판: 1 서클 터짐 반지름(DAY burst_r 80 cm)에 맞춘다 — 3 판 값은 2.5 m 로 번졌다
           spawn=[["Particles.Velocity", "vec3", "Particles.Velocity * %s + Engine.Owner.SystemZAxis * 100.0" % (DAY["burst_r"] / 120.0 * 0.85)]],
           update=[["Particles.SpriteSize", "vec2", "float2(%s + %s * Particles.NormalizedAge, %s + %s * Particles.NormalizedAge)" % (
               DAY["burst_r"] * 0.28, DAY["burst_r"] * 0.32, DAY["burst_r"] * 0.58, DAY["burst_r"] * 0.66)],
                   ["Particles.Color", "color", "float4(lerp(User.Color.rgb * 1.15 + float3(0.25, 0.12, 0.0), User.Color.rgb * float3(0.6, 0.18, 0.12), Particles.NormalizedAge), pow(1.0 - Particles.NormalizedAge, 1.2))"]]),
        spark_burst(30, speed=1.1, gravity=320.0, life=(0.5, 1.0), k=1.8, stretch=2.0, up=140.0, name="Embers"),
        smoke_puff(14, k=0.0, alpha=0.5, rise=110.0, life=(1.0, 1.6), size=(DAY["fire_burst"] * 0.3, DAY["fire_burst"] * 1.0), name="Smoke", mi="El_SmokeBlob", add="0.12"),
    ]


def wind_strand(name, phase, radius=30.0, pitch=130.0):
    """바람 나선 한 가닥 = 짙은 청록 테(반투명 — 밝은 방에서 윤곽) + 흰 심(가산 — 어두운 곳에서 빛남), 같은 자리 · 같은 결.
    각도는 길 위 자리로 정한다(θ = 태어난 자리 · 나는 방향 × 2π / pitch)."""
    life = (0.14, 0.24)   # 3 판: 짧게 — 손 앞에 남은 나선이 뒤에서 풀 다발처럼 보였다
    radius = "(%s * %s)" % (radius, "(0.55 + 0.45 * saturate(Emitter.Age / 0.05))")   # 4 판: 손 앞에서는 가늘게 시작해 나아가며 벌어진다(이미터 나이 0.07초 ≈ 3 m)
    pos = "(%s)" % SPREAD
    th = "(dot(%s, {D}) * %s + %s)" % (pos, 6.28318 / pitch, phase)
    ad = "normalize(cross({D}, float3(0.0, 0.0, 1.0)) + float3(0.0, 0.0001, 0.0))"
    bd = "cross({D}, %s)" % ad
    slope = "(6.28318 * %s / %s)" % (radius, pitch)
    spawn = [["Particles.Position", "position", "%s + (%s * cos(%s) + %s * sin(%s)) * %s" % (pos, ad, th, bd, th, radius)],
             ["Particles.Velocity", "vec3", "((%s * -sin(%s) + %s * cos(%s)) * %s + {D}) * 70.0 + (%s * cos(%s) + %s * sin(%s)) * 30.0"
              % (ad, th, bd, th, slope, ad, th, bd, th)]]
    edge = em(name + "Edge", "stream", "El_GlowStreak", life, aligned=True, rate=380.0, renderer=glow_sort("El_Glow"),
              disable=QUIET + [["spawn", "AddVelocity"]], spawn=spawn,
              update=[["Particles.SpriteSize", "vec2", "float2(%s, 64.0 + 24.0 * Particles.NormalizedAge) * (0.55 + 0.45 * saturate(Emitter.Age / 0.05))" % DAY["wind_edge_w"]],
                      ["Particles.Color", "color", "float4(User.Color.rgb * float3(0.08, 0.22, 0.2), 0.95 * sin(3.14159 * Particles.NormalizedAge))"]])
    core = em(name + "Core", "stream", "El_Streak", life, aligned=True, rate=380.0, disable=QUIET + [["spawn", "AddVelocity"]], spawn=spawn,
              update=[["Particles.SpriteSize", "vec2", "float2(5.0, 54.0 + 24.0 * Particles.NormalizedAge) * (0.55 + 0.45 * saturate(Emitter.Age / 0.05))"],
                      col(0.8, "sin(3.14159 * Particles.NormalizedAge)", "0.08")])
    return [edge, core]


def wind_rings():
    """바람(3 판): 볼트 길에 일정 간격으로 남는 고리(나는 방향에 수직) — 짙은 청록 테(반투명, 밝은 흙 · 하늘에서 윤곽) +
    흰 심(가산, 풀 · 그늘에서 빛남) 두 겹. 뒤(게임 카메라)에서 보면 앞으로 뚫고 나가는 동심원, 옆에서는 길을 따라 선 고리 줄."""
    life = (0.25, 0.4)
    facing = {"FacingMode": "CustomFacingVector", "SortMode": "ViewDepth"}
    spawn = [["Particles.Position", "position", SPREAD], ["Particles.Velocity", "vec3", "{D} * 30.0"], ["Particles.SpriteFacing", "vec3", D]]
    size = ["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (%s + 90.0 * Particles.NormalizedAge) * (0.55 + 0.45 * saturate(Emitter.Age / 0.05))" % DAY["wind_ring"]]
    rot = ["Particles.SpriteRotation", "float", "{U} * 360.0 + Particles.Age * 300.0"]
    dark = em("WakeRings", "stream", "El_GlowRing", life, rate=120.0, renderer=facing, disable=QUIET + [["spawn", "AddVelocity"]], spawn=spawn,
              update=[size, rot, ["Particles.Color", "color", "float4(User.Color.rgb * float3(0.12, 0.3, 0.28), 0.95 * (1.0 - Particles.NormalizedAge))"]])
    glow = em("WakeRingsGlow", "stream", "El_Ring", life, rate=120.0, renderer={"FacingMode": "CustomFacingVector"}, disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=spawn, update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (%s + 90.0 * Particles.NormalizedAge) * 0.96" % DAY["wind_ring"]],
                                   rot, col(0.7, "(1.0 - Particles.NormalizedAge) * (0.55 + 0.45 * saturate(Emitter.Age / 0.05))", "0.15")])
    return [dark, glow]


def wind_flecks():
    """바람(4 판 B): 밝은 결 — 흰 짧은 줄이 나선 바깥에서 앞으로 스친다(가산). 짙은 흙먼지 · 풀잎(Debris)과 같이 두어
    흙길(밝음) · 풀밭 · 하늘 어디서나 어느 하나는 배경과 밝기가 갈린다."""
    life = (0.12, 0.22)
    ad = "normalize(cross({D}, float3(0.0, 0.0, 1.0)) + float3(0.0, 0.0001, 0.0))"
    bd = "cross({D}, %s)" % ad
    th = "({U} * 6.28318 * 3.0)"
    return em("Flecks", "stream", "El_Streak", life, aligned=True, rate=220.0, disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Position", "position", "%s + (%s * cos(%s) + %s * sin(%s)) * 38.0 * %s" % (SPREAD, ad, th, bd, th, "(0.55 + 0.45 * saturate(Emitter.Age / 0.05))")],
                     ["Particles.Velocity", "vec3", "{D} * 260.0"]],
              update=[["Particles.SpriteSize", "vec2", "float2(4.0, 44.0)"], col(1.0, "1.0 - Particles.NormalizedAge", "0.25")])


def wind_lens():
    """바람(4 판 A — 주인공): 굴절 렌즈. 머리를 따라가는 렌즈 하나 + 길에 잠깐 남는 렌즈(초당 60) — 뒤 풍경이 일렁인다.
    겹침을 줄이려고 수 · 크기를 작게(입자 어림 ≈ 20)."""
    follow = em("Lens", "stream", "El_Distort", (0.03, 0.04), rate=60.0, size=[1.0, 1.0], renderer={"SortMode": "ViewDepth"},
                disable=QUIET + [["spawn", "AddVelocity"]], spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"]],
                update=[["Particles.SpriteSize", "vec2", "float2(%s, %s) * %s" % (DAY["wind_lens"], DAY["wind_lens"], "(0.55 + 0.45 * saturate(Emitter.Age / 0.05))")],
                        ["Particles.Color", "color", "float4(User.Color.rgb, 1.0)"]])
    wake = em("LensWake", "stream", "El_Distort", (0.2, 0.3), rate=60.0, size=[1.0, 1.0], renderer={"SortMode": "ViewDepth"},
              disable=QUIET + [["spawn", "AddVelocity"]], spawn=[["Particles.Position", "position", SPREAD], ["Particles.Velocity", "vec3", "{D} * 40.0"]],
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (%s + 50.0 * Particles.NormalizedAge) * %s" % (DAY["wind_lens"] * 0.8, "(0.55 + 0.45 * saturate(Emitter.Age / 0.05))")],
                      ["Particles.Color", "color", "float4(User.Color.rgb, 1.0 - Particles.NormalizedAge)"]])
    return [follow, wake]


def wind_lens_burst():
    """바람 터짐(4 판 A): 맞은 자리에서 퍼지는 굴절 고리 — 하나."""
    return em("LensBurst", "still", "El_Distort", (0.35, 0.35), renderer={"SortMode": "ViewDepth"},
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (40.0 + %s * sqrt(Particles.NormalizedAge))" % (DAY["burst_r"] * 2.6)],
                      ["Particles.Color", "color", "float4(User.Color.rgb, 1.0 - Particles.NormalizedAge)"]])


def wind_core_sheath():
    """바람(3 판): 몸통 = 짙은 청록 껍질(반투명, 굵다) 위에 흰 심(가산 needle) — 어두운 테 + 밝은 심이라 흙 · 풀 · 하늘 어디서나 윤곽이 선다."""
    return em("Sheath", "stream", "El_GlowStreak", (0.04, 0.055), aligned=True, rate=110.0, renderer=glow_sort("El_Glow"),
              disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"],
                     ["Particles.SpriteSize", "vec2", "float2(%s, 190.0)" % (DAY["wind_core_w"] * 2.2)]],
              update=[["Particles.Color", "color", "float4(User.Color.rgb * float3(0.12, 0.3, 0.28), 0.9 * (1.0 - Particles.NormalizedAge))"]])


def wind_bubble():
    """바람(3 판): 머리를 싸는 뿌연 공기 덩이(옅은 반투명) — 굴절 대신. 낮 배경에서 흐릿한 덩이 윤곽을 만든다."""
    stay = QUIET + [["spawn", "AddVelocity"]]
    return em("Bubble", "stream", "El_GlowBlob", (0.03, 0.04), rate=140.0, size=[1.0, 1.0], disable=stay, renderer=glow_sort("El_Glow"),
              spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"]],
              update=[["Particles.SpriteSize", "vec2", "float2(%s, %s)" % (DAY["wind_ring"] * 1.8, DAY["wind_ring"] * 1.8)],
                      ["Particles.Color", "color", "float4(User.Color.rgb * 0.5 + float3(0.3, 0.32, 0.32), 0.4)"]])


def wind_debris():
    """바람(3 판): 바람에 딸려 가는 흙먼지 · 풀잎 부스러기(반투명, 어둡다 — 밝은 하늘 · 흙에서도 점으로 선다). 나선 바깥을 돌며 흩어진다."""
    life = (0.35, 0.6)
    ad = "normalize(cross({D}, float3(0.0, 0.0, 1.0)) + float3(0.0, 0.0001, 0.0))"
    bd = "cross({D}, %s)" % ad
    th = "(dot(%s, {D}) * 0.05 + {U} * 6.28318)" % ("(%s)" % SPREAD)
    return em("Debris", "stream", "El_Chunk", life, rate=260.0, size=[10.0, 18.0], renderer={"SortMode": "ViewDepth"},
              disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Position", "position", "%s + (%s * cos(%s) + %s * sin(%s)) * 50.0 * (0.55 + 0.45 * saturate(Emitter.Age / 0.05))" % (SPREAD, ad, th, bd, th)],
                     ["Particles.Velocity", "vec3", "(%s * -sin(%s) + %s * cos(%s)) * 260.0 + {D} * 120.0" % (ad, th, bd, th)]],
              update=[["Particles.SpriteRotation", "float", "Particles.Age * (900.0 * {U} - 450.0)"],
                      ["Particles.Color", "color", "float4(lerp(float3(0.22, 0.2, 0.14), float3(0.18, 0.26, 0.1), frac({U} * 3.7)), 0.95 * (1.0 - Particles.NormalizedAge))"]])


def gust_crescents():
    """바람: 머리 둘레에서 앞으로 휘는 초승달 바람결(앞으로 볼록 — 텍스처 위 = 나는 방향). 조금 앞서 나가며 벌어지고 사라진다."""
    life = (0.18, 0.3)
    ad = "normalize(cross({D}, float3(0.0, 0.0, 1.0)) + float3(0.0, 0.0001, 0.0))"
    bd = "cross({D}, %s)" % ad
    off = "(%s * cos({U} * 40.0) + %s * sin({U} * 40.0))" % (ad, bd)
    return em("Crescents", "stream", "El_GlowCrescent", life, aligned=True, rate=120.0, renderer=glow_sort("El_Glow"),
              disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Position", "position", "%s + %s * 26.0" % (SPREAD, off)],
                     ["Particles.Velocity", "vec3", "{D} * 160.0 + %s * 90.0" % off]],
              update=[["Particles.SpriteSize", "vec2", "float2(96.0, 48.0) * (0.7 + 0.6 * Particles.NormalizedAge)"],
                      ["Particles.Color", "color", "float4(User.Color.rgb * float3(0.22, 0.48, 0.44) + float3(0.02, 0.04, 0.04), 0.95 * (1.0 - Particles.NormalizedAge))"]])


def scatter_back():
    """바람: 뒤로 흩어지는 짧은 결(나는 반대쪽 · 옆으로 퍼진다)."""
    life = (0.2, 0.35)
    return em("Scatter", "stream", "El_GlowStreak", life, aligned=True, rate=140.0, renderer=glow_sort("El_Glow"),
              disable=[["spawn", "ShapeLocation"], ["update", "ScaleColor"], ["update", "GravityForce"]],
              set=[["spawn", "AddVelocity", "Cone Angle", {"float": 180.0}], ["update", "Drag", "Drag", {"float": 3.0}]],
              spawn=[["Particles.Position", "position", SPREAD],
                     ["Particles.Velocity", "vec3", "{D} * -260.0 + normalize(Particles.Velocity + float3(0.0, 0.0, 0.001)) * 110.0"]],
              update=[["Particles.SpriteSize", "vec2", "float2(9.0, 34.0)"],
                      ["Particles.Color", "color", "float4(User.Color.rgb * float3(0.3, 0.55, 0.52), 0.75 * (1.0 - Particles.NormalizedAge))"]])


def wind_impact():
    """바람 터짐: 맞은 면에서 바깥으로 퍼지는 바람결(초승달 고리, 면에 누움) — 시전자 쪽으로 조금 휘어 열린 부채,
    둥근 고리 물결 + 먼지. 축 = 맞은 면 법선(시스템 Z) = 볼트 반대쪽."""
    life = (0.35, 0.55)
    ax, ay, az = "Engine.Owner.SystemXAxis", "Engine.Owner.SystemYAxis", "Engine.Owner.SystemZAxis"
    th = "({U} * 6.28318 * 7.0 + Particles.NormalizedAge * 1.2)"
    radial = "(%s * cos(%s) + %s * sin(%s))" % (ax, th, ay, th)
    tang = "(%s * -sin(%s) + %s * cos(%s))" % (ax, th, ay, th)
    r = "(18.0 + %s * sqrt(Particles.NormalizedAge))" % (DAY["burst_r"] - 18.0)
    gust = em("Gust", "burst", "El_GlowCrescent", life, aligned=True, count=32, renderer=glow_sort("El_Glow"),
              disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"], ["spawn", "ShapeLocation"], ["update", "GravityForce"], ["update", "Drag"]],
              update=[["Particles.Position", "position", "Engine.Owner.Position + %s * %s + %s * (%s * Particles.NormalizedAge)" % (radial, r, az, DAY["burst_r"] * 0.9)],
                      ["Particles.Velocity", "vec3", "%s * 300.0 + %s * 80.0 + %s * 170.0" % (radial, tang, az)],
                      ["Particles.SpriteSize", "vec2", "float2(100.0, 56.0) * (0.6 + 0.7 * Particles.NormalizedAge)"],
                      ["Particles.Color", "color", "float4(User.Color.rgb * float3(0.22, 0.48, 0.44) + float3(0.02, 0.04, 0.04), 0.95 * (1.0 - Particles.NormalizedAge))"]])
    strokes = em("Strokes", "burst", "El_Streak", life, aligned=True, count=20,
                 disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"], ["spawn", "ShapeLocation"], ["update", "GravityForce"], ["update", "Drag"]],
                 update=[["Particles.Position", "position", "Engine.Owner.Position + %s * %s * 0.85 + %s * (150.0 * Particles.NormalizedAge)" % (radial.replace("7.0", "5.0"), r, az)],
                         ["Particles.Velocity", "vec3", "%s * 300.0 + %s * 120.0" % (radial.replace("7.0", "5.0"), tang.replace("7.0", "5.0"))],
                         ["Particles.SpriteSize", "vec2", "float2(5.0, 50.0)"],
                         col(0.9, "1.0 - Particles.NormalizedAge", "0.08")])
    puff = em("Puff", "still", "El_GlowFlare", (0.16, 0.16), renderer=glow_sort("El_Glow"),
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (60.0 + 90.0 * Particles.NormalizedAge)"],
                      ["Particles.Color", "color", "float4(User.Color.rgb * float3(0.5, 0.8, 0.75) + float3(0.1, 0.1, 0.1), 0.8 * (1.0 - Particles.NormalizedAge))"]])
    dust = smoke_puff(12, k=0.0, alpha=0.6, rise=30.0, life=(0.6, 1.0), size=(40.0, DAY["burst_r"] * 1.1), name="Dust", mi="El_SmokeBlob")
    dust["update"][-1] = ["Particles.Color", "color", "float4(0.24, 0.22, 0.18, 0.75 * saturate(Particles.NormalizedAge / 0.15) * (1.0 - Particles.NormalizedAge))"]
    ripple = ring_wave(30, DAY["burst_r"], 0.4, k=0.9, flat=True, name="Ripple")
    return [white_flash(1.3), wind_lens_burst(), puff, gust, strokes, ripple, dust]


# ---------------------------------------------------------------- 시전 섬광(완드 끝 — 시스템 +Z = 겨눈 방향). 속성 틀의 cast 칸, 없으면 공용 NS_Bolt_Cast

def cast_fire():
    """불 시전: 앞으로 튀는 불티 + 작은 주황 불덩이 + 솟는 불꽃 혀 몇."""
    return [
        em("Sparks", "burst", "El_Spark", (0.15, 0.35), aligned=True, count=20, size=[3.0, 6.0], disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"]],
           set=[["update", "GravityForce", "Gravity", {"vec3": [0.0, 0.0, 200.0]}], ["update", "Drag", "Drag", {"float": 4.0}]],
           spawn=[["Particles.Velocity", "vec3", "Particles.Velocity * 0.9 + Engine.Owner.SystemZAxis * 320.0"],
                  ["Particles.SpriteSize", "vec2", "Particles.SpriteSize * float2(0.5, 3.0)"]],
           update=[col(1.8, "1.0 - Particles.NormalizedAge", "0.15")]),
        em("Puff", "still", "El_GlowFlare", (0.12, 0.12), renderer=glow_sort("El_Glow"),
           update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (34.0 + 20.0 * Particles.NormalizedAge)"],
                   ["Particles.Color", "color", "float4(User.Color.rgb * 1.1 + float3(0.25, 0.12, 0.0), 0.95 * (1.0 - Particles.NormalizedAge))"]]),
        em("Tongues", "burst", "El_Glow", (0.15, 0.28), aligned=True, count=6, renderer=glow_sort("El_Glow"), disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"]],
           set=[["update", "GravityForce", "Gravity", {"vec3": [0.0, 0.0, 300.0]}], ["update", "Drag", "Drag", {"float": 5.0}]],
           spawn=[["Particles.Velocity", "vec3", "Particles.Velocity * 0.4 + Engine.Owner.SystemZAxis * 120.0 + float3(0.0, 0.0, 80.0)"]],
           update=[["Particles.SpriteSize", "vec2", "float2(16.0, 40.0) * (1.0 - 0.4 * Particles.NormalizedAge)"],
                   ["Particles.Color", "color", "float4(User.Color.rgb * 1.1 + float3(0.2, 0.1, 0.0), 1.0 - Particles.NormalizedAge)"]]),
    ]


def cast_wind():
    """바람 시전: 완드 앞으로 휘어 나가는 초승달 바람결 셋 + 둘레로 흩어지는 짧은 결."""
    return [
        em("Crescents", "burst", "El_GlowCrescent", (0.18, 0.26), aligned=True, count=3, renderer=glow_sort("El_Glow"),
           disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"], ["update", "GravityForce"], ["spawn", "ShapeLocation"]],
           set=[["update", "Drag", "Drag", {"float": 3.0}]],
           spawn=[["Particles.Velocity", "vec3", "Engine.Owner.SystemZAxis * (260.0 + 160.0 * {U}) + Particles.Velocity * 0.15"]],
           update=[["Particles.SpriteSize", "vec2", "float2(54.0, 28.0) * (0.6 + 0.8 * Particles.NormalizedAge)"],
                   ["Particles.Color", "color", "float4(User.Color.rgb * float3(0.45, 0.75, 0.7) + float3(0.05, 0.08, 0.08), 1.0 - Particles.NormalizedAge)"]]),
        em("Wisps", "burst", "El_Streak", (0.12, 0.24), aligned=True, count=10, disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"], ["update", "GravityForce"]],
           set=[["update", "Drag", "Drag", {"float": 4.0}]],
           spawn=[["Particles.Velocity", "vec3", "Particles.Velocity * 0.8 + Engine.Owner.SystemZAxis * 180.0"]],
           update=[["Particles.SpriteSize", "vec2", "float2(4.0, 30.0)"], col(0.9, "1.0 - Particles.NormalizedAge", "0.08")]),
    ]


# ================================================================ 첫 묶음(기본 공격 · 무속성 · 물) — 2026-12-02, 메인 검토 「틀 통과」 뒤
# 원칙(불 · 바람에서 배운 것): 반투명 짙은 테(밝은 배경) + 가산 밝은 심(어두운 배경), 뒤에서도 보이는 카메라 쪽 덩이 머리,
# 거리당 생성 수, 1 서클 크기(DAY), 시전 섬광 칸.

def head_blob(name, size, color, alpha, mi="El_GlowBlob", rate=150.0):
    """카메라를 보는 머리 덩이(투사체와 함께) — 뒤에서 봐도 납작해지지 않는다."""
    return em(name, "stream", mi, (0.03, 0.045), rate=rate, size=[1.0, 1.0], disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"]], renderer=glow_sort(mi),
              update=[["Particles.SpriteSize", "vec2", "float2(%s, %s)" % (size, size)], ["Particles.Color", "color", "float4(%s, %s)" % (color, alpha)]])


def sheath(name, width, length, color, alpha="0.9"):
    """짙은 반투명 껍질(속도 정렬) — 가산 바늘 아래 깔려 밝은 배경에서 윤곽을 세운다."""
    return em(name, "stream", "El_GlowStreak", (0.04, 0.055), aligned=True, rate=110.0, renderer=glow_sort("El_Glow"),
              disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"], ["Particles.SpriteSize", "vec2", "float2(%s, %s)" % (width, length)]],
              update=[["Particles.Color", "color", "float4(%s, %s * (1.0 - Particles.NormalizedAge))" % (color, alpha)]])


def ring_chain(name, mi, tex_k, color, alpha, size0, grow, rate=40.0, life=(0.3, 0.42), spin=180.0):
    """길에 줄지어 남는 고리(나는 방향에 수직) — 뒤에서 보면 동심원, 옆에서 보면 고리 줄."""
    return em(name, "stream", mi, life, rate=rate, renderer={"FacingMode": "CustomFacingVector", "SortMode": "ViewDepth"},
              disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Position", "position", SPREAD], ["Particles.Velocity", "vec3", "float3(0.0, 0.0, 0.0)"], ["Particles.SpriteFacing", "vec3", D]],
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (%s + %s * Particles.NormalizedAge)" % (size0, grow)],
                      ["Particles.SpriteRotation", "float", "{U} * 360.0 + Particles.Age * %s" % spin],
                      ["Particles.Color", "color", "float4(%s, %s * (1.0 - Particles.NormalizedAge))" % (color, alpha)]])


def flat_rune(name, mi, color, r0, r1, life, delay=0.0, alpha="1.0"):
    """맞은 면에 눕는 마법진(법선 = 시스템 Z) — 천천히 퍼지며 돈다."""
    a = "saturate((Particles.NormalizedAge - %s) / %s)" % (delay, 1.0 - delay)
    return em(name, "still", mi, (life, life), renderer={"FacingMode": "CustomFacingVector", "SortMode": "ViewDepth"},
              spawn=[["Particles.SpriteFacing", "vec3", "Engine.Owner.SystemZAxis"]],
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (%s + %s * sqrt(%s))" % (r0, r1 - r0, a)],
                      ["Particles.SpriteRotation", "float", "Particles.Age * 120.0"],
                      ["Particles.Color", "color", "float4(%s, %s * saturate((Particles.NormalizedAge - %s) * 1000.0) * (1.0 - %s))" % (color, alpha, delay, a)]])


def face_puff(name, size0, size1, color, alpha, life=0.2, mi="El_GlowBlob"):
    """카메라를 보는 터짐 덩이(still) — 맞은 면에 눕는 고리는 옆 · 비스듬히 보면 얇아지니, 어느 각도에서도 덩이 하나는 선다(첫 묶음 2 판)."""
    return em(name, "still", mi, (life, life), renderer=glow_sort(mi),
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (%s + %s * sqrt(Particles.NormalizedAge))" % (size0, size1 - size0)],
                      ["Particles.Color", "color", "float4(%s, %s * (1.0 - Particles.NormalizedAge))" % (color, alpha)]])


# ================================================================ 여섯 속성 2 판(메인 검토 — A: 터짐 덩이가 정한 지름의 70 % 이상, 꼬리 1.5 m 이상,
# 「고치기 전보다 약해지지 않기」: 낮 10 m 세 배경에서 날아감 · 터짐의 지름 · ΔL 이 전보다 작지 않게 — fx_daytest 가 ▼ 로 표시)

TAIL_MIN = 160.0   # 모든 볼트 꼬리 최소 길이(cm) — 나아가는 방향을 알려 준다(고치기 전 볼트가 낮에 보였던 까닭: 긴 밝은 줄)


def tail(name, width, length, color, alpha="1.0", mi="El_Streak", rate=110.0):
    """머리 뒤로 늘어지는 꼬리(투사체와 함께) — 렌더러 축을 위 끝(V 0)에 둬 스프라이트가 머리에서 뒤로만 뻗는다."""
    rend = {"PivotInUVSpace": {"x": 0.5, "y": 0.0}}
    if mi.startswith("El_Glow"):
        rend["SortMode"] = "ViewDepth"
    return em(name, "stream", mi, (0.04, 0.055), aligned=True, rate=rate, renderer=rend, disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"], ["Particles.SpriteSize", "vec2", "float2(%s, %s)" % (width, max(length, TAIL_MIN))]],
              update=[["Particles.Color", "color", "float4(%s, %s * (1.0 - Particles.NormalizedAge))" % (color, alpha)]])


def white_core(color_mix="0.35", length=200.0, width=12.0):
    """흰 심 꼬리(3 판 — 「고치기 전보다 약해지지 않기」): 고치기 전 볼트가 낮 어느 배경에서나 밝기 차(ΔL)가 컸던 까닭은 흰 가산 심이다.
    속성 꼴은 그대로 두고 그 위에 흰빛에 가까운 가는 꼬리 하나를 얹어 밝기 대비를 되찾는다(속성색을 조금 섞음)."""
    return tail("WhiteCore", width, length, "float3(0.75, 0.75, 0.75) + User.Color.rgb * %s" % color_mix, "1.0")


def white_flash(r_k=1.5, life=0.1):
    """터짐 흰 섬광(3 판) — 짧고 크게, 낮 밝은 배경에서도 밝기 차가 선다."""
    return flash(DAY["burst_r"] * r_k, life, k=1.0, name="WhiteFlash")


def fill_core(name, color, alpha="0.9", life=0.22, fill=0.75):
    """터짐 심 덩이(A): 카메라를 보고, 가장 클 때 지름 = 터짐 지름(2 × burst_r) × fill — 가운데가 꽉 찬 덩이라 보이는 지름이 그만큼."""
    d = DAY["burst_r"] * 2.0
    return em(name, "still", "El_GlowBlob", (life, life), renderer=glow_sort("El_Glow"),
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * %s * (0.55 + 0.45 * sqrt(saturate(Particles.NormalizedAge * 3.0)))" % (d * fill)],
                      ["Particles.Color", "color", "float4(%s, %s * (1.0 - Particles.NormalizedAge * Particles.NormalizedAge))" % (color, alpha)]])


def thick_ring(name, color, alpha, r1, life=0.3, mi="El_GlowRing", flat=False):
    """퍼지는 고리 — 짙은 반투명(밝은 배경) 또는 가산(어두운 배경). flat 이면 맞은 면에 눕는다."""
    spawn = [["Particles.SpriteFacing", "vec3", "Engine.Owner.SystemZAxis"]] if flat else None
    rend = {"SortMode": "ViewDepth"} if mi.startswith("El_Glow") else {}
    if flat:
        rend["FacingMode"] = "CustomFacingVector"
    return em(name, "still", mi, (life, life), spawn=spawn, renderer=rend or None,
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (20.0 + %s * sqrt(Particles.NormalizedAge))" % (r1 * 2.0 - 20.0)],
                      ["Particles.Color", "color", "float4(%s, %s * (1.0 - Particles.NormalizedAge))" % (color, alpha)]])


def basic_parts():
    """기본 공격 2 판: 「가장 자주 쏘는 것이 가장 안 보이면 안 된다」 — 고치기 전의 긴 흰 줄을 지키며(꼬리 170 cm: 남색 껍질 26 + 흰 바늘 11),
    밝은 머리를 키우고(0.9 × 55), 터짐 = 큰 별 섬광(지름 2 × 1.6 m) + 하늘빛 심 덩이(1.2 m) + 남색 · 흰 고리 + 불티."""
    hd = DAY["fire_head"] * 1.1   # 3 판: 0.9 → 1.1(흙길 날아감이 전보다 작았다)
    navy = "User.Color.rgb * float3(0.16, 0.22, 0.42)"
    r = DAY["burst_r"]
    trail = [tail("Feather", 40, 230, "User.Color.rgb * 0.9 + float3(0.1, 0.1, 0.12)", "0.55", mi="El_Wisp"),   # 3 판: 예전 넓은 230 cm 띠
             tail("Sheath", 32, 230, navy, "0.9", mi="El_GlowStreak"), tail("Needle", 14, 235, "User.Color.rgb * 1.3 + float3(0.3, 0.3, 0.35)", "1.0"),
             head_blob("Head", hd, "User.Color.rgb * 0.8 + float3(0.15, 0.15, 0.2)", "0.95"),
             head_blob("Core", hd * 0.6, "User.Color.rgb * 1.3 + float3(0.3, 0.3, 0.3)", "1.0", mi="El_Flare"),
             motes(60, 1.3)]
    impact = [white_flash(1.8), fill_core("Core", "User.Color.rgb * 0.8 + float3(0.15, 0.18, 0.25)", "0.85"),
              flash(r * 2.0, 0.09, k=1.7, mi="El_Burst", name="Star"),
              flash(r * 1.1, 0.12, k=1.5, name="Flash"),
              thick_ring("RingDark", navy, "0.9", r * 1.1, 0.26),
              thick_ring("Ring", "User.Color.rgb * 1.3 + float3(0.2, 0.2, 0.25)", "1.0", r * 1.05, 0.26, mi="El_Ring"),
              spark_burst(24, speed=1.3, k=1.7)]
    cast = [flash(34, 0.08, k=1.4, mi="El_Burst", name="Star"), spark_burst(12, speed=0.9, gravity=-60.0, life=(0.1, 0.22), k=1.5, name="Sparks")]
    return trail, impact, cast


def arcane_parts():
    """무속성 2 판: 마법진 선을 굵게(텍스처 두 배) + 짙은 테를 1.08 배로 받쳐 윤곽, 고리 사슬은 꼬리 구실(초당 45 · 수명 0.5초 ≈ 1.6 m 이상),
    금빛 꼬리 바늘. 터짐 = 금빛 심 덩이(A) + 카메라 쪽 마법진(짙은 테 + 밝은 선) + 맞은 면에 눕는 두 겹 + 오르는 빛 알갱이."""
    hd = DAY["fire_head"] * 0.95
    dark = "User.Color.rgb * float3(0.2, 0.12, 0.02)"   # 마지막 판: 더 짙은 금빛 테(낮 흙길과 크림색이 겹쳤다)
    bright = "User.Color.rgb * 1.35 + float3(0.12, 0.1, 0.04)"
    r = DAY["burst_r"]
    trail = [white_core(), tail("Sheath", 22, 160, dark, "0.85", mi="El_GlowStreak"), tail("Needle", 9, 165, bright, "1.0"),
             head_blob("Backing", hd * 1.25, dark, "0.9"),
             head_blob("Head", hd, "User.Color.rgb * 1.0 + float3(0.1, 0.08, 0.0)", "0.95"),
             head_blob("Core", hd * 0.5, bright, "1.0", mi="El_Flare"),
             ring_chain("Runes", "El_GlowRune", 1.0, dark, "1.0", hd * 1.3, -hd * 0.25, rate=45.0, life=(0.45, 0.55)),
             ring_chain("RunesGlow", "El_Rune", 1.0, bright, "1.0", hd * 1.18, -hd * 0.23, rate=45.0, life=(0.45, 0.55))]

    def face_rune(name, mi, color, alpha, k):
        return em(name, "still", mi, (0.45, 0.45), renderer=glow_sort(mi) or None,
                  update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * %s * (0.5 + 0.5 * sqrt(Particles.NormalizedAge))" % (r * 2.0 * k)],
                          ["Particles.SpriteRotation", "float", "Particles.Age * -90.0"],
                          ["Particles.Color", "color", "float4(%s, %s * (1.0 - Particles.NormalizedAge))" % (color, alpha)]])
    impact = [white_flash(1.9), fill_core("Core", "User.Color.rgb * 0.95 + float3(0.08, 0.06, 0.0)", "0.8", fill=0.72),
              face_rune("FaceRuneDark", "El_GlowRune", dark, "1.0", 1.12),
              face_rune("FaceRune", "El_Rune", bright, "1.0", 1.02),
              flash(r * 1.2, 0.1, k=1.4),
              flat_rune("Rune1", "El_GlowRune", dark, r * 0.3, r * 2.0, 0.7, alpha="0.95"),
              flat_rune("Rune1Glow", "El_Rune", bright, r * 0.29, r * 1.95, 0.7),
              rising_motes(16)]
    cast = [em("CastRune", "still", "El_Rune", (0.2, 0.2), renderer={"FacingMode": "CustomFacingVector"},
               spawn=[["Particles.SpriteFacing", "vec3", "Engine.Owner.SystemZAxis"]],
               update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (24.0 + 46.0 * Particles.NormalizedAge)"],
                       ["Particles.SpriteRotation", "float", "Particles.Age * 400.0"], col(1.4, "1.0 - Particles.NormalizedAge", "0.1")]),
            spark_burst(8, speed=0.7, gravity=0.0, life=(0.12, 0.25), k=1.3, name="Motes")]
    return trail, impact, cast


def water_parts():
    """물 2 판: 구슬로 읽히게 — 짙은 파랑 테(반투명 0.85) · 부드러운 안쪽 · 위쪽 흰 하이라이트(가산, 크게) · 굴절 렌즈,
    꼬리 = 물방울 줄(희끄무레한 파랑 꼬리 바늘 160 cm + 뒤로 떨어지는 방울). 터짐 = 흰 물보라 심 덩이(A) + 흰 물방울 왕관 + 떨어지는 방울 +
    맞은 면에 눕는 짙은 · 흰 물결."""
    hd = DAY["fire_head"] * 1.05   # 3 판: 0.9 → 1.05(풀밭 · 하늘 날아감 지름)
    deep = "User.Color.rgb * float3(0.22, 0.32, 0.6)"
    foam = "User.Color.rgb * 0.45 + float3(0.45, 0.5, 0.55)"
    r = DAY["burst_r"]
    trail = [white_core(), tail("Wake", 26, 180, deep, "0.8", mi="El_GlowStreak"), tail("WakeGlow", 12, 185, foam, "0.9"),
             head_blob("Orb", hd, deep, "0.85"),
             head_blob("Inner", hd * 0.78, "User.Color.rgb * 1.0 + float3(0.06, 0.14, 0.24)", "0.85", mi="El_GlowFlare"),
             em("Highlight", "stream", "El_Flare", (0.03, 0.045), rate=150.0, size=[1.0, 1.0], disable=QUIET + [["spawn", "AddVelocity"]],
                spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"], ["Particles.Position", "position", "Engine.Owner.Position + float3(0.0, 0.0, %s)" % (hd * 0.2)]],
                update=[["Particles.SpriteSize", "vec2", "float2(%s, %s)" % (hd * 0.45, hd * 0.45)], col(0.5, "1.0", "0.55")]),
             em("Lens", "stream", "El_Distort", (0.03, 0.04), rate=60.0, size=[1.0, 1.0], renderer={"SortMode": "ViewDepth"},
                disable=QUIET + [["spawn", "AddVelocity"]], spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"]],
                update=[["Particles.SpriteSize", "vec2", "float2(%s, %s)" % (hd * 1.25, hd * 1.25)], ["Particles.Color", "color", "float4(User.Color.rgb, 0.8)"]]),
             droplets()]
    impact = [white_flash(), fill_core("Foam", foam, "0.5", fill=0.6),   # 마지막 판: 흰 덩이를 줄이고 왕관 · 짙은 파랑이 보이게
              thick_ring("DeepRing", deep, "0.95", r * 1.15, 0.4),
              flash(r * 1.0, 0.08, k=1.3),
              splash_crown(),
              flat_rune("Ripple", "El_GlowRing", deep, 20.0, r * 2.2, 0.5, alpha="0.95"),
              flat_rune("RippleGlow", "El_Ring", foam, 18.0, r * 2.1, 0.5),
              flat_rune("Ripple2", "El_Ring", foam, 10.0, r * 1.4, 0.5, delay=0.3),
              smoke_puff(6, k=1.2, alpha=0.3, rise=20.0, life=(0.5, 0.8), size=(20.0, r * 0.9), name="Mist")]
    cast = [em("Spray", "burst", "El_Drop", (0.2, 0.35), aligned=True, count=14, size=[6.0, 10.0], disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"]],
               set=[["update", "GravityForce", "Gravity", {"vec3": [0.0, 0.0, -900.0]}], ["update", "Drag", "Drag", {"float": 2.0}]],
               spawn=[["Particles.Velocity", "vec3", "Particles.Velocity * 0.5 + Engine.Owner.SystemZAxis * 220.0"],
                      ["Particles.SpriteSize", "vec2", "Particles.SpriteSize * float2(0.7, 1.6)"]],
               update=[col(1.4, "1.0 - Particles.NormalizedAge", "0.2")], renderer={"SortMode": "ViewDepth"}),
            em("Splash", "still", "El_Ring", (0.15, 0.15), renderer={"FacingMode": "CustomFacingVector"},
               spawn=[["Particles.SpriteFacing", "vec3", "Engine.Owner.SystemZAxis"]],
               update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (10.0 + 44.0 * Particles.NormalizedAge)"], col(1.2, "1.0 - Particles.NormalizedAge", "0.25")])]
    return trail, impact, cast


# ---------------------------------------------------------------- 둘째 묶음(땅 · 어둠 · 빛)

def earth_parts():
    """땅: 구르는 돌덩이(반투명 짙은 흙빛 덩이가 돈다) + 흙먼지 꼬리(160 cm 이상) + 떨어지는 돌 조각. 터짐 = 흙먼지 심 덩이(A) + 튀어
    무겁게 떨어지는 돌 조각 + 낮게 퍼지는 흙먼지 + 흙빛 불티. 뒤에서 봐도 돌 덩이 + 먼지."""
    hd = DAY["fire_head"] * 0.95
    soil = "User.Color.rgb * float3(0.45, 0.4, 0.35)"
    r = DAY["burst_r"]
    rock = em("Rock", "stream", "El_Chunk", (0.03, 0.045), rate=150.0, size=[1.0, 1.0], disable=QUIET + [["spawn", "AddVelocity"]],
              spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"]], renderer={"SortMode": "ViewDepth"},
              update=[["Particles.SpriteSize", "vec2", "float2(%s, %s)" % (hd, hd)], ["Particles.SpriteRotation", "float", "Engine.Time * 900.0"],
                      ["Particles.Color", "color", "float4(%s, 1.0)" % soil]])
    trail = [white_core(), tail("DustTail", 30, 170, "User.Color.rgb * 0.75", "0.6", mi="El_GlowStreak"), tail("Grit", 8, 160, "User.Color.rgb * 1.3 + float3(0.1, 0.08, 0.05)", "0.9"),
             head_blob("Halo", hd * 1.25, "User.Color.rgb * 0.85", "0.45"), rock,
             grit_chunks(), dust_trail(k=0.9, alpha=0.5, rate=110.0)]
    impact = [white_flash(), fill_core("Dust", "User.Color.rgb * 0.8", "0.85", life=0.35, fill=0.78),
              debris(),
              smoke_puff(12, k=0.9, alpha=0.6, rise=10.0, life=(0.7, 1.1), size=(30.0, r * 1.6), name="DustLow", mi="El_SmokeBlob"),
              spark_burst(18, speed=0.9, gravity=-900.0, k=1.3, stretch=1.6, name="Grit")]
    cast = [spark_burst(12, speed=0.8, gravity=-900.0, life=(0.15, 0.3), k=1.2, stretch=1.4, name="Grit"),
            face_puff("Puff", 14.0, 46.0, "User.Color.rgb * 0.85", "0.7", 0.18)]
    return trail, impact, cast


def dark_parts():
    """어둠: 검은 알(반투명 거의 검정) + 보랏빛 테(가산 — 밤 · 어두운 배경에서) + 짙은 연기 꼬리(160 cm 이상, 낮 밝은 배경에서 어둡게 선다)
    + 보랏빛 꼬리 바늘. 터짐 = 안으로 빨려 드는 보랏빛 줄 + 오므라드는 고리 + 짙은 심 덩이(A, 늦게) + 보랏빛 섬광."""
    hd = DAY["fire_head"] * 0.95
    void = "User.Color.rgb * 0.06"
    plum = "User.Color.rgb * 0.45 + float3(0.04, 0.0, 0.08)"   # 검보라 — 터짐 연기가 낮 흙길에서 갈색 먼지로 읽혔다
    rim = "User.Color.rgb * 1.6 + float3(0.12, 0.05, 0.2)"
    r = DAY["burst_r"]
    trail = [tail("Smear", 30, 170, void, "0.85", mi="El_SmokeBlob"), tail("Needle", 9, 165, rim, "1.0"),
             head_blob("RimGlow", hd * 1.15, rim, "1.0", mi="El_Flare"),
             head_blob("Void", hd, void, "0.97", mi="El_SmokeBlob"),
             dark_smoke(rate=260.0)]
    late = em("LateCore", "still", "El_SmokeBlob", (0.9, 0.9), renderer={"SortMode": "ViewDepth"},   # 3 판: 오래 · 크게(풀밭 터짐 지름)
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * %s * saturate(0.3 + Particles.NormalizedAge * 1.6)" % (r * 2.0 * 0.85)],
                      ["Particles.Color", "color", "float4(%s, 0.92 * saturate(Particles.NormalizedAge * 4.0) * (1.0 - Particles.NormalizedAge))" % plum]])
    impact = [implode(r=r * 1.4), implode("ImplodeSmoke", 12, r * 1.1, mi="El_Smoke", k=0.45, add="0.03"),
              shrink_ring(), late, thick_ring("PlumRing", rim, "1.0", r * 1.05, 0.45, mi="El_Ring"),
              flash(r * 1.2, 0.1, k=1.4), late_puff()]
    cast = [implode("CastImplode", 10, 40.0, k=1.4), face_puff("Puff", 10.0, 40.0, void, "0.85", 0.2, mi="El_SmokeBlob")]
    return trail, impact, cast


def light_parts():
    """빛: 짧고 굵은 흰 바늘 머리 + 금빛 꼬리(160 cm) + 남는 반짝임. 밝은 하늘 · 흙길에서 흰빛끼리 묻히지 않게 짙은 호박색 껍질 · 테를 받친다.
    터짐 = 방사 빛살 + 십자 섬광 + 흰 금빛 심 덩이(A) + 짙은 호박 고리 + 떠도는 반짝임."""
    hd = DAY["fire_head"] * 0.85
    amber = "User.Color.rgb * float3(0.42, 0.26, 0.05)"
    gold = "User.Color.rgb * 1.3 + float3(0.25, 0.22, 0.12)"
    r = DAY["burst_r"]
    trail = [white_core(), tail("Sheath", 40, 180, amber, "0.9", mi="El_GlowStreak"), tail("Needle", 16, 185, gold, "1.0"),
             head_blob("Backing", hd * 1.35, amber, "0.85"),   # 3 판: 1.1 → 1.35(풀밭 날아감 지름)
             head_blob("Head", hd * 0.85, gold, "1.0", mi="El_Flare"),
             head_blob("Core", hd * 0.45, "float3(0.9, 0.85, 0.7)", "1.0", mi="El_Flare"),
             *[em("HeadRay%d" % k, "stream", "El_Streak", (0.03, 0.045), rate=150.0, size=[1.0, 1.0], disable=QUIET + [["spawn", "AddVelocity"]],
                  spawn=[["Particles.Velocity", "vec3", "Engine.Owner.Velocity"], ["Particles.SpriteRotation", "float", str(rot)]],
                  update=[["Particles.SpriteSize", "vec2", "float2(%s, %s)" % (hd * 0.18, hd * 2.0)], col(1.5, "1.0", "0.35")])
               for k, rot in ((0, 0), (1, 90))],   # 마지막 판: 머리에 작은 십자 빛살 — 날아갈 때도 빛으로(터짐 십자를 줄인 꼴)
             glints(rate=180.0)]
    impact = [white_flash(), fill_core("Core", "User.Color.rgb * 1.0 + float3(0.2, 0.18, 0.1)", "0.85", fill=0.72),
              thick_ring("Backing", amber, "0.9", r * 1.15, 0.3),
              rays(r * 3.0), cross_flare(r * 3.6, 0, name="CrossH"), cross_flare(r * 3.6, 90, name="CrossV"),
              flash(r * 1.0, 0.2, k=1.5), sparkle_float()]
    cast = [cross_flare(60, 0, 0.12, name="CrossH"), cross_flare(60, 90, 0.12, name="CrossV"), flash(30, 0.1, k=1.4)]
    return trail, impact, cast


# ================================================================ 속성 표 — 색을 가려도 갈리는 모양 · 움직임
# trail = 몸통 칸(투사체에 붙음), impact = 터짐 칸, cast = 시전 섬광 칸(없으면 공용 NS_Bolt_Cast). preview = 미리 보기 색(실제 색은 연출 묶음의 속성색).
ELEMENTS = {
    # 기본 공격: 가늘고 긴 하늘빛 바늘 하나 · 작은 별 섬광 + 얇은 고리 — 가장 단순한 기준
    "Basic": dict(preview="#CFE3FF", look="짙은 남색 껍질 위 가늘고 긴 흰 바늘 · 작은 밝은 머리 · 짧은 별 섬광과 얇은 고리",
                 trail=basic_parts()[0], impact=basic_parts()[1], cast=basic_parts()[2]),

    # 무속성(파크툼): 바늘 + 길에 줄지어 남는 작은 마법진 고리 · 터지면 맞은 면에 눕는 두 겹 마법진이 천천히 퍼짐
    "Arcane": dict(preview="#D9C68C", look="금빛 머리와 길에 줄지은 마법진 고리(뒤에서 동심 마법진) · 맞은 면에 눕는 두 겹 마법진",
                 trail=arcane_parts()[0], impact=arcane_parts()[1], cast=arcane_parts()[2]),

    # 불: 둥근 불덩이 + 위로 솟는 불꽃 혀 · 불티 — 터지면 불꽃이 피어 말려 오르고 연기
    "Fire": dict(preview="#E0582B", look="겹친 불덩이(흰 심 → 노랑 → 주황 → 검붉은 테)와 끊기지 않는 불꽃 혀 · 연기 꼬리 · 섬광과 피는 불꽃 · 남는 연기",
                 trail=fire_head() + [white_core("0.5", width=18.0), tail("Tail", 14, 190, "User.Color.rgb * 1.4 + float3(0.3, 0.15, 0.02)", "0.9"), flame_trail(), smoke_tail(), embers()],
                 impact=fire_impact(),
                 cast=cast_fire()),
    # 물: 물구슬 + 떨어지는 물방울 · 뒤에 남는 물결 고리 — 터지면 물방울 왕관 + 눕는 물결 고리 + 물안개
    "Water": dict(preview="#3A7BD5", look="짙은 파랑 테 물구슬 · 떨어지는 물방울 · 물결 고리 · 물방울 왕관과 눕는 물결",
                 trail=water_parts()[0], impact=water_parts()[1], cast=water_parts()[2]),

    # 땅: 구르는 돌덩이 + 떨어지는 돌 조각 · 흙먼지 — 터지면 돌 조각이 튀어 무겁게 떨어지고 흙먼지가 낮게 퍼짐
    "Earth": dict(preview="#A0773F", look="구르는 흙빛 돌덩이와 흙먼지 꼬리 · 떨어지는 돌 조각 · 흙먼지 덩이와 튀어 떨어지는 돌",
                 trail=earth_parts()[0], impact=earth_parts()[1], cast=earth_parts()[2]),
    # 바람: 심 없이 길 둘레를 감아 도는 바람결 + 길게 늘어진 옅은 띠 — 터지면 돌며 오르는 소용돌이
    "Wind": dict(preview="#7CC9A6", look="짙은 청록 껍질 + 흰 심 몸통, 감아 도는 나선 · 뚫고 나가는 고리 · 흙먼지 · 앞으로 휘는 초승달 · 면에서 퍼지는 초승달 바람결과 먼지",
                 trail=[white_core("0.4", width=18.0), wind_core_sheath(), needle(DAY["wind_core_w"], 170, rate=110, k=0.9, name="WindCore")]
                       + wind_strand("SwirlA", 0.0) + wind_strand("SwirlB", 3.14159) + wind_rings() + wind_lens()
                       + [wind_debris(), wind_flecks(), gust_crescents()],
                 impact=wind_impact(),
                 cast=cast_wind()),
    # 어둠: 검은 알 + 보랏빛 테 + 짙은 연기 — 터지면 둘레가 안으로 빨려 들고 고리가 오므라든 뒤 연기
    "Dark": dict(preview="#6B4FA0", look="검은 알과 보랏빛 테 · 짙은 연기 꼬리 · 빨려 드는 줄과 오므라드는 고리 뒤 짙은 덩이",
                 trail=dark_parts()[0], impact=dark_parts()[1], cast=dark_parts()[2]),
    # 빛: 짧고 굵은 흰 바늘 + 길에 남는 반짝임 — 터지면 방사 빛살 + 십자 섬광 + 떠도는 반짝임
    "Light": dict(preview="#F2D06B", look="짙은 호박 받침 위 흰 금빛 머리 · 금빛 꼬리와 반짝임 · 방사 빛살과 십자 섬광",
                 trail=light_parts()[0], impact=light_parts()[1], cast=light_parts()[2]),
}


def estimate(emitters):
    total = 0
    for e in emitters:
        if e["kind"] == "still":
            total += 1
        elif e["kind"] == "burst":
            total += int(e.get("count", 10))
        else:
            total += int(round(e.get("rate", 50.0) * e["lifetime"][1]))
    return total


def build(only=None):
    systems = {}
    rows = []
    for el, spec in ELEMENTS.items():
        if only and el not in only:
            continue
        for part in ("trail", "impact", "cast"):
            if part not in spec:      # 시전 섬광 칸이 없으면 연출 묶음이 공용 NS_Bolt_Cast 를 쓴다
                continue
            name = "NS_BoltEl_%s_%s" % (el, part.capitalize())
            systems[name] = {"_설명": "%s %s — %s" % (el, part, spec["look"]), "emitters": spec[part]}
        rows.append((el, estimate(spec["trail"]), estimate(spec["impact"]), estimate(spec.get("cast", [])), spec["look"]))
    doc = {"_설명": "Q298 속성 볼트 틀 — Scripts/MagicFX/bolt_elements.py 가 만든다(손으로 고치지 않는다). 머티리얼 MI_BoltEl_*(노출 되돌림).",
           "folder": FOLDER, "systems": systems}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print("사양 %s — 시스템 %d" % (os.path.relpath(OUT, ROOT), len(systems)))
    print("%-7s %6s %6s %6s  %s" % ("속성", "몸통", "터짐", "시전", "모양"))
    for el, t, i, c, look in rows:
        print("%-7s %6d %6d %6d  %s" % (el, t, i, c, look))
    return rows


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--only", default="")
    a = p.parse_args()
    build([x for x in a.only.split(",") if x] or None)

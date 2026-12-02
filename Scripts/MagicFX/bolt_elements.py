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


def u_def(lifetime):
    lo, hi = lifetime
    return "saturate((Particles.Lifetime - %s) / %s)" % (lo, max(hi - lo, 1e-4))


def em(name, kind, mi, lifetime, **kw):
    """사양 이미터 하나(spell_fx_spec 형식). kw: aligned · rate · count · size · disable · set · spawn · update · renderer."""
    e = {"name": name, "kind": kind, "mi": mi, "lifetime": list(lifetime)}
    e.update({k: v for k, v in kw.items() if v is not None})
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
              update=[col(k, alpha)], renderer=glow_sort(mi))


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


def smoke_puff(count=8, k=0.25, alpha=0.55, rise=70.0, life=(0.8, 1.3), size=(30.0, 90.0), name="Smoke"):
    return em(name, "burst", "El_Smoke", life, count=count, disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"], ["update", "GravityForce"]],
              set=[["update", "Drag", "Drag", {"float": 3.0}]],
              spawn=[["Particles.Velocity", "vec3", "Particles.Velocity * 0.35 + float3(0.0, 0.0, %s)" % rise]],
              update=[["Particles.SpriteSize", "vec2", "float2(1.0, 1.0) * (%s + %s * Particles.NormalizedAge)" % (size[0], size[1] - size[0])],
                      ["Particles.SpriteRotation", "float", "{U} * 360.0 + Particles.Age * 40.0"],
                      col(k, "%s * saturate((Particles.NormalizedAge - 0.0) / 0.15) * (1.0 - Particles.NormalizedAge)" % alpha)],
              renderer={"SortMode": "ViewDepth"})


def splash_crown():
    """물: 맞은 면에서 왕관처럼 튀어 올라 포물선으로 떨어지는 물방울."""
    life = (0.45, 0.8)
    return em("Crown", "burst", "El_Drop", life, aligned=True, count=40, size=[7.0, 12.0], disable=[["update", "ScaleSpriteSize"], ["update", "ScaleColor"]],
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


# ================================================================ 속성 표 — 색을 가려도 갈리는 모양 · 움직임
# trail = 몸통 칸(투사체에 붙음), impact = 터짐 칸. preview = 미리 보기 색(실제 색은 연출 묶음의 속성색).
ELEMENTS = {
    # 기본 공격: 가늘고 긴 하늘빛 바늘 하나 · 작은 별 섬광 + 얇은 고리 — 가장 단순한 기준
    "Basic": dict(preview="#CFE3FF", look="가늘고 긴 바늘 · 작은 별 섬광과 얇은 고리",
                  trail=[needle(9, 150, k=1.1), orb(16, k=1.0), motes(50, 1.2)],
                  impact=[flash(60), ring_wave(16, 130, 0.25), spark_burst(16)]),
    # 무속성(파크툼): 바늘 + 길에 줄지어 남는 작은 마법진 고리 · 터지면 맞은 면에 눕는 두 겹 마법진이 천천히 퍼짐
    "Arcane": dict(preview="#D9C68C", look="길에 남는 마법진 고리 사슬 · 맞은 면에 눕는 두 겹 마법진",
                   trail=[needle(12, 110, k=1.2), rune_rings(), orb(18, k=1.1)],
                   impact=[flash(50, k=1.0), ring_wave(20, 170, 0.6, flat=True, name="Rune1"),
                           ring_wave(10, 110, 0.6, flat=True, delay=0.25, name="Rune2"), rising_motes()]),
    # 불: 둥근 불덩이 + 위로 솟는 불꽃 혀 · 불티 — 터지면 불꽃이 피어 말려 오르고 연기
    "Fire": dict(preview="#E0582B", look="불덩이와 솟는 불꽃 혀 · 피어올라 말리는 불꽃과 연기",
                 trail=[orb(44, k=1.0, mi="El_GlowFlare", name="Ball"), orb(18, k=1.2), needle(20, 80, rate=60, k=1.0, mi="El_GlowStreak", name="Sheath"),
                        flame_tongues(), embers()],
                 impact=[flash(70, 0.1, k=1.5), fire_bloom(), spark_burst(24, speed=1.0, gravity=300.0, life=(0.4, 0.9), k=1.8, stretch=2.0, up=120.0, name="Embers"),
                         smoke_puff(8, k=0.2, alpha=0.5, rise=120.0)]),
    # 물: 물구슬 + 떨어지는 물방울 · 뒤에 남는 물결 고리 — 터지면 물방울 왕관 + 눕는 물결 고리 + 물안개
    "Water": dict(preview="#3A7BD5", look="물구슬과 떨어지는 물방울 · 물방울 왕관과 눕는 물결",
                  trail=[orb(30, k=1.4), needle(10, 60, rate=60, k=1.2), droplets(), wake_ring()],
                  impact=[splash_crown(), ring_wave(20, 180, 0.45, flat=True, name="Ripple"),
                          ring_wave(10, 120, 0.45, flat=True, delay=0.3, name="Ripple2"),
                          smoke_puff(6, k=1.2, alpha=0.25, rise=20.0, life=(0.5, 0.8), size=(20.0, 70.0), name="Mist")]),
    # 땅: 구르는 돌덩이 + 떨어지는 돌 조각 · 흙먼지 — 터지면 돌 조각이 튀어 무겁게 떨어지고 흙먼지가 낮게 퍼짐
    "Earth": dict(preview="#A0773F", look="구르는 돌덩이와 떨어지는 조각 · 튀어 떨어지는 돌과 낮은 흙먼지",
                  trail=[rock_body(), needle(22, 50, rate=50, k=0.9), grit_chunks(), dust_trail()],
                  impact=[debris(), smoke_puff(10, k=0.9, alpha=0.55, rise=10.0, life=(0.7, 1.1), size=(30.0, 130.0), name="Dust"),
                          spark_burst(14, speed=0.9, gravity=-900.0, k=1.2, stretch=1.6, name="Grit")]),
    # 바람: 심 없이 길 둘레를 감아 도는 바람결 + 길게 늘어진 옅은 띠 — 터지면 돌며 오르는 소용돌이
    "Wind": dict(preview="#7CC9A6", look="심 없이 감아 도는 바람결과 긴 옅은 띠 · 돌며 오르는 소용돌이",
                 trail=[wind_swirl("SwirlA", 0.0), wind_swirl("SwirlB", 3.14159), haze_bands(), orb(16, k=0.8, alpha="0.7", mi="El_GlowFlare")],
                 impact=[vortex("VortexA", 0.0), vortex("VortexB", 3.14159), ring_wave(30, 150, 0.4, k=0.7)]),
    # 어둠: 검은 알 + 보랏빛 테 + 짙은 연기 — 터지면 둘레가 안으로 빨려 들고 고리가 오므라든 뒤 연기
    "Dark": dict(preview="#6B4FA0", look="검은 알과 짙은 연기 · 안으로 빨려 드는 줄과 오므라드는 고리",
                 trail=[dark_smoke(), dark_core(), orb(44, k=1.6, alpha="0.9", name="Rim")],
                 impact=[implode(), implode("ImplodeSmoke", 10, 90.0, mi="El_Smoke", k=0.2, add="0.0"), shrink_ring(), late_puff()]),
    # 빛: 짧고 굵은 흰 바늘 + 길에 남는 반짝임 — 터지면 방사 빛살 + 십자 섬광 + 떠도는 반짝임
    "Light": dict(preview="#F2D06B", look="짧고 굵은 흰 바늘과 남는 반짝임 · 방사 빛살과 십자 섬광",
                  trail=[needle(26, 55, k=1.6), orb(30, k=1.4), glints()],
                  impact=[rays(260), cross_flare(320, 0, name="CrossH"), cross_flare(320, 90, name="CrossV"), flash(70, 0.2, k=1.5), sparkle_float()]),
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
        for part in ("trail", "impact"):
            name = "NS_BoltEl_%s_%s" % (el, part.capitalize())
            systems[name] = {"_설명": "%s %s — %s" % (el, part, spec["look"]), "emitters": spec[part]}
        rows.append((el, estimate(spec["trail"]), estimate(spec["impact"]), spec["look"]))
    doc = {"_설명": "Q298 속성 볼트 틀 — Scripts/MagicFX/bolt_elements.py 가 만든다(손으로 고치지 않는다). 머티리얼 MI_BoltEl_*(노출 되돌림).",
           "folder": FOLDER, "systems": systems}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print("사양 %s — 시스템 %d" % (os.path.relpath(OUT, ROOT), len(systems)))
    print("%-7s %6s %6s  %s" % ("속성", "몸통", "터짐", "모양"))
    for el, t, i, look in rows:
        print("%-7s %6d %6d  %s" % (el, t, i, look))
    return rows


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--only", default="")
    a = p.parse_args()
    build([x for x in a.only.split(",") if x] or None)

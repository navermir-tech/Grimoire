# 지면 색 변화(아트 톤 2차 2단계 나머지, 2026-12-01 — docs/art/art-tone-pass2.md 「지면 색 변화」): 지형 재질 M_Terrain_Dress 만 다시 짓고
# 풀(랜드스케이프 그래스) 메시 색을 올리브 · 황록 쪽으로 옮긴다. 랜드스케이프 · 풀 타입 자리는 그대로.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\terrain_tone.py" -unattended -nop4 -nosplash -nullrhi
# 값: Scripts/Terrain/dress_assets.py — TINT["Grass"] · Desaturate · DryGrassTint · LushTint · MossTint · PathEdge* (make_landscape_material).
import os
import sys

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Scripts", "Terrain"))
import dress_assets as DA  # noqa: E402

grass = DA.make_grass_type()                     # 풀 메시 색(올리브 · 마른 풀) · 크기 변화
m = DA.make_landscape_material(grass)
unreal.log(f"terrain_tone: {m.get_path_name()} 다시 지음")

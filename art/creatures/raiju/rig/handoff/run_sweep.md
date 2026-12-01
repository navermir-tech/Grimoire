# 라이쥬 달리기 다리 늘음 — 기존 도구 인자 30 판(생물 3D → 리깅 품질 넘김, 2026-12-02)

메인: 공용 스크립트는 고치지 않고 무게 · relax · 동작 인자로만. 걷기 120 · 달리기 450 cm/s, 꼬리 마디 뼈(blender_rig_tail_path) · 가운데 줄 무게(blender_rig_split_lr --midline 0.7) 그대로.

- 무게: cur = 지금 커밋(smooth 20) · s30 = --smooth 30 · col = --smooth 20 --column 3,5.5
- 동작: A1 = --gather 0.6 --hind-fwd walk=0.15,run=0.2(지금) · A2 = --gather 0.4 --hind-fwd run=0.3 · A3 = --gather 0.6 --hind-fwd run=0.35 (모두 --death-fold 0.8)
- relax: R1 = --rounds 6 · R2 = --rounds 10 --kernel 0.08,0.06,0.04,0.03 · R3 = --rounds 6 --ratio 1.6 --ring 5
- 덧붙임(col_A2 위): runonly = --actions run --rounds 10 · iters = --rounds 8 --iters 16 · wide = --rounds 8 --kernel 0.1,0.08,0.06,0.04

결과 — 달리기 다리 늘음 2.12 ~ 2.32(기준 2.0), 가장 나은 col_A2(2.12 · 찢어짐 0). 걸음 속도를 바꿔도 같음(앞다리를 크게 뻗는 달리기 자세 — 가슴 이음 가죽). 커밋된 몸은 cur_A1_R1(2.16).

```
== col_A1_R1 3/4 death 찢0 늘1.59 · idle 찢0 늘1.15 · run 찢0 늘2.16 · walk 찢0 늘1.85 · 
== col_A1_R2 3/4 death 찢0 늘1.57 · idle 찢0 늘1.14 · run 찢0 늘2.13 · walk 찢0 늘1.93 · 
== col_A1_R3 3/4 death 찢0 늘1.54 · idle 찢0 늘1.12 · run 찢0 늘2.16 · walk 찢0 늘1.85 · 
== col_A2_R1 3/4 death 찢0 늘1.57 · idle 찢0 늘1.15 · run 찢0 늘2.12 · walk 찢0 늘1.85 · 
== col_A2_R2 3/4 death 찢0 늘1.52 · idle 찢0 늘1.14 · run 찢0 늘2.15 · walk 찢0 늘1.81 · 
== col_A2_R3 3/4 death 찢0 늘1.54 · idle 찢0 늘1.12 · run 찢0 늘2.12 · walk 찢0 늘1.85 · 
== col_A3_R1 3/4 death 찢0 늘1.57 · idle 찢0 늘1.15 · run 찢0 늘2.18 · walk 찢0 늘1.85 · 
== col_A3_R2 3/4 death 찢0 늘1.56 · idle 찢0 늘1.14 · run 찢1 늘2.27 · walk 찢0 늘1.93 · 
== col_A3_R3 3/4 death 찢0 늘1.54 · idle 찢0 늘1.12 · run 찢0 늘2.18 · walk 찢0 늘1.85 · 
== cur_A1_R1 3/4 death 찢0 늘1.59 · idle 찢0 늘1.15 · run 찢0 늘2.16 · walk 찢0 늘1.78 · 
== cur_A1_R2 3/4 death 찢0 늘1.53 · idle 찢0 늘1.14 · run 찢0 늘2.15 · walk 찢0 늘1.85 · 
== cur_A1_R3 3/4 death 찢0 늘1.55 · idle 찢0 늘1.12 · run 찢0 늘2.16 · walk 찢0 늘1.78 · 
== cur_A2_R1 3/4 death 찢0 늘1.57 · idle 찢0 늘1.15 · run 찢0 늘2.15 · walk 찢0 늘1.78 · 
== cur_A2_R2 3/4 death 찢0 늘1.52 · idle 찢0 늘1.14 · run 찢1 늘2.17 · walk 찢0 늘1.83 · 
== cur_A2_R3 3/4 death 찢0 늘1.55 · idle 찢0 늘1.12 · run 찢0 늘2.15 · walk 찢0 늘1.78 · 
== cur_A3_R1 3/4 death 찢0 늘1.64 · idle 찢0 늘1.16 · run 찢0 늘2.24 · walk 찢0 늘1.83 · 
== cur_A3_R2 3/4 death 찢0 늘1.53 · idle 찢0 늘1.14 · run 찢1 늘2.32 · walk 찢0 늘1.85 · 
== cur_A3_R3 3/4 death 찢0 늘1.63 · idle 찢0 늘1.14 · run 찢0 늘2.24 · walk 찢0 늘1.83 · 
== s30_A1_R1 3/4 death 찢0 늘1.58 · idle 찢0 늘1.13 · run 찢2 늘2.19 · walk 찢0 늘1.78 · 
== s30_A1_R2 3/4 death 찢0 늘1.55 · idle 찢0 늘1.13 · run 찢2 늘2.27 · walk 찢0 늘1.82 · 
== s30_A1_R3 3/4 death 찢0 늘1.68 · idle 찢0 늘1.17 · run 찢2 늘2.15 · walk 찢0 늘1.89 · 
== s30_A2_R1 3/4 death 찢0 늘1.56 · idle 찢0 늘1.14 · run 찢2 늘2.14 · walk 찢0 늘1.77 · 
== s30_A2_R2 3/4 death 찢0 늘1.52 · idle 찢0 늘1.14 · run 찢2 늘2.26 · walk 찢0 늘1.81 · 
== s30_A2_R3 3/4 death 찢0 늘1.56 · idle 찢0 늘1.12 · run 찢2 늘2.14 · walk 찢0 늘1.77 · 
== s30_A3_R1 3/4 death 찢0 늘1.56 · idle 찢0 늘1.12 · run 찢2 늘2.22 · walk 찢0 늘1.76 · 
== s30_A3_R2 3/4 death 찢0 늘1.52 · idle 찢0 늘1.14 · run 찢2 늘2.32 · walk 찢0 늘1.80 · 
== s30_A3_R3 3/4 death 찢0 늘1.52 · idle 찢0 늘1.12 · run 찢2 늘2.22 · walk 찢0 늘1.76 · 
== col_A2_R1+runonly 3/4 run 찢0 늘2.12
== col_A2_R1+iters 3/4 run 찢0 늘2.12
== col_A2_R1+wide 3/4 run 찢1 늘2.23
```

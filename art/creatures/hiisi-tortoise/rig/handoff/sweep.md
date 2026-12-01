# HiisiTortoise — 리깅 넘김(생물 3D → 리깅 품질, 2026-12-02)

공용 차례(rigging-guide #new-species) 그대로 8 판(무게 heat/smooth × 땅 속도 둘 × 동작 손질 base/tune). 가장 나은 판 = SK_HiisiTortoise_set.glb · SK_HiisiTortoise_rigify.glb, 맞춤만 = SK_HiisiTortoise_fit.glb, 관절 그림 joints_side/front.png, 검사 시트 check_overview.jpg.

```
[sweep] HiisiTortoise weights heat: 실패(빈 뼈 열) — 건너뜀
[sweep] HiisiTortoise smooth_70_140_base 땅 속도 70/140 → 0/4 · walk=❌(늘음 2.21 · 찢어짐 6 · 파고듦 33.0) run=❌(늘음 2.53 · 찢어짐 9 · 파고듦 98.0) idle=❌(늘음 1.32 · 찢어짐 0 · 파고듦 34.0) death=❌(늘음 2.11 · 찢어짐 9 · 파고듦 0.0)
[sweep] HiisiTortoise smooth_70_140_tune 땅 속도 70/140 → 0/4 · walk=❌(늘음 2.2 · 찢어짐 6 · 파고듦 33.0) run=❌(늘음 2.55 · 찢어짐 8 · 파고듦 93.0) idle=❌(늘음 1.32 · 찢어짐 0 · 파고듦 34.0) death=❌(늘음 1.97 · 찢어짐 6 · 파고듦 0.0)
[sweep] HiisiTortoise smooth_50_110_base 땅 속도 50/110 → 0/4 · walk=❌(늘음 2.23 · 찢어짐 6 · 파고듦 73.0) run=❌(늘음 2.54 · 찢어짐 8 · 파고듦 98.0) idle=❌(늘음 1.32 · 찢어짐 0 · 파고듦 34.0) death=❌(늘음 2.11 · 찢어짐 9 · 파고듦 0.0)
[sweep] HiisiTortoise smooth_50_110_tune 땅 속도 50/110 → 0/4 · walk=❌(늘음 2.21 · 찢어짐 6 · 파고듦 73.0) run=❌(늘음 2.55 · 찢어짐 8 · 파고듦 93.0) idle=❌(늘음 1.32 · 찢어짐 0 · 파고듦 34.0) death=❌(늘음 1.97 · 찢어짐 6 · 파고듦 0.0)
[best] HiisiTortoise smooth_70_140_tune 땅 속도 walk 70 · run 140 → 0/4 · walk=❌(늘음 2.2 · 찢어짐 6 · 파고듦 33.0) run=❌(늘음 2.55 · 찢어짐 8 · 파고듦 93.0) idle=❌(늘음 1.32 · 찢어짐 0 · 파고듦 34.0) death=❌(늘음 1.97 · 찢어짐 6 · 파고듦 0.0)
```

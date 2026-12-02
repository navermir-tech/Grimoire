# Halcyon — 두 발 새 리깅 넘김(생물 3D → 리깅 품질, 2026-12-02)

rigging-guide #bird-rig 차례(맞춤 --legs bird → 무게 heat/smooth --joint-cap 0.3 → 동작 idle,walk,flap,glide --rest-fold → relax → rig_check), 걷기 속도 둘.

```
[fit] Halcyon Traceback (most recent call last):
[fit] Halcyon AttributeError: 'NoneType' object has no attribute 'y'
[fit] Halcyon [bird] 왼 다리 기둥: 조각 7 · 꼭대기 0.063 m
[fit] Halcyon [bird] 오 다리 기둥: 조각 7 · 꼭대기 0.063 m
[sweep] Halcyon weights heat: 실패(빈 뼈 열) — 건너뜀
[sweep] Halcyon weights smooth: 실패(빈 뼈 열) — 건너뜀
[sweep] Halcyon 결과 없음
```

맞춤 로그 끝:
```
Traceback (most recent call last):
  File "C:\dev\Grimoire\.claude\worktrees\creature-3d-r1-0a8a98\art\tools\blender_rig_bird.py", line 147, in <module>
AttributeError: 'NoneType' object has no attribute 'y'
[bird] 왼 다리 기둥: 조각 7 · 꼭대기 0.063 m
[bird] 오 다리 기둥: 조각 7 · 꼭대기 0.063 m
```

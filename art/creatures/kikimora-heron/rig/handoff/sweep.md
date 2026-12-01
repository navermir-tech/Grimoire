# KikimoraHeron — 두 발 새 리깅 넘김(생물 3D → 리깅 품질, 2026-12-02)

rigging-guide #bird-rig 차례(맞춤 --legs bird → 무게 heat/smooth --joint-cap 0.3 → 동작 idle,walk,flap,glide --rest-fold → relax → rig_check), 걷기 속도 둘.

```
[fit] KikimoraHeron [bird] 왼 다리 기둥: 조각 12 · 꼭대기 0.364 m
[fit] KikimoraHeron [bird] 오 다리 기둥: 조각 13 · 꼭대기 0.364 m
[fit] KikimoraHeron [bird] 왼 다리: ball (0.086, 0.028, 0.042) · ankle (0.067, 0.070, 0.336) · knee (0.072, -0.199, 0.655) · hip (0.061, -0.014, 0.840) · tip (0.121, -0.172, 0.007) · back (0.061, 0.188, 0.007)
[fit] KikimoraHeron [bird] 오 다리: ball (-0.082, 0.029, 0.042) · ankle (-0.071, 0.070, 0.336) · knee (-0.071, -0.199, 0.655) · hip (-0.060, -0.014, 0.840) · tip (-0.121, -0.172, 0.007) · back (-0.058, 0.195, 0.007)
[fit] KikimoraHeron [bird] 왼 날개: shoulder (0.133, 0.175, 0.715) · elbow (0.160, -0.055, 0.907) · wrist (nan, nan, nan) · tip (0.143, 0.114, 1.325)
[fit] KikimoraHeron [bird] 오 날개: shoulder (-0.133, 0.184, 0.722) · elbow (-0.169, -0.068, 0.881) · wrist (nan, nan, nan) · tip (-0.144, -0.032, 1.352)
[fit] KikimoraHeron [bird] 메시에서 센 다리 1 · 날개 2(몸통 폭 밖 덩어리) — 기대 다리 2 · 날개 2
[fit] KikimoraHeron [bird] ⚠ 다리 수가 2 가 아니다 — 시트 · Tripo 메시를 먼저 고친다(뼈대로 고칠 일이 아니다)
[fit] KikimoraHeron [bird] 뼈 32 · 다리 bird · 날개 2
[fit] KikimoraHeron Traceback (most recent call last):
[fit] KikimoraHeron ValueError: cannot convert float NaN to integer
[fit] KikimoraHeron Traceback (most recent call last):
[fit] KikimoraHeron RuntimeError: Error: Python: Traceback (most recent call last):
[fit] KikimoraHeron ValueError: cannot convert float NaN to integer
[fit] KikimoraHeron Error: Python: Traceback (most recent call last):
[sweep] KikimoraHeron weights heat: 실패(빈 뼈 열) — 건너뜀
[sweep] KikimoraHeron weights smooth: 실패(빈 뼈 열) — 건너뜀
[sweep] KikimoraHeron 결과 없음
```

맞춤 로그 끝:
```
[bird] 오 날개: shoulder (-0.133, 0.184, 0.722) · elbow (-0.169, -0.068, 0.881) · wrist (nan, nan, nan) · tip (-0.144, -0.032, 1.352)
[bird] 땅에 닿는 덩어리 1 → 발 1(왼 0 · 오 1): (-0.01, 0.01)
[bird] ⚠ 왼 · 오 발 수가 다르다(왼 0 · 오 1) — 시트 · Tripo 메시를 먼저 고친다
[bird] 메시에서 센 다리 1 · 날개 2(몸통 폭 밖 덩어리) — 기대 다리 2 · 날개 2
[bird] ⚠ 다리 수가 2 가 아니다 — 시트 · Tripo 메시를 먼저 고친다(뼈대로 고칠 일이 아니다)
[bird] 뼈 32 · 다리 bird · 날개 2
[bird] 뼈 열(대략) 빈 정점 0
Traceback (most recent call last):
ValueError: cannot convert float NaN to integer
Traceback (most recent call last):
  File "C:\dev\Grimoire\.claude\worktrees\creature-3d-r1-0a8a98\art\tools\blender_rig_bird.py", line 387, in <module>
RuntimeError: Error: Python: Traceback (most recent call last):
ValueError: cannot convert float NaN to integer
Error: Python: Traceback (most recent call last):
```

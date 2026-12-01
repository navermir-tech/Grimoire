# ThunderHawk — 두 발 새 리깅 넘김(생물 3D → 리깅 품질, 2026-12-02)

rigging-guide #bird-rig 차례(맞춤 --legs bird → 무게 heat/smooth --joint-cap 0.3 → 동작 idle,walk,flap,glide --rest-fold → relax → rig_check), 걷기 속도 둘.

```
[fit] ThunderHawk [bird] 왼 다리 기둥: 조각 11 · 꼭대기 0.440 m
[fit] ThunderHawk [bird] 오 다리 기둥: 조각 11 · 꼭대기 0.440 m
[fit] ThunderHawk [bird] 왼 다리: ball (0.248, -0.466, 0.054) · ankle (0.196, -0.254, 0.435) · knee (0.224, -0.602, 0.848) · hip (0.190, -0.363, 1.088) · tip (0.244, -0.730, 0.010) · back (0.249, -0.060, 0.010)
[fit] ThunderHawk [bird] 오 다리: ball (-0.246, -0.458, 0.054) · ankle (-0.205, -0.255, 0.435) · knee (-0.222, -0.603, 0.848) · hip (-0.188, -0.364, 1.088) · tip (-0.254, -0.734, 0.010) · back (-0.255, -0.061, 0.010)
[fit] ThunderHawk [bird] 왼 날개: shoulder (0.338, -0.051, 1.119) · elbow (0.983, 0.136, 0.998) · wrist (1.149, 0.458, 0.857) · tip (1.307, 1.065, 0.601)
[fit] ThunderHawk [bird] 오 날개: shoulder (-0.338, -0.022, 1.149) · elbow (-0.969, 0.180, 1.052) · wrist (-1.148, 0.501, 0.903) · tip (-1.364, 1.052, 0.592)
[fit] ThunderHawk [bird] 메시에서 센 다리 1 · 날개 2(몸통 폭 밖 덩어리) — 기대 다리 2 · 날개 2
[fit] ThunderHawk [bird] ⚠ 다리 수가 2 가 아니다 — 시트 · Tripo 메시를 먼저 고친다(뼈대로 고칠 일이 아니다)
[fit] ThunderHawk [bird] 뼈 32 · 다리 bird · 날개 2
[sweep] ThunderHawk weights heat: 실패(빈 뼈 열) — 건너뜀
[sweep] ThunderHawk smooth_90 땅 속도 90 → 2/4 · idle=✅(늘음 1.31 · 찢어짐 0 · 파고듦 0.0 mm) walk=✅(늘음 1.81 · 찢어짐 0 · 파고듦 18.0 mm) flap=❌(늘음 1.87 · 찢어짐 12 · 파고듦 0.0 mm · 찢어짐) glide=❌(늘음 1.87 · 찢어짐 10 · 파고듦 0.0 mm · 찢어짐)
[sweep] ThunderHawk smooth_70 땅 속도 70 → 1/4 · idle=✅(늘음 1.31 · 찢어짐 0 · 파고듦 0.0 mm) walk=❌(늘음 1.94 · 찢어짐 2 · 파고듦 19.0 mm · 찢어짐) flap=❌(늘음 1.87 · 찢어짐 12 · 파고듦 0.0 mm · 찢어짐) glide=❌(늘음 1.87 · 찢어짐 10 · 파고듦 0.0 mm · 찢어짐)
[best] ThunderHawk smooth_90 걷기 땅 속도 90 → 2/4 · idle=✅(늘음 1.31 · 찢어짐 0 · 파고듦 0.0 mm) walk=✅(늘음 1.81 · 찢어짐 0 · 파고듦 18.0 mm) flap=❌(늘음 1.87 · 찢어짐 12 · 파고듦 0.0 mm · 찢어짐) glide=❌(늘음 1.87 · 찢어짐 10 · 파고듦 0.0 mm · 찢어짐)
```

맞춤 로그 끝:
```
[bird] 왼 다리 기둥: 조각 11 · 꼭대기 0.440 m
[bird] 오 다리 기둥: 조각 11 · 꼭대기 0.440 m
[bird] 왼 다리: ball (0.248, -0.466, 0.054) · ankle (0.196, -0.254, 0.435) · knee (0.224, -0.602, 0.848) · hip (0.190, -0.363, 1.088) · tip (0.244, -0.730, 0.010) · back (0.249, -0.060, 0.010)
[bird] 오 다리: ball (-0.246, -0.458, 0.054) · ankle (-0.205, -0.255, 0.435) · knee (-0.222, -0.603, 0.848) · hip (-0.188, -0.364, 1.088) · tip (-0.254, -0.734, 0.010) · back (-0.255, -0.061, 0.010)
[bird] 왼 날개: shoulder (0.338, -0.051, 1.119) · elbow (0.983, 0.136, 0.998) · wrist (1.149, 0.458, 0.857) · tip (1.307, 1.065, 0.601)
[bird] 오 날개: shoulder (-0.338, -0.022, 1.149) · elbow (-0.969, 0.180, 1.052) · wrist (-1.148, 0.501, 0.903) · tip (-1.364, 1.052, 0.592)
[bird] 땅에 닿는 덩어리 1 → 발 1(왼 0 · 오 1): (-0.01, -0.44)
[bird] ⚠ 왼 · 오 발 수가 다르다(왼 0 · 오 1) — 시트 · Tripo 메시를 먼저 고친다
[bird] 메시에서 센 다리 1 · 날개 2(몸통 폭 밖 덩어리) — 기대 다리 2 · 날개 2
[bird] ⚠ 다리 수가 2 가 아니다 — 시트 · Tripo 메시를 먼저 고친다(뼈대로 고칠 일이 아니다)
[bird] 뼈 32 · 다리 bird · 날개 2
[bird] 뼈 열(대략) 빈 정점 0
[bird] 저장 C:\Users\hej29\AppData\Local\Temp\claude\2b6b44a44b9ec088\7fbf4f9f-a750-45b6-b092-c634a5b97c9d\scratchpad\rig\thunder-hawk\rig.glb
```

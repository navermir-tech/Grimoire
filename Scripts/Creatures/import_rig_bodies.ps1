# 리깅 몸을 모두 다시 가져온다(리깅 품질 — docs/art/rigging-guide.md 「언리얼 전 · 후」). import_creature_rig.py 를 몸마다 두 번(① 가져오기 ② LOD · 재질),
# 젬냥은 gemew_rig_check.py import · setup. 성능 측정(measure.ps1)이 돌면 시작하지 않는다.
#
#   powershell -File Scripts\Creatures\import_rig_bodies.ps1 [-Only BlackDog,Gemew] [-Clean HiisiTortoise,Afanc]
#   -Clean: 그 몸의 가져오기 폴더를 먼저 지운다(뼈 위계가 달라져 스켈레톤 병합이 안 될 때 — delete_rig_folder.py)
#   -BoundsOnly: 다시 가져오지 않고 이미 가져온 몸의 경계만 표의 BoundsExt("가로,위" cm — art/tools/rig_pose_bounds.py 가 낸 값)로 다시 넓힌다(LOD 거리도 다시 셈)
param([string]$Only = "", [string]$Clean = "", [switch]$BoundsOnly)

$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Cmd = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Project = Join-Path $Root "Grimoire.uproject"
# 성능 측정(measure.ps1)이 돌면 시작하지 않는다. 다른 세션의 언리얼과는 같이 떠도 된다(메인 2026-12-02 — 측정만 아니면)
$Busy = @(Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'measure' -and $_.Name -match 'powershell|pwsh' -and $_.ProcessId -ne $PID })
if ($Busy.Count) { Write-Output "[import_rig_bodies] 성능 측정이 돈다 — 멈춤"; exit 2 }

$C = "/Game/Grimoire/Creatures"
# SpeciesMI = 1: 리깅 GLB 가 생물 3D 의 SM_<종>.glb 에서 와 UV 가 같다 → 슬롯 MI_<종>_Set = MI_<종>(마법 층 포함)의 자식 · 덮어쓴 값 없음(메인 2026-12-02 — 슬롯 바꾸기는 파이썬에서 저장 안 됨)
$Bodies = @(
	@{ Name = "BlackDog"; Glb = "art\creatures\black-dog\rig\SK_BlackDog_set.glb"; Dest = "BlackDog/Rig"; Species = "BlackDog"; MI = "MI_BlackDog_Set" },
	@{ Name = "Jackalope"; Glb = "art\creatures\jackalope\rig\SK_Jackalope_set.glb"; Dest = "Jackalope/Rig"; Species = "Jackalope"; MI = "MI_Jackalope_Set" },
	@{ Name = "JackalopeF"; Glb = "art\creatures\jackalope\rig\SK_Jackalope_setF.glb"; Dest = "Jackalope/Rig"; Species = "Jackalope"; MI = "MI_Jackalope_SetF";
		Share = "$C/Jackalope/Rig/SK_Jackalope_set/SkeletalMeshes/SK_Jackalope_set_Skeleton" },
	@{ Name = "FoxSet"; BoundsExt = "40,5"; Glb = "art\creatures\foxfire-fox\rig\SK_FoxfireFox_set.glb"; Dest = "FoxfireFox/Rig"; Species = "FoxfireFox"; MI = "MI_FoxfireFox_Set" },
	# 페리톤 두 발 새(리깅 품질 3 판) — 성별 정점 마스크가 없어 부풀림 끔, 종 데이터에는 아직 안 걸음
	@{ Name = "Peryton"; BoundsExt = "85,120"; Glb = "art\creatures\peryton\rig\SK_Peryton_set.glb"; Dest = "Peryton/Rig"; Species = "Peryton"; Puff = "0"; SpeciesMI = "1" },
	# 남은 16종 네발(생물 3D 2026-12-02 — rigging-guide #new-species) — 성별 정점 마스크 없음, 종 데이터 아직 없음. SpeciesMI 가 슬롯마다 같은 이름의 정적 메시 MI 를 부모로(라이쥬 꼬리 = MI_Raiju_Tail — rig_extra_slots.py 는 이제 안 씀, 리깅 품질 4 판)
	@{ Name = "Baku"; Glb = "art\creatures\baku\rig\SK_Baku_set.glb"; Dest = "Baku/Rig"; Species = "Baku"; Puff = "0"; SpeciesMI = "1" },
	@{ Name = "DryadStag"; Glb = "art\creatures\dryad-stag\rig\SK_DryadStag_set.glb"; Dest = "DryadStag/Rig"; Species = "DryadStag"; Puff = "0"; SpeciesMI = "1" },
	@{ Name = "KudaFox"; Glb = "art\creatures\kuda-fox\rig\SK_KudaFox_set.glb"; Dest = "KudaFox/Rig"; Species = "KudaFox"; Puff = "0"; SpeciesMI = "1" },
	@{ Name = "Raiju"; Glb = "art\creatures\raiju\rig\SK_Raiju_set.glb"; Dest = "Raiju/Rig"; Species = "Raiju"; Puff = "0"; SpeciesMI = "1" },
	# 리깅 품질 4 판 — 천둥새 · 할시온(새, 종 데이터 없음) · 카르키노스(게) — RigBody 에 걸지 않음
	@{ Name = "Thunderbird"; BoundsExt = "830,530"; Glb = "art\creatures\thunderbird\rig\SK_Thunderbird_set.glb"; Dest = "Thunderbird/Rig"; Species = "Thunderbird"; Puff = "0"; SpeciesMI = "1" },
	@{ Name = "Halcyon"; BoundsExt = "20,25"; Glb = "art\creatures\halcyon\rig\SK_Halcyon_set.glb"; Dest = "Halcyon/Rig"; Species = "Halcyon"; Puff = "0"; SpeciesMI = "1" },
	@{ Name = "Karkinos"; Glb = "art\creatures\karkinos\rig\SK_Karkinos_set.glb"; Dest = "Karkinos/Rig"; Species = "Karkinos"; Puff = "0"; SpeciesMI = "1" },
	# 다리 없는 몸 셋(blender_rig_body.py) — 유리 겉껍질(SM_LouCarcolhShell · SM_StormJellyBell)은 shell · bell 뼈 소켓에 붙인다(종 BP 몫)
	@{ Name = "Siren"; Glb = "art\creatures\siren\rig\SK_Siren_set.glb"; Dest = "Siren/Rig"; Species = "Siren"; Puff = "0"; SpeciesMI = "1" },
	@{ Name = "LouCarcolh"; Glb = "art\creatures\lou-carcolh\rig\SK_LouCarcolh_set.glb"; Dest = "LouCarcolh/Rig"; Species = "LouCarcolh"; Puff = "0"; SpeciesMI = "1" },
	@{ Name = "StormJelly"; Glb = "art\creatures\storm-jelly\rig\SK_StormJelly_set.glb"; Dest = "StormJelly/Rig"; Species = "StormJelly"; Puff = "0"; SpeciesMI = "1" },
	# 생물 3D 새 메시(0eb4b426 — 늪새 발가락 · 번개매 정강이 사이 떼기, 아팡크 · 오초 선 자세 3 판) 위에 다시 맞춤
	@{ Name = "KikimoraHeron"; BoundsExt = "75,55"; Glb = "art\creatures\kikimora-heron\rig\SK_KikimoraHeron_set.glb"; Dest = "KikimoraHeron/Rig"; Species = "KikimoraHeron"; Puff = "0"; SpeciesMI = "1" },
	@{ Name = "ThunderHawk"; BoundsExt = "130,125"; Glb = "art\creatures\thunder-hawk\rig\SK_ThunderHawk_set.glb"; Dest = "ThunderHawk/Rig"; Species = "ThunderHawk"; Puff = "0"; SpeciesMI = "1"; FeatherTint = "0.45"; FeatherRough = "1.35"; Lods = "art/creatures/thunder-hawk/rig/SK_ThunderHawk_set_lod1.glb;art/creatures/thunder-hawk/rig/SK_ThunderHawk_set_lod2.glb;art/creatures/thunder-hawk/rig/SK_ThunderHawk_set_lod3.glb"; LodDist = "12,30,60" },  # 깃 카드 회색 곱(QA-RIG-071 — rigging-guide 「번개매 언리얼」)
	@{ Name = "Erdhenne"; BoundsExt = "35,5"; Glb = "art\creatures\erdhenne\rig\SK_Erdhenne_set.glb"; Dest = "Erdhenne/Rig"; Species = "Erdhenne"; Puff = "0"; SpeciesMI = "1"; OwnSlots = "ErdhenneStones=/Game/Grimoire/Creatures/Erdhenne/SM_ErdhenneStones/Materials/M_ErdhenneStones" },  # 흙닭 게임 종(12-03) — 뼈 37 · 동작 다섯(idle · walk · run · wingflap · death). 뜬 돌 셋은 따로 리깅: stone_ring(머리 자식 · 변형 없음) 아래 stone_1 ~ 3(가중치 1) · 슬롯 ErdhenneStones(art/tools/blender_rig_rigid_parts.py). breast(가슴뼈)
	@{ Name = "Wolpertinger"; BoundsExt = "20,15"; Glb = "art\creatures\wolpertinger\rig\SK_Wolpertinger_set.glb"; Dest = "Wolpertinger/Rig"; Species = "Wolpertinger"; Puff = "0"; SpeciesMI = "1" },  # 볼퍼팅어 막 7 판 세트(뼈 41 · 동작 9) — 슬롯 둘: 몸 → MI_Wolpertinger_Set, WolpertingerMembrane → MI_Wolpertinger_Membrane_Set(정적 메시 MI_Wolpertinger_Membrane 의 자식)
	@{ Name = "Kelpie"; BoundsExt = "150,10"; Glb = "art\creatures\kelpie\rig\SK_Kelpie_set.glb"; Dest = "Kelpie/Rig"; Species = "Kelpie"; Puff = "0"; SpeciesMI = "1" },  # 켈피 리깅 몸(12-04) — Rigify 뼈 31 · 동작 다섯(idle · walk · trot · run · death). 죽기가 옆으로 누워 가로 경계 150
	@{ Name = "Mandrake"; BoundsExt = "30,0"; Glb = "art\creatures\mandrake\rig\SK_Mandrake_set.glb"; Dest = "Mandrake/Rig"; Species = "Mandrake"; Puff = "0"; SpeciesMI = "1" },  # 맨드레이크 리깅 몸(12-04) — 두 발 사람 꼴 뼈 30(blender_rig_biped.py) · 동작 넷(idle · walk · run · death). 죽기가 뒤로 26 cm 눕는다 → 가로 30. 위는 0 — 묻힘 깊이가 경계 높이 × SinkRatio 라 위를 넓히면 묻히는 깊이가 달라진다
	@{ Name = "HillBoar"; BoundsExt = "135,5"; Glb = "art\creatures\hill-boar\rig\SK_HillBoar_set.glb"; Dest = "HillBoar/Rig"; Species = "HillBoar"; Puff = "0"; SpeciesMI = "1" },  # 구릉 멧돼지 리깅 몸(12-04) — Rigify 네발 뼈 31 · 동작 넷(idle · walk · run · death) · 면 4만(--weld-first)
	@{ Name = "Barometz"; BoundsExt = "85,5"; Glb = "art\creatures\barometz\rig\SK_Barometz_set.glb"; Dest = "Barometz/Rig"; Species = "Barometz"; Puff = "0"; SpeciesMI = "1" },  # 바로메츠 양 리깅 몸(12-04) — Rigify 네발 뼈 31 · 동작 넷(idle · walk · run · death) · 면 4만(--weld-first) · 꼬리 --tail-min-z 0.55
	@{ Name = "Unicorn"; BoundsExt = "275,120"; Glb = "art\creatures\ruin-guardian\rig\SK_Unicorn_set.glb"; Dest = "Unicorn/Rig"; Species = "Unicorn"; Puff = "0"; SpeciesMI = "1" },  # 유니콘(유적 수호자) 리깅 몸(12-04) — Rigify 네발 뼈 31 + 뿔 뼈 horn · 동작 12(idle · walk · trot · run · death · sleep · wake · tired · beam · chargeup · charge · stomp). 쓰러짐이 옆으로 2.7 m · 앞발 들기가 위로 1.2 m 나가 경계 275,120
	@{ Name = "Afanc"; Glb = "art\creatures\afanc\rig\SK_Afanc_set.glb"; Dest = "Afanc/Rig"; Species = "Afanc"; Puff = "0"; SpeciesMI = "1" },
	@{ Name = "Otso"; Glb = "art\creatures\otso\rig\SK_Otso_set.glb"; Dest = "Otso/Rig"; Species = "Otso"; Puff = "0"; SpeciesMI = "1" },
	@{ Name = "HiisiTortoise"; Glb = "art\creatures\hiisi-tortoise\rig\SK_HiisiTortoise_set.glb"; Dest = "HiisiTortoise/Rig"; Species = "HiisiTortoise"; Puff = "0"; SpeciesMI = "1" }
)
function Invoke-Py([string]$Script, [string]$Pattern = "import_creature_rig:|gemew_rig_check:|Error.*\.py|Traceback") {
	& $Cmd $Project -run=pythonscript -script="$Root\Scripts\Creatures\$Script" -unattended -nop4 -nosplash -nullrhi 2>&1 |
		Select-String $Pattern | Select-Object -Last 6 | ForEach-Object { "  $_" }
}
if ($Clean) {
	$Del = @($Bodies | Where-Object { $Clean.Split(",") -contains $_.Name } | ForEach-Object { "$C/$($_.Dest)/" + [IO.Path]::GetFileNameWithoutExtension($_.Glb) })
	$env:GRIM_RIG_DELETE = $Del -join ";"
	Write-Output "[import_rig_bodies] 지움 $($env:GRIM_RIG_DELETE)"
	& $Cmd $Project -run=pythonscript -script="$Root\Scripts\Creatures\delete_rig_folder.py" -unattended -nop4 -nosplash -nullrhi 2>&1 | Select-String "delete_rig_folder:" | ForEach-Object { "  $_" }
}
foreach ($B in $Bodies) {
	if ($Only -and -not ($Only.Split(",") -contains $B.Name)) { continue }
	Write-Output "[import_rig_bodies] $($B.Name)"
	foreach ($k in "GRIM_RIG_GLB", "GRIM_RIG_DEST", "GRIM_RIG_SPECIES", "GRIM_RIG_MI", "GRIM_RIG_SHARE_SKELETON", "GRIM_RIG_SKIP_IMPORT", "GRIM_RIG_PUFF", "GRIM_RIG_SPECIES_MI", "GRIM_RIG_FEATHER_TINT", "GRIM_RIG_FEATHER_ROUGH", "GRIM_RIG_BOUNDS_EXT", "GRIM_RIG_BOUNDS_ONLY", "GRIM_RIG_LODS", "GRIM_RIG_LOD_DIST", "GRIM_RIG_OWN_SLOTS") { Remove-Item "Env:$k" -ErrorAction SilentlyContinue }
	$env:GRIM_RIG_GLB = Join-Path $Root $B.Glb; $env:GRIM_RIG_DEST = $B.Dest; $env:GRIM_RIG_SPECIES = $B.Species; $env:GRIM_RIG_MI = $B.MI
	if ($B.Puff) { $env:GRIM_RIG_PUFF = $B.Puff }
	if ($B.SpeciesMI) { $env:GRIM_RIG_SPECIES_MI = "1" }  # 슬롯 MI = MI_<종> 의 자식(같은 SM_<종>.glb · 같은 UV — 리깅 품질 몸)
	if ($B.OwnSlots) { $env:GRIM_RIG_OWN_SLOTS = $B.OwnSlots }  # 따로 리깅한 그 종만의 부위 슬롯은 제 재질을 부모로(흙닭 뜬 돌 — 몸 MI 를 물려받으면 몸 텍스처가 입혀진다)
	if ($B.FeatherTint) { $env:GRIM_RIG_FEATHER_TINT = $B.FeatherTint }
	if ($B.FeatherRough) { $env:GRIM_RIG_FEATHER_ROUGH = $B.FeatherRough }
	if ($B.Lods) { $env:GRIM_RIG_LODS = (($B.Lods.Split(";") | ForEach-Object { Join-Path $Root $_ }) -join ";") }  # 블렌더 LOD 메시(깃 뼈 덜기 — rigging-guide 「깃 뼈 줄이기」)
	if ($B.LodDist) { $env:GRIM_RIG_LOD_DIST = $B.LodDist }
	if ($B.BoundsExt) { $env:GRIM_RIG_BOUNDS_EXT = $B.BoundsExt }  # 나는 · 죽는 동작이 쉰 자세 상자 밖으로 나가는 만큼(그림자 조각 — rigging-guide 「경계 넓히기」)
	if ($BoundsOnly) {
		if (-not $B.BoundsExt) { Write-Output "  BoundsExt 없음 — 건너뜀"; continue }
		$env:GRIM_RIG_SKIP_IMPORT = "1"; $env:GRIM_RIG_BOUNDS_ONLY = "1"
		Invoke-Py "import_creature_rig.py" "import_creature_rig: (경계|LOD 거리)|Error.*\.py|Traceback"
		continue
	}
	Invoke-Py "import_creature_rig.py"
	$env:GRIM_RIG_SKIP_IMPORT = "1"
	if ($B.Share) { $env:GRIM_RIG_SHARE_SKELETON = $B.Share }
	Invoke-Py "import_creature_rig.py"
}
if (-not $BoundsOnly -and (-not $Only -or ($Only.Split(",") -contains "Gemew"))) {
	Write-Output "[import_rig_bodies] Gemew"
	foreach ($ph in "import", "setup") { $env:GRIM_GEMEW_RIG_PHASE = $ph; Invoke-Py "gemew_rig_check.py" }
}
Write-Output "[import_rig_bodies] 끝"

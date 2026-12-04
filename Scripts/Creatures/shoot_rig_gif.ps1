# 리깅 확인 맵(L_RigCheck — build_rig_check_map.py) 자리마다 동작 한 주기를 프레임으로 찍는다 — docs/art/rigging-guide.md 「언리얼 전 · 후」.
# 시간을 늦춰(slomo) 1.2 초마다 한 장씩 -Frames 장 = 동작 한 주기. 프레임은 Saved/RigCheck/frames/<Tag>[-night]/<자리>_<번호>.png,
# 전 · 후를 나란히 이은 GIF 는 Scripts/Creatures/make_rig_gif.py 가 만든다.
#
#   powershell -File Scripts\Creatures\shoot_rig_gif.ps1 -Tag before [-Night] [-Only BlackDogWalk,FoxRun] [-View cam34]
# 한 종 맵(build_rig_check_map.py 의 GRIM_RIG_MAP)을 실제 속도로: -Map L_RigCheckTH -View gfront,gside,g34 -Fps 60
#   -Fps: 자리마다 장 수 = 동작 길이 × Fps(게임 시간으로 1/Fps 초마다 한 장 — 실제 속도 GIF), 보기가 여럿이면 <자리>-<보기>_<번호>.png
param(
	[string]$Tag = "now",
	[switch]$Night,
	[string]$Only = "",
	[string]$View = "cam",
	[int]$Frames = 10,
	[double]$Every = 1.2,
	[int]$Start = 20,
	[int]$ResX = 960,
	[int]$ResY = 540,
	[string]$Map = "L_RigCheck",
	[double]$Fps = 0,
	[string]$FpsBy = "",   # 자리마다 다른 Fps — "ThunderHawkIdle=15,ThunderHawkGlide=30"
	[string]$Dolly = "",   # "400,7000,90": 보기 방향으로 카메라를 400 → 7000 cm 물리며 90 장(가로 90° 그대로 — LOD 가 바뀌는 순간 튐 보기, rigging-guide 「깃 뼈 줄이기」)
	[int]$DollyFov = 90,   # 돌리 카메라 가로 시야(게임 카메라는 85 — LOD 바뀌는 거리 재기)
	[double]$AimZ = 157,   # 물릴 때 겨누는 새 가운데 높이(cm)
	[string]$Extra = "",   # 게임 뜬 뒤(2 초) 넣을 콘솔 명령, ; 로 나눔 — "ShowFlag.Specular 0;ShowFlag.StaticMeshes 0"(흰 점 가르기 — rigging-guide 「흰 점」)
	[string]$Passes = ""   # 한 프로세스에서 여러 갈래: "이름:켜는 명령;…:끄는 명령;…" 를 / 로 이음 — 갈래마다 켜고 모든 자리 · 보기를 찍고 끔.
	                       # 프레임은 <Tag>[-…]/<갈래>-<자리>-<보기>_<번호>.png. 예 "lit::/nospec:ShowFlag.Specular 0:ShowFlag.Specular 2"
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$LogDir = Join-Path $Root "Saved\QA"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
$Sub = $Tag + $(if ($Night) { "-night" } else { "" }) + $(if ($View -ne "cam") { "-" + ($View -replace ",", "+") } else { "" })
$FrameDir = Join-Path $Root "Saved\RigCheck\frames\$Sub"
New-Item -ItemType Directory -Force $LogDir, $FrameDir | Out-Null
Get-ChildItem $FrameDir -Filter *.png -ErrorAction SilentlyContinue | Remove-Item
$Log = Join-Path $LogDir "shoot-rig-gif.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$StFile = if ($Map -eq "L_RigCheck") { "stations.json" } else { "stations-$Map.json" }
$Stations = Get-Content (Join-Path $Root "Saved\RigCheck\$StFile") -Raw -Encoding UTF8 | ConvertFrom-Json
$Views = $View.Split(",") | ForEach-Object { $_.Trim() }
if ($Only) { $Names = $Only.Split(",") | ForEach-Object { $_.Trim() }; $Stations = @($Stations | Where-Object { $Names -contains $_.name }) }

$Cmds = @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000", "r.MotionBlurQuality 0")
foreach ($X in ($Extra.Split(";") | Where-Object { $_.Trim() })) { $Cmds += "Grim.At 2 $($X.Trim())" }
if ($Dolly) {
	$D0, $D1, $DN = $Dolly.Split(",") | ForEach-Object { [double]$_ }
}
$T = $Start
$Shots = @()
$PassList = @($Passes.Split("/") | Where-Object { $_.Trim() } | ForEach-Object { $p = $_.Split(":"); [pscustomobject]@{ Name = $p[0].Trim(); On = $(if ($p.Count -gt 1) { $p[1] } else { "" }); Off = $(if ($p.Count -gt 2) { $p[2] } else { "" }) } })
if ($PassList.Count -eq 0) { $PassList = @([pscustomobject]@{ Name = ""; On = ""; Off = "" }) }
foreach ($Pa in $PassList) {
foreach ($X in ($Pa.On.Split(";") | Where-Object { $_.Trim() })) { $Cmds += "Grim.At $T $($X.Trim())" }
if ($Pa.On) { $T += 2 }
foreach ($S in $Stations) {
  foreach ($V in $Views) {
	$C = $S.$V
	$Cmds += ("Grim.At {0} Grim.Cam {1:F0} {2:F0} {3:F0} {4:F1} {5:F1} {6:F0}" -f $T, $C.x, $C.y, $C.z, $C.pitch, $C.yaw, $C.fov)
	$T += 4   # 스트리밍이 가라앉게
	if ($Dolly) {
		# 새 가운데 = (gfront.x, gside.y). 보기 방향(yaw) 반대로 물림 — 거리는 등비(가까이 촘촘)
		$Pre = if ($Views.Count -gt 1) { "$($S.name)-$V" } else { $S.name }
		if ($Pa.Name) { $Pre = "$($Pa.Name)-$Pre" }
		$Cx = $S.gfront.x   # 새 가운데 x — 한 종 맵은 자리마다 x 가 다르다(대각선, build_rig_check_map.py)
		$Yr = $C.yaw * [Math]::PI / 180
		for ($i = 0; $i -lt $DN; $i++) {
			$Dd = $D0 * [Math]::Pow($D1 / $D0, $i / [Math]::Max(1, $DN - 1))
			$X = $Cx - [Math]::Cos($Yr) * $Dd; $Y = $S.gside.y - [Math]::Sin($Yr) * $Dd
			$Pt = [Math]::Atan2($AimZ - $C.z, $Dd) * 180 / [Math]::PI
			$Cmds += ("Grim.At {0} Grim.Cam {1:F0} {2:F0} {3:F0} {4:F2} {5:F1} {6}" -f $T, $X, $Y, $C.z, $Pt, $C.yaw, $DollyFov)
			$Cmds += ("Grim.At {0} shot" -f ($T + 0.35))
			$Shots += "${Pre}_$('{0:D3}' -f $i)"
			$T += $Every
		}
		continue
	}
	$F = $Fps
	foreach ($kv in ($FpsBy.Split(",") | Where-Object { $_ -match "=" })) { $fk, $fv = $kv.Split("="); if ($S.name -eq $fk.Trim()) { $F = [double]$fv } }  # $v 는 $V(보기)와 같은 변수(대소문자 무시)
	$N = if ($F -gt 0) { [int][Math]::Ceiling($S.length * $F) } else { $Frames }
	# 한 장 사이 게임 시간 = 동작 길이 ÷ 장 수 → 늦춤 = 그 시간 ÷ 실제 간격
	$Slomo = [Math]::Max(0.005, $S.length / $N / $Every)
	$Cmds += ("Grim.At {0} slomo {1:F4}" -f $T, $Slomo)
	$T += 1
	$Pre = if ($Views.Count -gt 1) { "$($S.name)-$V" } else { $S.name }
	if ($Pa.Name) { $Pre = "$($Pa.Name)-$Pre" }
	for ($i = 0; $i -lt $N; $i++) {
		$Cmds += "Grim.At $T shot"
		$Shots += "${Pre}_$('{0:D3}' -f $i)"
		$T += $Every
	}
	$Cmds += "Grim.At $T slomo 1"
	$T += 1
  }
}
foreach ($X in ($Pa.Off.Split(";") | Where-Object { $_.Trim() })) { $Cmds += "Grim.At $T $($X.Trim())" }
if ($Pa.Off) { $T += 1 }
}
$Cmds += "Grim.At $($T + 2) quit"
$Cmds = $Cmds -join ","

$Before = Get-Date
$MapPath = "/Game/Grimoire/Maps/$Map" + $(if ($Night) { "_Night" } else { "" })
$GameArgs = @("`"$Project`"", $MapPath, "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
$CmdLen = ($GameArgs -join " ").Length + $Exe.Length
if ($CmdLen -gt 32000) {
	# Windows 명령 줄 한도 32,767 자 — 넘으면 게임이 뜨지도 않고(로그 없음) 스크린숏 0 장(돌리 2 자리 × 2 보기 × 90 장, 12-03) → -Only · -View 를 나눠 부른다
	Write-Output "[FAIL] 명령 줄 $CmdLen 자 > 32,000 — 자리 · 보기를 나눠 다시"
	exit 1
}
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "[리깅 GIF] $($Shots.Count) 장, 약 $([int]($T + 10)) 초 뒤 끝남(PID $($Game.Id))"
# 끝날 때까지 기다린다 — 강제로 끊지 않는다. 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3(wait_unreal.ps1)
. (Join-Path $PSScriptRoot "wait_unreal.ps1")
$Since = Get-Date
$Deadline = $Since.AddSeconds([Math]::Max(600, 3 * ($T + 60)))
# 도는 동안 게임 프로세스 최대 작업 집합 · 최대 커밋(private bytes) — 맵별 메모리 문턱을 정하는 숫자(12-03 메인)
$PeakWs = 0; $PeakPriv = 0
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) {
	try { $Game.Refresh(); $PeakWs = [Math]::Max($PeakWs, $Game.PeakWorkingSet64); $PeakPriv = [Math]::Max($PeakPriv, $Game.PrivateMemorySize64) } catch {}
	Start-Sleep -Seconds 2
}
if (-not $Game.HasExited) { Write-GrimUnrealStuck $Game $Since ($T + 60) $Log "리깅 GIF"; exit 3 }
Write-Output ("[리깅 GIF] 메모리: 최대 작업 집합 {0:N0} MB · 최대 커밋 {1:N0} MB" -f ($PeakWs / 1MB), ($PeakPriv / 1MB))

$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
$Failed = 0
if ($Pngs.Count -ne $Shots.Count) {
	# 스크린숏이 중간에서 빠지면 뒤 장들의 이름이 밀린다(늪새 밤 근접 끝 칸에 페리톤이 찍힘 — 2026-12-02) → 한 장도 옮기지 않고 실패
	Write-Output "[FAIL] 스크린숏 $($Pngs.Count) 장 ≠ 바란 $($Shots.Count) 장 — 이름이 밀릴 수 있어 옮기지 않음(다시 찍는다)"
	exit 1
}
for ($i = 0; $i -lt $Shots.Count; $i++) {
	if ($i -ge $Pngs.Count) { Write-Output "[FAIL] $($Shots[$i]) — 스크린숏 없음"; $Failed++; continue }
	Copy-Item $Pngs[$i].FullName (Join-Path $FrameDir "$($Shots[$i]).png") -Force
}
Write-Output "[리깅 GIF] 프레임 $($Shots.Count - $Failed)/$($Shots.Count) → $FrameDir"
if ($Failed -eq 0) { Write-Output "PASS"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }

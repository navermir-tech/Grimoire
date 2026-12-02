# 리깅 확인 맵(L_RigCheck — build_rig_check_map.py) 자리마다 동작 한 주기를 프레임으로 찍는다 — docs/art/rigging-guide.md 「언리얼 전 · 후」.
# 시간을 늦춰(slomo) 1.2 초마다 한 장씩 -Frames 장 = 동작 한 주기. 프레임은 Saved/RigCheck/frames/<Tag>[-night]/<자리>_<번호>.png,
# 전 · 후를 나란히 이은 GIF 는 Scripts/Creatures/make_rig_gif.py 가 만든다.
#
#   powershell -File Scripts\Creatures\shoot_rig_gif.ps1 -Tag before [-Night] [-Only BlackDogWalk,FoxRun] [-View cam34]
param(
	[string]$Tag = "now",
	[switch]$Night,
	[string]$Only = "",
	[string]$View = "cam",
	[int]$Frames = 10,
	[double]$Every = 1.2,
	[int]$Start = 20,
	[int]$ResX = 960,
	[int]$ResY = 540
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$LogDir = Join-Path $Root "Saved\QA"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
$Sub = $Tag + $(if ($Night) { "-night" } else { "" }) + $(if ($View -ne "cam") { "-$View" } else { "" })
$FrameDir = Join-Path $Root "Saved\RigCheck\frames\$Sub"
New-Item -ItemType Directory -Force $LogDir, $FrameDir | Out-Null
Get-ChildItem $FrameDir -Filter *.png -ErrorAction SilentlyContinue | Remove-Item
$Log = Join-Path $LogDir "shoot-rig-gif.log"
Remove-Item $Log -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Stations = Get-Content (Join-Path $Root "Saved\RigCheck\stations.json") -Raw -Encoding UTF8 | ConvertFrom-Json
if ($Only) { $Names = $Only.Split(",") | ForEach-Object { $_.Trim() }; $Stations = @($Stations | Where-Object { $Names -contains $_.name }) }

$Cmds = @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000", "r.MotionBlurQuality 0")
$T = $Start
$Shots = @()
foreach ($S in $Stations) {
	$C = $S.$View
	$Cmds += ("Grim.At {0} Grim.Cam {1:F0} {2:F0} {3:F0} {4:F1} {5:F1} {6:F0}" -f $T, $C.x, $C.y, $C.z, $C.pitch, $C.yaw, $C.fov)
	$T += 4   # 스트리밍이 가라앉게
	# 한 장 사이 게임 시간 = 동작 길이 ÷ 장 수 → 늦춤 = 그 시간 ÷ 실제 간격
	$Slomo = [Math]::Max(0.005, $S.length / $Frames / $Every)
	$Cmds += ("Grim.At {0} slomo {1:F4}" -f $T, $Slomo)
	$T += 1
	for ($i = 0; $i -lt $Frames; $i++) {
		$Cmds += "Grim.At $T shot"
		$Shots += "$($S.name)_$('{0:D2}' -f $i)"
		$T += $Every
	}
	$Cmds += "Grim.At $T slomo 1"
	$T += 1
}
$Cmds += "Grim.At $($T + 2) quit"
$Cmds = $Cmds -join ","

$Before = Get-Date
$MapPath = "/Game/Grimoire/Maps/L_RigCheck" + $(if ($Night) { "_Night" } else { "" })
$GameArgs = @("`"$Project`"", $MapPath, "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "[리깅 GIF] $($Shots.Count) 장, 약 $([int]($T + 10)) 초 뒤 끝남(PID $($Game.Id))"
$Deadline = (Get-Date).AddSeconds($T + 240)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) { Start-Sleep -Seconds 2 }
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force }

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

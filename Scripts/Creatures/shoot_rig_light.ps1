# 리깅 몸 하나를 해 각도 여럿에서 한 주기씩 찍는다 — QA-RIG-071(깃 날개가 내리침 끝에서 몸보다 밝은 판으로 보이지 않는다, docs/qa/rigging.md).
# 확인 맵 L_CreatureCheck(하늘 컨트롤러 — Grim.Creature.Time 이 해를 옮김)에서 폰을 (-15000, -6000) +X 로 세우고 Grim.Perf.Crowd 로 그 몸 하나를
# 폰 앞 6 m · 오른쪽 6.25 m 에 낳은 뒤(몸 방향 = 폰 + 90°), 몸 옆 -Dist cm 고정 카메라(Grim.Cam, 눈 230 cm)에서 시각마다 동작 한 주기를 -Fps 로 찍는다.
# 그림: Saved/RigCheck/light/<Tag>/t<시각>_<번호>.png — 날개 · 몸 밝기는 Scripts/Creatures/rig_light_metrics.py
#   powershell -File Scripts\Creatures\shoot_rig_light.ps1 -Tag after -Mesh <스켈레탈 메시> -Anim <애님> -Length 0.71 [-Times 0.3,0.45,0.6] [-GroundZ 0]
param(
	[Parameter(Mandatory = $true)][string]$Tag,
	[Parameter(Mandatory = $true)][string]$Mesh,
	[Parameter(Mandatory = $true)][string]$Anim,
	[Parameter(Mandatory = $true)][double]$Length,
	[double[]]$Times = @(0.30, 0.45, 0.60),
	[double]$Fps = 60,
	[double]$Every = 0.5,
	[double]$GroundZ = 0,
	[int]$Dist = 650,
	[int]$Start = 30,
	[int]$ResX = 1280,
	[int]$ResY = 720
)

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$LogDir = Join-Path $Root "Saved\QA"
$ShotRoot = Join-Path $Root "Saved\Screenshots"
$OutDir = Join-Path $Root "Saved\RigCheck\light\$Tag"
New-Item -ItemType Directory -Force $LogDir, $OutDir | Out-Null
Get-ChildItem $OutDir -Filter *.png -ErrorAction SilentlyContinue | Remove-Item
$Log = Join-Path $LogDir "shoot-rig-light.log"
Remove-Item $Log -ErrorAction SilentlyContinue
$Busy = @(Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'measure' -and $_.Name -match 'powershell|pwsh' -and $_.ProcessId -ne $PID })
if ($Busy.Count) { Write-Output "[리깅 빛] 성능 측정이 돈다 — 멈춤"; exit 2 }

# 몸 자리: 폰 (-15000, -6000) 앞(+X) 600 · 오른쪽(+Y) (0 − 2.5) × 250 — Grim.Perf.Crowd 첫 자리
$BX = -15000 + 600; $BY = -6000 - 625
$CamZ = $GroundZ + 230
$Pitch = -[Math]::Atan2(230 - 100, $Dist) * 180 / [Math]::PI
$T = $Start
$Cmds = @("r.ScreenPercentage 100", "DisableAllScreenMessages", "r.Streaming.PoolSize 3000", "r.MotionBlurQuality 0", "GrimSuperCheat 1",
	"Grim.Perf.Goto -15000 -6000 0 -8 4", "Grim.Perf.Crowd $Mesh $Anim 1 10 0",
	("Grim.At 14 Grim.Cam {0:F0} {1:F0} {2:F0} {3:F1} 90 60" -f $BX, ($BY - $Dist), $CamZ, $Pitch))
$N = [int][Math]::Ceiling($Length * $Fps)
$Shots = @()
foreach ($Tm in $Times) {
	$Cmds += "Grim.At $T Grim.Creature.Time $Tm"
	$T += 5   # 하늘 · 그림자가 가라앉게
	$Cmds += ("Grim.At {0} slomo {1:F4}" -f $T, [Math]::Max(0.005, (1.0 / $Fps) / $Every))
	$T += 1
	for ($i = 0; $i -lt $N; $i++) {
		$Cmds += "Grim.At $T shot"
		$Shots += "t$([int]($Tm * 100))_$('{0:D3}' -f $i)"
		$T += $Every
	}
	$Cmds += "Grim.At $T slomo 1"
	$T += 1
}
$Cmds += "Grim.At $($T + 2) quit"

$Before = Get-Date
$GameArgs = @("`"$Project`"", "/Game/Grimoire/Maps/L_CreatureCheck", "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$($Cmds -join ",")`"")
$Game = Start-Process -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "[리깅 빛] $($Shots.Count) 장, 약 $([int]($T + 10)) 초(PID $($Game.Id))"
# 끝날 때까지 기다린다 — 강제로 끊지 않는다. 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3(wait_unreal.ps1)
. (Join-Path $PSScriptRoot "wait_unreal.ps1")
Wait-GrimUnreal $Game ($T + 60) $Log "리깅 빛"
if (-not $Game.HasExited) { exit 3 }
Select-String -Path $Log -Pattern "\[Goto\]|\[Crowd\]" -Encoding UTF8 | ForEach-Object { $_.Line -replace "^.*?(\[Goto\]|\[Crowd\])", '$1' }
$Pngs = @(Get-ChildItem -Path $ShotRoot -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
if ($Pngs.Count -ne $Shots.Count) { Write-Output "[FAIL] 스크린숏 $($Pngs.Count) 장 ≠ 바란 $($Shots.Count) 장 — 옮기지 않음"; exit 1 }
for ($i = 0; $i -lt $Shots.Count; $i++) { Copy-Item $Pngs[$i].FullName (Join-Path $OutDir "$($Shots[$i]).png") -Force }
Write-Output "[리깅 빛] $($Shots.Count) 장 → $OutDir"
Write-Output "PASS"

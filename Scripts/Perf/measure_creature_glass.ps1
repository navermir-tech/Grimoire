# 생물 반투명 부위(유리 껍데기 · 우산 · 바람 리본)의 렌더 비용 — docs/art/creature-3d.md 「반투명」.
# 생물 확인 맵 L_CreatureCheck(build_creature_check_map.py — 낮)에서 종마다 근접 카메라(stations.json 의 close)를 고정하고
# 반투명을 켠 채 한 번, `ShowFlag.Translucency 0` 으로 반투명 패스를 끈 채(`show Translucency` 는 -game 에서 안 먹었다 — 12-02 첫 측정) 한 번 잰다 — 같은 카메라의 ms 차이 = 반투명 비용.
#   snail-glass / snail-off   루 카르콜 달팽이 넷(유리 껍데기 SM_LouCarcolhShell)
#   jelly-glass / jelly-off   폭풍 해파리 넷(유리 우산 · 기포 SM_StormJellyBell)
#   fox-glass / fox-off       대롱여우 넷(바람 리본 SM_KudaFoxRibbon — 견줌)
#   base-dog                  반투명 없는 검은 개 넷 — 반투명 패스(GPU/Translucency)의 기준. 12-02: -game 에서 show · ShowFlag.Translucency 끔이
#                             안 먹어(끔 경우도 패스 시간이 같음) 기준 카메라와의 차이로 비용을 읽는다
# 결과: Saved\Perf\<Label>\render.log · csv-<경우>.csv → powershell -File Scripts\Perf\summarize.ps1 -Dir Saved\Perf\<Label>
#   powershell -File Scripts\Perf\measure_creature_glass.ps1 -Label creature-glass
param(
	[string]$Label = "creature-glass-" + (Get-Date -Format "yyyyMMdd-HHmm"),
	[int]$ResX = 1920,
	[int]$ResY = 1080,
	[int]$Settle = 6,
	[int]$SampleSeconds = 8,
	[int]$StartDelay = 30
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\Perf\$Label"
$CsvDir = Join-Path $Root "Saved\Profiling\CSV"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Map = "/Game/Grimoire/Maps/L_CreatureCheck"
$Stations = Get-Content (Join-Path $Root "Saved\CreatureCheck\stations.json") -Raw -Encoding UTF8 | ConvertFrom-Json
function Cam([string]$sp) {
	$c = ($Stations | Where-Object { $_.species -eq $sp }).close
	return ("Grim.Cam {0:F0} {1:F0} {2:F0} {3:F1} {4:F1} {5:F0}" -f $c.x, $c.y, $c.z, $c.pitch, $c.yaw, $c.fov)
}
# 이름, 카메라 — 반투명 켠 경우를 먼저 모두 재고, 끈 뒤 같은 카메라를 다시
$On = @(@("base-dog", (Cam "BlackDog")), @("snail-glass", (Cam "LouCarcolh")), @("jelly-glass", (Cam "StormJelly")), @("fox-glass", (Cam "KudaFox")))
$Off = @(@("snail-off", (Cam "LouCarcolh")), @("jelly-off", (Cam "StormJelly")), @("fox-off", (Cam "KudaFox")))

$Others = Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue
if ($Others) { Write-Output "[경고] 다른 언리얼 프로세스 $($Others.Count)개가 돌고 있다 — 숫자가 흔들린다" }

$Log = Join-Path $OutDir "render.log"
Remove-Item $Log, (Join-Path $OutDir "csv-*.csv") -ErrorAction SilentlyContinue
$Cmds = @("t.MaxFPS 0", "r.VSync 0", "r.GPUCsvStatsEnabled 1", "DisableAllScreenMessages")
$T = 4
foreach ($Case in $On) { $Cmds += "Grim.At $T $($Case[1])"; $T += 4 }   # 예열(셰이더 · 스트리밍)
$T = [Math]::Max($T, $StartDelay)
$Cases = @()
foreach ($Group in @($On, $Off)) {
	if ($Group -eq $Off) { $Cmds += "Grim.At $T ShowFlag.Translucency 0"; $T += 1 }
	foreach ($Case in $Group) {
		$Cmds += "Grim.At $T $($Case[1])"
		$S = $T + $Settle
		$Cmds += "Grim.At $S CsvProfile Start"
		$Cmds += "Grim.Perf.Sample $($Case[0]) $SampleSeconds $S"
		$Cmds += "Grim.At $($S + $SampleSeconds + 0.5) CsvProfile Stop"
		$T = $S + $SampleSeconds + 2
		$Cases += , $Case
	}
}
$Cmds += "Grim.At $T Grim.Perf.Sample done 0.5"
$StartTime = Get-Date
Write-Output "[반투명 측정] $($Cases.Count) 경우, 약 $($T + 30) 초 + 시작"
$Game = Start-Process -FilePath $Exe -PassThru -WindowStyle Hidden -ArgumentList @("`"$Project`"", $Map, "-game", "-RenderOffscreen", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-forcelogflush",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-abslog=`"$Log`"", "-ExecCmds=`"$($Cmds -join ",")`"")
$Deadline = (Get-Date).AddSeconds($T + 480)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) {
	if ((Test-Path $Log) -and (Select-String -Path $Log -Pattern "name=done" -SimpleMatch -Quiet)) { Start-Sleep -Seconds 3; break }
	Start-Sleep -Seconds 2
}
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force }
$Csvs = @(Get-ChildItem $CsvDir -Filter *.csv -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $StartTime } | Sort-Object LastWriteTime)
for ($i = 0; $i -lt $Cases.Count -and $i -lt $Csvs.Count; $i++) { Copy-Item $Csvs[$i].FullName (Join-Path $OutDir "csv-$($Cases[$i][0]).csv") }
Select-String -Path $Log -Pattern "GrimPerf\|name=" -Encoding UTF8 | ForEach-Object { $_.Line -replace "^.*?(GrimPerf\|)", '$1' }
Write-Output "결과 $OutDir (CSV $($Csvs.Count)/$($Cases.Count))"

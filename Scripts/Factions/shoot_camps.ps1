# 사냥꾼 야영지를 길에서 본 그림(창 모드, L_OpenBeta, 혼자) — 낮 · 밤. 2인 확인(net_check_hunters -Set Camps)은 렌더가 없어(-nullrhi) 못 보는
# 연기 · 불빛 · 천막이 길에서 정말 보이는지 사람이 보려고(M6 갈래 Q, docs/systems/hunters 「야영지 꾸밈」).
#
#   powershell -File Scripts\Factions\shoot_camps.ps1            # → Saved\CampShots\NN_<야영지>_<낮|밤>.png, 로그 Saved\CampShots\shots.log
#
# 야영지마다 Grim.Hunters.Camp.View(레이아웃 길 가운데 야영지에서 가장 가까운 점에 서서 야영지 땅을 겨눔 — 길보다 높거나 낮아도) → 13 시 한 장 · 22 시 한 장.
# -Close "이름:m" 은 야영지 가운데에서 그 m 까지 다가가 낮 한 장(꾸밈이 비탈에 앉은 모습).
# -Spots "이름:U:V:꼬리표" 는 길이 아닌 지도 자리(U, V)에 서서 그 야영지를 낮 · 밤 한 장씩(들머리 길 · 동굴 앞처럼).
# -Measure 는 그림 뒤에 차례로 부를 재기 명령(Grim.Hunters.Camp.Probe · Profile — 「[CampProbe]」 · 「[CampProfile]」 줄).
#   그림 3판(12-11): -Camps GiantTreePass -Close @() -Spots RuinGate:1010:3056:pathbend,RuinGate:923.1:3120.8:cave,RuinGate:896:3141:pathnorth -Measure (아래 $V3Measure)
# 혼자 서 있어도 야영지는 펴지지 않는다(길 64 ~ 92 m > 펴기 70 m 인 곳이 있음) — 꾸밈은 250 m 안이면 선다.
param(
	[string[]]$Camps = @("EastBank", "GiantTreePass", "RuinGate"),
	[string[]]$Close = @("GiantTreePass:22", "RuinGate:25"),
	[string[]]$Spots = @(),
	[string[]]$Measure = @(),
	# 그림 3판 묶음(메인 12-11): 옮긴 C2 낮 · 밤 + 망보는 불, C3 을 큰길(절벽 길)의 굽이 · 동굴 앞 · 북쪽에서, 높이 줄
	[switch]$V3,
	[int]$ResX = 1280,
	[int]$ResY = 720,
	[int]$Timeout = 600
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
$ErrorActionPreference = "Stop"
$Root = Resolve-Path "$PSScriptRoot\..\.."
$UE = "C:\Program Files\Epic Games\UE_5.8"
$Project = "$Root\Grimoire.uproject"
$Out = "$Root\Saved\CampShots"
$ShotDir = "$Root\Saved\Screenshots\WindowsEditor"
$Log = "$Out\shots.log"
New-Item -ItemType Directory -Force $Out | Out-Null
Remove-Item "$Out\*" -Force -ErrorAction SilentlyContinue

# (초, 명령) — 초는 맵이 뜬 뒤부터(Grim.At). 순간이동 뒤 땅 · 꾸밈이 읽히게 18 초 기다린다
if ($V3) {
	$Camps = @("GiantTreePass"); $Close = @()
	$Spots = @("RuinGate:1010:3056:pathbend", "RuinGate:923.1:3120.8:cave", "RuinGate:896:3141:pathnorth")
	# C2: 큰길 가장 가까운 점 → 새 가운데(망보는 불은 큰길에서 30 m). C3: 큰길 가장 가까운 점 · 동굴 → 야영지, 큰길(절벽 길) 세 토막
	# 마지막 그림 자리가 C3 곁이라 C3 먼저, 그다음 C2 곁(큰길)으로 옮겨 땅이 읽히기를 기다린다
	$Measure = @("Grim.Hunters.Camp.Profile 974.5 3082.4 922 3012 2", "Grim.Hunters.Camp.Profile 930 3130 922 3012 2",
		"Grim.Hunters.Camp.Profile 1140 2955 1010 3056 5", "Grim.Hunters.Camp.Profile 1010 3056 896 3141 5", "Grim.Hunters.Camp.Profile 896 3141 782 3236 5",
		# 큰길(절벽 길)에서 계곡 바닥 야영지까지 35° 아래로 걸어 내려갈 수 있나 · 동굴 입구 둘레 마루에 큰 야영지 자리(큰길 · 동굴 44 m 밖, 8° 아래)
		"Grim.Hunters.Camp.Descent 922 3012 35 180 3 12", "Grim.Hunters.Camp.Probe 930 3130 120 6 11 44 930 3130 44 8",
		"Grim.Terrain.Teleport 171000 -11000", "Grim.Hunters.Camp.Profile 855.5 2097.1 925 2086 2", "Grim.Hunters.Camp.Probe 925 2086 20 5 9 44")
}
$Steps = @(@(8, "GrimSuperCheat 1"), @(8.2, "Grim.Weather.Set All Clear 0"), @(8.4, "grim.Time.DayLength 600"))
$Names = @()
$T = 12
foreach ($Camp in $Camps) {
	$Steps += @(@($T, "grim.Time.Set 13"), @(($T + 0.5), "Grim.Hunters.Camp.View $Camp"), @(($T + 10), "Grim.Hunters.Camp.View $Camp"), @(($T + 18), "Grim.Hunters.Camp.Dressing"),
		@(($T + 19), "HighResShot ${ResX}x${ResY}"), @(($T + 21), "grim.Time.Set 22"), @(($T + 26), "HighResShot ${ResX}x${ResY}"))
	$Names += @("${Camp}_day", "${Camp}_night")
	$T += 30
}
foreach ($Item in $Close) {
	$Camp, $Meters = $Item -split ":"
	$Steps += @(@($T, "grim.Time.Set 13"), @(($T + 0.5), "Grim.Hunters.Camp.View $Camp auto $Meters"), @(($T + 10), "Grim.Hunters.Camp.View $Camp auto $Meters"),
		@(($T + 18), "HighResShot ${ResX}x${ResY}"))
	$Names += @("${Camp}_close${Meters}m")
	$T += 22
}
foreach ($Item in $Spots) {
	$Camp, $U, $V, $Label = $Item -split ":"
	$Steps += @(@($T, "grim.Time.Set 13"), @(($T + 0.5), "Grim.Hunters.Camp.View $Camp auto 0 $U $V"), @(($T + 10), "Grim.Hunters.Camp.View $Camp auto 0 $U $V"),
		@(($T + 18), "Grim.Hunters.Camp.Dressing"), @(($T + 19), "HighResShot ${ResX}x${ResY}"), @(($T + 21), "grim.Time.Set 22"), @(($T + 26), "HighResShot ${ResX}x${ResY}"))
	$Names += @("${Camp}_${Label}_day", "${Camp}_${Label}_night")
	$T += 30
}
# 재기는 땅이 읽힌 곳에서만 맞다(월드 파티션) — 앞의 그림 자리 근처에서 부르거나, 먼 곳이면 그리로 옮겨 15 초 기다린다
$i = 0
foreach ($Command in $Measure) {
	$Steps += , @(($T + 1 + $i), $Command)
	$i++
	if ($Command -like "Grim.Terrain.Teleport*") { $i += 15 }   # 옮긴 곳의 땅이 읽히게
}
$T += $i + 2
$Steps += @(@(($T + 2), "Grim.Hunters.Camp.Dump"), @(($T + 5), "quit"))   # 스스로 끝냄 — 그림 뒤의 재기 줄까지 로그에 남게
$exec = ($Steps | ForEach-Object { "Grim.At $($_[0]) $($_[1])" }) -join ","

$p = Start-GrimUnreal -FilePath "$UE\Engine\Binaries\Win64\UnrealEditor.exe" -PassThru -BeforeLaunch { if (Test-Path $ShotDir) { Remove-Item "$ShotDir\*" -Force -ErrorAction SilentlyContinue } } -ArgumentList @(
	"`"$Project`"", "/Game/Grimoire/Maps/L_OpenBeta", "-game", "-windowed", "-ResX=$ResX", "-ResY=$ResY", "-nosound", "-nosplash",
	"-unattended", "-nop4", "-log", "-abslog=`"$Log`"", "-ExecCmds=`"$exec`"")
$deadline = (Get-Date).AddSeconds($Timeout)
while (-not $p.HasExited -and (Get-Date) -lt $deadline) { Start-Sleep 2 }
Start-Sleep 4
if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force }

$i = 0
Get-ChildItem $ShotDir -Filter *.png -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | ForEach-Object {
	$Name = if ($i -lt $Names.Count) { $Names[$i] } else { "extra" }
	Copy-Item $_.FullName ("$Out\{0:D2}_{1}.png" -f $i, $Name)
	$i++
}
Write-Host "찍은 장 수: $i / $($Names.Count) → $Out"
Select-String -Encoding UTF8 -Path $Log -Pattern "\[CampView\]|\[CampProbe\]|\[CampProfile\]|꾸밈 띄움|꾸밈 걷음|CampDump|Error: " | Select-Object -First 80 | ForEach-Object { $_.Line }

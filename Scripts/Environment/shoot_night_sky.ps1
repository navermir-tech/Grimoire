# 밤하늘 확인(docs/qa/survival.md 「밤하늘 — 게임」): L_OpenBeta 를 화면 있는 단독 게임으로 열어 같은 자리 · 정해 둔 시각의 하늘을 찍고,
# -Perf 면 돔 끔 · 여느 밤 · 오로라 밤 · 낮의 GPU 시간을 같은 카메라로 잰다. 맵은 저장하지 않는다.
#
#   powershell -File Scripts\Environment\shoot_night_sky.ps1 -Tag try1 [-Only aurora-north,moon-full] [-ExtraCmds "Grim.Sky.Set AuroraLuminance 0.3"]
#   powershell -File Scripts\Environment\shoot_night_sky.ps1 -Tag perf -Perf
#
# 그림은 Saved\QA\night-sky-<Tag>\ 에 남는다(-OutDir 로 바꿈). 언리얼 자리는 문지기(unreal_gate.ps1)를 거친다 — 못 잡으면 종료 코드 3.
param(
	[string]$Tag = "shot",
	[string]$Only = "",
	[string]$ExtraCmds = "",
	[int]$Start = 45,
	[int]$ResX = 1920,
	[int]$ResY = 1080,
	[string]$OutDir = "",
	[switch]$Fog,       # 밤 안개 빛(NightFogGlowScale) 네 값을 같은 자리에서 견준다
	[switch]$Clouds,    # 맑은 밤 구름 짙기(ClearNightCloudOpacity) 네 값을 같은 자리에서 견준다(1 = 낮과 같음)
	[switch]$Perf
)
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
. (Join-Path $Root "Scripts\QA\unreal_gate.ps1")
. (Join-Path $Root "Scripts\Creatures\wait_unreal.ps1")
$Out = if ($OutDir) { $OutDir } else { Join-Path $Root "Saved\QA\night-sky-$Tag" }
$Log = Join-Path $Root "Saved\QA\night-sky-$Tag.log"
New-Item -ItemType Directory -Force $Out, (Split-Path -Parent $Log) | Out-Null

$At = "Grim.Cam 23246 2090 3500"      # 큰길 200 m — 탑이 yaw 185 쪽. 북 = 0 · 동 = 90
$Plain = "Grim.Weather.Set All Clear 0;Grim.Sky.Night 3;Grim.Sky.Aurora 0"
# 이름, 명령(;), 기다릴 초
$Scenes = @(
	@("milky-northeast", "$Plain;Grim.Creature.Time 0.875;$At 24 45 85", 8),
	@("milky-west", "$Plain;Grim.Creature.Time 0.07;$At 24 -85 85", 8),
	@("milky-tower", "$Plain;Grim.Creature.Time 0.07;$At 12 185 70", 8),
	@("aurora-north", "$Plain;Grim.Sky.Aurora 1;Grim.Creature.Time 0.92;$At 24 5 85", 8),
	@("aurora-tower", "$Plain;Grim.Sky.Aurora 1;Grim.Creature.Time 0.92;$At 12 185 70", 8),
	@("aurora-east", "$Plain;Grim.Sky.Aurora 1;Grim.Creature.Time 0.92;$At 35 80 90", 8),
	# 같은 자리 전 · 후 견줌 — 북부 고지 · 큰길 숲덩이(땅 위 1.8 m)에서 올려다본다
	@("aurora-highland", "$Plain;Grim.Sky.Aurora 1;Grim.Creature.Time 0.92;Grim.Cam 307000 -20000 18000 24 5 90", 16),
	@("aurora-grove", "$Plain;Grim.Sky.Aurora 1;Grim.Creature.Time 0.92;Grim.Cam 41318 -1871 9000 24 5 90;Grim.Terrain.ViewFrom 41318 -1871 +180 32 34 10", 24),
	@("day-highland", "$Plain;Grim.Creature.Time 0.45;Grim.Cam 307000 -20000 18000 24 5 90", 16),      # 같은 두 자리의 낮 — 오로라가 안 보여야 한다
	@("day-grove", "$Plain;Grim.Creature.Time 0.45;Grim.Cam 41318 -1871 9000 24 5 90;Grim.Terrain.ViewFrom 41318 -1871 +180 32 34 10", 24),
	@("moon-full", "$Plain;Grim.Sky.Night 4;Grim.Creature.Time 0.9;$At 34 70 45", 8),
	@("moon-new", "$Plain;Grim.Sky.Night 8;Grim.Creature.Time 0.9;$At 34 70 45", 8),
	@("moons-both", "$Plain;Grim.Sky.Night 12;Grim.Creature.Time 0.93;$At 30 70 75", 8),
	@("cloudy", "$Plain;Grim.Weather.Set All Cloudy 0;Grim.Creature.Time 0.875;$At 24 45 85", 8),
	@("rain", "$Plain;Grim.Weather.Set All Rain 0;Grim.Creature.Time 0.875;$At 24 45 85", 8),
	# 하늘 구름 카드(Q430) — 흐린 밤 · 낮은 그대로여야 한다(맑은 밤은 -Clouds)
	@("clouds-cloudy", "$Plain;Grim.Weather.Set All Cloudy 0;Grim.Creature.Time 0.875;$At 14 45 85", 8),
	@("clouds-day", "$Plain;Grim.Creature.Time 0.45;$At 14 45 85", 10),
	@("day", "$Plain;Grim.Creature.Time 0.45;$At 24 45 85", 10),
	@("ground-dome-on", "$Plain;Grim.Creature.Time 0.02;$At -25 45 70", 10),
	@("ground-dome-off", "$Plain;Grim.Sky.Dome 0;Grim.Creature.Time 0.02;$At -25 45 70", 10),
	@("ground-aurora", "$Plain;Grim.Sky.Aurora 1;Grim.Creature.Time 0.02;$At -25 45 70", 10),
	@("milky-nofog", "$Plain;ShowFlag.Fog 0;Grim.Creature.Time 0.875;$At 24 45 85", 8),
	@("milky-fog", "$Plain;ShowFlag.Fog 1;Grim.Creature.Time 0.875;$At 24 45 85", 4),
	@("stars-moving", "$Plain;grim.Time.DayLength 48;Grim.Creature.Time 0.875;$At 34 70 45", 8),      # 실제 하루 길이로 돌 때 별 꼬리
	@("stars-still", "grim.Time.DayLength 100000", 8),
	@("dusk-dome-on", "$Plain;Grim.Creature.Time 0.8143;$At 14 -75 85", 10),
	@("dusk-dome-off", "$Plain;Grim.Sky.Dome 0;Grim.Creature.Time 0.8143;$At 14 -75 85", 8),
	# 같은 넷째 밤: 마탑 곶에는 없고 북부 고지에는 뜬다 · 걸어가면 30 초에 걸쳐 나타난다
	@("zone-tower", "$Plain;Grim.Sky.Night 4;Grim.Sky.Aurora -1;Grim.Creature.Time 0.92;$At 24 5 85", 6),
	@("zone-highland-8s", "Grim.Cam 307000 -20000 18000 20 5 85", 8),
	@("zone-highland-30s", "Grim.Cam 307000 -20000 18000 20 5 85", 28)
)
if ($Fog) {
	$Scenes = foreach ($Glow in "1", "0.5", "0.25", "0.1") {
		$Set = "Grim.Sky.Set NightFogGlowScale $Glow"
		, @("milky-$Glow", "$Plain;$Set;Grim.Creature.Time 0.875;$At 24 45 85", 8)
		, @("aurora-$Glow", "$Plain;$Set;Grim.Sky.Aurora 1;Grim.Creature.Time 0.92;$At 24 5 85", 8)
		, @("tower-$Glow", "$Plain;$Set;Grim.Creature.Time 0.02;$At 6 185 80", 8)
		, @("ground-$Glow", "$Plain;$Set;Grim.Creature.Time 0.02;$At -25 45 70", 8)
	}
}
if ($Clouds) {
	$Scenes = foreach ($Opacity in "1", "0.25", "0.12", "0.06") {
		$Set = "Grim.Sky.Set ClearNightCloudOpacity $Opacity"
		, @("clouds-clear-$Opacity", "$Plain;$Set;Grim.Creature.Time 0.875;$At 14 45 85", 8)
		, @("clouds-highland-$Opacity", "$Plain;$Set;Grim.Sky.Aurora 1;Grim.Creature.Time 0.92;Grim.Cam 307000 -20000 18000 24 5 90", 12)
	}
}
if ($Perf) {
	$Hall = "Grim.Go Npc_Master;Grim.Cam 2230 0 5090 6.5 -174.2 85"      # 탑 1 층 홀 안
	$Full = "$Plain;Grim.Creature.Time 0.92;$At 30 5 90"
	$Sky = "$Plain;Grim.Creature.Time 0.875;$At 14 45 85;Grim.Sky.Set ClearNightCloudOpacity"      # 구름 카드: 낮과 같은 짙기 · 맑은 밤 짙기(ini)
	$Scenes = @(
		@("perf-cloud-full", "$Sky 1", 14), @("perf-cloud-clear", "$Sky 0.06", 14), @("perf-cloud-full2", "$Sky 1", 14), @("perf-cloud-clear2", "$Sky 0.06", 14),
		@("perf-dome-off", "$Full;Grim.Sky.Dome 0", 14), @("perf-night", $Full, 14), @("perf-aurora", "$Full;Grim.Sky.Aurora 1", 14),
		@("perf-dome-off2", "$Full;Grim.Sky.Dome 0", 14), @("perf-night2", $Full, 14), @("perf-aurora2", "$Full;Grim.Sky.Aurora 1", 14),
		@("perf-hall-aurora", "$Full;Grim.Sky.Aurora 1;$Hall", 16), @("perf-hall-dome-off", "$Full;Grim.Sky.Dome 0;$Hall", 14), @("perf-hall-aurora2", "$Full;Grim.Sky.Aurora 1;$Hall", 14), @("perf-hall-dome-off2", "$Full;Grim.Sky.Dome 0;$Hall", 14),
		@("perf-day", "$Plain;Grim.Creature.Time 0.45;$At 30 5 90", 14), @("perf-day-dome-off", "$Plain;Grim.Sky.Dome 0;Grim.Creature.Time 0.45;$At 30 5 90", 14)
	)
}
if ($Only) { $Names = $Only -split "[, ]+"; $Scenes = @($Scenes | Where-Object { $Names -contains $_[0] }); if (-not $Scenes) { "장면 없음: $Only"; exit 1 } }

$Cmds = @("r.ScreenPercentage 100", "grim.Time.DayLength 100000", "GrimSuperCheat 1", "DisableAllScreenMessages", "Grim.DevLabels 0")
if ($Perf) { $Cmds += "t.MaxFPS 0", "r.VSync 0", "r.GPUCsvStatsEnabled 1" }
if ($ExtraCmds) { $Cmds += $ExtraCmds.Split(",") }
$T = $Start
foreach ($Scene in $Scenes) {
	$Cmds += "Grim.At $T Grim.Sky.Dome 1"
	foreach ($Prep in $Scene[1].Split(";")) { $Cmds += "Grim.At $T $Prep"; $T += 0.2 }
	$T += $Scene[2]
	if ($Perf) {
		$Cmds += "Grim.At $T CsvProfile Start", "Grim.Perf.Sample $($Scene[0]) 10 $T", "Grim.At $($T + 10.5) CsvProfile Stop"
		$T += 12
	} else {
		$Cmds += "Grim.At $T Grim.Sky.Status", "Grim.At $T shot"
		$T += 2
	}
}
$Cmds += "Grim.At $($T + 3) quit"

Enter-UnrealGate -Map "/Game/Grimoire/Maps/L_OpenBeta"
$Game = $null
try {
	$Before = Get-Date
	$Game = Start-Process -FilePath "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -PassThru -WindowStyle Hidden -ArgumentList @(
		"`"$(Join-Path $Root 'Grimoire.uproject')`"", "/Game/Grimoire/Maps/L_OpenBeta", "-game", "-GrimStartingSpells", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
		"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen", "-abslog=`"$Log`"", "-ExecCmds=`"$($Cmds -join ',')`"")
	"[밤하늘] $($Scenes.Count) 장면, 약 $([int]$T + 30) 초(PID $($Game.Id))"
	Wait-GrimUnreal $Game ($T + 60) $Log "밤하늘"
} finally {
	if (-not $Game -or $Game.HasExited) { Exit-UnrealGate $Game }
}
if (-not $Game.HasExited) { exit 3 }

if ($Perf) {
	Select-String -Path $Log -Pattern "GrimPerf|name=" -SimpleMatch | ForEach-Object { ($_.Line -split "GrimPerf\|")[1] }
	$Csvs = @(Get-ChildItem (Join-Path $Root "Saved\Profiling\CSV") -Filter *.csv | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
	for ($i = 0; $i -lt [Math]::Min($Csvs.Count, $Scenes.Count); $i++) { Copy-Item $Csvs[$i].FullName (Join-Path $Out "$($Scenes[$i][0]).csv") }
	exit 0
}
Select-String -Path $Log -Pattern "[Grim.Sky.Status]" -SimpleMatch | ForEach-Object { ($_.Line -split "Status\] ")[1] }
$Pngs = @(Get-ChildItem (Join-Path $Root "Saved\Screenshots") -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
Add-Type -AssemblyName System.Drawing
$Codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$Params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$Params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]90)
for ($i = 0; $i -lt $Scenes.Count; $i++) {
	if ($i -ge $Pngs.Count) { "[FAIL] $($Scenes[$i][0]) — 그림 없음"; continue }
	$Image = [System.Drawing.Image]::FromFile($Pngs[$i].FullName)
	$Image.Save((Join-Path $Out "$($Scenes[$i][0]).jpg"), $Codec, $Params)
	$Image.Dispose()
}
"[밤하늘] 그림 $($Pngs.Count)/$($Scenes.Count) → $Out"
exit $(if ($Pngs.Count -lt $Scenes.Count) { 1 } else { 0 })

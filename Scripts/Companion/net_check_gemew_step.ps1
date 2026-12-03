# 젬냥 걸음 장면 — 기본은 언리얼 하나(장면 · 발 밀림을 보통 속도로). -Two 면 리슨 서버 + 손님 둘을 띄워 호스트의 젬냥이 두 화면에서 같게 움직이는지 본다(QA-GEM-010).
# 둘은 사용자가 그때마다 허락한 때에만(Q380) — 손님 화면만 볼 거면 언리얼 하나로 되는 pie_gemew_net.ps1 을 쓴다.
# 헤드리스(-nullrhi)는 뼈가 안 움직여 동작을 견줄 수 없다. 나머지 2 인 확인은 net_check_gemew.ps1.
# 장면: 서 있다 앉음 → 호스트가 앞으로 감(일어섬 · 출발 · 걷기 · 멈춤) → 옆으로 감(제자리 돌기 · 걷기 · 멈춤) → 다시 앉음
# 격자 판(Grim.Gemew.Grid)은 서버에만 생겨 쓰지 않는다 — 손님 화면에서 젬냥이 허공에 선다.
#
#   powershell -File Scripts\Companion\net_check_gemew_step.ps1 [-Two]      # -Two: 언리얼 둘(허락받은 때만)
# 결과: Saved\NetCheckGemewStep\server.log · client.log · server\*.png · client\*.png → python Scripts\Companion\compare_gemew_net.py Saved\NetCheckGemewStep (하나만 띄웠으면 read_gemew_trace.py 에 server.log)
# 다른 언리얼이나 측정이 돌고 있으면 띄우지 않고 끝난다(exit 3).
param(
	[switch]$Two,
	[int]$Port = 17817,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[int]$MinFreeGb = 12
)

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckGemewStep"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Players = if ($Two) { 2 } else { 1 }
function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Base.AfterJoin $Players $($Parts[0]) $($Parts[1])" }) -join ","
}

$EndAt = 88
$Both = @("14 Grim.Gemew.Cam Side 290 45 40 1", "24 Grim.Gemew.Trace 70")
for ($T = 26.0; $T -lt 84; $T += 0.5) { $Both += "$($T.ToString([Globalization.CultureInfo]::InvariantCulture)) shot" }
$Server = Join-Schedule (@(
	"2 Grim.Creature.Time 0.42 0", "3 Grim.Weather.Set All Clear 0", "6 Grim.Gemew.Meet Follow Host", "8 Grim.Gemew.NameWindow Later",
	"27 Grim.Taming.Move 1 0 0.45", "28 Grim.Taming.Move 1 0 0.45",
	"42 Grim.Taming.Move 0 1 0.45", "43.2 Grim.Taming.Move 0 1 0.45", "44.4 Grim.Taming.Move 0 1 0.45",
	"$EndAt Grim.Gemew.Dump") + $Both)
$Client = Join-Schedule (@("$EndAt Grim.Gemew.Dump") + $Both)
$Pre = "r.ScreenPercentage 100,DisableAllScreenMessages,r.MotionBlurQuality 0,r.Streaming.PoolSize 1500,t.MaxFPS 30,"

$Common = @("-game", "-RenderOffscreen", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=640", "-ResY=360",
	"`"-ini:Game:[/Script/Grimoire.GrimCompanionSettings]:Follow=(WalkRemaining=2000)`"",
	"-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240")

$Others = @(Get-Process -Name UnrealEditor* -ErrorAction SilentlyContinue)
$Measure = @(Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'powershell|pwsh' -and $_.CommandLine -match 'measure\w*\.ps1' -and $_.ProcessId -ne $PID })
$Os = Get-CimInstance Win32_OperatingSystem
if ($Others.Count -or $Measure.Count -or $Os.FreePhysicalMemory / 1MB -lt $MinFreeGb -or $Os.FreeVirtualMemory / 1MB -lt 20) {
	"띄우지 않음 — 다른 언리얼 $($Others.Count) · 측정 $($Measure.Count) · 남은 메모리 $([int]($Os.FreePhysicalMemory / 1MB)) GB"
	exit 3
}
if (Test-Path $OutDir) { Remove-Item $OutDir -Recurse -Force }
New-Item -ItemType Directory -Force "$OutDir\server", "$OutDir\client" | Out-Null
while (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { $Port++ }
$Before = Get-Date
$Procs = @()
$Procs += Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$OutDir\server.log`"", "-ExecCmds=`"$Pre$Server`"") + $Common)
if ($Two) {
	Start-Sleep -Seconds 25 # 서버가 맵을 다 읽은 뒤 — 둘이 한꺼번에 읽으면 메모리가 치솟는다
	# 손님은 저장 폴더를 따로 — 스크린숏 번호가 서버와 겹치지 않게
	$Procs += Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-saveddirsuffix=GemewClient", "-abslog=`"$OutDir\client.log`"", "-ExecCmds=`"$Pre$Client`"") + $Common)
}
"PID $($Procs.Id -join ' · ') · 포트 $Port"

$Logs = @("$OutDir\server.log") + $(if (-not $Two) { @() } else { @("$OutDir\client.log") })
$Deadline = (Get-Date).AddSeconds($EndAt + 300)
$Peak = 99
while ((Get-Date) -lt $Deadline) {
	Start-Sleep -Seconds 3
	$Free = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
	$Peak = [Math]::Min($Peak, $Free)
	if ($Free -lt 1.5) { "멈춤 — 남은 메모리 $([Math]::Round($Free, 1)) GB"; break }
	if (@($Procs | Where-Object { $_.HasExited }).Count) { "하나가 먼저 꺼짐"; break }
	if (@($Logs | Where-Object { (Test-Path $_) -and (Select-String -Path $_ -Encoding UTF8 -Pattern 'gemew-local count=' -Quiet) }).Count -eq $Logs.Count) { Start-Sleep -Seconds 2; break }
}
foreach ($P in $Procs) { if (-not $P.HasExited) { Stop-Process -Id $P.Id -Force } }
foreach ($P in $Procs) { $P.WaitForExit(20000) | Out-Null }
"끝 — 남은 메모리 최저 $([Math]::Round($Peak, 1)) GB"

foreach ($Side in @(@{ Dir = "Saved"; To = "server" }, @{ Dir = "Saved*GemewClient"; To = "client" })) {
	foreach ($Saved in @(Get-ChildItem $Root -Directory -Filter $Side.Dir | Where-Object { $Side.To -eq "client" -or $_.Name -eq "Saved" })) {
		$Pngs = @(Get-ChildItem (Join-Path $Saved.FullName "Screenshots") -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
		foreach ($P in $Pngs) { Move-Item $P.FullName (Join-Path "$OutDir\$($Side.To)" ("{0:yyyyMMdd_HHmmss_fff}.png" -f $P.LastWriteTimeUtc)) -Force }
		"$($Side.To) 스크린숏 $($Pngs.Count)"
		if ($Side.To -eq "client") { Remove-Item $Saved.FullName -Recurse -Force } # 이번 실행이 만든 손님 저장 폴더
	}
}

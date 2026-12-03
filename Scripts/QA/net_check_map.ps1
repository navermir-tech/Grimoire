# 지도 · 미니맵 2인 확인(헤드리스 리슨 서버 + 클라이언트, L_OpenBeta) — docs/qa/map.md QA-MAP-020 · 021.
# 가 본 곳(Q168)은 서버가 플레이어마다 정하고 그 사람에게만 복제된다. 일행 위치 · 핀은 모두에게(핀 공유 — 스펙 「핀만 일행에게」).
#
#   powershell -File Scripts\QA\net_check_map.ps1      # 결과: Saved\QA\netmap_server.log · netmap_client.log 요약, 끝에 PASS / FAIL
#
# 시간표(초)는 두 플레이어가 모인 때부터: 서버 2 핀(호스트) · 7 Where / 클라이언트 4 핀(RPC) · 6 Where
param(
	[int]$Port = 18793,
	[int]$RunSeconds = 16
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\QA"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "netmap_server.log"
$ClientLog = Join-Path $OutDir "netmap_client.log"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Map = "/Game/Grimoire/Maps/L_OpenBeta"

$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

function Timeline([string[]]$Items) { ($Items | ForEach-Object { $P = $_ -split ' ', 2; "Grim.Base.AfterJoin 2 $($P[0]) $($P[1])" }) -join "," }
$ServerCmds = Timeline @("2 Grim.Map Pin 1180 1500", "7 Grim.Map Where")
$ClientCmds = Timeline @("4 Grim.Map Pin 1300 1600", "6 Grim.Map Where")

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map $Map
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
	$Waited = 0
	while ($Waited -lt 240 -and -not ((Test-Path $ServerLog) -and (Select-String -Path $ServerLog -Pattern 'Bringing World' -Quiet))) { Start-Sleep -Seconds 1; $Waited++ }
	Start-Sleep -Seconds 2
	$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)
	$Waited = 0
	while ($Waited -lt 240 -and -not ((Test-Path $ClientLog) -and (Select-String -Path $ClientLog -Pattern 'Welcomed by server' -Quiet))) { Start-Sleep -Seconds 1; $Waited++ }
	Start-Sleep -Seconds $RunSeconds
} finally { Exit-UnrealGate $Client, $Server }

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Path $Log -Encoding UTF8 -Pattern "LogGrimMap|Welcomed by server" | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
}

$Failed = 0
function Check([string]$Name, [bool]$Ok) {
	Write-Output ("{0} {1}" -f ($(if ($Ok) { "[OK]  " } else { "[FAIL]" })), $Name)
	if (-not $Ok) { $script:Failed++ }
}
function WhereLine([string]$Log, [string]$Side) {
	$Line = Select-String -Path $Log -Encoding UTF8 -Pattern "\[$Side\] 지도 .*가 본 곳 (\d+)/(\d+) · 핀 (\d+)\(모두 (\d+)\) · 아이콘 일행 (\d+)" | Select-Object -Last 1
	if ($Line) { $M = $Line.Matches[0].Groups; return [PSCustomObject]@{ Revealed = [int]$M[1].Value; Total = [int]$M[2].Value; Mine = [int]$M[3].Value; All = [int]$M[4].Value; Party = [int]$M[5].Value } }
	return $null
}
$Revealers = @(Select-String -Path $ServerLog -Encoding UTF8 -Pattern '\[Server\] (\S+) 의 지도에' | ForEach-Object { $_.Matches[0].Groups[1].Value } | Select-Object -Unique)
$S = WhereLine $ServerLog "Server"
$C = WhereLine $ClientLog "Client"
"===== 판정 (밝힌 플레이어 $($Revealers -join ', '))"
Check "서버가 두 플레이어의 가 본 곳을 따로 정한다" ($Revealers.Count -eq 2)
Check "서버 Where 가 있다(호스트: 가 본 곳 > 0, 표식 64)" ($null -ne $S -and $S.Revealed -gt 0 -and $S.Total -eq 64)
Check "클라이언트도 자기 가 본 곳을 받았다(소유자 복제)" ($null -ne $C -and $C.Revealed -gt 0)
Check "클라이언트가 호스트를 일행으로 본다(아이콘 1)" ($null -ne $C -and $C.Party -eq 1)
Check "호스트가 클라이언트를 일행으로 본다(아이콘 1)" ($null -ne $S -and $S.Party -eq 1)
Check "클라이언트 핀(RPC) 1 · 모두 2(호스트 핀이 복제됨)" ($null -ne $C -and $C.Mine -eq 1 -and $C.All -eq 2)
Check "서버: 호스트 핀 1 · 모두 2(클라이언트 핀이 서버에 들어옴)" ($null -ne $S -and $S.Mine -eq 1 -and $S.All -eq 2)
if ($Failed -eq 0) { Write-Output "PASS"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }

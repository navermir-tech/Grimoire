# 일꾼 2인 확인(헤드리스, 갈래 W): 리슨 서버 + 클라이언트. 호스트 곁에 작은 거점(핵 · 생물 상자 · 저장고 · 밭)을 놓고 켈피를 풀어놓는다.
#   ① 참가자가 물 주기를 끄고 심는다 → 60 초 뒤 두 쪽 모두 밭이 마른 채  ② 참가자가 켠다 → 30 초 안에 두 쪽 모두 젖음 · 하는 동안 두 쪽 모두 「물 주기」 태그
#
#   powershell -File Scripts\Creatures\net_check_work.ps1        # 결과: Saved\NetCheckWork\server.log · client.log, 끝 줄 NETCHECK_RESULT fail=0
param(
	[int]$Port = 17797,
	[int]$RunSeconds = 110,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox"
)

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckWork"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"
$Common = @("-game", "-GrimStartingSpells", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240",
	"-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240")

# 「t 명령」 → 두 플레이어가 모이고 t 초 뒤
function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Base.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}
$OnAt = 72
$Dumps = @("70 Grim.Work.Dump") + (1..15 | ForEach-Object { "$($OnAt + 2 * $_) Grim.Work.Dump" })
$ServerCmds = "Grim.Weather.Set All Clear 0 5,Grim.Creature.Time 0.5 0," + (Join-Schedule (@("3 Grim.Work.Stage Kelpie", "5 Grim.Work.Aptitude Kelpie Creature.Work.Watering", "10 Grim.Work.Plant Grain") + $Dumps))
$ClientCmds = (Join-Schedule (@("5 Grim.Work.Aptitude Kelpie Creature.Work.Watering", "7 Grim.Work.Set Watering 0", "$OnAt Grim.Work.Set Watering 1") + $Dumps))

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

$Fail = 0
function Assert-That([string]$What, [bool]$Ok) { if (-not $Ok) { $script:Fail++ }; "$(if ($Ok) { '맞음' } else { '틀림' }) — $What" }
foreach ($One in @(@{ Name = "호스트"; Path = $ServerLog }, @{ Name = "참가자"; Path = $ClientLog })) {
	$Lines = @(Select-String -Path $One.Path -Encoding UTF8 -Pattern '\[WorkDump' | ForEach-Object { $_.Line -replace '^.*\[WorkDump', '[WorkDump' })
	$Plots = @($Lines | Where-Object { $_ -match '밭 .*작물=Grain' })
	$Workers = @($Lines | Where-Object { $_ -match '일꾼 Kelpie\.\d+ Watering' })
	"===== $($One.Name): 밭 줄 $($Plots.Count) · 일꾼 줄 $($Workers.Count)"
	$Plots[0]; $Plots[-1]; $Workers[0]; $Workers[-1]
	Assert-That "$($One.Name): 끄면 60 초 뒤에도 마름" ($Plots.Count -gt 1 -and $Plots[0] -match '젖음=0' -and $Workers[0] -match '켜짐=0 하는중=0')
	Assert-That "$($One.Name): 켜면 30 초 안에 젖음" ($Plots.Count -gt 1 -and $Plots[-1] -match '젖음=1' -and $Workers[-1] -match '켜짐=1')
	Assert-That "$($One.Name): 일하는 동안 물 주기 태그가 보임" (@($Workers | Where-Object { $_ -match '하는중=1' }).Count -gt 0)
}
"NETCHECK_RESULT fail=$Fail"

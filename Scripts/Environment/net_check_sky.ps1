# 밤하늘 2인 확인(헤드리스): 호스트와 접속한 사람이 같은 하늘(몇 번째 밤 · 두 달 모양 · 둘째 달 자리 · 별이 돈 정도 · 오로라)을 보는지 견준다.
# 하늘은 복제하지 않고 각자 게임 시각으로 계산하므로, 시각만 맞으면 같아야 한다. 결과: Saved\NetCheckSky\, 다르면 종료 코드 1.
#
#   powershell -File Scripts\Environment\net_check_sky.ps1
param([int]$Port = 17793, [int]$Start = 70, [string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox")

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$OutDir = Join-Path $Root "Saved\NetCheckSky"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"
$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
# 하루를 길게 해 두 사람이 조금 다른 때에 찍어도 같은 값이 나오게 한다. 시각 0.96 = 첫 밤의 한복판 앞
$ServerCmds = "grim.Time.DayLength 100000,Grim.Creature.Time 0.96 $($Start - 25)," + ((0..5 | ForEach-Object { "Grim.At $($Start + $_ * 8) Grim.Sky.Status" }) -join ",")
$ClientCmds = (0..8 | ForEach-Object { "Grim.At $($Start - 12 + $_ * 8) Grim.Sky.Status" }) -join ","

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map $Map
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	$Server = Start-Process -FilePath $Exe -PassThru -WindowStyle Hidden -ArgumentList (@("`"$Root\Grimoire.uproject`"", "${Map}?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
	Start-Sleep -Seconds 12
	$Client = Start-Process -FilePath $Exe -PassThru -WindowStyle Hidden -ArgumentList (@("`"$Root\Grimoire.uproject`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)
	Start-Sleep -Seconds ($Start + 50)
} finally { Exit-UnrealGate $Client, $Server }

function Get-Sky([string]$Log) {
	$Line = Select-String -Path $Log -Pattern "[Grim.Sky.Status]" -SimpleMatch | Select-Object -Last 1
	if ($Line) { ($Line.Line -split "Status\] ")[1] -replace " place=.*", "" }
}
$Host1 = Get-Sky $ServerLog
$Client1 = Get-Sky $ClientLog
"호스트: $Host1"
"접속한 사람: $Client1"
if (-not (Select-String -Path $ClientLog -Pattern "Welcomed by server" -Quiet)) { "[FAIL] 접속하지 못함"; exit 1 }
$Same = $Host1 -and $Host1 -eq $Client1
"[$(if ($Same) { 'PASS' } else { 'FAIL' })] 두 사람의 하늘이 $(if ($Same) { '같다' } else { '다르다' })"
exit $(if ($Same) { 0 } else { 1 })

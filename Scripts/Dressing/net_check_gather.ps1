# 첫 얻는 곳 2인 확인(Q335 · Q336 — docs/qa/meadow.md QA-MDW-077): L_M1_Sandbox 에 리슨 서버 + 클라이언트(-nullrhi)로 들어가
# 금 간 항아리(D07)를 호스트가 기본 공격(무속성 충격)으로 깨면 솔이 땅에 떨어지고 — 곁의 클라이언트는 10초 뒤에야 저절로 줍는다(호스트 우선),
# 들벌 둥지(D14)를 바람으로 흔들면 꿀이 떨어지고, 클라이언트가 F 로 허브 · 깨움콩 덤불 · 소금 바위를 거두면 바로 가방에(세계 공유),
# 게임 3일 뒤 깨진 항아리가 다시 놓이는지를 양쪽 덤프로 본다. 셋 중 하나(솔)는 Grim.Dressing.ForceRewardRoll 0 으로 고정한다.
#
#   powershell -File Scripts\Dressing\net_check_gather.ps1      # 결과: Saved\NetCheckGather\server.log · client.log 요약 + NETCHECK_RESULT fail=0
#
#   3   서버: 굴림 고정, 클라이언트 앞 1.3 m 에 항아리(소품은 플레이어를 보고 서므로 솔이 클라이언트 쪽 45 cm 에 — 2 m 줍기 안) · 호스트를 항아리 10 m 밖으로 · 호스트 앞 3 m 에 둥지 · 클라이언트 앞에 허브 · 덤불 · 소금 바위 셀
#   6   서버: 무속성 0.5 → 항아리(시전자 = 호스트)   기대: 「보상 Solidus ×n · <호스트> 먼저」, 클라이언트 덤프 D07 alt=1
#   6.5 서버: 바람 0.6 → 둥지                          기대: 「보상 Honey」, 클라이언트 땅에 꿀
#   9 · 10 · 11 클라이언트 F 셋                         기대: 서버 「거둠 — Herb · WakeBeanSeed · Salt」, 클라이언트 가방에 셋
#   7~16 곁의 클라이언트는 솔을 못 줍다가 → 16 넘어 「저절로 줍기: <클라이언트 폰> ← Solidus」
#   20  서버: 게임 3일 뒤 → 항아리 「다시 났다」, 22 클라이언트 덤프에 깨진 항아리 없음
#
#   -Placed : L_OpenBeta 에 놓인 것(gather_place.py — 태그 GatherDress)으로 — 스폰하지 않고 Grim.Meadow Go 로 첫 항아리 · 둥지 · 채집점 곁에 데려간다.
#             모든 항아리 · 둥지를 친다(12 · 3), 클라이언트는 첫 항아리 곁에서 솔을 기다린 뒤 허브 · 덤불 · 소금 바위 곁으로 옮겨 F(서버 · 클라이언트 시계가 1~2 초 어긋나 4 초 간격).
param(
	[int]$Port = 17799,
	[int]$RunSeconds = 90,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[switch]$Placed
)
if ($Placed) {
	if ($Map -eq "/Game/Grimoire/Maps/L_M1_Sandbox") { $Map = "/Game/Grimoire/Maps/L_OpenBeta" }
	if ($RunSeconds -eq 90) { $RunSeconds = 135 }
}

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckGather"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"

$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Taming.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}

if ($Placed) {
# 놓인 것은 서로 수백 m 떨어져 있다 — 클라이언트에 복제되는 것은 곁(넷 관련 거리 안)의 것뿐이라, 확인할 곳마다 클라이언트를 데려간다
$ServerCmds = Join-Schedule @(
	"3 Grim.Dressing.ForceRewardRoll 0",
	"3.2 Grim.Meadow Go D07_CrackedPot 0 1000 Host",
	"3.5 Grim.Meadow Go D07_CrackedPot 0 90 Client",
	"6 Grim.Meadow Hit Element.None 0.5 0 D07_CrackedPot",
	"6.5 Grim.Meadow Hit Element.Wind 0.6 0 D14_BeeNest",
	"8 Grim.Items.Dump",
	"17 Grim.Meadow Go D14_BeeNest 0 500 Client",
	"21 Grim.Meadow Go D12_Herb 0 60 Client",
	"25 Grim.Meadow Go D34_WakeBeanBush 0 60 Client",
	"29 Grim.Meadow Go D35_SaltRock 0 60 Client",
	"33 Grim.Meadow Go D07_CrackedPot 0 90 Client",
	"35 Grim.Meadow Respawn 3.01",
	"36 Grim.Meadow Dump"
)
$ClientCmds = Join-Schedule @(
	"8 Grim.Meadow Dump",
	"8.5 Grim.Items.Dump",
	"13 Grim.Items.Dump",
	"20 Grim.Items.Dump",
	"23 Grim.Meadow Interact",
	"27 Grim.Meadow Interact",
	"31 Grim.Meadow Interact",
	"32.5 Grim.Items.Dump",
	"40 Grim.Meadow Dump"
)
} else {
$ServerCmds = Join-Schedule @(
	"3 Grim.Dressing.ForceRewardRoll 0",
	"3.1 Grim.Meadow Spawn D07_CrackedPot 130 Client",
	"3.5 Grim.Meadow Go D07_CrackedPot 0 1000 Host",
	"4 Grim.Meadow Spawn D14_BeeNest 300 Host",
	"4.2 Grim.Meadow SpawnCell D12_Herb 50 Client",
	"4.3 Grim.Meadow SpawnCell D34_WakeBeanBush 90 Client",
	"4.4 Grim.Meadow SpawnCell D35_SaltRock 160 Client",
	"6 Grim.Meadow Hit Element.None 0.5 0 D07_CrackedPot",
	"6.5 Grim.Meadow Hit Element.Wind 0.6 0 D14_BeeNest",
	"8 Grim.Items.Dump",
	"20 Grim.Meadow Respawn 3.01",
	"21 Grim.Meadow Dump"
)
$ClientCmds = Join-Schedule @(
	"8 Grim.Meadow Dump",
	"8.5 Grim.Items.Dump",
	"9 Grim.Meadow Interact",
	"10 Grim.Meadow Interact",
	"11 Grim.Meadow Interact",
	"13 Grim.Items.Dump",
	"19 Grim.Items.Dump",
	"22 Grim.Meadow Dump"
)
}

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map $Map
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-GrimPlayerId=GatherHost", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
	Start-Sleep -Seconds 12
	$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-GrimPlayerId=GatherClient", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)

	Start-Sleep -Seconds $RunSeconds
} finally { Exit-UnrealGate $Client, $Server }

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Path $Log -Pattern "D07_CrackedPot|D14_BeeNest|D12_|D34_|D35_|Solidus|Honey|저절로 줍기|거둠|Grim.Meadow (Go|Hit|Spawn)|Welcomed by server|Error: " |
		Where-Object { $_.Line -notmatch "Metadata set|Command Line" } | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
}

function Get-LogTime([string]$Line) {
	if ($Line -match '^\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2}):(\d{3})\]') {
		return [datetime]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3], [int]$Matches[4], [int]$Matches[5], [int]$Matches[6], [int]$Matches[7])
	}
	return $null
}
function Get-Frame([string]$Line) { if ($Line -match '^\[[^\]]*\]\[\s*(\d+)\]') { return $Matches[1] }; return $null }

$Checks = @(
	@($ServerLog, "Grim.Meadow Hit Element.None 0.50 → [1-9]", "서버: 항아리에 기본 공격(무속성 충격)이 닿았다"),
	@($ServerLog, "\(D07_CrackedPot\): 보상 Solidus ×[1-5] · .* 먼저", "서버: 깨진 항아리에서 솔 1~5 — 친 호스트가 먼저(Q335 · Q280)"),
	@($ClientLog, "\[Client\] MeadowDump prop .* D07_CrackedPot .*alt=1", "클라이언트: 깨진 항아리(복제)"),
	@($ClientLog, "\[ItemsDump Client\] pickup .* Solidus×", "클라이언트: 땅의 솔이 보인다"),
	@($ServerLog, "저절로 줍기: .* ← Solidus", "서버: 우선권 뒤 클라이언트가 솔을 저절로 주웠다"),
	@($ClientLog, "\[ItemsDump Client\].*items=\[.*Solidus×", "클라이언트: 가방에 솔"),
	@($ServerLog, "\(D14_BeeNest\): 보상 Honey", "서버: 흔든 둥지에서 꿀이 떨어졌다(Q336)"),
	@($ClientLog, "\[ItemsDump Client\] pickup .* Honey×", "클라이언트: 땅의 꿀이 보인다(복제)"),
	@($ServerLog, "거둠 — Herb", "서버: 클라이언트 F 로 허브를 거뒀다"),
	@($ServerLog, "거둠 — WakeBeanSeed", "서버: 클라이언트 F 로 야생 깨움콩 덤불에서 씨앗을"),
	@($ServerLog, "거둠 — Salt", "서버: 클라이언트 F 로 소금 바위에서 소금을"),
	@($ClientLog, "\[ItemsDump Client\].*items=\[.*Herb×", "클라이언트: 가방에 허브(손 채집 — 바로)"),
	@($ClientLog, "\[ItemsDump Client\].*items=\[.*WakeBeanSeed×", "클라이언트: 가방에 깨움콩 씨앗"),
	@($ClientLog, "\[ItemsDump Client\].*items=\[.*Salt×", "클라이언트: 가방에 소금"),
	@($ServerLog, "\(D07_CrackedPot\): 게임 .* 일 — 다시 났다", "서버: 게임 3일 뒤 항아리가 다시(Q153)")
)
$Fail = 0
foreach ($C in $Checks) {
	if (Select-String -Path $C[0] -Pattern $C[1] -Quiet) { "PASS  $($C[2])" } else { "FAIL  $($C[2])   ($($C[1]))"; $Fail++ }
}

# 우선권 10초: 솔이 떨어진 때 → 클라이언트가 처음 주운 때
$DropLine = Select-String -Path $ServerLog -Pattern "\(D07_CrackedPot\): 보상 Solidus" | Select-Object -First 1
$PickLine = Select-String -Path $ServerLog -Pattern "저절로 줍기: .* ← Solidus" | Select-Object -First 1
$Gap = if ($DropLine -and $PickLine) { ((Get-LogTime $PickLine.Line) - (Get-LogTime $DropLine.Line)).TotalSeconds } else { -1 }
if ($Gap -ge 9.5) { "PASS  서버: 곁의 클라이언트도 호스트 우선 10초가 지나서야 솔을 주웠다($([math]::Round($Gap, 1))초)" } else { "FAIL  서버: 우선권 10초 전에 주웠거나 못 주웠다($Gap 초)"; $Fail++ }

# 다시 놓임 복제: 클라이언트 마지막 MeadowDump(같은 프레임 줄들)에 D07 줄이 없으면 처음 모습
$MSum = Select-String -Path $ClientLog -Pattern "\[Client\] MeadowDump 합계" | Select-Object -Last 1
# -Placed: 클라이언트에 복제되는 것은 곁의 것뿐 — 멀리(50 m 밖) 두고 온 항아리는 돌아가야 새 모습을 받는다(관련 거리). 첫 항아리 둘레만 센다
$Near = $null
if ($Placed) { $GoLine = Select-String -Path $ServerLog -Pattern "Grim.Meadow Go D07_CrackedPot 0 → V\(X=([-\d.]+), Y=([-\d.]+)" | Select-Object -Last 1; if ($GoLine) { $Near = @([double]$GoLine.Matches[0].Groups[1].Value, [double]$GoLine.Matches[0].Groups[2].Value) } }
function Test-NearPot([string]$Line) {
	if (-not $Near) { return $true }
	if ($Line -match 'at=V\(X=([-\d.]+), Y=([-\d.]+)') { return [math]::Sqrt([math]::Pow([double]$Matches[1] - $Near[0], 2) + [math]::Pow([double]$Matches[2] - $Near[1], 2)) -le 5000 }
	return $true
}
$Broken = if ($MSum) { $Frame = Get-Frame $MSum.Line; @(Select-String -Path $ClientLog -Pattern "\[Client\] MeadowDump prop .* D07_CrackedPot " | Where-Object { (Get-Frame $_.Line) -eq $Frame -and (Test-NearPot $_.Line) }).Count } else { -1 }
if ($Broken -eq 0) { "PASS  클라이언트: 3일 뒤 깨지지 않은 항아리(마지막 덤프에 깨진 것 없음)" } else { "FAIL  클라이언트: 3일 뒤에도 깨진 항아리($Broken)"; $Fail++ }
"NETCHECK_RESULT fail=$Fail"

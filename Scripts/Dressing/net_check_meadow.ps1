# 초원 꾸밈 2인 복제 확인(헤드리스, docs/qa/meadow.md QA-MDW-020): 리슨 서버 + 클라이언트를 -game -nullrhi 로 띄우고
# 서버가 소품을 놓고 속성 자극을 준 뒤 → 클라이언트가 바뀐 모습(복제된 상태)을 보는지, 클라이언트가 F 로 곁가지를 거두고(세계 공유) 책장을 줍는지(사람별),
# 게임 3일 뒤 다시 나는지(Q153), 클라이언트 앞에 떨어진 것을 서버가 저절로 주워 클라이언트 가방에 넣는지(Q151)를 양쪽 덤프(Grim.Meadow Dump · Grim.Items.Dump)로 본다. 시간표는 두 플레이어가 모인 때부터(Grim.Taming.AfterJoin — BUG-007 처럼 고정 시계에 흔들리지 않게).
#
#   powershell -File Scripts\Dressing\net_check_meadow.ps1      # 결과: Saved\NetCheckMeadow\server.log · client.log 요약 + NETCHECK_RESULT fail=0
#
#   3   서버: 두 사람 앞 3 m 에 바람솜꽃, 클라이언트 뒤 1.5 m · 호스트 뒤에 책장, 두 사람 앞 1.2 m 에 곁가지 셀, 호스트 앞 4 m 에 목마른 들꽃
#   6   서버: 바람 1.0 → 솜꽃 둘, 물 0.5 → 들꽃           기대: 클라이언트 덤프 D01 State.Spent alt=1 · D03 State.Bloomed alt=1
#   10  클라이언트 F → 가장 가까운 곁가지                    기대: 서버 「거둠 — Wood」, 클라이언트 셀 hidden=1(공유 — 호스트 화면에서도 숨는다)
#   11  클라이언트: 자기 앞 1.5 m 에 허브 2(Grim.Items.Spawn)    기대: 서버 「저절로 줍기: <클라이언트 폰> ← Herb × 2」, 클라이언트 가방 덤프에 Herb×2(F 없이)
#   15  클라이언트 F → 책장                                   기대: 클라이언트 D21 collected=1 mine=1 · 도감 1 줄, 서버 D21 collected=1 mine=0
#   20  서버: 아침(Grim.Meadow Dawn) → 그대로, 게임 3일 뒤(Grim.Meadow Respawn 3.01)  기대: 아침엔 거둔 기록 1, 3일 뒤 서버 「1 점이 다시 났다」 · 클라이언트 거둔 기록 0 · 솜꽃 처음 모습
#   25  서버: 클라이언트 앞에 남(Nobody)이 우선권 가진 소금(Q280)   기대: 29 에 클라이언트 화면에 그대로, 10초 뒤에야 서버 「저절로 줍기 ← Salt」 · 클라이언트 가방에 Salt×1
#   40  서버: 호스트 앞 20 m 에 돌(아무도 안 줍는다) → 44 게임 하루 뒤로 사라짐 검사(Q284)   기대: 43 클라이언트에 Stone 이 보이고, 서버 「사라졌다」, 46 클라이언트 땅의 픽업 합계 0
param(
	[int]$Port = 17795,
	[int]$RunSeconds = 100,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox"
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckMeadow"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"

$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Taming.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}

$ServerCmds = "Grim.Creature.Time 0.5 0," + (Join-Schedule @(
	"3 Grim.Meadow Spawn D01_WindCotton 300 All",
	"3.2 Grim.Meadow Spawn D21_Page -150 Client",
	"3.3 Grim.Meadow Spawn D21_Page -150 Host",
	"3.5 Grim.Meadow SpawnCell D10_Branch1 120 All",
	"3.7 Grim.Meadow Spawn D03_ThirstyFlower 400 Host",
	"6 Grim.Meadow Hit Element.Wind 1 0 D01_WindCotton",
	"6.2 Grim.Meadow Hit Element.Water 0.5 0 D03_ThirstyFlower",
	"8 Grim.Meadow Dump",
	"13 Grim.Meadow Dump",
	"18 Grim.Meadow Dump",
	"19.5 Grim.Meadow Dawn",
	"20 Grim.Meadow Dump",
	"21 Grim.Meadow Respawn 3.01",
	"22 Grim.Meadow Dump",
	"25 Grim.Items.SpawnOwned Salt 1 Client Nobody",
	"28 Grim.Items.Dump",
	"40 Grim.Items.SpawnOwned Stone 1 Far Host",
	"42 Grim.Items.Dump",
	"44 Grim.Items.ExpireNow 1.01"
))
$ClientCmds = Join-Schedule @(
	"9 Grim.Meadow Dump",
	"10 Grim.Meadow Interact",
	"11 Grim.Items.Spawn Herb 2",
	"13.5 Grim.Items.Dump",
	"12.5 Grim.Meadow Dump",
	"15 Grim.Meadow Interact",
	"17 Grim.Meadow Dump",
	"17.5 Grim.Journal",
	"24 Grim.Meadow Dump",
	"29 Grim.Items.Dump",
	"38 Grim.Items.Dump",
	"43 Grim.Items.Dump",
	"46 Grim.Items.Dump"
)

# 같은 PC 의 두 인스턴스는 GameUserSettings.ini 의 같은 PlayerId 를 읽는다 — 사람별(책장) 확인을 위해 따로 준다(FGrimPlayerIdentity)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map $Map
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-GrimPlayerId=MeadowHost", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
	Start-Sleep -Seconds 10
	$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-GrimPlayerId=MeadowClient", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)

	Start-Sleep -Seconds $RunSeconds
} finally { Exit-UnrealGate $Client, $Server }

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Path $Log -Pattern "LogGrimDressing|저절로 줍기|ItemsDump|SpawnOwned|ExpireNow|사라졌다|Welcomed by server|Error: " | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
}

$Checks = @(
	@($ServerLog, "MeadowDump prop .*D01_WindCotton states=State\.Spent", "서버: 솜꽃이 비었다"),
	@($ClientLog, "\[Client\] MeadowDump prop .*D01_WindCotton states=State\.Spent=1\.0 alt=1", "클라이언트: 솜꽃 상태 · 모습 복제"),
	@($ClientLog, "\[Client\] MeadowDump prop .*D03_ThirstyFlower states=State\.Bloomed=1\.0 alt=1", "클라이언트: 들꽃이 폈다"),
	@($ServerLog, "거둠 — Wood", "서버: 클라이언트 F 로 곁가지를 거뒀다"),
	@($ClientLog, "\[Client\] MeadowDump cell .* harvested=1 hidden=1", "클라이언트: 거둔 곁가지가 숨었다"),
	@($ServerLog, "\[ListenServer\] MeadowDump cell .* harvested=1 hidden=1", "호스트 화면: 공유 곁가지도 숨었다"),
	@($ClientLog, "\[Client\] MeadowDump prop .*D21_Page .*collected=1 mine=1", "클라이언트: 책장을 주웠다(자기 화면에서 사라짐)"),
	@($ServerLog, "\[ListenServer\] MeadowDump prop .*D21_Page .*collected=1 mine=0", "호스트: 남이 주운 책장은 호스트에게 그대로"),
	@($ClientLog, "\[Client\] 도감 1 줄", "클라이언트: 도감 한 줄(소유자 복제)"),
	@($ServerLog, "저절로 줍기: .* ← Herb × 2", "서버: 클라이언트 앞 허브를 저절로 주웠다(서버 권위)"),
	@($ClientLog, "\[ItemsDump Client\].*Herb×2", "클라이언트: 가방에 허브 2(복제)"),
	# 아침(19.5)에 되돌렸다면 3일 검사(21)가 「0 개」라 이 줄이 안 난다 — 아침에는 그대로였다는 증거도 된다
	@($ServerLog, "게임 .* 일 — 1 점이 다시 났다", "서버: 아침엔 그대로, 게임 3일 뒤 곁가지가 다시 났다(Q153)"),
	@($ClientLog, "\[Client\] MeadowDump 합계 .*거둔 기록 0", "클라이언트: 3일 뒤 거둔 기록 0(마지막 덤프)", "Last"),
	@($ServerLog, "\[ItemsDump Server\] pickup .* Salt×1 .*prio=Nobody", "서버: 남이 우선권 가진 소금(Q280)"),
	@($ClientLog, "\[ItemsDump Client\] pickup .* Salt×1", "클라이언트: 우선권 동안 소금이 땅에 그대로(복제)"),
	@($ServerLog, "저절로 줍기: .* ← Salt × 1", "서버: 10초 뒤 클라이언트가 소금을 저절로 주웠다"),
	@($ClientLog, "\[ItemsDump Client\].*items=\[.*Salt×1", "클라이언트: 가방에 소금 1"),
	@($ClientLog, "\[ItemsDump Client\] pickup .* Stone×1", "클라이언트: 멀리 떨어진 돌이 보인다"),
	@($ServerLog, "Stone × 1\): 게임 .* 일 — 아무도 안 주워 사라졌다", "서버: 게임 하루 뒤 안 주운 돌이 사라졌다(Q284)"),
	@($ClientLog, "\[ItemsDump Client\] 땅의 픽업 합계.*= 0$", "클라이언트: 사라짐이 복제돼 땅이 비었다(마지막 덤프)", "Last")
)
$Fail = 0
foreach ($C in $Checks) {
	if ($C.Count -gt 3 -and $C[3] -eq "Last") {
		# 앞선 덤프(거두기 전)도 같은 글이라 — 같은 종류의 마지막 줄만 본다
		$Kind = ($C[1] -split '\.\*')[0]
		$LastLine = Select-String -Path $C[0] -Pattern $Kind | Select-Object -Last 1
		$Hit = $LastLine -and ($LastLine.Line -match $C[1])
	} else {
		$Hit = Select-String -Path $C[0] -Pattern $C[1] -Quiet
	}
	if ($Hit) { "PASS  $($C[2])" } else { "FAIL  $($C[2])   ($($C[1]))"; $Fail++ }
}
# 우선권 10초: 서버 로그 시각(「[2026.12.01-09.06.15:123]」)으로 놓은 때 → 주운 때
function Get-LogTime([string]$Line) {
	if ($Line -match '^\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2}):(\d{3})\]') {
		return [datetime]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3], [int]$Matches[4], [int]$Matches[5], [int]$Matches[6], [int]$Matches[7])
	}
	return $null
}
$SpawnLine = Select-String -Path $ServerLog -Pattern "\[Server\] SpawnOwned Salt" | Select-Object -First 1
$PickLine = Select-String -Path $ServerLog -Pattern "저절로 줍기: .* ← Salt" | Select-Object -First 1
$Gap = if ($SpawnLine -and $PickLine) { ((Get-LogTime $PickLine.Line) - (Get-LogTime $SpawnLine.Line)).TotalSeconds } else { -1 }
if ($Gap -ge 9.5) { "PASS  서버: 소금은 우선권 10초가 지나서야 주워졌다($([math]::Round($Gap, 1))초)" } else { "FAIL  서버: 우선권 10초 전에 주웠거나 못 주웠다($Gap 초)"; $Fail++ }
"NETCHECK_RESULT fail=$Fail"

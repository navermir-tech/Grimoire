# 마법탑 리디자인 3 단계(게임 연결) 2인 확인(헤드리스): 리슨 서버 + 클라이언트를 -game -nullrhi 로 L_OpenBeta 에 띄운다.
#   ① 처음 깬 자리: 두 사람이 기숙사 침대 곁 PlayerStart(TowerDorm1 ~ 8)에서 — 서로 다른 방, 23 m 기숙사 바닥 위
#   ② 원판 문(계단참 문): 원판이 대홀(0 m)에 있을 때 23 m 계단참에서 우물 쪽으로 걸으면 문에 막혀 계단참에 남는다(떨어지지 않는다)
#   ③ 원판을 23 m 로 부르면(Grim.Tower.Disc 4) 그 계단참 문이 열리고 빛 다리가 켜진다 — 걸어서 원판 위로 올라선다
#   ④ 원판을 타고 대홀로(Grim.Tower.Disc 1) — 원판과 함께 내려온다
#   ⑤ 클라이언트도 같은 문 상태를 본다(GrimTowerDisc[Client] 줄 — ApplyState 가 상태가 바뀔 때마다 남긴다)
#
#   powershell -File Scripts\Tutorial\net_check_tower3.ps1      # 끝 줄 TOWER3CHECK_RESULT fail=0
#
# 자리(탑 기준 — Scripts/Tutorial/tower3_plan.py): 탑 가운데 = 월드 (0, 0), 대홀 바닥 = 월드 Z 4800, 23 m 계단참은 방위 약 180°(원판 다리 방향 Stops[2].BridgeYaw).
# 시간표(초)는 두 플레이어가 모인 때(Grim.Taming.AfterJoin 2 …)부터.
param(
	[int]$Port = 17781,
	[int]$RunSeconds = 240,
	[string]$Map = "/Game/Grimoire/Maps/L_OpenBeta",
	[double]$FloorZ = 4800,       # 대홀 바닥 월드 Z
	[double]$DormZ = 2300,        # 기숙사(23 m) 바닥 — 탑 기준 cm
	[double]$LandingR = 460,      # 23 m 계단참에 세울 반지름(cm) — 원판 다리 끝(r 320)보다 바깥
	[switch]$SkipRun
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckTower3"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"

$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Taming.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}
$Feet = $FloorZ + $DormZ
$GoLanding = "Grim.Perf.Goto -$LandingR 1 0 0 0 $Feet"          # 방위 180° 계단참, 탑 가운데(+X)를 본다
$ServerCmds = Join-Schedule @(
	"1 grim.Survival.At 0 Dump",
	"2 Grim.Tower.Disc",
	"3 $GoLanding",
	"5 Grim.Terrain.Walk 0 3 0",            # ② 문 닫힘 — 우물 쪽으로 3 초
	"9 grim.Survival.At 0 Dump",
	"10 Grim.Tower.Disc 4",                 # ③ 원판 → 23 m(약 4 초)
	"17 $GoLanding",
	"19 Grim.Terrain.Walk 0 1.6 0",         # ③ 문 열림 — 빛 다리 건너 원판 위로
	"22 grim.Survival.At 0 Dump",
	"23 Grim.Tower.Disc 1",                 # ④ 타고 내려감(약 4 초)
	"32 grim.Survival.At 0 Dump",
	"33 Grim.Tower.Disc"
)
$ClientCmds = Join-Schedule @("1 grim.Survival.At 0 Dump", "2 Grim.Tower.Disc", "9 grim.Survival.At 0 Dump", "22 grim.Survival.At 0 Dump", "32 grim.Survival.At 0 Dump", "34 Grim.Tower.Disc")

if (-not $SkipRun) {
	. "$PSScriptRoot\..\QA\unreal_gate.ps1"
	Enter-UnrealGate -Map $Map
	try {
		Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
		while (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { $Port++ }
		"[마법탑 2인] 포트 $Port · 맵 $Map"
		$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
		Start-Sleep -Seconds 12
		$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)
		"[마법탑 2인] 서버 PID $($Server.Id) · 클라이언트 PID $($Client.Id)"
		$Deadline = (Get-Date).AddSeconds($RunSeconds)
		while ((Get-Date) -lt $Deadline) {
			Start-Sleep -Seconds 5
			$S = @(Select-String -Path $ServerLog -Encoding UTF8 -Pattern "AfterJoin \+33\.0s" -ErrorAction SilentlyContinue).Count
			$C = @(Select-String -Path $ClientLog -Encoding UTF8 -Pattern "AfterJoin \+34\.0s" -ErrorAction SilentlyContinue).Count
			if ($S -ge 1 -and $C -ge 1) { Start-Sleep -Seconds 3; break }
		}
	} finally { Exit-UnrealGate $Client, $Server }
}

$Fail = 0
function Check([string]$Name, [bool]$Ok, [string]$Detail) {
	if ($Ok) { "PASS  $Name  $Detail" } else { "FAIL  $Name  $Detail"; $script:Fail++ }
}
function Parse-Vec([string]$Text) {
	if ($Text -match "X=([-\d.]+),? Y=([-\d.]+),? Z=([-\d.]+)") { return [double[]]@([double]$Matches[1], [double]$Matches[2], [double]$Matches[3]) }
	return $null
}
# 덤프 한 번 = 플레이어마다 한 줄 → 덩어리[] (이름 → 위치)
function Get-Dumps([string]$Path, [string]$Role) {
	$Blocks = New-Object System.Collections.ArrayList
	$Current = $null
	foreach ($Line in (Get-Content -Encoding UTF8 $Path)) {
		if ($Line -match "\[SurvivalDump $Role\] (\S+) time=.* pos=(.*) tags=") {
			$Name = $Matches[1]; $Pos = Parse-Vec $Matches[2]
			if ($null -eq $Current -or $Current.ContainsKey($Name)) { $Current = @{}; [void]$Blocks.Add($Current) }
			$Current[$Name] = $Pos
		}
	}
	return ,$Blocks
}
$Text = Get-Content $ServerLog -Raw -Encoding UTF8
$CText = Get-Content $ClientLog -Raw -Encoding UTF8

"===== ① 처음 깬 자리"
$Firsts = @(Select-String -Path $ServerLog -Encoding UTF8 -Pattern "\[Server\] 시작 자리: (\S+) → (\S+)\(탑 방 (\d+), 후보 (\d+)" | ForEach-Object { [pscustomobject]@{ Who = $_.Matches[0].Groups[1].Value; Room = [int]$_.Matches[0].Groups[3].Value; Cands = [int]$_.Matches[0].Groups[4].Value } })
$Firsts | ForEach-Object { "  $($_.Who) → TowerDorm$($_.Room) (후보 $($_.Cands))" }
Check "두 사람 모두 기숙사 PlayerStart(후보 여덟)" ($Firsts.Count -ge 2 -and (@($Firsts | Where-Object { $_.Cands -ne 8 })).Count -eq 0) "$($Firsts.Count) 명"
Check "서로 다른 방" ((@($Firsts | Select-Object -ExpandProperty Room -Unique)).Count -ge 2) "$(($Firsts | ForEach-Object { $_.Room }) -join ' · ')"
$SD = Get-Dumps $ServerLog "Server"
$CD = Get-Dumps $ClientLog "Client"
$First = if ($SD.Count -gt 0) { $SD[0] } else { @{} }
$OnDorm = @($First.Values | Where-Object { $_ -and [Math]::Abs($_[2] - ($Feet + 96)) -le 60 -and [Math]::Sqrt($_[0] * $_[0] + $_[1] * $_[1]) -le 1100 })
Check "처음 덤프 — 두 사람이 23 m 기숙사 바닥 위(탑 r 11 m 안)" ($OnDorm.Count -ge 2) "$(($First.Values | ForEach-Object { if ($_) { '(' + (($_ | ForEach-Object { [Math]::Round($_) }) -join ', ') + ')' } }) -join ' ')"

"===== ② ③ 원판 문 · 걸어 오르기"
$Walks = @(Select-String -Path $ServerLog -Encoding UTF8 -Pattern "\[Walk\] 끝 \(([-\d]+), ([-\d]+), ([-\d]+)\).*떨어지는 중 (\S+)" | ForEach-Object { [pscustomobject]@{ X = [double]$_.Matches[0].Groups[1].Value; Y = [double]$_.Matches[0].Groups[2].Value; Z = [double]$_.Matches[0].Groups[3].Value; Falling = $_.Matches[0].Groups[4].Value } })
$Walks | ForEach-Object { "  걷기 끝 ($($_.X), $($_.Y), $($_.Z)) 떨어지는 중 $($_.Falling)" }
$Stand = $Feet + 96
if ($Walks.Count -ge 1) {
	$W = $Walks[0]; $R = [Math]::Sqrt($W.X * $W.X + $W.Y * $W.Y)
	Check "원판이 없을 때: 계단참 문에 막혀 계단참에 남음" ($R -ge 300 -and [Math]::Abs($W.Z - $Stand) -le 60) "r $([Math]::Round($R)) cm · Z $($W.Z)"
} else { Check "원판이 없을 때: 계단참 문에 막혀 계단참에 남음" $false "걷기 로그 없음" }
if ($Walks.Count -ge 2) {
	$W = $Walks[1]; $R = [Math]::Sqrt($W.X * $W.X + $W.Y * $W.Y)
	Check "원판이 왔을 때: 빛 다리 건너 원판 위(r < 2.6 m)" ($R -lt 260 -and [Math]::Abs($W.Z - $Stand) -le 80) "r $([Math]::Round($R)) cm · Z $($W.Z)"
} else { Check "원판이 왔을 때: 빛 다리 건너 원판 위(r < 2.6 m)" $false "걷기 로그 없음" }

"===== ④ 원판 타고 대홀로"
$Last = if ($SD.Count -gt 0) { $SD[$SD.Count - 1] } else { @{} }
$Rider = @($Last.Values | Where-Object { $_ -and [Math]::Sqrt($_[0] * $_[0] + $_[1] * $_[1]) -lt 260 -and [Math]::Abs($_[2] - ($FloorZ + 96)) -le 80 })
Check "타고 내려와 대홀 원판 위" ($Rider.Count -ge 1) "$(($Last.Values | ForEach-Object { if ($_) { '(' + (($_ | ForEach-Object { [Math]::Round($_) }) -join ', ') + ')' } }) -join ' ')"

"===== ⑤ 문 상태(서버 · 클라이언트)"
function Get-Gates([string]$Path, [string]$Role) {
	@(Select-String -Path $Path -Encoding UTF8 -Pattern "GrimTowerDisc\[$Role\] 서는 곳 (-?\d+) · 문 (\S+) · 문 메시 (\S+) · 빛 다리 (\S+)" | ForEach-Object { [pscustomobject]@{ Stop = [int]$_.Matches[0].Groups[1].Value; Gates = $_.Matches[0].Groups[2].Value; Meshes = $_.Matches[0].Groups[3].Value; Bridge = $_.Matches[0].Groups[4].Value } })
}
function Gate-Ok($Row) {
	# 서 있는 곳의 문만 열리고(O) 다리 있는 다른 계단참 문은 모두 닫힘(X). 움직이는 중(-1)은 모두 닫힘
	for ($i = 0; $i -lt $Row.Gates.Length; $i++) {
		$G = $Row.Gates[$i]; $M = $Row.Meshes[$i]
		if ($G -eq '-') { continue }
		$Want = if ($i -eq $Row.Stop) { 'O' } else { 'X' }
		if ($G -ne $Want) { return $false }
		if ($M -ne '-' -and $M -ne $Want) { return $false }
	}
	return $true
}
foreach ($Role in @("Server", "Client")) {
	$Rows = Get-Gates $(if ($Role -eq "Server") { $ServerLog } else { $ClientLog }) $Role
	$Rows | ForEach-Object { "  [$Role] 서는 곳 $($_.Stop) · 문 $($_.Gates) · 문 메시 $($_.Meshes) · 빛 다리 $($_.Bridge)" }
	$Seen = @($Rows | Select-Object -ExpandProperty Stop -Unique)
	Check "[$Role] 대홀(1) · 움직임 · 23 m(4) · 다시 대홀을 모두 거침" (($Seen -contains 1) -and ($Seen -contains -1) -and ($Seen -contains 4)) "$($Seen -join ' → ')"
	Check "[$Role] 그때마다 서 있는 곳 문만 열림(문 메시도 같이)" ($Rows.Count -ge 3 -and (@($Rows | Where-Object { -not (Gate-Ok $_) })).Count -eq 0) "$($Rows.Count) 줄"
	$At2 = @($Rows | Where-Object { $_.Stop -eq 4 })
	Check "[$Role] 23 m 에서 빛 다리 켬" ($At2.Count -ge 1 -and $At2[0].Bridge -eq "켬") ""
}
Check "오류 줄 없음(서버)" (-not ($Text -match "(?m)^.*Error: .*GrimTowerDisc")) ""

"TOWER3CHECK_RESULT fail=$Fail"

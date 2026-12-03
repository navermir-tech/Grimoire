# 맵에 놓인 사물의 처음 휴면(DORM_Initial, 2026-11-30 최적화 패스 — docs/qa/perf.md QA-PRF-011) 2인 확인(헤드리스):
# L_OpenBeta 에 리슨 서버 + 클라이언트. 클라이언트가 멀리(탑 방) 있을 때 서버가 맵의 바람솜꽃을 모두 바람으로 비우고 →
# 둘이 솜꽃 곁으로 가면 클라이언트도 「비었다」를 받는지, 멀리(고목) 갔다 돌아와 소품이 다시 스트리밍돼도 이중 바인딩 ensure 가 안 뜨는지 본다.
#
#   powershell -File Scripts\Perf\net_check_startup_dormancy.ps1      # 결과: Saved\NetCheckDormancy\server.log · client.log 요약 + NETCHECK_RESULT fail=0
#   -ExtraArgs "-dpcvars=Grim.Net.StartupDormancy=0"                    # 예전 동작으로 같은 점검(비교용)
#
#   3   서버: Grim.Meadow Hit Element.Wind 1 0 D01_WindCotton(맵 전체)   기대: 서버 덤프 D01 State.Spent
#   6   서버: 둘 다 첫 솜꽃 곁으로(Grim.Meadow Go … All)                 기대: 13 초 클라이언트 덤프 D01 State.Spent=1.0 alt=1
#   16  서버: 둘 다 고목(1.5 km 밖)으로 → 26 다시 솜꽃 곁                 기대: 다시 스트리밍된 소품에서 ensure 없음, 33 초 클라이언트 덤프도 Spent
param(
	[int]$Port = 17797,
	[int]$RunSeconds = 150,
	[string]$Map = "/Game/Grimoire/Maps/L_OpenBeta",
	[string]$ExtraArgs = ""
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckDormancy"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"

$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-forcelogflush", "-windowed", "-ResX=320", "-ResY=240")
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"
if ($ExtraArgs) { $Common += $ExtraArgs.Split(" ", [System.StringSplitOptions]::RemoveEmptyEntries) }

function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Taming.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}

$ServerCmds = "Grim.Creature.Time 0.5 0," + (Join-Schedule @(
	"1 Grim.Perf.Net joined 1",
	"3 Grim.Meadow Hit Element.Wind 1 0 D01_WindCotton",
	"4 Grim.Meadow Dump",
	"6 Grim.Meadow Go D01_WindCotton 0 400 All",
	"14 Grim.Meadow Dump",
	"16 Grim.Go GiantTree",
	"26 Grim.Meadow Go D01_WindCotton 0 400 All",
	"34 Grim.Meadow Dump",
	"35 Grim.Perf.Net back 2"
))
$ClientCmds = Join-Schedule @(
	"2 Grim.Meadow Dump",
	"13 Grim.Meadow Dump",
	"33 Grim.Meadow Dump"
)

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map $Map
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-GrimPlayerId=DormHost", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
	Start-Sleep -Seconds 10
	$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-GrimPlayerId=DormClient", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)

	Start-Sleep -Seconds $RunSeconds
} finally { Exit-UnrealGate $Client, $Server }

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Path $Log -Pattern "MeadowDump 합계|D01_WindCotton|Grim.Meadow (Go|Hit)|GrimPerfNet|Ensure condition|Welcomed by server" | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' } | Select-Object -First 40
}

# 덤프 순서: 클라이언트 덤프 1(멀리) · 2(곁) · 3(돌아온 뒤)
$ClientDumps = @(Select-String -Path $ClientLog -Pattern "\[Client\] MeadowDump 합계" | ForEach-Object { $_.LineNumber })
function Spent-Between([int]$From, [int]$To) {
	@(Select-String -Path $ClientLog -Pattern "\[Client\] MeadowDump prop .*D01_WindCotton states=State\.Spent=1\.0 alt=1" | Where-Object { $_.LineNumber -gt $From -and $_.LineNumber -le $To }).Count
}
$Fail = 0
$Checks = @(
	@((Select-String -Path $ServerLog -Pattern "\[ListenServer\] MeadowDump prop .*D01_WindCotton states=State\.Spent" -Quiet), "서버: 맵의 솜꽃이 비었다"),
	@(($ClientDumps.Count -ge 2 -and (Spent-Between $ClientDumps[0] $ClientDumps[1]) -gt 0), "클라이언트: 곁으로 가니 빈 솜꽃을 받았다(처음 휴면 → 깨워 복제)"),
	@(($ClientDumps.Count -ge 3 -and (Spent-Between $ClientDumps[1] $ClientDumps[2]) -gt 0), "클라이언트: 멀리 갔다 돌아와도 빈 솜꽃"),
	@((-not (Select-String -Path $ServerLog, $ClientLog -Pattern "Ensure condition failed" -Quiet)), "ensure 없음(다시 스트리밍된 소품의 이중 바인딩)")
)
foreach ($C in $Checks) { if ($C[0]) { "PASS  $($C[1])" } else { "FAIL  $($C[1])"; $Fail++ } }
"NETCHECK_RESULT fail=$Fail"

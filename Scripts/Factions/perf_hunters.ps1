# 사냥꾼 무게 재기(QA-HUN-005 · QA-HUN-013, P3) — 헤드리스 리슨 호스트 + 참가자 1 ~ 3. 문지기를 거친다.
#
#   powershell -File Scripts\Factions\perf_hunters.ps1                                         # 2인(언리얼 둘) 6 → 12 → 18 늘리기. 끝에 PERF_HUNTERS 표
#   powershell -File Scripts\Factions\perf_hunters.ps1 -Guests 3 -Set Large -UserApproved       # 4인(언리얼 넷) 대형 야영지 일곱, 세 번 되풀이
#   ... -Set Large -Cycles40 3                                                                  # 그 뒤 생물을 진짜 40 으로 세 번 더(예산 판정 판)
#   powershell -File Scripts\Factions\perf_hunters.ps1 -Guests 3 -Set Large -UserApproved -Package C:\Dev\Grimoire-local\builds\<폴더> -InstanceGb 1.5   # 패키지 exe 로
#   powershell -File Scripts\Factions\perf_hunters.ps1 -Guests 3 -Set Large -PlanOnly          # 띄우지 않고 명령 시간표만
#   ... -ExtraArgs "-dpcvars=Grim.Net.SubLevelWorldSettings=0"                                  # 호스트 · 참가자 모두에 더할 명령줄(전후 측정)
#   powershell -File Scripts\Factions\perf_hunters.ps1 -AnalyzeOnly -LogDir Saved\Perf\hunters\4p-large-1   # 남은 로그만 다시 표로
#
# Ramp: L_OpenBeta 에서 생물 40(재칼로프 무리) 옆에 사냥꾼을 6 → 12 → 18 로 늘리며(추적자 · 도살자 · 대장을 고르게) 모두 호스트와 싸우게 한다.
# Large: 생물 40 만 → 대형 야영지(대장 1 + 추적자 2 + 도살자 2, 싸움이 붙으면 대장이 추적자 둘을 불러 일곱)를 -Cycles 번 되풀이한다.
#        되풀이마다 Grim.Hunters.Clear 로 지우고 생물만 다시 잰다 — 같은 판 안의 흔들림을 보려고(Q438 ② · Q441 ①).
# 구간마다 서버 월드 틱(Grim.Perf.Sample) · 연결별 대역폭과 복제 객체(Grim.Perf.Net)를 잰다. 호스트는 GrimSuperCheat 1(쓰러지지 않게).
# Grim.Go 가 모든 플레이어를 2 m 간격으로 무리 곁에 세우므로 참가자 셋도 같은 사냥꾼을 받는다.
# 예산(docs/systems/performance): 리슨 호스트 서버 몫 게임 스레드 4 ms(4인) · 플레이어 1인 서버 → 클라이언트 평균 15 · 전투 최대 40 kB/s · 복제 액터 300.
#
# 언리얼을 셋 이상 띄우는 것(-Guests 2 이상)은 사용자 허락이 있을 때만이다 — -UserApproved 없이는 띄우지 않는다(31 GB 메모리, 12-09 「4인 사냥꾼도 측정해줘」가 한 번 허락).
# 메모리: 2인 12-06 에 언리얼 2.6 + 2.7 GB. 4인은 약 10.7 GB 라 문지기 문턱을 14 GB 로 올리고(낮추지 않는다), 참가자를 띄우기 전마다 남은 메모리가 -GuestMinFreeGb 이상인지 본다.
# -Package: 에디터 -game 대신 쿡한 Development 패키지(docs/dev/packaging)의 exe 를 호스트 · 참가자 모두에 쓴다(버전이 섞이면 접속이 깨진다).
#   셋 이상일 때 문턱은 (인스턴스 수 × -InstanceGb) + -GuestMinFreeGb — 패키지 2인 판의 「언리얼 최고」로 -InstanceGb 를 준다. 문지기 기본(12 GB) 아래로는 내려가지 않는다.
#   문지기는 UnrealEditor 만 보므로, 패키지로 띄울 때는 다른 Grimoire.exe 가 돌면 띄우지 않는다.
param(
	[int]$Port = 17821,
	[string]$Map = "/Game/Grimoire/Maps/L_OpenBeta",
	[int]$ClientStart = 15,
	[ValidateRange(1, 3)][int]$Guests = 1,
	[ValidateSet("Ramp", "Large")][string]$Set = "Ramp",
	[ValidateRange(1, 5)][int]$Cycles = 3,
	[ValidateRange(0, 5)][int]$Cycles40 = 0,
	[int]$GuestGap = 15,
	[double]$MinFreeGb = 0,
	[double]$GuestMinFreeGb = 4,
	[string]$Label = "",
	[switch]$UserApproved,
	[switch]$AnalyzeOnly,
	[switch]$PlanOnly,
	[string]$LogDir = "",
	[string]$Package = "",
	[double]$InstanceGb = 2.7,
	[string]$ExtraArgs = ""
)

$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not $Label) { $Label = if ($Guests -eq 1 -and $Set -eq "Ramp") { "" } else { "$($Guests + 1)p-$($Set.ToLower())" } }
$OutDir = if ($LogDir) { if ([IO.Path]::IsPathRooted($LogDir)) { $LogDir } else { Join-Path $Root $LogDir } } elseif ($Label) { Join-Path $Root "Saved\Perf\hunters\$Label" } else { Join-Path $Root "Saved\Perf\hunters" }
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "net-server.log"
$ClientLogs = @(1..$Guests | ForEach-Object { Join-Path $OutDir $(if ($Guests -eq 1) { "net-client.log" } else { "net-client$_.log" }) })
if ($Package) {
	$Exe = if (Test-Path $Package -PathType Leaf) { $Package } else { Join-Path $Package "Windows\Grimoire\Binaries\Win64\Grimoire.exe" }
	if (-not (Test-Path $Exe)) { "[perf_hunters] 패키지 exe 가 없다 — $Exe"; exit 1 }
	$ProjectArg = @()
	$Common = @()
} else {
	$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
	$ProjectArg = @("`"$(Join-Path $Root "Grimoire.uproject")`"")
	$Common = @("-game")
}
if ($ExtraArgs) { $Common += @($ExtraArgs -split " " | Where-Object { $_ }) }
$Common += @("-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-forcelogflush", "-windowed", "-ResX=320", "-ResY=240")

# 참가자 i(0 부터)를 띄우는 시각(서버 초). 마지막 참가자가 들어온 뒤 첫 구간을 잰다 — 2인 판은 예전처럼 70 초.
$GuestAt = @(0..($Guests - 1) | ForEach-Object { $ClientStart + $_ * $GuestGap })
$T0 = if ($Guests -eq 1) { 70 } else { $GuestAt[-1] + 75 }
$Camp = "Grim.Hunters.Spawn Tracker 25 2;Grim.Hunters.Spawn Butcher 20 2"
$Gather = "Grim.Go Jackalope;Grim.Spawn Jackalope 40 15"

# 구간: 이름, 재기 시작(서버 초), 그 10 초 전에 할 일
$Phases = @()
if ($Set -eq "Ramp") {
	$Phases += , @("h-creatures40", $T0, $Gather)
	foreach ($N in 6, 12, 18) { $Phases += , @("h-hunters$N", ($T0 + 35 * ($N / 6)), "$Camp;Grim.Hunters.Spawn Officer 25 2;Grim.Hunters.Engage") }
} else {
	# base = 생물만, camp = 대형 일곱. 뒤 숫자는 생물 수 — Grim.Spawn 은 한 번에 20 까지라 $Gather 는 20 + 원래 무리 3 = 23(12-06 2인 표의 「생물 40」도 이것).
	# -Cycles40 은 그 뒤 같은 자리에 20 마리를 더 불러(Grim.Spawn 두 번 = 40) 되풀이한다(예산 판정은 이쪽). 실제 수는 표의 「생물」 칸 — 원래 무리(에디터 3 · 패키지 9 언저리)가 더해진다.
	# 되풀이 간격 70 초: 일곱 재기(B+35 ~ B+55)가 다음 되풀이의 Clear(B+60)보다 먼저 끝나게(60 초였던 12-09 첫 두 판은 마지막 5 초가 겹쳤다).
	for ($K = 0; $K -lt $Cycles + $Cycles40; $K++) {
		$B = $T0 + 70 * $K
		$Herd = if ($K -lt $Cycles) { 23 } else { 40 }
		$Pre = if ($K -eq 0) { $Gather } elseif ($K -eq $Cycles) { "Grim.Hunters.Clear;Grim.Spawn Jackalope 20 15" } else { "Grim.Hunters.Clear" }
		$Phases += , @("c$($K + 1)-base$Herd", $B, $Pre)
		$Phases += , @("c$($K + 1)-camp$Herd", ($B + 35), "$Camp;Grim.Hunters.Spawn Officer 25 1;Grim.Hunters.Engage")
	}
}
$End = $Phases[-1][1] + 25

$ServerCmds = @("t.MaxFPS 60", "GrimSuperCheat 1", "Grim.Creature.Time 0.45 5")
foreach ($P in $Phases) {
	foreach ($Pre in ($P[2] -split ";")) { $ServerCmds += "Grim.At $($P[1] - 10) $Pre" }
	$ServerCmds += "Grim.At $($P[1] - 1) Grim.Hunters.Dump"
	$ServerCmds += "Grim.Perf.Net $($P[0]) 20 $($P[1])"
	$ServerCmds += "Grim.Perf.Sample server-$($P[0]) 20 $($P[1])"
}
$ServerCmds += "Grim.Perf.Sample done 0.5 $End"
# 참가자의 시계는 띄운 때부터다 — 그만큼 당긴다(2인 판과 같은 방식, 몇 초 어긋날 수 있다)
$ClientCmdsOf = { param($Offset) @("t.MaxFPS 60") + @($Phases | ForEach-Object { "Grim.Perf.Net $($_[0]) 20 $($_[1] - $Offset)" }) }

if ($PlanOnly) {
	"[perf_hunters] 계획만 — 참가자 띄우는 때(서버 초) $($GuestAt -join ' · ') · 끝 $End 초"
	"서버: " + ($ServerCmds -join " , ")
	for ($I = 0; $I -lt $Guests; $I++) { "참가자 $($I + 1): " + ((& $ClientCmdsOf $GuestAt[$I]) -join " , ") }
	exit 0
}

if (-not $AnalyzeOnly) {
	if ($Guests -ge 2 -and -not $UserApproved) {
		"[perf_hunters] 띄우지 않음: 참가자 $Guests = 언리얼 $($Guests + 1). 셋 이상은 사용자 허락이 있을 때만 -UserApproved 로 돌린다."
		exit 3
	}
	. "$PSScriptRoot\..\QA\unreal_gate.ps1"
	# 문턱은 문지기 기본값 아래로 내려가지 않는다. 참가자가 늘면 한 사람당 2.7 GB 를 더 본다(4인 14 GB).
	$Floor = [double](Get-UnrealMinFreeGb $Map)
	# 셋 이상이면 에디터는 14 GB(4인), 패키지는 인스턴스 수 × -InstanceGb + 바닥 -GuestMinFreeGb
	$Crowd = if ($Guests -lt 2) { 0 } elseif ($Package) { [Math]::Ceiling(($Guests + 1) * $InstanceGb + $GuestMinFreeGb) } else { 14 }
	$Need = [Math]::Max([Math]::Max($Floor, $MinFreeGb), $Crowd)
	if ($Package) {
		$Games = @(Get-Process -Name Grimoire -ErrorAction SilentlyContinue)
		if ($Games.Count) { "[perf_hunters] 띄우지 않음: 다른 Grimoire.exe 가 돈다 — PID $(($Games | ForEach-Object Id) -join ', ')"; exit 3 }
	}
	Enter-UnrealGate -Map $Map -MinFreeGb $Need
	$Started = @()
	try {
		Remove-Item (@($ServerLog) + $ClientLogs) -ErrorAction SilentlyContinue
		$Server = Start-Process -FilePath $Exe -PassThru -WindowStyle Hidden -ArgumentList ($ProjectArg + @("$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$($ServerCmds -join ",")`"", "-GrimPlayerId=PerfHost") + $Common)
		$Started += $Server
		"[perf_hunters] 호스트 PID $($Server.Id) · 문턱 $Need GB · 구간 $($Phases.Count) · 끝 $End 초"
		$Launched = Get-Date
		$Aborted = ""
		for ($I = 0; $I -lt $Guests; $I++) {
			$Wait = $GuestAt[$I] - ((Get-Date) - $Launched).TotalSeconds
			if ($Wait -gt 0) { Start-Sleep -Seconds $Wait }
			$FreeGb = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
			if ($I -gt 0 -and $FreeGb -lt $GuestMinFreeGb) { $Aborted = "참가자 $($I + 1) 앞 남은 메모리 $([Math]::Round($FreeGb, 1)) GB < $GuestMinFreeGb GB"; break }
			$Offset = [int]((Get-Date) - $Launched).TotalSeconds
			$Client = Start-Process -FilePath $Exe -PassThru -WindowStyle Hidden -ArgumentList ($ProjectArg + @("127.0.0.1:$Port", "-abslog=`"$($ClientLogs[$I])`"", "-ExecCmds=`"$((& $ClientCmdsOf $Offset) -join ",")`"", "-GrimPlayerId=PerfGuest$($I + 1)") + $Common)
			$Started += $Client
			"[perf_hunters] 참가자 $($I + 1) PID $($Client.Id) · 서버 +$Offset 초 · 그때 남은 메모리 $([Math]::Round($FreeGb, 1)) GB"
		}
		if ($Aborted) {
			"[perf_hunters] 접음: $Aborted — 띄운 것이 맵을 다 읽도록 45 초 기다린 뒤 끈다"
			Start-Sleep -Seconds 45
		} else {
			$Until = $Launched.AddSeconds($End + 300)
			$Low = 99.0
			while (-not $Server.HasExited -and (Get-Date) -lt $Until) {
				$FreeGb = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
				$Low = [Math]::Min($Low, $FreeGb)
				if ($FreeGb -lt 1.0 -and ((Get-Date) - $Launched).TotalSeconds -gt $GuestAt[-1] + 60) { $Aborted = "도는 중 남은 메모리 $([Math]::Round($FreeGb, 1)) GB < 1 GB"; "[perf_hunters] 접음: $Aborted"; break }
				if ((Test-Path $ServerLog) -and (Select-String -Path $ServerLog -Pattern "GrimPerf|name=done" -SimpleMatch -Quiet)) { Start-Sleep -Seconds 3; break }
				Start-Sleep -Seconds 2
			}
			"[perf_hunters] 도는 동안 PC 남은 메모리 최저 $([Math]::Round($Low, 1)) GB"
		}
	} finally { Exit-UnrealGate $Started }
}

function Get-Field([string]$Line, [string]$Key) { if ($Line -match "\|$Key=([^|]+)") { $Matches[1] } else { "" } }
function Get-LastLine([string]$Path, [string]$Pattern) {
	if (-not (Test-Path $Path)) { return "" }
	$Hit = Select-String -Encoding UTF8 -Path $Path -Pattern $Pattern -SimpleMatch -ErrorAction SilentlyContinue | Select-Object -Last 1
	if ($Hit) { $Hit.Line } else { "" }
}
$Dumps = @(if (Test-Path $ServerLog) { Select-String -Encoding UTF8 -Path $ServerLog -Pattern "\[HunterDump\] Server count=(\d+)" })
$Rows = @()
for ($Index = 0; $Index -lt $Phases.Count; $Index++) {
	$Name = $Phases[$Index][0]
	$S = Get-LastLine $ServerLog "GrimPerf|name=server-$Name|"
	$N = Get-LastLine $ServerLog "GrimPerfNet|name=$Name|"
	$PerGuest = @($ClientLogs | ForEach-Object { Get-Field (Get-LastLine $_ "GrimPerfNet|name=$Name|") 'in_kBps' })
	$Rows += [pscustomobject]@{
		Name = $Name
		Hunters = if ($Dumps.Count -gt $Index) { $Dumps[$Index].Matches[0].Groups[1].Value } else { "?" }
		Creatures = Get-Field $S 'creatures'
		Connections = Get-Field $N 'connections'
		World = Get-Field $S 'world_ms'
		Frame = Get-Field $S 'frame_ms'
		Out = Get-Field $N 'out_kBps'
		In = Get-Field $N 'in_kBps'
		Guest = ($PerGuest | ForEach-Object { if ($_) { $_ } else { "-" } }) -join " / "
		Objects = "$(Get-Field $N 'net_objects')($(Get-Field $N 'net_active'))"
		Channels = Get-Field $N 'net_channels'
	}
}
"PERF_HUNTERS ($Set · 호스트 + 참가자 $Guests = 언리얼 $($Guests + 1) · $(if ($Package) { "패키지 $Exe" } else { "에디터 -game" }))"
"| 구간 | 사냥꾼(서버) | 생물 | 연결 | 서버 월드 틱 ms | 서버 프레임 ms | 서버 → 참가자 kB/s(연결 평균) | 참가자별 받은 kB/s | 참가자 → 서버 kB/s | 복제 객체(활성) | 연결 채널 최대 |"
"|---|---|---|---|---|---|---|---|---|---|---|"
foreach ($R in $Rows) { "| $($R.Name) | $($R.Hunters) | $($R.Creatures) | $($R.Connections) | $($R.World) | $($R.Frame) | $($R.Out) | $($R.Guest) | $($R.In) | $($R.Objects) | $($R.Channels) |" }
if ($Set -eq "Large") {
	# 되풀이 묶음: 같은 조건 구간끼리 평균 · 최소 ~ 최대. 첫 되풀이(c1)는 데우는 판이라 뺀다(12-09 2인: c1 만 2.4 ms, 뒤는 1.2 ~ 1.4) — 위 표에는 다 있다.
	""
	"| 조건(c1 뺌) | 판 | 서버 월드 틱 ms 평균(최소 ~ 최대) | 서버 → 참가자 kB/s 평균(최소 ~ 최대) | 참가자별 받은 kB/s 최대 | 연결 채널 최대 |"
	"|---|---|---|---|---|---|"
	foreach ($Kind in "base23", "camp23", "base40", "camp40") {
		$Group = @($Rows | Where-Object { $_.Name -like "*-$Kind" -and $_.Name -notlike "c1-*" -and $_.World })
		if (-not ($Phases | Where-Object { $_[0] -like "*-$Kind" })) { continue }
		if (-not $Group.Count) { "| $Kind | 0 | - | - | - | - |"; continue }
		$W = @($Group | ForEach-Object { [double]$_.World }); $O = @($Group | ForEach-Object { [double]$_.Out })
		$G = @($Group | ForEach-Object { $_.Guest -split " / " } | Where-Object { $_ -ne "-" } | ForEach-Object { [double]$_ })
		$C = @($Group | ForEach-Object { if ($_.Channels) { [int]$_.Channels } else { 0 } })
		$Fmt = { param($V) "{0:N2}({1:N2} ~ {2:N2})" -f ($V | Measure-Object -Average).Average, ($V | Measure-Object -Minimum).Minimum, ($V | Measure-Object -Maximum).Maximum }
		"| $Kind | $($Group.Count) | $(& $Fmt $W) | $(& $Fmt $O) | $(if ($G.Count) { '{0:N2}' -f ($G | Measure-Object -Maximum).Maximum } else { '-' }) | $(($C | Measure-Object -Maximum).Maximum) |"
	}
}
"로그: $ServerLog · $($ClientLogs -join ' · ')"

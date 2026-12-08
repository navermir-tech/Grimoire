# 사냥꾼 2인 점검 — 헤드리스 리슨 서버 + 참가자(docs/systems/hunters 「확인」, QA-HUN-002 · 003).
#
#   powershell -File Scripts\Factions\net_check_hunters.ps1      # 끝에 NETCHECK_RESULT fail=0
#
# 순서(서버 시계 = 참가자 접속 뒤 초):
#   ① 추적자 하나를 호스트 앞 15 m 에 세우고 싸움 → 맞음(호스트 체력이 준다)
#   ② 방어막(State.Shielded) 폄 → 볼트가 막힘(막은 수가 늘고 체력 그대로)
#   ③ 방어막 걷고 시험 피하기(grim.Hunters.AutoDodge — 쏜 뒤 옆으로 4 m) → 빗나감(체력 그대로)
#   ④ 추적자를 쓰러뜨림 → 순간이동처럼 사라지고 전리품(솔 등)이 두 쪽 바닥에 같게, 한 번만
#   ⑤ 대장을 세우고 반까지 깎음 → 폭주 · 추적자 둘을 부름(두 쪽 같게) → 모두 쓰러뜨림
# 덤프([HunterDump])는 사냥꾼 체력이 바뀌지 않는 틈에 찍어 두 쪽을 견준다.
param(
	[int]$Port = 17811,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[int]$TimeoutSeconds = 400,
	# 띄우지 않고 남은 로그만 다시 판정(-LogDir 로 다른 폴더)
	[switch]$AnalyzeOnly,
	[string]$LogDir = ""
)

$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$OutDir = if ($LogDir) { $LogDir } else { Join-Path $Root "Saved\NetCheck" }
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "hunters_server.log"
$ClientLog = Join-Path $OutDir "hunters_client.log"
$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Head = @("`"$(Join-Path $Root "Grimoire.uproject")`"")
$Common = @("-game", "-nop4", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-log", "-windowed", "-ResX=320", "-ResY=240")

function Start-Game([string]$Url, [string]$Log, [string]$Cmds, [string[]]$More) {
	Start-Process -FilePath $Exe -PassThru -ArgumentList ($Head + @($Url, "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"") + $More + $Common)
}

function Wait-Log([string]$Log, [string]$Pattern, [int]$Seconds) {
	$Until = (Get-Date).AddSeconds($Seconds)
	while ((Get-Date) -lt $Until) {
		if ((Test-Path $Log) -and (Select-String -Encoding UTF8 -Path $Log -Pattern $Pattern -Quiet)) { return $true }
		if ($Server.HasExited) { break }
		Start-Sleep -Seconds 1
	}
	Write-Host "  (로그에서 '$Pattern' 을 못 봄)"
	$false
}

# 서버 명령: 「원격 접속 1 번 뒤 N 초」
$Plan = @(
	@(6, "Grim.Hunters.Spawn Tracker 15"), @(8, "Grim.Hunters.Engage"),
	@(22, "Grim.Hunters.Dump"),                                   # ① 끝
	@(23, "Grim.Hunters.Shield 1"), @(24, "Grim.Hunters.Dump"),   # ② 시작
	@(38, "Grim.Hunters.Dump"),                                   # ② 끝
	@(39, "Grim.Hunters.Shield 0"), @(39, "grim.Hunters.AutoDodge 400"), @(40, "Grim.Hunters.Dump"), # ③ 시작
	@(54, "Grim.Hunters.Dump"),                                   # ③ 끝
	@(56, "Grim.Hunters.Damage 1000 Tracker"),   # 피하기는 끝까지 켜 둔다(셋이 쏘는 ⑤ 에서 호스트가 쓰러지지 않게)
	@(62, "Grim.Hunters.Dump"),                                   # ④ 전리품
	@(63, "GrimSuperCheat 1"), @(64, "Grim.Hunters.Spawn Officer 15"), @(66, "Grim.Hunters.Engage"), @(70, "Grim.Hunters.Damage 160 Officer"),
	@(76, "Grim.Hunters.Dump"),                                   # ⑤ 폭주 · 부하
	@(78, "Grim.Hunters.Damage 10000 All"),
	@(86, "Grim.Hunters.Dump"),                                   # ⑤ 모두 쓰러짐
	@(88, "Grim.Hunters.Loot Tracker 2000"), @(88, "Grim.Hunters.Loot Butcher 2000"), @(88, "Grim.Hunters.Loot Officer 2000"),
	@(92, "HUNTERCHECK_DONE"))
$ServerCmds = ($Plan | ForEach-Object { "Grim.Save.AtLogins 1 $($_[0]) $($_[1])" }) -join ","
# 참가자 시계는 서버 「접속 뒤 N 초」와 0.5 초 안팎만 어긋난다(12-06 2인 확인) — 그래서 서버 명령 바로 뒤가 아니라
# 앞뒤 서버 명령에서 2 초 넘게 떨어진 조용한 틈 가운데에 찍는다: [1] 30(방어막 23~39) · [5] 60(사라짐 끝 ~58 ~ 대장 64) · [6] 75(폭주 70 ~ 모두 쓰러뜨림 78)
$ClientCmds = (@(22, 30, 40, 48, 52, 60, 75, 88) | ForEach-Object { "Grim.Save.At $_ Grim.Hunters.Dump" }) + @("Grim.Save.At 96 Grim.Save.Quit") -join ","

if (-not $AnalyzeOnly) {
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map $Map
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	$Server = Start-Game "$Map`?listen" $ServerLog $ServerCmds @("-port=$Port", "-GrimPlayerId=HunterHost")
	$null = Wait-Log $ServerLog "Bringing up level for play|LogLoad: Took .* seconds to LoadMap" 300
	Start-Sleep -Seconds 5
	$Client = Start-Game "127.0.0.1:$Port" $ClientLog $ClientCmds @("-GrimPlayerId=HunterGuest")
	# 명령줄 · 명령 문자열에도 이름이 찍히므로, 실제로 실행될 때의 줄(「AtLogins → 명령」)로 본다
	$null = Wait-Log $ServerLog "AtLogins → HUNTERCHECK_DONE" $TimeoutSeconds
	$null = $Client.WaitForExit(30000)
	Start-Sleep -Seconds 2
} finally { Exit-UnrealGate $Client, $Server }
}

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Encoding UTF8 -Path $Log -Pattern "LogGrimHunters|Welcomed by server|Error: " | ForEach-Object { $_.Line }
}

# 덤프 읽기: 요약 줄([HunterDump] Server count=...)과 사냥꾼 줄(#serial)
function Get-Summaries([string]$Log, [string]$Side) {
	@(Select-String -Encoding UTF8 -Path $Log -Pattern "\[HunterDump\] $Side count=(\d+) blocked=(\d+) pickups=\{([^}]*)\} players=\{([^}]*)\}" -ErrorAction SilentlyContinue |
		ForEach-Object { [pscustomobject]@{ Count = [int]$_.Matches[0].Groups[1].Value; Blocked = [int]$_.Matches[0].Groups[2].Value; Pickups = $_.Matches[0].Groups[3].Value; Players = $_.Matches[0].Groups[4].Value; LineNo = $_.LineNumber } })
}
function Get-Hunters([string]$Log, [string]$Side) {
	@(Select-String -Encoding UTF8 -Path $Log -Pattern "\[HunterDump\] $Side #(\d+) kind=(\w+) state=(\w+) hp=([\d.]+)/([\d.]+) down=(\d) enraged=(\d) casts=(\d+)" -ErrorAction SilentlyContinue |
		ForEach-Object { $G = $_.Matches[0].Groups; [pscustomobject]@{ Serial = [int]$G[1].Value; Kind = $G[2].Value; State = $G[3].Value; Hp = [double]$G[4].Value; Down = $G[6].Value; Enraged = $G[7].Value; Casts = [int]$G[8].Value; LineNo = $_.LineNumber } })
}
# 덤프의 플레이어는 PlayerId 차례 — 먼저 들어온 호스트가 첫 칸
function Get-HostHp([string]$Players) { if ($Players -match "^p\d+:([\d.]+)") { [double]$Matches[1] } else { -1 } }
# N 번째 요약 바로 앞에 찍힌 사냥꾼 줄들
function Get-HuntersAt([object[]]$Hunters, [object[]]$Summaries, [int]$Index) {
	if ($Summaries.Count -le $Index) { return @() }
	$End = $Summaries[$Index].LineNo
	$Start = if ($Index -gt 0) { $Summaries[$Index - 1].LineNo } else { 0 }
	@($Hunters | Where-Object { $_.LineNo -gt $Start -and $_.LineNo -lt $End })
}
function Format-Hunters([object[]]$List) { ($List | Sort-Object Serial | ForEach-Object { "#$($_.Serial) $($_.Kind) hp=$($_.Hp) down=$($_.Down) enraged=$($_.Enraged)" }) -join " | " }

$Fail = 0
function Test-That([string]$What, $Ok) { if ($Ok) { "PASS $What" } else { $script:Fail++; "FAIL $What" } }
$S = Get-Summaries $ServerLog "Server"
$C = Get-Summaries $ClientLog "Client"
$SH = Get-Hunters $ServerLog "Server"
$CH = Get-Hunters $ClientLog "Client"
"서버 덤프 $($S.Count) · 참가자 덤프 $($C.Count)"
Test-That "덤프가 다 찍힘(서버 8 · 참가자 8)" ($S.Count -ge 8 -and $C.Count -ge 8)
if ($S.Count -ge 8 -and $C.Count -ge 8) {
	# ① 맞음
	$Hp1 = Get-HostHp $S[0].Players
	Test-That "① 추적자가 쏴서 호스트가 맞음(체력 $Hp1)" ($Hp1 -ge 0 -and $Hp1 -lt 100)
	$Tracker = Get-HuntersAt $SH $S 0 | Select-Object -First 1
	Test-That "① 추적자가 싸우며 쏨(state=$($Tracker.State) casts=$($Tracker.Casts))" ($Tracker -and $Tracker.State -eq "Fight" -and $Tracker.Casts -ge 2)
	# ② 막음
	$HpB0 = Get-HostHp $S[1].Players; $HpB1 = Get-HostHp $S[2].Players
	Test-That "② 방어막 동안 막은 수가 늘어남($($S[1].Blocked) → $($S[2].Blocked))" ($S[2].Blocked -ge $S[1].Blocked + 2)
	Test-That "② 막으면 피해 0(체력 $HpB0 → $HpB1)" ($HpB1 -ge $HpB0)
	# 방어막 동안 호스트 체력은 저절로 차오르기만 한다 — 참가자가 본 값이 서버의 그 구간 처음 · 끝 사이면 같은 흐름
	$HpCB = Get-HostHp $C[1].Players
	Test-That "② 참가자 화면의 호스트 체력도 서버 흐름 안($HpB0 ≤ $HpCB ≤ $HpB1)" ($HpCB -ge $HpB0 - 1.0 -and $HpCB -le $HpB1 + 1.0)
	# ③ 피함
	$HpC0 = Get-HostHp $S[3].Players; $HpC1 = Get-HostHp $S[4].Players
	$CastsC0 = (Get-HuntersAt $SH $S 3 | Select-Object -First 1).Casts; $CastsC1 = (Get-HuntersAt $SH $S 4 | Select-Object -First 1).Casts
	Test-That "③ 옆으로 피하면 빗나감(쏜 수 $CastsC0 → $CastsC1, 체력 $HpC0 → $HpC1)" ($CastsC1 -ge $CastsC0 + 2 -and $HpC1 -ge $HpC0)
	# ④ 전리품
	Test-That "④ 쓰러뜨리면 사냥꾼이 없어짐(서버 $($S[5].Count) · 참가자 $($C[5].Count))" ($S[5].Count -eq 0 -and $C[5].Count -eq 0)
	Test-That "④ 전리품이 두 쪽 같게: 서버 {$($S[5].Pickups)} · 참가자 {$($C[5].Pickups)}" ($S[5].Pickups -and $S[5].Pickups -eq $C[5].Pickups)
	$Vanish = @(Select-String -Encoding UTF8 -Path $ServerLog -Pattern "사냥꾼 사라짐 Tracker" | Where-Object { $_.LineNumber -lt $S[5].LineNo }).Count # ⑤ 의 부하 추적자는 빼고
	Test-That "④ 전리품은 한 번만(사라짐 줄 $Vanish)" ($Vanish -eq 1)
	$ClientVanish = Select-String -Encoding UTF8 -Path $ClientLog -Pattern "\[Client\] 사냥꾼 #\d+ 사라짐 ([\d.]+)초" | Select-Object -First 1
	Test-That "④ 참가자 화면에서도 사라지는 연출 — $(if ($ClientVanish) { $ClientVanish.Matches[0].Groups[1].Value } else { '없음' })초(1.2 안)" ($ClientVanish -and [double]$ClientVanish.Matches[0].Groups[1].Value -le 1.25)
	# ⑤ 대장
	$SE = Get-HuntersAt $SH $S 6; $CE = Get-HuntersAt $CH $C 6
	$Officer = $SE | Where-Object { $_.Kind -eq "Officer" } | Select-Object -First 1
	Test-That "⑤ 대장이 반 아래에서 폭주(hp=$($Officer.Hp) enraged=$($Officer.Enraged))" ($Officer -and $Officer.Enraged -eq "1")
	Test-That "⑤ 대장이 추적자 둘을 부름(서버 $($S[6].Count))" ($S[6].Count -eq 3)
	Test-That "⑤ 두 쪽 같음: 서버 [$(Format-Hunters $SE)] · 참가자 [$(Format-Hunters $CE)]" ($SE.Count -gt 0 -and (Format-Hunters $SE) -eq (Format-Hunters $CE))
	# 서버 8 번째 덤프(86 초)와 참가자 마지막 덤프(88 초)
	$SLast = $S[$S.Count - 1]; $CLast = $C[$C.Count - 1]
	Test-That "⑤ 모두 쓰러뜨림(서버 $($SLast.Count) · 참가자 $($CLast.Count)), 전리품 같음 {$($SLast.Pickups)} = {$($CLast.Pickups)}" ($S.Count -ge 8 -and $SLast.Count -eq 0 -and $CLast.Count -eq 0 -and $SLast.Pickups -eq $CLast.Pickups)
	$ClientCast = Select-String -Encoding UTF8 -Path $ClientLog -Pattern "\[Client\] 사냥꾼 #\d+ 완드 빛 ([\d.]+)초" | Select-Object -First 1
	Test-That "참가자에게도 완드 빛이 먼저 보임 — $(if ($ClientCast) { $ClientCast.Matches[0].Groups[1].Value } else { '없음' })초" ($ClientCast -and [double]$ClientCast.Matches[0].Groups[1].Value -ge 0.5)
	# 예고 고리(Q444) — 볼트는 막을 수 있음. 두 화면 모두 노린 사람 머리 둘레에 띄운다
	$RingPattern = "\[(Server|Client)\] 예고 고리 (\S+) (Blockable|Dodge) ([\d.]+)초 ← (\S+)"
	$ServerRings = @(Select-String -Encoding UTF8 -Path $ServerLog -Pattern $RingPattern)
	$ClientRings = @(Select-String -Encoding UTF8 -Path $ClientLog -Pattern $RingPattern)
	$Kinds = @(($ServerRings + $ClientRings) | ForEach-Object { $_.Matches[0].Groups[3].Value } | Sort-Object -Unique)
	Test-That "예고 고리 — 서버 화면 $($ServerRings.Count) · 참가자 화면 $($ClientRings.Count) · 받는 법 [$($Kinds -join ',')]" ($ServerRings.Count -gt 0 -and $ClientRings.Count -gt 0 -and ($Kinds -join ',') -eq "Blockable")
	$Targets = @($ClientRings | ForEach-Object { $_.Matches[0].Groups[2].Value } | Sort-Object -Unique)
	"  참가자 화면에서 고리가 뜬 사람: $($Targets -join ', ')"
}
"NETCHECK_RESULT fail=$Fail"

# 젬냥 계약 전 동행 2인 확인(헤드리스) — docs/systems/companion · docs/qa/creatures 「젬냥 계약 전 동행」.
# 리슨 서버 + 클라이언트를 -game -nullrhi 로 띄우고(두 사람 모두 젬냥을 만남) 확인한다:
#   ① 젬냥 둘이 각자 주인을 따라온다(서버 덤프 — 주인마다 한 마리 · 거리) · 클라이언트도 둘을 본다(복제)
#   ② 남이 쓰다듬으면 피하고 주인은 받아 준다(클라이언트가 F 와 같은 길로 호스트 젬냥 → 「남 — 피함」, 자기 젬냥 → 「주인 — 좋아함」)
#   ③ 자막은 주인 기기만: 클라이언트 젬냥의 말은 클라이언트에만 자막 · 서버(호스트)에는 말 없는 소리, 호스트 젬냥의 말은 그 반대
#   ④ 선물은 주인만: 클라이언트 젬냥 선물 · 호스트가 바로 곁에 서 있어도 클라이언트 폰만 줍는다
#   ⑤ 조작(Q356): 클라이언트가 F 길게 → 동행 메뉴 「기다려」 → 서버에서 클라이언트 젬냥이 Wait, F 짧게 → 쓰다듬기
#   ⑥ 잠 자세(Q354): 호스트가 침대에 누우면 서버 · 클라이언트 모두 그 몸을 눕힌다(복제 태그만), 깨면 일어남
#
#   powershell -File Scripts\Companion\net_check_gemew.ps1        # 결과: Saved\NetCheckGemew\server.log · client.log 요약 + NETCHECK_RESULT fail=n
param(
	[int]$Port = 17797,
	[int]$RunSeconds = 120,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox"
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckGemew"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"
Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

# 「t 명령」 → 두 플레이어가 모이고 t 초 뒤
function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Base.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}

$ServerCmds = "Grim.Creature.Time 0.45 0," + (Join-Schedule @(
	"3 Grim.Gemew.Meet Follow All",
	"7 Grim.Gemew.Dump",
	"15 Grim.Gemew.Dump",
	"17 Grim.Gemew.MovePlayer Client HostGemew 110",
	"23 Grim.Gemew.Teleport Client",
	"21 Grim.Gemew.Dump",
	"27 Grim.Gemew.Say Feed Client",
	"31 Grim.Gemew.Say Wet Host",
	"35 Grim.Gemew.Dump",
	"38 Grim.Gemew.Gift Client",
	"44 Grim.Gemew.MovePlayer Host ClientGemew 70",
	"47 Grim.Gemew.MovePlayer Host ClientGemew 70",
	"50 Grim.Gemew.MovePlayer Host ClientGemew 70",
	"53 Grim.Gemew.MovePlayer Host ClientGemew 70",
	"56 Grim.Gemew.MovePlayer Host ClientGemew 70",
	"59 Grim.Gemew.Teleport Client",
	"61 grim.Survival.SpawnBed 0",
	"62 grim.Survival.Sleep",
	"66.5 grim.Survival.Wake",
	"68 Grim.Gemew.Dump"
))
$ClientCmds = Join-Schedule @(
	"5 Grim.Gemew.NameWindow Later",
	"7 Grim.Gemew.Dump",
	"8 Grim.Taming.Move 1 0.3 3",
	"15 Grim.Gemew.Dump",
	"18.5 Grim.Gemew.Act Interact",
	"21 Grim.Gemew.Dump",
	"24 Grim.Gemew.Act Pet",
	"35 Grim.Gemew.Dump",
	"61.5 Grim.Gemew.Hold 0.8 WaitOrFollow",
	"64.5 Grim.Gemew.Hold 0.15",
	"68 Grim.Gemew.Dump"
)

while (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { $Port++ }
"[젬냥 2인] 포트 $Port"
$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
Start-Sleep -Seconds 12
$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)
"서버 PID $($Server.Id) · 클라이언트 PID $($Client.Id)"

# 두 사람이 모인 뒤 70 초면 끝난다 — 클라이언트 덤프 마지막 줄을 기다리되 RunSeconds 를 넘기지 않는다
$Deadline = (Get-Date).AddSeconds($RunSeconds + 60)
while ((Get-Date) -lt $Deadline) {
	Start-Sleep -Seconds 3
	if ((Test-Path $ClientLog) -and (@(Select-String -Path $ClientLog -Encoding UTF8 -Pattern 'gemew-local count=').Count -ge 5)) { Start-Sleep -Seconds 2; break }
}
foreach ($P in @($Client, $Server)) { if (-not $P.HasExited) { Stop-Process -Id $P.Id -Force } }

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Path $Log -Encoding UTF8 -Pattern "LogGrimCompanion: Display|LogGrimSleepPose|저절로 줍기|Join succeeded|Welcomed by server" | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
}

$Fail = 0
function Need([string]$Text, [string]$Pattern, [string]$What) {
	if ($Text -notmatch $Pattern) { $script:Fail++; "실패: $What  (찾은 것 없음: $Pattern)" } else { "통과: $What" }
}
function NotHave([string]$Text, [string]$Pattern, [string]$What) {
	if ($Text -match $Pattern) { $script:Fail++; "실패: $What  (있으면 안 됨: $Pattern)" } else { "통과: $What" }
}
$S = Get-Content -Encoding UTF8 -Raw $ServerLog
$C = Get-Content -Encoding UTF8 -Raw $ClientLog
"===== 판정"
Need $S "Join succeeded" "클라이언트가 들어옴"
# ① 주인마다 한 마리 · 각자 따라옴(15 초 덤프 — 클라이언트가 3 초 걸은 뒤)
$Lines = @(Select-String -Path $ServerLog -Encoding UTF8 -Pattern '\[Server\] gemew owner=(\S+) pawn=(\S+) state=(\S+).* dist=(\d+)')
$Owners = @($Lines | ForEach-Object { $_.Matches[0].Groups[1].Value } | Sort-Object -Unique)
if ($Owners.Count -ne 2) { $Fail++; "실패: 서버 젬냥 주인 수 $($Owners.Count) (2 여야)" } else { "통과: 서버 젬냥 둘 — 주인 $($Owners -join ', ')" }
$Second = @($Lines | Select-Object -Skip 2 -First 2)
foreach ($L in $Second) {
	$D = [int]$L.Matches[0].Groups[4].Value
	if ($D -gt 700) { $Fail++; "실패: 걸은 뒤 젬냥이 주인에게서 $D cm($($L.Matches[0].Groups[1].Value))" } else { "통과: 걸은 뒤 $($L.Matches[0].Groups[1].Value) 의 젬냥 거리 $D cm" }
}
Need $C "\[Client\] gemew-local count=2" "클라이언트가 젬냥 둘을 본다(복제)"
Need $C "\[Client\] gemew owner=\S+ mine=1" "클라이언트가 자기 젬냥을 안다"
# ② 쓰다듬기
Need $C "Grim.Gemew.Act Interact → GrimGemew" "클라이언트 F 대상 = 젬냥"
Need $S "쓰다듬기 — \S+ 이\(가\) 남 — 피함" "남이 쓰다듬으면 피함"
Need $S "쓰다듬기 — \S+ 이\(가\) 주인 — 좋아함" "주인이 쓰다듬으면 좋아함"
# ③ 자막은 주인 기기만
Need $C "\[Client\] 젬냥 자막\(주인 기기\) Feed_" "클라이언트 젬냥 말 → 클라이언트 자막"
NotHave $S "\[Server\] 젬냥 자막\(주인 기기\) Feed_" "클라이언트 젬냥 말은 호스트 자막에 없음"
Need $S "\[Server\] 젬냥 자막\(주인 기기\) Wet_" "호스트 젬냥 말 → 호스트 자막"
NotHave $C "젬냥 자막\(주인 기기\) Wet_" "호스트 젬냥 말은 클라이언트 자막에 없음"
Need $C "\[Client\] 젬냥\(\S+\) 말 없는 소리 Talk" "클라이언트는 호스트 젬냥의 말 없는 소리만"
Need $S "\[Server\] 젬냥\(\S+\) 말 없는 소리 Talk" "호스트는 클라이언트 젬냥의 말 없는 소리만"
# ④ 선물은 주인만
$Drop = Select-String -Path $ServerLog -Encoding UTF8 -Pattern '선물 내려놓음 (\S+) ×\d+ — 주인 (\S+) 만' | Select-Object -First 1
if (-not $Drop) { $Fail++; "실패: 선물 내려놓음 없음" }
else {
	$Item = $Drop.Matches[0].Groups[1].Value
	$OwnerPawn = $Drop.Matches[0].Groups[2].Value
	$Picks = @(Select-String -Path $ServerLog -Encoding UTF8 -Pattern "저절로 줍기: (\S+) ← $Item" | ForEach-Object { $_.Matches[0].Groups[1].Value })
	if ($Picks.Count -eq 0) { $Fail++; "실패: 선물 $Item 을 아무도 안 주움(주인 $OwnerPawn)" }
	elseif (@($Picks | Where-Object { $_ -ne $OwnerPawn }).Count -gt 0) { $Fail++; "실패: 선물 $Item 을 남이 주움 — $($Picks -join ', ')" }
	else { "통과: 선물 $Item 은 주인 $OwnerPawn 만 주움(호스트가 곁에 서 있었음)" }
}
# ⑤ 조작 — 클라이언트 F 길게 · 짧게
Need $C "\[Client\] 젬냥 F 길게 → 동행 메뉴" "클라이언트 F 길게 → 동행 메뉴"
Need $C "\[Client\] 젬냥 조작 WaitOrFollow" "메뉴 칸 「기다려 / 따라와」"
Need $S "젬냥\(\S+\) 상태 Follow → Wait" "서버에서 젬냥이 기다림(클라이언트 요청)"
Need $C "\[Client\] 젬냥 F 짧게\([\d.]+ 초\) → 쓰다듬기" "클라이언트 F 짧게 → 쓰다듬기"
# ⑥ 잠 자세 — 호스트가 누우면 양쪽 모두 눕힘
Need $S "\[Server\] \S+ 누움 — GrimBed" "서버: 호스트 몸을 침대에 눕힘"
Need $C "\[Client\] \S+ 누움 — GrimBed" "클라이언트: 호스트가 누운 것을 본다(복제 태그)"
Need $C "\[Client\] \S+ 일어남 — 애님 ABP_GrimPlayer" "클라이언트: 깨면 일어남 · 원래 애님(ABP_GrimPlayer)으로"
Need $S "\[Server\] \S+ 일어남 — 애님 ABP_GrimPlayer" "서버: 깨면 원래 애님으로"
"NETCHECK_RESULT fail=$Fail"

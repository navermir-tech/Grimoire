# 나는 종 2 인 확인 — 언리얼 하나 안에서 리슨 서버 + 손님(에디터 플레이). 번개매를 불러내 뜨고 내리게 하며 0.5초마다 두 월드의 덤프를 남긴다.
# 덤프의 ai 줄(move · anim · yaw · pos)을 같은 시각 서버 ↔ 손님으로 짝지어 이동 모드 · 동작이 다른 횟수와 자리 차이를 센다. 손님 화면은 Saved\PieCreatureFlight\client.
#
#   powershell -File Scripts\Creatures\pie_creature_flight.ps1
# 다른 언리얼이 돌거나 남은 메모리가 모자라면 띄우지 않고 끝난다(exit 3).
param([string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox", [string]$Species = "ThunderHawk", [int]$MinFreeGb = 12)

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\PieCreatureFlight"
$Log = "$OutDir\editor.log"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Others = @(Get-Process -Name UnrealEditor* -ErrorAction SilentlyContinue)
$FreeGb = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
if ($Others.Count -or $FreeGb -lt $MinFreeGb) {
	"띄우지 않음 — 다른 언리얼 $($Others.Count) · 남은 메모리 $([int]$FreeGb) GB"
	exit 3
}
New-Item -ItemType Directory -Force "$OutDir\client" | Out-Null
Remove-Item $Log, "$OutDir\client\*.png" -ErrorAction SilentlyContinue

$Items = @("2 Grim.Creature.Time 0.45", "4 Grim.Creature.Spawn $Species 1 0 1500", "5 Grim.Creature.Cam $Species 1100 120 50 90",
	"8 Grim.Creature.Act Fly $Species", "24 Grim.Creature.Act Fly $Species", "52 Grim.Creature.Act Fly $Species", "58 Grim.Creature.Kill 0 $Species")
for ($T = 6.0; $T -lt 64; $T += 0.5) { $Items += "$T Grim.Creature.Dump" }
$Cmds = ($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Base.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
$Before = Get-Date
$P = Start-Process -FilePath $Exe -PassThru -ArgumentList @("`"$Project`"", $Map, "-RenderOffscreen", "-nosound", "-unattended", "-nosplash", "-nop4",
	"-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.LevelEditorPlaySettings]:PlayNetMode=PIE_ListenServer,[/Script/UnrealEd.LevelEditorPlaySettings]:PlayNumberOfClients=2,[/Script/UnrealEd.LevelEditorPlaySettings]:RunUnderOneProcess=True",
	"-ini:EditorSettings:[/Script/UnrealEd.EditorPerformanceSettings]:bThrottleCPUWhenNotForeground=False",
	"-abslog=`"$Log`"", "-ExecCmds=`"py $($PSScriptRoot.Replace([char]92, [char]47))/pie_creature_flight.py,DisableAllScreenMessages,r.MotionBlurQuality 0,t.MaxFPS 30,$Cmds`"")
"PID $($P.Id)"
# 끝날 때까지 기다린다 — 강제로 끊지 않는다. 평소의 세 배를 넘기면 죽이지 않고 알린 뒤 exit 3(wait_unreal.ps1)
. (Join-Path $PSScriptRoot "wait_unreal.ps1")
Wait-GrimUnreal $P 200 $Log "나는 종 PIE"
if (-not $P.HasExited) { exit 3 }
$Pngs = @(Get-ChildItem (Join-Path $Root "Saved\Screenshots") -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
$N = 0
# HighResShot 은 한 번에 두 장을 남긴다 — 먼저 에디터 화면, 다음이 손님 화면
for ($i = 1; $i -lt $Pngs.Count; $i += 2) { Move-Item $Pngs[$i].FullName "$OutDir\client\client_$('{0:D2}' -f $N).png" -Force; $N++ }
"손님 스크린숏 $N"

# 한 번의 덤프는 서버 월드 · 손님 월드 줄을 잇달아 찍는다 — 차례대로 짝짓는다
$Rows = @(Select-String -Path $Log -Encoding UTF8 -Pattern '\[(\w+)\] ai seed=(-?\d+) state=(\w+) .*move=(\w+) anim=(\S+) yaw=(-?\d+) pos=V\(X=(-?[\d.]+), Y=(-?[\d.]+), Z=(-?[\d.]+)\)' | ForEach-Object {
	$G = $_.Matches[0].Groups
	[pscustomobject]@{ Who = $G[1].Value; Seed = $G[2].Value; State = $G[3].Value; Move = $G[4].Value; Anim = $G[5].Value; X = [double]$G[7].Value; Y = [double]$G[8].Value; Z = [double]$G[9].Value }
})
$Pairs = 0; $MoveDiff = 0; $AnimDiff = 0; $MaxGap = 0.0; $Modes = @{}
for ($i = 0; $i + 1 -lt $Rows.Count; $i++) {
	$A = $Rows[$i]; $B = $Rows[$i + 1]
	if ($A.Seed -ne $B.Seed -or $A.Who -eq $B.Who) { continue }
	$Pairs++; $i++
	$Modes["$($A.Move)/$($A.Anim)"]++
	if ($A.Move -ne $B.Move) { $MoveDiff++ }
	if ($A.Anim -ne $B.Anim) { $AnimDiff++ }
	$MaxGap = [math]::Max($MaxGap, [math]::Sqrt([math]::Pow($A.X - $B.X, 2) + [math]::Pow($A.Y - $B.Y, 2) + [math]::Pow($A.Z - $B.Z, 2)))
}
"서버가 튼 것: " + (($Modes.GetEnumerator() | Sort-Object Name | ForEach-Object { "$($_.Name) $($_.Value)" }) -join " · ")
"PIE_FLIGHT 짝 $Pairs · 이동 모드 다름 $MoveDiff · 동작 다름 $AnimDiff · 자리 차이 최대 $([int]$MaxGap) cm"

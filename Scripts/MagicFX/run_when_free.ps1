# 무거운 프로세스가 비었을 때까지 기다렸다가 명령 하나를 돌린다. 이 머신 규칙(2026-12-03 메인 정정): 언리얼(에디터 · 게임 · 커맨드렛)은
# 한 번에 하나 — 띄우기 직전 UnrealEditor* 가 0 이고 남은 물리 메모리가 12 GB 이상일 것(RAM 31 GB, 커맨드렛 하나가 약 20 GB 를 쓴다).
# 블렌더와 합쳐 셋까지. 기다리는 동안 남의 프로세스는 건드리지 않는다(죽이지 않는다). 단계마다 따로 불러, 단계 사이에 다른 세션이 끼어들 틈을 준다.
# 자리가 나면 언리얼 잠금(Scripts/QA/unreal_gate.ps1)을 잡고 명령을 돌린 뒤 푼다. 명령이 부르는 스크립트에는 환경 변수 GRIM_UNREAL_LOCK 으로 잠금을 넘긴다.
#   powershell -File Scripts/MagicFX/run_when_free.ps1 -Run "python Scripts/MagicFX/fx_showcase.py capture --light bright"
param(
    [string]$Run = "",
    [int]$Max = 1,
    [int]$MaxTotal = 3,
    [double]$MinFreeGB = 12,
    [int]$WaitMinutes = 180,
    [string]$LockPath = "C:\Dev\Grimoire-local\locks\unreal.lock"
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
# 멈춤 표지: Saved/STOP_CHAIN 이 있으면 띄우지 않고 넘어간다 — 차례로 부르는 사슬을 도는 커맨드렛을 끊지 않고 멈출 때
if (Test-Path (Join-Path (Get-Location) "Saved\STOP_CHAIN")) { Write-Output "[run_when_free] 멈춤 표지 — 건너뜀: $Run"; exit 9 }
$deadline = (Get-Date).AddMinutes($WaitMinutes)
$n = 0; $b = 0; $free = 0
while ($true) {
    $n = @(Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue).Count
    $b = @(Get-Process blender -ErrorAction SilentlyContinue).Count
    $free = [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB, 1)
    if ($n -lt $Max -and ($n + $b) -lt $MaxTotal -and $free -ge $MinFreeGB) {
        $owner = "run_when_free PID $PID $(Get-Date -Format s)"
        if (-not (Request-UnrealTurn $MinFreeGB $LockPath $owner 30)) { break }
    }
    if ((Get-Date) -ge $deadline) { Write-Output "[run_when_free] 시간 초과 — 언리얼 $n · 블렌더 $b · 남은 메모리 $free GB"; exit 3 }
    Start-Sleep -Seconds 10
}
Write-Output ("[run_when_free] " + (Get-Date -Format HH:mm:ss) + " 언리얼 $n · 블렌더 $b · 남은 메모리 $free GB → 실행: " + $Run)
$env:GRIM_UNREAL_LOCK = Get-Content $LockPath -Raw -Encoding UTF8
try { cmd /c $Run } finally { Unlock-Unreal $LockPath $owner }
exit $LASTEXITCODE

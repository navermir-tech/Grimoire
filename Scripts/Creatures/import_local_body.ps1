# 로컬 전용 리깅 몸을 가져온다 — import_local_body.py 를 두 번(① 가져오기 ② 재질 · 데이터 에셋). docs/systems/creatures.md 「로컬 전용 리깅 몸」.
# 결과는 LocalRigBodyRoot(Config/DefaultGame.ini — 기본 Content\FabDerived, git 이 무시) 아래에만 생긴다. 다른 언리얼이 돌면 시작하지 않는다.
#
#   powershell -File Scripts\Creatures\import_local_body.ps1 -Species ThunderHawk -Glb C:\...\SK_ThunderHawk_local.glb -Tint "0.22,0.24,0.30"
#   -SetupOnly : 가져오기는 건너뛰고 재질 · 데이터 에셋만 다시(색 곱을 바꿀 때)
#   -As Jackalope : 데이터 에셋만 다른 종 이름으로 만든다(가져오기는 건너뜀 — 이미 가져온 -Species 몸을 그 종이 쓰게). 지우려면 그 종 폴더를 지운다
#   -BoundsExt "210,130" : 메시 경계를 가로 ±210 · 위 +130 cm 넓힌다(나는 동작이 쉰 자세 상자 밖으로 나가는 만큼 — 블렌더에서 잰다. 아래는 안 넓힘)
#   -DonorSlots "feather,body" · -BodyMI /Game/…/MI_ThunderHawk · -Anims "idle=idle;walk=walk;…" · -WalkSpeed 150(안 주면 종 데이터의 리깅 몸 속도 값을 그대로 옮긴다)
#   -OwnSlots "ErdhenneStones=/Game/…/M_ErdhenneStones" : 따로 리깅한 부위 슬롯은 몸 재질 대신 그 재질의 자식으로
param(
	[Parameter(Mandatory = $true)][string]$Species,
	[Parameter(Mandatory = $true)][string]$Glb,
	[string]$As = "",
	[switch]$SetupOnly,
	[string]$Tint = "1,1,1",
	[string]$DonorSlots = "feather,body",
	[string]$BodyMI = "",
	[string]$Anims = "",
	[string]$WalkSpeed = "",
	[string]$BoundsExt = "",
	[string]$OwnSlots = ""
)

$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Cmd = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Project = Join-Path $Root "Grimoire.uproject"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
# 언리얼은 한 번에 하나(램 31 GB) — 돌고 있으면 기다렸다 다시 부른다(이름으로 죽이지 않는다)
$Busy = @(Get-Process | Where-Object { $_.ProcessName -match '^UnrealEditor' })
if ($Busy.Count) { Write-Output "[import_local_body] 언리얼이 돈다(PID $($Busy.Id -join ', ')) — 멈춤"; exit 2 }
if (-not (Test-Path $Glb)) { Write-Output "[import_local_body] GLB 없음 $Glb"; exit 1 }

foreach ($k in "GRIM_LOCAL_GLB", "GRIM_LOCAL_SPECIES", "GRIM_LOCAL_AS", "GRIM_LOCAL_PHASE", "GRIM_LOCAL_TINT", "GRIM_LOCAL_DONOR_SLOTS", "GRIM_LOCAL_BODY_MI", "GRIM_LOCAL_ANIMS", "GRIM_LOCAL_WALK_SPEED", "GRIM_LOCAL_BOUNDS_EXT", "GRIM_LOCAL_OWN_SLOTS") { Remove-Item "Env:$k" -ErrorAction SilentlyContinue }
$env:GRIM_LOCAL_GLB = (Resolve-Path $Glb).Path; $env:GRIM_LOCAL_SPECIES = $Species; $env:GRIM_LOCAL_TINT = $Tint; $env:GRIM_LOCAL_DONOR_SLOTS = $DonorSlots
if ($As) { $env:GRIM_LOCAL_AS = $As }
if ($BodyMI) { $env:GRIM_LOCAL_BODY_MI = $BodyMI }
if ($Anims) { $env:GRIM_LOCAL_ANIMS = $Anims }
if ($WalkSpeed) { $env:GRIM_LOCAL_WALK_SPEED = $WalkSpeed }
if ($BoundsExt) { $env:GRIM_LOCAL_BOUNDS_EXT = $BoundsExt }
if ($OwnSlots) { $env:GRIM_LOCAL_OWN_SLOTS = $OwnSlots }
$Phases = if ($As -or $SetupOnly) { @("setup") } else { @("import", "setup") }
New-Item -ItemType Directory -Force (Join-Path $Root "Saved\QA") | Out-Null
$Bad = 0
foreach ($Ph in $Phases) {
	$env:GRIM_LOCAL_PHASE = $Ph
	Write-Output "[import_local_body] $Species $Ph"
	# 스크립트의 unreal.log 줄은 표준 출력에 안 나온다(오류만 나옴) → 로그 파일에서 읽는다
	$Log = Join-Path $Root "Saved\QA\import-local-body-$Ph.log"
	Remove-Item $Log -ErrorAction SilentlyContinue
	& $Cmd $Project -run=pythonscript -script="$Root\Scripts\Creatures\import_local_body.py" -unattended -nop4 -nosplash -nullrhi -abslog="$Log" 2>&1 | Out-Null
	$Lines = @(Select-String -Path $Log -Pattern "import_local_body:|LogPython: Error" -Encoding UTF8 | ForEach-Object { $_.Line.Substring([Math]::Max(0, $_.Line.IndexOf("LogPython"))) })
	$Lines | Where-Object { $_ -notmatch "import_local_body: (Texture2D|AnimSequence|Material)" } | Select-Object -Last 14 | ForEach-Object { "  $_" }
	if (($Lines -match "LogPython: Error").Count -or -not $Lines.Count) { $Bad++; break }
}
if ($Bad) { Write-Output "FAIL"; exit 1 }
Write-Output "[import_local_body] 끝"

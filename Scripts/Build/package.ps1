# 나눠 줄 실행 파일 만들기(Windows) — 절차 · 쿡 목록은 docs/dev/packaging.
#
#   powershell -File Scripts\Build\package.ps1                      # Development
#   powershell -File Scripts\Build\package.ps1 -Config Shipping     # 치트 · 개발 콘솔이 빠진 배포판
#   powershell -File Scripts\Build\package.ps1 -CheckOnly           # 만들지 않고 로컬 전용 에셋이 섞일지만 본다
#
# 쿡도 언리얼이라 문지기(12 GB · 다른 언리얼 없음 · 잠금)를 거친다. 처음은 한 시간 넘게 걸릴 수 있어 백그라운드로 돌린다.
# 종료 코드: 0 됨 · 1 실패 · 2 로컬 전용 에셋이 있어 안 만듦 · 3 문지기가 막음(나중에 다시).
param(
	[ValidateSet("Development", "Shipping")][string]$Config = "Development",
	[string]$OutDir = "C:\Dev\Grimoire-local\builds",
	[switch]$CheckOnly
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$LogDir = Join-Path $Root "Saved\Package"
New-Item -ItemType Directory -Force $LogDir | Out-Null

# 저장소에 없는 에셋(받은 팩 · Content\FabDerived)이 Content 에 있으면 쿡이 따라가 배포 파일에 들어간다
$Local = @(Get-ChildItem (Join-Path $Root "Content") -Directory | Where-Object { $_.LinkType } | ForEach-Object { "정션 $($_.Name)" })
$Local += @(git -C $Root ls-files --others -- Content | Where-Object { $_ -match '\.(uasset|umap|uexp|ubulk)$' })
if ($Local.Count) {
	"저장소에 없는 에셋이 Content 에 있다 — 만들지 않는다(정션 없는 새 워크트리에서 만든다):"
	$Local | Select-Object -First 20
	exit 2
}
"로컬 전용 에셋 없음"
if ($CheckOnly) { exit 0 }

$BuildLog = Join-Path $LogDir "build_$Config.log"
foreach ($Target in @(@("GrimoireEditor", "Development"), @("Grimoire", $Config))) {
	& "$UE\Engine\Build\BatchFiles\Build.bat" $Target[0] Win64 $Target[1] "-Project=$Project" -WaitMutex | Out-File -Encoding utf8 $BuildLog
	if ($LASTEXITCODE) { "빌드 실패 $($Target -join ' ') — $BuildLog"; exit 1 }
}

$Archive = Join-Path $OutDir "$(Get-Date -Format 'yyyy-MM-dd_HHmm')_$Config"
$CookLog = Join-Path $LogDir "package_$Config.log"
$Began = Get-Date
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate
$Uat = $null
try {
	$Uat = Start-Process -FilePath "$UE\Engine\Build\BatchFiles\RunUAT.bat" -PassThru -WindowStyle Hidden -RedirectStandardOutput $CookLog -ArgumentList @(
		"BuildCookRun", "-project=`"$Project`"", "-platform=Win64", "-clientconfig=$Config", "-noP4", "-unattended", "-utf8output", "-nocompileeditor",
		"-cook", "-stage", "-pak", "-prereqs", "-archive", "-archivedirectory=`"$Archive`"")
	$null = $Uat.Handle # 없으면 ExitCode 가 빈다
	while (-not $Uat.HasExited) {
		Start-Sleep -Seconds 30
		# 쿡은 30 분을 넘긴다 — 다른 세션이 낡은 잠금으로 보지 않게
		(Get-Item $script:UnrealGate.LockPath).LastWriteTime = Get-Date
	}
} finally {
	# 쿡 도중에는 끄지 않는다 — 살아 있으면 잠금도 놓지 않는다
	if (-not $Uat -or $Uat.HasExited) { Exit-UnrealGate } else { "쿡이 아직 돈다 — PID $($Uat.Id). 끝나면 잠금 $($script:UnrealGate.LockPath) 을 지운다" }
}

$Bytes = (Get-ChildItem $Archive -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
"PACKAGE_RESULT exit=$($Uat.ExitCode) 분=$([int]((Get-Date) - $Began).TotalMinutes) 크기=$([Math]::Round($Bytes / 1GB, 2))GB 폴더=$Archive 로그=$CookLog"
exit $(if ($Uat.ExitCode) { 1 } else { 0 })

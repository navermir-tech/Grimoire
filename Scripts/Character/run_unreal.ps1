# 옷 작업용 언리얼 실행 — 차례를 기다렸다가(PC 전체에서 언리얼 하나) 잠금을 잡고 띄우고, 스스로 끝나면 잠금을 푼다.
# 바깥에서 시간으로 끊지 않는다(Scripts/Creatures/wait_unreal.ps1 의 까닭). 잠금 규칙은 Scripts/QA/unreal_gate.ps1 과 같다.
#
#   파이썬 커맨드렛: powershell -File Scripts\Character\run_unreal.ps1 -Script Scripts\Character\export_mannequin.py -Tag export_mannequin
#   게임 실행:       powershell -File Scripts\Character\run_unreal.ps1 -GameArgs "/Game/… -game …" -Tag shot
param(
	[string]$Script = "",
	[string]$GameArgs = "",
	[string]$Tag = "outfit",
	[double]$MinFreeGb = 12,
	[int]$WaitMinutes = 240,
	[switch]$Rhi # 메시를 FBX 로 내보낼 때처럼 렌더러가 있어야 하는 스크립트
)
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Cmd = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Lock = "C:\Dev\Grimoire-local\locks\unreal.lock"

# 잠금을 잡으면 $true. 없을 때만 만든다. 언리얼이 없는데 30분 넘은 잠금은 낡은 것이라 물려받는다 —
# 「보고 → 지운다」로 하면 그 사이 남이 만든 새 잠금을 지울 수 있어, 남이 못 여는 손잡이를 쥔 채 나이를 다시 보고 그 자리에서 내 것으로 고쳐 쓴다.
function Lock-Unreal([string]$Path, [string]$Owner) {
	try {
		New-Item -ItemType File -Path $Path -Value $Owner -ErrorAction Stop | Out-Null
		return $true
	} catch {}
	try { $File = [IO.File]::Open($Path, "Open", "ReadWrite", "None") } catch { return $false } # 방금 풀렸거나 남이 쥐고 있다
	try {
		if (((Get-Date) - [IO.File]::GetLastWriteTime($Path)).TotalMinutes -le 30) { return $false }
		$Bytes = [Text.Encoding]::UTF8.GetBytes($Owner)
		$File.SetLength(0)
		$File.Write($Bytes, 0, $Bytes.Length)
		return $true
	} finally { $File.Dispose() }
}


$Until = (Get-Date).AddMinutes($WaitMinutes)
$Held = $false
$Last = ""
while (-not $Held) {
	$Refusal = Get-UnrealGateRefusal $MinFreeGb $Lock
	if (-not $Refusal) {
		$Owner = "outfit-art $Tag PID $PID $(Get-Date -Format s)" # 잡는 순간의 시각
		$Held = Lock-Unreal $Lock $Owner
		if ($Held) {
			# 살핀 뒤 잠그기 전에 누가 띄웠을 수 있다
			$Refusal = Get-UnrealGateRefusal $MinFreeGb $Lock
			if ($Refusal) { Remove-Item $Lock; $Held = $false }
		} else { $Refusal = "잠금 $(Get-UnrealLockText $Lock)" }
	}
	if ($Held) { break }
	$Kind = "$Refusal" -replace "[\d.]+", "" # 메모리 · 시간 숫자만 바뀐 줄은 다시 찍지 않는다
	if ($Kind -ne $Last) { "[run_unreal] 기다림: $Refusal"; $Last = $Kind }
	if ((Get-Date) -gt $Until) { "[run_unreal] $WaitMinutes 분을 기다려도 차례가 안 왔다"; exit 3 }
	Start-Sleep -Seconds 5
}

$Code = 1
try {
	New-Item -ItemType Directory -Force (Join-Path $Root "Saved\QA") | Out-Null
	$Log = Join-Path $Root "Saved\QA\outfit-$Tag.log"
	Remove-Item $Log -ErrorAction SilentlyContinue
	$Render = if ($Rhi) { "-AllowCommandletRendering" } else { "-nullrhi" }
	$Project = Join-Path $Root "Grimoire.uproject"
	if ($Script) {
		$Path = if ([IO.Path]::IsPathRooted($Script)) { $Script } else { Join-Path $Root $Script }
		$ArgLine = "`"$Project`" -run=pythonscript -script=`"$Path`" -unattended -nop4 -nosplash $Render -abslog=`"$Log`""
	} else {
		$ArgLine = "`"$Project`" $GameArgs -unattended -nop4 -nosplash -abslog=`"$Log`""
	}
	$Since = Get-Date
	$P = Start-Process -FilePath $Cmd -ArgumentList $ArgLine -PassThru -WindowStyle Hidden
	$null = $P.Handle # 종료 코드를 읽으려면 핸들을 잡아 둔다
	$P.WaitForExit()
	$Code = $P.ExitCode
	"[run_unreal] $Tag 끝 — 코드 $Code · $([int]((Get-Date) - $Since).TotalSeconds) 초 · 로그 $Log"
	$Name = if ($Script) { [IO.Path]::GetFileNameWithoutExtension($Script) } else { "LogGrimAppearance" }
	Select-String -Path $Log -Pattern "$Name|Fatal error" -Encoding UTF8 | Select-Object -Last 60 | ForEach-Object { $_.Line }
} finally {
	if ("$(Get-Content $Lock -Raw -Encoding UTF8 -ErrorAction SilentlyContinue)".Trim() -eq $Owner) { Remove-Item $Lock }
}
exit $Code

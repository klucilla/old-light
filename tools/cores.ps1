# Runs a command on the CPU cores reserved for one session.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File tools/cores.ps1 luz-1 npm run build
param(
  [Parameter(Mandatory = $true, Position = 0)][string]$Session,
  [Parameter(Mandatory = $true, Position = 1, ValueFromRemainingArguments = $true)][string[]]$Command
)
$first = @{ 'luz-1' = 8; 'luz-2' = 12; 'luz-3' = 16; 'luz-4' = 20; 'luz-5' = 24; 'maestro' = 28 }
if (-not $first.ContainsKey($Session)) { Write-Error "Unknown session: $Session"; exit 2 }
# Child processes inherit the affinity of this shell.
$mask = [int64]15 -shl $first[$Session]
[Diagnostics.Process]::GetCurrentProcess().ProcessorAffinity = [IntPtr]$mask
$rest = @()
if ($Command.Length -gt 1) { $rest = $Command[1..($Command.Length - 1)] }
& $Command[0] @rest
exit $LASTEXITCODE

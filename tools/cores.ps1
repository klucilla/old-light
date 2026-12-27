# Runs a command on the CPU cores reserved for one session.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File tools/cores.ps1 luz-1 npm run build
# There is no param block on purpose: with one, PowerShell keeps `--` and every `-option` for itself.
$first = @{ 'luz-1' = 8; 'luz-2' = 12; 'luz-3' = 16; 'luz-4' = 20; 'luz-5' = 24; 'maestro' = 28 }
if ($args.Count -lt 2 -or -not $first.ContainsKey($args[0])) {
  Write-Error "Usage: cores.ps1 <$(($first.Keys | Sort-Object) -join ' | ')> <command>"
  exit 2
}
# Child processes inherit the affinity of this shell.
[Diagnostics.Process]::GetCurrentProcess().ProcessorAffinity = [IntPtr]([int64]15 -shl $first[$args[0]])
$command = $args[1]
# Always a list: PowerShell would pass a lone argument letter by letter.
$rest = @($args | Select-Object -Skip 2)
# npm.ps1 and npx.ps1 lose `--` too, so take the .cmd when there is one.
if (Get-Command "$command.cmd" -ErrorAction SilentlyContinue) { $command = "$command.cmd" }
& $command @rest
exit $LASTEXITCODE

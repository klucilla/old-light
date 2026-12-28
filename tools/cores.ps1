# Runs a command on the CPU cores reserved for one session.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File tools/cores.ps1 luz-1 npm run build
# There is no param block on purpose: with one, PowerShell keeps `--` and every `-option` for itself.
# Nobody uses 12 and 20: Windows logged a hardware fault in both on 13 November 2026. 13 and 21 are the other half of the same two cores.
# luz-5 only does light work and shares its four with luz-2 and luz-4.
$cores = @{ 'luz-1' = 8, 9, 10, 11; 'luz-2' = 14, 15, 24, 25; 'luz-3' = 16, 17, 18, 19; 'luz-4' = 22, 23, 26, 27; 'luz-5' = 24, 25, 26, 27; 'maestro' = 28, 29, 30, 31 }
if ($args.Count -lt 2 -or -not $cores.ContainsKey($args[0])) {
  Write-Error "Usage: cores.ps1 <$(($cores.Keys | Sort-Object) -join ' | ')> <command>"
  exit 2
}
# Child processes inherit the affinity of this shell.
$mask = [int64]0
foreach ($core in $cores[$args[0]]) { $mask = $mask -bor ([int64]1 -shl $core) }
[Diagnostics.Process]::GetCurrentProcess().ProcessorAffinity = [IntPtr]$mask
$command = $args[1]
# Always a list: PowerShell would pass a lone argument letter by letter.
$rest = @($args | Select-Object -Skip 2)
# npm.ps1 and npx.ps1 lose `--` too, so take the .cmd when there is one.
if (Get-Command "$command.cmd" -ErrorAction SilentlyContinue) { $command = "$command.cmd" }
& $command @rest
exit $LASTEXITCODE

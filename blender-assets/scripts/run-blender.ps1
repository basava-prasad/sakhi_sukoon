<#
.SYNOPSIS
  Run a Python script in standalone Blender, in the background.

.EXAMPLE
  .\blender-assets\scripts\run-blender.ps1 render_preview.py --source my_model --view front top

.NOTES
  Set $env:BLENDER_EXE (or pass -BlenderExe) to use a different standalone install.
  Output is also written to blender-assets\logs. Exit code is Blender's, or
  3 if anything in references\ changed during the run.
#>
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Script,

    [string]$BlenderExe,

    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ScriptArgs
)

$ErrorActionPreference = 'Stop'

$workspace = Split-Path -Parent $PSScriptRoot
$references = Join-Path $workspace 'references'
$logs = Join-Path $workspace 'logs'

if (-not $BlenderExe) { $BlenderExe = $env:BLENDER_EXE }
if (-not $BlenderExe) { $BlenderExe = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' }
if (-not (Test-Path -LiteralPath $BlenderExe -PathType Leaf)) {
    throw "Blender executable not found: $BlenderExe"
}
if ($BlenderExe -like '*\WindowsApps\*') {
    throw "Refusing the Microsoft Store installation: $BlenderExe"
}

# Scripts are looked up in scripts\ first, then as a path from the current folder.
$scriptPath = if ([IO.Path]::IsPathRooted($Script)) { $Script } else { Join-Path $PSScriptRoot $Script }
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) { $scriptPath = $Script }
if (-not (Test-Path -LiteralPath $scriptPath -PathType Leaf)) { throw "Script not found: $Script" }
$scriptPath = (Resolve-Path -LiteralPath $scriptPath).ProviderPath
if (-not $scriptPath.StartsWith("$workspace\", [StringComparison]::OrdinalIgnoreCase)) {
    throw "Only scripts inside $workspace can be run: $scriptPath"
}

function Get-ReferenceSnapshot {
    if (-not (Test-Path -LiteralPath $references)) { return '' }
    $lines = Get-ChildItem -LiteralPath $references -Recurse -File -Force |
        Sort-Object FullName |
        ForEach-Object { '{0}|{1}' -f $_.FullName, (Get-FileHash -LiteralPath $_.FullName).Hash }
    return ($lines -join "`n")
}

# --python-exit-code must come before --python, otherwise script errors exit 0.
$blenderArgs = @(
    '--background', '--factory-startup', '--disable-autoexec',
    '--python-exit-code', '1', '--python', $scriptPath, '--'
)
if ($ScriptArgs) { $blenderArgs += $ScriptArgs }

New-Item -ItemType Directory -Force -Path $logs | Out-Null
$logName = '{0}-{1}.log' -f (Get-Date -Format 'yyyyMMdd-HHmmss-fff'), [IO.Path]::GetFileNameWithoutExtension($scriptPath)
$logPath = Join-Path $logs $logName

$before = Get-ReferenceSnapshot

$writer = New-Object IO.StreamWriter($logPath, $false, (New-Object Text.UTF8Encoding($false)))
try {
    # Windows PowerShell 5.1 treats redirected stderr as errors; do not stop on it.
    $ErrorActionPreference = 'Continue'
    & $BlenderExe @blenderArgs 2>&1 | ForEach-Object {
        $line = "$_"
        $writer.WriteLine($line)
        $line
    }
    $code = $LASTEXITCODE
}
finally {
    $ErrorActionPreference = 'Stop'
    $writer.Dispose()
}

if ((Get-ReferenceSnapshot) -cne $before) {
    Write-Warning "Files in $references changed during this run. Restore them before continuing."
    exit 3
}

"LOG: $logPath"
"BLENDER EXIT CODE: $code"
exit $code

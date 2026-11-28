<#
.SYNOPSIS
  End-to-end check: run Python, save .blend, render, export GLB, read all back,
  and confirm that bad requests fail. Only touches pipeline_verify* outputs.
#>
$ErrorActionPreference = 'Stop'

$runner = Join-Path $PSScriptRoot 'run-blender.ps1'
$workspace = Split-Path -Parent $PSScriptRoot
$name = 'pipeline_verify'
$results = New-Object System.Collections.Generic.List[object]

function Invoke-Step {
    param([string]$Label, [string[]]$Command, [switch]$ExpectFailure, [string]$ExpectText)

    Write-Host "`n=== $Label ==="
    $script = $Command[0]
    $rest = @($Command | Select-Object -Skip 1)
    $output = & $runner $script @rest
    $code = $LASTEXITCODE
    $output | Where-Object { $_ -match '^(SAVED|CHECK|ALL|ERROR|NOTE|LOG|BLENDER EXIT)|Error:' } | Write-Host

    if ($ExpectFailure) { $passed = ($code -ne 0) } else { $passed = ($code -eq 0) }
    if ($ExpectText -and -not (($output -join "`n").Contains($ExpectText))) { $passed = $false }
    if (-not $passed) { $output | Write-Host }
    $results.Add([pscustomobject]@{ Step = $Label; ExitCode = $code; Passed = $passed })
}

Invoke-Step 'Save .blend' @('save_blend.py', '--builder', 'pipeline_fixture', '--name', $name, '--overwrite') -ExpectText 'SAVED BLEND'
Invoke-Step 'Render previews' @('render_preview.py', '--source', $name, '--view', 'iso', 'front', 'side', 'top', '--width', '600', '--height', '600', '--overwrite') -ExpectText 'SAVED RENDER'
Invoke-Step 'Export GLB' @('export_glb.py', '--source', $name, '--overwrite') -ExpectText 'SAVED GLB'
Invoke-Step 'Read outputs back' @('verify_outputs.py', '--name', $name) -ExpectText 'ALL OUTPUT CHECKS PASSED'

$blend = Join-Path $workspace "models\$name.blend"
$hashBefore = (Get-FileHash -LiteralPath $blend).Hash
Invoke-Step 'Refuses silent overwrite' @('save_blend.py', '--builder', 'pipeline_fixture', '--name', $name) -ExpectFailure -ExpectText 'already exists'
$results.Add([pscustomobject]@{ Step = 'Existing file unchanged'; ExitCode = $null; Passed = ((Get-FileHash -LiteralPath $blend).Hash -eq $hashBefore) })

Invoke-Step 'Refuses writing to references' @('save_blend.py', '--builder', 'pipeline_fixture', '--name', '../references/guard_test') -ExpectFailure -ExpectText 'Invalid output name'
$results.Add([pscustomobject]@{ Step = 'No file added to references'; ExitCode = $null; Passed = (-not (Test-Path (Join-Path $workspace 'references\guard_test.blend'))) })

Invoke-Step 'Python exception gives non-zero exit' @('verify_outputs.py', '--raise-test-exception') -ExpectFailure -ExpectText 'intentional test exception'

Write-Host "`n=== SUMMARY ==="
$results | Format-Table -AutoSize | Out-String | Write-Host
$failed = @($results | Where-Object { -not $_.Passed }).Count
if ($failed) { Write-Host "PIPELINE VERIFICATION FAILED ($failed step(s))"; exit 1 }
Write-Host 'PIPELINE VERIFICATION PASSED'
exit 0

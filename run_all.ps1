$ErrorActionPreference = 'Stop'

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error 'Python was not found. Install Python 3.11 or newer, then reopen PowerShell.'
    exit 1
}

Set-Location -LiteralPath $PSScriptRoot
Write-Host 'Using:'
& python --version
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

function Invoke-PythonStep {
    param(
        [Parameter(Mandatory = $true)][string]$Title,
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )

    Write-Host "`n=== $Title ===" -ForegroundColor Cyan
    & python @Arguments
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Step failed: $Title"
        exit $LASTEXITCODE
    }
}

Invoke-PythonStep 'Basic planner example' @('.\examples\basic_plan.py')
Invoke-PythonStep 'Runtime handoff example' @('.\examples\runtime_handoff_demo.py')
Invoke-PythonStep 'Resume after interruption example' @('.\examples\resume_plan_demo.py')
Invoke-PythonStep 'JSON service contract example' @('.\examples\service_contract_demo.py')
Invoke-PythonStep 'Planner optimization handoff example' @('.\examples\optimization_handoff_demo.py')
Invoke-PythonStep 'Regression tests' @('-m', 'unittest', 'discover', '-s', 'tests', '-v')
Invoke-PythonStep 'Public task evaluation' @('.\evaluations\run_public_cases.py')
Invoke-PythonStep 'Public Logistics evaluation' @('.\evaluations\run_logistics_case.py')
Invoke-PythonStep 'Scaling profile' @('.\evaluations\profile_scaling.py')

Write-Host "`nAll local project steps finished." -ForegroundColor Green

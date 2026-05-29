$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

function Invoke-Native {
    param(
        [Parameter(Mandatory = $true)]
        [string]$FilePath,
        [Parameter(ValueFromRemainingArguments = $true)]
        [string[]]$Arguments
    )

    $previousPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $FilePath @Arguments
        if ($LASTEXITCODE -ne 0) {
            throw "$FilePath failed with exit code $LASTEXITCODE"
        }
    } finally {
        $ErrorActionPreference = $previousPreference
    }
}

if (-not (Test-Path ".venv")) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        Invoke-Native "py" "-3" "-m" "venv" ".venv"
    } else {
        Invoke-Native "python" "-m" "venv" ".venv"
    }
}

Invoke-Native ".\.venv\Scripts\python.exe" "-m" "pip" "install" "--upgrade" "pip"
Invoke-Native ".\.venv\Scripts\python.exe" "-m" "pip" "install" "-r" "requirements.txt"
Invoke-Native ".\.venv\Scripts\python.exe" `
    "-m" "PyInstaller" `
    "--noconfirm" `
    "--clean" `
    "--onefile" `
    "--windowed" `
    "--name" "CutPDF" `
    "--paths" "src" `
    "src\cutpdf\app.py"

Write-Host "Build complete: dist\CutPDF.exe"

# Build the application and wrap it in a Windows installer (Inno Setup).
#
# Requires Inno Setup 6: https://jrsoftware.org/isdl.php
# Run from the repository root:
#   powershell -ExecutionPolicy Bypass -File scripts\build_installer.ps1
#
# Output: dist\installer\StudentReportGenerator-Setup-<version>.exe

$ErrorActionPreference = "Stop"

& "$PSScriptRoot\build_exe.ps1"

$iscc = Get-Command iscc.exe -ErrorAction SilentlyContinue
if ($iscc) {
    $iscc = $iscc.Source
} else {
    $iscc = @(
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $iscc) {
    throw "Inno Setup 6 was not found. Install it from https://jrsoftware.org/isdl.php and run again."
}

$version = python -c "import student_report_generator as m; print(m.__version__)"
& $iscc "/DAppVersion=$version" "installer\StudentReportGenerator.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }

Write-Host "Done: dist\installer\StudentReportGenerator-Setup-$version.exe"

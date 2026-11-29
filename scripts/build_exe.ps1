# Build the Windows application with PyInstaller.
#
# Run from the repository root:
#   powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1            # folder build (used by the installer)
#   powershell -ExecutionPolicy Bypass -File scripts\build_exe.ps1 -OneFile   # single portable .exe
#
# Output:
#   dist\StudentReportGenerator\StudentReportGenerator.exe   (folder build)
#   dist\StudentReportGenerator.exe                          (-OneFile)

param([switch]$OneFile)

$ErrorActionPreference = "Stop"
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }

python scripts\write_version_info.py build\version_info.txt

$pyiArgs = @(
    "--noconfirm", "--clean", "--windowed",
    "--name", "StudentReportGenerator",
    "--version-file", "build\version_info.txt",
    "--exclude-module", "PySide6.QtWebEngineCore",
    "--exclude-module", "PySide6.QtWebEngineWidgets",
    "--exclude-module", "PySide6.QtQml",
    "--exclude-module", "PySide6.QtQuick",
    "--exclude-module", "PySide6.Qt3DCore",
    "--exclude-module", "PySide6.QtMultimedia",
    "--exclude-module", "PySide6.QtPdf",
    # openpyxl imports these only if they happen to be installed; the app does not need them.
    "--exclude-module", "numpy",
    "--exclude-module", "pandas",
    "--exclude-module", "PIL",
    "--exclude-module", "tkinter"
)
if ($OneFile) { $pyiArgs += "--onefile" } else { $pyiArgs += "--onedir" }

if (Test-Path "assets\app.ico") {
    Write-Host "Using icon assets\app.ico"
    $pyiArgs += @("--icon", "assets\app.ico", "--add-data", "assets\app.ico;assets")
} else {
    Write-Host "assets\app.ico not found - building with the default icon"
}

python -m PyInstaller @pyiArgs scripts\launcher.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

if ($OneFile) {
    Write-Host "Done: dist\StudentReportGenerator.exe"
} else {
    Write-Host "Done: dist\StudentReportGenerator\StudentReportGenerator.exe"
}

<#
Builds dist\GoProViewer.exe (one file, no console window).
Usage:  powershell -ExecutionPolicy Bypass -File build_exe.ps1 [-BundleVlc]
Without -BundleVlc the exe needs 64-bit VLC installed on the PC that runs it (small exe, about 40-60 MB).
With -BundleVlc it copies libvlc and its plugins from C:\Program Files\VideoLAN\VLC into the exe (about 150 MB larger).
#>
param([switch]$BundleVlc)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path .venv\Scripts\python.exe)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -q -r requirements-dev.txt
$args_ = @("--noconfirm", "--clean", "--onefile", "--windowed", "--name", "GoProViewer",
           "--collect-submodules", "bleak", "--collect-submodules", "winrt", "run.py")
if ($BundleVlc) {
    $vlc = "C:\Program Files\VideoLAN\VLC"
    if (-not (Test-Path "$vlc\libvlc.dll")) { throw "VLC not found at $vlc" }
    $args_ += @("--add-binary", "$vlc\libvlc.dll;vlc", "--add-binary", "$vlc\libvlccore.dll;vlc", "--add-data", "$vlc\plugins;vlc\plugins")
}
.\.venv\Scripts\python.exe -m PyInstaller @args_
Write-Host "Built: $(Resolve-Path dist\GoProViewer.exe)"

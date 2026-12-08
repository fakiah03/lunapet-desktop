# One-Click Windows Installer for Luna for Fakiah
# Installs LunaForFakiah.exe to %LOCALAPPDATA%\Programs\LunaForFakiah with Desktop & Start Menu shortcuts.
# Runs completely standalone (no terminal window — stays running even after closing any terminal).

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir
$ExeSource = Join-Path $ProjectRoot "dist\LunaForFakiah.exe"
$IconSource = Join-Path $ProjectRoot "assets\luna.ico"

if (-not (Test-Path $ExeSource)) {
    Write-Host "Could not find $ExeSource. Run build.bat first." -ForegroundColor Red
    exit 1
}

# Stop any running instance before replacing the exe
Get-Process -Name "LunaForFakiah" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 300

$InstallDir = Join-Path $env:LOCALAPPDATA "Programs\LunaForFakiah"
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null

Write-Host "Installing Luna for Fakiah to $InstallDir ..." -ForegroundColor Magenta
Copy-Item -Path $ExeSource -Destination (Join-Path $InstallDir "LunaForFakiah.exe") -Force
if (Test-Path $IconSource) {
    Copy-Item -Path $IconSource -Destination (Join-Path $InstallDir "luna.ico") -Force
}

$InstalledExe = Join-Path $InstallDir "LunaForFakiah.exe"
$InstalledIcon = Join-Path $InstallDir "luna.ico"

$WshShell = New-Object -ComObject WScript.Shell

$DesktopShortcutPath = Join-Path ([Environment]::GetFolderPath("Desktop")) "Luna for Fakiah.lnk"
$DesktopShortcut = $WshShell.CreateShortcut($DesktopShortcutPath)
$DesktopShortcut.TargetPath = $InstalledExe
$DesktopShortcut.WorkingDirectory = $InstallDir
$DesktopShortcut.Description = "Luna for Fakiah — A cozy pastel-purple desktop pet companion"
if (Test-Path $InstalledIcon) { $DesktopShortcut.IconLocation = $InstalledIcon }
$DesktopShortcut.Save()

$StartMenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Luna for Fakiah"
New-Item -ItemType Directory -Force -Path $StartMenuDir | Out-Null
$StartShortcutPath = Join-Path $StartMenuDir "Luna for Fakiah.lnk"
$StartShortcut = $WshShell.CreateShortcut($StartShortcutPath)
$StartShortcut.TargetPath = $InstalledExe
$StartShortcut.WorkingDirectory = $InstallDir
if (Test-Path $InstalledIcon) { $StartShortcut.IconLocation = $InstalledIcon }
$StartShortcut.Save()

$UninstallScript = @"
@echo off
taskkill /IM LunaForFakiah.exe /F >nul 2>&1
del /Q "$DesktopShortcutPath" >nul 2>&1
rmdir /S /Q "$StartMenuDir" >nul 2>&1
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "LunaPet" /f >nul 2>&1
echo Luna for Fakiah has been uninstalled.
echo (Your saved progress in %APPDATA%\LunaPet was kept safe.)
pause
"@
Set-Content -Path (Join-Path $InstallDir "Uninstall_LunaForFakiah.bat") -Value $UninstallScript -Encoding ASCII

Write-Host ""
Write-Host "Luna for Fakiah installed successfully!" -ForegroundColor Green
Write-Host "Desktop and Start Menu shortcuts created." -ForegroundColor Gray
Start-Process -FilePath $InstalledExe

$ErrorActionPreference = 'Stop'
$exe = Join-Path $PSScriptRoot 'dist\LunaForFakiah.exe'
if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) {
    throw 'Build dist\LunaForFakiah.exe first by running build.bat.'
}

$shell = New-Object -ComObject WScript.Shell
$folders = @(
    [Environment]::GetFolderPath('DesktopDirectory')
    [Environment]::GetFolderPath('Programs')
)
foreach ($folder in $folders) {
    if ([string]::IsNullOrWhiteSpace($folder)) {
        throw 'Windows did not return a user shortcut folder.'
    }
    $link = $shell.CreateShortcut((Join-Path $folder 'Luna for Fakiah.lnk'))
    $link.TargetPath = $exe
    $link.WorkingDirectory = Split-Path -Parent $exe
    $link.IconLocation = "$exe,0"
    $link.Save()
}

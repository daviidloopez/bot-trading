# Pone en el escritorio un acceso directo al panel del robot.
#
#   .\scripts\acceso_directo.ps1
$panel = Join-Path (Split-Path $PSScriptRoot -Parent) 'seguimiento\robot\panel.html'
if (-not (Test-Path $panel)) { throw 'Todavía no hay panel. Ejecuta antes: python -m src.panel --repeticion' }
$enlace = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Mi robot.lnk'))
$enlace.TargetPath = $panel
$enlace.IconLocation = "$env:SystemRoot\System32\imageres.dll,144"
$enlace.Description = 'Robot de trading con dinero ficticio'
$enlace.Save()
Write-Output "Creado en el escritorio: 'Mi robot'"

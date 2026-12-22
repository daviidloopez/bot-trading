# Programa el medidor de riesgo para que se ejecute cada día en Windows.
#
#   .\scripts\programar_medidor.ps1                 (a las 08:30)
#   .\scripts\programar_medidor.ps1 -Hora 09:00
#
# No necesita permisos de administrador. Para quitarlo:
#   Unregister-ScheduledTask -TaskName 'Medidor de riesgo (bot-trading)'
param([string]$Hora = '08:30', [string]$Nombre = 'Medidor de riesgo (bot-trading)')

$raiz = Split-Path $PSScriptRoot -Parent
$python = Join-Path $raiz '.venv\Scripts\pythonw.exe'
if (-not (Test-Path $python)) { throw 'No encuentro .venv. Crea antes el entorno siguiendo el README.' }

$accion = New-ScheduledTaskAction -Execute $python -Argument '-W ignore -m src.medidor' -WorkingDirectory $raiz
$cuando = New-ScheduledTaskTrigger -Daily -At $Hora
$ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -RunOnlyIfNetworkAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -MultipleInstances IgnoreNew
$quien = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $Nombre -Action $accion -Trigger $cuando -Settings $ajustes -Principal $quien | Out-Null
Write-Output "Programado: '$Nombre', cada día a las $Hora."

# Programa el medidor de riesgo para que se ejecute cada mañana en Windows.
#
# Lo intenta cada hora durante 6 horas, por si el ordenador estaba apagado o los datos aún no habían salido.
# En cuanto están las tres predicciones del día, los demás intentos terminan sin hacer nada.
#
#   .\scripts\programar_medidor.ps1                 (de 08:30 a 14:30)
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
$cuando.Repetition = (New-ScheduledTaskTrigger -Once -At $Hora -RepetitionInterval (New-TimeSpan -Hours 1) -RepetitionDuration (New-TimeSpan -Hours 6)).Repetition
$cuando.Repetition.StopAtDurationEnd = $false       # al acabar las 6 horas, no cortar un intento a medias
$ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -RunOnlyIfNetworkAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -MultipleInstances IgnoreNew
$quien = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $Nombre -Action $accion -Trigger $cuando -Settings $ajustes -Principal $quien -Force | Out-Null
Write-Output "Programado: '$Nombre', cada mañana desde las $Hora, con un intento por hora."

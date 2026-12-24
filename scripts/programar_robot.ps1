# Programa el robot de dinero ficticio para que decida cada mañana en Windows.
#
# Lo intenta cada hora durante 14 horas, por si el ordenador estaba apagado o faltaba algún dato.
# En cuanto ha decidido con todos los datos, los demás intentos terminan sin hacer nada.
#
#   .\scripts\programar_robot.ps1                 (de 08:45 a 22:45)
#   .\scripts\programar_robot.ps1 -Hora 09:15
#
# No necesita permisos de administrador, ni cuentas, ni claves. Para quitarlo:
#   Unregister-ScheduledTask -TaskName 'Robot ficticio (bot-trading)'
param([string]$Hora = '08:45', [string]$Nombre = 'Robot ficticio (bot-trading)', [switch]$Ensayo)

$raiz = Split-Path $PSScriptRoot -Parent
$python = Join-Path $raiz '.venv\Scripts\pythonw.exe'
if (-not (Test-Path $python)) { throw 'No encuentro .venv. Crea antes el entorno siguiendo el README.' }

$orden = '-W ignore -m src.robot'
if ($Ensayo) { $orden += ' --ensayo' }
$accion = New-ScheduledTaskAction -Execute $python -Argument $orden -WorkingDirectory $raiz
$cuando = New-ScheduledTaskTrigger -Daily -At $Hora
$cuando.Repetition = (New-ScheduledTaskTrigger -Once -At $Hora -RepetitionInterval (New-TimeSpan -Hours 1) -RepetitionDuration (New-TimeSpan -Hours 14)).Repetition
$cuando.Repetition.StopAtDurationEnd = $false       # al acabar las 14 horas, no cortar un intento a medias
$ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -RunOnlyIfNetworkAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -MultipleInstances IgnoreNew
$quien = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $Nombre -Action $accion -Trigger $cuando -Settings $ajustes -Principal $quien -Force | Out-Null
Write-Output "Programado: '$Nombre', cada mañana desde las $Hora, con un intento por hora."

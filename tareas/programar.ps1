# Crea la tarea de Windows que ejecuta actualizar.ps1 el dia 5 de cada mes a las 8 p. m.
# Si la laptop esta apagada a esa hora, corre cuando la vuelvas a prender e inicies sesion.
$guion = Join-Path $PSScriptRoot "actualizar.ps1"
$usuario = [Security.SecurityElement]::Escape("$env:USERDOMAIN\$env:USERNAME")
$argumentos = [Security.SecurityElement]::Escape("-NoProfile -ExecutionPolicy Bypass -File `"$guion`"")
$xml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>2027-01-05T20:00:00</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByMonth>
        <DaysOfMonth><Day>5</Day></DaysOfMonth>
        <Months><January/><February/><March/><April/><May/><June/><July/><August/><September/><October/><November/><December/></Months>
      </ScheduleByMonth>
    </CalendarTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>$usuario</UserId>
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
    <ExecutionTimeLimit>PT3H</ExecutionTimeLimit>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>powershell.exe</Command>
      <Arguments>$argumentos</Arguments>
    </Exec>
  </Actions>
</Task>
"@
Register-ScheduledTask -TaskName "Actualizar compras publicas" -Xml $xml -Force -ErrorAction Stop | Out-Null
Get-ScheduledTaskInfo -TaskName "Actualizar compras publicas" | Select-Object TaskName, NextRunTime

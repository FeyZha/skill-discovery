# Manage only this user's installed pool updater. No elevation, network service or model session.
param([Parameter(Mandatory)][ValidateSet('Start','Restart','Status','Remove')][string]$Action)
$ErrorActionPreference = 'Stop'
$identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$name = "SkillDiscovery-Pool-$($identity.User.Value)"
$root = Join-Path $HOME '.local\share\skill-discovery'
$entry = Join-Path $root 'skill_pool.py'
$argument = '-B "' + $entry + '" watch'
$task = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if ($task -and ($task.Actions.Count -ne 1 -or $task.Actions[0].Arguments -ne $argument)) {
    throw "Unexpected task with this name. No changes made."
}
if ($Action -in @('Start','Restart')) {
    if (!(Test-Path -LiteralPath $entry -PathType Leaf)) { throw 'Install the pool first.' }
    if (!$task) {
        $python = Join-Path $root 'venv\Scripts\pythonw.exe'
        if (!(Test-Path -LiteralPath $python -PathType Leaf)) {
            $python = (Get-Command pythonw.exe -CommandType Application | Select-Object -First 1).Source
        }
        $run = New-ScheduledTaskAction -Execute $python -Argument $argument -WorkingDirectory $root
        $login = New-ScheduledTaskTrigger -AtLogOn -User $identity.Name
        $user = New-ScheduledTaskPrincipal -UserId $identity.Name -LogonType Interactive -RunLevel Limited
        $settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval ([TimeSpan]::FromMinutes(1))
        Register-ScheduledTask -TaskName $name -Action $run -Trigger $login -Principal $user -Settings $settings -Description 'Refresh the local Skill Discovery catalogs after skill changes.' | Out-Null
    }
    if ($Action -eq 'Restart' -and $task -and $task.State -eq 'Running') {
        Stop-ScheduledTask -TaskName $name
        $deadline = (Get-Date).AddSeconds(10)
        while ((Get-ScheduledTask -TaskName $name).State -eq 'Running') {
            if ((Get-Date) -gt $deadline) { throw 'Timeout stopping the previous updater' }
            Start-Sleep -Milliseconds 200
        }
    }
    Start-ScheduledTask -TaskName $name
} elseif ($Action -eq 'Remove') {
    if ($task) {
        Stop-ScheduledTask -TaskName $name
        Unregister-ScheduledTask -TaskName $name -Confirm:$false
    }
    return
}
Get-ScheduledTask -TaskName $name | Select-Object TaskName,State

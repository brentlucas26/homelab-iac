# Run interactively as the Windows user who owns the WSL checkout.
[CmdletBinding(SupportsShouldProcess)]
param(
    [string]$Distribution = 'Ubuntu',
    [string]$Project = '/home/brent/projects/homelab-iac'
)
$ErrorActionPreference = 'Stop'
if ($Distribution -notmatch '^[a-zA-Z0-9._-]+$' -or $Project -notmatch '^/[a-zA-Z0-9._/-]+$') {
    throw 'Use a simple WSL distro name and absolute Linux checkout path'
}
$name = 'Homelab desktop pull'
$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$login = New-ScheduledTaskTrigger -AtLogOn -User $user
$login.Delay = 'PT5M'
$daily = New-ScheduledTaskTrigger -Daily -At 5pm
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 30)
$action = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\wsl.exe" -Argument "-d $Distribution --cd $Project --exec /bin/bash scripts/backup/pull.sh"
if ($PSCmdlet.ShouldProcess($name, 'Register task for the current interactive user')) {
    Register-ScheduledTask -TaskName $name -Action $action -Trigger @($login, $daily) -Settings $settings -User $user
}

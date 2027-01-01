# Run only in an ephemeral public GitHub-hosted Windows test account.
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') { throw 'Hosted test only' }
$dir = Join-Path $env:RUNNER_TEMP ('Studio Test ' + [guid]::NewGuid())
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$link = Join-Path $desktop 'Roz Desktop.lnk'
$profileDir = Join-Path $env:LOCALAPPDATA 'ROZ\RozDesktop'
if ((Test-Path $link) -or (Test-Path $profileDir)) { throw 'Expected a clean account' }
$null = New-Item -ItemType Directory -Path $dir
Copy-Item -Path 'Start-Roz.cmd','Install-Roz-Shortcut.cmd','run_roz.py','roz_runner' -Destination $dir -Recurse
function Wait-RozWindow {
    for ($i=0; $i -lt 45; $i++) {
        $app = Get-Process -Name python,pythonw -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -eq 'Roz Studio' } | Select-Object -First 1
        if ($app) {
            $null = $app.Handle
            Start-Sleep -Seconds 2
            if (!$app.CloseMainWindow()) { throw 'Window close failed' }
            if (!$app.WaitForExit(10000)) { throw 'Desktop did not close' }
            Write-Output "Desktop process closed with code [$($app.ExitCode)]"
            if ($app.ExitCode -ne 0) { throw "Desktop exited with error [$($app.ExitCode)]" }
            return
        }
        Start-Sleep -Seconds 1
    }
    throw 'Desktop window did not open'
}
$installer = Join-Path $dir 'Install-Roz-Shortcut.cmd'
$launcher = Join-Path $dir 'Start-Roz.cmd'
$process = Start-Process -FilePath $installer -WorkingDirectory $dir -PassThru
Wait-RozWindow
if (!$process.WaitForExit(15000) -or $process.ExitCode -ne 0) { throw 'Installer failed' }
if (!(Test-Path $link)) { throw 'No shortcut' }
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($link)
if ($shortcut.TargetPath -ne $launcher -or $shortcut.Arguments -or $shortcut.WorkingDirectory -ne $dir) { throw 'Unexpected shortcut' }
Write-Output 'Verified installer and shortcut target in path with spaces'
Start-Process -FilePath $link
Wait-RozWindow
if (Test-Path $profileDir) { throw 'Unapproved profile was written' }
Write-Output 'Verified real shortcut launch and cancel without profile creation'
$oldTarget = Join-Path $env:WINDIR 'System32\notepad.exe'
$shortcut.TargetPath = $oldTarget
$shortcut.Save()
$oldHash = (Get-FileHash -LiteralPath $link).Hash
$process = Start-Process -FilePath $installer -WorkingDirectory $dir -PassThru
Wait-RozWindow
if (!$process.WaitForExit(15000) -or $process.ExitCode -ne 0) { throw 'Upgrade installer failed' }
$upgrade = Join-Path $desktop 'Roz Desktop 2.4.lnk'
if ((Get-FileHash -LiteralPath $link).Hash -ne $oldHash -or $shell.CreateShortcut($upgrade).TargetPath -ne $launcher) { throw 'Shortcut conflict handling failed' }
Write-Output 'Verified existing shortcut preserved and upgrade target correct'

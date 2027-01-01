@echo off
setlocal
set "ROZ_APP=%~dp0Start-Roz.cmd"
if not exist "%~dp0roz_runner\desktop.py" goto fail
if not exist "%ROZ_APP%" goto fail
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $desk=[Environment]::GetFolderPath('DesktopDirectory'); $link=Join-Path $desk 'Roz Desktop.lnk'; $shell=New-Object -ComObject WScript.Shell; $s=$shell.CreateShortcut($link); if((Test-Path -LiteralPath $link) -and ($s.TargetPath -ne $env:ROZ_APP -or $s.Arguments)){$link=Join-Path $desk 'Roz Desktop 2.4.lnk'; $s=$shell.CreateShortcut($link); if((Test-Path -LiteralPath $link) -and ($s.TargetPath -ne $env:ROZ_APP -or $s.Arguments)){throw 'Existing shortcuts were preserved. Open Start-Roz.cmd directly.'}}; $s.TargetPath=$env:ROZ_APP; $s.WorkingDirectory=Split-Path -LiteralPath $env:ROZ_APP; $s.Description='Roz Desktop - local job review'; $s.Save(); if($shell.CreateShortcut($link).TargetPath -ne $env:ROZ_APP){throw 'Shortcut verification failed'}; Write-Host $link"
if errorlevel 1 goto fail
call "%ROZ_APP%"
exit /b
:fail
echo Shortcut unavailable. Extract All and open Start-Roz.cmd directly.
pause
exit /b 1

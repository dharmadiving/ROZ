@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist "roz_runner\desktop.py" (
 echo Extract the entire ROZ archive before starting.
 pause
 exit /b 1
)
set "ROZ_PY=py -3"
%ROZ_PY% -ES -c "import tkinter,sys;sys.exit(sys.version_info < (3,12))" >nul 2>&1
if errorlevel 1 set "ROZ_PY=python"
%ROZ_PY% -ES -c "import tkinter,sys;sys.exit(sys.version_info < (3,12))" >nul 2>&1
if errorlevel 1 (
 echo Install Python 3.12 or newer with Tcl/Tk and the Python launcher.
 pause
 exit /b 1
)
%ROZ_PY% -ES run_roz.py desktop
if errorlevel 1 pause

@echo off
cd /d "%~dp0"
setlocal
set "PYTHON=python"
python -V >nul 2>&1
if errorlevel 1 set "PYTHON=py"
%PYTHON% -c "import django; assert django.VERSION >= (5,2)" >nul 2>&1
if errorlevel 1 (
    %PYTHON% -m pip install -r requirements.txt
    if errorlevel 1 goto failed
)
%PYTHON% launch_vidya.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo Vidya could not start. See the message above.
pause
exit /b 1

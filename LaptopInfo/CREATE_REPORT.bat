@echo off
setlocal
cd /d "%~dp0" || exit /b 1
"%~dp0runtime\python.exe" -B "%~dp0report.py"
if errorlevel 1 echo ERROR. Check the message above.
pause

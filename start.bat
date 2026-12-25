@echo off
rem Menyiapkan virtualenv saat pertama kali, lalu menjalankan server.
setlocal
cd /d "%~dp0"
set "VENV=%LOCALAPPDATA%\remotedesktop\venv"
if not exist "%VENV%\Scripts\python.exe" py -3 -m venv "%VENV%" || goto :error
"%VENV%\Scripts\python.exe" -m pip install -q -r requirements.txt || goto :error
"%VENV%\Scripts\python.exe" server.py %*
if errorlevel 1 goto :error
exit /b 0
:error
echo.
echo Gagal. Pastikan Python 3 sudah terpasang dari python.org.
pause
exit /b 1

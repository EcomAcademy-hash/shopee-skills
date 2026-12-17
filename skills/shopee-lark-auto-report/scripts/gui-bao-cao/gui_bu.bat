@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PYDIR="
for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do if exist "%%~D\pythonw.exe" set "PYDIR=%%~D"
if not defined PYDIR (
  echo [LOI] Khong thay Python trong %LOCALAPPDATA%\Programs\Python. Cai: winget install -e --id Python.Python.3.13
  pause
  exit /b 1
)
echo GUI BU bao cao ngay hom qua toi moi noi nhan trong config.json.
echo Noi nao da nhan roi se khong bi gui lai.
choice /c CK /n /m "Bam C de gui, K de huy: "
if errorlevel 2 exit /b 0
"%PYDIR%\python.exe" -B gui_bao_cao.py --bu
pause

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
"%PYDIR%\python.exe" -m pip install --quiet --user requests pillow
echo Kiem tra may - CHI DOC, khong gui tin, khong dat lich
"%PYDIR%\python.exe" -B "%~dp0kiem_tra_may.py"
echo.
echo XONG. Quay lai chat nhan Claude: da chay
pause

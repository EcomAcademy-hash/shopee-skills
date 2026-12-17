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
set "KQ=%~dp0ket_qua_thu.txt"
echo Dang thu, khong gui gi vao nhom / khach / Telegram. Cho khoang 1 phut...
echo === 1. GIA LAP === > "%KQ%"
"%PYDIR%\python.exe" -B kiem_thu.py >> "%KQ%" 2>&1
echo === 2. TAO ANH HOM QUA (KHONG GUI) === >> "%KQ%"
"%PYDIR%\python.exe" -B gui_bao_cao.py --thu >> "%KQ%" 2>&1
echo === 3. KIEM TRA CAU HINH LICH (KHONG DANG KY) === >> "%KQ%"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0lich.ps1" -CheDo KiemTra >> "%KQ%" 2>&1
echo === 4. GUI 1 TIN THU CHO RIENG QUAN LY (chay an nhu Task Scheduler) === >> "%KQ%"
start "" /wait "%PYDIR%\pythonw.exe" -B "%~dp0gui_bao_cao.py" --canh-bao-thu
echo Ma thoat: %ERRORLEVEL% (0 = da gui) >> "%KQ%"
type "%KQ%"
echo.
echo XONG. Quay lai chat nhan Claude: da thu
pause

@echo off
chcp 65001 >nul
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0lich.ps1" -CheDo Bat > ket_qua_lich.txt 2>&1
type ket_qua_lich.txt
pause

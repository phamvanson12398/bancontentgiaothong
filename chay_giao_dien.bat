@echo off
rem Mo giao dien web cua tool. Bam dup file nay de chay.
rem Giu cua so nay mo trong luc dung; dong cua so la tat tool.
chcp 65001 >nul
cd /d "%~dp0"
title Xuong video - giao dien web

if exist ".venv\Scripts\python.exe" (
    set "PY=.venv\Scripts\python.exe"
) else (
    echo [!] Chua co moi truong .venv. Lam theo muc 3 trong docs\cai-dat-windows.md truoc.
    echo     Tam thoi dung Python cua may.
    set "PY=python"
)

if not exist "config.toml" (
    echo [!] Chua co config.toml, dang chay khoi-tao...
    "%PY%" -m xuongvideo khoi-tao
)

echo Dang mo http://127.0.0.1:8765/ ...
"%PY%" -m xuongvideo giao-dien %*

echo.
echo Tool da tat. Neu co loi o tren, chup lai 10 dong cuoi gui cho Claude.
pause

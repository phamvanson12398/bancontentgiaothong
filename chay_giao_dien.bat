@echo off
rem Mo giao dien web cua tool. Bam dup file nay de chay.
rem Giu cua so nay mo trong luc dung; dong cua so la tat tool.
rem Luon chay bang moi truong rieng .venv; chua co thi tu tao.
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Xuong video - giao dien web
set "PY=.venv\Scripts\python.exe"

if not exist "%PY%" (
    echo Chua co moi truong rieng, dang tao lan dau...
    call cai_dat.bat - im
    if errorlevel 1 goto loi
)

rem requirements.txt doi (sau git pull) thi cai lai thu vien vao .venv
fc /b requirements.txt ".venv\requirements.da_cai.txt" >nul 2>&1
if errorlevel 1 (
    echo Danh sach thu vien da doi, dang cap nhat .venv ...
    call cai_dat.bat - im
    if errorlevel 1 goto loi
)

echo Dang mo http://127.0.0.1:8765/ ...
"%PY%" -m xuongvideo giao-dien %*

echo.
echo Tool da tat. Neu co loi o tren, chup lai 10 dong cuoi gui cho Claude.
pause
exit /b 0

:loi
echo [LOI] Chua tao duoc moi truong. Xem loi o tren.
pause
exit /b 1

@echo off
rem Tao moi truong Python rieng (.venv) cho tool va cai thu vien vao do.
rem Thu vien chi nam trong .venv, khong dung den Python chung cua may.
rem Chay lai bao nhieu lan cung duoc. Them "gpu" de cai ca OmniVoice: cai_dat.bat gpu
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Xuong video - cai dat moi truong

if exist ".venv\Scripts\python.exe" goto co_venv

echo Dang tao moi truong rieng .venv ...
set "PYGOC="
py -3.12 -c "import sys" >nul 2>&1 && set "PYGOC=py -3.12"
if not defined PYGOC py -3.11 -c "import sys" >nul 2>&1 && set "PYGOC=py -3.11"
if not defined PYGOC python -c "import sys; assert sys.version_info[:2] in ((3,11),(3,12))" >nul 2>&1 && set "PYGOC=python"
if not defined PYGOC (
    echo [LOI] Khong tim thay Python 3.12 hoac 3.11.
    echo       Cai bang lenh: winget install -e --id Python.Python.3.12
    echo       roi chay lai file nay.
    goto loi
)
%PYGOC% -m venv .venv
if errorlevel 1 goto loi

:co_venv
set "PY=.venv\Scripts\python.exe"
echo Dung Python: %PY%
"%PY%" --version

echo.
echo Dang cai thu vien (lan dau mat vai phut)...
"%PY%" -m pip install --upgrade pip --disable-pip-version-check -q
"%PY%" -m pip install -r requirements.txt --disable-pip-version-check
if errorlevel 1 goto loi
copy /y requirements.txt ".venv\requirements.da_cai.txt" >nul

if /i "%~1"=="gpu" (
    echo.
    echo Dang cai PyTorch CUDA va OmniVoice vao .venv ...
    "%PY%" -m pip install torch==2.8.0+cu128 torchaudio==2.8.0+cu128 --extra-index-url https://download.pytorch.org/whl/cu128 --disable-pip-version-check
    if errorlevel 1 goto loi
    "%PY%" -m pip install omnivoice --disable-pip-version-check
    if errorlevel 1 goto loi
)

if not exist "config.toml" "%PY%" -m xuongvideo khoi-tao

echo.
echo === Xong. Moi truong rieng nam o thu muc .venv ===
echo Mo tool: bam dup chay_giao_dien.bat
if /i not "%~1"=="gpu" echo Can giong doc OmniVoice: chay "cai_dat.bat gpu" (mot lan).
if /i "%~2"=="im" exit /b 0
pause
exit /b 0

:loi
echo.
echo [LOI] Cai dat chua xong. Chup lai 10 dong cuoi gui cho Claude.
if /i "%~2"=="im" exit /b 1
pause
exit /b 1

@echo off
setlocal
cd /d "%~dp0"
title SpliceBeat
set "APPDATA_DIR=%LOCALAPPDATA%\SpliceBeat"
set "ENV_DIR=%APPDATA_DIR%\runtime"
set "EXE=%ENV_DIR%\Scripts\python.exe"
set "PY312=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not exist "%APPDATA_DIR%" mkdir "%APPDATA_DIR%"
if exist "%EXE%" goto dependencies
echo Preparing SpliceBeat for Windows x64...
if exist "%PY312%" goto build
py -3.12-64 -c "import tkinter" >nul 2>&1
if not errorlevel 1 (
  py -3.12-64 -m venv "%ENV_DIR%"
  if errorlevel 1 goto problem
  goto dependencies
)
echo Downloading Python 3.12.10 from python.org for this Windows account...
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; $file=Join-Path $env:APPDATA_DIR 'python-3.12.10-amd64.exe'; Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe' -OutFile $file; if ((Get-FileHash $file -Algorithm SHA256).Hash -ne '67b5635e80ea51072b87941312d00ec8927c4db9ba18938f7ad2d27b328b95fb') {throw 'Unexpected Python download. Setup stopped.'}"
if errorlevel 1 goto problem
start /wait "" "%APPDATA_DIR%\python-3.12.10-amd64.exe" /passive InstallAllUsers=0 Include_launcher=0 Include_test=0 Include_pip=1 Include_tcltk=1 PrependPath=0 AssociateFiles=0 Shortcuts=0
if not exist "%PY312%" goto problem
:build
"%PY312%" -m venv "%ENV_DIR%"
if errorlevel 1 goto problem
:dependencies
fc /b "requirements.txt" "%ENV_DIR%\installed.txt" >nul 2>&1
if not errorlevel 1 goto launch
echo Downloading audio and video tools. First setup can take several minutes.
"%EXE%" -m pip install --disable-pip-version-check --only-binary=:all: -r requirements.txt
if errorlevel 1 goto problem
copy /y requirements.txt "%ENV_DIR%\installed.txt" >nul
:launch
echo Keep this window open while you use SpliceBeat.
"%EXE%" app.py
if errorlevel 1 goto problem
exit /b 0
:problem
echo Setup or startup failed. See the error above and Read me.txt.
pause
exit /b 1

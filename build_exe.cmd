@echo off
setlocal
cd /d "%~dp0"
set "PY=%CD%\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=C:\Vizitka_Desktop\.venv\Scripts\python.exe"
if not exist "%PY%" (
  python -m venv .venv
  if errorlevel 1 goto fail
  set "PY=%CD%\.venv\Scripts\python.exe"
)
"%PY%" -c "import sys,struct; assert sys.platform=='win32' and struct.calcsize('P')==8"
if errorlevel 1 goto fail
"%PY%" -m pip install -r requirements.txt "pyinstaller>=6.12,<7"
if errorlevel 1 goto fail
"%PY%" -m PyInstaller --noconfirm --clean --onedir --windowed --noupx --name MyVizitka --icon MyVizitka.ico --version-file version_info.txt --add-data "icon.png:." --collect-all imageio_ffmpeg --collect-data reportlab main.py > build_exe.log 2>&1
if errorlevel 1 goto fail
if not exist "dist\MyVizitka\MyVizitka.exe" goto fail
"%PY%" package_portable.py
if errorlevel 1 goto fail
echo Build complete. Test dist\MyVizitka\MyVizitka.exe before making installer.
explorer "%CD%\dist"
exit /b 0
:fail
echo Build failed. Send build_exe.log if present.
exit /b 1

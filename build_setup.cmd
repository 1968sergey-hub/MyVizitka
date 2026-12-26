@echo off
setlocal
cd /d "%~dp0"
if not exist "dist\MyVizitka\MyVizitka.exe" (echo Run build_exe.cmd first.&exit /b 1)
set "ISCC="
for %%D in ("%ProgramFiles(x86)%" "%ProgramFiles%" "%LOCALAPPDATA%\Programs") do for %%V in (6 7) do if exist "%%~D\Inno Setup %%V\ISCC.exe" set "ISCC=%%~D\Inno Setup %%V\ISCC.exe"
if not defined ISCC for /f "delims=" %%I in ('where ISCC.exe 2^>nul') do set "ISCC=%%I"
if not defined ISCC (echo Install Inno Setup 6 or 7, or open MyVizitka.iss in Inno Setup and compile.&exit /b 1)
"%ISCC%" "%CD%\MyVizitka.iss" > build_setup.log 2>&1
if errorlevel 1 (echo Setup build failed. Send build_setup.log.&exit /b 1)
if not exist "release\MyVizitka_1.0_Setup_x64.exe" exit /b 1
certutil -hashfile "release\MyVizitka_1.0_Setup_x64.exe" SHA256 > "release\MyVizitka_1.0_Setup_x64.sha256.txt"
echo Setup complete.
explorer "%CD%\release"

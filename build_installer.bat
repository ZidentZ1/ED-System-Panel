@echo off
echo ============================================
echo   Building ED System Panel Windows Installer
echo ============================================

if not exist "dist\ED_System_Panel.exe" (
  echo [INFO] dist\ED_System_Panel.exe not found. Running build_exe.bat first...
  call build_exe.bat
)

set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"

if "%ISCC%"=="" (
  echo [ERROR] Inno Setup 6 was not found.
  echo Install it from: https://jrsoftware.org/isdl.php
  pause
  exit /b 1
)

if exist installer_out rmdir /s /q installer_out
"%ISCC%" installer.iss

echo.
if exist "installer_out\ED_System_Panel_Setup_v1.0.0.exe" (
  echo [OK] Installer ready: installer_out\ED_System_Panel_Setup_v1.0.0.exe
) else (
  echo [ERROR] Installer build failed. Check the messages above.
)
pause

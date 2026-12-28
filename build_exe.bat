@echo off
echo ============================================
echo   Building ED System Panel .exe
echo ============================================

set "BAK_CFG=%TEMP%\ed_sp_config_bak.json"
if exist "dist\config.json" (
  copy /Y "dist\config.json" "%BAK_CFG%" >nul
  echo [OK] Backed up existing dist\config.json
)

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist ED_System_Panel.spec del /f /q ED_System_Panel.spec

pip install -r requirements.txt

pyinstaller --noconfirm --onefile --windowed ^
  --name "ED_System_Panel" ^
  --icon "assets\app_icon.ico" ^
  --add-data "assets;assets" ^
  --add-data "sounds;sounds" ^
  main.py

echo.
if exist "dist\ED_System_Panel.exe" (
  echo [OK] Build complete: dist\ED_System_Panel.exe
  if exist assets (
    xcopy /E /I /Y assets dist\assets >nul
    echo [OK] Copied assets\ to dist\assets\
  )
  if exist sounds (
    xcopy /E /I /Y sounds dist\sounds >nul
    echo [OK] Copied sounds\ to dist\sounds\
  )
  if exist "%BAK_CFG%" (
    copy /Y "%BAK_CFG%" "dist\config.json" >nul
    del /f /q "%BAK_CFG%" >nul
    echo [OK] Restored existing dist\config.json
  ) else if exist "config.json" (
    copy /Y "config.json" "dist\config.json" >nul
    echo [OK] Copied config.json to dist\
  )
) else (
  echo [ERROR] Build failed. Check the messages above.
)
pause

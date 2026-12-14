@echo off
setlocal enabledelayedexpansion

echo.
echo === GTA VI Discord Rich Presence Installer (Windows) ===
echo.

set "SRC_DIR=%~dp0"
if "%SRC_DIR:~-1%"=="\" set "SRC_DIR=%SRC_DIR:~0,-1%"
set "INSTALL_DIR=%LOCALAPPDATA%\GTA6-Discord-RPC"
set "STARTUP_VBS=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\GTA6-Discord-RPC.vbs"

set "USE_EXE=0"
if exist "%SRC_DIR%\gta6_rpc.exe" set "USE_EXE=1"

if "%USE_EXE%"=="0" (
    where pythonw >nul 2>&1
    if errorlevel 1 (
        where python >nul 2>&1
        if errorlevel 1 (
            echo [error] Neither gta6_rpc.exe nor Python 3 was found.
            echo Download the Windows release zip ^(with gta6_rpc.exe^) or install Python 3 from python.org.
            pause
            exit /b 1
        )
    )
)

set "SCRIPTS_DIR="
if exist "%SRC_DIR%\..\bin\scripts" (
    for %%I in ("%SRC_DIR%\..\bin\scripts") do set "DETECTED=%%~fI"
    echo Detected VISE scripts folder:
    echo   !DETECTED!
    set /p "ANS=Use this folder? [Y/n] (or drag-and-drop another folder, or type 'none' for no-VISE mode): "
    if /i "!ANS!"=="" set "SCRIPTS_DIR=!DETECTED!"
    if /i "!ANS!"=="y" set "SCRIPTS_DIR=!DETECTED!"
    if /i "!ANS!"=="yes" set "SCRIPTS_DIR=!DETECTED!"
    if /i "!ANS!"=="none" set "SCRIPTS_DIR="
    if /i "!ANS!"=="n" (
        set /p "SCRIPTS_DIR=Drag-and-drop your VISE scripts folder (or press Enter for no-VISE mode): "
    )
    if not defined SCRIPTS_DIR if /i not "!ANS!"=="none" if /i not "!ANS!"=="n" if /i not "!ANS!"=="no" (
        set "SCRIPTS_DIR=!ANS!"
    )
) else (
    echo Drag-and-drop your VISE scripts folder ^(e.g. Larp\bin\scripts^) and press Enter,
    echo or just press Enter to install in no-VISE fallback mode ^(saves + play.log^):
    set /p "SCRIPTS_DIR=VISE scripts folder: "
)

if defined SCRIPTS_DIR set "SCRIPTS_DIR=%SCRIPTS_DIR:"=%"

if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
if "%USE_EXE%"=="1" (
    copy /y "%SRC_DIR%\gta6_rpc.exe" "%INSTALL_DIR%\gta6_rpc.exe" >nul
) else (
    copy /y "%SRC_DIR%\gta6_rpc.py" "%INSTALL_DIR%\gta6_rpc.py" >nul
)
if exist "%SRC_DIR%\places.json" copy /y "%SRC_DIR%\places.json" "%INSTALL_DIR%\places.json" >nul
if not exist "%INSTALL_DIR%\config.json" (
    copy /y "%SRC_DIR%\config.json" "%INSTALL_DIR%\config.json" >nul
) else (
    echo Keeping existing %INSTALL_DIR%\config.json
)

set "VISE_JSON=auto"
if defined SCRIPTS_DIR (
    if not exist "%SCRIPTS_DIR%" mkdir "%SCRIPTS_DIR%"
    if exist "%SRC_DIR%\scripts\discord_rpc.luau" (
        copy /y "%SRC_DIR%\scripts\discord_rpc.luau" "%SCRIPTS_DIR%\discord_rpc.luau" >nul
        echo [ok] Installed VISE script -^> %SCRIPTS_DIR%\discord_rpc.luau
    )
    set "VISE_JSON=%SCRIPTS_DIR%\.data\discord_rpc.json"
)

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$p = '%INSTALL_DIR%\config.json'; $j = Get-Content -Raw $p | ConvertFrom-Json; $j.paths.vise_json = '%VISE_JSON%'; $j | ConvertTo-Json -Depth 6 | Set-Content -Encoding UTF8 $p"

if "%USE_EXE%"=="1" (
    > "%STARTUP_VBS%" (
        echo Set WshShell = CreateObject^("WScript.Shell"^)
        echo WshShell.Run """%INSTALL_DIR%\gta6_rpc.exe""", 0, False
    )
) else (
    > "%STARTUP_VBS%" (
        echo Set WshShell = CreateObject^("WScript.Shell"^)
        echo WshShell.Run "pythonw ""%INSTALL_DIR%\gta6_rpc.py""", 0, False
    )
)

echo [ok] Installed bridge -^> %INSTALL_DIR%
echo [ok] Added silent Windows Startup launcher -^> %STARTUP_VBS%

wscript.exe "%STARTUP_VBS%"
echo [ok] Started GTA VI Discord RPC in the background!
echo.
echo Done! Configure anytime by running:
if "%USE_EXE%"=="1" (
    echo   "%INSTALL_DIR%\gta6_rpc.exe" --config
) else (
    echo   python "%INSTALL_DIR%\gta6_rpc.py" --config
)
echo.
pause

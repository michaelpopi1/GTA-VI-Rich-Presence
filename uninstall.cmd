@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo Uninstalling GTA VI Discord Rich Presence...

set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "STARTUP_LNK=%STARTUP_DIR%\GTA6-Discord-RPC.lnk"
set "LEGACY_VBS=%STARTUP_DIR%\GTA6-Discord-RPC.vbs"
set "INSTALL_DIR=%LOCALAPPDATA%\GTA6-Discord-RPC"

set "BRIDGE_DST="
if exist "%INSTALL_DIR%\gta6_rpc.exe" (
    set "BRIDGE_DST="%INSTALL_DIR%\gta6_rpc.exe""
) else if exist "%INSTALL_DIR%\gta6_rpc.py" (
    python --version >nul 2>&1
    if not errorlevel 1 (
        set BRIDGE_DST=python "%INSTALL_DIR%\gta6_rpc.py"
    ) else (
        py -3 --version >nul 2>&1
        if not errorlevel 1 set BRIDGE_DST=py -3 "%INSTALL_DIR%\gta6_rpc.py"
    )
)

set "VISE_DIR="
if defined BRIDGE_DST (
    for /f "usebackq delims=" %%D in (`call %BRIDGE_DST% --get-vise-dir 2^>nul`) do set "VISE_DIR=%%D"
    !BRIDGE_DST! --stop >nul 2>&1
    if errorlevel 1 (
        echo [note] If an older v1.1.0 gta6_rpc.exe is still running, close it in Task Manager if folder removal fails.
    )
)

if exist "%STARTUP_LNK%" (
    del /f /q "%STARTUP_LNK%"
    echo [ok] Removed Startup shortcut
)
if exist "%LEGACY_VBS%" (
    del /f /q "%LEGACY_VBS%"
    echo [ok] Removed legacy Startup launcher
)

if defined VISE_DIR if exist "!VISE_DIR!\discord_rpc.luau" (
    del /f /q "!VISE_DIR!\discord_rpc.luau"
    echo [ok] Removed !VISE_DIR!\discord_rpc.luau
)

if exist "%INSTALL_DIR%" (
    rmdir /s /q "%INSTALL_DIR%"
    if exist "%INSTALL_DIR%" (
        echo [warn] Could not remove %INSTALL_DIR% completely ^(close any older gta6_rpc.exe in Task Manager and delete it^).
    ) else (
        echo [ok] Removed %INSTALL_DIR%
    )
)

echo Uninstall complete.
pause

@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo Uninstalling GTA VI Discord Rich Presence...

set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "STARTUP_LNK=%STARTUP_DIR%\GTA6-Discord-RPC.lnk"
set "DASHBOARD_LNK=%APPDATA%\Microsoft\Windows\Start Menu\Programs\GTA VI RPC Dashboard.lnk"
set "LEGACY_VBS=%STARTUP_DIR%\GTA6-Discord-RPC.vbs"
set "INSTALL_DIR=%LOCALAPPDATA%\GTA6-Discord-RPC"

set "BRIDGE_BIN="
set "BRIDGE_PY="
if exist "%INSTALL_DIR%\gta6_rpc.cmd" (
    set "BRIDGE_BIN=%INSTALL_DIR%\gta6_rpc.cmd"
) else if exist "%INSTALL_DIR%\gta6_rpc.exe" (
    set "BRIDGE_BIN=%INSTALL_DIR%\gta6_rpc.exe"
) else if exist "%INSTALL_DIR%\gta6_rpc.py" (
    python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
    if not errorlevel 1 (
        set "BRIDGE_PY=python"
    ) else (
        py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
        if not errorlevel 1 set "BRIDGE_PY=py -3"
    )
)

set "VISE_DIR="
if defined BRIDGE_BIN (
    for /f "usebackq delims=" %%D in (`call "%BRIDGE_BIN%" --get-vise-dir 2^>nul`) do set "VISE_DIR=%%D"
    call "%BRIDGE_BIN%" --stop >nul 2>&1
    if errorlevel 1 (
        echo [note] If an older v1.1.0 gta6_rpc.exe is still running, close it in Task Manager if folder removal fails.
    )
) else if defined BRIDGE_PY (
    for /f "usebackq delims=" %%D in (`call %BRIDGE_PY% "%INSTALL_DIR%\gta6_rpc.py" --get-vise-dir 2^>nul`) do set "VISE_DIR=%%D"
    %BRIDGE_PY% "%INSTALL_DIR%\gta6_rpc.py" --stop >nul 2>&1
    if errorlevel 1 (
        echo [note] If an older v1.1.0 gta6_rpc.exe is still running, close it in Task Manager if folder removal fails.
    )
)

if exist "%STARTUP_LNK%" (
    del /f /q "%STARTUP_LNK%"
    echo [ok] Removed Startup shortcut
)
if exist "%DASHBOARD_LNK%" (
    del /f /q "%DASHBOARD_LNK%"
    echo [ok] Removed Start Menu Dashboard shortcut
)
if exist "%LEGACY_VBS%" (
    del /f /q "%LEGACY_VBS%"
    echo [ok] Removed legacy Startup launcher
)

if defined VISE_DIR if exist "!VISE_DIR!\discord_rpc.luau" (
    del /f /q "!VISE_DIR!\discord_rpc.luau"
    echo [ok] Removed !VISE_DIR!\discord_rpc.luau
)
if defined VISE_DIR if exist "!VISE_DIR!\discord_rpc_logo.png" (
    del /f /q "!VISE_DIR!\discord_rpc_logo.png" >nul 2>&1
)
if defined VISE_DIR if exist "!VISE_DIR!\discord_rpc_logo_clean.png" (
    del /f /q "!VISE_DIR!\discord_rpc_logo_clean.png" >nul 2>&1
)
if defined VISE_DIR if exist "!VISE_DIR!\discord_rpc_bg_rain.png" (
    del /f /q "!VISE_DIR!\discord_rpc_bg_rain.png" >nul 2>&1
)
if defined VISE_DIR if exist "!VISE_DIR!\discord_rpc_bg_rain_blur.png" (
    del /f /q "!VISE_DIR!\discord_rpc_bg_rain_blur.png" >nul 2>&1
)
if defined VISE_DIR if exist "!VISE_DIR!\discord_rpc_preview.png" (
    del /f /q "!VISE_DIR!\discord_rpc_preview.png" >nul 2>&1
)
if defined VISE_DIR if exist "!VISE_DIR!\lib\discord_rpc_data.luau" (
    del /f /q "!VISE_DIR!\lib\discord_rpc_data.luau" >nul 2>&1
)
if defined VISE_DIR if exist "!VISE_DIR!\lib\discord_rpc_web_prefs.luau" (
    del /f /q "!VISE_DIR!\lib\discord_rpc_web_prefs.luau" >nul 2>&1
)
if defined VISE_DIR if exist "!VISE_DIR!\discord_rpc_sfx" (
    rmdir /s /q "!VISE_DIR!\discord_rpc_sfx" >nul 2>&1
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

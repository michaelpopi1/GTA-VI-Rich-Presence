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
set "DETECTED="
if exist "%INSTALL_DIR%\config.json" (
    for /f "usebackq delims=" %%D in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$p = Join-Path $env:INSTALL_DIR 'config.json'; try { $j = Get-Content -Raw -Encoding UTF8 $p | ConvertFrom-Json; $vj = $j.paths.vise_json; if ($vj -and $vj -ne 'auto') { $sd = Split-Path (Split-Path $vj -Parent) -Parent; if ($sd -and (Test-Path $sd)) { Write-Output $sd } } } catch {}"`) do set "DETECTED=%%D"
)
if not defined DETECTED if exist "%SRC_DIR%\..\bin\scripts" (
    for %%I in ("%SRC_DIR%\..\bin\scripts") do set "DETECTED=%%~fI"
)
if defined DETECTED (
    echo Detected VISE scripts folder:
    echo   !DETECTED!
    set /p "ANS=Use this folder? [Y/n] (or drag-and-drop another folder, or type 'none' for no-VISE mode): "
    if /i "!ANS!"=="" set "SCRIPTS_DIR=!DETECTED!"
    if /i "!ANS!"=="y" set "SCRIPTS_DIR=!DETECTED!"
    if /i "!ANS!"=="yes" set "SCRIPTS_DIR=!DETECTED!"
    if /i "!ANS!"=="none" set "SCRIPTS_DIR="
    set "ASK_CUSTOM=0"
    if /i "!ANS!"=="n" set "ASK_CUSTOM=1"
    if /i "!ANS!"=="no" set "ASK_CUSTOM=1"
    if "!ASK_CUSTOM!"=="1" (
        set /p "SCRIPTS_DIR=Drag-and-drop your VISE scripts folder (or press Enter for no-VISE mode): "
    )
    if not defined SCRIPTS_DIR if /i not "!ANS!"=="none" if "!ASK_CUSTOM!"=="0" (
        set "SCRIPTS_DIR=!ANS!"
    )
) else (
    echo Drag-and-drop your VISE scripts folder ^(e.g. Larp\bin\scripts^) and press Enter,
    echo or just press Enter to install in no-VISE fallback mode ^(saves + play.log^):
    set /p "SCRIPTS_DIR=VISE scripts folder: "
)

if defined SCRIPTS_DIR (
    set "SCRIPTS_DIR=!SCRIPTS_DIR:"=!"
    if "!SCRIPTS_DIR:~-1!"=="\" set "SCRIPTS_DIR=!SCRIPTS_DIR:~0,-1!"
    if exist "!SCRIPTS_DIR!\bin\scripts" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\scripts" (
        if /i not "!SCRIPTS_DIR:~-8!"=="\scripts" set "SCRIPTS_DIR=!SCRIPTS_DIR!\scripts"
    )
)

echo.
echo Stopping any running GTA VI Discord RPC instance...
taskkill /f /im gta6_rpc.exe >nul 2>&1
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { ($_.Name -eq 'pythonw.exe' -or $_.Name -eq 'python.exe') -and $_.CommandLine -like '*gta6_rpc.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }" >nul 2>&1
timeout /t 1 /nobreak >nul

if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
if "%USE_EXE%"=="1" (
    copy /y "%SRC_DIR%\gta6_rpc.exe" "%INSTALL_DIR%\gta6_rpc.exe" >nul
    if errorlevel 1 (
        echo [error] Failed to copy gta6_rpc.exe ^(is another copy still running or locked by antivirus?^).
        pause
        exit /b 1
    )
) else (
    copy /y "%SRC_DIR%\gta6_rpc.py" "%INSTALL_DIR%\gta6_rpc.py" >nul
    if errorlevel 1 (
        echo [error] Failed to copy gta6_rpc.py.
        pause
        exit /b 1
    )
)
if exist "%SRC_DIR%\places.json" copy /y "%SRC_DIR%\places.json" "%INSTALL_DIR%\places.json" >nul
if exist "%SRC_DIR%\radio_tracks.json" copy /y "%SRC_DIR%\radio_tracks.json" "%INSTALL_DIR%\radio_tracks.json" >nul
if exist "%SRC_DIR%\vehicles.json" copy /y "%SRC_DIR%\vehicles.json" "%INSTALL_DIR%\vehicles.json" >nul
if exist "%SRC_DIR%\map_regions.json" copy /y "%SRC_DIR%\map_regions.json" "%INSTALL_DIR%\map_regions.json" >nul
if not exist "%INSTALL_DIR%\config.json" (
    copy /y "%SRC_DIR%\config.json" "%INSTALL_DIR%\config.json" >nul
) else (
    echo Keeping existing %INSTALL_DIR%\config.json
)

set "VISE_JSON=auto"
if defined SCRIPTS_DIR (
    if not exist "!SCRIPTS_DIR!" mkdir "!SCRIPTS_DIR!"
    if exist "%SRC_DIR%\scripts\discord_rpc.luau" (
        copy /y "%SRC_DIR%\scripts\discord_rpc.luau" "!SCRIPTS_DIR!\discord_rpc.luau" >nul
        echo [ok] Installed VISE script -^> !SCRIPTS_DIR!\discord_rpc.luau
    )
    set "VISE_JSON=!SCRIPTS_DIR!\.data\discord_rpc.json"
)

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$p = Join-Path $env:INSTALL_DIR 'config.json'; $j = Get-Content -Raw -Encoding UTF8 $p | ConvertFrom-Json; if (-not $j.paths) { $j | Add-Member -NotePropertyName paths -NotePropertyValue ([pscustomobject]@{}) }; $j.paths | Add-Member -Force -NotePropertyName vise_json -NotePropertyValue $env:VISE_JSON; $json = ($j | ConvertTo-Json -Depth 6) + [Environment]::NewLine; [IO.File]::WriteAllText($p, $json, (New-Object Text.UTF8Encoding $false))"
if errorlevel 1 (
    echo [warn] Could not update vise_json in %INSTALL_DIR%\config.json automatically.
)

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
echo Done! Useful commands:
if "%USE_EXE%"=="1" (
    echo   Configure : "%INSTALL_DIR%\gta6_rpc.exe" --config
    echo   Update    : "%INSTALL_DIR%\gta6_rpc.exe" --update
    echo   Diagnose  : "%INSTALL_DIR%\gta6_rpc.exe" --status
) else (
    echo   Configure : python "%INSTALL_DIR%\gta6_rpc.py" --config
    echo   Update    : python "%INSTALL_DIR%\gta6_rpc.py" --update
    echo   Diagnose  : python "%INSTALL_DIR%\gta6_rpc.py" --status
)
echo.
pause

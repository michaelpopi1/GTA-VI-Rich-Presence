@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo.
echo === GTA VI Discord Rich Presence Installer (Windows) ===
echo.

set "SRC_DIR=%~dp0"
if "%SRC_DIR:~-1%"=="\" set "SRC_DIR=%SRC_DIR:~0,-1%"
set "INSTALL_DIR=%LOCALAPPDATA%\GTA6-Discord-RPC"
set "STARTUP_DIR=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "STARTUP_LNK=%STARTUP_DIR%\GTA6-Discord-RPC.lnk"
set "LEGACY_VBS=%STARTUP_DIR%\GTA6-Discord-RPC.vbs"

if not exist "%SRC_DIR%\gta6_rpc.py" if not exist "%SRC_DIR%\gta6_rpc.exe" (
    echo [error] Please EXTRACT the entire .zip folder first before running install.cmd!
    echo         Do not double-click install.cmd directly inside Windows Explorer, WinRAR, or 7-Zip.
    echo         Right-click the downloaded .zip -^> "Extract All..." -^> open the extracted folder -^> run install.cmd.
    echo.
    pause
    exit /b 1
)

set "USE_EMBED=0"
set "USE_EXE=0"
set "PY_CMD="
if exist "%SRC_DIR%\python\python.exe" if exist "%SRC_DIR%\gta6_rpc.py" set "USE_EMBED=1"
if "%USE_EMBED%"=="0" if exist "%SRC_DIR%\gta6_rpc.exe" set "USE_EXE=1"

if "%USE_EMBED%"=="1" (
    set "BRIDGE_SRC=%SRC_DIR%\gta6_rpc.cmd"
    set "BRIDGE_DST=%INSTALL_DIR%\gta6_rpc.cmd"
) else if "%USE_EXE%"=="1" (
    set "BRIDGE_SRC=%SRC_DIR%\gta6_rpc.exe"
    set "BRIDGE_DST=%INSTALL_DIR%\gta6_rpc.exe"
) else (
    python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
    if not errorlevel 1 (
        set "PY_CMD=python"
    ) else (
        py -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>&1
        if not errorlevel 1 set "PY_CMD=py -3"
    )
    if not defined PY_CMD (
        echo [error] Neither bundled Python runtime nor system Python 3 was found.
        echo Download the Windows release zip ^(with bundled signed Python^) or install Python 3 from python.org.
        pause
        exit /b 1
    )
    set "BRIDGE_SRC=%SRC_DIR%\gta6_rpc.cmd"
    set "BRIDGE_DST=%INSTALL_DIR%\gta6_rpc.cmd"
)

set "SCRIPTS_DIR="
set "INSTALL_ALL_CANDS=0"
set "CAND_COUNT=0"
set "DETECTED="
for /f "usebackq delims=" %%D in (`call "%BRIDGE_SRC%" --list-vise-dirs 2^>nul`) do (
    if exist "%%~fD" (
        set /a CAND_COUNT+=1
        set "CAND_!CAND_COUNT!=%%~fD"
        if not defined DETECTED set "DETECTED=%%~fD"
    )
)
if not defined DETECTED if exist "%INSTALL_DIR%\config.json" (
    for /f "usebackq delims=" %%D in (`call "%BRIDGE_SRC%" --get-vise-dir 2^>nul`) do set "DETECTED=%%D"
)
if not defined DETECTED (
    for /f "usebackq delims=" %%D in (`call "%BRIDGE_SRC%" --detect-vise-dir 2^>nul`) do set "DETECTED=%%D"
)
if not defined DETECTED if exist "%SRC_DIR%\..\bin\scripts" (
    for %%I in ("%SRC_DIR%\..\bin\scripts") do set "DETECTED=%%~fI"
)
if not defined DETECTED if exist "%LOCALAPPDATA%\VIctoryBogdy\launcher\versions" (
    for /d %%V in ("%LOCALAPPDATA%\VIctoryBogdy\launcher\versions\*") do (
        if exist "%%~fV\bin\scripts" set "DETECTED=%%~fV\bin\scripts"
    )
)
if not defined DETECTED if exist "%LOCALAPPDATA%\Programs\Coroq\VISE-Hook\scripts" (
    set "DETECTED=%LOCALAPPDATA%\Programs\Coroq\VISE-Hook\scripts"
)
if not defined DETECTED if exist "%LOCALAPPDATA%\Coroq\VISE-Hook\scripts" (
    set "DETECTED=%LOCALAPPDATA%\Coroq\VISE-Hook\scripts"
)
if not defined DETECTED if exist "%APPDATA%\Coroq\VISE-Hook\scripts" (
    set "DETECTED=%APPDATA%\Coroq\VISE-Hook\scripts"
)
if not defined DETECTED if exist "%LOCALAPPDATA%\Kelvaroq\VISE-Hook\scripts" (
    set "DETECTED=%LOCALAPPDATA%\Kelvaroq\VISE-Hook\scripts"
)
if not defined DETECTED if exist "%ProgramFiles%\Coroq\VISE-Hook\scripts" (
    set "DETECTED=%ProgramFiles%\Coroq\VISE-Hook\scripts"
)
if not defined DETECTED if exist "%ProgramFiles%\Kelvaroq\VISE-Hook\scripts" (
    set "DETECTED=%ProgramFiles%\Kelvaroq\VISE-Hook\scripts"
)
if not defined DETECTED if exist "%LOCALAPPDATA%\Kelvaroq\mods" (
    for /d %%M in ("%LOCALAPPDATA%\Kelvaroq\mods\*") do (
        if exist "%%~fM\scripts" set "DETECTED=%%~fM\scripts"
    )
)
if not defined DETECTED if exist "%LOCALAPPDATA%\Coroq\mods" (
    for /d %%M in ("%LOCALAPPDATA%\Coroq\mods\*") do (
        if exist "%%~fM\scripts" set "DETECTED=%%~fM\scripts"
    )
)
if not defined DETECTED if exist "%LOCALAPPDATA%\MiniXS\bin\scripts" (
    set "DETECTED=%LOCALAPPDATA%\MiniXS\bin\scripts"
)
if not defined DETECTED if exist "%LOCALAPPDATA%\warp-hustler\program\scripts" (
    set "DETECTED=%LOCALAPPDATA%\warp-hustler\program\scripts"
)
:PROMPT_SCRIPTS
set "SCRIPTS_DIR="
set "INSTALL_ALL_CANDS=0"
if !CAND_COUNT! GTR 1 (
    echo Detected !CAND_COUNT! VISE runner folders:
    for /l %%I in (1,1,!CAND_COUNT!) do (
        echo   [%%I] !CAND_%%I!
    )
    set "ANS="
    set /p "ANS=Install to ALL detected runners [A] (recommended), pick [1-!CAND_COUNT!], drag-and-drop a folder, or 'none': "
    if not defined ANS (
        set "INSTALL_ALL_CANDS=1"
    ) else if /i "!ANS!"=="a" (
        set "INSTALL_ALL_CANDS=1"
    ) else if /i "!ANS!"=="all" (
        set "INSTALL_ALL_CANDS=1"
    ) else if /i "!ANS!"=="y" (
        set "INSTALL_ALL_CANDS=1"
    ) else if /i "!ANS!"=="yes" (
        set "INSTALL_ALL_CANDS=1"
    ) else if /i "!ANS!"=="none" (
        set "SCRIPTS_DIR="
    ) else (
        set "PICKED="
        for /l %%I in (1,1,!CAND_COUNT!) do (
            if "!ANS!"=="%%I" set "PICKED=!CAND_%%I!"
        )
        if defined PICKED (
            set "SCRIPTS_DIR=!PICKED!"
        ) else (
            set "SCRIPTS_DIR=!ANS!"
        )
    )
) else if defined DETECTED (
    echo Detected VISE scripts folder:
    echo   !DETECTED!
    set "ANS="
    set /p "ANS=Use this folder? [Y/n] (or drag-and-drop another folder, or type 'none' for no-VISE mode): "
    if /i "!ANS!"=="" (
        set "SCRIPTS_DIR=!DETECTED!"
    ) else if /i "!ANS!"=="y" (
        set "SCRIPTS_DIR=!DETECTED!"
    ) else if /i "!ANS!"=="yes" (
        set "SCRIPTS_DIR=!DETECTED!"
    ) else if /i "!ANS!"=="none" (
        set "SCRIPTS_DIR="
    ) else if /i "!ANS!"=="n" (
        set /p "SCRIPTS_DIR=Drag-and-drop your VISE scripts folder (or press Enter for no-VISE mode): "
    ) else if /i "!ANS!"=="no" (
        set /p "SCRIPTS_DIR=Drag-and-drop your VISE scripts folder (or press Enter for no-VISE mode): "
    ) else (
        set "SCRIPTS_DIR=!ANS!"
    )
) else (
    echo Drag-and-drop your VISE scripts folder from File Explorer ^(full path like C:\...\Larp\bin\scripts^),
    echo or just press Enter to install in no-VISE fallback mode ^(saves + play.log^):
    set /p "SCRIPTS_DIR=VISE scripts folder: "
)

if defined SCRIPTS_DIR (
    set "SCRIPTS_DIR=!SCRIPTS_DIR:"=!"
    if "!SCRIPTS_DIR:~-1!"=="\" set "SCRIPTS_DIR=!SCRIPTS_DIR:~0,-1!"
    set "IS_ABS=0"
    if "!SCRIPTS_DIR:~1,1!"==":" set "IS_ABS=1"
    if "!SCRIPTS_DIR:~0,2!"=="\\" set "IS_ABS=1"
    if "!IS_ABS!"=="0" if not exist "!SCRIPTS_DIR!" (
        echo.
        echo [error] "!SCRIPTS_DIR!" is a relative path that does not exist ^(do not type the example path^).
        echo         Drag-and-drop your actual scripts folder from File Explorer ^(or paste the full C:\... path^),
        echo         or press Enter for no-VISE mode.
        echo.
        set "DETECTED="
        goto :PROMPT_SCRIPTS
    )
    if exist "!SCRIPTS_DIR!\VISE-Hook\scripts" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\VISE-Hook\scripts"
    ) else if exist "!SCRIPTS_DIR!\VISE-Hook\vise_kelvaroq_hook.dll" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\VISE-Hook\scripts"
    ) else if exist "!SCRIPTS_DIR!\vise_kelvaroq_hook.dll" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\scripts"
    ) else if exist "!SCRIPTS_DIR!\vise_core.dll" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\scripts" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\native\scripts" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\native\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\clancy.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\larp.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\larp-znver5.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\victory.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\revictory.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\minixs.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\hustler.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\hustler-amd.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\larpsandwich.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\cointosser.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\Coroq.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\VISE-Hook\scripts"
    ) else if exist "!SCRIPTS_DIR!\native\coroq-engine.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\VISE-Hook\scripts"
    ) else if exist "!SCRIPTS_DIR!\native\coroq-engine-znver4.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\VISE-Hook\scripts"
    ) else if exist "!SCRIPTS_DIR!\native\coroq-engine-znver5.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\VISE-Hook\scripts"
    ) else if exist "!SCRIPTS_DIR!\coroq-engine.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\..\VISE-Hook\scripts"
    ) else if exist "!SCRIPTS_DIR!\coroq-engine-znver4.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\..\VISE-Hook\scripts"
    ) else if exist "!SCRIPTS_DIR!\coroq-engine-znver5.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\..\VISE-Hook\scripts"
    ) else if exist "!SCRIPTS_DIR!\Anachronic.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\LarpSandwich.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\Polka.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\Nerr.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\runtime\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\HustlerAMD.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\amd\scripts"
    ) else if exist "!SCRIPTS_DIR!\amd\hustler_game.dll" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\amd\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\hustler_game.dll" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\polka_native.dll" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\darner_native.dll" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\runtime\bin\hustler_game.dll" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\runtime\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\vodka-continued.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\scripts"
    ) else if exist "!SCRIPTS_DIR!\vodka-continued-launcher.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\scripts"
    ) else if exist "!SCRIPTS_DIR!\vodka.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\scripts"
    ) else if exist "!SCRIPTS_DIR!\tequila.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\scripts"
    ) else if exist "!SCRIPTS_DIR!\darner.exe" (
        if exist "!SCRIPTS_DIR!\native\darner_native.dll" (
            set "SCRIPTS_DIR=!SCRIPTS_DIR!\native\scripts"
        ) else if exist "!SCRIPTS_DIR!\native\scripts" (
            set "SCRIPTS_DIR=!SCRIPTS_DIR!\native\scripts"
        ) else (
            set "SCRIPTS_DIR=!SCRIPTS_DIR!\scripts"
        )
    ) else if exist "!SCRIPTS_DIR!\bin\vise_core.dll" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\native\kelvaroq-engine.exe" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\native\scripts"
    ) else if exist "!SCRIPTS_DIR!\bin\native\vise_core.dll" (
        set "SCRIPTS_DIR=!SCRIPTS_DIR!\bin\native\scripts"
    ) else if exist "!SCRIPTS_DIR!\scripts" (
        if /i not "!SCRIPTS_DIR:~-8!"=="\scripts" set "SCRIPTS_DIR=!SCRIPTS_DIR!\scripts"
    )
    for %%I in ("!SCRIPTS_DIR!") do set "SCRIPTS_DIR=%%~fI"
)

echo.
echo Stopping any running GTA VI Discord RPC instance...
call "%BRIDGE_SRC%" --stop >nul 2>&1
if errorlevel 1 (
    echo [note] An older GTA VI Discord RPC ^(v1.1.0 or earlier^) may still be running in the background.
)

if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
if "%USE_EMBED%"=="1" (
    if exist "%INSTALL_DIR%\python" rmdir /s /q "%INSTALL_DIR%\python" >nul 2>&1
    xcopy /e /i /q /y "%SRC_DIR%\python" "%INSTALL_DIR%\python" >nul
    if errorlevel 1 (
        echo [error] Failed to copy bundled Python runtime ^(is another GTA VI Discord RPC instance still running?^).
        pause
        exit /b 1
    )
    copy /y "%SRC_DIR%\gta6_rpc.py" "%INSTALL_DIR%\gta6_rpc.py" >nul
    if errorlevel 1 (
        echo [error] Failed to copy gta6_rpc.py.
        pause
        exit /b 1
    )
    if exist "%SRC_DIR%\gta6_rpc.cmd" copy /y "%SRC_DIR%\gta6_rpc.cmd" "%INSTALL_DIR%\gta6_rpc.cmd" >nul
    REM Clean up legacy PyInstaller files left over from v1.1.0 / v1.1.1
    if exist "%INSTALL_DIR%\gta6_rpc.exe" del /f /q "%INSTALL_DIR%\gta6_rpc.exe" >nul 2>&1
    if exist "%INSTALL_DIR%\_internal" rmdir /s /q "%INSTALL_DIR%\_internal" >nul 2>&1
) else if "%USE_EXE%"=="1" (
    copy /y "%SRC_DIR%\gta6_rpc.exe" "%INSTALL_DIR%\gta6_rpc.exe" >nul
    if errorlevel 1 (
        echo [error] Failed to copy gta6_rpc.exe.
        echo         If you are upgrading from v1.1.0 or earlier, end the old gta6_rpc.exe in Task Manager once and re-run install.cmd.
        pause
        exit /b 1
    )
    if exist "%SRC_DIR%\_internal" (
        if exist "%INSTALL_DIR%\_internal" rmdir /s /q "%INSTALL_DIR%\_internal" >nul 2>&1
        xcopy /e /i /q /y "%SRC_DIR%\_internal" "%INSTALL_DIR%\_internal" >nul
        if errorlevel 1 (
            echo [error] Failed to copy _internal runtime files ^(is another gta6_rpc.exe still running?^).
            pause
            exit /b 1
        )
    )
) else (
    copy /y "%SRC_DIR%\gta6_rpc.py" "%INSTALL_DIR%\gta6_rpc.py" >nul
    if errorlevel 1 (
        echo [error] Failed to copy gta6_rpc.py.
        pause
        exit /b 1
    )
    if exist "%SRC_DIR%\gta6_rpc.cmd" copy /y "%SRC_DIR%\gta6_rpc.cmd" "%INSTALL_DIR%\gta6_rpc.cmd" >nul
)
if exist "%SRC_DIR%\places.json" copy /y "%SRC_DIR%\places.json" "%INSTALL_DIR%\places.json" >nul
if exist "%SRC_DIR%\radio_tracks.json" copy /y "%SRC_DIR%\radio_tracks.json" "%INSTALL_DIR%\radio_tracks.json" >nul
if exist "%SRC_DIR%\vehicles.json" copy /y "%SRC_DIR%\vehicles.json" "%INSTALL_DIR%\vehicles.json" >nul
if exist "%SRC_DIR%\map_regions.json" copy /y "%SRC_DIR%\map_regions.json" "%INSTALL_DIR%\map_regions.json" >nul
if exist "%SRC_DIR%\custom_studio.html" copy /y "%SRC_DIR%\custom_studio.html" "%INSTALL_DIR%\custom_studio.html" >nul
if exist "%SRC_DIR%\scripts\discord_rpc_preview.png" copy /y "%SRC_DIR%\scripts\discord_rpc_preview.png" "%INSTALL_DIR%\discord_rpc_preview.png" >nul
if exist "%SRC_DIR%\scripts\discord_rpc_logo_clean.png" copy /y "%SRC_DIR%\scripts\discord_rpc_logo_clean.png" "%INSTALL_DIR%\discord_rpc_logo_clean.png" >nul
if exist "%SRC_DIR%\scripts\discord_rpc_bg_rain.png" copy /y "%SRC_DIR%\scripts\discord_rpc_bg_rain.png" "%INSTALL_DIR%\discord_rpc_bg_rain.png" >nul
if exist "%SRC_DIR%\scripts\discord_rpc.luau" (
    if not exist "%INSTALL_DIR%\scripts\lib" mkdir "%INSTALL_DIR%\scripts\lib"
    if not exist "%INSTALL_DIR%\scripts\discord_rpc_sfx" mkdir "%INSTALL_DIR%\scripts\discord_rpc_sfx"
    for %%F in (discord_rpc.luau discord_rpc_logo.png discord_rpc_logo_clean.png discord_rpc_bg_rain.png discord_rpc_bg_rain_blur.png discord_rpc_preview.png) do (
        if exist "%SRC_DIR%\scripts\%%F" copy /y "%SRC_DIR%\scripts\%%F" "%INSTALL_DIR%\scripts\%%F" >nul
    )
    for %%L in ("%SRC_DIR%\scripts\lib\*.luau") do (
        if /i "%%~nxL"=="discord_rpc_web_prefs.luau" (
            if not exist "%INSTALL_DIR%\scripts\lib\%%~nxL" copy /y "%%~fL" "%INSTALL_DIR%\scripts\lib\%%~nxL" >nul
        ) else (
            copy /y "%%~fL" "%INSTALL_DIR%\scripts\lib\%%~nxL" >nul
        )
    )
    if exist "%SRC_DIR%\scripts\discord_rpc_sfx\*.wav" copy /y "%SRC_DIR%\scripts\discord_rpc_sfx\*.wav" "%INSTALL_DIR%\scripts\discord_rpc_sfx\" >nul
)
if not exist "%INSTALL_DIR%\config.json" (
    copy /y "%SRC_DIR%\config.json" "%INSTALL_DIR%\config.json" >nul
) else (
    echo Keeping existing %INSTALL_DIR%\config.json
)

set "VISE_JSON=auto"
if "!INSTALL_ALL_CANDS!"=="1" (
    for /l %%I in (1,1,!CAND_COUNT!) do (
        call :INSTALL_ONE_SCRIPTS "!CAND_%%I!"
    )
    set "VISE_JSON=auto"
) else if defined SCRIPTS_DIR (
    call :INSTALL_ONE_SCRIPTS "!SCRIPTS_DIR!"
    set "VISE_JSON=!SCRIPTS_DIR!\.data\discord_rpc.json"
)

call "%BRIDGE_DST%" --set-vise-json "!VISE_JSON!"
if errorlevel 1 (
    echo [warn] Could not update vise_json in %INSTALL_DIR%\config.json automatically.
)

if exist "%LEGACY_VBS%" del /f /q "%LEGACY_VBS%" >nul 2>&1

call "%BRIDGE_DST%" --install-startup
echo [ok] Installed bridge -^> %INSTALL_DIR%
echo [ok] Added silent Windows Startup launcher -^> %STARTUP_LNK%
echo [ok] Added Start Menu shortcut -^> GTA VI RPC Dashboard

call "%BRIDGE_DST%" --start
echo [ok] Started GTA VI Discord RPC in the background!
echo.
echo Done! Useful commands:
echo   Dashboard : "%BRIDGE_DST%" --dashboard  ^(or search "GTA VI RPC Dashboard" in Start Menu^)
echo   Configure : "%BRIDGE_DST%" --config
echo   Update    : "%BRIDGE_DST%" --update
echo   Diagnose  : "%BRIDGE_DST%" --status
echo.
set "OPEN_DASH="
set /p "OPEN_DASH=Open Web Dashboard now to verify Discord & VISE? [Y/n]: "
if not defined OPEN_DASH set "OPEN_DASH=Y"
if /i "!OPEN_DASH!"=="Y" (
    if "%USE_EMBED%"=="1" (
        start "" "%INSTALL_DIR%\python\pythonw.exe" "%INSTALL_DIR%\gta6_rpc.py" --dashboard --config-file "%INSTALL_DIR%\config.json"
    ) else if "%USE_EXE%"=="1" (
        start "" "%INSTALL_DIR%\gta6_rpc.exe" --dashboard --config-file "%INSTALL_DIR%\config.json"
    ) else (
        start "" cmd /c call "%BRIDGE_DST%" --dashboard
    )
    echo [ok] Opening GTA VI RPC Web Dashboard in your browser...
)
echo.
pause
goto :eof

:INSTALL_ONE_SCRIPTS
set "TARGET_SD=%~1"
if not defined TARGET_SD goto :eof
if not exist "!TARGET_SD!" mkdir "!TARGET_SD!"
if exist "%SRC_DIR%\scripts\discord_rpc.luau" (
    copy /y "%SRC_DIR%\scripts\discord_rpc.luau" "!TARGET_SD!\discord_rpc.luau" >nul
    echo [ok] Installed VISE script -^> !TARGET_SD!\discord_rpc.luau
)
for %%F in (discord_rpc_logo.png discord_rpc_logo_clean.png discord_rpc_bg_rain.png discord_rpc_bg_rain_blur.png discord_rpc_preview.png) do (
    if exist "%SRC_DIR%\scripts\%%F" copy /y "%SRC_DIR%\scripts\%%F" "!TARGET_SD!\%%F" >nul
)
if exist "%SRC_DIR%\scripts\lib\*.luau" (
    if not exist "!TARGET_SD!\lib" mkdir "!TARGET_SD!\lib"
    for %%L in ("%SRC_DIR%\scripts\lib\*.luau") do (
        if /i "%%~nxL"=="discord_rpc_web_prefs.luau" (
            if not exist "!TARGET_SD!\lib\%%~nxL" copy /y "%%~fL" "!TARGET_SD!\lib\%%~nxL" >nul
        ) else (
            copy /y "%%~fL" "!TARGET_SD!\lib\%%~nxL" >nul
        )
    )
)
if exist "%SRC_DIR%\scripts\discord_rpc_sfx\*.wav" (
    if not exist "!TARGET_SD!\discord_rpc_sfx" mkdir "!TARGET_SD!\discord_rpc_sfx"
    copy /y "%SRC_DIR%\scripts\discord_rpc_sfx\*.wav" "!TARGET_SD!\discord_rpc_sfx\" >nul
)
for %%P in ("!TARGET_SD!\..") do set "VISE_BIN_DIR=%%~fP"
if not exist "!VISE_BIN_DIR!\vise_core.dll" if not exist "!VISE_BIN_DIR!\vise_kelvaroq_hook.dll" (
    echo [note] vise_core.dll was not found in !VISE_BIN_DIR!
    echo        Make sure VISE is extracted directly into !VISE_BIN_DIR! ^(right next to larp.exe / clancy.exe^),
    echo        NOT inside the scripts\ subfolder, mods\, or next to Clancy Launcher.exe / Anachronic.exe.
    echo        For Coroq / Kelvaroq: use your VISE-Hook folder and register vise_kelvaroq_hook.dll in Coroq's Mods tab.
) else if exist "!VISE_BIN_DIR!\.vodka-quit-game" if not exist "!VISE_BIN_DIR!\plugins\vise-luau.asi" (
    echo [warn] Detected Vodka Continued's stripped VISE 0.9.10 ^(installed by "Quit Game in pause menu"^).
    echo        That stripped bundle does NOT include vise-luau.asi or the 3D Phone App!
    echo        Install full VISE v1.2.0+ into !VISE_BIN_DIR! so the mod and Phone App load.
)
goto :eof

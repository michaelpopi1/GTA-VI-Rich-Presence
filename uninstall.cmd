@echo off
setlocal

echo Uninstalling GTA VI Discord Rich Presence...

taskkill /f /im gta6_rpc.exe >nul 2>&1

set "STARTUP_VBS=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\GTA6-Discord-RPC.vbs"
set "INSTALL_DIR=%LOCALAPPDATA%\GTA6-Discord-RPC"

if exist "%STARTUP_VBS%" (
    del /f /q "%STARTUP_VBS%"
    echo [ok] Removed Startup launcher
)

if exist "%INSTALL_DIR%\config.json" (
    powershell -NoProfile -ExecutionPolicy Bypass -Command ^
      "$p = '%INSTALL_DIR%\config.json'; $j = Get-Content -Raw $p | ConvertFrom-Json; $vj = $j.paths.vise_json; if ($vj -and $vj -ne 'auto') { $luau = Join-Path (Split-Path (Split-Path $vj -Parent) -Parent) 'discord_rpc.luau'; if (Test-Path $luau) { Remove-Item -Force $luau; Write-Host \"[ok] Removed $luau\" } }"
)

if exist "%INSTALL_DIR%" (
    rmdir /s /q "%INSTALL_DIR%"
    echo [ok] Removed %INSTALL_DIR%
)

echo Uninstall complete.
pause

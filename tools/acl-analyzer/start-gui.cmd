@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    python -m furia_acl.gui %*
) else (
    py -3 -m furia_acl.gui %*
)
if errorlevel 1 pause

@echo off
rem Grimoire MakeTool - double click to open. Close this window to stop.
cd /d "%~dp0"
call npm run open
if errorlevel 1 pause

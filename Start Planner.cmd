@echo off
rem Opens the planner and keeps it fed with your hauling contracts from Game.log.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\watch_logs.ps1" %*
if errorlevel 1 pause

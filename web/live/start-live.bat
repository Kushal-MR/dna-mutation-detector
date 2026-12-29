@echo off
title DNA mutation scanner - live Logisim
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-live.ps1"
if errorlevel 1 pause

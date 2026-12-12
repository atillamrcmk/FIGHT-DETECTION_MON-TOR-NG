@echo off
rem Uygulamayi acar. Uygulama penceresi kapaninca bu pencere de kapanir.
title Kavga Analizi
cd /d "%~dp0"
echo Uygulama aciliyor, lutfen bekleyin...
".venv-research\Scripts\python.exe" -W ignore -m research.long_video app
if errorlevel 1 pause

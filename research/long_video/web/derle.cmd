@echo off
rem Arayuzu derler. Node, sanal ortamdaki nodejs-wheel-binaries paketinden gelir.
setlocal
set "NODE=%~dp0..\..\..\.venv-research\Lib\site-packages\nodejs_wheel"
set "PATH=%NODE%;%PATH%"
cd /d "%~dp0"
if not exist node_modules call node "%NODE%\lib\node_modules\npm\bin\npm-cli.js" ci
call node "%NODE%\lib\node_modules\npm\bin\npm-cli.js" run build

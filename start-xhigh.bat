@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
title GPT-6.2 Astra - xhigh - Claude Code
set "GPTINCC_ROOT=E:\gptincc"
if defined GPTINCC_HOME set "GPTINCC_ROOT=%GPTINCC_HOME%"
if exist "%~dp0config.json" if exist "%~dp0scripts\launch.py" if exist "%~dp0vendor\cliproxyapi-8.0.53\cli-proxy-api.exe" set "GPTINCC_ROOT=%~dp0."
if not exist "%GPTINCC_ROOT%\scripts\launch.py" goto missing
python -X utf8 "%GPTINCC_ROOT%\scripts\launch.py" --model gpt-6.2-astra --effort xhigh --project "%~dp0." %*
set "GPTINCC_EXIT=%ERRORLEVEL%"
if not "%GPTINCC_EXIT%"=="0" pause
exit /b %GPTINCC_EXIT%
:missing
echo Cannot find GPT-in-CC core: "%GPTINCC_ROOT%"
echo Keep E:\gptincc, or set GPTINCC_HOME to the complete package directory.
pause
exit /b 1

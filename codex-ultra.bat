@echo off
title Codex - GPT-6.2 Astra Ultra
setlocal

set "HTTP_PROXY=http://127.0.0.1:7993"
set "HTTPS_PROXY=http://127.0.0.1:7993"
set "ALL_PROXY=http://127.0.0.1:7993"

echo Project directory: "%~dp0."
echo.
echo Proxy: http://127.0.0.1:7993
echo Starting GPT-6.2 Astra / Ultra...
echo.

call codex -C "%~dp0." --model gpt-6.2-astra -c model_reasoning_effort=ultra --sandbox danger-full-access --ask-for-approval never --no-daemon %*

echo.
echo Codex exited. Exit code: %ERRORLEVEL%
pause

endlocal
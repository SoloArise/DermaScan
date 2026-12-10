@echo off
title DermaScan (single server)
echo ========================================================
echo   DermaScan - building frontend and starting one server
echo ========================================================
cd /d "%~dp0frontend"
if not exist node_modules (
  echo Installing frontend packages...
  call npm install || goto :error
)
echo Building frontend...
call npm run build || goto :error

cd /d "%~dp0backend"
echo.
echo Open http://127.0.0.1:8000 in your browser  (API docs: http://127.0.0.1:8000/docs)
echo.
python -m uvicorn main:app --host 127.0.0.1 --port 8000
goto :eof

:error
echo Something failed - see the messages above.
pause

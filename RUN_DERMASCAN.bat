@echo off
title DermaScan
cd /d "%~dp0backend"
echo ========================================================
echo                 DermaScan - starting
echo ========================================================

set PY=python
%PY% --version >nul 2>&1 || set PY=py
%PY% --version >nul 2>&1 || (echo Python is not installed or not on PATH. & pause & exit /b 1)

echo Installing backend packages (first run only takes a minute)...
%PY% -m pip install -q -r requirements.txt
if errorlevel 1 (echo Package install failed - see above. & pause & exit /b 1)

if exist "models\*.pth" (
  echo Trained model found - installing PyTorch CPU packages if needed...
  %PY% -c "import torch, torchvision, timm" >nul 2>&1 || (
    %PY% -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
    %PY% -m pip install timm numpy
  )
) else (
  echo No trained model in backend\models - running in Dev Preview mode.
)

echo.
echo Opening http://localhost:8000 ...   (close this window to stop the app)
start "" cmd /c "timeout /t 6 >nul & start http://localhost:8000"
%PY% -m uvicorn main:app --host 127.0.0.1 --port 8000
pause

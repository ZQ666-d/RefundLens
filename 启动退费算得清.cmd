@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv 2>nul || python -m venv .venv || goto :fail
)
".venv\Scripts\python.exe" -B -c "import rapidocr_onnxruntime,pypdfium2,PIL" >nul 2>&1 || (
  echo Installing local OCR and PDF tools. Please wait...
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :fail
)
".venv\Scripts\python.exe" -B app.py
if errorlevel 1 goto :fail
exit /b 0
:fail
echo Could not start. Check Python 3.12 or see README.md.
pause
exit /b 1

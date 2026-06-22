@echo off
REM Build IELTS Vocabulary Studio for Windows using PyInstaller.
setlocal

echo === Creating / activating virtual environment ===
if not exist .venv (
    python -m venv .venv
)
call .venv\Scripts\activate.bat

echo === Installing dependencies ===
python -m pip install --upgrade pip
pip install -r requirements.txt

echo === Building with PyInstaller ===
pyinstaller --noconfirm --clean IELTS_Vocabulary_Studio.spec

if %ERRORLEVEL% NEQ 0 (
    echo Build failed.
    exit /b %ERRORLEVEL%
)

echo.
echo Build complete. Launch by double-clicking:
echo   dist\IELTS Vocabulary Studio\IELTS Vocabulary Studio.exe
endlocal

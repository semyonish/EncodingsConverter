@echo off
REM Сборка приложения для Windows через PyInstaller.
REM Результат: dist\EncoderConversion\EncoderConversion.exe

setlocal
cd /d "%~dp0"

if not exist ".venv" (
  echo Creating venv...
  python -m venv .venv
)

call .venv\Scripts\activate.bat
pip install -r requirements-dev.txt
if errorlevel 1 goto :fail

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

pyinstaller --clean --noconfirm EncoderConversion.spec
if errorlevel 1 goto :fail

echo.
echo Build done: dist\EncoderConversion\EncoderConversion.exe
exit /b 0

:fail
echo Build failed.
exit /b 1

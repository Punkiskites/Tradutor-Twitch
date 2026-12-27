@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -3.11 --version >nul 2>&1
if errorlevel 1 (
  echo Instale o Python 3.11 de https://www.python.org/downloads/ e rode este arquivo de novo.
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe py -3.11 -m venv .venv || goto erro
.venv\Scripts\python.exe -m pip install --upgrade pip || goto erro
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto erro
.venv\Scripts\python.exe scripts\download_yamnet.py || goto erro
.venv\Scripts\python.exe scripts\install_languages.py || goto erro
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\create_shortcut.ps1
echo.
echo Pronto. Para abrir o programa, use o iniciar.bat.
pause
exit /b 0
:erro
echo.
echo A instalação falhou. Veja a mensagem acima.
pause
exit /b 1

@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PY=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if not exist "%PY%" set "PY=python"

if not exist backend\.venv\Scripts\python.exe (
  echo Установка библиотек Python...
  "%PY%" -m venv backend\.venv || goto :error
  backend\.venv\Scripts\python.exe -m pip install -q -r backend\requirements.txt || goto :error
)
if not exist frontend\node_modules (
  echo Установка библиотек интерфейса...
  pushd frontend & call npm ci --no-audit --no-fund & popd
)
if not exist frontend\node_modules goto :error

start "Обувь: бэкенд" /D backend cmd /k .venv\Scripts\python.exe -m app.main
start "Обувь: интерфейс" /D frontend cmd /k npm run dev
timeout /t 4 >nul
start http://localhost:5173
exit /b 0

:error
echo Не удалось подготовить проект. Текст ошибки выше.
pause
exit /b 1

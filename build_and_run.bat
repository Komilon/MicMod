@echo off
chcp 65001 >nul
echo ======================================
echo   MicMod - Сборка и запуск
echo ======================================
echo.

echo [1/3] Установка зависимостей...
pip install pyaudio numpy scipy PyQt5

if %errorlevel% neq 0 (
    echo.
    echo [ОШИБКА] Не удалось установить зависимости
    pause
    exit /b 1
)

echo.
echo [2/3] Компиляция в EXE с помощью PyInstaller...
pip install pyinstaller

pyinstaller --onefile --windowed --name=MicMod --icon=NONE MicMod.py

if %errorlevel% neq 0 (
    echo.
    echo [ОШИБКА] Компиляция не удалась
    pause
    exit /b 1
)

echo.
echo [3/3] Запуск MicMod...
echo.

if exist "dist\MicMod.exe" (
    start "" "dist\MicMod.exe"
    echo MicMod успешно запущен!
) else (
    echo [ПРЕДУПРЕЖДЕНИЕ] EXE не найден, запускаю Python версию...
    python MicMod.py
)

echo.
echo ======================================
echo   Готово!
echo ======================================
pause

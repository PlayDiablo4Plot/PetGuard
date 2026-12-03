@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo Сборка PetGuard... (5-15 минут)

py -m PyInstaller --noconfirm --clean --onedir --name PetGuard ^
    --add-data "models;models" ^
    --collect-all ultralytics ^
    --collect-all openvino ^
    --collect-all torchvision ^
    main.py

echo.
echo Готово: папка dist\PetGuard
pause

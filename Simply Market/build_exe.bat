@echo off
REM Genera un ejecutable standalone usando PyInstaller.
REM Requiere: pip install pyinstaller

python -m PyInstaller ^
    --name SimplyMarket ^
    --noconsole ^
    --onefile ^
    --add-data "database;database" ^
    --add-data "assets;assets" ^
    --icon "assets\imagenes\SimplyMarket.ico" ^
    main.py

echo.
echo Ejecutable generado (dist\SimplyMarket.exe) si no hubo errores.

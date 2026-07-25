@echo off
echo ==^> Instalando dependencias...
pip install -r requirements.txt
pip install pyinstaller

set NAME=chord-app

echo ==^> Limpiando builds anteriores...
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
del /q *.spec 2>nul

echo ==^> Compilando con PyInstaller (Windows)...
pyinstaller --onefile ^
    --add-data "templates;templates" ^
    --name "%NAME%" ^
    --noconsole ^
    --noconfirm ^
    main.py

echo.
echo ==^> Listo! Ejecutable creado: dist\%NAME%.exe
echo     Tu amigo solo necesita ejecutar %NAME%.exe
echo     (no necesita Python instalado)

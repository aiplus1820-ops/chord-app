#!/bin/bash
set -e

echo "==> Instalando dependencias..."
pip install -r requirements.txt
pip install pyinstaller

NAME="chord-app"

echo "==> Limpiando builds anteriores..."
rm -rf build dist *.spec

echo "==> Compilando con PyInstaller..."
pyinstaller --onefile \
    --add-data "templates:templates" \
    --name "$NAME" \
    --noconfirm \
    main.py

echo ""
echo "==> Ejecutable generado: dist/$NAME"
echo "    Copia todo el contenido de dist/ a tu amigo."
echo "    En Windows, debe ejecutar chord-app.exe (sin consola)."
echo "    En Linux, debe dar permisos: chmod +x dist/$NAME"

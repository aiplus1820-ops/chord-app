#!/bin/bash
set -e

echo "==> Instalando dependencias..."
pip install -r requirements.txt
pip install pyinstaller

NAME="chord-app"

echo "==> Limpiando builds anteriores..."
rm -rf build dist *.spec

echo "==> Compilando con PyInstaller (Linux)..."
pyinstaller --onefile \
    --add-data "templates:templates" \
    --name "$NAME" \
    --noconfirm \
    main.py

echo ""
echo "==> Listo! Ejecutable creado: dist/$NAME"
echo "    Para usarlo: ./dist/$NAME"
echo "    Para distribuir a otro Linux: enviar el archivo dist/$NAME"

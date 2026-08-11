#!/bin/bash

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

VERSION="$(
    python3 - "$PROJECT_DIR/pyproject.toml" <<'PYVERSION'
import sys
import tomllib
from pathlib import Path

pyproject = Path(sys.argv[1])

with pyproject.open("rb") as f:
    data = tomllib.load(f)

print(data["project"]["version"])
PYVERSION
)"

ARCH="amd64"
PACKAGE_NAME="rsc-wordforge"

BUILD_ROOT="$PROJECT_DIR/packaging/rsc-wordforge-deb"
PYTHON_TARGET="$BUILD_ROOT/opt/rsc-wordforge/python"

DIST_DIR="$PROJECT_DIR/dist"
DEB_DIST="$PROJECT_DIR/dist-deb"

WHEEL="$DIST_DIR/rsc_wordforge-${VERSION}-py3-none-any.whl"

DEB_FILE="$DEB_DIST/${PACKAGE_NAME}_${VERSION}_${ARCH}.deb"

TMP_PIP="$HOME/tmp-pip-wordforge"
TMP_DPKG="$HOME/tmp-dpkg-wordforge"


echo
echo "========================================================="
echo " RSC WordForge - Debian Builder"
echo " Version: $VERSION"
echo " Desarrollado por: Eddy Infante M"
echo "========================================================="
echo


# ---------------------------------------------------------
# 1. LIMPIEZA
# ---------------------------------------------------------

echo "[1/10] Limpiando builds anteriores..."

cd "$PROJECT_DIR"

rm -rf build
rm -rf dist
rm -rf ./*.egg-info
rm -rf "$BUILD_ROOT"

mkdir -p "$DIST_DIR"
mkdir -p "$DEB_DIST"

mkdir -p "$BUILD_ROOT/DEBIAN"
mkdir -p "$BUILD_ROOT/opt/rsc-wordforge"
mkdir -p "$BUILD_ROOT/usr/bin"
mkdir -p "$BUILD_ROOT/usr/share/applications"
mkdir -p "$BUILD_ROOT/usr/share/icons/hicolor/256x256/apps"


# ---------------------------------------------------------
# 2. VALIDAR CÓDIGO
# ---------------------------------------------------------

echo "[2/10] Validando Python..."

python -m py_compile \
rscwordforge/cli/main.py \
rscwordforge/gui/main.py \
rscwordforge/core/generator.py \
rscwordforge/core/pattern.py \
rscwordforge/core/charsets.py

echo "      OK: código válido"


# ---------------------------------------------------------
# 3. CONSTRUIR WHEEL
# ---------------------------------------------------------

echo "[3/10] Construyendo wheel..."

python -m build

if [ ! -f "$WHEEL" ]; then
    echo
    echo "ERROR: no se encontró:"
    echo "$WHEEL"
    exit 1
fi


# ---------------------------------------------------------
# 4. CONTROL DEBIAN
# ---------------------------------------------------------

echo "[4/10] Creando metadata Debian..."

cat > "$BUILD_ROOT/DEBIAN/control" <<EOFCONTROL
Package: rsc-wordforge
Version: $VERSION
Section: utils
Priority: optional
Architecture: $ARCH
Maintainer: Eddy Infante M
Depends: python3, python3-venv
Description: RSC WordForge - Advanced Wordlist Generator
 Educational wordlist generation toolkit with combinations,
 patterns, size estimation, graphical interface and CLI.
EOFCONTROL


# ---------------------------------------------------------
# 5. COPIAR WHEEL
# ---------------------------------------------------------

echo "[5/10] Copiando wheel..."

cp "$WHEEL" \
"$BUILD_ROOT/opt/rsc-wordforge/"


# ---------------------------------------------------------
# 6. DEPENDENCIAS PYTHON
# ---------------------------------------------------------

echo "[6/10] Empaquetando dependencias Python..."

rm -rf "$TMP_PIP"
mkdir -p "$TMP_PIP"
mkdir -p "$PYTHON_TARGET"

TMPDIR="$TMP_PIP" \
python -m pip install \
--no-cache-dir \
--target "$PYTHON_TARGET" \
"$WHEEL"


# ---------------------------------------------------------
# 7. LAUNCHER
# ---------------------------------------------------------

echo "[7/10] Creando launcher..."

cat > "$BUILD_ROOT/usr/bin/rsc-wordforge" <<'EOFLAUNCHER'
#!/bin/bash

export PYTHONPATH="/opt/rsc-wordforge/python${PYTHONPATH:+:$PYTHONPATH}"

exec /usr/bin/python3 -m rscwordforge.cli.main "$@"
EOFLAUNCHER

chmod 755 \
"$BUILD_ROOT/usr/bin/rsc-wordforge"


# ---------------------------------------------------------
# 8. DESKTOP + ICONO
# ---------------------------------------------------------

echo "[8/10] Creando integración gráfica..."

cat > "$BUILD_ROOT/usr/share/applications/rsc-wordforge.desktop" <<'EOFDESKTOP'
[Desktop Entry]
Type=Application
Name=RSC WordForge
Comment=Advanced Wordlist Generator
Exec=rsc-wordforge start
Icon=rsc-wordforge
Terminal=false
Categories=Education;Development;Security;
StartupNotify=true
EOFDESKTOP

chmod 644 \
"$BUILD_ROOT/usr/share/applications/rsc-wordforge.desktop"

cp \
rscwordforge/assets/rsc-wordforge.png \
"$BUILD_ROOT/usr/share/icons/hicolor/256x256/apps/rsc-wordforge.png"

chmod 644 \
"$BUILD_ROOT/usr/share/icons/hicolor/256x256/apps/rsc-wordforge.png"


# ---------------------------------------------------------
# 9. CONSTRUIR .DEB
# ---------------------------------------------------------

echo "[9/10] Construyendo paquete Debian..."

rm -rf "$TMP_DPKG"
mkdir -p "$TMP_DPKG"

rm -f "$DEB_FILE"

TMPDIR="$TMP_DPKG" \
dpkg-deb \
--root-owner-group \
--build \
"$BUILD_ROOT" \
"$DEB_FILE"


# ---------------------------------------------------------
# 10. VERIFICAR
# ---------------------------------------------------------

echo "[10/10] Verificando paquete..."

dpkg-deb -I "$DEB_FILE" > /dev/null

dpkg-deb -c "$DEB_FILE" > /dev/null

SHA256="$(
    sha256sum "$DEB_FILE" |
    awk '{print $1}'
)"

SIZE="$(
    du -h "$DEB_FILE" |
    awk '{print $1}'
)"


# ---------------------------------------------------------
# LIMPIEZA TEMPORAL
# ---------------------------------------------------------

rm -rf "$TMP_PIP"
rm -rf "$TMP_DPKG"

rm -rf "$PYTHON_TARGET"


echo
echo "========================================================="
echo " BUILD COMPLETADO"
echo "========================================================="
echo
echo "Archivo:"
echo "$DEB_FILE"
echo
echo "Tamaño:"
echo "$SIZE"
echo
echo "SHA-256:"
echo "$SHA256"
echo
echo "Instalación:"
echo "sudo apt update"
echo "sudo apt install ./${PACKAGE_NAME}_${VERSION}_${ARCH}.deb"
echo
echo "Inicio:"
echo "rsc-wordforge start"
echo
echo "========================================================="

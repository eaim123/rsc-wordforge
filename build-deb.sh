#!/bin/bash

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

BUILD_VENV="$PROJECT_DIR/.venv-build"
PYTHON="$BUILD_VENV/bin/python"
PYINSTALLER="$BUILD_VENV/bin/pyinstaller"

VERSION="$(
    "$PYTHON" - "$PROJECT_DIR/pyproject.toml" <<'PYVERSION'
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

PYI_BUILD="$PROJECT_DIR/build-pyinstaller"
PYI_DIST="$PROJECT_DIR/dist-pyinstaller"

DEB_DIST="$PROJECT_DIR/dist-deb"
DEB_FILE="$DEB_DIST/${PACKAGE_NAME}_${VERSION}_${ARCH}.deb"

TMP_DPKG="$HOME/tmp-dpkg-wordforge"


echo
echo "========================================================="
echo " RSC WordForge - Portable Debian Builder"
echo " Version: $VERSION"
echo " Desarrollado por: Eddy Infante M"
echo "========================================================="
echo


# ---------------------------------------------------------
# 1. VALIDAR ENTORNO
# ---------------------------------------------------------

echo "[1/10] Validando entorno..."

if [ ! -x "$PYTHON" ]; then
    echo "ERROR: no existe:"
    echo "$PYTHON"
    exit 1
fi

if [ ! -x "$PYINSTALLER" ]; then
    echo "ERROR: PyInstaller no está disponible:"
    echo "$PYINSTALLER"
    exit 1
fi

"$PYTHON" --version
"$PYINSTALLER" --version

echo "      OK: entorno válido"


# ---------------------------------------------------------
# 2. VALIDAR CÓDIGO
# ---------------------------------------------------------

echo "[2/10] Validando Python..."

"$PYTHON" -m py_compile \
    rsc_wordforge_runtime.py \
    rscwordforge/cli/main.py \
    rscwordforge/gui/main.py \
    rscwordforge/core/generator.py \
    rscwordforge/core/pattern.py \
    rscwordforge/core/charsets.py

echo "      OK: código válido"


# ---------------------------------------------------------
# 3. LIMPIEZA
# ---------------------------------------------------------

echo "[3/10] Limpiando builds anteriores..."

cd "$PROJECT_DIR"

rm -rf "$BUILD_ROOT"
rm -rf "$PYI_BUILD"
rm -rf "$PYI_DIST"

mkdir -p "$DEB_DIST"

mkdir -p "$BUILD_ROOT/DEBIAN"
mkdir -p "$BUILD_ROOT/opt/rsc-wordforge/app"
mkdir -p "$BUILD_ROOT/usr/bin"
mkdir -p "$BUILD_ROOT/usr/share/applications"
mkdir -p "$BUILD_ROOT/usr/share/icons/hicolor/256x256/apps"


# ---------------------------------------------------------
# 4. PYINSTALLER ONEDIR
# ---------------------------------------------------------

echo "[4/10] Construyendo aplicación autocontenida..."

"$PYINSTALLER" \
    --noconfirm \
    --clean \
    --onedir \
    --name rsc-wordforge \
    --distpath "$PYI_DIST" \
    --workpath "$PYI_BUILD" \
    --specpath "$PROJECT_DIR" \
    --add-data \
    "$PROJECT_DIR/rscwordforge/assets:rscwordforge/assets" \
    --collect-all PySide6 \
    --hidden-import rscwordforge.gui.main \
    --hidden-import rscwordforge.cli.main \
    --hidden-import rscwordforge.core.generator \
    --hidden-import rscwordforge.core.pattern \
    --hidden-import rscwordforge.core.charsets \
    "$PROJECT_DIR/rsc_wordforge_runtime.py"

if [ ! -x "$PYI_DIST/rsc-wordforge/rsc-wordforge" ]; then
    echo "ERROR: no se generó la aplicación onedir."
    exit 1
fi

echo "      OK: aplicación generada"


# ---------------------------------------------------------
# 5. COPIAR A PAQUETE
# ---------------------------------------------------------

echo "[5/10] Copiando aplicación..."

cp -a \
    "$PYI_DIST/rsc-wordforge/." \
    "$BUILD_ROOT/opt/rsc-wordforge/app/"

chmod 755 \
    "$BUILD_ROOT/opt/rsc-wordforge/app/rsc-wordforge"


# ---------------------------------------------------------
# 6. LAUNCHER
# ---------------------------------------------------------

echo "[6/10] Creando launcher..."

cat > "$BUILD_ROOT/usr/bin/rsc-wordforge" <<'LAUNCHER'
#!/bin/sh

APP="/opt/rsc-wordforge/app/rsc-wordforge"

if [ ! -x "$APP" ]; then
    echo "ERROR: RSC WordForge no está disponible."
    exit 1
fi

exec "$APP" "$@"
LAUNCHER

chmod 755 \
    "$BUILD_ROOT/usr/bin/rsc-wordforge"


# ---------------------------------------------------------
# 7. CONTROL DEBIAN
# ---------------------------------------------------------

echo "[7/10] Creando metadata Debian..."

cat > "$BUILD_ROOT/DEBIAN/control" <<EOFCONTROL
Package: rsc-wordforge
Version: $VERSION
Section: utils
Priority: optional
Architecture: $ARCH
Maintainer: Eddy Infante M
Description: RSC WordForge - Advanced Wordlist Generator
 Educational wordlist generation toolkit with combinations,
 patterns, size estimation, graphical interface and CLI.
EOFCONTROL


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

echo
echo "===== COMPROBACIÓN DE DEPENDENCIA DEL PYTHON DEL SISTEMA ====="

if grep -Rqs '/usr/bin/python3' \
    "$BUILD_ROOT/usr/bin" \
    "$BUILD_ROOT/opt/rsc-wordforge/app"
then
    echo "ALERTA: se encontró una referencia a /usr/bin/python3"
else
    echo "OK: el launcher no depende de /usr/bin/python3"
fi

SHA256="$(sha256sum "$DEB_FILE" | awk '{print $1}')"
SIZE="$(du -h "$DEB_FILE" | awk '{print $1}')"

rm -rf "$TMP_DPKG"

echo
echo "===== PAQUETE ====="
ls -lh "$DEB_FILE"

echo
echo "===== SHA256 ====="
echo "$SHA256  $DEB_FILE"

echo
echo "========================================================="
echo " BUILD PORTABLE COMPLETADO"
echo "========================================================="
echo
echo "$DEB_FILE"
echo

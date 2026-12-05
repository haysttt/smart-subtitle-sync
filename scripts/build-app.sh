#!/bin/bash
# Construit « Smart Subtitle Sync.app », autonome : Python, moteur et FFmpeg embarqués.
# Prérequis : un Mac Apple Silicon avec les outils de développement Apple
# (xcode-select --install). Tout le reste est téléchargé automatiquement.
set -euo pipefail
cd "$(dirname "$0")/.."

VERSION=$(cat VERSION)
NAME="Smart Subtitle Sync"
BUILD="build"
APP="$BUILD/$NAME.app"
CACHE="$BUILD/cache"
RES="$APP/Contents/Resources"

echo "▸ Smart Subtitle Sync $VERSION"
rm -rf "$APP" && mkdir -p "$APP/Contents/MacOS" "$RES" "$CACHE" dist

echo "▸ Compilation de l'app (Swift)"
swiftc -O -parse-as-library -target arm64-apple-macos13.0 \
  -sdk "$(xcrun --show-sdk-path)" app/Sources/*.swift \
  -o "$APP/Contents/MacOS/SmartSubtitleSync"
sed "s/__VERSION__/$VERSION/g" app/Info.plist > "$APP/Contents/Info.plist"
iconutil -c icns app/Icon/AppIcon.iconset -o "$RES/AppIcon.icns"

echo "▸ Moteur"
rsync -a --exclude ".venv" --exclude "__pycache__" --exclude "tests" engine/ "$RES/engine/"

echo "▸ Python embarqué (python-build-standalone)"
if [ ! -f "$CACHE/python.tar.gz" ]; then
  URL=$(curl -fsSL https://api.github.com/repos/astral-sh/python-build-standalone/releases/latest | /usr/bin/python3 -c '
import json, re, sys
for a in json.load(sys.stdin)["assets"]:
    if re.fullmatch(r"cpython-3\.12\.\d+\+\d+-aarch64-apple-darwin-install_only_stripped\.tar\.gz", a["name"]):
        print(a["browser_download_url"]); break')
  [ -n "$URL" ] || { echo "Python introuvable dans la dernière version de python-build-standalone"; exit 1; }
  curl -fL --progress-bar "$URL" -o "$CACHE/python.tar.gz"
fi
tar -xzf "$CACHE/python.tar.gz" -C "$RES"   # crée Resources/python/
"$RES/python/bin/python3" -m pip install -q --no-compile --disable-pip-version-check -r engine/requirements.txt
find "$RES/python" -type d \( -name "__pycache__" -o -name "test" -o -name "tests" -o -name "idlelib" -o -name "tkinter" \) -prune -exec rm -rf {} +

echo "▸ FFmpeg et FFprobe (builds statiques Apple Silicon de Martin Riedl)"
mkdir -p "$RES/bin"
for tool in ffmpeg ffprobe; do
  if [ ! -f "$CACHE/$tool.zip" ]; then
    curl -fL --progress-bar "https://ffmpeg.martin-riedl.de/redirect/latest/macos/arm64/release/$tool.zip" -o "$CACHE/$tool.zip"
  fi
  unzip -oq "$CACHE/$tool.zip" -d "$RES/bin"
  chmod +x "$RES/bin/$tool"
done

echo "▸ Signature locale (ad hoc)"
find "$RES" -type f \( -perm -u+x -o -name "*.so" -o -name "*.dylib" \) -print0 \
  | xargs -0 codesign --force --sign - 2>/dev/null || true
codesign --force --sign - "$APP"

echo "▸ Archive"
ZIP="dist/Smart-Subtitle-Sync-$VERSION-macOS-AppleSilicon.zip"
rm -f "$ZIP"
ditto -c -k --keepParent "$APP" "$ZIP"
echo "✅ $APP"
echo "✅ $ZIP ($(du -h "$ZIP" | cut -f1))"

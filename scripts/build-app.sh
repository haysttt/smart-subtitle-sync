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

echo "▸ Image disque (.dmg) avec la fenêtre « glisse dans Applications »"
VOL="$NAME"
DMG="dist/Smart-Subtitle-Sync-$VERSION-macOS.dmg"
STAGE="$BUILD/dmg"
RW="$BUILD/rw.dmg"
rm -rf "$STAGE" "$RW" "$DMG"
mkdir -p "$STAGE/.background"
cp -R "$APP" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
tiffutil -cathidpicheck app/DMG/background.png app/DMG/background@2x.png -out "$STAGE/.background/background.tiff" >/dev/null
hdiutil detach "/Volumes/$VOL" -force >/dev/null 2>&1 || true
hdiutil create -quiet -volname "$VOL" -srcfolder "$STAGE" -fs HFS+ -format UDRW -ov "$RW"
MNT=$(hdiutil attach -readwrite -noverify -noautoopen "$RW" | grep -o '/Volumes/.*' | head -1)
# Mise en page de la fenêtre par le Finder (macOS peut demander l'autorisation une fois).
osascript <<OSA || echo "  (mise en page ignorée : autorise le Terminal à contrôler le Finder pour l'avoir)"
tell application "Finder"
  tell disk "$VOL"
    open
    set current view of container window to icon view
    set toolbar visible of container window to false
    set statusbar visible of container window to false
    set the bounds of container window to {200, 120, 840, 548}
    set opts to the icon view options of container window
    set arrangement of opts to not arranged
    set icon size of opts to 128
    set text size of opts to 12
    set background picture of opts to file ".background:background.tiff"
    set position of item "$NAME.app" of container window to {170, 185}
    set position of item "Applications" of container window to {470, 185}
    close
    open
    update without registering applications
    delay 1
    close
  end tell
end tell
OSA
sync
hdiutil detach "$MNT" -quiet || hdiutil detach "$MNT" -force -quiet
hdiutil convert "$RW" -quiet -format UDZO -imagekey zlib-level=9 -o "$DMG"
rm -f "$RW"
echo "✅ $APP"
echo "✅ $DMG ($(du -h "$DMG" | cut -f1))"

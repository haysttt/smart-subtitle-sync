#!/bin/bash
# Compile l'app Mac sur ce Mac, puis la publie dans une Release GitHub.
# La publication déclenche la compilation Windows sur GitHub, ajoutée à la même Release.
cd "$(dirname "$0")"
clear
REPO="haysttt/smart-subtitle-sync"
VERSION=$(cat VERSION)
TAG="v$VERSION"
ZIP="dist/Smart-Subtitle-Sync-$VERSION-macOS.dmg"

pause() { echo; read -n 1 -s -r -p "Appuie sur une touche pour fermer."; }

GH=$(command -v gh || echo /opt/homebrew/bin/gh)
if [ ! -x "$GH" ]; then
  echo "Il faut l'outil GitHub en ligne de commande : brew install gh, puis gh auth login"; pause; exit 1
fi
if ! "$GH" auth status >/dev/null 2>&1; then
  echo "Connecte-toi d'abord à GitHub : gh auth login"; pause; exit 1
fi

echo "=== Publication de Smart Subtitle Sync $VERSION ==="
scripts/build-app.sh || { echo "❌ Compilation échouée. Envoie une capture de cette fenêtre."; pause; exit 1; }

echo
if "$GH" release view "$TAG" --repo "$REPO" >/dev/null 2>&1; then
  echo "▸ La Release $TAG existe : remplacement de l'app Mac"
  "$GH" release upload "$TAG" "$ZIP" --repo "$REPO" --clobber || { pause; exit 1; }
else
  echo "▸ Création de la Release $TAG"
  "$GH" release create "$TAG" "$ZIP" --repo "$REPO" --target main \
    --title "Smart Subtitle Sync $VERSION" \
    --notes "**macOS** (Apple Silicon): open the .dmg and drag the app to Applications.
**Windows** 10/11: run the Setup.exe (it appears a few minutes after the release, built by GitHub).

Step-by-step install: [README](https://github.com/$REPO#install-on-macos) · [Français](https://github.com/$REPO/blob/main/README.fr.md)" \
    || { pause; exit 1; }
fi
echo
echo "✅ Publié : https://github.com/$REPO/releases/tag/$TAG"
echo "   La version Windows est en cours de compilation sur GitHub (5 à 10 minutes)."
open "https://github.com/$REPO/releases/tag/$TAG"
pause

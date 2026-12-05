#!/bin/bash
# Builds the Mac app on this Mac, then publishes it in a GitHub Release.
# Publishing triggers the Windows build on GitHub, which is added to the same Release.
cd "$(dirname "$0")"
clear
REPO="haysttt/smart-subtitle-sync"
VERSION=$(cat VERSION)
TAG="v$VERSION"
ZIP="dist/Smart-Subtitle-Sync-$VERSION-macOS.dmg"

pause() { echo; read -n 1 -s -r -p "Press any key to close."; }

GH=$(command -v gh || echo /opt/homebrew/bin/gh)
if [ ! -x "$GH" ]; then
  echo "The GitHub CLI is needed: brew install gh, then gh auth login"; pause; exit 1
fi
if ! "$GH" auth status >/dev/null 2>&1; then
  echo "Sign in to GitHub first: gh auth login"; pause; exit 1
fi

echo "=== Publishing Smart Subtitle Sync $VERSION ==="
scripts/build-app.sh || { echo "❌ Build failed. See the messages above."; pause; exit 1; }

echo
if "$GH" release view "$TAG" --repo "$REPO" >/dev/null 2>&1; then
  echo "▸ Release $TAG exists: replacing the Mac app"
  "$GH" release upload "$TAG" "$ZIP" --repo "$REPO" --clobber || { pause; exit 1; }
else
  echo "▸ Creating Release $TAG"
  "$GH" release create "$TAG" "$ZIP" --repo "$REPO" --target main \
    --title "Smart Subtitle Sync $VERSION" \
    --notes "**macOS** (Apple Silicon): open the .dmg and drag the app to Applications.
**Windows** 10/11: run the Setup.exe (it appears a few minutes after the release, built by GitHub).

Step-by-step install: [README](https://github.com/$REPO#install-on-macos)" \
    || { pause; exit 1; }
fi
echo
echo "✅ Published: https://github.com/$REPO/releases/tag/$TAG"
echo "   The Windows version is being built on GitHub (5 to 10 minutes)."
open "https://github.com/$REPO/releases/tag/$TAG"
pause

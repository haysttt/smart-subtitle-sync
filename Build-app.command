#!/bin/bash
# Builds Smart Subtitle Sync on this Mac (no publishing). Double-click, or right-click › Open.
cd "$(dirname "$0")"
clear
if ! xcrun --find swiftc >/dev/null 2>&1; then
  echo "The Apple command-line tools are needed: xcode-select --install"
  read -n 1 -s -r -p "Press any key to close."; exit 1
fi
if scripts/build-app.sh; then
  echo
  echo "Opening the disk image: drag Smart Subtitle Sync to Applications."
  open dist/*.dmg
else
  echo; echo "❌ Build failed. See the messages above."
fi
read -n 1 -s -r -p "Press any key to close."

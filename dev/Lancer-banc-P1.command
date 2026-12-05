#!/bin/bash
# Smart Subtitle Sync — banc d'essai P1. Double-clique (ou clic droit > Ouvrir).
# Prérequis : un épisode en cours de lecture dans Stremio.
cd "$(dirname "$0")/.."
clear
echo "=== Smart Subtitle Sync — banc d'essai P1 ==="
echo

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 introuvable. Lance : xcode-select --install"; read -n 1 -s; exit 1
fi
if ! command -v ffmpeg >/dev/null 2>&1 && [ ! -x /opt/homebrew/bin/ffmpeg ]; then
  echo "FFmpeg introuvable. Lance : brew install ffmpeg"; read -n 1 -s; exit 1
fi

if [ ! -d engine/.venv ]; then
  echo "Première fois : installation des composants (1 minute environ)…"
  python3 -m venv engine/.venv || { read -n 1 -s; exit 1; }
fi
engine/.venv/bin/pip install -q --disable-pip-version-check -r engine/requirements.txt || { read -n 1 -s; exit 1; }

echo
cd engine
.venv/bin/python -m smartsync bench --stremio
mv -f rapport-p1.txt ../rapport-p1.txt 2>/dev/null
echo
echo "Terminé. Envoie le fichier rapport-p1.txt (dans le dossier smart-subtitle-sync)."
read -n 1 -s -r -p "Appuie sur une touche pour fermer."

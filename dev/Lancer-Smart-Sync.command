#!/bin/bash
# Smart Subtitle Sync — lance l'add-on Smart Sync pour Stremio.
# Laisse cette fenêtre ouverte pendant que tu regardes.
cd "$(dirname "$0")/.."
clear
echo "=== Smart Sync — sous-titres recalés automatiquement ==="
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

# Arrête un éventuel ancien serveur (test P0) qui occuperait le port.
lsof -ti tcp:47810 | xargs kill 2>/dev/null

printf "http://127.0.0.1:47810/manifest.json" | pbcopy
echo
echo "Première utilisation seulement : l'adresse de l'add-on est dans ton presse-papiers."
echo "Stremio > Extensions > barre de recherche > Cmd+V > Installer."
echo "Ensuite, lance un épisode et choisis la piste « Smart Sync » dans les sous-titres."
echo
cd engine
.venv/bin/python -m smartsync serve

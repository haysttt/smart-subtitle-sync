#!/bin/bash
# Smart Subtitle Sync — lance le test P0. Double-clique sur ce fichier.
cd "$(dirname "$0")"
clear
echo "=== Smart Subtitle Sync — test P0 ==="
echo

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 est introuvable. Installe les outils de développement Apple :"
  echo "    xcode-select --install"
  read -n 1 -s -r -p "Appuie sur une touche pour fermer."
  exit 1
fi

if ! command -v ffmpeg >/dev/null 2>&1 && [ ! -x /opt/homebrew/bin/ffmpeg ]; then
  if command -v brew >/dev/null 2>&1 || [ -x /opt/homebrew/bin/brew ]; then
    echo "FFmpeg manque : installation avec Homebrew (quelques minutes, une seule fois)…"
    "$(command -v brew || echo /opt/homebrew/bin/brew)" install ffmpeg
  else
    echo "FFmpeg manque et Homebrew n'est pas installé : le test audio sera sauté."
    echo "Le reste du test fonctionne quand même."
  fi
  echo
fi

echo "1. Stremio va s'ouvrir et proposer d'installer l'add-on « Smart Sync (test P0) »."
echo "   Si rien ne s'ouvre, colle cette adresse dans la recherche d'add-ons de Stremio :"
echo "   http://127.0.0.1:47810/manifest.json"
echo "2. Lance n'importe quel film (torrent), attends 1 minute."
echo "3. Ouvre le menu des sous-titres et essaie les pistes « Smart Sync »."
echo "4. Laisse cette fenêtre ouverte. Le rapport s'écrit dans rapport-p0.txt."
echo

( sleep 2; open "stremio://127.0.0.1:47810/manifest.json" ) &
python3 server.py

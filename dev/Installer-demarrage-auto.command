#!/bin/bash
# Smart Subtitle Sync — installe le démarrage automatique avec Stremio.
# À lancer une seule fois (et à relancer après chaque mise à jour du dossier).
cd "$(dirname "$0")/.."
clear
echo "=== Smart Sync — démarrage automatique avec Stremio ==="
echo

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 introuvable. Lance : xcode-select --install"; read -n 1 -s; exit 1
fi
if ! command -v ffmpeg >/dev/null 2>&1 && [ ! -x /opt/homebrew/bin/ffmpeg ]; then
  echo "FFmpeg introuvable. Lance : brew install ffmpeg"; read -n 1 -s; exit 1
fi

DATA="$HOME/Library/Application Support/SmartSubtitleSync"
APP="$DATA/app"
LABEL="community.smartsubtitlesync"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

# 1. Copie du moteur dans un endroit fixe (tu pourras supprimer ce dossier-ci).
echo "Copie du moteur…"
mkdir -p "$APP"
rsync -a --delete --exclude ".venv" --exclude "__pycache__" engine/ "$APP/"
if [ ! -d "$APP/.venv" ]; then
  echo "Installation des composants (1 minute environ, une seule fois)…"
  python3 -m venv "$APP/.venv" || { read -n 1 -s; exit 1; }
fi
"$APP/.venv/bin/pip" install -q --disable-pip-version-check -r "$APP/requirements.txt" || { read -n 1 -s; exit 1; }

# 2. Arrêt d'une version précédente et de tout serveur lancé à la main.
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null
lsof -ti tcp:47810 | xargs kill 2>/dev/null

# 3. Tâche de fond macOS : surveille Stremio dès l'ouverture de session.
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$PLIST" <<PLISTEOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$APP/.venv/bin/python</string>
    <string>-m</string>
    <string>smartsync</string>
    <string>watch</string>
  </array>
  <key>WorkingDirectory</key><string>$APP</string>
  <key>EnvironmentVariables</key>
  <dict><key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string></dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ProcessType</key><string>Background</string>
  <key>StandardErrorPath</key><string>$DATA/erreurs.txt</string>
</dict>
</plist>
PLISTEOF
launchctl bootstrap "gui/$(id -u)" "$PLIST" || { echo "Échec de l'activation."; read -n 1 -s; exit 1; }

printf "http://127.0.0.1:47810/manifest.json" | pbcopy
echo
echo "✅ C'est installé. Smart Sync démarre maintenant tout seul quand tu ouvres Stremio,"
echo "   et s'arrête quand tu le fermes. Plus besoin de cette fenêtre ni de Lancer-Smart-Sync."
echo
echo "macOS peut afficher « Élément d'arrière-plan ajouté » : c'est normal (Python)."
echo "Pour tout retirer : Desinstaller-demarrage-auto.command"
echo
read -n 1 -s -r -p "Appuie sur une touche pour fermer."

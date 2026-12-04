#!/bin/bash
# Smart Subtitle Sync — retire le démarrage automatique.
LABEL="community.smartsubtitlesync"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null
rm -f "$HOME/Library/LaunchAgents/$LABEL.plist"
lsof -ti tcp:47810 | xargs kill 2>/dev/null
echo "Démarrage automatique retiré. Tes réglages et ton historique restent dans :"
echo "  ~/Library/Application Support/SmartSubtitleSync"
read -n 1 -s -r -p "Appuie sur une touche pour fermer."

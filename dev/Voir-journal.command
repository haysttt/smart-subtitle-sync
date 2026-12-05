#!/bin/bash
# Ouvre le journal de Smart Sync (ce qui s'est passé pour chaque épisode).
J="$HOME/Library/Application Support/SmartSubtitleSync/journal.txt"
if [ -f "$J" ]; then open -e "$J"; else echo "Pas encore de journal : Smart Sync n'a reçu aucune demande."; read -n 1 -s; fi

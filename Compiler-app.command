#!/bin/bash
# Construit l'app Smart Subtitle Sync sur ton Mac. Double-clic (ou clic droit > Ouvrir).
cd "$(dirname "$0")"
clear
if ! xcrun --find swiftc >/dev/null 2>&1; then
  echo "Il faut les outils de développement Apple : xcode-select --install"
  read -n 1 -s -r -p "Appuie sur une touche pour fermer."; exit 1
fi
if scripts/build-app.sh; then
  echo
  echo "Ouverture de l'image disque : glisse « Smart Subtitle Sync » dans Applications."
  open dist/*.dmg
else
  echo; echo "❌ La compilation a échoué. Envoie une capture de cette fenêtre."
fi
read -n 1 -s -r -p "Appuie sur une touche pour fermer."

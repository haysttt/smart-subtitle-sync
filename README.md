# Smart Subtitle Sync

App macOS qui recale automatiquement les sous-titres dans Stremio, sans changer de lecteur.

Documents de conception :
- Étude de faisabilité : https://claude.ai/artifact/VfQAFfPYngpJWTA8sfYDiZ
- Architecture (étape 2) : https://claude.ai/artifact/28LsMsSrGgvvj2T2fZ1vuu

## État

| Jalon | Contenu | État |
|---|---|---|
| P0 | Test de validation dans Stremio (`p0-test/`) | ✅ Validé le 04/12 |
| P1 | Moteur de synchro (`engine/`) : cas A et B corrigés, cas C reconnu | ✅ Validé le 05/12 (From S01E01) |
| P2 | Add-on Stremio « Smart Sync » | À tester sur ton Mac |

## Installation recommandée : démarrage automatique avec Stremio

Clic droit sur `Installer-demarrage-auto.command` > Ouvrir, une seule fois.
Smart Sync démarre alors en arrière-plan quand Stremio s'ouvre et s'arrête quand il se ferme.
Pour l'enlever : `Desinstaller-demarrage-auto.command`. Après une mise à jour du dépôt, relance l'installation.

## Utiliser Smart Sync à la main (jalon P2)

1. Clic droit sur `Lancer-Smart-Sync.command` > Ouvrir, et laisse la fenêtre ouverte.
2. Première fois : Stremio > Extensions > colle `http://127.0.0.1:47810/manifest.json` > Installer.
3. Lance un épisode, attends quelques secondes, puis choisis la piste « Français — Smart Sync ».

Réglages (langues, etc.) : `~/Library/Application Support/SmartSubtitleSync/settings.json`.
Journal et historique : même dossier.

## Lancer le banc d'essai P1

1. Dans Stremio, lance un épisode qui a des sous-titres intégrés (idéalement un épisode déjà regardé, il est en cache).
2. Clic droit sur `Lancer-banc-P1.command` > Ouvrir.
3. Envoie le fichier `rapport-p1.txt` qui apparaît dans ce dossier.

Le banc prend la piste de sous-titres intégrée comme vérité, fabrique les défauts A, B, A+B et C, et mesure l'écart après correction.

## Lancer le test P0

1. Ouvre Stremio.
2. Double-clique sur `p0-test/Lancer-le-test-P0.command`.
3. Suis les instructions de la fenêtre, lance un film, essaie les pistes « Smart Sync ».
4. Envoie le fichier `p0-test/rapport-p0.txt`.

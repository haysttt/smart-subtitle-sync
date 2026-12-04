# Smart Subtitle Sync

App macOS qui recale automatiquement les sous-titres dans Stremio, sans changer de lecteur.

Documents de conception :
- Étude de faisabilité : https://claude.ai/artifact/VfQAFfPYngpJWTA8sfYDiZ
- Architecture (étape 2) : https://claude.ai/artifact/28LsMsSrGgvvj2T2fZ1vuu

## État

| Jalon | Contenu | État |
|---|---|---|
| P0 | Test de validation dans Stremio (`p0-test/`) | Prêt à lancer |
| P1 | Moteur de synchro sur fichiers de test | À faire |
| P2 | Branchement du moteur à Stremio | À faire |

## Lancer le test P0

1. Ouvre Stremio.
2. Double-clique sur `p0-test/Lancer-le-test-P0.command`.
3. Suis les instructions de la fenêtre, lance un film, essaie les pistes « Smart Sync ».
4. Envoie le fichier `p0-test/rapport-p0.txt`.

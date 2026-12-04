# Smart Subtitle Sync

App macOS qui recale automatiquement les sous-titres dans Stremio, sans changer de lecteur.

Documents de conception :
- Étude de faisabilité : https://claude.ai/artifact/VfQAFfPYngpJWTA8sfYDiZ
- Architecture (étape 2) : https://claude.ai/artifact/28LsMsSrGgvvj2T2fZ1vuu

## État

| Jalon | Contenu | État |
|---|---|---|
| P0 | Test de validation dans Stremio (`p0-test/`) | ✅ Validé le 04/12 |
| P1 | Moteur de synchro (`engine/`) : cas A et B corrigés, cas C reconnu | À tester sur ton Mac |
| P2 | Branchement du moteur à Stremio | À faire |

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

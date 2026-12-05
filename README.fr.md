<p align="center">
  <img src="docs/icon.png" width="128" alt="Icône de Smart Subtitle Sync">
</p>

<h1 align="center">Smart Subtitle Sync</h1>

<p align="center">
  <b>Des sous-titres vraiment synchronisés, automatiquement, dans Stremio sur Mac et Windows.</b><br>
  Fini les 10 minutes à jouer avec le réglage de délai.
</p>

<p align="center"><a href="README.md">🇬🇧 English version</a></p>

---

## Ce que ça fait

Tu lances un épisode dans Stremio. Smart Subtitle Sync écoute quelques courts passages, repère les moments où l'on parle et recale les sous-titres dessus. Une piste **Smart Sync** prête à l'emploi apparaît dans le menu des sous-titres, en général en quelques secondes.

| Problème | Exemple | Corrigé ? |
|---|---|---|
| **Décalage constant** | Chaque réplique arrive 3 s trop tard | ✅ |
| **Dérive progressive** | Calé au début, une minute d'écart à la fin (version 25 i/s contre 23,976 i/s) | ✅ |
| **Les deux** | Décalage + dérive | ✅ |
| **Mauvaise version** | Sous-titre fait pour un montage avec des scènes en plus ou en moins | ⚠️ Détecté, pas encore corrigé |

Tout tourne **sur ton ordinateur**. Pas de compte, pas de clé, rien n'est envoyé.

**Langues.** L'app est en anglais, français, espagnol, allemand, italien et portugais : elle suit la langue de ton système, et tu peux la changer dans le menu. Les sous-titres peuvent être récupérés dans 12 langues ; par défaut, celle de ton système.

## Installation sur Mac

Il faut macOS 13 ou plus récent sur une puce Apple (M1 ou plus récente), et Stremio pour ordinateur.

1. **Télécharge** `Smart-Subtitle-Sync-…-macOS.dmg` dans la page [Releases](../../releases) et ouvre-le.
2. **Glisse** *Smart Subtitle Sync* sur le dossier **Applications** dans la fenêtre qui s'ouvre.
3. **Premier lancement.** L'app est gratuite et open source, mais pas certifiée par Apple. macOS te prévient donc la première fois :
   - clic droit sur l'app dans Applications › **Ouvrir** › **Ouvrir** ;
   - si macOS refuse : **Réglages Système › Confidentialité et sécurité**, tout en bas › **Ouvrir quand même** ;
   - si ça bloque encore, tape une fois dans le Terminal :
     ```bash
     xattr -dr com.apple.quarantine "/Applications/Smart Subtitle Sync.app"
     ```
4. Une **icône de bulle** apparaît dans la barre des menus. Clique dessus, puis sur **« Première fois ? Installer l'add-on »** : l'adresse est copiée.
5. Dans **Stremio › Extensions**, colle l'adresse (`http://127.0.0.1:47810/manifest.json`) dans la barre de recherche et clique sur **Installer**.
6. Conseillé : dans le menu, active **Ouvrir à la connexion**.

C'est tout. Smart Sync démarre maintenant tout seul quand Stremio s'ouvre, et s'arrête quand tu le quittes.

## Installation sur Windows

Il faut Windows 10 ou 11 (64 bits) et Stremio pour ordinateur.

1. **Télécharge** `Smart-Subtitle-Sync-…-Windows-Setup.exe` dans la page [Releases](../../releases) et lance-le.
2. L'installateur n'est pas signé : si Windows SmartScreen te prévient, clique sur **Informations complémentaires › Exécuter quand même**. (Certains antivirus signalent aussi par erreur les apps empaquetées avec PyInstaller.)
3. Suis l'installation en laissant cochée **« Démarrer avec Windows »**. Pas besoin de droits administrateur.
4. L'icône apparaît dans la **zone de notification**, en bas à droite (parfois cachée sous la flèche `^`). Clic droit dessus › **Copier l'adresse de l'add-on**.
5. Dans **Stremio › Extensions**, colle l'adresse avec Ctrl+V et clique sur **Installer**.

Son menu (clic droit sur l'icône) affiche l'épisode en cours et le résultat, le réglage fin ±100 ms, la relance, la langue et le dossier du journal. Elle se désinstalle comme n'importe quelle app, depuis les Paramètres de Windows.

## Utilisation

- Lance un épisode et choisis **Smart Sync** dans le menu des sous-titres.
- **Pour qu'elle soit choisie toute seule :** désinstalle l'add-on **OpenSubtitles v3** dans Stremio. Smart Sync récupère déjà les mêmes sous-titres et passe alors en premier dans ta langue. Tu peux réinstaller OpenSubtitles quand tu veux.
- La fenêtre de la barre des menus affiche le résultat (par exemple *Décalage corrigé, décalé de +2,40 s, confiance 100 %*), un aperçu, un **réglage fin** (par pas de 100 ms), **Relancer la synchro**, la **langue des sous-titres et de l'interface** et l'**historique**.

Après un réglage fin, re-sélectionne la piste Smart Sync dans Stremio pour l'appliquer.

## En cas de souci

| Ce que tu vois | Que faire |
|---|---|
| Pas de piste Smart Sync | Vérifie que l'icône de la barre des menus est pleine (moteur actif), puis relance l'épisode. |
| La piste affiche « Smart Sync a redémarré » | Relance l'épisode. |
| « Non recalé » | Aucun sous-titre ne correspond à ta version. Le sous-titre d'origine est affiché. |
| Autre chose | Menu › **Journal** ouvre le dossier des journaux. Ouvre une [issue](../../issues) avec `log.txt`. |

Le fonctionnement détaillé, les mesures et la compilation sont dans la [version anglaise](README.md).

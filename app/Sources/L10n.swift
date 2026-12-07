import Foundation

/// Interface translations. English is the default; the system language is used
/// when it is supported, unless the user picks one in the menu.
enum L10n {
    static let supported = ["en", "fr", "es", "de", "it", "pt"]
    static let names: [(code: String, name: String)] = [
        ("en", "English"), ("fr", "Français"), ("es", "Español"),
        ("de", "Deutsch"), ("it", "Italiano"), ("pt", "Português"),
    ]

    /// "" = follow the system.
    static var override: String { UserDefaults.standard.string(forKey: "uiLanguage") ?? "" }

    static var lang: String {
        if supported.contains(override) { return override }
        for preferred in Locale.preferredLanguages {
            let code = String(preferred.prefix(2)).lowercased()
            if supported.contains(code) { return code }
        }
        return "en"
    }

    static let table: [String: [String: String]] = [
        "Starting…": ["fr": "Démarrage…", "es": "Iniciando…", "de": "Wird gestartet…", "it": "Avvio…", "pt": "A iniciar…"],
        "Idle · Stremio closed": ["fr": "En veille · Stremio fermé", "es": "En espera · Stremio cerrado", "de": "Inaktiv · Stremio geschlossen", "it": "In attesa · Stremio chiuso", "pt": "Em espera · Stremio fechado"],
        "Active · Stremio open": ["fr": "Actif · Stremio ouvert", "es": "Activo · Stremio abierto", "de": "Aktiv · Stremio geöffnet", "it": "Attivo · Stremio aperto", "pt": "Ativo · Stremio aberto"],
        "Active · Stremio's server unreachable": ["fr": "Actif · serveur de Stremio injoignable", "es": "Activo · servidor de Stremio inaccesible", "de": "Aktiv · Stremio-Server nicht erreichbar", "it": "Attivo · server di Stremio non raggiungibile", "pt": "Ativo · servidor do Stremio inacessível"],
        "Smart Sync is active": ["fr": "Smart Sync est actif", "es": "Smart Sync está activo", "de": "Smart Sync ist aktiv", "it": "Smart Sync è attivo", "pt": "O Smart Sync está ativo"],
        "Smart Sync is idle": ["fr": "Smart Sync est en veille", "es": "Smart Sync está en espera", "de": "Smart Sync ist inaktiv", "it": "Smart Sync è in attesa", "pt": "O Smart Sync está em espera"],
        "Open Stremio: Smart Sync starts by itself and stops when you quit it.": ["fr": "Ouvre Stremio : Smart Sync démarre tout seul et s'arrête quand tu le quittes.", "es": "Abre Stremio: Smart Sync se inicia solo y se detiene al cerrarlo.", "de": "Öffne Stremio: Smart Sync startet von selbst und stoppt, wenn du es beendest.", "it": "Apri Stremio: Smart Sync si avvia da solo e si ferma quando lo chiudi.", "pt": "Abre o Stremio: o Smart Sync arranca sozinho e para quando o fechas."],
        "Open Stremio": ["fr": "Ouvrir Stremio", "es": "Abrir Stremio", "de": "Stremio öffnen", "it": "Apri Stremio", "pt": "Abrir o Stremio"],
        "Start an episode in Stremio": ["fr": "Lance un épisode dans Stremio", "es": "Inicia un episodio en Stremio", "de": "Starte eine Episode in Stremio", "it": "Avvia un episodio in Stremio", "pt": "Inicia um episódio no Stremio"],
        "Then pick the “Smart Sync” track in the subtitles.": ["fr": "Choisis ensuite la piste « Smart Sync » dans les sous-titres.", "es": "Luego elige la pista «Smart Sync» en los subtítulos.", "de": "Wähle dann die Spur „Smart Sync“ bei den Untertiteln.", "it": "Poi scegli la traccia «Smart Sync» nei sottotitoli.", "pt": "Depois escolhe a faixa «Smart Sync» nas legendas."],
        "First time? Install the add-on": ["fr": "Première fois ? Installer l'add-on", "es": "¿Primera vez? Instala el add-on", "de": "Zum ersten Mal? Add-on installieren", "it": "Prima volta? Installa l'add-on", "pt": "Primeira vez? Instala o add-on"],
        "Already in sync": ["fr": "Déjà synchronisé", "es": "Ya sincronizado", "de": "Bereits synchron", "it": "Già sincronizzato", "pt": "Já sincronizado"],
        "Offset fixed": ["fr": "Décalage corrigé", "es": "Desfase corregido", "de": "Versatz korrigiert", "it": "Sfasamento corretto", "pt": "Desfasamento corrigido"],
        "Frame rate fixed": ["fr": "Cadence corrigée", "es": "Velocidad corregida", "de": "Bildrate korrigiert", "it": "Frame rate corretto", "pt": "Taxa corrigida"],
        "Not re-timed": ["fr": "Non recalé", "es": "Sin resincronizar", "de": "Nicht synchronisiert", "it": "Non risincronizzato", "pt": "Sem ressincronizar"],
        "Confidence": ["fr": "Confiance", "es": "Confianza", "de": "Sicherheit", "it": "Affidabilità", "pt": "Confiança"],
        "Fine-tune": ["fr": "Réglage fin", "es": "Ajuste fino", "de": "Feinabstimmung", "it": "Regolazione fine", "pt": "Ajuste fino"],
        "Reset": ["fr": "Remettre à zéro", "es": "Restablecer", "de": "Zurücksetzen", "it": "Azzera", "pt": "Repor"],
        "Re-select the Smart Sync track in Stremio to apply.": ["fr": "Re-sélectionne la piste Smart Sync dans Stremio pour appliquer.", "es": "Vuelve a elegir la pista Smart Sync en Stremio para aplicarlo.", "de": "Wähle die Smart-Sync-Spur in Stremio erneut, um es anzuwenden.", "it": "Riseleziona la traccia Smart Sync in Stremio per applicare.", "pt": "Volta a escolher a faixa Smart Sync no Stremio para aplicar."],
        "Preview": ["fr": "Aperçu", "es": "Vista previa", "de": "Vorschau", "it": "Anteprima", "pt": "Pré-visualização"],
        "Re-sync": ["fr": "Relancer la synchro", "es": "Resincronizar", "de": "Neu synchronisieren", "it": "Risincronizza", "pt": "Ressincronizar"],
        "Subtitles": ["fr": "Sous-titres", "es": "Subtítulos", "de": "Untertitel", "it": "Sottotitoli", "pt": "Legendas"],
        "Interface": ["fr": "Interface", "es": "Interfaz", "de": "Oberfläche", "it": "Interfaccia", "pt": "Interface"],
        "System": ["fr": "Système", "es": "Sistema", "de": "System", "it": "Sistema", "pt": "Sistema"],
        "Only active while Stremio is open": ["fr": "Actif seulement quand Stremio est ouvert", "es": "Activo solo con Stremio abierto", "de": "Nur aktiv, wenn Stremio geöffnet ist", "it": "Attivo solo con Stremio aperto", "pt": "Ativo só com o Stremio aberto"],
        "History": ["fr": "Historique", "es": "Historial", "de": "Verlauf", "it": "Cronologia", "pt": "Histórico"],
        "No corrections yet.": ["fr": "Aucune correction pour l'instant.", "es": "Aún no hay correcciones.", "de": "Noch keine Korrekturen.", "it": "Ancora nessuna correzione.", "pt": "Ainda sem correções."],
        "already in sync": ["fr": "déjà calé", "es": "ya sincronizado", "de": "bereits synchron", "it": "già sincronizzato", "pt": "já sincronizado"],
        "frame rate": ["fr": "cadence", "es": "velocidad", "de": "Bildrate", "it": "frame rate", "pt": "taxa"],
        "Add-on address": ["fr": "Adresse de l'add-on", "es": "Dirección del add-on", "de": "Add-on-Adresse", "it": "Indirizzo dell'add-on", "pt": "Endereço do add-on"],
        "Log": ["fr": "Journal", "es": "Registro", "de": "Protokoll", "it": "Registro", "pt": "Registo"],
        "Quit": ["fr": "Quitter", "es": "Salir", "de": "Beenden", "it": "Esci", "pt": "Sair"],
        "Smart Subtitle Sync is running": ["fr": "Smart Subtitle Sync est lancé", "es": "Smart Subtitle Sync está en marcha", "de": "Smart Subtitle Sync läuft", "it": "Smart Subtitle Sync è in esecuzione", "pt": "O Smart Subtitle Sync está a correr"],
        "It lives in the menu bar, top right of the screen. If you can't see its icon, your menu bar may be full: on Macs with a notch, icons can hide behind it.": ["fr": "Elle se trouve dans la barre des menus, en haut à droite de l'écran. Si tu ne vois pas son icône, ta barre des menus est peut-être pleine : sur les Mac avec une encoche, des icônes peuvent se cacher derrière.", "es": "Está en la barra de menús, arriba a la derecha. Si no ves su icono, puede que la barra esté llena: en los Mac con notch, los iconos pueden quedar ocultos detrás.", "de": "Sie sitzt in der Menüleiste oben rechts. Wenn du das Symbol nicht siehst, ist die Menüleiste vielleicht voll: Bei Macs mit Notch können Symbole dahinter verschwinden.", "it": "Si trova nella barra dei menu, in alto a destra. Se non vedi la sua icona, la barra potrebbe essere piena: sui Mac con notch le icone possono nascondersi dietro.", "pt": "Está na barra de menus, no canto superior direito. Se não vês o ícone, a barra pode estar cheia: nos Mac com entalhe, os ícones podem esconder-se atrás dele."],
        "Install the add-on in Stremio (once)": ["fr": "Installe l'add-on dans Stremio (une seule fois)", "es": "Instala el add-on en Stremio (una sola vez)", "de": "Installiere das Add-on in Stremio (einmalig)", "it": "Installa l'add-on in Stremio (una sola volta)", "pt": "Instala o add-on no Stremio (só uma vez)"],
        "Copy the link and open Stremio": ["fr": "Copier le lien et ouvrir Stremio", "es": "Copiar el enlace y abrir Stremio", "de": "Link kopieren und Stremio öffnen", "it": "Copia il link e apri Stremio", "pt": "Copiar o link e abrir o Stremio"],
        "Start an episode and pick the Smart Sync subtitles.": ["fr": "Lance un épisode et choisis les sous-titres Smart Sync.", "es": "Inicia un episodio y elige los subtítulos Smart Sync.", "de": "Starte eine Episode und wähle die Smart-Sync-Untertitel.", "it": "Avvia un episodio e scegli i sottotitoli Smart Sync.", "pt": "Inicia um episódio e escolhe as legendas Smart Sync."],
        "In Stremio: Add-ons › Add add-on › paste the link (⌘V) › Install.": ["fr": "Dans Stremio : Extensions › Ajouter une extension › colle le lien (⌘V) › Installer.", "es": "En Stremio: Add-ons › Añadir add-on › pega el enlace (⌘V) › Instalar.", "de": "In Stremio: Add-ons › Add-on hinzufügen › Link einfügen (⌘V) › Installieren.", "it": "In Stremio: Add-on › Aggiungi add-on › incolla il link (⌘V) › Installa.", "pt": "No Stremio: Add-ons › Adicionar add-on › cola o link (⌘V) › Instalar."],
        "Link copied.": ["fr": "Lien copié.", "es": "Enlace copiado.", "de": "Link kopiert.", "it": "Link copiato.", "pt": "Link copiado."],
        "Start Smart Sync when my Mac starts": ["fr": "Lancer Smart Sync au démarrage du Mac", "es": "Abrir Smart Sync al encender el Mac", "de": "Smart Sync beim Start des Mac öffnen", "it": "Avvia Smart Sync all'accensione del Mac", "pt": "Abrir o Smart Sync ao ligar o Mac"],
        "It then waits in the background and turns on by itself whenever you open Stremio.": ["fr": "Il attend alors en arrière-plan et s'active tout seul dès que tu ouvres Stremio.", "es": "Espera en segundo plano y se activa solo cada vez que abres Stremio.", "de": "Es wartet dann im Hintergrund und schaltet sich ein, sobald du Stremio öffnest.", "it": "Resta in attesa in background e si attiva da solo quando apri Stremio.", "pt": "Fica à espera em segundo plano e ativa-se sozinho sempre que abres o Stremio."],
        "New version available": ["fr": "Nouvelle version disponible", "es": "Nueva versión disponible", "de": "Neue Version verfügbar", "it": "Nuova versione disponibile", "pt": "Nova versão disponível"],
        "Update": ["fr": "Mettre à jour", "es": "Actualizar", "de": "Aktualisieren", "it": "Aggiorna", "pt": "Atualizar"],
        "Downloading the update…": ["fr": "Téléchargement de la mise à jour…", "es": "Descargando la actualización…", "de": "Update wird geladen…", "it": "Download dell'aggiornamento…", "pt": "A transferir a atualização…"],
        "Installing, Smart Sync will reopen…": ["fr": "Installation, Smart Sync va se rouvrir…", "es": "Instalando, Smart Sync se volverá a abrir…", "de": "Wird installiert, Smart Sync startet neu…", "it": "Installazione, Smart Sync si riaprirà…", "pt": "A instalar, o Smart Sync vai reabrir…"],
        "Check for updates": ["fr": "Mises à jour", "es": "Buscar actualizaciones", "de": "Nach Updates suchen", "it": "Cerca aggiornamenti", "pt": "Procurar atualizações"],
        "Checking…": ["fr": "Vérification…", "es": "Comprobando…", "de": "Wird geprüft…", "it": "Verifica…", "pt": "A verificar…"],
        "Up to date": ["fr": "À jour", "es": "Actualizado", "de": "Aktuell", "it": "Aggiornato", "pt": "Atualizado"],
        "Update check failed": ["fr": "Vérification impossible", "es": "No se pudo comprobar", "de": "Prüfung fehlgeschlagen", "it": "Verifica non riuscita", "pt": "Não foi possível verificar"],
        "Hide sound descriptions": ["fr": "Masquer les descriptions de bruits", "es": "Ocultar descripciones de sonidos", "de": "Geräuschbeschreibungen ausblenden", "it": "Nascondi le descrizioni dei suoni", "pt": "Ocultar descrições de sons"],
        "Removes [dog barking], ♪ music ♪ and speaker names from hearing-impaired subtitles. Applies from the next episode.": ["fr": "Retire [chien qui aboie], ♪ musique ♪ et les noms des personnages des sous-titres pour malentendants. S'applique à partir du prochain épisode.", "es": "Quita [perro ladrando], ♪ música ♪ y los nombres de los personajes de los subtítulos para sordos. Se aplica desde el próximo episodio.", "de": "Entfernt [Hund bellt], ♪ Musik ♪ und Sprechernamen aus Untertiteln für Hörgeschädigte. Gilt ab der nächsten Episode.", "it": "Rimuove [cane che abbaia], ♪ musica ♪ e i nomi dei personaggi dai sottotitoli per non udenti. Vale dal prossimo episodio.", "pt": "Remove [cão a ladrar], ♪ música ♪ e os nomes das personagens das legendas para surdos. Aplica-se a partir do próximo episódio."],
        "Different release fixed": ["fr": "Autre version corrigée", "es": "Otra versión corregida", "de": "Andere Version korrigiert", "it": "Altra versione corretta", "pt": "Outra versão corrigida"],
        "different release": ["fr": "autre version", "es": "otra versión", "de": "andere Version", "it": "altra versione", "pt": "outra versão"],
        "Done": ["fr": "OK", "es": "Listo", "de": "Fertig", "it": "Fatto", "pt": "Concluído"],
    ]
}

/// Translated text for the current interface language (English if missing).
func L(_ key: String) -> String {
    L10n.table[key]?[L10n.lang] ?? key
}

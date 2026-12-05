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
        "Address copied. In Stremio: Add-ons › search bar › ⌘V › Install.": ["fr": "Adresse copiée. Dans Stremio : Extensions › barre de recherche › ⌘V › Installer.", "es": "Dirección copiada. En Stremio: Add-ons › barra de búsqueda › ⌘V › Instalar.", "de": "Adresse kopiert. In Stremio: Add-ons › Suchleiste › ⌘V › Installieren.", "it": "Indirizzo copiato. In Stremio: Add-on › barra di ricerca › ⌘V › Installa.", "pt": "Endereço copiado. No Stremio: Add-ons › barra de pesquisa › ⌘V › Instalar."],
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
        "Launch at login": ["fr": "Ouvrir à la connexion", "es": "Abrir al iniciar sesión", "de": "Bei Anmeldung öffnen", "it": "Apri all'accesso", "pt": "Abrir ao iniciar sessão"],
        "Only active while Stremio is open": ["fr": "Actif seulement quand Stremio est ouvert", "es": "Activo solo con Stremio abierto", "de": "Nur aktiv, wenn Stremio geöffnet ist", "it": "Attivo solo con Stremio aperto", "pt": "Ativo só com o Stremio aberto"],
        "History": ["fr": "Historique", "es": "Historial", "de": "Verlauf", "it": "Cronologia", "pt": "Histórico"],
        "No corrections yet.": ["fr": "Aucune correction pour l'instant.", "es": "Aún no hay correcciones.", "de": "Noch keine Korrekturen.", "it": "Ancora nessuna correzione.", "pt": "Ainda sem correções."],
        "already in sync": ["fr": "déjà calé", "es": "ya sincronizado", "de": "bereits synchron", "it": "già sincronizzato", "pt": "já sincronizado"],
        "frame rate": ["fr": "cadence", "es": "velocidad", "de": "Bildrate", "it": "frame rate", "pt": "taxa"],
        "Add-on address": ["fr": "Adresse de l'add-on", "es": "Dirección del add-on", "de": "Add-on-Adresse", "it": "Indirizzo dell'add-on", "pt": "Endereço do add-on"],
        "Log": ["fr": "Journal", "es": "Registro", "de": "Protokoll", "it": "Registro", "pt": "Registo"],
        "Quit": ["fr": "Quitter", "es": "Salir", "de": "Beenden", "it": "Esci", "pt": "Sair"],
    ]
}

/// Translated text for the current interface language (English if missing).
func L(_ key: String) -> String {
    L10n.table[key]?[L10n.lang] ?? key
}

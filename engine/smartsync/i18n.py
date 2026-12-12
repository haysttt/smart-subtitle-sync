"""User-facing text in several languages. English is the default.

The interface language comes from (in order): the "ui_language" setting,
the SMARTSYNC_LANG environment variable (set by the apps), the system locale.
"""

import locale
import os
import sys

SUPPORTED = ("en", "fr", "es", "de", "it", "pt")

# Interface language → default subtitle language (OpenSubtitles codes).
DEFAULT_SUBTITLE_LANGUAGE = {"en": "eng", "fr": "fra", "es": "spa", "de": "deu", "it": "ita", "pt": "por"}

STRINGS = {
    "status_starting": {
        "en": "starting", "fr": "démarrage", "es": "iniciando", "de": "wird gestartet",
        "it": "avvio", "pt": "a iniciar"},
    "status_searching": {
        "en": "looking for subtitles", "fr": "recherche des sous-titres", "es": "buscando subtítulos",
        "de": "Untertitel werden gesucht", "it": "ricerca dei sottotitoli", "pt": "a procurar legendas"},
    "status_listening": {
        "en": "listening to the episode", "fr": "écoute de l'épisode", "es": "escuchando el episodio",
        "de": "Episode wird analysiert", "it": "ascolto dell'episodio", "pt": "a ouvir o episódio"},
    "status_syncing": {
        "en": "re-timing", "fr": "recalage", "es": "resincronizando", "de": "wird synchronisiert",
        "it": "risincronizzazione", "pt": "a ressincronizar"},
    "status_done": {
        "en": "done", "fr": "terminé", "es": "listo", "de": "fertig", "it": "fatto", "pt": "concluído"},
    "status_no_file": {
        "en": "video not found in Stremio's streaming server (direct link?)",
        "fr": "vidéo introuvable dans le serveur de Stremio (lien direct ?)",
        "es": "vídeo no encontrado en el servidor de Stremio (¿enlace directo?)",
        "de": "Video nicht im Stremio-Streamingserver gefunden (Direktlink?)",
        "it": "video non trovato nel server di Stremio (link diretto?)",
        "pt": "vídeo não encontrado no servidor do Stremio (link direto?)"},
    "status_listen_failed": {
        "en": "could not read the audio", "fr": "lecture de l'audio impossible",
        "es": "no se pudo leer el audio", "de": "Audio konnte nicht gelesen werden",
        "it": "impossibile leggere l'audio", "pt": "não foi possível ler o áudio"},
    "status_not_synced": {
        "en": "{reason}: subtitles shown as-is", "fr": "{reason} : sous-titres non recalés",
        "es": "{reason}: subtítulos sin resincronizar", "de": "{reason}: Untertitel unverändert",
        "it": "{reason}: sottotitoli non risincronizzati", "pt": "{reason}: legendas sem ressincronizar"},
    "status_error": {
        "en": "error: {error}", "fr": "erreur : {error}", "es": "error: {error}",
        "de": "Fehler: {error}", "it": "errore: {error}", "pt": "erro: {error}"},
    "label_pending": {
        "en": "not re-timed yet (analysis running)", "fr": "pas encore recalé (analyse en cours)",
        "es": "aún sin resincronizar (análisis en curso)", "de": "noch nicht synchronisiert (Analyse läuft)",
        "it": "non ancora risincronizzato (analisi in corso)", "pt": "ainda sem ressincronizar (análise em curso)"},
    "label_no_match": {
        "en": "not re-timed (no subtitle matches this release)",
        "fr": "non recalé (aucun sous-titre ne correspond à cette version)",
        "es": "sin resincronizar (ningún subtítulo coincide con esta versión)",
        "de": "nicht synchronisiert (kein Untertitel passt zu dieser Version)",
        "it": "non risincronizzato (nessun sottotitolo corrisponde a questa versione)",
        "pt": "sem ressincronizar (nenhuma legenda corresponde a esta versão)"},
    "label_synced": {
        "en": "already in sync", "fr": "déjà synchronisé", "es": "ya sincronizado",
        "de": "bereits synchron", "it": "già sincronizzato", "pt": "já sincronizado"},
    "label_offset": {
        "en": "shifted by {offset:+.2f} s", "fr": "décalé de {offset:+.2f} s", "es": "desplazado {offset:+.2f} s",
        "de": "um {offset:+.2f} s verschoben", "it": "spostato di {offset:+.2f} s", "pt": "deslocado {offset:+.2f} s"},
    "label_fps": {
        "en": "frame rate {ratio} fixed, {offset:+.2f} s", "fr": "cadence {ratio} corrigée, {offset:+.2f} s",
        "es": "velocidad {ratio} corregida, {offset:+.2f} s", "de": "Bildrate {ratio} korrigiert, {offset:+.2f} s",
        "it": "frame rate {ratio} corretto, {offset:+.2f} s", "pt": "taxa {ratio} corrigida, {offset:+.2f} s"},
    "label_prior": {
        "en": "shifted by {offset:+.2f} s like the previous episode (checking…)",
        "fr": "décalé de {offset:+.2f} s comme l'épisode précédent (vérification…)",
        "es": "desplazado {offset:+.2f} s como el episodio anterior (comprobando…)",
        "de": "um {offset:+.2f} s verschoben wie die vorige Episode (wird geprüft…)",
        "it": "spostato di {offset:+.2f} s come l'episodio precedente (verifica…)",
        "pt": "deslocado {offset:+.2f} s como o episódio anterior (a verificar…)"},
    "label_quick": {
        "en": "shifted by {offset:+.2f} s (first estimate, refining…)",
        "fr": "décalé de {offset:+.2f} s (première estimation, affinage…)",
        "es": "desplazado {offset:+.2f} s (primera estimación, afinando…)",
        "de": "um {offset:+.2f} s verschoben (erste Schätzung, wird verfeinert…)",
        "it": "spostato di {offset:+.2f} s (prima stima, in affinamento…)",
        "pt": "deslocado {offset:+.2f} s (primeira estimativa, a afinar…)"},
    "label_parts": {
        "en": "re-timed in {n} parts (different release)", "fr": "recalé en {n} parties (autre version)",
        "es": "resincronizado en {n} partes (otra versión)", "de": "in {n} Teilen synchronisiert (andere Version)",
        "it": "risincronizzato in {n} parti (altra versione)", "pt": "ressincronizado em {n} partes (outra versão)"},
    "label_reselect": {
        "en": "{label} — re-select the Smart Sync track in Stremio to load it",
        "fr": "{label} — re-sélectionne la piste Smart Sync dans Stremio pour la charger",
        "es": "{label} — vuelve a elegir la pista Smart Sync en Stremio para cargarla",
        "de": "{label} — wähle die Smart-Sync-Spur in Stremio erneut, um sie zu laden",
        "it": "{label} — riseleziona la traccia Smart Sync in Stremio per caricarla",
        "pt": "{label} — volta a escolher a faixa Smart Sync no Stremio para a carregar"},
    "sub_none": {
        "en": "Smart Sync: no subtitle ({status}).", "fr": "Smart Sync : pas de sous-titre ({status}).",
        "es": "Smart Sync: sin subtítulos ({status}).", "de": "Smart Sync: kein Untertitel ({status}).",
        "it": "Smart Sync: nessun sottotitolo ({status}).", "pt": "Smart Sync: sem legendas ({status})."},
    "sub_restarted": {
        "en": "Smart Sync restarted: please restart the episode.",
        "fr": "Smart Sync a redémarré : relance l'épisode.",
        "es": "Smart Sync se reinició: vuelve a iniciar el episodio.",
        "de": "Smart Sync wurde neu gestartet: Episode bitte neu starten.",
        "it": "Smart Sync è stato riavviato: riavvia l'episodio.",
        "pt": "O Smart Sync reiniciou: volta a iniciar o episódio."},
    "addon_description": {
        "en": "Subtitles automatically re-timed to the audio of your video. Runs on your computer.",
        "fr": "Sous-titres recalés automatiquement sur l'audio de ta vidéo. Tourne sur ton ordinateur.",
        "es": "Subtítulos resincronizados automáticamente con el audio de tu vídeo. Funciona en tu ordenador.",
        "de": "Untertitel automatisch an den Ton deines Videos angepasst. Läuft auf deinem Computer.",
        "it": "Sottotitoli risincronizzati automaticamente sull'audio del video. Gira sul tuo computer.",
        "pt": "Legendas ressincronizadas automaticamente com o áudio do vídeo. Funciona no teu computador."},
}


def system_language():
    """Two-letter code of the system's interface language, or 'en'."""
    code = os.environ.get("SMARTSYNC_LANG", "")
    if not code and sys.platform == "win32":
        try:
            import ctypes
            lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            code = locale.windows_locale.get(lcid, "")
        except Exception:
            code = ""
    if not code:
        try:
            code = locale.getlocale()[0] or os.environ.get("LANG", "")
        except ValueError:
            code = os.environ.get("LANG", "")
    code = (code or "en")[:2].lower()
    return code if code in SUPPORTED else "en"


_override = None


def set_language(code):
    """Force the interface language (None = follow the system)."""
    global _override
    _override = code if code in SUPPORTED else None


def language():
    return _override or system_language()


def t(key, **values):
    table = STRINGS[key]
    return table.get(language(), table["en"]).format(**values)


class Text:
    """A translatable text, rendered in the interface language at the time it is shown
    (so changing the language also changes texts produced earlier)."""

    def __init__(self, key, **values):
        self.key, self.values = key, values

    def __str__(self):
        return t(self.key, **{k: str(v) if isinstance(v, Text) else v for k, v in self.values.items()})

    def __format__(self, spec):
        return format(str(self), spec)

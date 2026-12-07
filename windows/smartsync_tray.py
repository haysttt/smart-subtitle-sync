"""Smart Subtitle Sync for Windows: an icon in the notification area.

Same engine as the Mac version. The add-on starts when Stremio opens and
stops when it closes. Built into an .exe by GitHub Actions (PyInstaller).
"""

import os
import subprocess
import sys
import threading
import time
import urllib.request

# Bundled resources (in the built exe: _internal/), FFmpeg in bin/.
BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
os.environ["PATH"] = os.path.join(BASE, "bin") + os.pathsep + os.environ.get("PATH", "")
if not getattr(sys, "frozen", False):
    sys.path.insert(0, os.path.join(os.path.dirname(BASE), "engine"))

import psutil  # noqa: E402
import pystray  # noqa: E402
from PIL import Image  # noqa: E402

from smartsync import __version__, addon, i18n  # noqa: E402

APP_NAME = "Smart Subtitle Sync"
REPO = "haysttt/smart-subtitle-sync"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
SUBTITLE_LANGUAGES = [
    ("eng", "English"), ("fra", "Français"), ("spa", "Español"), ("por", "Português"),
    ("pob", "Português (Brasil)"), ("deu", "Deutsch"), ("ita", "Italiano"), ("nld", "Nederlands"),
    ("pol", "Polski"), ("tur", "Türkçe"), ("rus", "Русский"), ("ara", "العربية"),
]
UI_LANGUAGES = [("en", "English"), ("fr", "Français"), ("es", "Español"),
                ("de", "Deutsch"), ("it", "Italiano"), ("pt", "Português")]

TEXT = {
    "idle": {"en": "Idle — open Stremio", "fr": "En veille — ouvre Stremio", "es": "En espera — abre Stremio",
             "de": "Inaktiv — öffne Stremio", "it": "In attesa — apri Stremio", "pt": "Em espera — abre o Stremio"},
    "waiting": {"en": "Active — start an episode", "fr": "Actif — lance un épisode", "es": "Activo — inicia un episodio",
                "de": "Aktiv — starte eine Episode", "it": "Attivo — avvia un episodio", "pt": "Ativo — inicia um episódio"},
    "active": {"en": "active", "fr": "actif", "es": "activo", "de": "aktiv", "it": "attivo", "pt": "ativo"},
    "asleep": {"en": "idle", "fr": "en veille", "es": "en espera", "de": "inaktiv", "it": "in attesa", "pt": "em espera"},
    "confidence": {"en": "confidence", "fr": "confiance", "es": "confianza", "de": "Sicherheit",
                   "it": "affidabilità", "pt": "confiança"},
    "fine": {"en": "fine-tune", "fr": "réglage", "es": "ajuste", "de": "Feinabstimmung", "it": "regolazione", "pt": "ajuste"},
    "plus": {"en": "Fine-tune +100 ms", "fr": "Réglage fin +100 ms", "es": "Ajuste fino +100 ms",
             "de": "Feinabstimmung +100 ms", "it": "Regolazione fine +100 ms", "pt": "Ajuste fino +100 ms"},
    "minus": {"en": "Fine-tune −100 ms", "fr": "Réglage fin −100 ms", "es": "Ajuste fino −100 ms",
              "de": "Feinabstimmung −100 ms", "it": "Regolazione fine −100 ms", "pt": "Ajuste fino −100 ms"},
    "reset": {"en": "Reset fine-tune", "fr": "Remettre le réglage à zéro", "es": "Restablecer el ajuste",
              "de": "Feinabstimmung zurücksetzen", "it": "Azzera la regolazione", "pt": "Repor o ajuste"},
    "resync": {"en": "Re-sync", "fr": "Relancer la synchro", "es": "Resincronizar", "de": "Neu synchronisieren",
               "it": "Risincronizza", "pt": "Ressincronizar"},
    "subs": {"en": "Subtitle language", "fr": "Langue des sous-titres", "es": "Idioma de los subtítulos",
             "de": "Untertitelsprache", "it": "Lingua dei sottotitoli", "pt": "Idioma das legendas"},
    "ui": {"en": "Interface language", "fr": "Langue de l'interface", "es": "Idioma de la interfaz",
           "de": "Sprache der Oberfläche", "it": "Lingua dell'interfaccia", "pt": "Idioma da interface"},
    "system": {"en": "System", "fr": "Système", "es": "Sistema", "de": "System", "it": "Sistema", "pt": "Sistema"},
    "autostart": {"en": "Start Smart Sync when Windows starts", "fr": "Lancer Smart Sync au démarrage de Windows",
                  "es": "Abrir Smart Sync al iniciar Windows", "de": "Smart Sync beim Windows-Start öffnen",
                  "it": "Avvia Smart Sync all'avvio di Windows", "pt": "Abrir o Smart Sync ao iniciar o Windows"},
    "always": {"en": "Active even without Stremio", "fr": "Actif même sans Stremio", "es": "Activo incluso sin Stremio",
               "de": "Auch ohne Stremio aktiv", "it": "Attivo anche senza Stremio", "pt": "Ativo mesmo sem o Stremio"},
    "copy": {"en": "Copy the add-on link", "fr": "Copier le lien de l'add-on", "es": "Copiar el enlace del add-on",
             "de": "Add-on-Link kopieren", "it": "Copia il link dell'add-on", "pt": "Copiar o link do add-on"},
    "copied_title": {"en": "Add-on link copied", "fr": "Lien de l'add-on copié", "es": "Enlace del add-on copiado",
                     "de": "Add-on-Link kopiert", "it": "Link dell'add-on copiato", "pt": "Link do add-on copiado"},
    "copied_body": {"en": "In Stremio: Add-ons › Add add-on › paste the link (Ctrl+V) › Install.",
                    "fr": "Dans Stremio : Extensions › Ajouter une extension › colle le lien (Ctrl+V) › Installer.",
                    "es": "En Stremio: Add-ons › Añadir add-on › pega el enlace (Ctrl+V) › Instalar.",
                    "de": "In Stremio: Add-ons › Add-on hinzufügen › Link einfügen (Strg+V) › Installieren.",
                    "it": "In Stremio: Add-on › Aggiungi add-on › incolla il link (Ctrl+V) › Installa.",
                    "pt": "No Stremio: Add-ons › Adicionar add-on › cola o link (Ctrl+V) › Instalar."},
    "reselect": {"en": "Re-select the Smart Sync track in Stremio to apply.",
                 "fr": "Re-sélectionne la piste Smart Sync dans Stremio pour appliquer.",
                 "es": "Vuelve a elegir la pista Smart Sync en Stremio para aplicarlo.",
                 "de": "Wähle die Smart-Sync-Spur in Stremio erneut, um es anzuwenden.",
                 "it": "Riseleziona la traccia Smart Sync in Stremio per applicare.",
                 "pt": "Volta a escolher a faixa Smart Sync no Stremio para aplicar."},
    "logs": {"en": "Open the log folder", "fr": "Ouvrir le dossier du journal", "es": "Abrir la carpeta del registro",
             "de": "Protokollordner öffnen", "it": "Apri la cartella del registro", "pt": "Abrir a pasta do registo"},
    "update": {"en": "Update to v{v}", "fr": "Mettre à jour vers la v{v}", "es": "Actualizar a la v{v}",
               "de": "Auf v{v} aktualisieren", "it": "Aggiorna alla v{v}", "pt": "Atualizar para a v{v}"},
    "updating": {"en": "Downloading the update…", "fr": "Téléchargement de la mise à jour…",
                 "es": "Descargando la actualización…", "de": "Update wird geladen…",
                 "it": "Download dell'aggiornamento…", "pt": "A transferir a atualização…"},
    "check": {"en": "Check for updates", "fr": "Rechercher des mises à jour", "es": "Buscar actualizaciones",
              "de": "Nach Updates suchen", "it": "Cerca aggiornamenti", "pt": "Procurar atualizações"},
    "uptodate": {"en": "Smart Sync is up to date.", "fr": "Smart Sync est à jour.", "es": "Smart Sync está actualizado.",
                 "de": "Smart Sync ist aktuell.", "it": "Smart Sync è aggiornato.", "pt": "O Smart Sync está atualizado."},
    "update_failed": {"en": "The update failed. Download it from GitHub.",
                      "fr": "La mise à jour a échoué. Télécharge-la sur GitHub.",
                      "es": "La actualización falló. Descárgala desde GitHub.",
                      "de": "Das Update ist fehlgeschlagen. Lade es von GitHub herunter.",
                      "it": "L'aggiornamento non è riuscito. Scaricalo da GitHub.",
                      "pt": "A atualização falhou. Transfere-a do GitHub."},
    "sdh": {"en": "Hide sound descriptions ([dog barking], ♪)", "fr": "Masquer les descriptions de bruits ([chien qui aboie], ♪)",
            "es": "Ocultar descripciones de sonidos ([perro ladrando], ♪)", "de": "Geräuschbeschreibungen ausblenden ([Hund bellt], ♪)",
            "it": "Nascondi le descrizioni dei suoni ([cane che abbaia], ♪)", "pt": "Ocultar descrições de sons ([cão a ladrar], ♪)"},
    "quit": {"en": "Quit", "fr": "Quitter", "es": "Salir", "de": "Beenden", "it": "Esci", "pt": "Sair"},
}


def tr(key, **values):
    return TEXT[key].get(i18n.language(), TEXT[key]["en"]).format(**values)


def version_tuple(v):
    return tuple(int(x) if x.isdigit() else 0 for x in v.lstrip("v").split("."))


class Tray:
    def __init__(self):
        self.server = None
        self.update = None        # (version, Setup.exe URL) when a newer release exists
        self.updating = False
        cfg = addon.settings()
        self.always_on = bool(cfg.get("always_on", False))
        icon_path = os.path.join(BASE, "icon-1024.png")
        if not os.path.exists(icon_path):  # running from source
            icon_path = os.path.join(os.path.dirname(BASE), "app", "Icon", "icon-1024.png")
        image = Image.open(icon_path).resize((64, 64), Image.LANCZOS)
        self.icon = pystray.Icon("SmartSubtitleSync", image, APP_NAME, menu=self.menu())

    # ------------------------------------------------------------ engine

    @staticmethod
    def stremio_running():
        for p in psutil.process_iter(["name"]):
            if "stremio" in (p.info.get("name") or "").lower():
                return True
        return False

    def start_server(self):
        try:
            self.server = addon.make_server()
        except OSError as e:  # port in use
            addon.log(f"Could not start: {e}")
            self.server = None
            return
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop_server(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None

    def loop(self):
        while True:
            should_run = self.stremio_running() or self.always_on
            if should_run and not self.server:
                self.start_server()
            elif not should_run and self.server:
                self.stop_server()
            self.icon.title = f"{APP_NAME} — {tr('active') if self.server else tr('asleep')}"
            self.icon.update_menu()
            time.sleep(2)

    # ------------------------------------------------------------ menu

    def status_text(self, _item=None):
        if not self.server:
            return tr("idle")
        job = addon.current_job()
        if not job:
            return tr("waiting")
        return f"▶ {job.extra.get('filename', job.media_id)[:60]}"

    def result_text(self, _item=None):
        job = addon.current_job()
        if not (self.server and job):
            return " "
        lang = addon.settings()["languages"][0]
        entry = job.results.get(lang)
        if not job.done.is_set():
            return f"   {job.status}…"
        if not entry:
            return f"   {job.status}"
        manual = job.manual_ms.get(lang, 0)
        res = entry["result"]
        conf = f", {tr('confidence')} {res.confidence:.0%}" if res else ""
        return f"   {entry['label']}{conf}" + (f", {tr('fine')} {manual:+d} ms" if manual else "")

    def has_job(self, _item=None):
        job = addon.current_job()
        return bool(self.server and job and job.done.is_set())

    def nudge(self, delta):
        def action(_icon, _item):
            job = addon.current_job()
            lang = addon.settings()["languages"][0]
            if job:
                new = 0 if delta == 0 else job.manual_ms.get(lang, 0) + delta
                job.set_manual(lang, new)
                self.icon.notify(tr("reselect"), f"{tr('fine')}: {new:+d} ms")
        return action

    def resync(self, _icon, _item):
        job = addon.current_job()
        if job:
            job.restart()

    def set_subtitle_language(self, code):
        def action(_icon, _item):
            cfg = addon.settings()
            cfg["languages"] = [code]
            addon.save_settings(cfg)
        return action

    def set_ui_language(self, code):
        def action(_icon, _item):
            cfg = addon.settings()
            cfg["ui_language"] = code
            addon.save_settings(cfg)
            self.icon.menu = self.menu()  # rebuild with the new language
            self.icon.update_menu()
        return action

    def toggle_sdh(self, _icon, _item):
        cfg = addon.settings()
        cfg["remove_sdh"] = not cfg.get("remove_sdh", True)
        addon.save_settings(cfg)

    def toggle_always_on(self, _icon, _item):
        self.always_on = not self.always_on
        cfg = addon.settings()
        cfg["always_on"] = self.always_on
        addon.save_settings(cfg)

    # Start with Windows (user "Run" key, no admin rights needed)
    @staticmethod
    def autostart_enabled(_item=None):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
                winreg.QueryValueEx(k, APP_NAME)
            return True
        except OSError:
            return False

    def toggle_autostart(self, _icon, _item):
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if self.autostart_enabled():
                winreg.DeleteValue(k, APP_NAME)
            else:
                winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, f'"{sys.executable}"')

    def copy_url(self, _icon, _item):
        url = f"http://127.0.0.1:{addon.PORT}/manifest.json"
        subprocess.run("clip", input=url, text=True, shell=True, creationflags=0x08000000)
        self.icon.notify(tr("copied_body"), tr("copied_title"))

    def open_logs(self, _icon, _item):
        os.makedirs(addon.DATA_DIR, exist_ok=True)
        os.startfile(addon.DATA_DIR)

    def quit(self, _icon, _item):
        self.stop_server()
        self.icon.stop()

    def menu(self):
        M, S = pystray.MenuItem, pystray.Menu.SEPARATOR
        return pystray.Menu(
            M(f"{APP_NAME} {__version__}", None, enabled=False),
            M(self.status_text, None, enabled=False),
            M(self.result_text, None, enabled=False),
            S,
            M(tr("plus"), self.nudge(100), enabled=self.has_job),
            M(tr("minus"), self.nudge(-100), enabled=self.has_job),
            M(tr("reset"), self.nudge(0), enabled=self.has_job),
            M(tr("resync"), self.resync, enabled=self.has_job),
            S,
            M(tr("subs"), pystray.Menu(*[
                M(name, self.set_subtitle_language(code), radio=True,
                  checked=lambda _i, c=code: addon.settings()["languages"][0] == c)
                for code, name in SUBTITLE_LANGUAGES])),
            M(tr("sdh"), self.toggle_sdh, checked=lambda _i: addon.settings().get("remove_sdh", True)),
            M(tr("ui"), pystray.Menu(
                M(tr("system"), self.set_ui_language(None), radio=True,
                  checked=lambda _i: not addon.settings().get("ui_language")),
                *[M(name, self.set_ui_language(code), radio=True,
                    checked=lambda _i, c=code: addon.settings().get("ui_language") == c)
                  for code, name in UI_LANGUAGES])),
            M(tr("autostart"), self.toggle_autostart, checked=self.autostart_enabled),
            M(tr("always"), self.toggle_always_on, checked=lambda _i: self.always_on),
            S,
            M(self.update_text, self.update_action, enabled=lambda _i: not self.updating),
            M(tr("copy"), self.copy_url),
            M(tr("logs"), self.open_logs),
            M(tr("quit"), self.quit),
        )

    # ------------------------------------------------------------ updates

    def check_update(self, notify=False):
        import json
        try:
            req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/latest",
                                               headers={"Accept": "application/vnd.github+json",
                                                        "User-Agent": f"SmartSubtitleSync/{__version__}"})
            with urllib.request.urlopen(req, timeout=15, context=addon.SSL_CONTEXT) as r:
                rel = json.load(r)
            latest = rel["tag_name"].lstrip("v")
            setup = next((a["browser_download_url"] for a in rel.get("assets", [])
                          if a["name"].endswith("-Windows-Setup.exe")), None)
            if setup and version_tuple(latest) > version_tuple(__version__):
                if not self.update or self.update[0] != latest:  # notify once per version
                    self.icon.notify(tr("update", v=latest), APP_NAME)
                self.update = (latest, setup)
            elif notify:
                self.icon.notify(tr("uptodate"), APP_NAME)
        except Exception as e:
            addon.log(f"Update check failed: {e}")
        self.icon.update_menu()

    def update_loop(self):
        time.sleep(10)
        while True:
            self.check_update()
            time.sleep(3600)  # every hour

    def install_update(self, _icon, _item):
        if not self.update or self.updating:
            return
        self.updating = True
        self.icon.update_menu()
        threading.Thread(target=self._install_update, daemon=True).start()

    def _install_update(self):
        import tempfile
        version, url = self.update
        try:
            path = os.path.join(tempfile.gettempdir(), f"Smart-Subtitle-Sync-{version}-Setup.exe")
            with open(path, "wb") as f:
                f.write(addon.http_get(url, timeout=300))
            # Silent install: the installer closes this app, replaces it and starts it again.
            subprocess.Popen([path, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS"],
                             creationflags=0x00000008 | 0x00000200)  # DETACHED_PROCESS | NEW_PROCESS_GROUP
            self.quit(None, None)
        except Exception as e:
            addon.log(f"Update failed: {e}")
            self.updating = False
            self.icon.notify(tr("update_failed"), APP_NAME)
            self.icon.update_menu()

    def update_text(self, _item=None):
        if self.updating:
            return tr("updating")
        return tr("update", v=self.update[0]) if self.update else tr("check")

    def update_action(self, icon, item):
        if self.update:
            self.install_update(icon, item)
        else:
            threading.Thread(target=self.check_update, args=(True,), daemon=True).start()

    def run(self):
        threading.Thread(target=self.loop, daemon=True).start()
        threading.Thread(target=self.update_loop, daemon=True).start()
        self.icon.run()


def selftest():
    """Checks the built exe contains everything: FFmpeg, the engine, an add-on that answers."""
    import json
    import urllib.request
    from smartsync import align, media, speech, subtitles  # noqa: F401
    out = [f"ffmpeg: {media.tool('ffmpeg')}", f"ffprobe: {media.tool('ffprobe')}",
           f"interface language: {i18n.language()}"]
    server = addon.make_server()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with urllib.request.urlopen(f"http://127.0.0.1:{addon.PORT}/manifest.json", timeout=5) as r:
        out.append("manifest: " + json.load(r)["name"])
    server.shutdown()
    Image.open(os.path.join(BASE, "icon-1024.png"))
    with open(os.path.join(os.path.dirname(sys.executable), "selftest.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\nOK\n")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        Tray().run()

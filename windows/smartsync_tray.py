"""Smart Subtitle Sync pour Windows : icône dans la zone de notification.

Même moteur que la version Mac. L'add-on démarre quand Stremio s'ouvre et
s'arrête quand il se ferme. Compilé en .exe par GitHub Actions (PyInstaller).
"""

import os
import subprocess
import sys
import threading
import time

# Dossier des ressources (dans l'exe compilé : _internal/), FFmpeg dans bin/.
BASE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
os.environ["PATH"] = os.path.join(BASE, "bin") + os.pathsep + os.environ.get("PATH", "")
if not getattr(sys, "frozen", False):
    sys.path.insert(0, os.path.join(os.path.dirname(BASE), "engine"))

import psutil  # noqa: E402
import pystray  # noqa: E402
from PIL import Image  # noqa: E402

from smartsync import __version__, addon  # noqa: E402

APP_NAME = "Smart Subtitle Sync"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
LANGUAGES = [("fra", "Français"), ("eng", "English"), ("spa", "Español"),
             ("deu", "Deutsch"), ("ita", "Italiano"), ("por", "Português")]


class Tray:
    def __init__(self):
        self.server = None
        self.stremio = False
        cfg = addon.settings()
        self.always_on = bool(cfg.get("always_on", False))
        icon_path = os.path.join(BASE, "icon-1024.png")
        if not os.path.exists(icon_path):  # lancement depuis les sources
            icon_path = os.path.join(os.path.dirname(BASE), "app", "Icon", "icon-1024.png")
        image = Image.open(icon_path).resize((64, 64), Image.LANCZOS)
        self.icon = pystray.Icon("SmartSubtitleSync", image, APP_NAME, menu=self.menu())

    # ------------------------------------------------------------ moteur

    def stremio_running(self):
        for p in psutil.process_iter(["name"]):
            name = (p.info.get("name") or "").lower()
            if "stremio" in name:
                return True
        return False

    def start_server(self):
        try:
            self.server = addon.make_server()
        except OSError as e:  # port occupé
            addon.log(f"Impossible de démarrer : {e}")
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
            self.stremio = self.stremio_running()
            should_run = self.stremio or self.always_on
            if should_run and not self.server:
                self.start_server()
            elif not should_run and self.server:
                self.stop_server()
            self.icon.title = f"{APP_NAME} — {'actif' if self.server else 'en veille'}"
            self.icon.update_menu()
            time.sleep(2)

    # ------------------------------------------------------------ menu

    def status_text(self, _item=None):
        if not self.server:
            return "En veille — ouvre Stremio"
        job = addon.current_job()
        if not job:
            return "Actif — lance un épisode"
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
        conf = f", confiance {res.confidence:.0%}" if res else ""
        return f"   {entry['label']}{conf}" + (f", réglage {manual:+d} ms" if manual else "")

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
                self.icon.notify("Re-sélectionne la piste Smart Sync dans Stremio pour appliquer.",
                                 f"Réglage fin : {new:+d} ms")
        return action

    def resync(self, _icon, _item):
        job = addon.current_job()
        if job:
            job.restart()

    def set_language(self, code):
        def action(_icon, _item):
            cfg = addon.settings()
            cfg["languages"] = [code]
            addon.save_settings(cfg)
        return action

    def is_language(self, code):
        return lambda _item: addon.settings()["languages"][0] == code

    def toggle_always_on(self, _icon, _item):
        self.always_on = not self.always_on
        cfg = addon.settings()
        cfg["always_on"] = self.always_on
        addon.save_settings(cfg)

    # Démarrage avec Windows (clé « Run » de l'utilisateur, sans droits admin)
    def autostart_enabled(self, _item=None):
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
        self.icon.notify("Dans Stremio : Extensions › barre de recherche › Ctrl+V › Installer.",
                         "Adresse de l'add-on copiée")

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
            M("Réglage fin +100 ms", self.nudge(100), enabled=self.has_job),
            M("Réglage fin −100 ms", self.nudge(-100), enabled=self.has_job),
            M("Remettre le réglage à zéro", self.nudge(0), enabled=self.has_job),
            M("Relancer la synchro", self.resync, enabled=self.has_job),
            S,
            M("Langue", pystray.Menu(*[
                M(name, self.set_language(code), checked=self.is_language(code), radio=True)
                for code, name in LANGUAGES])),
            M("Démarrer avec Windows", self.toggle_autostart, checked=self.autostart_enabled),
            M("Actif même sans Stremio", self.toggle_always_on, checked=lambda _i: self.always_on),
            S,
            M("Copier l'adresse de l'add-on", self.copy_url),
            M("Ouvrir le dossier du journal", self.open_logs),
            M("Quitter", self.quit),
        )

    def run(self):
        threading.Thread(target=self.loop, daemon=True).start()
        self.icon.run()


def selftest():
    """Vérifie que l'exe compilé contient tout : FFmpeg, moteur, add-on qui répond."""
    import json
    import urllib.request
    from smartsync import align, media, speech, subtitles  # noqa: F401
    out = [f"ffmpeg : {media.tool('ffmpeg')}", f"ffprobe : {media.tool('ffprobe')}"]
    server = addon.make_server()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with urllib.request.urlopen(f"http://127.0.0.1:{addon.PORT}/manifest.json", timeout=5) as r:
        out.append("manifeste : " + json.load(r)["name"])
    server.shutdown()
    Image.open(os.path.join(BASE, "icon-1024.png"))
    with open(os.path.join(os.path.dirname(sys.executable), "selftest.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\nOK\n")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        Tray().run()

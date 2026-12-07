<p align="center">
  <img src="docs/icon.png" width="128" alt="Smart Subtitle Sync icon">
</p>

<h1 align="center">Smart Subtitle Sync</h1>

<p align="center">
  <b>Subtitles that are actually in sync, automatically, in Stremio.</b><br>
  For <b>Windows</b> and <b>macOS</b>. Free and open source.
</p>

<p align="center">
  <a href="../../releases/latest"><b>⬇ Download the latest version</b></a>
</p>

---

## Why

Subtitles in Stremio are often a few seconds off, or start in sync and slowly drift away. Fixing that by hand with the delay setting takes ages, and the delay setting can't fix a drift at all.

Smart Subtitle Sync does it for you. Start an episode: it listens to a few short slices, finds where people actually speak, and re-times the subtitles to match. A ready-to-use **Smart Sync** track appears in Stremio's subtitle menu, usually within a few seconds.

| Problem | Example | Fixed? |
|---|---|---|
| **Constant offset** | Every line shows up 3 s late | ✅ |
| **Progressive drift** | In sync at the start, a minute off at the end (25 fps vs 23.976 fps release) | ✅ |
| **Offset + drift** | Both at once | ✅ |
| **Different release** | Subtitle made for a cut with extra or missing scenes | ✅ Re-timed piece by piece (most cases) |

- **Runs on your computer.** No account, no API key, nothing uploaded.
- **Works in the background.** It wakes up when Stremio opens and goes to sleep when you close it.
- **Any language.** It compares *when* people speak, not *what* they say, so French subtitles on an English show work fine.
- **No sound descriptions.** Hearing-impaired subtitles are cleaned up: *[dog barking]*, *♪ music ♪* and *SPEAKER:* labels are removed, and normal subtitles are preferred (can be turned off in the menu).
- **Interface** in English, French, Spanish, German, Italian and Portuguese (follows your system).
- **Subtitles** in English, French, Spanish, Portuguese (PT and BR), German, Italian, Dutch, Polish, Turkish, Russian and Arabic.

## Download

| | Windows | macOS |
|---|---|---|
| **File** | `Smart-Subtitle-Sync-…-Windows-Setup.exe` | `Smart-Subtitle-Sync-…-macOS.dmg` |
| **System** | Windows 10 or 11, 64-bit | macOS 13 Ventura or later, Apple Silicon (M1 or newer) |
| **Where it lives** | Icon in the notification area, near the clock | Icon in the menu bar |

Both need the **Stremio desktop app** (the version with the built-in streaming server). Get the files from the [Releases](../../releases/latest) page.

## Install on Windows

1. Run **`Smart-Subtitle-Sync-…-Windows-Setup.exe`**.
2. The installer isn't signed, so Windows SmartScreen may show a warning: click **More info › Run anyway**. (Some antivirus tools also flag apps packaged with PyInstaller by mistake.)
3. Click through the installer and keep **Start Smart Sync when Windows starts** ticked: it then waits in the background and turns on by itself whenever you open Stremio. No admin rights needed.
4. The Smart Sync icon appears in the **notification area**, bottom right (it may be hidden under the `^` arrow). Right-click it › **Copy the add-on link**.
5. In Stremio, go to **Add-ons › Add add-on**, paste the link (Ctrl+V) and click **Install**.

To uninstall: Windows **Settings › Apps**, like any other app.

## Install on macOS

1. Open **`Smart-Subtitle-Sync-…-macOS.dmg`** and drag **Smart Subtitle Sync** onto **Applications**.
2. The app isn't notarised by Apple, so macOS warns you the first time:
   - right-click the app in Applications › **Open** › **Open**;
   - or, if macOS refuses: **System Settings › Privacy & Security**, scroll down › **Open Anyway**;
   - if it still complains, run this once in Terminal:
     ```bash
     xattr -dr com.apple.quarantine "/Applications/Smart Subtitle Sync.app"
     ```
3. A welcome window opens. Click **Copy the link and open Stremio**. (Smart Sync then lives in the **menu bar**, top right. On Macs with a notch, its icon can hide behind it if the menu bar is full.)
4. In Stremio, go to **Add-ons › Add add-on**, paste the link (⌘V) and click **Install**.
5. Turn on **Start Smart Sync when my Mac starts**: it then waits in the background and turns on by itself whenever you open Stremio.

To uninstall: quit it from its menu and move the app to the Trash.

The add-on link is the same on both systems: `http://127.0.0.1:47810/manifest.json`

## Use

1. Start an episode in Stremio.
2. In the subtitle menu, pick your language, then the **Smart Sync** variant.

**Want it picked automatically?** Uninstall the **OpenSubtitles v3** add-on in Stremio. Smart Sync already fetches the same subtitles and then comes first in your language, so Stremio selects it by itself. You can reinstall OpenSubtitles anytime.

**The Smart Sync menu** (right-click the tray icon on Windows, click the menu-bar icon on Mac) shows:

- the current episode and what was found, e.g. *shifted by +2.40 s, confidence 100 %*;
- **Fine-tune** in ±100 ms steps, then re-select the Smart Sync track in Stremio to apply it;
- **Re-sync**, the **subtitle language**, the **interface language**, start with the system;
- the log folder, and on Mac a preview and the history of corrections.

**Updates.** Smart Sync checks for new versions by itself. When one is out, the menu shows **Update**: one click downloads it, installs it and reopens the app. No need to come back here.

## How it works

1. Smart Sync is a small **Stremio add-on that runs on your computer**.
2. When an episode starts, Stremio asks it for subtitles. It downloads candidates from the same OpenSubtitles source Stremio uses.
3. It reads seven 45-second audio slices spread over the episode through **Stremio's own streaming server** (no full download) and detects when people speak.
4. It slides each candidate over that "speech barcode" until they line up, measuring both the **offset** and the **frame-rate drift**.
5. The best candidate is corrected and served as the **Smart Sync** track.

**Measured on a real episode** (52 min, built-in subtitle used as ground truth, defects added on purpose):

| Defect | Error before | Error after |
|---|---|---|
| +3.2 s offset | 3.2 s | 0.12 s |
| 25 → 23.976 drift | 73 s (median) | 0.12 s |
| Offset + drift | 74 s (median) | 0.12 s |

Reading the audio took 0.5 s and the analysis 0.3 s. The 0.12 s residual bias is now compensated.

## Troubleshooting

| What you see | What to do |
|---|---|
| No Smart Sync track | Check that Smart Sync is running (its icon is there) and the add-on is installed in Stremio, then restart the episode. |
| The track says *"Smart Sync restarted"* | Restart the episode. |
| *"Not re-timed"* | No subtitle could be matched to your release. The original subtitle is shown. |
| *"…re-select the Smart Sync track"* | The episode took a while to load, so Stremio got a first version before the analysis ended. Pick another track then Smart Sync again to load the re-timed one. |
| *"Video not found in Stremio's streaming server"* | Direct HTTP / debrid links don't go through Stremio's streaming server and can't be analysed yet. |
| Anything else | Open the log folder from the Smart Sync menu and attach `log.txt` to an [issue](../../issues). |

## Privacy

Smart Sync only talks to Stremio's streaming server on your own computer and to the public OpenSubtitles add-on (to download subtitles). Audio slices are analysed in memory and thrown away. Corrected subtitles, settings and a short history are stored in:

- Windows: `%APPDATA%\SmartSubtitleSync`
- macOS: `~/Library/Application Support/SmartSubtitleSync`

## Roadmap

- [x] Constant offset and frame-rate drift
- [x] Windows and macOS apps that start with Stremio
- [x] Interface in 6 languages
- [x] One-click updates from the app
- [x] Subtitles from another release (piecewise alignment)
- [ ] Direct HTTP / debrid streams
- [ ] Intel Macs, signed installers

## Build from source

The sync engine is shared by both apps and lives in [`engine/`](engine) (Python).

**Windows** — built on GitHub Actions ([`.github/workflows/release.yml`](.github/workflows/release.yml)): PyInstaller packages [`windows/smartsync_tray.py`](windows/smartsync_tray.py) with FFmpeg, then Inno Setup ([`windows/installer.iss`](windows/installer.iss)) makes the installer. Run it from the **Actions** tab, or publish a release.

**macOS** — on an Apple Silicon Mac with the command-line tools (`xcode-select --install`):

```bash
git clone https://github.com/haysttt/smart-subtitle-sync
cd smart-subtitle-sync
scripts/build-app.sh          # → build/Smart Subtitle Sync.app and dist/*.dmg
```

The script compiles the SwiftUI app ([`app/`](app)) and bundles a standalone Python and static FFmpeg. `Publish-mac.command` builds it and uploads it to a GitHub release, which triggers the Windows build.

**Engine only** (any system with Python 3.10+ and FFmpeg):

```bash
cd engine
pip install -r requirements.txt
python -m smartsync serve                # run the add-on
python -m smartsync bench --stremio      # benchmark on the episode playing in Stremio
```

## Credits

Made by [haysttt](https://github.com/haysttt). Bundled components and their licenses: [THIRD-PARTY.md](THIRD-PARTY.md).
Not affiliated with Stremio or OpenSubtitles. Released under the [MIT license](LICENSE).

<p align="center">
  <img src="docs/icon.png" width="128" alt="Smart Subtitle Sync icon">
</p>

<h1 align="center">Smart Subtitle Sync</h1>

<p align="center">
  <b>Subtitles that are actually in sync, automatically, in Stremio on macOS and Windows.</b><br>
  No more fiddling with the delay slider for 10 minutes.
</p>

<p align="center">
  <a href="README.fr.md">🇫🇷 Version française</a>
</p>

---

## What it does

You press play in Stremio. Smart Subtitle Sync listens to a few short slices of the episode, finds where people actually speak, and re-times the subtitles to match. A ready-to-use track called **Smart Sync** shows up in Stremio's subtitle menu, usually within a few seconds.

| Problem | Example | Fixed? |
|---|---|---|
| **Constant offset** | Every line shows up 3 s late | ✅ |
| **Progressive drift** | In sync at the start, a minute off at the end (25 fps vs 23.976 fps release) | ✅ |
| **Offset + drift** | Both at once | ✅ |
| **Wrong release** | Subtitle made for a cut with extra / missing scenes | ⚠️ Detected, not fixed yet |

Everything runs **on your Mac**. No account, no API key, nothing is uploaded.

## How it works

1. Smart Sync is a small **Stremio add-on that runs locally** on your Mac.
2. When an episode starts, Stremio asks it for subtitles. It fetches candidates from the same OpenSubtitles source Stremio uses.
3. It reads seven 45-second audio slices spread over the episode through **Stremio's own streaming server** (no full download), and detects when people speak.
4. It slides each candidate subtitle over that "speech barcode" until they line up, measuring both the **offset** and the **frame-rate drift**.
5. The best candidate is corrected and served as the **Smart Sync** track.

Speech detection doesn't care about the language: French subtitles on an English show work fine.

**Measured on a real episode** (52 min, built-in subtitle used as ground truth, defects created on purpose):

| Defect | Error before | Error after |
|---|---|---|
| +3.2 s offset | 3.2 s | 0.12 s |
| 25 → 23.976 drift | 73 s (median) | 0.12 s |
| Offset + drift | 74 s (median) | 0.12 s |

Reading the audio took 0.5 s and the analysis 0.3 s. (The 0.12 s residual bias is now compensated.)

## Requirements

- **macOS** 13 Ventura or later on **Apple Silicon** (M1 or newer), or **Windows** 10 / 11 (64-bit)
- **Stremio desktop** (the version with the built-in streaming server)
- Streams played through Stremio's streaming server (e.g. torrent streams). Direct HTTP / debrid links can't be analysed yet.

## Install on macOS

1. **Download** the latest `Smart-Subtitle-Sync-…-macOS-AppleSilicon.zip` from the [Releases](../../releases) page and unzip it.
2. **Drag** *Smart Subtitle Sync* into your **Applications** folder.
3. **First launch.** The app is free and open source but not notarised by Apple (that costs $99/year), so macOS will warn you the first time:
   - Right-click the app › **Open** › **Open**,
   - or, if macOS refuses: **System Settings › Privacy & Security** › scroll down › **Open Anyway**.
   - If it still complains, run this once in Terminal:
     ```bash
     xattr -dr com.apple.quarantine "/Applications/Smart Subtitle Sync.app"
     ```
4. A **speech-bubble icon** appears in the menu bar. Click it, then **"First time? Install the add-on"**: the add-on address is copied.
5. In **Stremio › Add-ons**, paste the address (`http://127.0.0.1:47810/manifest.json`) in the search bar and click **Install**.
6. Optional but recommended: in the menu, turn on **Launch at login**.

That's it. From now on, Smart Sync starts by itself when Stremio opens and stops when you quit it.

## Install on Windows

1. **Download** `Smart-Subtitle-Sync-…-Windows.zip` from the [Releases](../../releases) page and unzip it somewhere permanent (e.g. `Documents\Smart Subtitle Sync`).
2. Double-click **`SmartSubtitleSync.exe`**. The app isn't signed, so Windows SmartScreen may warn you: click **More info › Run anyway**. Some antivirus tools also flag apps packaged with PyInstaller by mistake.
3. The icon appears in the **notification area** (bottom right, maybe under the `^` arrow). Right-click it › **Copy the add-on address**.
4. In **Stremio › Add-ons**, paste the address with Ctrl+V and click **Install**.
5. Right-click the icon › **Start with Windows**, so you never have to think about it again.

The Windows version has the same engine. Its menu (right-click the icon) shows the current episode and result, fine-tune ±100 ms, re-sync, language and the log folder.

## Use

- Start an episode and pick **Smart Sync** in Stremio's subtitle menu.
- **Want it selected automatically?** Uninstall the **OpenSubtitles v3** add-on in Stremio. Smart Sync already fetches the same subtitles and becomes the first track of your language, so Stremio picks it by itself. You can reinstall OpenSubtitles anytime.
- The menu-bar window shows what was found (e.g. *Offset fixed, +2.40 s, confidence 100 %*), a preview, a **fine-tune** control (±100 ms steps), **Re-sync**, your **language**, and the **history**.

After a fine-tune, re-select the Smart Sync track in Stremio to apply it.

## Troubleshooting

| What you see | What to do |
|---|---|
| No Smart Sync track | Make sure the menu-bar icon is filled (engine running), then restart the episode. |
| The track says *"Smart Sync a redémarré"* | Restart the episode. |
| *"Non recalé"* (not re-timed) | No candidate matches your release (different cut). The original subtitle is shown. |
| Anything else | Menu › **Journal** opens the log folder. Open an [issue](../../issues) with `journal.txt`. |

The interface is in French for now; English is on the roadmap.

## Privacy

Smart Sync only talks to Stremio's local streaming server on your Mac and to the public OpenSubtitles add-on (to download subtitles). Audio slices are analysed in memory and discarded. Corrected subtitles and a small history are kept in `~/Library/Application Support/SmartSubtitleSync/` (Mac) or `%APPDATA%\SmartSubtitleSync` (Windows).

## Roadmap

- [x] Constant offset and frame-rate drift
- [x] Menu-bar app that launches with Stremio
- [ ] Wrong-release subtitles (piecewise alignment)
- [ ] Direct HTTP / debrid streams
- [x] Windows version
- [ ] English interface, Intel Macs, Apple notarisation

## Build from source

```bash
xcode-select --install          # Apple command-line tools, once
git clone https://github.com/haysttt/smart-subtitle-sync
cd smart-subtitle-sync
scripts/build-app.sh            # → build/Smart Subtitle Sync.app and dist/*.zip
```

The Windows build runs on GitHub Actions ([`.github/workflows/release.yml`](.github/workflows/release.yml)) with PyInstaller; its source is [`windows/smartsync_tray.py`](windows/smartsync_tray.py).

The Mac script compiles the SwiftUI app and downloads a standalone Python and static FFmpeg builds into the bundle. The sync engine lives in [`engine/`](engine) (Python) and can be tested on its own:

```bash
cd engine && python3 -m smartsync bench --stremio    # with an episode playing in Stremio
```

Development notes and the early test kits are in [`dev/`](dev).

## Credits

Built by [haysttt](https://github.com/haysttt). Bundled components and their licenses: [THIRD-PARTY.md](THIRD-PARTY.md).
Not affiliated with Stremio or OpenSubtitles. Released under the [MIT license](LICENSE).

# Third-party components

The app bundles these components, each under its own license:

| Component | Use | License |
|---|---|---|
| [Python](https://www.python.org/) via [python-build-standalone](https://github.com/astral-sh/python-build-standalone) | Runs the sync engine | PSF License |
| [FFmpeg / FFprobe](https://ffmpeg.org/), static macOS builds by [Martin Riedl](https://ffmpeg.martin-riedl.de/) | Reads short audio slices | GPL (separate executables, source at ffmpeg.org) |
| [NumPy](https://numpy.org/) | Signal alignment | BSD |
| [py-webrtcvad (wheels)](https://github.com/daanzu/py-webrtcvad-wheels) | Speech detection | MIT |
| [pysubs2](https://github.com/tkarabela/pysubs2) | Subtitle parsing | MIT |
| [certifi](https://github.com/certifi/python-certifi) | HTTPS certificates | MPL-2.0 |

Subtitles are fetched from the public OpenSubtitles add-on used by Stremio.
Smart Subtitle Sync is not affiliated with Stremio or OpenSubtitles.

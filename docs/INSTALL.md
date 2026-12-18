# Installing ReelForge

ReelForge runs on **Windows 10/11**, **macOS 12+** (Apple Silicon or Intel) and **Linux** (Ubuntu/Debian, Fedora, Arch).
The installer sets up everything it needs, including FFmpeg, Node.js and Python if they are missing.

**What you need:** about 2 GB of free disk space, an internet connection for the first install, and 8 GB of memory (16 GB for 4K).

---

## Windows

1. **Download ReelForge.** On the GitHub page click **Code → Download ZIP** and unzip it (for example to `Documents\ReelForge`).
   If you use git: `git clone https://github.com/Horrow1/reelforge.git`
2. **Double-click `install.bat`.**
   - If Windows SmartScreen says "Windows protected your PC", click **More info → Run anyway**. The script is plain text; you can open it in Notepad first.
   - It installs **Python 3.12**, **Node.js LTS** and **FFmpeg** with `winget` (built into Windows 10/11) if they are missing, then everything else.
   - If it says a tool is "still not found" after installing it, **close the window and double-click `install.bat` again**. Windows only sees newly installed programs in a new window.
3. **Double-click `start.bat`.** Your browser opens at http://localhost:7860. Keep the black window open while you use ReelForge; close it to stop.

From PowerShell instead: `powershell -ExecutionPolicy Bypass -File install.ps1`, then `start.bat`.

**No winget?** (older Windows 10) Install "App Installer" from the Microsoft Store, or install these yourself and run `install.bat` again:
- Python 3.12: https://www.python.org/downloads/ (tick **Add python.exe to PATH**)
- Node.js LTS: https://nodejs.org
- FFmpeg: `winget install Gyan.FFmpeg`, or download from https://www.gyan.dev/ffmpeg/builds/ and add its `bin` folder to PATH

## macOS

```bash
git clone https://github.com/Horrow1/reelforge.git && cd reelforge
./install.sh
./start.sh
```

If Homebrew is missing, the installer installs it (it asks for your Mac password once), then installs FFmpeg, Node.js and Python 3.12 with it.
No git? Download the ZIP from GitHub, unzip it, open **Terminal**, type `cd `, drag the folder into the window, press Enter, then run the two commands.

## Linux

```bash
git clone https://github.com/Horrow1/reelforge.git && cd reelforge
./install.sh
./start.sh
```

Missing tools are installed with `apt`, `dnf` or `pacman` (it asks for your sudo password), along with Chromium's system libraries.
If your distribution's Node.js is older than 18, install a newer one from https://nodejs.org or with `nvm`, then run `./install.sh` again.

## Options

| | |
|---|---|
| `./install.sh --no-system` | Do not install system packages; only check for them |
| `PORT=8080 ./start.sh` | Use another port (Windows: `set PORT=8080` then `start.bat`) |
| `./start.sh --no-browser` | Do not open the browser automatically |
| `HOST=0.0.0.0 ./start.sh` | Reach it from other devices on your network. There is no login, so do this only on networks you trust |
| `REELFORGE_DATA=/path` | Keep videos and settings in another folder |

## Updating

```bash
git pull
./install.sh        # Windows: install.bat
```

Your videos and settings in `data/` are kept.

## Uninstalling

Delete the ReelForge folder. To also remove the downloaded Chromium, delete `~/Library/Caches/ms-playwright` (macOS), `~/.cache/ms-playwright` (Linux) or `%USERPROFILE%\AppData\Local\ms-playwright` (Windows).

## Troubleshooting

| Problem | Fix |
|---|---|
| `Python 3.10 - 3.13 is needed` | Python 3.14 is too new for the voice library. Install 3.12 (the installer does this automatically unless `--no-system` is used). |
| `ffmpeg is still missing` on Windows | Open a new window and run `install.bat` again. |
| Download stopped halfway | Run the installer again; it resumes and checks every file. |
| `The voice model is missing` | Run the installer again. |
| The page does not open | Go to http://localhost:7860 yourself. If the port is busy, start with another `PORT`. |
| Video fails at "Frames" on Linux | Run `npx playwright install --with-deps chromium`. |
| Emoji show as boxes on Linux | `sudo apt install fonts-noto-color-emoji`, or re-run `./install.sh`. |
| Chinese/Japanese/Korean captions show boxes on Linux | `sudo apt install fonts-noto-cjk` |
| 4K is very slow or crashes | Set render workers to 1 or 2 in Settings, close other apps, or use 1440p. |

Still stuck? Open an issue with your system, the step that failed, and the text from **Details** under the progress bar.

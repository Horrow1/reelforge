#!/usr/bin/env bash
# ReelForge installer for macOS and Linux. It installs anything missing (FFmpeg, Node.js, Python),
# then the Python and Node packages, a headless Chromium, the free voice model and the caption fonts.
# Safe to run again: finished steps are skipped.     ./install.sh            (add --no-system to skip system packages)
# Optional: ./install.sh --expressive-voice adds the expressive voice (Chatterbox, MIT, about 4.5 GB with PyTorch).
set -euo pipefail
cd "$(dirname "$0")"
say()  { printf '\n\033[1;35m▸ %s\033[0m\n' "$*"; }
ok()   { printf '  \033[32m✓\033[0m %s\n' "$*"; }
die()  { printf '\n\033[1;31m✗ %s\033[0m\n  Help: docs/INSTALL.md\n' "$*"; exit 1; }
have() { command -v "$1" >/dev/null 2>&1; }
OS="$(uname -s)"; AUTO=1; EXPRESSIVE=0
for a in "$@"; do case "$a" in --no-system) AUTO=0;; --expressive-voice) EXPRESSIVE=1;; esac; done
SUDO=""; [ "$(id -u)" -ne 0 ] && have sudo && SUDO="sudo"

find_python() {
  for c in python3.12 python3.11 python3.13 python3.10 python3; do
    if have "$c" && "$c" -c 'import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)' 2>/dev/null; then echo "$c"; return; fi
  done
  for c in /opt/homebrew/bin/python3.12 /usr/local/bin/python3.12; do [ -x "$c" ] && { echo "$c"; return; }; done
}
node_ok() { have node && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 18 ]; }

# ---------------------------------------------------------------- system tools
say "Checking FFmpeg, Node.js and Python"
NEED=()
have ffmpeg && have ffprobe || NEED+=(ffmpeg)
node_ok || NEED+=(node)
[ -n "$(find_python)" ] || NEED+=(python)
if [ ${#NEED[@]} -gt 0 ]; then
  [ $AUTO -eq 1 ] || die "Missing: ${NEED[*]}. Install them, or run ./install.sh without --no-system."
  say "Installing missing tools: ${NEED[*]}"
  if [ "$OS" = Darwin ]; then
    if ! have brew; then
      for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)"; done
    fi
    if ! have brew; then
      echo "  Homebrew (the Mac package manager) is needed. Installing it now; it may ask for your Mac password."
      /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
      for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)"; done
    fi
    have brew || die "Homebrew could not be installed. See https://brew.sh"
    PKGS=(); for n in "${NEED[@]}"; do case $n in ffmpeg) PKGS+=(ffmpeg);; node) PKGS+=(node);; python) PKGS+=(python@3.12);; esac; done
    brew install "${PKGS[@]}"
  elif have apt-get; then
    $SUDO apt-get update -y
    PKGS=(); for n in "${NEED[@]}"; do case $n in ffmpeg) PKGS+=(ffmpeg);; node) PKGS+=(nodejs npm);; python) PKGS+=(python3 python3-venv python3-pip);; esac; done
    $SUDO apt-get install -y "${PKGS[@]}"
  elif have dnf; then
    PKGS=(); for n in "${NEED[@]}"; do case $n in ffmpeg) PKGS+=(ffmpeg-free);; node) PKGS+=(nodejs npm);; python) PKGS+=(python3);; esac; done
    $SUDO dnf install -y "${PKGS[@]}"
  elif have pacman; then
    PKGS=(); for n in "${NEED[@]}"; do case $n in ffmpeg) PKGS+=(ffmpeg);; node) PKGS+=(nodejs npm);; python) PKGS+=(python);; esac; done
    $SUDO pacman -Sy --noconfirm "${PKGS[@]}"
  else
    die "Please install ${NEED[*]} with your package manager, then run ./install.sh again."
  fi
fi
have ffmpeg && have ffprobe || die "FFmpeg is still missing."
node_ok || die "Node.js 18 or newer is needed (you have $(node -v 2>/dev/null || echo none)). Get it from https://nodejs.org"
PY="$(find_python)"; [ -n "$PY" ] || die "Python 3.10 - 3.13 is needed (Python 3.14 is not supported yet by the voice library)."
# Debian/Ubuntu: venv needs the python3-venv package
if ! "$PY" -c 'import venv, ensurepip' 2>/dev/null; then
  [ $AUTO -eq 1 ] && have apt-get && $SUDO apt-get install -y python3-venv || die "Python venv support is missing (Ubuntu: sudo apt install python3-venv)."
fi
ok "ffmpeg   $(ffmpeg -version | head -1 | cut -d' ' -f3)"
ok "node     $(node -v)"
ok "python   $($PY --version | cut -d' ' -f2)"

# ---------------------------------------------------------------- packages
say "Python packages (voice + caption timing)"
[ -x .venv/bin/python ] || "$PY" -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q -r requirements.txt
ok "installed into .venv"

say "Node packages + headless Chromium (draws the frames)"
npm install --no-audit --no-fund --loglevel=error
if [ "$OS" = Linux ] && [ $AUTO -eq 1 ]; then npx --yes playwright install --with-deps chromium; else npx --yes playwright install chromium; fi
ok "Chromium ready"

# ---------------------------------------------------------------- models + fonts
say "Voice model (Kokoro-82M, Apache-2.0, about 350 MB, downloaded once)"
mkdir -p models
KURL=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
# download with retries: networks drop, and curl's own --retry does not cover a refused connection
dl() {  # dl URL FILE
  local i
  for i in 1 2 3 4 5; do
    curl -fL --connect-timeout 20 --retry 3 --retry-delay 2 -C - -o "$2" "$1" && return 0
    curl -fL --connect-timeout 20 -o "$2" "$1" && return 0     # if the server cannot resume
    echo "  Download failed (try $i of 5), retrying in $((i * 5)) s..."; sleep $((i * 5))
  done
  return 1
}
sha() { if have shasum; then shasum -a 256 "$1" | cut -d' ' -f1; else sha256sum "$1" | cut -d' ' -f1; fi; }
fetch() {
  local f="models/$1"
  if [ -s "$f" ] && [ "$(sha "$f")" = "$2" ]; then ok "$1 (already here)"; return; fi
  if [ -n "${MODELS_FROM:-}" ] && [ -s "$MODELS_FROM/$1" ]; then cp "$MODELS_FROM/$1" "$f"
  else dl "${3:-$KURL/$1}" "$f" || die "Could not download $1. Check your internet connection and run ./install.sh again."; fi
  [ "$(sha "$f")" = "$2" ] || { rm -f "$f"; die "$1 did not download correctly; run ./install.sh again"; }
  ok "$1"
}
fetch kokoro-v1.0.onnx 7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5
fetch voices-v1.0.bin  bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d

say "Natural Urdu voice (Matcha-TTS + Vocos, Apache-2.0, 66 MB)"
mkdir -p models/urdu
UURL=https://huggingface.co/riddleswan/urdu-voice/resolve/987b4fe7498e7916a4fac53d42aaed9fd8c389ad
fetch urdu/matcha_tts.wfp16.onnx 84a63056f34f63f219806f1ab6be93533a7e42641d16b5b4bdcd09408c041425 "$UURL/matcha_tts.wfp16.onnx"
fetch urdu/vocos.wfp16.onnx      860562573af86b75e5f18a4023ea4902f272321ef4ae079595d8230c2a87b7a3 "$UURL/vocos.wfp16.onnx"
fetch urdu/vocab.json            9688b078b253d6c3d5a9850501c9261f5647590062e07533cf95f5bd9c9ed0e7 "$UURL/vocab.json"

say "Fonts for Hindi and Urdu captions (Google Noto, OFL)"
GF=https://github.com/google/fonts/raw/main/ofl
font() { if [ -s "engine/fonts/$1" ]; then ok "$1"; else dl "$2" "engine/fonts/$1" 2>/dev/null || die "Could not download the font $1. Run ./install.sh again."; ok "$1"; fi; }
font NotoSansDevanagari.ttf "$GF/notosansdevanagari/NotoSansDevanagari%5Bwdth,wght%5D.ttf"
font NotoNastaliqUrdu.ttf   "$GF/notonastaliqurdu/NotoNastaliqUrdu%5Bwght%5D.ttf"
[ "$OS" = Darwin ] || font NotoColorEmoji.ttf "$GF/notocoloremoji/NotoColorEmoji-Regular.ttf"

if [ $EXPRESSIVE -eq 1 ]; then
  say "Expressive voice (Chatterbox Multilingual, MIT): PyTorch and a 3 GB model, this takes a while"
  PYX="$(find_python)"
  [ -x .venv-expressive/bin/python ] || "$PYX" -m venv .venv-expressive
  .venv-expressive/bin/python -m pip install -q --upgrade pip
  .venv-expressive/bin/python -m pip install -q "chatterbox-tts==0.1.7" "setuptools<80" soundfile || die "Could not install the expressive voice."
  .venv-expressive/bin/python natural_voice.py --download || die "Could not download the expressive voice model. Run ./install.sh --expressive-voice again."
  ok "expressive voice"
fi

chmod +x start.sh
say "ReelForge is installed. Start it with:  ./start.sh"

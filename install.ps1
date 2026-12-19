# ReelForge installer for Windows 10/11 (PowerShell). Double-click install.bat, or run:
#   powershell -ExecutionPolicy Bypass -File install.ps1
# It installs anything missing (Python 3.12, Node.js LTS, FFmpeg) with winget, then the Python and Node packages,
# a headless Chromium, the free voice model and the caption fonts. Safe to run again.
# Optional: install.ps1 -ExpressiveVoice adds the expressive voice (Chatterbox, MIT, about 4.5 GB with PyTorch).
param([switch]$ExpressiveVoice)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'   # makes Invoke-WebRequest much faster
Set-Location -LiteralPath $PSScriptRoot
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Say($m)  { Write-Host "`n> $m" -ForegroundColor Magenta }
function Ok($m)   { Write-Host "  OK  $m" -ForegroundColor Green }
function Die($m)  { Write-Host "`nX  $m`n   Help: docs\INSTALL.md" -ForegroundColor Red; exit 1 }
function Have($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}
function Winget-Install($id, $name) {
  if (-not (Have 'winget')) { Die "winget is not available, so $name cannot be installed automatically. Install 'App Installer' from the Microsoft Store, or install $name yourself (see docs\INSTALL.md)." }
  Say "Installing $name (winget)"
  winget install --id $id -e --silent --accept-source-agreements --accept-package-agreements
  Refresh-Path
}
function Find-Python {
  foreach ($v in '3.12', '3.11', '3.13', '3.10') {
    if (Have 'py') { try { $p = & py "-$v" -c "import sys; print(sys.executable)" 2>$null; if ($LASTEXITCODE -eq 0 -and $p) { return $p.Trim() } } catch {} }
  }
  foreach ($c in 'python', 'python3') {
    if (Have $c) {
      try {
        $p = & $c -c "import sys; print(sys.executable if (3,10) <= sys.version_info[:2] <= (3,13) else '')" 2>$null
        if ($LASTEXITCODE -eq 0 -and $p -and $p.Trim() -and ($p -notmatch 'WindowsApps')) { return $p.Trim() }
      } catch {}
    }
  }
  return $null
}
function Node-Ok { if (-not (Have 'node')) { return $false }; try { return ([int]((node -p "process.versions.node.split('.')[0]").Trim()) -ge 18) } catch { return $false } }

# ---------------------------------------------------------------- system tools
Say 'Checking FFmpeg, Node.js and Python'
if (-not (Have 'ffmpeg') -or -not (Have 'ffprobe')) { Winget-Install 'Gyan.FFmpeg' 'FFmpeg' }
if (-not (Node-Ok)) { Winget-Install 'OpenJS.NodeJS.LTS' 'Node.js LTS' }
$py = Find-Python
if (-not $py) { Winget-Install 'Python.Python.3.12' 'Python 3.12'; $py = Find-Python }
if (-not (Have 'ffmpeg')) { Die 'FFmpeg is still not found. Close this window, open a new one and run install.bat again (Windows needs a new window to see new programs).' }
if (-not (Node-Ok)) { Die 'Node.js 18+ is still not found. Open a new window and run install.bat again.' }
if (-not $py) { Die 'Python 3.10 - 3.13 is still not found. Open a new window and run install.bat again.' }
Ok ("ffmpeg   " + ((ffmpeg -version | Select-Object -First 1) -split ' ')[2])
Ok ("node     " + (node -v))
Ok ("python   $py")

# ---------------------------------------------------------------- packages
Say 'Python packages (voice + caption timing)'
$vpy = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $vpy)) { & $py -m venv .venv; if ($LASTEXITCODE) { Die 'Could not create the Python environment (.venv).' } }
& $vpy -m pip install -q --upgrade pip
& $vpy -m pip install -q -r requirements.txt
if ($LASTEXITCODE) { Die 'Installing the Python packages failed (see the messages above).' }
Ok 'installed into .venv'

Say 'Node packages + headless Chromium (draws the frames)'
npm install --no-audit --no-fund --loglevel=error
if ($LASTEXITCODE) { Die 'npm install failed.' }
npx --yes playwright install chromium
if ($LASTEXITCODE) { Die 'Downloading Chromium failed.' }
Ok 'Chromium ready'

# ---------------------------------------------------------------- models + fonts
Say 'Voice model (Kokoro-82M, Apache-2.0, about 350 MB, downloaded once)'
function Download($url, $out) {   # networks drop: try 5 times before giving up
  for ($i = 1; $i -le 5; $i++) {
    try { Invoke-WebRequest -Uri $url -OutFile $out -UseBasicParsing; return }
    catch { Write-Host "  Download failed (try $i of 5), retrying in $($i * 5) s..."; Start-Sleep -Seconds ($i * 5) }
  }
  Die "Could not download $url. Check your internet connection and run install.bat again."
}
New-Item -ItemType Directory -Force -Path models | Out-Null
$kurl = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0'
function Fetch($name, $sha, $url) {
  $f = Join-Path 'models' $name
  if ((Test-Path $f) -and ((Get-FileHash $f -Algorithm SHA256).Hash -eq $sha)) { Ok "$name (already here)"; return }
  if (-not $url) { $url = "$kurl/$name" }
  Download $url $f
  if ((Get-FileHash $f -Algorithm SHA256).Hash -ne $sha) { Remove-Item $f -Force; Die "$name did not download correctly; run install.bat again." }
  Ok $name
}
Fetch 'kokoro-v1.0.onnx' '7D5DF8ECF7D4B1878015A32686053FD0EEBE2BC377234608764CC0EF3636A6C5'
Fetch 'voices-v1.0.bin'  'BCA610B8308E8D99F32E6FE4197E7EC01679264EFED0CAC9140FE9C29F1FBF7D'

Say 'Natural Urdu voice (Matcha-TTS + Vocos, Apache-2.0, 66 MB)'
New-Item -ItemType Directory -Force -Path 'models\urdu' | Out-Null
$uurl = 'https://huggingface.co/riddleswan/urdu-voice/resolve/987b4fe7498e7916a4fac53d42aaed9fd8c389ad'
Fetch 'urdu\matcha_tts.wfp16.onnx' '84A63056F34F63F219806F1AB6BE93533A7E42641D16B5B4BDCD09408C041425' "$uurl/matcha_tts.wfp16.onnx"
Fetch 'urdu\vocos.wfp16.onnx'      '860562573AF86B75E5F18A4023EA4902F272321EF4AE079595D8230C2A87B7A3' "$uurl/vocos.wfp16.onnx"
Fetch 'urdu\vocab.json'            '9688B078B253D6C3D5A9850501C9261F5647590062E07533CF95F5BD9C9ED0E7' "$uurl/vocab.json"

Say 'Fonts for Hindi and Urdu captions (Google Noto, OFL)'
$gf = 'https://github.com/google/fonts/raw/main/ofl'
function Font($name, $url) {
  $f = Join-Path 'engine\fonts' $name
  if (-not (Test-Path $f)) { Download $url $f }
  Ok $name
}
Font 'NotoSansDevanagari.ttf' "$gf/notosansdevanagari/NotoSansDevanagari%5Bwdth,wght%5D.ttf"
Font 'NotoNastaliqUrdu.ttf'   "$gf/notonastaliqurdu/NotoNastaliqUrdu%5Bwght%5D.ttf"

if ($ExpressiveVoice) {
  Say 'Expressive voice (Chatterbox Multilingual, MIT): PyTorch and a 3 GB model, this takes a while'
  $xpy = Join-Path $PSScriptRoot '.venv-expressive\Scripts\python.exe'
  if (-not (Test-Path $xpy)) { & $py -m venv .venv-expressive; if ($LASTEXITCODE) { Die 'Could not create .venv-expressive.' } }
  & $xpy -m pip install -q --upgrade pip
  & $xpy -m pip install -q 'chatterbox-tts==0.1.7' 'setuptools<80' soundfile; if ($LASTEXITCODE) { Die 'Could not install the expressive voice.' }
  & $xpy natural_voice.py --download; if ($LASTEXITCODE) { Die 'Could not download the expressive voice model. Run install.ps1 -ExpressiveVoice again.' }
  Ok 'expressive voice'
}

Say 'ReelForge is installed. Start it by double-clicking start.bat'

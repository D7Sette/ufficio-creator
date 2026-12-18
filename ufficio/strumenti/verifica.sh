#!/usr/bin/env bash
# Controlla che gli strumenti dell'ufficio siano installati e funzionanti.
QUI="$(cd "$(dirname "$0")" && pwd)"
PY="$HOME/.ufficio-creator/bin/python"; [ -x "$PY" ] || PY=python3
ok(){ printf "  OK   %s\n" "$1"; }; ko(){ printf "  MANCA %s -> %s\n" "$1" "$2"; ERR=1; }
ERR=0
echo "Controllo strumenti dell'Ufficio Creator"
command -v ffmpeg >/dev/null && ok "ffmpeg" || ko "ffmpeg" "brew install ffmpeg"
"$PY" -c "import PIL" 2>/dev/null && ok "Pillow (thumbnail)" || ko "Pillow" "./installa.sh"
"$PY" -c "import faster_whisper" 2>/dev/null && ok "faster-whisper (trascrizioni)" || ko "faster-whisper" "./installa.sh"
command -v auto-editor >/dev/null && ok "auto-editor (tagli silenzi)" || ko "auto-editor" "./installa.sh"
[ -d "/Applications/DaVinci Resolve" ] && ok "DaVinci Resolve" || ko "DaVinci Resolve" "scaricalo gratis da blackmagicdesign.com/products/davinciresolve"
command -v claude >/dev/null && ok "Claude Code" || echo "  INFO Claude Code non trovato: va bene se usi Claude Desktop"
[ $ERR -eq 0 ] && echo "Tutto pronto." || echo "Sistema le voci mancanti e rilancia."

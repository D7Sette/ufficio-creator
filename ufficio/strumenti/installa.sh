#!/usr/bin/env bash
# Installa gli strumenti gratuiti dell'Ufficio Creator su Mac.
# Uso: ./installa.sh   (una volta sola; ci vogliono 5-10 minuti)
set -euo pipefail
QUI="$(cd "$(dirname "$0")" && pwd)"
echo "1/4 Homebrew"
if ! command -v brew >/dev/null; then
  echo "Homebrew non c'e'. Installalo da https://brew.sh (un comando nel Terminale), poi rilancia questo script."
  exit 1
fi
echo "2/4 ffmpeg e Python"
brew list ffmpeg >/dev/null 2>&1 || brew install ffmpeg
# Il Python del Mac e' il 3.9: troppo vecchio. Usiamo sempre il 3.12 di Homebrew.
brew list python@3.12 >/dev/null 2>&1 || brew install python@3.12
PY="$(brew --prefix python@3.12)/bin/python3.12"
echo "3/4 Ambiente Python dell'ufficio in ~/.ufficio-creator"
# se esiste un ambiente fatto con un altro Python, lo rifacciamo da capo
if [ -x "$HOME/.ufficio-creator/bin/python" ] && ! "$HOME/.ufficio-creator/bin/python" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))'; then
  echo "   L'ambiente esistente usa un altro Python: lo ricreo con il 3.12"
  "$PY" -m venv --clear "$HOME/.ufficio-creator"
else
  "$PY" -m venv "$HOME/.ufficio-creator"
fi
"$HOME/.ufficio-creator/bin/pip" install --upgrade pip >/dev/null
"$HOME/.ufficio-creator/bin/pip" install -r "$QUI/requirements.txt"
echo "4/4 Comando 'ufficio'"
LINEA="export PATH=\"$HOME/.ufficio-creator/bin:$QUI:\$PATH\""
grep -qF "$LINEA" "$HOME/.zshrc" 2>/dev/null || echo "$LINEA" >> "$HOME/.zshrc"
chmod +x "$QUI"/*.sh "$QUI"/*.py
echo
echo "Fatto. Chiudi e riapri il Terminale, poi prova:  verifica.sh"

#!/usr/bin/env bash
# Toglie i silenzi da un girato e crea una timeline per DaVinci Resolve (anche gratuito).
# Usa auto-editor (gratuito). Risultato: <nome>_senza_silenzi.fcpxml accanto al file.
# In Resolve: File > Import > Timeline... e scegli il .fcpxml.
#
# Uso:  ./tagli_silenzi.sh 02_girato/A001.mp4 [soglia%] [margine]
#   soglia%  sotto questo volume e' silenzio (default 4%; alza a 6-8% se c'e' rumore di fondo)
#   margine  aria lasciata prima/dopo ogni frase (default 0.2s; 0.1s = ritmo serrato "jump cut")
set -euo pipefail
[ $# -ge 1 ] || { sed -n '2,9p' "$0"; exit 1; }
SORGENTE="$1"; SOGLIA="${2:-4}"; MARGINE="${3:-0.2s}"
command -v auto-editor >/dev/null || { echo "ERRORE: manca auto-editor. Esegui: pip install auto-editor"; exit 1; }
USCITA="${SORGENTE%.*}_senza_silenzi.fcpxml"
auto-editor "$SORGENTE" --edit "audio:${SOGLIA}%" --margin "$MARGINE" --export resolve -o "$USCITA"
echo "Timeline creata: $USCITA"
echo "Importala in Resolve con File > Import > Timeline..."

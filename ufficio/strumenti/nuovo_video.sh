#!/usr/bin/env bash
# Crea la cartella di un nuovo video copiando il modello dell'ufficio.
# Uso:  ./nuovo_video.sh "titolo provvisorio" [cartella-canale]
# Esempio: ./nuovo_video.sh "microfono economico vs costoso" ~/DamianoSette/video
set -euo pipefail
[ $# -ge 1 ] || { sed -n '2,4p' "$0"; exit 1; }
QUI="$(cd "$(dirname "$0")" && pwd)"
MODELLO="$QUI/../modelli/video"
DEST="${2:-$HOME/UfficioCreator/video}"
mkdir -p "$DEST"
ANNO="$(date +%Y)"
N=$(find "$DEST" -maxdepth 1 -type d -name "VIDEO-$ANNO-*" | wc -l | tr -d ' ')
NUM=$(printf "%03d" $((N + 1)))
SLUG=$(echo "$1" | iconv -f utf-8 -t ascii//TRANSLIT 2>/dev/null | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-|-$//g' | cut -c1-40)
ID="VIDEO-$ANNO-$NUM"
CARTELLA="$DEST/${ID}_$SLUG"
cp -R "$MODELLO" "$CARTELLA"
TITOLO_SED=$(printf '%s' "$1" | sed 's/[\/&|]/\\&/g')
grep -rl "VIDEO-AAAA-NNN" "$CARTELLA" | while IFS= read -r f; do
  sed -i.bak "s|VIDEO-AAAA-NNN|$ID|g; s|TITOLO-PROVVISORIO|$TITOLO_SED|g" "$f" && rm -f "$f.bak"
done
echo "Creato: $CARTELLA"
echo "Prossimo passo: apri Claude in questa cartella e scrivi \"Direttore, nuovo video: $1\""

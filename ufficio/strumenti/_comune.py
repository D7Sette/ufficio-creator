"""Funzioni condivise dagli strumenti dell'Ufficio Creator."""
import json
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

FPS_NOTI = {
    "23.976": (24000, 1001), "24": (24, 1), "25": (25, 1), "29.97": (30000, 1001),
    "30": (30, 1), "50": (50, 1), "59.94": (60000, 1001), "60": (60, 1),
}


def errore(msg: str, codice: int = 1):
    print(f"ERRORE: {msg}", file=sys.stderr)
    sys.exit(codice)


def richiedi(programma: str):
    if shutil.which(programma) is None:
        errore(f"'{programma}' non trovato. Su Mac installalo con: brew install ffmpeg")


def fps_razionale(fps) -> Fraction:
    chiave = str(fps).rstrip("0").rstrip(".") if "." in str(fps) else str(fps)
    if chiave in FPS_NOTI:
        n, d = FPS_NOTI[chiave]
        return Fraction(n, d)
    return Fraction(str(fps)).limit_denominator(1001)


def sonda(percorso: Path) -> dict:
    """Restituisce durata (s), fps, larghezza, altezza e presenza audio/video."""
    richiedi("ffprobe")
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(percorso)],
        capture_output=True, text=True,
    )
    if out.returncode != 0:
        errore(f"ffprobe non riesce a leggere {percorso}: {out.stderr.strip()}")
    dati = json.loads(out.stdout)
    info = {"durata": float(dati.get("format", {}).get("duration", 0) or 0),
            "video": False, "audio": False, "canali": 0,
            "larghezza": None, "altezza": None, "fps": None}
    for s in dati.get("streams", []):
        if s.get("codec_type") == "video" and not info["video"]:
            info["video"] = True
            info["larghezza"], info["altezza"] = s.get("width"), s.get("height")
            r = s.get("avg_frame_rate") or s.get("r_frame_rate") or "0/1"
            n, d = r.split("/")
            info["fps"] = float(n) / float(d) if float(d) else None
        if s.get("codec_type") == "audio" and not info["audio"]:
            info["audio"] = True
            info["canali"] = int(s.get("channels") or 2)
    return info


def secondi_a_tc(sec: float, fps: Fraction) -> str:
    """Timecode non-drop HH:MM:SS:FF."""
    base = round(float(fps))
    fotogrammi = round(sec * float(fps))
    ff = fotogrammi % base
    tot = fotogrammi // base
    return f"{tot // 3600:02d}:{tot // 60 % 60:02d}:{tot % 60:02d}:{ff:02d}"


def tc_breve(sec: float) -> str:
    m, s = divmod(sec, 60)
    return f"{int(m):02d}:{s:04.1f}"

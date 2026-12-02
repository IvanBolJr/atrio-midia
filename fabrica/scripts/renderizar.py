"""Renderiza o vídeo final e ajusta o volume ao padrão das redes (-14 LUFS).

Uso: python scripts/renderizar.py public/NOME/timeline.json [--rascunho]
Saída: saida/NOME.mp4 e saida/NOME-capa.jpg (capa para o Instagram/YouTube)
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
WIN = sys.platform == "win32"


def run(cmd):
    print("$", " ".join(cmd))
    r = subprocess.run(cmd, cwd=RAIZ, shell=WIN)
    if r.returncode:
        sys.exit(f"falhou: {' '.join(cmd[:3])}")


def chrome():
    if sys.platform.startswith("linux"):
        for c in ("/usr/bin/google-chrome", "/usr/bin/chromium"):
            if Path(c).exists():
                return [f"--browser-executable={c}"]
    return []


def ffmpeg():
    return ["ffmpeg"] if shutil.which("ffmpeg") else ["npx", "remotion", "ffmpeg"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("timeline")
    ap.add_argument("--rascunho", action="store_true", help="metade da resolução, mais rápido")
    a = ap.parse_args()
    tl = json.loads(Path(a.timeline).read_text(encoding="utf-8"))
    nome = tl["slug"]
    (RAIZ / "saida").mkdir(exist_ok=True)
    bruto = RAIZ / "saida" / f"{nome}.tmp.mp4"
    final = RAIZ / "saida" / (f"{nome}-rascunho.mp4" if a.rascunho else f"{nome}.mp4")
    nucleos = max(1, (os.cpu_count() or 2) - 1)
    run(["npx", "remotion", "render", "src/index.js", "Video", str(bruto), f"--props={a.timeline}", "--codec=h264",
         "--crf=12", "--x264-preset=slow", "--image-format=png", "--pixel-format=yuv420p", "--audio-codec=aac", f"--concurrency={nucleos}"]
        + (["--scale=0.5"] if a.rascunho else []) + chrome())
    run(ffmpeg() + ["-v", "error", "-y", "-i", str(bruto), "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", str(final)])
    bruto.unlink()
    # capa: o fim da primeira cena (gancho completo)
    c0 = tl["cenas"][0]
    q = c0["dur"] - tl["T"] - 4
    run(["npx", "remotion", "still", "src/index.js", "Video", str(RAIZ / "saida" / f"{nome}-capa.jpg"), f"--frame={q}",
         f"--props={a.timeline}", "--image-format=jpeg"] + chrome())
    print("\npronto:", final)
    if not a.rascunho:
        run([sys.executable, "scripts/qa.py", str(final)])

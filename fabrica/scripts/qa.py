"""Portão de qualidade: confere o MP4 final antes de publicar.

Uso: python scripts/qa.py saida/NOME.mp4
Sai com código 1 se algo estiver fora do padrão do Instagram Reels (a rotina não deve agendar nesse caso).
Confere: resolução 1080x1920, 30 fps, h264 + aac, duração de 15 a 90 s, tamanho, volume (-14 LUFS ±2),
pico, trecho sem som no meio, capa ao lado do vídeo.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def ff(*a):
    exe = shutil.which("ffmpeg") or "ffmpeg"
    return subprocess.run([exe, "-hide_banner", *a], capture_output=True, text=True)


def probe(p):
    exe = shutil.which("ffprobe") or "ffprobe"
    r = subprocess.run([exe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(p)],
                       capture_output=True, text=True)
    return json.loads(r.stdout)


def main(p):
    p = Path(p)
    erros, avisos = [], []
    if not p.exists():
        sys.exit(f"QA: arquivo não existe: {p}")
    info = probe(p)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    mb = p.stat().st_size / 1e6

    if not v:
        erros.append("sem vídeo")
    else:
        if (v["width"], v["height"]) != (1080, 1920):
            erros.append(f"resolução {v['width']}x{v['height']} (esperado 1080x1920)")
        num, den = (int(x) for x in v["r_frame_rate"].split("/"))
        if abs(num / den - 30) > 0.5:
            erros.append(f"{num / den:.1f} fps (esperado 30)")
        if v["codec_name"] != "h264":
            erros.append(f"codec de vídeo {v['codec_name']} (esperado h264)")
        if v.get("pix_fmt") != "yuv420p":
            erros.append(f"pix_fmt {v.get('pix_fmt')} (esperado yuv420p)")
    if not a:
        erros.append("sem áudio")
    elif a["codec_name"] != "aac":
        erros.append(f"codec de áudio {a['codec_name']} (esperado aac)")
    if not 15 <= dur <= 90:
        erros.append(f"duração {dur:.1f}s fora de 15 a 90 s")
    elif dur > 45:
        avisos.append(f"duração {dur:.1f}s (ideal até 45 s)")
    if mb > 90:
        erros.append(f"{mb:.0f} MB (limite prático 90 MB)")

    # volume
    r = ff("-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-")
    m = re.findall(r"I:\s+(-?\d+\.?\d*) LUFS", r.stderr)
    pk = re.findall(r"Peak:\s+(-?\d+\.?\d*) dBFS", r.stderr)
    if m:
        lufs = float(m[-1])
        if not -16 <= lufs <= -12:
            erros.append(f"volume {lufs} LUFS (esperado -14 ±2)")
    else:
        erros.append("não consegui medir o volume")
    if pk and float(pk[-1]) > -0.5:
        erros.append(f"pico {pk[-1]} dBFS (estoura)")

    # silêncio no meio (voz some?)
    r = ff("-i", str(p), "-af", "silencedetect=noise=-45dB:d=2.5", "-f", "null", "-")
    sil = re.findall(r"silence_start: ([\d.]+)", r.stderr)
    sil = [float(x) for x in sil if 1 < float(x) < dur - 3]
    if sil:
        erros.append(f"trecho sem áudio em {sil[0]:.1f}s")

    capa = p.with_name(p.stem + "-capa.jpg")
    if not capa.exists():
        erros.append("capa JPG ausente")

    print(f"QA {p.name}: {dur:.1f}s, {mb:.1f} MB" + (f", {lufs} LUFS" if m else ""))
    for x in avisos:
        print("  aviso:", x)
    for x in erros:
        print("  ERRO:", x)
    if erros:
        sys.exit(1)
    print("  aprovado")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])

"""Controle de qualidade antes do render final.

  python scripts/conferir.py public/NOME/timeline.json roteiros/NOME.json [--whisper]

1) Quadros-chave: renderiza 1 quadro por batida/cena com as áreas seguras desenhadas e
   monta saida/NOME-quadros.jpg para revisar o layout (texto fora da área segura = problema).
2) Com --whisper: transcreve a narração de cada cena e aponta palavras que a voz errou,
   e confere se cada batida {n} cai na palavra certa.
"""
import argparse
import json
import re
import subprocess
import sys
import unicodedata
import urllib.request
import tarfile
from pathlib import Path

import numpy as np
import soundfile as sf

RAIZ = Path(__file__).resolve().parent.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(RAIZ / "scripts"))
from montar import frases, limpar_marcas, texto_falado, areas_px  # noqa: E402

WHISPER_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-whisper-small.tar.bz2"


def npx(args):
    return subprocess.run(["npx", "remotion"] + args, cwd=RAIZ, shell=sys.platform == "win32", capture_output=True, text=True)


def chrome_args():
    import shutil
    for c in ("/usr/bin/google-chrome", "/usr/bin/chromium"):
        if Path(c).exists() and sys.platform.startswith("linux"):
            return [f"--browser-executable={c}"]
    return []


def quadros(tl_path, tl):
    from PIL import Image, ImageDraw
    pasta = RAIZ / "saida" / f"{tl['slug']}-quadros"
    pasta.mkdir(parents=True, exist_ok=True)
    alvos = []
    for i, c in enumerate(tl["cenas"]):
        fim = c["inicio"] + c["dur"] - tl["T"] - 3
        pts = [c["inicio"] + b + 20 for b in c["beats"]] or [c["inicio"] + c["dur"] // 2]
        pts.append(fim)
        alvos += [(i, min(p, fim)) for p in pts]
    print("empacotando o projeto (uma vez)...")
    r = npx(["bundle", "src/index.js", "--out-dir", "build", "--public-dir", "public"])
    if r.returncode:
        print(r.stdout[-1500:], r.stderr[-1500:])
        sys.exit("erro no bundle")
    imgs = []
    for i, q in alvos:
        out = pasta / f"c{i}_{q}.jpg"
        r = npx(["still", "build", "Video", str(out), f"--frame={q}", f"--props={tl_path}", "--image-format=jpeg"] + chrome_args())
        if r.returncode:
            print(r.stdout[-800:], r.stderr[-800:])
            sys.exit("erro ao gerar quadro")
        im = Image.open(out).convert("RGB")
        A = areas_px(tl["formato"], tl["width"], tl["height"], tl.get("anuncio", False))
        d = ImageDraw.Draw(im)
        d.rectangle([A["left"], A["top"], tl["width"] - A["right"], tl["height"] - A["bottom_ui"]], outline=(0, 255, 120), width=4)
        d.text((20, 20), f"cena {i}  q{q}", fill=(0, 255, 120))
        imgs.append(im)
    w = 360
    th = [im.resize((w, int(im.height * w / im.width))) for im in imgs]
    cols = min(6, len(th))
    rows = (len(th) + cols - 1) // cols
    folha = Image.new("RGB", (cols * w, rows * th[0].height), (30, 30, 30))
    for k, im in enumerate(th):
        folha.paste(im, ((k % cols) * w, (k // cols) * th[0].height))
    dest = RAIZ / "saida" / f"{tl['slug']}-quadros.jpg"
    folha.save(dest, quality=85)
    print("folha de quadros:", dest, "(retângulo verde = área segura)")


def whisper():
    import sherpa_onnx
    d = RAIZ / "modelos" / "sherpa-onnx-whisper-small"
    if not d.exists():
        print("baixando Whisper (~600 MB, só na primeira vez)...")
        tmp = RAIZ / "modelos" / "w.tar.bz2"
        urllib.request.urlretrieve(WHISPER_URL, tmp)
        with tarfile.open(tmp) as t:
            t.extractall(RAIZ / "modelos")
        tmp.unlink()
    return sherpa_onnx.OfflineRecognizer.from_whisper(
        encoder=str(d / "small-encoder.int8.onnx"), decoder=str(d / "small-decoder.int8.onnx"),
        tokens=str(d / "small-tokens.txt"), language="pt", task="transcribe", num_threads=4)


def por_extenso(s):
    try:
        from num2words import num2words
        return re.sub(r"\d+", lambda m: " " + num2words(int(m.group()), lang="pt_BR") + " ", s)
    except ImportError:
        return s


def norm(s):
    s = unicodedata.normalize("NFKD", por_extenso(s).lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"[^\w ]", " ", s).split()


def transcrever(rec, x, sr):
    if x.ndim > 1:
        x = x.mean(1)
    if sr != 16000:
        x = np.interp(np.arange(0, len(x), sr / 16000), np.arange(len(x)), x)
        sr = 16000
    s = rec.create_stream()
    s.accept_waveform(sr, x.astype(np.float32))
    rec.decode_stream(s)
    return s.result.text.strip()


def checar_voz(tl, rot):
    rec = whisper()
    pron = rot.get("pronuncia", {})
    for i, (c, rc) in enumerate(zip(tl["cenas"], rot["cenas"])):
        if not c["voz"]:
            continue
        x, sr = sf.read(RAIZ / "public" / c["voz"])
        esperado = texto_falado(rc["fala"], pron)
        ouvido = transcrever(rec, x, sr)
        e, o = norm(esperado), set(norm(ouvido))
        faltando = [w for w in e if w not in o and not w.isdigit()]
        print(f"\ncena {i}: ouvido = {ouvido}")
        if faltando:
            print(f"   ATENÇÃO, palavras não reconhecidas: {faltando}  (talvez precise de 'pronuncia' no roteiro)")
        # batidas: o trecho logo após a batida deve começar com a palavra marcada
        marcas = re.findall(r"\{(\d+)\}\s*(\S+)", rc["fala"])
        for n, palavra in marcas:
            b = c["beats"][int(n) - 1] - c["vozQ"]
            a0 = max(0, int((b / tl["fps"] - 0.05) * sr))
            trecho = transcrever(rec, x[a0:a0 + int(1.6 * sr)], sr)
            alvo = norm(texto_falado(palavra, pron))[:1]
            ok = alvo and norm(trecho)[:2] and alvo[0] in norm(trecho)[:2]
            print(f"   batida {{{n}}} -> esperado '{palavra}', ouvido '{trecho[:40]}' {'OK' if ok else 'CONFERIR'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("timeline")
    ap.add_argument("roteiro")
    ap.add_argument("--whisper", action="store_true")
    ap.add_argument("--sem-quadros", action="store_true")
    a = ap.parse_args()
    tl = json.loads(Path(a.timeline).read_text(encoding="utf-8"))
    rot = json.loads(Path(a.roteiro).read_text(encoding="utf-8"))
    if not a.sem_quadros:
        quadros(a.timeline, tl)
    if a.whisper:
        checar_voz(tl, rot)

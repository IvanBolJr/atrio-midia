"""Transforma um roteiro (roteiros/NOME.json) em tudo que o Remotion precisa:
narração por cena, tempos de cada palavra (legendas), batidas {1} {2}... (sincronia
de animação com a fala), trilha, efeitos sonoros e public/NOME/timeline.json.

Uso: python scripts/montar.py roteiros/NOME.json [--motor auto|edge|kokoro]
"""
import argparse
import asyncio
import json
import re
import shutil
import sys
import unicodedata
import urllib.request
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import musica  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SR = 48000
FORMATOS = {"vertical": (1080, 1920), "horizontal": (1920, 1080), "quadrado": (1080, 1080), "feed": (1080, 1350)}
TEMA_PADRAO = {"fundo": "#0D1117", "fundo2": "#161B26", "texto": "#F4EFE6", "destaque": "#F2B544",
               "alerta": "#E5484D", "ok": "#3DD68C", "suave": "#8B93A5"}
KOKORO_URLS = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}
# efeitos automáticos por tipo de cena (um por batida)
SFX_AUTO = {"lista": "pop", "calendario": "tick", "numero": "riser", "comparacao": "pop", "cta": "ding",
            "grafico": "pop", "passos": "pop"}
MARCA_RE = re.compile(r"\{(\d+)\}")


def areas_px(formato, W, H, anuncio=False):
    """Zona segura da plataforma. Reels/TikTok orgânico: topo 270, base ~480, direita 120.
    Anúncio (Meta Ads): base 670."""
    if formato == "vertical":
        return {"top": 270, "left": 65, "right": 120, "bottom_ui": 670 if anuncio else 480}
    if formato == "horizontal":
        return {"top": 60, "left": 60, "right": 60, "bottom_ui": 60}
    return {"top": 60, "left": 60, "right": 60, "bottom_ui": 200}


# ---------------------------------------------------------------- texto
def limpar_marcas(s):
    return re.sub(r"\s+", " ", MARCA_RE.sub("", s)).strip()


PRONUNCIA_PADRAO = {"art.": "artigo", "arts.": "artigos", "§": "parágrafo", "nº": "número", "n.º": "número",
                    "inc.": "inciso", "STF": "ésse tê éfe", "STJ": "ésse tê jóta", "TJRS": "tê jóta érre ésse",
                    "OAB": "ó a bê", "INSS": "i ene ésse ésse", "x": "contra",
                    "DJEN": "dê jota é ene", "DJe": "dê jota é", "CPC": "cê pê cê", "CF": "cê éfe", "CC": "cê cê",
                    "CLT": "cê éle tê", "CNJ": "cê ene jota", "RPV": "érre pê vê", "TST": "tê ésse tê",
                    "TRF": "tê érre éfe", "TRT": "tê érre tê", "TJ": "tê jota", "MP": "ême pê", "LGPD": "éle gê pê dê",
                    "ADI": "a dê i", "ADPF": "a dê pê éfe", "REsp": "récurso especial", "AREsp": "agravo em récurso especial",
                    "RE": "récurso extraordinário", "HC": "agá cê", "MS": "mandado de segurança", "PGM": "pê gê ême",
                    "AGU": "a gê u", "PGFN": "pê gê éfe ene", "CDC": "cê dê cê"}


def _extenso(n, ordinal=False):
    try:
        from num2words import num2words
        return num2words(n, lang="pt_BR", to="ordinal" if ordinal else "cardinal").replace(",", "")
    except Exception:
        return str(n)


def numeros_por_extenso(s):
    """R$ 1.500,50 -> mil e quinhentos reais e cinquenta centavos; 30% -> trinta por cento;
    1º -> primeiro; 1.500 -> mil e quinhentos; 219 -> duzentos e dezenove."""
    def reais(m):
        inteiro = int(m.group(1).replace(".", ""))
        cent = int(m.group(2)) if m.group(2) else 0
        t = f"{_extenso(inteiro)} {'real' if inteiro == 1 else 'reais'}"
        return t + (f" e {_extenso(cent)} centavos" if cent else "")
    s = re.sub(r"R\$\s?(\d{1,3}(?:\.\d{3})*|\d+)(?:,(\d{2}))?", reais, s)
    s = re.sub(r"(\d+)(?:,(\d+))?\s?%", lambda m: _extenso(int(m.group(1))) + (f" vírgula {_extenso(int(m.group(2)))}" if m.group(2) else "") + " por cento", s)
    s = re.sub(r"(\d+)\s?[ºª°]", lambda m: _extenso(int(m.group(1)), True), s)
    s = re.sub(r"\d{1,3}(?:\.\d{3})+", lambda m: _extenso(int(m.group().replace(".", ""))), s)
    s = re.sub(r"\d+", lambda m: _extenso(int(m.group())), s)
    return s


def texto_falado(s, pronuncia):
    """Texto escrito (o que aparece na legenda) -> texto que a voz vai ler."""
    s = limpar_marcas(s).replace("*", "").replace("~", "")
    regras = {**PRONUNCIA_PADRAO, **pronuncia}
    for k, v in sorted(regras.items(), key=lambda kv: -len(kv[0])):
        s = re.sub(r"(?<![\w.])" + re.escape(k) + r"(?![\w])", v, s)
    s = s.replace("/", " ")
    return numeros_por_extenso(s)


def frases(fala):
    """Divide a fala em frases (fim em . ! ? … ; :), mantendo as marcas {n}."""
    # só quebra quando a próxima palavra começa com maiúscula (evita quebrar em "art. 219")
    partes = re.split(r"(?<=[.!?…;:])\s+(?=(?:\{\d+\}\s*)?[A-ZÁÉÍÓÚÂÊÔÃÕÀÇ])", fala.strip())
    return [p for p in partes if limpar_marcas(p)]


# ---------------------------------------------------------------- voz
def processar_voz(x, sr):
    """Passa-altas, presença e compressão leve: voz sintética soa mais 'de estúdio'."""
    x = sosfilt(butter(2, 75 / (sr / 2), btype="high", output="sos"), x)
    pres = sosfilt(butter(2, [2500 / (sr / 2), 5000 / (sr / 2)], btype="band", output="sos"), x)
    x = x + 0.25 * pres
    # compressor simples por envelope
    env = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, mode="same")) + 1e-6
    thr = 10 ** (-24 / 20)
    gain = np.where(env > thr, (thr / env) ** (1 - 1 / 2.5), 1.0)
    gain = np.convolve(gain, np.ones(240) / 240, mode="same")
    x = x * gain
    return x / (np.abs(x).max() + 1e-9) * 0.89


def reamostrar(x, sr_de, sr_para=SR):
    if sr_de == sr_para:
        return x
    n = int(len(x) * sr_para / sr_de)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)


def aparar(x, sr, limiar=0.01):
    """Corta silêncio do começo e do fim. Devolve (áudio, segundos cortados no começo)."""
    idx = np.where(np.abs(x) > limiar)[0]
    if len(idx) == 0:
        return x, 0.0
    a, b = max(0, idx[0] - int(0.02 * sr)), min(len(x), idx[-1] + int(0.06 * sr))
    return x[a:b], a / sr


class Kokoro:
    def __init__(self, voz, vel):
        from kokoro_onnx import Kokoro as K
        d = RAIZ / "modelos"
        d.mkdir(exist_ok=True)
        for nome, url in KOKORO_URLS.items():
            if not (d / nome).exists():
                print(f"baixando {nome} (primeira vez)...")
                urllib.request.urlretrieve(url, d / nome)
        self.k = K(str(d / "kokoro-v1.0.onnx"), str(d / "voices.bin"))
        self.voz, self.vel = voz, vel

    def falar(self, texto):
        s, sr = self.k.create(texto, voice=self.voz, speed=self.vel, lang="pt-br")
        return np.asarray(s, dtype=np.float64), sr, None


class Edge:
    """Vozes neurais da Microsoft (precisa de internet). Devolve tempos exatos de cada palavra."""

    def __init__(self, voz, vel):
        import edge_tts  # noqa: F401
        self.voz = voz
        pct = int(round((vel - 1) * 100))
        self.rate = f"{pct:+d}%"

    def falar(self, texto):
        import edge_tts
        import io

        async def run():
            c = edge_tts.Communicate(texto, self.voz, rate=self.rate, boundary="WordBoundary")
            audio, words = bytearray(), []
            async for ch in c.stream():
                if ch["type"] == "audio":
                    audio += ch["data"]
                elif ch["type"] == "WordBoundary":
                    words.append((ch["text"], ch["offset"] / 1e7, (ch["offset"] + ch["duration"]) / 1e7))
            return bytes(audio), words

        audio, words = asyncio.run(run())
        x, sr = decodificar_mp3(audio)
        return x, sr, words


def decodificar_mp3(b):
    import io
    import subprocess
    import tempfile
    try:
        x, sr = sf.read(io.BytesIO(b), dtype="float64")
    except Exception:
        with tempfile.TemporaryDirectory() as td:
            mp3, wav = Path(td) / "a.bin", Path(td) / "a.wav"
            mp3.write_bytes(b)
            subprocess.run(ffmpeg_cmd() + ["-v", "error", "-y", "-i", str(mp3), str(wav)], check=True, shell=sys.platform == "win32")
            x, sr = sf.read(wav, dtype="float64")
    if x.ndim > 1:
        x = x.mean(1)
    return x, sr


def decodificar_arquivo(caminho):
    try:
        x, sr = sf.read(caminho, dtype="float64")
        if x.ndim > 1:
            x = x.mean(1)
        return x, sr
    except Exception:
        return decodificar_mp3(Path(caminho).read_bytes())


def ffmpeg_cmd():
    if shutil.which("ffmpeg"):
        return ["ffmpeg"]
    return ["npx", "remotion", "ffmpeg"]


def escolher_motor(cfg, forcar):
    motor = forcar or cfg.get("motor", "auto")
    vel = cfg.get("velocidade", 1.05)
    if motor in ("auto", "edge"):
        try:
            e = Edge(cfg.get("edge", "pt-BR-AntonioNeural"), vel)
            e.falar("teste")
            print("voz: Microsoft", e.voz)
            return e
        except Exception as ex:
            if motor == "edge":
                raise
            print("edge-tts indisponível (", type(ex).__name__, ") -> usando Kokoro")
    k = Kokoro(cfg.get("kokoro", "pm_santa"), vel)
    print("voz: Kokoro", k.voz)
    return k


# ---------------------------------------------------------------- tempos
def pausas_internas(x, sr, minimo=0.07):
    """Silêncios internos (início, fim) em segundos, do mais longo ao mais curto."""
    hop = int(0.01 * sr)
    rms = np.sqrt(np.convolve(x ** 2, np.ones(hop * 2) / (hop * 2), mode="same"))[::hop]
    quieto = rms < max(0.012, rms.max() * 0.04)
    res, i = [], 0
    while i < len(quieto):
        if quieto[i]:
            j = i
            while j < len(quieto) and quieto[j]:
                j += 1
            if i > 0 and j < len(quieto) and (j - i) * 0.01 >= minimo:
                res.append((i * 0.01, j * 0.01))
            i = j
        else:
            i += 1
    return sorted(res, key=lambda p: -(p[1] - p[0]))


def alinhar_pausas(esperados, pausas, pular=0.35):
    """Casa cada fronteira de pontuação (tempo esperado) com no máximo um silêncio real, em ordem.
    Fronteiras sem silêncio próximo ficam sem âncora. Programação dinâmica."""
    K, J = len(esperados), len(pausas)
    INF = 1e9
    dp = [[INF] * (J + 1) for _ in range(K + 1)]
    de = [[None] * (J + 1) for _ in range(K + 1)]
    for j in range(J + 1):
        dp[0][j] = 0
    for k in range(K + 1):
        for j in range(J + 1):
            if dp[k][j] >= INF:
                continue
            if k < K and dp[k][j] + pular < dp[k + 1][j]:
                dp[k + 1][j], de[k + 1][j] = dp[k][j] + pular, (k, j, None)
            if j < J and dp[k][j] < dp[k][j + 1] and k > 0:
                dp[k][j + 1], de[k][j + 1] = dp[k][j], (k, j, None)
            if k < K and j < J:
                a, b = pausas[j]
                custo = abs((a + b) / 2 - esperados[k]) - 1.5 * (b - a)
                if dp[k][j] + custo < dp[k + 1][j + 1]:
                    dp[k + 1][j + 1], de[k + 1][j + 1] = dp[k][j] + custo, (k, j, j)
    j = min(range(J + 1), key=lambda jj: dp[K][jj])
    k, res = K, [None] * K
    while k > 0 and de[k][j]:
        pk, pj, m = de[k][j]
        if m is not None:
            res[pk] = pausas[m]
        k, j = pk, pj
    return res


def tempos_palavras(texto_escrito, dur, x, sr, palavras_edge, pronuncia):
    """Tempo (início, fim) de cada palavra escrita, em segundos relativos ao áudio.

    1) edge-tts: usa as fronteiras exatas quando a contagem de palavras bate;
    2) senão: casa a pontuação (, . : ;) com os silêncios reais do áudio e
       distribui as palavras de cada trecho pelo tamanho falado.
    """
    escritas = limpar_marcas(texto_escrito).split()
    peso = [max(1, len(texto_falado(w, pronuncia))) for w in escritas]
    if palavras_edge and len(palavras_edge) == len(escritas):
        return [(a, b) for _, a, b in palavras_edge]
    fronteiras = [i for i, w in enumerate(escritas[:-1]) if w.endswith((",", "—", "–", ".", "!", "?", "…", ";", ":"))]
    total = sum(peso)
    esperados = [sum(peso[: i + 1]) / total * dur for i in fronteiras]
    pausas = sorted(pausas_internas(x, sr, minimo=0.05))
    casadas = alinhar_pausas(esperados, pausas) if fronteiras else []
    # grupos de palavras entre âncoras
    grupos, ini, i0 = [], 0.0, 0
    for fi, p in zip(fronteiras, casadas):
        if p:
            grupos.append((list(range(i0, fi + 1)), ini, p[0]))
            ini, i0 = p[1], fi + 1
    grupos.append((list(range(i0, len(escritas))), ini, dur))
    out = [None] * len(escritas)
    for idx, a, b in grupos:
        tot = sum(peso[i] for i in idx) or 1
        t = a
        for i in idx:
            d = (b - a) * peso[i] / tot
            out[i] = (t, t + d)
            t += d
    return out


def posicao_marcas(fala_frase, tempos):
    """Marcas {n} -> tempo (s) relativo à frase: o início da palavra seguinte à marca."""
    res, idx_palavra = {}, 0
    for tok in re.split(r"(\{\d+\})", fala_frase):
        m = MARCA_RE.fullmatch(tok)
        if m:
            k = int(m.group(1))
            res[k] = tempos[idx_palavra][0] if idx_palavra < len(tempos) else (tempos[-1][1] if tempos else 0)
        else:
            idx_palavra += len(tok.split())
    return res


# ---------------------------------------------------------------- montagem
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("roteiro")
    ap.add_argument("--motor", choices=["auto", "edge", "kokoro", "gravacao"])
    a = ap.parse_args()
    rot = json.loads(Path(a.roteiro).read_text(encoding="utf-8"))
    slug = rot.get("slug") or Path(a.roteiro).stem
    out = RAIZ / "public" / slug
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    fps = rot.get("fps", 30)
    W, H = FORMATOS[rot.get("formato", "vertical")]
    pron = rot.get("pronuncia", {})
    trans = rot.get("transicao", "slide")
    T = 0 if trans == "nenhuma" else rot.get("transicao_quadros", 14)
    if (a.motor or rot.get("voz", {}).get("motor")) == "gravacao":
        voz = None
        print("voz: gravações próprias em", rot.get("voz", {}).get("pasta", f"gravacoes/{slug}"))
    else:
        voz = escolher_motor(rot.get("voz", {}), a.motor)

    cenas, palavras, sfx = [], [], []
    inicio = 0  # quadro absoluto de início da cena
    n = len(rot["cenas"])
    for ci, c in enumerate(rot["cenas"]):
        lead = (T if ci > 0 else 0) + round(rot.get("respiro_inicio", 0.25) * fps)
        audio_parts, t = [], 0.0
        marcas, pal_cena = {}, []
        gravacao = None
        if rot.get("voz", {}).get("motor") == "gravacao" or a.motor == "gravacao":
            pasta = RAIZ / rot.get("voz", {}).get("pasta", f"gravacoes/{slug}")
            achados = sorted(pasta.glob(f"cena{ci}.*")) if pasta.exists() else []
            if achados:
                gravacao = achados[0]
        lista_frases = [c.get("fala", "")] if gravacao else frases(c.get("fala", ""))
        for fr in lista_frases:
            if gravacao:
                x, sr = decodificar_arquivo(gravacao)
                wb = None
            else:
                falado = texto_falado(fr, pron)
                x, sr, wb = voz.falar(falado)
            x, corte = aparar(x, sr)
            if wb:
                wb = [(w, max(0.0, s0 - corte), max(0.0, s1 - corte)) for w, s0, s1 in wb]
            x = reamostrar(x, sr)
            dur = len(x) / SR
            tw = tempos_palavras(fr, dur, x, SR, wb, pron)
            for k, v in posicao_marcas(fr, tw).items():
                marcas[k] = t + v
            for w, (p0, p1) in zip(limpar_marcas(fr).split(), tw):
                pal_cena.append({"w": w, "s": t + p0, "e": t + p1})
            pausa = 0.32 if fr.rstrip().endswith((".", "!", "?", "…")) else 0.18
            audio_parts += [x, np.zeros(int(pausa * SR))]
            t += dur + pausa
        if audio_parts:
            audio_parts = audio_parts[:-1]
            t -= pausa
        voz_wav = processar_voz(np.concatenate(audio_parts), SR) if audio_parts else np.zeros(1)
        if audio_parts:
            sf.write(out / f"voz{ci}.wav", voz_wav, SR)
        cauda = c.get("pausa", 1.8 if ci == n - 1 else 0.55)
        dur_q = lead + round((t + cauda) * fps)
        dur_q = max(dur_q, round(c.get("min", 0) * fps))
        beats = {k: lead + round(v * fps) for k, v in marcas.items()}
        beats_lista = [beats[k] for k in sorted(beats)]
        abs_voz = inicio + lead
        for p in pal_cena:
            palavras.append({"w": p["w"], "s": round(abs_voz / fps + p["s"], 3), "e": round(abs_voz / fps + p["e"], 3)})
        # efeitos sonoros
        auto = SFX_AUTO.get(c["tipo"]) if rot.get("sfx_auto", True) else None
        if auto:
            for b in beats_lista:
                sfx.append({"som": auto, "q": inicio + b, "vol": 0.5})
        for s in c.get("sfx", []):
            q = beats.get(s["em"], 0) if "em" in s else round(s.get("t", 0) * fps)
            sfx.append({"som": s["som"], "q": inicio + q, "vol": s.get("vol", 0.55)})
        if ci > 0 and T and rot.get("sfx_auto", True):
            sfx.append({"som": "whoosh", "q": inicio - 2, "vol": 0.35})
        cenas.append({"tipo": c["tipo"], "props": c.get("props", {}), "dur": dur_q, "inicio": inicio,
                      "beats": beats_lista, "voz": f"{slug}/voz{ci}.wav" if audio_parts else None,
                      "vozQ": lead, "fundo": c.get("fundo")})
        inicio += dur_q - T
    total = inicio + T
    for s in sfx:
        s["src"] = f"sfx/{s.pop('som')}.wav"
        s["q"] = max(0, min(total - 1, s["q"]))

    # trilha
    mus = rot.get("musica", {"estilo": "calmo"})
    musica_src = None
    if mus is not False and mus.get("estilo") != "nenhuma":
        if mus.get("arquivo"):
            shutil.copy(RAIZ / mus["arquivo"], out / ("musica" + Path(mus["arquivo"]).suffix))
            musica_src = f"{slug}/musica{Path(mus['arquivo']).suffix}"
        else:
            sf.write(out / "musica.wav", musica.gerar(total / fps + 0.5, mus.get("estilo", "calmo"), mus.get("bpm"), mus.get("seed", 1)), musica.SR)
            musica_src = f"{slug}/musica.wav"

    tl = {"slug": slug, "fps": fps, "width": W, "height": H, "formato": rot.get("formato", "vertical"),
          "tema": {**TEMA_PADRAO, **rot.get("tema", {})}, "marca": rot.get("marca", ""),
          "legendas": rot.get("legendas", True), "anuncio": rot.get("anuncio", False), "transicao": trans, "T": T, "total": total,
          "musica": musica_src, "musicaVol": mus.get("volume", 0.3) if mus else 0, "cenas": cenas,
          "palavras": palavras, "sfx": sfx, "barra": rot.get("barra_progresso", True)}
    (out / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ok: public/{slug}/timeline.json — {total / fps:.1f}s, {len(cenas)} cenas, {len(palavras)} palavras, {len(sfx)} efeitos")
    for i, c in enumerate(cenas):
        print(f"  cena {i} {c['tipo']:12s} {c['dur'] / fps:5.1f}s  batidas={c['beats']}")


if __name__ == "__main__":
    main()

"""Gera uma trilha instrumental original (sem direitos autorais) com a duração pedida.

Uso: python scripts/musica.py SAIDA.wav DURACAO_SEG [--estilo calmo|energico|serio] [--bpm 100] [--seed 1]
"""
import argparse
import numpy as np
import soundfile as sf
from scipy.signal import lfilter, butter, sosfilt

SR = 44100

ESTILOS = {
    # progressões em graus MIDI (acordes de 4 notas)
    "calmo":    {"bpm": 92,  "prog": [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 65]], "kick": 0.7, "hat": 0.5, "arp": 0.9},
    "energico": {"bpm": 118, "prog": [[57, 60, 64, 69], [53, 57, 60, 65], [55, 59, 62, 67], [52, 55, 59, 64]], "kick": 1.0, "hat": 1.0, "arp": 1.0},
    "serio":    {"bpm": 84,  "prog": [[50, 53, 57, 60], [46, 50, 53, 57], [48, 52, 55, 58], [45, 49, 52, 57]], "kick": 0.6, "hat": 0.3, "arp": 0.6},
}

hz = lambda m: 440.0 * 2 ** ((m - 69) / 12)


def lowpass(x, cutoff):
    sos = butter(2, cutoff / (SR / 2), btype="low", output="sos")
    return sosfilt(sos, x)


def saw(f, t, rng):
    ph = rng.random()
    return 2 * ((f * t + ph) % 1.0) - 1


def pad(chord, dur, rng):
    t = np.arange(int(dur * SR)) / SR
    out = np.zeros_like(t)
    for m in chord:
        for det in (-0.12, 0.0, 0.11):
            out += saw(hz(m + det), t, rng)
    out = lowpass(out, 1400) * 0.035
    env = np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 0.5)
    return out * np.clip(env, 0, 1)


def pluck(f, dur, rng):
    # Karplus-Strong
    n = int(dur * SR)
    N = max(2, int(SR / f))
    buf = rng.uniform(-1, 1, N)
    out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % N]
        buf[i % N] = 0.996 * 0.5 * (buf[i % N] + buf[(i + 1) % N])
    return lowpass(out, 3500)


def kick():
    t = np.arange(int(0.35 * SR)) / SR
    return np.sin(2 * np.pi * (45 * t + 90 / 28 * (1 - np.exp(-t * 28)))) * np.exp(-t * 9)


def hat(rng):
    n = int(0.05 * SR)
    sos = butter(2, 7000 / (SR / 2), btype="high", output="sos")
    return sosfilt(sos, rng.standard_normal(n)) * np.exp(-np.arange(n) / SR * 70)


def gerar(dur, estilo="calmo", bpm=None, seed=1):
    cfg = ESTILOS[estilo]
    rng = np.random.default_rng(seed)
    bpm = bpm or cfg["bpm"]
    beat = 60 / bpm
    bar = beat * 4
    n = int(dur * SR)
    nbuf = n + int((bar * 2 + 2) * SR)
    L = np.zeros(nbuf)
    R = np.zeros(nbuf)
    side = np.ones(nbuf)  # sidechain (abaixa a trilha a cada bumbo)
    K = kick()
    nbars = int(np.ceil(dur / bar))
    for b in range(nbars):
        chord = cfg["prog"][b % len(cfg["prog"])]
        s = int(b * bar * SR)
        p = pad(chord, bar + 0.4, rng)
        L[s:s + len(p)] += p
        R[s:s + len(p)] += p
        # baixo
        t = np.arange(int(bar * SR)) / SR
        bass = np.sin(2 * np.pi * hz(chord[0] - 12) * t) * 0.09 * np.minimum(1, t / 0.02) * np.exp(-((t % beat) * 1.5))
        L[s:s + len(bass)] += bass
        R[s:s + len(bass)] += bass
        # arpejo em colcheias
        if cfg["arp"] > 0:
            notas = [chord[i % 4] + 12 for i in (0, 1, 2, 3, 2, 1, 2, 3)]
            for k, m in enumerate(notas):
                st = s + int(k * beat / 2 * SR)
                pl = pluck(hz(m), beat * 1.5, rng) * 0.05 * cfg["arp"]
                pan = 0.5 + 0.35 * np.sin(k)
                L[st:st + len(pl)] += pl * (1 - pan)
                R[st:st + len(pl)] += pl * pan
        for q in range(4):
            st = s + int(q * beat * SR)
            if b == 0 and q < 2:
                continue  # entrada suave
            L[st:st + len(K)] += K * 0.25 * cfg["kick"]
            R[st:st + len(K)] += K * 0.25 * cfg["kick"]
            dip = 1 - 0.45 * np.exp(-np.arange(int(beat * SR)) / SR * 9)
            side[st:st + len(dip)] = np.minimum(side[st:st + len(dip)], dip)
            hs = st + int(beat / 2 * SR)
            hh = hat(rng) * 0.05 * cfg["hat"]
            L[hs:hs + len(hh)] += hh * 0.8
            R[hs:hs + len(hh)] += hh
    # sidechain só nos elementos tonais seria o ideal; aqui aplicado ao todo, de leve
    L, R = L[:n] * side[:n], R[:n] * side[:n]
    fade_in, fade_out = int(0.8 * SR), int(2.0 * SR)
    for ch in (L, R):
        ch[:fade_in] *= np.linspace(0, 1, fade_in)
        ch[-fade_out:] *= np.linspace(1, 0, fade_out)
    st = np.stack([L, R], 1)
    st /= np.abs(st).max() * 1.12
    return st


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("saida")
    ap.add_argument("duracao", type=float)
    ap.add_argument("--estilo", default="calmo", choices=list(ESTILOS))
    ap.add_argument("--bpm", type=float)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    sf.write(a.saida, gerar(a.duracao, a.estilo, a.bpm, a.seed), SR)
    print("ok", a.saida)

"""
Genera la banda sonora "cyber" del video (100 % sintetizada: sin derechos de terceros) y la sincroniza con
los eventos de eventos.json. Luego une audio y video en un MP4 listo para LinkedIn (H.264 + AAC, 1920x1080).

Uso: python sonido.py
Sincronía: la grabación se estira levemente; video_t = recorte + A + B * t (calibrado con los dos fundidos).
"""
import glob
import json
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

AQUI = Path(__file__).resolve().parent
SR = 44100
A, B = -0.65, 1.032          # estimación inicial; luego cada evento se ubica en el propio video
FF = imageio_ffmpeg.get_ffmpeg_exe()

d = json.loads((AQUI / "eventos.json").read_text(encoding="utf-8"))
crudo = glob.glob(str(AQUI / "crudo" / "*.webm"))[0]
inicio = d["recorte"] + A
DUR = B * dict((e["tipo"], e["t"]) for e in d["eventos"])["fin"] + 0.4

# 1) video recortado y sin audio (línea de tiempo final)
mudo = AQUI / "mudo.mp4"
subprocess.run([FF, "-loglevel", "error", "-y", "-ss", f"{inicio:.3f}", "-i", crudo, "-t", f"{DUR:.3f}", "-an",
                "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
                "-movflags", "+faststart", str(mudo)], check=True)

# 2) ubicar cada evento donde la imagen cambia de golpe (atenuar segmentos, alerta nueva, estado del proveedor...)
FPS = 30
raw = subprocess.run([FF, "-loglevel", "error", "-i", str(mudo), "-vf", f"fps={FPS},scale=160:90,format=gray",
                      "-f", "rawvideo", "-"], capture_output=True).stdout
cuadros = np.frombuffer(raw, np.uint8).reshape(-1, 90, 160).astype(np.float32)
cambio = np.r_[0, np.abs(np.diff(cuadros, axis=0)).mean(axis=(1, 2))]
base = np.median(cambio)


def detectar(previsto, desde, ventana=2.2):
    """El cambio más fuerte de la ventana (el evento), retrocediendo hasta donde empieza a subir."""
    i0, i1 = int(max(desde, previsto - 0.6) * FPS), int((previsto + ventana) * FPS)
    tramo = cambio[i0:i1]
    if not len(tramo):
        return previsto
    pico = int(np.argmax(tramo))
    umbral = base + 0.3 * (tramo[pico] - base)
    while pico > 0 and tramo[pico - 1] >= umbral:
        pico -= 1
    return (i0 + pico) / FPS


ev, ultimo = [], 0.0
for e in d["eventos"]:
    previsto = B * e["t"]
    if e["tipo"] in ("portada", "fin", "ataque"):
        t_ev = previsto
    else:
        t_ev = detectar(previsto, ultimo)
        ultimo = t_ev + 0.2
    ev.append([t_ev, e["tipo"]])
for x in ev:                       # el clic de ataque va 0,4 s antes del impacto detectado
    if x[1] == "ataque":
        x[0] = dict((tipo, t) for t, tipo in ev)["impacto"] - 0.4
print("eventos ubicados en el video:", ", ".join(f"{tipo} {t:.2f}s" for t, tipo in ev))
n = int(DUR * SR)
t = np.arange(n) / SR
rng = np.random.default_rng(7)


def env(largo, ataque=0.005, caida=0.2):
    x = np.arange(int(largo * SR)) / SR
    return np.minimum(1, x / ataque) * np.exp(-x / caida)


def poner(pista, señal, seg, vol=1.0):
    i = int(seg * SR)
    if i >= len(pista):
        return
    f = min(len(señal), len(pista) - i)
    pista[i:i + f] += señal[:f] * vol


def onda(frec, largo, armonicos=6, brillo=1.4):
    x = np.arange(int(largo * SR)) / SR
    return sum(np.sin(2 * np.pi * frec * k * x) / k ** brillo for k in range(1, armonicos + 1))


def ruido(largo):
    return rng.standard_normal(int(largo * SR))


def pasa_altos(x):
    return np.diff(x, prepend=0)


def pasa_bajos(x, k=8):
    return np.convolve(x, np.ones(k) / k, mode="same")


L = np.zeros(n)
R = np.zeros(n)

# ---------------------------------------------------------------- fondo musical
bpm = 110
negra = 60 / bpm
corcheas = np.arange(0, DUR, negra / 2)

# pad grave (La menor), detune entre canales, respiración lenta
pad_l = sum(onda(f, DUR, 5, 1.6) for f in (55, 82.4, 110.2, 130.8))
pad_r = sum(onda(f * 1.004, DUR, 5, 1.6) for f in (55, 82.4, 110.2, 130.8))
respira = 0.55 + 0.45 * np.sin(2 * np.pi * t / 8.0) ** 2
L += pad_l * respira * 0.05
R += pad_r * respira * 0.05

# bajo pulsante y efecto "sidechain" sobre el pad
bajo = np.zeros(n)
for i, c in enumerate(corcheas):
    nota = 55 if (i // 8) % 2 == 0 else 49
    poner(bajo, onda(nota, 0.3, 4, 1.2) * env(0.3, 0.003, 0.09), c)
L += bajo * 0.28
R += bajo * 0.28

# hi-hats en contratiempo
for c in corcheas[1::2]:
    h = pasa_altos(pasa_altos(ruido(0.06))) * env(0.06, 0.001, 0.015)
    poner(L, h, c, 0.05)
    poner(R, h, c + 0.004, 0.05)

# arpegio electrónico (pentatónica de La menor) a partir de la revelación
escala = [220, 261.6, 293.7, 329.6, 392, 440, 523.3]
patron = [0, 2, 4, 6, 5, 3, 1, 4]
semis = np.arange(3.3, DUR - 5, negra / 4)
for i, c in enumerate(semis):
    f = escala[patron[i % len(patron)]]
    s = onda(f, 0.18, 7, 1.0) * env(0.18, 0.002, 0.05)
    pan = 0.5 + 0.35 * np.sin(i / 3)
    poner(L, s, c, 0.035 * (1 - pan) * 2)
    poner(R, s, c, 0.035 * pan * 2)

# ---------------------------------------------------------------- efectos
def barrido(f0, f1, largo, tono=True):
    x = np.arange(int(largo * SR)) / SR
    f = f0 * (f1 / f0) ** (x / largo)
    fase = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(fase) if tono else np.sign(np.sin(fase))


def suma(*xs):
    """Suma señales de distinta duración (las más cortas se completan con silencio)."""
    out = np.zeros(max(len(x) for x in xs))
    for x in xs:
        out[:len(x)] += x
    return out


def eco(s, retardo=0.18, fb=0.4, veces=4):
    out = np.zeros(len(s) + int(retardo * SR * veces))
    for k in range(veces):
        i = int(k * retardo * SR)
        out[i:i + len(s)] += s * fb ** k
    return out


SFX = {}
SFX["portada"] = lambda: (barrido(80, 900, 3.0) * np.linspace(0, 1, int(3.0 * SR)) ** 2 * 0.25
                          + pasa_altos(ruido(3.0)) * np.linspace(0, 1, int(3.0 * SR)) ** 3 * 0.18)
SFX["revela"] = lambda: eco(suma(onda(55, 1.6, 6, 1.1) * env(1.6, 0.002, 0.5) * 0.9, pasa_bajos(ruido(0.4)) * env(0.4, 0.001, 0.12) * 0.6))
SFX["clic"] = lambda: onda(2200, 0.05, 2) * env(0.05, 0.001, 0.012) * 0.4
SFX["escaneo"] = lambda: eco(barrido(400, 2400, 0.55) * env(0.55, 0.01, 0.4) * 0.22, 0.12, 0.35, 3)
SFX["ataque"] = lambda: SFX["clic"]()
SFX["impacto"] = lambda: (np.concatenate([np.sign(np.sin(2 * np.pi * f * np.arange(int(0.16 * SR)) / SR)) * env(0.16, 0.002, 0.12)
                                          for f in (880, 660, 880, 660)]) * 0.16)
SFX["corte"] = lambda: suma(barrido(900, 45, 1.4) * env(1.4, 0.005, 0.9) * 0.4, pasa_bajos(ruido(1.0), 30) * env(1.0, 0.002, 0.3) * 0.7)
SFX["restablecido"] = lambda: eco(np.concatenate([onda(f, 0.16, 4, 1.2) * env(0.16, 0.003, 0.14) for f in (523.3, 659.3, 784, 1046.5)]) * 0.35)
SFX["nuevo"] = lambda: eco(onda(1568, 0.25, 3, 1.5) * env(0.25, 0.002, 0.08) * 0.35, 0.16, 0.45, 4)
SFX["cierre"] = lambda: eco(suma(barrido(110, 35, 2.2) * env(2.2, 0.004, 1.2) * 0.8, pasa_altos(ruido(2.0)) * env(2.0, 0.6, 0.6) * 0.06), 0.3, 0.35, 3)

for seg, tipo in ev:
    if tipo in SFX:
        s = SFX[tipo]()
        if tipo == "escaneo":
            poner(L, SFX["clic"](), seg); poner(R, SFX["clic"](), seg)
        poner(L, s, seg)
        poner(R, s, seg + 0.003)

# durante el corte del proveedor la música baja; vuelve al restablecerse
marcas = dict((tipo, s) for s, tipo in ev)
ducking = np.ones(n)
c0, c1 = marcas["corte"], marcas["restablecido"]
ducking[(t > c0 + 0.3) & (t < c1)] = 0.45
ducking = pasa_bajos(ducking, 2000)
L *= ducking
R *= ducking

# ---------------------------------------------------------------- master
mezcla = np.stack([L, R], axis=1)
fade = np.ones(n)
fade[: int(0.6 * SR)] = np.linspace(0, 1, int(0.6 * SR))
fade[-int(2.0 * SR):] = np.linspace(1, 0, int(2.0 * SR))
mezcla *= fade[:, None]
mezcla = np.tanh(mezcla * 1.6) / np.tanh(1.6)
mezcla /= np.abs(mezcla).max() / 0.8
wav = AQUI / "banda-sonora.wav"
with wave.open(str(wav), "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mezcla * 32767).astype("<i2").tobytes())

# ---------------------------------------------------------------- video final
salida = AQUI / "red-casa-linkedin.mp4"
subprocess.run([FF, "-loglevel", "error", "-y", "-i", str(mudo), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(salida)], check=True)
print(f"listo: {salida.name} | {DUR:.1f} s | {salida.stat().st_size / 1e6:.1f} MB")

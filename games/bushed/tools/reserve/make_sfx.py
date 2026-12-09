#!/usr/bin/env python3
# r11-world: the reserve's sound effects, synthesised (numpy) and encoded to Ogg Vorbis with ffmpeg:
# splashes, stone plops, oar strokes, bells (dock bell, service bell, chimes), the hand pump, radio static, swing and
# rope creaks, a vending machine, and Nessie (a deep moan, a blow, the surfacing surge).
#   python3 tools/reserve/make_sfx.py      -> public/assets/sfx/reserve/*.ogg
import os, subprocess, wave
import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'public', 'assets', 'sfx', 'reserve')
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(1871)


def t_(d):
    return np.arange(int(SR * d)) / SR


def lp(x, fc):
    """one-pole low-pass (fc Hz, scalar or per-sample array)"""
    fc = np.broadcast_to(np.asarray(fc, np.float64), x.shape)
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.zeros_like(x); s = 0.0
    for i in range(len(x)):
        s = (1 - a[i]) * x[i] + a[i] * s; y[i] = s
    return y


def hp(x, fc):
    return x - lp(x, fc)


def bp(x, f, q=4.0):
    """a resonant band-pass (biquad)"""
    w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q)
    b0, b1, b2 = al, 0, -al; a0, a1, a2 = 1 + al, -2 * np.cos(w), 1 - al
    y = np.zeros_like(x); x1 = x2 = y1 = y2 = 0.0
    for i in range(len(x)):
        v = (b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2) / a0
        x2, x1, y2, y1 = x1, x[i], y1, v; y[i] = v
    return y


def env(n, a, d, curve=3.0):
    e = np.ones(n)
    na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    tail = np.arange(n - na) / SR
    e[na:] = np.exp(-tail * curve / max(1e-3, d))
    return e


def bubbles(d, n=12, f0=500, f1=1600):
    t = t_(d); y = np.zeros_like(t)
    for _ in range(n):
        st = rng.uniform(0, d * 0.7); f = rng.uniform(f0, f1); dur = rng.uniform(0.02, 0.07)
        m = (t >= st) & (t < st + dur)
        tt = t[m] - st
        y[m] += np.sin(2 * np.pi * (f * tt + f * 2.5 * tt * tt / dur)) * np.exp(-tt / dur * 3) * rng.uniform(0.2, 0.6)
    return y


def norm(x, peak=0.9):
    x = x - np.mean(x)
    return x / (np.max(np.abs(x)) + 1e-9) * peak


def save(name, x, peak=0.9):
    x = norm(x, peak)
    fade = min(len(x), int(0.01 * SR)); x[-fade:] *= np.linspace(1, 0, fade)
    wav = os.path.join(OUT, name + '.wav')
    with wave.open(wav, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wav, '-c:a', 'libvorbis', '-q:a', '4', os.path.join(OUT, name + '.ogg')], check=True)
    os.remove(wav)
    print('sfx', name, round(len(x) / SR, 2), 's')


# ---- splashes: a noise burst through a falling low-pass, then bubbles and drips
for k in range(3):
    d = 1.4; t = t_(d); n = rng.standard_normal(len(t))
    body = lp(n, 3500 * np.exp(-t * 3) + 300) * env(len(t), 0.005, 0.35, 3)
    hiss = hp(n, 2000) * env(len(t), 0.002, 0.12, 3) * 0.5
    save(f'water_splash_{k + 1}', body + hiss + bubbles(d, 18, 400, 1400) * 0.35)
# small plops (stones skipping, a fish rising)
for k in range(3):
    d = 0.45; t = t_(d); f = rng.uniform(700, 1100)
    tone = np.sin(2 * np.pi * (f * t + f * 1.8 * t * t)) * np.exp(-t * 28)
    n = lp(rng.standard_normal(len(t)), 2500) * env(len(t), 0.002, 0.05, 3)
    save(f'water_plop_{k + 1}', tone * 0.8 + n * 0.6 + bubbles(d, 5, 900, 1800) * 0.25)
# oar strokes: the blade's swish in and the pull, the drips after
for k in range(2):
    d = 1.3; t = t_(d); n = rng.standard_normal(len(t))
    pull = bp(n, 380 + 60 * k, 1.2) * (np.sin(np.clip(t / 0.75, 0, 1) * np.pi) ** 2)
    catch = lp(n, 2500) * env(len(t), 0.003, 0.06, 3) * 0.6
    drips = bubbles(d, 7, 1200, 2600) * np.clip((t - 0.6) * 3, 0, 1) * 0.35
    thunk = np.sin(2 * np.pi * 140 * t) * np.exp(-t * 30) * 0.4  # the oar shaft knocking in the lock
    save(f'oar_stroke_{k + 1}', pull + catch + drips + thunk)


# ---- bells: inharmonic modal partials
def bell(f0, d, parts, decay):
    t = t_(d); y = np.zeros_like(t)
    for ratio, amp, dk in parts:
        y += amp * np.sin(2 * np.pi * f0 * ratio * t + rng.uniform(0, 6)) * np.exp(-t * decay * dk)
    strike = lp(rng.standard_normal(len(t)), 4000) * env(len(t), 0.001, 0.01, 3) * 0.3
    return y + strike


BIG = [(0.5, 0.6, 0.6), (1.0, 1.0, 1.0), (1.19, 0.5, 1.4), (1.5, 0.4, 1.8), (2.0, 0.5, 2.2), (2.51, 0.3, 3), (3.0, 0.2, 3.5), (4.07, 0.12, 5)]
save('bell_dock', bell(392, 4.0, BIG, 1.1))
save('bell_big', bell(262, 5.0, BIG, 0.8))
save('bell_service', bell(2100, 1.4, [(1, 1, 1), (2.76, 0.4, 2), (5.4, 0.2, 3)], 3.0))
for k in range(3):
    t = t_(2.5); y = np.zeros_like(t)
    for j in range(5):
        st = rng.uniform(0, 1.2); f = rng.choice([1568, 1760, 2093, 2349, 2637])
        m = t >= st; tt = t[m] - st
        y[m] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * 2.2) * rng.uniform(0.3, 0.8) + np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt * 5) * 0.2
    save(f'chime_{k + 1}', y, 0.6)

# ---- the hand pump: a rusty squeak up and down, the gush of water on the stroke
for k in range(2):
    d = 1.1; t = t_(d)
    f = 900 + 500 * np.sin(np.pi * t / d) + 40 * np.sin(2 * np.pi * 23 * t)
    sq = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.25 + np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR) * 0.3
    sq = bp(sq, 1400, 2) * (np.sin(np.clip(t / d, 0, 1) * np.pi) ** 1.5)
    gush = lp(rng.standard_normal(len(t)), 1800) * np.clip((t - 0.45) * 4, 0, 1) * np.exp(-np.clip(t - 0.7, 0, None) * 4) * 0.8
    clank = np.sin(2 * np.pi * 220 * t) * np.exp(-t * 25) * 0.4 + np.sin(2 * np.pi * 517 * t) * np.exp(-t * 35) * 0.3
    save(f'pump_stroke_{k + 1}', sq + gush + clank + bubbles(d, 8, 600, 1500) * np.clip((t - 0.5) * 3, 0, 1) * 0.3)
# radio static (a loop) and a tuning sweep
d = 3.0; t = t_(d); n = rng.standard_normal(len(t))
crack = (rng.random(len(t)) < 0.0015) * rng.standard_normal(len(t)) * 6
st = bp(n, 1800, 0.6) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t)) + lp(crack, 3000)
save('radio_static', st, 0.5)
f = 300 + 1600 * t / d
save('radio_tune', bp(n, 1500, 0.8) * 0.6 + np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 * (np.sin(2 * np.pi * 1.3 * t) > 0.6), 0.5)
# creaks: the swing chains, a rope through a pulley (the flag), a hinge
for k in range(2):
    d = 0.9; t = t_(d)
    f = 320 + 140 * np.sin(np.pi * t / d) * (1 + 0.3 * k)
    stick = (np.sin(2 * np.pi * 60 * t) > 0.2).astype(float)
    y = bp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * stick, 900, 3) * np.sin(np.pi * t / d)
    save(f'creak_{k + 1}', y, 0.6)
d = 1.6; t = t_(d)
y = bp(np.sign(np.sin(2 * np.pi * np.cumsum(1300 + 200 * np.sin(2 * np.pi * 2.6 * t)) / SR)) * (np.sin(2 * np.pi * 9 * t) > 0), 1500, 4)
save('rope_pulley', y * np.sin(np.pi * t / d), 0.5)
# vending machine: a motor whirr and the can's clunk down the chute
d = 1.6; t = t_(d)
motor = np.sin(2 * np.pi * 110 * t) * 0.3 + bp(rng.standard_normal(len(t)), 300, 2) * 0.4
motor *= (t < 0.8)
clunk = np.zeros_like(t); m = t > 0.85; tt = t[m] - 0.85
clunk[m] = (np.sin(2 * np.pi * 180 * tt) + 0.5 * np.sin(2 * np.pi * 410 * tt)) * np.exp(-tt * 12)
save('vend', motor + clunk * 1.2)
# a heavy metal gate arm / lid: a low clank
d = 0.8; t = t_(d)
save('metal_clank', (np.sin(2 * np.pi * 150 * t) + 0.6 * np.sin(2 * np.pi * 388 * t) + 0.4 * np.sin(2 * np.pi * 731 * t)) * np.exp(-t * 9) + lp(rng.standard_normal(len(t)), 3000) * np.exp(-t * 60) * 0.5)
# coin into a slot
d = 0.5; t = t_(d)
save('coin_slot', (np.sin(2 * np.pi * 3200 * t) * np.exp(-t * 30) + np.sin(2 * np.pi * 1900 * (t - 0.12)) * np.exp(-np.clip(t - 0.12, 0, None) * 25) * (t > 0.12)
                   + np.sin(2 * np.pi * 900 * (t - 0.22)) * np.exp(-np.clip(t - 0.22, 0, None) * 20) * (t > 0.22) * 0.8), 0.7)

# ---- Nessie: a long deep moan (a reedy saw through two vowel formants, sliding down), a blow, the surge as it rises
for k in range(2):
    d = 4.2; t = t_(d)
    f = (62 + 18 * k) * (1 + 0.25 * np.sin(np.pi * t / d)) * (1 - 0.18 * t / d) * (1 + 0.01 * np.sin(2 * np.pi * 5.5 * t))
    ph = np.cumsum(f) / SR
    saw = 2 * (ph % 1) - 1
    v = bp(saw, 320, 3) * 1.2 + bp(saw, 780, 4) * 0.7 + bp(saw, 1900, 6) * 0.2 + np.sin(2 * np.pi * ph) * 0.8
    gr = lp(rng.standard_normal(len(t)), 200) * 0.3
    e = np.clip(t / 0.6, 0, 1) * np.clip((d - t) / 1.4, 0, 1)
    save(f'nessie_moan_{k + 1}', (v + gr) * e)
d = 2.2; t = t_(d); n = rng.standard_normal(len(t))
blow = bp(n, 700, 0.9) * env(len(t), 0.05, 0.9, 2.5) + lp(n, 300) * env(len(t), 0.03, 0.6, 2) * 0.8 + bubbles(d, 10, 300, 900) * 0.3
save('nessie_blow', blow)
d = 3.5; t = t_(d); n = rng.standard_normal(len(t))
surge = lp(n, 600 + 2400 * np.exp(-((t - 0.5) / 0.4) ** 2)) * (np.clip(t / 0.4, 0, 1) * np.exp(-np.clip(t - 0.6, 0, None) * 1.2))
pour = lp(hp(n, 600), 4000) * np.clip(t - 0.6, 0, 1) * np.exp(-np.clip(t - 0.8, 0, None) * 0.9) * 0.6
save('nessie_surface', surge + pour + bubbles(d, 30, 200, 1200) * 0.3)
d = 2.6; t = t_(d); n = rng.standard_normal(len(t))
dive = lp(n, 1500 * np.exp(-t * 1.5) + 200) * np.exp(-t * 1.4) + bubbles(d, 40, 150, 700) * 0.6 * np.exp(-t * 0.8)
save('nessie_dive', dive)

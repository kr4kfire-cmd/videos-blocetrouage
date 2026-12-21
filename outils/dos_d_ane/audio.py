# python3 audio.py -> sfx.wav (sons de la vidéo d'après timeline.json + sim_*.json)
import json, numpy as np, wave
SR = 48000
T = json.load(open('timeline.json')); total = T[-1]['t1']
N = int((total + 0.5) * SR); out = np.zeros(N, np.float32); rng = np.random.default_rng(3)
sims = {}
def sim(i):
    if i not in sims: sims[i] = json.load(open(f'sim_{i}.json'))
    return sims[i]
def add(t, x, g=1.0):
    i = int(t * SR)
    if i < 0 or i >= N: return
    n = min(len(x), N - i); out[i:i+n] += x[:n] * g
def env(n, a=0.002, d=0.1):
    t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def lp(x, k):  # passe-bas simple
    y = np.copy(x); a = k
    for _ in range(2):
        y = np.convolve(y, np.ones(a) / a, mode='same')
    return y
thump_cache = {}
def thump(v, low):
    n = int(0.16 * SR); t = np.arange(n) / SR
    f = low * (1 + 0.6 * np.exp(-t / 0.02))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.05)
    x += lp(rng.standard_normal(n), 6) * env(n, 0.0005, 0.012) * 0.5
    return x * min(1.0, v / 6)
def metal(n_s=0.5, base=520):
    n = int(n_s * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for k, r in enumerate([1, 1.47, 2.09, 2.76, 3.9]):
        x += np.sin(2 * np.pi * base * r * t + rng.random() * 6) * np.exp(-t / (0.12 / (1 + k * .4))) / (1 + k)
    x += rng.standard_normal(n) * env(n, 0.0005, 0.03) * 0.8
    return x * 0.6
def crash(n_s=0.9):
    n = int(n_s * SR); x = lp(rng.standard_normal(n), 4) * env(n, 0.002, 0.18)
    x += np.sin(2 * np.pi * 55 * np.arange(n) / SR) * env(n, 0.002, 0.15) * 1.2
    return x + metal(n_s, 300 + rng.random() * 200) * 0.7
def whoosh():
    n = int(0.3 * SR); t = np.arange(n) / SR; x = lp(rng.standard_normal(n), 10) * np.sin(np.pi * t / 0.3) ** 2
    return x * 0.25
LOW = {'citadine': 85, 'sport': 95, 'campingcar': 62, 'bus': 50, 'pickup': 70, 'monster': 45}
ENG = {'citadine': 105, 'sport': 160, 'campingcar': 75, 'bus': 58, 'pickup': 85, 'monster': 52}
for k, s in enumerate(T):
    S = sim(s['id']); r = s['rate']; t0, t1 = s['t0'], s['t1']
    if k > 0 and s['cam'] != 'orbitEnd': add(t0 - 0.12, whoosh(), 1.0)
    if r < 0.01: continue
    # moteur
    n = int((t1 - t0) * SR); tt = np.arange(n) / SR; st = s['s0'] + tt * r
    alive = np.ones(n) if S['failT'] is None else np.clip((S['failT'] + 0.4 - st) / 0.4, 0, 1)
    f = ENG[s['id']] * (r ** 0.5) * (1 + 0.03 * np.sin(2 * np.pi * 3 * st) + 0.02 * np.sin(2 * np.pi * 7.3 * st))
    ph = 2 * np.pi * np.cumsum(f) / SR
    e = sum(np.sin(ph * h) / h ** 1.2 for h in range(1, 9)) * 0.22
    e += lp(rng.standard_normal(n), 30) * 0.25  # roulement
    fade = np.minimum(1, np.minimum(tt / 0.03, (t1 - t0 - tt) / 0.03))
    add(t0, (e * (0.25 + 0.75 * alive) * fade).astype(np.float32), 0.35)
    for ev in S['ev']:
        if not (s['s0'] <= ev['t'] < s['s1']): continue
        te = t0 + (ev['t'] - s['s0']) / r
        if ev['k'] == 'thump': add(te, thump(ev['v'], LOW[s['id']] * (r ** .5)), 0.55)
        elif ev['k'] == 'hit': add(te, crash(0.6), min(1.0, ev['v'] / 6) * 0.7)
        elif ev['k'] in ('wheel', 'part'): add(te, metal(0.6, 420 + rng.random() * 300), 0.9)
        elif ev['k'] == 'crash': add(te, crash(1.0), 0.9)
# jingles
def tone(f, d, typ='sq'):
    n = int(d * SR); t = np.arange(n) / SR; x = np.sign(np.sin(2 * np.pi * f * t)) * 0.3 + np.sin(2 * np.pi * f * t)
    return x * env(n, 0.005, d * 0.5)
seen = set()
for s in T:
    if s['cam'] == 'high2' and s['id'] not in seen:
        seen.add(s['id'])
        for i, f in enumerate([392, 330, 262, 196]): add(s['t0'] + i * 0.13, tone(f, 0.25), 0.18)
won = [s for s in T if s['id'] == 'monster' and s['cam'] not in ('hero', 'orbitEnd')][-1]
for i, f in enumerate([523, 659, 784, 1047, 784, 1047]): add(won['t0'] + i * 0.11, tone(f, 0.3), 0.18)
# petite musique de fond (composition originale : basse + batterie légère, 120 bpm)
bpm = 120; beat = 60 / bpm; prog = [110, 110, 87.3, 98]
for b in range(int(total / beat)):
    t = b * beat; bar = (b // 4) % 4
    n = int(0.12 * SR); tt = np.arange(n) / SR
    add(t, np.sin(2 * np.pi * (60 + 80 * np.exp(-tt / 0.03)) * tt) * env(n, 0.001, 0.06), 0.35)  # grosse caisse
    add(t + beat / 2, lp(rng.standard_normal(int(0.05 * SR)), 1) * env(int(0.05 * SR), 0.001, 0.012), 0.12)  # charleston
    nb = int(beat * 0.9 * SR); tb = np.arange(nb) / SR
    add(t, (np.sin(2 * np.pi * prog[bar] * tb) + 0.4 * np.sin(4 * np.pi * prog[bar] * tb)) * env(nb, 0.005, 0.25), 0.22)
out = out / (np.abs(out).max() + 1e-9) * 0.9
w = wave.open('sfx.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes()); w.close()
print('ok', total)

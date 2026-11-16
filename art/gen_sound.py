# 사비의 바다 소리 만들기 — 모두 합성(가야금 뜯는 소리·대금·장구·파도 등), 저작권 걱정 없음 → godot/snd/*.ogg
import numpy as np, subprocess, os, wave
SR = 22050; OUT = 'godot/snd'; rng = np.random.default_rng(3)
os.makedirs(OUT, exist_ok=True)

def save(name, x, q=3):
    if name in ('bgm_town', 'bgm_title'): return   # 수노로 만든 곡(art/ref/music)을 씀
    x = np.asarray(x, float); x = x / max(1e-9, np.abs(x).max()) * .89
    tmp = f'/tmp/{name}.wav'
    with wave.open(tmp, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-c:a', 'libvorbis', '-q:a', str(q), f'{OUT}/{name}.ogg'], check=True); os.remove(tmp)

def t(d): return np.arange(int(d * SR)) / SR
def env(n, a=.005, r=.2):
    e = np.ones(n); na = max(1, int(a * SR)); nr = max(1, min(n, int(r * SR)))
    e[:na] = np.linspace(0, 1, na); e[-nr:] *= np.linspace(1, 0, nr) ** 2; return e
def lp(x, k):   # 간단한 저역 통과
    y = np.empty_like(x); s = 0.0
    for i, v in enumerate(x): s += k * (v - s); y[i] = s
    return y
def noise(d): return rng.standard_normal(int(d * SR))

# ── 악기 ──
def gayageum(f, d=1.6, bright=.5):
    # 카플러스-스트롱 뜯는 줄 + 살짝 농현(음 끝 흔들림)
    n = int(d * SR); p = max(2, int(SR / f)); buf = rng.uniform(-1, 1, p) * (np.linspace(1, .3, p) if bright < .5 else 1)
    out = np.zeros(n); i = 0; prev = 0.0
    for k in range(n):
        v = buf[i]; nv = .5 * (v + buf[(i + 1) % p]) * .996
        buf[i] = nv; out[k] = v; i = (i + 1) % p
    tt = np.arange(n) / SR
    vib = 1 + .004 * np.sin(2 * np.pi * 5 * tt) * np.clip(tt - .4, 0, 1)
    return out * env(n, .002, .3) * (1 + 0 * vib)
def daegeum(f, d, amp=1.0):
    tt = t(d); vib = 1 + .008 * np.sin(2 * np.pi * 5.2 * tt) * np.clip(tt * 2 - .3, 0, 1)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    s = np.sin(ph) + .35 * np.sin(2 * ph) + .12 * np.sin(3 * ph)
    breath = lp(noise(d), .25) * .12
    return (s + breath) * env(len(tt), .08, .25) * amp
def drum(kind='deong', d=.5):
    tt = t(d)
    if kind == 'deong':   # 장구 덩(낮은 북편)
        f = 90 * np.exp(-tt * 6) + 60
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9)
    if kind == 'deok':    # 채편 탁
        return lp(noise(d), .5) * np.exp(-tt * 40) + np.sin(2 * np.pi * 420 * tt) * np.exp(-tt * 30) * .5
    return lp(noise(d), .3) * np.exp(-tt * 25)
def drone(f, d, amp=.3):
    tt = t(d); return (np.sin(2 * np.pi * f * tt) + .5 * np.sin(2 * np.pi * f * 1.5 * tt)) * amp * env(len(tt), 1.5, 1.5)

def mix(total, events, loop=True):
    out = np.zeros(int(total * SR) + SR * 4)
    for st, s in events:
        i = int(st * SR); out[i:i + len(s)] += s[:len(out) - i]
    # 끝에 넘친 꼬리를 앞쪽에 겹쳐 이음매 없이 반복
    if not loop:
        nz = np.nonzero(np.abs(out) > 1e-4)[0]; return out[:nz[-1] + 1] if len(nz) else out
    n = int(total * SR); tail = out[n:]; out = out[:n]; out[:len(tail)] += tail
    return out
def reverb(x, amt=.25):
    y = x.copy()
    for dly, g in [(.031, .5), (.047, .4), (.071, .32), (.113, .25), (.167, .18)]:
        k = int(dly * SR); y[k:] += x[:-k] * g * amt * 2
    return y

# 평조(황·태·중·임·남) 음계
def hz(semi, base=261.63): return base * 2 ** (semi / 12)
PENTA = [0, 2, 5, 7, 9]          # 평조
MINOR = [0, 3, 5, 7, 10]         # 계면조 느낌
def scale(st, i, octv=0, base=261.63):
    o, k = divmod(i, 5); return hz(st[k] + 12 * (o + octv), base)

def melody_track(bpm, bars, st, base, melo, pluck_pat, drums, flute=True, dark=False):
    beat = 60 / bpm; total = bars * 4 * beat; ev = []
    # 가야금 반주
    for b in range(bars):
        root = [0, 3, 1, 4][b % 4] if not dark else [0, 0, 2, 1][b % 4]
        for j, (pos, deg) in enumerate(pluck_pat):
            ev.append((b * 4 * beat + pos * beat, gayageum(scale(st, root + deg, -1, base), 1.8) * (.55 if j else .75)))
    # 장구
    for b in range(bars):
        for pos, k in drums:
            ev.append((b * 4 * beat + pos * beat, drum(k) * (.5 if k == 'deong' else .3)))
    # 선율 (대금 또는 높은 가야금)
    tpos = 0.0
    for deg, ln in melo * (bars * 4 // max(1, int(sum(l for _, l in melo)))):
        if tpos >= bars * 4: break
        if deg is not None:
            s = daegeum(scale(st, deg, 0, base), ln * beat * 1.05, .5) if flute else gayageum(scale(st, deg, 0, base), ln * beat + .8) * .6
            ev.append((tpos * beat, s))
        tpos += ln
    if dark: ev.append((0, drone(base / 4, total, .35)))
    return reverb(mix(total, ev), .3)

# ── 배경음 ──
save('bgm_town', melody_track(84, 16, PENTA, 220, [(2, 1), (4, 1), (5, 2), (4, 1), (2, 1), (1, 2), (2, 2), (None, 2), (4, 1), (5, 1), (7, 2), (5, 1), (4, 1), (2, 4), (None, 4)],
                              [(0, 0), (1, 2), (2, 1), (3, 2)], [(0, 'deong'), (1.5, 'deok'), (2, 'deok'), (3, 'deong'), (3.5, 'deok')], flute=True))
save('bgm_field', melody_track(104, 16, PENTA, 246.94, [(4, .5), (5, .5), (7, 1), (5, .5), (4, .5), (2, 1), (4, 1), (5, 1), (7, 2), (9, .5), (7, .5), (5, 1), (4, 1), (2, 2), (None, 2)],
                               [(0, 0), (.5, 2), (1, 4), (1.5, 2), (2, 1), (2.5, 3), (3, 4), (3.5, 2)], [(0, 'deong'), (1, 'deok'), (1.5, 'deok'), (2, 'deong'), (3, 'deok'), (3.5, 'gi')], flute=False))
save('bgm_cave', melody_track(60, 12, MINOR, 196, [(None, 3), (2, 1), (1, 3), (None, 5), (3, 2), (2, 2), (0, 4), (None, 4)],
                              [(0, 0), (2.5, 1)], [(0, 'deong'), (2.75, 'gi')], flute=True, dark=True))
save('bgm_title', melody_track(66, 8, PENTA, 220, [(4, 3), (5, 1), (7, 4), (5, 2), (4, 2), (2, 4), (4, 2), (2, 1), (1, 1), (0, 8)],
                               [(0, 0), (2, 2)], [], flute=True))
# ── 파도 (바닷가 분위기): 몇 초에 한 번 밀려와 부서지고 쓸려 나감, 사이엔 잔잔 ──
d = 30; out = lp(noise(d), .04) * .05
for st, amp in [(1.0, 1.0), (10.5, .75), (19.0, .9), (25.5, .55)]:
    ln = 4.5; tt = t(ln); n = len(tt)
    swell = np.clip(tt / 1.6, 0, 1) ** 2 * np.exp(-np.clip(tt - 1.6, 0, None) * 1.1)       # 밀려와 부서짐
    wash = np.exp(-((tt - 2.6) / 1.0) ** 2) * .45                                               # 쓸려 나가는 소리
    s_ = lp(noise(ln), .09) * swell + lp(noise(ln), .45) * wash * .6
    i = int(st * SR); e = min(len(out), i + n); out[i:e] += s_[:e - i] * amp
out[:SR // 2] *= np.linspace(0, 1, SR // 2); out[-SR // 2:] *= np.linspace(1, 0, SR // 2)
save('amb_sea', out, 2)

# ── 효과음 ──
def sweep(f0, f1, d, wav='sin'):
    tt = t(d); f = np.linspace(f0, f1, len(tt)); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) if wav == 'sin' else np.sign(np.sin(ph))
save('swing', lp(noise(.22), .35) * np.sin(np.linspace(0, np.pi, int(.22 * SR))) ** 2)
tt = t(.25); save('hit', lp(noise(.25), .6) * np.exp(-tt * 30) + np.sin(2 * np.pi * 120 * tt) * np.exp(-tt * 18) * .8)
tt = t(.2); save('punch', np.sin(2 * np.pi * np.cumsum(140 * np.exp(-tt * 8) + 50) / SR) * np.exp(-tt * 20) + lp(noise(.2), .4) * np.exp(-tt * 50) * .5)
c = np.zeros(int(.4 * SR))
for i, f in enumerate([1568, 2093]):
    s = np.sin(2 * np.pi * f * t(.3)) * np.exp(-t(.3) * 12); k = int(i * .06 * SR); c[k:k + len(s)] += s
save('coin', c)
save('pickup', sweep(500, 1100, .12) * env(int(.12 * SR), .005, .05))
ev = [(i * .11, gayageum(f, 1.2) * 1.0) for i, f in enumerate([392, 440, 523.25, 659.25, 783.99])] + [(.6, daegeum(1046.5, .7, .4))]
save('levelup', reverb(mix(1.6, ev, False), .3))
tt = t(.06); save('click', np.sin(2 * np.pi * 900 * tt) * np.exp(-tt * 80) + lp(noise(.06), .7) * np.exp(-tt * 120) * .4)
ev = [(i * .07, np.sin(2 * np.pi * f * t(.5)) * np.exp(-t(.5) * 6)) for i, f in enumerate([523, 659, 784, 1046])]
save('heal', reverb(mix(.9, ev, False), .4))
tt = t(.5); save('fire', lp(noise(.5), .3) * np.exp(-tt * 5) * (1 + .5 * np.sin(2 * np.pi * 18 * tt)) + sweep(300, 120, .5) * np.exp(-tt * 6) * .4)
tt = t(.5); save('water', np.sin(2 * np.pi * np.cumsum(600 + 500 * np.sin(2 * np.pi * 9 * tt) * np.exp(-tt * 4)) / SR) * np.exp(-tt * 6) + lp(noise(.5), .2) * np.exp(-tt * 5) * .5)
tt = t(.3); save('arrow', lp(noise(.3), .7) * np.exp(-((tt - .08) / .06) ** 2) + np.sin(2 * np.pi * 300 * tt) * np.exp(-tt * 25) * .3)
tt = t(.22); save('mon_hurt', sweep(520, 260, .22, 'sq') * np.exp(-tt * 10) * .5 + lp(noise(.22), .4) * np.exp(-tt * 30) * .4)
tt = t(.6); save('mon_die', lp(sweep(400, 70, .6, 'sq'), .3) * np.exp(-tt * 4) + lp(noise(.6), .2) * np.exp(-tt * 8) * .4)
tt = t(.3); save('hurt', np.sin(2 * np.pi * np.cumsum(200 * np.exp(-tt * 5) + 70) / SR) * np.exp(-tt * 10) + lp(noise(.3), .5) * np.exp(-tt * 25) * .6)
ev = [(i * .35, daegeum(f, 1.0, .6)) for i, f in enumerate([392, 349.23, 293.66, 261.63])]
save('death', reverb(mix(2.2, ev, False), .4))
tt = t(.5); save('door', lp(noise(.5), .15) * np.exp(-tt * 6) + np.sin(2 * np.pi * np.cumsum(180 + 40 * np.sin(2 * np.pi * 3 * tt)) / SR) * np.exp(-tt * 5) * .3)
c = np.zeros(int(.5 * SR))
for i, f in enumerate([1318.5, 1760, 2637]):
    s = np.sin(2 * np.pi * f * t(.35)) * np.exp(-t(.35) * 10); k = int(i * .05 * SR); c[k:k + len(s)] += s
save('buy', c)
tt = t(.25); save('equip', lp(noise(.25), .6) * np.exp(-tt * 20) * .6 + np.sin(2 * np.pi * 1200 * tt) * np.exp(-tt * 25) * .5 + np.sin(2 * np.pi * 1800 * tt) * np.exp(-tt * 30) * .3)
save('quest', reverb(mix(1.4, [(i * .14, gayageum(f, 1.0)) for i, f in enumerate([587.33, 659.25, 783.99, 880, 1174.66])], False), .3))
print('sound ok', sorted(os.listdir(OUT)))

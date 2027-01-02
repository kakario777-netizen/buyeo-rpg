"""한 번에 길게 뽑아 낱말 시간이 안 온 것(voice/long.json): 받아쓰기 낱말 시간을 대본에 맞춰 줄 사이 가장 긴 조용한 곳에서 자름 → voice/cuts.json 에 더함"""
import json, re, os, difflib, subprocess, urllib.request
if not os.path.exists('voice/long.json'): raise SystemExit
import numpy as np
from faster_whisper import WhisperModel
D = json.load(open('voice/long.json')); T = {x['id']: x['text'] for x in json.load(open('voice/lines.json')) + json.load(open('voice/extra.json'))}
C = json.load(open('voice/cuts.json')); M = WhisperModel('medium', device='cpu', compute_type='int8') if D else None
k = lambda s: re.sub(r'[^가-힣0-9]', '', re.sub(r'\[[^\]]*\]', '', s))
for w, d in D.items():
    f = f'/tmp/{w}.mp3'; open(f, 'wb').write(urllib.request.urlopen(urllib.request.Request(d['url'], headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read())
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).copy(); dur = len(a) / 16000
    S, _ = M.transcribe(a, language='ko', beam_size=5, word_timestamps=True, condition_on_previous_text=False)
    h = ''; ts = []
    for s in S:
        for x in s.words:
            q = k(x.word); n = max(1, len(q))
            for i, c in enumerate(q): h += c; ts.append(x.start + (x.end - x.start) * (i + .5) / n)
    full = ''; edge = []
    for i in d['ids']: full += k(T[i]); edge.append(len(full))
    mt = np.full(len(full), np.nan)
    for b in difflib.SequenceMatcher(None, full, h, autojunk=False).get_matching_blocks():
        for j in range(b.size): mt[b.a + j] = ts[b.b + j]
    ok = ~np.isnan(mt); mt = np.interp(np.arange(len(full)), np.where(ok)[0], mt[ok]); print(w, '맞은 글자', round(ok.mean(), 2), flush=True)
    e = np.array([np.sqrt((a[i:i + 320] ** 2).mean()) for i in range(0, len(a) - 320, 160)]); q = e < max(.004, np.percentile(e, 90) * .05)   # 10ms 마다 조용한지
    runs = []; st = None
    for i, v in enumerate(list(q) + [False]):
        if v and st is None: st = i
        if not v and st is not None: runs.append((st / 100, i / 100)); st = None
    cut = [0]
    for g in edge[:-1]:
        lo, hi = mt[g - 1] - .15, mt[g] + .15; c = [(min(r[1], hi) - max(r[0], lo), r) for r in runs if r[1] > lo and r[0] < hi]
        b = max(c)[1] if c else (lo, hi); cut.append((b[0] + b[1]) / 2)
    cut.append(dur + .2)
    for i, x, y in zip(d['ids'], cut, cut[1:]): C[i] = [d['url'], round(x, 3), round(y, 3)]; print(i, round(x, 2), round(y, 2), T[i][:40], flush=True)
json.dump(C, open('voice/cuts.json', 'w'), indent=0)

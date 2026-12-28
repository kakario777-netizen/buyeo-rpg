"""voice/urls.json({이름: 받을 주소}, 하루 지나면 못 쓰므로 저장소엔 안 남김. 새로 뽑은 줄만 적음) → 다듬기·크기 맞추기 → godot/snd/voice/*.ogg
크기 맞추기: 줄마다 실제 들리는 크기(LUFS)를 재서 목표에 맞춤. 속삭임은 조금 작게, 외침은 조금 크게."""
import json, os, re, subprocess, urllib.request
from concurrent.futures import ThreadPoolExecutor
OUT = 'godot/snd/voice'; RAW = '/tmp/raw'; os.makedirs(OUT, exist_ok=True); os.makedirs(RAW, exist_ok=True)
L = json.load(open('voice/lines.json')) + (json.load(open('voice/extra.json')) if os.path.exists('voice/extra.json') else []); U = json.load(open('voice/urls.json')) if os.path.exists('voice/urls.json') else {}; BASE = -18.0
C = json.load(open('voice/cuts.json')) if os.path.exists('voice/cuts.json') else {}   # {이름: [주소, 시작초, 끝초]} 한 번에 뽑은 것을 자름
def goal(t):
    g = re.findall(r'\[([^\]]+)\]', t); first = g[:2]
    if any(k in ('whispers', 'hushed') for k in first): return BASE - 1.5
    if any(k in ('shouting', 'loud', 'booming') for k in first): return BASE + 1.0
    return BASE
def ff(*a): return subprocess.run(['ffmpeg', '-y', '-hide_banner', '-nostats', *a], capture_output=True, text=True)
def lufs(f):
    e = ff('-i', f, '-af', 'apad=pad_dur=0.5,ebur128=peak=true', '-f', 'null', '-').stderr.split('Summary:')[-1]
    return float(re.search(r'I:\s+(-?[\d.]+) LUFS', e)[1]), float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', e)[1])
def big(u):
    f = f'{RAW}/b_{abs(hash(u))}.mp3'
    if not os.path.exists(f): open(f, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read())
    return f
def one(x):
    i = x['id']; m, w, w2, o = f'{RAW}/{i}.mp3', f'{RAW}/{i}.wav', f'{RAW}/{i}_2.wav', f'{OUT}/{i}.ogg'
    try:
        if i in C: ff('-ss', str(C[i][1]), '-to', str(C[i][2]), '-i', big(C[i][0]), '-c:a', 'pcm_s16le', '-f', 'wav', m)
        else:
            open(m, 'wb').write(urllib.request.urlopen(urllib.request.Request(U[i], headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read())
        trim = 'silenceremove=start_periods=1:start_threshold=-48dB:start_silence='
        ff('-i', m, '-af', f'highpass=f=70,{trim}0.05,areverse,{trim}0.15,areverse,acompressor=threshold=-24dB:ratio=2.2:attack=8:release=180', '-ac', '1', '-ar', '44100', w)
        before = lufs(m)[0]; t = goal(x['text']); src = w; gain = t - lufs(w)[0]
        for _ in range(3):   # 봉우리를 누르면 살짝 작아지므로 두세 번 다시 맞춤
            ff('-i', w, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.8:attack=3:release=60:level=false', w2)
            d = t - lufs(w2)[0]
            if abs(d) < 0.2: break
            gain += d
        r = ff('-i', w2, '-c:a', 'libvorbis', '-q:a', '2', o)
        if r.returncode: raise Exception(r.stderr[-200:])
        s = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', o], capture_output=True, text=True).stdout)
        a, pk = lufs(o); return i, dict(sec=round(s, 2), before=before, after=a, goal=t, peak=pk)
    except Exception as e:
        print('실패', i, str(e)[:200], flush=True); return i, None
R = json.load(open('voice/len.json')) if os.path.exists('voice/len.json') else {}
for u in {c[0] for c in C.values()}: big(u)
with ThreadPoolExecutor(6) as p: R.update(dict(p.map(one, [x for x in L if x['id'] in U or x['id'] in C])))
json.dump(R, open('voice/len.json', 'w'), indent=0, sort_keys=True)
ok = {k: v for k, v in R.items() if v}; b = [v['before'] for v in ok.values()]; a = [v['after'] for v in ok.values()]
print('성공', len(ok), '/', len(L)); print('맞추기 전', min(b), '~', max(b), ' 맞춘 뒤', min(a), '~', max(a))

"""sfx/urls.json {이름: 주소} → 앞뒤 자르고 크기 맞춰 godot/snd/<이름>.ogg. 주소는 하루 뒤 못 쓰므로 저장소에 안 남김"""
import json, os, re, subprocess, urllib.request
U = json.load(open('sfx/urls.json')); R = json.load(open('sfx/len.json')) if os.path.exists('sfx/len.json') else {}
# 갈래: (가장 큰 순간의 크기, 최대 길이)
def goal(n):
    if n[:2] == 'f_': return -31, .35
    if n[:2] == 'a_': return -24, 99
    if n[:2] == 'h_': return (-24 if n == 'h_miss' else -19), .7
    if n[:2] == 'm_': return (-18 if n in ('m_tiger', 'm_bear', 'm_stone') else -21), 1.5
    if n[:2] == 's_': return -18, 1.8
    if n in ('cat', 'pup', 'hen', 'chick', 'hammer', 'cheer'): return -25, 1.8
    return -21, 1.8
def ff(*a): return subprocess.run(['ffmpeg', '-y', '-hide_banner', '-nostats', *a], capture_output=True, text=True)
def mom(f):
    e = ff('-i', f, '-af', 'apad=pad_dur=1,ebur128', '-f', 'null', '-').stderr
    return max(float(x) for x in re.findall(r'M:\s*(-?[\d.]+)', e))
for n, u in U.items():
    m, w, w2, o = f'/tmp/{n}.mp3', f'/tmp/{n}.wav', f'/tmp/{n}_2.wav', f'godot/snd/{n}.ogg'
    open(m, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=120).read())
    g, mx = goal(n); amb = n[:2] == 'a_'
    if amb: ff('-i', m, '-af', 'highpass=f=60', '-ac', '1', '-ar', '32000', w)
    else:
        ff('-i', m, '-af', 'highpass=f=50,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.01,areverse,silenceremove=start_periods=1:start_threshold=-46dB:start_silence=0.05,areverse', '-ac', '1', '-ar', '44100', w + '.wav')
        d = min(mx, float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', w + '.wav'], capture_output=True, text=True).stdout)); fo = min(.25, d * .35)
        ff('-i', w + '.wav', '-t', str(d), '-af', f'afade=t=out:st={d - fo}:d={fo}', w)
    b = mom(w); k = g - b
    for _ in range(3):
        ff('-i', w, '-af', f'volume={k:.2f}dB,alimiter=limit=0.8:attack=2:release=40:level=false', w2); e = g - mom(w2)
        if abs(e) < .3: break
        k += e
    r = ff('-i', w2, '-c:a', 'libvorbis', '-q:a', '2', o); assert r.returncode == 0, r.stderr[-300:]
    s = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', o], capture_output=True, text=True).stdout)
    R[n] = [round(s, 2), b, round(mom(o), 1), g]; print(n, R[n], flush=True)
json.dump(R, open('sfx/len.json', 'w'), indent=0, sort_keys=True)

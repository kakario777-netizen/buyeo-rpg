"""sfx/urls.json {이름: 주소} → 앞뒤 자르고 크기 맞춰 godot/snd/<이름>.ogg. 주소는 하루 뒤 못 쓰므로 저장소에 안 남김"""
import json, os, re, subprocess, urllib.request
U = json.load(open('sfx/urls.json')); R = json.load(open('sfx/len.json')) if os.path.exists('sfx/len.json') else {}
# 갈래: (가장 큰 순간의 크기, 최대 길이)
X = dict(click=(-27, .18), pickup=(-24, .4), coin=(-23, .6), buy=(-22, .8), equip=(-23, .8), swing=(-25, .45), punch=(-20, .4), hit=(-20, .4), hurt=(-21, .5), arrow=(-22, .7), fire=(-20, .9),
         water=(-21, .9), heal=(-21, 1.6), levelup=(-18, 2.2), mon_die=(-22, .8), death=(-19, 2.2), door=(-22, 1.1), quest=(-21, 1.6), amb_sea=(-24, 99))
def goal(n):
    if n in X: return X[n]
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
    if n[:4] == 'bgm_':   # 음악: 끝과 처음 3초를 겹쳐 이어지게, 전체 크기 -16
        t = 'silenceremove=start_periods=1:start_threshold=-50dB'; ff('-i', m, '-af', f'{t},areverse,{t},areverse', '-ar', '44100', '-ac', '2', w); X3 = 3.0
        d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', w], capture_output=True, text=True).stdout)
        r = ff('-i', w, '-filter_complex', f'[0]atrim={X3}:{d},asetpts=N/SR/TB[a];[0]atrim=0:{X3},asetpts=N/SR/TB[b];[a][b]acrossfade=d={X3 - .01}:c1=qsin:c2=qsin[c]', '-map', '[c]', w2); assert r.returncode == 0, r.stderr[-300:]
        I = lambda f: float(re.findall(r'I:\s*(-?[\d.]+) LUFS', ff('-i', f, '-af', 'ebur128', '-f', 'null', '-').stderr)[-1])
        b = I(w2); r = ff('-i', w2, '-af', f'volume={-16 - b:.2f}dB,alimiter=limit=0.85:level=false', '-c:a', 'libvorbis', '-q:a', '3', o); assert r.returncode == 0, r.stderr[-300:]
        R[n] = [round(d - X3, 2), b, I(o), -16]; print(n, R[n], flush=True); continue
    g, mx = goal(n); amb = n[:2] == 'a_' or n == 'amb_sea'
    if amb: ff('-i', m, '-af', 'highpass=f=60', '-ac', '1', '-ar', '32000', w)
    else:
        pre = max(0, -24 - mom(m))   # 아주 작게 나온 소리는 키운 뒤에 잘라야 뒷부분이 안 날아감
        ff('-i', m, '-af', f'volume={pre:.1f}dB,highpass=f=50,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.01,areverse,silenceremove=start_periods=1:start_threshold=-46dB:start_silence=0.05,areverse', '-ac', '1', '-ar', '44100', w + '.wav')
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

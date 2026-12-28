"""voice/lines.json → 일레븐랩스 v4 → godot/snd/voice/*.ogg. 바뀐 줄만 다시 뽑음(voice/done.json)"""
import json, os, subprocess, sys, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
KEY = os.environ.get('ELEVENLABS_API_KEY', '').strip(); A = 'https://api.elevenlabs.io'; OUT = 'godot/snd/voice'
if not KEY: print('키 없음: ELEVENLABS_API_KEY 를 등록해 주세요'); sys.exit(0)
def call(path, body=None):
    r = urllib.request.Request(A + path, data=json.dumps(body).encode() if body is not None else None, headers={'xi-api-key': KEY, 'Content-Type': 'application/json'})
    return urllib.request.urlopen(r, timeout=180).read()
os.makedirs(OUT, exist_ok=True); L = json.load(open('voice/lines.json')); D = json.load(open('voice/done.json')) if os.path.exists('voice/done.json') else {}
ids = {x['id'] for x in L}
for f in os.listdir(OUT):
    if f.endswith('.ogg') and f[:-4] not in ids: os.remove(f'{OUT}/{f}')
todo = [x for x in L if D.get(x['id']) != x['h'] or not os.path.exists(f"{OUT}/{x['id']}.ogg")]
only = open('voice/run.txt').read().split()[1:]   # 첫 낱말은 메모, 뒤에 이름을 적으면 그것만
if only and only != ['all']: todo = [x for x in todo if x['id'] in only]
print('뽑을 줄', len(todo), '/', len(L), flush=True)
def one(x):
    for n in range(6):
        try:
            mp3 = call(f"/v1/text-to-speech/{x['voice']}?output_format=mp3_44100_128", dict(text=x['text'], model_id='eleven_v4')); break
        except urllib.error.HTTPError as e:
            m = e.read().decode()[:300]
            if e.code in (429, 500, 502, 503) and n < 5: time.sleep(4 * (n + 1)); continue
            print('실패', x['id'], x['voice'], e.code, m, flush=True); return None
        except Exception as e:
            print('다시', x['id'], str(e)[:100], flush=True); time.sleep(5)
    else: return None
    t = f"/tmp/{x['id']}.mp3"; open(t, 'wb').write(mp3); o = f"{OUT}/{x['id']}.ogg"
    r = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', t, '-af', 'silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.15,areverse,loudnorm=I=-18:TP=-2:LRA=9', '-ac', '1', '-ar', '44100', '-c:a', 'libvorbis', '-q:a', '2', o], capture_output=True, text=True)
    if r.returncode: print('변환 실패', x['id'], r.stderr[:200]); return None
    s = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', o], capture_output=True, text=True).stdout or 0)
    print('됨', x['id'], round(s, 1), '초', len([c for c in x['text'].split('] ')[-1]]), flush=True); return x['id'], x['h'], round(s, 2)
with ThreadPoolExecutor(3) as p: R = [r for r in p.map(one, todo) if r]
for i, h, s in R: D[i] = h
json.dump({k: v for k, v in sorted(D.items()) if k in ids}, open('voice/done.json', 'w'), indent=0)
T = json.load(open('voice/len.json')) if os.path.exists('voice/len.json') else {}
T.update({i: s for i, h, s in R}); json.dump(T, open('voice/len.json', 'w'), indent=0, sort_keys=True)
print('끝: 성공', len(R), '실패', len(todo) - len(R))
try: u = json.loads(call('/v1/user/subscription')); print('크레딧', u['character_count'], '/', u['character_limit'])
except Exception as e: print('크레딧 확인 못 함', str(e)[:80])

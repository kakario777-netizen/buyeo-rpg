"""소리를 AI가 듣고 어떤 설명과 가장 가까운지 맞혀 봄 → sfx/check.json (이름: 제 설명의 순위, 1등 설명)"""
import json, subprocess, numpy as np, torch
from transformers import ClapModel, ClapProcessor
P = {k: v for g in json.load(open('sfx/list.json')).values() for k, v in g.items()}; U = json.load(open('sfx/urls.json')); K = list(P)
M = ClapModel.from_pretrained('laion/clap-htsat-unfused').eval(); Q = ClapProcessor.from_pretrained('laion/clap-htsat-unfused'); O = {}
f = lambda n: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'/tmp/{n}.mp3', '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).copy()
with torch.no_grad():
    for n in U:
        try: i = Q(text=[P[k] for k in K], audios=f(n), sampling_rate=48000, return_tensors='pt', padding=True)
        except Exception: i = Q(text=[P[k] for k in K], audio=f(n), sampling_rate=48000, return_tensors='pt', padding=True)
        s = M(**i).logits_per_audio[0].tolist(); r = sorted(range(len(K)), key=lambda j: -s[j]); O[n] = [r.index(K.index(n)) + 1, [K[j] for j in r[:3]]]
MOOD = ['cheerful light traditional Korean folk music', 'sad sorrowful music', 'epic dramatic orchestral music', 'quiet mysterious traditional music', 'scary horror music', 'singing voice']
with torch.no_grad():
    import glob, os
    for n in sorted(os.path.basename(x)[:-4] for x in glob.glob('godot/snd/bgm_*.ogg')):   # 게임에 든 음악 전부를 같은 자로 잼
        a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'godot/snd/{n}.ogg', '-ac', '1', '-ar', '48000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).copy()[48000 * 20:48000 * 30]
        O.setdefault(n, [0, []])
        try: i = Q(text=MOOD, audios=a, sampling_rate=48000, return_tensors='pt', padding=True)
        except Exception: i = Q(text=MOOD, audio=a, sampling_rate=48000, return_tensors='pt', padding=True)
        O[n].append({m: round(x, 2) for m, x in zip(MOOD, M(**i).logits_per_audio[0].softmax(0).tolist())})
json.dump(O, open('sfx/check.json', 'w'), ensure_ascii=False, indent=0); print(O)

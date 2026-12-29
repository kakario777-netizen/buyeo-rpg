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
json.dump(O, open('sfx/check.json', 'w'), ensure_ascii=False, indent=0); print(O)

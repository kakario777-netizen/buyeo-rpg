"""뽑힌 목소리를 받아쓰기해서 대본과 비교. 많이 다른 줄만 voice/check.json"""
import json, re, difflib, subprocess
import numpy as np
from faster_whisper import WhisperModel
M = WhisperModel('small', device='cpu', compute_type='int8'); B = {}
pcm = lambda i: np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f'godot/snd/voice/{i}.ogg', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).copy()
c = lambda s: re.sub(r'[^가-힣0-9]', '', re.sub(r'\[[^\]]*\]', '', s))
import os
for x in [y for y in json.load(open('voice/lines.json')) + json.load(open('voice/extra.json')) if not os.path.exists('voice/cuts.json') or y['id'] in json.load(open('voice/cuts.json'))]:
    s, _ = M.transcribe(pcm(x['id']), language='ko', beam_size=3); h = ''.join(a.text for a in s)
    r = difflib.SequenceMatcher(None, c(x['text']), c(h), autojunk=False).ratio()
    B[x['id']] = [round(r, 2), re.sub(r'\[[^\]]*\] ?', '', x['text']), h.strip()]
json.dump(dict(sorted(B.items(), key=lambda k: k[1][0])), open('voice/check_new.json', 'w'), ensure_ascii=False, indent=0)
print('낮은 순', [(k, v[0]) for k, v in sorted(B.items(), key=lambda k: k[1][0])[:15]])

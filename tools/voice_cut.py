"""일레븐랩스 결과(JSON 파일들) → voice/cuts.json. [long pause] 자리에서 자름. 쓰기: voice_cut.py 결과.json..."""
import json, sys
E = json.load(open('voice/extra.json')); N = {}; C = {}
for x in E: N.setdefault((x['voice'], sum(1 for y in E if y['node'] == x['node'])), []).append(x)
norm = lambda s: ''.join(c for c in s if '가' <= c <= '힣'); import re
strip = lambda s: norm(re.sub(r'\[[^\]]*\]', '', s))
G = {}
for x in E: G.setdefault(x['node'], []).append(x)
for f in sys.argv[1:]:
    d = json.load(open(f)); U = {g['generation_id']: g['download_url'] for g in d['generation_links']}
    for m in d['media']:
        P = m['prompt'].split(' [long pause] '); key = [strip(p) for p in P]
        n = [k for k, L in G.items() if L[0]['voice'] == m['voice']['voice_id'] and [strip(x['text']) for x in L] == key]
        assert len(n) == 1, (n, m['prompt'][:80]); L = G[n[0]]; W = m['words']; seg = [[]]; i = 0
        while i < len(W):
            if W[i]['text'] == '[long' and W[i + 1]['text'] == 'pause]': seg.append([]); i += 2; continue
            if W[i].get('type', 'word') == 'word': seg[-1].append(W[i])
            i += 1
        assert len(seg) == len(L), (n, len(seg), len(L))
        for j, (x, s) in enumerate(zip(L, seg)):
            a = 0 if j == 0 else (seg[j - 1][-1]['end'] + s[0]['start']) / 2; b = m['duration_secs'] + .2 if j == len(L) - 1 else (s[-1]['end'] + seg[j + 1][0]['start']) / 2
            C[x['id']] = [U[m['generation_id']], round(a, 3), round(b, 3)]
json.dump(C, open('voice/cuts.json', 'w'), indent=0); print(len(C), '/', len(E), '빠짐', [x['id'] for x in E if x['id'] not in C][:9])

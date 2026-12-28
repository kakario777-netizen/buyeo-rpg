"""굴 길 넓히기: 동그란 한두 칸 웅덩이는 메우고, 한 칸짜리 좁은 목은 두 칸으로. new_maps.py 끝에서 불림(지도 파일을 바로 고침)"""
import json, glob, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
# 못은 5칸이라 다시 돌려도 메워지지 않음(4칸 미만만 메움)
_M = json.load(open(f'{ROOT}/godot/data/game.json'))['MONSTERS']
def BOSS(k): return _M.get(k, {}).get('boss', False)
def widen(f):
    d = json.load(open(f))
    if d.get('fx') != 'dark': return None
    w, h = d['w'], d['h']; g = [list(r) for r in d['g']]; s = [list(r) for r in d['solid']]; fl = 'p' if sum(r.count('p') for r in d['g']) > sum(r.count('c') for r in d['g']) else 'c'
    seen = set(); pond = 0; carved = 0; gone = 0
    for y in range(h):
        for x in range(w):
            if g[y][x] != '~' or (x, y) in seen: continue
            q = [(x, y)]; seen.add((x, y))
            for a, b in q:
                for i, j in N4:
                    c = (a + i, b + j)
                    if 0 <= c[0] < w and 0 <= c[1] < h and c not in seen and g[c[1]][c[0]] == '~': seen.add(c); q.append(c)
            if len(q) < 4:
                pond += 1
                for a, b in q: g[b][a] = fl; s[b][a] = '0'
    ex = [(e[0], e[1]) for e in d['exits']]
    def ob(x, y): return next((o for o in d['objs'] if o[2] == y and o[1] <= x < o[1] + o[3]), None)
    def free(x, y): return 0 <= x < w and 0 <= y < h and s[y][x] == '0'
    stuck = set()
    for _ in range(600):
        nar = [(x, y) for y in range(2, h - 2) for x in range(2, w - 2) if free(x, y) and (x, y) not in stuck and min(abs(x - a) + abs(y - b) for a, b in ex) > 2
               and ((not free(x - 1, y) and not free(x + 1, y) and free(x, y - 1) and free(x, y + 1)) or (not free(x, y - 1) and not free(x, y + 1) and free(x - 1, y) and free(x + 1, y))
                    or (not any(all(free(x + i + a, y + j + b) for a in (0, 1) for b in (0, 1)) for i in (-1, 0) for j in (-1, 0)) and sum(free(x + a, y + b) for a, b in N4) > 1))]
        if not nar: break
        x, y = nar[0]; best = None
        for i in (-1, 0):
            for j in (-1, 0):
                C = [(x + i + a, y + j + b) for a in (0, 1) for b in (0, 1)]; cost = 0
                for a, b in C:
                    if free(a, b): continue
                    if not (2 <= a < w - 2 and 2 <= b < h - 2) or (ob(a, b) and ob(a, b)[0] == 'cave'): cost += 99; continue
                    cost += 1 if g[b][a] == 'v' and not ob(a, b) else (1.4 if g[b][a] == '~' else 2.5)
                if cost and (best is None or cost < best[0]): best = (cost, C)
        if best is None or best[0] > 20: stuck.add((x, y)); continue
        for a, b in best[1]:
            if free(a, b): continue
            o = ob(a, b)
            if o:
                d['objs'].remove(o); gone += 1
                for k in range(o[3]):
                    if g[o[2]][o[1] + k] in 'cp': s[o[2]][o[1] + k] = '0'
            if g[b][a] not in 'cp': g[b][a] = fl; carved += 1
            s[b][a] = '0'
    st = (int(d['start']['x']), int(d['start']['y']))
    def size(ban):
        q = [st]; S = {st}
        for x, y in q:
            for a, b in N4:
                c = (x + a, y + b)
                if free(*c) and c not in S and c != ban: S.add(c); q.append(c)
        return len(S)
    def cuts():
        n = size(None); return [(x, y) for y in range(2, h - 2) for x in range(2, w - 2) if free(x, y) and (x, y) != st and min(abs(x - a) + abs(y - b) for a, b in ex) > 2 and n - 1 - size((x, y)) > 3]
    C = cuts()
    for _ in range(40):          # 대각선으로 꺾이며 한 칸으로 모이는 목: 곁의 칸을 파서 돌아갈 자리를 냄
        if not C: break
        best = None
        for x, y in C[:1]:
            sq = [(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and 2 <= x + a < w - 2 and 2 <= y + b < h - 2 and not free(x + a, y + b) and not ob(x + a, y + b)]
            for T in [[c] for c in sq] + [[c, e] for i, c in enumerate(sq) for e in sq[i + 1:]]:
                for a, b in T: s[b][a] = '0'
                n = size(None); ok = n - 1 - size((x, y)) <= 3
                for a, b in T: s[b][a] = '1'
                if ok and (best is None or len(T) < len(best)): best = T
        if not best: stuck.add(C[0]); C = C[1:]; continue
        for a, b in best: g[b][a] = fl; s[b][a] = '0'; carved += 1
        C = [c for c in cuts() if c not in stuck]
    new = 0   # 물굴에는 넓은 곳에만 제대로 된 못(둘레로 두 칸 넘게 돌아갈 수 있게)
    if pond:
        W0 = [(q['x'] + a, q['y'] + b) for q in d['spawns'] if 'boss' in q['mon'] or q['n'] == 1 and q['w'] == 1 for a in range(-1, 2) for b in range(-1, 2)] + [(d['start']['x'], d['start']['y'])] + ex
        for x, y in sorted(((x, y) for y in range(3, h - 7) for x in range(3, w - 8)), key=lambda c: (c[0] * 7919 + c[1] * 104729) % 997):
            if new >= 4: break
            R = [(x + a, y + b) for a in range(-2, 5) for b in range(-2, 4)]
            if not all(free(a, b) and g[b][a] == fl for a, b in R) or any(c in R for c in W0): continue
            for a, b in ((0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)):
                if (a, b) != ((0, 0) if (x + y) % 2 else (2, 0)): g[y + b][x + a] = '~'; s[y + b][x + a] = '1'
            new += 1
    bs = [q for q in d['spawns'] if BOSS(q['mon'])]; mv = 0   # 두목 곁(6칸)의 짐승은 멀리 옮겨 한꺼번에 맞지 않게
    for q in d['spawns']:
        if not bs or q in bs or min(max(abs(q['x'] + q['w'] // 2 - b['x']), abs(q['y'] + q['h'] // 2 - b['y'])) for b in bs) > 6: continue
        used = [(o['x'], o['y']) for o in d['spawns']]
        c = [(x, y) for y in range(2, h - 5) for x in range(2, w - 5) if all(free(x + a, y + b) for a in range(3) for b in range(3)) and min(max(abs(x + 1 - b['x']), abs(y + 1 - b['y'])) for b in bs) in range(9, 18)
             and min(abs(x - a) + abs(y - b) for a, b in ex) > 7]
        if not c: continue
        q['x'], q['y'] = max(c, key=lambda c: (min(8, min(max(abs(c[0] - a), abs(c[1] - b)) for a, b in used)), (c[0] * 7919 + c[1] * 104729) % 997)); q['w'] = q['h'] = 3; mv += 1
    if mv: print('  옮긴 짐승', mv, end='')
    print('  못', new, end='')
    d['g'] = [''.join(r) for r in g]; d['solid'] = [''.join(r) for r in s]
    json.dump(d, open(f, 'w'), ensure_ascii=False, separators=(',', ':')); print(' 넓힘', d['id'], '웅덩이', pond, '넓힌 칸', carved, '치운 물건', gone, '못 넓힘', sorted(stuck)); return d['id']
def run(): return [k for k in map(widen, sorted(glob.glob(f'{ROOT}/godot/data/map_*.json'))) if k]
if __name__ == '__main__': run()

# 막대기 자동 찾기 → 지우기 → 같은 크기 칼 붙이기 (안 보이는 칸은 attack_hand.json 손 위치 사용)
import sys, json, math
sys.path.insert(0, 'tools')
from stick import load
from PIL import Image, ImageOps
SP = sys.argv[1]; SWL = int(sys.argv[2]) if len(sys.argv) > 2 else 26
A = load('pixellab/out/t_player_m2_attack3', 'attack3')
H = json.load(open('tools/attack_hand.json'))
def red(p):
    r, g, b, a = p
    return a and 35 <= r <= 200 and r > g * 1.6 and r > b * 1.5
def comps(f):
    W, Hh = f.size; px = f.load(); feet = f.getbbox()[3] - 8
    m = {(x, y) for x in range(W) for y in range(Hh) if y < feet and red(px[x, y])}
    seen = set(); out = []
    for p in m:
        if p in seen: continue
        st = [p]; c = []; seen.add(p)
        while st:
            q = st.pop(); c.append(q)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    r = (q[0]+dx, q[1]+dy)
                    if r in m and r not in seen: seen.add(r); st.append(r)
        out.append(c)
    return out
def ends(c):
    a = max(c, key=lambda q: (q[0]-c[0][0])**2 + (q[1]-c[0][1])**2)
    b = max(c, key=lambda q: (q[0]-a[0])**2 + (q[1]-a[1])**2)
    return a, b, math.dist(a, b)
def stick(f):
    best = None
    for c in comps(f):
        a, b, L = ends(c)
        if L >= 10 and len(c) <= L * 3.5 and (best is None or L > best[2]): best = (a, b, L, c)
    return best
def near(f, g, t):
    # 내가 찍은 선 근처(3칸)의 빨간 픽셀로 막대기 다시 맞추기
    px = f.load(); W, Hh = f.size; feet = f.getbbox()[3] - 6
    L = math.dist(g, t) or 1; ux, uy = (t[0]-g[0])/L, (t[1]-g[1])/L
    pts = []
    for y in range(min(Hh, feet)):
        for x in range(W):
            if not red(px[x, y]) or px[x, y][0] >= 200: continue
            u = (x-g[0])*ux + (y-g[1])*uy; d = abs((x-g[0])*uy - (y-g[1])*ux)
            if -6 <= u <= L + 10 and d <= 3: pts.append((x, y, u))
    if len(pts) < 6: return None
    us = sorted(p[2] for p in pts)
    lo, hi = us[1], us[-2]
    if hi - lo < 6: return None
    a = (g[0] + ux*max(lo, -2), g[1] + uy*max(lo, -2)); b = (g[0] + ux*hi, g[1] + uy*hi)
    return (a, b, math.dist(a, b), [(p[0], p[1]) for p in pts])

def erase(f, st):
    f = f.copy(); px = f.load(); W, Hh = f.size
    (ax, ay), (bx, by), L, c = st
    rm = set(c)
    for y in range(Hh):
        for x in range(W):
            p_ = px[x, y]
            if not p_[3]: continue
            r_, g_, b_ = p_[:3]
            reddish = r_ >= 35 and r_ > g_ * 1.35 and r_ > b_ * 1.3
            if not reddish: continue
            u = ((x-ax)*(bx-ax) + (y-ay)*(by-ay)) / L
            d = abs((x-ax)*(by-ay) - (y-ay)*(bx-ax)) / L
            if r_ >= 200 and u < 5: continue   # 손(살색)은 남김
            if -3 <= u <= L + 6 and d <= 2.6: rm.add((x, y))
    for _ in range(4):
        nxt = []
        for (x, y) in rm:
            cnt = {}
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x+dx, y+dy)
                    if q in rm or not (0 <= q[0] < W and 0 <= q[1] < Hh): continue
                    v = px[q]; cnt[v] = cnt.get(v, 0) + 1
            if cnt:
                v = max(cnt, key=cnt.get)
                if sum(cnt.values()) >= 3 or v[3] == 0: nxt.append(((x, y), v))
        for q, v in nxt: px[q] = v; rm.discard(q)
    for q in rm: px[q] = (0, 0, 0, 0)
    # 몸에서 떨어진 작은 부스러기 지우기
    op = {(x, y) for x in range(W) for y in range(Hh) if px[x, y][3]}
    seen = set()
    for p0 in list(op):
        if p0 in seen: continue
        st = [p0]; c = []; seen.add(p0)
        while st:
            q = st.pop(); c.append(q)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    r = (q[0]+dx, q[1]+dy)
                    if r in op and r not in seen: seen.add(r); st.append(r)
        if len(c) < 15:
            for q in c: px[q] = (0, 0, 0, 0)
    return f
sw0 = Image.open('godot/img/item/w_woodsword_held.png').convert('RGBA')
sword = sw0.resize((max(3, round(sw0.width * SWL / sw0.height)), SWL), Image.LANCZOS)
sword.putdata([p if p[3] > 110 else (0, 0, 0, 0) for p in sword.getdata()])
sword.putdata([(p[0], p[1], p[2], 255) if p[3] else p for p in sword.getdata()])
def put(char, g, ang, behind):
    pad = Image.new('RGBA', (SWL*2+8, SWL*2+8))
    grip = round(SWL * 0.12)
    pad.alpha_composite(sword, (pad.width//2 - sword.width//2, pad.height//2 - SWL + grip))
    r = pad.rotate(-ang, resample=Image.NEAREST)
    layer = Image.new('RGBA', char.size); layer.paste(r, (round(g[0] - r.width/2), round(g[1] - r.height/2)), r)
    out = Image.new('RGBA', char.size)
    if behind: out.alpha_composite(layer); out.alpha_composite(char)
    else: out.alpha_composite(char); out.alpha_composite(layer)
    return out
data = {}
rows = []
for dn in ['south', 'west', 'north']:
    fr = []; data[dn] = []
    for t, f in enumerate(A[dn]):
        mg, mt, bh = H[dn][t]
        st = near(f, mg, mt)
        if st:
            g, tp = st[0], st[1]
            clean = erase(f, st)
        else:
            g, tp = mg, mt; clean = f
        ang = math.degrees(math.atan2(tp[0]-g[0], -(tp[1]-g[1])))
        data[dn].append([g[0], g[1], round(ang, 1), bh, 1 if st else 0])
        fr.append((clean, put(clean, g, ang, bh)))
    rows.append(fr)
rows.insert(2, [(ImageOps.mirror(a), ImageOps.mirror(b)) for a, b in rows[1]])
json.dump(data, open(SP + 'hand_auto.json', 'w'))
for t in range(8): print(t, [data[d][t] for d in data])
# 검수용: 4배, 지운 맨손(분홍 배경) + 칼 붙인 것
st = Image.new('RGBA', (96*8, 96*8), (255, 0, 255, 255))
for i, r in enumerate(rows):
    for t in range(8):
        st.alpha_composite(r[t][0], (t*96, i*192)); st.alpha_composite(r[t][1], (t*96, i*192+96))
st.save(SP + 'chk_sw.png')
frames = []
for t in range(8):
    o = Image.new('RGBA', (96*4, 96*2), (90, 140, 80, 255))
    for i, r in enumerate(rows):
        o.alpha_composite(r[t][1], (i*96, 0)); o.alpha_composite(r[t][0], (i*96, 96))
    frames.append(o.resize((o.width*2, o.height*2), Image.NEAREST).convert('RGB'))
frames[0].save(SP + 'sword_test2.gif', save_all=True, append_images=frames[1:], duration=[120]*7 + [500], loop=0)

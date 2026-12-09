import sys, json, math
sys.path.insert(0, 'tools')
from stick import load, STICK
from PIL import Image, ImageOps
SP = sys.argv[1]
A = load('pixellab/out/t_player_m2_attack3', 'attack3')
H = json.load(open('tools/attack_hand.json'))
sword = Image.open('godot/img/item/w_woodsword_held.png').convert('RGBA')
sword = sword.resize((sword.width // 2 or 1, sword.height // 2), Image.NEAREST)  # 7x40, 위가 칼끝
def erase(f, g, t):
    f = f.copy(); px = f.load(); W, Hh = f.size
    ax, ay = g; bx, by = t
    L = math.hypot(bx-ax, by-ay) or 1
    # 막대기 근처(선에서 2칸) 막대기 색 픽셀 지움 — 손잡이 너머까지 조금 더
    rm = []
    for y in range(Hh):
        for x in range(W):
            p = px[x, y]
            r_, g_, b_ = p[:3]
            if not p[3] or not (r_ >= 35 and r_ > g_ * 1.6 and r_ > b_ * 1.5 and r_ <= 200): continue
            u = ((x-ax)*(bx-ax) + (y-ay)*(by-ay)) / L
            d = abs((x-ax)*(by-ay) - (y-ay)*(bx-ax)) / L
            if -3 <= u <= L + 3 and d <= 2.2: rm.append((x, y))
    rs = set(rm)
    for _ in range(3):
        nxt = []
        for (x, y) in list(rs):
            c = {}
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x+dx, y+dy)
                    if q in rs or not (0 <= q[0] < W and 0 <= q[1] < Hh): continue
                    v = px[q]; c[v] = c.get(v, 0) + 1
            if c:
                v = max(c, key=c.get)
                nxt.append(((x, y), v))
        for q, v in nxt: px[q] = v; rs.discard(q)
    for q in rs: px[q] = (0, 0, 0, 0)
    return f
def put(base, g, t, behind, char):
    ang = math.degrees(math.atan2(t[0]-g[0], -(t[1]-g[1])))  # 0=위, 시계방향
    L = math.hypot(t[0]-g[0], t[1]-g[1])
    s = sword
    k = max(0.45, min(1.0, L / 30))
    s = s.resize((s.width, max(4, int(s.height * k))), Image.NEAREST)
    pad = Image.new('RGBA', (s.height*2+8, s.height*2+8))
    # 손잡이(아래에서 4칸)를 가운데에
    pad.alpha_composite(s, (pad.width//2 - s.width//2, pad.height//2 - s.height + 4))
    r = pad.rotate(-ang, resample=Image.NEAREST)
    pos = (int(g[0] - r.width//2), int(g[1] - r.height//2))
    out = Image.new('RGBA', base.size)
    if behind:
        out.alpha_composite(r, pos) if 0 else None
        tmp = Image.new('RGBA', base.size); tmp.paste(r, pos, r); out = tmp; out.alpha_composite(char)
    else:
        out.alpha_composite(char); tmp = Image.new('RGBA', base.size); tmp.paste(r, pos, r); out.alpha_composite(tmp)
    return out
rows = []
for dn in ['south', 'west', 'north']:
    fr = []
    for t, f in enumerate(A[dn]):
        g, tp, bh = H[dn][t]
        c = erase(f, g, tp)
        fr.append((c, put(f, g, tp, bh, c)))
    rows.append(fr)
rows.insert(2, [(ImageOps.mirror(a), ImageOps.mirror(b)) for a, b in rows[1]])
S = 2; frames = []
for t in range(8):
    o = Image.new('RGBA', (96*4, 96*2), (90, 140, 80, 255))
    for i, r in enumerate(rows):
        o.alpha_composite(r[t][1], (i*96, 0)); o.alpha_composite(r[t][0], (i*96, 96))
    frames.append(o.resize((o.width*S, o.height*S), Image.NEAREST).convert('RGB'))
frames[0].save(SP + 'sword_test.gif', save_all=True, append_images=frames[1:], duration=[120]*7 + [500], loop=0)
st = Image.new('RGBA', (96*8, 96*4), (90, 140, 80, 255))
for i, r in enumerate(rows):
    for t in range(8): st.alpha_composite(r[t][1], (t*96, i*96))
st.resize((st.width*2, st.height*2), Image.NEAREST).save(SP + 'sword_test.png')

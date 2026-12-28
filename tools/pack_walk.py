"""주인공 시트 다시 만들기: 걷기 8칸(player_*_walk.png)·서기·공격·기술.
 - 중심은 '몸'(머리·얼굴) 기준. 칼은 옆으로 나갈 뿐 중심에 안 들어감 → 위아래로 돌아도 몸이 제자리
 - 칸마다 따로 맞추지 않고 동작 전체를 한 번에 맞춤 → 걸을 때 덜컹거리지 않음"""
import sys, io, subprocess; sys.path.insert(0, 'tools')
import numpy as np
from PIL import Image, ImageOps
from pack_hero import anim, rot, recolor as recolor_m, ORDER
from pack_hero_f import recolor as recolor_f, HUES
import bare_fix, bare_fix_f
from stick import load
BASE = '16f10118'; K = 2
def base(p): return Image.open(io.BytesIO(subprocess.check_output(['git', 'show', f'{BASE}:godot/img/chr/{p}']))).convert('RGBA')
A_ = lambda im: np.array(im)[..., 3] > 100
def top(im): return np.where(A_(im).any(1))[0][0]
def head(im, d, y0=None):
    m = A_(im); t = top(im) if y0 is None else y0; r = m[t + 9:t + 17]; xs = np.where(r.any(0))[0]
    return xs[0] if d == 'west' else (xs[0] + xs[-1]) / 2          # 옆모습은 얼굴 앞선(머리채가 흔들려도 그대로), 앞뒤는 머리 가운데
def chest(im):
    m = A_(im); t = top(im); b = np.where(m.any(1))[0][-1]; h = b - t; xs = np.where(m[t + int(h * .36):t + int(h * .46)].any(0))[0]; return (xs[0] + xs[-1]) / 2
def foot(im, c):
    m = A_(im)[:, max(0, int(c) - 13):int(c) + 14]; return np.where(m.any(1))[0][-1]
def put(sheet, im, x, y, cw, ch, c, f):
    big = im.resize((im.width * K, im.height * K), 0); cell = Image.new('RGBA', (cw, ch))
    cell.paste(big, (round(cw / 2 - (c + .5) * K), ch - 2 - (f + 1) * K), big); sheet.alpha_composite(cell, (x * cw, y * ch))
def fix_sword(fr, c):
    """옆걸음: 칸마다 칼 밝기가 달라 번쩍이던 것 → 같은 쇠빛으로"""
    a = np.array(fr).astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]; left = np.arange(a.shape[1])[None, :] < c - 6; low = np.arange(a.shape[0])[:, None] > a.shape[0] * .5
    steel = (a[..., 3] > 0) & left & low & (abs(r - g) < 22) & (abs(g - b) < 26) & (r > 60)
    if steel.any():
        hi = np.percentile(a[..., :3][steel].mean(-1), 92); k = min(1.0, 172 / hi)
        for i in range(3): a[..., i] = np.where(steel, a[..., i] * k, a[..., i])
    gold = (a[..., 3] > 0) & left & low & (r > 150) & (g > 105) & (b < 95) & (r - g < 90)
    for i, v in enumerate((104, 66, 44)): a[..., i] = np.where(gold, v, a[..., i])
    return Image.fromarray(a.astype('uint8'))
def swap_legs(bare, iron):
    """여주 맨손 앞걸음은 발이 거의 안 들려서, 칼 든 걸음의 다리를 가져옴"""
    out = []
    for b, i in zip(bare, iron):
        cb, ci = head(b, 'south'), head(i, 'south'); tb, ti = top(b), top(i); y = 45
        o = b.copy(); w = 13
        o.paste(Image.new('RGBA', (o.width, o.height)), (0, tb + y)); leg = i.crop((int(ci) - w, ti + y, int(ci) + w + 1, i.height)); o.paste(leg, (int(cb) - w, tb + y), leg); out.append(o)
    return out
def build(g, suf, R, W, atk, cast):
    cw, ch = 160, 144; ws = Image.new('RGBA', (cw * 8, ch * 4)); ids = Image.new('RGBA', (cw * 3, ch * 4)); acts = Image.new('RGBA', (192 * 16, 180 * 4))
    for y, d in enumerate(ORDER):
        s = 'west' if d == 'east' else d; fl = d == 'east'
        ci = chest(R[s]); hi = head(R[s], s); w = W[s]
        cwk = ci + np.mean([head(f, s) for f in w]) - hi; fy = max(foot(f, cwk) for f in w)
        if suf == '_iron' and s == 'west': w = [fix_sword(f, cwk) for f in w]
        if s == d or fl:
            fr = []
            L = [(ids, 0, R[s], ci, foot(R[s], ci), cw, ch)] + [(ids, 1 + n, w[k], cwk, fy, cw, ch) for n, k in enumerate((2, 6))] + [(ws, k, w[k], cwk, fy, cw, ch) for k in range(8)]
            for off, S in ((0, atk[s][:8]), (8, cast[s][:8])):
                e = S[7]; ce = ci + head(e, s) - hi; fe = foot(e, ce)
                L += [(acts, off + k, f, ce, fe, 192, 180) for k, f in enumerate(S)]
            for sh, x, im, c, f, a, b in L:
                if fl: im = ImageOps.mirror(im); c = im.width - 1 - c
                put(sh, im, x, y, a, b, c, f)
    for n in range(4):
        for sh, name, a, b in ((ids, '', cw, ch), (ws, '_walk', cw, ch), (acts, '_act', 192, 180)):
            if g == 'm': o = sh if n == 0 else recolor_m(sh, base('player_m_0.png'), base(f'player_m_{n}.png'))
            else: o = recolor_f(sh, HUES[n], a, b)
            o.save(f'godot/img/chr/player_{g}_{n}{suf}{name}.png')
    print(g, suf, 'ok')
if 'chil' in sys.argv:      # 칠지도만
    for g, n, cs in (('m', 't_player_m2_chil', anim('t_player_m2_cast2', 'cast2')), ('f', 't_player_f9a_chil', anim('t_player_f9a_cast', 'cast'))):
        R = rot(n); W = anim(n + '_walk'); R['north'] = W['north'][3]
        try: A = anim(n + '_attack', 'attack')
        except IndexError: A = anim(n + '_attack')
        def wipe(im, side):      # 몸 밖으로 잘못 나온 칼 조각 지우기(옆모습)
            b = np.array(im); c = chest(im); X = np.arange(b.shape[1])[None, :]; t = top(im); bt = np.where(A_(im).any(1))[0][-1]; Y = np.arange(b.shape[0])[:, None]; v = (Y - t) / (bt - t)
            lum = b[..., :3].mean(-1); m = ((X < c - 7) & (v > .5) & (v < .92)) if side == 'front' else ((X > c + 6) & (v > .42) & (v < .66) & ((lum > 95) | (X > c + 9)))
            b[m] = 0; return Image.fromarray(b)
        if g == 'f': A['west'] = [wipe(f, 'front') if i < 4 else f for i, f in enumerate(A['west'])]
        else: W['west'] = [wipe(f, 'back') for f in W['west']]; A['west'][7] = A['west'][6] = A['west'][7]
        A['east'] = [ImageOps.mirror(f) for f in A['west']]; W['east'] = [ImageOps.mirror(f) for f in W['west']]
        build(g, '_chil', R, W, A, cs)
    sys.exit()
c = anim('t_player_m2_cast2', 'cast2')
build('m', '', rot('t_player_m2'), anim('t_player_m2_walk'), bare_fix.fix(load('pixellab/out/t_player_m2_attack4', 'attack4')), c)
A = anim('t_player_m2_iron_attack', 'attack'); A['west'][6] = A['west'][7]
R = rot('t_player_m2_iron'); W = anim('t_player_m2_iron_walk'); R['north'] = W['north'][3]   # 뒷모습 서기 그림은 키가 작아 걸을 때 쑥 커졌음 → 걷기 칸으로
build('m', '_iron', R, W, A, c)
c = anim('t_player_f9a_cast', 'cast'); I = anim('t_player_f9a_iron_walk'); B = anim('t_player_f9a_walk'); B['south'] = swap_legs(B['south'], I['south'])
build('f', '', rot('t_player_f9a'), B, bare_fix_f.fixed(), c)
build('f', '_iron', rot('t_player_f9a_iron'), I, anim('t_player_f9a_iron_attack', 'attack'), c)

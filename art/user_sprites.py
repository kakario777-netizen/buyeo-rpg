"""사용자가 손본 캐릭터·NPC·동물 그림(art/ref/user/*.png)을 게임용 그림 묶음으로 옮김.
 - 배경: 체크무늬(밝은 회색)면 가장자리에서 이어진 밝은 무채색을 지움 / 투명이면 그대로
 - 칸 나누기: 빈 줄·빈 열로 띠를 나눈 뒤, 띠 안에서 다시 빈 열로 하나씩 자름
"""
import numpy as np
from PIL import Image
from scipy import ndimage

def load_cut(p):
    im = Image.open(p)
    a = np.asarray(im.convert('RGBA')).copy()
    if im.mode == 'RGBA' and (a[..., 3] == 0).mean() > .2:
        a[a[..., 3] < 128, 3] = 0; a[a[..., 3] >= 128, 3] = 255
        return a
    rgb = a[..., :3].astype(int); mx = rgb.max(2); mn = rgb.min(2)
    light = (mn >= 190) & (mx - mn <= 14)
    lab, n = ndimage.label(light)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    a[np.isin(lab, list(border)), 3] = 0
    return a

def spans(v, gap=1, minlen=1):
    """1차원 참/거짓 배열에서 연속 구간 (gap 이하 빈칸은 이어 붙임)"""
    out = []; s = None; last = -10
    for i, x in enumerate(v):
        if x:
            if s is None: s = i
            elif i - last > gap + 1: out.append((s, last + 1)); s = i
            last = i
    if s is not None: out.append((s, last + 1))
    return [(a, b) for a, b in out if b - a >= minlen]

def bands(a, gap=3, minh=40):
    fg = a[..., 3] > 0
    return spans(fg.any(1), gap, minh)

def cells(a, y0, y1, gap=3, minw=12):
    fg = a[y0:y1, :, 3] > 0
    out = []
    for x0, x1 in spans(fg.any(0), gap, minw):
        sub = fg[:, x0:x1]; ys = np.nonzero(sub.any(1))[0]
        out.append((x0, y0 + ys[0], x1, y0 + ys[-1] + 1))
    return out

def blobs(a, y0, y1, min_area=600, attach=8):
    """[y0,y1) 범위의 그림 덩어리들 (작은 조각은 가까운 큰 덩어리에 붙임)
    → [[x0,y0,x1,y1, 조각 번호들]] 와 조각 번호 지도"""
    fg = a[..., 3] > 0
    m = np.zeros_like(fg); m[y0:y1] = fg[y0:y1]
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    objs = ndimage.find_objects(lab)
    area = ndimage.sum(m, lab, range(1, n + 1))
    big = [[s[1].start, s[0].start, s[1].stop, s[0].stop, [k + 1]] for k, (s, ar) in enumerate(zip(objs, area)) if ar >= min_area]
    for k, (s, ar) in enumerate(zip(objs, area)):
        if ar >= min_area: continue
        bx = [s[1].start, s[0].start, s[1].stop, s[0].stop]
        best = None
        for b in big:
            if bx[0] >= b[0] - attach and bx[2] <= b[2] + attach and bx[1] >= b[1] - attach and bx[3] <= b[3] + attach:
                # 겹치는 덩어리 중 가운데가 가장 가까운 것
                d = abs((bx[0] + bx[2]) / 2 - (b[0] + b[2]) / 2)
                if best is None or d < best[0]: best = (d, b)
        if best:
            b = best[1]; b[0] = min(b[0], bx[0]); b[1] = min(b[1], bx[1]); b[2] = max(b[2], bx[2]); b[3] = max(b[3], bx[3]); b[4].append(k + 1)
    return big, lab

def crop(a, b, lab):
    """덩어리 하나만 (이웃 덩어리 조각은 빼고) 잘라낸 RGBA"""
    sub = a[b[1]:b[3], b[0]:b[2]].copy()
    keep = np.isin(lab[b[1]:b[3], b[0]:b[2]], b[4])
    sub[~keep, 3] = 0
    return sub

def grid(bs, row_tol=30):
    """덩어리들을 줄(위→아래)·칸(왼→오른)으로 정렬"""
    bs = sorted(bs, key=lambda b: (b[1] + b[3]) / 2)
    rows = []
    for b in bs:
        cy = (b[1] + b[3]) / 2
        if rows and abs(cy - rows[-1][0]) < row_tol: rows[-1][1].append(b)
        else: rows.append([cy, [b]])
    return [sorted(r[1], key=lambda b: b[0]) for r in rows]


# ───────── 게임용 묶음 만들기 ─────────
import os, json
from PIL import ImageDraw
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
REF = os.path.join(ROOT, 'art', 'ref')
OUT = os.path.join(ROOT, 'godot', 'img')
K = 2                     # 새 그림은 예전(48px 칸)의 2배 해상도로 저장, 게임에서 0.5배로 그림
FW, FH = 48 * K, 72 * K

def opaque_bbox(a):
    m = a[..., 3] >= 128
    ys, xs = np.nonzero(m)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1

def resize(sub, s):
    im = Image.fromarray(sub, 'RGBA').convert('RGBa')
    w, h = max(1, round(im.width * s)), max(1, round(im.height * s))
    out = np.asarray(im.resize((w, h), Image.LANCZOS).convert('RGBA')).copy()
    out[..., 3] = np.where(out[..., 3] >= 110, 255, 0)
    return out

def paste(dst, src, x, y):
    h, w = src.shape[:2]
    x, y = int(round(x)), int(round(y))
    sx0, sy0 = max(0, -x), max(0, -y)
    dx0, dy0 = max(0, x), max(0, y)
    w2, h2 = min(w - sx0, dst.shape[1] - dx0), min(h - sy0, dst.shape[0] - dy0)
    if w2 <= 0 or h2 <= 0: return
    s = src[sy0:sy0 + h2, sx0:sx0 + w2]; m = s[..., 3] > 0
    d = dst[dy0:dy0 + h2, dx0:dx0 + w2]; d[m] = s[m]

def shadow(w, h, cx, cy, rx, ry):
    im = Image.new('RGBA', (w * 4, h * 4), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.ellipse([(cx - rx) * 4, (cy - ry) * 4, (cx + rx) * 4, (cy + ry) * 4], fill=(0, 0, 0, 55))
    dr.ellipse([(cx - rx * .7) * 4, (cy - ry * .7) * 4, (cx + rx * .7) * 4, (cy + ry * .7) * 4], fill=(0, 0, 0, 90))
    return np.asarray(im.resize((w, h), Image.LANCZOS)).copy()

def char_sheet(frames, old_path, out_path):
    """frames[d][f] (사용자 그림 조각) → 예전 그림 칸 위치·크기에 맞춰 2배 해상도 묶음"""
    old = np.asarray(Image.open(old_path).convert('RGBA'))
    ob = opaque_bbox(old[0:72, 0:48])
    nb = opaque_bbox(frames[0][0])
    s = (ob[3] - ob[1]) * K / (nb[3] - nb[1])           # 정면 첫 장 키를 예전과 같게
    sheet = np.zeros((FH * 4, FW * 3, 4), np.uint8)
    sh = shadow(FW, FH, FW / 2, 68.5 * K, 11 * K, 2.8 * K)
    for d in range(4):
        for f in range(3):
            cell = sh.copy()
            o = opaque_bbox(old[d * 72:(d + 1) * 72, f * 48:(f + 1) * 48])
            src = frames[d][f]; b = opaque_bbox(src)
            r = resize(src[b[1]:b[3], b[0]:b[2]], s)
            paste(cell, r, (o[0] + o[2]) / 2 * K - r.shape[1] / 2, o[3] * K - r.shape[0])
            sheet[d * FH:(d + 1) * FH, f * FW:(f + 1) * FW] = cell
    Image.fromarray(sheet, 'RGBA').save(out_path)

def mon_sheet(views, old_path, out_path):
    """views = [아래, 왼, 오른, 위] → 한 줄 4칸 (2배 해상도), 크기는 예전 옆모습과 면적이 같게"""
    old = np.asarray(Image.open(old_path).convert('RGBA'))
    of = old[:, :old.shape[1] // 2]
    oarea = (of[..., 3] >= 128).sum()
    nr = views[2]; narea = (nr[..., 3] >= 128).sum()
    s = (oarea * K * K / narea) ** .5
    rs = []
    for v in views:
        b = opaque_bbox(v); rs.append(resize(v[b[1]:b[3], b[0]:b[2]], s))
    cw = max(r.shape[1] for r in rs) + 8; ch = max(r.shape[0] for r in rs) + 12
    sheet = np.zeros((ch, cw * 4, 4), np.uint8)
    for i, r in enumerate(rs):
        cell = shadow(cw, ch, cw / 2, ch - 7, r.shape[1] * .42, 4.5)
        paste(cell, r, cw / 2 - r.shape[1] / 2, ch - 6 - r.shape[0])
        sheet[:, i * cw:(i + 1) * cw] = cell
    Image.fromarray(sheet, 'RGBA').save(out_path)

def flip(a): return a[:, ::-1].copy()

# 사용자 그림 안의 배치 (그룹 세로 범위, 그룹 안 인물 순서와 칸 수)
LAYOUT = {
    'players': ([(43, 590), (663, 1201)], [[('player_f_%d' % i, 3) for i in range(4)], [('player_m_%d' % i, 3) for i in range(4)]]),
    'npc1': ([(55, 470), (530, 970)], [[('npc_chief', 3), ('npc_g_jumo', 4), ('npc_gate', 3), ('npc_gate2', 3), ('npc_hermit', 3), ('npc_jumo', 3)],
                                      [('npc_m_mage', 3), ('npc_m_priest', 3), ('npc_m_rogue', 3), ('npc_m_warrior', 3), ('npc_r_jumo', 4)]]),
    'npc2': ([(60, 500), (560, 1040)], [[('npc_shrine', 3), ('npc_smith', 3), ('npc_storage', 3), ('npc_tailor', 4), ('npc_v_child', 3)],
                                       [('npc_v_elder', 3), ('npc_v_farmer', 3), ('npc_v_guard', 3), ('npc_v_merchant', 4), ('npc_v_woman', 3)]]),
}
# 동물: 그림 안 순서 [정면, 뒷면, 옆A, 옆B], 옆모습이 보는 쪽 (l/r) — 같은 쪽만 있으면 뒤집어 씀
ANIMALS = {'animals': ([(100, 290), (400, 570)], [
    [('bear', 'rr'), ('boar', 'lr'), ('deer', 'rr'), ('dog', 'lr'), ('fox', 'lr')],
    [('rabbit', 'lr'), ('rat', 'rr'), ('snake', 'lr'), ('squirrel', 'lr'), ('wolf', 'lr')]])}

def build():
    done = []
    for f, (groups, people) in LAYOUT.items():
        a = load_cut(os.path.join(REF, 'user', f + '.png'))
        for g, plist in zip(groups, people):
            bs, lab = blobs(a, *g); rows = grid(bs)
            assert len(rows) == 4, (f, g, len(rows))
            col = 0
            for name, n in plist:
                frames = [[crop(a, rows[d][col + k], lab) for k in range(3)] for d in range(4)]   # 4칸짜리는 앞 3칸
                char_sheet(frames, os.path.join(REF, 'old', 'chr', name + '.png'), os.path.join(OUT, 'chr', name + '.png'))
                done.append(name); col += n
            assert col == len(rows[0]), (f, g, col, len(rows[0]))
    for f, (groups, animals) in ANIMALS.items():
        a = load_cut(os.path.join(REF, 'user', f + '.png'))
        for g, alist in zip(groups, animals):
            bs, lab = blobs(a, *g); rows = grid(bs); r = rows[0]
            assert len(r) == len(alist) * 4
            for i, (name, sides) in enumerate(alist):
                fr, bk, s1, s2 = [crop(a, r[i * 4 + k], lab) for k in range(4)]
                if sides == 'lr': left, right = s1, s2
                elif sides == 'rl': left, right = s2, s1
                elif sides == 'rr': right = s1; left = flip(s1)
                else: left = s1; right = flip(s1)
                mon_sheet([fr, left, right, bk], os.path.join(REF, 'old', 'mon', name + '.png'), os.path.join(OUT, 'mon', name + '.png'))
                done.append(name)
    print(len(done), 'sheets')

if __name__ == '__main__':
    build()

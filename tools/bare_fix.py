# 맨손 공격(attack4)에서 픽셀랩이 멋대로 넣은 칼날 지우기
import sys
sys.path.insert(0, 'tools')
from stick import load
def light(p): return p[3] and (sum(p[:3]) > 300 or p[:3] in {(91, 71, 69), (110, 89, 74), (78, 56, 59)})
def fix(A):
    for t in (4, 5):   # 옆: 손(33) 왼쪽 칼날 제거
        f = A['west'][t]; px = f.load()
        for y in range(52, 69):
            for x in range(0, 33): px[x, y] = (0, 0, 0, 0)
    for t in (1, 2):   # 뒤: 머리 위 칼날 제거, 머리와 겹친 칼날은 머리색으로
        f = A['north'][t]; px = f.load()
        for y in range(0, 32):
            for x in range(38, 60):
                p = px[x, y]
                if not p[3]: continue
                if y < 19: px[x, y] = (0, 0, 0, 0); continue
                if light(p):
                    # 왼쪽 이웃이 머리(어두운색)면 머리색, 아니면 투명
                    l = px[x - 1, y]
                    px[x, y] = (33, 19, 30, 255) if (l[3] and sum(l[:3]) < 200 and x <= 52) else (0, 0, 0, 0)
        for y in (27, 28):   # 칼 손잡이 가로대
            for x in range(53, 58): px[x, y] = (0, 0, 0, 0)
        if t == 2:
            for y in (29, 30, 31):
                for x in (56, 57, 58): px[x, y] = (0, 0, 0, 0)
        for y in range(17, 27):
            for x in range(53, 68): px[x, y] = (0, 0, 0, 0)
    return A
if __name__ == '__main__':
    from PIL import Image, ImageOps
    SP = sys.argv[1]
    A = fix(load('pixellab/out/t_player_m2_attack4', 'attack4')); A['east'] = [ImageOps.mirror(f) for f in A['west']]
    D = ['south', 'west', 'east', 'north']
    S = 6
    o = Image.new('RGBA', (80*S*4, 80*S), (90, 140, 80, 255))
    for i, f in enumerate([A['west'][4], A['west'][5], A['north'][1], A['north'][2]]):
        o.alpha_composite(f.crop((0, 0, 80, 80)).resize((80*S, 80*S), Image.NEAREST), (i*80*S, 0))
    o.save(SP + 'blade_fixed.png')
    fr = []
    for t in range(8):
        g = Image.new('RGBA', (96*4, 96), (90, 140, 80, 255))
        for i, d in enumerate(D): g.alpha_composite(A[d][t], (i*96, 0))
        fr.append(g.resize((g.width*2, g.height*2), Image.NEAREST).convert('RGB'))
    fr[0].save(SP + 'bare_attack.gif', save_all=True, append_images=fr[1:], duration=[110]*7 + [500], loop=0)

# 아직 그림이 없는 소품: 이름 적힌 임시 상자 (사용자가 그림을 주면 같은 이름으로 덮어씀)
from PIL import Image, ImageDraw, ImageFont
import os
F = ImageFont.truetype('godot/fonts/GowunBatang-Bold.ttf', 30)
PH = {  # id: (한글 이름, 너비 칸, 높이 px(2배))
    'pyeongsang': ('평상', 2, 80), 'haystack': ('짚더미', 1, 120), 'garden': ('텃밭', 3, 90), 'barn': ('외양간', 3, 230),
    'coop': ('닭장', 1, 120), 'mill': ('디딜방아', 2, 100)}
for k, (name, w, h) in PH.items():
    W = w * 96 - 8; im = Image.new('RGBA', (W, h)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, W - 3, h - 3), 10, fill=(250, 240, 215, 170), outline=(120, 70, 30, 255), width=4)
    tw = d.textlength(name, font=F); d.text(((W - tw) / 2, h / 2 - 18), name, font=F, fill=(90, 50, 20, 255))
    p = f'godot/img/obj2/{k}.png'
    if not os.path.exists(f'art/ref/sabi/{k}.png'): im.save(p)
print('placeholders ok')

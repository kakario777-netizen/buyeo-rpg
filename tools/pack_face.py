# 픽셀랩 얼굴·기술 그림 → 게임 파일
from PIL import Image, ImageDraw
import glob, os
O='pixellab/out/'; os.makedirs('godot/img/portrait',exist_ok=True)
SELF='ferry diver u_granny u_hunter i_chief i_girl'.split()
for d in sorted(glob.glob(O+'f_*')):
    k=os.path.basename(d)[2:]; im=Image.open(sorted(glob.glob(d+'/*.png'))[0]).convert('RGBA')
    im.putalpha(im.getchannel('A').point(lambda a:255 if a>127 else 0)); im.save(f"godot/img/portrait/{k if k in SELF else 'npc_'+k}.png")
PICK=dict(cleave=1,dagger=0,dragon=2,fan=1,frost=0,heal=0,heaven=1,icicle=1,lotus=2,poison=1,shadow=2,slash=0,thunder=0,wall=1,ward=1,whirl=0)
for k in list(PICK)+['ember','roar','spirit','vital']:   # 고리 안쪽 구멍은 한지 색으로 메움
    im=Image.open(f'{O}k_{k}/job_images_{PICK[k]}.png' if k in PICK else f'godot/img/skill/{k}.png').convert('RGBA'); b=im.getbbox(); c=((b[0]+b[2])/2,(b[1]+b[3])/2); r=(b[2]-b[0])*.43
    base=Image.new('RGBA',im.size); ImageDraw.Draw(base).ellipse((c[0]-r,c[1]-r,c[0]+r,c[1]+r),fill=(233,220,190,255)); base.alpha_composite(im); base.save(f'godot/img/skill/{k}.png')

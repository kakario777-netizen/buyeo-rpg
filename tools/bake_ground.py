"""웹 렌더러로 바닥(경계 포함)을 16×16칸 조각 이미지로 구워 godot/ground 에 저장 → WebP 무손실 변환
   python3 tools/bake_ground.py  (먼저 node tools/export_data.js)"""
import asyncio, base64, os
from playwright.async_api import async_playwright
OUT='/home/claude/buyeo-rpg/godot/ground/'
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/opt/pw-browsers/chromium-1243/chrome-linux64/chrome', args=['--allow-file-access-from-files'])
        pg = await b.new_page(viewport={'width':800,'height':600})
        errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto('file:///home/claude/buyeo-rpg/web/index.html'); await pg.wait_for_timeout(5000)
        info = await pg.evaluate("Object.values(MAPS).map(m=>[m.id,m.w,m.h])")
        n=0; tot=0
        for mid,w,h in info:
            os.makedirs(OUT+mid, exist_ok=True)
            for cy in range((h+15)//16):
                for cx in range((w+15)//16):
                    url = await pg.evaluate(f"(()=>{{const m=MAPS['{mid}'];CHUNK_CACHE.clear();const c=groundChunk(m,{cx},{cy});return c.toDataURL('image/png');}})()")
                    data=base64.b64decode(url.split(',')[1]); fn=f"{OUT}{mid}/{cx}_{cy}.png"; open(fn,'wb').write(data); n+=1; tot+=len(data)
        print('chunks',n,'errors',errs[:3])
        await b.close()
asyncio.run(main())

from PIL import Image
import glob
for f in glob.glob(OUT+'*/*.png'):
    Image.open(f).save(f[:-4]+'.webp','WEBP',lossless=True,method=6); os.remove(f)

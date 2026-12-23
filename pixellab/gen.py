# PixelLab 생성기: job.json의 작업을 순서대로 요청 → 완료까지 대기 → 그림을 out/<이름>/ 에 저장
import json, os, sys, time, urllib.request, urllib.error, base64
API = "https://api.pixellab.ai/v2"
T = os.environ.get("PIXELLAB_TOKEN", "")
if not T: sys.exit("토큰 없음")

def req(method, path, body=None, auth=True):
    url = path if path.startswith("http") else API + path
    h = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36", "Accept": "*/*"}
    if auth and url.startswith(API): h["Authorization"] = "Bearer " + T
    r = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=120) as f:
            d = f.read()
            return json.loads(d) if f.headers.get_content_type() == "application/json" else d
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, method, path, e.read()[:800].decode(errors="replace")); return None

def wait(job):
    for _ in range(180):
        j = req("GET", f"/background-jobs/{job}")
        st = (j or {}).get("status")
        if st not in ("processing", "pending", "queued", None): return j
        time.sleep(5)
    return None

def save(obj, out, pre=""):
    # 응답 안의 이미지(URL·base64)를 모두 찾아 저장
    n = 0
    if isinstance(obj, dict):
        if obj.get("type") == "base64" and obj.get("base64"):
            open(f"{out}/{pre or 'img'}.png", "wb").write(base64.b64decode(obj["base64"])); return 1
        for k, v in obj.items(): n += save(v, out, f"{pre}_{k}" if pre else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj): n += save(v, out, f"{pre}_{i}")
    elif isinstance(obj, str) and obj.startswith("http") and any(x in obj.lower() for x in (".png", ".gif", "image", "storage", "blob")):
        d = req("GET", obj, auth=False)
        if isinstance(d, bytes) and d[:4] == b"\x89PNG":
            open(f"{out}/{pre}.png", "wb").write(d); return 1
    return n

job = json.load(open(sys.argv[1])); root = sys.argv[2]
made = {}   # 이번에 만든 캐릭터: 작업 이름 → character_id ("character_ref"로 다음 작업에서 씀)
for d in os.listdir(root) if os.path.isdir(root) else []:   # 예전에 만든 것도 이어 쓰기
    f = f"{root}/{d}/info.json"
    if os.path.exists(f): made[d] = json.load(open(f)).get("id")
print("잔액:", json.dumps(req("GET", "/balance")))
def run(t):
    out = f"{root}/{t['name']}"; os.makedirs(out, exist_ok=True)
    print("==", t["name"], t.get("path", "fetch"))
    if t.get("reference_file"):   # 지금 게임 그림(정면)을 기준 그림으로
        t["body"]["reference_image"] = {"type": "base64", "base64": base64.b64encode(open(t["reference_file"], "rb").read()).decode()}
    if t.get("schema"):   # API 설명에서 필요한 항목만 뽑아 저장(어떤 값을 넣을 수 있는지 확인용)
        sp = req("GET", "/openapi.json", auth=False); keep = {}
        def walk(o):
            if isinstance(o, dict):
                r = o.get("$ref")
                if r and r.split("/")[-1] not in keep:
                    n = r.split("/")[-1]; keep[n] = sp["components"]["schemas"].get(n); walk(keep[n])
                for v in o.values(): walk(v)
            elif isinstance(o, list):
                for v in o: walk(v)
        res = {"all": list(sp["paths"].keys())}
        for q in t["schema"]:
            b = sp["paths"].get(q, {}).get("post", {}); res[q] = {"desc": b.get("description"), "body": b.get("requestBody")}; walk(b.get("requestBody"))
        res["schemas"] = keep; json.dump(res, open(f"{out}/schema.json", "w"), ensure_ascii=False, indent=1); return
    def fill(o):   # {"file": "경로"} → base64 그림
        if isinstance(o, dict):
            if set(o) == {"file"}: return {"type": "base64", "base64": base64.b64encode(open(o["file"], "rb").read()).decode(), "format": "png"}
            return {k: fill(v) for k, v in o.items()}
        return [fill(v) for v in o] if isinstance(o, list) else o
    if t.get("body"): t["body"] = fill(t["body"])
    if t.get("character_ref"):
        t.setdefault("body", {})["character_id"] = made.get(t["character_ref"])
        if not t["body"]["character_id"]: print("캐릭터 없음:", t["character_ref"]); return
    r = {"character_id": t["fetch"]} if t.get("fetch") else ({"background_job_id": t["job"]} if t.get("job") else req("POST", t["path"], t["body"]))
    for _ in range(30):   # 동시 작업 칸이 모자라면(429) 기다렸다 다시
        if r or t.get("fetch"): break
        time.sleep(20); r = req("POST", t["path"], t["body"])
    if not r and t.get("fallback"):   # 크기 등이 안 맞으면 대체 값으로 한 번 더
        t["body"].update(t["fallback"]); r = req("POST", t["path"], t["body"])
    if not r: return
    if not t.get("fetch"): print("응답:", str({k: v for k, v in r.items() if k != "usage"})[:300], "사용:", r.get("usage")); save({k: v for k, v in r.items() if k in ("image", "images")}, out)
    jobs = r.get("background_job_ids") or ([r["background_job_id"]] if r.get("background_job_id") else [])
    for jb in jobs:
        j = wait(jb); print("작업", jb, (j or {}).get("status"))
        if j: save(j.get("last_response"), out, "job")
    cid = r.get("character_id") or t.get("body", {}).get("character_id")
    if cid: made[t["name"]] = cid
    if cid:
        c = req("GET", f"/characters/{cid}")
        if c:
            json.dump({k: v for k, v in c.items()}, open(f"{out}/info.json", "w"), ensure_ascii=False, indent=1)
            print("캐릭터:", c.get("id"), c.get("width"), c.get("height"), c.get("status"), "저장", save(c, out, "c"))
from concurrent.futures import ThreadPoolExecutor   # 서로 안 기대는 작업은 한꺼번에(순서가 필요하면 job.json에 "serial": true)
with ThreadPoolExecutor(1 if job.get("serial") or any("character_ref" in t for t in job["tasks"]) else 5) as ex: list(ex.map(run, job["tasks"]))
print("잔액:", json.dumps(req("GET", "/balance")))

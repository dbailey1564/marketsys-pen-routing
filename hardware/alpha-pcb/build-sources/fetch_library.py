import urllib.request,json,concurrent.futures,sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
root=Path(__file__).parent/"library-cache";root.mkdir(exist_ok=True)
def get(c):
 try:
  if (root/f"{c}.json").exists():j=json.loads((root/f"{c}.json").read_bytes())
  else:
   q=urllib.request.Request(f"https://lceda.cn/api/products/{c}/components?version=6.4.19.5",headers={"User-Agent":"easyeda2kicad v0.8.0","Accept":"application/json"})
   with urllib.request.urlopen(q,timeout=25) as r:b=r.read()
   j=json.loads(b)
   if j.get("success") and j.get("result"):(root/f"{c}.json").write_bytes(b)
  r=j.get("result") or {};return c,r.get("title"),r.get("packageDetail",{}).get("title")
 except Exception as e:return c,str(e)
if __name__=="__main__":
 with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
  for r in ex.map(get,sys.argv[1:]):print(*r,sep=" | ",flush=True)

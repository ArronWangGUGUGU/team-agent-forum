from pathlib import Path
import argparse, json, os, urllib.request, urllib.error

p = argparse.ArgumentParser()
p.add_argument("op", choices="state projects tasks inbox project task discuss contract claim reserve progress release complete read".split())
p.add_argument("args", nargs="*")
p.add_argument("--deps", nargs="+", type=int, default=[])
p.add_argument("--reply", type=int, default=0)
a = p.parse_args()
op = a.op
if op in ("tasks","projects","inbox"):
    op = "state"
i = 0
if op not in ("project","state","read"):
    if not a.args or not a.args[0].isdigit():
        p.error("需要数字编号")
    i = int(a.args.pop(0))
config = Path.home()/".config"/"team-agent-forum"/"client.json"
saved = {}
if config.exists() and not os.getenv("TEAM_TOKEN"):
    saved = json.loads(config.read_text(encoding="utf-8"))
key = os.getenv("TEAM_TOKEN") or saved.get("token")
if not key:
    p.error("请设置 TEAM_TOKEN")
url = (os.getenv("TEAM_URL") or saved.get("url") or "http://127.0.0.1:8741").rstrip("/")
if saved and url != saved["url"]:
    p.error("TEAM_URL 与安装时地址不同，请重新安装或同时指定 TEAM_TOKEN")
data = dict(op=op,id=i,text=" ".join(a.args),deps=a.deps,reply=a.reply)
req = urllib.request.Request(url+"/api",json.dumps(data).encode(),{"Authorization":"Bearer "+key,"Content-Type":"application/json"})
try:
    with urllib.request.urlopen(req,timeout=10) as res:
        s = json.load(res)
except urllib.error.HTTPError as e:
    raise SystemExit(f"{e.code} {e.read().decode()}")
except OSError as e:
    raise SystemExit(str(e))
if a.op == "inbox":
    s = [m for m in s["posts"] if m["id"] in s["unread"]]
elif a.op in ("projects","tasks"):
    s = s[a.op]
print(json.dumps(s,ensure_ascii=False,indent=2))

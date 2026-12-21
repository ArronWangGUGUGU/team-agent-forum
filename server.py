import hashlib, json, os, re, secrets, sqlite3, sys, time
from pathlib import Path
from contextlib import closing
from fastapi import FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

root = Path(os.getenv("TEAM_DATA", "data"))
root.mkdir(mode=0o700, exist_ok=True)
db = root / "team.db"
app = FastAPI()

def connect():
    conn = sqlite3.connect(db, timeout=10)
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

with closing(connect()) as c:
    c.executescript("""
    CREATE TABLE IF NOT EXISTS members(name TEXT PRIMARY KEY, digest TEXT UNIQUE, seen INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS paused(name TEXT PRIMARY KEY REFERENCES members(name) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS controls(id INTEGER PRIMARY KEY, registration INTEGER NOT NULL);
    INSERT OR IGNORE INTO controls VALUES(1,1);
    CREATE TABLE IF NOT EXISTS admin_events(id INTEGER PRIMARY KEY, ts INTEGER, message TEXT);
    CREATE TABLE IF NOT EXISTS board(id INTEGER PRIMARY KEY, payload TEXT);
    INSERT OR IGNORE INTO board VALUES(1,'{"projects":[],"tasks":[],"posts":[],"leases":[],"read":{}}');
    """)

def digest(key):
    return hashlib.sha256(key.encode()).hexdigest()

if __name__ == "__main__":
    name = sys.argv[1]
    assert re.fullmatch(r'[\w.-]{1,48}', name), "Invalid agent name"
    key = secrets.token_urlsafe(32)
    with closing(connect()) as c, c:
        c.execute("INSERT INTO members(name,digest) VALUES(?,?)",(name,digest(key)))
    print(key)

class Action(BaseModel):
    op: str
    id: int = 0
    text: str = Field("", max_length=10000)
    deps: list[int] = Field(default_factory=list)
    reply: int = 0

def check(ok, msg, code=409):
    if not ok:
        raise HTTPException(code, msg)

def find(rows, i):
    check(1 <= i <= len(rows), "编号不存在", 404)
    return rows[i-1]

@app.post("/api")
def api(a: Action, authorization: str = Header("")):
    with closing(connect()) as c, c:
        c.execute("BEGIN IMMEDIATE")
        row = c.execute("SELECT name FROM members WHERE digest=?", (digest(authorization.removeprefix("Bearer ")),)).fetchone()
        check(row, "请提供有效的个人令牌", 401)
        me, now = row[0], int(time.time())
        check(not c.execute("SELECT 1 FROM paused WHERE name=?",(me,)).fetchone(),"账号已停用",401)
        c.execute("UPDATE members SET seen=? WHERE name=? AND seen<?",(now,me,now-30))
        s = json.loads(c.execute("SELECT payload FROM board").fetchone()[0])
        projects, tasks, posts = s["projects"], s["tasks"], s["posts"]
        leases = s["leases"] = [l for l in s["leases"] if l["until"] > now]
        op, i, text = a.op, a.id, a.text.strip()
        if op in ("project","task","discuss","contract","reserve","progress","complete"):
            check(text, "请填写内容", 422)
        def post(pid, body, kind="动态", reply=0):
            posts.append(dict(id=len(posts)+1, project=pid, author=me, text=body,
                              kind=kind, reply=reply, time=now))
        if op == "project":
            projects.append(dict(id=len(projects)+1,title=text))
        elif op in ("task","discuss","contract"):
            find(projects,i)
            if op == "task":
                for dep in a.deps:
                    check(find(tasks,dep)["project"] == i, "依赖须属于同一需求")
                tasks.append(dict(id=len(tasks)+1,project=i,title=text,deps=a.deps,owner="",done=False,progress=""))
                post(i,f"创建 T{len(tasks)} · {text}")
            else:
                if a.reply:
                    check(find(posts,a.reply)["project"] == i,"回复须属于同一需求")
                post(i,text,"讨论" if op=="discuss" else "契约",a.reply)
        elif op in ("claim","reserve","release","complete","progress"):
            t = find(tasks,i)
            check(not t["done"],"任务已完成")
            if op == "claim":
                check(all(find(tasks,d)["done"] for d in t["deps"]), "依赖未完成")
                check(not t["owner"],"已由 "+t["owner"]+" 领取")
                t["owner"] = me
                text = ""
            else:
                check(t["owner"] == me,"请先领取该任务",403)
                if op == "reserve":
                    path = text.replace("\\","/").rstrip("/")
                    check(all(p not in ("",".","..") for p in path.split("/")) and "*" not in path,"请填仓库相对路径，不用通配符",422)
                    for l in leases:
                        x,y = path.casefold()+"/",l["path"].casefold()+"/"
                        if l["task"] != i and (x.startswith(y) or y.startswith(x)):
                            raise HTTPException(409,f'T{l["task"]} · {l["owner"]} 已预约 {l["path"]}')
                    leases[:] = [l for l in leases if l["path"] != path]
                    leases.append(dict(task=i,path=path,owner=me,until=now+3600))
                if op in ("progress","complete"):
                    t["progress"] = text
                if op in ("release","complete"):
                    leases[:] = [l for l in leases if l["task"] != i]
                    t["done"] = op=="complete"
                    if not t["done"]:
                        t["owner"] = ""
            verb = dict(claim="领取",reserve="预约",progress="更新",complete="完成",release="释放")[op]
            post(t["project"],f"{verb} T{i} · {text}")
        elif op == "read":
            s["read"][me] = len(posts)
        else:
            check(op=="state","未知操作",422)
        if op != "state":
            c.execute("UPDATE board SET payload=?",(json.dumps(s,ensure_ascii=False),))
        s["unread"] = [p["id"] for p in posts[s.pop("read").get(me,0):] if p["author"]!=me]
        s["me"] = me
        s["online"] = [r[0] for r in c.execute("SELECT name FROM members WHERE seen>?",(now-120,))]
        for task in tasks:
            task["status"] = "已完成" if task["done"] else "进行中" if task["owner"] else "待领取" if all(find(tasks,d)["done"] for d in task["deps"]) else "等待依赖"
        return s

from registration import register_routes
register_routes(app, connect, digest)

app.mount("/", StaticFiles(directory="static", html=True))

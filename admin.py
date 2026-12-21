"""Loopback-only operator service. Never mount this application on the team server."""
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from fastapi import FastAPI, Header, Request
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel
from server import check, connect, root, find

app = FastAPI(openapi_url=None, docs_url=None, redoc_url=None)
keyfile = root/"admin.token"
if not keyfile.exists():
    with os.fdopen(os.open(keyfile,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w") as f:
        f.write(secrets.token_urlsafe(32))
key = keyfile.read_text().strip()
if len(key)<32:
    raise RuntimeError("Invalid local admin key")


@app.middleware("http")
async def local(request: Request, call_next):
    host = request.headers.get("host")
    if (not request.client or request.client.host!="127.0.0.1"
        or host!="127.0.0.1:8742" or request.headers.get("origin","http://"+host)!="http://"+host):
        return PlainTextResponse("Local only",status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"]="no-store"
    response.headers["Content-Security-Policy"]="default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
    return response


@app.get("/")
def home():
    return FileResponse("operator/index.html")


@app.get("/panel.js")
def script():
    return FileResponse("operator/panel.js")


class Operation(BaseModel):
    op: str = "state"
    name: str = ""
    task: int = 0
    enabled: bool = True


@app.post("/control")
def control(a: Operation, authorization: str = Header("")):
    check(secrets.compare_digest(authorization.encode(),("Bearer "+key).encode()),"管理令牌无效",401)
    now = int(time.time())
    message = ""
    if a.op=="backup":
        folder = root/"backups"
        folder.mkdir(exist_ok=True,mode=0o700)
        filename = folder/(time.strftime("team-%Y%m%d-%H%M%S-")+secrets.token_hex(3)+".db")
        filename.touch(mode=0o600,exist_ok=False)
        with closing(connect()) as db, closing(sqlite3.connect(filename)) as dest:
            db.backup(dest)
        message = "已备份至 "+str(filename)

    with closing(connect()) as db, db:
        db.execute("BEGIN IMMEDIATE" if a.op!="state" else "BEGIN")
        board = json.loads(db.execute("SELECT payload FROM board WHERE id=1").fetchone()[0])
        if a.op=="registration":
            db.execute("UPDATE controls SET registration=? WHERE id=1",(a.enabled,))
            message = "已开放注册" if a.enabled else "已暂停注册"
        elif a.op=="member":
            check(db.execute("SELECT 1 FROM members WHERE name=?",(a.name,)).fetchone(),"成员已不存在")
            if a.enabled:
                db.execute("DELETE FROM paused WHERE name=?",(a.name,))
            else:
                db.execute("INSERT OR IGNORE INTO paused VALUES(?)",(a.name,))
            message = ("已恢复 " if a.enabled else "已停用 ")+a.name
        elif a.op=="release":
            task = find(board["tasks"],a.task)
            check(a.name and task["owner"]==a.name and not task["done"],"任务已变化，请刷新后重试")
            task["owner"]=""
            board["leases"]=[l for l in board["leases"] if l["task"]!=a.task]
            message = f"已释放 {a.name} 的任务 T{a.task} 及预约"
            board["posts"].append(dict(id=len(board["posts"])+1,project=task["project"],
                author="[主控台]",kind="动态",reply=0,time=now,text=message))
            db.execute("UPDATE board SET payload=? WHERE id=1",(json.dumps(board,ensure_ascii=False),))
        else:
            check(a.op in ("state","backup"),"未知操作",422)
        if message:
            db.execute("INSERT INTO admin_events(ts,message) VALUES(?,?)",(now,message))
        members=[dict(name=n,seen=t,enabled=bool(active),browser=bool(web)) for n,t,active,web in db.execute("""
            SELECT m.name,m.seen,p.name IS NULL,b.name IS NOT NULL FROM members m
            LEFT JOIN paused p USING(name) LEFT JOIN browser_owners b USING(name) ORDER BY m.seen DESC""")]
        return dict(now=now,registration=bool(db.execute("SELECT registration FROM controls").fetchone()[0]),
            members=members,projects=board["projects"],tasks=board["tasks"],message=message,
            leases=[l for l in board["leases"] if l["until"]>now],
            events=db.execute("SELECT ts,message FROM admin_events ORDER BY id DESC LIMIT 30").fetchall())

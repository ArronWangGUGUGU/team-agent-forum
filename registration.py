"""Username enrollment and independent browser-held deletion credentials."""
import json
import re
import secrets
import time
import unicodedata
from contextlib import closing

from fastapi import HTTPException, Response
from pydantic import BaseModel, Field


class Enrollment(BaseModel):
    name: str = Field(max_length=48)
    device: str = Field(min_length=64, max_length=64)


def register_routes(app, connect, digest):
    with closing(connect()) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS browser_owners(
            name TEXT PRIMARY KEY, device_hash TEXT NOT NULL, member_hash TEXT NOT NULL)""")

    @app.post("/api/register")
    def register(body: Enrollment, response: Response):
        name = unicodedata.normalize("NFKC", body.name.strip())
        if not re.fullmatch(r"[\w][\w.-]{0,47}", name):
            raise HTTPException(422, "用户名须以文字、数字或下划线开头，可包含点和短横线，最多 48 个字符")
        if not re.fullmatch("[0-9a-f]{64}",body.device):
            raise HTTPException(422,"无效的浏览器凭证")
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT registration FROM controls WHERE id=1").fetchone()[0]:
                raise HTTPException(403,"管理员已暂停新用户注册")
            if any(row[0].casefold()==name.casefold() for row in db.execute("SELECT name FROM members")):
                raise HTTPException(409,"用户名已被使用，请换一个，或用原令牌登录")
            token = secrets.token_urlsafe(32)
            db.execute("INSERT INTO members(name,digest) VALUES(?,?)",(name,digest(token)))
            db.execute("INSERT INTO browser_owners VALUES(?,?,?)",(name,digest(body.device),digest(token)))
        response.headers["Cache-Control"]="no-store"
        return {"name":name,"token":token}

    @app.post("/api/delete-account")
    def delete(body: Enrollment):
        name = body.name
        with closing(connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            owner = db.execute("""SELECT device_hash FROM browser_owners b JOIN members m
                ON b.name=m.name AND b.member_hash=m.digest WHERE b.name=?""",(name,)).fetchone()
            if not owner or not secrets.compare_digest(owner[0],digest(body.device)):
                raise HTTPException(403,"请在注册时的原浏览器中删除账号")
            board = json.loads(db.execute("SELECT payload FROM board WHERE id=1").fetchone()[0])
            board["read"].pop(name,None)
            board["leases"] = [l for l in board["leases"] if l["owner"]!=name]
            for post in board["posts"]:
                if post["author"]==name:
                    post["author"]="[已注销]"
            for task in board["tasks"]:
                if task["owner"]!=name:
                    continue
                task["owner"]="[已注销]" if task["done"] else ""
                if not task["done"]:
                    board["posts"].append(dict(id=len(board["posts"])+1,project=task["project"],
                        author="[系统]",text=f'账号已注销，已释放 T{task["id"]}',kind="动态",reply=0,time=int(time.time())))
            db.execute("UPDATE board SET payload=? WHERE id=1",(json.dumps(board,ensure_ascii=False),))
            db.execute("DELETE FROM browser_owners WHERE name=?",(name,))
            db.execute("DELETE FROM members WHERE name=?",(name,))
        return {"deleted":True}

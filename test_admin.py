"""Local operator tests on an isolated database."""
import os
import sqlite3
import tempfile
from contextlib import closing
from fastapi import HTTPException, Response
from registration import Enrollment

def denied(code, function, *args):
    try:
        function(*args)
    except HTTPException as exc:
        assert exc.status_code==code
    else:
        raise AssertionError("expected failure")

with tempfile.TemporaryDirectory() as d:
    os.environ["TEAM_DATA"]=d
    import admin, server
    routes={r.path:r.endpoint for r in server.app.routes if hasattr(r,"endpoint")}
    assert "/control" not in routes
    register=routes["/api/register"]
    body=Enrollment(name="tester",device="a"*64)
    auth="Bearer "+register(body,Response())["token"]
    def act(op="state",i=0,text=""):
        return server.api(server.Action(op=op,id=i,text=text),auth)
    def control(**kw):
        return admin.control(admin.Operation(**kw),"Bearer "+admin.key)
    denied(401,admin.control,admin.Operation(),auth)
    act("project",text="test")
    act("task",1,"test")
    act("claim",1)
    act("reserve",1,"src")
    control(op="member",name="tester",enabled=False)
    denied(401,act)
    control(op="member",name="tester",enabled=True)
    assert act()["leases"]
    denied(409,admin.control,admin.Operation(op="release",name="wrong",task=1),"Bearer "+admin.key)
    control(op="release",name="tester",task=1)
    assert not act()["leases"] and act()["tasks"][0]["status"]=="待领取"
    control(op="registration",enabled=False)
    denied(403,register,Enrollment(name="new",device="b"*64),Response())
    control(op="registration",enabled=True)
    control(op="backup")
    with closing(sqlite3.connect(next((server.root/"backups").glob("*.db")))) as copy:
        assert copy.execute("PRAGMA integrity_check").fetchone()==("ok",)
    print("Admin PASS")

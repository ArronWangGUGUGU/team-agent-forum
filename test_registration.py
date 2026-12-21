"""Exercise registration and ownership in an isolated team."""
import os
import tempfile
from fastapi import HTTPException, Response
from registration import Enrollment


def rejected(status, fn, *args):
    try:
        fn(*args)
    except HTTPException as exc:
        assert exc.status_code == status
    else:
        raise AssertionError(status)


with tempfile.TemporaryDirectory() as d:
    os.environ["TEAM_DATA"] = d
    import server
    routes = {route.path:route.endpoint for route in server.app.routes if route.path.startswith("/api/")}
    register, delete = routes["/api/register"], routes["/api/delete-account"]
    owner = Enrollment(name="Alice",device="a"*64)
    other = Enrollment(name="Alice",device="b"*64)
    first = register(owner,Response())
    rejected(409,register,Enrollment(name="alice",device=other.device),Response())
    auth = "Bearer "+first["token"]
    rejected(403,delete,other)
    rejected(403,delete,Enrollment(name="Alice",device=first["token"].ljust(64,"0")))
    def act(op,i=0,text=""):
        return server.api(server.Action(op=op,id=i,text=text),auth)
    act("project",text="demo")
    act("task",1,"test")
    act("claim",1)
    act("reserve",1,"src")
    delete(owner)
    rejected(401,act,"state")
    auth = "Bearer "+register(other,Response())["token"]
    rejected(403,delete,owner)
    state=act("state")
    assert not state["leases"] and state["tasks"][0]["status"]=="待领取"
    assert state["posts"][0]["author"]=="[已注销]"
    print("Registration PASS")

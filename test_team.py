import os, tempfile, subprocess, sys, time, socket, json
from concurrent.futures import ThreadPoolExecutor

with tempfile.TemporaryDirectory() as d:
    os.environ["TEAM_DATA"]=d
    keys=[subprocess.check_output([sys.executable,"server.py",name],text=True).strip() for name in ("alice","bob")]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    os.environ["TEAM_URL"]=f"http://127.0.0.1:{port}"
    proc=subprocess.Popen([sys.executable,"-m","uvicorn","server:app","--port",str(port),"--log-level","error"])
    def cli(user,*args):
        return subprocess.run([sys.executable,"team-collaboration/scripts/team.py",*args],env=dict(os.environ,TEAM_TOKEN=keys[user]),text=True,capture_output=True)
    def ok(user,*args):
        r=cli(user,*args)
        assert not r.returncode,r.stderr
        return json.loads(r.stdout)
    try:
        for _ in range(40):
            if not cli(0,"state").returncode: break
            time.sleep(.1)
        ok(0,"project","试验")
        ok(0,"task","1","A")
        ok(0,"task","1","B")
        ok(0,"task","1","C","--deps","1")
        assert "409" in cli(1,"claim","3").stderr
        with ThreadPoolExecutor(2) as pool:
            results=list(pool.map(lambda u:cli(u,"claim","1"),range(2)))
        a,b=sorted(range(2),key=lambda u:results[u].returncode)
        assert results[a].returncode==0 and "409" in results[b].stderr
        ok(b,"claim","2")
        ok(a,"reserve","1","src/api")
        assert "409" in cli(b,"reserve","2","src/api/a.py").stderr
        assert "403" in cli(b,"complete","1","test").stderr
        ok(a,"complete","1","done")
        ok(b,"reserve","2","src/api/a.py")
        ok(b,"claim","3")
        ok(a,"contract","1","GET /test")
        assert ok(b,"inbox")[-1]["kind"]=="契约"
        ok(b,"read")
        assert not ok(b,"inbox")
        print("PASS")
    finally:
        proc.terminate()
        proc.wait()

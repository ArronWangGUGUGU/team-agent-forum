from pathlib import Path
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
        # Install into an isolated home and verify Codex without environment credentials.
        from unittest.mock import patch
        import runpy, hashlib
        bundle = Path("static/install.py")
        assert hashlib.sha256(bundle.read_bytes()).hexdigest() == json.loads(Path("install-hash.json").read_text())
        home = Path(d)/"home"
        with patch.dict(os.environ, HOME=str(home)), patch.object(sys, "argv", [str(bundle),os.environ["TEAM_URL"],"codex"]):
            with patch("getpass.getpass",return_value="invalid"):
                try:
                    runpy.run_path(str(bundle), run_name="__main__")
                except SystemExit as exc:
                    assert "401" in str(exc)
                else:
                    raise AssertionError("invalid token accepted")
                assert not home.exists()
            with patch("getpass.getpass",return_value=keys[0]):
                for _ in range(2):
                    runpy.run_path(str(bundle), run_name="__main__")
            assert not (home/".claude").exists()
            for client in (".agents",):
                target=home/client/"skills/team-collaboration"
                for name in ("SKILL.md","scripts/team.py"):
                    assert (target/name).read_text() == (Path("team-collaboration")/name).read_text()
                assert (target/"LICENSE").read_bytes()==Path("LICENSE").read_bytes()
                env={k:v for k,v in os.environ.items() if k not in ("TEAM_URL","TEAM_TOKEN")}
                state=subprocess.check_output([sys.executable,target/"scripts/team.py","state"],env=env)
                assert json.loads(state)["me"]=="alice"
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

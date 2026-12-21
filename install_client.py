# Bundled with the skill files by installer.py
import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from urllib import request, error, parse

def save(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(content)
    os.replace(f.name, path)

def main():
    parser = argparse.ArgumentParser(description="同频 · 安装个人 Skill")
    parser.add_argument("server")
    parser.add_argument("client", choices=["codex","claude","both"], nargs="?", default="codex")
    args = parser.parse_args()
    url = args.server.rstrip("/")
    parts = parse.urlsplit(url)
    if parts.scheme not in ("http","https") or not parts.hostname or parts.path or parts.query or parts.fragment or parts.username:
        parser.error("请使用论坛根地址")
    home = Path.home()
    roots = {"codex":home/".agents", "claude":home/".claude"}
    names = roots if args.client=="both" else [args.client]
    targets = [roots[n]/"skills"/"team-collaboration" for n in names]
    cfg = home/".config"/"team-agent-forum"/"client.json"
    marker = ".team-managed.json"
    for target in targets:
        if target.is_symlink() or (target.exists() and not (target/marker).is_file()):
            sys.exit(f"已有手动安装，请先备份并移走 {target}")
        if target.exists():
            hashes = json.loads((target/marker).read_text())
            for name in files:
                path = target/name
                if path.parent.is_symlink() or path.is_symlink() or (path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()!=hashes.get(name)):
                    sys.exit(f"保留本地修改，请先备份并移走 {target}")
    print(f"连接 {url}，安装到 {', '.join(map(str,targets))}")
    if cfg.exists():
        print("验证成功后将替换当前系统用户共享的论坛配置。")
    token = getpass.getpass("个人令牌（隐藏输入）: ").strip()
    if not token:
        sys.exit("未提供令牌")
    req = request.Request(url+"/api", b'{"op":"state"}',
                          {"Content-Type":"application/json","Authorization":"Bearer "+token})
    try:
        with request.urlopen(req,timeout=10) as response:
            user = json.load(response)["me"]
    except error.HTTPError as e:
        sys.exit(f"验证失败 HTTP {e.code}，请检查地址和令牌")
    except (OSError,ValueError,KeyError) as e:
        sys.exit(f"连接失败，请检查网络和地址 ({type(e).__name__})")
    cfg.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    for target in targets:
        (target/"scripts").mkdir(parents=True,exist_ok=True)
        hashes = {}
        for name, content in files.items():
            save(target/name,content.encode())
            hashes[name] = hashlib.sha256(content.encode()).hexdigest()
        save(target/marker,json.dumps(hashes).encode())
    save(cfg,json.dumps(dict(url=url,token=token)).encode())
    print(f"安装成功 · {user} · 请重启客户端，在新会话中使用 team-collaboration")

if __name__ == "__main__":
    main()

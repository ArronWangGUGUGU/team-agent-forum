"""Build a self-contained Python installer using only the two public skill files."""
import hashlib
from pathlib import Path

def build():
    root = Path(__file__).resolve().parent
    files = {name: (root/"team-collaboration"/name).read_text(encoding="utf-8")
             for name in ("SKILL.md", "scripts/team.py")}
    files["LICENSE"] = (root/"LICENSE").read_text(encoding="utf-8")
    (root/"static/LICENSE.txt").write_bytes(files["LICENSE"].encode())
    (root/"static/THIRD_PARTY_NOTICES.txt").write_bytes((root/"THIRD_PARTY_NOTICES.txt").read_bytes())
    body = "# coding: utf-8\nfiles = " + repr(files) + "\n" + (root/"install_client.py").read_text(encoding="utf-8")
    output = root/"static/install.py"
    output.write_bytes(body.encode())
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    (root/"install-hash.json").write_text('"'+digest+'"\n')
    print(digest)

if __name__ == "__main__":
    build()

"""Build a self-contained Python installer using only the two public skill files."""
import hashlib
from pathlib import Path

def build():
    root = Path(__file__).resolve().parent
    files = {name: (root/"team-collaboration"/name).read_text(encoding="utf-8")
             for name in ("SKILL.md", "scripts/team.py")}
    body = "files = " + repr(files) + "\n" + (root/"install_client.py").read_text(encoding="utf-8")
    output = root/"static/install.py"
    output.write_bytes(body.encode())
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    (root/"install-hash.json").write_text('"'+digest+'"\n')
    print(digest)

if __name__ == "__main__":
    build()

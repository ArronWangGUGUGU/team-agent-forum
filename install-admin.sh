#!/bin/bash
set -eu
cd "$(dirname "$0")"
label=local.team-agent-forum-admin
domain=gui/$(id -u)
file="$HOME/Library/LaunchAgents/$label.plist"
umask 077
mkdir -p data "$HOME/Library/LaunchAgents"
.venv/bin/python - "$file" "$label" <<'PY'
import pathlib, plistlib, sys
file, label = sys.argv[1:]
base = pathlib.Path.cwd()
config = dict(Label=label, WorkingDirectory=str(base),
              ProgramArguments=[str(base/".venv/bin/python"),"-m","uvicorn","admin:app","--host","127.0.0.1","--port","8742","--no-proxy-headers","--no-access-log"],
              RunAtLoad=True, KeepAlive=True, ThrottleInterval=15, Umask=0o077,
              StandardOutPath=str(base/"data/admin.log"), StandardErrorPath=str(base/"data/admin.log"))
pathlib.Path(file).write_bytes(plistlib.dumps(config))
PY
launchctl bootout "$domain/$label" 2>/dev/null || true
launchctl bootstrap "$domain" "$file"

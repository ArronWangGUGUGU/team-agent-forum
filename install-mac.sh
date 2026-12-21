#!/bin/bash
set -eu
cd "$(dirname "$0")"
ip=${1:-$(ipconfig getifaddr en0)}
label=local.team-agent-forum
domain=gui/$(id -u)
file="$HOME/Library/LaunchAgents/$label.plist"
umask 077
mkdir -p data "$HOME/Library/LaunchAgents"
.venv/bin/python - "$file" "$label" "$ip" <<'PY'
import pathlib, plistlib, sys
file, label, ip = sys.argv[1:]
base = pathlib.Path.cwd()
config = dict(Label=label, WorkingDirectory=str(base),
              ProgramArguments=["/usr/bin/caffeinate","-i",str(base/".venv/bin/python"),"lan.py",ip],
              RunAtLoad=True, KeepAlive=True, ThrottleInterval=15, Umask=0o077,
              StandardOutPath=str(base/"data/service.log"), StandardErrorPath=str(base/"data/service.log"))
pathlib.Path(file).write_bytes(plistlib.dumps(config))
PY
launchctl bootout "$domain/$label" 2>/dev/null || true
launchctl bootstrap "$domain" "$file"
./install-admin.sh

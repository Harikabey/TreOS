#!/bin/bash
set -euo pipefail

config="${HOME}/.config/treos/control.json"
if [ ! -f "$config" ]; then
    config=/etc/treos/tre-control.json
fi

port=$(/usr/bin/python3 -c '
import json
import sys

with open(sys.argv[1], encoding="utf-8") as config_file:
    config = json.load(config_file)
port = config.get("port", 5173)
if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
    raise SystemExit("Tre AI port must be an integer from 1 to 65535")
print(port)
' "$config")

cd /opt/tre-ai
exec /usr/bin/npm run dev -- --host 127.0.0.1 --port "$port" --strictPort

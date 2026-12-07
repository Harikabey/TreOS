#!/bin/bash
set -euo pipefail

app_dir=/opt/tre-ai

if [ ! -d "$app_dir/.git" ]; then
    echo "Tre AI checkout is missing; run tre-ai-setup.sh first." >&2
    exit 1
fi

before=$(runuser -u treos -- git -C "$app_dir" rev-parse HEAD)
runuser -u treos -- git -C "$app_dir" pull --ff-only
after=$(runuser -u treos -- git -C "$app_dir" rev-parse HEAD)

if [ "$before" != "$after" ]; then
    runuser -u treos -- npm --prefix "$app_dir" install
    runuser -u treos -- npm --prefix "$app_dir" run build
    systemctl restart tre-ai.service
fi

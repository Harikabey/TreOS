#!/bin/bash
set -euo pipefail

app_dir=/opt/tre-ai

if ! id treos >/dev/null 2>&1; then
    echo "Required user 'treos' does not exist." >&2
    exit 1
fi

if [ ! -d "$app_dir/.git" ]; then
    if [ -e "$app_dir" ] && [ -n "$(
        find "$app_dir" -mindepth 1 -maxdepth 1 -print -quit
    )" ]; then
        echo "$app_dir exists but is not a Git repository." >&2
        exit 1
    fi
    install -d -o treos -g treos "$app_dir"
    runuser -u treos -- git clone https://github.com/Harikabey/tre-ai.git "$app_dir"
else
    runuser -u treos -- git -C "$app_dir" pull --ff-only
fi

runuser -u treos -- npm --prefix "$app_dir" install
runuser -u treos -- npm --prefix "$app_dir" run build

systemctl enable tre-ai.service
systemctl enable --now tre-ai-update.timer

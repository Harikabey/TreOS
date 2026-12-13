#!/bin/bash
set -euo pipefail

app_dir=/opt/tre-ai
overlay_dir=/usr/share/treos/tre-ai-overlay

if [ ! -d "$app_dir/.git" ]; then
    echo "Tre AI checkout is missing; run tre-ai-setup.sh first." >&2
    exit 1
fi

before=$(runuser -u treos -- git -C "$app_dir" rev-parse HEAD)
runuser -u treos -- git -C "$app_dir" checkout -- \
    package.json package-lock.json electron/main.js electron/preload.js \
    src/hooks/useUserMemory.ts src/vite-env.d.ts
runuser -u treos -- git -C "$app_dir" pull --ff-only
after=$(runuser -u treos -- git -C "$app_dir" rev-parse HEAD)

install -Dm644 "$overlay_dir/electron/main.js" "$app_dir/electron/main.js"
install -Dm644 "$overlay_dir/electron/preload.js" "$app_dir/electron/preload.js"
install -Dm755 "$overlay_dir/tre-system-agent.py" "$app_dir/tre-system-agent.py"
install -Dm755 "$overlay_dir/tre-file-manager.py" "$app_dir/tre-file-manager.py"
install -Dm755 "$overlay_dir/first-boot-wizard.py" "$app_dir/first-boot-wizard.py"
install -Dm755 "$overlay_dir/tre-panel.py" "$app_dir/tre-panel.py"
patch --directory="$app_dir" --strip=1 --fuzz=0 < "$overlay_dir/onboarding-memory.patch"
chown -R treos:treos "$app_dir"

if [ "$before" != "$after" ]; then
    runuser -u treos -- npm --prefix "$app_dir" install
    runuser -u treos -- npm --prefix "$app_dir" run build
    systemctl restart tre-ai.service
fi

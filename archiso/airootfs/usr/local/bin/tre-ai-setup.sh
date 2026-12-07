#!/bin/bash
set -euo pipefail

app_dir=/opt/tre-ai

if ! id treos >/dev/null 2>&1; then
    echo "Required user 'treos' does not exist." >&2
    exit 1
fi

cd /opt
if [ ! -d "$app_dir/.git" ]; then
    if [ -e "$app_dir" ]; then
        echo "$app_dir exists but is not a Git repository." >&2
        exit 1
    fi
    runuser -u treos -- git clone https://github.com/Harikabey/tre-ai.git "$app_dir"
else
    runuser -u treos -- git -C "$app_dir" pull --ff-only
fi

runuser -u treos -- npm --prefix "$app_dir" ci

cat > /etc/systemd/system/tre-ai.service <<'EOF'
[Unit]
Description=Tre AI Web Application
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=treos
Group=treos
WorkingDirectory=/opt/tre-ai
ExecStart=/usr/local/bin/tre-ai-run.sh
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable tre-ai.service
systemctl enable --now tre-ai-update.timer
systemctl restart tre-ai.service

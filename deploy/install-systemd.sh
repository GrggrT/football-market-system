#!/usr/bin/env bash
set -euo pipefail
sudo cp deploy/systemd/app.service /etc/systemd/system/app.service
sudo cp deploy/systemd/app-overnight.service /etc/systemd/system/app-overnight.service
sudo cp deploy/systemd/app-overnight.timer /etc/systemd/system/app-overnight.timer
sudo cp deploy/systemd/app-nightly.service /etc/systemd/system/app-nightly.service
sudo cp deploy/systemd/app-nightly.timer /etc/systemd/system/app-nightly.timer
sudo systemctl daemon-reload
sudo systemctl enable --now app.service
sudo systemctl enable --now app-overnight.timer
sudo systemctl enable --now app-nightly.timer

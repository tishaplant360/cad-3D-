#!/bin/bash
# Step 1: Free /tmp aggressively
find /tmp -mindepth 1 ! -path '/tmp/claude-0*' -delete 2>/dev/null
find /tmp -mindepth 1 -name '*.output' -delete 2>/dev/null

# Step 2: Clean pip cache
pip cache purge 2>/dev/null || true
rm -rf /root/.cache/pip 2>/dev/null || true
rm -rf /home/*/.cache/pip 2>/dev/null || true

# Step 3: Clean apt cache
apt-get clean 2>/dev/null || true
rm -rf /var/cache/apt/archives/*.deb 2>/dev/null || true

# Step 4: Clean large log files
find /var/log -type f -name "*.log" -size +10M -exec truncate -s 0 {} \; 2>/dev/null
find /var/log -type f -name "*.gz" -delete 2>/dev/null
find /var/log -type f -name "*.1" -delete 2>/dev/null
journalctl --vacuum-size=10M 2>/dev/null || true

# Step 5: Clean .pyc and __pycache__ under /workspace (but not official_runs)
find /workspace -path /workspace/official_runs -prune -o -name '__pycache__' -type d -print -exec rm -rf {} + 2>/dev/null
find /workspace -path /workspace/official_runs -prune -o -name '*.pyc' -type f -delete 2>/dev/null

# Step 6: Clean /tmp more aggressively
rm -rf /tmp/tmp* /tmp/pip* /tmp/*.tmp /tmp/*.log 2>/dev/null || true

# Step 7: Clean other caches
rm -rf /root/.cache/matplotlib 2>/dev/null || true
rm -rf /root/.cache/torch 2>/dev/null || true
rm -rf /root/.cache/huggingface 2>/dev/null || true
rm -rf /root/.local/share/Trash 2>/dev/null || true

echo "Cleanup complete"
df -h /

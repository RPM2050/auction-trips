#!/bin/sh
# Runs the road data check and keeps its memory (which alert was sent on which day) on the "watch" branch. It touches no other branch.
# Usage: sh helper/watch.sh        Needs push access to this repository.
set -u
R=https://github.com/RPM2050/auction-trips; D=$(mktemp -d); HERE=$(cd "$(dirname "$0")" && pwd)
if git clone -q --depth 1 --single-branch -b watch "$R" "$D/w" 2>/dev/null; then :; else
  git init -q "$D/w" && git -C "$D/w" remote add origin "$R" && git -C "$D/w" checkout -q -b watch; fi
[ -f "$D/w/last.json" ] || echo '{}' > "$D/w/last.json"
python3 "$HERE/health.py" "$D/w/last.json" || echo "ALERT: The road data check could not start, so road updates are not being watched. Look at the road line in the app, and tell the Pass Runner chat."
git -C "$D/w" add last.json
if ! git -C "$D/w" diff --cached --quiet 2>/dev/null; then
  git -C "$D/w" -c user.name="Pass Runner" -c user.email="noreply@anthropic.com" commit -qm "Road data check" && { git -C "$D/w" push -q origin HEAD:refs/heads/watch 2>/dev/null || { sleep 5; git -C "$D/w" push -q origin HEAD:refs/heads/watch 2>/dev/null; } || echo "NOTE: memory was not saved, so this may be repeated."; }
fi
rm -rf "$D"

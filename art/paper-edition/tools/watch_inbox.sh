#!/bin/bash
# Waits for a complete zip to land in art/inbox, prints its name and stops.
cd "$(dirname "$0")/../../art/inbox" || exit 1
while true; do
  while IFS= read -r -d '' file; do
    before=$(stat -f %z "$file")
    sleep 5
    after=$(stat -f %z "$file" 2>/dev/null)
    if [ "$before" = "$after" ] && unzip -tqq "$file" >/dev/null 2>&1; then
      echo "arrived: $file ($after bytes)"
      exit 0
    fi
  done < <(find . -maxdepth 1 -name '*.zip' -print0)
  sleep 10
done

#!/usr/bin/env bash
# Schedules every fact-checked, rendered video that has not been sent to Buffer yet.
# A video counts as sent once its release holds buffer-post.json, so nothing is ever scheduled twice.
set -uo pipefail
shopt -s nullglob
if [[ -z "${BUFFER_API_KEY:-}" ]]; then echo "BUFFER_API_KEY secret not set: skipping auto-posting"; exit 0; fi
failed=0
for f in scripts/*.json; do
  id=$(basename "$f" .json)
  [[ "$(jq -r '.status // "checked"' "$f")" == "checked" ]] || continue
  assets=$(gh release view "$id" --json assets -q '.assets[].name' 2>/dev/null) || continue
  grep -qx "$id-package.zip" <<<"$assets" || continue          # not rendered or QC failed
  if grep -qx "buffer-post.json" <<<"$assets"; then continue; fi  # already scheduled
  dir=$(mktemp -d)
  gh release download "$id" -p reel.mp4 -p caption.txt -D "$dir" || { failed=1; continue; }
  if python3 publish.py "$f" "$dir" > "$dir/buffer-post.json"; then
    gh release upload "$id" "$dir/buffer-post.json" --clobber || failed=1
    echo "scheduled $id: $(jq -r .scheduled_for "$dir/buffer-post.json")"
  else
    echo "::error::could not schedule $id on Buffer"; failed=1
  fi
done
exit $failed

#!/usr/bin/env bash
# Renders each script that has no complete release yet and saves it as a DRAFT (never public).
# FORCE=<script-id> re-renders one story as a new version; old releases are never overwritten.
set -uo pipefail
shopt -s nullglob
mkdir -p logs; failed=0
for f in scripts/*.json; do
  id=$(basename "$f" .json); tag="$id"
  status=$(jq -r '.status // "checked"' "$f")
  # a manual re-render (FORCE) may also redo an already-posted story; it is saved as a new version and never auto-posted
  if [[ "$status" != "checked" && ! ( -n "${FORCE:-}" && "$id" == "$FORCE" && "$status" == "posted" ) ]]; then
    echo "skip $id: status is $status (only fact-checked scripts are rendered)"; continue; fi
  if [[ "$(jq -r '.look // ""' "$f")" == "3d" ]]; then continue; fi      # drawn by render3d.yml
  if [[ -n "${FORCE:-}" ]]; then
    [[ "$id" == "$FORCE" ]] || continue
    n=2; while gh release view "$id-v$n" >/dev/null 2>&1; do n=$((n+1)); done; tag="$id-v$n"
  elif gh release view "$tag" --json assets -q '.assets[].name' 2>/dev/null | grep -qx "$id-package.zip"; then
    echo "skip $id: already packaged"; continue
  fi
  # second attempt resumes from finished shots
  if ! { python render.py "$f" 2>&1 | tee "logs/$id.log"; } && ! { python render.py "$f" 2>&1 | tee -a "logs/$id.log"; }; then
    echo "::error::render failed for $id (see the logs artifact)"; failed=1; continue
  fi
  gh release view "$tag" >/dev/null 2>&1 || gh release create "$tag" --draft --title "REVIEW: $tag" --notes-file "out/$id/post.md" || { failed=1; continue; }
  # package.zip goes last: its presence marks the release as complete
  gh release upload "$tag" out/$id/{reel.mp4,cover.jpg,caption.txt,post.md,qc_report.md,sources_and_licenses.md,storyboard.md,captions.srt} --clobber \
    && gh release upload "$tag" "out/$id/$id-package.zip" --clobber || failed=1
done
exit $failed

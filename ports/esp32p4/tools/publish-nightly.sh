#!/usr/bin/env bash
# Puts the nightly build in the web flasher. Run by .github/workflows/nightly.yml.
#
#   ports/esp32p4/tools/publish-nightly.sh <folder with both zips> <name>
#
# Replaces only firmware/nightly/ in the branch gh-pages, the rest of the site
# stays as publish-flasher.sh left it. The site is one commit without history,
# as with publish-flasher.sh, so that the binaries do not pile up.

set -euo pipefail

ZIPS="$(cd "${1:?folder with the zips}" && pwd)"
NAME="${2:?name of the build}"
SPECTER_DIR="$(cd "$(dirname -- "$0")/../../.." && pwd)"
cd "$SPECTER_DIR"

COMMIT="$(git rev-parse HEAD)"
REMOTE="$(git remote get-url origin)"
REPO="$(printf '%s\n' "$REMOTE" | sed -E 's#^(https://github.com/|git@github.com:)##; s#\.git$##')"

TMP="$(mktemp -d)"
trap 'cd "$SPECTER_DIR"; git worktree remove --force "$TMP/site" 2>/dev/null || true; rm -rf "$TMP"' EXIT

# Unpack and check everything before touching the site
stage() { # <zip prefix> <folder>
  local zip="$1-$NAME.zip" dir="$TMP/nightly/$2" f
  [ -f "$ZIPS/$zip" ] || { echo "missing $zip" >&2; exit 1; }
  mkdir -p "$dir"
  unzip -q "$ZIPS/$zip" -d "$dir"
  for f in flasher_args.json bootloader.bin partition-table.bin specter-diy.bin storage-reset.bin SHA256SUMS.txt; do
    [ -f "$dir/$f" ] || { echo "$zip has no $f" >&2; exit 1; }
  done
  (cd "$dir" && shasum -a 256 -c SHA256SUMS.txt > /dev/null)
  if grep -qa SPECTER-USB-DEBUG-BUILD "$dir"/*.bin; then
    echo "$zip was built with USB debug" >&2; exit 1
  fi
  cp "$ZIPS/$zip" "$dir/"
  printf '{"tag": "%s", "url": "https://github.com/%s/commit/%s", "published": "%s", "zip": "%s", "commit": "%s"}\n' \
    "$NAME" "$REPO" "$COMMIT" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$zip" "$COMMIT" > "$dir/release.json"
}
stage specter-diy-wave_43 wave_43
stage specter-diy-wave_43_v3 wave_43_v3

git fetch -q --depth 1 origin gh-pages
BEFORE="$(git rev-parse FETCH_HEAD)"
git worktree add -q --detach "$TMP/site" "$BEFORE"
cd "$TMP/site"
rm -rf firmware/nightly
cp -R "$TMP/nightly" firmware/nightly
git add -A firmware/nightly
TREE="$(git write-tree)"
SITE="$(git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
  commit-tree "$TREE" -m "Publish web flasher with $NAME")"
# Refused if someone published the site in the meantime
git push -q --force-with-lease="gh-pages:$BEFORE" origin "$SITE:refs/heads/gh-pages"
echo "Published $NAME"

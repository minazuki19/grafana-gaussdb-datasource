#!/usr/bin/env bash
# Use the upstream version shipped with the checked-out source.
set -euo pipefail
version=$(node -p 'require("./.release-please-manifest.json")["."]')
if [[ ! "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "Expected a stable upstream version in .release-please-manifest.json" >&2
  exit 1
fi
if [[ -n "${1:-}" && "$1" != "v$version" ]]; then
  echo "Tag $1 does not match upstream version v$version" >&2
  exit 1
fi
npm version "$version" --no-git-tag-version --allow-same-version --ignore-scripts
test "$(node -p 'require("./package.json").version')" = "$version"
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
  echo "tag=v$version" >> "$GITHUB_OUTPUT"
fi

#!/usr/bin/env bash
# Run in a disposable, full checkout of main. Do not execute upstream build code here.
set -euo pipefail
test -z "$(git status --porcelain)"
upstream=grafana/grafana-postgresql-datasource
tag=$(gh api "repos/$upstream/releases/latest" --jq .tag_name)
[[ $tag =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]
current=v$(jq -er '.["."]' .release-please-manifest.json)
[[ $current =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]
if [[ $tag == "$current" ]] || ! printf '%s\n' "$current" "$tag" | sort -VC; then
  echo "Already at $current (upstream $tag)"
  exit 0
fi

branch="sync/postgresql-$tag"
git fetch --no-tags "https://github.com/$upstream.git" "refs/tags/$tag"
source_sha=$(git rev-parse 'FETCH_HEAD^{commit}')
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
if ! git merge --no-commit --no-ff "$source_sha"; then
  git rev-parse --verify MERGE_HEAD
fi
# Retain fork-specific automation, packaging and user documentation.
git rm -rfq -- .github scripts README.md UPSTREAM.md
git restore --source=HEAD --staged --worktree -- .github scripts README.md UPSTREAM.md
# Release bumps touch adjacent lines to the fork's package name and description.
# Normalize only those fields, then require a clean three-way merge.
for file in package.json package-lock.json; do
  if git ls-files -u -- "$file" | grep -q .; then
    tmp=$(mktemp -d)
    for stage in 1 2 3; do
      git show ":$stage:$file" | sed \
        -e 's/"name": "grafana-postgresql-datasource"/"name": "minazuki19-gaussdb-datasource"/g' \
        -e 's/"description": "PostgreSQL datasource for Grafana"/"description": "GaussDB and openGauss data source for Grafana"/' > "$tmp/$stage"
    done
    git merge-file -p "$tmp/2" "$tmp/1" "$tmp/3" > "$file"
    git add -- "$file"
  fi
done
if [[ -n $(git ls-files -u) ]]; then
  echo "::error::Resolve upstream conflicts manually before releasing $tag"
  git diff --name-only --diff-filter=U
  exit 1
fi
test "v$(jq -er '.["."]' .release-please-manifest.json)" = "$tag"
jq -e '.id == "minazuki19-gaussdb-datasource" and .executable == "gpx_gaussdb_datasource"' src/plugin.json
grep -Fq '"gitcode.com/opengauss/openGauss-connector-go-pq"' pkg/postgresql/postgres.go
title="Sync Grafana PostgreSQL $tag"
git commit -m "$title"
if git show-ref --verify --quiet "refs/remotes/origin/$branch"; then
  # Retry only the identical candidate. Never overwrite a maintainer's edits.
  git diff --exit-code --quiet "origin/$branch" HEAD
  sha=$(git rev-parse "origin/$branch")
else
  git push origin "HEAD:refs/heads/$branch"
  sha=$(git rev-parse HEAD)
fi
api="repos/$GITHUB_REPOSITORY/pulls"
pr=$(gh api "$api?state=all&base=main&head=$GITHUB_REPOSITORY_OWNER:$branch" \
  --jq '.[0].number // empty')
if [[ -z $pr ]]; then
  pr=$(gh api "$api" -f base=main -f head="$branch" -f title="$title" \
    -f body="Upstream https://github.com/$upstream/releases/tag/$tag ($source_sha). Merge and publish after tests and platform builds pass." --jq .number)
fi
gh api "$api/$pr" | jq -e --arg sha "$sha" --arg repo "$GITHUB_REPOSITORY" \
  '.state == "open" and (.draft == false) and .head.sha == $sha and .head.repo.full_name == $repo'
printf 'pr=%s\nsha=%s\ntag=%s\n' "$pr" "$sha" "$tag" >> "$GITHUB_OUTPUT"

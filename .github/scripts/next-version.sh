#!/usr/bin/env bash
# Prints the version to release next, or nothing if there is nothing to release.
# Usage: next-version.sh [patch|minor|major]
#
# Without an argument, the highest release label of all pull requests merged since
# the last release counts. This way a failed release is made up for by the next run.
# Before the first release, all pull requests count and the version starts at 0.0.0.
set -euo pipefail

last=$(git tag --list 'v*.*.*' --sort=-v:refname | head -n 1)
if [[ -z $last ]]; then
    last=v0.0.0 commits=HEAD
else
    commits=$last..HEAD
fi
[[ $last =~ ^v([0-9]+)\.([0-9]+)\.([0-9]+)$ ]] || { echo "Unexpected version tag '$last'." >&2; exit 1; }
major=${BASH_REMATCH[1]} minor=${BASH_REMATCH[2]} patch=${BASH_REMATCH[3]}

bump=${1:-}
if [[ -z $bump ]]; then
    # One line per label: <merge commit> <label>
    merged=$(gh pr list --state merged --base main --limit 100 --json mergeCommit,labels \
        --jq '.[] | .mergeCommit.oid + " " + .labels[].name')
    labels=$(grep -F -f <(git rev-list "$commits") <<<"$merged" || true)
    for level in major minor patch; do
        if grep -q " release:$level\$" <<<"$labels"; then
            bump=$level
            break
        fi
    done
fi

case $bump in
    major) echo "$((major + 1)).0.0" ;;
    minor) echo "$major.$((minor + 1)).0" ;;
    patch) echo "$major.$minor.$((patch + 1))" ;;
    '') echo "No release label since $last." >&2 ;;
    *) echo "Unknown level '$bump'." >&2; exit 2 ;;
esac

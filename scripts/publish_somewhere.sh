#!/usr/bin/env bash
# Publish headlines.json and state.json together as one parentless commit on the somewhere-data branch.
set -euo pipefail
h=$(git hash-object -w "$1/headlines.json")
s=$(git hash-object -w "$1/state.json")
tree=$(printf '100644 blob %s\theadlines.json\n100644 blob %s\tstate.json\n' "$h" "$s" | git mktree)
commit=$(git commit-tree "$tree" -m "Somewhere, Today headlines")
git push --force origin "$commit:refs/heads/somewhere-data"

#!/usr/bin/env bash
# Publish this project to https://github.com/Carrie37ai/AI-Chatbot-Support
set -euo pipefail

REPO_OWNER="Carrie37ai"
REPO_NAME="AI-Chatbot-Support"
REPO_DESC="AI agent for support — RAG chatbot over PDF, DOCX, and TXT with cited sources"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

cd "$ROOT"

if [[ -f .env ]]; then
  echo "OK: .env exists and is gitignored (secrets stay local)."
fi
if git check-ignore -q .env 2>/dev/null; then
  :
else
  echo "ERROR: Add .env to .gitignore before publishing." >&2
  exit 1
fi

git add -A
if git diff --cached --quiet 2>/dev/null; then
  echo "Nothing new to commit."
else
  git commit -m "$(cat <<'EOF'
Initial release: AI support agent with RAG.

Full-stack document Q&A: FastAPI, React, ChromaDB, PostgreSQL, Docker.
EOF
)"
fi

REMOTE="https://github.com/${REPO_OWNER}/${REPO_NAME}.git"

if ! git remote get-url origin &>/dev/null; then
  git remote add origin "$REMOTE"
else
  git remote set-url origin "$REMOTE"
fi

if command -v gh &>/dev/null; then
  if ! gh auth status &>/dev/null; then
    echo "Run: gh auth login"
    exit 1
  fi
  if ! gh repo view "${REPO_OWNER}/${REPO_NAME}" &>/dev/null; then
    gh repo create "${REPO_OWNER}/${REPO_NAME}" \
      --public \
      --description "$REPO_DESC" \
      --source=. \
      --remote=origin \
      --push
    echo "Created and pushed: https://github.com/${REPO_OWNER}/${REPO_NAME}"
    exit 0
  fi
fi

echo "Pushing to ${REMOTE} ..."
echo "If the repo does not exist yet, create it at:"
echo "  https://github.com/new?name=${REPO_NAME}&description=$(python3 -c "import urllib.parse; print(urllib.parse.quote('$REPO_DESC'))")"
echo "  Owner: ${REPO_OWNER} — do NOT initialize with README."
git push -u origin main

echo "Done: https://github.com/${REPO_OWNER}/${REPO_NAME}"

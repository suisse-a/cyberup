#!/bin/sh
# Hook pre-push (via pre-commit) : interdit de pousser directement sur main.
# Le dépôt est privé sur GitHub Free : pas de protection de branche côté serveur.
if [ "${PRE_COMMIT_REMOTE_BRANCH:-}" = "refs/heads/main" ]; then
  echo "Push direct sur main interdit : passe par une branche et une PR (CONTRIBUTING.md)."
  exit 1
fi

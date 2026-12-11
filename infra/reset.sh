#!/usr/bin/env bash
# Fresh demo: remove ONLY what the factory wrote (registry, specs, evals, local state and generated agents).
# Keeps the knowledge docs, the bucket and any deployed Cloud Run services.
set -euo pipefail
cd "$(dirname "$0")/.."
source .env
echo "This deletes gs://${BUCKET}/registry.json, gs://${BUCKET}/specs/, gs://${BUCKET}/evals/,"
echo ".factory/state/ and agents/*/ (generated code). Knowledge docs and Cloud Run services are kept."
read -r -p "Type 'reset' to continue: " ok
[[ "$ok" == "reset" ]] || { echo "Cancelled."; exit 1; }
uv run python - <<'PY'
import sys; sys.path.insert(0, ".")
from google.cloud import storage
from factory import config
b = storage.Client(project=config.PROJECT_ID).bucket(config.BUCKET)
for prefix in ("specs/", "evals/", "registry.json"):
    for blob in b.client.list_blobs(config.BUCKET, prefix=prefix):
        blob.delete(); print("deleted", blob.name)
PY
rm -rf .factory/state
find agents -mindepth 1 -maxdepth 1 -type d -exec rm -rf {} +
echo "Reset done."

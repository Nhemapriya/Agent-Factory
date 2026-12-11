#!/usr/bin/env bash
# One-time setup: enable the APIs and create the bucket with the knowledge docs.
set -euo pipefail
cd "$(dirname "$0")/.."
source .env
GC="gcloud --project=${PROJECT_ID}"
echo "1/2  Enabling APIs (Vertex AI, Cloud Run, Cloud Build, Artifact Registry, Storage, IAM)"
$GC services enable aiplatform.googleapis.com run.googleapis.com cloudbuild.googleapis.com \
  artifactregistry.googleapis.com storage.googleapis.com iam.googleapis.com
echo "2/2  Bucket gs://${BUCKET} (labels app=agent-factory, purpose=talk-demo) + knowledge docs"
uv run python infra/seed.py
echo "Done. Next: make local"

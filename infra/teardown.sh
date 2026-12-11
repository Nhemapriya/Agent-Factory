#!/usr/bin/env bash
# Delete the Cloud Run services and per-agent service accounts created by this factory.
# Only touches services labelled app=agent-factory. The bucket is kept unless you say so.
set -euo pipefail
cd "$(dirname "$0")/.."
source .env
GC="gcloud --project=${PROJECT_ID}"
SERVICES=$($GC run services list --region="$REGION" --filter="metadata.labels.app=agent-factory" --format="value(metadata.name)")
SAS=$($GC iam service-accounts list --filter="displayName:'Agent Factory:'" --format="value(email)")
echo "Cloud Run services: ${SERVICES:-none}"
echo "Service accounts:   ${SAS:-none}"
read -r -p "Type 'delete' to remove them: " ok
[[ "$ok" == "delete" ]] || { echo "Cancelled."; exit 1; }
for s in $SERVICES; do $GC run services delete "$s" --region="$REGION" --quiet; done
for sa in $SAS; do $GC iam service-accounts delete "$sa" --quiet; done
read -r -p "Also delete the bucket gs://${BUCKET} and everything in it? Type 'bucket' to confirm: " b
[[ "$b" == "bucket" ]] && gcloud storage rm -r "gs://${BUCKET}" --project="$PROJECT_ID" || echo "Bucket kept."

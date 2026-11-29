#!/usr/bin/env bash
# Nettoyage GCP du projet 9 (non exécuté : projet jamais déployé).
# Usage : PROJECT_ID=mon-projet ./cleanup_gcp.sh   (DELETE_DB=yes pour la base)
set -uo pipefail
PROJECT_ID="${PROJECT_ID:?définir PROJECT_ID}"
REGION="${REGION:-europe-west1}"
INVOKER="pubsub-invoker@${PROJECT_ID}.iam.gserviceaccount.com"
DETECTOR="detector-sa@${PROJECT_ID}.iam.gserviceaccount.com"
gcloud config set project "$PROJECT_ID"

gcloud pubsub subscriptions delete sensor-events-push sensor-events-dlq-pull --quiet
gcloud pubsub topics delete sensor-events sensor-events-dlq --quiet
gcloud run services delete anomaly-detector --region "$REGION" --quiet
gcloud artifacts repositories delete cloud-run-source-deploy --location "$REGION" --quiet
gcloud projects remove-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${DETECTOR}" --role=roles/datastore.user --condition=None >/dev/null
gcloud iam service-accounts delete "$DETECTOR" --quiet
gcloud iam service-accounts delete "$INVOKER" --quiet
if [[ "${DELETE_DB:-}" == "yes" ]]; then
  gcloud firestore databases delete --database="(default)" --quiet
fi
echo "Terminé. Vérifier aussi les buckets Cloud Build et les rôles des membres."

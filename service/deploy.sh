#!/usr/bin/env bash
# Déploiement du service de détection (Étudiant 2).
# Usage : PROJECT_ID=mon-projet REGION=europe-west1 ./deploy.sh
set -euo pipefail

PROJECT_ID="${PROJECT_ID:?définir PROJECT_ID}"
REGION="${REGION:-europe-west1}"
SERVICE="anomaly-detector"
SA_NAME="detector-sa"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
THRESHOLD="${THRESHOLD:-35}"

gcloud config set project "$PROJECT_ID"

# 1. Compte de service dédié (moindre privilège : Firestore uniquement)
gcloud iam service-accounts create "$SA_NAME" \
  --display-name="Service de detection d'anomalies" || true
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:${SA_EMAIL}" \
  --role="roles/datastore.user"

# 2. Déploiement depuis les sources (Dockerfile), sans accès public
gcloud run deploy "$SERVICE" \
  --source . \
  --region "$REGION" \
  --service-account "$SA_EMAIL" \
  --no-allow-unauthenticated \
  --set-env-vars "THRESHOLD=${THRESHOLD}" \
  --max-instances 3

gcloud run services describe "$SERVICE" --region "$REGION" --format='value(status.url)'

# 3. À donner à l'Étudiant 1 : l'URL ci-dessus pour l'abonnement push, et
#    autoriser le compte de service de l'abonnement (ex. pubsub-invoker) à invoquer :
# gcloud run services add-iam-policy-binding "$SERVICE" --region "$REGION" \
#   --member="serviceAccount:pubsub-invoker@${PROJECT_ID}.iam.gserviceaccount.com" \
#   --role="roles/run.invoker"

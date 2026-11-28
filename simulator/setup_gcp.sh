#!/usr/bin/env bash
set -euo pipefail

PROJECT_ID="${PROJECT_ID:?Définir PROJECT_ID}"
MEMBERS="${MEMBERS:-}"
TOPIC="sensor-events"
DLQ_TOPIC="sensor-events-dlq"
DLQ_SUB="sensor-events-dlq-pull"
PUSH_SUB="sensor-events-push"
PUSH_SA_NAME="pubsub-invoker"
PUSH_SA="${PUSH_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

gcloud config set project "$PROJECT_ID"
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')
PUBSUB_AGENT="service-${PROJECT_NUMBER}@gcp-sa-pubsub.iam.gserviceaccount.com"

if [[ "${1:-}" != "push" ]]; then
  echo ">> Activation des API"
  gcloud services enable \
    pubsub.googleapis.com run.googleapis.com firestore.googleapis.com \
    artifactregistry.googleapis.com cloudbuild.googleapis.com \
    logging.googleapis.com monitoring.googleapis.com

  echo ">> Rôles IAM pour les coéquipiers"
  for m in $MEMBERS; do
    for role in roles/pubsub.editor roles/run.admin roles/datastore.owner \
                roles/artifactregistry.writer roles/cloudbuild.builds.editor \
                roles/iam.serviceAccountUser roles/logging.viewer roles/monitoring.editor; do
      gcloud projects add-iam-policy-binding "$PROJECT_ID" \
        --member="user:${m}" --role="$role" --condition=None >/dev/null
    done
    echo "   $m : OK"
  done

  echo ">> Topics et subscription de lecture de la DLQ"
  gcloud pubsub topics create "$TOPIC"
  gcloud pubsub topics create "$DLQ_TOPIC"
  gcloud pubsub subscriptions create "$DLQ_SUB" --topic="$DLQ_TOPIC"

  echo ">> Service account utilisé par Pub/Sub pour appeler Cloud Run (OIDC)"
  gcloud iam service-accounts create "$PUSH_SA_NAME" --display-name="Pub/Sub push invoker"

  echo ">> Autoriser Pub/Sub à publier dans la DLQ"
  gcloud pubsub topics add-iam-policy-binding "$DLQ_TOPIC" \
    --member="serviceAccount:${PUBSUB_AGENT}" --role=roles/pubsub.publisher
  echo "Étape 1 terminée. Donnez à l'étudiant 2 le compte : $PUSH_SA (il doit lui accorder run.invoker)."
fi

if [[ "${1:-}" == "push" ]]; then
  SERVICE_URL="${SERVICE_URL:?Définir SERVICE_URL (URL Cloud Run)}"
  echo ">> Subscription push + retry + dead-letter"
  gcloud pubsub subscriptions create "$PUSH_SUB" \
    --topic="$TOPIC" \
    --push-endpoint="${SERVICE_URL}/" \
    --push-auth-service-account="$PUSH_SA" \
    --push-auth-token-audience="$SERVICE_URL" \
    --ack-deadline=30 \
    --min-retry-delay=10s --max-retry-delay=300s \
    --dead-letter-topic="$DLQ_TOPIC" --max-delivery-attempts=5

  gcloud pubsub subscriptions add-iam-policy-binding "$PUSH_SUB" \
    --member="serviceAccount:${PUBSUB_AGENT}" --role=roles/pubsub.subscriber
  echo "Subscription push créée."
fi

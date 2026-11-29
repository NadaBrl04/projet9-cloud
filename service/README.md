# Service de détection (Étudiant 2)

Service Flask déployable sur Cloud Run : reçoit les messages Pub/Sub (push), détecte les dépassements de seuil et écrit une alerte dans Firestore de façon idempotente.

## Fichiers

| Fichier | Rôle |
|---|---|
| `main.py` | Service (POST `/`, GET `/healthz`) |
| `Dockerfile`, `requirements.txt` | Conteneur (gunicorn, port 8080) |
| `deploy.sh` | Compte de service `detector-sa` (rôle `datastore.user`) + `gcloud run deploy` sans accès public |
| `test_service.py` | Tests locaux (Firestore simulé), sans GCP |
| `check_alerts.py` | Affiche les alertes de la collection `alerts` |

## Comportement

| Cas | Réponse | Log |
|---|---|---|
| Message invalide (champ manquant, type, base64, timestamp) | 400 (retry puis DLQ) | `message_invalide` |
| `temperature <= THRESHOLD` | 200, rien écrit | `temperature_normale` |
| `temperature > THRESHOLD`, nouvel `event_id` | 200, alerte créée | `alerte_creee` |
| `event_id` déjà présent | 200, aucun doublon | `doublon_ignore` |
| Erreur Firestore transitoire | 500 (Pub/Sub réessaie) | `erreur_firestore` |

Idempotence : `event_id` = ID du document, écriture avec `create()`, `AlreadyExists` traité comme un succès.

Variables d'environnement : `THRESHOLD` (défaut `35`), `COLLECTION` (défaut `alerts`), `PORT` (défaut `8080`).

## Test local avec les émulateurs (Windows, un terminal par ligne)

Prérequis : gcloud CLI, composants `beta pubsub-emulator cloud-firestore-emulator`, Java 25+.

```
gcloud beta emulators pubsub start --project=local-project --host-port=localhost:8085
gcloud emulators firestore start --host-port=localhost:8081
```

Service :

```
cd service
set FIRESTORE_EMULATOR_HOST=localhost:8081
set GOOGLE_CLOUD_PROJECT=local-project
set THRESHOLD=35
python main.py
```

Topics, abonnement push et tests :

```
cd simulator
set GCP_PROJECT=local-project
set PUBSUB_EMULATOR_HOST=localhost:8085
python local_setup.py
python simulator.py --mode normal --count 3
python simulator.py --mode anomaly --count 1
python simulator.py --replay <EVENT_ID> --times 3
python simulator.py --mode invalid --count 1
```

Vérification Firestore :

```
cd service
set FIRESTORE_EMULATOR_HOST=localhost:8081
set GOOGLE_CLOUD_PROJECT=local-project
python check_alerts.py
```

## Déploiement réel (si facturation activée)

```
PROJECT_ID=<projet> REGION=europe-west1 ./deploy.sh
```

Puis donner l'URL du service à l'Étudiant 1 (`SERVICE_URL=... ./setup_gcp.sh push`) et autoriser `pubsub-invoker` avec `roles/run.invoker` (commande en commentaire à la fin de `deploy.sh`).

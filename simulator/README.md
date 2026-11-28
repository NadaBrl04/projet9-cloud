# Simulateur de capteurs - Projet 9 (Étudiant 1)

## Rôle
Producteur : génère des températures et les publie sur le topic Pub/Sub `sensor-events`.

## Note sur l'environnement
La facturation du projet GCP n'a pas pu être activée (carte virtuelle refusée).
Le travail a donc été réalisé avec l'émulateur Pub/Sub de Google (gcloud beta emulators).
Le code est identique à celui qui serait utilisé sur le vrai Pub/Sub : seule la variable
PUBSUB_EMULATOR_HOST change. Le script setup_gcp.sh est fourni pour une mise en place réelle.

## Schéma du message

| Champ | Type | Exemple | Rôle |
|---|---|---|---|
| event_id | texte (UUID) | 70218e57-3f9b-41ed-a012-da7a4c3f3a32 | identifiant unique, clé du document Firestore (idempotence) |
| sensor_id | texte | S01 | capteur émetteur (S01, S02, S03) |
| temperature | nombre | 41.6 | mesure en degrés Celsius |
| timestamp | texte (ISO 8601) | 2026-11-28T12:16:54Z | date de la mesure (UTC) |

Seuil d'alerte : 35 °C (variable THRESHOLD).

## Lancer l'émulateur (onglet 1)

    gcloud beta emulators pubsub start --project=local-project --host-port=localhost:8085

## Préparer topics et subscriptions (onglet 2)

    cd ~/simulator
    export GCP_PROJECT=local-project
    export PUBSUB_EMULATOR_HOST=localhost:8085
    python local_setup.py

## Utilisation du simulateur

| Commande | Effet attendu |
|---|---|
| python simulator.py --mode normal --count 3 | températures 20-30 °C, aucune alerte |
| python simulator.py --mode anomaly --count 1 | dépassement du seuil, une alerte |
| python simulator.py --mode mixed --count 30 --anomaly-rate 0.2 | mélange réaliste |
| python simulator.py --mode invalid --count 1 | message sans température, rejeté puis envoyé en DLQ |
| python simulator.py --replay EVENT_ID --times 3 | même message republié 3 fois, une seule alerte attendue |

Chaque message publié est enregistré dans sent_events.jsonl (utilisé par --replay).

## Tests réalisés
- normal : 3 messages publiés, températures entre 20 et 30 °C
- anomalie : 41.6 °C, message publié
- invalide : message sans champ temperature, publié (rejet attendu côté service)
- replay : même event_id publié 3 fois (pubsub_id différents)

## Option embarquée (ESP32 / Raspberry Pi)
1. Raspberry Pi : lecture d'un capteur (DHT22 ou DS18B20), puis même fonction publish() en Python.
2. ESP32 : MQTT vers un broker (Mosquitto), puis un pont MQTT vers Pub/Sub, ou POST HTTPS vers un service Cloud Run qui publie dans Pub/Sub.

# Etudiant 1 : Simulateur + Pub/Sub (emulateur local)

## Lancer
1. Terminal A (laisser ouvert) :
   docker run --rm -p 8086:8085 gcr.io/google.com/cloudsdktool/google-cloud-cli:emulators gcloud beta emulators pubsub start --project=projet-capteurs --host-port=0.0.0.0:8085
2. Terminal B :
   $env:PUBSUB_EMULATOR_HOST="localhost:8086"
   pip install google-cloud-pubsub
   python setup_pubsub.py
   python simulator.py --count 5
   python simulator.py --duplicate
   python read_messages.py

## Options du simulateur
--count, --interval (frequence), --anomaly-rate, --duplicate
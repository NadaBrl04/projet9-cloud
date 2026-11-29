"""Affiche les alertes Firestore (pour les captures d'écran).
Local : FIRESTORE_EMULATOR_HOST=localhost:8081 GOOGLE_CLOUD_PROJECT=local-project python check_alerts.py
"""
from google.cloud import firestore

docs = list(firestore.Client().collection("alerts").stream())
print(f"{len(docs)} alerte(s) dans 'alerts'")
for d in docs:
    print(d.id, d.to_dict())

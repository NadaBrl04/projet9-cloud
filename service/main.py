"""Service de détection d'anomalies - Cloud Run (Projet n°9, Étudiant 2).

Reçoit l'enveloppe Pub/Sub (push) sur POST /, valide le message,
applique la règle de seuil et écrit l'alerte dans Firestore de façon
idempotente (event_id = ID du document, create() + AlreadyExists = succès).
"""
import base64
import binascii
import json
import math
import os
import sys
from datetime import datetime, timezone

from flask import Flask, request
from google.api_core.exceptions import AlreadyExists
from google.cloud import firestore

THRESHOLD = float(os.environ.get("THRESHOLD", "35"))
COLLECTION = os.environ.get("COLLECTION", "alerts")

app = Flask(__name__)
_db = None


def get_db():
    global _db
    if _db is None:
        _db = firestore.Client()
    return _db


def log(severity, event, **fields):
    """Log structuré JSON (reconnu par Cloud Logging : severity + message)."""
    entry = {"severity": severity, "message": event, "event": event, **fields}
    print(json.dumps(entry, default=str), file=sys.stdout, flush=True)


class InvalidMessage(Exception):
    pass


def parse_timestamp(value):
    try:
        ts = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        raise InvalidMessage("timestamp invalide (ISO 8601 attendu)")
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    return ts


def decode_and_validate(envelope):
    """Retourne le message validé (dict) ou lève InvalidMessage."""
    if not isinstance(envelope, dict) or not isinstance(envelope.get("message"), dict):
        raise InvalidMessage("enveloppe Pub/Sub invalide")
    data = envelope["message"].get("data")
    if not data:
        raise InvalidMessage("champ message.data absent")
    try:
        payload = json.loads(base64.b64decode(data, validate=True).decode("utf-8"))
    except (binascii.Error, ValueError, UnicodeDecodeError):
        raise InvalidMessage("données non décodables (base64/JSON)")
    if not isinstance(payload, dict):
        raise InvalidMessage("le message doit être un objet JSON")

    for field in ("event_id", "sensor_id", "temperature", "timestamp"):
        if field not in payload:
            raise InvalidMessage(f"champ obligatoire manquant : {field}")
    for field in ("event_id", "sensor_id"):
        if not isinstance(payload[field], str) or not payload[field].strip():
            raise InvalidMessage(f"{field} doit être une chaîne non vide")
    if "/" in payload["event_id"]:
        raise InvalidMessage("event_id ne doit pas contenir '/'")
    temp = payload["temperature"]
    if isinstance(temp, bool) or not isinstance(temp, (int, float)) or not math.isfinite(temp):
        raise InvalidMessage("temperature doit être un nombre fini")
    payload["_ts"] = parse_timestamp(payload["timestamp"])
    return payload


@app.post("/")
def handle_pubsub():
    envelope = request.get_json(silent=True)
    try:
        msg = decode_and_validate(envelope)
    except InvalidMessage as exc:
        log("WARNING", "message_invalide", reason=str(exc))
        return ("", 400)  # 400 -> retries puis dead-letter topic

    event_id, sensor_id, temp = msg["event_id"], msg["sensor_id"], float(msg["temperature"])

    if temp <= THRESHOLD:
        log("INFO", "temperature_normale", event_id=event_id, sensor_id=sensor_id,
            temperature=temp, threshold=THRESHOLD)
        return ("", 200)

    alert = {
        "event_id": event_id,
        "sensor_id": sensor_id,
        "temperature": temp,
        "threshold": THRESHOLD,
        "timestamp": msg["_ts"],
        "created_at": firestore.SERVER_TIMESTAMP,
    }
    try:
        get_db().collection(COLLECTION).document(event_id).create(alert)
    except AlreadyExists:
        log("INFO", "doublon_ignore", event_id=event_id, sensor_id=sensor_id)
        return ("", 200)  # idempotence : doublon = succès
    except Exception as exc:  # erreur transitoire -> 500 pour que Pub/Sub réessaie
        log("ERROR", "erreur_firestore", event_id=event_id, error=str(exc))
        return ("", 500)

    log("NOTICE", "alerte_creee", event_id=event_id, sensor_id=sensor_id,
        temperature=temp, threshold=THRESHOLD)
    return ("", 200)


@app.get("/healthz")
def healthz():
    return ("ok", 200)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))


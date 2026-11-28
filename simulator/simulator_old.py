import argparse
import json
import random
import time
import uuid
from datetime import datetime, timezone

from google.cloud import pubsub_v1

PROJECT_ID = "projet-capteurs"
TOPIC_ID = "sensor-temperatures"

SENSORS = ["capteur-01", "capteur-02", "capteur-03", "capteur-04", "capteur-05"]

publisher = pubsub_v1.PublisherClient()
topic_path = publisher.topic_path(PROJECT_ID, TOPIC_ID)


def make_event(anomaly=False):
    if anomaly:
        temp = round(random.uniform(60, 100), 1)   # temperature anormale
    else:
        temp = round(random.uniform(20, 30), 1)    # temperature normale
    return {
        "event_id": str(uuid.uuid4()),
        "sensor_id": random.choice(SENSORS),
        "temperature": temp,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def publish(event):
    data = json.dumps(event).encode("utf-8")
    future = publisher.publish(topic_path, data)
    future.result()  # attend la confirmation de Pub/Sub
    print("Publie :", json.dumps(event))


parser = argparse.ArgumentParser()
parser.add_argument("--count", type=int, default=10, help="nombre de messages")
parser.add_argument("--interval", type=float, default=1.0, help="secondes entre messages")
parser.add_argument("--anomaly-rate", type=float, default=0.2, help="probabilite d'anomalie (0 a 1)")
parser.add_argument("--duplicate", action="store_true", help="envoie 3 fois le meme message")
args = parser.parse_args()

if args.duplicate:
    event = make_event(anomaly=True)
    print("Test doublon : meme event_id envoye 3 fois")
    for _ in range(3):
        publish(event)
else:
    for _ in range(args.count):
        publish(make_event(anomaly=random.random() < args.anomaly_rate))
        time.sleep(args.interval)
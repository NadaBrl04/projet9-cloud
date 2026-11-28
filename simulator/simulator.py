#!/usr/bin/env python3
import argparse
import json
import os
import random
import sys
import time
import uuid
from datetime import datetime, timezone

from google.cloud import pubsub_v1

PROJECT_ID = os.environ.get("GCP_PROJECT")
TOPIC_ID = os.environ.get("TOPIC_ID", "sensor-events")
THRESHOLD = float(os.environ.get("THRESHOLD", "35"))
SENSORS = ["S01", "S02", "S03"]
HISTORY_FILE = "sent_events.jsonl"


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_event(anomaly):
    if anomaly:
        temp = round(random.uniform(THRESHOLD + 2, THRESHOLD + 15), 1)
    else:
        temp = round(random.uniform(20, 30), 1)
    return {
        "event_id": str(uuid.uuid4()),
        "sensor_id": random.choice(SENSORS),
        "temperature": temp,
        "timestamp": now_iso(),
    }


def save_history(event):
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")


def load_event(event_id):
    if not os.path.exists(HISTORY_FILE):
        sys.exit("Aucun historique (" + HISTORY_FILE + ") : publiez d'abord des messages.")
    with open(HISTORY_FILE, encoding="utf-8") as f:
        for line in f:
            event = json.loads(line)
            if event.get("event_id") == event_id:
                return event
    sys.exit("event_id introuvable dans " + HISTORY_FILE + " : " + event_id)


def publish(publisher, topic_path, event):
    data = json.dumps(event).encode("utf-8")
    future = publisher.publish(topic_path, data, source="simulator")
    return future.result(timeout=30)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["normal", "anomaly", "mixed", "invalid"], default="normal")
    p.add_argument("--count", type=int, default=10)
    p.add_argument("--interval", type=float, default=1.0)
    p.add_argument("--anomaly-rate", type=float, default=0.2)
    p.add_argument("--replay", metavar="EVENT_ID")
    p.add_argument("--times", type=int, default=2)
    args = p.parse_args()

    if not PROJECT_ID:
        sys.exit("Définissez la variable d'environnement GCP_PROJECT.")

    publisher = pubsub_v1.PublisherClient()
    topic_path = publisher.topic_path(PROJECT_ID, TOPIC_ID)

    if args.replay:
        event = load_event(args.replay)
        for i in range(args.times):
            msg_id = publish(publisher, topic_path, event)
            print("[replay %d/%d] event_id=%s pubsub_id=%s" % (i + 1, args.times, event["event_id"], msg_id))
        return

    for i in range(args.count):
        if args.mode == "invalid":
            event = {"event_id": str(uuid.uuid4()), "sensor_id": random.choice(SENSORS), "timestamp": now_iso()}
        else:
            anomaly = args.mode == "anomaly" or (args.mode == "mixed" and random.random() < args.anomaly_rate)
            event = build_event(anomaly)

        msg_id = publish(publisher, topic_path, event)
        save_history(event)
        flag = "INVALIDE" if "temperature" not in event else ("ANOMALIE" if event["temperature"] > THRESHOLD else "ok")
        print("[%d/%d] %-8s %s pubsub_id=%s" % (i + 1, args.count, flag, json.dumps(event), msg_id))
        time.sleep(args.interval)


if __name__ == "__main__":
    main()

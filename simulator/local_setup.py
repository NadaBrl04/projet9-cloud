import os
import sys

from google.api_core.exceptions import AlreadyExists
from google.cloud import pubsub_v1
from google.cloud.pubsub_v1 import types

PROJECT_ID = os.environ.get("GCP_PROJECT", "local-project")
TOPIC = "sensor-events"
DLQ_TOPIC = "sensor-events-dlq"
PUSH_SUB = "sensor-events-push"
DLQ_SUB = "sensor-events-dlq-pull"
PUSH_URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080/"

if not os.environ.get("PUBSUB_EMULATOR_HOST"):
    sys.exit("Définissez PUBSUB_EMULATOR_HOST (ex. export PUBSUB_EMULATOR_HOST=localhost:8085).")

publisher = pubsub_v1.PublisherClient()
subscriber = pubsub_v1.SubscriberClient()
topic_path = publisher.topic_path(PROJECT_ID, TOPIC)
dlq_path = publisher.topic_path(PROJECT_ID, DLQ_TOPIC)


def safe(fn, label, **kwargs):
    try:
        fn(request=kwargs)
        print(f"OK     {label}")
    except AlreadyExists:
        print(f"existe {label}")


safe(publisher.create_topic, f"topic {TOPIC}", name=topic_path)
safe(publisher.create_topic, f"topic {DLQ_TOPIC}", name=dlq_path)

safe(subscriber.create_subscription, f"subscription {DLQ_SUB}",
     name=subscriber.subscription_path(PROJECT_ID, DLQ_SUB), topic=dlq_path)

safe(
    subscriber.create_subscription,
    f"subscription {PUSH_SUB} -> {PUSH_URL}",
    name=subscriber.subscription_path(PROJECT_ID, PUSH_SUB),
    topic=topic_path,
    push_config=types.PushConfig(push_endpoint=PUSH_URL),
    ack_deadline_seconds=30,
    dead_letter_policy=types.DeadLetterPolicy(dead_letter_topic=dlq_path, max_delivery_attempts=5),
)
print("Terminé.")

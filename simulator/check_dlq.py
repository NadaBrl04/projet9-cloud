import os
from google.api_core.exceptions import DeadlineExceeded
from google.cloud import pubsub_v1

os.environ.setdefault("PUBSUB_EMULATOR_HOST", "localhost:8085")
sub = pubsub_v1.SubscriberClient()
path = sub.subscription_path("local-project", "sensor-events-dlq-pull")
try:
    msgs = sub.pull(request={"subscription": path, "max_messages": 10},
                    timeout=10).received_messages
except DeadlineExceeded:
    msgs = []
print(len(msgs), "message(s) dans la DLQ")
for m in msgs:
    print(m.message.data.decode(), dict(m.message.attributes))

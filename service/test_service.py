"""Tests locaux (sans GCP) : Firestore est remplacé par un faux client en mémoire.
Lancer : python test_service.py
"""
import base64
import json

from google.api_core.exceptions import AlreadyExists

import main


class FakeDoc:
    def __init__(self, store, doc_id):
        self.store, self.doc_id = store, doc_id

    def create(self, data):
        if self.doc_id in self.store:
            raise AlreadyExists("exists")
        self.store[self.doc_id] = data


class FakeDB:
    def __init__(self):
        self.store = {}

    def collection(self, _name):
        return self

    def document(self, doc_id):
        return FakeDoc(self.store, doc_id)


def envelope(payload):
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    return {"message": {"data": base64.b64encode(raw.encode()).decode()}}


def msg(event_id="e1", temp=87.5):
    return {"event_id": event_id, "sensor_id": "capteur-01",
            "temperature": temp, "timestamp": "2026-11-26T10:30:00Z"}


def main_tests():
    db = FakeDB()
    main.get_db = lambda: db
    c = main.app.test_client()

    r = c.post("/", json=envelope(msg("a", 25.0)))
    assert r.status_code == 200 and not db.store, "Test 1 : pas d'alerte"

    r = c.post("/", json=envelope(msg("b", 87.5)))
    assert r.status_code == 200 and list(db.store) == ["b"], "Test 2 : 1 alerte"

    for _ in range(3):
        r = c.post("/", json=envelope(msg("c", 90.0)))
        assert r.status_code == 200
    assert list(db.store) == ["b", "c"], "Test 3 : idempotence (1 seul doc pour 'c')"

    for bad in ("pas du json", {"event_id": "x"}, msg("d", "chaud"),
                {**msg("d"), "timestamp": "hier"}):
        assert c.post("/", json=envelope(bad)).status_code == 400, f"Test 4 : {bad}"
    assert c.post("/", json={"foo": "bar"}).status_code == 400
    assert c.post("/", data="n'importe quoi").status_code == 400

    print("OK : tous les tests passent")


if __name__ == "__main__":
    main_tests()

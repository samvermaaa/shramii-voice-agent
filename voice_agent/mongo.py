"""Everything that reads or writes MongoDB.

calls:         one document per phone call (transcript, extracted JSON, handoff)
decision_logs: one document per decision, with its one-line reason
"""
import os
from datetime import datetime, timezone
from functools import lru_cache

from pymongo import MongoClient


@lru_cache
def database():
    client = MongoClient(os.environ["MONGO_URL"], serverSelectionTimeoutMS=5000)
    return client[os.environ["MONGO_DB"]]


def _now():
    return datetime.now(timezone.utc)


def reset():
    database().calls.drop()
    database().decision_logs.drop()


def start_call(call_id, visit):
    database().calls.insert_one({
        "_id": call_id, "visit_id": visit["id"], "customer": visit["name"], "started_at": _now(),
        "transcript": [], "extracted": [], "handoff": None,
    })


# Each line is saved as it happens, so a crash in the middle of a call loses nothing.
def add_line(call_id, speaker, text):
    line = {"speaker": speaker, "text": text, "at": _now()}
    database().calls.update_one({"_id": call_id}, {"$push": {"transcript": line}})


def add_extraction(call_id, text, data):
    database().calls.update_one({"_id": call_id}, {"$push": {"extracted": {"text": text, "json": data}}})


def set_handoff(call_id, reason, priority):
    handoff = {"reason": reason, "priority": priority, "at": _now()}
    database().calls.update_one({"_id": call_id}, {"$set": {"handoff": handoff}})


def log_decision(visit_id, action, reason, call_id=None):
    database().decision_logs.insert_one(
        {"call_id": call_id, "visit_id": visit_id, "action": action, "reason": reason, "at": _now()}
    )


def get_call(call_id):
    return database().calls.find_one({"_id": call_id})


def handoff_cases():
    """The query asked for in the brief: every call that was sent to a human, urgent first."""
    return list(
        database().calls.find(
            {"handoff": {"$ne": None}}, {"visit_id": 1, "customer": 1, "handoff": 1}
        ).sort([("handoff.priority", -1), ("started_at", 1)])   # "urgent" sorts after "normal"
    )

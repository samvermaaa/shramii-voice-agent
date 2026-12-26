"""The tests use the real databases, but in a separate "voice_agent_test" database, and a fake model."""
import os

import psycopg
import pytest
from dotenv import load_dotenv

load_dotenv()
os.environ.setdefault("POSTGRES_URL", "postgresql://postgres:postgres@127.0.0.1:5433/voice_agent")
os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:27018")
os.environ["LANGSMITH_TRACING"] = "false"

MAIN_URL = os.environ["POSTGRES_URL"]
os.environ["POSTGRES_URL"] = MAIN_URL.rsplit("/", 1)[0] + "/voice_agent_test"
os.environ["MONGO_DB"] = "voice_agent_test"

from voice_agent import model, mongo, postgres  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def test_database():
    with psycopg.connect(MAIN_URL, autocommit=True) as conn:
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname = 'voice_agent_test'").fetchone():
            conn.execute("CREATE DATABASE voice_agent_test")


@pytest.fixture(autouse=True)
def fresh_data(test_database):
    postgres.reset()
    mongo.reset()


NOTHING = dict(
    intent="none", appliance_problem=None, address_landmark=None, preferred_slot=None, slot_unclear=False,
    other_day=False, question=None, do_not_call=False, safety_risk=False, language="en",
)


@pytest.fixture
def fake_model(monkeypatch):
    """Tell the fake model what each sentence means: fake_model({"text": {"intent": "cancel"}})."""
    def install(meanings, faq=None):
        monkeypatch.setattr(model, "understand",
                            lambda agent_line, text, slot: model.Reply(**{**NOTHING, **meanings[text]}))
        monkeypatch.setattr(model, "answer_from_faq",
                            lambda question, language, appliance: model.FaqAnswer(found=bool(faq), answer=faq or ""))
    return install

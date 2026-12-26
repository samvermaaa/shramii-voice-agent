"""The booking rules, checked against the real PostgreSQL database."""
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest

from voice_agent import postgres
from voice_agent.waiting_list import fill_free_slots


def slots():
    return {row["customer"]: (row["technician"], row["slot"]) for row in postgres.tomorrow_schedule()}


def test_seed_matches_the_brief():
    with postgres.connect() as conn:
        count = lambda table: conn.execute(f"SELECT count(*) AS n FROM {table}").fetchone()["n"]
        assert (count("visits"), count("technicians"), count("waiting_list")) == (10, 3, 4)


def test_database_refuses_to_book_a_technician_slot_twice():
    # Visit 2 is with Imran at 09-11. Try to push it into Ravi's 09-11, which visit 1 holds.
    with pytest.raises(psycopg.errors.UniqueViolation, match="one_visit_per_technician_slot"):
        with postgres.connect() as conn:
            conn.execute("UPDATE final_schedule SET technician_id = 1 WHERE visit_id = 2")


def test_a_full_slot_returns_none_and_keeps_the_old_slot():
    assert postgres.move_slot(1, "11-13", "test") is None
    assert postgres.get_visit(1)["slot"] == "09-11"


def test_eight_calls_racing_for_two_free_places():
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda visit: postgres.move_slot(visit, "16-18", "race"), range(1, 9)))
    assert sorted(name for name in results if name) == ["Imran", "Sunita"]
    booked = list(slots().values())
    assert len(booked) == len(set(booked)) == 10


def test_waiting_list_takes_a_freed_slot_longest_wait_first():
    postgres.release_slot(1, "cancelled")
    fill_free_slots()
    assert slots()["Deepak Verma"] == ("Ravi", "09-11")      # waited longest for 09-11
    assert "Rohit Bansal" not in slots()                     # also wanted 09-11, joined later
    assert slots()["Kavita Pillai"][1] == "16-18"            # any time


def test_waiting_list_skips_do_not_call_customers():
    postgres.set_do_not_call(11)
    postgres.release_slot(1, "cancelled")
    fill_free_slots()
    assert "Deepak Verma" not in slots()
    assert slots()["Rohit Bansal"] == ("Ravi", "09-11")

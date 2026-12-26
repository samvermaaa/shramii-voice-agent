"""The call flow, with real databases and a fake model that knows what each sentence means."""
import pytest

from voice_agent import cases, model, mongo, postgres
from voice_agent.graph import run_call
from voice_agent.phone import ScriptedCustomer

DETAILS = {"appliance_problem": "not working", "address_landmark": "near the school"}


def call(visit_id, *replies):
    return run_call(visit_id, ScriptedCustomer(replies), quiet=True)


CASE_MEANINGS = {
    1: {0: {**DETAILS, "preferred_slot": "09-11"}},
    2: {},
    3: {0: {"intent": "not_home"}, 1: {"intent": "cancel"}},
    4: {0: {"slot_unclear": True}, 1: {"slot_unclear": True}},
    5: {0: {**DETAILS, "preferred_slot": "14-16"}, 1: {"intent": "confirm", "preferred_slot": "16-18"}},
    6: {},   # the word check must catch this one without the model
    7: {0: {"question": "How much will the repair cost?"}, 1: DETAILS},
    8: {0: {"do_not_call": True}},
}


@pytest.mark.parametrize("case", cases.CASES, ids=lambda case: f"case{case['case']}")
def test_the_eight_cases(case, fake_model):
    spoken = [text for text in case["replies"] if text and not text.isdigit()]
    fake_model({spoken[i]: meaning for i, meaning in CASE_MEANINGS[case["case"]].items()})
    final = run_call(case["visit"], ScriptedCustomer(case["replies"]), quiet=True)
    assert cases.check(case, final, postgres.get_visit(case["visit"])) == []


def test_every_key_press_is_saved():
    call(1, "7", None)
    with postgres.connect() as conn:
        rows = conn.execute("SELECT raw_input, result FROM call_responses ORDER BY attempt").fetchall()
    assert [tuple(row.values()) for row in rows] == [("7", "wrong_key"), (None, "no_answer")]


def test_two_wrong_keys_go_to_a_human_and_keep_the_slot():
    final = call(1, "7", "9")
    assert final["handoff"]["reason"] == "No valid key after 2 attempts."
    assert postgres.get_visit(1)["slot"] == "09-11"


def test_not_home_and_then_silence_frees_the_slot(fake_model):
    fake_model({"I will not be home": {"intent": "not_home"}})
    final = call(1, "1", "I will not be home")
    assert final["outcome"] == "needs_human"
    assert postgres.get_visit(1)["slot"] is None


def test_not_home_can_move_to_a_free_slot(fake_model):
    fake_model({"I will not be home": {"intent": "not_home"},
                "move it to 5 pm": {"intent": "reschedule", "preferred_slot": "16-18", **DETAILS}})
    assert call(1, "1", "I will not be home", "move it to 5 pm")["outcome"] == "rescheduled"
    assert postgres.get_visit(1)["slot"] == "16-18"


def test_after_lunch_can_still_become_a_clear_slot(fake_model):
    fake_model({"after lunch": {"slot_unclear": True, **DETAILS}, "4 to 6": {"preferred_slot": "16-18"}})
    assert call(4, "3", "after lunch", "4 to 6")["outcome"] == "rescheduled"


def test_asking_twice_for_full_slots_goes_to_a_human(fake_model):
    fake_model({"9 am": {"preferred_slot": "09-11", **DETAILS}, "no, 9 am": {"preferred_slot": "09-11"}})
    final = call(5, "3", "9 am", "no, 9 am")
    assert final["outcome"] == "needs_human"
    assert postgres.get_visit(5)["slot"] == "11-13"


def test_do_not_call_sticks_and_blocks_the_next_call(fake_model):
    fake_model({"Do not call me again": {}})        # the model missed it, the word check did not
    call(8, "Do not call me again")
    final = call(8, "1")
    assert final["attempts"] == 0
    assert len(mongo.get_call(final["call_id"])["transcript"]) == 0


def test_do_not_call_after_confirming_keeps_the_visit(fake_model):
    fake_model({"Fine, but do not call me again": {"do_not_call": True}})
    assert call(8, "1", "Fine, but do not call me again")["outcome"] == "confirmed"
    assert postgres.get_visit(8)["do_not_call"]


def test_cancel_and_do_not_call_in_one_sentence(fake_model):
    fake_model({"Cancel it and never call me again": {"intent": "cancel", "do_not_call": True}})
    assert call(8, "Cancel it and never call me again")["outcome"] == "cancelled"
    assert postgres.get_visit(8)["do_not_call"]


def test_model_failure_goes_to_a_human(monkeypatch):
    def broken(*args):
        raise TimeoutError
    monkeypatch.setattr(model, "understand", broken)
    final = call(1, "1", "the drum is stuck")
    assert final["outcome"] == "needs_human"
    assert "TimeoutError" in final["handoff"]["reason"]


def test_faq_answer_continues_the_call(fake_model):
    fake_model({"Can I pay by UPI?": {"question": "Can I pay by UPI?"}, "drum stuck, near school": DETAILS},
               faq="Yes, you can pay by UPI.")
    final = call(1, "1", "Can I pay by UPI?", "drum stuck, near school")
    assert final["outcome"] == "confirmed" and final["handoff"] is None


def test_handoff_query_lists_urgent_cases_first():
    call(2, None, None)
    call(6, "1", "There is smoke coming out")
    assert [doc["handoff"]["priority"] for doc in mongo.handoff_cases()] == ["urgent", "normal"]

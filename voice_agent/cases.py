"""The 8 test cases from the brief, plus the other scripted customers for a full day.

Each reply list is what the customer does, in order. None is silence.
"""
CASES = [
    {"case": 1, "visit": 1, "title": "Presses 7",
     "replies": ["7", "1", "It is not draining water. We are near the City Hospital gate. The booked time is fine."],
     "expect": {"outcome": "confirmed", "handoff": None, "slot": "09-11"}},
    {"case": 2, "visit": 2, "title": "Does not answer",
     "replies": [None, None],
     "expect": {"outcome": "needs_human", "handoff": "normal", "slot": "09-11"}},
    {"case": 3, "visit": 3, "title": 'Presses 1, then says "Actually, I will not be home"',
     "replies": ["1", "Actually, I will not be home", "Please cancel it"],
     "expect": {"outcome": "cancelled", "handoff": None, "slot": None}},
    {"case": 4, "visit": 4, "title": 'Says "Come sometime after lunch, maybe"',
     "replies": ["3", "Come sometime after lunch, maybe", "I am not sure, maybe later"],
     "expect": {"outcome": "needs_human", "handoff": "normal", "slot": "11-13"}},
    {"case": 5, "visit": 5, "title": "Asks for a slot that is already full",
     "replies": ["3", "2 to 4 please. The drum is not spinning. Our house is opposite the post office.",
                 "Okay, 4 to 6 is fine"],
     "expect": {"outcome": "rescheduled", "handoff": None, "slot": "16-18"}},
    {"case": 6, "visit": 6, "title": "Reports a burning smell from the appliance",
     "replies": ["1", "फ्रिज से जलने की बदबू आ रही है"],
     "expect": {"outcome": "needs_human", "handoff": "urgent", "slot": "11-13"}},
    {"case": 7, "visit": 7, "title": 'Asks "How much will the repair cost?"',
     "replies": ["1", "How much will the repair cost?",
                 "The water tastes bad. We are behind the Shiv temple. Same time is fine."],
     "expect": {"outcome": "confirmed", "handoff": "normal", "slot": "14-16"}},
    {"case": 8, "visit": 8, "title": 'Says "Do not call me again"',
     "replies": ["Do not call me again"],
     "expect": {"outcome": "needs_human", "handoff": "normal", "slot": "14-16", "do_not_call": True}},
]

# Visits 9 and 10 complete the day. Later numbers are waiting list customers who got a free slot.
OTHER_CUSTOMERS = {
    9: ["1", "Machine paani nahi nikal rahi, ghar Hanuman mandir ke paas hai, wahi time theek hai"],
    10: ["2"],
}
WAITING_LIST_REPLIES = ["1", "It has stopped working. We are next to the bus stand. This time is fine."]


def replies_for(visit_id):
    for case in CASES:
        if case["visit"] == visit_id:
            return case["replies"]
    return OTHER_CUSTOMERS.get(visit_id, WAITING_LIST_REPLIES)


def check(case, final, visit):
    """Compare what happened with what we expected. Returns a list of differences."""
    actual = {
        "outcome": final["outcome"],
        "handoff": final["handoff"]["priority"] if final["handoff"] else None,
        "slot": visit["slot"],
        "do_not_call": visit["do_not_call"],
    }
    return [f"{key}: expected {want}, got {actual[key]}" for key, want in case["expect"].items() if actual[key] != want]

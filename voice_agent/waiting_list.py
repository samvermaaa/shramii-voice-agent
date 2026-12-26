"""The second half of the decision agent: fill free slots from the waiting list.

It runs after the calls, so customers who already had a booking get first choice of a new time.
"""
from langsmith import traceable

from . import mongo, postgres


@traceable(name="decision_agent: fill slots from waiting list")
def fill_free_slots():
    """Longest wait first. Returns one line per waiting customer."""
    lines = []
    for entry in postgres.waiting_customers():
        if entry["do_not_call"]:
            lines.append(f"{entry['name']}: skipped, on the do-not-call list.")
            continue
        wanted = entry["preferred_slot"]
        slot = next((slot for slot in postgres.free_slots() if wanted in (slot, "any")), None)
        reason = f"From the waiting list: wanted {wanted}, and {slot} was free."
        booked = postgres.book_from_waiting_list(entry, slot, reason) if slot else None
        if booked:
            visit_id, technician = booked
            mongo.log_decision(visit_id, "filled_from_waiting_list", reason)
            lines.append(f"{entry['name']}: booked {slot} with {technician}. {reason}")
        else:
            reason = f"Still waiting: no free technician for {wanted}."
            mongo.log_decision(None, "still_waiting", f"{entry['name']}. {reason}")
            lines.append(f"{entry['name']}: {reason}")
    return lines

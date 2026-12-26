"""Everything that reads or writes PostgreSQL. No model calls happen here."""
import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

SLOTS = ["09-11", "11-13", "14-16", "16-18"]
SQL_DIR = Path(__file__).parent.parent / "sql"


def connect():
    # The time zone is fixed so that CURRENT_DATE + 1 is tomorrow in India on any server.
    return psycopg.connect(
        os.environ["POSTGRES_URL"], row_factory=dict_row, options="-c timezone=Asia/Kolkata"
    )


def reset():
    with connect() as conn:
        conn.execute((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        conn.execute((SQL_DIR / "seed.sql").read_text(encoding="utf-8"))


def tomorrow_schedule():
    with connect() as conn:
        return conn.execute((SQL_DIR / "tomorrow_schedule.sql").read_text(encoding="utf-8")).fetchall()


def get_visit(visit_id):
    with connect() as conn:
        return conn.execute(
            """SELECT v.id, v.customer_id, v.appliance, v.status, c.name, c.language, c.do_not_call,
                      s.slot, t.name AS technician
               FROM visits v
               JOIN customers c ON c.id = v.customer_id
               LEFT JOIN final_schedule s ON s.visit_id = v.id
               LEFT JOIN technicians t ON t.id = s.technician_id
               WHERE v.id = %s""",
            (visit_id,),
        ).fetchone()


def visits_to_call():
    """Visits for tomorrow that nobody has called yet."""
    with connect() as conn:
        rows = conn.execute(
            """SELECT id FROM visits
               WHERE status = 'booked' AND visit_date = CURRENT_DATE + 1 ORDER BY id"""
        ).fetchall()
    return [row["id"] for row in rows]


def save_response(call_id, visit_id, attempt, raw_input, result):
    with connect() as conn:
        conn.execute(
            """INSERT INTO call_responses (call_id, visit_id, attempt, raw_input, result)
               VALUES (%s, %s, %s, %s, %s)""",
            (call_id, visit_id, attempt, raw_input, result),
        )


def set_do_not_call(customer_id):
    with connect() as conn:
        conn.execute("UPDATE customers SET do_not_call = TRUE WHERE id = %s", (customer_id,))


def free_slots():
    """Slots tomorrow where at least one technician is free."""
    with connect() as conn:
        return [slot for slot in SLOTS if _free_technician(conn, slot)]


def _free_technician(conn, slot):
    return conn.execute(
        """SELECT id, name FROM technicians
           WHERE id NOT IN (SELECT technician_id FROM final_schedule
                            WHERE visit_date = CURRENT_DATE + 1 AND slot = %s)
           ORDER BY id LIMIT 1""",
        (slot,),
    ).fetchone()


def keep_slot(visit_id, reason, problem=None, landmark=None):
    with connect() as conn:
        conn.execute("UPDATE final_schedule SET reason = %s WHERE visit_id = %s", (reason, visit_id))
        _update_visit(conn, visit_id, "confirmed", problem, landmark)


def move_slot(visit_id, slot, reason, problem=None, landmark=None):
    """Move a visit to another slot. Returns the technician name, or None if the slot is full.

    The old slot is given up in the same UPDATE, so the visit never holds two slots or none.
    """
    try:
        with connect() as conn:
            technician = _free_technician(conn, slot)
            if technician is None:
                return None
            conn.execute(
                "UPDATE final_schedule SET technician_id = %s, slot = %s, reason = %s WHERE visit_id = %s",
                (technician["id"], slot, reason, visit_id),
            )
            _update_visit(conn, visit_id, "rescheduled", problem, landmark)
            return technician["name"]
    except psycopg.errors.UniqueViolation:
        # Another call took this technician's slot between our check and our update. The database
        # refused the double booking, so look again for a free technician.
        return move_slot(visit_id, slot, reason, problem, landmark)


def release_slot(visit_id, status):
    """Give the slot back. Used for cancellations and for customers who will not be home."""
    with connect() as conn:
        conn.execute("DELETE FROM final_schedule WHERE visit_id = %s", (visit_id,))
        _update_visit(conn, visit_id, status)


def hold_for_human(visit_id, reason):
    """The slot stays booked, so nobody else gets it before a person has decided."""
    with connect() as conn:
        conn.execute("UPDATE final_schedule SET reason = %s WHERE visit_id = %s", (reason, visit_id))
        _update_visit(conn, visit_id, "needs_human")


def _update_visit(conn, visit_id, status, problem=None, landmark=None):
    conn.execute(
        """UPDATE visits SET status = %s, problem = COALESCE(%s, problem),
                             landmark = COALESCE(%s, landmark) WHERE id = %s""",
        (status, problem, landmark, visit_id),
    )


def waiting_customers():
    with connect() as conn:
        return conn.execute(
            """SELECT w.id, w.customer_id, w.appliance, w.preferred_slot, c.name, c.do_not_call
               FROM waiting_list w JOIN customers c ON c.id = w.customer_id
               WHERE w.visit_id IS NULL ORDER BY w.joined_at"""
        ).fetchall()


def book_from_waiting_list(entry, slot, reason):
    """Create a visit in a free slot. Returns (visit id, technician name) or None if it is full."""
    try:
        with connect() as conn:
            technician = _free_technician(conn, slot)
            if technician is None:
                return None
            visit_id = conn.execute(
                """INSERT INTO visits (customer_id, visit_date, appliance)
                   VALUES (%s, CURRENT_DATE + 1, %s) RETURNING id""",
                (entry["customer_id"], entry["appliance"]),
            ).fetchone()["id"]
            conn.execute(
                """INSERT INTO final_schedule (visit_id, visit_date, technician_id, slot, reason)
                   VALUES (%s, CURRENT_DATE + 1, %s, %s, %s)""",
                (visit_id, technician["id"], slot, reason),
            )
            conn.execute("UPDATE waiting_list SET visit_id = %s WHERE id = %s", (visit_id, entry["id"]))
            return visit_id, technician["name"]
    except psycopg.errors.UniqueViolation:
        return book_from_waiting_list(entry, slot, reason)
